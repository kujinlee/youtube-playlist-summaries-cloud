#!/usr/bin/env python3
"""The explain-plugin wave-1 targets, each a named, re-runnable case (backlog #762; wave-1 plan Task 1, Part B).

    python3 scripts/check-explain-wave1.py --self-test  # 95 cases
    python3 scripts/check-explain-wave1.py --run [--require <id,id,...|all>] [--only <id,id,...>]
"""
from __future__ import annotations

import ast
import contextlib
import functools
import http.client
import importlib.util
import io
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import types
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

SCRIPTS = Path(__file__).resolve().parent
REPO = SCRIPTS.parent
MAP = "docs/marketplace/components.json"
SUBSET = "explain-wave-1"
SERVER = "scripts/explainer-serve.py"
REGISTRATION = "scripts/explainer-pages.json"
RUNNER = "scripts/fixture-runner.py"
HOOK = ".claude/hooks/regen-features-page.sh"
LIVE_PORT = 7391
SEED_PAGE = "2026-01-01-brief-wave1-seed.html"
NOT_INSTALLED = "not installed: goals — NOT REBUILT."


class NotRun(Exception):
    """The target could not be observed; its line is `NOT RUN: <id> — <reason>`."""


@dataclass(frozen=True)
class Target:
    id: str
    fetch: Callable
    rule: Callable


@dataclass(frozen=True)
class Started:
    port: int
    rc: int
    out: str


class Ctx:
    """What a fetch reads: the source tree it builds from, a scratch directory, and a cache of built trees."""
    def __init__(self, src: Path, scratch: Path):
        self.src, self.scratch, self.cache = src, scratch, {}


_CSS = None


def _css():
    """`check-shipping-sets.py`, loaded once: the map reader and the closure command are its, never copied here."""
    global _CSS
    if _CSS is None:
        spec = importlib.util.spec_from_file_location("check_shipping_sets_for_wave1", SCRIPTS / "check-shipping-sets.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod        # its dataclasses resolve their module through sys.modules
        spec.loader.exec_module(mod)
        _CSS = mod
    return _CSS


_PLAN_CODE = None


def _count_drift(doc, actual):
    """`check-plan-code.count_drift`, borrowed, never copied: None when the docstring's `--self-test  # N cases`
    declaration equals `actual`, else why not. It is the declaration `check-selftest-counts.py` pins for every
    script in its POPULATION, so the count the wave-1 tree must show is the one this repository proves (r2 Codex)."""
    global _PLAN_CODE
    if _PLAN_CODE is None:
        spec = importlib.util.spec_from_file_location("check_plan_code_for_wave1", SCRIPTS / "check-plan-code.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod        # its dataclasses resolve their module through sys.modules
        spec.loader.exec_module(mod)
        _PLAN_CODE = _borrowed(mod)
    return _PLAN_CODE(doc, actual)


def _borrowed(mod):
    """`mod.count_drift`, or a NAMED refusal when it is gone (r3 N3) — the check `check-selftest-counts.borrow_errors`
    makes for the same borrow, so a rename upstream reads "re-point the borrow", never a bare AttributeError."""
    fn = getattr(mod, "count_drift", None)
    if not callable(fn):
        raise ImportError("scripts/check-plan-code.py no longer defines count_drift — check-explain-wave1.py borrows "
                          "it rather than copying the rule. Re-point the borrow, or the server suite's pin goes unchecked")
    return fn


def _selftest_counts_population() -> frozenset:
    """`check-selftest-counts.POPULATION`, read with `ast` (the pinned scripts), never executed."""
    tree = ast.parse((SCRIPTS / "check-selftest-counts.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and getattr(node.target, "id", None) == "POPULATION":
            return frozenset(ast.literal_eval(node.value.args[0]))
    raise NotRun("check-selftest-counts.py declares no POPULATION")


def _fixture_git():
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    import fixture_git
    return fixture_git


def ephemeral_port() -> int:
    """A port the kernel hands out on 127.0.0.1, released at once."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def free_port(bind=ephemeral_port) -> int:
    """A port nothing listens on, never the live server's (7391). `bind` is the source of candidates (a case injects
    one that hands out 7391, which a random ephemeral port almost never is — r1 N2)."""
    for _ in range(20):
        port = bind()
        if port != LIVE_PORT:
            return port
    raise NotRun("no free port could be found on 127.0.0.1")


port_finder = free_port


def _commit(tree: Path) -> Path:
    fg = _fixture_git()
    env = fg.env(GIT_AUTHOR_NAME="wave1", GIT_AUTHOR_EMAIL="wave1@example.invalid",
                 GIT_COMMITTER_NAME="wave1", GIT_COMMITTER_EMAIL="wave1@example.invalid")
    for argv in (["git", "init", "-q"], ["git", "add", "-A"], ["git", "commit", "-qm", "tree", "--allow-empty"]):
        r = subprocess.run(argv, cwd=tree, env=env, capture_output=True, text=True)
        if r.returncode:
            raise NotRun(f"`{' '.join(argv)}` failed in the built tree: {r.stderr.strip()[:200]}")
    return tree


def _copy(src: Path, dst: Path, rels, files) -> Path:
    dst.mkdir(parents=True, exist_ok=False)
    for rel in sorted(rels):
        s = src / rel
        if s.is_symlink() or not s.is_file():
            continue
        (dst / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(s, dst / rel)
    for rel, text in (files or {}).items():
        (dst / rel).parent.mkdir(parents=True, exist_ok=True)
        (dst / rel).write_text(text)
    return _commit(dst)


def wave1_tree(src: Path, dst: Path, extra=(), drop=(), files=None) -> Path:
    """A git repository holding the subset's files (read from the map), plus `extra`, minus `drop`, plus `files`."""
    css = _css()
    try:
        m = css.load_map(src / MAP, src)
        if SUBSET not in m.subsets:
            raise NotRun(f"the map {MAP} declares no subset {SUBSET!r}")
        by_id = {c["id"]: c for c in m.components}
        rels = set().union(*(css.component_files(m, by_id[cid], src) for cid in m.subsets[SUBSET]["components"]))
    except css.Refused as e:
        raise NotRun(f"the map {MAP} is refused: {e}") from e
    return _copy(src, dst, (rels | set(extra)) - set(drop), files)


def tracked_tree(src: Path, dst: Path, drop=()) -> Path:
    """A git repository holding every tracked file of the source, minus `drop`."""
    return _copy(src, dst, set(_css().tracked(src)) - set(drop), None)


def _env(tree: Path, port=None, root=None) -> dict:
    """The child's environment: HOME inside the tree; with a port or a `root` (a path relative to the tree, default
    `explainers`), `EXPLAINER_SERVE_ROOT` names that directory; with a port, `EXPLAINER_SERVE_PORT` too, and the
    directory is created for the server. ⟳ S6 r1 (Codex C2 / Claude F2): a root with NO port is not created — target
    16's compose must meet a fresh project's page root absent, as a first page does."""
    fg = _fixture_git()
    (tree / "home").mkdir(exist_ok=True)
    env = {**fg.env(HOME=str(tree / "home")), **{k: os.environ[k] for k in fg.PROCESS_PASSED if k in os.environ}}
    if port is not None or root is not None:
        env.update(EXPLAINER_SERVE_ROOT=str(tree / (root or "explainers")))
    if port is not None:
        (tree / (root or "explainers")).mkdir(parents=True, exist_ok=True)
        env.update(EXPLAINER_SERVE_PORT=str(port))
    return env


def run_child(tree: Path, argv, port=None, timeout=120, root=None):
    """(rc, output) of `python3 <argv>` in the tree. The output goes to a FILE, never a pipe: a daemon the child
    forks inherits it, and a pipe would hold this call open until the daemon exits."""
    with tempfile.TemporaryFile("w+") as out:
        try:
            rc = subprocess.run([sys.executable, *argv], cwd=tree, env=_env(tree, port, root), stdin=subprocess.DEVNULL,
                                stdout=out, stderr=subprocess.STDOUT, timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            raise NotRun(f"`{' '.join(argv)}` did not finish within {timeout} s") from None
        out.seek(0)
        return rc, out.read()


def socket_answers(port: int) -> bool:
    try:
        socket.create_connection(("127.0.0.1", port), timeout=0.5).close()
        return True
    except OSError:
        return False


@contextlib.contextmanager
def served(tree: Path, root=None):
    """The tree's server started on a free port, and stopped on every exit path (`--stop`, then SIGTERM)."""
    port = port_finder()
    rc, out = run_child(tree, [SERVER], port, root=root)
    try:
        yield Started(port, rc, out)
    finally:
        try:
            run_child(tree, [SERVER, "--stop"], port, timeout=30, root=root)
        except NotRun:
            pass
        if socket_answers(port):
            m = re.search(r"\(pid (\d+)\)", out)
            if m:
                with contextlib.suppress(OSError):
                    os.kill(int(m.group(1)), signal.SIGTERM)


def request(port: int, method: str, path: str, body=None):
    """(status, text), or (None, why) when no HTTP response came. Never a raise."""
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data, method=method,
                                 headers={"Origin": f"http://127.0.0.1:{port}", "Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=60) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError, http.client.HTTPException) as e:
        return None, f"no HTTP response: {e}"


def _first(text: str) -> str:
    return text.splitlines()[0] if text else ""


# ------------------------------------------------------------------------------------------------- the pure rules
def closure_fetch(src: Path, comp: str, flag: str, value: str) -> dict:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = _css().main(["--component-closure", str(src / MAP), comp, flag, value], src)
    if rc == 2:
        raise NotRun(err.getvalue().strip() or "the closure command could not run")
    return {"rc": rc, "lines": out.getvalue().splitlines()}


def closure_rule(summary: str, forbid=None):
    def rule(obs):
        lines = obs["lines"]
        last = lines[-1] if lines else ""
        outside = [ln[len("outside: "):] for ln in lines if ln.startswith("outside: ")]
        missing = [ln[len("missing: "):] for ln in lines if ln.startswith("missing: ")]
        said = last == summary or last.startswith(summary + ",")
        named = lambda ids: f" ({', '.join(ids)})" if 0 < len(ids) <= 3 else ""  # noqa: E731
        forbidden = forbid is not None and any(forbid in ln for ln in lines)
        text = (f"rc {obs['rc']}, {len(outside)} outside{named(outside)}, {len(missing)} missing{named(missing)} — "
                f"{last}" + (f" — names {forbid}" if forbidden else ""))
        return obs["rc"] == 0 and said and not forbidden, text
    return rule


BOOTSTRAP = "scripts/bootstrap-explainers.sh"


def page_root_rule(obs):
    """Target 16 (plan Task 10): the compose under `EXPLAINER_SERVE_ROOT` exited 0 and wrote ONE page under that root,
    the server GETs it as a 200 holding `id="qbox"`, `<HOME>/explainers` was never made, and the contract neither
    executes nor names the bootstrap script; and the page root was ABSENT before the compose (S6 r1), as in a fresh project."""
    pages, status, text = obs["pages"], obs["status"], obs["text"]
    qbox = status == 200 and 'id="qbox"' in text
    ok = (obs["rc"] == 0 and len(pages) == 1 and qbox and not obs["home_explainers"]
          and BOOTSTRAP not in obs["edges"] and not obs["names_bootstrap"] and not obs["root_before"])
    return ok, (f"compose rc {obs['rc']}, {len(pages)} page(s) under {PAGE_ROOT}"
                + (f", GET answered {status if status is not None else 'no HTTP response'}"
                   f"{' with id=qbox' if qbox else ' WITHOUT id=qbox'}" if pages else "")
                + f", <HOME>/explainers {'EXISTS' if obs['home_explainers'] else 'absent'}"
                + (f", the contract executes {BOOTSTRAP}" if BOOTSTRAP in obs["edges"] else "")
                + (f", the contract names {BOOTSTRAP}" if obs["names_bootstrap"] else "")
                + (f", {PAGE_ROOT} EXISTED before the compose" if obs["root_before"] else "")
                + ("" if obs["rc"] == 0 else f" — {_tail(obs['out'])}"))


def _said(obs) -> str:
    return f"{obs['status'] if obs['status'] is not None else 'no HTTP response'} — {_first(obs['text'])[:120]}"


def get_root_rule(obs):
    """200, the heading AND the page the fetch seeded, linked: the page LIST, not only its title (r1 Codex C2)."""
    listed = f'href="/{SEED_PAGE}"' in obs["text"]
    return (obs["status"] == 200 and "<h1>Explainers</h1>" in obs["text"] and listed,
            f"GET / answered {_said(obs)}; the seeded page {SEED_PAGE} is {'listed' if listed else 'NOT listed'}")


def no_registration_rule(obs):
    return (obs["status"] == 400 and "no page runner is registered" in obs["text"],
            f"POST goals answered {_said(obs)}")


def generator_absent_rule(obs):
    return (obs["status"] == 404 and _first(obs["text"]) == NOT_INSTALLED and not obs["runner_started"],
            f"POST goals answered {_said(obs)}; the runner {'started' if obs['runner_started'] else 'did not start'}")


def legal_set_rule(expected: set):
    def rule(obs):
        m = re.search(r"Rebuildable pages are: (.*?)\.\s*$", _first(obs["text"]))
        got = {s.strip() for s in m.group(1).split(",")} if m else None
        return (obs["status"] == 400 and got == set(expected),
                f"POST ../x answered {obs['status']}, naming " + (", ".join(sorted(got)) if got else "no set"))
    return rule


def refuses_start_rule(obs):
    def refused(o):
        return o["rc"] == 2 and any(ln.startswith("FAIL:") and REGISTRATION in ln for ln in o["out"].splitlines())
    return (bool(obs) and all(refused(o) for o in obs),
            "; ".join(f"{o['variant']}: start rc {o['rc']}" for o in obs))


def stop_rule(obs):
    return (bool(obs) and all(o["status_rc"] == 0 and o["stop_rc"] == 0 and o["closed"] for o in obs),
            "; ".join(f"{o['variant']}: --status {o['status_rc']}, --stop {o['stop_rc']}, port "
                      f"{'closed' if o['closed'] else 'still answering'}" for o in obs))


def _tail(out: str) -> str:
    lines = [ln for ln in out.splitlines() if ln.strip()]
    return lines[-1][:120] if lines else "(no output)"


def suite_passes_rule(obs):
    return obs["rc"] == 0, f"rc {obs['rc']} — {_tail(obs['out'])}"


def hook_suite_rule(obs):
    """rc 1, four `[FAIL]` lines, AND the suite's own tally `0/4` as its last line. The lines are text any code in
    the suite can print; the tally is the suite's counters. Four red lines above `2/4` is two cases that PASSED."""
    n = sum(ln.startswith("[FAIL]") for ln in obs["out"].splitlines())
    return (obs["rc"] == 1 and n == 4 and _tail(obs["out"]) == "0/4 self-test cases passed",
            f"rc {obs['rc']}, {n} [FAIL] lines — {_tail(obs['out'])}")


# The suite's own tally, its LAST line: `self-test: N/M passed` (explainer-serve.py) or `N/M self-test cases passed`.
PASS_LINE_RE = re.compile(r"(?:^|\s)(\d+)/(\d+) (?:self-test cases )?passed$")
# Matched case-insensitively (r3 N2): `skipped: a case` is refused as `SKIPPED:` is.
SUITE_REFUSED = ("not run", "skip", "[fail]", "traceback")


def wave1_suite_rule(obs):
    """rc 0 is not proof a case ran (r1 Codex C1: a `--self-test` that exits 0 printing nothing read MET), and a
    tally is not proof EVERY case ran (r2 Codex: `SKIPPED: a case` then `1/1 self-test cases passed` read MET). The
    suite must SAY every case ran: no NOT RUN / SKIP / [FAIL] / traceback anywhere; its last line is its tally,
    passed == total > 0; and that total equals the count the script's own docstring declares — the declaration
    `check-selftest-counts.py` pins (explainer-serve.py is in its POPULATION). Spec §5 / plan Task 9: the server's
    suite has no real half, so a wave-1-only tree runs exactly the cases this repository runs."""
    bad = [w for w in SUITE_REFUSED if w in obs["out"].lower()]
    lines = [ln.strip() for ln in obs["out"].splitlines() if ln.strip()]
    m = PASS_LINE_RE.search(lines[-1]) if lines else None
    every = m is not None and int(m.group(1)) == int(m.group(2)) > 0
    drift = _count_drift(obs.get("doc"), int(m.group(2))) if every else None
    return (obs["rc"] == 0 and not bad and every and drift is None,
            f"rc {obs['rc']}" + (f", output has {', '.join(bad)}" if bad else "")
            + ("" if every else ", no tally saying every case passed")
            + (f", {drift}" if drift else "") + f" — {_tail(obs['out'])}")


# ---------------------------------------------------------------------------------------------------- the fetches
def _started(s: Started) -> Started:
    if s.rc != 0:
        raise NotRun(f"the server did not start (rc {s.rc}): {_tail(s.out)}")
    return s


def fetch_get_root(ctx):
    tree = wave1_tree(ctx.src, Path(tempfile.mkdtemp(dir=ctx.scratch)) / "t")
    (tree / "explainers").mkdir(exist_ok=True)      # the served root `_env` names; the seeded page must be listed
    (tree / "explainers" / SEED_PAGE).write_text("<!doctype html><title>seed</title><h1>seed</h1>\n")
    with served(tree) as s:
        status, text = request(_started(s).port, "GET", "/")
    return {"status": status, "text": text}


PAGE_ROOT = "docs/explainers"
SEED_SOURCE = ".agents/skills/explain-topic/seed-page.html"
CONTRACT = ".agents/skills/shared/explainer-delivery.md"
FIRST_FRAGMENT = "<title>A first page</title><style>p{margin:0}</style>\n<h2>An invented section</h2><p>Invented words about nothing.</p>\n"


def fetch_page_root(ctx):
    """Target 16: in a wave-1 tree whose HOME and `EXPLAINER_SERVE_ROOT=<tree>/docs/explainers` are both inside it,
    compose a two-line fragment with `--source` the seed page and no `--out`, then GET the page from the server."""
    tree = wave1_tree(ctx.src, Path(tempfile.mkdtemp(prefix="root", dir=ctx.scratch)) / "t",
                      files={"first-fragment.html": FIRST_FRAGMENT})
    _env(tree, root=PAGE_ROOT)  # the child's environment, built exactly as run_child builds it, BEFORE the look:
    root_before = (tree / PAGE_ROOT).exists()  # neither the tree nor the env may have made the root (S6 r1)
    rc, out = run_child(tree, ["scripts/brief-compose.py", "--content", "first-fragment.html", "--slug", "first-page",
                               "--title", "A first page", "--source", SEED_SOURCE], root=PAGE_ROOT)
    pages = sorted(p.name for p in (tree / PAGE_ROOT).glob("*first-page.html") if ".fragment." not in p.name)
    status, text = None, "no page was written"
    if len(pages) == 1:
        with served(tree, root=PAGE_ROOT) as s:
            status, text = request(_started(s).port, "GET", f"/{pages[0]}")
    try:
        contract = (ctx.src / CONTRACT).read_text(encoding="utf-8")
        edges = _css().exec_edges(ctx.src, CONTRACT)
    except (OSError, _css().CannotRun) as e:
        raise NotRun(f"the contract {CONTRACT} cannot be read: {e}") from e
    return {"rc": rc, "out": out, "pages": pages, "status": status, "text": text,
            "home_explainers": (tree / "home" / "explainers").exists(), "edges": edges, "root_before": root_before,
            "names_bootstrap": Path(BOOTSTRAP).name in contract}


def _registered(runner=RUNNER.split("/")[1]) -> dict:
    return {REGISTRATION: json.dumps({"runner": runner}) + "\n", RUNNER: STANDIN_RUNNER}


def fetch_refresh(ctx, name, body, registered=False, tracked=False):
    dst = Path(tempfile.mkdtemp(prefix=name, dir=ctx.scratch)) / "t"
    tree = (tracked_tree(ctx.src, dst) if tracked
            else wave1_tree(ctx.src, dst, files=_registered() if registered else None))
    with served(tree) as s:
        status, text = request(_started(s).port, "POST", "/regenerate", body)
    return {"status": status, "text": text, "runner_started": (tree / "runner-started").exists()}


BAD_RUNNERS = ("brief-compose.py", "gone.py")


def fetch_refuses_start(ctx):
    obs = []
    for v in BAD_RUNNERS:
        tree = wave1_tree(ctx.src, Path(tempfile.mkdtemp(dir=ctx.scratch)) / "t", files=_registered(v))
        with served(tree) as s:
            obs.append({"variant": v, "rc": s.rc, "out": s.out})
    return obs


def fetch_stop_under_bad(ctx):
    obs = []
    for v in BAD_RUNNERS:
        tree = wave1_tree(ctx.src, Path(tempfile.mkdtemp(dir=ctx.scratch)) / "t", files=_registered())
        with served(tree) as s:
            status, text = request(_started(s).port, "POST", "/regenerate", {"page": "goals"})
            if not (status == 404 and _first(text).startswith("not installed:")):
                raise NotRun(f"the server does not read {REGISTRATION}: POST /regenerate goals under a good "
                             f"registration answered {status}, not the 404 — no registration exists in this server")
            (tree / REGISTRATION).write_text(json.dumps({"runner": v}) + "\n")
            status_rc = run_child(tree, [SERVER, "--status"], s.port, timeout=30)[0]
            stop_rc = run_child(tree, [SERVER, "--stop"], s.port, timeout=30)[0]
            deadline = time.monotonic() + 5
            while socket_answers(s.port) and time.monotonic() < deadline:
                time.sleep(0.1)
            obs.append({"variant": v, "status_rc": status_rc, "stop_rc": stop_rc, "closed": not socket_answers(s.port)})
    return obs


def fetch_suite(ctx, name, argv, tracked=False, needs=None, drop=(), extra_files=None):
    if tracked:
        key = ("tracked", tuple(drop))
        if key not in ctx.cache:
            ctx.cache[key] = tracked_tree(ctx.src, Path(tempfile.mkdtemp(prefix=name, dir=ctx.scratch)) / "t", drop)
        tree = ctx.cache[key]
    else:
        tree = wave1_tree(ctx.src, Path(tempfile.mkdtemp(prefix=name, dir=ctx.scratch)) / "t", files=extra_files)
    if needs and not (tree / needs).is_file():
        raise NotRun(f"{needs} is absent from the tree")
    rc, out = run_child(tree, argv, timeout=240)
    return {"rc": rc, "out": out, "doc": _declared_doc(tree / argv[0])}


def _declared_doc(script: Path):
    """The docstring of the script the suite ran — the tree's own copy, read with `ast`, never executed."""
    try:
        return ast.get_docstring(ast.parse(script.read_text(encoding="utf-8")))
    except (OSError, SyntaxError, ValueError):
        return None


def closure_target(comp, flag, value, ctx):
    return closure_fetch(ctx.src, comp, flag, value)


SETS = "docs/marketplace/shipping-sets.json"
# Behaviour 2 of plan Task 6: the server ends with a load of a file of the package that the subset does not carry.
GAP_LOAD = '\nsubprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("goal-tree.py"))])\n'
SUBSET_GAP = f"{SUBSET}: gap: scripts/goal-tree.py — the package's own text reaches it, and its declaration omits it"


def subset_fetch(root: Path) -> dict:
    """`--closure <sets> <map> --subset explain-wave-1` over `root`, in process (the command is `check-shipping-sets`'s,
    never copied here). rc 2 is NOT RUN, never a gate firing (spec §6)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = _css().main(["--closure", str(root / SETS), str(root / MAP), "--subset", SUBSET], root)
    if rc == 2:
        raise NotRun(err.getvalue().strip() or "the subset closure could not run")
    return {"rc": rc, "lines": out.getvalue().splitlines()}


def fetch_subset_closed(ctx):
    return subset_fetch(ctx.src)


def fetch_subset_fires(ctx):
    """A copy of every tracked file whose server ends with `GAP_LOAD`: the gate must name the load."""
    tree = tracked_tree(ctx.src, Path(tempfile.mkdtemp(prefix="fires", dir=ctx.scratch)) / "t")
    with (tree / SERVER).open("a", encoding="utf-8") as f:
        f.write(GAP_LOAD)
    return subset_fetch(tree)


def _subset_said(obs) -> str:
    lines = obs["lines"]
    gaps = [ln for ln in lines if ": gap: " in ln]
    return f"rc {obs['rc']} — {lines[-1] if lines else 'no output'}" + (f" — {gaps[0]}" if gaps else "")


# The run also prints its `unresolved:` lines and hand-off tally (PR #673 r1, Codex H1 = Claude L1: the same lines
# as the whole-package `--closure`). They are not gaps in either mode, so the rules read the gap lines and the last.
def _gap_lines(lines) -> list:
    return [ln for ln in lines if ": gap: " in ln]


def subset_closed_rule(obs):
    lines = obs["lines"]
    return obs["rc"] == 0 and lines[-1:] == ["0 gaps"] and not _gap_lines(lines), _subset_said(obs)


def subset_fires_rule(obs):
    """rc 1 with exactly the one gap line and `1 gaps` last. An rc 1 with no `gap:` line (a refusal) is NOT MET."""
    lines = obs["lines"]
    return obs["rc"] == 1 and _gap_lines(lines) == [SUBSET_GAP] and lines[-1:] == ["1 gaps"], _subset_said(obs)


def _expect(ids: str) -> str:
    return ",".join(sorted(ids.split(",")))


FOUR_KEYS = {"backlog-table", "features", "goal-tree", "goals"}
TARGETS: list = [
    Target("closure-skill", functools.partial(closure_target, "skill-explain-topic", "--subset", SUBSET),
           closure_rule("skill-explain-topic: 8 components, 4.25 h next-project, 19.75 h public")),
    Target("closure-server", functools.partial(closure_target, "explainer-serve", "--expect", _expect(
        "explainer-serve,ask-answerer,fixture-git,page-chrome,page-markup,brief-compose")),
        closure_rule("explainer-serve: 6 components, 3.25 h next-project")),
    Target("closure-generator", functools.partial(closure_target, "gen-features-page", "--expect", _expect(
        "gen-features-page,brief-compose,check-anchors,check-docs,check-features,fixture-git,gen-backlog-page,"
        "page-chrome,page-markup")),
        closure_rule("gen-features-page: 9 components, 6.25 h next-project", forbid="hook-regen-features-page")),
    Target("closure-brief-compose", functools.partial(closure_target, "brief-compose", "--expect", _expect(
        "brief-compose,page-chrome,fixture-git")), closure_rule("brief-compose: 3 components, 1.5 h next-project")),
    Target("closure-runner", functools.partial(closure_target, "regen-pages", "--expect", _expect(
        "agent-watchdog,ask-answerer,brief-compose,check-anchors,check-dashboard-entry,check-docs,check-features,"
        "check-goal-status,explainer-serve,fixture-git,gen-backlog-page,gen-features-page,gen-goals-page,"
        "gen-work-lines,goal-tree,page-chrome,page-markup,regen-pages,session-state")),
        closure_rule("regen-pages: 19 components, 14.25 h next-project")),
    Target("get-root", fetch_get_root, get_root_rule),
    Target("refresh-no-registration", functools.partial(fetch_refresh, name="no-reg", body={"page": "goals"}),
           no_registration_rule),
    Target("refresh-generator-absent", functools.partial(fetch_refresh, name="absent", body={"page": "goals"},
                                                         registered=True), generator_absent_rule),
    Target("refresh-unknown-key", functools.partial(fetch_refresh, name="unknown", body={"page": "../x"},
                                                    registered=True), legal_set_rule({"goals"})),
    Target("refresh-everything-present", functools.partial(fetch_refresh, name="present", body={"page": "../x"},
                                                           tracked=True), legal_set_rule(FOUR_KEYS)),
    Target("bad-registration-refuses-start", fetch_refuses_start, refuses_start_rule),
    Target("stop-under-bad-registration", fetch_stop_under_bad, stop_rule),
    Target("generator-suite-without-hook", functools.partial(
        fetch_suite, name="gen", argv=["scripts/gen-features-page.py", "--self-test"], tracked=True, drop=(HOOK,)),
        suite_passes_rule),
    Target("hook-suite-without-hook", functools.partial(
        fetch_suite, name="hook", argv=["scripts/check-regen-features-hook.py", "--self-test"], tracked=True,
        drop=(HOOK,), needs="scripts/check-regen-features-hook.py"), hook_suite_rule),
    Target("server-suite-wave1-only", functools.partial(fetch_suite, name="srv", argv=[SERVER, "--self-test"]),
           wave1_suite_rule),
    Target("subset-gate-closed", fetch_subset_closed, subset_closed_rule),
    Target("subset-gate-fires", fetch_subset_fires, subset_fires_rule),
    Target("page-root-per-project", fetch_page_root, page_root_rule),
]


def _ids(arg: str) -> set:
    return {i for i in arg.split(",") if i}


def run(argv, root: Path, targets) -> int:
    opts: dict = {}
    rest = list(argv)
    while rest:
        if len(rest) < 2 or rest[0] not in ("--require", "--only") or rest[0] in opts:
            print(__doc__.strip().splitlines()[-1].strip(), file=sys.stderr)
            return 2
        opts[rest[0]], rest = rest[1], rest[2:]
    ids = [t.id for t in targets]
    require = set(ids) if opts.get("--require") == "all" else _ids(opts.get("--require", ""))
    only = _ids(opts["--only"]) if "--only" in opts else None
    unknown = sorted((require | (only or set())) - set(ids))
    if unknown:
        print(f"CANNOT RUN: no target named {', '.join(unknown)} (the targets are {', '.join(ids)})", file=sys.stderr)
        return 2
    counts = {"met": 0, "not met": 0, "not run": 0}
    req_not_run = req_not_met = unreq_met = False
    scratch = Path(tempfile.mkdtemp(prefix="explain-wave1-run-")).resolve()
    try:
        ctx = Ctx(root, scratch)
        for t in targets:
            if only is not None and t.id not in only:
                if t.id in require:
                    print(f"NOT RUN: {t.id} — left out by --only")
                    counts["not run"] += 1
                    req_not_run = True
                continue
            try:
                obs = t.fetch(ctx)
            except NotRun as e:
                ok, text = None, str(e)
            except Exception as e:      # a fetch that crashes is NOT RUN, never MET
                ok, text = None, f"the fetch raised {type(e).__name__}: {e}"
            else:
                ok, text = t.rule(obs)
            if ok is None:
                print(f"NOT RUN: {t.id} — {text}")
                counts["not run"] += 1
                req_not_run |= t.id in require
            elif ok:
                counts["met"] += 1
                if t.id in require:
                    print(f"MET: {t.id} — {text}")
                else:
                    print(f"MET: {t.id} — {text} — add it to --require")
                    unreq_met = True
            else:
                print(f"NOT MET: {t.id} — {text}")
                counts["not met"] += 1
                req_not_met |= t.id in require
            sys.stdout.flush()
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    print(f"{counts['met']} met, {counts['not met']} not met, {counts['not run']} not run")
    return 2 if req_not_run else 1 if (req_not_met or unreq_met) else 0


def main(argv=None, root: Path = REPO, targets=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--self-test"]:
        return _self_test()
    if argv[:1] == ["--run"]:
        return run(argv[1:], root, TARGETS if targets is None else targets)
    print(__doc__.strip(), file=sys.stderr)
    return 2


# ---------------------------------------------------------------------------------------------------------- self-test

# The stand-in server the fetch cases run (plan Task 1: "a fixture source tree whose scripts/explainer-serve.py is a
# small stand-in the suite writes"). It behaves as the wave-1 server is planned to: it reads the registration at
# start, refuses a bad one, and answers the three Refresh states. Its `TODAY = True` variant answers as today's
# server does (no registration read, the four keys, a 500), so each fetch is driven at two observations.
STANDIN_SERVER = r'''#!/usr/bin/env python3
"""The stand-in server.

    python3 scripts/explainer-serve.py --self-test  # 2 cases
"""
import http.server, json, os, pathlib, signal, socket, subprocess, sys, time
TREE = pathlib.Path(__file__).resolve().parent.parent
PORT = int(os.environ.get("EXPLAINER_SERVE_PORT") or 0)
PID = TREE / f".standin-{PORT}.pid"
TODAY = False
RUNS_RUNNER = False               # a defect variant: a Refresh starts the registered runner (target 7's FAILS IF)
STOP_READS_REGISTRATION = False   # a defect variant: --stop refuses under a bad registration (target 10's FAILS IF)
FOUR = ["backlog-table", "features", "goal-tree", "goals"]


def registration():
    p = TREE / "scripts" / "explainer-pages.json"
    if TODAY or not p.exists():
        return None
    runner = json.loads(p.read_text()).get("runner", "")
    src = TREE / "scripts" / runner
    if not src.is_file() or "EXPLAINER_PAGE_RUNNER = True" not in src.read_text():
        raise ValueError(f"scripts/explainer-pages.json names {runner!r}, which is no page runner")
    return {"goals": "gen-goals-page.py"}


def serve(table):
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def answer(self, code, text):
            b = text.encode()
            self.send_response(code)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            if TODAY:
                self.connection.close()
                return
            root = pathlib.Path(os.environ.get("EXPLAINER_SERVE_ROOT") or TREE)
            rows = "".join(f'<li><a href="/{p.name}">{p.name}</a></li>' for p in sorted(root.glob("*.html")))
            self.answer(200, f"<title>Explainers</title><h1>Explainers</h1><ul>{rows}</ul>")

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            page = json.loads(self.rfile.read(n) or b"{}").get("page")
            legal = FOUR if TODAY else sorted(table or {})
            if not TODAY and table is None:
                return self.answer(400, "no page runner is registered — nothing is rebuildable in this install.")
            if page not in legal:
                return self.answer(400, f"unknown page {page!r}. Rebuildable pages are: {', '.join(legal)}.")
            if TODAY:
                return self.answer(500, "regen-pages.py exited 2. NOT REBUILT.")
            if RUNS_RUNNER:
                subprocess.run([sys.executable, str(TREE / "scripts" / json.loads((TREE / "scripts" / "explainer-pages.json").read_text())["runner"])], cwd=TREE)
            if not (TREE / "scripts" / table[page]).is_file():
                return self.answer(404, f"not installed: {page} — NOT REBUILT.\n")
            return self.answer(200, "rebuilt")
    http.server.HTTPServer(("127.0.0.1", PORT), H).serve_forever()


def up():
    try:
        socket.create_connection(("127.0.0.1", PORT), timeout=0.5).close()
        return True
    except OSError:
        return False


arg = sys.argv[1:]
if arg == ["--self-test"]:
    if (TREE / "standin-silent").exists():      # a suite that exits 0 having run nothing (r1 Codex C1)
        sys.exit(0)
    if (TREE / "standin-skip").exists():        # a suite that skips a case and tallies the rest (r2 Codex)
        print("SKIPPED: a stand-in case\n1/1 self-test cases passed")
        sys.exit(0)
    fail = (TREE / "standin-fail").exists()
    print("[FAIL] a stand-in case" if fail else "2/2 self-test cases passed")
    sys.exit(1 if fail else 0)
if arg == ["--serve"]:
    serve(json.loads(os.environ["STANDIN_TABLE"]))
if arg == ["--status"]:
    sys.exit(0 if up() else 1)
if arg == ["--stop"]:
    if STOP_READS_REGISTRATION:
        try:
            registration()
        except ValueError as e:
            print(f"FAIL: {e}", file=sys.stderr)
            sys.exit(2)
    if PID.exists():
        try:
            os.kill(int(PID.read_text()), signal.SIGTERM)
        except OSError:
            pass
        PID.unlink()
    print("stopped")
    sys.exit(0)
try:
    table = registration()
except ValueError as e:
    print(f"FAIL: {e}", file=sys.stderr)
    sys.exit(2)
p = subprocess.Popen([sys.executable, __file__, "--serve"], start_new_session=True, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     env={**os.environ, "STANDIN_TABLE": json.dumps(table)})
PID.write_text(str(p.pid))
for _ in range(100):
    if up():
        print(f"serving {TREE} on http://127.0.0.1:{PORT}  (pid {p.pid})")
        sys.exit(0)
    time.sleep(0.05)
print("FAIL: the stand-in did not come up", file=sys.stderr)
sys.exit(1)
'''


# The stand-in page runner a registration names (plan Task 1, target 7): it declares itself a runner, names one
# page whose generator is absent, and leaves a mark at the tree root if it is ever run.
STANDIN_RUNNER = """#!/usr/bin/env python3
import pathlib
EXPLAINER_PAGE_RUNNER = True
REGENERABLE = {"goals": "gen-goals-page.py"}
PAGE_SOURCES = {"goals": []}
REGEN_TIMEOUTS = {}
if __name__ == "__main__":
    (pathlib.Path(__file__).resolve().parent.parent / "runner-started").write_text("started\\n")
"""

def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: it builds git repositories (backlog #373)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    global port_finder
    ok = fail = 0

    def case(name, got_fn, want):
        nonlocal ok, fail
        try:
            got = got_fn()
        except Exception as e:      # a crash is a red case, named, never a pass
            got = f"RAISED {type(e).__name__}: {e}"
        if got == want:
            ok += 1
        else:
            fail += 1
            print(f"[FAIL] {name}: got {got!r} want {want!r}")

    def met(rule, yes, no):
        """A rule at a met and a not-met observation, in ONE case (plan Task 1)."""
        return rule(yes)[0], rule(no)[0]

    def _raises(fn):
        """The exception `fn` raises, or None."""
        try:
            fn()
        except Exception as e:
            return e
        return None

    # --- the rules, each at two observations --------------------------------------------------------------------
    s1 = "skill-explain-topic: 8 components, 4.25 h next-project, 19.75 h public"
    today1 = {"rc": 1, "lines": [f"outside: c{i}" for i in range(14)]
              + ["skill-explain-topic: 22 components, 15.75 h next-project, 78.25 h public"]}
    case("closure: rc 0 with the summary is MET; today's rc 1 with 14 outside: lines is NOT MET",
         lambda: met(closure_rule(s1), {"rc": 0, "lines": [s1]}, today1), (True, False))
    case("closure: an rc 0 whose summary names other figures is NOT MET (the summary is read, not only the rc)",
         lambda: met(closure_rule("x: 3 components, 1.5 h next-project"),
                     {"rc": 0, "lines": ["x: 3 components, 1.5 h next-project, 8.5 h public"]},
                     {"rc": 0, "lines": ["x: 3 components, 1.5 h next-project-ish"]}), (True, False))
    case("closure: a summary prefix matches only at a field boundary (3 components is not 30 components)",
         lambda: closure_rule("x: 3 components")({"rc": 0, "lines": ["x: 30 components, 1 h next-project"]})[0],
         False)
    case("closure: a forbidden component on any line is NOT MET even at rc 0",
         lambda: met(closure_rule("g: 9 components, 6.25 h next-project", forbid="hook-regen-features-page"),
                     {"rc": 0, "lines": ["g: 9 components, 6.25 h next-project, 1 h public"]},
                     {"rc": 0, "lines": ["note: hook-regen-features-page", "g: 9 components, 6.25 h next-project"]}),
         (True, False))
    case("closure: the observation text names the rc, the outside count and the summary",
         lambda: closure_rule(s1)(today1)[1],
         "rc 1, 14 outside, 0 missing — skill-explain-topic: 22 components, 15.75 h next-project, 78.25 h public")
    case("closure: up to three outside ids are named in the text",
         lambda: closure_rule("r: 19 components")({"rc": 1, "lines": ["outside: hook-regen-features-page",
                                                                       "r: 20 components, 14.75 h next-project"]})[1],
         "rc 1, 1 outside (hook-regen-features-page), 0 missing — r: 20 components, 14.75 h next-project")
    listed = f'<h1>Explainers</h1><ul><li><a href="/{SEED_PAGE}">{SEED_PAGE}</a></li></ul>'
    case("get-root: 200 with the page list naming the seeded page is MET; no HTTP response is NOT MET",
         lambda: met(get_root_rule, {"status": 200, "text": listed},
                     {"status": None, "text": "no HTTP response: closed"}), (True, False))
    case("get-root: a 200 that is not the page list is NOT MET",
         lambda: (get_root_rule({"status": 200, "text": f'<h1>Something</h1><a href="/{SEED_PAGE}">'})[0],
                  get_root_rule({"status": None, "text": "no HTTP response"})[0]), (False, False))
    case("get-root: r1 Codex C2 — a 200 with the heading and NO page list is NOT MET, and the text says so",
         lambda: (lambda r: (r[0], r[1].endswith("is NOT listed")))(
             get_root_rule({"status": 200, "text": "<h1>Explainers</h1><ul></ul>"})), (False, True))
    case("refresh-no-registration: a 400 naming no runner is MET; today's 500 is NOT MET",
         lambda: met(no_registration_rule,
                     {"status": 400, "text": "no page runner is registered — nothing is rebuildable in this install."},
                     {"status": 500, "text": "regen-pages.py exited 2. NOT REBUILT."}), (True, False))
    case("refresh-no-registration: a 400 with another body is NOT MET",
         lambda: (no_registration_rule({"status": 400, "text": "unknown page 'goals'."})[0],
                  no_registration_rule({"status": 500, "text": "no page runner is registered"})[0]), (False, False))
    gone = {"status": 404, "text": NOT_INSTALLED + "\n", "runner_started": False}
    case("refresh-generator-absent: the 404 with the exact first line and no runner start is MET; a 500 is NOT MET",
         lambda: met(generator_absent_rule, gone, {"status": 500, "text": "x", "runner_started": False}), (True, False))
    case("refresh-generator-absent: a 400 carrying the exact first line is NOT MET (the status is 404, not 4xx)",
         lambda: generator_absent_rule({**gone, "status": 400})[0], False)
    case("refresh-generator-absent: the line NOT first is NOT MET (first line equals, not contains)",
         lambda: generator_absent_rule({**gone, "text": "note\n" + NOT_INSTALLED})[0], False)
    case("refresh-generator-absent: a first line that only begins with the expected text is NOT MET",
         lambda: generator_absent_rule({**gone, "text": NOT_INSTALLED + " (and more)"})[0], False)
    case("refresh-generator-absent: the runner having started is NOT MET",
         lambda: generator_absent_rule({**gone, "runner_started": True})[0], False)
    one = {"status": 400, "text": "unknown page '../x'. Rebuildable pages are: goals."}
    four = {"status": 400, "text": "unknown page '../x'. Rebuildable pages are: backlog-table, features, goal-tree, "
                                   "goals."}
    case("refresh-unknown-key: a 400 naming exactly the registered table is MET; today's four keys are NOT MET",
         lambda: met(legal_set_rule({"goals"}), one, four), (True, False))
    case("refresh-everything-present: a 400 naming exactly the four live keys is MET; one key is NOT MET",
         lambda: met(legal_set_rule({"backlog-table", "features", "goal-tree", "goals"}), four, one), (True, False))
    case("legal set: a 200 that names the set is NOT MET (the status is read)",
         lambda: legal_set_rule({"goals"})({**one, "status": 200})[0], False)
    case("legal set: a 400 naming no set is NOT MET",
         lambda: legal_set_rule({"goals"})({"status": 400, "text": "bad request"})[0], False)
    refused = [{"variant": "brief-compose.py", "rc": 2, "out": "FAIL: scripts/explainer-pages.json names x"},
               {"variant": "gone.py", "rc": 2, "out": "FAIL: scripts/explainer-pages.json names gone.py"}]
    case("bad-registration-refuses-start: rc 2 with a FAIL: line naming the file, in each run, is MET; today's start "
         "is NOT MET",
         lambda: met(refuses_start_rule, refused, [{**r, "rc": 0, "out": "serving /x"} for r in refused]),
         (True, False))
    case("bad-registration-refuses-start and stop-under-bad-registration: no run at all is NOT MET (r1 N3)",
         lambda: (refuses_start_rule([])[0], stop_rule([])[0]), (False, False))
    case("bad-registration-refuses-start: ONE run that starts is NOT MET",
         lambda: refuses_start_rule([refused[0], {**refused[1], "rc": 0}])[0], False)
    case("bad-registration-refuses-start: a FAIL: line that does not name the file is NOT MET",
         lambda: refuses_start_rule([refused[0], {**refused[1], "out": "FAIL: bad"}])[0], False)
    case("bad-registration-refuses-start: the name anywhere but on a FAIL: line is NOT MET",
         lambda: refuses_start_rule([refused[0], {**refused[1], "out": "note scripts/explainer-pages.json\n"
                                                                          "Traceback"}])[0], False)
    stopped = [{"variant": v, "status_rc": 0, "stop_rc": 0, "closed": True} for v in ("brief-compose.py", "gone.py")]
    case("stop-under-bad-registration: --status 0, --stop 0 and the port closed in EACH run is MET; a refused "
         "--stop is NOT MET",
         lambda: met(stop_rule, stopped, [stopped[0], {**stopped[1], "stop_rc": 2}]), (True, False))
    case("stop-under-bad-registration: a port still answering after --stop is NOT MET",
         lambda: stop_rule([{**stopped[0], "closed": False}, stopped[1]])[0], False)
    case("stop-under-bad-registration: a --status that refuses is NOT MET",
         lambda: stop_rule([stopped[0], {**stopped[1], "status_rc": 2}])[0], False)
    case("generator-suite-without-hook: rc 0 is MET; rc 1 is NOT MET",
         lambda: met(suite_passes_rule, {"rc": 0, "out": "66/66 self-test cases passed"},
                     {"rc": 1, "out": "[FAIL] a\n62/66 self-test cases passed"}), (True, False))
    case("hook-suite-without-hook: rc 1 with exactly four [FAIL] lines is MET; rc 0 is NOT MET",
         lambda: met(hook_suite_rule, {"rc": 1, "out": "[FAIL] a\n[FAIL] b\n[FAIL] c\n[FAIL] d\n\n0/4 self-test cases passed"},
                     {"rc": 0, "out": "4/4 self-test cases passed"}), (True, False))
    case("hook-suite-without-hook: rc 1 with three [FAIL] lines is NOT MET",
         lambda: (hook_suite_rule({"rc": 1, "out": "[FAIL] a\n[FAIL] b\n[FAIL] c"})[0],
                  hook_suite_rule({"rc": 0, "out": "[FAIL] a\n[FAIL] b\n[FAIL] c\n[FAIL] d"})[0],
                  # Four red lines above a tally that is not 0/4: two of them were printed by cases that passed.
                  hook_suite_rule({"rc": 1, "out": "[FAIL] a\n[FAIL] b\n[FAIL] c\n[FAIL] d\n\n2/4 self-test cases passed"})[0]),
         (False, False, False))
    def decl(n):
        """A docstring declaring `n` cases, in the form `check-selftest-counts.py` pins."""
        return f"The server.\n\n    python3 {SERVER} --self-test  # {n} cases\n"

    case("server-suite-wave1-only: rc 0 with every case run is MET; today's rc 1 with a traceback is NOT MET",
         lambda: met(wave1_suite_rule, {"rc": 0, "out": "71/71 self-test cases passed", "doc": decl(71)},
                     {"rc": 1, "out": "Traceback (most recent call last):\nFileNotFoundError: regen-pages.py"}),
         (True, False))
    case("server-suite-wave1-only: rc 0 with a NOT RUN: line is NOT MET (every case must run)",
         lambda: wave1_suite_rule({"rc": 0, "out": "NOT RUN: a case\n70/70 self-test cases passed",
                                   "doc": decl(70)})[0], False)
    case("server-suite-wave1-only: r1 Codex C1 — rc 0 with no tally, a tally short of its total, a 0/0 tally or a "
         "tally not on the last line is NOT MET; the real server's `self-test: N/N passed` is MET",
         lambda: [wave1_suite_rule({"rc": 0, "out": o, "doc": decl(n)})[0] for n, o in
                  ((4, ""), (4, "3/4 self-test cases passed"), (0, "0/0 self-test cases passed"),
                   (4, "4/4 self-test cases passed\nlater output"), (391, "  self-test: 391/391 passed\n"))],
         [False, False, False, False, True])
    case("server-suite-wave1-only: r2 Codex — a SKIP line is NOT MET, both under a reduced tally and under a tally "
         "equal to the declared count",
         lambda: (wave1_suite_rule({"rc": 0, "out": "SKIPPED: a case\n342/342 self-test cases passed",
                                    "doc": decl(343)})[0],
                  wave1_suite_rule({"rc": 0, "out": "SKIPPED: a case\nself-test: 343/343 passed",
                                    "doc": decl(343)})[0]), (False, False))
    case("server-suite-wave1-only: r2 Codex — a full-looking tally BELOW the pinned count is NOT MET; the pinned "
         "count is MET",
         lambda: met(wave1_suite_rule, {"rc": 0, "out": "self-test: 343/343 passed", "doc": decl(343)},
                     {"rc": 0, "out": "self-test: 342/342 passed", "doc": decl(343)}), (True, False))
    case("server-suite-wave1-only: r2 Codex — a nothing-ran suite is NOT MET: no output, or a 0/0 tally, against "
         "the pinned count",
         lambda: (wave1_suite_rule({"rc": 0, "out": "", "doc": decl(343)})[0],
                  wave1_suite_rule({"rc": 0, "out": "self-test: 0/0 passed", "doc": decl(343)})[0]),
         (False, False))
    case("server-suite-wave1-only: r2 Codex — a script that declares no count is NOT MET (there is no pin to meet)",
         lambda: wave1_suite_rule({"rc": 0, "out": "self-test: 343/343 passed", "doc": "no declaration"})[0],
         False)
    case("server-suite-wave1-only: the pin applies — explainer-serve.py is in check-selftest-counts.py's POPULATION "
         "(an independent literal; that script proves the declaration against this repository's run)",
         lambda: "explainer-serve.py" in _selftest_counts_population(), True)
    case("server-suite-wave1-only: rc 0 with a [FAIL] line or a traceback is NOT MET",
         lambda: (wave1_suite_rule({"rc": 0, "out": "[FAIL] x"})[0],
                  wave1_suite_rule({"rc": 0, "out": "Traceback (most recent call last):"})[0]), (False, False))
    full = "self-test: 343/343 passed"
    case("server-suite-wave1-only: r3 N1 — a [FAIL] line above a full, correct tally is NOT MET (the refusal is the "
         "only reason; the same tally alone is MET)",
         lambda: met(wave1_suite_rule, {"rc": 0, "out": full, "doc": decl(343)},
                     {"rc": 0, "out": "  [FAIL] x\n" + full, "doc": decl(343)}), (True, False))
    case("server-suite-wave1-only: r3 N1 — a traceback above a full, correct tally is NOT MET (the refusal is the "
         "only reason; the same tally alone is MET)",
         lambda: met(wave1_suite_rule, {"rc": 0, "out": full, "doc": decl(343)},
                     {"rc": 0, "out": "Traceback (most recent call last):\nKeyError: x\n" + full,
                      "doc": decl(343)}), (True, False))
    case("server-suite-wave1-only: r3 N2 — the refusals are case-insensitive: `skipped:`, `Not run:`, `[fail]` and "
         "`TRACEBACK` above a full, correct tally are each NOT MET",
         lambda: [wave1_suite_rule({"rc": 0, "out": w + "\n" + full, "doc": decl(343)})[0]
                  for w in ("skipped: a case", "Not run: a case", "[fail] x", "TRACEBACK (most recent call last):")],
         [False, False, False, False])
    case("_borrowed: r3 N3 — a check-plan-code without count_drift is a NAMED refusal (re-point the borrow); one "
         "with it is borrowed as is",
         lambda: (lambda bad: (type(bad).__name__, "count_drift" in str(bad) and "Re-point" in str(bad)))(
                      _raises(lambda: _borrowed(types.SimpleNamespace())))
                 + (_borrowed(types.SimpleNamespace(count_drift=len)) is len,),
         ("ImportError", True, True))

    # --- the targets, by an independent literal (the identity case) ---------------------------------------------
    case("the targets are the fifteen of plan Task 1, the two subset gates of Task 6 and target 16 of Task 10 "
         "(page-root-per-project)",
         lambda: sorted(t.id for t in TARGETS),
         sorted(["closure-skill", "closure-server", "closure-generator", "closure-brief-compose", "closure-runner",
                 "get-root", "refresh-no-registration", "refresh-generator-absent", "refresh-unknown-key",
                 "refresh-everything-present", "bad-registration-refuses-start", "stop-under-bad-registration",
                 "generator-suite-without-hook", "hook-suite-without-hook", "server-suite-wave1-only",
                 "subset-gate-closed", "subset-gate-fires", "page-root-per-project"]))
    # The subset gates' rules (plan Task 6), each at two observations, with an INDEPENDENT literal of the gap line.
    gap_line = ("explain-wave-1: gap: scripts/goal-tree.py — the package's own text reaches it, and its declaration "
                "omits it")
    case("subset-gate-closed: rc 0 and only `0 gaps` is MET; rc 1 with a gap is NOT MET",
         lambda: met(subset_closed_rule, {"rc": 0, "lines": ["0 gaps"]}, {"rc": 1, "lines": [gap_line, "1 gaps"]}),
         (True, False))
    case("subset-gate-closed: an rc 0 whose last line is not `0 gaps` is NOT MET (the line is read, not only the rc)",
         lambda: subset_closed_rule({"rc": 0, "lines": ["1 gaps"]})[0], False)
    case("subset-gate-fires: rc 1 with exactly the gap line and `1 gaps` is MET; behaviour 6 — an rc 1 with no "
         "`gap:` line (a refusal) is NOT MET",
         lambda: met(subset_fires_rule, {"rc": 1, "lines": [gap_line, "1 gaps"]},
                     {"rc": 1, "lines": ["REFUSED: comprehensibility: component 'x' declares expected_count 2"]}),
         (True, False))
    case("subset-gate-fires: a gap for another file, a second gap, or rc 0 is NOT MET",
         lambda: [subset_fires_rule(o)[0] for o in (
             {"rc": 1, "lines": [gap_line.replace("goal-tree", "session-state"), "1 gaps"]},
             {"rc": 1, "lines": [gap_line, gap_line.replace("goal-tree", "session-state"), "2 gaps"]},
             {"rc": 0, "lines": [gap_line, "1 gaps"]})], [False, False, False])
    unres = ("explain-wave-1: unresolved: scripts/explainer-serve.py:7 — a load this reader did not resolve to a file "
             "in the tree: listed, not checked")
    case("subset rules: the `unresolved:` lines and the hand-off tally beside the gaps change neither rule "
         "(PR #673 r1 H1: the subset run prints them, as the whole-package run does)",
         lambda: (subset_closed_rule({"rc": 0, "lines": [unres, "explain-wave-1: 1 cwd-relative hand-off(s), 0 "
                                                          "external read(s)", "0 gaps"]})[0],
                  subset_fires_rule({"rc": 1, "lines": [gap_line, unres, "1 gaps"]})[0],
                  subset_closed_rule({"rc": 0, "lines": [gap_line, "0 gaps"]})[0],
                  subset_fires_rule({"rc": 1, "lines": [unres, "1 gaps"]})[0]),
         (True, True, False, False))
    case("subset rules: the observation text names the rc, the last line and the first gap",
         lambda: subset_fires_rule({"rc": 1, "lines": [gap_line, "1 gaps"]})[1], f"rc 1 — 1 gaps — {gap_line}")

    # --- target 16 (plan Task 10): the page root is per project ---------------------------------------------------
    _root_ok = {"rc": 0, "out": "", "pages": ["2026-01-02-brief-first-page.html"], "status": 200,
                "text": '<div id="tray"><textarea id="qbox"></textarea></div>', "home_explainers": False,
                "edges": {"scripts/brief-compose.py"}, "names_bootstrap": False, "root_before": False}
    case("page-root-per-project: one page under the root, served 200 with id=qbox, no <HOME>/explainers and a contract "
         "that neither runs nor names the bootstrap is MET",
         lambda: page_root_rule(_root_ok)[0], True)
    case("page-root-per-project: each defect alone is NOT MET — a refused compose, no page, two pages, a GET that is "
         "not 200, a page with no tray, a <HOME>/explainers that exists, a contract that runs the bootstrap, a "
         "contract that names it, a page root that existed BEFORE the compose (S6 r1)",
         lambda: [page_root_rule({**_root_ok, **d})[0] for d in (
             {"rc": 1, "out": "brief-compose: no page in x contains an Ask tray"}, {"pages": []},
             {"pages": ["a-first-page.html", "b-first-page.html"]}, {"status": 404}, {"text": "<p>no tray</p>"},
             {"home_explainers": True}, {"edges": {BOOTSTRAP}}, {"names_bootstrap": True}, {"root_before": True})],
         [False] * 9)
    case("page-root-per-project: the sentence names the page count, the GET, <HOME>/explainers and the bootstrap",
         lambda: page_root_rule({**_root_ok, "home_explainers": True, "edges": {BOOTSTRAP}})[1],
         "compose rc 0, 1 page(s) under docs/explainers, GET answered 200 with id=qbox, <HOME>/explainers EXISTS, "
         "the contract executes scripts/bootstrap-explainers.sh")
    by_id = {t.id: t for t in TARGETS}
    case("closure-runner expects Task 3 Step 3's literal 20 minus hook-regen-features-page",
         lambda: by_id["closure-runner"].fetch.args[2].split(","),
         sorted(set("agent-watchdog,ask-answerer,brief-compose,check-anchors,check-dashboard-entry,check-docs,"
                    "check-features,check-goal-status,explainer-serve,fixture-git,gen-backlog-page,gen-features-page,"
                    "gen-goals-page,gen-work-lines,goal-tree,hook-regen-features-page,page-chrome,page-markup,"
                    "regen-pages,session-state".split(",")) - {"hook-regen-features-page"}))

    # --- the fetches, over a fixture source tree with the stand-in server ----------------------------------------
    work = Path(tempfile.mkdtemp(prefix="explain-wave1-")).resolve()

    def src_tree(today=False, defects=()) -> Path:
        r = Path(tempfile.mkdtemp(prefix="src-", dir=work))
        comp = lambda cid, f: {"id": cid, "effort": 3, "roles": ["entry-point"], "phase": "1",  # noqa: E731
                               "package": "comprehensibility", "files": [f]}
        files = {
            MAP: json.dumps({"measured_at": "x", "packages": {"comprehensibility": {"channel": "plugin"}},
                             "components": [comp("explainer-serve", SERVER), comp("brief-compose",
                                                                                 "scripts/brief-compose.py"),
                                            comp("other", "scripts/other.py")],
                             "subsets": {SUBSET: {"package": "comprehensibility",
                                                  "components": ["explainer-serve", "brief-compose"]}}}),
            "docs/marketplace/inventory.json": json.dumps({"rows": [
                {"id": i, "cost": {"next_project_hours": 1, "public_bar_hours": 2}}
                for i in ("explainer-serve", "brief-compose", "other")]}),
            SERVER: functools.reduce(lambda t, k: t.replace(f"\n{k} = False", f"\n{k} = True"),
                                     (("TODAY",) if today else ()) + tuple(defects), STANDIN_SERVER),
            "scripts/brief-compose.py": "print('brief')\n",
            "scripts/other.py": "print('other')\n",
            HOOK: "#!/bin/sh\n",
        }
        for rel, text in files.items():
            (r / rel).parent.mkdir(parents=True, exist_ok=True)
            (r / rel).write_text(text)
        for argv in (["git", "init", "-q"], ["git", "add", "-A"],
                     ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "src"]):
            subprocess.run(argv, cwd=r, capture_output=True, check=True)
        return r

    src, src_today = src_tree(), src_tree(today=True)
    ctx = lambda s: Ctx(s, Path(tempfile.mkdtemp(prefix="ctx-", dir=work)))  # noqa: E731
    try:
        case("wave1_tree: the subset's files (read from the map), plus extra, minus drop, committed",
             lambda: (lambda t: (sorted(str(p.relative_to(t)) for p in t.rglob("*") if p.is_file()
                                        and ".git" not in p.relative_to(t).parts),
                                 subprocess.run(["git", "-C", str(t), "log", "--oneline"], capture_output=True,
                                                text=True).stdout.count("\n")))(
                 wave1_tree(src, work / "w1", extra=("scripts/other.py",), drop=("scripts/brief-compose.py",),
                            files={"scripts/explainer-pages.json": "{}"})),
             (["scripts/explainer-pages.json", "scripts/explainer-serve.py", "scripts/other.py"], 1))
        case("wave1_tree: a subset the map does not declare is NOT RUN",
             lambda: (lambda s: (s / MAP).write_text(json.dumps({**json.loads((s / MAP).read_text()), "subsets": {}}))
                      and wave1_tree(s, work / "w1b"))(src_tree()), "RAISED NotRun: the map "
             f"docs/marketplace/components.json declares no subset {SUBSET!r}")
        listing = lambda t: sorted(str(p.relative_to(t)) for p in t.rglob("*")  # noqa: E731
                                   if p.is_file() and ".git" not in p.relative_to(t).parts)
        case("tracked_tree: every tracked file of the source, minus drop (and with no drop, the hook too)",
             lambda: (listing(tracked_tree(src, work / "tt", drop=(HOOK,))),
                      HOOK in listing(tracked_tree(src_today, work / "tt2"))),
             (sorted([MAP, "docs/marketplace/inventory.json", SERVER, "scripts/brief-compose.py", "scripts/other.py"]),
              True))
        case("closure_fetch: the command's rc and stdout lines, at equality and at a difference, by --expect and "
             "by --subset",
             lambda: (closure_fetch(src, "explainer-serve", "--expect", "explainer-serve"),
                      closure_fetch(src_today, "explainer-serve", "--expect", "explainer-serve,other"),
                      closure_fetch(src, "explainer-serve", "--subset", SUBSET)),
             ({"rc": 0, "lines": ["explainer-serve: 1 components, 1 h next-project, 2 h public"]},
              {"rc": 1, "lines": ["missing: other", "explainer-serve: 1 components, 1 h next-project, 2 h public"]},
              {"rc": 1, "lines": ["missing: brief-compose", "explainer-serve: 1 components, 1 h next-project, 2 h public"]}))
        case("closure_fetch: a CANNOT RUN closure (an unknown component) is NOT RUN, naming why",
             lambda: closure_fetch(src, "nope", "--expect", "x"),
             "RAISED NotRun: CANNOT RUN: 'nope' is no component of " + str(src / MAP))
        case("request + served: GET / on the stand-in answers 200, and the server is gone after the block",
             lambda: (lambda t: (lambda r: (r[0], r[1][1][:21], socket_answers(r[1][0])))(
                 _serve_get(t)))(wave1_tree(src, work / "g")), (0, "<title>Explainers</ti", False))
        case("request: no HTTP response is (None, why), never a raise, for a GET and a POST with a body; "
             "socket_answers on a closed port is False",
             lambda: (request(_closed_port(), "GET", "/")[0],
                      request(_closed_port(), "POST", "/regenerate", {"page": "goals"})[0],
                      socket_answers(_closed_port())), (None, None, False))
        case("fetch_get_root: the stand-in today closes the connection: no status; the planned one answers 200 "
             "and lists the page the fetch seeded",
             lambda: (fetch_get_root(ctx(src_today))["status"],
                      (lambda o: (o["status"], f'href="/{SEED_PAGE}"' in o["text"]))(fetch_get_root(ctx(src)))),
             (None, (200, True)))
        case("fetch_page_root: a composer that writes no page is seen to — rc and no page under docs/explainers, no "
             "GET, no <HOME>/explainers, and the page root ABSENT before the compose (S6 r1); and the run happened "
             "under the tree's own HOME and root",
             lambda: (lambda o: (o["rc"], o["pages"], o["status"], o["home_explainers"], o["root_before"],
                                 page_root_rule(o)[0]))(
                 (lambda s: ((s / CONTRACT).parent.mkdir(parents=True), (s / CONTRACT).write_text(
                     "python3 scripts/brief-compose.py --content x\n"), fetch_page_root(ctx(s)))[-1])(src_tree())),
             (0, [], None, False, False, False))
        case("fetch_page_root: over a second tree whose contract runs the bootstrap, the edge and the mention are "
             "both seen, and the rule is NOT MET",
             lambda: (lambda o: (BOOTSTRAP in o["edges"], o["names_bootstrap"], page_root_rule(o)[0]))(
                 (lambda runs: ((runs / CONTRACT).parent.mkdir(parents=True), (runs / BOOTSTRAP).parent.mkdir(
                     parents=True, exist_ok=True), (runs / BOOTSTRAP).write_text("#!/bin/sh\n"),
                     (runs / CONTRACT).write_text(f"bash {BOOTSTRAP}\n"), fetch_page_root(ctx(runs)))[-1])(src_tree())),
             (True, True, False))
        case("_env: a root names <tree>/<root> with no port and is NOT created — a first compose must meet it absent "
             "(S6 r1); a port alone keeps <tree>/explainers, created for the server",
             lambda: (lambda t: ((_env(t, root="docs/explainers")["EXPLAINER_SERVE_ROOT"] == str(t / "docs/explainers"),
                                  (t / "docs/explainers").exists(), "EXPLAINER_SERVE_PORT" in _env(t, root="x")),
                                 _env(t, 5)["EXPLAINER_SERVE_ROOT"] == str(t / "explainers"), (t / "explainers").is_dir(),
                                 "EXPLAINER_SERVE_ROOT" in _env(t)))(Path(tempfile.mkdtemp(dir=work))),
             ((True, False, False), True, True, False))
        case("fetch_refresh: no registration — the planned 400, and today's 500",
             lambda: (fetch_refresh(ctx(src), "n", {"page": "goals"})["status"],
                      fetch_refresh(ctx(src_today), "n", {"page": "goals"})["status"]), (400, 500))
        case("fetch_refresh: a registration and the stand-in runner, no generator — the 404, and no runner started",
             lambda: (lambda o: (o["status"], o["text"].splitlines()[0], o["runner_started"]))(
                 fetch_refresh(ctx(src), "g", {"page": "goals"}, registered=True)),
             (404, NOT_INSTALLED, False))
        case("fetch_refresh: r1 M2 — a server that STARTS the registered runner on the 404 is seen to: the runner "
             "started, and target 7 is NOT MET",
             lambda: (lambda o: (o["status"], o["runner_started"], generator_absent_rule(o)[0]))(
                 fetch_refresh(ctx(src_tree(defects=("RUNS_RUNNER",))), "r", {"page": "goals"}, registered=True)),
             (404, True, False))
        case("fetch_refresh: an unknown key over the registration names the registered table",
             lambda: fetch_refresh(ctx(src), "u", {"page": "../x"}, registered=True)["text"],
             "unknown page '../x'. Rebuildable pages are: goals.")
        case("fetch_refresh: over a tracked tree today's stand-in names the four keys",
             lambda: fetch_refresh(ctx(src_today), "e", {"page": "../x"}, tracked=True)["text"],
             "unknown page '../x'. Rebuildable pages are: backlog-table, features, goal-tree, goals.")
        case("fetch_refuses_start: the planned server refuses both registrations (rc 2); today's starts both (rc 0)",
             lambda: ([o["rc"] for o in fetch_refuses_start(ctx(src))],
                      [o["rc"] for o in fetch_refuses_start(ctx(src_today))]), ([2, 2], [0, 0]))
        case("fetch_stop_under_bad: two runs, each --status 0, --stop 0, the port closed",
             lambda: [(o["variant"], o["status_rc"], o["stop_rc"], o["closed"]) for o in fetch_stop_under_bad(ctx(src))],
             [("brief-compose.py", 0, 0, True), ("gone.py", 0, 0, True)])
        case("fetch_stop_under_bad: r1 M1 — a --stop that refuses under a bad registration is seen to refuse in "
             "each run (so the fetch really made the registration bad), and target 10 is NOT MET",
             lambda: (lambda obs: ([(o["variant"], o["stop_rc"]) for o in obs], stop_rule(obs)[0]))(
                 fetch_stop_under_bad(ctx(src_tree(defects=("STOP_READS_REGISTRATION",))))),
             ([("brief-compose.py", 2), ("gone.py", 2)], False))
        case("fetch_stop_under_bad: a server that does not read the registration is NOT RUN (no registration exists)",
             lambda: fetch_stop_under_bad(ctx(src_today)),
             "RAISED NotRun: the server does not read scripts/explainer-pages.json: POST /regenerate goals under a "
             "good registration answered 500, not the 404 — no registration exists in this server")
        case("fetch_suite: the suite's rc and output, in a wave-1 tree; a tree with the fail marker gives rc 1",
             lambda: (fetch_suite(ctx(src), "s", [SERVER, "--self-test"])["rc"],
                      fetch_suite(ctx(src), "s2", [SERVER, "--self-test"], extra_files={"standin-fail": ""})["rc"]),
             (0, 1))
        case("fetch_suite + wave1_suite_rule: r2 Codex — a suite that SKIPS a case and tallies the rest is NOT "
             "MET; the fetch reads the declaration from the tree's own copy of the script",
             lambda: (wave1_suite_rule(fetch_suite(ctx(src), "k", [SERVER, "--self-test"],
                                                   extra_files={"standin-skip": ""}))[0],
                      _count_drift(fetch_suite(ctx(src), "k2", [SERVER, "--self-test"])["doc"], 2)), (False, None))
        case("fetch_suite + wave1_suite_rule: r1 Codex C1 — a suite that exits 0 having run nothing is NOT MET; "
             "the stand-in's own tally is MET",
             lambda: (wave1_suite_rule(fetch_suite(ctx(src), "q", [SERVER, "--self-test"],
                                                   extra_files={"standin-silent": ""}))[0],
                      wave1_suite_rule(fetch_suite(ctx(src), "q2", [SERVER, "--self-test"]))[0]), (False, True))
        case("fetch_suite: an absent script is NOT RUN, naming it",
             lambda: fetch_suite(ctx(src_today), "h", ["scripts/check-regen-features-hook.py", "--self-test"],
                                 tracked=True,
                                 needs="scripts/check-regen-features-hook.py", drop=(HOOK,)),
             "RAISED NotRun: scripts/check-regen-features-hook.py is absent from the tree")

        # --- the subset gates' fetches (plan Task 6), over a fixture source tree with a declaration ------------
        def sets_src(drop_component=None) -> Path:
            """`src_tree()` plus `scripts/goal-tree.py` (a package file outside the subset) and a declaration of the
            package; committed, so `tracked_tree` copies it."""
            r = src_tree()
            m = json.loads((r / MAP).read_text())
            m["components"].append({"id": "goal-tree", "effort": 3, "roles": ["entry-point"], "phase": "1",
                                    "package": "comprehensibility", "files": ["scripts/goal-tree.py"]})
            # A skill, because a subset with none has no root and is REFUSED (PR #673 r1, Codex M3).
            m["components"].append({"id": "skill-x", "effort": 3, "roles": ["entry-point"], "phase": "1",
                                    "package": "comprehensibility", "files": [".agents/skills/x/"]})
            m["subsets"][SUBSET]["components"].append("skill-x")
            (r / MAP).write_text(json.dumps(m))
            (r / "scripts/goal-tree.py").write_text("print('tree')\n")
            (r / ".agents/skills/x").mkdir(parents=True)
            (r / ".agents/skills/x/SKILL.md").write_text("Explain.\n")
            comps = {c["id"]: {"files": ["skills/x/SKILL.md"] if c["id"] == "skill-x" else c["files"],
                               "expected_count": 1} for c in m["components"] if c["id"] != drop_component}
            (r / SETS).write_text(json.dumps({"measured_at": "x", "packages": {"comprehensibility": {
                "channel": "plugin", "installed_files": sorted(f for c in comps.values() for f in c["files"]),
                "components": comps}}}))
            subprocess.run(["git", "add", "-A"], cwd=r, capture_output=True, check=True)
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "sets"],
                           cwd=r, capture_output=True, check=True)
            return r
        s_src = sets_src()
        # The stand-in server's two loads the reader cannot resolve are LISTED (PR #673 r1 H1), then the tally.
        tally = "\n".join([f"explain-wave-1: unresolved: scripts/explainer-serve.py:{n} — a load this reader did not "
                           "resolve to a file in the tree: listed, not checked" for n in (58, 107)]
                          + ["explain-wave-1: 0 cwd-relative hand-off(s), 0 external read(s)"])
        case("fetch_subset_closed: the fixture's subset is closed, rc 0 `0 gaps`, and the rule says MET",
             lambda: (lambda o: (o, subset_closed_rule(o)[0]))(fetch_subset_closed(ctx(s_src))),
             ({"rc": 0, "lines": [*tally.split("\n"), "0 gaps"]}, True))
        case("fetch_subset_fires: the copied server's appended load of goal-tree.py is the one gap, and the rule "
             "says MET; the source tree is not edited",
             lambda: (lambda o: (o, subset_fires_rule(o)[0], GAP_LOAD in (s_src / SERVER).read_text()))(
                 fetch_subset_fires(ctx(s_src))),
             ({"rc": 1, "lines": [gap_line, *tally.split("\n"), "1 gaps"]}, True, False))
        s_lacks = sets_src(drop_component="brief-compose")
        case("subset fetches: a subset component the declaration lacks is CANNOT RUN, read as NOT RUN, naming it — "
             "for both targets",
             lambda: [(lambda e: (type(e).__name__, "brief-compose" in str(e)))(_raises(g)) for g in
                      (lambda: fetch_subset_closed(ctx(s_lacks)), lambda: fetch_subset_fires(ctx(s_lacks)))],
             [("NotRun", True), ("NotRun", True)])

        # --- --run: the ratchet (behaviour 14) and a required target that cannot run (behaviour 15) ------------
        fake = [Target("a", lambda c: 1, lambda o: (True, "seen a")),
                Target("b", lambda c: 1, lambda o: (False, "seen b")),
                Target("c", lambda c: (_ for _ in ()).throw(NotRun("no c")), lambda o: (True, "x"))]

        def run(*argv, targets=fake):
            # main() is driven over a root this case BUILT (ADR-0014 D1): a copy of the fixture source tree, which
            # the one case running a real target (get-root, behaviour 15) reads; the fake targets never read it.
            root = Path(shutil.copytree(src, Path(tempfile.mkdtemp(prefix="run-", dir=work)) / "src"))
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                rc = main(["--run", *argv], root, targets)
            return rc, out.getvalue().splitlines()
        case("--run --require a: every required target MET, no unrequired one MET: rc 0, one line each, the tally",
             lambda: run("--require", "a"),
             (0, ["MET: a — seen a", "NOT MET: b — seen b", "NOT RUN: c — no c", "1 met, 1 not met, 1 not run"]))
        case("the ratchet: an unrequired target that is MET is rc 1, its line ending '— add it to --require'",
             lambda: run(), (1, ["MET: a — seen a — add it to --require", "NOT MET: b — seen b", "NOT RUN: c — no c",
                                 "1 met, 1 not met, 1 not run"]))
        case("a required target NOT MET is rc 1", lambda: run("--require", "a,b")[0], 1)
        case("a required target NOT RUN is rc 2, never read as MET", lambda: run("--require", "a,c")[0], 2)
        case("--require all requires every target", lambda: run("--require", "all")[0], 2)
        case("--only narrows the run and never satisfies --require: a required target left out is NOT RUN, rc 2",
             lambda: run("--only", "a", "--require", "a,b"),
             (2, ["MET: a — seen a", "NOT RUN: b — left out by --only", "1 met, 0 not met, 1 not run"]))
        case("--only alone runs only the named targets", lambda: run("--only", "b"),
             (0, ["NOT MET: b — seen b", "0 met, 1 not met, 0 not run"]))
        case("an unknown target id is rc 2", lambda: run("--require", "zz")[0], 2)
        case("a fetch that raises is NOT RUN, naming the exception, never MET",
             lambda: run("--require", "d", targets=[Target("d", lambda c: 1 / 0, lambda o: (True, "x"))]),
             (2, ["NOT RUN: d — the fetch raised ZeroDivisionError: division by zero", "0 met, 0 not met, 1 not run"]))
        saved = port_finder

        def no_port():
            raise NotRun("no free port could be found on 127.0.0.1")
        try:
            port_finder = no_port
            case("behaviour 15: --run --require get-root with no free port is rc 2, 'NOT RUN: get-root — …'",
                 lambda: run("--only", "get-root", "--require", "get-root", targets=TARGETS),
                 (2, ["NOT RUN: get-root — no free port could be found on 127.0.0.1", "0 met, 0 not met, 1 not run"]))
        finally:
            port_finder = saved
        case("free_port: never the live server's port, and bindable", lambda: (lambda p: p != LIVE_PORT and p > 0)(
            free_port()), True)
        case("free_port: r1 N2 — a candidate that IS the live port is passed over for the next one",
             lambda: free_port(iter([LIVE_PORT, 50123]).__next__), 50123)
        case("free_port: r1 N2 — a binder that only ever hands out the live port is NOT RUN, never 7391",
             lambda: free_port(lambda: LIVE_PORT), "RAISED NotRun: no free port could be found on 127.0.0.1")
    finally:
        shutil.rmtree(work, ignore_errors=True)

    print(f"{ok}/{ok + fail} self-test cases passed")
    return 0 if fail == 0 else 1


def _serve_get(tree):
    with served(tree) as s:
        r = request(s.port, "GET", "/")
    return s.rc, (s.port, r[1])


def _closed_port():
    return free_port()


if __name__ == "__main__":
    sys.exit(main())
