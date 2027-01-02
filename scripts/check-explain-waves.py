#!/usr/bin/env python3
"""The explain-plugin waves' targets, each a named, re-runnable case (backlog #762; wave-1 plan Task 1, Part B), one
instrument parameterised by wave (wave-2 plan Task 5, spec §8 Q8-A). Every `--run` and `--acceptance` names its wave.

    python3 scripts/check-explain-waves.py --self-test  # 546 cases, every wave's, in four parts at once
    python3 scripts/check-explain-waves.py --self-test --part <rules|accept|tray|wave3|all>  # by hand, in this process
    python3 scripts/check-explain-waves.py --wave N --run [--require <id,id,...|all>] [--only <id,id,...>]
    python3 scripts/check-explain-waves.py --wave N --acceptance --world <empty dir outside the repository> [--port <n>]
"""
from __future__ import annotations

import ast
import collections
import concurrent.futures
import contextlib
import dataclasses
import errno
import functools
import hashlib
import html.parser
import http.client
import importlib.util
import inspect
import io
import itertools
import json
import marshal
import os
import re
import selectors
import shlex
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time
import typing
import types
import urllib.error
import urllib.parse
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


class CannotRun(NotRun):   # this module's: NOT css.CannotRun (the shipping-set map's) nor iso.CannotRun (the world's)
    """This instrument could not run its own part of an observation — a start SIGKILLed past its SIGINT wait, a
    server that could not claim its child (no `ps`), a server left answering that no claim names: the word the
    redesign (architecture review 2026-12-22 §3.1) and the spec's done item 7 use is CANNOT RUN, rc 2 (backlog
    #1016 CX-3). A NotRun still, so every reader that takes a NotRun (wave 1's targets) reads it unchanged."""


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
    claim: str = ""     # the claim path `served` handed the start (§3.1); "" for a stand-in that writes none


@dataclass(frozen=True)
class Wave:
    """One wave of the explain plugin (wave-2 plan Task 5): the subset it ships, its targets, the builder of its tree
    (`(src, dst, extra=(), drop=(), files=None) -> Path`) and its acceptance run (`(world_dir, port, judged) ->
    Accepted`, `judged` a list it may append each judged `(n, line)` to, `accept_main`'s to print if it raises)."""
    subset: str
    targets: tuple
    tree: Callable
    accept: Callable


class Ctx:
    """What a fetch reads: the source tree it builds from, a scratch directory, a cache of built trees, and the stage
    the three data guards plant by (r3 R9: given, never defaulted — only `main` passes `READERS_STAGE`; a Ctx built
    without one makes those guards NOT RUN, never a plant by an inherited stage)."""
    def __init__(self, src: Path, scratch: Path, readers_stage=None):
        self.src, self.scratch, self.cache, self.readers_stage = src, scratch, {}, readers_stage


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
        raise ImportError("scripts/check-plan-code.py no longer defines count_drift — check-explain-waves.py borrows "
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


def free_port(bind=None, answers=None) -> int:
    """A port nothing answers on, never the live server's (7391). `bind` is the source of candidates (a case injects
    one that hands out 7391, which a random ephemeral port almost never is — r1 N2), and `ephemeral_port` unless one is
    given, looked up at each call, since each part of the self-test puts its own `PortBlock` there. `answers` is `socket_answers`; a
    case injects its own, since a machine whose live server is up would hide a 7391 let through."""
    for _ in range(20):
        port = (ephemeral_port if bind is None else bind)()
        if port != LIVE_PORT and not (answers or socket_answers)(port):
            return port
    raise NotRun("no free port could be found on 127.0.0.1")


port_finder = free_port


# A repository with these settings starts no maintenance of its own. Without them `git commit` leaves one running behind it,
# whose lock file comes and goes while the files of the tree are listed (backlog #1154), and which can outlive the run.
GIT_QUIET = "[gc]\n\tauto = 0\n[maintenance]\n\tauto = false\n"


def _commit(tree: Path, trace: "Path | None" = None) -> Path:
    """`tree`, made a repository that starts no maintenance, with all its files in one commit more. Git's own trace of the
    programs it starts goes to the file `trace`, when one is given."""
    fg = _fixture_git()
    env = fg.env(GIT_AUTHOR_NAME="wave1", GIT_AUTHOR_EMAIL="wave1@example.invalid",
                 GIT_COMMITTER_NAME="wave1", GIT_COMMITTER_EMAIL="wave1@example.invalid")
    if trace is not None:
        env["GIT_TRACE"] = str(trace)
    for argv in (["git", "init", "-q"], ["git", "add", "-A"], ["git", "commit", "-qm", "tree", "--allow-empty"]):
        if argv[1] == "add":
            with (tree / ".git/config").open("a") as f:
                f.write(GIT_QUIET)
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


def _known_waves() -> str:
    return ", ".join(str(n) for n in sorted(WAVES))


def subset_files(src: Path, subset: str) -> set:
    """Every file the map's `subset` ships."""
    css = _css()
    try:
        m = css.load_map(src / MAP, src)
        if subset not in m.subsets:
            raise NotRun(f"the map {MAP} declares no subset {subset!r}")
        by_id = {c["id"]: c for c in m.components}
        return set().union(*(css.component_files(m, by_id[cid], src) for cid in m.subsets[subset]["components"]))
    except (css.Refused, css.CannotRun) as e:     # backlog #789: BOTH become NotRun here, at the seam
        raise NotRun(f"the map {MAP} is refused or cannot be read: {e}") from e


def wave_tree(n: int, src: Path, dst: Path, extra=(), drop=(), files=None) -> Path:
    """Wave `n`'s tree: a git repository holding its subset's files (read from the map), plus `extra`, minus `drop`,
    plus `files`. A wave this instrument does not know is NOT RUN, naming the known ones."""
    if n not in WAVES:
        raise NotRun(f"no wave {n} (the waves are {_known_waves()})")
    return _copy(src, dst, (subset_files(src, WAVES[n].subset) | set(extra)) - set(drop), files)


def _map_files(dst: Path) -> Path:
    """For the self-test: the map and every path it lists, copied from this repository, with no git repository. A case that
    builds a wave's tree gives it to `_commit` first: the mutation harness runs this suite in a copy git does not know."""
    for rel in [MAP] + sorted({f for c in json.loads((REPO / MAP).read_text())["components"] for f in c.get("files", [])}):
        (dst / rel).parent.mkdir(parents=True, exist_ok=True)
        if rel.endswith("/"):
            shutil.copytree(REPO / rel, dst / rel, dirs_exist_ok=True)
        elif (REPO / rel).is_file():
            shutil.copy2(REPO / rel, dst / rel)
    return dst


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


def _child(exe, argv, cwd, env, timeout, where="", speaks=False) -> tuple:
    """(rc, output) of `<exe> <argv>`, for every wave's child. The output goes to a FILE, never a pipe: a daemon the
    child forks inherits it, and a pipe would hold this call open until the daemon exits. What could not be observed is
    NotRun, never an answer: a child ended by a signal, one that `speaks` and printed nothing, and one past `timeout`,
    whose whole process group (its own: a new session) is killed. A child that ends by itself keeps what it started
    (`--start`'s daemon), which its caller stops."""
    with tempfile.TemporaryFile("w+") as out:
        p = subprocess.Popen([str(exe), *argv], cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=out,
                             stderr=subprocess.STDOUT, start_new_session=True)
        try:
            rc = p.wait(timeout)
        except BaseException as e:      # a Ctrl-C too: in its own session the child does not get the terminal's
            with contextlib.suppress(ProcessLookupError, PermissionError):      # macOS: EPERM when all of it is dead
                os.killpg(p.pid, signal.SIGKILL)
            p.wait()
            if isinstance(e, subprocess.TimeoutExpired):
                raise NotRun(f"`{' '.join(argv)}` did not finish within {timeout} s{where}") from None
            raise
        out.seek(0)
        said = out.read()
    if rc < 0:
        raise NotRun(f"`{' '.join(argv)}` was ended by {signal.Signals(-rc).name}{where}")
    if speaks and not said.strip():
        raise NotRun(f"`{' '.join(argv)}` printed nothing (rc {rc}){where}")
    return rc, said


def run_child(tree: Path, argv, port=None, timeout=120, root=None, speaks=False):
    """(rc, output) of `python3 <argv>` in the tree, as `_child` observes it."""
    return _child(sys.executable, argv, tree, _env(tree, port, root), timeout, speaks=speaks)


def socket_answers(port: int) -> bool:
    try:
        socket.create_connection(("127.0.0.1", port), timeout=0.5).close()
        return True
    except OSError:
        return False


_SERVE = None
# What the acceptance borrows from the server it starts (architecture review 2026-12-22 §3.1): the claim's env name, its
# reader and record, the ending of a claimed server, the stamp the claim compares, and the wait a claimed start gets
# after a SIGINT (D2: the server's own bound, never a second literal here).
SERVE_BORROWS = ("CLAIM_ENV", "read_claim", "Server", "end_server", "process_stamp", "AFTER_FORK_WAIT")


def _serve():
    """`explainer-serve.py`, loaded once as a module: its claim is read by its own reader, never a copy of it."""
    global _SERVE
    if _SERVE is None:
        spec = importlib.util.spec_from_file_location("explainer_serve_for_waves", SCRIPTS / "explainer-serve.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod        # its NamedTuples resolve their module through sys.modules
        spec.loader.exec_module(mod)
        _SERVE = _serve_borrowed(mod)
    return _SERVE


def _serve_borrowed(mod):
    """`mod`, or a NAMED refusal naming the first borrowed name it lacks — a rename upstream reads "re-point the
    borrow", never a bare AttributeError deep in a teardown."""
    for name in SERVE_BORROWS:
        if not hasattr(mod, name):
            raise ImportError(f"scripts/explainer-serve.py no longer defines {name} — check-explain-waves.py borrows "
                              "its claim reader rather than copying it. Re-point the borrow, or no acceptance server is "
                              "owned")
    return mod


def _sigint_default():
    """In the start's child, before its exec: SIGINT back to its default. A run launched in the background (`cmd &`
    in a non-interactive shell) inherits SIGINT IGNORED, and an ignored disposition survives exec — so the start
    would never hear the SIGINT that lets the server reap an unclaimed child, and every timeout would escalate to the
    SIGKILL that leaks one (measured 2026-12-22: the self-test, backgrounded, went red on exactly that)."""
    signal.signal(signal.SIGINT, signal.SIG_DFL)


def start_owned(cmd, cwd, env, claim, timeout=120, grace=None, label=SERVER) -> tuple[int, str]:
    """(rc, output) of a server start run as `cmd` in `cwd` under `env`, with the claim env naming `claim`: the
    start's parent writes there the server it forked (architecture review 2026-12-22 §3.1). The output goes to a FILE,
    never a pipe (a daemon inherits it). A start that outlives `timeout` is sent SIGINT — the server reaps an
    unclaimed child on it; a SIGKILL would leak one — and given `grace` seconds (the server's own `AFTER_FORK_WAIT`,
    D2); past that it is SIGKILLed and the run is CannotRun naming the escalation. A start whose server could not claim
    its child is CannotRun quoting the server's line: the claim is this instrument's, so its failure is never item 7's
    NOT MET. Any other exit, nonzero included, is returned unchanged. The start hears SIGINT even when this run
    was launched with SIGINT ignored (`_sigint_default`)."""
    grace = _serve().AFTER_FORK_WAIT if grace is None else grace
    with tempfile.TemporaryFile("w+") as out:
        p = subprocess.Popen(cmd, cwd=cwd, env={**env, _serve().CLAIM_ENV: str(claim)}, stdin=subprocess.DEVNULL,
                             stdout=out, stderr=subprocess.STDOUT, preexec_fn=_sigint_default)
        try:
            rc = p.wait(timeout)
        except subprocess.TimeoutExpired:
            p.send_signal(signal.SIGINT)
            try:
                rc = p.wait(grace)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
                raise CannotRun(f"`{label}` did not finish within {timeout} s and ignored SIGINT for {grace} s: it was "
                             "SIGKILLed, so a server it forked may be unclaimed") from None
            raise NotRun(f"`{label}` did not finish within {timeout} s; it was sent SIGINT and exited (rc {rc})") from None
        out.seek(0)
        text = out.read()
    said = [ln for ln in text.splitlines() if f"could not claim it in {claim}" in ln]
    if rc != 0 and said:
        raise CannotRun(f"the server could not claim the child it forked: {said[0]}")
    return rc, text


def _still_answers(port, wait_s=5.0, connect=socket.create_connection, clock=time.monotonic) -> bool:
    """Whether `port` is still held once a server judged gone by `ps` has had `wait_s` to let go of it. A
    dying process can lose its argv, which reads as "gone", before its sockets close (backlog #1064). Only a REFUSED
    connection says the port is free: a live listener that never accepts times out once its queue is full. Only a try that
    began after the wait says it is held: an earlier one can time out on a port let go meanwhile (backlog #1112)."""
    deadline = clock() + wait_s
    while True:
        last = clock() >= deadline
        try:
            connect(("127.0.0.1", port), timeout=0.5).close()
        except ConnectionRefusedError:
            return False
        except OSError:
            pass
        if last:
            return True
        time.sleep(0.05)


def end_claimed(claim, port: int, root="") -> str:
    """The one teardown (§3.1): the server `claim` names — read by the server's own `read_claim` — ended by its own
    `end_server` (its group, each signal sent only on an "alive" observation, and waited for), then `port` looked at
    as a REPORTER, never a way to find what to end; a claimed server that is gone has 5 s to let go of it. '' when nothing is left; else why. No claim and a silent port is a
    start that forked nothing: ''. A claim whose stamp no longer matches is a reused pid: "gone", nobody signalled."""
    s = _serve()
    try:
        got = s.read_claim(claim)
    except (RuntimeError, OSError) as e:
        return f"the claim could not be read ({e}): a server may still be running"
    if got is not None:
        found, left = s.end_server(s.Server(*got, str(root), port), None)
        if left != "gone":
            return f"the claimed server pid {got[0]} is still {left} after its group was ended"
    if (_still_answers if got else socket_answers)(port):
        return f"port {port} still answers " + ("after its claimed server ended" if got else
                                                "and no claim names what holds it")
    return ""


@contextlib.contextmanager
def served(tree: Path, root=None, launch=None, find_port=None, timeout=120):
    """The tree's server started on a free port, and ended on every exit path. `launch` is `(argv, port, start) ->
    (cmd, cwd, env)`, how the server is run: `python3` in the tree under `_env` by default; wave 2's acceptance passes
    the world's (`world_launch`), so ONE teardown serves both. The start is `start_owned`, handed a claim path that
    is this block's own and lies outside the tree and the page root; the end is the signed `--stop`, then
    `end_claimed` — the server the claim names ended and waited for, the port only a reporter. A start that raised
    (a timeout) gets the same end: what it claimed before the interrupt is ended. What is left is CannotRun — unless
    a BaseException outside Exception (a Ctrl-C, a SystemExit) is unwinding the block: that is never replaced, and
    carries what is left as a note (backlog #1016 r1 CL-1). A Ctrl-C landing during the `--stop` itself is that same
    in-flight interrupt: `end_claimed` still runs, and the interrupt propagates carrying what is left (backlog #1016 r3
    CL-3)."""
    launch = launch or (lambda argv, p, _start: ([sys.executable, *argv], tree, _env(tree, p, root)))
    port = (find_port or port_finder)()
    own = Path(tempfile.mkdtemp(prefix="served-claim-"))
    claim = own / "claim.json"
    unwinding = None
    try:
        try:
            rc, out = start_owned(*launch([SERVER], port, True), claim, timeout=timeout)
            yield Started(port, rc, out, str(claim))
        except BaseException as e:      # noqa: BLE001 — recorded, never handled: re-raised as it was
            unwinding = e
            raise
        finally:
            try:
                with contextlib.suppress(OSError, subprocess.SubprocessError):
                    cmd, cwd, env = launch([SERVER, "--stop"], port, False)
                    subprocess.run(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, timeout=30)
            except BaseException as e:  # noqa: BLE001 — a second Ctrl-C during the --stop: end_claimed still runs (r3 CL-3)
                unwinding = e
                raise
            finally:
                left = end_claimed(claim, port, tree / (root or "explainers"))
                if left and isinstance(unwinding, BaseException) and not isinstance(unwinding, Exception):
                    # a Ctrl-C or SystemExit in flight is never replaced: it carries the leftover as a note, and
                    # propagates to the seam (backlog #1016 r1 CL-1)
                    unwinding.add_note(f"the teardown: {left}")
                elif left:
                    raise CannotRun(f"the teardown: {left}")
    finally:
        shutil.rmtree(own, ignore_errors=True)


@functools.cache
def _direct_opener():
    """The one opener `request` uses, past any proxy. It keeps no connection and no state between two requests."""
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def request(port: int, method: str, path: str, body=None, headers=None):
    """(status, text), or (None, why) when no HTTP response came. Never a raise. `headers` go beside the usual two."""
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data, method=method,
                                 headers={"Origin": f"http://127.0.0.1:{port}", "Content-Type": "application/json",
                                          **(headers or {})})
    try:
        with _direct_opener().open(req, timeout=60) as r:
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


def wave1_suite_rule(obs, aside=("  ok     ",), tally=PASS_LINE_RE):
    """rc 0 is not proof a case ran (r1 Codex C1: a `--self-test` that exits 0 printing nothing read MET), and a
    tally is not proof EVERY case ran (r2 Codex: `SKIPPED: a case` then `1/1 self-test cases passed` read MET). The
    suite must SAY every case ran: no NOT RUN / SKIP / [FAIL] / traceback on any line but a passing case's own
    (`  ok     <name>`: the words there are the case's name, not a report); its last line is its tally,
    passed == total > 0; and that total equals the count the script's own docstring declares — the declaration
    `check-selftest-counts.py` pins (explainer-serve.py is in its POPULATION). Spec §5 / plan Task 9: the server's
    suite has no real half, so a wave-1-only tree runs exactly the cases this repository runs. A caller whose suites print
    other lines gives its own: `aside`, how a line begins that is not searched for the words, and `tally`."""
    said = "\n".join(ln for ln in obs["out"].splitlines() if not ln.startswith(aside))
    bad = [w for w in SUITE_REFUSED if w in said.lower()]
    lines = [ln.strip() for ln in obs["out"].splitlines() if ln.strip()]
    m = tally.search(lines[-1]) if lines else None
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
    tree = wave_tree(1, ctx.src, Path(tempfile.mkdtemp(dir=ctx.scratch)) / "t")
    (tree / "explainers").mkdir(exist_ok=True)      # the served root `_env` names; the seeded page must be listed
    (tree / "explainers" / SEED_PAGE).write_text("<!doctype html><title>seed</title><h1>seed</h1>\n")
    with served(tree) as s:
        status, text = request(_started(s).port, "GET", "/")
    return {"status": status, "text": text}


PAGE_ROOT = "docs/explainers"
SEED_SOURCE = ".agents/skills/explain-topic/seed-page.html"
CONTRACT = ".agents/skills/shared/explainer-delivery.md"
# Comprehensibility suite Task 8 (R2-CO-1): a first page is a NEW hand-written page, so it declares its type; it
# composes with no `--out`, and its page is found by the suffix `first-page.html`, which `<date>-topic-first-page.html`
# keeps.
FIRST_FRAGMENT = '<meta name="page-type" content="topic"><meta name="subject" content="concept">' + "<title>A first page</title><style>p{margin:0}</style>\n<h2>An invented section</h2><p>Invented words about nothing.</p>\n"


def fetch_page_root(ctx):
    """Target 16: in a wave-1 tree whose HOME and `EXPLAINER_SERVE_ROOT=<tree>/docs/explainers` are both inside it,
    compose a two-line fragment with `--source` the seed page and no `--out`, then GET the page from the server."""
    tree = wave_tree(1, ctx.src, Path(tempfile.mkdtemp(prefix="root", dir=ctx.scratch)) / "t",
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
            else wave_tree(1, ctx.src, dst, files=_registered() if registered else None))
    with served(tree) as s:
        status, text = request(_started(s).port, "POST", "/regenerate", body)
    return {"status": status, "text": text, "runner_started": (tree / "runner-started").exists()}


BAD_RUNNERS = ("brief-compose.py", "gone.py")


def fetch_refuses_start(ctx):
    obs = []
    for v in BAD_RUNNERS:
        tree = wave_tree(1, ctx.src, Path(tempfile.mkdtemp(dir=ctx.scratch)) / "t", files=_registered(v))
        with served(tree) as s:
            obs.append({"variant": v, "rc": s.rc, "out": s.out})
    return obs


def fetch_stop_under_bad(ctx, wait=5.0):
    """`wait`: the seconds a stopped server's port has to close. A case whose --stop refuses passes a shorter one."""
    obs = []
    for v in BAD_RUNNERS:
        tree = wave_tree(1, ctx.src, Path(tempfile.mkdtemp(dir=ctx.scratch)) / "t", files=_registered())
        with served(tree) as s:
            status, text = request(_started(s).port, "POST", "/regenerate", {"page": "goals"})
            if not (status == 404 and _first(text).startswith("not installed:")):
                raise NotRun(f"the server does not read {REGISTRATION}: POST /regenerate goals under a good "
                             f"registration answered {status}, not the 404 — no registration exists in this server")
            (tree / REGISTRATION).write_text(json.dumps({"runner": v}) + "\n")
            status_rc = run_child(tree, [SERVER, "--status"], s.port, timeout=30)[0]
            stop_rc = run_child(tree, [SERVER, "--stop"], s.port, timeout=30)[0]
            deadline = time.monotonic() + wait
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
        tree = wave_tree(1, ctx.src, Path(tempfile.mkdtemp(prefix=name, dir=ctx.scratch)) / "t", files=extra_files)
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


def subset_fetch(root: Path, subset: str = SUBSET) -> dict:
    """`--closure <sets> <map> --subset <subset>` over `root` (wave 1's subset by default), in process (the command is
    `check-shipping-sets`'s, never copied here). rc 2 is NOT RUN, never a gate firing (spec §6)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = _css().main(["--closure", str(root / SETS), str(root / MAP), "--subset", subset], root)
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
        "gen-features-page,ask-answerer,backlog-vocab,brief-compose,check-anchors,check-docs,check-features,"
        "fixture-git,gen-backlog-page,page-chrome,page-markup")),
        # ⟳ 2026-12-09 backlog #886: gen-features-page.py imports ask_answerer.py (the regenerated mark), 9 -> 10.
        # ⟳ 2026-12-13 backlog #475 S2: gen-backlog-page's case 3.7 loads check-page-links.py, 10 -> 11.
        # ⟳ 2026-12-15 backlog #471 S2 Task 3: gen-backlog-page imports backlog_status.py (the pending set), and
        # backlog_status.py reaches goal-tree.py (S1's `needs_owner` edge), so goal-tree's own closure arrives with
        # it: + backlog-status, goal-tree, agent-watchdog, check-dashboard-entry, check-goal-status, gen-work-lines,
        # session-state, suite-stop — 11 -> 19 (MEASURED; the plan expected 12).
        # ⟳ 2026-12-17 backlog #471 S2a: backlog_status.py loads check-reference-namespace.py (the ask page qualifies
        # numbers), which moved from the governance exempt list to a component — 19 -> 20 (MEASURED in CI).
        # ⟳ 2026-12-18 backlog #994: a backlog_status.py case loads gen-status-ask-page.py (the page reports an
        # unreadable last line), now a declared component — 20 -> 21 (MEASURED in CI run 50297334387).
        # ⟳ 2026-12-19 explain wave 2 Task 5b: gen-backlog-page and check-docs import backlog_vocab.py, not
        # backlog_status.py, so backlog-status and the goal-tree closure it brought leave: - backlog-status,
        # agent-watchdog, check-dashboard-entry, check-goal-status, check-reference-namespace, gen-status-ask-page,
        # gen-work-lines, goal-tree, session-state, suite-stop; + backlog-vocab — 21 -> 12 (MEASURED locally; the
        # plan's amendment predicted 12).
        # ⟳ 2026-12-19 explain wave 2 Task 5c: case 3.7's rules half moved to check-page-links.py's own suite, so the
        # generator no longer loads the checker: - check-page-links, 12 -> 11 (MEASURED locally).
        closure_rule("gen-features-page: 11 components, 7.5 h next-project", forbid="hook-regen-features-page")),
    # ⟳ Comprehensibility suite Task 8: brief-compose reads the page-type declaration through page_markup.
    Target("closure-brief-compose", functools.partial(closure_target, "brief-compose", "--expect", _expect(
        "brief-compose,page-chrome,page-markup,fixture-git")),
        closure_rule("brief-compose: 4 components, 1.75 h next-project")),
    Target("closure-runner", functools.partial(closure_target, "regen-pages", "--expect", _expect(
        "agent-watchdog,ask-answerer,backlog-status,brief-compose,check-anchors,check-dashboard-entry,check-docs,check-features,"
        "check-goal-status,check-reference-namespace,explainer-serve,fixture-git,gen-backlog-page,gen-features-page,gen-goals-page,gen-status-ask-page,backlog-vocab,"
        "gen-work-lines,goal-tree,hook-regen-backlog-page,hook-regen-goals-page,page-chrome,page-markup,regen-pages,session-state,"
        "suite-stop")),
        # ⟳ 2026-12-07 backlog #862: goal-tree.py imports suite_stop.py (the mutation early stop), 19 -> 20 components.
        # ⟳ 2026-12-11 backlog #493: regen-pages.py's self-test copies the four regen hooks and RUNS them, 20 -> 21.
        # The reader sees only `regen-backlog-page.sh` of the four (a bound of its edge reading), so the other three
        # hooks are a dependency this list does not name.
        # ⟳ 2026-12-13 backlog #475 S2: gen-backlog-page's case 3.7 loads check-page-links.py, 21 -> 22.
        # ⟳ 2026-12-15 backlog #471 S2: gen-backlog-page imports backlog_status.py (the pending set), 22 -> 23.
        # ⟳ 2026-12-17 backlog #471 S2a: backlog_status.py loads check-reference-namespace.py, 23 -> 24 (MEASURED in CI).
        # ⟳ 2026-12-18 backlog #994: a backlog_status.py case loads gen-status-ask-page.py, 24 -> 25 (MEASURED in CI).
        # ⟳ 2026-12-19 explain wave 2 Task 5b: the vocabulary moved to backlog_vocab.py (component backlog-vocab);
        # backlog-status stays reached through the runner's other members, 25 -> 26 (MEASURED locally).
        # ⟳ 2026-12-19 explain wave 2 Task 5c: gen-backlog-page no longer loads check-page-links.py, and no other member
        # reaches it, 26 -> 25 (MEASURED locally).
        # ⟳ 2026-12-20 explain wave 2 Task 10 r2 fold: regen-pages.py's CX2-M1 case runs
        # run_hook_493("regen-goals-page.sh", ...) by its literal name, so the edge reader now sees the goals hook the
        # self-test always ran, 25 -> 26 (MEASURED locally at 322936bd0; master 35f8b7c48 reads 25).
        closure_rule("regen-pages: 26 components, 16.75 h next-project")),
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
    not_run = req_not_met = unreq_met = False
    scratch = Path(tempfile.mkdtemp(prefix="explain-wave1-run-")).resolve()
    try:
        ctx = Ctx(root, scratch, READERS_STAGE)   # the ONE reader of READERS_STAGE (r3 R9)
        for t in targets:
            if only is not None and t.id not in only:
                if t.id in require:
                    print(f"NOT RUN: {t.id} — left out by --only")
                    counts["not run"] += 1
                    not_run = True
                continue
            try:
                obs = t.fetch(ctx)
            except NotRun as e:
                ok, text = None, str(e)
            except Exception as e:      # a fetch that crashes is NOT RUN, never MET
                ok, text = None, f"the fetch raised {type(e).__name__}: {e}"
            else:
                try:
                    ok, text = t.rule(obs)
                except Exception as e:  # nor is a rule that crashes a verdict; the targets after it still run
                    ok, text = None, f"the rule raised {type(e).__name__}: {e}"
            if ok is None:              # required or not: a target that could not run is a failed check
                print(f"NOT RUN: {t.id} — {text}")
                counts["not run"] += 1
                not_run = True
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
    return 2 if not_run else 1 if (req_not_met or unreq_met) else 0


MODES = ("--run", "--acceptance")


def main(argv=None, root: Path = REPO, targets=None) -> int:
    """`--self-test`, or `--wave N` then a mode. `targets`, when given, stands in for the wave's own (the suite's)."""
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--self-test"]:
        return _self_test()
    if argv[:2] == ["--self-test", "--part"] and len(argv) == 3:
        import suite_parts
        return _self_test(argv[2], suite_parts.child())     # taken here: isolated() replaces the environment that names it
    if argv[:1] in ([m] for m in MODES):
        print(f"CANNOT RUN: {argv[0]} needs --wave N first (the waves are {_known_waves()})", file=sys.stderr)
        return 2
    if argv[:1] == ["--wave"] and len(argv) >= 3 and argv[2] in MODES:
        if not re.fullmatch(r"[0-9]+", argv[1]):     # ASCII digits only: int() would take '١', ' 1' and '0_1'
            print(f"CANNOT RUN: --wave {argv[1]!r} is not a number (the waves are {_known_waves()})", file=sys.stderr)
            return 2
        # Never int() an unbounded string: past 4,300 digits it raises (r2 Codex M). The digits, leading zeros
        # stripped ('01' is wave 1, '00' is wave 0), are compared with the known waves as strings.
        digits = argv[1].lstrip("0") or "0"
        known = {str(k): k for k in WAVES}
        if digits not in known:
            print(f"CANNOT RUN: no wave {digits} (the waves are {_known_waves()})", file=sys.stderr)
            return 2
        wave = WAVES[known[digits]]
        if argv[2] == "--run":
            return run(argv[3:], root, wave.targets if targets is None else targets)
        return accept_main(argv[3:], wave)
    print(__doc__.strip(), file=sys.stderr)
    return 2


# ------------------------------------------------------------------------------------ the acceptance run (plan Task 11)

# The world's eleven programs, each one a wave-1 suite starts by name. `true`, `false` and `pgrep` are
# explainer-serve.py's: four of its self-test cases launch `true` as a process that ends at once, one of them `false`
# too (an exit status of 1), and one asks `pgrep` for a shell's child; without them step 1 fails 5 of its cases (backlog
# #789 r2 CL2-M4, measured in a live world). It grows by one named program, never a directory.
ACCEPT_ALLOW = ("python3", "git", "node", "sh", "lsof", "ps", "sleep", "mktemp", "true", "false", "pgrep")
# The ONE path step 7 exempts from `foreign_paths`: `detach_streams` and the suites open it. It grows by one named path
# in a reviewed change, never by a directory.
EXEMPT = frozenset({os.devnull})
STEP1_SUITES = ("scripts/page_chrome.py", "scripts/page_markup.py", "scripts/fixture_git.py", SERVER)
# The cases a fresh repository cannot run, exactly: Task 9's table, plus the three seed cases S6 r2 (plan Task 10,
# Codex H1) made NOT RUN outside this repository — they compare the shipped seed with this repository's newest page,
# which a stranger's repository does not hold. Measured by the first live run (12-01): the table alone is NOT MET.
STEP2_NOT_RUN = {
    "scripts/ask_answerer.py": ("fixture: the repository holds a tracked page with a fragment, a tray and a plain h2",),
    "scripts/brief-compose.py": (
        "every real fragment in docs/explainers/ composes — 0 refused, and there are some (26 on 2026-10-27)",
        "⭐ the seed is current: the shipped seed's bytes equal the whole page this composer emits for the seed's "
        "fragment with the tray of this repository's newest page (explain wave 1 Task 10, S6 r2)",
        "⭐ an extractor change the seed was not re-shipped for goes red: with extract_tray emitting #qbox at width "
        "99%, the shipped seed is no longer current (S6 r2, Codex H1)",
        "--reship-seed writes exactly the page seed_now emits (S6 r2)"),
}
FRAGMENT_FILE = "first-fragment.html"
# A backticked path the contract NAMES (step 6): a token with at least one `/`.
NAMED_PATH_RE = re.compile(r"`((?:\.{1,2}/)?[\w.-]+(?:/[\w.-]+)+/?)`")
ACCEPT_BOUNDS = (
    "BOUND (a): the reads of a suite's child Pythons are not in the suite's record (they drop the run token), so step "
    "7 judges each suite's top process and the whole of drive.py's record",
    "BOUND (b): a process a step left running that opens nothing more is seen by nothing here except step 4's check "
    "of the server's pid and port, and the teardown's look at the port",
    "BOUND (c): the teardown signals only a process the OS reports listening on this run's port with its working "
    "directory inside this run's world; so a server is left running when it never bound the port, closed it and lived "
    "on, bound it after the teardown looked, or moved its working directory out of the world; and, each of these rc 2 "
    "and CANNOT RUN, when its working directory was deleted, replaced or cannot be opened by the name lsof gives, or "
    "when the OS could not be asked (lsof is absent, fails, or may not see another user's process). A pid the OS reused "
    "between that check and the signal would be signalled, and so would a listener whose own directory the subject "
    "moved into the world",
)

# Steps 3 and 4, run INSIDE the world as one `run_isolated` call. It holds no path: the port is argv[1] and the
# repository is its cwd. The page root and the port reach the server through the env THIS process builds for its
# children, because `boundary` refuses a world env holding either key (plan Task 11, the premises).
DRIVE = r'''"""The acceptance run's driver (check-explain-waves.py --acceptance, steps 3 and 4). Generated; do not edit."""
import json, os, subprocess, sys, tempfile, time, urllib.request
PORT = sys.argv[1]
ROOT = os.path.join(os.getcwd(), "docs", "explainers")
ENV = {**os.environ, "EXPLAINER_SERVE_ROOT": ROOT, "EXPLAINER_SERVE_PORT": PORT}


def say(**kw):
    print(json.dumps(kw), flush=True)


def run(*argv, timeout=300):
    with tempfile.TemporaryFile("w+") as out:   # a file, never a pipe: the daemon the server forks inherits it
        rc = subprocess.run([sys.executable, *argv], env=ENV, stdin=subprocess.DEVNULL, stdout=out,
                            stderr=subprocess.STDOUT, timeout=timeout).returncode
        out.seek(0)
        return rc, out.read()


os.makedirs(ROOT, exist_ok=True)
rc, out = run("scripts/brief-compose.py", "--content", "first-fragment.html", "--slug", "first-page",
              "--title", "A first page", "--source", ".agents/skills/explain-topic/seed-page.html")
pages = sorted(p for p in os.listdir(ROOT) if p.endswith("first-page.html") and ".fragment." not in p)
say(step="compose", rc=rc, pages=pages, tail=out[-400:])
if rc == 0 and len(pages) == 1:
    rc, out = run("scripts/explainer-serve.py", timeout=60)
    say(step="start", rc=rc, tail=out[-400:])
    status, qbox = None, False
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f"http://127.0.0.1:{PORT}/{pages[0]}", timeout=30) as r:
            status, qbox = r.status, 'id="qbox"' in r.read().decode("utf-8", "replace")
    except Exception as e:
        status = getattr(e, "code", None)
        say(step="get-error", error=f"{type(e).__name__}: {e}")
    say(step="get", status=status, qbox=qbox)
    rc, out = run("scripts/explainer-serve.py", "--status", timeout=60)
    pid = None
    for line in out.splitlines():
        if line.startswith("pidfile"):
            try:
                pid = int(line.split(":", 1)[1].split()[0])
            except (IndexError, ValueError):
                pid = None
    say(step="status", rc=rc, pid=pid)
    rc, out = run("scripts/explainer-serve.py", "--stop", timeout=60)
    say(step="stop", rc=rc, tail=out[-400:])
    gone, deadline = False, time.monotonic() + 10
    while pid is not None and time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            gone = True
            break
        except PermissionError:
            pass
        time.sleep(0.1)
    say(step="wait", pid=pid, gone=gone)
'''


@dataclass
class Accepted:
    rc: int
    lines: list
    records: list           # (label, RunRecord), every record of the run, in order

    def __post_init__(self):
        self.lines = [_printable(line) for line in self.lines]


def _printable(line: str) -> str:
    """`line` with every character that does not print (a lone surrogate, a newline, an escape code) written as its
    escape. The lines quote what the subject wrote — file names, output tails, program names — so this is applied once,
    where `Accepted` is made: printing never raises, and no name makes a line of its own (backlog #789 r2 CL2-L5)."""
    return "".join(c if c.isprintable() else c.encode("unicode_escape").decode("ascii") for c in line)


def _mkt_isolate():
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    try:
        import mkt_isolate
    except ImportError as e:
        raise NotRun(f"scripts/mkt_isolate.py cannot be imported: {e}") from e
    return mkt_isolate


def _pid_alive(pid) -> bool:
    if not isinstance(pid, int) or pid <= 1 or pid == os.getpid():
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    # A zombie still takes signal 0, and it is dead: its parent has not waited for it (backlog #789 r2 CL2-L3). `ps`
    # that cannot answer leaves it alive; rc 1 with nothing printed is its answer that the pid is gone.
    try:
        r = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], stdin=subprocess.DEVNULL, capture_output=True,
                           text=True, errors="replace", timeout=10)
    except (OSError, subprocess.SubprocessError):
        return True
    state = r.stdout.strip()
    return not state.startswith("Z") if state else not (r.returncode == 1 and not r.stderr.strip())


class Unasked(Exception):
    """The OS could not be asked who owns a process. Never read as "there is no process"."""


def _lsof(lsof, argv, timeout=10) -> str:
    """What `lsof` printed for one query, "" when it selected nothing (rc 1, both streams empty). Anything else —
    no such program, a timeout, a message on stderr (`-w` drops its warnings), an rc its output does not match — is
    Unasked. `lsof` is found on the CALLER's PATH: the world's `bin/` is the subject's to write. Written here, not
    imported from explainer-serve.py (`listening_pids`): that file is the subject, and its code must not judge it."""
    try:
        r = subprocess.run([lsof, "-w", "-nP", *argv], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
    except (OSError, subprocess.SubprocessError) as e:
        raise Unasked(f"{type(e).__name__}: {e}") from e
    if r.stderr.strip() or r.returncode != (0 if r.stdout.strip() else 1):
        raise Unasked(f"lsof rc {r.returncode}: {_tail(r.stderr + r.stdout)}")
    return r.stdout


def _listening(port, lsof="lsof") -> set:
    """The pids the OS reports LISTENING on TCP `port`."""
    words = _lsof(lsof, [f"-iTCP:{port}", "-sTCP:LISTEN", "-t"]).split()
    # The length first: `int` refuses a word of over 4300 digits with a ValueError (r2 CL2-L2).
    if not all(w.isascii() and w.isdigit() and len(w) <= 10 and _usable_pid(int(w)) for w in words):
        raise Unasked(f"lsof named a listener on port {port} that is no pid: {' '.join(words)[:120]}")
    if not words and socket_answers(port):      # another user's process: lsof hides it, and it is not "nothing"
        raise Unasked(f"lsof names no listener on port {port}, yet the port answers")
    return {int(w) for w in words}


def _cwd(pid, root_id, lsof="lsof") -> tuple[str, bool] | None:
    """(the name the OS reports for the working directory of `pid`, whether it is the directory `root_id` or below it),
    or None when the process is gone.

    The name only FINDS the directory: the subject can put another one there. So the directory opened under it must
    have the device and inode the OS reports for `pid`'s own, or this is Unasked (backlog #789 r2 CL2-M1) — as is a live
    process with no such answer, and a name that does not open (deleted, or escaped by lsof)."""
    out = _lsof(lsof, ["-a", "-p", str(pid), "-d", "cwd", "-FDin"]).splitlines()
    dev, ino, name = ([l[1:] for l in out if l[:1] == c] for c in "Din")
    if not name and not _pid_alive(pid):
        return None
    if not len(dev) == len(ino) == len(name) == 1:
        raise Unasked(f"lsof gave {len(name)} working directories for the live pid {pid}, {len(dev)} device numbers "
                      f"and {len(ino)} inodes")
    try:
        asked = int(dev[0], 16), int(ino[0])
    except ValueError as e:
        raise Unasked(f"lsof gave no device and inode for the working directory of pid {pid}: {e}") from e
    fd = os.open(name[0], os.O_DIRECTORY | getattr(os, "O_PATH", os.O_RDONLY))
    try:
        here = os.fstat(fd)
        if (here.st_dev, here.st_ino) != asked:
            raise Unasked(f"{name[0]} is not the working directory of pid {pid}: it was deleted or replaced")
        return name[0], _within(fd, root_id)
    finally:
        os.close(fd)


def _within(fd: int, root_id: os.stat_result) -> bool:
    """The open directory `fd` is the directory `root_id` or below it: its own parents, by identity. No path is
    followed, so nothing the subject renames or links changes the answer."""
    here, up = os.fstat(fd), ".."
    while not os.path.samestat(here, root_id):
        above = os.stat(up, dir_fd=fd)
        if os.path.samestat(above, here):       # `/` is its own parent
            return False
        here, up = above, up + "/.."
    return True


def _stop_ours(port, root, root_id, lsof="lsof", grace=5.0) -> tuple[list, set, str | None]:
    """Stop every server this run left: (lines to print, the pids signalled, why the OS could not be asked or None).

    A process is this run's when the OS reports BOTH facts (backlog #789 r1 X1-H1, CL1-M3, CL1-L4): it is LISTENING on
    `port`, which the preflight found free before anything started, and its working directory is inside the world this
    run built: the directory `root_id`, its `os.stat_result` taken before anything of the subject's ran (r2 CL2-M1).
    `root`, its path, is only printed: by now the subject may have put another directory there. No pid comes from the
    subject: what it prints or logs grants nothing, and a server it never mentions is found all the same. Both facts are
    asked again before EACH signal, SIGTERM and then SIGKILL after `grace` seconds. What this cannot stop is
    ACCEPT_BOUNDS (c)."""
    said, signalled = [], set()
    try:
        for pid in sorted(_listening(port, lsof)):
            for sig in (signal.SIGTERM, signal.SIGKILL):
                cwd = _cwd(pid, root_id, lsof) if pid in _listening(port, lsof) else None
                if cwd is None:             # gone, or no longer the listener: not shown to be this run's any more
                    break
                if not cwd[1]:
                    said.append(f"teardown: pid {pid} listens on port {port} from {cwd[0]}, outside the world {root}: "
                                f"not this run's, {sig.name} not sent")
                    break
                try:
                    os.kill(pid, sig)
                except OSError as e:
                    said.append(f"teardown: pid {pid} could not be sent {sig.name}: {e}")
                    break
                signalled.add(pid)
                deadline = time.monotonic() + grace
                while _pid_alive(pid) and time.monotonic() < deadline:
                    time.sleep(0.05)
            if pid in signalled:
                said.append(f"teardown: pid {pid}, a server this run left on port {port}: "
                            + ("signalled, STILL ALIVE" if _pid_alive(pid) else "stopped"))
    except (Unasked, OSError) as e:
        return said, signalled, (f"the teardown could not ask the OS which process on port {port} is this run's ({e}): "
                                 f"nothing {'more ' if signalled else ''}was signalled, and a server this run started "
                                 f"may still be running")
    return said, signalled, None


def _not_run_diff(out: str, names) -> tuple[list, list]:
    """(expected names with no `NOT RUN: <name> — ` line, `NOT RUN:` lines naming none of them). A name may itself
    hold ' — ', so a line is matched by its prefix, never split."""
    lines = [l for l in out.splitlines() if l.startswith("NOT RUN: ")]
    missing = [n for n in names if not any(l.startswith(f"NOT RUN: {n} — ") for l in lines)]
    extra = [l for l in lines if not any(l.startswith(f"NOT RUN: {n} — ") for n in names)]
    return missing, extra


ISO_NAMES = ("build_world", "preflight", "port_reason", "run_isolated", "foreign_paths", "CannotRun", "WorldFault",
             "ALWAYS")
# The largest pid `os.kill` accepts (a C int): a pid the subject printed outside 2..PID_MAX is no pid (backlog #789).
PID_MAX = 2 ** 31 - 1


def _usable_pid(pid) -> bool:
    return isinstance(pid, int) and not isinstance(pid, bool) and 1 < pid <= PID_MAX


def _iso_faults(iso) -> list:
    """Why `iso` cannot serve as the isolation module, empty = it can: each of ISO_NAMES present (backlog #789), and
    each of its KIND (r1 CL1-L3) — CannotRun and WorldFault exception classes (except clauses name them), ALWAYS a list
    of lines, every other name callable. Checked before the `try` whose except clause reads `iso.CannotRun`."""
    missing = [n for n in ISO_NAMES if not hasattr(iso, n)]
    if missing:
        return [f"the isolation module lacks {', '.join(missing)}"]
    always, classes = iso.ALWAYS, ("CannotRun", "WorldFault")
    wrong = [f"{n} is not an exception class" for n in classes
             if not (isinstance(getattr(iso, n), type) and issubclass(getattr(iso, n), BaseException))]
    wrong += [f"{n} is not callable" for n in ISO_NAMES
              if n not in (*classes, "ALWAYS") and not callable(getattr(iso, n))]
    if not (isinstance(always, (list, tuple)) and all(isinstance(line, str) for line in always)):
        wrong.append("ALWAYS is not a list of lines")
    return [f"the isolation module's {w}" for w in wrong]


# The fields acceptance reads of each drive.py record, and the one type each must have (backlog #789 r1 X1-M1, CL1-M1,
# CL1-M2). Exact types: a bool is no int and a float no int, so `rc: false` and `rc: 0.0` are no rc 0.
DRIVE_FIELDS = {"compose": {"rc": int, "pages": list, "tail": str}, "start": {"rc": int, "tail": str},
                "get": {"status": int, "qbox": bool}, "status": {"rc": int, "pid": int},
                "stop": {"rc": int, "tail": str}}


def _drive_record(said, name) -> tuple[dict, list]:
    """(the record drive.py printed for step `name`, keeping only fields of their DRIVE_FIELDS type; a line naming
    each field dropped). A dropped field reads as absent, and the caller makes its step NOT MET on any fault. A null
    is absent already (drive.py says `status: null` when its GET failed), so it is no fault. The line names the value's
    TYPE, never its repr: JSON can nest deep enough to parse and still overflow repr."""
    rec, faults = dict(said.get(name, {})), []
    for k, kind in DRIVE_FIELDS[name].items():
        v = rec.get(k)
        if v is None:
            continue
        if type(v) is not kind:
            why = f"is {type(v).__name__}, not {kind.__name__}"
        elif kind is list and not all(isinstance(x, str) for x in v):
            why = "holds an item that is not str"
        elif kind is str and any("\ud800" <= c <= "\udfff" for c in v):
            why = "holds a lone surrogate, which cannot be printed"
        else:
            continue
        del rec[k]
        faults.append(f"drive.py's {name} record: {k} {why}")
    return rec, faults


def _page_inside(root: Path, name) -> bool:
    """`name`, a page drive.py reported, is a relative path to a file inside `root` once resolved — never an absolute
    path, nor one that climbs out (backlog #789 r1 CL1-M2). `os.path`, not `Path`: on Python 3.12 `Path.resolve` raises
    RuntimeError on a loop of links and `is_file` OSError on an over-long name (r2 CL2-M2), where these answer that
    there is no such file. A NUL or a surrogate raises ValueError from `realpath`: no page."""
    try:
        p = os.path.realpath(root / name)
        return not os.path.isabs(name) and Path(p).is_relative_to(os.path.realpath(root)) and os.path.isfile(p)
    except ValueError:
        return False


def _subject_bytes(path) -> bytes:
    """The bytes of a file the subject could have replaced. OSError for anything but a regular file; O_NONBLOCK, so a
    FIFO is refused and never waited on (backlog #789 r2)."""
    with open(os.open(path, os.O_RDONLY | os.O_NONBLOCK), "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise OSError(f"{path} is not a regular file")
        return f.read()


def _scan(repo: Path, tops) -> list:
    """Each file under `repo` that holds one of the paths `tops`, and each file or directory that cannot be read: what
    was not read was not judged (backlog #789 r2). Links, FIFOs and the like hold no bytes of their own."""
    found, unread = [], []
    for folder, _, files in os.walk(repo, onerror=unread.append):
        for f in (os.path.join(folder, n) for n in files):
            try:
                if not stat.S_ISREG(os.lstat(f).st_mode):
                    continue
                data = _subject_bytes(f)
            except OSError as e:
                e.filename = f
                unread.append(e)
                continue
            found += [f"copied file {os.path.relpath(f, repo)} holds the path {t}" for t in tops if t.encode() in data]
    return sorted(found + [f"copied file {os.path.relpath(e.filename, repo)} cannot be read: {e.strerror or e}"
                           for e in unread])


def _same_dir(path, known: os.stat_result) -> bool:
    """`path` still names the directory `known`."""
    try:
        return os.path.samestat(os.stat(path), known)
    except OSError:
        return False


def world_refusal(world_dir, port, iso) -> Path:
    """The `--world` and `--port` refusals EVERY wave's acceptance makes before it builds anything (wave 2 Task 15
    behaviour 10: "refused, as wave 1 refuses it" — one rule, called by both). Returns the resolved world directory;
    raises NotRun naming the refusal."""
    if port == LIVE_PORT:
        raise NotRun(f"port {LIVE_PORT} is the live server's; the acceptance run never uses it")
    wd = Path(world_dir).resolve()
    if wd == REPO or REPO in wd.parents:
        raise NotRun(f"--world {wd} is inside this repository; the world must lie outside it")
    if wd.exists() and (not wd.is_dir() or any(wd.iterdir())):
        raise NotRun(f"--world {wd} is not an empty directory")
    why = iso.port_reason(port)     # r1 CL1-L1: BEFORE the world is built, so a corrected re-run finds it empty
    if why:
        raise NotRun(f"the world's preflight refused it: {why}")
    if socket_answers(port):        # r2 CL2-L4: likewise. `preflight` asks again once the world is there
        raise NotRun(f"the world's preflight refused it: port {port} is already listening: a server this run did "
                     f"not start would answer")
    return wd


def acceptance(tree, world_dir, port=None, iso=None, drive=DRIVE, load=_mkt_isolate, find_port=None,
               timeout=900, lsof="lsof") -> Accepted:
    """The acceptance run (wave-1 plan Task 11; spec §6). `tree(dst)` writes the repository at `dst` and returns it;
    `iso` is `mkt_isolate` (the default, loaded by `load`) or a stand-in with its `build_world`, `preflight`,
    `port_reason`, `run_isolated`, `foreign_paths`, `CannotRun`, `WorldFault` and `ALWAYS`. ONE world: the port bounded
    and found free first, then
    `build_world` once on an empty directory, `preflight` once with the chosen port, then the repository is written,
    then every step is a `run_isolated` call in it. However the steps end, `_stop_ours` then stops what they left
    listening. rc 0 every step MET; 1 a step NOT MET; 2 CANNOT RUN — also when that teardown could not ask the OS
    (`lsof`): the instrument failed, which says nothing of the subject, and as in `run` it outranks a NOT MET.

    What the subject writes is validated whole, by one reader per kind, before any of it is used, and a bad one is its
    step NOT MET (backlog #789 r2): the audit log and the world's own state by `mkt_isolate` (a WorldFault, which
    `subject` below takes), drive.py's records by `_drive_record`, the page it names by `_page_inside`, a file of the
    repository by `_subject_bytes`, and every line printed by `_printable`."""
    lines, records, not_met = [], [], []
    say = lines.append
    try:
        iso = load() if iso is None else iso
    except NotRun as e:
        return Accepted(2, [f"CANNOT RUN: {e}"], [])
    # backlog #789 (review 2026-12-02 §4 S5): every name this run reads of `iso`, checked BEFORE the `try` whose
    # except clause names `iso.CannotRun` — a stand-in lacking one is a refusal naming it, never an AttributeError.
    faults = _iso_faults(iso)
    if faults:
        return Accepted(2, [f"CANNOT RUN: {'; '.join(faults)}"], [])

    def step(n, name, observed, expected, ok, detail=(), word="rc"):
        say(f"STEP {n} {name}: {word} {observed} (expected {expected}) — {'MET' if ok else 'NOT MET'}")
        lines.extend(f"    {d}" for d in detail)
        if not ok:
            not_met.append(n)

    pid = root_fd = unasked = None  # `pid` is the subject's word: reported, never signalled. `root_fd`: the cleared world
    refused = False
    try:
        port = (find_port or port_finder)() if port is None else port
        wd = world_refusal(world_dir, port, iso)
        world = iso.build_world(wd / "world", list(ACCEPT_ALLOW))
        reasons = iso.preflight(world, port)
        if reasons:
            raise NotRun("the world's preflight refused it: " + "; ".join(reasons))
        # r2 CL2-M1: WHICH directory the world is, taken before anything of the subject's runs. Held open until the
        # teardown ends, so its inode cannot be given to another. From here something may start; the port was free.
        root_fd = os.open(world.root, os.O_RDONLY | os.O_DIRECTORY)
        root_id = os.fstat(root_fd)
        repo = Path(tree(world.root / "repo"))
        repo_id = os.stat(repo)
        lost = []                       # (label, why) of each subject step that left no record

        def run(label, argv, t=timeout):
            rec = iso.run_isolated(world, argv, repo, t)
            records.append((label, rec))
            return rec

        def subject(label, argv):
            """`run`, for a step of the subject's: (the record, []), or an empty one and why there is none when what
            the subject left in the world is at fault (WorldFault) — its step and step 7 NOT MET (r2 CL2-M3)."""
            try:
                return run(label, argv), []
            except iso.WorldFault as e:
                lost.append((label, e))
                return types.SimpleNamespace(rc=None, stdout="", stderr=""), [f"no record: {e}"]

        base = run("base_prefix", ["python3", "-c", "import sys;print(sys.base_prefix)"], 120)
        base_prefix = base.stdout.strip()
        if base.rc or not base_prefix:
            raise NotRun(f"the world's python3 did not report sys.base_prefix (rc {base.rc})")
        say(f"world {world.root}; port {port}; base_prefix {base_prefix}")

        for s in STEP1_SUITES:
            r, no_rec = subject(f"step 1 {s}", ["python3", s, "--self-test"])
            said = [l for l in r.stdout.splitlines() if l.startswith("NOT RUN:")]
            step(1, f"{s} --self-test", r.rc, 0, r.rc == 0 and not said,
                 no_rec + said + ([f"tail: {_tail(r.stdout + r.stderr)}"] if r.rc else []))
        for s, names in STEP2_NOT_RUN.items():
            r, no_rec = subject(f"step 2 {s}", ["python3", s, "--self-test"])
            missing, extra = _not_run_diff(r.stdout, names)
            step(2, f"{s} --self-test", r.rc, 4, r.rc == 4 and not missing and not extra,
                 no_rec or [f"missing NOT RUN: {m}" for m in missing] + [f"unexpected: {e}" for e in extra]
                 + ([f"tail: {_tail(r.stdout + r.stderr)}"] if r.rc not in (0, 4) else []))

        # As an argument, never a file: the suites have run, and a file written into the world now would follow a link
        # one of them left there (r2).
        r, no_rec = subject("steps 3-4 drive.py", ["python3", "-c", drive, str(port)])
        said = {}
        for l in r.stdout.splitlines():
            with contextlib.suppress(ValueError, RecursionError):      # r1 CL1-M4
                d = json.loads(l)
                if isinstance(d, dict) and isinstance(d.get("step"), str):     # backlog #789: a step is a name
                    said[d["step"]] = d
        # What drive.py printed comes from inside the world: validated before use, anything else is NOT MET (#789).
        comp, comp_bad = _drive_record(said, "compose")
        pages = comp.get("pages") or []
        page_ok = len(pages) == 1 and _page_inside(repo / PAGE_ROOT, pages[0])
        step(3, "compose with --source the seed page", comp.get("rc"), 0,
             comp.get("rc") == 0 and page_ok and not comp_bad,
             no_rec + comp_bad + ([] if page_ok else [f"the page under {PAGE_ROOT}: {pages or 'none'}"])
             + ([f"tail: {_tail(comp.get('tail', ''))}"] if comp.get("rc") else [])
             + ([] if comp else [f"drive.py said nothing of the compose (rc {r.rc}): {_tail(r.stdout + r.stderr)}"]))
        (start, start_bad), (get, get_bad), (status, status_bad), (stop, stop_bad) = (
            _drive_record(said, n) for n in ("start", "get", "status", "stop"))
        said_pid = status.get("pid")
        pid = said_pid if _usable_pid(said_pid) else None
        detail = start_bad + get_bad + status_bad + stop_bad
        if start.get("rc") != 0:
            detail.append(f"start rc {start.get('rc')}: {_tail(start.get('tail', ''))}")
        if get.get("status") != 200:
            detail.append(f"GET of the page: status {get.get('status')}")
        if not get.get("qbox"):
            detail.append('the page served holds no id="qbox"')
        if said_pid is None:
            detail.append("no server pid from --status")
        elif pid is None:
            detail.append(f"no usable server pid from --status: {said_pid}")
        if _pid_alive(pid) or socket_answers(port):       # from OUTSIDE the world: drive.py's own word is not read
            detail.append(f"server outlived the driver: pid {pid}, port {port}")
        step(4, "serve, GET, --stop", stop.get("rc"), 0, stop.get("rc") == 0 and not detail, detail)

        css = _css()
        try:
            # backlog #789 r1 X1-M2, CL1-L2: read ONCE, strictly as UTF-8 whatever the locale; the commands it names
            # and the ones that resolve both come from this one text. An undecodable byte is NOT MET (#789).
            text = _subject_bytes(repo / CONTRACT).decode("utf-8")
        except (OSError, UnicodeDecodeError) as e:
            text = ""
            say(f"    the contract {CONTRACT} cannot be read: {e}")
        resolved = css.exec_edges_text(repo, CONTRACT, text)
        named = {os.path.normpath(m.group(1)) for m in css.EXEC_RE.finditer(text)}
        named = {p for p in named if not p.startswith(("..", "/"))}
        missing = sorted(named - resolved)
        step(5, "every command the contract runs resolves from the repository root", len(missing), 0,
             bool(named) and not missing,
             [f"does not resolve: {m}" for m in missing] or ([] if named else ["the contract names no command"]),
             word="unresolved")

        counts: dict = {}
        for m in NAMED_PATH_RE.finditer(text):
            counts[m.group(1).rstrip("/")] = counts.get(m.group(1).rstrip("/"), 0) + 1
        lacks = {p: n for p, n in sorted(counts.items()) if not os.path.exists(repo / p)}
        say(f"STEP 6 files the contract names and the set lacks: {len(lacks)} (reported, not judged)")
        lines.extend(f"    {p} ×{n}" for p, n in lacks.items())

        tops = [str(t) for t in getattr(iso, "_checkouts", lambda: [REPO])()]
        leaks = [f"{label}: no record: {e}" for label, e in lost]
        # Both are paths the judging below follows, so each must still be the directory this run made (r2).
        leaks += [f"{what} was replaced: {p} is not the directory this run made" for what, p, known in (
            ("the world", world.root, root_id), ("the repository", repo, repo_id)) if not _same_dir(p, known)]
        leaks += [f"{label}: read {p}" for label, rec in records
                 for p in iso.foreign_paths(rec.opened, base_prefix, world.root) if p not in EXEMPT]
        leaks += [f"world env {k} names the repository: {v}" for k, v in sorted(world.env.items())
                  if any(t in v for t in tops)]
        leaks += _scan(repo, tops)
        step(7, "every record reads only the world and the stdlib", len(leaks), 0, not leaks, leaks, word="leaks")

        for label, rec in records:
            lines.extend(f"    unobservable ({label}): {u}" for u in rec.unobservable)
        lines.extend(ACCEPT_BOUNDS)
    except (NotRun, iso.CannotRun, OSError) as e:
        # A precondition, never a bug: a refusal of ours (the map reader's CannotRun included — `wave_tree` converts
        # it to NotRun at the seam, backlog #789), of mkt_isolate, or an I/O fault in the world. The clause loads
        # nothing, so it cannot itself raise (Codex r2). Anything else still crashes (Codex H2).
        lines.append(f"CANNOT RUN: {type(e).__name__ + ': ' if isinstance(e, OSError) else ''}{e}")
        refused = True
    finally:
        if root_fd is not None:         # whatever the driver did: it failed, raised, timed out or named no pid
            said, signalled, unasked = _stop_ours(port, world.root, os.fstat(root_fd), lsof)
            os.close(root_fd)
            lines.extend(f"    {s}" for s in said)
            if signalled:               # a server bound after step 4 looked still outlived the driver
                not_met.append(4)
            if _pid_alive(pid) and pid not in signalled:
                lines.append(f"    teardown: pid {pid}, which --status named, is alive and not shown to be this run's: "
                             f"never signalled")
    if unasked:
        lines.append(f"CANNOT RUN: {unasked}")
    lines.extend(iso.ALWAYS)
    if refused:
        return Accepted(2, lines, records)
    rc = 2 if unasked else 1 if not_met else 0
    ends = (["CANNOT RUN: the teardown"] if unasked else []) + (
        [f"NOT MET: step {', '.join(map(str, sorted(set(not_met))))}"] if not_met else [])
    lines.append(f"acceptance: rc {rc} — " + ("; ".join(ends) or "every step MET"))
    return Accepted(rc, lines, records)


def accept_main(argv, wave: Wave) -> int:
    """`--wave N --acceptance --world <dir> [--port <n>]`, for `wave` (`WAVES[N]`). Every refusal prints on stdout, where `acceptance` prints its own:
    one channel holds both layers (backlog #789). The port's range is `mkt_isolate.port_reason`'s alone — one bound,
    one place; only the not-a-number refusal is here, which `port_reason` cannot see. Any exception an acceptance lets
    out is the one outer seam's, caught inside the outermost `isolated()` so its reporter never sees it (backlog #1016
    r3 CL-1): one `CANNOT RUN: <class>: <message>` line, each of the exception's notes `; `-joined
    onto it (`served()`'s teardown leftover rides a KeyboardInterrupt as a note, backlog #1016 r2 CX-1), and rc 2, never 1 (architecture review
    2026-12-22 §3.2) — any BaseException, so a callee's SystemExit(1) or a KeyboardInterrupt ends the run rc 2 too,
    never an exit 1 with no item NOT MET; and every item already judged (`judged`, which the acceptance fills as it
    goes) is printed first, so a judged NOT MET stays visible (backlog #1016 CX-2)."""
    opts = dict(zip(argv[::2], argv[1::2]))
    if len(argv) % 2 or set(opts) - {"--world", "--port"} or "--world" not in opts:
        print(__doc__.strip().splitlines()[-1].strip())
        return 2
    try:
        port = int(opts["--port"]) if "--port" in opts else None
    except ValueError:
        print(f"CANNOT RUN: --port {opts['--port']!r} is not a number")
        return 2
    import fixture_git      # noqa: E402 — the tree is a git repository built under a fixture identity
    judged: list = []

    def cannot_run(e: BaseException) -> int:
        said = f"{type(e).__name__}: {e}" if str(e) else type(e).__name__     # KeyboardInterrupt has no message
        said = "; ".join([said, *map(str, getattr(e, "__notes__", ()))])   # served()'s teardown leftover (backlog #1016 r2 CX-1)
        print("\n".join([_printable(ln) for _, ln in sorted(judged)] + [_printable(f"CANNOT RUN: {said}")]))
        return 2
    try:
        with fixture_git.isolated(HOME=str(Path(opts["--world"]).resolve())):
            try:
                got = wave.accept(opts["--world"], port, judged)
            except BaseException as e:  # noqa: BLE001 — the ONE outer seam (§3.2): anything nobody named is CANNOT RUN, rc 2
                # caught INSIDE isolated(): at the CLI its block is the outermost, whose reporter would print the
                # suite's '[FAIL] ended early' line and rewrite a SystemExit()/(0) to a bare SystemExit(1) (r3 CL-1/CL-2)
                return cannot_run(e)
    except BaseException as e:  # noqa: BLE001 — the same seam, for a raise out of isolated()'s own setup or teardown
        return cannot_run(e)
    print("\n".join(got.lines))
    return got.rc


def _accept_wave1(world_dir, port, judged=None) -> Accepted:
    """Wave 1's acceptance run: its tree, with the first page's fragment, staged in `world_dir`. `judged` is unused:
    wave 1's `acceptance` keeps its own lines and catches its own refusals (backlog #1016 CX-2 is wave 2's)."""
    return acceptance(lambda dst: wave_tree(1, REPO, dst, files={FRAGMENT_FILE: FIRST_FRAGMENT}), world_dir, port)


# ------------------------------------------------------------------------------------- wave 2's targets (plan Task 6)
# Thirteen targets (spec §5, *What each cut must keep true*; the plan's two amendments of 2026-12-19). The red-before
# ones run in a wave-2 world (`wave2_world`): a `build_world` world whose HOME is not the page root. The regression
# guards run over a copy of this repository's tracked files (`here_tree`), each with a planted item and a control run
# with nothing planted, so a guard cannot pass vacuously (behaviour 5).
WAVE2 = "explain-wave-2"
BASE_COMMIT = "1b995b75"
GENERATOR = "scripts/gen-backlog-page.py"
BACKLOG = "docs/backlog.md"
TEMPLATE = "scripts/backlog-template.md"      # Task 12's shipped template
REFUSED_NO_BACKLOG = 2                        # Task 12's named refusal rc
TRAY_DRIVER = "scripts/explain-tray-drive.mjs"  # Task 15's
PAGE_SLUG = "backlog-table"                     # the path the wave-1 server serves the page at (Task 11)
WAVE2_ALLOW = ("python3", "git", "node", "sh")
# Until Task 7 (cut E) every generator run in a wave-2 world dies loading the features checker, which the subset does
# not carry. A target that fails for that reason says so by name, never with the raw traceback (the brief, point 6).
CUT_E = "the generator cannot load check-features (cut E, Task 7)"


def cut_e(out: str) -> bool:
    return "Traceback" in out and "check-features.py" in out


def _said_out(rc, out) -> str:
    return f"rc {rc} — " + (CUT_E if cut_e(out) else _tail(out))


def wave2_closed_rule(obs):
    """`w2-closure`: rc 0, and no `gap:` and no `REFUSED:` line (spec §5, done item 1's words)."""
    lines = obs["lines"]
    bad = [ln for ln in lines if ": gap: " in ln or ln.startswith("REFUSED:")]
    return obs["rc"] == 0 and not bad, _subset_said(obs) + (f" — {bad[0]}" if bad and ": gap: " not in bad[0] else "")


def no_backlog_rule(obs):
    """`w2-no-backlog-refusal`: the named refusal rc, no `Traceback`, and ONE line naming both the missing backlog and
    the shipped template."""
    rc, out = obs["rc"], obs["out"]
    if cut_e(out):
        return False, f"rc {rc} — {CUT_E}"
    lines = [ln for ln in out.splitlines() if ln.strip()]
    both = [ln for ln in lines if BACKLOG in ln and TEMPLATE in ln]
    trace = "Traceback" in out
    ok = rc == REFUSED_NO_BACKLOG and not trace and len(both) == 1
    return ok, (f"rc {rc}" + (", a Traceback" if trace else "")
                + ("" if both else f", no line names both {BACKLOG} and {TEMPLATE}") + f" — {_tail(out)}")


def under_root_rule(obs):
    """`w2-page-under-project-root`: the page's resolved path is inside the world's page root, a file IS at that path
    (`made`, the caller's observation: a `wrote <path>` line with nothing written is not a page, r1 CX-3), and nothing
    is at the old default destination `<HOME>/explainers/backlog-table.html`. The run wrote the page: one that was there
    before it is not taken for its page (`_page_age_faults`, backlog #1150)."""
    rc, out, page, made = obs["rc"], obs["out"], obs["page"], obs["made"]
    if cut_e(out):
        return False, f"rc {rc} — {CUT_E}"
    inside = page is not None and Path(os.path.realpath(page)).is_relative_to(os.path.realpath(obs["root"]))
    old = _page_age_faults("the generator", obs) if made else []
    ok = rc == 0 and inside and made and not obs["home_page"] and not old
    return ok, (f"rc {rc}, page {page or 'not named'} " + ("inside" if inside else "NOT inside") + " the page root"
                + ("" if made or page is None else ", and no file is at it")
                + (", <HOME>/explainers/backlog-table.html EXISTS" if obs["home_page"] else "")
                + "".join(f", {fault}" for fault in old))


W2_MARK = "w2mark-"
# The content literals of this repository's generator, each planted with `W2_MARK<name>` in its text values. Keys are
# left alone (a row number, a root slug, a relation): planting there would break the lookup, not show the content.
PLANT_LITERALS = r'''
def _w2_plant(value, mark, last_only=False):
    if isinstance(value, str):
        return value + " " + mark
    if isinstance(value, tuple):
        return tuple(_w2_plant(v, mark) if (i == len(value) - 1 or not last_only) and isinstance(v, str) else v
                     for i, v in enumerate(value))
    if isinstance(value, list):
        return [_w2_plant(v, mark) if isinstance(v, (str, tuple, list, dict)) else v for v in value]
    if isinstance(value, dict):
        return {k: _w2_plant(v, mark) for k, v in value.items()}
    return value
_W2_PLANTED = []
for _w2_name, _w2_last in (("SUMMARIES", False), ("GROUPS", False), ("ANSWERS", False), ("ROOTS", False),
                           ("DEPENDS", True)):
    if isinstance(globals().get(_w2_name), (dict, list)):
        _w2_old = globals()[_w2_name]
        if _w2_name == "GROUPS":
            _w2_new = [(t + " MARK" + _w2_name, f + " MARK" + _w2_name, *rest) for t, f, *rest in _w2_old]
        elif _w2_name == "DEPENDS":
            _w2_new = {k: _w2_plant(v, "MARK" + _w2_name, last_only=True) for k, v in _w2_old.items()}
        else:
            _w2_new = {k: _w2_plant(v, "MARK" + _w2_name) for k, v in _w2_old.items()}
        if isinstance(_w2_old, dict):
            _w2_old.clear(); _w2_old.update(_w2_new)
        else:
            _w2_old[:] = _w2_new
        _W2_PLANTED.append(_w2_name)
'''.replace("MARK", W2_MARK)
MAIN_GUARD = '\nif __name__ == "__main__":'


def insert_before_main(text: str, code: str, rel: str) -> str:
    """`code` placed just before the script's `if __name__ == "__main__":` — it runs at import, before `main`."""
    i = text.rfind(MAIN_GUARD)
    if i < 0:
        raise NotRun(f"{rel} has no `if __name__ == \"__main__\":` line to plant before")
    return text[:i] + "\n" + code + text[i:]


def fixture_backlog(first: int, last: int, word: str) -> str:
    """A backlog of invented open rows `first..last`, each titled `<word> item <n>` — written new, quoting nothing."""
    rows = "\n".join(f"| {n} | 🟠 **{word} item {n}** — invented words about nothing | a.ts | S | (tooling) | open |"
                     for n in range(first, last + 1))
    return ("## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n|---|------|---------|------|--------|--------|\n"
            + rows + "\n")


FOREIGN_SETS = ((1, 40, "Kestrel"), (41, 80, "Lantern"))


def foreign_rule(obs):
    """`w2-no-foreign-content`: neither page holds a planted marker, each holds every row number and title of its own
    backlog, and the two pages do not render the same row set. All five content keys must have been planted
    somewhere (the literals and/or this repository's data file): a key not planted can leak with no marker (r1 R3)."""
    pages = obs["pages"]
    crashed = [p for p in pages if cut_e(p["out"])]
    if crashed:
        return False, f"rc {crashed[0]['rc']} — {CUT_E}"
    unplanted = [k for k in CONTENT_KEYS if k not in obs["planted"]]
    if unplanted:
        return False, f"nothing planted into {', '.join(unplanted)}: no marker could show that content leaking"
    unwritten = [p for p in pages if p["rc"] != 0 or p["html"] is None]
    if unwritten:
        return False, f"a page was not written: {_said_out(unwritten[0]['rc'], unwritten[0]['out'])}"
    said, rowsets = [], []
    for p in pages:
        html = p["html"]
        marks = sorted(set(re.findall(re.escape(W2_MARK) + r"[A-Z]+", html)))
        rows = {int(n) for n in re.findall(r'id="i(\d+)"', html)}
        missing = sorted(n for n, title in p["own"].items() if n not in rows or title not in html)
        rowsets.append(frozenset(rows))
        if marks:
            said.append(f"a page holds {', '.join(marks)}")
        if missing:
            said.append(f"a page lacks {len(missing)} of its own rows (#{missing[0]} first)")
    if len(rowsets) == 2 and rowsets[0] == rowsets[1]:
        said.append("the two pages render the same row set")
    return not said, ("; ".join(said) or f"no marker in either page ({', '.join(obs['planted'])} planted), each "
                                          f"page holds its own rows, the row sets differ")


SENT = "✓ Sent"   # how the page's `send` opens #sentnote on success; the sentence after it is the page's to word


def sent_note(note) -> bool:
    """`#sentnote` is the page's success sentence: exactly `✓ Sent`, or `✓ Sent` ending its sentence with `.` (the page
    writes "✓ Sent. The session is watching…"). A bare prefix would take "✓ Sent failed" (r1 CX-6)."""
    return isinstance(note, str) and (note == SENT or note.startswith(SENT + "."))


def tray_rule(obs):
    """`w2-tray-on-first-page` (done item 3): the first page holds `id="qbox"`, the click sends a POST to `/questions`
    (the page's own `/_rev` and `/_stale` polls are not counted), `#sentnote` reads `✓ Sent` (the whole word, then end or
    `.`: the page writes "✓ Sent. The session is watching questions.md — …", `sent_note`), and the marker is in the world's `questions.md`. A page the
    server did not answer with 200 was never driven, and says so. The tray's own observation, `obs["tray"]`
    (`serve_and_drive`), is `need`ed here: a tray that could not be driven is item 3 NOT RUN by construction."""
    obs = {**obs, **need(obs.get("tray", {}))}
    if obs.get("gen") is not None:
        rc, out = obs["gen"]
        if rc != 0:
            return False, f"the generator did not write the first page: {_said_out(rc, out)}"
    if "status" in obs and obs["status"] != 200:
        return False, f"GET /{PAGE_SLUG} answered {obs['status']}: the tray was not driven"
    note = obs.get("sentnote")
    posts = [p for p in obs.get("posts") or [] if p.get("method") == "POST" and
             urllib.parse.urlsplit(p.get("url", "")).path == "/questions"]
    said = [] if obs["qbox"] else ['no id="qbox"']
    if obs["qbox"]:
        said += [] if posts else ["no POST to /questions"]
        said += [] if sent_note(note) else [f"#sentnote reads {note!r}"]
        said += [] if obs.get("marker_in_questions") else ["the marker is absent from questions.md"]
    return not said, "; ".join(said) or "qbox, one POST to /questions, ✓ Sent, the marker in questions.md"


NR_NAME = re.compile(r"^NOT RUN: (.+?) — ", re.M)
NR_COUNT = re.compile(r"^(\d+) cases NOT RUN$", re.M)


# explain wave 2 Task 13: cases a shipped suite must RUN in the world (they build their own world from the suite's own
# sample), so neither a NOT RUN line nor a missing `ok` line answers for them. Exact names: a rename is NOT MET, loudly.
MUST_RUN = {"scripts/gen-backlog-page.py": (
    "main RUN end to end takes the no-Ask-tray arm (one compose, it refuses)",
    "main RUN end to end reports the unread row on the terminal",
    "…and the page it wrote carries the INCOMPLETE box naming that row",
    "…and the page was written at all — an unread row does not stop the build",
    "the terminal carries the SAME qualified notes the page does",
    "layout: the card renders its body through layout_body")}


def suites_fresh_rule(obs):
    """`w2-suites-fresh` and done item 6: every suite the fetch ran (`fetch_suites_fresh`: the subset's own, beyond
    wave 1's; `fetch_every_suite`: all of them, r2 CX-1) exits 0 or 4 in the staged world, and a 4 names its NOT RUN
    cases (`NOT RUN: <name> — ` lines, as many as its `<k> cases NOT RUN` line says)."""
    suites = obs["suites"]
    if not suites:
        return False, "no shipped suite was found"
    bad = []
    for rel, (rc, out) in sorted(suites.items()):
        if rc == 4:
            names, count = NR_NAME.findall(out), NR_COUNT.findall(out)
            if not (names and count and int(count[-1]) == len(names)):
                bad.append(f"{rel} rc 4 without naming its NOT RUN cases")
        elif rc != 0:
            bad.append(f"{rel} {_said_out(rc, out)}")
        if rc in (0, 4):
            ran = set(re.findall(r"^  ok     (.+)$", out, re.M))
            bad += [f"{rel} did not RUN {n!r}" for n in MUST_RUN.get(rel, ()) if n not in ran]
    return not bad, "; ".join(bad) or f"{len(suites)} suites, each rc 0 or 4 with its NOT RUN cases named"


@dataclass(frozen=True)
class PageFacts:
    summaries: dict
    groups: dict
    edges: frozenset


# The number cell holds only `#N</a>` and an optional severity dot: a wider `.*?` let one row's match run into the next
# row and swallow it (measured on the page at 1b995b75: 452 of its 533 rows read, the rest skipped silently).
ROW_CELL = re.compile(r'<td class="mono"><a href="#i(\d+)">#\d+</a>(?:<span[^>]*></span>)?</td><td(?: class="what")?>'
                      r'(.*?)(?:<span class="dep|</td>)', re.S)
GROUP_SECTION = re.compile(r'<section class="grp">(.*?)</section>', re.S)
EDGE = re.compile(r"([a-z0-9_]+) --&gt;\|([^|]*)\| item(\d+)")


def page_facts(html: str) -> PageFacts:
    """What done item 8 compares on a backlog page: each row's summary, each group's title and its members in order,
    and the dependency map's edges (row, root, relation) — the relation label is part of each `DEPENDS` value."""
    summaries: dict = {}
    for n, text in ROW_CELL.findall(html):
        summaries.setdefault(int(n), text)
    groups = {}
    for sec in GROUP_SECTION.findall(html):
        title = re.search(r"<h3>(.*?)</h3>", sec, re.S)
        table = re.search(r'<table class="glist">(.*?)</table>', sec, re.S)
        if title:
            groups[title.group(1)] = tuple(int(n) for n in re.findall(r'<td class="mono"><a href="#i(\d+)"',
                                                                         table.group(1) if table else ""))
    return PageFacts(summaries, groups, frozenset((int(n), root, rel) for root, rel, n in EDGE.findall(html)))


def facts_diff(a: PageFacts, b: PageFacts) -> list:
    """One line per set that differs: the summaries, the groups and their members, the edges."""
    out = []
    rows = sorted(n for n in set(a.summaries) | set(b.summaries) if a.summaries.get(n) != b.summaries.get(n))
    if rows:
        out.append(f"{len(rows)} summaries differ (#{rows[0]} first)")
    titles = sorted(t for t in set(a.groups) | set(b.groups) if a.groups.get(t) != b.groups.get(t))
    if titles:
        out.append(f"{len(titles)} groups differ ({titles[0][:40]!r} first)")
    if a.edges != b.edges:
        out.append(f"{len(a.edges ^ b.edges)} edges differ")
    return out


def home_unchanged_rule(obs):
    """`w2-home-page-unchanged` (done item 8): the page at `BASE_COMMIT` and today's, over the old backlog, have equal
    summaries, groups with members, and edges — and none of the three is empty (an empty page is no comparison)."""
    for side in ("before", "after"):
        rc, out = obs[side + "_run"]
        if rc != 0:
            return False, f"the {side} page was not written: {_said_out(rc, out)}"
    a, b = obs["before"], obs["after"]
    empty = [k for k in ("summaries", "groups", "edges") if not getattr(a, k) or not getattr(b, k)]
    diff = facts_diff(a, b)
    return not diff and not empty, ("; ".join(diff + [f"no {k} read" for k in empty])
                                    or f"{len(a.summaries)} summaries, {len(a.groups)} groups, {len(a.edges)} edges "
                                       f"equal at {BASE_COMMIT} and now")


def planted_refused_rule(what: str):
    """A guard: the control run (nothing planted) is rc 0, and the planted run is rc non-zero naming `obs["name"]`.
    A plant that reached no location (`obs["where"]` empty) is NOT MET: no run can show what was never planted. A
    decoy (stage "data", r2 R7) named by the planted run is NOT MET: the reader went back to the literal.
    r4 R13: `obs["name"]` may be a dict {label: text} of SEVERAL observations (G3's stale ROOTS key and stale DEPENDS
    root); each must be named by the planted run and none by the control, and `obs["decoy"]` may be a tuple."""
    def rule(obs):
        if not obs["where"]:
            return False, obs.get("why") or NOTHING_TO_PLANT
        (crc, cout), (prc, pout) = obs["control"], obs["planted"]
        names = obs["name"] if isinstance(obs["name"], dict) else {what: obs["name"]}
        decoy = obs.get("decoy")
        for d in (decoy,) if isinstance(decoy, str) else decoy or ():
            if d in pout:
                return False, f"{STILL_READS_LITERAL}: the planted run names the decoy `{d}` — {_tail(pout)}"
        missed = [f"{lb} `{t}`" for lb, t in names.items() if t not in pout]
        early = [f"{lb} `{t}`" for lb, t in names.items() if t in cout]
        ok = crc == 0 and prc != 0 and not missed and not early
        return ok, (f"control rc {crc}" + ("" if crc == 0 else f" ({_tail(cout)})")
                    + (f", control already names {', '.join(early)}" if early else "") + f", planted {what} rc {prc}"
                    + (f", {', '.join(missed)} NOT named" if missed
                       else f", named {', '.join('`' + t + '`' for t in names.values())}") + f" — {_tail(pout)}")
    return rule


def goals_reads_rule(obs):
    """`w2-goals-still-reads` (clause 1): a root slug planted in the data reaches its card's backlog band, and the
    control run (nothing planted) shows no such chip. Nothing to plant into is NOT MET, and so is any decoy text —
    its chip, or its root (r3 R12) — anywhere in the planted run, fragment or output (stage "data", r2 R7: the reader
    went back to the literal)."""
    if not obs["where"]:
        return False, obs.get("why") or NOTHING_TO_PLANT
    (crc, cout, cfrag), (prc, pout, pfrag) = obs["control"], obs["planted"]
    decoy = obs.get("decoy")
    for d in (decoy,) if isinstance(decoy, str) else decoy or ():
        if d in pfrag or d in pout:
            return False, f"{STILL_READS_LITERAL}: the planted run shows the decoy `{d}`"
    chip, card = obs["chip"], obs["card"]

    def in_card(frag):
        i = frag.find(f'id="{card}"')
        if i < 0:
            return None
        j = frag.find("<article", i + 1)
        return chip in frag[i:j if j > 0 else len(frag)]
    seen, before = in_card(pfrag), in_card(cfrag)
    ok = crc == 0 and prc == 0 and seen is True and before is False
    return ok, (f"control rc {crc}, planted rc {prc}, "
                + (f"no card {card}" if seen is None else f"`{chip}` {'in' if seen else 'NOT in'} card {card}")
                + (", and already in the control" if before else ""))


# A crash, not a refusal: a `Traceback` line, or an uncaught exception's own line (`KeyError: 'ROOTS'`).
CRASH_LINE = re.compile(r"^(?:Traceback\b|[A-Za-z_][\w.]*(?:Error|Exception): )", re.M)
NAMES_ROOTS = re.compile(r"\b(?:roots|depends)\b", re.I)
# What makes a line naming roots/depends a refusal of the INPUT (r3 R11, one rule): the same line names the data file
# AND says it lacks something. `roots` beside an unrelated failure, or beside the file with no negation, is not one.
NAMES_DATA_FILE = re.compile(r"backlog-page\.json|data file", re.I)
NAMES_NEGATION = re.compile(r"missing|lacks|\bno |absent|not found|neither", re.I)


def goals_refuses_rule(obs):
    """`w2-goals-refuses-missing` (clause 2): given a data file with no ROOTS/DEPENDS, gen-goals-page refuses — rc
    non-zero; no traceback (a crash naming `ROOTS` is not a refusal; r1 R5); and ONE non-crash line naming roots or
    depends (any case), the data file (`backlog-page.json`, or the words "data file") and a negation (r3 R11). A
    `CANNOT RUN` line counts only when it meets that same line test — behaviours 2/8's idiom, so a loader shared by
    the three readers cannot leave this target red forever (r3 R11; r2 R8 refused every such line). Today it writes
    the fragment silently (spec §4 finding 8)."""
    rc, out = obs["rc"], obs["out"]
    crash = CRASH_LINE.search(out) is not None
    named = any(NAMES_ROOTS.search(ln) and NAMES_DATA_FILE.search(ln) and NAMES_NEGATION.search(ln)
                and not CRASH_LINE.match(ln) for ln in out.splitlines())
    return rc != 0 and named and not crash, (
        f"rc {rc}" + (", a traceback, not a refusal" if crash else "")
        + ("" if named else ", no line names roots/depends with the data file and a negation")
        + f" — {_tail(out)}")


# ------------------------------------------------------------------------------ wave 2's fetches
def wave2_world(ctx, name, files=None, allow=WAVE2_ALLOW):
    """(world, tree): a fresh `build_world` world allowing `allow`, and beside it a wave-2 tree (the subset's files,
    plus `files`)."""
    iso = _mkt_isolate()
    base = Path(tempfile.mkdtemp(prefix=name, dir=ctx.scratch))
    try:
        world = iso.build_world(base / "world", list(allow))
    except iso.CannotRun as e:
        raise NotRun(f"the wave-2 world cannot be built: {e}") from e
    return world, wave_tree(2, ctx.src, base / "tree", files=files)


def world_child(world, tree, argv, timeout=120, port=None):
    """(rc, output) of the world's `python3 <argv>` in the tree, under the world's own env, with
    `EXPLAINER_SERVE_ROOT` the tree's page root (never under the world's HOME); with a port, `EXPLAINER_SERVE_PORT`
    too (the wave-1 server, Task 15)."""
    env = {**world.env, "EXPLAINER_SERVE_ROOT": str(tree / PAGE_ROOT),
           **({} if port is None else {"EXPLAINER_SERVE_PORT": str(port)})}
    return _child(world.bindir / "python3", argv, tree, env, timeout, " in the wave-2 world")


def wrote_path(out: str) -> "str | None":
    """The path that the first `wrote` line of a generator's output names, or None when no line does. The path may hold
    spaces and brackets. The generators put their note after it, two spaces and then brackets to the line's end: so the path
    ends at the LAST two spaces and a `(` of a line that ends with `)`, and any other line is the path to its end.
    BOUND: a path that itself ends in such a part, with no note after it, is cut there; the two page generators always
    print a note for a page. `wrote fragment <path>`, a line of `--fragment-only`, is not one of a page: do not read it here."""
    m = re.search(r"^wrote (.+)$", out, re.M)
    line = m and m.group(1)
    return line.rpartition("  (")[0] or line if line and line.endswith(")") else line


def fetch_closure2(ctx):
    return subset_fetch(ctx.src, WAVE2)


def fetch_no_backlog(ctx):
    world, tree = wave2_world(ctx, "nobl")
    if (tree / BACKLOG).exists():
        raise NotRun(f"the wave-2 tree carries {BACKLOG}")
    rc, out = world_child(world, tree, [GENERATOR])
    return {"rc": rc, "out": out}


def fetch_under_root(ctx, begin=lambda tree: None):
    """What `under_root_rule` reads of one run of the generator in a new tree, to which `begin` was given before the run."""
    world, tree = wave2_world(ctx, "under", files={BACKLOG: fixture_backlog(*FOREIGN_SETS[0])})
    begin(tree)
    seen = written_by_run(tree, lambda: world_child(world, tree, [GENERATOR]), wrote_page)
    rc, out = seen["ran"]
    return {**seen, "rc": rc, "out": out, "root": str(tree / PAGE_ROOT), "made": seen["after"] is not None,
            "home_page": (world.home / "explainers" / "backlog-table.html").exists()}


def fetch_foreign(ctx):
    """The markers go into this repository's content wherever it lives (r1 R1, R3): the generator's literals (the
    staged generator is this repository's, so they are planted there, at import), and this repository's data file —
    planted in memory, and written over the staged copy only when the subset shipped one (the spec's mutation "ship
    this repository's data file"). A key in neither location is reported unplanted, and the rule refuses."""
    pages, planted = [], set()
    data = None
    if (ctx.src / DATA_FILE).is_file():
        data = _read_data(ctx.src / DATA_FILE)
        planted |= set(plant_data(data))
    for first, last, word in FOREIGN_SETS:
        world, tree = wave2_world(ctx, f"foreign{first}", files={BACKLOG: fixture_backlog(first, last, word)})
        if data is not None and (tree / DATA_FILE).is_file():
            (tree / DATA_FILE).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        gen = tree / GENERATOR
        gen.write_text(insert_before_main(gen.read_text(), PLANT_LITERALS
                                          + '\nprint("w2 planted: " + ",".join(_W2_PLANTED))\n', GENERATOR))
        page = tree / "w2-page.html"
        rc, out = world_child(world, tree, [GENERATOR, "--out", str(page)])
        said = re.findall(r"^w2 planted: (.*)$", out, re.M)
        planted |= set(said[-1].split(",")) if said else set()
        pages.append({"rc": rc, "out": out, "html": page.read_text() if page.is_file() else None,
                      "own": {n: f"{word} item {n}" for n in range(first, last + 1)}})
    return {"pages": pages, "planted": [k for k in CONTENT_KEYS if k in planted]}


def _jsdom_present(src: Path) -> bool:
    return (src / "node_modules" / "jsdom" / "package.json").is_file()


TRAY_TIMEOUT = 60       # s: the driver waits up to 15 s for #sentnote; the rest is jsdom's start and the page's load


DRIVE_KEYS = ("qbox", "posts", "sentnote", "error")


def _drive_shape(got) -> str:
    """'' when `got` is the driver's one object, `{qbox, posts: [{url, method, body}], sentnote, error}` — every key
    present, no other (r1 CX-7) — else what is wrong with it."""
    if not isinstance(got, dict):
        return "no JSON object"
    if sorted(got) != sorted(DRIVE_KEYS):
        return f"an object whose keys are {sorted(got)}, not {list(DRIVE_KEYS)}"
    if not isinstance(got.get("qbox"), bool):
        return "no boolean qbox"
    posts = got.get("posts")
    if not isinstance(posts, list) or not all(isinstance(p, dict) and isinstance(p.get("url"), str)
                                              and isinstance(p.get("method"), str) and "body" in p
                                              and (p["body"] is None or isinstance(p["body"], str)) for p in posts):
        return "posts that are not a list of {url, method, body}"
    bad = [k for k in ("sentnote", "error") if got.get(k) is not None and not isinstance(got[k], str)]
    return f"a {bad[0]} that is neither text nor null" if bad else ""


def tray_drive(url: str, marker: str, timeout: float = TRAY_TIMEOUT, *, run=subprocess.run, node="node",
               src=REPO) -> dict:
    """Task 15's driver, `node scripts/explain-tray-drive.mjs <url> <marker>`, run from `src` (jsdom resolves from its
    `node_modules`) and OUTSIDE any staged world, as the instrument's liveness probes are. Returns its one JSON object,
    validated: its stdout is that ONE line. The driver not starting (rc 2: no jsdom, the page not fetched), no Node, a timeout, any other rc, or an
    object of another shape is NotRun, named — never an observation. `run` is a case's stand-in."""
    try:
        r = run([node, str(src / TRAY_DRIVER), url, marker], cwd=src, capture_output=True, text=True,
                timeout=timeout, stdin=subprocess.DEVNULL)
    except FileNotFoundError:
        raise NotRun(f"{node} is not installed: the tray is driven in jsdom") from None
    except subprocess.TimeoutExpired:
        raise NotRun(f"the tray driver did not finish within {timeout} s") from None
    said = (r.stdout or "").strip().splitlines()
    try:
        got = json.loads(said[-1]) if said else None
    except ValueError:
        got = None
    if r.returncode == 2:
        why = got.get("error") if isinstance(got, dict) else None
        raise NotRun(f"the tray driver could not start: {why or _tail((r.stdout or '') + (r.stderr or ''))}")
    if r.returncode != 0:
        raise NotRun(f"the tray driver exited {r.returncode}: {_tail((r.stdout or '') + (r.stderr or ''))}")
    # r1 CX-7: stdout carries the ONE object and nothing else
    bad = f"{len(said)} lines, not one object" if len(said) > 1 else _drive_shape(got)
    if bad:
        raise NotRun(f"the tray driver printed {bad}: {_tail(r.stdout or '')}")
    return got


def world_launch(world, tree, ps="ps"):
    """`served`'s launch for the world's tree: the world's `python3` under the world's env, `EXPLAINER_SERVE_ROOT` the
    tree's page root, `EXPLAINER_SERVE_PORT` the port. The START alone runs on a bin of its own — every entry of the
    world's `bin/` plus `ps` (`ps` found on THIS process's PATH; architecture review 2026-12-22 D1): the server's
    parent stamps its claim with `ps`, and `WAVE2_ALLOW` is not widened, so items 1-6 reach what they reached. A
    host with no `ps` (or a case's `ps` naming none) gets no link, and the server says it could not claim."""
    start_bin = Path(tempfile.mkdtemp(prefix="start-bin-", dir=world.root))
    for e in sorted(Path(world.bindir).iterdir()):
        os.symlink(os.readlink(e) if e.is_symlink() else e, start_bin / e.name)
    found = shutil.which(ps)
    if found and not (start_bin / "ps").exists():
        os.symlink(found, start_bin / "ps")

    def launch(argv, port, start):
        bindir = start_bin if start else Path(world.bindir)
        env = {**world.env, "EXPLAINER_SERVE_ROOT": str(tree / PAGE_ROOT), "EXPLAINER_SERVE_PORT": str(port),
               **({"PATH": str(start_bin)} if start else {})}
        return [str(bindir / "python3"), *argv], tree, env
    return launch


def world_served(world, tree, find_port=None, ps="ps"):
    """The wave-1 server of the world's tree, run by the world's python3 under the world's env (`world_launch`),
    serving the tree's page root on a free port (`find_port`, else `port_finder`); `served`'s start and teardown. No
    server file is NotRun (done item 7: CANNOT RUN, rc 2)."""
    if not (tree / SERVER).is_file():
        raise NotRun(f"no server file: the world's tree has no {SERVER}")
    return served(tree, launch=world_launch(world, tree, ps), find_port=find_port)


def serve_and_drive(serve, root: Path, drive=tray_drive, marker=None, page=None, slug=PAGE_SLUG) -> dict:
    """Done items 7 and 3 over ONE started server: `serve` is a context manager yielding `Started` and stopping the
    server on every exit path; `root` is the page root it serves. `GET /backlog-table` (its status, and whether the
    body OPENS with the built file's bytes — the server appends its Ask panel, footer and live-reload client after
    them, `page_body`), then — only when that GET answered 200 with a tray — the tray driven at that URL
    with a fresh marker, then `<root>/questions.md` read for the marker. `slug` is
    the page's own name (wave 3 serves `features`). `page`, when given, is the path item 2
    accepted ("" when the generator named none): `same_page` says whether it IS the file served at `/backlog-table`
    (r2 CX-3: items 2 and 7 observe ONE page). The tray's observation is `obs["tray"]`, an `attempt` value of its
    own — what the driver returned, or a `Failed` carrying why — which item 3's rule `need`s (backlog #1016 CX-1)."""
    marker = marker or f"w2-tray-{os.urandom(8).hex()}"
    built = root / f"{slug}.html"
    same = {} if page is None else {"page": page, "same_page": bool(page) and Path(page).is_file() and built.is_file()
                                    and os.path.samefile(page, built)}
    with serve as st:
        status, text = request(st.port, "GET", f"/{slug}")
        body = built.read_bytes().decode("utf-8", "replace") if built.is_file() else None
        obs = {**same, "start": (st.rc, st.out), "status": status, "said": "" if status == 200 else text,
               "body_is_file": status == 200 and bool(body) and text.startswith(body), "qbox": status == 200 and 'id="qbox"' in text}
        if obs["qbox"]:     # the tray's own observation, carried (§3.2; backlog #1016 CX-1): item 7's survives it
            obs["tray"] = attempt(lambda: drive(f"http://127.0.0.1:{st.port}/{slug}", marker),
                                  "the tray could not be driven: ")
        q = root / "questions.md"
        obs["marker_in_questions"] = q.is_file() and marker in q.read_text(encoding="utf-8", errors="replace")
    return obs


def served_rule(obs):
    """Done item 7: the wave-1 server answers `/backlog-table` with 200, its body opening with the bytes of the page
    item 2 built (what the server appends after them is its own)."""
    st, same, one = obs["status"], obs["body_is_file"], obs.get("same_page", True)
    start_rc, start_out = obs.get("start") or (0, "")
    text = (f"GET /{PAGE_SLUG}: {st}" + (", the body opens with the built file" if same else ", the body does NOT open with the built file")
            + ("" if one else f"; the page item 2 accepted ({obs.get('page') or 'none named'}) is NOT the file served "
                              f"at /{PAGE_SLUG}")
            + ("" if st == 200 else f" — {_tail(obs.get('said') or '')}")
            + ("" if start_rc == 0 else f"; the server's start: {_said_out(start_rc, start_out)}"))
    return st == 200 and same and one, text


def fetch_tray(ctx, node=shutil.which, jsdom=_jsdom_present, first_page=None, drive=None):
    """The first page, written in a wave-2 world to the generator's own default destination (`default_out`, Task 11:
    the world's page root); then served by the wave-1 server started IN the world, and the page's own `send` handler
    driven in jsdom by Task 15's driver at that URL (`serve_and_drive`). No Node, no jsdom or no driver is NOT RUN,
    named. `first_page` ((rc, out), html) and `drive` are a case's stand-ins."""
    world = tree = None
    if first_page is None:
        world, tree = wave2_world(ctx, "tray", files={BACKLOG: fixture_backlog(*FOREIGN_SETS[0])})
        rc, out = world_child(world, tree, [GENERATOR])
        page = tree / PAGE_ROOT / f"{PAGE_SLUG}.html"
        html = page.read_text(encoding="utf-8", errors="replace") if page.is_file() else ""
    else:
        (rc, out), html = first_page
    obs = {"gen": (rc, out), "qbox": 'id="qbox"' in html}
    if rc != 0 or not obs["qbox"]:
        return obs
    if node("node") is None:
        raise NotRun("node is not installed: the tray is driven in jsdom")
    if not jsdom(ctx.src):
        raise NotRun("jsdom is not installed (node_modules/jsdom)")
    if not (ctx.src / TRAY_DRIVER).is_file():
        raise NotRun(f"the tray driver {TRAY_DRIVER} is not in {ctx.src}")
    if world is None:
        raise NotRun("a stand-in first page has no world to serve it from")
    got = serve_and_drive(world_served(world, tree), tree / PAGE_ROOT, drive or functools.partial(tray_drive, src=ctx.src))
    return {**obs, **got, **need(got.get("tray", {}))}


def _subset_scripts(src: Path, subset: str) -> set:
    css = _css()
    m = css.load_map(src / MAP, src)
    by_id = {c["id"]: c for c in m.components}
    return set().union(*(css.component_files(m, by_id[c], src) for c in m.subsets[subset]["components"]))


def fetch_suites_fresh(ctx):
    """Each suite the wave-2 subset ships beyond wave 1's (a `.py` file offering `--self-test`), run in a wave-2 world
    with no backlog of this repository."""
    try:
        rels = sorted(r for r in _subset_scripts(ctx.src, WAVE2) - _subset_scripts(ctx.src, SUBSET)
                      if r.endswith(".py") and "--self-test" in (ctx.src / r).read_text(encoding="utf-8"))
    except (_css().Refused, _css().CannotRun, KeyError) as e:
        raise NotRun(f"the map {MAP} cannot name the wave-2 suites: {e}") from e
    world, tree = wave2_world(ctx, "suites")
    return {"suites": {rel: world_child(world, tree, [rel, "--self-test"], timeout=240) for rel in rels}}


def _shipped_suites(src: Path) -> list:
    """Every suite the wave-2 subset ships, wave 1's included (a `.py` file offering `--self-test`)."""
    try:
        files = _subset_scripts(src, WAVE2) | _subset_scripts(src, SUBSET)
    except (_css().Refused, _css().CannotRun, KeyError) as e:
        raise NotRun(f"the map {MAP} cannot name the shipped suites: {e}") from e
    return sorted(r for r in files if r.endswith(".py") and "--self-test" in (src / r).read_text(encoding="utf-8"))


def fetch_every_suite(ctx, suites=_shipped_suites, world=None, child=None):
    """Done item 6 (r2 CX-1: the spec's EVERY shipped suite, not `w2-suites-fresh`'s wave-2-only population): each
    suite of `suites(src)` run in ONE wave-2 world with no backlog of this repository. The world allows wave 1's
    acceptance programs (`ACCEPT_ALLOW`): wave 1's suites launch `lsof`, `ps`, `true` and the rest, as they do in wave
    1's own staged world. `world` and `child` are a case's stand-ins for `wave2_world` and `world_child`."""
    rels = suites(ctx.src)
    w, tree = (world or wave2_world)(ctx, "every", allow=ACCEPT_ALLOW)
    return {"suites": {rel: (child or world_child)(w, tree, [rel, "--self-test"], timeout=240) for rel in rels}}


def here_tree(ctx) -> Path:
    """A copy of this repository's tracked files, built once per run; the guards plant into it and restore it."""
    if "here" not in ctx.cache:
        ctx.cache["here"] = tracked_tree(ctx.src, Path(tempfile.mkdtemp(prefix="here", dir=ctx.scratch)) / "t")
    return ctx.cache["here"]


@contextlib.contextmanager
def planted(tree: Path, edits: dict):
    """`tree` with each `rel` rewritten by its edit (`text -> text`; a new file when absent), restored on exit."""
    saved: dict = {}
    try:
        for rel, edit in edits.items():
            p = tree / rel
            saved[rel] = p.read_text(encoding="utf-8") if p.is_file() else None
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(edit(saved[rel]), encoding="utf-8")
        yield tree
    finally:
        for rel, old in saved.items():
            if old is None:
                (tree / rel).unlink(missing_ok=True)
            else:
                (tree / rel).write_text(old, encoding="utf-8")


def _after_line(pattern: str, line: str, rel: str):
    """An edit: `line` inserted after the first line matching `pattern`."""
    def edit(text):
        m = re.search(pattern, text, re.M)
        if m is None:
            raise NotRun(f"{rel} has no line matching {pattern!r} to plant after")
        end = text.index("\n", m.end()) + 1
        return text[:end] + line + "\n" + text[end:]
    return edit


# Where this repository's page content lives (plan Task 8): the generator's literals today; from Task 8 also this
# file; from Task 10 this file only. A plant goes into EVERY location present at run time and creates neither (r1 R1).
DATA_FILE = "docs/backlog-page.json"
NOTHING_TO_PLANT = f"nothing to plant into: neither the generator's literal nor {DATA_FILE}'s key exists"
CONTENT_KEYS = ("SUMMARIES", "GROUPS", "ANSWERS", "ROOTS", "DEPENDS")


def has_literal(text, name: str) -> bool:
    """The generator text holds the module-level literal `name` (its `<name>... = {` or `= [` line)."""
    return text is not None and re.search(rf"^{name}\b[^\n]*= [{{\[]$", text, re.M) is not None


def _read_data(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise NotRun(f"{DATA_FILE} exists but cannot be read as JSON: {e}") from e


# Which location the three data guards' readers (check-anchors G3, gen-goals-page parse_roots, check-group-claims
# load_groups) read — DECLARED, because the world cannot tell (r2 R7): after plan Task 8 both the literal and the data
# file exist and the readers rightly read the literal; after Task 9 both exist and they must read the file. Plan
# Task 9 is the one edit that sets this to "data". Read ONLY by `main`, which hands it to the fetches through `Ctx`;
# every function that judges by stage takes it as a REQUIRED argument (r3 R9: a case that inherited this default turned
# red when Task 9 flipped it). In "literals" a plant goes into every location present (r1 R1); in
# "data" it goes into the data file ONLY, and a distinct DECOY goes into the literal while it exists, so a reader that
# went back to the literal (the spec's mutation "point … at the old location") reaches the decoy, not the plant.
READERS_STAGE = "data"
READERS_STAGES = ("literals", "data")
STILL_READS_LITERAL = "reader still reads the generator's literal"
# r3 R10: Task 10 deletes the literals; a stage still "literals" then means Task 9 skipped its flip.
FORGOTTEN_FLIP = ("READERS_STAGE is still 'literals' but the generator's literals are gone — plan Task 9 sets it to "
                  "'data'")


class Sites(typing.NamedTuple):
    """A data guard's plant: `edits` for `planted`; `where` names each location the plant went into (empty: nothing to
    plant into, and `why` says why); `decoy` is the decoy's text — or texts, a tuple (r3 R12) — when one went into the
    literal, else None."""
    edits: dict
    where: list
    decoy: str | tuple | None
    why: str


def plant_sites(tree: Path, names, literal_edit, data_edit, decoy, *, stage) -> Sites:
    """Stage "literals": `literal_edit` (text -> text) on the generator when it holds every literal in `names`, and
    `data_edit` (dict, changed in place) on `DATA_FILE` when it exists and holds every key (the names in lower case);
    with the literals gone and the data file there, nothing — `FORGOTTEN_FLIP` (r3 R10). Stage "data": `data_edit`
    only, and `decoy` = (text or texts, literal edit) planted into the literal when it exists. Neither location is
    created (r1 R1, r2 R7). `stage` is required (r3 R9)."""
    if stage not in READERS_STAGES:
        raise NotRun(f"READERS_STAGE {stage!r} is none of {READERS_STAGES}")
    edits, where = {}, []
    gen = tree / GENERATOR
    text = gen.read_text(encoding="utf-8") if gen.is_file() else None
    literal = all(has_literal(text, n) for n in names)
    keys = [n.lower() for n in names]
    data_file = (tree / DATA_FILE).is_file()
    if stage == "literals" and not literal and data_file:
        return Sites({}, [], None, FORGOTTEN_FLIP)
    if literal and stage == "literals":
        edits[GENERATOR] = literal_edit
        where.append(f"{GENERATOR} {'/'.join(names)}")
    if data_file and all(k in _read_data(tree / DATA_FILE) for k in keys):
        def edit(t, data_edit=data_edit):
            d = json.loads(t)
            data_edit(d)
            return json.dumps(d, indent=1, ensure_ascii=False) + "\n"
        edits[DATA_FILE] = edit
        where.append(f"{DATA_FILE} {'/'.join(keys)}")
    if stage == "literals":
        return Sites(edits, where, None, NOTHING_TO_PLANT)
    if not where:
        return Sites({}, [], None, f"stage data but no data file: {DATA_FILE} is missing" if not data_file
                     else f"stage data but {DATA_FILE} lacks {'/'.join(keys)}")
    if literal and decoy is not None:
        edits[GENERATOR] = decoy[1]
        return Sites(edits, where, decoy[0], "")
    return Sites(edits, where, None, "")


def _mark(value, tag: str):
    """Every string inside `value` (lists, dicts' values) with `W2_MARK<tag>` appended; keys and numbers left alone."""
    if isinstance(value, str):
        return f"{value} {W2_MARK}{tag}"
    if isinstance(value, list):
        return [_mark(v, tag) for v in value]
    if isinstance(value, dict):
        return {k: _mark(v, tag) for k, v in value.items()}
    return value


def plant_data(d: dict) -> list:
    """The data file's five content keys marked in place, as `PLANT_LITERALS` marks the literals: a `depends` value
    only in its note (its relation and root are looked up). Returns the names planted, in `CONTENT_KEYS` order."""
    done = []
    for name in CONTENT_KEYS:
        key = name.lower()
        if not isinstance(d.get(key), (dict, list)):
            continue
        if key == "depends":
            d[key] = {k: [*v[:-1], _mark(v[-1], name)] if isinstance(v, list) and v else v for k, v in d[key].items()}
        else:
            d[key] = _mark(d[key], name)
        done.append(name)
    return done


def _items_row(text: str, item: str) -> str:
    """`text` (a backlog) with one invented row appended to its Items table, numbered past every row, its other cells
    copied from the table's last row so only the item cell is new."""
    lines = text.splitlines(keepends=True)
    try:
        start = next(i for i, ln in enumerate(lines) if ln.startswith("## Items"))
    except StopIteration:
        raise NotRun(f"{BACKLOG} has no `## Items` table") from None
    last = start
    for i in range(start + 1, len(lines)):
        if lines[i].startswith("## "):
            break
        if re.match(r"^\| \d+ \|", lines[i]):
            last = i
    if last == start:
        raise NotRun(f"{BACKLOG}'s Items table holds no row")
    top = max(int(n) for n in re.findall(r"^\| (\d+) \|", text, re.M))
    cells = lines[last].rstrip("\n").split(" | ")
    row = " | ".join([f"| {top + 1}", item] + cells[2:]) + "\n"
    return "".join(lines[:last + 1] + [row] + lines[last + 1:])


W2_EPIC = "w2-no-such-node"
W2_ITEM = "🟠 **W2 planted row** — invented words"


def fetch_epic(ctx):
    tree = here_tree(ctx)
    runs = []
    for item in (W2_ITEM, W2_ITEM + f" ⟦kind: task · epic: {W2_EPIC}⟧"):
        with planted(tree, {BACKLOG: lambda t, item=item: _items_row(t, item)}):
            runs.append(run_child(tree, ["scripts/check-features.py"], timeout=240))
    return {"control": runs[0], "planted": runs[1], "name": W2_EPIC, "where": [BACKLOG]}


W2_ROOT = "w2-stale-root"
W2_DECOY_ROOT = "w2-decoy-root"
# r4 R13: G3 judges ROOTS and DEPENDS in two independent loops (check-anchors.py's two `# G3` loops), so the guard
# observes each — a stale slug as the root of a DEPENDS entry, distinct from the stale ROOTS key.
W2_DEP_ROOT = "w2-stale-dep-root"
W2_DECOY_DEP_ROOT = "w2-decoy-dep-root"
G3_NAMES = {"ROOTS key": W2_ROOT, "DEPENDS root": W2_DEP_ROOT}


def _root_line(slug: str):
    return _after_line(r"^ROOTS\b.*= \{$", f'    "{slug}": dict(label="w2", detail="w2"),', GENERATOR)


def _dep_line(row: int, root: str):
    return _after_line(r"^DEPENDS\b.*= \{$", f'    {row}: ("survives", "{root}", "w2"),', GENERATOR)


def g3_sites(tree: Path, stage) -> Sites:
    """A stale root slug planted as a ROOTS key AND a DEPENDS entry (row `W2_ROW`) whose root is a second stale slug,
    where both are read (r1 R1, r2 R7, r4 R13); in stage "data" the decoys — a third stale ROOTS key and a DEPENDS entry
    (row `W2_DECOY_ROW`) onto a fourth — go into the literals."""
    def literal(root, row, dep_root):
        return lambda t: _dep_line(row, dep_root)(_root_line(root)(t))

    def data(d):
        d["roots"][W2_ROOT] = {"label": "w2", "detail": "w2"}
        d["depends"][str(W2_ROW)] = ["survives", W2_DEP_ROOT, "w2"]
    return plant_sites(tree, ("ROOTS", "DEPENDS"), literal(W2_ROOT, W2_ROW, W2_DEP_ROOT), data,
                       decoy=((W2_DECOY_ROOT, W2_DECOY_DEP_ROOT), literal(W2_DECOY_ROOT, W2_DECOY_ROW, W2_DECOY_DEP_ROOT)),
                       stage=stage)


def _planted_run(tree, sites: Sites, argv):
    """The planted run, or None when there is nothing to plant into."""
    if not sites.where:
        return None
    with planted(tree, sites.edits):
        return run_child(tree, argv, timeout=240)


def _sites_obs(sites: Sites) -> dict:
    return {"where": sites.where, "decoy": sites.decoy, "why": sites.why}


def fetch_g3(ctx):
    tree = here_tree(ctx)
    control = run_child(tree, ["scripts/check-anchors.py"], timeout=240)
    sites = g3_sites(tree, ctx.readers_stage)
    return {"control": control, "planted": _planted_run(tree, sites, ["scripts/check-anchors.py"]), "name": G3_NAMES,
            **_sites_obs(sites)}


W2_ROW = 987654


def _goals_fragment(tree: Path):
    frag = tree / "w2-goals-fragment.html"
    frag.unlink(missing_ok=True)
    rc, out = run_child(tree, ["scripts/gen-goals-page.py", "--fragment-only", str(frag)], timeout=240)
    return rc, out, frag.read_text() if frag.is_file() else ""


FULL_CARD = re.compile(r'<article class="goal[^"]*" id="goal-([a-z0-9]+(?:-[a-z0-9]+)*)"')


def present_roots(tree: Path) -> set:
    """Every root slug in every location the roots live: the generator's literal and the data file's `roots`."""
    gen = tree / GENERATOR
    roots = set(re.findall(r'^\s{4}"([a-z0-9-]+)":\s*dict\(', gen.read_text(encoding="utf-8"), re.M)) \
        if gen.is_file() else set()
    if (tree / DATA_FILE).is_file():
        roots |= set(_read_data(tree / DATA_FILE).get("roots") or {})
    return roots


W2_DECOY_ROW = W2_ROW + 1
# r3 R12: the goals decoy's root is no goal node, so a gen-goals-page reading ROOTS from the literal prints it in its
# `⚠ ROOTS keys outside the goal nodes` line (`roots` feeds only that warning; the band is built from `depends`).
W2_DECOY_GOAL = "w2-decoy-goal-root"


def goals_chip(row: int) -> str:
    return f"backlog #{row} · survives"


def goals_sites(tree: Path, slug: str, stage) -> Sites:
    """`slug` planted as a root with one DEPENDS row onto it where both are read (r1 R1, r2 R7); in stage "data" the
    decoy goes into the literals: a different row, `W2_DECOY_ROW`, onto `slug` (its chip shows a DEPENDS read from the
    literal) and the root `W2_DECOY_GOAL`, no node (its stray warning shows a ROOTS read from the literal; r3 R12)."""
    def literal(row, root=slug):
        dep_line = f'    {row}: ("survives", "{slug}", "w2"),'
        return lambda t: _after_line(r"^DEPENDS\b.*= \{$", dep_line, GENERATOR)(_root_line(root)(t))

    def data(d):
        d["roots"][slug] = {"label": "w2", "detail": "w2"}
        d["depends"][str(W2_ROW)] = ["survives", slug, "w2"]
    return plant_sites(tree, ("ROOTS", "DEPENDS"), literal(W2_ROW), data,
                       decoy=((goals_chip(W2_DECOY_ROW), W2_DECOY_GOAL), literal(W2_DECOY_ROW, W2_DECOY_GOAL)),
                       stage=stage)


def fetch_goals_reads(ctx):
    """A node that is no root yet and renders a FULL card in the control run (a bare node is one line, with no bands:
    gen-goals-page's `is_bare`), planted as a ROOTS key with one DEPENDS row onto it."""
    tree = here_tree(ctx)
    roots = present_roots(tree)
    control = _goals_fragment(tree)
    slug = next((n for n in FULL_CARD.findall(control[2]) if n not in roots), None)
    if slug is None:
        raise NotRun(f"the goals fragment holds no full card that is not already a root (rc {control[0]})")
    sites = goals_sites(tree, slug, ctx.readers_stage)
    got = None
    if sites.where:
        with planted(tree, sites.edits):
            got = _goals_fragment(tree)
    return {"control": control, "planted": got, "chip": goals_chip(W2_ROW), "card": f"goal-{slug}",
            **_sites_obs(sites)}


def _emptied(name: str):
    """An edit: the generator's `<name> ... = {` literal, through its closing `}` line, made `<name>: dict = {}`."""
    def edit(text):
        m = re.search(rf"^{name}\b[^\n]*= \{{\n(.*?)^\}}\n", text, re.M | re.S)
        if m is None:
            raise NotRun(f"{GENERATOR} has no {name} literal to empty")
        return text[:m.start()] + f"{name}: dict = {{}}\n" + text[m.end():]
    return edit


# The data file of `w2-goals-refuses-missing` when none exists: every key but `roots` and `depends` (plan Task 8).
DATA_WITHOUT_ROOTS = {"version": 1, "summaries": {}, "groups": [], "answers": {}, "notes": {}}
# r4b R15 (coordinator ruling, 2026-12-19): spec :258's "no ROOTS/DEPENDS" read as EACH key missing alone — the
# stricter reading, which satisfies plan Task 9 row 5's "or" too. One input per key, the other key kept.
REFUSES_DROPS = ("roots", "depends")


def refuses_edits(tree: Path, drop: str) -> dict:
    """The spec's input "a data file with no ROOTS/DEPENDS", one key at a time (r1 R2, r4b R15): `DATA_FILE` without
    the key `drop`, its other keys kept (written when absent, from `DATA_WITHOUT_ROOTS`: this is the observation's
    input, not a plant — with no file the kept key lives in its literal), and the literal of `drop` emptied when it
    exists, the other literal kept, so a reader of either location sees no `drop` and still sees the other key."""
    gen = tree / GENERATOR
    text = gen.read_text(encoding="utf-8") if gen.is_file() else None
    name = drop.upper()
    edits = {DATA_FILE: lambda t: json.dumps({k: v for k, v in (DATA_WITHOUT_ROOTS if t is None else json.loads(t))
                                               .items() if k != drop}, indent=1) + "\n"}
    if has_literal(text, name):
        edits[GENERATOR] = _emptied(name)
    return edits


def refuses_runs(tree: Path, run) -> dict:
    """{drop: {"rc", "out"}}: `run(tree) -> (rc, out)` once per input of `REFUSES_DROPS` (r4b R15), each planted and
    restored before the next."""
    runs = {}
    for drop in REFUSES_DROPS:
        with planted(tree, refuses_edits(tree, drop)):
            rc, out = run(tree)
        runs[drop] = {"rc": rc, "out": out}
    return runs


def goals_refuses_each_rule(obs):
    """`w2-goals-refuses-missing`'s target rule (r4b R15): MET only if EACH input — the data file without `roots`
    (depends kept), and without `depends` (roots kept) — meets `goals_refuses_rule`. A reader that refuses only when
    BOTH keys are missing is NOT MET, the reason naming the input it let through."""
    verdicts = {drop: goals_refuses_rule(obs["runs"][drop]) for drop in REFUSES_DROPS}
    failed = [f"without `{d}` ({'depends' if d == 'roots' else 'roots'} kept): {why}"
              for d, (ok, why) in verdicts.items() if not ok]
    return not failed, ("; ".join(failed) if failed
                        else "each key missing alone is refused — " + "; ".join(why for _ok, why in verdicts.values()))


def fetch_goals_refuses(ctx):
    return {"runs": refuses_runs(here_tree(ctx), lambda t: _goals_fragment(t)[:2])}


W2_GROUP = "W2 planted group"
W2_DECOY_GROUP = "W2 decoy group"


def group_sites(tree: Path, member: int, stage) -> Sites:
    """A group with one open member planted where the groups are read (r1 R1, r2 R7); in stage "data" a second group,
    the decoy, goes into the literal."""
    def literal(title):
        code = f'GROUPS.append(({title!r}, "invented framing", "fails if invented", [{member}]))\n'
        return lambda t: insert_before_main(t, code, GENERATOR)
    return plant_sites(tree, ("GROUPS",), literal(W2_GROUP),
                       lambda d: d["groups"].append({"title": W2_GROUP, "framing": "invented framing",
                                                     "falsifier": "fails if invented", "members": [member]}),
                       decoy=(W2_DECOY_GROUP, literal(W2_DECOY_GROUP)), stage=stage)


def fetch_group_claims(ctx):
    tree = here_tree(ctx)
    m = re.search(r"^\| (\d+) \|.*\| open\b[^|]*\|\s*$", (tree / BACKLOG).read_text(encoding="utf-8"), re.M)
    if m is None:
        raise NotRun(f"{BACKLOG} holds no open row to plant a group over")
    control = run_child(tree, ["scripts/check-group-claims.py"], timeout=240)
    sites = group_sites(tree, int(m.group(1)), ctx.readers_stage)
    return {"control": control, "planted": _planted_run(tree, sites, ["scripts/check-group-claims.py"]),
            "name": f"'{W2_GROUP}': 1 open member(s)", **_sites_obs(sites)}


# The "after" side of done item 8 (the plan's second amendment of 2026-12-19): today's generator reads the old backlog
# inside `backlog_vocab.bound_pending(EVERY_ROW)`, the module's own mode for the rule from before the migration.
AFTER_WRAP = '''import importlib.util, sys
sys.path.insert(0, "scripts")
import backlog_vocab
spec = importlib.util.spec_from_file_location("gen_backlog_page_w2", "scripts/gen-backlog-page.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
with backlog_vocab.bound_pending(backlog_vocab.EVERY_ROW):
    sys.argv = ["gen-backlog-page.py", "--out", sys.argv[1]]
    sys.exit(mod.main())
'''


def base_present(src: Path) -> bool:
    r = subprocess.run(["git", "cat-file", "-e", f"{BASE_COMMIT}^{{commit}}"], cwd=src, capture_output=True,
                       env=_fixture_git().env())
    return r.returncode == 0


def fetch_home_unchanged(ctx, present=base_present):
    if not present(ctx.src):
        raise NotRun(f"commit {BASE_COMMIT} is not in this tree's history (a shallow clone?): done item 8 compares "
                     f"the page at {BASE_COMMIT} with today's")
    old = Path(tempfile.mkdtemp(prefix="base", dir=ctx.scratch)) / "t"
    old.mkdir()
    tar = old.parent / "base.tar"
    r = subprocess.run(["git", "archive", "-o", str(tar), BASE_COMMIT, "scripts", "docs", ".agents"], cwd=ctx.src,
                       capture_output=True, text=True, env=_fixture_git().env())
    if r.returncode:
        raise NotRun(f"`git archive {BASE_COMMIT}` failed: {r.stderr.strip()[:200]}")
    shutil.unpack_archive(tar, old, filter="data")
    _commit(old)
    before_page = old.parent / "before.html"
    before = run_child(old, [GENERATOR, "--out", str(before_page)], timeout=240)
    tree = here_tree(ctx)
    after_page = Path(tempfile.mkdtemp(prefix="after", dir=ctx.scratch)) / "after.html"
    old_backlog = (old / BACKLOG).read_text(encoding="utf-8")
    with planted(tree, {BACKLOG: lambda _t: old_backlog, "w2-after-wrap.py": lambda _t: AFTER_WRAP}):
        after = run_child(tree, ["w2-after-wrap.py", str(after_page)], timeout=240)
    read = lambda p: page_facts(p.read_text(encoding="utf-8") if p.is_file() else "")  # noqa: E731
    return {"before_run": before, "after_run": after, "before": read(before_page), "after": read(after_page)}


WAVE2_TARGETS: list = [
    Target("w2-closure", fetch_closure2, wave2_closed_rule),
    Target("w2-closure-generator", functools.partial(closure_target, "gen-backlog-page", "--expect", _expect(
        "gen-backlog-page,ask-answerer,backlog-vocab,brief-compose,check-docs,fixture-git,page-chrome,page-markup")),
        closure_rule("gen-backlog-page: 8 components, 5.5 h next-project")),
    Target("w2-no-backlog-refusal", fetch_no_backlog, no_backlog_rule),
    Target("w2-page-under-project-root", fetch_under_root, under_root_rule),
    Target("w2-no-foreign-content", fetch_foreign, foreign_rule),
    Target("w2-tray-on-first-page", fetch_tray, tray_rule),
    Target("w2-suites-fresh", fetch_suites_fresh, suites_fresh_rule),
    Target("w2-goals-refuses-missing", fetch_goals_refuses, goals_refuses_each_rule),
    Target("w2-home-page-unchanged", fetch_home_unchanged, home_unchanged_rule),
    Target("w2-epic-still-refused", fetch_epic, planted_refused_rule("epic row")),
    Target("w2-g3-still-reads", fetch_g3, planted_refused_rule("ROOTS key + DEPENDS root")),
    Target("w2-goals-still-reads", fetch_goals_reads, goals_reads_rule),
    Target("w2-group-claims-still-reads", fetch_group_claims, planted_refused_rule("group")),
]
# W-5 (the plan's *Wiring pins*): the five regression guards, required from Task 6 on; Task 7 (cut E) adds the two
# closure targets its cut turns MET.
W2_GUARDS = ("w2-home-page-unchanged", "w2-epic-still-refused", "w2-g3-still-reads", "w2-goals-still-reads",
             "w2-group-claims-still-reads")
W2_CUT_E = ("w2-closure", "w2-closure-generator")
# Task 9 (cut F′) turns `w2-goals-refuses-missing` MET (behaviour 5), and an unrequired MET target makes the run rc 1,
# so W-5 gains it in the same task, as Task 7 extended W-5 with the targets its cut turned MET.
W2_CUT_F_PRIME = ("w2-goals-refuses-missing",)
# Task 10 (cut F) turns `w2-no-foreign-content` MET (the five data literals leave the generator), so W-5 gains it in
# the same task, as Tasks 7 and 9 did.
W2_CUT_F = ("w2-no-foreign-content",)
# Task 11 (cut G) turns `w2-page-under-project-root` MET (gen-backlog-page writes under brief-compose's served_root),
# so W-5 gains it in the same task, as Tasks 7, 9 and 10 did.
W2_CUT_G = ("w2-page-under-project-root",)
# Task 12 (cut H) turns `w2-no-backlog-refusal` MET (a missing backlog is one named refusal, rc 2, pointing at the
# shipped template), so W-5 gains it in the same task, as Tasks 7, 9, 10 and 11 did.
W2_CUT_H = ("w2-no-backlog-refusal",)
# Task 13 (cut I) turns `w2-suites-fresh` MET (gen-backlog-page's real-content cases are NOT RUN by name in a fresh
# repository, and its main RUN and layout cases run there), so W-5 gains it in the same task, as Tasks 7, 9-12 did.
W2_CUT_I = ("w2-suites-fresh",)
# Task 15 (the tray driver) turns `w2-tray-on-first-page` MET (the first page is served by the world's wave-1 server
# and its own `send` driven in jsdom), so W-5 gains it in the same task and requires all thirteen targets.
W2_TRAY = ("w2-tray-on-first-page",)
W5 = ("python3 scripts/check-explain-waves.py --wave 2 --run --require "
      + ",".join(W2_GUARDS + W2_CUT_E + W2_CUT_F_PRIME + W2_CUT_F + W2_CUT_G + W2_CUT_H + W2_CUT_I + W2_TRAY))
# W-7 (Task 7): the subset closure over wave 2's components — a load of a package file the subset does not carry is a
# gap here, as the explain-wave-1 step is for wave 1.
W7 = ("python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json "
      "docs/marketplace/components.json --subset " + WAVE2)
# W-6 (Task 14, spec §8 Q6-B): the backlog regen hook's five cases, moved out of gen-backlog-page's suite into the
# hook's own component, run as a step of their own — the shape W-7's neighbour gives wave 1's hook suite.
W6 = "python3 scripts/check-regen-backlog-hook.py --self-test"


WAVE2_ITEMS = {1: "the set is closed", 2: "a fresh repository builds a page under its own root",
               3: "the page has a working tray", 4: "no foreign content, and each page shows its own",
               5: "a missing input is a named refusal", 6: "the shipped suites answer for themselves",
               7: "the wave-1 server serves the page"}
# Items 1, 4 and 5 are the wave's own targets and item 6 runs EVERY shipped suite (r2 CX-1: the spec's done item 6, wider
# than `w2-suites-fresh`), each building its own world under `<world>/items`; items 2, 3 and 7
# are observed over ONE world and ONE served page, the shape an adopter meets.
WAVE2_OTHERS = ((1, fetch_closure2, wave2_closed_rule), (4, fetch_foreign, foreign_rule),
                (5, fetch_no_backlog, no_backlog_rule), (6, fetch_every_suite, suites_fresh_rule))


def _not_run(why):
    raise NotRun(why)


class Failed(tuple):
    """An observation that could not be made, carrying why (architecture review 2026-12-22 §3.2) and its word —
    NOT RUN, or CANNOT RUN when this instrument could not run its own part (a `CannotRun`, backlog #1016 CX-3):
    `attempt` returns it in place of a result, and `need` turns it back into the same exception class at the moment
    an item reads it."""
    def __new__(cls, why, word="NOT RUN"):
        return tuple.__new__(cls, (why, word))

    @property
    def why(self):
        return self[0]

    @property
    def word(self):
        return self[1]


def attempt(fn, what=""):
    """`fn()`'s result, or a `Failed` carrying why it could not be had: a NotRun's own message, or an OSError named by
    its class after `what` (the boundary it crossed). The ONE catch of an observation's NotRun and OSError — every
    other exception is a defect and escapes to `accept_main`'s seam."""
    try:
        return fn()
    except NotRun as e:
        return Failed(str(e), "CANNOT RUN" if isinstance(e, CannotRun) else "NOT RUN")
    except OSError as e:    # r1 CL-3 / r2 CX-4: the instrument could not read, write or run; never rc 1's NOT MET
        return Failed(f"{what}{type(e).__name__}: {e}")


def need(x):
    """`x`, or — when it is a `Failed` — the NotRun it carries, raised where an item reads it: every item that depends
    on an observation that could not be made is NOT RUN by construction, naming why."""
    if isinstance(x, Failed):
        raise (CannotRun if x.word == "CANNOT RUN" else NotRun)(x.why)
    return x


def judged_as(judge) -> tuple:
    """(MET, NOT MET, NOT RUN or CANNOT RUN, the reason) of `judge`, a rule's `(ok, text)` over what it read."""
    got = attempt(judge)
    if isinstance(got, Failed):
        word, text = got.word, got.why
    else:
        ok, text = got
        word = "MET" if ok else "NOT MET"
    return word, text


def accept_world(n, world_dir, port, allow, tree, *, iso, load, find_port):
    """(port, folder, world, tree) an acceptance of wave `n` starts from: refused as wave 1 refuses (`world_refusal`),
    then ONE world allowing `allow`, and the tree `tree(dst, world)` makes, its page root outside the world's HOME.
    With no `port` given, the first of `find_port`'s that is free. What cannot be had is a NotRun or an OSError."""
    iso = load() if iso is None else iso
    try:
        port = free_port(find_port or port_finder) if port is None else port
        wd = world_refusal(world_dir, port, iso)
        try:
            world = iso.build_world(wd / "world", list(allow))
            reasons = iso.preflight(world, port)
            if reasons:
                raise NotRun("the world's preflight refused it: " + "; ".join(reasons))
            tree = tree(wd / "tree", world)
            root, home = Path(os.path.realpath(tree / PAGE_ROOT)), Path(os.path.realpath(world.home))
            if root.is_relative_to(home) or home.is_relative_to(root):
                raise NotRun(f"the world's HOME {home} and its page root {root} are not disjoint")
        except BaseException:       # no acceptance follows, so nothing else would remove a HOME, a part-built world's too
            shutil.rmtree(wd / "world" / "home", ignore_errors=True)
            raise
    except NotRun:
        raise
    except getattr(iso, "CannotRun", NotRun) as e:
        raise NotRun(f"the wave-{n} world cannot be built: {e}") from e
    return port, wd, world, tree


def accept_wave2(world_dir, port=None, *, iso=None, load=_mkt_isolate, find_port=None, drive=None, gen=None,
                 others=WAVE2_OTHERS, tree=None, src=REPO, ps="ps", judged=None) -> Accepted:
    """Wave 2's acceptance run (plan Task 15, the spec's done items 1-7): refused as wave 1 refuses (`world_refusal`);
    then a `build_world` world, a wave-2 tree holding only the shipped template as its backlog, the generator run in
    the world (item 2), the page served by the world's wave-1 server on `port` and its tray driven at that URL (items 7
    and 3), and the wave's other targets (items 1, 4-6). One `ITEM n <name>: MET|NOT MET|NOT RUN — <reason>` line per
    item, then `acceptance: rc N`: 2 when anything could not run (a server the teardown could not end, a start
    SIGKILLed or unable to claim its child, is item 7's CANNOT RUN — backlog #1016 CX-3), 1 when an item is NOT
    MET, 0 when all seven are MET. `judged`, when given, is a list each judged `(n, line)` is appended to the moment
    it is judged, so `accept_main`'s seam can still print them when a later step raises (backlog #1016 CX-2). `drive`, `gen` ((world, tree) -> (rc, out)), `tree` ((dst, world) -> Path) and
    `others` are a case's stand-ins; `ps`, the program the server's start stamps its claim with (`world_launch`)."""
    verdicts, lines = {}, ([] if judged is None else judged)

    def item(n, judge):
        word, text = judged_as(judge)
        verdicts[n] = word
        lines.append((n, f"ITEM {n} {WAVE2_ITEMS[n]}: {word} — {text}"))
    try:
        port, wd, world, tree = accept_world(2, world_dir, port, WAVE2_ALLOW, tree or (lambda dst, _w: wave_tree(
            2, src, dst, files={BACKLOG: (src / TEMPLATE).read_text(encoding="utf-8")})),
            iso=iso, load=load, find_port=find_port)
        serve = world_served(world, tree, find_port=lambda: port, ps=ps)
    except NotRun as e:
        return Accepted(2, [_printable(f"CANNOT RUN: {e}")], [])
    except OSError as e:        # r1 CL-3: as wave 1's `acceptance` takes it
        return Accepted(2, [_printable(f"CANNOT RUN: {type(e).__name__}: {e}")], [])
    # Each observation is a value carrying its own NOT RUN (§3.2): an item `need`s what it reads, so a generator that
    # did not finish is items 2, 3 AND 7 NOT RUN (r1 CX-5, r3 CL-2), a page that could not be served items 7 and 3,
    # a scratch that could not be made items 1, 4, 5 and 6 (r2 CX-4) — each named, never a traceback.
    seen = attempt(lambda: written_by_run(
        tree, lambda: (gen or (lambda w, t: world_child(w, t, [GENERATOR])))(world, tree), wrote_page),
        "the generator could not be run: ")
    ran, page = attempt(lambda: need(seen)["ran"]), attempt(lambda: need(seen)["page"])
    item(2, lambda: under_root_rule({
        **need(seen), "rc": need(ran)[0], "out": need(ran)[1], "page": need(page), "root": str(tree / PAGE_ROOT),
        "made": need(page) is not None and Path(need(page)).is_file(),
        "home_page": (world.home / "explainers" / f"{PAGE_SLUG}.html").exists()}))
    obs = attempt(lambda: serve_and_drive(serve, tree / PAGE_ROOT, drive or functools.partial(tray_drive, src=src),
                                          page=need(page) or ""), "the page could not be served: ")
    item(7, lambda: served_rule(need(obs)))
    item(3, lambda: tray_rule({**need(obs), "gen": need(ran)}))
    scratch = wd / "items"
    made = attempt(scratch.mkdir, f"the items' scratch directory {scratch} could not be made: ")
    ctx = Ctx(src, scratch)
    for n, fetch, rule in others:
        item(n, lambda fetch=fetch, rule=rule: need(made) or rule(fetch(ctx)))
    said = [ln for _, ln in sorted(lines)]
    words = [verdicts.get(n, "NOT RUN") for n in WAVE2_ITEMS]
    rc = 2 if {"CANNOT RUN", "NOT RUN"} & set(words) else 1 if "NOT MET" in words else 0
    ends = [f"{w}: item {', '.join(str(n) for n in WAVE2_ITEMS if verdicts.get(n, 'NOT RUN') == w)}"
            for w in ("CANNOT RUN", "NOT RUN", "NOT MET") if w in words]
    said.append(f"acceptance: rc {rc} — " + ("; ".join(ends) or "every item MET"))
    return Accepted(rc, [_printable(ln) for ln in said], [])


def _accept_wave2(world_dir, port, judged=None) -> Accepted:
    return accept_wave2(world_dir, port, judged=judged)


# ------------------------------------------------------------------------------------------------- wave 3: the features page
WAVE3 = "explain-wave-3"
# The one commit every later run compares with (spec P7): master before wave 3's first change. A tree whose history
# lacks it is NOT RUN, never a comparison with another commit.
WAVE3_BASE = "1a9dbced68710e1f5111a725f169dc4f65423d36"
# Each suite's passed cases at WAVE3_BASE, measured 2026-12-25 in a detached checkout of that commit.
WAVE3_BASE_COUNTS = {"scripts/gen-features-page.py": 80, "scripts/page_markup.py": 336, "scripts/regen-pages.py": 170,
                     "scripts/brief-compose.py": 352, "scripts/explainer-serve.py": 573,
                     "scripts/gen-backlog-page.py": 351}
# The commit the two feature-tree checkers and the generator are compared with by C3 and C4: master before their change.
WAVE3_CHECKERS_BASE = "14e28cef8cae2a88ff287fc23b14344f5e44dd55"
# Each suite's (cases, mutations) at WAVE3_CHECKERS_BASE, measured 2026-12-27 in a copy of that commit.
WAVE3_CHECKERS_BASE_COUNTS = {"scripts/check-features.py": (132, 81), "scripts/check-anchors.py": (38, 17),
                              "scripts/gen-features-page.py": (127, 129)}
# The subset, WRITTEN OUT and never derived from the map: `w3-closure` compares the map with this list.
WAVE3_COMPONENTS = ("skill-explain-topic", "contract-explainer-delivery", "explainer-serve", "ask-answerer",
                    "brief-compose", "page-chrome", "page-markup", "fixture-git", "gen-backlog-page", "check-docs",
                    "backlog-vocab", "gen-features-page", "check-features", "check-anchors")
# The scripts each cut edits (the plan's cuts table), and the two whose tray cases may move between them (P7 (a), (d)).
WAVE3_CUTS = {"J": ("scripts/gen-features-page.py", "scripts/explainer-serve.py", "scripts/regen-pages.py"),
              "K": ("scripts/gen-features-page.py", "scripts/brief-compose.py", "scripts/gen-backlog-page.py"),
              "L": ("scripts/check-features.py",),
              "M": ("scripts/page_markup.py", "scripts/gen-features-page.py"),
              "N": ("scripts/check-anchors.py", "scripts/check-features.py", "scripts/gen-features-page.py")}
W3_TRAY_PAIR = ("scripts/brief-compose.py", "scripts/gen-backlog-page.py")
# P6 (g): every piece of its own text a first page may show, as `own_words` reads it: without the project's names and
# rows, and without numbers, so `python3` reads `python`. A person reads this list. Add a piece only when it is true on
# the page of a project that has nothing yet; a sentence about this repository is a defect of the page.
WAVE3_HELD_WORDS = (
    "A node marked", ". A node says what it is", "built", "Built .", "built,", "claims no area — gaps not counted",
    "Close", "closed", "declared absences", "docs/features.md", "expected-because:", "Features", "for",
    "fragment(s)", "gap ( ·)", "gaps", "gaps ( ·)", "generated", "goals goal-tree",
    "is a row with no severity mark", "is information, not a gap in the page.", "Known gaps", "nodes,",
    "“Not built”", "open in its subtree", "python scripts/gen-features-page.py", "Refresh", "· Rendered by",
    "scripts/gen-features-page.py", "Send", "shared · counted under", "Theme", "Total", "Tree:", "Trunk",
    ("A necessary feature that does not exist has no spec, no row and no code; a page that only rendered what "
     "exists could never show it. The one-line"),
    ("A review is matched to a node by its file name, and a commit by its subject, where one word of the node’s slug can "
     "be enough. A commit can be matched only if it is among the most recent and its subject ends in “(#N)”, the form of "
     "a pull request number. Of the commits matched to a node, at most five are shown."),
    "Derived from docs/features.md · nothing here is a second copy",
    ("; everything beneath it — gaps, decisions, specs, reviews, changes — is derived from declarations those "
     "fragments already carry."),
    "Feature tree · each line counts the open gaps its node is primary for · select a line to open its card",
    "is the only barrier to entry, and it is deliberately the only one.",
    "One folded card per node of the feature tree, indexed below.",
    "Open backlog rows, by trunk and severity — each row counted once, under its primary node ·",
    "This page is as old as that. Build it again with",
    "Two of the six sources are keyword matches: each can miss one, or attach one that belongs elsewhere.",
)
# `mkdir` and `cp`: the refusal's own command is `mkdir -p … && cp …` when there is no docs folder, and it is run unchanged.
WAVE3_ALLOW = (*WAVE2_ALLOW, "cp", "mkdir")
FEATURES_GEN = "scripts/gen-features-page.py"
FEATURES = "docs/features.md"
FEATURES_TEMPLATE = "scripts/features-template.md"      # Task 3's shipped template
FEATURES_SLUG = "features"
W3_INSTRUMENT = "scripts/check-explain-waves.py"
W3_VIEWS = ("backlog-table", "goals", "goal-tree")      # the three pages the features page links to
# The world's feature tree until Task 3 ships FEATURES_TEMPLATE; its areas are scripts/backlog-template.md's.
W3_STANDIN_TREE = """# Feature map

## SITE
slug: site
for: A small site that welcomes a reader and lets them search.

### alpha-node
state: built
for: Welcomes a new reader and tells them where to start.
areas: (onboarding)

### beta-node
state: built
for: Holds the written notes a reader follows.
areas: (docs)

### gamma-node
state: built
for: Everything the site itself does, search and print included.
areas: (site)
"""
# P6 (f)'s second world: other counts of nodes and open rows, and no name, title or area of the first.
W3_SECOND_TREE = "# Feature map\n\n## HARBOUR\nslug: harbour\nfor: An invented harbour and its daily work.\n" + "".join(
    f"\n### {name}\nstate: built\nfor: {what}\nareas: ({area})\n" for name, what, area in (
        ("pilot-desk", "Guides an arriving vessel to its berth.", "piloting"),
        ("tide-table", "Tells a skipper when the water is high.", "tides"),
        ("crane-yard", "Lifts cargo from a hold to the quay.", "cranes"),
        ("lamp-room", "Keeps every beacon lit through the night.", "lamps"),
        ("rope-store", "Lends mooring lines and counts them back.", "ropes")))
W3_SECOND_BACKLOG = ("# Backlog\n\n## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n|---|---|---|---|---|---|\n"
                     + "".join(f"| {n} | **{title}** — {why} ⟦kind: task⟧ | the {area} ledger | S | ({area}) | {st} |\n"
                               for n, title, why, area, st in (
        (11, "Mark the northern shoal", "two hulls touched it", "piloting", "open"),
        (12, "Answer a night call", "nobody hears the bell", "piloting", "open"),
        (13, "Print the spring tides", "skippers ask weekly", "tides", "open"),
        (14, "Oil the third winch", "it squeals", "cranes", "open"),
        (15, "Weigh each sling", "none is labelled", "cranes", "open"),
        (16, "Replace a cracked lens", "the beam scatters", "lamps", "open"),
        (17, "Count returned hawsers", "four are lost", "ropes", "open"),
        (18, "Paint the bollards", "finished in spring", "ropes", "done ✅"))))


# --- reading a tree, a backlog and a page: this instrument's own readers, so a generator that misreads its input is seen
def tree_nodes(text: str) -> list:
    """Every node a features tree names, in order: each `slug:` line's trunk and each `### <name>` whose next
    non-blank line is a `<key>: ` field (prose under a `###` heading is no node)."""
    lines, out = text.splitlines(), []
    for i, ln in enumerate(lines):
        if ln.startswith("slug: "):
            out.append(ln[len("slug: "):].strip())
        elif ln.startswith("### "):
            after = next((x for x in lines[i + 1:] if x.strip()), "")
            if re.match(r"[a-z][a-z-]*: ", after):
                out.append(ln[len("### "):].strip())
    return out


def _backlog_cells(text: str) -> list:
    return [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in text.splitlines()
            if re.match(r"\| \d+ \|", ln)]


def open_rows(text: str) -> dict:
    """{number: title} of every row whose status does not open with `done`; the title is the Item cell's bold run."""
    rows = {}
    for cells in _backlog_cells(text):
        m = re.match(r"\*\*(.+?)\*\*", cells[1])
        if m and not cells[-1].startswith("done"):
            rows[int(cells[0])] = m.group(1)
    return rows


def due_rows(tree: str, backlog: str) -> list:
    """`(card id, number, whole text)` of every line the page owes the open rows: a row once under each node whose
    `areas:` hold a tag of its Bundle cell (`site/search` is `site`'s when no node has it), its text the number and the
    title; under every node but the first, also the mark naming that first one. Read from the input alone. BOUND: a
    severity glyph, an `(was N)` and an `epic:` parent, which no fixture has, are not worked out."""
    owner, node = {}, None
    names = set(tree_nodes(tree))
    for ln in tree.splitlines():
        name = re.sub(r"^(?:slug:|###) ", "", ln).strip()
        node = name if name != ln.strip() and name in names else node
        for area in re.findall(r"\(([^()]+)\)", ln) if ln.startswith("areas:") else ():
            owner.setdefault(area, node)
    titles, due = open_rows(backlog), []
    for cells in _backlog_cells(backlog):
        n, under = int(cells[0]), []
        for tag in re.findall(r"\(([^()]+)\)", cells[4]) if len(cells) > 5 and n in titles else ():
            while tag not in owner and "/" in tag:
                tag = tag.rpartition("/")[0]
            if tag in owner and owner[tag] not in under:
                under.append(owner[tag])
        due += [(f"goal-{at}", n, f"#{n} · {titles[n]}" + (f" shared · counted under {under[0]}" if i else ""))
                for i, at in enumerate(under)]
    return due


W3_VOID = frozenset("area base br col embed hr img input link meta source track wbr".split())


@dataclass
class Part:
    """One element the rules read: what it is, the node card it sits in, its shown text and its links."""
    kind: str
    node: str | None
    words: list
    links: list

    @property
    def text(self) -> str:
        return " ".join(" ".join(self.words).split())


class ShownPage(html.parser.HTMLParser):
    """A built page as a reader meets it: `ids`, `links` (every `<a href>`), `pieces` (each shown run of text, in
    order; nothing inside head, script, style or template) and `parts` (`head` = a node card's heading, `slug`,
    `frag` = one line of a band, `built` and `legend` = paragraphs of that class)."""
    HIDDEN = ("head", "script", "style", "template")

    def __init__(self, text: str):
        super().__init__(convert_charrefs=True)
        self.ids, self.links, self.pieces, self.parts, self._open = [], [], [], [], []
        self.feed(text)
        self.close()

    def _kind(self, tag, cls):
        for kind, at, name in (("head", "summary", "nhead"), ("slug", "span", "slug"), ("frag", "div", "frag"),
                               ("built", "p", "built"), ("legend", "p", "legend")):
            if tag == at and name in cls:
                return kind
        return None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "a" and "href" in a:
            self.links.append(a["href"])
            for _, _, part in self._open:
                if part is not None:
                    part.links.append(a["href"])
        if tag in W3_VOID:
            return
        cls = (a.get("class") or "").split()
        node = a.get("id") if tag == "details" and "node" in cls else (self._open[-1][1] if self._open else None)
        kind = self._kind(tag, cls)
        part = None if kind is None else Part(kind, node, [], [])
        if part is not None:
            self.parts.append(part)
        self._open.append((tag, node, part))

    def handle_endtag(self, tag):
        for i in range(len(self._open) - 1, -1, -1):
            if self._open[i][0] == tag:
                del self._open[i:]
                return

    def handle_data(self, data):
        text = " ".join(data.split())
        if not text or any(t in self.HIDDEN for t, _, _ in self._open):
            return
        self.pieces.append(text)
        for _, _, part in self._open:
            if part is not None:
                part.words.append(text)

    def of(self, kind) -> list:
        return [p for p in self.parts if p.kind == kind]

    @property
    def text(self) -> str:
        return " ".join(self.pieces)


def says(word: str, text: str) -> bool:
    """`word` is in `text` as a whole word (a hyphen joins a word), in the letters it is written in."""
    return re.search(rf"(?<![\w-]){re.escape(word)}(?![\w-])", text) is not None


def _few(items, n=3) -> str:
    items = [str(i) for i in items]
    return ", ".join(items[:n]) + (f" and {len(items) - n} more" if len(items) > n else "")


def _w3_said(rc, out) -> str:
    """The exit code and the line that says why: the first that opens with a verdict, else the output's last."""
    why = next((ln for ln in out.splitlines() if re.match(r"FAILED|CANNOT RUN|REFUSED|Traceback|usage:", ln)), None)
    return f"rc {rc} — {(why or _tail(out))[:200]}"


# --- P1: the set and the template
def subset_differs(ids, want) -> list:
    """How a map's subset `ids` differs from the plan's list `want`: a component more, one missing, one listed twice."""
    extra, lost = sorted(set(ids) - set(want)), sorted(set(want) - set(ids))
    twice = sorted({c for c in ids if ids.count(c) > 1})
    said = [f"{what}: {', '.join(x)}" for what, x in (("not in the plan's list", extra), ("missing from the map", lost),
                                                      ("listed twice", twice)) if x]
    return said


def w3_closure_rule(obs):
    """`w3-closure` (P1 (a)-(c)): the closure over the subset prints `0 gaps` and no `gap:` or `REFUSED:` line, and the
    map's subset is exactly `WAVE3_COMPONENTS`, each id once — a component more that closes is still a red."""
    ok, text = wave2_closed_rule(obs)
    ids = list(obs["components"])
    said = subset_differs(ids, WAVE3_COMPONENTS)
    return ok and not said, "; ".join([text] + (said or [f"{len(ids)} components, the plan's list"]))


def fetch_closure_of(subset, ctx):
    """The closure over the map's `subset`, and the components the map lists for it."""
    obs = subset_fetch(ctx.src, subset)
    return {**obs, "components": _css().load_map(ctx.src / MAP, ctx.src).subsets[subset]["components"]}


def fetch_w3_closure(ctx):
    return fetch_closure_of(WAVE3, ctx)


def w3_template_rule(obs):
    """`w3-template-shipped` (P1 (d)): the template is in the map under gen-features-page and TWICE in the shipping
    sets — the package's `installed_files`, and the component's own `files`, whose `expected_count` is then 2."""
    said = [] if obs["map"].count(FEATURES_TEMPLATE) == 1 else [f"{MAP} does not list it under gen-features-page"]
    said += [] if obs["installed"].count(FEATURES_TEMPLATE) == 1 else [f"{SETS} does not list it in installed_files"]
    said += [] if obs["files"].count(FEATURES_TEMPLATE) == 1 else [f"{SETS} does not list it under the component"]
    said += [] if obs["count"] == 2 else [f"the component's expected_count is {obs['count']}, not 2"]
    return not said, f"{FEATURES_TEMPLATE}: " + ("; ".join(said) or "in the map, and twice in the shipping sets")


def fetch_w3_template(ctx):
    comp = next((c for c in json.loads((ctx.src / MAP).read_text())["components"] if c["id"] == "gen-features-page"), None)
    pkg = json.loads((ctx.src / SETS).read_text())["packages"]["comprehensibility"]
    own = pkg["components"].get("gen-features-page")
    if comp is None or own is None:
        raise NotRun(f"{MAP} or {SETS} has no component gen-features-page")
    return {"map": comp["files"], "installed": pkg["installed_files"], "files": own["files"], "count": own["expected_count"]}


# --- the wave-3 world
def world_tree_text(src: Path) -> str:
    """The first world's feature tree: the shipped template (Task 3), else the stand-in written above."""
    p = src / FEATURES_TEMPLATE
    return p.read_text(encoding="utf-8") if p.is_file() else W3_STANDIN_TREE


def wave3_world(ctx, name, files=None, allow=WAVE3_ALLOW):
    """(world, tree): a fresh `build_world` world allowing `allow` — its HOME inside the world — and beside it a
    wave-3 tree: the subset's files, plus `files` (by default the template tree and the template backlog)."""
    return new_project(ctx, name, 3, two_documents(ctx.src) if files is None else files, allow)


def two_documents(src: Path) -> dict:
    """The two documents a new project starts from, `{path: text}`: the template tree and the template backlog."""
    return {FEATURES: world_tree_text(src), BACKLOG: (src / TEMPLATE).read_text(encoding="utf-8")}


def new_project(ctx, name, wave, files, allow):
    """(world, tree) in a new folder of the scratch: a world that allows `allow`, and beside it wave `wave`'s tree with
    `files`."""
    iso = _mkt_isolate()
    base = Path(tempfile.mkdtemp(prefix=name, dir=ctx.scratch)).resolve()
    try:
        world = iso.build_world(base / "world", list(allow))
    except iso.CannotRun as e:
        raise NotRun(f"the wave-{wave} world cannot be built: {e}") from e
    return world, wave_tree(wave, ctx.src, base / "tree", files=files)


def w3_child(world, tree, argv, root="own", home=None, cwd=None, timeout=240, wave=3):
    """(rc, output) of the world's `python3 <argv>`: `root` is the value of `EXPLAINER_SERVE_ROOT` — "own" is the
    tree's own page root, None leaves the variable unset — `home` and `cwd` the world's HOME and the tree if not given.
    Each is a generator, which names its page or says why not: one that prints nothing is NotRun."""
    env = {k: v for k, v in world.env.items() if k != "EXPLAINER_SERVE_ROOT"}
    if home is not None:
        env["HOME"] = str(home)
    if root is not None:
        env["EXPLAINER_SERVE_ROOT"] = str(tree / PAGE_ROOT) if root == "own" else root
    return _child(world.bindir / "python3", argv, cwd or tree, env, timeout, f" in the wave-{wave} world", speaks=True)


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""


def _files_under(d: Path) -> list:
    return sorted(str(p.relative_to(d)) for p in d.rglob("*") if not p.is_dir()) if d.is_dir() else []


# --- P2 (d): the nine settings, both generators
NINE = ("unset", "blank", "own, present", "own, missing", "own, missing, run from a subfolder", "a file",
        "elsewhere, missing", "own, docs a symlink", "elsewhere, a symlink")


def nine_setting(name: str, box: Path, tree: Path) -> tuple:
    """(value of `EXPLAINER_SERVE_ROOT` or None, the folder to run from) for one of `NINE`, its files made in `box`
    (the folder that holds `tree`)."""
    own = tree / PAGE_ROOT
    if name == "unset":
        return None, tree
    if name == "blank":
        return "  ", tree
    if name == "own, present":
        own.mkdir(parents=True)
    elif name == "own, missing, run from a subfolder":
        (tree / "sub").mkdir()
        return str(own), tree / "sub"
    elif name == "a file":
        (box / "else").write_text("a file\n")
        return str(box / "else"), tree
    elif name == "elsewhere, missing":
        return str(box / "nope"), tree
    elif name == "own, docs a symlink":
        (tree / "docs").rename(box / "docs_real")
        (tree / "docs").symlink_to(box / "docs_real")
    elif name == "elsewhere, a symlink":
        (box / "real").mkdir()
        (box / "lnk").symlink_to(box / "real")
        return str(box / "lnk"), tree
    elif name != "own, missing":
        raise ValueError(f"no setting {name!r}")
    return str(own), tree


def _paths(box: Path) -> set:
    """Every path in `box` but git's own and Python's caches."""
    return {str(p.relative_to(box)) for p in box.rglob("*") if not {".git", "__pycache__"} & set(p.parts)}


def _as_page(text: str, slug: str) -> str:
    """`text` with the generator's own file names exchanged for PAGE, so two generators' words can be compared."""
    return text.replace(f"{slug}.html", "PAGE.html").replace(f"{slug}.fragment.html", "PAGE.fragment.html")


def fetch_nine(ctx, printing: bool):
    """Each of the nine settings, run for each generator from the SAME paths (the box is rebuilt between runs)."""
    world, stage = wave3_world(ctx, "nine")
    box, runs = Path(world.root).resolve() / "box", {}
    for name in NINE:
        runs[name] = {}
        for gen, slug in ((GENERATOR, PAGE_SLUG), (FEATURES_GEN, FEATURES_SLUG)):
            shutil.rmtree(box, ignore_errors=True)
            (box / "home").mkdir(parents=True)
            tree = box / "tree"
            shutil.copytree(stage, tree, symlinks=True)
            root, cwd = nine_setting(name, box, tree)
            before = _paths(box)
            rc, out = w3_child(world, tree, [str(tree / gen), *(["--print-out"] if printing else [])], root=root,
                               home=box / "home", cwd=cwd)
            said = out if printing or rc else wrote_path(out) or out
            runs[name][slug] = {"rc": rc, "said": _as_page(said, slug).strip(),
                                "made": sorted(_as_page(p, slug) for p in _paths(box) - before)}
    return {"runs": runs}


def nine_rule(printing: bool):
    """`w3-print-out` and `w3-root-settings` (P2 (d)): under each of the nine settings the features generator does what
    the backlog generator does — the exit code, the path or the refusal's text, and what appears on disk — and, so
    that two equal failures are no pass, the settings hold an accepted and a refused one and no run is a crash.
    With `--print-out` a run makes nothing."""
    def rule(obs):
        runs, said = obs["runs"], []
        if sorted(runs) != sorted(NINE):
            return False, f"{len(runs)} settings were run, not the nine"
        for name in NINE:
            want, got = runs[name][PAGE_SLUG], runs[name][FEATURES_SLUG]
            for k, what in (("rc", "exit code"), ("said", "words"), ("made", "files made")):
                if want[k] != got[k]:
                    shown = _few(got[k], 2) if k == "made" else _tail(str(got[k]))[:160]
                    said.append(f"{name}: another {what} ({shown or 'none'})")
                    break
            for who, r in ((PAGE_SLUG, want), (FEATURES_SLUG, got)):
                if "Traceback" in r["said"] or "unrecognized arguments" in r["said"]:
                    said.append(f"{name}: {who} crashed or does not know the option")
                if printing and r["made"]:
                    said.append(f"{name}: {who} made {_few(r['made'], 2)} while only printing")
                if r["rc"] == 0 and not (r["said"].endswith("/PAGE.html") if printing else
                                         any(p.endswith("/PAGE.html") for p in r["made"])):
                    said.append(f"{name}: {who} exits 0 with no page {'named' if printing else 'made'}")
        codes = {runs[name][PAGE_SLUG]["rc"] == 0 for name in NINE}
        if codes != {True, False}:
            said.append("the nine settings do not hold both an accepted and a refused one")
        return not said, (f"{len({s.split(':')[0] for s in said})} of 9 settings differ — {_few(said, 2)}" if said else
                          "the nine settings: both generators print the same path or refusal"
                          if printing else "the nine settings: both generators land or refuse alike")
    return rule


# --- P2 (a)-(c), (e) and P3: the first page, the two output options, the missing tree
def first_page(world, tree, run=w3_child) -> dict:
    """One build by the generator's own default, and what P2 (a)-(c) and P6 read of it. `run`, here and in the
    functions below, runs the world's generators: `w3_child`, or a case's stand-in."""
    rc, out = run(world, tree, [FEATURES_GEN])
    root = tree / PAGE_ROOT
    want = str(root / f"{FEATURES_SLUG}.html")
    return {"rc": rc, "out": out, "said": wrote_path(out), "want": want,
            "html": _read(root / f"{FEATURES_SLUG}.html"), "nodes": tree_nodes(_read(tree / FEATURES)),
            "home": _files_under(world.home / "explainers")}


def first_page_faults(obs) -> list:
    if obs["rc"] != 0:
        return [_w3_said(obs["rc"], obs["out"])]
    said = [] if obs["said"] == obs["want"] else [f"the `wrote` line names {obs['said']}, not {obs['want']}"]
    said += [] if obs["html"] else [f"no page at {obs['want']}"]
    shown = [p.text for p in ShownPage(obs["html"]).of("slug")]
    if sorted(shown) != sorted(obs["nodes"]) or not shown:
        lost, extra = sorted(set(obs["nodes"]) - set(shown)), sorted(set(shown) - set(obs["nodes"]))
        said.append(f"{len(shown)} node headings for {len(obs['nodes'])} nodes"
                    + (f", none for {_few(lost)}" if lost else "") + (f", unasked {_few(extra)}" if extra else ""))
    return said + ([f"written under <HOME>/explainers: {_few(obs['home'])}"] if obs["home"] else [])


def w3_first_page_rule(obs):
    """`w3-page-under-project-root` (P2 (a)-(c)): exit 0 and a `wrote` line naming the page at the project's page root,
    one node heading for each node of the tree and no other, and nothing under `<HOME>/explainers`."""
    said = first_page_faults(obs)
    return not said, "; ".join(said) or f"{obs['want']}: {len(obs['nodes'])} node headings, nothing under <HOME>/explainers"


def with_input(page, tree) -> dict:
    """`page`, a `first_page` of `tree`, with the two texts it was built from: what P6 reads."""
    return {**page, "tree": _read(tree / FEATURES), "backlog": _read(tree / BACKLOG)}


def w3_first(ctx, which="first") -> dict:
    """The first page of P2 to P6, built once a run in each of P6 (f)'s two worlds; the readers change nothing."""
    key = f"w3-page-{which}"
    if key not in ctx.cache:
        files = None if which == "first" else {FEATURES: W3_SECOND_TREE, BACKLOG: W3_SECOND_BACKLOG}
        world, tree = wave3_world(ctx, which, files=files)
        ctx.cache[key] = with_input(first_page(world, tree), tree)
    return ctx.cache[key]


def w3_out_rule(obs):
    """`w3-out-flags` (P2 (e)): `--out` writes the page and `--fragment-only` the fragment at the path given, each with
    the tree's nodes in it, and neither leaves a file in the page root or under `<HOME>/explainers`."""
    said = []
    for flag in ("--out", "--fragment-only"):
        r = obs[flag]
        if r["rc"] != 0:
            said.append(f"{flag}: {_w3_said(r['rc'], r['out'])}")
        elif sorted(p.text for p in ShownPage(r["html"]).of("slug")) != sorted(obs["nodes"]):
            said.append(f"{flag}: no page of the tree's nodes at {r['at']}")
        if r["root"]:
            said.append(f"{flag}: written in the page root as well: {_few(r['root'])}")
        if r["home"]:
            said.append(f"{flag}: written under <HOME>/explainers as well: {_few(r['home'])}")
    return not said, "; ".join(said) or "--out and --fragment-only write where they are told, and nowhere else"


def fetch_w3_out(ctx):
    obs = {}
    for flag, name in (("--out", "x.html"), ("--fragment-only", "y.html")):
        world, tree = wave3_world(ctx, "out")
        at = Path(tempfile.mkdtemp(prefix="w3-out-", dir=ctx.scratch)).resolve() / name
        rc, out = w3_child(world, tree, [FEATURES_GEN, flag, str(at)])
        obs[flag] = {"rc": rc, "out": out, "html": _read(at), "at": str(at), "root": _files_under(tree / PAGE_ROOT),
                     "home": _files_under(world.home / "explainers")}
        obs["nodes"] = tree_nodes(_read(tree / FEATURES))
    return obs


W3_COPY = re.compile(r"^.*\bcp .+$", re.M)      # the whole printed line: a user pastes all of it


def w3_copy_want(tree):
    """The one copy command the refusal prints in `tree`, whose docs folder is there: whole paths, quoted for a shell."""
    return shlex.join(["cp", "-n", f"{tree}/{FEATURES_TEMPLATE}", f"{tree}/{FEATURES}"])


def w3_no_tree_rule(obs):
    """`w3-no-tree-refusal` (P3): with a backlog and no feature tree, exit 2, no file in the page root, the line naming
    the missing file, and exactly one copy command, which names the template and, run unchanged, leads to a page of
    P2 (a)-(c)."""
    line = f"CANNOT RUN — {obs['missing']} is missing."
    said = [] if obs["rc"] == 2 else [f"exit {obs['rc']}, not 2 — {_tail(obs['out'])}"]
    said += [] if any(ln.startswith(line) for ln in obs["out"].splitlines()) else [f"no line `{line}`"]
    said += [f"files in the page root: {_few(obs['files'])}"] if obs["files"] else []
    copies = [c.strip() for c in W3_COPY.findall(obs["out"])]
    if copies != [obs["want"]]:
        said.append(f"copy commands: {_few(copies) or 'none'}; want one, `{obs['want']}`")
    elif obs["copied"][0] != 0:
        said.append(f"`{copies[0]}` fails: {_w3_said(*obs['copied'])}")
    else:
        said += [f"after the copy: {s}" for s in first_page_faults(obs["after"])]
    return not said, "; ".join(said) or f"exit 2 naming {FEATURES}, and its one copy command leads to the page"


def fetch_w3_no_tree(ctx):
    world, tree = wave3_world(ctx, "notree", files={BACKLOG: _read(ctx.src / TEMPLATE)})
    return no_tree_seen(world, tree)


def no_tree_seen(world, tree, run=w3_child):
    """The refusal in a tree with no features file, the copy command it prints, run, and the first page after it."""
    if (tree / FEATURES).exists():
        raise NotRun(f"the wave-3 tree carries {FEATURES}")
    rc, out = run(world, tree, [FEATURES_GEN])
    obs = {"rc": rc, "out": out, "missing": str(tree / FEATURES), "files": _files_under(tree / PAGE_ROOT),
           "want": w3_copy_want(tree)}
    copies = [c.strip() for c in W3_COPY.findall(out)]
    if copies == [obs["want"]]:            # the only text ever handed to a shell: the command worked out here
        obs["copied"] = _child(world.bindir / "sh", ["-c", copies[0]], tree, world.env, 60, " in the wave-3 world")
        obs["after"] = first_page(world, tree, run)
    return obs


# --- P4: the tray, and Refresh with no page runner
def w3_tray_rule(obs):
    """`w3-tray-on-first-page` (P4 (a)-(c)): wave 2's tray rule over `/features`, and the marker once in `questions.md`,
    in an entry whose heading names the page."""
    if obs.get("status", 200) != 200:
        return False, f"GET /{FEATURES_SLUG} answered {obs['status']}: the tray was not driven"
    ok, text = tray_rule(obs)
    if not ok:
        return ok, text
    entries = [e for e in obs["questions"].split("\n---\n") if obs["marker"] in e]
    n = obs["questions"].count(obs["marker"])
    head = next((ln for ln in (entries[0].splitlines() if entries else []) if ln.startswith("## ")), "")
    said = [] if n == 1 else [f"the marker is in questions.md {n} times"]
    said += [] if says(FEATURES_SLUG, head) else [f"its entry's heading does not name the page: {head or 'no heading'}"]
    return not said, "; ".join(said) or f"{text}, once, under `{head}`"


def fetch_w3_tray(ctx, node=shutil.which, jsdom=_jsdom_present):
    def can_drive():
        if node("node") is None or not jsdom(ctx.src):
            raise NotRun("node or node_modules/jsdom is not installed: the tray is driven in jsdom")
    world, tree = wave3_world(ctx, "tray")
    return tray_seen(first_page(world, tree), tree, world_served(world, tree),
                     functools.partial(tray_drive, src=ctx.src), can_drive=can_drive)


def tray_seen(page, tree, serve, drive, can_drive=lambda: None):
    """`page` (`first_page`'s) as `serve` serves it, its tray driven by `drive`, and what `questions.md` then holds.
    `can_drive` raises, before a server starts, when the driver cannot run."""
    obs = {"gen": (page["rc"], page["out"]), "qbox": 'id="qbox"' in page["html"]}
    if page["rc"] != 0 or not obs["qbox"]:
        return obs
    can_drive()
    marker = f"w3-tray-{os.urandom(8).hex()}"
    root = tree / PAGE_ROOT
    got = serve_and_drive(serve, root, drive, marker, slug=FEATURES_SLUG)
    if got["start"][0] != 0:
        raise NotRun(f"the wave-1 server did not start: {_w3_said(*got['start'])}")
    return {**obs, **got, "marker": marker, "questions": _read(root / "questions.md")}


def w3_refresh_rule(obs):
    """`w3-no-runner-refresh` (P4 (d)): with a features page and no page runner registered, Refresh answers 400 saying
    so, the page's bytes are the same and no `.regen-failed` file is left."""
    if obs["gen"][0] != 0:
        return False, f"the generator did not write the first page: {_w3_said(*obs['gen'])}"
    want = "no page runner is registered"
    said = [] if obs["status"] == 400 else [f"POST /regenerate answered {obs['status']}, not 400"]
    said += [] if want in obs["said"] else [f"the answer does not say `{want}`: {_tail(obs['said'])[:200]}"]
    said += [] if obs["same"] else ["the page changed"]
    said += [f"left behind: {_few(obs['failed'])}"] if obs["failed"] else []
    return not said, "; ".join(said) or f"400, `{want}`, the page unchanged, no .regen-failed"


def fetch_w3_refresh(ctx):
    world, tree = wave3_world(ctx, "refresh")
    return refresh_seen(first_page(world, tree), tree, world_served(world, tree))


def refresh_seen(page, tree, serve):
    """`page` (`first_page`'s) as `serve` serves it, and what Refresh answers and leaves."""
    if page["rc"] != 0:
        return {"gen": (page["rc"], page["out"])}
    root, at = tree / PAGE_ROOT, Path(page["want"])
    before = at.read_bytes()
    with serve as st:
        if st.rc != 0:
            raise NotRun(f"the wave-1 server did not start: {_w3_said(st.rc, st.out)}")
        status, text = request(st.port, "POST", "/regenerate", {"page": FEATURES_SLUG})
    return {"gen": (0, page["out"]), "status": status, "said": text or "", "same": at.is_file() and at.read_bytes() == before,
            "failed": [f for f in _files_under(root) if ".regen-failed" in f]}


# --- P5: a link is drawn when its page is there
W3_LINE = re.compile(r"^not linked, no such page in (.+?): (.+)$", re.M)
W3_ROW = re.compile(r"^#(\d+) ·")
W3_BUILDS = ("first", "second", "third", "--out", "--fragment-only")


def _to_view(href: str) -> str | None:
    """Which of `W3_VIEWS` a link leads to, or None."""
    path = (href or "").split("#")[0].split("?")[0]
    return path[1:] if path[:1] == "/" and path[1:] in W3_VIEWS else None


def dead_links(page: ShownPage, answers: dict) -> list:
    """Every link of `page` that P5 (d) calls dead, with why. `answers` is `{path: (status, ids)}` as the server gave
    them; `ids` is None where the page's ids are not looked at."""
    dead = []
    for href in page.links:
        h = href or ""
        if h.startswith("#"):
            why = None if h[1:] in page.ids else "no such id on the page"
        elif h.startswith("/") and not h.startswith("//"):
            path, _, frag = h.partition("#")
            status, ids = answers.get(path, (None, None))
            why = (f"answered {status}" if status != 200 else
                   "that page has no such id" if ids is not None and frag and frag not in ids else None)
        else:
            why = None if re.fullmatch(r"https://[\w.-]+\.[a-z]+(?:[/?#]\S*)?", h) else "not a link P5 names"
        if why:
            dead.append(f"{h or '(empty)'} — {why}")
    return dead


def w3_links_rule(obs):
    """`w3-links-present-only` (P5): five builds. The first links to none of the three other pages, shows their words
    and every copy of every backlog row whole (`due_rows`) and plainly, and says in one line
    which pages it did not link to; the second, with all three there, links every node and every copy of a row and does
    not say it; the third, `goals.html` removed, names that page alone; the two that write elsewhere link to all three. Every link of the first three was followed."""
    builds, said = obs["builds"], []
    for name in W3_BUILDS:
        b = builds.get(name)
        if b is None or b["rc"] != 0 or not b["html"]:
            why = "not run" if b is None else _w3_said(b["rc"], b["out"])
            return False, "; ".join(said + [f"{name} build: no page — {why}"])
        page = ShownPage(b["html"])
        views = [_to_view(h) for h in page.links]
        named = [(m[0], m[1].split(", ")) for m in W3_LINE.findall(b["out"])]
        absent = {"first": W3_VIEWS, "second": (), "third": ("goals",)}.get(name)
        if absent is None:
            gone = [v for v in W3_VIEWS if v not in views]
            said += [f"{name}: no link to {_few(gone)}"] if gone else []
            continue
        drawn = [v for v in absent if v in views]
        said += [f"{name}: a link to {_few(drawn)}, which is not there"] if drawn else []
        want = [(obs["root"], list(absent))] if absent else []
        said += [] if named == want else [f"{name}: the line of pages not linked says {named or 'nothing'}"]
        heads, rows = page.of("head"), [(int(m[1]), p) for p in page.of("frag") if (m := W3_ROW.match(p.text))]
        if len(heads) != len(obs["nodes"]):
            said.append(f"{name}: {len(heads)} node headings for {len(obs['nodes'])} nodes")
        for v in ("goals", "goal-tree"):
            words = [h.node for h in heads if not says(v, h.text)]
            said += [f"{name}: the word {v} is not in {_few(words)}"] if words else []
            if v not in absent:
                bad = [h.node for h in heads if [x for x in h.links if _to_view(x) == v] != [f"/{v}#{h.node}"]]
                said += [f"{name}: not one link to /{v} ending in its id: {_few(bad)}"] if bad else []
        due, numbers = collections.Counter(obs["rows"]), {n for _, n, _ in obs["rows"]}
        shown = collections.Counter((p.node, n, p.text) for n, p in rows if n in numbers)      # a done row is not due
        for what, off in (("not shown whole", due - shown), ("shown but not due", shown - due)):
            said += [f"{name}: {what}: {_few(f'`{text}` under {at}' for at, _, text in sorted(off.elements()))}"] if off else []
        if "backlog-table" not in absent:
            bad = [n for n, p in rows if ("/backlog-table", f"i{n}") not in [
                tuple((h or "").split("#", 1)) for h in p.links]]
            said += [f"{name}: rows {_few(bad)} do not link to their row"] if bad else []
        said += [f"{name}: a row is marked `no such backlog row`"] if "no such backlog row" in b["html"] else []
        dead = dead_links(page, b["answers"])
        said += [f"{name}: dead links: {_few(dead)}"] if dead else []
        no_way = [h.node for h in heads if f"#{h.node}" not in page.links]
        said += [f"{name}: no link on the page leads to {_few(no_way)}"] if no_way else []
    return not said, "; ".join(said) or "five builds: each link drawn only when its page is there, and none dead"


def follow_links(port: int, html_text: str, every=False) -> dict:
    """`{path: (status, ids or None)}` for every path a page links to with a `/`; ids for the features and backlog
    pages alone (P5: the goals and goal-tree pages are stand-ins with no node ids), or for `every` page."""
    paths = {h.partition("#")[0] for h in ShownPage(html_text).links if h and h.startswith("/")}
    got = {}
    for path in sorted(paths):
        status, text = request(port, "GET", path)
        read = every or path.strip("/") in (FEATURES_SLUG, PAGE_SLUG)
        got[path] = (status, set(ShownPage(text or "").ids) if read else None)
    return got


def fetch_w3_links(ctx):
    world, tree = wave3_world(ctx, "links")
    away = Path(tempfile.mkdtemp(prefix="w3-away-", dir=ctx.scratch)).resolve()
    page = first_page(world, tree)
    return links_seen(page, first_followed(page, world_served(world, tree)), world, tree, world_served(world, tree), away)


def first_followed(page, serve) -> dict:
    """What `serve` answers to each link of `page` (`follow_links`), read before anything else writes in the page root.
    A page that was not built has no links: no server is started (r3 CX-1)."""
    if page["rc"] != 0 or not page["html"]:
        return {}
    with serve as st:
        if st.rc != 0:
            raise NotRun(f"the wave-1 server did not start: {_w3_said(st.rc, st.out)}")
        return follow_links(st.port, page["html"])


def links_seen(first, followed, world, tree, serve, away, run=w3_child):
    """P5's five builds in one tree: `first`, the page `first_page` built, with what its links answered (`followed`,
    `first_followed`'s), and four more made here. The second and third are followed on the server `serve`; the last two
    write in `away`."""
    root = tree / PAGE_ROOT
    builds: dict = {"first": {"rc": first["rc"], "out": first["out"], "html": first["html"], "answers": followed}}
    obs = {"root": str(root), "nodes": tree_nodes(_read(tree / FEATURES)), "builds": builds,
           "rows": due_rows(_read(tree / FEATURES), _read(tree / BACKLOG))}
    if not obs["rows"]:
        raise NotRun("the world's backlog has no open row under a node: no row to look for")

    def build(name, port=None, extra=(), at=root / f"{FEATURES_SLUG}.html"):
        rc, out = run(world, tree, [FEATURES_GEN, *extra])
        text = _read(at)
        builds[name] = {"rc": rc, "out": out, "html": text, "answers": {} if port is None else follow_links(port, text)}
        return rc == 0 and bool(text)

    if first["rc"] != 0 or not first["html"]:
        return obs
    with serve as st:
        if st.rc != 0:
            raise NotRun(f"the wave-1 server did not start: {_w3_said(st.rc, st.out)}")
        rc, out = run(world, tree, [GENERATOR])
        if rc != 0:
            raise NotRun(f"the backlog page the second build needs was not built: {_w3_said(rc, out)}")
        for v in ("goals", "goal-tree"):
            (root / f"{v}.html").write_text(f"<!doctype html><title>{v}</title><p>A stand-in page.</p>\n")
        if not build("second", st.port):
            return obs
        (root / "goals.html").unlink()
        if not build("third", st.port):
            return obs
    for flag, name in (("--out", "x.html"), ("--fragment-only", "y.html")):
        build(flag, extra=(flag, str(away / name)), at=away / name)
    return obs


# --- P6: the page's own words
W3_REBUILD = f"python3 {FEATURES_GEN}"
W3_WHEN = r"\d{4}-\d\d-\d\d[T ]\d\d:\d\d"


def w3_words_rule(obs):
    """`w3-own-words` (P6 (a)-(f)), over the first pages of two worlds that share no name, title or area: each shows
    its own nodes and open rows and none of the other's, and no slug of this repository's own feature tree; the
    `built` paragraph gives the time and the command that rebuilds the page and speaks of no hook; nothing speaks of
    a self-test; the legend line that names the tree claims no enforcement."""
    said, worlds = [], obs["worlds"]
    for name, own, other in (("first", worlds[0], worlds[1]), ("second", worlds[1], worlds[0])):
        if own["rc"] != 0 or not own["html"]:
            said.append(f"{name} world: no page — {_w3_said(own['rc'], own['out'])}")
            continue
        page = ShownPage(own["html"])
        text = page.text
        ours, theirs = ([*tree_nodes(w["tree"]), *open_rows(w["backlog"]).values()] for w in (own, other))
        lost, strays = [x for x in ours if not says(x, text)], [x for x in theirs if says(x, text)]
        said += [f"{name} world: does not show {_few(lost)}"] if lost or not ours else []
        said += [f"{name} world: shows the other's {_few(strays)}"] if strays else []
        slugs = [s for s in obs["slugs"] if says(s, text)]
        said += [f"{name} world: this repository's {_few(slugs)}"] if slugs else []
        built = [p.text for p in page.of("built")]
        if len(built) != 1 or not re.search(rf"Built {W3_WHEN}", built[0]) or W3_REBUILD not in built[0]:
            said.append(f"{name} world: the built paragraph lacks the time or `{W3_REBUILD}`")
        if any(re.search(r"\b(?:hooks?|lags?|watcher)\b", b, re.I) for b in built):
            said.append(f"{name} world: the built paragraph speaks of a hook")
        said += [f"{name} world: a sentence about a self-test"] if re.search(r"self-tests?\b", text, re.I) else []
        legend = [p.text for p in page.of("legend") if FEATURES in p.text]
        if not legend or any("Enforced by" in x or "check-features.py" in x for x in legend):
            said.append(f"{name} world: the legend line {'claims enforcement' if legend else 'is not there'}")
    return not said, "; ".join(said) or "two worlds, each page only its own words and the page's"


def own_slugs(src) -> list:
    """The nodes of this repository's own feature tree, less two that are also the names of pages."""
    slugs = [s for s in tree_nodes(_read(src / FEATURES)) if s not in ("goals", "goal-tree")]
    if not slugs:
        raise NotRun(f"no slug read in this repository's {FEATURES}")
    return slugs


def fetch_w3_words(ctx):
    return {"slugs": own_slugs(ctx.src), "worlds": [w3_first(ctx, "first"), w3_first(ctx, "second")]}


def input_texts(tree: str, backlog: str) -> list:
    """The runs of text a world's tree and backlog hold, longest first: names, field values, areas, row cells and
    titles. A field that is a word of the FORMAT (a `state:`, a size, a status word) is left out: those are the
    page's own words too. So is prose outside those fields. What is left out here is not subtracted, so where a page
    shows it, it STAYS in the list a person reads (or turns the target red): the list errs toward showing more."""
    found = set(tree_nodes(tree))
    for ln in tree.splitlines():
        if ln.startswith("## "):
            found.add(ln[3:].strip())
        m = re.match(r"(?!state:)[a-z][a-z-]*: (.+)", ln)
        if m:
            found |= {m[1].strip(), *re.findall(r"\(([^()]+)\)", m[1] if ln.startswith("areas:") else "")}
    for cells in _backlog_cells(backlog):
        item = re.sub(r"\s*⟦.*?⟧", "", cells[1])
        found |= {item.replace("**", ""), *re.findall(r"\*\*(.+?)\*\*", item), item.split("** — ")[-1]}
        if len(cells) > 3:
            found |= {cells[2], *re.findall(r"\(([^()]+)\)", cells[4])}
        found |= {cells[-1].partition(" — ")[2]}
    return sorted((f for f in found if len(f) > 1), key=lambda f: (-len(f), f))


def own_words(world: dict) -> set:
    """P6 (g): each piece of text a world's page shows, once, less that world's input in either case of letter, every
    number, the build's date and time, the commit and the mark for uncommitted changes. What has no letter left is
    no word."""
    drop = [re.compile(rf"(?<![\w/-]){re.escape(t)}(?![\w/-])", re.I) for t in input_texts(world["tree"], world["backlog"])]
    drop += [re.compile(p) for p in (W3_WHEN, r"· (?:[0-9a-f]{7,40}\b|commit UNKNOWN(?: \([^)]*\))?)",
                                     r"· (?:uncommitted changes|UNCOMMITTED CHANGES UNKNOWN)", r"\d[\d,.:]*")]
    words = set()
    for piece in ShownPage(world["html"]).pieces:
        for p in drop:
            piece = p.sub(" ", piece)
        piece = " ".join(piece.split())
        if re.search(r"[^\W\d_]", piece):
            words.add(piece)
    return words


def w3_held_rule(obs):
    """`w3-held-words` (P6 (g)): the own words of the two first pages, together, are exactly the held ones, both ways."""
    for w in obs["worlds"]:
        if w["rc"] != 0 or not w["html"]:
            return False, f"no first page to read words from — {_w3_said(w['rc'], w['out'])}"
    shown, held = set().union(*(own_words(w) for w in obs["worlds"])), set(obs["held"])
    new, gone = sorted(shown - held), sorted(held - shown)
    said = [f"{len(new)} shown and not held: {_few([repr(x[:60]) for x in new])}"] if new else []
    said += [f"{len(gone)} held and not shown: {_few([repr(x[:60]) for x in gone])}"] if gone else []
    return not said and bool(shown), "; ".join(said) or f"{len(shown)} pieces of the page's own words, all held"


def fetch_w3_held(ctx):
    return {"worlds": [w3_first(ctx, "first"), w3_first(ctx, "second")], "held": WAVE3_HELD_WORDS}


# --- P7: here, nothing else moved
def wave3_base_present(src: Path, commit: str) -> bool:
    r = subprocess.run(["git", "cat-file", "-e", f"{commit}^{{commit}}"], cwd=src, capture_output=True,
                       env=_fixture_git().env())
    return r.returncode == 0


def need_base(ctx, commit, present=wave3_base_present, wave=3):
    if not present(ctx.src, commit):
        raise NotRun(f"commit {commit[:9]} is not in this tree's history (a shallow clone?): wave {wave} is compared with it")


def wave3_suites(ctx, run=run_child) -> dict:
    """`{script: (rc, output)}` of the six suites of the cuts table over this repository's files, run ONCE a run and
    read by `w3-suites-fresh` and `w3-mutations-grew` both; a run that could not finish is NOT RUN for both."""
    if "w3-suites" not in ctx.cache:
        ctx.cache["w3-suites"] = attempt(lambda: {
            rel: run(here_tree(ctx), [rel, "--self-test"], timeout=240, speaks=True) for rel in WAVE3_BASE_COUNTS})
    return need(ctx.cache["w3-suites"])


def w3_suite_run(ctx, script, run=run_child) -> tuple:
    """(rc, output) of one suite over this repository's files, run ONCE a run whichever target asks first: one of the six
    is `wave3_suites`' own result, any other is run and kept here. A suite with no output is NOT RUN, naming it."""
    key = f"w3-suite {script}"
    if script in WAVE3_BASE_COUNTS:
        got = wave3_suites(ctx, run).get(script, (None, ""))
    else:
        if key not in ctx.cache:
            ctx.cache[key] = attempt(lambda: run(here_tree(ctx), [script, "--self-test"], timeout=240, speaks=True))
        got = ctx.cache[key]
        if isinstance(got, Failed):
            need(Failed(f"{script}: {got.why}", got.word))
    if not got[1].strip():
        raise NotRun(f"{script}: its suite left no output to read")
    return got


def _passed(out: str) -> int | None:
    """The passed cases of a suite's own tally, its last line; None when it names none or not all passed."""
    m = PASS_LINE_RE.search(_tail(out))
    return int(m[1]) if m and m[1] == m[2] else None


def w3_suites_rule(obs):
    """`w3-suites-fresh` (P7 (a)): each of the six exits 0 with no fewer cases than at the base commit; the two scripts
    a tray case may move between are counted together."""
    suites, said, counts = obs["suites"], [], {}
    for rel in WAVE3_BASE_COUNTS:
        rc, out = suites.get(rel, (None, "not run"))
        counts[rel] = _passed(out)
        if rc != 0 or counts[rel] is None:
            said.append(f"{Path(rel).name}: {_w3_said(rc, out)}")
    groups = [(rel,) for rel in WAVE3_BASE_COUNTS if rel not in W3_TRAY_PAIR] + [W3_TRAY_PAIR]
    for group in groups:
        want, got = sum(WAVE3_BASE_COUNTS[r] for r in group), sum(counts[r] or 0 for r in group)
        if got < want:
            said.append(f"{' + '.join(Path(r).name for r in group)}: {got} cases, {want} at the base commit")
    return not said, "; ".join(said) or f"six suites, {sum(counts.values())} cases, none fewer than at {WAVE3_BASE[:9]}"


def w3_checkers_rule(obs):
    """`w3-checkers-here` (P7 (b)): check-features and check-anchors exit 0 over this repository."""
    said = [f"{Path(rel).name}: {_w3_said(*obs.get(rel, (None, 'not run')))}" for rel in W3_CHECKERS
            if obs.get(rel, (None,))[0] != 0]
    return not said, "; ".join(said) or "check-features.py and check-anchors.py exit 0"


W3_CHECKERS = ("scripts/check-features.py", "scripts/check-anchors.py")


def fetch_w3_checkers(ctx):
    return {rel: run_child(here_tree(ctx), [rel], timeout=240) for rel in W3_CHECKERS}


W3_SET_ASIDE = (      # P7 (c)'s exclusions, in its order; each is what BOTH pages lose before they are compared
    (re.compile(r'(<span class="chrome-when">generated <time>).*?(</time>)', re.S), r"\1\2"),
    (re.compile(r'(<p class="built"><strong>Built )\S+?(\.</strong>)'), r"\1\2"),
    (re.compile(r"\d+( PR subjects?\s+(?:was|were) read)"), r"\1"),
    (re.compile(r" ?⚠ The capitalisation here is load-bearing: the self-test(?:(?!</p>).)*?measured, it did\.", re.S), ""),
    (re.compile(r'<p class="legend">Tree: .*?</p>', re.S), ""),
    (re.compile(r'(<p class="legend"><strong>Two of the six sources are keyword matches).*?(</p>)', re.S), r"\1\2"))


def set_aside(text: str) -> str:
    """`text` less what P7 (c) names. All other whitespace is the page's own (r1 CX-2, r2 CX-2): the one character more
    is the single space that joins the self-test's sentence to the one before it."""
    for pattern, new in W3_SET_ASIDE:
        text = pattern.sub(new, text)
    return text


def w3_home_rule(obs):
    """`w3-home-page-unchanged` (P7 (c)): over one fixed input, the base commit's generator and the tree's own give
    equal pages once `W3_SET_ASIDE` is set aside; a page with no node heading is no comparison."""
    for side in ("before", "after"):
        rc, out = obs[side + "_run"]
        if rc != 0 or not ShownPage(obs[side]).of("head"):
            return False, f"the {side} page was not written: {_w3_said(rc, out)}"
    differs = pages_differ(set_aside(obs["before"]), set_aside(obs["after"]))
    return not differs, differs or (f"the page equals the one of {WAVE3_BASE[:9]}, "
                                    f"{len(ShownPage(obs['after']).of('head'))} nodes")


def pages_differ(before: str, after: str) -> "str | None":
    """The first line where two pages differ, and what each has there; None when they are equal."""
    a, b = before.split("\n"), after.split("\n")
    if a == b:
        return None
    i = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    show = lambda t: t[i][:140] if i < len(t) else "(end of page)"  # noqa: E731
    return f"the page differs from line {i + 1}: was `{show(a)}`, is `{show(b)}`"


def history_tree(ctx) -> Path:
    """This repository's files AND history: a clone (its objects shared) holding the working copy's tracked files."""
    dst = Path(tempfile.mkdtemp(prefix="hist", dir=ctx.scratch)).resolve() / "t"
    r = subprocess.run(["git", "clone", "-q", "--shared", str(ctx.src), str(dst)], capture_output=True, text=True,
                       env=_fixture_git().env())
    if r.returncode:
        raise NotRun(f"the tree could not be cloned with its history: {r.stderr.strip()[:200]}")
    for rel in _css().tracked(ctx.src):
        if (ctx.src / rel).is_file() and not (ctx.src / rel).is_symlink():
            (dst / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ctx.src / rel, dst / rel)
    return dst


def pages_of_two_sides(ctx, commit, script, slug) -> dict:
    """The page `slug` built twice over this repository's files and history: by the tree's own scripts (`after`), then by
    the scripts of `commit` (`before`); beside each, the build's (rc, output)."""
    tree, pages = history_tree(ctx), {}
    for side in ("after", "before"):
        if side == "before":      # the ONE difference between the two runs: the base commit's scripts
            tar = tree.parent / "base.tar"
            r = subprocess.run(["git", "archive", "-o", str(tar), commit, "scripts"], cwd=ctx.src,
                               capture_output=True, text=True, env=_fixture_git().env())
            if r.returncode:
                raise NotRun(f"`git archive {commit[:9]}` failed: {r.stderr.strip()[:200]}")
            shutil.rmtree(tree / "scripts")
            shutil.unpack_archive(tar, tree, filter="data")
        shutil.rmtree(tree / "home", ignore_errors=True)
        root = tree / "home" / "explainers"
        root.mkdir(parents=True)
        for v in W3_VIEWS:
            (root / f"{v}.html").write_text(f"<!doctype html><title>{v}</title><p>A stand-in page.</p>\n")
        shutil.copyfile(tree / SEED_SOURCE, root / SEED_PAGE)
        pages[side + "_run"] = run_child(tree, [script], timeout=240, speaks=True)
        pages[side] = _read(root / f"{slug}.html")
    return pages


def fetch_w3_home(ctx, present=wave3_base_present):
    need_base(ctx, WAVE3_BASE, present)
    return pages_of_two_sides(ctx, WAVE3_BASE, FEATURES_GEN, FEATURES_SLUG)


def _cut_groups(scripts) -> list:
    """The scripts a cut edits, each alone but the tray pair together (P7 (d))."""
    pair = [r for r in scripts if r in W3_TRAY_PAIR]
    return [(r,) for r in scripts if r not in pair] + ([tuple(pair)] if pair else [])


def without_their_own(wants: dict) -> list:
    """The keys of `wants` (key -> the entries that serve it) left with none when each entry goes to one key. An entry
    already given is taken back when its holder can have another, so a key is left out only when no way serves them all."""
    holder: dict = {}

    def give(key, tried: set) -> bool:
        for entry in wants[key]:
            if entry not in tried:
                tried.add(entry)
                if entry not in holder or give(holder[entry], tried):
                    holder[entry] = key
                    return True
        return False
    return [key for key in wants if not give(key, set())]


def w3_mutations_rule(obs, cuts=None):
    """`w3-mutations-grew` (P7 (d)): for each cut, each script it edits has a mutation the base commit's list lacks,
    naming a case that begins with the cut's prefix, that the shared run printed as passed and that the base's script
    did not hold, and a different one for each cut and script (`without_their_own`); the instrument's own list holds one
    for each of P1 to P8 and C1 to C4; each list (the tray pair's two together) is longer than the base's by at least
    the cuts that edit the script, the instrument's by twelve, so an entry replaced is none added; the pin file agrees
    with every list. `cuts` is `WAVE3_CUTS` when none is given."""
    items = (*(f"P{n}" for n in range(1, 9)), *(f"C{n}" for n in range(1, 5)))
    said, more, wants = [], collections.Counter({(W3_INSTRUMENT,): len(items)}), {}
    for cut, scripts in (WAVE3_CUTS if cuts is None else cuts).items():
        prefix = f"explain wave 3 cut {cut}:"
        for group in _cut_groups(scripts):
            named = " + ".join(Path(r).name for r in group)
            more[group] += 1
            if any(prefix in obs["base"][r] for r in group):
                said.append(f"cut {cut}, {named}: the base commit already holds `{prefix}`")
            cases = [(r, i, e) for r in group for i, names in enumerate(obs["new"][r]) for e in names if e.startswith(prefix)]
            unseen = [e for r, _, e in cases if e not in obs["ok"][r]]
            if not cases:
                said.append(f"cut {cut}, {named}: no new mutation")
                continue
            wants[f"cut {cut}, {named}"] = [(r, i) for r, i, _ in cases]
            if unseen:
                said.append(f"cut {cut}, {named}: not printed as passed: {_few(unseen, 1)}")
    said += [f"{want}: each new mutation that names its case counts for another cut" for want in without_their_own(wants)]
    lacks = [k for k in items if not any(e.startswith(f"explain wave 3 {k}:") for names in obs["new"][W3_INSTRUMENT] for e in names)]
    said += [f"the instrument's list has no new mutation for {', '.join(lacks)}"] if lacks else []
    for group, n in more.items():
        was, now = (sum(obs["counts"][r][i] for r in group) for i in (0, 1))
        if now < was + n:
            said.append(f"{' + '.join(Path(r).name for r in group)}: {now} mutations, not the base's {was} and {n} more")
    off = sorted(k for k in obs["pins"].keys() | obs["lists"].keys() if obs["pins"].get(k) != obs["lists"].get(k))
    said += [f"the pin file disagrees with the list of {_few(off)}"] if off else []
    return not said, "; ".join(said) or "each cut added a mutation to each script it edits; every pin agrees"


W3_OK_LINE = re.compile(r"^  ok     (.+)$", re.M)


def expect_names(entries) -> list:
    """Every case name the entries' `expect` fields hold: a string gives one, a list gives each (r4 CL-2), none gives none."""
    return [n for m in entries if m.get("expect")
            for n in ([m["expect"]] if isinstance(m["expect"], str) else m["expect"])]


def _w3_manifest(script: str) -> str:
    return f"scripts/mutations/{Path(script).stem}.json"


def fetch_w3_mutations(ctx, present=wave3_base_present, cuts=None, bases=(WAVE3_BASE, WAVE3_CHECKERS_BASE), run=run_child):
    """What `w3_mutations_rule` reads, of the six suites, the instrument, and each other script a cut names. The two
    checkers are compared with the second of `bases`, every other script with the first."""
    for commit in bases:
        need_base(ctx, commit, present)

    def at_base(script, rel):
        commit = bases[1] if script in W3_CHECKERS else bases[0]
        r = subprocess.run(["git", "show", f"{commit}:{rel}"], cwd=ctx.src, capture_output=True, text=True,
                           env=_fixture_git().env())
        return r.stdout if r.returncode == 0 else ""
    obs: dict = {"new": {}, "base": {}, "ok": {}, "counts": {}}
    edited = itertools.chain.from_iterable((WAVE3_CUTS if cuts is None else cuts).values())
    for rel in dict.fromkeys((*WAVE3_BASE_COUNTS, W3_INSTRUMENT, *edited)):
        old = [json.dumps(m, sort_keys=True) for m in json.loads(at_base(rel, _w3_manifest(rel)) or "[]")]
        now = json.loads((ctx.src / _w3_manifest(rel)).read_text(encoding="utf-8"))
        obs["new"][rel] = [expect_names([m]) for m in now if json.dumps(m, sort_keys=True) not in old]
        obs["counts"][rel] = (len(old), len(now))
        obs["base"][rel] = at_base(rel, rel)
        # The instrument's own suite is the one never run here: this is a run of the instrument.
        obs["ok"][rel] = set(W3_OK_LINE.findall("" if rel == W3_INSTRUMENT else w3_suite_run(ctx, rel, run)[1]))
    space: dict = {}
    exec((ctx.src / "scripts/mutations/expected_mutations.py").read_text(encoding="utf-8"), space)
    obs["pins"] = {Path(k).stem: n for k, n in space["EXPECTED_MUTATIONS"].items()}
    obs["lists"] = {p.stem: len(json.loads(p.read_text(encoding="utf-8")))
                    for p in (ctx.src / "scripts/mutations").glob("*.json")}
    return obs


# --- P8: a page that has its tray is replaced only by one that has it
W3_OLD_PAGE = "<!doctype html><title>Old</title><p>An older page, with no tray.</p>\n"
W3_NO_TRAY = "WITHOUT the Ask tray"
# Each stand-in outcome: its exit code, whether it writes a page, and how the generator's reason for it begins.
W3_COMPOSER_WAYS = {
    "exit 3, a page without the tray": (3, True, "brief-compose.py exited 3:"),
    "exit 0, no file": (0, False, "brief-compose.py exited 0 and wrote no page"),
    "exit 0, a page without the tray": (0, True, "brief-compose.py exited 0 and wrote a page without the Ask tray")}
W3_COMPOSER = '''"""A stand-in composer (check-explain-waves.py, w3-keeps-tray-page): loaded, it answers as the real one; run,
it leaves a marker, then does what RC and WRITES say. Generated."""
import importlib.util as _u, pathlib as _p, sys
_spec = _u.spec_from_file_location("composer_real", _p.Path(__file__).with_name("composer-real.py"))
_real = _u.module_from_spec(_spec)
_spec.loader.exec_module(_real)
globals().update({k: v for k, v in vars(_real).items() if not k.startswith("__")})
RC, WRITES, MARKER = @RC@, @WRITES@, @MARKER@
if __name__ == "__main__":
    _p.Path(MARKER).write_text("run")
    if WRITES:
        out = _p.Path(sys.argv[sys.argv.index("--out") + 1])
        out.write_text("<!doctype html><title>x</title><p>no tray here</p>")
        out.with_name(out.stem + ".fragment.html").write_text("<p>no tray here</p>")
    sys.exit(RC)
'''


def stand_in_composer(tree: Path, rc: int, writes: bool) -> Path:
    """Put the stand-in in the composer's place in `tree`; the path of the marker it leaves when run."""
    real, marker = tree / "scripts" / "brief-compose.py", tree.parent / "composer-was-run"
    real.rename(real.with_name("composer-real.py"))
    real.write_text(W3_COMPOSER.replace("@RC@", repr(rc)).replace("@WRITES@", repr(writes))
                    .replace("@MARKER@", repr(str(marker))), encoding="utf-8")
    return marker


# P8 (c) and (d)'s line: the reason, then that the page was kept (`FAILED — <reason>; <page> is kept as it was`).
# ⟳ round 3: compared with the page's own path, never described by a pattern (architecture-review-2026-12-26-wave-3-text-targets).
W3_FAILED = "FAILED — "


def kept_line(out: str, page: str, why: str = "") -> bool:
    """Whether a line of `out` is `FAILED — <reason>; <page> is kept as it was`, `page` being the path the fetch made
    and the reason beginning with `why`."""
    tail = f"; {page} is kept as it was"
    return any(ln.startswith(W3_FAILED + why) and ln.endswith(tail) and ln[len(W3_FAILED):len(ln) - len(tail)].strip()
               for ln in out.split("\n"))


def w3_keeps_rule(obs):
    """`w3-keeps-tray-page` (P8): with no tray to lift, an absent page or one without a tray is written without it,
    exit 0, one `⚠` line saying so; a page with its tray keeps its bytes, exit 1, a `FAILED` line with the reason
    (`kept_line`). With each of the three other failures of the composer (which was run: its marker is there) the page with its tray
    does the same, and the reason is that failure's own (`W3_COMPOSER_WAYS`)."""
    said = []
    for name in ("no page", "a page without the tray"):
        r = obs[name]
        warned = [ln for ln in r["out"].splitlines() if ln.startswith("⚠") and W3_NO_TRAY in ln]
        if r["rc"] != 0:
            said.append(f"{name}: {_w3_said(r['rc'], r['out'])}")
        elif not ShownPage(r["after"]).of("head") or 'id="qbox"' in r["after"]:
            said.append(f"{name}: no new page without the tray was written")
        elif len(warned) != 1:
            said.append(f"{name}: {len(warned)} lines beginning ⚠ say `{W3_NO_TRAY}`")
    for name in ("a page with the tray", *W3_COMPOSER_WAYS):
        r = obs[name]
        if r["after"] != r["before"]:
            said.append(f"{name}: the page with its tray was {'replaced' if r['after'] else 'removed'}")
        why = W3_COMPOSER_WAYS[name][2] if name in W3_COMPOSER_WAYS else ""
        if r["rc"] != 1 or not kept_line(r["out"], r["page"], why):
            said.append(f"{name}: exit {r['rc']}, not 1 with a `FAILED` line saying why{why and f' (`{why}`)'} and that "
                        f"the page was kept — {_tail(r['out'])[:120]}")
        if not r.get("marker", True):
            said.append(f"{name}: the stand-in composer was never run")
    return not said, "; ".join(said) or "six ways to fail: a page with its tray is kept, one without is replaced and said"


def fetch_w3_keeps(ctx):
    obs, seed = {}, _read(ctx.src / SEED_SOURCE)
    if 'id="qbox"' not in seed:
        raise NotRun(f"{SEED_SOURCE} has no tray: no page with a tray to keep")
    for name, page in (("no page", None), ("a page without the tray", W3_OLD_PAGE), ("a page with the tray", seed),
                       *((way, seed) for way in W3_COMPOSER_WAYS)):
        world, tree = wave3_world(ctx, "keeps")
        root = tree / PAGE_ROOT
        root.mkdir(parents=True)
        at, marker = root / f"{FEATURES_SLUG}.html", None
        if name in W3_COMPOSER_WAYS:
            (root / f"{PAGE_SLUG}.html").write_text(seed, encoding="utf-8")
            marker = stand_in_composer(tree, *W3_COMPOSER_WAYS[name][:2])
        else:
            (tree / SEED_SOURCE).unlink()
        if page is not None:
            at.write_text(page, encoding="utf-8")
        rc, out = w3_child(world, tree, [FEATURES_GEN])
        obs[name] = {"rc": rc, "out": out, "page": str(at), "before": page or "", "after": _read(at),
                     **({} if marker is None else {"marker": marker.is_file()})}
    return obs


# --- C1 to C4: the two feature-tree checkers, and three suites, in a new project and here
W3_THREADS, W3_ANSWERS = "docs/goal-threads.md", "docs/goal-tree-answers.json"      # the two goal-tree files
W3_3 = "python3 scripts/check-features.py --goal-tree"
W3_ONE_NODE_MORE = ("\n### reading-list\nstate: absent\nexpected-because: a reader who likes one page asks what to read next\n"
                    "for: Keeps the pages a reader wants to come back to.\n")


def _no_goal_files(tree):
    there = [rel for rel in (W3_THREADS, W3_ANSWERS) if (tree / rel).exists()]
    if there:
        raise NotRun(f"the wave-3 tree carries {' and '.join(there)}: a new project keeps neither")


# A traceback's first line, however far set in; one of an exception group has `+` or `|` before it. A suite's
# `  ok     <name>` line whose name holds the word does not open with it.
W3_TRACE = re.compile(r"^[\s|+]*(?:Exception Group )?Traceback\b", re.M)


def _crash(out: str) -> list:
    return ["a traceback"] if W3_TRACE.search(out) else []


def checker_seen(world, tree, run=w3_child) -> dict:
    """One plain run of the feature-tree checker in a tree with no goal-tree file: its exit code, its output, and the
    text of the feature tree it read."""
    _no_goal_files(tree)
    rc, out = run(world, tree, [W3_CHECKERS[0]])
    return {"rc": rc, "out": out, "tree": _read(tree / FEATURES)}


def w3_no_goal_tree_rule(runs, wanted=2):
    """`w3-no-goal-tree` (C1 (a), (b)): each run exits 0 and prints one summary line, which counts the nodes this
    instrument counts in the tree and says `no goal tree`, and no traceback; each later run's tree has one node more. A
    list of another length than `wanted` is NOT MET."""
    said, before = [] if len(runs) == wanted else [f"{len(runs)} runs, not {wanted}"], None
    for i, r in enumerate(runs, 1):
        nodes = len(tree_nodes(r["tree"]))
        lines = [ln for ln in r["out"].splitlines() if ln.startswith("feature map: ")]
        count = re.match(r"feature map: (\d+) nodes\b", lines[0]) if len(lines) == 1 else None
        if r["rc"] != 0:
            said.append(f"run {i}: {_w3_said(r['rc'], r['out'])}")
        elif len(lines) != 1:
            said.append(f"run {i}: {len(lines)} lines begin `feature map: `, not 1")
        else:
            if count is None or int(count[1]) != nodes:
                said.append(f"run {i}: it counts {count[1] if count else 'no'} nodes, the tree has {nodes}")
            if "no goal tree" not in lines[0]:
                said.append(f"run {i}: it does not say `no goal tree`")
            said += [f"run {i}: {x}" for x in _crash(r["out"])]
        if before is not None and nodes != before + 1:
            said.append(f"run {i}: its tree has {nodes} nodes, not one more than {before}")
        before = nodes
    return not said, "; ".join(said) or f"{len(runs)} runs, the last over {before} nodes, each saying `no goal tree`"


def fetch_w3_no_goal_tree(ctx):
    world, tree = wave3_world(ctx, "nogoal")
    first = checker_seen(world, tree)
    with (tree / FEATURES).open("a", encoding="utf-8") as f:
        f.write(W3_ONE_NODE_MORE)
    return [first, checker_seen(world, tree)]


class W3Situation(typing.NamedTuple):
    """One row of C2's table: the files laid over the world's tree (text, bytes, or None for a folder in that place), one
    edit (a file, a pattern read line by line, what replaces it; a pattern of None takes the file away), the exit code
    wanted, the words the checker's answer (`W3_ANSWER`) must hold, and those no line of the output may."""
    files: dict
    edit: tuple
    rc: int
    holds: tuple
    lacks: tuple = ()


_THREADS_OK = "## GOAL welcome-screen\n- fix · backlog #1 · the welcome screen\n"
_ANSWERS_OK = '{"answers": []}'
_BOTH = {W3_THREADS: _THREADS_OK, W3_ANSWERS: _ANSWERS_OK}
_EMPTY = {W3_THREADS: "", W3_ANSWERS: _ANSWERS_OK}
_TWICE = (FEATURES, r"^areas: \(docs\)$", "areas: (docs), (onboarding)")
_UNCLAIMED = (BACKLOG, r"^(\| 4 \|.*)\(site/print\)", r"\1(billing)")
_BAD_STATE = (FEATURES, r"^state: built$", "state: weird")
_NO_FOR = (FEATURES, r"^for: Tells a new reader.*\n", "")
_BAD_DONE = (FEATURES, r"\Z", "done: the welcome screen ships\n")
_DONE = (FEATURES, r"\Z", 'done: 2026-12-24 10:00 "yes"\n')
_UNREADABLE = (BACKLOG, r"^\| 4 \|", "| 4a |")
_NO_PARENT = (BACKLOG, r"^(\| 2 \|.*)part of: backlog #1\b", r"\1part of: backlog #99")
_SAME_NAME = (FEATURES, r"^### setup-notes$", "### welcome-screen")
_ADR = (FEATURES, r"\Z", "adrs: 0001\n")
_OTHER_ADR = {"docs/adr/0002-other.md": "# Another decision\n"}
_NO_TREE = {FEATURES: "# Feature map\n"}
_NO_AREAS = (BACKLOG, r"^\| \d.*$", lambda row: re.sub(r"\((onboarding|docs|site.[a-z]+)\)", "", row[0]))
_NO_KIND = (BACKLOG, r"^(\| 4 \|.*) ⟦kind: story⟧", r"\1")
_SUMMARY, _NO_GOALS = "feature map: ", "no goal tree"
# C2's table, each row by its number in the plan. `_BOTH`: both goal-tree files, sound; `_EMPTY`: an empty threads file.
W3_SITUATIONS = {
    1: W3Situation({}, (), 0, (_SUMMARY, _NO_GOALS)),
    2: W3Situation({}, _TWICE, 1, ("onboarding",)),
    3: W3Situation({}, _UNCLAIMED, 1, ("billing",)),
    4: W3Situation({}, _BAD_STATE, 1, ("state 'weird'",)),
    5: W3Situation({}, _NO_FOR, 1, ("no `for:` line",)),
    6: W3Situation({}, _BAD_DONE, 1, ("malformed `done:` line",)),
    7: W3Situation({}, _DONE, 2, ("goal-threads.md",)),
    8: W3Situation({W3_THREADS: _THREADS_OK}, (), 2, ("goal-tree-answers.json",)),
    9: W3Situation({W3_ANSWERS: _ANSWERS_OK}, (), 2, ("goal-threads.md",)),
    10: W3Situation(_BOTH, (), 0, (_SUMMARY,), (_NO_GOALS,)),
    11: W3Situation({**_BOTH, W3_THREADS: _THREADS_OK + "## GOAL omega-node\n"}, (), 1, ("omega-node",)),
    12: W3Situation({**_BOTH, W3_ANSWERS: '{"answers": [{"key": "goal:omega-node", "asked": "12-24 09:00", "q": "q", "a": "a"}]}'},
                    (), 1, ("omega-node",)),
    13: W3Situation({**_BOTH, W3_ANSWERS: "{"}, (), 2, ("is not JSON",)),
    14: W3Situation({**_BOTH, W3_ANSWERS: '{"answers": {}}'}, (), 2, ("holds no `answers` list",)),
    15: W3Situation({**_BOTH, W3_ANSWERS: b"\xff"}, (), 2, ("goal-tree-answers.json UnicodeDecodeError",)),
    16: W3Situation({**_BOTH, W3_ANSWERS: None}, (), 2, ("goal-tree-answers.json IsADirectoryError",)),
    17: W3Situation({**_BOTH, W3_THREADS: b"\xff"}, (), 2, ("goal-threads.md cannot be read (UnicodeDecodeError)",)),
    18: W3Situation({**_BOTH, W3_THREADS: None}, (), 2, ("goal-threads.md cannot be read (IsADirectoryError)",)),
    19: W3Situation(_EMPTY, (), 0, (_SUMMARY,), (_NO_GOALS,)),
    20: W3Situation(_EMPTY, _DONE, 2, ("holds no `## GOAL` heading",)),
    21: W3Situation(_BOTH, _TWICE, 1, ("onboarding",)),
    22: W3Situation(_BOTH, _UNCLAIMED, 1, ("billing",)),
    23: W3Situation(_BOTH, _BAD_STATE, 1, ("state 'weird'",)),
    24: W3Situation(_BOTH, _NO_FOR, 1, ("no `for:` line",)),
    25: W3Situation(_BOTH, _BAD_DONE, 1, ("malformed `done:` line",)),
    26: W3Situation(_BOTH, _DONE, 1, ("records no such request",)),
    27: W3Situation({}, _UNREADABLE, 1, ("cannot read as a row",)),
    28: W3Situation(_BOTH, _UNREADABLE, 1, ("cannot read as a row",)),
    29: W3Situation({}, _NO_PARENT, 1, ("`part of: backlog #99` names a row that does not exist",)),
    30: W3Situation(_BOTH, _NO_PARENT, 1, ("`part of: backlog #99` names a row that does not exist",)),
    31: W3Situation({}, _SAME_NAME, 1, ("is a duplicate of the node",)),
    32: W3Situation(_BOTH, _SAME_NAME, 1, ("is a duplicate of the node",)),
    33: W3Situation(_OTHER_ADR, _ADR, 1, ("holds no `0001-*.md`",)),
    34: W3Situation({**_BOTH, **_OTHER_ADR}, _ADR, 1, ("holds no `0001-*.md`",)),
    35: W3Situation({}, (FEATURES, None, None), 2, ("features.md is missing",)),
    36: W3Situation(_BOTH, (FEATURES, None, None), 2, ("features.md is missing",)),
    37: W3Situation({}, (BACKLOG, None, None), 2, ("backlog.md is missing",)),
    38: W3Situation(_BOTH, (BACKLOG, None, None), 2, ("backlog.md is missing",)),
    39: W3Situation(_NO_TREE, (), 2, ("declares no nodes",)),
    40: W3Situation({**_BOTH, **_NO_TREE}, (), 2, ("declares no nodes",)),
    41: W3Situation({}, _NO_AREAS, 2, ("no `(area)` tags parsed",)),
    42: W3Situation(_BOTH, _NO_AREAS, 2, ("no `(area)` tags parsed",)),
    43: W3Situation({}, _ADR, 2, ("so no ADR number can be checked",)),
    44: W3Situation(_BOTH, _ADR, 2, ("so no ADR number can be checked",)),
    45: W3Situation({}, _NO_KIND, 0, (_SUMMARY, _NO_GOALS, "declares no kind")),
    46: W3Situation(_BOTH, _NO_KIND, 0, (_SUMMARY, "declares no kind"), (_NO_GOALS,)),
}


# How each line of the checker's answer opens, by the exit code: its summary and its warnings; its faults; its refusal.
W3_ANSWER = {0: ("feature map: ", "⚠ "), 1: ("✗ ",), 2: ("CANNOT RUN — ",)}


def situation_tree(base: Path, dst: Path, situation) -> Path:
    """`dst`: a copy of the tree `base` with one situation laid over it. An edit that changes nothing is NOT RUN: the
    checker would be judged on another situation than the row's."""
    shutil.copytree(base, dst, symlinks=True)
    for rel, body in situation.files.items():
        at = dst / rel
        at.parent.mkdir(parents=True, exist_ok=True)
        if body is None:
            at.mkdir()
        else:
            at.write_bytes(body if isinstance(body, bytes) else body.encode())
    if situation.edit:
        rel, pattern, new = situation.edit
        old = (dst / rel).read_text(encoding="utf-8")
        if pattern is None:
            (dst / rel).unlink()
            return dst
        text = re.sub(pattern, new, old, flags=re.M)
        if text == old:
            raise NotRun(f"the edit of {rel} changes nothing: no text there fits `{pattern}`")
        (dst / rel).write_text(text, encoding="utf-8")
    return dst


def w3_situations_rule(obs):
    """`w3-checker-situations` (C2): each row of `W3_SITUATIONS` ended with its exit code, its words in the checker's own
    answer (a word that a note or a crash prints is not one), none of those it must not say, and no traceback. The message
    names every row that did not."""
    said = []
    for n, want in W3_SITUATIONS.items():
        if n not in obs:
            said.append(f"row {n}: not run")
            continue
        rc, out = obs[n]
        answer = "\n".join(ln.lstrip() for ln in out.splitlines() if ln.lstrip().startswith(W3_ANSWER[want.rc]))
        wrong = _crash(out) + [f"does not say `{w}`" for w in want.holds if w not in answer]
        wrong += [f"says `{w}`" for w in want.lacks if w in out]
        if rc != want.rc:
            wrong.insert(0, f"exit {rc}, not {want.rc}")
        if wrong:
            said.append(f"row {n}: {', '.join(wrong)}")
    return not said, "; ".join(said) or f"{len(W3_SITUATIONS)} situations, each as its row wants"


def fetch_w3_situations(ctx):
    """Each situation in its own copy of ONE staged world's tree, several at a time: the checker only reads."""
    world, tree = wave3_world(ctx, "situations")
    _no_goal_files(tree)

    def one(n):
        got = attempt(lambda: w3_child(world, situation_tree(tree, tree.parent / f"row-{n}", W3_SITUATIONS[n]),
                                       [W3_CHECKERS[0]]))
        return need(Failed(f"row {n}: {got.why}", got.word) if isinstance(got, Failed) else got)
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        return dict(zip(W3_SITUATIONS, pool.map(one, W3_SITUATIONS)))


# What `w3_suite_world_rule` and `w3_suite_here_rule` hold a suite to, written BY HAND by the change that makes it print
# its cases: `written` the number of its cases, `not_run` the names that need this repository and are NOT RUN in a new
# project, `must_run` every other name. Never filled from a suite's output, which would then agree with itself. A suite
# with no entry is NOT MET.
W3_SUITE_LISTS: dict = {
    "scripts/check-anchors.py": {
        "written": 41,
        "not_run": ("G3 reads the shipped data file at docs/backlog-page.json, and it holds roots and depends",),
        "must_run": (
            "explain wave 3 cut N: a passed case prints `  ok     <name>`, a failed one the line it always did, and a suite "
            "with a case NOT RUN and none failed exits 4",
            "parse_header is STRICT: a bare line or one on lines 11-18 is no header, unless the window is widened",
            "anchor_claims: bare, short and lines 11-18 are claims, line 19+ is not; a wider window makes it well formed",
            "anchor_claims: every claim in ORDER, the well-formed one marked with its ADRs, no precedence",
            "backlog #1147: a header without the backticks, or without its `ADR:` part, is a claim that is not well formed, a "
            "right one is well formed, and prose after the word `Anchor:` is none",
            "parse_header reads the LAST well-formed claim and ignores loose ones",
            "clean tree passes",
            "R1 new doc without a header caught",
            "R1 OLD doc without a header is fine",
            "R1 anchor without a goal caught",
            "R1 undated file is not required",
            "R1 header below the fold does not count",
            "G1: a current slug passes in a spec, a plan and an ADR",
            "G1: a was: slug fails and names the current slug",
            "G1: an unknown slug fails",
            "G1: the same slug passes once the tree holds it",
            "G1: a proposed node cannot anchor a document",
            "G1: ADR headers at lines 8 to 13 are all read",
            "G1: an ADR with no ## heading is read whole",
            "G1: an ADR without a header is fine",
            "G1: an old spec with a bad header still fails",
            "a node with no document is fine",
            "R3 dangling ADR caught",
            "R3 'none' is legal",
            "G3: a ROOTS key must be a current slug",
            "G3: a ROOTS key that is a current slug passes",
            "G3: a DEPENDS root must be a row or a current slug",
            "behaviour 1: a stale roots key and a stale depends root planted in the data file are each refused by name "
            "through main",
            "behaviour 2: a data file without depends, or without roots, is rc 2 CANNOT RUN naming the key",
            "behaviour 3: no data file is rc 2 CANNOT RUN naming it as missing",
            "R6 floor breach caught (an ADR header never counts)",
            "the tree unreadable is CANNOT RUN",
            "read_data: each malformed file is DataUnreadable naming the file; a good one yields only its two keys",
            "r1 CX-M2: a depends key that is not an ASCII decimal row number is rc 2 CANNOT RUN naming it",
            'r1 CX-M2: a canonical depends key, "3", still reaches G3: a current root passes, a stale one is named',
            'r1 CX-M2: a depends ROOT is a row number only in ASCII decimal: a "²" or "٣" root is judged as a slug, so refused',
            "r1 CL-L3: G3 takes its roots from the data file it is handed: a planted root this repository's file lacks is judged",
            "r2 CL2-M1: a raise inside main is recorded as the case's result (run_main and reflects), never the suite's end",
            "explain wave 3 cut N: outside this repository the case on the shipped data file is NOT RUN, by its whole name, "
            "with a data file there or without; in this repository it runs, and fails when the file is gone",
            "behaviour 9: outside the suite nothing names gen-backlog-page or a literal parser — G3 needs no generator",
        ),
    },
    "scripts/check-features.py": {
        "written": 167,
        "not_run": (
            "a decorated row inside a copy of the REAL `## Items` table fails the gate, naming it",
            "explain wave 3 cut N: without its trunks' `slug:` lines the feature tree has no level-2 node (this "
            "repository)",
            "explain wave 3 cut N: no slug of the feature tree is another node's `f-` or `goal-` id (this repository)",
            "explain wave 3 cut N: every slug of the feature tree follows the slug grammar (this repository)",
            "explain wave 3 cut N: no name in the threads file is refused (this repository)",
            "explain wave 3 cut L: L8 a copy of this repository's tree with both files gone passes, and says so",
        ),
        "must_run": (
            "two nodes parsed",
            "trunk is carried down",
            "state read",
            "adrs read",
            "absent reason read",
            "absent node still says what it is for",
            "clean tree has no problems",
            "clean tree passes the rules",
            "a built node with no fragment fails",
            "an absent node WITH a fragment fails",
            "an absent node with no reason fails",
            "a status token in prose fails",
            "a built node carrying expected-because fails",
            "a duplicate slug fails",
            "a wrapped for: line is REFUSED, not silently dropped",
            "a `>` blockquote line inside a node is REFUSED, not exempted",
            "an HTML comment line inside a node is REFUSED — a status token cannot ride in on it",
            "a `#` line that is not a heading is REFUSED",
            "a duplicate field is REFUSED, not applied last-write-wins",
            "the FIRST value stands, so a blanking duplicate cannot hide the fragment it contradicts",
            "`now` is no longer a banned word",
            "clean cross-check is silent",
            "cross: areas are still claimed exactly once",
            "an area no backlog row uses fails",
            "an in-use area claimed by nobody fails",
            "an area claimed by TWO nodes fails",
            "backlog areas are read from the area cell",
            "a row with an ESCAPED PIPE is not dropped",
            "#394: a kind marker is not an area — only the Bundle cell is",
            "⛔ #394: an unknown kind FAILS the gate, through the parser",
            "⛔ #394: a parent naming a missing row or an unregistered anchor FAILS the gate",
            "⛔ F3: an epic naming a proposed node FAILS the gate",
            "#394: a row with NO kind is a WARNING, not a failure",
            "explain wave 2 Task 7 (moved): an epic naming a former slug FAILS the gate, its current slug passes",
            "#394: valid kinds and parents raise nothing and warn nothing",
            "a cell with two tags puts BOTH in use",
            "a malformed cell is REPORTED with its row, and its one guessed tag is still in use",
            "an EMPTY tag group `()` FAILS the gate, naming its row",
            "a `|` inside a tag group is MALFORMED here too, and named by its row",
            "a non-item row is not read as a tag cell",
            "an EXTRA column separator is a gate FAILURE naming the row",
            "a MISSING column separator is a gate FAILURE naming the row",
            "two spellings of one tag on ONE node are a duplicate claim, not two areas",
            "an in-use leaf is claimed by its family's area, and that area is not stale",
            "a decorated or non-integer row number is a gate FAILURE naming the line, for every shape",
            "a table whose header misspells Bundle FAILS the gate, naming the table",
            "a table headed `| No |` FAILS the gate, naming its first line",
            "a family area that is nobody's NEAREST claimant is stale",
            "an UNREADABLE backlog (areas None) asks no per-area question, so the one real cause is not buried",
            "a tag that merely SHARES a prefix is not in the family",
            "a duplicate SCALAR field is told to delete one, and NOT to use a comma list",
            "a duplicate LIST field IS told to put the values on one comma-separated line",
            "anchors: is no longer a field",
            "a refused line states the GRAMMAR an author needs, not only the rationale",
            "grammar: adrs and was are bare comma lists",
            "grammar: adrs entry must be four digits",
            "grammar: state may be omitted",
            "grammar: done parses when and words",
            "grammar: done needs a time and a quote",
            "grammar: proposed parses",
            "grammar: depth five and six carry a parent",
            "grammar: a skipped level is refused",
            "grammar: a trunk slug makes a level-2 node",
            "grammar: a slugless trunk yields no node",
            "grammar: a new trunk starts without the parents of the one before",
            "grammar: slug under a node is refused",
            "grammar: a duplicate was line is refused",
            "rules: a stateless node needs no fragment",
            "rules: adrs is a fragment",
            "rules: an anchored document is a fragment",
            "rules: built with no fragment is refused",
            "G6: two nodes may not share a slug",
            "G6: a was entry may not equal a current slug",
            "G6: a former slug listed twice is refused",
            "G6: a rename passes",
            "G6: a slug equal to another's f- id is refused",
            "G6: a slug equal to another's goal- id is refused",
            "G6: a slug equal to a former slug's goal- id is refused",
            "G6: a goal- slug with no partner passes",
            "resolve: current, former and unknown",
            "rules: absent may carry adrs",
            "rules: absent may carry an anchored document",
            "rules: absent with an area is refused",
            "summary: a stateless node is not counted absent",
            "rules: every current slug follows the slug grammar",
            "rules: a stateless node may not carry expected-because",
            "rules: an EMPTY expected-because is still the field",
            "rules: a BARE state: is not reported as a missing state:",
            "G9: done equals a request under its node",
            "G9: one changed character is refused",
            "G9: a different time is refused",
            "G9: a request under another node does not count",
            "G9: a request under a former slug counts",
            "G9: an unreadable threads file is CANNOT RUN",
            "G9: an undecodable threads file is CANNOT RUN",
            "G9: a threads file with no goal heading is CANNOT RUN",
            "main: a built node with only an anchored document passes",
            "main: without its document it is refused",
            "explain wave 2 Task 7 (moved): a tree with no node is CANNOT RUN, a tree with a grammar problem FAILS "
            "and prints it — never an empty vocabulary",
            "summary line names no anchor count",
            "G9: no done line needs no threads file",
            "G2: a heading must be a current slug",
            "G2: a former heading names its node",
            "G2: an also slug must be current",
            "G2: also may not name the primary",
            "G2: a request quoting a retired slug is not read",
            "G2: a PRIORITY slug must be current",
            "G2: PRIORITY sits once, in the preamble",
            "G2: preamble prose beginning `PRIORITY` is not a PRIORITY line",
            "G2: PRIORITY attempt row 1",
            "G2: PRIORITY attempt row 2",
            "G2: PRIORITY attempt row 3",
            "G2: PRIORITY attempt row 4",
            "G2: PRIORITY attempt row 5",
            "G2: PRIORITY attempt row 6",
            "G2: PRIORITY attempt row 7",
            "G2: PRIORITY attempt row 8",
            "G2: PRIORITY attempt row 9",
            "G2: PRIORITY attempt row 10",
            "G2: PRIORITY attempt row 11",
            "G2: PRIORITY attempt row 12",
            "G2: PRIORITY attempt row 13",
            "G2: PRIORITY attempt row 14",
            "G2: PRIORITY attempt row 15",
            "G2: a slug repeated in `also` or PRIORITY is refused",
            "G2: an answer key on a former slug is refused",
            "G2: thread keys are not names",
            "G2: a proposed node may head threads",
            "main: G2 reads the threads file",
            "G2: an unreadable answers file is CANNOT RUN",
            "adrs: a number with no file is refused",
            "adrs: two nodes, one bad number, names only that one",
            "explain wave 3 cut N: a passed case prints `  ok     <name>`, and a failed one the line it always did",
            "explain wave 3 cut L: L1 with neither goal-tree file a sound tree passes, and its one line says no goal "
            "tree is kept",
            "explain wave 3 cut L: L2 with both goal-tree files sound the line does not say it",
            "explain wave 3 cut L: L3 with one goal-tree file the run is refused, and the missing one is named",
            "explain wave 3 cut L: L4 with neither file a `done:` line is refused, since its request cannot be "
            "looked up",
            "explain wave 3 cut L: L5 a refusal is printed alone, without the fault found before it",
            "explain wave 3 cut L: L6 a dangling link at either path counts as a file, and is refused",
            "explain wave 3 cut L: L7 `--goal-tree` wants both files, and one line names each missing one",
            "explain wave 3 cut L: the copy of L8 loses each `done:` line, also one that ends the file with no "
            "newline",
            "explain wave 3 cut L: L9 with neither file a run that finds a fault prints it, then notes that no goal "
            "tree is kept",
            "explain wave 3 cut L: L10 with both files the same run prints the same fault and no note",
            "explain wave 3 cut L: L11 with `--goal-tree` both files are read, even when no goal tree is said to be "
            "kept",
            "explain wave 3 cut L: L12 an argument that is not known is refused by name, before any file is read",
            "explain wave 3 cut N: in a project that is not this repository each case on this repository's own files "
            "is NOT RUN, by its whole name, with those files there or without",
            "explain wave 3 cut N: in this repository those cases run, and a file that is gone fails by name each "
            "case that needs it, and no other",
            "explain wave 3 cut N: a case about `main` passes when no path of this script leads to a file, since it "
            "reads only what it built",
            "explain wave 3 cut N: a case about `main` finds the ADRs of the folder it built, and no others",
            "explain wave 3 cut N: the decorated row goes after the first row of the `## Items` table, whatever its "
            "number, spacing or place in the file, and with no such row the case names the file and the table",
            "explain wave 3 cut N: the suite's total is over the cases that ran, and it exits 1 when one failed, 4 "
            "when none failed and one is NOT RUN, 0 when all ran and passed",
            "backlog #1145: a thread line gives each of its refs as a pair, its text, its `also` and what it waits on",
            "backlog #1145: a thread's refs are matched whole, and its fields are read in one order",
            "backlog #1145: a thread whose text is only spaces is refused, alone and before its other fields",
            "backlog #1145: a `waits on` that is only spaces is refused, with an `also` before it or none",
            "backlog #1145: every other bad line of a threads file is named, and the good lines beside it are read",
            "backlog #1145: given the tree, a heading that is no node is refused, and without it no name is checked",
            "backlog #1145: `--goal-tree` refuses each thread line no page can read, all in one run, by its line "
            "number and the parser's reason",
            "backlog #1145: `--goal-tree` refuses one key twice in a goal, and passes it in two goals",
            "backlog #1145: `--goal-tree` names the line of a reference number that is too long, and reads one of 640 digits",
            "backlog #1145: a threads file with no goal yet still passes, empty or prose alone",
        ),
    },
    FEATURES_GEN: {
        "written": 138,
        "not_run": (
            "every REAL tagged row lands under a node, and only under tags the backlog filter gives it",
            "over the REAL tree, the page's backlog band lists exactly the rows match_rows places, for every node",
            "over the REAL tree, every index line's count is the card's own open-row count, by severity",
            "over the REAL tree, the nodes that claim no area are exactly these"),
        "must_run": (
            "a node's purpose is rendered",
            "an absent node is marked",
            "the absent reason is shown",
            "a linked gap appears",
            "a key in a linked row's text is not a second <a> inside the row's link",
            "the absence count is shown",
            "the build time is rendered",
            "no node is rendered twice",
            "two trunks sharing a display name keep every node",
            "slugless trunks keep file order",
            "the severity glyphs are derived from the backlog page's map, not a second copy",
            "a two-tag row appears under BOTH nodes that claim its tags",
            "both spellings of a slashed tag land under the one node that claims it, and only there",
            "hierarchy and several tags together: an unclaimed leaf falls to its family's node",
            "a row is listed ONCE under a node however many of its tags that node claims",
            "the page's backlog band lists exactly the rows match_rows places, for every node",
            "the gap summary counts OPEN rows by severity, in the backlog's severity order",
            "the index is rendered before the first card",
            "the index lists every node in file order, a `####` nested one list deeper than its `###`",
            "the index line orders severities as the order it is passed says",
            "a node's index line and card heading carry the same gap count, with gaps and without",
            "the index line carries the node's state, as the card says it",
            "every card is a <details>, and every one is FOLDED",
            "every index link targets a card's id",
            "index: today's two levels render unchanged",
            "index: five levels nest in file order",
            "index: an orphan level is kept",
            "index: a trunk node is linked and carded",
            "index: a stateless node shows no badge",
            "index: a node claiming and inheriting no area says so",
            "index: an inherited area still counts",
            "the stub DOM observes a failure: a script that opens nothing leaves card a folded",
            "the page's hash handler, RUN: a link loaded with #a opens card a and scrolls it into view",
            "the page's hash handler, RUN: a later hash change to #b opens card b",
            "the page's hash handler, RUN: re-clicking the CURRENT hash's link reopens a re-folded card",
            "the page's hash handler, RUN: a hash naming a non-<details> element opens nothing",
            "the page's hash handler, RUN: a hash naming no element, or a malformed escape, throws nothing",
            "every node name, however odd, gets a distinct id its index link opens when RUN",
            "a node named like a chrome control: every id on the page is unique, and its link opens its card",
            "no chrome id carries the card-id prefix, and key_link('node') targets the card's id",
            "every card's rendered band lists exactly the rows written out for it, by id and severity",
            "every card's heading and index line count exactly the open rows its rendered band lists",
            "the emitted page is in the supported HTML subset and every inline script parses",
            "the script check reports a script that does not parse, and a page with no script",
            "collect: runs with no registry file",
            "collect: ADRs come from the node's adrs",
            "collect: documents attach by the node's own slug",
            "explain wave 3 cut N: a case about this repository's own tree is NOT RUN, named whole, in a project with "
            "a tree of its own, and a failure in this repository when the tree is gone",
            "explain wave 3 cut N: the case of a node's ADRs reads the ADR folder it built, so it passes in a project "
            "whose docs hold none",
            "explain wave 3 cut N: a case's own project is read inside its block and nowhere else: the root, the docs "
            "and the backlog are put back after it, when the block raises too",
            "explain wave 3 cut N: the suite's exit code is 0 when every case ran and passed, 4 when some were NOT "
            "RUN, 1 when one failed, 2 when none ran, and its last line counts the cases that ran",
            "primary: one tag",
            "primary: the first tag's claimant",
            "primary: epic wins over tags",
            "G7: a shared row adds nothing to its second node",
            "G7: a parent counts distinct rows",
            "G7: a row shared into a subtree adds nothing to its parent",
            "G7: primary counts sum to the distinct open rows",
            "G7: a double count refuses the build",
            "tally: each cell sums its trunk's primary open gaps at that severity",
            "tally: a row outside the four severities gets its own column",
            "tally: the no-mark column says what it is",
            "tally: two sections of one name keep two rows and two ids",
            "map: every `##` heading is a trunk, a deeper one is not, trailing space dropped",
            "tally: an empty trunk keeps a row of 0s linking its section",
            "order: the gap label comes before the state badge",
            "tally refusal: a trunk row off by one at one severity is refused",
            "tally refusal: a row pointing nowhere, or a section with no row, is refused",
            "tally refusal: the total row is held to the cards and to the distinct open rows",
            "ids: goal-<slug> with the old ids kept",
            "ids: a former slug lands on its node",
            "links: each heading links the other two views",
            "ids: no two nodes share an id",
            "backlog #768: open_rows_by_node is the card's count — closed and shared-in rows out, glyphs kept",
            "a feature's open gaps are the rows that are not done",
            "backlog #768 r1 XH1: an empty backlog RAISES in open_rows_by_node — never a silent zero",
            "backlog #768 r1 XH1: a backlog with no Items table RAISES in open_rows_by_node — never a silent zero",
            "backlog #768 r1 XH1: a garbled backlog RAISES in open_rows_by_node — never a silent zero",
            "backlog #768 r1 XH1: a backlog with an unread open row beside a read one RAISES in open_rows_by_node — "
            "never a silent zero",
            "backlog #768 r1 CM1: a no-area node is None (not counted) in open_rows_by_node exactly where its card "
            "says NO_AREA — at two distinct trees, so neither a fixed answer nor a second rule passes",
            "⛔ backlog #886: an ask on the features page never reaches the composer — its fragment names "
            "gen-features-page.py as its generator — while the same fragment without the mark is recomposed as before",
            "explain wave 3 cut J: with EXPLAINER_SERVE_ROOT set, the page is written under it, with its tray and the "
            "tree's node, and nothing is made under the home folder",
            "explain wave 3 cut J: --print-out answers as the backlog generator does in each of the nine settings of "
            "EXPLAINER_SERVE_ROOT — the path with the file name exchanged, or the same refusal — and makes nothing",
            "explain wave 3 cut J: the nine-settings comparison refuses a path from another root",
            "explain wave 3 cut J: the nine-settings comparison refuses a run that made a folder",
            "explain wave 3 cut J: --print-out names the page under the root when it is set, and under the home "
            "folder when it is not; nothing is made",
            "explain wave 3 cut J: --out and --fragment-only write where they are told and nothing in the root, and "
            "--fragment-only never asks for the root, so a missing one does not stop it",
            "explain wave 3 cut J: with EXPLAINER_SERVE_ROOT unset the page goes where it always did, "
            "<HOME>/explainers/features.html, and is the page a run told that path writes",
            "explain wave 3 cut J: the project's own docs/explainers, missing, is made once the page has rendered; a "
            "build refused before that makes nothing",
            "explain wave 3 cut J: a relative EXPLAINER_SERVE_ROOT is the caller's folder for the composer too, so "
            "the page lands where the run says and not in the generator's own project",
            "explain wave 3 cut J: a page whose wiring check fails is not written, and the missing docs/explainers is "
            "not made",
            "explain wave 3 cut J: a box runs a script as its case left it, though the edit kept the file's size and "
            "time",
            "explain wave 3 cut J: importing the generator under a root that names a file raises nothing — the root "
            "is read when it runs, and no fixed DEFAULT_OUT is left",
            "explain wave 3 cut K: a missing docs/features.md, or a missing docs/backlog.md, is refused with the one "
            "command that copies its template; that command run, the page builds",
            "explain wave 3 cut K: with no docs folder the printed command makes it; each printed command works as "
            "printed from a subfolder of a project whose path holds a space, and the page builds",
            "explain wave 3 cut K: the first page in an empty root is built with its tray, lifted from the seed page, "
            "and its fragment is kept beside it",
            "explain wave 3 cut K: with no page there and no tray to lift, the page is written without one and says so",
            "explain wave 3 cut K: a page without a tray is replaced by a newer one without a tray, which says so",
            "explain wave 3 cut K: a page that has its tray is kept, byte for byte, when no tray can be lifted: "
            "FAILED and why, exit 1",
            "explain wave 3 cut K: a composer that writes a page without a tray and fails does not cost a page its "
            "tray, though the seed page and another page with a tray are there",
            "explain wave 3 cut K: a composer that passes and writes nothing does not cost a page its tray, though "
            "the seed page and another page with a tray are there",
            "explain wave 3 cut K: a composer that passes and writes a page without a tray does not cost a page its "
            "tray, though the seed page and another page with a tray are there",
            "explain wave 3 cut K: each of two projects' pages shows every node and open row of its own, nothing of "
            "the other's, and none of the node names listed here from the project the generator was written in",
            "backlog #1091: the page built from the untouched shipped template has one trunk, its example's: the "
            "template's own instructions are not drawn as a group of features",
            "explain wave 3 cut K: the page speaks of its refresh hook only where the settings name it and its script "
            "is there; everywhere else it gives its build time and the command. No page names a checker or the "
            "self-test",
            "explain wave 3 cut K: the shipped feature map passes check-features.py beside the shipped backlog",
            "explain wave 3 cut K: a build ends as the backlog generator's does in each of the nine settings of "
            "EXPLAINER_SERVE_ROOT — the same folder, exit code, refusal and folders made",
            "explain wave 3 cut K: the nine-settings build comparison accepts a true twin, and refuses a page in "
            "another folder",
            "explain wave 3 cut K: the nine-settings build comparison refuses one folder more",
            "explain wave 4 cut 4: the pages looked for in a folder are the ones the caller names",
            "explain wave 4 cut 6: in a page runner's clone a missing docs/features.md or docs/backlog.md is refused "
            "with what to merge, and no command",
            "explain wave 4 cut 6: a folder in the place of docs/features.md or docs/backlog.md is refused as no file, "
            "and no command is given",
            "backlog #1136: a file or a broken link in the place of the docs folder is what the refusal names, in a page "
            "runner's clone too, and no command is given",
            "backlog #1136: a docs folder that cannot be written, or cannot be read, is what the refusal names: no command, "
            "and no word that a file is missing where that is not known",
            "explain wave 3 cut K: a relative root, used from a subfolder that holds an older page, has that page "
            "rebuilt with its tray",
            "explain wave 3 cut K: with docs/explainers a symlink and --out elsewhere, both generators write the page "
            "without its tray and exit 0",
            "explain wave 3 cut K: a rename that fails, the fragment's or the page's, leaves the old page with its "
            "tray and no private folder: FAILED, exit 1; the private folder was in the page's own folder",
            "explain wave 3 cut K: every rename is made under a lock on the page's folder, the fragment's, the page's "
            "and that of a page without its tray; where no lock can be taken nothing is renamed: FAILED, exit 1",
            "explain wave 3 cut K: a page with its tray that another run puts there during the build is kept when "
            "this build has no tray: FAILED, exit 1",
            "explain wave 3 cut K: a page that is not UTF-8 was not seen to have no tray, so it is kept, byte for "
            "byte, when no tray can be lifted",
            "explain wave 3 cut K: an output folder that cannot be made, a file standing there, ends in one FAILED "
            "line and exit 1",
            "explain wave 3 cut K: a ~ that no shell expanded is the home folder in --out, as for the backlog "
            "generator, and in --fragment-only; the path a run names is the one it wrote",
            "explain wave 3 cut K: with no composer, one that raises on import, or one without seed_retry, a first "
            "page is written without its tray, exit 0; the last two name the exception",
            "explain wave 3 cut K: a page that has its tray is kept when the composer is absent, and when it raises "
            "on import: the generator reads the page itself",
            "explain wave 3 cut K: an output folder missing two levels deep is made, whether the root setting, the "
            "home folder or --out names it; the fragment takes the page's own name",
            "explain wave 3 cut K: with a new output folder, a composer that raises leaves only the page without its "
            "tray, and a rename that fails leaves nothing: the private folder goes either way",
            "explain wave 3 cut K: this file's copy of the tray markers is the composer's, and a page is read as "
            "having its tray only with all of them; an output that is there and cannot be read counts as having it",
            "explain wave 3 cut M: the first page in an empty root links to none of the backlog, goals and goal tree "
            "pages; each node heading shows the words goals and goal-tree, each open row its text, and no row is "
            "called missing",
            "explain wave 3 cut M: with one other page in the root, then two with the root unset, then three, exactly "
            "those are linked, and one line names the rest, a folder, a symlink that leaves the root and one to a "
            "file that is no page among them, or is not printed when there is no rest",
            "explain wave 3 cut M: no page holds a link to nowhere, `None` or empty",
            "explain wave 3 cut M: with the page root unset and the three pages in the owner's folder, the page's "
            "links are all of the links written out here",
            "explain wave 3 cut M: --out and --fragment-only link to all three pages, each right after a build in the "
            "same process that linked to none",
            "explain wave 3 cut M: in one process each build links by its own root, and after each, one that raised "
            "too, key_link gives every link to the other scripts that call it",
            "backlog #1089: the note on keyword matches gives the number of commits a card shows: all of 3 that match, "
            "and of 9 as many as the note says")},
}


def suite_seen(world, tree, suite, run=w3_child) -> dict:
    """One run of a suite in the world: its exit code, its output, and every file of the tree and of the world (its HOME
    and its temporary folder with it) before and after, less what Python caches and the audit log, which the world itself
    writes when its first Python starts."""
    log = f"world/{(world.hookdir / _mkt_isolate().AUDIT_LOG).relative_to(world.root)}"

    def files():
        return [at for name, d in (("tree", tree), ("world", world.root)) for rel in _files_under(d)
                if "__pycache__" not in Path(rel).parts and (at := f"{name}/{rel}") != log]
    before = files()
    rc, out = run(world, tree, [suite, "--self-test"])
    return {"rc": rc, "out": out, "before": before, "after": files()}


def _not_run_told(out: str, listed) -> list:
    """(case, reason) of each `NOT RUN: <case> — <why>` line. The case is the longest of `listed` that the line opens with,
    since a case's own name may hold ` — `; else the text up to the first."""
    told = []
    for ln in out.splitlines():
        if ln.lstrip().startswith("NOT RUN: "):
            rest = ln.lstrip()[len("NOT RUN: "):]
            name = max((n for n in listed if rest.startswith(f"{n} — ")), key=len, default=rest.split(" — ")[0])
            told.append((name, rest[len(name) + 3:].strip()))
    return told


def _twice(names) -> list:
    return sorted(n for n, k in collections.Counter(names).items() if k > 1)


def _suite_read(out: str, own: dict, counted: bool) -> tuple:
    """(the cases a suite ran, those it says are NOT RUN, what is wrong with its output whatever its lists hold). Its last
    line is a total that reads n/n and nothing else (a case's name may end like one), and n is the number of distinct
    cases that RAN: one NOT RUN is left out of it and counted on a line of its own, `<k> cases NOT RUN`. When `counted`,
    there is exactly one such line and k is the number of cases named NOT RUN; else there is none. Each of those has a
    reason. No case failed, no traceback, no name printed or listed twice. Lines are known by how they open, never by a
    word in them: a case's name may hold any."""
    ran, told = W3_OK_LINE.findall(out), _not_run_told(out, own["not_run"])
    lines, skipped = [ln.strip() for ln in out.splitlines()], [name for name, _ in told]
    alone = PASS_LINE_RE.fullmatch(_tail(out))
    said = [] if alone and _passed(out) == len(set(ran)) else [f"its last line is `{_tail(out)}`, for {len(set(ran))} cases that ran"]
    counts = [ln for ln in lines if NR_COUNT.match(ln)]
    if counts != ([f"{len(told)} cases NOT RUN"] if counted else []):
        said.append(f"{', '.join(f'`{c}`' for c in counts) or 'no `<k> cases NOT RUN` line'}, for {len(told)} named")
    for what, names in (("NOT RUN with no reason", {name for name, why in told if not why}),
                        ("printed more than once", _twice(ran + skipped)),
                        ("listed more than once", _twice([*own["not_run"], *own["must_run"]]))):
        said += [f"{what}: {_few(sorted(names))}"] if names else []
    said += [f"a failure line: {ln[:80]}" for ln in lines if ln.startswith(("[FAIL]", "✗"))][:1]
    return ran, skipped, said + _crash(out)


W3_LISTS_AT = " (the lists: W3_SUITE_LISTS in scripts/check-explain-waves.py)"


def _named(pairs) -> list:
    """`<what>: <names>` for each (what, names) that has a name."""
    return [f"{what}: {_few(sorted(names))}" for what, names in pairs if names]


def _off_lists(pairs, count: str) -> list:
    """Where a suite and its written lists disagree, on a name or on the number (`count`, empty when it is right): one text
    that ends in where the lists are, or none."""
    off = _named(pairs) + ([count] if count else [])
    return ["; ".join(off) + W3_LISTS_AT] if off else []


def w3_suite_world_rule(suite, obs, lists=None):
    """`w3-<suite>-suite-world` (C3 (a), (b), (c), (e)): in a new project the suite exits 4 when its NOT-RUN list holds a
    name and 0 when it holds none; the cases it says are NOT RUN are that list; those and the cases it ran are as many as
    are written; each must-run name ran; its output reads as `_suite_read` wants, with a count of those NOT RUN on exit 4
    and none on exit 0; no file more or less than before."""
    own = (W3_SUITE_LISTS if lists is None else lists).get(suite)
    if own is None:
        return False, f"no list is written for {suite}; in the world it ended {_w3_said(obs['rc'], obs['out'])}"
    want = 4 if own["not_run"] else 0
    ran, skipped, wrong = _suite_read(obs["out"], own, counted=bool(own["not_run"]))
    said = [] if obs["rc"] == want else [f"exit {obs['rc']}, not {want}"]
    count = ""
    if len(ran) + len(skipped) != own["written"]:
        count = f"{len(ran)} ran and {len(skipped)} NOT RUN, {own['written']} written"
    said += _off_lists((("NOT RUN and not on its list", set(skipped) - set(own["not_run"])),
                        ("on its NOT-RUN list and not printed", set(own["not_run"]) - set(skipped)),
                        ("must run and did not", set(own["must_run"]) - set(ran))), count)
    said += _named((("a file more", set(obs["after"]) - set(obs["before"])),
                    ("a file gone", set(obs["before"]) - set(obs["after"]))))
    said += wrong
    return not said, f"{Path(suite).name}: " + ("; ".join(said) or f"{len(ran)} ran, {len(skipped)} NOT RUN, as written")


def fetch_w3_suite_world(suite, ctx):
    return suite_seen(*wave3_world(ctx, "suite"), suite)


def w3_suite_here_rule(suite, obs, lists=None):
    """`w3-<suite>-suite-here` (C3 (d), (f), C4 (a)): here the suite exits 0 and its output reads as `_suite_read` wants, no
    case NOT RUN; each case it prints is on exactly one of its two lists, and each listed name is printed, as many as are
    written; at most one in ten is NOT RUN in a new project; it has no
    fewer cases (distinct names) and mutations than at the base commit; every case a mutation names is printed."""
    own = (W3_SUITE_LISTS if lists is None else lists).get(suite)
    if own is None:
        return False, f"no list is written for {suite}; here it ended {_w3_said(obs['rc'], obs['out'])}"
    (printed, skipped, wrong), away, must = _suite_read(obs["out"], own, counted=False), set(own["not_run"]), set(own["must_run"])
    said = [] if obs["rc"] == 0 else [_w3_said(obs["rc"], obs["out"])]
    count = ""
    if len(printed) != own["written"]:
        count = f"{len(printed)} cases printed, {own['written']} written"
    said += _off_lists((("printed and on neither list", set(printed) - away - must),
                        ("on a list and not printed", (away | must) - set(printed))), count)
    said += _named((("NOT RUN here", set(skipped)),
                    ("a mutation names a case not printed", set(expect_names(obs["entries"])) - set(printed))))
    if 10 * len(own["not_run"]) > own["written"]:
        said.append(f"{len(own['not_run'])} of {own['written']} NOT RUN, over one in ten")
    for what, now, was in zip(("cases", "mutations"), (len(set(printed)), len(obs["entries"])), WAVE3_CHECKERS_BASE_COUNTS[suite]):
        said += [f"{now} {what}, {was} at the base commit"] if now < was else []
    said += wrong
    return not said, f"{Path(suite).name}: " + ("; ".join(said) or f"{len(printed)} cases, {len(away)} of them NOT RUN in a "
                                                "new project, each on one list")


def fetch_w3_suite_here(suite, ctx, run=run_child):
    rc, out = w3_suite_run(ctx, suite, run)
    return {"rc": rc, "out": out, "entries": json.loads((ctx.src / _w3_manifest(suite)).read_text(encoding="utf-8"))}


W3_GOAL_STATES = ((), (W3_THREADS,), (W3_ANSWERS,), (W3_THREADS, W3_ANSWERS))      # the files gone in each


def w3_goal_tree_step_rule(obs):
    """`w3-goal-tree-step` (C4 (c)): a step of ci.yml runs `W3_3`, excused by no `if` or `continue-on-error`, and here that
    command exits 0 with both goal-tree files, and without one or both exits 2 with one `CANNOT RUN` line that names each
    file that is gone; no traceback."""
    red = pin_red(obs["workflow"], W3_3)
    said = [red] if red else []
    said += [f"its step holds `{key}`, so its failure need not count" for key in step_excused(obs["workflow"], W3_3)]
    for gone in W3_GOAL_STATES:
        name = f"without {' and '.join(gone)}" if gone else "with both files"
        rc, out = obs["runs"].get(gone, (None, ""))
        if rc is None:
            said.append(f"{name}: not run")
        elif rc != (2 if gone else 0):
            said.append(f"{name}: {_w3_said(rc, out)}")
        else:
            unnamed = [[rel for rel in gone if rel not in ln] for ln in out.splitlines() if ln.startswith("CANNOT RUN")]
            said += [f"{name}: its refusal does not name {rel}" for rel in min(unnamed, key=len, default=gone)]
            said += [f"{name}: {x}" for x in _crash(out)]
    return not said, "; ".join(said) or "a step runs it; it exits 0 with both files, and names each one that is gone"


def fetch_w3_goal_tree_step(ctx, run=run_child):
    """The step's command in a copy of `docs` and `scripts` of its own: the files are taken away and put back there, never
    in the copy the other targets share."""
    drop = [rel for rel in _css().tracked(ctx.src) if not rel.startswith(("docs/", "scripts/"))]
    tree = tracked_tree(ctx.src, Path(tempfile.mkdtemp(prefix="step", dir=ctx.scratch)).resolve() / "t", drop)
    ci = ctx.src / ".github/workflows/ci.yml"
    lost = [str(p) for p in (tree / W3_THREADS, tree / W3_ANSWERS, ci) if not p.is_file()]
    if lost:
        raise NotRun(f"{' and '.join(lost)} is not here: the goal-tree step cannot be judged")
    kept, runs = {rel: (tree / rel).read_bytes() for rel in (W3_THREADS, W3_ANSWERS)}, {}
    for gone in W3_GOAL_STATES:
        for rel, body in kept.items():
            (tree / rel).write_bytes(body)
        for rel in gone:
            (tree / rel).unlink()
        runs[gone] = run(tree, W3_3.split()[1:], timeout=240)
    return {"workflow": ci.read_text(encoding="utf-8"), "runs": runs}


WAVE3_TARGETS: list = [
    Target("w3-closure", fetch_w3_closure, w3_closure_rule),
    Target("w3-closure-generator", functools.partial(closure_target, "gen-features-page", "--expect", _expect(
        "gen-features-page,ask-answerer,backlog-vocab,brief-compose,check-anchors,check-docs,check-features,fixture-git,"
        "gen-backlog-page,page-chrome,page-markup")), closure_rule("gen-features-page: 11 components, 7.5 h next-project",
                                                 forbid="hook-regen-features-page")),
    Target("w3-template-shipped", fetch_w3_template, w3_template_rule),
    Target("w3-print-out", functools.partial(fetch_nine, printing=True), nine_rule(True)),
    Target("w3-root-settings", functools.partial(fetch_nine, printing=False), nine_rule(False)),
    Target("w3-page-under-project-root", w3_first, w3_first_page_rule),
    Target("w3-out-flags", fetch_w3_out, w3_out_rule),
    Target("w3-no-tree-refusal", fetch_w3_no_tree, w3_no_tree_rule),
    Target("w3-tray-on-first-page", fetch_w3_tray, w3_tray_rule),
    Target("w3-no-runner-refresh", fetch_w3_refresh, w3_refresh_rule),
    Target("w3-links-present-only", fetch_w3_links, w3_links_rule),
    Target("w3-own-words", fetch_w3_words, w3_words_rule),
    Target("w3-held-words", fetch_w3_held, w3_held_rule),
    Target("w3-suites-fresh", lambda ctx: {"suites": wave3_suites(ctx)}, w3_suites_rule),
    Target("w3-checkers-here", fetch_w3_checkers, w3_checkers_rule),
    Target("w3-home-page-unchanged", fetch_w3_home, w3_home_rule),
    Target("w3-mutations-grew", fetch_w3_mutations, w3_mutations_rule),
    Target("w3-keeps-tray-page", fetch_w3_keeps, w3_keeps_rule),
    Target("w3-no-goal-tree", fetch_w3_no_goal_tree, w3_no_goal_tree_rule),
    Target("w3-checker-situations", fetch_w3_situations, w3_situations_rule),
    Target("w3-goal-tree-step", fetch_w3_goal_tree_step, w3_goal_tree_step_rule),
    *(Target(f"w3-{name}-suite-{where}", functools.partial(fetch, suite), functools.partial(rule, suite))
      for where, fetch, rule in (("world", fetch_w3_suite_world, w3_suite_world_rule),
                                 ("here", fetch_w3_suite_here, w3_suite_here_rule))
      for name, suite in (("anchors", "scripts/check-anchors.py"), ("features", "scripts/check-features.py"),
                          ("page", FEATURES_GEN))),
]
# W3-2's `--require` list, the ONE place it is written: ci.yml's step is compared with it (`pin_red`). It
# holds every target of wave 3; one that reads MET outside the list exits 1 (the ratchet).
WAVE3_REQUIRED = ("w3-closure", "w3-closure-generator", "w3-print-out", "w3-suites-fresh", "w3-checkers-here",
                  "w3-home-page-unchanged", "w3-template-shipped", "w3-root-settings", "w3-page-under-project-root",
                  "w3-out-flags", "w3-no-tree-refusal", "w3-tray-on-first-page", "w3-no-runner-refresh",
                  "w3-own-words", "w3-keeps-tray-page", "w3-links-present-only", "w3-held-words",
                  "w3-mutations-grew", "w3-no-goal-tree", "w3-checker-situations", "w3-goal-tree-step",
                  "w3-anchors-suite-world", "w3-anchors-suite-here", "w3-features-suite-world",
                  "w3-features-suite-here", "w3-page-suite-world", "w3-page-suite-here")
W3_1 = ("python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json "
        "docs/marketplace/components.json --subset " + WAVE3)
W3_2 = "python3 scripts/check-explain-waves.py --wave 3 --run --require " + ",".join(WAVE3_REQUIRED)


def accept_wave3(world_dir, port=None, *, iso=None, load=_mkt_isolate, find_port=None, drive=None, gen=None,
                 judged=None, src=REPO) -> Accepted:
    """Wave 3's acceptance: the features page and its checkers met as a new project meets them, in one world and in this
    order. Each step is a target's own rule over what the step read: with a backlog and no feature tree, the refusal,
    its copy command and the first page; that page's words, beside a second project's; its tray; its Refresh; and its
    links, then those of the pages built as the other pages come and go. Then the feature-tree checker, with no goal
    tree, and the three suites, each run in that same world and tree. A suite is held to the names of the files it
    leaves, not to their contents: one that writes over a file that was there is not seen. No step builds the first page again, so what is
    judged is what a new reader gets (r1 CX-1, CL-1); its links are followed as soon as it is built, before a step can
    add a file they would find (r2 CX-1). The subset's own server serves it on `port`, once for each step that needs it.

    One `STEP n <target>: MET|NOT MET|CANNOT RUN — <what it read>` line a step. The run stops at the first step that is
    not MET: rc 1 when that is NOT MET, 2 when it is CANNOT RUN, which is any step that could not read its subject. The
    server is part of the subject: one that starts and then gives a request no answer is NOT MET, as in waves 1 and 2.
    Accepted, rc 0, only when every step is MET; then the held words are printed too, for a person to read (P6 (g)). The
    world's HOME is removed at the end; the folder the caller named stays. `judged` is wave 2's. `gen` (`w3_child`'s
    arguments and answer, for every command) and `drive` are a case's stand-ins, and `src` its own repository to take
    the subset from."""
    run, drive, lines = gen or w3_child, drive or tray_drive, [] if judged is None else judged
    ready = attempt(lambda: accept_world(
        3, world_dir, port, WAVE3_ALLOW, lambda dst, _w: wave_tree(3, src, dst, files={BACKLOG: _read(src / TEMPLATE)}),
        iso=iso, load=load, find_port=find_port))
    if isinstance(ready, Failed):
        return Accepted(2, [_printable(f"CANNOT RUN: {ready.why}")], [])
    port, wd, world, tree = ready
    seen = {}

    def serve():
        return world_served(world, tree, find_port=lambda: port)

    def no_tree():
        seen.update(no_tree_seen(world, tree, run))
        met, said = w3_no_tree_rule(seen)
        if met:
            seen["followed"] = attempt(lambda: first_followed(seen["after"], serve()))      # the links step reads it
        return met, said

    def links():
        (wd / "away").mkdir()
        return w3_links_rule(links_seen(seen["after"], need(seen["followed"]), world, tree, serve(), wd / "away", run))

    def words():
        other = wave_tree(3, src, wd / "second-tree", files={FEATURES: W3_SECOND_TREE, BACKLOG: W3_SECOND_BACKLOG})
        return w3_words_rule({"slugs": own_slugs(REPO), "worlds": [
            with_input(seen["after"], tree), with_input(first_page(world, other, run), other)]})

    def suite(script):
        return w3_suite_world_rule(script, suite_seen(world, tree, script, run))
    steps = (("w3-no-tree-refusal", no_tree), ("w3-own-words", words),
             ("w3-tray-on-first-page", lambda: w3_tray_rule(tray_seen(seen["after"], tree, serve(), drive))),
             ("w3-no-runner-refresh", lambda: w3_refresh_rule(refresh_seen(seen["after"], tree, serve()))),
             ("w3-links-present-only", links),
             ("w3-no-goal-tree", lambda: w3_no_goal_tree_rule([checker_seen(world, tree, run)], wanted=1)),
             ("w3-anchors-suite-world", lambda: suite("scripts/check-anchors.py")),
             ("w3-features-suite-world", lambda: suite("scripts/check-features.py")),
             ("w3-page-suite-world", lambda: suite(FEATURES_GEN)))
    try:
        for n, (name, judge) in enumerate(steps, 1):
            word, text = judged_as(judge)
            word = "CANNOT RUN" if word == "NOT RUN" else word
            lines.append((n, f"STEP {n} {name}: {word} — {text}"))
            if word != "MET":
                break
    finally:
        shutil.rmtree(world.home)      # one that cannot be removed is said, by `accept_main`'s seam: CANNOT RUN
    said = [ln for _, ln in lines]
    if word != "MET":
        rc = 1 if word == "NOT MET" else 2
        said.append(f"acceptance: rc {rc} — {word}: step {n}; the run stopped there")
    else:
        rc = 0
        said += [f"FOR A PERSON TO READ: the {len(WAVE3_HELD_WORDS)} pieces of its own text the page may show (P6 (g)). "
                 f"Each must be true on the page of a project that has nothing yet.", *(f"  {w}" for w in WAVE3_HELD_WORDS),
                 "acceptance: rc 0 — accepted: every step MET"]
    return Accepted(rc, [_printable(ln) for ln in said], [])


def _accept_wave3(world_dir, port, judged=None) -> Accepted:
    return accept_wave3(world_dir, port, judged=judged)


# ------------------------------------------------------------------------------------------------- wave 4: the goal tree
WAVE4_SUBSET = "explain-wave-4"
# The commit wave 4's new mutations are counted from: the last master merged here before Task 1 landed, which holds no cut
# of wave 4. Fixed from that landing on.
WAVE4_BASE = "024d25dbc0d068f3bd7596188d964c446ea1b109"
# The subset, WRITTEN OUT and never derived from the map: wave 3's components, and the ten the goal tree reaches beyond them.
WAVE4_COMPONENTS = (*WAVE3_COMPONENTS, "agent-watchdog", "backlog-status", "check-dashboard-entry", "check-goal-status",
                    "check-reference-namespace", "gen-status-ask-page", "gen-work-lines", "goal-tree", "session-state",
                    "suite-stop")
W4_1 = ("python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json "
        "docs/marketplace/components.json --subset " + WAVE4_SUBSET)
THREADS = "docs/goal-threads.md"
ASKS = "docs/asks"
# The world's threads file is the shipped template, copied: one goal of the template tree, one request, one thread.
THREADS_TEMPLATE = "scripts/goal-threads-template.md"
# The world's `gh`: each command the goal tree and the state report ask, answered in its own shape for a project with no
# pull request, no issue and no artifact. Any other call is written to a log, and fails.
W4_GH = """#!/bin/sh
case "$1 $2" in
"repo view") echo '{"nameWithOwner": "world/project"}' ;;
"pr list"|"issue list") echo '[]' ;;
"api repos/{owner}/{repo}/actions/artifacts"*) echo '{"t": 0, "a": []}' ;;
*) echo "$*" >> LOG; exit 1 ;;
esac
"""


@dataclass(frozen=True)
class Project:
    """Wave 4's new project: its `world`, its `tree`, and the log of the `gh` calls the world has no answer for. `root` is
    the `root` its children get (`w3_child`), and `page` its goal tree page where that is not in the tree's own page root.
    `wave` is the wave it ships, which an error names."""
    world: typing.Any
    tree: Path
    gh_log: Path
    root: str | None = "own"
    page: Path | None = None
    wave: int = 4


def wave4_world(ctx, name, *, branch="master", files=None, wave=4) -> Project:
    """A new project that ships wave `wave`: the subset's files, the three template documents and an empty folder
    of asks, with `files` over them (`{path: text}`), in one commit on `branch`; its bare origin, fetched, so that
    `origin/<branch>` is there; and a `gh` of its own. All of it is in a new folder of the scratch."""
    threads = (ctx.src / THREADS_TEMPLATE).read_text(encoding="utf-8")
    given = {**two_documents(ctx.src), THREADS: threads, f"{ASKS}/.gitkeep": "", **(files or {})}
    world, tree = new_project(ctx, name, wave, given, WAVE3_ALLOW)
    log, origin = tree.parent / "gh.log", str(tree.parent / "origin.git")
    for argv in (["branch", "-M", branch], ["clone", "-q", "--bare", str(tree), origin], ["remote", "add", "origin", origin],
                 ["fetch", "-q", "origin"]):
        r = subprocess.run(["git", *argv], cwd=tree, env=_fixture_git().env(), capture_output=True, text=True)
        if r.returncode:
            raise NotRun(f"`git {argv[0]}` failed in the wave-{wave} world: {r.stderr.strip()[:200]}")
    return Project(world, tree, stand_in_gh(world, log), wave=wave)


def stand_in_gh(world, log) -> Path:
    """Put `W4_GH` first on the world's `PATH`, writing the calls it has no answer for to `log`, which is returned."""
    gh = world.bindir / "gh"
    gh.write_text(W4_GH.replace("LOG", shlex.quote(str(log))))
    gh.chmod(0o755)
    return log


def w4_child(project, argv, **how) -> tuple:
    """(exit code, output, start time) of the project's `python3 <argv>`; `how` is `w3_child`'s."""
    started = time.time()
    return (*w3_child(project.world, project.tree, argv, wave=project.wave, **{"root": project.root, **how}), started)


def no_acceptance_run(wave, world_dir, port, judged):
    raise NotRun(f"wave {wave} has no acceptance run: every target runs in CI under pin W{wave}-2, and the record is "
                 f"docs/marketplace/wave-{wave}-acceptance.md")


# --- wave 4: one run of a program in the new project, and what is wrong with it
GOAL_TREE, SESSION_STATE = "scripts/goal-tree.py", "scripts/session-state.py"
GOAL_TREE_SLUG = "goal-tree"
GOAL_TREE_PAGE, FEATURES_PAGE = (f"{PAGE_ROOT}/{slug}.html" for slug in (GOAL_TREE_SLUG, FEATURES_SLUG))


def _files_now(d: Path) -> dict:
    """`{path under d: (its contents' digest, its time)}`, less git's own files and Python's caches."""
    now = {}
    for at, dirs, names in os.walk(d):
        dirs[:] = [x for x in dirs if x not in (".git", "__pycache__")]
        for p in (Path(at, n) for n in names):
            if p.is_file():
                now[str(p.relative_to(d))] = _file_now(p)
    return now


def _file_now(p: Path):
    """(the digest of the file's contents, its time in nanoseconds), or None where no file is."""
    return (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns) if p.is_file() else None


def written_by_run(folder, run, named) -> dict:
    """What tells whether `run()` wrote the page it names: `ran`, what it gives; `page`, the path that `named(ran)` reads in
    it, from `folder`, or None when it names none; and the three that `_page_age_faults` judges: `before`, the page as it
    was before the run, None for one that `_files_now(folder)` did not reach; `at`, the moment the run started; and `after`,
    the page as it is now. The files are noted first, because the page is known only after the run.
    BOUNDS: on a file system that keeps whole seconds, a page that the run wrote can have a time before `at`: that is a false
    NOT MET, never a false pass. And an old page that `_files_now(folder)` does not reach, and that is dated ahead, is taken
    for a new one. So give it a folder whose walk reaches every place the page can be in."""
    there = {os.path.realpath(folder / f): was for f, was in _files_now(folder).items()}
    at = time.time_ns()
    time.sleep(0.02)    # the clock of a file's time may be some milliseconds behind: a page written at once is still later
    ran = run()
    path = named(ran)
    page = None if path is None else str(folder / path)     # an absolute path stays itself: `folder / "/x"` is "/x"
    return {"ran": ran, "page": page, "at": at, "before": None if page is None else there.get(os.path.realpath(page)),
            "after": None if page is None else _file_now(Path(page))}


def wrote_page(ran) -> "str | None":
    """The page that the output of a run, `(exit code, output)`, names."""
    return wrote_path(ran[1])


def _unanswered(project) -> list:
    """The calls to `gh` made in the project so far that the world has no answer for, oldest first."""
    return _read(project.gh_log).splitlines()


def w4_run(project, argv, **how) -> dict:
    """One run of the project's `python3 <argv>`: its exit code and output; the files it wrote in the tree and in the
    world's home, each new or with other contents or another time than before; and the calls to `gh` it made that the world
    has no answer for. `how` is `w4_child`'s."""
    places = (project.tree, project.world.home)
    before, asked = [_files_now(d) for d in places], len(_unanswered(project))
    rc, out, _ = w4_child(project, argv, **how)
    wrote, home = (sorted(f for f, was in _files_now(d).items() if old.get(f) != was) for d, old in zip(places, before))
    return {"rc": rc, "out": out, "wrote": wrote, "home": home, "calls": _unanswered(project)[asked:]}


def _call_faults(name, calls) -> list:
    return [f"{name}: asked `gh {c}`, which the world has no answer for" for c in calls]


def _server_faults(obs) -> list:
    """What the project's server asked `gh` for in vain while it answered; that it was not read is a fault too."""
    calls = obs.get("calls")
    return ["the server: its calls to `gh` were not read"] if calls is None else _call_faults("the server", calls)


def _run_faults(name, ran, want=0, page=None) -> list:
    """What is wrong with one run whatever it is for: no exit code, no output read (an empty one is an output), another exit
    code than `want`, a call to `gh` that had no answer, or, when it was to build `page`, that page not written."""
    ran = ran or {}
    if ran.get("rc") is None:
        return [f"{name}: no exit code"]
    if ran.get("out") is None:
        return [f"{name}: no output"]
    return ([] if ran["rc"] == want else [f"{name}: {_w3_said(ran['rc'], ran['out'])}"]) + _call_faults(
        name, ran.get("calls", [])) + (
        [f"{name}: the page was not written"] if page and page not in ran.get("wrote", []) else [])


def _wrote_faults(ran, tree=True) -> list:
    """The files a run wrote where it was to write none: in the home folder and, when `tree`, in the project too."""
    ran = ran or {}
    return ([f"wrote {_few(ran['wrote'])}"] if tree and ran.get("wrote") else []) + (
        [f"wrote under the home folder: {_few(ran['home'])}"] if ran.get("home") else [])


def _w4_verdict(said, good) -> tuple:
    return not said, "; ".join(said) or good


def _goal_ids(html_text) -> list:
    return [i for i in ShownPage(html_text or "").ids if i.startswith("goal-")]


# --- P1
W4_THREE = (".claude/commands/goal-tree.md", THREADS_TEMPLATE, "scripts/goal-tree-conventions.md")


def w4_closure_rule(obs):
    """`w4-closure` (P1 (b)): the closure over the subset exits 0 and its last line is `0 gaps`."""
    return subset_closed_rule({"rc": None, "lines": [], **obs})


def _ships(entries, f) -> bool:
    """Whether a list of files holds `f`. An entry that ends in `/` ships what is below it."""
    return any(f == e or e.endswith("/") and f.startswith(e) for e in entries)


def w4_owners(components, subset) -> dict:
    """`{file: the components of the subset that ship it}` for the three files a project's reader needs beside the scripts."""
    return {f: [c["id"] for c in components if c["id"] in subset and _ships(c["files"], f)] for f in W4_THREE}


def w4_subset_rule(obs):
    """`w4-subset-holds` (P1 (a)): the map's subset is exactly `WAVE4_COMPONENTS`, each once, and one of them ships each of
    the three files."""
    owners = obs.get("owners", {})
    said = subset_differs(obs.get("ids", []), WAVE4_COMPONENTS)
    said += [f"in no component of the subset: {f}" for f in W4_THREE if not owners.get(f)]
    return _w4_verdict(said, f"{len(WAVE4_COMPONENTS)} components, the plan's list, and an owner for each of the three files")


def fetch_w4_subset(ctx):
    listed = _css().load_map(ctx.src / MAP, ctx.src).subsets[WAVE4_SUBSET]["components"]
    return {"ids": list(listed), "owners": w4_owners(json.loads((ctx.src / MAP).read_text())["components"], listed)}


# --- P2, P3, P5, P6: the pages of one new project, in the order a reader builds them
def w4_pages(ctx) -> dict:
    """One new project's five runs, made once a run of this instrument: the path asked for, the first goal tree page, the
    features page, the backlog page, and the goal tree page again, now that the other two are there."""
    def build():
        p = wave4_world(ctx, "w4-pages")
        obs = {"project": p, "page": str(p.tree / GOAL_TREE_PAGE), "nodes": tree_nodes(_read(p.tree / FEATURES)),
               "files": _w4_scripts(p)}
        for name, argv, page in (("printed", [GOAL_TREE, "--print-out"], GOAL_TREE_PAGE), ("first", [GOAL_TREE], GOAL_TREE_PAGE),
                                 ("features", [FEATURES_GEN], FEATURES_PAGE), ("backlog", [GENERATOR], f"{PAGE_ROOT}/{PAGE_SLUG}.html"),
                                 ("again", [GOAL_TREE], GOAL_TREE_PAGE)):
            obs[name] = w4_run(p, argv)
            obs[name + "_html"] = _read(p.tree / page)
        return obs
    if "w4-pages" not in ctx.cache:
        ctx.cache["w4-pages"] = attempt(build)
    return need(ctx.cache["w4-pages"])


def w4_answers(ctx, serve=world_served) -> dict:
    """What the project's own server says of its goal tree page, asked once a run of this instrument: the page, the page's
    own request for what changed, with and without the page's header, each path the page links to, and the calls to `gh`
    the server made meanwhile that the world has no answer for."""
    def ask():
        pages = w4_pages(ctx)
        p, since = pages["project"], f"/{GOAL_TREE_SLUG}/since?t=yesterday"
        asked = len(_unanswered(p))
        with serve(p.world, p.tree) as st:
            if st.rc != 0:
                raise NotRun(f"the server did not start in the wave-4 world: {_w3_said(st.rc, st.out)}")
            got = {"page": request(st.port, "GET", f"/{GOAL_TREE_SLUG}"),
                   "with": request(st.port, "GET", since, headers={"X-Goal-Tree-Since": "1"}),
                   "without": request(st.port, "GET", since),
                   "answers": follow_links(st.port, pages["again_html"], every=True)}
        return {**got, "calls": _unanswered(p)[asked:]}     # the server is down: it asks no more
    if "w4-answers" not in ctx.cache:
        ctx.cache["w4-answers"] = attempt(ask)
    return need(ctx.cache["w4-answers"])


def w4_plain_rule(obs):
    """`w4-plain-builds` (P2 (a)-(c)): the plain command exits 0, writes the page it names, which is the one under the page
    root, with a node of the project on it (`w4-page-nodes-threads` asks for every one), writes nothing in the home folder,
    and names no script the project lacks."""
    ran, page = obs.get("run") or {}, obs.get("page")
    out = ran.get("out") or ""
    named = re.search(r"^goal tree page -> (.+?)(?:  \(Ask tray lifted.*\))?$", out, re.M)     # the path, not the note on the tray
    absent = w4_absent(out, obs.get("files", []))
    said = _run_faults("the plain command", ran, page=GOAL_TREE_PAGE)
    said += [] if named and named[1] == page else [f"it names {named[1]}, not {page}" if named else "it names no page"]
    said += [] if set(_goal_ids(obs.get("html"))) & {f"goal-{n}" for n in obs.get("nodes", [])} else ["no node id on the page"]
    said += _wrote_faults(ran, tree=False) + ([f"names an absent script: {_few(absent)}"] if absent else [])
    return _w4_verdict(said, f"rc 0, {GOAL_TREE_PAGE} written, nothing under the home folder")


def w4_print_out_rule(obs):
    """`w4-print-out` (P2 (e)): `--print-out` exits 0, prints the page's path alone, and writes nothing."""
    ran, page = obs.get("run") or {}, obs.get("page")
    out = (ran.get("out") or "").strip()
    said = _run_faults("--print-out", ran)
    said += [] if page and out == page else [f"printed `{out[:200]}`, not `{page}` alone"]
    return _w4_verdict(said + _wrote_faults(ran), "rc 0, the page's path alone, no file written")


W4_RUNNER = "`python3 scripts/regen-pages.py --page goal-tree`"


def w4_here_rule(obs):
    """`w4-here-refuses` (P2 (d)): where the page has a registered runner, the plain command exits 2, gives the runner's
    command between backticks, to run in this tree, and writes nothing."""
    ran = obs.get("run") or {}
    out = ran.get("out") or ""
    said = _run_faults("the plain command here", ran, want=2)
    said += [] if W4_RUNNER in out else [f"it does not give the runner's command, {W4_RUNNER}"]
    said += [] if "in this tree" in out else ["it does not name this tree"]
    return _w4_verdict(said + _wrote_faults(ran), f"rc 2: run {W4_RUNNER} in this tree; nothing written")


def w4_here(ctx) -> Project:
    """A copy of this repository's files run in a new project's world: its home, its `gh`, and a page root in the copy. So
    neither run made here can write in this repository, or in the main checkout a worktree of it would log to."""
    return dataclasses.replace(wave4_world(ctx, "w4-here"), tree=here_tree(ctx))


def goals_holding(html_text: str, words: str) -> list:
    """The id of the goal block around each place `words` stands in the page, None where there is none, in order."""
    opened, held = [], []
    for m in re.finditer(rf'<section\b([^>]*)>|</section>|{re.escape(words)}', html_text):
        if m[0] == words:
            held.append(next((i for i in reversed(opened) if i), None))
        elif m[0] == "</section>":
            opened = opened[:-1]
        else:
            at = re.search(r'\bid="(goal-[^"]+)"', m[1])
            opened.append(at and at[1])
    return held


W4_THREAD_WORDS = "the welcome screen says what the project is for"


def w4_nodes_rule(obs):
    """`w4-page-nodes-threads` (P3 (a), (b)): built after the two other pages, the page has an id for every node, and the
    thread stands under its own goal alone. The page's history shows earlier trees, whose goal blocks have no id: a thread
    found only there, or in no block, is under no goal."""
    said = [f for name, page in (("the backlog page", None), ("the features page", None), ("the goal tree page", GOAL_TREE_PAGE))
            for f in _run_faults(name, obs.get(name), page=page)]
    ids, nodes = _goal_ids(obs.get("html")), obs.get("nodes", [])
    gone = [f"goal-{n}" for n in nodes if f"goal-{n}" not in ids]
    held = goals_holding(obs.get("html") or "", W4_THREAD_WORDS)
    under = list(dict.fromkeys(i for i in held if i))
    said += [f"no node id: {_few(gone)}"] if gone else [] if nodes else ["the project's tree has no node"]
    if under != ["goal-welcome-screen"]:
        said.append(f"the thread is under {', '.join(under) or 'no goal'}, not goal-welcome-screen alone" if held
                    else "the thread is not on the page")
    return _w4_verdict(said, f"{len(nodes)} nodes, and the thread under goal-welcome-screen")


W4_ASK = "Which colour does the welcome screen open with?"
W4_ASK_FILE = (f"{ASKS}/2026-12-29-welcome-colour.md",
               f"# {W4_ASK}\n\nTwo were drawn.\n\n**Decide:** which colour?\n- blue [recommended]\n- green\n")
W4_WAITING = {"row and ask": (True, True), "neither": (False, False), "row alone": (True, False), "ask alone": (False, True)}


def _needs_part(html_text) -> str:
    """The part of a goal tree page that says what waits on the owner; empty when the page has none."""
    return html.unescape("".join(re.findall(r'<section class="needs\b.*?</section>', html_text or "", re.S)))


def w4_waiting_rule(obs):
    """`w4-page-waiting` (P3 (c)): of four builds, each lists as waiting on the owner the backlog row and the ask its project
    holds, and no other; the one that holds neither says that nothing waits."""
    said = []
    for name, held in W4_WAITING.items():
        got = obs.get("builds", {}).get(name) or {}
        faults = _run_faults(name, got.get("run"), page=GOAL_TREE_PAGE)
        needs = _needs_part(got.get("html"))
        for what, there in zip(("row", "ask"), held):
            if (obs.get(what, "") in needs) != there:
                faults.append(f"{name}: the {what} is {'not ' if there else ''}listed")
        if not any(held) and "nothing waits" not in needs:
            faults.append(f"{name}: it does not say that nothing waits")
        said += faults
    return _w4_verdict(said, "four builds: the row and the ask are each listed where they are, and nowhere else")


def fetch_w4_waiting(ctx):
    template = two_documents(ctx.src)[BACKLOG]
    waiting = [ln for ln in template.splitlines() if re.search(r"\| needs-you\b[^|]*\|\s*$", ln)]
    if len(waiting) != 1:
        raise NotRun(f"{TEMPLATE} has {len(waiting)} rows with status needs-you: this target reads one")
    without = template.replace(waiting[0], re.sub(r"\| needs-you\b[^|]*\|\s*$", "| open |", waiting[0]))
    builds = {}
    for name, (row, ask) in W4_WAITING.items():
        p = wave4_world(ctx, "w4-waiting", files={BACKLOG: template if row else without, **dict([W4_ASK_FILE] if ask else [])})
        run = w4_run(p, [GOAL_TREE])
        builds[name] = {"run": run, "html": _read(p.tree / GOAL_TREE_PAGE)}
    return {"row": open_rows(template)[int(waiting[0].split("|")[1])], "ask": W4_ASK, "builds": builds}


W4_WORDS = ("regen-pages", "work-lines-archive", "backlog #389", "7391")


def w4_words_rule(obs):
    """`w4-page-words` (P3 (d)): the page, its links included, says none of the four words that are this repository's own."""
    page = html.unescape(obs.get("html") or "")
    said = _run_faults("the goal tree page", obs.get("the goal tree page"), page=GOAL_TREE_PAGE)
    said += [] if _goal_ids(page) else ["no node id on the page"]
    return _w4_verdict(said + [f"the page says {w}" for w in W4_WORDS if w in page], "none of the four words is on the page")


def w4_links_rule(obs):
    """`w4-page-links` (P3 (e)): the page links to the features page and to the backlog page, and each of its links answers
    200 on the project's server, which asks `gh` nothing in vain, and names an id of the page it leads to. A link with a
    scheme leaves the server: it is listed, and not asked."""
    page = ShownPage(obs.get("html") or "")
    away = [h for h in page.links if re.match(r"[A-Za-z][A-Za-z0-9+.-]*:", h or "")]
    own = types.SimpleNamespace(ids=page.ids, links=[h for h in page.links if h not in away])
    paths = {(h or "").partition("#")[0] for h in own.links}
    said = _run_faults("the goal tree page", obs.get("the goal tree page"), page=GOAL_TREE_PAGE)
    said += [f"no link to /{v}" for v in (FEATURES_SLUG, PAGE_SLUG) if f"/{v}" not in paths]
    dead = dead_links(own, obs.get("answers", {}))
    said += ([f"dead links: {_few(dead, 8)}"] if dead else []) + _server_faults(obs)
    ok, text = _w4_verdict(said, f"{len(own.links)} links, none dead")
    return ok, text + (f"; not asked: {_few(sorted(set(away)))}" if away else "")


def _json_ok(text: str):
    """The `ok` of a JSON answer: True, or False when it is absent or anything else; None when `text` is no JSON."""
    try:
        said = json.loads(text)
    except ValueError:
        return None
    return isinstance(said, dict) and said.get("ok") is True


def w4_served_rule(obs):
    """`w4-served` (P5 (a), (c)): the project's server gives the page, answers the page's own request for what changed with
    a 200, does not answer the same request without the page's header, and asks `gh` nothing in vain.
    ⚠ BOUND: the header sent is the one the server asks for, written in the check. That the page's script sends the same
    one is a case of goal-tree.py's suite, not of this target."""
    (status, page), (told_code, told), (code, bare) = (obs.get(k) or (None, "") for k in ("page", "with", "without"))
    said = [] if status == 200 else [f"GET /{GOAL_TREE_SLUG} answered {status}"]
    said += [] if "goal-welcome-screen" in _goal_ids(page) else ["no goal-welcome-screen on the served page"]
    said += [] if told_code == 200 else [f"the page's request with its header: answered {told_code}"]
    ok = _json_ok(told)
    said += [] if ok else [f"the page's request with its header: {'not JSON' if ok is None else 'not ok'}: {told[:120]}"]
    if code is None:
        said.append(f"the page's request without its header: no answer: {bare[:120]}")
    elif _json_ok(bare):
        said.append("the page's request without its header: answered as if it had one")
    said += _server_faults(obs)
    return _w4_verdict(said, f"the page and its request are answered; the request without its header gets {code}")


def w4_qbox_rule(obs):
    """`w4-qbox-first-page` (P5 (b)): the project's first page has a question box."""
    said = _run_faults("the plain command", obs.get("run"), page=GOAL_TREE_PAGE)
    said += [] if "qbox" in ShownPage(obs.get("html") or "").ids else ["no question box on the project's first page"]
    return _w4_verdict(said, "the project's first page has a question box")


def w4_features_rule(obs):
    """`w4-features-links` (P6): the goal tree page built first, the features page links to it four times, once for each
    node of the project's own feature tree, and each link names an id of that page."""
    said = [f for name, page in (("the goal tree page", GOAL_TREE_PAGE), ("the features page", FEATURES_PAGE))
            for f in _run_faults(name, obs.get(name), page=page)]
    links = [h for h in ShownPage(obs.get("features_html") or "").links if (h or "").partition("#")[0] == f"/{GOAL_TREE_SLUG}"]
    named, nodes = {h.partition("#")[2] or "(no id)" for h in links}, {f"goal-{n}" for n in obs.get("nodes", [])}
    gone = sorted(named - set(_goal_ids(obs.get("tree_html"))))
    said += [] if len(links) == 4 else [f"{len(links)} links to the goal tree, not four"]
    said += ["a link twice"] if len(set(links)) != len(links) else []
    said += [f"the goal tree page has no {_few(gone)}"] if gone else []
    said += [f"no node of the project: {_few(sorted(named - nodes), 4)}"] if named - nodes else []
    said += [f"no link to {_few(sorted(nodes - named), 4)}"] if nodes - named else []
    return _w4_verdict(said, "four links to the goal tree, one to each node of the project")


# --- P10
W4_SWEEPS = ("SWEEP-RED ISSUES", "FULL SWEEP")


def w4_sweeps_rule(obs):
    """`w4-no-sweep-lines` (P10 (a), (b)): the state report prints its lines about a nightly sweep here, and neither of them
    in a project that has no such sweep."""
    said = []
    for name, wanted in (("in the world", False), ("here", True)):
        ran = obs.get(name) or {}
        lines = (ran.get("out") or "").strip().split("\n")
        said += _run_faults(name, ran)
        if not lines[0].startswith("=== IN FLIGHT") or lines[-1] != "=== END IN FLIGHT ===":
            said.append(f"{name}: not the whole report")
        for s in W4_SWEEPS:
            if any(ln.startswith(s) for ln in lines) != wanted:
                said.append(f"{name}: {'does not print' if wanted else 'prints'} {s}")
    return _w4_verdict(said, "both sweep lines here, neither in the world")


# --- P4: a project that lacks one input of the table
LEDGER, ANSWERS = ".claude/inflight.jsonl", "docs/goal-tree-answers.json"
W4_SECOND_WORDS = "the setup note says how to begin"
W4_SECOND = f"- fix · backlog #2 · {W4_SECOND_WORDS}\n"
W4_COULD_NOT = "could NOT run"
W4_NO_LOGIN = """#!/bin/sh
echo 'To get started with GitHub CLI, please run:  gh auth login' >&2
exit 4
"""
W4_ANSWERS = json.dumps({"answers": [{"key": "colour", "asked": "2026-12-29", "q": "Which colour?", "a": "Blue."}]})


def _w4_git(tree, *argv) -> str:
    """What `git <argv>` prints in `tree`, a folder of wave 4, less the space around it; NotRun when it fails."""
    r = subprocess.run(["git", *argv], cwd=tree, env=_fixture_git().env(), capture_output=True, text=True)
    if r.returncode:
        raise NotRun(f"`git {argv[0]}` failed in {Path(tree).name}: {r.stderr.strip()[:200]}")
    return r.stdout.strip()


def w4_copy(project, name) -> Project:
    """The project as it stands, copied with its origin and its programs, so that a change of any of them stays in the copy.
    The home folder and the log of `gh` calls are the first one's."""
    old, new = project.tree.parent, Path(tempfile.mkdtemp(prefix=name, dir=project.tree.parent.parent)).resolve()
    for d, to in ((project.tree, "tree"), (old / "origin.git", "origin.git"), (project.world.bindir, "bin")):
        shutil.copytree(d, new / to, symlinks=True)
    _w4_git(new / "tree", "remote", "set-url", "origin", str(new / "origin.git"))
    world = dataclasses.replace(project.world, bindir=new / "bin", env={**project.world.env, "PATH": str(new / "bin")})
    return Project(world, new / "tree", project.gh_log, wave=project.wave)


def _w4_there(p: Path):
    """What is at `p`: a file's text, the names in a folder, or None."""
    return sorted(x.name for x in p.iterdir()) if p.is_dir() else _read(p) if p.is_file() else None


def _w4_changed(read, change):
    """A row's `make`: it changes one input of a project, and returns that input as read from the disk before and after."""
    def changed(p):
        before = read(p)
        change(p)
        return before, read(p)
    return changed


def _w4_gone(rel):
    return _w4_changed(lambda p: _w4_there(p.tree / rel),
                       lambda p: shutil.rmtree(p.tree / rel) if (p.tree / rel).is_dir() else (p.tree / rel).unlink())


def _w4_added(rel, text):
    return _w4_changed(lambda p: _w4_there(p.tree / rel), lambda p: (p.tree / rel).write_text(_read(p.tree / rel) + text))


def _w4_only_main(p):
    """The project's one branch, `master`, is named `main`, and its origin's too. So is the local record of origin's
    default branch: git 2.49 moves it on this fetch, and git 2.56 leaves it on the name that is gone."""
    for d in (p.tree.parent / "origin.git", p.tree):
        _w4_git(d, "branch", "-M", "main")
    _w4_git(p.tree, "fetch", "-q", "--prune", "origin")
    _w4_git(p.tree, "remote", "set-head", "origin", "main")


@dataclass(frozen=True)
class Row:
    """One row of the table of missing inputs: how to `make` the project lack the input, which returns the input as it was
    and as it is; the plain command's exit code and the words it says; the state of the page after the run, where an
    earlier build and a second thread came before it and where there was no page; and the words that name the input."""
    row: str
    make: typing.Callable
    exit_code: int
    words: tuple
    page_after_snapshot: str
    page_with_none: str
    lacks: str


# The table of spec §2 of wave 4, its only copy in code.
W4_ROWS = (
    Row("R1", _w4_gone(THREADS), 2, (f"{THREADS} does not exist", "scripts/goal-threads-template.md"), "none", "none", THREADS),
    Row("R2", _w4_gone(FEATURES), 2, (f"{FEATURES} cannot be read",), "none", "none", FEATURES),
    Row("R3", _w4_gone(BACKLOG), 2, (f"{BACKLOG} NOT READ",), "earlier", "none", BACKLOG),
    Row("R4", _w4_gone(ASKS), 2, (f"{ASKS}/ is missing",), "earlier", "none", f"{ASKS}/"),
    Row("R5", _w4_changed(lambda p: _w4_git(p.tree, "remote"), lambda p: _w4_git(p.tree, "remote", "remove", "origin")), 2,
        ("git fetch origin exited 128",), "earlier", "none", "origin"),
    Row("R6", _w4_changed(lambda p: _read(p.world.bindir / "gh"), lambda p: (p.world.bindir / "gh").write_text(W4_NO_LOGIN)), 2,
        ("gh pr list: exited",), "earlier", "none", "gh"),
    Row("R7", _w4_changed(lambda p: _w4_git(p.tree, "for-each-ref", "--format=%(refname)"), _w4_only_main), 0, (), "new", "new",
        "master"),
    Row("R8", _w4_gone(LEDGER), 0, (), "new", "new", LEDGER),
    Row("R9", _w4_gone(ANSWERS), 0, (), "new", "new", ANSWERS),
    Row("R10", _w4_added(THREADS, "\n## GOAL no-such-node\n\n- fix · backlog #3 · a thread under it\n"), 1,
        (f"names no node of {FEATURES}",), "none", "none", "goal heading"),
    Row("R11", _w4_added(THREADS, "- no thread at all\n"), 1, ("MALFORMED — line",), "none", "none", "not a thread"),
    Row("R12", _w4_added(LEDGER, "{not json\n"), 2, ("unreadable", "NOT READ"), "earlier", "none", "ledger line"),
    Row("R13", _w4_changed(lambda p: _w4_there(p.tree / ANSWERS), lambda p: (p.tree / ANSWERS).write_text("[]\n")), 0,
        ("answers NOT shown",), "new", "new", ANSWERS),
)


def w4_page_now(project):
    """The project's goal tree page: its bytes and its time in nanoseconds, or None where there is no page."""
    f = project.page or project.tree / GOAL_TREE_PAGE
    return (f.read_bytes(), f.stat().st_mtime_ns) if f.is_file() else None


def w4_page_run(project, argv) -> dict:
    """One run as `w4_run` records it, with the moment it started and the goal tree page read before it and after it."""
    before, at = w4_page_now(project), time.time_ns()
    return {**w4_run(project, argv), "at": at, "before": before, "after": w4_page_now(project)}


def w4_credited(project, held, run) -> tuple:
    """What `run()` gives, `run` doing the command that a refusal named; and what tells whether that command wrote the page:
    `held`, the page before the command that refused; `before`, the page after it; `at`, the moment the named command
    started; and `after`, the page when it ended."""
    before, at = w4_page_now(project), time.time_ns()
    got = run()
    return got, {"held": held, "before": before, "at": at, "after": w4_page_now(project)}


def w4_add(name, thread) -> list:
    """The command that adds the entry `name` to the ledger, with `thread` under the world's goal."""
    return [SESSION_STATE, "--add", name, "write it", "tell the owner", "--goal", "welcome-screen", "--thread", thread,
            "--after", "none", "--done-when", "none"]


def _w4_scripts(p) -> list:
    return sorted(f.name for f in (p.tree / "scripts").iterdir() if f.is_file())


def w4_complete(ctx) -> dict:
    """The project each row starts from, made once a run of this instrument: it has every input of the table, a ledger with
    one entry and an answers file among them. And a copy of it in which the page is built, and a second thread was then
    added to the threads file."""
    def build():
        p = wave4_world(ctx, "w4-rows", files={ANSWERS: W4_ANSWERS})
        added = w4_run(p, w4_add("setup", "fix · backlog #3 · the search box keeps an accent"))
        if added["rc"] != 0:
            raise NotRun(f"no ledger entry in the wave-4 world: {_w3_said(added['rc'], added['out'])}")
        built = w4_copy(p, "w4-built")
        first = w4_page_run(built, [GOAL_TREE])
        with (built.tree / THREADS).open("a") as f:
            f.write(W4_SECOND)
        return {"with no page": p, "after a snapshot": built, "first": first, "files": _w4_scripts(p)}
    if "w4-complete" not in ctx.cache:
        ctx.cache["w4-complete"] = attempt(build)
    return need(ctx.cache["w4-complete"])


def w4_less_paths(out, paths) -> str:
    """`out` with each of `paths` as `<path>`, the longest first."""
    for p in sorted(paths, key=len, reverse=True):
        out = out.replace(p, "<path>")
    return out


def fetch_w4_row(row, ctx) -> dict:
    """The row's two runs of the plain command, each in its own copy of the project after the row's `make`. `paths` is the
    scratch folder, which every project, home folder and program of the run is in, as given and resolved."""
    whole = w4_complete(ctx)
    obs = {"first": whole["first"], "files": whole["files"],
           "paths": sorted({os.path.abspath(ctx.scratch), os.path.realpath(ctx.scratch)})}
    for name in ("with no page", "after a snapshot"):
        p = w4_copy(whole[name], f"w4-{row.row}")
        changed = row.make(p)
        obs[name] = {**w4_page_run(p, [GOAL_TREE]), "input": changed}
        shutil.rmtree(p.tree.parent)
    return obs


def w4_absent(out, files) -> list:
    """The scripts `out` names that are none of `files`."""
    return sorted(set(re.findall(r"[\w-]+\.(?:py|sh)\b", out)) - set(files))


def _page_age_faults(name, ran) -> list:
    """Why the page of the run `ran` is not one that run wrote, or why that cannot be read. `w4_page_faults` says how it is
    told."""
    before, after = ran.get("before"), ran.get("after")
    if after is None:
        return [f"{name}: no page"]
    if ran.get("at") is None:
        return [f"{name}: no start time"]
    if after[1] is None or before is not None and before[1] is None:
        return [f"{name}: no time of the page"]
    old = after[1] <= ran["at"]
    if before is not None:
        old = old or after[1] == before[1]
    return [f"{name}: this run did not write the page"] if old else []


def w4_page_faults(name, ran, state, second=False) -> list:
    """How the page of the run `ran` differs from `state`. "none": as it was before the run, byte for byte, or still not there.
    "new" and "earlier": a page this run wrote, with the world's thread; a new one holds the second thread too when `second`,
    and does not say that the live read could not run; an earlier one says so, and lacks the second thread.
    A page the run wrote has a time that is after the run's start and is not the time it had before the run. An equal time is
    refused: both clocks count nanoseconds, and a run takes far longer than one to start. What this cannot see is a page that
    another process wrote during the run. On a file system whose times are coarse, such as whole seconds, a page written within
    the same second as the start can be called not written by this run: a false red only."""
    if "before" not in ran or "after" not in ran:
        return [f"{name}: the page was not read before and after the run"]
    before, after = ran["before"], ran["after"]
    if state == "none":
        if before is None:
            return [f"{name}: a page where there was none"] if after is not None else []
        same = after is not None and after[0] == before[0]
        return [] if same else [f"{name}: the page built before is not as it was"]
    said = _page_age_faults(name, ran)
    if after is None:
        return said
    text = html.unescape(after[0].decode("utf-8", "replace"))
    said += [] if W4_THREAD_WORDS in text else [f"{name}: the page lacks the first thread"]
    if state == "earlier":
        said += [] if W4_COULD_NOT in text else [f"{name}: the page does not say `{W4_COULD_NOT}`"]
        return said + ([f"{name}: the page holds the second thread"] if W4_SECOND_WORDS in text else [])
    said += [f"{name}: the page says `{W4_COULD_NOT}`"] if W4_COULD_NOT in text else []
    return said + ([f"{name}: the page lacks the second thread"] if second and W4_SECOND_WORDS not in text else [])


def w4_row_rule(row, obs):
    """`w4-missing-input-<row>` (P4 (a)-(d)): with the row's input gone or damaged, in a project with no page and in one whose
    page was built before its second thread was added, the plain command exits as the row says, says the row's words, which
    an undamaged project does not, names no script the project lacks, and leaves the page in the row's state. What a run
    says is read without the paths of the scratch folder, whose name could hold a row's word."""
    first, files, paths = obs.get("first") or {}, obs.get("files", []), obs.get("paths", [])
    said = _run_faults("the first build", first) + w4_page_faults("the first build", first, "new")
    built = first.get("after")
    if built and W4_SECOND_WORDS.encode() in built[0]:
        said.append("the first build: the page holds the second thread")
    said += [f"an undamaged project says `{w}` too" for w in row.words if w in w4_less_paths(first.get("out") or "", paths)]
    for name, state in (("with no page", row.page_with_none), ("after a snapshot", row.page_after_snapshot)):
        ran = obs.get(name) or {}
        out, change = w4_less_paths(ran.get("out") or "", paths), ran.get("input")
        said += _run_faults(name, ran, want=row.exit_code)
        said += [f"{name}: does not say `{w}`" for w in row.words if w not in out]
        said += [f"{name}: a traceback"] if "Traceback (most recent call last)" in out else []
        absent = w4_absent(out, files)
        said += [f"{name}: names an absent script: {_few(absent)}"] if absent else []
        said += [] if change and change[0] != change[1] else [f"{name}: the input was not changed"]
        if name == "with no page":
            said += [f"{name}: a page was there before the run"] if ran.get("before") is not None else []
        elif ran.get("before") != built:
            said.append(f"{name}: the page before the run is not the first build's")
        said += w4_page_faults(name, ran, state, second=name == "after a snapshot")
    return _w4_verdict(said, f"rc {row.exit_code} twice, with the row's words; the page: {row.page_with_none} where there was "
                             f"none, {row.page_after_snapshot} after a snapshot")


# --- P4 (e): a project whose only branch is `main`
def w4_main_page_rule(obs):
    """`w4-main-page`: the plain command exits 0 and writes the page, which holds the thread and not the word `master`."""
    ran = obs.get("run") or {}
    said = _run_faults("the build on main", ran) + w4_page_faults("the build on main", ran, "new")
    said += ["the page says `master`"] if ran.get("after") and b"master" in ran["after"][0] else []
    return _w4_verdict(said, "rc 0, and a page with the thread that does not say `master`")


W4_REPORTS = ("--add listed", "--add unlisted", "--done listed", "--done unlisted")


def w4_main_report_rule(obs):
    """`w4-main-state-report`: an entry added and closed, once for a thread that is in the committed threads file and once
    for one that is not: only the second is warned of, by the name of the branch `main`, and nothing says that a thread was
    not checked, or `master`."""
    out = {name: (obs.get(name) or {}).get("out") or "" for name in W4_REPORTS}
    said = [f for name in W4_REPORTS for f in _run_faults(name, obs.get(name))]
    said += [f"{name}: says `{w}`" for name in W4_REPORTS for w in ("NOT CHECKED", "master") if w in out[name]]
    said += [] if "on NO tracked goal" in out["--done unlisted"] else ["--done unlisted: does not say `on NO tracked goal`"]
    said += [] if re.search(r"\bmain\b", out["--done unlisted"]) else ["--done unlisted: does not name the branch `main`"]
    said += ["--done listed: warns"] if re.search(r"^\s*⚠", out["--done listed"], re.M) else []
    return _w4_verdict(said, "the thread that is not on `main` is warned of, and the one that is there is not")


def fetch_w4_main_report(ctx):
    p = wave4_world(ctx, "w4-main-report", branch="main")
    threads = {"listed": f"fix · backlog #1 · {W4_THREAD_WORDS}", "unlisted": f"fix · backlog #2 · {W4_SECOND_WORDS}"}
    obs = {f"--add {name}": w4_run(p, w4_add(name, thread)) for name, thread in threads.items()}
    return {**obs, **{f"--done {name}": w4_run(p, [SESSION_STATE, "--done", name]) for name in threads}}


# --- P7: the command file
W4_COMMAND = W4_THREE[0]


def w4_packaged(sets, component, f) -> dict:
    """`{package: whether it lists the file f}` for each package of the shipping sets that has the component: among the
    component's own files, and in the package's `installed_files` where it has that list."""
    return {name: _ships(p["components"][component]["files"], f) and _ships(p.get("installed_files", [f]), f)
            for name, p in sets["packages"].items() if component in p.get("components", {})}


def w4_command_shipped_rule(obs):
    """`w4-command-shipped` (P7 (a)): a component of the subset ships the command file, and its package lists it."""
    said = [] if obs.get("subset") else [f"in no component of the subset: {W4_COMMAND}"]
    for c in obs.get("subset", []):
        packages = obs.get("packages", {}).get(c) or {}
        said += [] if packages else [f"{c}: in no package of {SETS}"]
        said += [f"{c}: not among the files of {name}" for name, there in packages.items() if not there]
    return _w4_verdict(said, f"{W4_COMMAND} is shipped by {', '.join(obs.get('subset', []))}, and its package lists it")


def fetch_w4_command_shipped(ctx):
    owners = fetch_w4_subset(ctx)["owners"][W4_COMMAND]
    sets = json.loads((ctx.src / SETS).read_text())
    return {"subset": owners, "packages": {c: w4_packaged(sets, c, W4_COMMAND) for c in owners}}


W4_KEPT = ("goal-tree.py --print", "CANNOT RUN", "session-state.py --add")
W4_PORT = re.compile(r"127\.0\.0\.1|localhost|:\d{2,5}(?!\d)|\bports?\b(?:\s+numbers?\b)?[\s:=`*]*\d+", re.I)


def w4_command_text_rule(obs):
    """`w4-command-text` (P7 (b), (d)): the command file names no script outside the subset, with its folder or without, no
    port in a form that W4_PORT knows (`the port is 8123` is not one) and no backlog or pull request by number;
    and it keeps the call that prints the tree, what CANNOT RUN means, the
    call that adds an entry, and four rules numbered 1 to 4. What the rules say is for the reviewer: this does not read them."""
    text, files = obs.get("text") or "", obs.get("files", [])
    names = {f.rpartition("/")[2] for f in files}
    named = [n.removeprefix("./") for n in dict.fromkeys(re.findall(r"[\w./-]+\.(?:py|sh)\b", text))]
    said = [f"no script of the subset: {n}" for n in named if n not in (files if "/" in n else names)]
    said += [f"a port: {p}" for p in dict.fromkeys(W4_PORT.findall(text))]
    said += [f"a row: {r}" for r in dict.fromkeys(re.findall(r"#\d+", text))]
    said += [f"lacks `{k}`" for k in W4_KEPT if k not in text]
    rules = re.findall(r"^(\d+)[.)] ", text, re.M)
    said += [] if rules == ["1", "2", "3", "4"] else [f"numbered rules {', '.join(rules) or 'none'}, not 1 to 4"]
    return _w4_verdict(said, f"{len(named)} scripts, each of the subset; no port in a form this looks for, no row; it says "
                             f"{', '.join(f'`{k}`' for k in W4_KEPT)}, and has four numbered rules, whose content is not read here")


def fetch_w4_command_text(ctx):
    files = sorted(f for f in subset_files(ctx.src, WAVE4_SUBSET) if f.endswith((".py", ".sh")))
    return {"text": _read(ctx.src / W4_COMMAND), "files": files}


def w4_shell_line(line) -> tuple:
    """(`line` less its comment, the same with each character that is quoted or escaped as `_`). A comment begins, as a shell
    has it, at a `#` that is not quoted and begins a word."""
    bare, quote, escaped = "", None, False
    for c in line:
        if escaped:
            bare, escaped = bare + "_", False
        elif c == "\\" and quote != "'":
            bare, escaped = bare + "_", True
        elif quote:
            bare, quote = bare + "_", None if c == quote else quote
        elif c in "'\"":
            bare, quote = bare + "_", c
        elif c == "#" and bare[-1:] in ("", " ", "\t"):
            break
        else:
            bare += c
    return line[:len(bare)], bare


def follow_command_file(world, path) -> dict:
    """Do what the command file `path` says, in the project `world`: each line of its one block marked bash, in order. A
    command that exits 2 and names one command between backticks is followed by that command, and then by the next line.
    Returns `at`, the moment it started, `commands`, each `(command, exit code, output)` in the order run, and `page`, which is
    `w4_credited`'s of the first command that a refusal named, or None. It ends at any
    other exit that is not 0, and at a line it does not run: that line is last, its exit code None and its output the
    reason. There is no shell, so a line that needs one is not run; the block is read whole before its first command. A
    comment at the end of a line is dropped. `?`, `[` and `{` are passed as they are, though a shell can expand them."""
    did = {"at": time.time_ns(), "commands": [], "page": None}
    end = lambda line, why: did["commands"].append((line, None, why)) or did  # noqa: E731

    def words(line):
        return shlex.split(w4_shell_line(line)[0])

    def refused(line):
        """Why the follower does not run `line`, or None."""
        said, bare = w4_shell_line(line)
        held = next((c for c in ";|&$<>`" if c in said), None) or next((c for c in "*~()" if c in bare), None)
        held = held or ("\\" if said.endswith("\\") else None)
        if held:
            return f"it holds `{held}`, which only a shell can run"
        try:
            return None if words(line)[0] == "python3" else "it does not begin with python3"
        except ValueError as e:
            return f"it cannot be split into words: {e}"
    blocks = fenced(_read(path), "bash")
    if len(blocks) != 1:
        return end("the command file", f"{len(blocks)} blocks marked bash, not one")
    lines = [ln.strip() for ln in blocks[0].splitlines() if ln.strip() and not ln.strip().startswith("#")]
    for line in lines:
        if refused(line):
            return end(line, refused(line))

    def run(line):
        rc, out, _ = w4_child(world, words(line)[1:])
        did["commands"].append((line, rc, out))
        return rc, out
    for line in lines:
        held = w4_page_now(world)
        rc, out = run(line)
        names = w4_named_commands(out) if rc == 2 else []
        if rc != 0 and len(names) != 1:
            return did
        if rc == 0:
            continue
        why = refused(names[0])
        if not why and words(names[0]) in [words(c) for c, _, _ in did["commands"]]:
            why = "this run has run it already"
        if why:
            return end(names[0], why)
        (rc, _), page = w4_credited(world, held, lambda named=names[0]: run(named))
        did["page"] = did["page"] or page
        if rc != 0:
            return did
    return did


def fenced(text, lang="") -> list:
    """The text of each fenced block of a Markdown `text` that is marked `lang`, or of every one when it is empty."""
    return [body for mark, body in re.findall(r"^```([^\n`]*)\n(.*?)^```[ \t]*$", text, re.M | re.S) if lang in ("", mark.strip())]


def w4_named_commands(out) -> list:
    """The different commands a refusal names between backticks."""
    return list(dict.fromkeys(re.findall(r"`(python3 scripts/[^`]+)`", out)))


def w4_followed_rule(obs):
    """`w4-command-followed` (P7 (c)): doing what the command file says ends well. Every command exits 0, or exits 2 naming
    one command, which is the next one run and exits 0; one of them prints the thread's line; and the page is one that this
    run wrote."""
    ran = obs.get("commands", [])
    said = _followed_faults(ran)
    said += [] if any(rc == 0 and W4_THREAD_WORDS in out for _, rc, out in ran) else ["no command printed the thread"]
    return _w4_verdict(said + w4_page_faults("the page", obs, "new"), f"{len(ran)} commands, the thread printed, the page built")


def _followed_faults(ran) -> list:
    """What is wrong with the end of a follower's commands: none, one not run or failed, or a refusal whose one command is
    not the next one run, or did not exit 0."""
    said = [] if ran else ["no command was run"]
    for n, (line, rc, out) in enumerate(ran):
        names = w4_named_commands(out) if rc == 2 else []
        if rc is None:
            said.append(f"{line}: not run: {out}")
        elif rc != 0 and len(names) != 1:
            said.append(f"{line}: {_w3_said(rc, out)}")
        elif names:
            then = ran[n + 1][0] if n + 1 < len(ran) else None
            if then != names[0]:
                said.append(f"{line}: exit 2 names `{names[0]}`, and the next command run is " + (f"`{then}`" if then else "none"))
            elif ran[n + 1][1] != 0:
                said.append(f"{line}: exit 2 names `{then}`, which does not exit 0")
    return said


def fetch_w4_followed(ctx):
    p = wave4_world(ctx, "w4-followed")
    before = w4_page_now(p)
    did = follow_command_file(p, ctx.src / W4_COMMAND)
    return {**did, "before": before, "after": w4_page_now(p)}


# --- P9: the conventions page
def w4_examples(text) -> tuple:
    """The page's two examples, or None for one it does not have: the whole fenced block that holds the command which adds an
    entry to the ledger, as a reader copies it; the name of that entry; and the line of a thread."""
    adds = next((m for b in fenced(text) if (m := re.search(rf"^python3 {re.escape(SESSION_STATE)} --add (\S+)", b, re.M))), None)
    thread = re.search(r"^- .+$", "\n".join(fenced(text)), re.M)
    return adds and adds.string, adds and adds[1], thread and thread[0]


W4_PASTE = "import subprocess, sys; raise SystemExit(subprocess.run(['/bin/bash', '-ec', sys.argv[1]]).returncode)"


def w4_paste(project, block) -> dict:
    """`w4_run` of a block of shell commands, whole: a shell reads it, so what the shell expands or refuses is seen, and the
    first command that fails ends it with its exit code. ⚠ BOUND: the shell is a bash that is not interactive. What only an
    interactive shell or zsh refuses (a comment, a bare `?`, a `!` in double quotes) passes here."""
    return w4_run(project, ["-c", W4_PASTE, block])


def w4_without_line(text) -> list:
    """The rows of the table whose input has no line of its own on the page. A line is a table row or a list item that names
    the input and says something of it; one line serves one row, so two rows on one file need two lines."""
    lines = [ln for ln in re.sub(r"^```.*?^```", "", text, flags=re.M | re.S).splitlines() if re.match(r"\s*(\||[*-] )", ln)]
    holds = {}
    for r in W4_ROWS:
        name = re.compile(rf"(?<!\w){re.escape(r.lacks)}(?!\w)")
        holds[r.row] = [n for n, ln in enumerate(lines) if name.search(ln) and len(re.findall(r"\w+", name.sub("", ln))) > 2]
    taken = {}

    def place(row, tried):
        """Give `row` a line, moving a row that has it to another line where there is one."""
        for n in holds[row]:
            if n not in tried:
                tried.add(n)
                if n not in taken or place(taken[n], tried):
                    taken[n] = row
                    return True
        return False
    return [r.row for r in W4_ROWS if not place(r.row, set())]


def w4_thread_shown(thread, goal) -> bool:
    """Whether `goal`, one goal's block of the printed tree, shows the thread line `thread`. The tree prints the relation as the
    heading of a branch, and under it one line for each thread: a mark, `queued` or `parked` where it is so, the references,
    the description, and its state after ` — `. It cuts and wraps none of them. What `also` and `waits on` say is not in that
    line, so it is not compared. A `side` or `bookkeeping` thread that is not started has no line: the tree folds it into a
    count, so it is not shown here."""
    m = re.match(r"- (\S+) · (.+?) · (.+?)(?: · also [^·]+?)?(?: · waits on .+)?$", thread)
    if m is None:
        return False
    leaf = re.compile(r"[│ ] +[├└]─ \S+ (?:(?:parked|queued) · )?" + re.escape(f"{m[2]} · {m[3].strip()} — "))
    branch = None
    for ln in goal.splitlines():
        if ln.startswith(("├─ ", "└─ ")):
            branch = ln[3:]
        elif branch == m[1] and leaf.match(ln):
            return True
    return False


def w4_conventions_rule(obs):
    """`w4-conventions` (P9 (a)-(d)): the conventions page is shipped by the subset, has a line for each input of the table and
    a sentence on the file an empty folder of asks needs; its first example runs, pasted whole into a shell, its second is accepted, and the tree then
    shows both, the thread with its relation, its references and its whole description under the goal. Whether what the
    page says is true is for its reader: this does not judge it."""
    text, (adds, entry, thread) = obs.get("text") or "", w4_examples(obs.get("text") or "")
    said = [] if obs.get("owners") else [f"in no component of the subset: {W4_THREE[2]}"]
    said += [f"no line of its own for {row}" for row in w4_without_line(text)]
    sentences = re.split(r"(?<=[.!?])\s+|\n\s*\n|\n(?=\s*[|#*-])", text)
    said += [] if any(f"{ASKS}/" in s and ".gitkeep" in s for s in sentences) else [f"no sentence names both `{ASKS}/` and `.gitkeep`"]
    said += [] if adds else ["no example of the command that adds an entry"]
    said += [] if thread else ["no example of a thread line"]
    said += _run_faults("the first example", obs.get("add")) + _run_faults("with the second example", obs.get("shown"))
    shown = (obs.get("shown") or {}).get("out") or ""
    if adds and f"declared in the ledger ({entry})" not in shown:
        said.append(f"the entry {entry} is not shown as declared in the ledger")
    block = re.search(r"^GOAL \d+ · welcome-screen\b.*?(?=^\s*$|\Z)", shown, re.M | re.S)
    if thread and not w4_thread_shown(thread, block[0] if block else ""):
        said.append("the thread is not under welcome-screen, or is folded there: --print folds a side or bookkeeping thread that "
                    "is not started, so use fix or blocker")
    return _w4_verdict(said, f"a line for each of {len(W4_ROWS)} inputs, and both examples run")


def fetch_w4_conventions(ctx):
    """The page as this repository holds it, and its examples done in a new project, where they are there to do."""
    text = _read(ctx.src / W4_THREE[2])
    adds, _, thread = w4_examples(text)
    obs = {"owners": fetch_w4_subset(ctx)["owners"][W4_THREE[2]], "text": text}
    if adds and thread:
        p = wave4_world(ctx, "w4-conventions")
        obs["add"] = w4_paste(p, adds)
        with (p.tree / THREADS).open("a") as f:
            f.write(thread + "\n")
        obs["shown"] = w4_run(p, [GOAL_TREE, "--snapshot", "--print"])
    return obs


# --- the risk "cut 3" of spec §4: here, the backlog page is as it was
# The commit whose backlog generator the tree's own is compared with. It holds no cut that touches that page.
WAVE4_PAGE_BASE = "3523d2c35e987671e4bd49e28e0d16fc88dfe94e"
W4_STAMPS = {      # the two build stamps of the backlog page, each matched whole
    "generated": re.compile(r'<span class="chrome-when">generated <time>\d{4}-\d\d-\d\d \d\d:\d\d · [0-9a-f]{7,40}'
                            r"(?: · uncommitted changes)?</time></span>"),
    "Built": re.compile(r"<b>Built</b> \d{4}-\d\d-\d\d \d\d:\d\d (?:[A-Za-z]{3,5}|[+-]\d\d(?:\d\d)?)\n</div>")}
# A row's age, matched whole. Its words count whole days up to the build, so they differ between two builds an hour apart.
W4_AGE = re.compile(r'(<span class="age" data-first="\d+" data-last="\d+"><time datetime="\d{4}-\d\d-\d\d" '
                    r'title="\d{4}-\d\d-\d\d \d\d:\d\d">)(?:today|yesterday|(?:[2-9]|[1-9]\d+)d ago)(</time></span>)')


def w4_backlog_rule(obs):
    """`w4-backlog-page-unchanged`: over one history and one backlog, the scripts of `WAVE4_PAGE_BASE` and the tree's own
    give equal backlog pages, each with rows, once what the build's own clock decides is set aside: the two build stamps,
    each found once in each page, and the words of each row's age. The day, the time and the seconds an age is made from are
    compared, so a row that changed on another day is seen; a wrong count of days in the words is not."""
    said, bare = [], {}
    for side in ("before", "after"):
        rc, out = obs.get(side + "_run") or (None, "")
        text = bare[side] = obs.get(side) or ""
        said += _run_faults(f"the {side} page", {"rc": rc, "out": out})
        said += [] if any(re.fullmatch(r"i\d+", i) for i in ShownPage(text).ids) else [f"the {side} page: no row"]
        for name, stamp in W4_STAMPS.items():
            bare[side], n = stamp.subn(name, bare[side])
            said += [] if n == 1 else [f"the {side} page: the stamp `{name}` is there {n} times"]
        bare[side] = W4_AGE.sub(r"\1age\2", bare[side])
    if not said and (differs := pages_differ(bare["before"], bare["after"])):
        said.append(differs)
    return _w4_verdict(said, f"the backlog page equals the one of {WAVE4_PAGE_BASE[:9]}")


def fetch_w4_backlog(ctx, present=wave3_base_present):
    need_base(ctx, WAVE4_PAGE_BASE, present, wave=4)
    return pages_of_two_sides(ctx, WAVE4_PAGE_BASE, GENERATOR, PAGE_SLUG)


# --- P8: this repository's own page, its suites and its lists of mutations
# The scripts each cut of wave 4 edits. Cut 7, the command file, edits none.
WAVE4_CUTS = {1: (GOAL_TREE, "scripts/explainer-serve.py", "scripts/regen-pages.py"), 2: (GOAL_TREE, "scripts/brief-compose.py"),
              3: ("scripts/backlog_vocab.py", "scripts/backlog_status.py", "scripts/gen-backlog-page.py", GOAL_TREE),
              4: (GOAL_TREE, FEATURES_GEN, "scripts/regen-pages.py"), 5: (GOAL_TREE, SESSION_STATE, "scripts/regen-pages.py"),
              6: (GOAL_TREE, FEATURES_GEN), 8: (SESSION_STATE,)}
# The cases each script's suite passed at WAVE4_BASE.
WAVE4_BASE_COUNTS = {GOAL_TREE: 1138, "scripts/explainer-serve.py": 574, "scripts/regen-pages.py": 172,
                     "scripts/backlog_vocab.py": 7, "scripts/backlog_status.py": 106, SESSION_STATE: 197,
                     "scripts/gen-backlog-page.py": 354, "scripts/brief-compose.py": 353, FEATURES_GEN: 132}


# The whole last line of a suite of wave 4, in the three forms they print.
W4_TALLY = re.compile(r"^(?:self-test: (?=\d+/\d+ passed))?(\d+)/(\d+) (?:self-test cases )?passed$")
# How a line of theirs begins that reports no case left out: a passing case, in two forms, and what a tested refusal prints.
W4_ASIDE = ("  ok     ", "  [ok] ", "CANNOT RUN — ")


def w4_suites_rule(obs):
    """`w4-suites-here` (P8 (a)): the suite of each script a cut edited says that every case ran and passed, as
    `wave1_suite_rule` reads it, and has no fewer cases than at the base commit. Its last line is its tally and no more."""
    said, total = [], 0
    for rel, least in WAVE4_BASE_COUNTS.items():
        ran = obs.get(rel, {"rc": None, "out": "not run"})
        ok, why = wave1_suite_rule(ran, W4_ASIDE, W4_TALLY)
        n = _passed(ran["out"]) or 0
        total += n
        if not ok:
            said.append(f"{Path(rel).name}: {why}")
        elif n < least:
            said.append(f"{Path(rel).name}: {n} cases, {least} at the base commit")
    return _w4_verdict(said, f"{len(WAVE4_BASE_COUNTS)} suites, {total} cases, none fewer than at {WAVE4_BASE[:9]}")


def fetch_w4_suites(ctx, run=run_child):
    tree, obs = here_tree(ctx), {}
    for rel in WAVE4_BASE_COUNTS:
        rc, out = run(tree, [rel, "--self-test"], timeout=240, speaks=True)
        obs[rel] = {"rc": rc, "out": out, "doc": _declared_doc(Path(tree) / rel)}
    return obs


def commit_of(tree, name="HEAD") -> str:
    """The commit that `name` is in `tree`; NOT RUN where git gives none."""
    return _w4_git(tree, "rev-parse", "--verify", f"{name}^{{commit}}")


def wave4_clone(ctx) -> Project:
    """A clone of this repository at the commit under test, made once a run of this instrument, all of it in a new folder of
    the scratch. Its origin is a bare repository there whose one branch is `master` at that commit, whatever the tree under
    test has checked out, because `master` is what the page's runner fetches. The objects are copied, not shared. In its
    world the home's page root is a link to the clone's own, so the page finds the tracked pages beside it, as it does here.
    Its children get a scratch home, the world's environment in place of the caller's, and a stand-in `gh` that records its
    calls. That is no sandbox: nothing stops a child that opens a socket itself, or reads what this user can read. NOT RUN in a
    shallow checkout: the page's runner refuses a clone of one, which says nothing about the page."""
    def build():
        if _w4_git(ctx.src, "rev-parse", "--is-shallow-repository") == "true":
            raise NotRun("not every commit is in this tree's history (a shallow clone?): the page's runner refuses a clone of it")
        base = Path(tempfile.mkdtemp(prefix="w4-clone", dir=ctx.scratch)).resolve()
        bare, tree = base / "origin.git", base / "clone"
        iso = _mkt_isolate()
        try:
            world = iso.build_world(base / "world", list(WAVE3_ALLOW))
        except iso.CannotRun as e:
            raise NotRun(f"the clone's world cannot be built: {e}") from e
        (world.home / ".gitconfig").write_text(GIT_QUIET)
        _w4_git(base, "init", "-q", "--bare", str(bare))
        with (bare / "config").open("a") as f:
            f.write(GIT_QUIET)
        _w4_git(bare, "fetch", "-q", "--no-tags", str(Path(ctx.src).resolve()), "HEAD:refs/heads/master")
        _w4_git(bare, "symbolic-ref", "HEAD", "refs/heads/master")
        _w4_git(base, "clone", "-q", str(bare), str(tree))
        (world.home / "explainers").symlink_to(tree / PAGE_ROOT)
        p = Project(world, tree, stand_in_gh(world, base / "gh.log"), root=None)
        rc, out, _ = w4_child(p, [GOAL_TREE, "--print-out"])
        page = Path(out.strip())
        if rc != 0 or page.parent != world.home / "explainers":
            raise NotRun(f"the clone's page root is not its world's: {_w3_said(rc, out)}")
        return dataclasses.replace(p, page=page)
    if "w4-clone" not in ctx.cache:
        ctx.cache["w4-clone"] = attempt(build)
    return need(ctx.cache["w4-clone"])


W4_ARCHIVE_LINK = '<a href="/work-lines-archive">the work-lines archive</a>'
W4_REFRESH_LINE = "To refresh: <code>python3 scripts/regen-pages.py --page goal-tree</code>"


def _clone_commits(ctx, p) -> dict:
    """The commit the clone's origin has as `master`, and the one under test. BOUND: the page does not say which commit it was
    built from, so a runner that builds it from another one is not seen here."""
    return {"commit": commit_of(p.tree, "refs/remotes/origin/master"), "under test": commit_of(ctx.src)}


def w4_goal_ids(p) -> list:
    """The ids that a goal tree page built in `p` must have: one for each node of its features tree. `tree_nodes` reads `###`
    headings, so a node nested deeper is read as one of those."""
    return [f"goal-{n}" for n in tree_nodes(re.sub(r"^#{4,} ", "### ", _read(p.tree / FEATURES), flags=re.M))]


def _w4_clone_page(obs) -> tuple:
    """`(faults, text)` of the page in a clone's observation: the command that the refusal named wrote it, the command that
    refused did not, and it has a place for each node of the clone's features tree and the part on what waits on the owner,
    with words in it. BOUND: a place is an id. A right page shows some nodes as an id alone, so what a goal's block says is
    left to the suite of `goal-tree.py`, which `w4-suites-here` runs."""
    page, goals = obs.get("page"), obs.get("goals")
    if not page:
        return ["the page: no command that a refusal named was run"], ""
    said = _page_age_faults("the page", page)
    said += [] if page.get("held", "not read") == page.get("before") else ["the page: the command that refused wrote it"]
    text = (page.get("after") or (b"",))[0].decode("utf-8", "replace")
    shown = set(_goal_ids(text))
    lost = [g for g in goals or [] if g not in shown]
    said += [f"the page lacks {len(lost)} of {len(goals)} goals: {_few(lost)}"] if lost else []
    said += [] if goals else ["no goal was read in the clone's features tree"]
    return said + ([] if re.sub(r"<[^>]*>", "", _needs_part(text)).strip() else ["the page lacks the part on what waits on the owner"]), text


def _w4_clone_verdict(said, obs, good) -> tuple:
    """`_w4_verdict` of a clone's observation, whose origin must hold the commit under test, with that commit in the text."""
    held, want = obs.get("commit"), obs.get("under test")
    if not held:
        said = [*said, "no commit in the observation"]
    elif held != want:
        said = [*said, f"the clone's origin holds another commit than the one under test, {want}"]
    ok, text = _w4_verdict(said, good)
    return ok, f"{text} (the clone's origin holds {held}; the page does not say its commit, so that is not tested, nor is a file not committed)"


def w4_clone_runner_rule(obs):
    """`w4-clone-runner` (P8 (b)): in a clone of this repository the plain command names one command, that command exits 0,
    and the page it wrote is as `_w4_clone_page` asks and has our archive link and the refresh line."""
    plain = obs.get("plain") or {}
    names = w4_named_commands(plain.get("out") or "")
    said = _run_faults("the plain command", plain, want=2)
    said += [] if len(names) == 1 else [f"the plain command names {len(names)} commands, not one"]
    faults, text = _w4_clone_page(obs)
    said += _run_faults("the command it names", obs.get("named")) + faults
    said += [f"the page lacks {what}" for what, words in (("the archive link", W4_ARCHIVE_LINK), ("the refresh line", W4_REFRESH_LINE))
             if words not in text]
    return _w4_clone_verdict(said, obs, f"the command the plain one names built the page, with {len(obs.get('goals') or [])} goals, what waits on "
                                      "the owner, the archive link and the refresh line")


def fetch_w4_clone_runner(ctx):
    p = wave4_clone(ctx)

    def run(argv):
        asked = len(_unanswered(p))
        rc, out, _ = w4_child(p, argv)
        return {"rc": rc, "out": out, "calls": _unanswered(p)[asked:]}
    held = w4_page_now(p)
    obs = {**_clone_commits(ctx, p), "goals": w4_goal_ids(p), "plain": run([GOAL_TREE])}
    names = w4_named_commands(obs["plain"]["out"])
    if len(names) == 1:
        obs["named"], obs["page"] = w4_credited(p, held, lambda: run(shlex.split(names[0])[1:]))
    return obs


def w4_clone_command_rule(obs):
    """`w4-clone-command` (P8 (c)): doing what the command file says ends well in the clone too: the follower ran the command
    the refusal named, which wrote the page that `_w4_clone_page` asks for, and printed the tree; and a new project gets that
    same file."""
    ran = obs.get("commands", [])
    said = _followed_faults(ran)
    said += [] if any(rc == 0 and re.search(r"^GOAL \d+ · ", out, re.M) for _, rc, out in ran) else ["no command printed the tree"]
    said += _w4_clone_page(obs)[0]
    ours, theirs = obs.get("ours"), obs.get("the world's")
    said += [] if ours and ours == theirs else [f"{W4_COMMAND} is not the same file in the clone and in a new project"]
    return _w4_clone_verdict(said, obs, f"{len(ran)} commands, the tree printed, the page built, one command file")


def fetch_w4_clone_command(ctx):
    p, new = wave4_clone(ctx), wave4_world(ctx, "w4-clone-file")
    ours, theirs = ((x.tree / W4_COMMAND).read_bytes() for x in (p, new))
    return {**_clone_commits(ctx, p), "goals": w4_goal_ids(p), **follow_command_file(p, p.tree / W4_COMMAND),
            "ours": ours, "the world's": theirs}


def w4_mutations_rule(obs, cuts=WAVE4_CUTS):
    """`w4-mutations-grew` (P8 (d), the lists and the pin file): each script a cut edits has a new mutation of that cut's own,
    whose case name begins `explain wave 4 cut <n>:` and is in the script's text, where the base's text has no such name;
    each list is longer than the base's by at least the cuts that edit the script; the pin file agrees with every list.
    A mutation is new when the base's list has none of its `name`. Its text is not asked: a base mutation that was only
    changed has another text, and one unrelated new mutation would then make up the length. BOUND: one replaced under a new
    name, with an unrelated one added, passes. That the case passes is `w4-suites-here`'s to say; that the edit turns it
    red, the mutation sweep's."""
    said, wants, edits = [], {}, collections.Counter(rel for scripts in cuts.values() for rel in scripts)
    lists, was, texts, base_texts = (obs.get(k, {}) for k in ("lists", "base lists", "texts", "base texts"))
    for cut, scripts in cuts.items():
        prefix = f"explain wave 4 cut {cut}:"
        for rel in scripts:
            pair = f"cut {cut}, {Path(rel).name}"
            if prefix in base_texts.get(rel, ""):
                said.append(f"{pair}: the base commit already holds `{prefix}`")
            known = {m["name"] for m in was.get(rel, [])}
            new = [m for m in lists.get(rel, []) if m["name"] not in known]
            mine = {m["name"]: [e for e in expect_names([m]) if e.startswith(prefix)] for m in new}
            wants[pair] = [(rel, name) for name, cases in mine.items() if cases]
            unseen = [e for cases in mine.values() for e in cases if e not in texts.get(rel, "")]
            said += [f"{pair}: no text of the script is the name {_few(unseen, 1)}"] if unseen else []
            said += [] if wants[pair] else [f"{pair}: no new mutation"]
    said += [f"{pair}: each new mutation that names its case counts for another cut"
             for pair in without_their_own({k: v for k, v in wants.items() if v})]
    for rel, n in edits.items():
        old, now = len(was.get(rel, [])), len(lists.get(rel, []))
        if now < old + n:
            said.append(f"{Path(rel).name}: {now} mutations, not the base's {old} and {n} more")
    pins, counts = obs.get("pins", {}), obs.get("counts", {})
    off = sorted(k for k in pins.keys() | counts.keys() if pins.get(k) != counts.get(k))
    said += [f"the pin file disagrees with the list of {_few(off)}"] if off else []
    return _w4_verdict(said, "each cut added a mutation to each script it edits; every pin agrees")


def fetch_w4_mutations(ctx, present=wave3_base_present, base=WAVE4_BASE, cuts=WAVE4_CUTS):
    """What `w4_mutations_rule` reads, of each script a cut names, at this tree and at `base`. It runs no suite."""
    need_base(ctx, base, present, wave=4)

    def at_base(rel):
        r = subprocess.run(["git", "show", f"{base}:{rel}"], cwd=ctx.src, capture_output=True, text=True, env=_fixture_git().env())
        return r.stdout if r.returncode == 0 else ""
    here = lambda rel: (ctx.src / rel).read_text(encoding="utf-8")  # noqa: E731
    scripts = sorted({rel for edited in cuts.values() for rel in edited})
    space: dict = {}
    exec(here("scripts/mutations/expected_mutations.py"), space)
    return {"lists": {rel: json.loads(here(_w3_manifest(rel))) for rel in scripts}, "texts": {rel: here(rel) for rel in scripts},
            "base lists": {rel: json.loads(at_base(_w3_manifest(rel)) or "[]") for rel in scripts},
            "base texts": {rel: at_base(rel) for rel in scripts},
            "pins": {Path(k).stem: n for k, n in space["EXPECTED_MUTATIONS"].items()},
            "counts": {p.stem: len(json.loads(p.read_text(encoding="utf-8")))
                       for p in (ctx.src / "scripts/mutations").glob("*.json")}}


def _w4_seen(**named):
    """A fetch that reads the one new project's pages: each name of the observation, and where `w4_pages` has it."""
    return lambda ctx: {name.replace("_", " ") if name.startswith("the_") else name: w4_pages(ctx)[at] for name, at in named.items()}


WAVE4_TARGETS: list[Target] = [
    Target("w4-closure", lambda ctx: subset_fetch(ctx.src, WAVE4_SUBSET), w4_closure_rule),
    Target("w4-subset-holds", fetch_w4_subset, w4_subset_rule),
    Target("w4-plain-builds", _w4_seen(run="first", page="page", html="first_html", nodes="nodes", files="files"), w4_plain_rule),
    Target("w4-print-out", _w4_seen(run="printed", page="page"), w4_print_out_rule),
    Target("w4-here-refuses", lambda ctx: {"run": w4_run(w4_here(ctx), [GOAL_TREE])}, w4_here_rule),
    Target("w4-page-nodes-threads", _w4_seen(the_backlog_page="backlog", the_features_page="features", the_goal_tree_page="again",
                                             html="again_html", nodes="nodes"), w4_nodes_rule),
    Target("w4-page-waiting", fetch_w4_waiting, w4_waiting_rule),
    Target("w4-page-words", _w4_seen(the_goal_tree_page="again", html="again_html"), w4_words_rule),
    Target("w4-page-links", lambda ctx: {**_w4_seen(the_goal_tree_page="again", html="again_html")(ctx),
                                         **{k: w4_answers(ctx)[k] for k in ("answers", "calls")}}, w4_links_rule),
    Target("w4-served", w4_answers, w4_served_rule),
    Target("w4-qbox-first-page", _w4_seen(run="first", html="first_html"), w4_qbox_rule),
    Target("w4-features-links", _w4_seen(the_goal_tree_page="first", the_features_page="features", tree_html="first_html",
                                         features_html="features_html", nodes="nodes"), w4_features_rule),
    Target("w4-no-sweep-lines", lambda ctx: {"in the world": w4_run(wave4_world(ctx, "w4-report"), [SESSION_STATE]),
                                             "here": w4_run(w4_here(ctx), [SESSION_STATE])}, w4_sweeps_rule),
    Target("w4-backlog-page-unchanged", fetch_w4_backlog, w4_backlog_rule),
    *(Target(f"w4-missing-input-{r.row}", functools.partial(fetch_w4_row, r), functools.partial(w4_row_rule, r)) for r in W4_ROWS),
    Target("w4-main-page", lambda ctx: {"run": w4_page_run(wave4_world(ctx, "w4-main", branch="main"), [GOAL_TREE])},
           w4_main_page_rule),
    Target("w4-main-state-report", fetch_w4_main_report, w4_main_report_rule),
    Target("w4-command-shipped", fetch_w4_command_shipped, w4_command_shipped_rule),
    Target("w4-command-text", fetch_w4_command_text, w4_command_text_rule),
    Target("w4-command-followed", fetch_w4_followed, w4_followed_rule),
    Target("w4-conventions", fetch_w4_conventions, w4_conventions_rule),
    Target("w4-suites-here", fetch_w4_suites, w4_suites_rule),
    Target("w4-clone-runner", fetch_w4_clone_runner, w4_clone_runner_rule),
    Target("w4-clone-command", fetch_w4_clone_command, w4_clone_command_rule),
    Target("w4-mutations-grew", fetch_w4_mutations, w4_mutations_rule),
]
# W4-2's `--require` list, the ONE place it is written: ci.yml's step is compared with it (`pin_red`). A target outside it
# that reads MET exits 1 (the ratchet), so the task that turns one moves it here.
WAVE4_REQUIRED = ("w4-closure", "w4-plain-builds", "w4-print-out", "w4-here-refuses", "w4-page-nodes-threads", "w4-served",
                  "w4-features-links", "w4-backlog-page-unchanged",
                  *(f"w4-missing-input-R{n}" for n in range(1, 14)),
                  "w4-command-shipped", "w4-command-text", "w4-command-followed", "w4-main-page", "w4-main-state-report",
                  "w4-page-waiting", "w4-page-words", "w4-page-links", "w4-qbox-first-page", "w4-no-sweep-lines",
                  "w4-subset-holds", "w4-conventions", "w4-suites-here", "w4-clone-runner", "w4-clone-command",
                  "w4-mutations-grew")
W4_2 = "python3 scripts/check-explain-waves.py --wave 4 --run --require " + ",".join(WAVE4_REQUIRED)


# ------------------------------------------------------------------------------------------------- wave 5: the goals page
WAVE5_SUBSET = "explain-wave-5"
# The commit wave 5's new mutations are counted from: origin/master as Task 1 starts from it, which holds no cut of wave 5.
WAVE5_BASE = "715073fac3997414ca54a31c26b25a4fe8f59385"
# The subset, WRITTEN OUT and never derived from the map: wave 4's components, and the goals page's generator.
WAVE5_COMPONENTS = (*WAVE4_COMPONENTS, "gen-goals-page")
W5_1 = ("python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json "
        "docs/marketplace/components.json --subset " + WAVE5_SUBSET)

# The smallest data file of the backlog page that its generator reads: each key it asks for, and nothing in it.
W5_MIN_DATA = '{"version": 1, "summaries": {}, "groups": [], "answers": {}, "roots": {}, "depends": {}, "notes": {}}\n'


def wave5_world(ctx, name, *, data=None, root="absent") -> Project:
    """A new project that ships wave 5, built as `wave4_world` builds wave 4's. `data` is None, or "min" for the smallest data
    file, written after the commit, so that git lists it as not committed. `root` is the page root: "absent"; "empty"; or
    "full", with the features page, the backlog page and the goal tree page, each built in the project."""
    if data not in (None, "min") or root not in ("absent", "empty", "full"):
        raise ValueError(f"no such world: data={data!r}, root={root!r}")
    p = wave4_world(ctx, name, wave=5)
    if data == "min":
        (p.tree / DATA_FILE).write_text(W5_MIN_DATA, encoding="utf-8")
    if root != "absent":
        (p.tree / PAGE_ROOT).mkdir()
    if root == "full":
        for script, page in ((FEATURES_GEN, FEATURES_PAGE), (GENERATOR, f"{PAGE_ROOT}/{PAGE_SLUG}.html"), (GOAL_TREE, GOAL_TREE_PAGE)):
            said = _run_faults(script, w4_run(p, [script]), page=page)
            if said:
                raise NotRun(f"the page root of the wave-5 world is not full: {'; '.join(said)}")
    return p


def w5_closure_rule(obs):
    """`w5-closure`: the closure over the subset exits 0 and its last line is `0 gaps`, and the map's subset is exactly
    `WAVE5_COMPONENTS`, each id once: one that closes with a component more or fewer is still a red."""
    ids = obs.get("components") or []
    ok, text = subset_closed_rule({"rc": None, "lines": [], **obs})
    said = subset_differs(ids, WAVE5_COMPONENTS)
    return ok and not said, "; ".join([text] + (said or [f"{len(ids)} components, the plan's list"]))


# --- a goals page, read card by card
GOALS_GEN = "scripts/gen-goals-page.py"


@dataclass
class Element:
    """One element of a page: its tag, its attributes, and what is in it, in order, each a text or an `Element`."""
    tag: str
    at: dict
    inside: list

    @property
    def classes(self) -> list:
        return (self.at.get("class") or "").split()

    @property
    def raw(self) -> str:
        return "".join(x if isinstance(x, str) else x.raw for x in self.inside)

    @property
    def text(self) -> str:
        return " ".join(self.raw.split())

    def all(self, word) -> list:
        """Every element in this one that has the tag or the class `word`, in order, less those of a card inside it."""
        found = []
        for x in self.inside:
            if not isinstance(x, str) and "goal" not in x.classes:
                found += ([x] if word == x.tag or word in x.classes else []) + x.all(word)
        return found


class ElementTree(html.parser.HTMLParser):
    """A page as `top`, the `Element` that holds it all."""
    def __init__(self, text: str):
        super().__init__(convert_charrefs=True)
        self.top = Element("", {}, [])
        self._open = [self.top]
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        new = Element(tag, dict(attrs), [])
        self._open[-1].inside.append(new)
        if tag not in W3_VOID:
            self._open.append(new)

    def handle_endtag(self, tag):
        at = max((i for i, e in enumerate(self._open) if e.tag == tag), default=0)
        if at:
            del self._open[at:]

    def handle_data(self, data):
        self._open[-1].inside.append(data)


def _w5_pair(thread) -> dict:
    """One pair of a card: its stem, its state and the note beside it, its spec, its plan, each other document, and its pull
    requests, each as the words of its row."""
    summary = thread.all("summary")[0]
    state, *notes = [s.text for s in summary.all("span")]
    pair = {"stem": "".join(x for x in summary.inside if isinstance(x, str)).strip(), "state": state, "note": " ".join(notes),
            "spec": None, "plan": None, "more": [], "pulls": []}
    for row in thread.all("prline"):
        first, *rest = [x for x in row.inside if isinstance(x, Element)]
        if "tag" in first.classes:
            pair["pulls"].append((first.text, *(x.text for x in rest)))
        elif first.text in ("spec", "plan"):
            pair[first.text] = rest[0].text
        else:
            pair["more"].append(rest[0].text)
    return pair


def _w5_card(card) -> dict:
    """What one card shows: each row of the goals page's column in spec §1, as its words."""
    bands = {b.all("blab")[0].text: b for b in card.all("band")}
    of = lambda label, word: bands[label].all(word) if label in bands else []      # noqa: E731
    dated = lambda label: [x.text for x in of(label, "div") if "req" in x.classes]     # noqa: E731
    links = lambda found: [(x.text, x.at.get("href") or "") for x in found]     # noqa: E731
    topics = [x for line in card.all("explained") for x in line.inside if isinstance(x, Element)][1:]   # less its first words
    return {"id": card.at.get("id"), "name": " ".join(x.text for x in card.all("slug")),
            "purpose": " ".join(x.text for x in card.all("sentence")), "a name only": "bare" in card.classes,
            "backlog": [x.text for x in of("Backlog hanging off it", "chip")], "requests": dated("Requests"),
            "records": [x.text for x in of("Decisions", "a")], "pairs": [_w5_pair(t) for t in of("Work", "thread")],
            "milestones": [(x.text, x.at.get("title"), " ".join(c for c in x.classes if c != "rung")) for x in of("Milestones", "rung")],
            "done": dated("Done"), "was": [x.text for x in of("Was", "chip")], "topics": links(topics), "views": links(card.all("xview"))}


def w5_cards(text) -> list:
    """The cards of a goals page, in its order, a second card of one node with the others: a card inside another is an entry of
    its own, and nothing of it is read as the outer one's."""
    found = []

    def look(element):
        found.extend([_w5_card(element)] if "goal" in element.classes else [])
        for x in element.inside:
            if isinstance(x, Element):
                look(x)
    look(ElementTree(text).top)
    return found


def w5_page_words(text) -> dict:
    """`words`, what a reader sees of a page, its style sheets and scripts left out, and `unread`, the paths of its list
    "Header not read"."""
    def seen(element):
        return "".join(x if isinstance(x, str) else "" if x.tag in ("style", "script") else f" {seen(x)} " for x in element.inside)
    top = ElementTree(text).top
    lists = [b for b in top.all("band") if [h.text for h in b.all("blab")] == ["Header not read"]]
    return {"words": " ".join(seen(top).split()), "unread": [a.text for b in lists for a in b.all("a")]}


def w5_page_run(project, argv, **how) -> dict:
    """One run of the goals generator in a project: what `w4_run` gives; `page`, the page it says it wrote, as a path from the
    folder that holds the project and its home, or None, with `before`, `at` and `after` as `written_by_run` gives them; the
    page's `cards`, and its `words` and `unread` (`w5_page_words`); and `boxes`, the count of its question boxes. BOUND: for a copy by `w4_copy` that folder has no home."""
    folder = project.tree.parent
    seen = written_by_run(folder, lambda: w4_run(project, argv, **how), lambda ran: wrote_path(ran["out"]))
    page = seen["page"]
    text = "" if page is None else _read(Path(page))
    return {**seen.pop("ran"), **seen, "page": page and os.path.relpath(os.path.realpath(page), os.path.realpath(folder)),
            "cards": w5_cards(text), "boxes": ShownPage(text).ids.count("qbox"), **w5_page_words(text)}


# What the page root holds before a run, and whether an earlier goals page is there. spec §3 has the words.
W5_STATES = {"no page root": False, "an empty page root": False, "an earlier page alone": True, "a full page root": False,
             "a full page root and an earlier page": True}
W5_FULL = tuple(W5_STATES)[3:]
W5_PAGE = f"tree/{PAGE_ROOT}/goals.html"
W5_HOME_PIECE = "explainers/goals.fragment.html"
W5_HOME_PAGE = "/".join(("world", "home", "explainers", "goals.html"))


W5_RUN_FIELDS = ("home", "wrote", "calls")      # what `w4_run` gives of any run beside its exit code and output
W5_PAGE_FIELDS = (*W5_RUN_FIELDS, "page", "before")     # and `w5_page_run` of a run that is to write a page


def _w5_unread(name, ran, fields) -> list:
    """The fields of the run `name` that were not read: without one, the clause that looks at it has nothing to refuse."""
    return [f"{name}: not read: {f}" for f in fields if f not in ran]


def _w5_wrote_faults(name, ran, page) -> list:
    """What is wrong with the run `name` of the generator as one that was to write `page`."""
    other = ran.get("page") not in (None, page)
    return _w5_unread(name, ran, W5_PAGE_FIELDS) + _run_faults(name, ran) + ([f"{name}: it wrote {ran['page']}, not {page}"] if other else []) + _page_age_faults(name, ran)


def _w5_build_faults(name, ran, nodes) -> list:
    """What is wrong with one build of the goals page in a page root: the clauses of done item G2, each naming the run."""
    if ran is None:
        return [f"{name}: not run"]
    said = []
    if (ran.get("before") is not None) != W5_STATES[name]:
        said.append("no earlier page was there" if W5_STATES[name] else "an earlier page was there")
    ids = [c["id"] for c in ran.get("cards", [])]
    for n in nodes:
        mine = [c["name"] for c in ran.get("cards", []) if c["id"] == f"goal-{n}"]
        said += [] if len(mine) == 1 else [f"{len(mine) or 'no'} card{'s' if mine else ''} for {n}"]
        said += [f"the card of {n} is named {x}" for x in mine if x != n]
    said += [f"a card for no node: {i}" for i in ids if i not in [f"goal-{n}" for n in nodes]]
    said += [] if ran.get("boxes") == 1 else [f"{ran.get('boxes')} question boxes"]
    return _w5_wrote_faults(name, ran, W5_PAGE) + [f"{name}: {x}" for x in said + _wrote_faults(ran, tree=False)]


def _w5_builds_faults(obs, states) -> list:
    nodes, runs = obs.get("nodes") or [], obs.get("runs", {})
    return ([] if nodes else ["no node was read"]) + [x for s in states for x in _w5_build_faults(s, runs.get(s), nodes)]


def w5_plain_rule(obs):
    """`w5-plain-builds` (G2): in the bare project, from each of the five starts, the plain command exits 0 and writes the page
    in the page root, with one card for each node, which has its name, and one question box, and nothing under the home."""
    return _w4_verdict(_w5_builds_faults(obs, W5_STATES), f"{len(obs.get('runs', {}))} runs: rc 0, {W5_PAGE} written, one card for each of "
                                                          f"{len(obs.get('nodes', []))} nodes, one question box")


def w5_small_rule(obs):
    """`w5-smallest-data-file` (G2): the same with the smallest data file and a full page root, and the cards are those built
    with no data file and a full page root. The data file is not committed, as the world's own text says."""
    said = _w5_builds_faults(obs, W5_FULL) + ([] if obs.get("data") == W5_MIN_DATA else ["no data file in the world"])
    for s in W5_FULL:
        cards, bare = (obs.get("runs", {}).get(s) or {}).get("cards", []), obs.get("bare", [])
        if cards != bare:
            said.append(f"{s}: not the cards built with no data file: " + _few([c["id"] for c in cards if c not in bare]))
    return _w4_verdict(said, f"{len(W5_FULL)} runs with the smallest data file: the same {len(obs.get('bare', []))} cards as with none")


def w5_print_out_rule(obs):
    """`w5-print-out` (G2): `--print-out` prints the path alone and writes nothing: the page root's page when the variable names
    it, the one under the home folder when it is unset. The plain run then writes that one, its fragment, and no more."""
    said = []
    for name, page in (("set", W5_PAGE), ("unset", W5_HOME_PAGE)):
        ran, want = obs.get(name) or {}, f"{obs.get('folder')}/{page}"
        out = (ran.get("out") or "").strip()
        said += _w5_unread(f"the variable {name}", ran, W5_RUN_FIELDS)
        said += _run_faults(f"the variable {name}", ran) + [f"the variable {name}: {x}" for x in (
            [] if out == want else [f"printed `{out[:200]}`, not `{want}`"]) + _wrote_faults(ran)]
    plain = obs.get("plain") or {}
    due, new = {W5_HOME_PIECE, "explainers/goals.html"}, [*plain.get("wrote", []), *plain.get("home", [])]
    said += _w5_wrote_faults("the plain run", plain, W5_HOME_PAGE)
    said += [f"the plain run: one more file: {x}" for x in new if x not in due]
    said += [f"the plain run: no new {x}" for x in sorted(due - set(plain.get("home", [])))]
    return _w4_verdict(said, f"{W5_PAGE} with the variable set; {W5_HOME_PAGE} with it unset, and the plain run wrote it")


# Each count a goals page states, by the words it is told with, and how the page words it.
W5_COUNTS = {"nodes": r"(\d+) nodes?\b", "a name only": r"(\d+) of them a name only", "documents": r"(\d+) documents, \d+ with a milestone spine",
             "with a spine": r"(\d+) with a milestone spine", "with no anchor": r"(\d+) more under docs/superpowers/specs"}
# A right header, as the worlds of this instrument write one. Their documents hold no other form that the generator reads.
W5_HEADER = re.compile(r"^> \*\*Anchor:\*\* `[a-z0-9-]+` — \*\*ADR:\*\* ", re.M)


def w5_world_counts(tree) -> dict:
    """What a world holds that a goals page counts or names, read from its files: `nodes`; `records`, the file names of its
    decision records; `documents`, its specs and plans with a right header in the first ten lines; `others`, the rest."""
    docs = [p for sub in ("specs", "plans") for p in sorted((tree / "docs/superpowers" / sub).glob("*.md"))]
    right = [p for p in docs if W5_HEADER.search("\n".join(_read(p).split("\n")[:10]))]
    return {"nodes": tree_nodes(_read(tree / FEATURES)),
            "records": sorted(p.name for p in (tree / "docs/adr").glob("[0-9][0-9][0-9][0-9]-*.md")),
            "documents": [str(p.relative_to(tree)) for p in right], "others": [str(p.relative_to(tree)) for p in docs if p not in right]}


def _w5_counts(obs, ran) -> dict:
    """The value each count of `W5_COUNTS` is to have on the page of `ran`: from the world's files, or from the cards shown."""
    cards = ran.get("cards", [])
    return dict(zip(W5_COUNTS, (len(obs.get("nodes", [])), sum(c["a name only"] for c in cards), len(obs.get("documents", [])),
                                sum(bool(c["milestones"]) for c in cards), len(set(obs.get("others", [])) - set(ran.get("unread", []))))))


def _w5_words_faults(obs, ran) -> list:
    """What one page says that the world does not hold: a count, a decision record, or the promise of a check."""
    words, held, said = ran.get("words", ""), obs.get("records", []), []
    for what, want in _w5_counts(obs, ran).items():
        found = re.findall(W5_COUNTS[what], words)
        said += [f"{n} {what}, not {want}" for n in found if int(n) != want] + ([] if found else [f"no count: {what}"])
    said += [f"a count of files: {x}" for x in re.findall(r"\d+ files?\b", words)]
    said += [f"no such record: ADR-{n}" for n in re.findall(r"ADR-(\d+)", words) if n not in [r[:4] for r in held]]
    said += [f"no such record: docs/adr/{x}" for x in re.findall(r"docs/adr/(\d[\w-]*(?:\.md)?)", words) if x not in held]
    said += ["Enforced by"] if "Enforced by" in words else []
    return said + [f"under `Header not read`, and read: {x}" for x in ran.get("unread", []) if x in obs.get("documents", [])]


def w5_words_rule(obs):
    """`w5-page-words` (G4): the page holds none of our words. Each count on it is the world's, it counts no files, each decision
    record it names has a file, it promises no check, and no header it lists as not read is one that is read. BOUND: how many
    nodes are a name only or have a spine is compared with the cards it shows, not with the world. Three wrong pages are MET:
    one that lists as not read a document with no header, or a document that does not exist, and one that says "716 review
    files": only a number with "files" right after it is a count of files."""
    runs = obs.get("runs", {})
    said = _w5_unread("the world", obs, ("nodes", "documents", "others", "records")) + ([] if runs else ["no page was read"])
    for name, ran in runs.items():
        said += _w5_unread(name, ran, ("cards", "words", "unread")) + _w5_wrote_faults(name, ran, W5_PAGE)
        said += [f"{name}: {x}" for x in _w5_words_faults(obs, ran)]
    counts = ", ".join(f"{n} {what}" for ran in [*runs.values()][:1] for what, n in _w5_counts(obs, ran).items())
    return _w4_verdict(said, f"{len(runs)} pages: {counts}, as counted in the world; no file count, no record without a file, no "
                             "promise of a check")


def _w5_builds(project, states) -> dict:
    """The plain command run in the project once for each state of `states`, in order. The earlier page of a state that has
    one is the page that the run before it wrote: so such a state follows one that has none."""
    return {s: w5_page_run(project, [GOALS_GEN]) for s in states}


def w5_bare_runs(ctx) -> dict:
    """The five runs in bare projects, made once a run of this instrument, and what such a project holds."""
    def build():
        absent, empty, alone, *_ = W5_STATES
        one, two, three = (wave5_world(ctx, f"w5-{root}", root=root) for root in ("absent", "empty", "full"))
        return {**w5_world_counts(one.tree),
                "runs": {**_w5_builds(one, (absent, alone)), **_w5_builds(two, (empty,)), **_w5_builds(three, W5_FULL)}}
    if "w5-bare" not in ctx.cache:
        ctx.cache["w5-bare"] = attempt(build)
    return need(ctx.cache["w5-bare"])


def fetch_w5_small(ctx):
    p = wave5_world(ctx, "w5-small", data="min", root="full")
    return {"nodes": tree_nodes(_read(p.tree / FEATURES)), "runs": _w5_builds(p, W5_FULL), "data": _read(p.tree / DATA_FILE),
            "bare": w5_bare_runs(ctx)["runs"][W5_FULL[0]]["cards"]}


def fetch_w5_print_out(ctx):
    p = wave5_world(ctx, "w5-print-out")
    return {"folder": str(p.tree.parent), "set": w4_run(p, [GOALS_GEN, "--print-out"]),
            "unset": w4_run(p, [GOALS_GEN, "--print-out"], root=None), "plain": w5_page_run(p, [GOALS_GEN], root=None)}


WAVE5_TARGETS: list[Target] = [
    Target("w5-closure", lambda ctx: fetch_closure_of(WAVE5_SUBSET, ctx), w5_closure_rule),
    Target("w5-plain-builds", w5_bare_runs, w5_plain_rule),
    Target("w5-smallest-data-file", fetch_w5_small, w5_small_rule),
    Target("w5-print-out", fetch_w5_print_out, w5_print_out_rule),
    Target("w5-page-words", w5_bare_runs, w5_words_rule),
]
# W5-2's `--require` list, the ONE place it is written: ci.yml's step is compared with it (`pin_red`). A target outside it
# that reads MET exits 1 (the ratchet), so the task that turns one moves it here.
WAVE5_REQUIRED = ("w5-closure", "w5-plain-builds", "w5-smallest-data-file", "w5-print-out", "w5-page-words")
W5_2 = "python3 scripts/check-explain-waves.py --wave 5 --run --require " + ",".join(WAVE5_REQUIRED)


WAVES: dict[int, Wave] = {
    1: Wave(SUBSET, tuple(TARGETS), functools.partial(wave_tree, 1), _accept_wave1),
    2: Wave(WAVE2, tuple(WAVE2_TARGETS), functools.partial(wave_tree, 2), _accept_wave2),
    3: Wave(WAVE3, tuple(WAVE3_TARGETS), functools.partial(wave_tree, 3), _accept_wave3),
    4: Wave(WAVE4_SUBSET, tuple(WAVE4_TARGETS), functools.partial(wave_tree, 4),
            functools.partial(no_acceptance_run, 4)),
    5: Wave(WAVE5_SUBSET, tuple(WAVE5_TARGETS), functools.partial(wave_tree, 5), functools.partial(no_acceptance_run, 5)),
}


# ---------------------------------------------------------------------------------------------------------- self-test

# What every stand-in server's source carries in place of its `# SUITE LIFELINE` line (backlog #1023 r1 CL-1), its port
# the suite's own `Lifeline`'s. The daemon connects itself, so one that comes up after its suite died is refused and dies.
SUITE_LIFE = '''
def end_with_the_suite(*own):
    """This process ends when the suite that wrote it does, or when a case cuts a lifeline in `own`."""
    import selectors, socket, threading
    life = selectors.DefaultSelector()
    for end in (socket.create_connection(("127.0.0.1", SUITE_PORT)), *own):
        life.register(end, selectors.EVENT_READ)
    threading.Thread(target=lambda: (life.select(), os._exit(0)), daemon=True).start()
'''


@functools.cache
def suite_lifeline() -> int:
    """The port of the one `Lifeline` this whole process holds until it ends, however it ends. BOUND: the suite never
    forks its own process (it only starts programs through `subprocess`), so a change that does must give the child a
    lifeline of its own (backlog #1023 r2 CX-2)."""
    line = Lifeline()
    line.keep()
    return line.port


def standin(source: str) -> str:
    """The one way a stand-in server's `source` becomes a file: with the suite's lifeline in it. A case that writes the
    source without this gets a server that cannot start (`end_with_the_suite` is no name), never one that leaks."""
    return _with_lifeline(source, suite_lifeline())


def _with_lifeline(source: str, port: int) -> str:
    head, mark, tail = source.partition("\n# SUITE LIFELINE\n")
    if not mark:
        raise ValueError("a stand-in server's source has no `# SUITE LIFELINE` line")
    return head + SUITE_LIFE.replace("SUITE_PORT", str(port)) + tail


# What `precompiled` puts in a server file's place. The server starts its daemon with `os.fork()`, so the daemon takes the
# suite's lifeline as it is forked; one whose suite is gone ends at once (an error in this hook would be ignored).
PRECOMPILED = '''#!/usr/bin/env python3
import marshal, os, pathlib
# SUITE LIFELINE
def follow_the_suite():
    try:
        end_with_the_suite()
    except OSError:
        os._exit(0)
os.register_at_fork(after_in_child=follow_the_suite)
exec(marshal.loads(pathlib.Path(COMPILED).read_bytes()), globals())
'''


def precompiled(server: Path, code: Path, port=None) -> None:
    """Replace the program `server` by one that runs the same code, compiled once, here, into the file `code`: Python
    keeps no compiled copy of the file it is started with, so each start compiled over 11,900 lines (backlog #1107).
    The code runs as `__main__`, with the same `__file__`, arguments and names."""
    code.write_bytes(marshal.dumps(compile(server.read_text(), str(server), "exec", dont_inherit=True)))
    server.write_text(_with_lifeline(PRECOMPILED, port or suite_lifeline()).replace("COMPILED", repr(str(code))))


# The stand-in server the fetch cases run (plan Task 1: "a fixture source tree whose scripts/explainer-serve.py is a
# small stand-in the suite writes"). It behaves as the wave-1 server is planned to: it reads the registration at
# start, refuses a bad one, and answers the three Refresh states. Its `TODAY = True` variant answers as today's
# server does (no registration read, the four keys, a 500), so each fetch is driven at two observations.
STANDIN_SERVER = r'''#!/usr/bin/env python3
"""The stand-in server.

    python3 scripts/explainer-serve.py --self-test  # 2 cases
"""
import json, os, pathlib, signal, socket, sys, time    # http.server and subprocess where used: each start pays them
TREE = pathlib.Path(__file__).resolve().parent.parent
PORT = int(os.environ.get("EXPLAINER_SERVE_PORT") or 0)
PID = TREE / f".standin-{PORT}.pid"
TODAY = False
# SUITE LIFELINE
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
    import http.server, subprocess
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
    fd = os.environ.get("STANDIN_LIFE_FD")
    end_with_the_suite(*([socket.socket(fileno=int(fd))] if fd else []))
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
import subprocess
# Backlog #1023: a case's `Lifeline`, connected before the fork and inherited, so the server ends when the case does.
life = [socket.create_connection(("127.0.0.1", int(os.environ[k]))) for k in ("STANDIN_LIFELINE",) if k in os.environ]
p = subprocess.Popen([sys.executable, __file__, "--serve"], start_new_session=True, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, pass_fds=[s.fileno() for s in life],
                     env={**os.environ, "STANDIN_TABLE": json.dumps(table),
                          "STANDIN_LIFE_FD": "".join(str(s.fileno()) for s in life)})


def claim():
    """The real server's claim, from the parent side, in its format: {pid, token, stamp}, O_EXCL, 0600. Stamped once
    the server answers: a framework Python re-execs itself, so the argv `ps` reports settles only then."""
    path = os.environ.get("EXPLAINER_SERVE_CLAIM")
    if not path:
        return
    try:
        r = subprocess.run(["ps", "-o", "lstart=,args=", "-p", str(p.pid)], capture_output=True, text=True, timeout=5)
        stamp = r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        stamp = ""
    if not stamp:
        p.kill()
        p.wait()
        print(f"FAIL: forked pid {p.pid} but could not claim it in {path} (ps could not stamp it); reaped it. "
              "NOT RUNNING.", file=sys.stderr)
        sys.exit(1)
    import secrets
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as fh:
        fh.write(json.dumps({"pid": p.pid, "token": secrets.token_hex(16), "stamp": stamp}) + "\n")


PID.write_text(str(p.pid))
for _ in range(500):
    if up():
        claim()
        print(f"serving {TREE} on http://127.0.0.1:{PORT}  (pid {p.pid})")
        sys.exit(0)
    time.sleep(0.01)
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

PIN_FORM = ("the pin reads only a single-line, unquoted `run:` value with no trailing comment, in any job (not a "
            "quoted value, not a `run: |` block, not `run: <cmd> # note`)")
BLOCK_KEY = re.compile(r"[^\s#][^:#]*: *[|>][0-9+-]*(?: +#.*)?")


def step_runs(workflow: str) -> list:
    """The command of every step's single-line `run:` in a workflow's text (`run: <cmd>` or `- run: <cmd>`), in
    order. A commented-out line is no step, so a command kept only in a comment is not here (r1 Codex L, Claude L1);
    nor is a line inside a block scalar (any `key: |` or `key: >`, `run:` included), which is text (r2 Codex L).
    A line reader, not a YAML parser, and it FAILS OPEN: it guards against
    deleting or commenting out the step, not against a reshaped workflow. Measured false greens (Phase 6 review
    2026-12-18, backlog #1005): the step in any job counts, not only `verify`; a matrix entry; a block scalar
    whose indicator has trailing spaces or another form `BLOCK_KEY` misses; a `run:` line inside a multi-line
    quoted or flow value; a step with `if: false`. The ONE form it reads is a single-line, unquoted `run:` value
    with no trailing comment; a quoted value or a trailing `# comment` makes it red (a false red), and `pin_red`
    says so."""
    runs, block = [], None
    for line in workflow.splitlines():
        indent = len(line) - len(line.lstrip(" "))
        if block is not None and (not line.strip() or indent > block):
            continue                       # a line of a block scalar: text, never a step
        block = None
        s = line.strip()
        s = s[2:].lstrip() if s.startswith("- ") else s
        if BLOCK_KEY.fullmatch(s):
            block = len(line) - len(s)     # the key's own column: deeper lines are the scalar's text
            continue
        if s.startswith("run: "):
            runs.append(s[len("run: "):].strip())
    return runs


def pin_red(workflow: str, cmd: str):
    """None when a step of `workflow` runs `cmd`; else the red message, which names the one form the pin reads."""
    if cmd in step_runs(workflow):
        return None
    return f"no step runs `{cmd}`: {PIN_FORM} — write the step as `run: {cmd}`"


def step_excused(workflow: str, cmd: str) -> list:
    """The keys that would let a step's failure pass, `if` or `continue-on-error`, among the own keys of any step that
    runs `cmd`: those in its `run:`'s column, from its `- ` line to the next lesser indent. A line reader with
    `step_runs`'s BOUND (backlog #1005): a quoted key, or either key on the JOB, is not seen."""
    lines, found = workflow.splitlines(), []
    column = lambda ln: len(ln) - len(re.sub(r"^ *(?:- +)?", "", ln))  # noqa: E731
    for i, ln in enumerate(lines):
        if ln[column(ln):].rstrip() != f"run: {cmd}":
            continue
        at = column(ln)
        first = next((j for j in range(i, -1, -1) if lines[j].lstrip().startswith("- ") and column(lines[j]) == at), i)
        for j in range(first, len(lines)):
            if j > first and lines[j].strip() and len(lines[j]) - len(lines[j].lstrip()) < at:
                break
            key = re.match(r"(if|continue-on-error) *:", lines[j][at:]) if column(lines[j]) == at else None
            found += [key[1]] if key else []
    return found


# How long a part may run before it is cut. The slowest part cannot need more work than the whole suite did in ONE process:
# 61 s on a CI runner (4 CPUs, 2026-12-28), where `check-selftest-counts.py --jobs 4` runs three more suites beside it. 600 s
# is about ten times that, and the most `check-plan-code.py` ever waits for a suite.
SELF_TEST_PART_TIMEOUT_S = 600


def _part_argv(part: str) -> list:
    return [sys.executable, str(Path(__file__).resolve()), "--self-test", "--part", part]


def _self_test(part=None, child=None) -> int:
    """The suite, inside `fixture_git.isolated()`: it builds git repositories (backlog #373). `part` None is the whole of
    it, every part of `_suite_parts` at once; else that one, which reports to `child` when a whole run started it."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body(part, child)


def _self_test_body(part, child) -> int:
    return _self_test_whole() if part is None else _self_test_part(part, child)


def _self_test_whole(parts=None, argv_for=_part_argv, deadline_s=SELF_TEST_PART_TIMEOUT_S, declared=None) -> int:
    """Every part at once, each in a process of its own (`suite_parts.run_parts`, backlog #1107), so the suite takes as
    long as its slowest part. Each red case is printed here, once, as it arrives. What makes the run no full run is said
    as CANNOT RUN: a part whose result cannot be used (it crashed or was cut), two cases of one name, a number of cases
    that is not `declared` (the docstring's, whether or not the parts gave a total of their own). Then the exit is 2, or 1
    when a case was red. The last line counts each such problem, and each case NOT RUN, as a case that did not pass, so
    it never reads as a full pass. The parts' temp folders are all inside one, `run`, which this removes when they have
    ended. Its name holds spaces, so a case that cuts a path of its own at one is red on every machine (backlog #1142).

    BOUND: no process is looked for. One that a killed part had started in a session of its own can outlive it when it
    holds no lifeline: which do is said at `Lifeline`. A whole run that is itself SIGKILLed removes nothing."""
    import suite_parts
    ok = fail = 0
    names, problems = set(), []

    def problem(why):
        problems.append(why)
        print(f"CANNOT RUN — {why}")

    def record(name, passed, detail):
        nonlocal ok, fail
        if passed:
            ok += 1
        else:
            fail += 1
            print(f"[FAIL] {name}: {detail}")
        if name in names:
            problem(f"two cases have the name {name!r}, so one may stand in the place of another")
        names.add(name)

    run = Path(tempfile.mkdtemp(prefix="waves with a space-")).resolve()
    try:
        outcome = suite_parts.run_parts(tuple(parts or _suite_parts()), argv_for, record, deadline_s=deadline_s,
                                        env={**os.environ, "TMPDIR": str(run)})
    finally:
        shutil.rmtree(run, ignore_errors=True)
    declared, there = _declared_cases() if declared is None else declared, ok + fail + outcome.not_run
    if there != declared and not outcome.problems:
        problem(f"the parts hold {there} case(s), and {declared} are declared")
    count = len(problems) + len(outcome.problems)
    if outcome.not_run:
        print(f"{outcome.not_run} cases NOT RUN")
    print(f"{ok}/{ok + fail + outcome.not_run + count} self-test cases passed")
    rc = _fixture_git().suite_rc(ok, ok + fail, outcome.not_run)
    return 2 if count and rc != 1 else rc


class PortBlock:
    """The ports one process of this suite hands out, in the place of `ephemeral_port`: no other process of any copy of the
    suite hands out one of them. `free_port` lets a port go before its server binds it, so two parts asking the kernel
    could be told the same one. The block's first port is bound for as long as this object lives, which is what keeps the
    block: a second process cannot bind it, and the kernel lets it go when this one ends, however it ends.

    The range is below what Linux (32768 up) and macOS (49152 up) hand out themselves, and does not hold 7391. A block is
    over twice the 151 ports that the part asking for most was given (2026-12-28): a port whose server closed last stays
    unusable for up to a minute. 30 blocks: five whole runs at once, since one can hold 6 (its four parts' and the two of
    `_harness_cases`).
    BOUND: a program that is not this suite can still take a port between its release and its use."""
    FIRST, END, SIZE = 20000, 32000, 400

    def __init__(self, start=None):
        blocks = (self.END - self.FIRST) // self.SIZE
        for n in range(blocks):
            first = self.FIRST + ((os.getpid() if start is None else start) + n) % blocks * self.SIZE
            self.lock = socket.socket()
            try:
                self.lock.bind(("127.0.0.1", first))
            except OSError:
                self.lock.close()
                continue
            self.ports = itertools.cycle(range(first + 1, first + self.SIZE))
            return
        raise NotRun(f"every block of ports from {self.FIRST} to {self.END} is taken")

    def __call__(self) -> int:
        """The next port of the block that can be bound: each comes round again only after all the others."""
        for port in itertools.islice(self.ports, self.SIZE):
            with socket.socket() as s, contextlib.suppress(OSError):
                s.bind(("127.0.0.1", port))
                return port
        raise NotRun("no port of this process's block can be bound")


def _declared_cases() -> int:
    """How many cases the docstring says the whole suite has."""
    return int(re.search(r"--self-test  # (\d+) cases", __doc__)[1])


def _raised(exc: BaseException) -> str:
    """A case that RAISED, as the text its `[FAIL]` line carries (backlog #798). `fixture_git.raised` cuts the
    message and breaks up a `": got "` inside it, so `check-plan-code.parse_fail_names`, which reads the case
    name up to the LAST `": got "`, still reads THIS case's name whatever the message says."""
    return _fixture_git().raised(exc)


def _unparsed(value) -> str:
    """`repr(value)` with the got-delimiter broken up, as `fixture_git.raised` breaks it, so a `[FAIL]` line's LAST
    `": got "` is the runner's own and `check-plan-code.parse_fail_names` reads exactly the case's name."""
    return repr(value).replace(": got", ":got")


def _stand_page(summary3="Third summary.", members=(1, 2), edge_row=1) -> str:
    """A stand-in backlog page in the generator's markup: two group rows, one rest row, one dependency edge."""
    row = lambda n, s, dep="": (f'<tr class="r"><td class="mono"><a href="#i{n}">#{n}</a><span class="dot"></span></td>'  # noqa: E731
                                f'<td>{s}{dep}</td><td class="gate">g</td></tr>')
    rows = {1: row(1, "First summary.", '<span class="dep d-live">survives it</span>'), 2: row(2, "Second summary."),
            3: row(3, summary3)}
    grp = lambda gi, title, ms: (f'<section class="grp"><div class="grphead"><span class="gn">{gi}</span><h3>{title}</h3>'  # noqa: E731
                                 f'<span class="cnt">{len(ms)}</span></div><p class="framing">f <a href="#i9">#9</a></p>'
                                 f'<table class="glist"><tbody>{"".join(rows[m] for m in ms)}</tbody></table></section>')
    return (grp(1, "An invented group", members) + grp(2, "The rest", (3,))
            + f'<pre class="mermaid">invented_root --&gt;|survives it| item{edge_row}</pre>')


def _wave2_cases(case):
    """Plan Task 6's behaviours 1-6, over stand-in inputs: each rule at a met and a not-met observation."""
    met = _met
    gap = f"{WAVE2}: gap: scripts/check-features.py — the package's own text reaches it, and its declaration omits it"
    case("w2-closure: rc 0 with `0 gaps` is MET; today's rc 1 with the check-features gap is NOT MET, and a REFUSED: "
         "line under rc 0 is NOT MET",
         lambda: (met(wave2_closed_rule, {"rc": 0, "lines": ["0 gaps"]}, {"rc": 1, "lines": [gap, "1 gaps"]}),
                  wave2_closed_rule({"rc": 0, "lines": ["REFUSED: an invented refusal", "0 gaps"]})[0]),
         ((True, False), False))
    case("w2-closure, called directly: the rule judges the observation it is GIVEN — rc 0 with `0 gaps` is MET, the "
         "check-features gap under rc 0 is NOT MET",
         lambda: (wave2_closed_rule({"rc": 0, "lines": ["0 gaps"]})[0],
                  wave2_closed_rule({"rc": 0, "lines": [gap, "1 gaps"]})[0]), (True, False))
    tb = "Traceback (most recent call last):\n  File \"x\"\nFileNotFoundError: [Errno 2] No such file: 'scripts/check-features.py'"
    refusal = f"REFUSED: {BACKLOG} is missing — start one from {TEMPLATE}"
    case("w2-no-backlog-refusal: the named rc and one line naming both paths is MET; a traceback (alone, or beside the "
         "refusal under the named rc), a refusal naming the path but not the template, another rc, and a deleted "
         "refusal (rc 0) are each NOT MET; cut E is named",
         lambda: (no_backlog_rule({"rc": REFUSED_NO_BACKLOG, "out": refusal})[0],
                  [no_backlog_rule(o)[0] for o in (
                      {"rc": 1, "out": "Traceback (most recent call last):\nFileNotFoundError: docs/backlog.md"},
                      {"rc": REFUSED_NO_BACKLOG, "out": f"REFUSED: {BACKLOG} is missing"},
                      {"rc": 1, "out": refusal}, {"rc": 0, "out": "wrote x.html"},
                      {"rc": REFUSED_NO_BACKLOG, "out": "Traceback (most recent call last):\n" + refusal})],
                  no_backlog_rule({"rc": 1, "out": tb})), (True, [False] * 5, (False, f"rc 1 — {CUT_E}")))
    this_run = {"before": None, "at": 10, "after": ("its digest", 20)}      # a page the run wrote, where there was none
    case("w2-page-under-project-root: a page inside the root with nothing at <HOME>/explainers is MET; the old default "
         "destination (DEFAULT_OUT restored) is NOT MET; a page outside the root is NOT MET; a page inside it while "
         "<HOME>/explainers/backlog-table.html is also written is NOT MET; cut E is named",
         lambda: (under_root_rule({"rc": 0, "out": "wrote /w/t/docs/explainers/backlog-table.html", "root": "/w/t/docs/explainers",
                                   **this_run, "page": "/w/t/docs/explainers/backlog-table.html", "made": True, "home_page": False})[0],
                  under_root_rule({"rc": 0, "out": "", "root": "/w/t/docs/explainers", **this_run,
                                   "page": "/w/h/explainers/backlog-table.html", "made": True, "home_page": True})[0],
                  under_root_rule({"rc": 0, "out": "", "root": "/w/t/docs/explainers", "page": "/w/t/docs/x.html",
                                   **this_run, "made": True, "home_page": False})[0],
                  under_root_rule({"rc": 1, "out": tb, "root": "/r", "page": None, "made": False, "home_page": False,
                                   **this_run, "after": None})[1],
                  under_root_rule({"rc": 0, "out": "", "root": "/w/t/docs/explainers", **this_run,
                                   "page": "/w/t/docs/explainers/backlog-table.html", "made": True, "home_page": True})[0]),
         (True, False, False, f"rc 1 — {CUT_E}", False))
    case("r1 CX-3: w2-page-under-project-root — a page named inside the root with NO file at it is NOT MET, said; the "
         "same page with its file is MET",
         lambda: [under_root_rule({"rc": 0, "out": "", "root": "/w/t/docs/explainers", "made": made, "home_page": False,
                                   **this_run, "after": this_run["after"] if made else None,
                                   "page": "/w/t/docs/explainers/backlog-table.html"}) for made in (False, True)],
         [(False, "rc 0, page /w/t/docs/explainers/backlog-table.html inside the page root, and no file is at it"),
          (True, "rc 0, page /w/t/docs/explainers/backlog-table.html inside the page root")])

    def under_root_fetched(*ends):
        """The verdict on the target's own fetch. With no `ends`, this repository's generator runs in a folder whose name
        holds single spaces, and two spaces and a bracket. Each pair of `ends` is a run of a stand-in that leaves an old
        page where the page belongs, writes its own at that path with the first text added, and adds the second to its line."""
        with tempfile.TemporaryDirectory(prefix="w2-under-") as td:
            at = Path(td) / ("plain" if ends else "one two  (b) x")
            src = _commit(_map_files(at / "src"))
            if not ends:
                return under_root_rule(fetch_under_root(Ctx(src, at)))[0]
            met = []
            for more, note in ends:
                (src / GENERATOR).write_text(
                    "import os, pathlib\nold = pathlib.Path(os.environ['EXPLAINER_SERVE_ROOT'], 'backlog-table.html')\n"
                    f"new = pathlib.Path(str(old) + {more!r})\nfor p in (old, new):\n    os.makedirs(p.parent, exist_ok=True)\n"
                    f"    p.write_text('a page')\nprint('wrote ' + str(new) + {note!r})\n", encoding="utf-8")
                met.append(under_root_rule(fetch_under_root(Ctx(src, Path(tempfile.mkdtemp(dir=at)))))[0])
            return met
    case("backlog #1142: the fetch of w2-page-under-project-root reads the page's path whole: MET for our own generator in a "
         "folder whose name holds spaces and a bracket", under_root_fetched, True)
    case("backlog #1142: a page written outside the page root is NOT MET when its path goes on, after two spaces and a bracket, "
         "from that of an old page inside it, with a note on the line and without one",
         lambda: under_root_fetched(("", "  (40 rows)"), ("  (b/../../out.html", "  (40 rows)"), ("  (b/../../out.html", "")),
         [True, False, False])

    def under_root_again(*runs):
        """(MET, the age faults named) of the target's own fetch, once for each of `runs`: whether the stand-in writes its
        page or only prints the line, and the time of an earlier page at that path, in seconds from now; None is no page."""
        with tempfile.TemporaryDirectory(prefix="w2-again-") as td:
            src, got = _commit(_map_files(Path(td) / "src")), []
            for writes, age in runs:
                (src / GENERATOR).write_text(
                    "import os, pathlib\np = pathlib.Path(os.environ['EXPLAINER_SERVE_ROOT'], 'backlog-table.html')\n"
                    + ("p.parent.mkdir(parents=True, exist_ok=True)\np.write_text('a page')\n" if writes else "")
                    + "print('wrote ' + str(p) + '  (40 rows)')\n", encoding="utf-8")

                def earlier(tree, age=age):
                    if age is not None:
                        p = tree / PAGE_ROOT / f"{PAGE_SLUG}.html"
                        p.parent.mkdir(parents=True)
                        p.write_text("a page", encoding="utf-8")
                        os.utime(p, (time.time() + age,) * 2)
                ok, text = under_root_rule(fetch_under_root(Ctx(src, Path(tempfile.mkdtemp(dir=td))), begin=earlier))
                got.append((ok, text.partition(" page root, ")[2]))
            return got
    case("backlog #1150: an earlier page at the path, and a generator that only prints its line, is NOT MET and says so: a page "
         "of a moment ago, one whose time was set back, and one dated after the run",
         lambda: under_root_again((False, 0), (False, -86400), (False, 86400)),
         [(False, "the generator: this run did not write the page")] * 3)
    case("backlog #1150: a generator that writes its page is MET, with no page there before and with the same page there already",
         lambda: under_root_again((True, None), (True, 0), (True, 86400)), [(True, "")] * 3)

    def page(rows, extra=""):
        return "".join(f'<tr id="i{n}"><td>Kestrel item {n}</td></tr>' for n in rows) + extra
    own_a, own_b = {n: f"Kestrel item {n}" for n in (1, 2)}, {n: f"Kestrel item {n}" for n in (3, 4)}
    good = {"planted": list(CONTENT_KEYS), "pages": [{"rc": 0, "out": "", "html": page((1, 2)), "own": own_a},
                                                {"rc": 0, "out": "", "html": page((3, 4)), "own": own_b}]}

    def varied(i, **kw):
        pages = [dict(p) for p in good["pages"]]
        pages[i].update(kw)
        return {**good, "pages": pages}
    case("w2-no-foreign-content: own rows only, no marker, different row sets is MET; a planted marker (the "
         "repository's literals shipped), a generator that renders no rows, a missing title, and two equal row sets "
         "are each NOT MET; cut E is named",
         lambda: (foreign_rule(good)[0],
                  [foreign_rule(o)[0] for o in (
                      varied(0, html=page((1, 2), f"<p>x {W2_MARK}SUMMARIES</p>")), varied(1, html="<p></p>"),
                      varied(0, html=page((1, 2)).replace("Kestrel item 2", "x")),
                      {**good, "pages": [{"rc": 0, "out": "", "html": page((1, 2)), "own": {}},
                                         {"rc": 0, "out": "", "html": page((1, 2)), "own": {}}]})],
                  foreign_rule(varied(0, rc=1, out=tb, html=None))[1]),
         (True, [False] * 4, f"rc 1 — {CUT_E}"))
    sent = {"gen": (0, "wrote x"), "qbox": True, "posts": [{"url": "http://127.0.0.1:1/_rev", "method": "GET"},
                                                         {"url": "http://127.0.0.1:1/questions", "method": "POST"}],
            "sentnote": "✓ Sent", "marker_in_questions": True}
    case("w2-tray-on-first-page: qbox, a POST to /questions, ✓ Sent and the marker is MET; no qbox (the seed remedy "
         "dropped), only the page's polls (a send that returns early), #sentnote unchanged (the script removed), the "
         "marker absent, and a generator that wrote no page are each NOT MET",
         lambda: (tray_rule(sent)[0],
                  [tray_rule({**sent, **kw})[0] for kw in (
                      {"qbox": False}, {"posts": [{"url": "http://127.0.0.1:1/_stale", "method": "POST"},
                                                  {"url": "http://127.0.0.1:1/_rev", "method": "GET"}]},
                      {"sentnote": ""}, {"marker_in_questions": False}, {"gen": (1, tb)})],
                  CUT_E in tray_rule({**sent, "gen": (1, tb)})[1]),
         (True, [False] * 5, True))
    tray_ctx = Ctx(REPO, Path(tempfile.gettempdir()))
    qbox_page = ((0, "wrote x"), '<div id="qbox"></div>')
    no_node = functools.partial(fetch_tray, node=lambda _n: None, first_page=qbox_page)
    no_jsdom = functools.partial(fetch_tray, node=lambda _n: "/bin/node", jsdom=lambda _s: False, first_page=qbox_page)

    def tray_required(fetch):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = run(["--require", "t"], REPO, [Target("t", fetch, tray_rule)])
        return rc, out.getvalue().startswith("NOT RUN: t — ")
    case("behaviour 6: w2-tray-on-first-page with no Node, or with no jsdom, is NotRun naming what is missing, and "
         "--require makes it rc 2",
         lambda: [(type(e).__name__, str(e).split(" ")[0], tray_required(f))
                  for f in (no_node, no_jsdom) for e in [_raised_by(lambda: f(tray_ctx))]],
         [("NotRun", "node", (2, True)), ("NotRun", "jsdom", (2, True))])
    named4 = "NOT RUN: a case — no project backlog\n1 cases NOT RUN\n3/3 self-test cases passed"
    case("w2-suites-fresh: rc 0 and an rc 4 naming its NOT RUN cases are MET; rc 4 without the names, a count that "
         "disagrees, another rc (a real-backlog read failing in the world), and no suite at all are each NOT MET",
         lambda: (suites_fresh_rule({"suites": {"a.py": (0, "2/2"), "b.py": (4, named4)}})[0],
                  [suites_fresh_rule({"suites": s})[0] for s in (
                      {"b.py": (4, "3/3 self-test cases passed")},
                      {"b.py": (4, named4.replace("1 cases", "2 cases"))}, {"c.py": (1, "[FAIL] a")}, {})]),
         (True, [False] * 4))
    # explain wave 2 Task 13 behaviours 3-4: the generator's main RUN cases and its layout card case RUN in the world —
    # a rc 4 that names them NOT RUN, or a page that drops one, is NOT MET; every one `ok` with others NOT RUN is MET.
    gen = "scripts/gen-backlog-page.py"
    ran_all = "".join(f"  ok     {n}\n" for n in MUST_RUN[gen]) + named4
    skipped = ran_all.replace(f"  ok     {MUST_RUN[gen][0]}\n", "").replace(
        "NOT RUN: a case — ", f"NOT RUN: {MUST_RUN[gen][0]} — x\nNOT RUN: a case — ").replace("1 cases", "2 cases")
    case("explain wave 2 Task 13 behaviours 3-4: w2-suites-fresh needs gen-backlog-page's main RUN and layout card "
         "cases to RUN in the world — all `ok` is MET; one of them NOT RUN, or one absent, is NOT MET, naming it",
         lambda: (suites_fresh_rule({"suites": {gen: (4, ran_all)}})[0],
                  [(r[0], MUST_RUN[gen][0] in r[1]) for r in (
                      suites_fresh_rule({"suites": {gen: (4, skipped)}}),
                      suites_fresh_rule({"suites": {gen: (4, ran_all.replace(f"  ok     {MUST_RUN[gen][0]}\n", ""))}}))]),
         (True, [(False, True), (False, True)]))
    base = page_facts(_stand_page())
    case("page_facts reads a stand-in page: each row's summary, each group with its members in order (framing links "
         "are not members), and the edge",
         lambda: (base.summaries, base.groups, base.edges),
         ({1: "First summary.", 2: "Second summary.", 3: "Third summary."},
          {"An invented group": (1, 2), "The rest": (3,)}, frozenset({(1, "invented_root", "survives it")})))
    swallow = ('<tr><td class="mono"><a href="#i36">#36</a></td><td class="what">A found row.</td><td class="why">w</td>'
               '</tr><tr class="r"><td class="mono"><a href="#i37">#37</a><span class="dot"></span></td><td>Next row.</td>'
               '<td class="gate">g</td></tr>')
    case("page_facts reads a found-during-testing row (a `what` cell) and the row after it: one row's match never runs "
         "into the next and swallows it",
         lambda: page_facts(swallow).summaries, {36: "A found row.", 37: "Next row."})
    case("behaviour 4: two pages differing in one summary, one member and one edge report three differences; equal "
         "pages report none",
         lambda: (len(facts_diff(base, page_facts(_stand_page(summary3="Changed.", members=(1,), edge_row=2)))),
                  facts_diff(base, page_facts(_stand_page()))), (3, []))
    changed = page_facts(_stand_page(summary3="Changed.", members=(1,), edge_row=2))
    case("behaviour 4, the changed page on the FIRST side: against the stand-in it reports the three differences, "
         "against itself none",
         lambda: (facts_diff(changed, base), facts_diff(changed, changed)),
         (["2 summaries differ (#2 first)", "1 groups differ ('An invented group' first)", "2 edges differ"], []))
    ran = (0, "wrote x")
    home = {"before_run": ran, "after_run": ran, "before": base, "after": page_facts(_stand_page())}
    case("w2-home-page-unchanged: equal non-empty facts are MET; behaviour 5: both pages read from an empty loader, "
         "one group dropped from the data, and a side that wrote no page are each NOT MET",
         lambda: (home_unchanged_rule(home)[0],
                  [home_unchanged_rule({**home, **kw})[0] for kw in (
                      {"before": page_facts(""), "after": page_facts("")},
                      {"after": page_facts(_stand_page().split('<section class="grp">', 2)[0]
                                           + '<section class="grp">' + _stand_page().split('<section class="grp">', 2)[2])},
                      {"after_run": (1, "REFUSED: x")})]),
         (True, [False] * 3))
    case("behaviour 3: w2-home-page-unchanged in a tree without the base commit is NotRun naming it, never MET",
         lambda: (lambda e: (type(e).__name__, BASE_COMMIT in str(e)))(
             _raised_by(lambda: fetch_home_unchanged(tray_ctx, present=lambda _s: False))), ("NotRun", True))

    def home_asks_own_src():
        asked, elsewhere = [], Ctx(Path(tempfile.gettempdir()) / "w2-no-such-src", Path(tempfile.gettempdir()))
        e = _raised_by(lambda: fetch_home_unchanged(elsewhere, present=lambda s: asked.append(s) or False))
        return type(e).__name__, asked == [elsewhere.src]
    case("behaviour 3: fetch_home_unchanged asks the `present` it is given about the given ctx's OWN source tree, and "
         "its no is NotRun before anything is archived",
         home_asks_own_src, ("NotRun", True))
    refused = planted_refused_rule("x")
    pr = {"control": (0, "ok"), "planted": (1, f"REFUSED: `{W2_EPIC}` is no node"), "name": W2_EPIC,
          "where": [BACKLOG]}
    case("the planted-refusal guards (epic, G3, group claims): a clean control and a refusal naming the planted item is "
         "MET; behaviour 5: the planted item removed (rc 0, nothing named), a refusal of something else, and a red "
         "control are each NOT MET",
         lambda: (refused(pr)[0], [refused({**pr, **kw})[0] for kw in (
             {"planted": (0, "ok")}, {"planted": (1, "REFUSED: another row")}, {"control": (1, "REFUSED: x")})]),
         (True, [False] * 3))
    chip, card = f"backlog #{W2_ROW} · survives", "goal-a-node"
    frag = lambda c: f'<article id="{card}">{c}</article><article id="goal-b">{chip}</article>'  # noqa: E731
    gr = {"control": (0, "", frag("")), "planted": (0, "", frag(chip)), "chip": chip, "card": card,
          "where": [GENERATOR]}
    case("w2-goals-still-reads: the planted root's chip in its own card, absent from the control, is MET; behaviour 5: "
         "the plant removed (parse_roots reading the old location), the chip already in the control, and no card are "
         "each NOT MET",
         lambda: (goals_reads_rule(gr)[0], [goals_reads_rule({**gr, **kw})[0] for kw in (
             {"planted": (0, "", frag(""))}, {"control": (0, "", frag(chip))}, {"planted": (0, "", "")})]),
         (True, [False] * 3))
    case("w2-goals-refuses-missing: a refusal naming ROOTS is MET; today's silent `wrote fragment` rc 0, and an rc 1 "
         "naming neither literal, are NOT MET",
         lambda: (goals_refuses_rule({"rc": 1, "out": f"REFUSED: no ROOTS in {DATA_FILE}"})[0],
                  goals_refuses_rule({"rc": 0, "out": "wrote fragment f.html"})[0],
                  goals_refuses_rule({"rc": 1, "out": "REFUSED: an invented reason"})[0],
                  goals_refuses_rule({"rc": 1, "out": "Traceback"})[0]), (True, False, False, False))
    backlog = ("## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n|---|---|---|---|---|---|\n"
               "| 7 | **a** | t.ts | S | (x) | open |\n\n## Found during testing\n\n| # | Item | Status |\n"
               "|---|---|---|\n| 9 | **b** | done |\n")
    gen = 'ROOTS: dict = {\n    "r": dict(\n        label="l",\n    ),\n}\n\nX = 1\nif __name__ == "__main__":\n    main()\n'
    case("the plant helpers: one invented row past every number with the last row's other cells; a literal emptied "
         "through its closing brace; code placed before the main guard",
         lambda: (_items_row(backlog, "**new**").splitlines()[5], _emptied("ROOTS")(gen).splitlines()[0],
                  insert_before_main(gen, "Y = 2\n", "g.py").index("Y = 2") < insert_before_main(gen, "Y = 2\n", "g.py")
                  .index("if __name__")),
         ("| 10 | **new** | t.ts | S | (x) | open |", "ROOTS: dict = {}", True))
    case("insert_before_main places the code it is given before the main guard of the text it is given, and a text "
         "with no main guard is NotRun naming the file it is given",
         lambda: (insert_before_main('A = 1\nif __name__ == "__main__":\n    m()\n', "B = 3\n", "x.py"),
                  str(_raised_by(lambda: insert_before_main("A = 1\n", "B = 3\n", "scripts/h.py")))),
         ('A = 1\nB = 3\n\nif __name__ == "__main__":\n    m()\n',
          'scripts/h.py has no `if __name__ == "__main__":` line to plant before'))

    def planted_restores():
        d = Path(tempfile.mkdtemp())
        try:
            (d / "a.txt").write_text("old")
            with planted(d, {"a.txt": lambda t: t + " new", "b.txt": lambda _t: "made"}):
                inside = ((d / "a.txt").read_text(), (d / "b.txt").read_text())
            return inside, (d / "a.txt").read_text(), (d / "b.txt").exists()
        finally:
            shutil.rmtree(d, ignore_errors=True)
    case("planted rewrites each file and restores it on exit, removing a file it made",
         planted_restores, (("old new", "made"), "old", False))

    def plant_run():
        ns = {"SUMMARIES": {1: "s"}, "GROUPS": [("t", "f", "x", [1])], "ANSWERS": {0: [("q", "a")]},
              "ROOTS": {"r": {"label": "l"}}, "DEPENDS": {1: ("survives", "r", "n")}}
        exec(PLANT_LITERALS, ns)
        return (ns["_W2_PLANTED"], ns["SUMMARIES"][1], ns["GROUPS"][0][:2], ns["GROUPS"][0][3], ns["ANSWERS"][0][0][1],
                ns["ROOTS"]["r"]["label"], ns["DEPENDS"][1])
    case("the planted markers reach every content literal's text and leave keys, relations, roots and members alone",
         plant_run,
         (["SUMMARIES", "GROUPS", "ANSWERS", "ROOTS", "DEPENDS"], f"s {W2_MARK}SUMMARIES",
          (f"t {W2_MARK}GROUPS", f"f {W2_MARK}GROUPS"), [1], f"a {W2_MARK}ANSWERS", f"l {W2_MARK}ROOTS",
          ("survives", "r", f"n {W2_MARK}DEPENDS")))
    _plant_location_cases(case)
    _stage_cases(case)
    case("plant_data marks the data file's five keys as PLANT_LITERALS marks the literals: every value's text, a "
         "depends value only in its note; keys, members, relations and roots left alone",
         lambda: (lambda d: (plant_data(d), d["summaries"]["1"], d["groups"][0]["title"], d["groups"][0]["members"],
                             d["answers"]["0"][0], d["roots"]["r"]["label"], d["depends"]["1"]))(
             {"version": 1, "summaries": {"1": "s"}, "groups": [{"title": "t", "framing": "f", "falsifier": "x",
                                                                 "members": [1]}],
              "answers": {"0": [["q", "a"]]}, "roots": {"r": {"label": "l", "detail": "d"}},
              "depends": {"1": ["survives", "r", "n"]}, "notes": {}}),
         (list(CONTENT_KEYS), f"s {W2_MARK}SUMMARIES", f"t {W2_MARK}GROUPS", [1],
          [f"q {W2_MARK}ANSWERS", f"a {W2_MARK}ANSWERS"], f"l {W2_MARK}ROOTS", ["survives", "r", f"n {W2_MARK}DEPENDS"]))

    def plant_sparse():
        sparse = {"summaries": {"1": "s"}, "roots": "not a table"}
        return plant_data(sparse), sparse
    case("plant_data plants only what the data it is given holds: a key that is no table, or is absent, is left alone "
         "and not named",
         plant_sparse, (["SUMMARIES"], {"summaries": {"1": f"s {W2_MARK}SUMMARIES"}, "roots": "not a table"}))
    case("r1 R3: w2-no-foreign-content with fewer than five keys planted is NOT MET naming the unplanted ones — an "
         "empty planted list (the literals gone, no data file) is NOT MET, never the vacuous pass",
         lambda: (foreign_rule({**good, "planted": []}),
                  foreign_rule({**good, "planted": [k for k in CONTENT_KEYS if k != "ANSWERS"]})),
         ((False, "nothing planted into SUMMARIES, GROUPS, ANSWERS, ROOTS, DEPENDS: no marker could show that content "
                  "leaking"),
          (False, "nothing planted into ANSWERS: no marker could show that content leaking")))
    case("r1 R4: a generator run that SUCCEEDED but breaks the target's own condition is NOT MET naming that "
         "condition, not cut E (page root, foreign content, first-page tray)",
         lambda: [(ok, CUT_E in why, why) for ok, why in (
             under_root_rule({"rc": 0, "out": "wrote /w/h/explainers/backlog-table.html", "root": "/w/t/docs/explainers", **this_run,
                              "page": "/w/h/explainers/backlog-table.html", "made": True, "home_page": True}),
             foreign_rule(varied(0, html=page((1, 2), f"<p>x {W2_MARK}SUMMARIES</p>"))),
             tray_rule({"gen": (0, "wrote x"), "qbox": False}))],
         [(False, False, "rc 0, page /w/h/explainers/backlog-table.html NOT inside the page root, "
                         "<HOME>/explainers/backlog-table.html EXISTS"),
          (False, False, f"a page holds {W2_MARK}SUMMARIES"), (False, False, 'no id="qbox"')])
    case("r1 R5: w2-goals-refuses-missing — a crash naming ROOTS (a KeyError traceback whose source line names roots, "
         "or the exception line alone) is NOT MET; a refusal line naming roots under rc 2 is MET",
         lambda: (goals_refuses_rule({"rc": 1, "out": "Traceback (most recent call last):\n  File \"g.py\", line 3\n"
                                                      "    roots = json.load(open(\"docs/backlog-page.json\"))[\"roots\"]  # no fallback: missing roots\n"
                                                      "KeyError: 'ROOTS'"}),
                  goals_refuses_rule({"rc": 1, "out": "AttributeError: module has no attribute 'ROOTS'"})[0],
                  goals_refuses_rule({"rc": 2, "out": f"REFUSED: {DATA_FILE} has no key roots"})[0]),
         ((False, "rc 1, a traceback, not a refusal — KeyError: 'ROOTS'"), False, True))
    case("r3 R11: w2-goals-refuses-missing is MET only by ONE line naming roots/depends, the data file and a negation "
         "(a CANNOT RUN line too, when it meets that test): the reviewer's four, r2's two, Codex's CANNOT RUN and a "
         "CANNOT RUN that does name the data file",
         lambda: [goals_refuses_rule({"rc": rc, "out": out})[0] for rc, out in (
             (1, f"reading roots from {DATA_FILE}\nerror: git exited 128"),
             (1, "gen-goals-page: 3 roots, no stray keys\nfatal: not a git repository"),
             (2, "REFUSED: key 'roots' not found in the data file"),
             (2, f"REFUSED: {DATA_FILE} has neither ROOTS nor DEPENDS"),
             (2, "CANNOT RUN — cannot load ROOTS parser: missing dependency"),
             (1, "warning: ROOTS holds 3 slugs\nerror: git exited 128"),
             (2, f"REFUSED: {DATA_FILE} lacks roots"),
             (2, f"CANNOT RUN — {DATA_FILE} lacks roots"))],
         [False, False, True, True, False, False, True, True])
    relabelled = _stand_page().replace("--&gt;|survives it|", "--&gt;|deleted by|")
    case("r1 R6: page_facts' edges carry the relation label — one edge relabelled makes w2-home-page-unchanged differ",
         lambda: (facts_diff(base, page_facts(relabelled)), home_unchanged_rule({**home, "after": page_facts(relabelled)})[0]),
         (["2 edges differ"], False))
    case("behaviour 1's wave: WAVES[2] ships the subset explain-wave-2 with the thirteen targets of the plan and its "
         "two amendments, and W-5 requires the five regression guards, from Task 7 the two closure targets, from "
         "Task 9 w2-goals-refuses-missing, from Task 10 w2-no-foreign-content, from Task 11 "
         "w2-page-under-project-root, from Task 12 w2-no-backlog-refusal, from Task 13 w2-suites-fresh, and from "
         "Task 15 w2-tray-on-first-page — all thirteen",
         lambda: (WAVES[2].subset, [t.id for t in WAVES[2].targets], W5.split("--require ")[1].split(",")),
         (WAVE2, ["w2-closure", "w2-closure-generator", "w2-no-backlog-refusal", "w2-page-under-project-root",
                  "w2-no-foreign-content", "w2-tray-on-first-page", "w2-suites-fresh", "w2-goals-refuses-missing",
                  "w2-home-page-unchanged", "w2-epic-still-refused", "w2-g3-still-reads", "w2-goals-still-reads",
                  "w2-group-claims-still-reads"],
          ["w2-home-page-unchanged", "w2-epic-still-refused", "w2-g3-still-reads", "w2-goals-still-reads",
           "w2-group-claims-still-reads", "w2-closure", "w2-closure-generator", "w2-goals-refuses-missing",
           "w2-no-foreign-content", "w2-page-under-project-root", "w2-no-backlog-refusal", "w2-suites-fresh",
           "w2-tray-on-first-page"]))
    w5_wf = (REPO / ".github" / "workflows" / "ci.yml").read_text()
    case("pin W-5: a step of ci.yml runs `--wave 2 --run --require <the five guards, the two closure targets, "
         "w2-goals-refuses-missing, w2-no-foreign-content, w2-page-under-project-root, w2-no-backlog-refusal, "
         "w2-suites-fresh and w2-tray-on-first-page>`; "
         "with that step's command only in a comment, the pin is red",
         lambda: (pin_red(w5_wf, W5), pin_red(re.sub(rf"^( *)run: {re.escape(W5)}$",
                                                     lambda m: f'{m[1]}run: "true"\n{m[1]}# run: {W5}', w5_wf, flags=re.M),
                                              W5) is None), (None, False))
    case("pin W-7: a step of ci.yml runs the explain-wave-2 subset closure; with that step's command only in a comment, "
         "the pin is red",
         lambda: (W7.endswith("--subset explain-wave-2"), pin_red(w5_wf, W7),
                  pin_red(re.sub(rf"^( *)run: {re.escape(W7)}$", lambda m: f'{m[1]}run: "true"\n{m[1]}# run: {W7}',
                                 w5_wf, flags=re.M), W7) is None), (True, None, False))
    case("pin W-6: a step of ci.yml runs `check-regen-backlog-hook.py --self-test`; with that step's command only in a "
         "comment, the pin is red",
         lambda: (pin_red(w5_wf, W6),
                  pin_red(re.sub(rf"^( *)run: {re.escape(W6)}$", lambda m: f'{m[1]}run: "true"\n{m[1]}# run: {W6}',
                                 w5_wf, flags=re.M), W6) is None), (None, False))


def _raised_by(fn):
    try:
        fn()
    except Exception as e:
        return e
    return None


STAND_GEN_LITERALS = ('ROOTS: dict[str, dict[str, str]] = {\n    "r": dict(label="l", detail="d"),\n}\n'
                      'DEPENDS: dict[int, tuple[str, str, str]] = {\n    1: ("survives", "r", "n"),\n}\n'
                      'GROUPS: list = [\n    ("t", "f", "x", [1]),\n]\n')
STAND_GEN_MAIN = '\ndef main():\n    return 0\n\nif __name__ == "__main__":\n    main()\n'
STAND_DATA = {"version": 1, "summaries": {}, "groups": [{"title": "t", "framing": "f", "falsifier": "x", "members": [1]}],
              "answers": {}, "roots": {"r": {"label": "l", "detail": "d"}}, "depends": {"1": ["survives", "r", "n"]},
              "notes": {}}
PLANT_STATES = ("literals only", "file only", "both")
# The stage each state of the move is planted at (r3 R9): Task 8's states read the literals, Task 10's the file.
STATE_STAGE = {"literals only": "literals", "both": "literals", "file only": "data"}


def _stand_tree(state: str) -> Path:
    """A temp tree in one of Task 8-10's states: the generator with its literals (Tasks 6-9), the data file (Task 8 on),
    or neither literal nor file (`"neither"`)."""
    d = Path(tempfile.mkdtemp())
    (d / GENERATOR).parent.mkdir(parents=True)
    lit = state in ("literals only", "both")
    (d / GENERATOR).write_text((STAND_GEN_LITERALS if lit else "") + STAND_GEN_MAIN)
    if state in ("file only", "both"):
        (d / DATA_FILE).parent.mkdir(parents=True)
        (d / DATA_FILE).write_text(json.dumps(STAND_DATA))
    return d


def _readers(tree: Path) -> tuple:
    """(what a literal reader reads, what a data-file reader reads): the generator's namespace, or None with no
    literal; the file's object, or None with no file."""
    text = (tree / GENERATOR).read_text()
    ns: dict = {"__name__": "w2_stand"}
    exec(text, ns)
    lit = ns if "ROOTS" in ns else None
    return lit, (json.loads((tree / DATA_FILE).read_text()) if (tree / DATA_FILE).is_file() else None)


def _plant_location_cases(case):
    """r1 R1: each data guard's plant, in each state of the data's move, lands where a reader of that state reads, and
    creates no location; with no location at all its rule is NOT MET (`NOTHING_TO_PLANT`). Each state is planted at
    the stage it MEANS, passed explicitly (r3 R9): Task 8's two states at "literals", Task 10's file-only at "data"."""
    guards = (
        ("w2-g3-still-reads", g3_sites,
         lambda ns: W2_ROOT in ns["ROOTS"] and ns["DEPENDS"].get(W2_ROW) == ("survives", W2_DEP_ROOT, "w2"),
         lambda d: W2_ROOT in d["roots"] and d["depends"].get(str(W2_ROW)) == ["survives", W2_DEP_ROOT, "w2"]),
        ("w2-goals-still-reads", lambda t, stage: goals_sites(t, "a-node", stage),
         lambda ns: "a-node" in ns["ROOTS"] and ns["DEPENDS"].get(W2_ROW) == ("survives", "a-node", "w2"),
         lambda d: "a-node" in d["roots"] and d["depends"].get(str(W2_ROW)) == ["survives", "a-node", "w2"]),
        ("w2-group-claims-still-reads", lambda t, stage: group_sites(t, 1, stage),
         lambda ns: any(g[0] == W2_GROUP for g in ns["GROUPS"]), lambda d: any(g["title"] == W2_GROUP for g in d["groups"])))

    def landed(sites, in_lit, in_file, state):
        tree = _stand_tree(state)
        try:
            edits, where = sites(tree, STATE_STAGE[state])[:2]
            with planted(tree, edits):
                lit, data = _readers(tree)
                seen = (None if lit is None else in_lit(lit), None if data is None else in_file(data))
            return len(where), seen, _readers(tree)[1] == (None if state == "literals only" else STAND_DATA)
        finally:
            shutil.rmtree(tree, ignore_errors=True)
    want = {"literals only": (1, (True, None), True), "file only": (1, (None, True), True), "both": (2, (True, True), True)}
    for name, sites, in_lit, in_file in guards:
        for state in PLANT_STATES:
            case(f"r1 R1: {name}'s plant, {state}: it lands in every location a reader reads, creates none, and the "
                 f"tree is restored",
                 functools.partial(landed, sites, in_lit, in_file, state), want[state])

    def zero():
        tree = _stand_tree("neither")
        try:
            wheres = [sites(tree, "literals")[1] for _n, sites, _l, _f in guards]
        finally:
            shutil.rmtree(tree, ignore_errors=True)
        obs = {"control": (0, ""), "planted": None, "name": "x", "chip": "c", "card": "k", "where": []}
        return wheres, planted_refused_rule("x")(obs), goals_reads_rule(obs)
    case("r1 R1: with neither the literal nor the data file there is nothing to plant into: each guard's plant names no "
         "location, and its rule is NOT MET saying so",
         zero, ([[], [], []], (False, NOTHING_TO_PLANT), (False, NOTHING_TO_PLANT)))

    def other_slug(state):
        tree = _stand_tree(state)
        try:
            with planted(tree, goals_sites(tree, "b-node", STATE_STAGE[state]).edits):
                lit, data = _readers(tree)
                return (None if lit is None else ("b-node" in lit["ROOTS"], lit["DEPENDS"].get(W2_ROW)),
                        None if data is None else ("b-node" in data["roots"], data["depends"].get(str(W2_ROW))))
        finally:
            shutil.rmtree(tree, ignore_errors=True)
    case("r1 R1: w2-goals-still-reads plants the slug it is GIVEN (`b-node`, not the other cases' `a-node`) as a root "
         "with its DEPENDS row, in the literal and in the data file",
         lambda: [other_slug(st) for st in ("literals only", "file only")],
         [((True, ("survives", "b-node", "w2")), None), (None, (True, ["survives", "b-node", "w2"]))])

    def group_given():
        lit_tree, both_tree = _stand_tree("literals only"), _stand_tree("both")
        try:
            out = []
            for tree, sites in ((lit_tree, group_sites(lit_tree, 7, "literals")),
                                (both_tree, group_sites(both_tree, 7, "data"))):
                with planted(tree, sites.edits):
                    lit, data = _readers(tree)
                    out.append((sites.decoy, None if lit is None else sorted((g[0], g[3]) for g in lit["GROUPS"]),
                                None if data is None else sorted((g["title"], g["members"]) for g in data["groups"])))
            return out
        finally:
            shutil.rmtree(lit_tree, ignore_errors=True)
            shutil.rmtree(both_tree, ignore_errors=True)
    case("r1 R1 / r2 R7: w2-group-claims-still-reads plants a group over the member it is GIVEN, in the tree it is "
         "given, by the stage it is given — stage literals over a literals-only tree: the literal, no decoy; stage data "
         "over both: the file, and the decoy over that member in the literal",
         group_given,
         [(None, [(W2_GROUP, [7]), ("t", [1])], None),
          (W2_DECOY_GROUP, [(W2_DECOY_GROUP, [7]), ("t", [1])], [(W2_GROUP, [7]), ("t", [1])])])

    def refuses(state, drop):
        tree = _stand_tree(state)
        try:
            with planted(tree, refuses_edits(tree, drop)):
                lit, data = _readers(tree)
                inside = (None if lit is None else (lit["ROOTS"], lit["DEPENDS"]), sorted(data))
            return inside, (tree / DATA_FILE).is_file()
        finally:
            shutil.rmtree(tree, ignore_errors=True)
    others = sorted(k for k in STAND_DATA if k not in ("roots", "depends"))
    lit_r, lit_d = {"r": {"label": "l", "detail": "d"}}, {1: ("survives", "r", "n")}
    case("r1 R2 / r4b R15: w2-goals-refuses-missing's inputs are the data file without ONE of roots/depends (the other "
         "and its other keys kept; written when absent, removed after) and that key's literal emptied when it exists, "
         "the other literal kept — in every state of the move",
         lambda: [[refuses(st, drop) for st in PLANT_STATES + ("neither",)] for drop in REFUSES_DROPS],
         [[((({}, lit_d), others), False), ((None, sorted(others + ["depends"])), True),
           ((({}, lit_d), sorted(others + ["depends"])), True), ((None, others), False)],
          [(((lit_r, {}), others), False), ((None, sorted(others + ["roots"])), True),
           (((lit_r, {}), sorted(others + ["roots"])), True), ((None, others), False)]])

    def refuses_given():
        lit_tree, bare_tree = _stand_tree("literals only"), _stand_tree("neither")
        whole = json.dumps({"roots": 1, "depends": 2, "notes": 3})
        try:
            on_lit, on_bare = refuses_edits(lit_tree, "depends"), refuses_edits(bare_tree, "roots")
            emptied = on_lit[GENERATOR](STAND_GEN_LITERALS)
            return (sorted(on_lit), json.loads(on_lit[DATA_FILE](whole)),
                    "DEPENDS: dict = {}" in emptied and '"r": dict(label="l"' in emptied,
                    sorted(on_bare), json.loads(on_bare[DATA_FILE](whole)))
        finally:
            shutil.rmtree(lit_tree, ignore_errors=True)
            shutil.rmtree(bare_tree, ignore_errors=True)
    case("r4b R15: refuses_edits drops the key it is GIVEN from the data file and empties THAT literal, in the tree it "
         "is given — depends over a literals-only tree: both files, ROOTS kept; roots over a tree with neither: the "
         "data file only",
         refuses_given,
         ([DATA_FILE, GENERATOR], {"roots": 1, "notes": 3}, True, [DATA_FILE], {"depends": 2, "notes": 3}))

    def runs_given():
        lit_tree = _stand_tree("literals only")
        try:
            return refuses_runs(lit_tree, lambda t: (len(_readers(t)[0]["ROOTS"]), ",".join(sorted(_readers(t)[1]))))
        finally:
            shutil.rmtree(lit_tree, ignore_errors=True)
    kept = ",".join(sorted(DATA_WITHOUT_ROOTS))
    case("r4b R15: refuses_runs calls the run it is GIVEN once per input, over the tree it is given — a literals-only "
         "tree: ROOTS emptied for the roots input and kept for the depends one, the written data file holding neither",
         runs_given, {"roots": {"rc": 0, "out": kept}, "depends": {"rc": 1, "out": kept}})

    def reader_run(refuses_when):
        """A simulated gen-goals-page over the stand-in tree's data file (Task 10's state): rc 2 and a refusal line
        when `refuses_when(missing keys)`, else today's silent `wrote fragment`."""
        def run(tree):
            missing = [k for k in REFUSES_DROPS if k not in _readers(tree)[1]]
            return ((2, f"REFUSED: {DATA_FILE} has no {' and no '.join(missing)}") if refuses_when(missing)
                    else (0, "wrote fragment f.html"))
        return run

    def judged(refuses_when):
        tree = _stand_tree("file only")
        try:
            return goals_refuses_each_rule({"runs": refuses_runs(tree, reader_run(refuses_when))})
        finally:
            shutil.rmtree(tree, ignore_errors=True)
    def r15():
        both_only, roots_only, each = judged(lambda m: len(m) == 2), judged(lambda m: "roots" in m), judged(bool)
        return (both_only[0], "without `roots` (depends kept): rc 0" in both_only[1],
                "without `depends` (roots kept): rc 0" in both_only[1],
                roots_only[0], roots_only[1].startswith("without `depends`"), "without `roots`" in roots_only[1],
                each[0])
    case("r4b R15: w2-goals-refuses-missing runs EACH key missing alone — a reader refusing only when both are missing "
         "is NOT MET naming each single-key input; one refusing only a missing roots is NOT MET naming the depends "
         "input alone; one refusing each is MET",
         r15, (False, True, True, False, True, False, True))

    def each_given():
        refused = {d: {"rc": 2, "out": f"REFUSED: {DATA_FILE} has no {d}"} for d in REFUSES_DROPS}
        ok, why = goals_refuses_each_rule({"runs": {**refused, "roots": {"rc": 0, "out": "wrote fragment f.html"}}})
        return ok, why.startswith("without `roots` (depends kept): rc 0"), "without `depends`" in why, \
            goals_refuses_each_rule({"runs": refused})[0]
    case("r4b R15, the rule called directly: runs refusing only the depends input are NOT MET naming the roots input "
         "alone; runs refusing both are MET",
         each_given, (False, True, False, True))


def _stage_cases(case):
    """r2 R7: in stage "data" each data guard's plant goes into the data file only, and the decoy into the literal while
    it exists. Each reader is simulated over the planted stand-in tree — a literal reader reads the generator's
    namespace, a file reader `json.load`s the file — and its output fed to the guard's own rule."""
    def g3_out(roots, depends=None):
        """check-anchors G3 over (ROOTS, DEPENDS): a refusal per stale ROOTS key and per stale DEPENDS root."""
        bad = sorted(r for r in roots if r.startswith("w2-"))
        bad += sorted(f"DEPENDS #{k} root {tuple(v)[1]}" for k, v in (depends or {}).items()
                      if tuple(v)[1].startswith("w2-"))
        return (1, "G3: stale root " + ", ".join(bad)) if bad else (0, "ok")

    def group_out(titles):
        bad = [t for t in titles if t.startswith("W2 ")]
        return (1, "; ".join(f"'{t}': 1 open member(s)" for t in bad)) if bad else (0, "ok")

    def goals_out(depends):
        chips = "".join(f"<i>{goals_chip(int(r))}</i>" for r, v in depends.items() if tuple(v)[1] == "a-node")
        return (0, "", f'<article id="goal-a-node">{chips}</article>')
    guards = (
        ("w2-g3-still-reads", g3_sites, planted_refused_rule("ROOTS key + DEPENDS root"),
         {"name": G3_NAMES, "control": (0, "ok")},
         lambda ns: g3_out(ns["ROOTS"], ns["DEPENDS"]), lambda d: g3_out(d["roots"], d["depends"])),
        ("w2-goals-still-reads", lambda t, stage: goals_sites(t, "a-node", stage), goals_reads_rule,
         {"chip": goals_chip(W2_ROW), "card": "goal-a-node", "control": (0, "", '<article id="goal-a-node"></article>')},
         lambda ns: goals_out(ns["DEPENDS"]), lambda d: goals_out(d["depends"])),
        ("w2-group-claims-still-reads", lambda t, stage: group_sites(t, 1, stage), planted_refused_rule("group"),
         {"name": f"'{W2_GROUP}': 1 open member(s)", "control": (0, "ok")},
         lambda ns: group_out([g[0] for g in ns["GROUPS"]]), lambda d: group_out([g["title"] for g in d["groups"]])))

    def verdict(sites_fn, rule, base, lit_out, file_out, state, reader, stage):
        tree = _stand_tree(state)
        try:
            sites = sites_fn(tree, stage)
            got = None
            if sites.where:
                with planted(tree, sites.edits):
                    lit, data = _readers(tree)
                    got = lit_out(lit) if reader == "literal" else file_out(data)
            ok, why = rule({**base, "planted": got, "where": sites.where, "decoy": sites.decoy, "why": sites.why})
            return ok, sites.decoy is not None, why.split(":")[0]
        finally:
            shutil.rmtree(tree, ignore_errors=True)
    runs = (("both", "literal", "data"), ("both", "data file", "data"), ("file only", "data file", "data"),
            ("literals only", "literal", "data"), ("literals only", "literal", "literals"),
            ("both", "literal", "literals"))
    for name, sites_fn, rule, base, lit_out, file_out in guards:
        case(f"r2 R7: {name} by READERS_STAGE — stage data: a reader of the literal reaches the decoy (NOT MET), a "
             f"reader of the file is MET, the literals gone is MET with no decoy, no data file is NOT MET saying so; "
             f"stage literals: a reader of the literal is MET in both world states",
             lambda sites_fn=sites_fn, rule=rule, base=base, lit_out=lit_out, file_out=file_out: [
                 (lambda v: v if not v[0] else v[:2])(verdict(sites_fn, rule, base, lit_out, file_out, st, rd, sg))
                 for st, rd, sg in runs],
             [(False, True, STILL_READS_LITERAL), (True, True), (True, False),
              (False, False, "stage data but no data file"), (True, False), (True, False)])
    case("r2 R7: READERS_STAGE is \"literals\" until plan Task 9 sets it to \"data\", and a stage that is neither is "
         "NotRun, never a plant",
         lambda: (READERS_STAGE, type(_raised_by(lambda: g3_sites(_stand_tree("both"), "dataa"))).__name__),
         ("data", "NotRun"))
    for name, sites_fn, rule, base, lit_out, file_out in guards:
        case(f"r3 R10: {name} at stage literals with the generator's literals gone (Task 10's state) is NOT MET: "
             f"READERS_STAGE was never flipped",
             lambda sites_fn=sites_fn, rule=rule, base=base, lit_out=lit_out, file_out=file_out:
                 verdict(sites_fn, rule, base, lit_out, file_out, "file only", "data file", "literals"),
             (False, False, FORGOTTEN_FLIP))

    def mixed_out(ns, d):
        """The reviewer's r3 L4 reader: ROOTS from the literal, DEPENDS from the file — gen-goals-page's stray warning
        over the literal's roots (node `a-node` only), its band from the file's depends."""
        stray = sorted(set(ns["ROOTS"]) - {"a-node"})
        rc, _o, frag = goals_out(d["depends"])
        return rc, f"⚠ ROOTS keys outside the goal nodes, backlog bands will be empty for them: {', '.join(stray)}", frag

    def mixed():
        tree = _stand_tree("both")
        try:
            sites = goals_sites(tree, "a-node", "data")
            with planted(tree, sites.edits):
                got = mixed_out(*_readers(tree))
            ok, why = goals_reads_rule({**guards[1][3], "planted": got, "where": sites.where, "decoy": sites.decoy})
            return ok, why.split(":")[0], W2_DECOY_GOAL in why
        finally:
            shutil.rmtree(tree, ignore_errors=True)
    case("r3 R12: w2-goals-still-reads at stage data — a gen-goals-page reading DEPENDS from the file and ROOTS from the "
         "literal prints the decoy root (no goal node) in its stray warning, and is NOT MET",
         mixed, (False, STILL_READS_LITERAL, True))
    def g3_reader(stage, read):
        """`read(ns, d)` -> (roots, depends): the G3 a Task 9 might leave, run over the planted stand-in tree and its
        output fed to the G3 guard's own rule. Returns (MET?, the rule's why)."""
        tree = _stand_tree("both")
        try:
            sites = g3_sites(tree, stage)
            with planted(tree, sites.edits):
                got = g3_out(*read(*_readers(tree)))
            return guards[0][2]({**guards[0][3], "planted": got, "where": sites.where, "decoy": sites.decoy})
        finally:
            shutil.rmtree(tree, ignore_errors=True)

    def g3_both():
        roots_only = g3_reader("literals", lambda ns, d: (ns["ROOTS"], {}))
        both = g3_reader("literals", lambda ns, d: (ns["ROOTS"], ns["DEPENDS"]))
        dep_lit = g3_reader("data", lambda ns, d: (d["roots"], ns["DEPENDS"]))
        return [(roots_only[0], f"DEPENDS root `{W2_DEP_ROOT}` NOT named" in roots_only[1]),
                (both[0], W2_ROOT in both[1] and W2_DEP_ROOT in both[1]),
                (dep_lit[0], dep_lit[1].startswith(f"{STILL_READS_LITERAL}: the planted run names the decoy "
                                                   f"`{W2_DECOY_DEP_ROOT}`")),
                guards[0][2]({**guards[0][3], "control": (0, f"warning: {W2_DEP_ROOT}"), "where": ["x"],
                              "planted": (1, f"{W2_ROOT} {W2_DEP_ROOT}")})[0]]
    case("r4 R13: w2-g3-still-reads observes ROOTS AND DEPENDS — a G3 judging only ROOTS is NOT MET naming the DEPENDS "
         "root; judging both is MET; at stage data a G3 taking DEPENDS from the literal reaches the DEPENDS decoy, NOT "
         "MET; a control that already names a planted slug is NOT MET",
         g3_both, [(False, True), (True, True), (False, True), False])
    case("r3 R9: the stage is a REQUIRED argument of plant_sites, g3_sites, goals_sites and group_sites — no default to "
         "inherit READERS_STAGE from",
         lambda: [inspect.signature(f).parameters["stage"].default is inspect.Parameter.empty
                  for f in (plant_sites, g3_sites, goals_sites, group_sites)], [True] * 4)


SENT_FULL = "✓ Sent. The session is watching questions.md — if nothing comes back, say “read my questions”."
QBOX_PAGE = '<html><body><div id="tray"><textarea id="qbox"></textarea></div></body></html>\n'


@contextlib.contextmanager
def _standin_serve(root: Path, status=200, alter=False, port=0):
    """A case's stand-in for the wave-1 server: `GET /backlog-table` answers `status` with the built file's bytes (or
    other bytes when `alter`), `POST /questions` appends the JSON's `text` to `<root>/questions.md`. In-thread, on a
    free port (or `port`), shut down on every exit path."""
    import http.server

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):  # noqa: N802
            f = root / f"{PAGE_SLUG}.html"
            body = b"<p>other bytes</p>" if alter or not f.is_file() else f.read_bytes() + b"<script>appended</script>"
            self.send_response(status)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):  # noqa: N802
            got = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            with open(root / "questions.md", "a", encoding="utf-8") as q:
                q.write(got["text"] + "\n")
            self.send_response(200)
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"{}")

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), H)
    # `shutdown` waits for the loop's next look, 0.5 s apart by default: the longest wait of most cases (backlog #1107)
    t = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
    t.start()
    try:
        yield Started(srv.server_address[1], 0, "")
    finally:
        srv.shutdown()
        srv.server_close()


def _standin_drive(sentnote=SENT_FULL, post=True, polls=(), calls=None, slug=PAGE_SLUG):
    """A case's stand-in for `tray_drive`: records each call, POSTs the marker to `/questions` the way the page's own
    `send` on the page `slug` does (when `post`), and returns the driver's object with `sentnote` and the given poll requests."""
    def drive(url, marker):
        if calls is not None:
            calls.append((url, marker))
        port = urllib.parse.urlsplit(url).port
        posts = [{"url": f"http://127.0.0.1:{port}{p}", "method": m, "body": None} for m, p in polls]
        if post:
            request(port, "POST", "/questions", {"doc": f"{slug}.html", "text": marker})
            posts.append({"url": f"http://127.0.0.1:{port}/questions", "method": "POST", "body": marker})
        return {"qbox": True, "posts": posts, "sentnote": sentnote, "error": None}
    return drive


class StandinIso:
    """A case's stand-in for `mkt_isolate`: a world of a HOME and a bin with this python3 and `sh`, no sandbox."""
    class CannotRun(Exception):
        pass
    ALWAYS = []

    @staticmethod
    def port_reason(port):
        return None

    @staticmethod
    def build_world(root, allow):
        (root / "home").mkdir(parents=True)
        (root / "bin").mkdir()
        os.symlink(sys.executable, root / "bin" / "python3")
        os.symlink("/bin/sh", root / "bin" / "sh")
        return types.SimpleNamespace(root=root, home=root / "home", bindir=root / "bin",
                                     hookdir=root / "hook",      # where a real world keeps its audit log
                                     env={"HOME": str(root / "home"), "PATH": os.environ.get("PATH", ""),
                                          "LANG": "C.UTF-8"})

    @staticmethod
    def preflight(world, port):
        return []


class RefusingStandinIso(StandinIso):
    @staticmethod
    def build_world(root, allow):
        raise StandinIso.CannotRun("no sandbox here")


class PartStandinIso(StandinIso):
    @staticmethod
    def build_world(root, allow):
        StandinIso.build_world(root, allow)
        raise OSError("disk full")


class UnreadyStandinIso(StandinIso):
    @staticmethod
    def preflight(world, port):
        return ["no python3"]


# A `--world` inside this repository that nothing can make: its parent is this FILE. A mutant that skips the refusal, or
# makes the directory first, fails on the mkdir (a red case) and leaves nothing in the tree, even when it is SIGKILLed
# (backlog #1027 C6-2; a directory that could be made, and was left, turned the next run's control red twice). NOT SEEN: a
# mkdir whose error the mutant swallows. The refusal still comes and the cases stay green (backlog #1023 r1 CL-2).
UNMAKEABLE = REPO / "scripts" / Path(__file__).name / "never-made"


class Lifeline:
    """What ends a daemon a self-test case started, whatever became of its start (backlog #1023: a start interrupted
    before its claim, or a mutant without the teardown, left one alive — nothing named it). The start connects to
    `port` BEFORE it forks and its daemon inherits the connection, so no window exists in which the daemon is alive
    and this case cannot reach it; the daemon exits when the connection ends. No signal is sent and no pid is looked
    up. A killed suite closes it too.

    Three servers also hold the suite's own one (`suite_lifeline`): `STANDIN_SERVER`, the small world's and the one
    `precompiled` writes, all through `_with_lifeline`. The others do not. The `claimer`'s daemon holds its case's `Lifeline` alone; a `listener`, Python
    or node, holds none and ends by its own limit, 60 s after it starts (backlog #1023 r3).

    BOUND: the SHIPPED server takes no lifeline, since only a production change could give it one. The cases that start it
    (`real_server`, `real_claim`) end it on every way out of the case; a suite KILLED while one of them runs leaves it
    alive (backlog #1023 r1 CL-1)."""
    def __init__(self):
        self.listener = socket.create_server(("127.0.0.1", 0))
        self.port = self.listener.getsockname()[1]

    def keep(self) -> None:
        """Never cut it: take every connection until this process ends, so the starts it serves have no limit (an
        untaken one fills the listener's queue), and drop each one whose holder has left. Not `select.select`: it
        raises on a descriptor above 1,023, which ended the thread and every holder with it (backlog #1023 r2 CX-1)."""
        held = selectors.DefaultSelector()
        held.register(self.listener, selectors.EVENT_READ)

        def take():
            while True:
                for key, _ in held.select():
                    if key.fileobj is not self.listener:
                        held.unregister(key.fileobj)
                        key.fileobj.close()
                        continue
                    try:
                        held.register(self.listener.accept()[0], selectors.EVENT_READ)
                    except OSError:         # the holder left before it was taken, or no descriptor is left: then the
                        time.sleep(0.1)     # connection can stay queued, and trying again at once would spin
        threading.Thread(target=take, daemon=True).start()

    def end(self, wait=20.0) -> bool:
        """Cut it. True when nothing holds the other end any more: end of file proves that every holder CLOSED it, not
        that the holder exited, so a case that wants the process gone asks `_gone_soon` too. False when one still holds
        it after `wait` seconds, or none ever took it: then nothing was checked."""
        with self.listener:
            try:
                self.listener.settimeout(min(wait, 2))
                conn = self.listener.accept()[0]
            except OSError:
                return False
        with conn:
            conn.settimeout(wait)
            try:
                with contextlib.suppress(OSError):      # already closed at the other end
                    conn.shutdown(socket.SHUT_WR)
                return conn.recv(1) == b""
            except ConnectionResetError:
                return True
            except OSError:
                return False


def _stays(holder, wait=0.3) -> bool:
    """`holder`, one end of a lifeline, is not cut within `wait` s."""
    holder.settimeout(wait)
    try:
        return bool(holder.recv(1))
    except TimeoutError:
        return True


def _taken(port) -> bool:
    """A new holder of the lifeline at `port` is taken: once it leaves, a `keep` that serves it closes its own end."""
    with socket.create_connection(("127.0.0.1", port), 10) as holder:
        holder.shutdown(socket.SHUT_WR)
        try:
            return holder.recv(1) == b""
        except OSError:
            return False


def _gone_soon(pid, wait=10.0) -> bool:
    """`pid` is gone, or goes within `wait` s: a process closes its sockets a moment before it is off the table."""
    deadline = time.monotonic() + wait
    while _pid_alive(pid) and time.monotonic() < deadline:
        time.sleep(0.02)
    return not _pid_alive(pid)


def _stop_if_up(tree, port, wait=10.0) -> bool:
    """`--stop` the server `tree` started if `port` still answers, for a case whose own end of it did not happen
    (backlog #1023). True when the port is silent."""
    if socket_answers(port):
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            subprocess.run([sys.executable, SERVER, "--stop"], cwd=tree, env=_env(tree, port, None),
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
        deadline = time.monotonic() + wait
        while socket_answers(port) and time.monotonic() < deadline:
            time.sleep(0.05)
    return not socket_answers(port)


def _tray_serve_cases(case):
    """Plan Task 15 step 4's behaviours 1-7, over stand-ins: the tray rule's prefix, `tray_drive`'s refusals, and
    `serve_and_drive` over a stand-in server; then the starts and the ends of a server."""
    full = {"gen": (0, "wrote x"), "qbox": True, "posts": [{"url": "http://127.0.0.1:1/questions", "method": "POST"}],
            "sentnote": SENT_FULL, "marker_in_questions": True}
    case("w2-tray-on-first-page: #sentnote is a PREFIX test — the page's real full sentence is MET; its adjacent "
         "neighbours 'Sending…', 'Send failed (…)' and a #sentnote never written are NOT MET, named",
         lambda: (tray_rule(full)[0],
                  [(tray_rule({**full, "sentnote": n})[0], f"#sentnote reads {n!r}" in tray_rule({**full, "sentnote": n})[1])
                   for n in ("Sending…", "Send failed (HTTP 500). Is the server still running? "
                             "python3 scripts/explainer-serve.py", None)]),
         (True, [(False, True)] * 3))
    case("r1 CX-6: #sentnote must be the WHOLE word '✓ Sent' then end or '.': bare '✓ Sent' is MET; '✓ Sent failed', "
         "'✓ Sentinel' and '✓ Sent, then lost' are NOT MET, named",
         lambda: [(tray_rule({**full, "sentnote": n})[0], tray_rule({**full, "sentnote": n})[1].startswith("#sentnote"))
                  for n in ("✓ Sent", "✓ Sent failed", "✓ Sentinel", "✓ Sent, then lost")],
         [(True, False), (False, True), (False, True), (False, True)])
    case("w2-tray-on-first-page: a page the server answered with 404 is NOT MET — the tray was not driven",
         lambda: tray_rule({**full, "status": 404}), (False, f"GET /{PAGE_SLUG} answered 404: the tray was not driven"))

    def drive_with(rc=0, out="", err="", raises=None):
        seen = []

        def run(argv, **kw):
            seen.append((argv, kw.get("cwd")))
            if raises is not None:
                raise raises
            return subprocess.CompletedProcess(argv, rc, out, err)
        try:
            return ("ok", tray_drive("http://x/backlog-table", "m1", run=run, src=Path("/src")), seen)
        except NotRun as e:
            return ("NotRun", str(e), seen)
    good = json.dumps({"qbox": True, "posts": [{"url": "http://x/questions", "method": "POST", "body": "m1"}],
                       "sentnote": SENT_FULL, "error": None})
    case("tray_drive: runs `node <src>/scripts/explain-tray-drive.mjs <url> <marker>` from src and returns the "
         "driver's one object",
         lambda: drive_with(out=good + "\n"),
         ("ok", json.loads(good), [(["node", f"/src/{TRAY_DRIVER}", "http://x/backlog-table", "m1"], Path("/src"))]))
    case("tray_drive: the driver's rc 2 is NotRun 'could not start' naming its error; another rc, a timeout, no Node, "
         "and objects of another shape are each NotRun, named — never an observation",
         lambda: [(lambda g: (g[0], g[1].split(":")[0]))(drive_with(**kw)) for kw in (
             {"rc": 2, "out": json.dumps({"qbox": False, "posts": [], "sentnote": None, "error": "jsdom missing"})},
             {"rc": 1, "err": "boom"},
             {"raises": subprocess.TimeoutExpired("node", 60)},
             {"raises": FileNotFoundError("node")},
             {"out": json.dumps({"qbox": "yes", "posts": [], "sentnote": None, "error": None})},
             {"out": json.dumps({"qbox": True, "posts": {}, "sentnote": None, "error": None})},
             {"out": json.dumps({"qbox": True, "posts": [], "sentnote": 5, "error": None})},
             {"out": "not json"})],
         [("NotRun", "the tray driver could not start"), ("NotRun", "the tray driver exited 1"),
          ("NotRun", "the tray driver did not finish within 60 s"), ("NotRun", "node is not installed"),
          ("NotRun", "the tray driver printed no boolean qbox"),
          ("NotRun", "the tray driver printed posts that are not a list of {url, method, body}"),
          ("NotRun", "the tray driver printed a sentnote that is neither text nor null"),
          ("NotRun", "the tray driver printed no JSON object")])
    nobody = json.dumps({"qbox": True, "posts": [{"url": "http://x/questions", "method": "POST"}], "sentnote": SENT_FULL,
                         "error": None})
    case("r1 CX-7: tray_drive takes ONE object, complete — any line before it, a missing error or sentnote key, an extra "
         "key, and a post with no body key are each NotRun, named; a null body is accepted",
         lambda: [(lambda g: (g[0], g[1] if g[0] == "NotRun" else None))(drive_with(out=o)) for o in (
             "log line\n" + good,
             json.dumps({"qbox": True, "posts": [], "sentnote": None}),
             json.dumps({"qbox": True, "posts": [], "error": None}),
             json.dumps({"qbox": True, "posts": [], "sentnote": None, "error": None, "extra": 1}),
             nobody,
             json.dumps({"qbox": True, "posts": [{"url": "http://x/questions", "method": "POST", "body": None}],
                         "sentnote": None, "error": None}))],
         [("NotRun", f"the tray driver printed 2 lines, not one object: {_tail('log line' + chr(10) + good)}"),
          ("NotRun", "the tray driver printed an object whose keys are ['posts', 'qbox', 'sentnote'], not "
                     "['qbox', 'posts', 'sentnote', 'error']: " + _tail(json.dumps({"qbox": True, "posts": [], "sentnote": None}))),
          ("NotRun", "the tray driver printed an object whose keys are ['error', 'posts', 'qbox'], not "
                     "['qbox', 'posts', 'sentnote', 'error']: " + _tail(json.dumps({"qbox": True, "posts": [], "error": None}))),
          ("NotRun", "the tray driver printed an object whose keys are ['error', 'extra', 'posts', 'qbox', 'sentnote'], "
                     "not ['qbox', 'posts', 'sentnote', 'error']: " + _tail(json.dumps(
                         {"qbox": True, "posts": [], "sentnote": None, "error": None, "extra": 1}))),
          ("NotRun", f"the tray driver printed posts that are not a list of {{url, method, body}}: {_tail(nobody)}"),
          ("ok", None)])
    case("tray_drive: rc 2's reason is the driver's own error text",
         lambda: drive_with(rc=2, out=json.dumps({"qbox": False, "posts": [], "sentnote": None,
                                                  "error": "jsdom missing"}))[1],
         "the tray driver could not start: jsdom missing")

    def drive_elsewhere():
        """tray_drive called with every parameter other than drive_with's: what the stand-in run was handed."""
        seen = []

        def run_at(argv, **kw):
            seen.append((argv, kw.get("cwd"), kw.get("timeout")))
            return subprocess.CompletedProcess(argv, 0, good + "\n", "")
        got = tray_drive("http://y:9/other-page", "m2", 7, run=run_at, node="nodejs", src=Path("/elsewhere"))
        return got == json.loads(good), seen
    case("tray_drive (fixture variation): the url, marker, timeout, node and src it is handed are the ones it runs — "
         "`nodejs /elsewhere/<driver> <url> m2` from /elsewhere, timeout 7 — never drive_with's",
         drive_elsewhere,
         (True, [(["nodejs", f"/elsewhere/{TRAY_DRIVER}", "http://y:9/other-page", "m2"], Path("/elsewhere"), 7)]))
    case("cut_e (fixture variation): a Traceback naming check-features.py is cut E; a Traceback naming another file, "
         "and check-features.py named with no Traceback, are not",
         lambda: (cut_e('Traceback (most recent call last):\n  File "scripts/check-features.py", line 1'),
                  cut_e('Traceback (most recent call last):\n  File "scripts/other.py", line 1'),
                  cut_e("could not read scripts/check-features.py")),
         (True, False, False))

    d = Path(tempfile.mkdtemp(prefix="w2-tray-"))
    try:
        def page_root(html=QBOX_PAGE):
            r = Path(tempfile.mkdtemp(dir=d))
            if html is not None:
                (r / f"{PAGE_SLUG}.html").write_text(html, encoding="utf-8")
            return r

        def sd(html=QBOX_PAGE, status=200, alter=False, **dkw):
            r = page_root(html)
            calls = []
            drive = dkw.pop("drive", None) or _standin_drive(calls=calls, **dkw)
            obs = serve_and_drive(_standin_serve(r, status, alter), r, drive)
            return obs, calls
        o1, c1 = sd()
        case("behaviour 1: a served page whose tray POSTs the marker and reads ✓ Sent… is tray MET and served MET, "
             "driven once at the served URL with the marker that reached questions.md",
             lambda: (tray_rule({**o1, "gen": (0, "wrote x")})[0], served_rule(o1)[0], len(c1),
                      c1[0][0].endswith(f"/{PAGE_SLUG}"), o1["marker_in_questions"]),
             (True, True, 1, True, True))
        o2, c2 = sd(html="<html><body><p>no tray</p></body></html>")
        case("behaviour 2: a served page with no #qbox is tray NOT MET naming qbox, and the driver is never run",
             lambda: (tray_rule({**o2, "gen": (0, "wrote x")}), c2),
             ((False, 'no id="qbox"'), []))
        o3, _ = sd(sentnote="", post=False, polls=(("GET", "/_rev"), ("GET", "/_approval")))
        case("behaviour 3: the page's script removed (only its polls, #sentnote unchanged) is NOT MET naming the "
             "missing POST",
             lambda: (lambda r: (r[0], "no POST to /questions" in r[1]))(tray_rule({**o3, "gen": (0, "wrote x")})),
             (False, True))
        o4, _ = sd(sentnote="Type a question first.", post=False, polls=(("POST", "/_stale"), ("GET", "/_rev")))
        case("behaviours 4-5: a send that returns early, the page's own POST /_stale poll firing, is NOT MET naming "
             "the POST, #sentnote and questions.md — a poll is never counted as the send",
             lambda: (lambda r: (r[0], "no POST to /questions" in r[1], "#sentnote reads 'Type a question first.'"
                                 in r[1], "questions.md" in r[1]))(tray_rule({**o4, "gen": (0, "wrote x")})),
             (False, True, True, True))
        o7a, _ = sd(alter=True)
        o7b, c7b = sd(status=404)
        case("behaviour 7: a body that does not open with the built file is served NOT MET; a 404 is served NOT MET "
             "and the tray is not driven",
             lambda: (served_rule(o7a), served_rule(o7b)[0], c7b, tray_rule({**o7b, "gen": (0, "wrote x")})[0]),
             ((False, f"GET /{PAGE_SLUG}: 200, the body does NOT open with the built file"), False, [], False))
        # Driven INSIDE the case: a mutant whose tray failure escapes serve_and_drive is a red case, never a suite crash.
        untrayed = (lambda url, marker: _not_run("the tray driver could not start: jsdom missing"),
                    lambda url, marker: (_ for _ in ()).throw(OSError(28, "No space left on device")))
        case("backlog #1016 CX-1: a tray that could not be driven — the driver raising NotRun, or OSError — keeps the "
             "served observation (MET) and carries why as the tray's own Failed, no sentinel key; item 3's rule "
             "reads it as NOT RUN, naming it",
             lambda: [(served_rule(o)[0], type(o.get("tray")).__name__, getattr(o.get("tray"), "why", None),
                       "not_run" in o, str(_raised_by(lambda o=o: tray_rule({**o, "gen": (0, "wrote x")}))))
                      for o in (sd(drive=dv)[0] for dv in untrayed)],
             [(True, "Failed", "the tray driver could not start: jsdom missing", False,
               "the tray driver could not start: jsdom missing"),
              (True, "Failed", "the tray could not be driven: OSError: [Errno 28] No space left on device", False,
               "the tray could not be driven: OSError: [Errno 28] No space left on device")])
        o8e, _ = sd(html="")
        # r2 CX-1: done item 6 is EVERY shipped suite (the spec), wave 1's with wave 2's — not `w2-suites-fresh`'s
        # wave-2-only population — run in a world that allows wave 1's programs.
        ran, worlds = [], []
        every = fetch_every_suite(Ctx(REPO, d), suites=lambda s: ["scripts/a.py", "scripts/b.py"],
                                  world=lambda c, n, allow: (worlds.append(tuple(allow)) or "W", "T"),
                                  child=lambda w, tr, argv, timeout: (ran.append((w, tr, argv)) or (0, "1/1 passed")))
        def shipped_fixture() -> list:
            """r3 CL-1: `_shipped_suites` over a git-inited copy of the map (cut to the two subsets' components, so
            no other component's files must exist) and those components' files — never over `REPO` itself: a tree
            with no `.git` (the mutation harness's copy) must still run this case."""
            t = Path(tempfile.mkdtemp(prefix="shipped-", dir=d))
            m = json.loads((REPO / MAP).read_text(encoding="utf-8"))
            m["subsets"] = {s: m["subsets"][s] for s in (WAVE2, SUBSET)}
            keep = {cid for s in m["subsets"].values() for cid in s["components"]}
            m["components"] = [c for c in m["components"] if c["id"] in keep]
            (t / MAP).parent.mkdir(parents=True)
            (t / MAP).write_text(json.dumps(m), encoding="utf-8")
            for rel in {f for c in m["components"] for f in c["files"]}:
                srcs = [p for p in (REPO / rel).rglob("*") if p.is_file()] if rel.endswith("/") else [REPO / rel]
                for p in srcs:
                    (t / p.relative_to(REPO)).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(p, t / p.relative_to(REPO))
            for argv in (["git", "init", "-q"], ["git", "add", "-A"],
                         ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "s"]):
                subprocess.run(argv, cwd=t, capture_output=True, check=True)
            return _shipped_suites(t)
        case("r2 CX-1: item 6 runs every shipped suite — wave 1's suites and wave 2's own are both listed, the list is "
             "the union of the two subsets' suites, item 6's fetch is fetch_every_suite, and each suite runs once with "
             "--self-test in ONE world allowing wave 1's programs",
             lambda: (lambda listed: (
                      set(STEP1_SUITES) <= set(listed), GENERATOR in listed, "scripts/backlog_vocab.py" in listed,
                      dict((n, f) for n, f, _ in WAVE2_OTHERS)[6] is fetch_every_suite, sorted(every["suites"]),
                      ran, worlds, set(ACCEPT_ALLOW) <= set(worlds[0])))(shipped_fixture()),
             (True, True, True, True, ["scripts/a.py", "scripts/b.py"],
              [("W", "T", ["scripts/a.py", "--self-test"]), ("W", "T", ["scripts/b.py", "--self-test"])],
              [tuple(ACCEPT_ALLOW)], True))

        def every_elsewhere():
            """fetch_every_suite over another ctx and other stand-ins: what each was asked, and what came back."""
            asked, built, ran2 = [], [], []
            got = fetch_every_suite(Ctx(d / "other-src", d / "other-scratch"),
                                    suites=lambda s: asked.append(s) or ["scripts/c.py"],
                                    world=lambda c, n, allow: (built.append((c.src, n)) or "W2", "T2"),
                                    child=lambda w, tr, argv, timeout: (ran2.append((w, tr, argv, timeout))
                                                                        or (1, "0/1 passed")))
            return asked, built, ran2, got
        case("fetch_every_suite (fixture variation): the suites are listed from the ctx's src, the world is built "
             "from that ctx, and each suite runs by the child it is handed in that world — its result returned "
             "unchanged",
             every_elsewhere,
             ([d / "other-src"], [(d / "other-src", "every")], [("W2", "T2", ["scripts/c.py", "--self-test"], 240)],
              {"suites": {"scripts/c.py": (1, "0/1 passed")}}))

        def sd_given():
            """serve_and_drive with a marker and a page handed in, then over a root the server does not serve."""
            r, other = page_root(), page_root(html=None)
            calls = []
            mine = serve_and_drive(_standin_serve(r), r, _standin_drive(calls=calls), marker="w2-tray-given",
                                   page=str(r / f"{PAGE_SLUG}.html"))
            elsewhere = serve_and_drive(_standin_serve(r), other, _standin_drive(), page=str(other / "x.html"))
            return ([m for _, m in calls], mine["marker_in_questions"], mine["same_page"], mine["body_is_file"],
                    elsewhere["same_page"], elsewhere["body_is_file"], elsewhere["marker_in_questions"])
        case("serve_and_drive (fixture variation): a marker handed in is the one driven and found in questions.md; a "
             "page handed in that IS the built file is the same page; a root other than the served one has no built "
             "file to open the body with and no questions.md holding the marker",
             sd_given, (["w2-tray-given"], True, True, True, False, False, False))

        def slug_given():
            """The same root driven for the page named by `slug`, and for the default one."""
            r, calls = page_root(), []
            (r / "features.html").write_text(QBOX_PAGE, encoding="utf-8")
            page, drive = str(r / "features.html"), _standin_drive(calls=calls)
            one = serve_and_drive(_standin_serve(r), r, drive, page=page, slug="features")
            other = serve_and_drive(_standin_serve(r), r, drive, page=page)
            return [urllib.parse.urlsplit(u).path for u, _ in calls], one["same_page"], other["same_page"]
        case("explain wave 3 P4: serve_and_drive given a page's name drives that page and compares its file, not the backlog's",
             slug_given, (["/features", f"/{PAGE_SLUG}"], True, False))
        case("r1 CL-8: an EMPTY built file is served NOT MET — every body opens with zero bytes",
             lambda: served_rule(o8e), (False, f"GET /{PAGE_SLUG}: 200, the body does NOT open with the built file"))
        # Step 6 (architecture review 2026-12-22): the server is owned by the claim its start's parent writes. (a) A
        # start interrupted AFTER its claim — a daemon listening in a session of its own, then a hang — still gets the
        # teardown; (b) a start that succeeds and a --stop that fails still has its claimed server ended.
        # The claimer holds a `Lifeline` from before its fork, so its daemon ends whatever became of the start; with
        # `dies` it exits once the daemon listens, before any claim: the window a slow start (load) is interrupted in.
        claimer = ("import json, os, pathlib, socket, subprocess, sys, time\nport = int(sys.argv[1])\n"
                   "life = socket.create_connection(('127.0.0.1', int(sys.argv[3])))\n"
                   "daemon = ('import select, socket, sys\\nlife = socket.socket(fileno=int(sys.argv[2]))\\n"
                   "s = socket.socket()\\ns.setsockopt(socket.SOL_SOCKET, "
                   "socket.SO_REUSEADDR, 1)\\ns.bind((\"127.0.0.1\", int(sys.argv[1])))\\ns.listen()\\n"
                   "while life not in select.select([s, life], [], [])[0]:\\n    s.accept()[0].close()\\n')\n"
                   "d = subprocess.Popen([sys.executable, '-c', daemon, str(port), str(life.fileno())], "
                   "start_new_session=True, pass_fds=[life.fileno()], "
                   "stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n"
                   "pathlib.Path(sys.argv[2]).write_text(str(d.pid))\n"
                   "while d.poll() is None:\n    try:\n"
                   "        socket.create_connection(('127.0.0.1', port), 0.2).close()\n"
                   "        break\n    except OSError:\n        time.sleep(0.02)\n"
                   "if sys.argv[4] == 'dies':\n    sys.exit(5)\n"
                   "stamp = subprocess.run(['ps', '-o', 'lstart=,args=', '-p', str(d.pid)], capture_output=True, "
                   "text=True).stdout.strip()\n"
                   "pathlib.Path(os.environ['EXPLAINER_SERVE_CLAIM']).write_text(json.dumps({'pid': d.pid, "
                   "'token': 't' * 32, 'stamp': stamp}))\ntime.sleep(60)\n")

        def interrupted(how):
            """A start whose daemon listens, then `claims` it and hangs, or `dies` unclaimed: (what `served()` raised,
            the --stop ran, the daemon is alive, its port answers) as the teardown left them, then whether the daemon
            is gone once this case's own `Lifeline` is cut — on every way out of the case (backlog #1023)."""
            port, mark, stopped, line = free_port(), d / f"{how}.pid", d / f"{how}.stop", Lifeline()

            def launch(argv, p, is_start):
                if is_start:
                    return [sys.executable, "-c", claimer, str(p), str(mark), str(line.port), how], d, \
                        dict(os.environ)
                return [sys.executable, "-c", f"open({str(stopped)!r}, 'w').write('stop')"], d, dict(os.environ)

            def enter():
                with served(d, launch=launch, find_port=lambda: port, timeout={"claims": 5, "dies": 60}[how]):
                    pass
            says = {"claims": f"`{SERVER}` did not finish within 5 s; it was sent SIGINT",
                    "dies": f"the teardown: port {port} still answers and no claim names what holds it"}[how]
            try:
                said = str(_raised_by(enter))
                pid = int(mark.read_text())
                left = said.startswith(says) or said, stopped.exists(), _pid_alive(pid), socket_answers(port)
            finally:
                cut = line.end()
            return *left, cut and _gone_soon(pid) and not socket_answers(port)
        case("r1 CX-4 / step 6: a start interrupted AFTER its claim (a timeout, a daemon listening) still gets the "
             "teardown — --stop runs, the claimed daemon is ended and waited for, the port is silent — and the NotRun "
             "still reaches the caller",
             lambda: interrupted("claims"), (True, True, False, False, True))
        case("backlog #1023: a start that dies BEFORE its claim leaves a daemon the teardown can only report (no claim "
             "names it) — and that daemon is gone, its port silent, when the case that started it ends",
             lambda: interrupted("dies"), (True, True, True, True, True))

        def claimer_alone():
            """The claimer's rc when its daemon ends before it listens, as when the suite is killed then: here its port
            is held, bound and silent, so the daemon cannot take it."""
            line = Lifeline()
            with socket.socket() as holder:
                holder.bind(("127.0.0.1", 0))
                try:
                    return subprocess.run([sys.executable, "-c", claimer, str(holder.getsockname()[1]),
                                           str(d / "alone.pid"), str(line.port), "dies"], cwd=d, timeout=30,
                                          stdin=subprocess.DEVNULL, capture_output=True).returncode
                except subprocess.TimeoutExpired:
                    return "still up"
                finally:
                    line.end()
        case("backlog #1023 r3: a start whose daemon ended before it listened stops waiting for it, so a suite killed at "
             "that moment leaves no start waiting for good", claimer_alone, 5)

        def lifelines():
            """A lifeline held by a peer that does not leave, one nothing took, and one whose peer has left."""
            held, untaken, left = Lifeline(), Lifeline(), Lifeline()
            with socket.create_connection(("127.0.0.1", held.port)):
                stays = held.end(wait=0.3)
            socket.create_connection(("127.0.0.1", left.port)).close()
            return stays, untaken.end(wait=0.3), left.end()
        case("backlog #1023: a lifeline still held after the wait, or never taken, is never reported as ended; one whose "
             "holder left is", lifelines, (False, False, True))

        def many_descriptors():
            """A child process with more than 1,024 descriptors open, so the suite's own limit is never changed: (its
            rc, then what it printed). It keeps a lifeline with one holder, takes another, and then lives by the
            stand-ins' own `end_with_the_suite` until a lifeline numbered above 1,023 is cut: rc 0, or 7 if it is not."""
            src = ("import importlib.util, os, resource, socket, sys, time\n"
                   "hard = resource.getrlimit(resource.RLIMIT_NOFILE)[1]\n"
                   "try:\n    resource.setrlimit(resource.RLIMIT_NOFILE, (2048, hard))\n"
                   "except (OSError, ValueError) as e:\n"
                   "    sys.exit(print(f'CANNOT RUN: 2048 descriptors are not allowed here (hard limit {hard}): {e}') or 2)\n"
                   "spec = importlib.util.spec_from_file_location('child_suite', sys.argv[1])\n"
                   "m = sys.modules['child_suite'] = importlib.util.module_from_spec(spec)\n"
                   "spec.loader.exec_module(m)\nline = m.Lifeline()\nline.keep()\n"
                   "first = socket.create_connection(('127.0.0.1', line.port))\nearly = m._taken(line.port)\n"
                   "many = [os.dup(0) for _ in range(1050)]\n"
                   "print(early, m._taken(line.port), m._stays(first), flush=True)\n"
                   "exec(m.SUITE_LIFE.replace('SUITE_PORT', str(line.port)))\n"
                   "own, end = socket.socketpair()\nend_with_the_suite(own)\ntime.sleep(0.3)\n"
                   "print('up', own.fileno() > 1023, flush=True)\nend.close()\ntime.sleep(10)\nsys.exit(7)\n")
            r = subprocess.run([sys.executable, "-c", src, __file__], stdin=subprocess.DEVNULL, capture_output=True,
                               text=True, timeout=60, env={**os.environ, "TMPDIR": str(d)})
            return r.returncode, r.stdout
        case("backlog #1023 r2 CX-1: with more than 1,024 descriptors open a kept lifeline keeps its holder and takes a "
             "new one, and a stand-in still ends when its own is cut", many_descriptors, (0, "True True True\nup True\n"))

        def accept_fails():
            """A kept lifeline whose accept fails for half a second as Linux fails one with no descriptor left, the
            connection still queued (macOS drops it): (the holder it had stays, the queue is served afterwards, the
            thread tried again but did not spin)."""
            class Full(socket.socket):
                full, tries = False, 0

                def accept(self):
                    if self.full:
                        self.tries += 1
                        raise OSError(errno.EMFILE, os.strerror(errno.EMFILE))
                    return super().accept()
            line = Lifeline()
            line.listener = Full(fileno=line.listener.detach())
            line.keep()
            with socket.create_connection(("127.0.0.1", line.port)) as first:
                early = _taken(line.port)
                line.listener.full = True
                with socket.create_connection(("127.0.0.1", line.port)):
                    time.sleep(0.5)
                    line.listener.full = False
                    return early, _taken(line.port), _stays(first), 0 < line.listener.tries < 50
        case("backlog #1023 r2 CX-1: a kept lifeline whose accept fails keeps the holder it has, takes the next one, and "
             "does not spin", accept_fails, (True, True, True, True))

        def raised_over_leftover(exc):
            """What escapes `served()` when its block raises `exc` while a listener no claim names holds the port —
            the teardown has something left (its class, its text, and whether a note names the teardown)."""
            port = free_port()
            lsn = socket.socket()
            lsn.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

            def launch(argv, p, is_start):     # a start that forks nothing, a --stop that stops nothing
                return [sys.executable, "-c", "pass"], d, dict(os.environ)
            got = None
            try:
                try:
                    with served(d, launch=launch, find_port=lambda: port, timeout=30):
                        lsn.bind(("127.0.0.1", port))
                        lsn.listen()
                        raise exc
                except BaseException as e:  # noqa: BLE001 — what escaped is the observation
                    got = e
            finally:
                lsn.close()
            return (type(got).__name__, str(got).split(":")[0],
                    any(n.startswith(f"the teardown: port {port} still answers") for n in getattr(got, "__notes__", ())))
        case("backlog #1016 r1 CL-1: a KeyboardInterrupt or SystemExit raised in served()'s block while the teardown "
             "leaves a listener behind still propagates, carrying the leftover as a note; an ordinary exception there "
             "is replaced by the teardown's CannotRun",
             lambda: [raised_over_leftover(e) for e in (KeyboardInterrupt("Ctrl-C"), SystemExit(3),
                                                        RuntimeError("a defect"))],
             [("KeyboardInterrupt", "Ctrl-C", True), ("SystemExit", "3", True), ("CannotRun", "the teardown", False)])

        def interrupted_stop(first):
            """What escapes `served()` when the teardown's `--stop` is interrupted by a Ctrl-C (`launch` raising it for
            the --stop, the seam where the --stop runs) while a listener no claim names holds the port — after the
            block returned (`first` None) or while the block's own `first` raise unwinds. The note proves end_claimed
            still ran (backlog #1016 r3 CL-3)."""
            port = free_port()
            lsn = socket.socket()
            lsn.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

            def launch(argv, p, is_start):     # a start that forks nothing; the --stop is a second Ctrl-C
                if not is_start:
                    raise KeyboardInterrupt("second")
                return [sys.executable, "-c", "pass"], d, dict(os.environ)
            got = None
            try:
                try:
                    with served(d, launch=launch, find_port=lambda: port, timeout=30):
                        lsn.bind(("127.0.0.1", port))
                        lsn.listen()
                        if first is not None:
                            raise first
                except BaseException as e:  # noqa: BLE001 — what escaped is the observation
                    got = e
            finally:
                lsn.close()
            return (type(got).__name__, str(got).split(":")[0],
                    any(n.startswith(f"the teardown: port {port} still answers") for n in getattr(got, "__notes__", ())))
        case("backlog #1016 r3 CL-3: a second Ctrl-C during the teardown's --stop still runs end_claimed — the "
             "interrupt propagates carrying the leftover as a note — after a block that returned and over a block's "
             "own Ctrl-C or ordinary raise",
             lambda: [interrupted_stop(e) for e in (None, KeyboardInterrupt("first"), RuntimeError("a defect"))],
             [("KeyboardInterrupt", "second", True)] * 3)

        def real_server():
            """The one real-server case (§3.4 step 10): the SHIPPED server, its scripts copied into a temp tree whose
            HOME is its own, started through `served()` on an ephemeral port. NOT RUN, named, where `ps` or `lsof` is
            missing — a red case, never a pass."""
            missing = [p for p in ("ps", "lsof") if shutil.which(p) is None]
            if missing:
                return f"NOT RUN: the real-server case needs {', '.join(missing)}, absent from PATH"
            t = d / "real-server"
            (t / "scripts").mkdir(parents=True)
            for f in (REPO / "scripts").glob("*.py"):
                shutil.copy2(f, t / "scripts" / f.name)
            port = free_port()
            try:
                with served(t, find_port=lambda: port) as st:
                    pid = int(re.search(r"\(pid (\d+)\)", st.out).group(1))
                    named = (_serve().read_claim(st.claim) or (None,))[0] == pid
                    up = socket_answers(st.port)
                return st.rc, up, named, _pid_alive(pid), socket_answers(st.port), (t / "home").is_dir()
            finally:
                _stop_if_up(t, port)
        case("step 10: the shipped server, started through served() under a temp HOME, answers, its claim names the "
             "pid it printed, and it is gone — the port silent — the moment the block returns",
             real_server, (0, True, True, False, False, True))

        def failed_stop():
            t = d / "failed-stop"
            (t / "scripts").mkdir(parents=True)
            (t / SERVER).write_text(standin(STANDIN_SERVER))
            port, line = free_port(), Lifeline()

            def launch(argv, p, is_start):
                if is_start:
                    return [sys.executable, *argv], t, {**_env(t, p, None), "STANDIN_LIFELINE": str(line.port)}
                return [sys.executable, "-c", "import sys; sys.exit(1)"], t, dict(os.environ)
            try:
                with served(t, launch=launch, find_port=lambda: port) as s:
                    pid = int(re.search(r"\(pid (\d+)\)", s.out).group(1))
                    up = socket_answers(port)
                return up, _pid_alive(pid), socket_answers(port)
            finally:
                line.end()      # backlog #1023: a teardown that left it alive is a red case, never an orphan
        case("step 6: a --stop that fails still ends the claimed server, and waits for it — gone the moment the block "
             "returns, the port silent",
             failed_stop, (True, False, False))
        case("behaviour 8: a world's tree with no server file is NotRun 'no server file'",
             lambda: str(_raised_by(lambda: world_served(None, page_root()))).startswith("no server file"), True)

        def world_served_reads():
            """(the start bin's `ps` is `sh` when handed `sh`, its `ps` when handed a missing program, what entering
            the block raises when its port finder cannot find a port) over a stand-in world and a tree WITH a server
            file. Nothing is started: the block raises before it starts anything."""
            w = d / "ws-world"
            (w / "bin").mkdir(parents=True)
            os.symlink(sys.executable, w / "bin" / "python3")
            world = types.SimpleNamespace(root=w, bindir=w / "bin", env={"PATH": ""})
            t = d / "ws-tree"
            (t / "scripts").mkdir(parents=True)
            (t / SERVER).write_text("", encoding="utf-8")

            def ps_link(ps):
                before = set(w.glob("start-bin-*"))
                world_served(world, t, ps=ps)
                (made,) = set(w.glob("start-bin-*")) - before
                return os.path.realpath(made / "ps") if (made / "ps").exists() else None
            with_sh, with_none = ps_link("sh"), ps_link("no-such-program-for-the-claim")
            refused = _raised_by(lambda: world_served(world, t, find_port=lambda: _not_run("no free port")).__enter__())
            return with_sh == os.path.realpath(shutil.which("sh")), with_none, type(refused).__name__, str(refused)
        case("world_served (fixture variation): the start bin links the `ps` it is handed (`sh`; a missing program "
             "links none), and the block takes its port from the finder it is handed — one that finds none raises "
             "NotRun naming it, before anything starts",
             world_served_reads, (True, None, "NotRun", "no free port"))

    finally:
        shutil.rmtree(d, ignore_errors=True)


def _tray_accept_cases(case):
    """Plan Task 15 step 4's behaviours 8-11: `accept_wave2` over a stand-in world, tree, generator and drive."""
    d = Path(tempfile.mkdtemp(prefix="w2-tray-"))
    try:
        Iso = StandinIso

        def stub_tree(server=True, under_home=False):
            def build(dst, world):
                dst.mkdir(parents=True)
                if server:      # the wave-1 server and the three modules it imports, nothing else
                    (dst / "scripts").mkdir()
                    for f in (SERVER, "scripts/ask_answerer.py", "scripts/page_chrome.py", "scripts/page_markup.py"):
                        shutil.copy(REPO / f, dst / f)
                if under_home:
                    os.symlink(world.home, dst / "docs")
                return dst
            return build

        def gen_at(where):
            def gen(world, tree):
                out = (world.home / "explainers") if where == "home" else tree / PAGE_ROOT
                out.mkdir(parents=True, exist_ok=True)
                (out / f"{PAGE_SLUG}.html").write_text(QBOX_PAGE, encoding="utf-8")
                return 0, f"wrote {out / f'{PAGE_SLUG}.html'}  (0 rows)"
            return gen
        met_item = lambda o: (True, "met")      # noqa: E731
        all_met = tuple((n, lambda c: {}, met_item) for n in (1, 4, 5, 6))
        mixed = ((1, lambda c: {}, met_item), (4, lambda c: {}, lambda o: (False, "a planted marker leaked")),
                 (5, lambda c: _not_run("no world for it"), met_item), (6, lambda c: {}, met_item))

        def acc(name, **kw):
            kw.setdefault("tree", stub_tree())
            kw.setdefault("gen", gen_at("root"))
            kw.setdefault("drive", _standin_drive())
            kw.setdefault("others", all_met)
            # Most acceptances below run OUTSIDE their case's lambda, so one that raises would end the whole suite as
            # an unattributed traceback, no case red (a kill proof found three such mutants, 12-22). A raise is
            # returned instead as an acceptance whose rc and every line are the RAISED text: each case reading it is
            # red, named, carrying the message.
            try:
                return accept_wave2(d / name, iso=Iso(), **kw)
            except Exception as e:  # noqa: BLE001 — a crash is a red case, never a pass and never a suite traceback
                return Accepted(_raised(e), [_raised(e)] * 12, [])
        a0 = acc("all-met")
        case("behaviour 11: a run where every item holds prints seven ITEM lines, each MET with its reason, and "
             "'acceptance: rc 0 — every item MET'; the server is gone when it returns",
             lambda: (a0.rc, [ln.split(":")[0] for ln in a0.lines[:7]], [ln.split(": ")[1].startswith("MET — ") for ln in a0.lines[:7]],
                      a0.lines[-1]),
             (0, [f"ITEM {n} {WAVE2_ITEMS[n]}" for n in range(1, 8)], [True] * 7, "acceptance: rc 0 — every item MET"))
        # Called DIRECTLY, inside the case (not through `acc`, whose `**kw` the fixture-variation guard cannot read):
        # this is the suite's one call site that hands accept_wave2 a `ps` of its own.
        case("step 4 / backlog #1016 CX-3: in a world whose start has no `ps`, the server cannot claim its child, and "
             "the acceptance is rc 2 with item 7 CANNOT RUN quoting the server's 'could not claim' line — never item 7 "
             "NOT MET, never the NOT RUN of an observation",
             lambda: (lambda anp: (
                 anp.rc, anp.lines[6].startswith(f"ITEM 7 {WAVE2_ITEMS[7]}: CANNOT RUN — the server could not "
                                                 "claim the child it forked: FAIL: forked pid "),
                 "could not claim it in" in anp.lines[6],
                 anp.lines[-1].startswith("acceptance: rc 2 — CANNOT RUN: item 3, 7")))(
                 accept_wave2(d / "no-ps", iso=Iso(), tree=stub_tree(), gen=gen_at("root"), drive=_standin_drive(),
                              others=all_met, ps="no-such-program-for-the-claim")),
             (2, True, True, True))
        def judged_then_raise():
            """(rc, each stdout line up to its ' — ') of `accept_main` over wave 2's own acceptance whose item 4 raises
            a class nobody names AFTER items 2, 7, 3 and 1 were judged — item 1 NOT MET."""
            raising = ((1, lambda c: {}, lambda o: (False, "a planted marker leaked")),
                       (4, lambda c: (_ for _ in ()).throw(ValueError("boom")), met_item),
                       (5, lambda c: {}, met_item), (6, lambda c: {}, met_item))
            wave = Wave(WAVE2, (), None, lambda w, p, judged: accept_wave2(
                w, p, iso=Iso(), tree=stub_tree(), gen=gen_at("root"), drive=_standin_drive(), others=raising,
                judged=judged))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = accept_main(["--world", str(d / "judged-raise"), "--port", str(free_port())], wave)
            return rc, [ln.split(" — ")[0] for ln in out.getvalue().splitlines()]
        case("backlog #1016 CX-2: an acceptance that raises after items were judged prints every judged line — a judged "
             "NOT MET stays visible — then the CANNOT RUN line, rc 2",
             judged_then_raise,
             (2, [f"ITEM 1 {WAVE2_ITEMS[1]}: NOT MET", f"ITEM 2 {WAVE2_ITEMS[2]}: MET", f"ITEM 3 {WAVE2_ITEMS[3]}: MET",
                  f"ITEM 7 {WAVE2_ITEMS[7]}: MET", "CANNOT RUN: ValueError: boom"]))
        def interrupted_with_note():
            """(rc, stdout lines) of `accept_main` over an acceptance that raises a KeyboardInterrupt carrying the
            note `served()` attaches when its teardown leaves a listener behind (backlog #1016 r1 CL-1)."""
            def accept(w, p, judged):
                e = KeyboardInterrupt()
                e.add_note("the teardown: port 12345 still answers")
                raise e
            out = io.StringIO()
            try:
                with contextlib.redirect_stdout(out):
                    rc = accept_main(["--world", str(d / "interrupt-note")], Wave(WAVE2, (), None, accept))
            except BaseException as e:  # noqa: BLE001 — what escaped accept_main is the case's red, never the suite's end
                # (PR #795 CI: with the seam narrowed to Exception, the KeyboardInterrupt ended the whole suite rc 130,
                # which the mutation harness reads as not caught — backlog #1016 CX-2's mutation SURVIVED)
                rc = f"ESCAPED {type(e).__name__}"
            return rc, out.getvalue().splitlines()
        case("backlog #1016 r2 CX-1: a KeyboardInterrupt carrying the teardown's leftover as a note ends the "
             "acceptance rc 2 with the CANNOT RUN line naming the note — the listener left behind is never lost",
             interrupted_with_note,
             (2, ["CANNOT RUN: KeyboardInterrupt; the teardown: port 12345 still answers"]))

        def outermost(exc):
            """(rc, stdout lines) of `accept_main` run as the CLI runs it — its `isolated()` the OUTERMOST, the
            process's isolation depth reset to 0 for the call and restored after — over an acceptance raising `exc`.
            Every other accept_main case runs nested in the suite's own `isolated()`, where its reporter neither
            prints nor rewrites (backlog #1016 r3 CL-1 / CL-2)."""
            import fixture_git     # noqa: E402 — its depth counter is the one the reporter reads
            def accept(w, p, judged):
                raise exc
            depth, out = fixture_git._DEPTH, io.StringIO()
            saved, depth[0] = depth[0], 0
            try:
                with contextlib.redirect_stdout(out):
                    rc = accept_main(["--world", str(d / "outermost")], Wave(WAVE2, (), None, accept))
            except BaseException as e:  # noqa: BLE001 — what escaped accept_main is the case's red
                rc = f"ESCAPED {type(e).__name__}"
            finally:
                depth[0] = saved
            return rc, out.getvalue().splitlines()

        def noted(e):
            e.add_note("the teardown: port 12345 still answers")
            return e
        case("backlog #1016 r3 CL-1 / CL-2: run as the CLI runs it (its isolated() the outermost), an acceptance "
             "raising SystemExit() or SystemExit(0) carrying the teardown's note, or a ValueError, prints exactly one "
             "CANNOT RUN line naming the raise as raised and its note, rc 2 — never 'SystemExit: 1', never the "
             "suite's '[FAIL] the suite ended early' line",
             lambda: [outermost(noted(SystemExit())), outermost(noted(SystemExit(0))), outermost(ValueError("boom"))],
             [(2, ["CANNOT RUN: SystemExit; the teardown: port 12345 still answers"]),
              (2, ["CANNOT RUN: SystemExit: 0; the teardown: port 12345 still answers"]),
              (2, ["CANNOT RUN: ValueError: boom"])])
        am = acc("mixed", others=mixed)
        case("behaviour 11: an item NOT MET and an item NOT RUN are each named on their own line, and NOT RUN makes "
             "the run rc 2",
             lambda: (am.rc, am.lines[3], am.lines[4], am.lines[-1]),
             (2, f"ITEM 4 {WAVE2_ITEMS[4]}: NOT MET — a planted marker leaked",
              f"ITEM 5 {WAVE2_ITEMS[5]}: NOT RUN — no world for it", "acceptance: rc 2 — NOT RUN: item 5; NOT MET: item 4"))
        def with_page(dst, world):
            tree = stub_tree()(dst, world)
            gen_at("root")(world, tree)
            return tree
        prints = lambda w, t: (0, f"wrote {t / PAGE_ROOT / PAGE_SLUG}.html  (0 rows)")      # noqa: E731
        a_old, a_again = acc("old-page", tree=with_page, gen=prints), acc("page-again", tree=with_page)
        case("backlog #1150: in the acceptance, a generator that only prints its line over an earlier page is item 2 NOT MET and "
             "says so, rc 1; one that writes its page over an earlier one is MET, rc 0",
             lambda: [(a.rc, a.lines[1].endswith(", the generator: this run did not write the page"), ": MET — " in a.lines[1])
                      for a in (a_old, a_again)], [(1, True, False), (0, False, True)])
        ah = acc("home", gen=gen_at("home"))
        case("behaviour 9: a generator that writes to <HOME>/explainers is item 2 NOT MET naming the old destination, "
             "and items 3 and 7 NOT MET (nothing was served); the run is rc 1",
             lambda: (ah.rc, [ln.split(": ")[1].split(" — ")[0] for ln in ah.lines[:7]],
                      "explainers/backlog-table.html" in ah.lines[1]),
             (1, ["MET", "NOT MET", "NOT MET", "MET", "MET", "MET", "NOT MET"], True))
        case("behaviour 9: a tree whose page root lies under the world's HOME is CANNOT RUN, rc 2, before anything runs",
             lambda: (lambda g: (g.rc, g.lines[0].startswith("CANNOT RUN: the world's HOME "),
                                 g.lines[0].endswith("are not disjoint")))(acc("disjoint", tree=stub_tree(under_home=True))),
             (2, True, True))
        case("behaviour 8: a tree with no server file is CANNOT RUN, rc 2, naming it; a port finder that cannot find a "
             "port is CANNOT RUN, rc 2",
             lambda: ((lambda g: (g.rc, g.lines))(acc("no-server", tree=stub_tree(server=False))),
                      (lambda g: (g.rc, g.lines))(accept_wave2(d / "no-port", iso=Iso(), tree=stub_tree(),
                                                               find_port=lambda: _not_run("no free port")))),
             ((2, [f"CANNOT RUN: no server file: the world's tree has no {SERVER}"]), (2, ["CANNOT RUN: no free port"])))

        case("accept_wave2 (fixture variation): it builds its world with the isolation it is HANDED, and loads one by "
             "`load` only when handed none — a handed iso, and a loaded one, whose world cannot be built are each "
             "CANNOT RUN, rc 2, naming why",
             lambda: [(lambda g: (g.rc, g.lines))(g) for g in (
                 accept_wave2(d / "iso-handed", iso=RefusingStandinIso(), tree=stub_tree()),
                 accept_wave2(d / "iso-loaded", load=RefusingStandinIso, tree=stub_tree()))],
             [(2, ["CANNOT RUN: the wave-2 world cannot be built: no sandbox here"])] * 2)
        case("accept_wave2 (fixture variation): the default tree is built from the `src` it is handed — a src with no "
             "shipped template is CANNOT RUN, rc 2, naming that src's template",
             lambda: (lambda g: (g.rc, len(g.lines), g.lines[0].startswith("CANNOT RUN: FileNotFoundError: "),
                                 str(d / "no-such-src" / TEMPLATE) in g.lines[0]))(
                 accept_wave2(d / "src-elsewhere", iso=Iso(), src=d / "no-such-src")),
             (2, 1, True, True))
        busy = d / "busy"
        busy.mkdir()
        (busy / "x").write_text("x")
        case("behaviour 10: --world not empty, or inside this repository, is refused as wave 1 refuses it — rc 2, the "
             "same words — and the one not empty keeps just what it held",
             lambda: (accept_wave2(busy, iso=Iso(), tree=stub_tree()).lines,
                      accept_wave2(UNMAKEABLE, iso=Iso(), tree=stub_tree()).lines, sorted(p.name for p in busy.iterdir())),
             ([f"CANNOT RUN: --world {busy.resolve()} is not an empty directory"],
              [f"CANNOT RUN: --world {UNMAKEABLE} is inside this repository; the world must lie outside it"], ["x"]))

        def gen_both(world, tree):      # the page under the root AND the old <HOME>/explainers copy
            gen_at("home")(world, tree)
            return gen_at("root")(world, tree)

        def gen_nofile(world, tree):    # says it wrote the page under the root; wrote nothing
            return 0, f"wrote {tree / PAGE_ROOT / f'{PAGE_SLUG}.html'}  (0 rows)"
        item_word = lambda g, n: g.lines[n - 1].split(": ")[1].split(" — ")[0]      # noqa: E731
        a_both, a_none = acc("both", gen=gen_both), acc("nofile", gen=gen_nofile)
        case("r1 CL-1 / CX-3: item 2 is NOT MET when the page lands under the root AND <HOME>/explainers holds the old "
             "copy (named), and when the generator names a page under the root but no file is there (said)",
             lambda: ((item_word(a_both, 2), a_both.lines[1].endswith("<HOME>/explainers/backlog-table.html EXISTS")),
                      (item_word(a_none, 2), a_none.lines[1].endswith("and no file is at it"))),
             (("NOT MET", True), ("NOT MET", True)))
        timed = f"`{GENERATOR}` did not finish within 120 s in the wave-2 world"
        # The acceptance runs INSIDE the case, as r2 CX-4's do: a boundary whose catch is gone raises there, a red
        # CASE, never a traceback that ends the whole suite unattributed (a kill proof found the latter, 12-22).
        case("r1 CX-5 / r3 CL-2: a generator that did not finish is items 2, 3 and 7 NOT RUN naming it, the other "
             "items still judged, rc 2 — never a traceback",
             lambda: (lambda a_to: (a_to.rc, a_to.lines[1], a_to.lines[2], item_word(a_to, 1), a_to.lines[-1]))(
                 acc("gen-timeout", gen=lambda w, tr: _not_run(timed))),
             (2, f"ITEM 2 {WAVE2_ITEMS[2]}: NOT RUN — {timed}", f"ITEM 3 {WAVE2_ITEMS[3]}: NOT RUN — {timed}", "MET",
              "acceptance: rc 2 — NOT RUN: item 2, 3, 7"))

        def gen_failed(world, tree):    # writes the page and says so, then exits 1
            said = gen_at("root")(world, tree)[1]
            return 1, f"{said}\nboom"
        a_f = acc("gen-failed", gen=gen_failed)
        case("r1 CL-4: a generator that wrote the page but exited 1 is item 3 NOT MET naming the generator, although "
             "the page was served and its tray worked",
             lambda: (item_word(a_f, 7), a_f.lines[2]),
             ("MET", f"ITEM 3 {WAVE2_ITEMS[3]}: NOT MET — the generator did not write the first page: "
                     f"{_said_out(1, 'boom')}"))

        # r2 CX-3: items 2 and 7 observe ONE page. A generator that reports and writes another file while leaving a
        # backlog-table.html behind satisfies item 2; item 7 must not read MET over the file it did not accept.
        def gen_two(world, tree):
            gen_at("root")(world, tree)
            other = tree / PAGE_ROOT / "w2-other-page.html"
            other.write_text(QBOX_PAGE, encoding="utf-8")
            return 0, f"wrote {other}  (0 rows)"

        def gen_unnamed(world, tree):   # writes backlog-table.html, names nothing
            gen_at("root")(world, tree)
            return 0, "done"
        a_two, a_unnamed = acc("two-files", gen=gen_two), acc("unnamed", gen=gen_unnamed)
        case("r2 CX-3: item 7 judges the page item 2 accepted — a reported w2-other-page.html beside a stray "
             "backlog-table.html is item 2 MET and item 7 NOT MET, naming it; a generator that names no page is item 7 "
             "NOT MET too",
             lambda: (item_word(a_two, 2), item_word(a_two, 7),
                      a_two.lines[6].endswith(f"w2-other-page.html) is NOT the file served at /{PAGE_SLUG}"),
                      item_word(a_unnamed, 7), "(none named) is NOT the file served" in a_unnamed.lines[6]),
             ("MET", "NOT MET", True, "NOT MET", True))

        # r2 CX-4: an OSError at each remaining boundary — running the generator, serving the page, making the items'
        # scratch — is a named NOT RUN and rc 2, never a traceback.
        def gen_oserror(world, tree):
            raise PermissionError(13, "Permission denied", str(tree / GENERATOR))

        def serve_oserror(name):
            """`acc(name)` whose serve's own read of the world's questions.md raises PermissionError, an OSError
            outside the tray's observation (a driver's own OSError is the tray's, CX-1). Injected AT that read —
            `Path.read_text` raising for that one path, restored in `finally` — never by `chmod 0`, which root can
            still read (backlog #1016 r1 CX-1 / CL-2)."""
            q, real = os.path.realpath(d / name / "tree" / PAGE_ROOT / "questions.md"), Path.read_text

            def read_text(self, *a, **kw):
                if os.path.realpath(self) == q:
                    raise PermissionError(13, "Permission denied", str(self))
                return real(self, *a, **kw)
            Path.read_text = read_text
            try:
                return acc(name)
            finally:
                Path.read_text = real

        def gen_blocks_scratch(world, tree):
            (tree.parent / "items").write_text("in the way", encoding="utf-8")
            return gen_at("root")(world, tree)
        # The acceptances run INSIDE the case: a boundary whose catch is gone raises there, a red CASE the mutation
        # harness can read, never a raise that ends the suite.
        case("r2 CX-4: an OSError running the generator is items 2 and 3 NOT RUN naming it; one serving the page is "
             "items 7 and 3 NOT RUN naming it; one making the items' scratch is items 1, 4, 5 and 6 NOT RUN naming "
             "it — each rc 2",
             lambda: (lambda a_go, a_so, a_sc: (
                      (a_go.rc, a_go.lines[1].split(" — ", 1)[1].startswith("the generator could not be run: "
                                                                            "PermissionError"),
                       item_word(a_go, 3)),
                      (a_so.rc, item_word(a_so, 7), "the page could not be served: PermissionError: [Errno 13] "
                                                    "Permission denied: " in a_so.lines[6],
                       item_word(a_so, 3)),
                      (a_sc.rc, [item_word(a_sc, n) for n in (1, 4, 5, 6)],
                       "the items' scratch directory" in a_sc.lines[0] and "FileExistsError" in a_sc.lines[0])))(
                 acc("os-gen", gen=gen_oserror), serve_oserror("os-serve"),
                 acc("os-scratch", gen=gen_blocks_scratch)),
             ((2, True, "NOT RUN"), (2, "NOT RUN", True, "NOT RUN"), (2, ["NOT RUN"] * 4, True)))

        # step 8 (§3.2): every failed observation is NOT RUN on exactly the items that read it, named, rc 2 — the
        # one `attempt` driven at five inputs: the generator raising NotRun and OSError, the serve raising NotRun (its
        # start could not claim the child) and OSError, the scratch an OSError.
        def not_run_items(a):
            return a.rc, [n for n in WAVE2_ITEMS if item_word(a, n) in ("NOT RUN", "CANNOT RUN")]
        case("step 8: a generator raising NotRun or OSError is items 2, 3 AND 7 NOT RUN (r3 CL-2); a serve raising "
             "NotRun or OSError is items 7 and 3; a scratch that could not be made is items 1, 4, 5 and 6; a tray that "
             "could not be driven (its driver raising NotRun or OSError, backlog #1016 CX-1) is item 3 alone — each rc "
             "2, each item naming the one failure",
             lambda: [(not_run_items(a), len({a.lines[n - 1].split(" — ", 1)[1] for n in not_run_items(a)[1]}))
                      for a in (acc("s8-gen-notrun", gen=lambda w, tr: _not_run(timed)),
                                acc("s8-gen-os", gen=gen_oserror),
                                acc("s8-serve-notrun", ps="no-such-program-for-the-claim"),
                                serve_oserror("s8-serve-os"),
                                acc("s8-scratch-os", gen=gen_blocks_scratch),
                                acc("s8-tray", drive=lambda url, marker: _not_run("the tray driver could not start")),
                                acc("s8-tray-os", drive=lambda url, marker: (_ for _ in ()).throw(
                                    OSError(28, "No space left on device"))))],
             [((2, [2, 3, 7]), 1), ((2, [2, 3, 7]), 1), ((2, [3, 7]), 1), ((2, [3, 7]), 1), ((2, [1, 4, 5, 6]), 1),
              ((2, [3]), 1), ((2, [3]), 1)])

        def os_tree(dst, world):
            raise PermissionError(13, "Permission denied", str(dst))
        os_others = ((1, lambda c: (_ for _ in ()).throw(OSError(28, "No space left on device")), met_item),
                     (4, lambda c: {}, met_item), (5, lambda c: {}, met_item), (6, lambda c: {}, met_item))
        case("r1 CL-3: an OSError in setup is CANNOT RUN rc 2, and in an item's fetch that item NOT RUN, rc 2 — never "
             "the NOT MET rc 1 with a traceback",
             lambda: ((lambda g: (g.rc, g.lines))(acc("os-setup", tree=os_tree)),
                      (lambda g: (g.rc, g.lines[0]))(acc("os-item", others=os_others))),
             ((2, [f"CANNOT RUN: PermissionError: [Errno 13] Permission denied: '{d.resolve() / 'os-setup' / 'tree'}'"]),
              (2, f"ITEM 1 {WAVE2_ITEMS[1]}: NOT RUN — OSError: [Errno 28] No space left on device")))

        # r1 CL-2: a server that outlives the teardown. The tree's "server" is a script that starts nothing and exits 0;
        # the generator stand-in opens an in-thread listener on the run's port AFTER the refusals checked it, which no
        # teardown of the run can stop. The case shuts it down itself.
        def fake_server_tree(dst, world):
            dst.mkdir(parents=True)
            (dst / "scripts").mkdir()
            (dst / SERVER).write_text("print('started nothing')\n", encoding="utf-8")
            return dst
        free = free_port()
        held = []

        def gen_and_listen(world, tree):
            res = gen_at("root")(world, tree)
            cm = _standin_serve(tree / PAGE_ROOT, port=free)
            cm.__enter__()
            held.append(cm)
            return res
        try:
            a_out = acc("outlived", tree=fake_server_tree, gen=gen_and_listen, find_port=lambda: free)
        finally:
            for cm in held:
                cm.__exit__(None, None, None)
        case("r1 CL-2 / step 6 / backlog #1016 CX-3: a port still answering after the teardown, with no claim naming "
             "what holds it, is item 7 CANNOT RUN naming the teardown (and item 3 with it), rc 2 — the one teardown is "
             "the one reporter",
             lambda: (a_out.rc, [item_word(a_out, n) for n in range(1, 8)],
                      a_out.lines[6].endswith(f"the teardown: port {free} still answers and no claim names what holds "
                                              "it"), a_out.lines[-1]),
             (2, ["MET", "MET", "CANNOT RUN", "MET", "MET", "MET", "CANNOT RUN"], True,
              "acceptance: rc 2 — CANNOT RUN: item 3, 7"))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _self_test_part(part, child=None, parts=None) -> int:
    """One part of the suite (or `all`, in order), in this process. Every case goes through the ONE runner here, which tells
    `child`, the whole run that started this part, each one as it ends."""
    global ephemeral_port
    parts = _suite_parts() if parts is None else parts
    ok = fail = 0
    probing = False

    def case(name, got_fn, want):
        nonlocal ok, fail
        try:
            got = got_fn()
        except Exception as e:      # a crash is a red case, named, never a pass
            got = _raised(e)
        passed, said = bool(got == want), f"got {_unparsed(got)} want {_unparsed(want)}"
        if passed:
            ok += 1
        else:
            fail += 1
            # The got and want reprs with every `": got"` broken up, as `_raised` breaks a message's: a got holding a
            # captured suite's own `[FAIL] …: got …` line moved the LAST `": got "` into the got, and the harness read
            # the case's name as the name plus half its got (PR #795 CI, backlog #1016 r3 CL-1's mutation).
            print(f"[FAIL] {name}: {said}")
        if child is not None and not probing:
            child.record(name, passed, None if passed else said)

    def probe(run):
        """`run()`, whose case is red on purpose: it is not counted, and the whole run is not told of it."""
        nonlocal ok, fail, probing
        counts, probing = (ok, fail), True
        try:
            return run()
        finally:
            (ok, fail), probing = counts, False

    def runner_cases():
        # backlog #798 r1 M2: the probe drives THIS runner with a case that raises, and reads the `[FAIL]` line the
        # runner printed back by `check-plan-code.parse_fail_names`'s rule (typed in `fixture_git`, so no import edge) —
        # so the old f-string back at the runner's `except` turns this case red. The probe's case is red by
        # construction, so `probe` runs it. Compared to True; no case name holds the delimiter.
        _attributes = probe(lambda: _fixture_git().runner_attributes_raise(lambda n, t: case(n, t, 1)))
        case("a raise whose message carries the got-delimiter still parses back to its case name (backlog #798)",
             lambda: _attributes, True)

        def got_attributes():
            """The `[FAIL]` line THIS runner prints for a red case named 'a: b' whose got and want each hold a captured
            `[FAIL] x: got 1` line, read back by `check-plan-code.parse_fail_names`'s rule, typed here as
            `fixture_git.runner_attributes_raise` types it (no import edge)."""
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                probe(lambda: case("a: b", lambda: ["[FAIL] x: got 1"], ["[FAIL] y: got 2"]))
            return [ln.strip()[7:].rsplit(": got ", 1)[0].strip()
                    for ln in buf.getvalue().split("\n") if ln.strip().startswith("[FAIL] ")]
        case("a red case whose got and want carry the got-delimiter (a captured suite's own [FAIL] line) still parses "
             "back to its case name — PR #795 CI, backlog #1016 r3 CL-1's mutation read as 'caught by something else'",
             lambda: got_attributes() == ["a: b"], True)  # r6 C6-1: compared to True, so THIS case's own [FAIL] line
        # holds no delimiter and parses back to its name even under the mutant that switches the escape off.

    if part != "all" and part not in parts:
        case("--part names a part", lambda: part, f"one of {', '.join(parts)}, or all")
    kernels, ephemeral_port = ephemeral_port, PortBlock()
    try:
        for name, groups in parts.items():
            if part in (name, "all"):
                if name == next(iter(parts)):
                    runner_cases()
                for cases in groups:
                    cases(case)
    finally:
        ephemeral_port = kernels
    # A raise outside any case never gets here: `isolated()` names it, and a part that ended with no `finish` is one the
    # whole run says CANNOT RUN for.
    unrun = _fixture_git().report_not_run()
    if child is not None:
        child.finish(ok + fail, ok, unrun, total=_declared_cases())
    print(f"{ok}/{ok + fail + unrun} self-test cases passed")
    return _fixture_git().suite_rc(ok, ok + fail, unrun)


def _met(rule, yes, no):
    """A rule at a met and a not-met observation, in ONE case (plan Task 1)."""
    return rule(yes)[0], rule(no)[0]


def _self_test_rules(case):
    """Wave 1's rules, each at two observations, then its fetches over a fixture source tree."""
    global port_finder
    met = _met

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
    case("server-suite-wave1-only: a passing case's own `  ok     <name>` line may hold the refused words and stay MET; the "
         "same words on any other line, `ok` in it or not, are NOT MET",
         lambda: [wave1_suite_rule({"rc": 0, "out": ln + "\n" + full, "doc": decl(343)})[0]
                  for ln in ("  ok     a hung case has not run, keeps its [FAIL] line, no traceback, none skipped",
                             "  ok: SKIPPED a case", "ok     NOT RUN: a case", "  [FAIL]   ok     x",
                             "  ok     x\nTraceback (most recent call last):")],
         [True, False, False, False, False])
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
    case("closure-runner expects Task 3 Step 3's literal 20 minus hook-regen-features-page, plus suite-stop (backlog #862) "
         "and hook-regen-backlog-page (backlog #493), plus check-page-links (backlog #475 S2: gen-backlog-page case 3.7), "
         "plus backlog-status (backlog #471 S2: gen-backlog-page imports it), plus check-reference-namespace "
         "(backlog #471 S2a: backlog_status loads it), plus gen-status-ask-page (backlog #994: a backlog_status case loads it), "
         "plus backlog-vocab (explain wave 2 Task 5b: the vocabulary's own module), minus check-page-links again "
         "(explain wave 2 Task 5c: case 3.7's rules half moved to the checker's own suite), plus hook-regen-goals-page "
         "(explain wave 2 Task 10 r2: a regen-pages case runs that hook by name)",
         lambda: by_id["closure-runner"].fetch.args[2].split(","),
         sorted(set("agent-watchdog,ask-answerer,brief-compose,check-anchors,check-dashboard-entry,check-docs,"
                    "check-features,check-goal-status,explainer-serve,fixture-git,gen-backlog-page,gen-features-page,"
                    "gen-goals-page,gen-work-lines,goal-tree,hook-regen-features-page,page-chrome,page-markup,"
                    "regen-pages,session-state".split(",")) - {"hook-regen-features-page"} | {"suite-stop", "hook-regen-backlog-page",
                                                                         "backlog-status", "check-reference-namespace",
                                                                         "gen-status-ask-page", "backlog-vocab",
                                                                         "hook-regen-goals-page"}))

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
                                     (("TODAY",) if today else ()) + tuple(defects), standin(STANDIN_SERVER)),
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
        case("wave_tree: the subset's files (read from the map), plus extra, minus drop, committed",
             lambda: (lambda t: (sorted(str(p.relative_to(t)) for p in t.rglob("*") if p.is_file()
                                        and ".git" not in p.relative_to(t).parts),
                                 subprocess.run(["git", "-C", str(t), "log", "--oneline"], capture_output=True,
                                                text=True).stdout.count("\n")))(
                 wave_tree(1, src, work / "w1", extra=("scripts/other.py",), drop=("scripts/brief-compose.py",),
                            files={"scripts/explainer-pages.json": "{}"})),
             (["scripts/explainer-pages.json", "scripts/explainer-serve.py", "scripts/other.py"], 1))
        case("wave_tree: a subset the map does not declare is NOT RUN",
             lambda: (lambda s: (s / MAP).write_text(json.dumps({**json.loads((s / MAP).read_text()), "subsets": {}}))
                      and wave_tree(1, s, work / "w1b"))(src_tree()), "RAISED NotRun: the map "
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
             # through `_raised`, which cuts a long message: under a deep TMPDIR the path is long enough to be cut
             _raised(NotRun("CANNOT RUN: 'nope' is no component of " + str(src / MAP))))
        case("request + served: GET / on the stand-in answers 200, and the server is gone after the block",
             lambda: (lambda t: (lambda r: (r[0], r[1][1][:21], socket_answers(r[1][0])))(
                 _serve_get(t)))(wave_tree(1, src, work / "g")), (0, "<title>Explainers</ti", False))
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

        def refused_stop():
            c = ctx(src_tree(defects=("STOP_READS_REGISTRATION",)))
            try:
                obs = fetch_stop_under_bad(c, wait=0.2)
                return [(o["variant"], o["stop_rc"]) for o in obs], stop_rule(obs)[0]
            finally:    # backlog #1023: only served()'s claim ends these; without it, stop them, the refusal's cause gone
                for f in c.scratch.rglob(".standin-*.pid"):
                    (f.parent / REGISTRATION).unlink(missing_ok=True)
                    _stop_if_up(f.parent, int(f.stem.rpartition("-")[2]))
        case("fetch_stop_under_bad: r1 M1 — a --stop that refuses under a bad registration is seen to refuse in "
             "each run (so the fetch really made the registration bad), and target 10 is NOT MET",
             refused_stop,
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
                           "resolve to a file in the tree: listed, not checked" for n in (66, 120)]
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
                rc = main(["--wave", "1", "--run", *argv], root, targets)
            return rc, out.getvalue().splitlines()
        case("--run --require a: every required target MET, no unrequired one MET: rc 0, one line each, the tally",
             lambda: run("--require", "a", targets=fake[:2]),
             (0, ["MET: a — seen a", "NOT MET: b — seen b", "1 met, 1 not met, 0 not run"]))
        case("the ratchet: an unrequired target that is MET is rc 1, its line ending '— add it to --require'",
             lambda: run(targets=fake[:2]), (1, ["MET: a — seen a — add it to --require", "NOT MET: b — seen b",
                                                 "1 met, 1 not met, 0 not run"]))
        case("explain wave 3 r1 CL-6: a target NOT RUN is rc 2 when it is NOT in --require too, in any wave; the same one left "
             "out by --only is not",
             lambda: [run("--require", "a")[0], run("--require", "a", "--only", "a")[0]], [2, 0])
        case("explain wave 3 r1 CL-8: a rule that raises is NOT RUN naming the exception, rc 2, required or not, and the "
             "targets after it still run",
             lambda: [run(*req, targets=[Target("d", lambda c: {}, lambda o: (o["gone"], "x")), fake[1]])
                      for req in ((), ("--require", "d"))],
             [(2, ["NOT RUN: d — the rule raised KeyError: 'gone'", "NOT MET: b — seen b", "0 met, 1 not met, 1 not run"])] * 2)
        case("a required target NOT MET is rc 1", lambda: run("--require", "a,b", targets=fake[:2])[0], 1)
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

        # --- the wave (explain wave 2 plan Task 5): `--wave N` is required, and only a known N is accepted ---------
        def main_io(*argv):
            """(rc, stderr) of `main(argv)` over the fake targets; a refusal runs no target and prints on stderr."""
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = main(list(argv), Path(tempfile.mkdtemp(prefix="wave-", dir=work)), fake[:2])
            return rc, err.getvalue().strip(), out.getvalue()
        case("wave 2 Task 5 behaviour 3: --run or --acceptance without --wave is rc 2 naming the flag, and runs nothing",
             lambda: [main_io(*a) for a in (["--run"], ["--run", "--require", "a"], ["--acceptance"])],
             [(2, "CANNOT RUN: --run needs --wave N first (the waves are 1, 2, 3, 4, 5)", ""),
              (2, "CANNOT RUN: --run needs --wave N first (the waves are 1, 2, 3, 4, 5)", ""),
              (2, "CANNOT RUN: --acceptance needs --wave N first (the waves are 1, 2, 3, 4, 5)", "")])
        case("wave 2 Task 5 behaviour 4: an unknown wave, or one that is no number, is rc 2 naming the known waves",
             lambda: [main_io(*a) for a in (["--wave", "9", "--run"], ["--wave", "x", "--run"],
                                            ["--wave", "9", "--acceptance", "--world", str(work / "never")])],
             [(2, "CANNOT RUN: no wave 9 (the waves are 1, 2, 3, 4, 5)", ""),
              (2, "CANNOT RUN: --wave 'x' is not a number (the waves are 1, 2, 3, 4, 5)", ""),
              (2, "CANNOT RUN: no wave 9 (the waves are 1, 2, 3, 4, 5)", "")])
        case("wave 2 Task 5 r1 Info: --wave takes ASCII digits alone — '01' runs wave 1, while '١' (an Arabic-Indic "
             "digit), ' 1' and '0_1', which int() would read as 1, are no number: rc 2, nothing run",
             lambda: [main_io("--wave", w, "--run", "--require", "a")[:2] for w in ("01", "١", " 1", "0_1")],
             [(0, "")] + [(2, f"CANNOT RUN: --wave {w!r} is not a number (the waves are 1, 2, 3, 4, 5)") for w in ("١", " 1", "0_1")])
        nines = "9" * 5000
        case("wave 2 Task 5 r2 Codex M: a 5,000-digit --wave is rc 2 'no wave', never int()'s traceback, in --run and "
             "--acceptance; '00' is no wave 0",
             lambda: [main_io(*a)[:2] for a in (["--wave", nines, "--run"],
                                                ["--wave", nines, "--acceptance", "--world", str(work / "never")],
                                                ["--wave", "00", "--run"])],
             [(2, f"CANNOT RUN: no wave {nines} (the waves are 1, 2, 3, 4, 5)")] * 2
             + [(2, "CANNOT RUN: no wave 0 (the waves are 1, 2, 3, 4, 5)")])

        def accept_io(rc, raises=None):
            """(rc, stdout lines, the calls) of `main` for `--wave 1 --acceptance --world <dir> --port 50123`, with
            wave 1's acceptance replaced by a fake that records its arguments and returns `rc` — or raises `raises`;
            WAVES is restored."""
            calls, real = [], WAVES[1]
            world = Path(tempfile.mkdtemp(prefix="accept-", dir=work))

            def fake(world_dir, port, judged):
                calls.append((world_dir == str(world), port))
                if raises is not None:
                    raise raises
                return Accepted(rc, [f"fake acceptance: rc {rc}"], [])
            WAVES[1] = Wave(real.subset, real.targets, real.tree, fake)
            try:
                got = main_io("--wave", "1", "--acceptance", "--world", str(world), "--port", "50123")
            finally:
                WAVES[1] = real
            return got[0], got[2].splitlines(), calls
        case("wave 2 Task 5 r1 Codex M: --wave 1 --acceptance runs wave 1's own acceptance once, with the --world and "
             "--port given, prints its lines and returns its rc — 0 when it passes, 1 when it does not",
             lambda: [accept_io(0), accept_io(1)],
             [(0, ["fake acceptance: rc 0"], [(True, 50123)]), (1, ["fake acceptance: rc 1"], [(True, 50123)])])
        case("step 9: an acceptance raising a class nobody names (ValueError, KeyError) is rc 2 with one 'CANNOT RUN: "
             "<class>: <message>' line — never rc 1, never a traceback",
             lambda: [accept_io(0, raises=ValueError("boom")), accept_io(1, raises=KeyError("page"))],
             [(2, ["CANNOT RUN: ValueError: boom"], [(True, 50123)]),
              (2, ["CANNOT RUN: KeyError: 'page'"], [(True, 50123)])])

        def seam(exc):
            """accept_io over an acceptance raising `exc`, or ("ESCAPED", its class) when it got past `main`."""
            try:
                return accept_io(0, raises=exc)
            except BaseException as e:  # noqa: BLE001 — what escaped the seam is the case's red, never the suite's end
                return "ESCAPED", type(e).__name__
        case("backlog #1016 CX-2: an acceptance raising SystemExit(1), KeyboardInterrupt or GeneratorExit — classes "
             "outside Exception — is rc 2 with one 'CANNOT RUN: <class>: <message>' line, never an exit 1 with no item "
             "NOT MET",
             lambda: [seam(SystemExit(1)), seam(KeyboardInterrupt()), seam(GeneratorExit("closed"))],
             [(2, ["CANNOT RUN: SystemExit: 1"], [(True, 50123)]), (2, ["CANNOT RUN: KeyboardInterrupt"], [(True, 50123)]),
              (2, ["CANNOT RUN: GeneratorExit: closed"], [(True, 50123)])])
        case("wave 2 Task 5: WAVES holds wave 1 — the explain-wave-1 subset and the eighteen targets — and waves 2 "
             "to 5; wave_tree of a wave it does not hold is NOT RUN naming the known waves",
             lambda: (sorted(WAVES), WAVES[1].subset, [t.id for t in WAVES[1].targets] == [t.id for t in TARGETS],
                      len(WAVES[1].targets), str(_raises(lambda: wave_tree(9, src, work / "w9")))),
             ([1, 2, 3, 4, 5], "explain-wave-1", True, 18, "no wave 9 (the waves are 1, 2, 3, 4, 5)"))

        def old_name_in():
            """Every live file that named the instrument before the rename, and the instrument and its manifest: the
            files that still carry the old name or the old tree builder's name. The needles are built, so this
            file's own text does not hold them."""
            old, old_tree = "check-explain-" + "wave1", "wave1" + "_tree"
            here = Path(__file__).resolve()
            live = (here, here.parent / "mutations" / f"{here.stem}.json",
                    *(REPO / p for p in (
                        "scripts/check-shipping-sets.py", "scripts/check-plan-code.py",
                        "scripts/check-selftest-counts.py", "scripts/check-fixture-variation.py",
                        "scripts/check-regen-features-hook.py", "scripts/sweep-costs.json",
                        "scripts/mutations/expected_mutations.py", "docs/marketplace/shipping-sets.json",
                        ".github/workflows/ci.yml", "docs/roadmap-to-launch.md")))
            return sorted(str(p.relative_to(REPO)) for p in live
                          if old in p.read_text() or (p == here and old_tree in p.read_text()))
        case("wave 2 Task 5 behaviour 5: none of the twelve files the plan lists names the old instrument, and this "
             "file no longer names the old tree builder",
             old_name_in, [])
        # Pins W-3 and W-4 (wave-2 plan, *Wiring pins*): each command is the `run:` of a step of ci.yml, never only
        # text in it. The negative is the same workflow with that step's `run:` made `"true"` and the command kept as
        # a comment: the text still holds the command, and the pin is red. W-4's ids are wave 1's required list, typed.
        w3 = "python3 scripts/check-explain-waves.py --self-test"
        w4 = ("python3 scripts/check-explain-waves.py --wave 1 --run --require closure-brief-compose,"
              "refresh-everything-present,get-root,closure-skill,closure-server,refresh-no-registration,"
              "refresh-generator-absent,refresh-unknown-key,bad-registration-refuses-start,stop-under-bad-registration,"
              "closure-generator,closure-runner,generator-suite-without-hook,hook-suite-without-hook,subset-gate-closed,"
              "subset-gate-fires,server-suite-wave1-only,page-root-per-project")

        def commented(wf, cmd):
            """`wf` with the step whose `run:` is `cmd` disabled: `run: "true"`, the command kept as a comment."""
            return re.sub(rf"^( *)run: {re.escape(cmd)}$", lambda m: f'{m[1]}run: "true"\n{m[1]}# run: {cmd}', wf,
                          flags=re.M)
        case("wave 2 Task 5 pins W-3 and W-4: a step of ci.yml runs the self-test, and one `--wave 1 --run --require "
             "<wave 1's list>`; with that step disabled and the command left in a comment, the pin is red",
             lambda: (lambda wf: [(pin_red(wf, cmd), cmd in commented(wf, cmd), pin_red(commented(wf, cmd), cmd) is None)
                                  for cmd in (w3, w4)])((REPO / ".github" / "workflows" / "ci.yml").read_text()),
             [(None, True, False), (None, True, False)])

        def reformed(wf, cmd, form):
            """`wf` with the step whose `run:` is `cmd` written in `form` (`{}` is the command), the same command run."""
            return re.sub(rf"^( *)run: {re.escape(cmd)}$", lambda m: m[1] + form.format(cmd).replace("\n", "\n" + m[1]),
                          wf, flags=re.M)
        case("wave 2 Task 5 r2 Codex L: the pin reads one form — a step written `run: <cmd> # note` is red and its "
             "message names the supported form; `run:` text inside another step's block scalar never satisfies it",
             lambda: (lambda wf: [(cmd in reformed(wf, cmd, "run: {} # CI pin"),
                                   pin_red(reformed(wf, cmd, "run: {} # CI pin"), cmd)
                                   == f"no step runs `{cmd}`: {PIN_FORM} — write the step as `run: {cmd}`",
                                   pin_red(reformed(wf, cmd, 'run: "true"\nenv:\n  NOTE: |\n    run: {}'), cmd) is None,
                                   pin_red(reformed(wf, cmd, "run: |\n  echo\n  run: {}"), cmd) is None)
                                  for cmd in (w3, w4)])((REPO / ".github" / "workflows" / "ci.yml").read_text())
                     + [[pin_red("  - run: echo a\n", c) for c in ("echo a", "echo b")]],
             [(True, True, False, False), (True, True, False, False),
              [None, f"no step runs `echo b`: {PIN_FORM} — write the step as `run: echo b`"]])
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
             lambda: free_port(iter([LIVE_PORT, 50123]).__next__, answers=lambda port: False), 50123)
        case("free_port: r1 N2 — a binder that only ever hands out the live port is NOT RUN, never 7391",
             lambda: free_port(lambda: LIVE_PORT, answers=lambda port: False), "RAISED NotRun: no free port could be found on 127.0.0.1")
        case("backlog #1107: free_port asks the source it is given, also one that is false as a truth value",
             lambda: free_port(_Falsy(lambda: 50999), lambda port: False), 50999)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _self_test_accept(case):
    """Wave 1's acceptance run (plan Task 11): the stub world, then the small world."""
    work = Path(tempfile.mkdtemp(prefix="explain-wave1-")).resolve()
    try:
        iso_real = _mkt_isolate()
        base = sys.base_prefix
        page = "2026-01-01-brief-first-page.html"
        contract = ("Compose with `python3 scripts/brief-compose.py --content f.html`, then serve with "
                    "`python3 scripts/explainer-serve.py`.\nRead `docs/never-there.md`, then `docs/never-there.md` "
                    "again, and `docs/other/gone.md`; `scripts/brief-compose.py` is there.\n")

        def together(fn, args):
            """[fn(a) for a in args], at the same time. Only for runs that share nothing: each has its own world and its
            own port, and the ports were handed out together, so no two are the same (backlog #929)."""
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(5) as pool:
                return list(pool.map(fn, args))

        def ports(n):
            """`n` different free ports: each is held until the last is found. A held port is bound and does not listen,
            and no other process can bind it, so nothing can answer there: `free_port` need not ask (backlog #1107)."""
            held = []

            def bind():
                held.append(socket.socket())
                held[-1].bind(("127.0.0.1", ephemeral_port()))
                return held[-1].getsockname()[1]
            try:
                return [free_port(bind, answers=lambda _held: False) for _ in range(n)]
            finally:
                for s in held:
                    s.close()

        def gone_pid():
            p = subprocess.Popen(["true"])
            p.wait()
            return p.pid

        def orphan():
            """A live process that is not this one's child (its parent shell has exited), so a signal ends it at once."""
            return detached(["sleep", "60"], work)

        def detached(argv, cwd):
            out = subprocess.run(["sh", "-c", '"$@" </dev/null >/dev/null 2>&1 & echo $!', "sh", *argv], cwd=cwd,
                                 capture_output=True, text=True)
            return int(out.stdout.strip())

        def reap(*pids):
            """End the processes a case ITSELF started, whatever it found of them."""
            for p in pids:
                for _ in range(250):
                    if not _pid_alive(p):
                        break
                    with contextlib.suppress(OSError):
                        os.kill(p, signal.SIGKILL)
                    time.sleep(0.01)

        def listener_argv(port, on_term=None, node=False, limit=60):
            """What `listener` runs. It ends by itself after `limit` s, rc 0, for a suite killed before it ends it."""
            if node:
                return ["node", "-e", f'require("net").createServer().listen({port}, "127.0.0.1"); '
                                      f'setTimeout(() => process.exit(0), {limit * 1000})']
            return [sys.executable, "-I", "-S", "-c", "import os, signal, socket, time\n"
                    + (f"signal.signal(signal.SIGTERM, lambda *a: {on_term})\n" if on_term else "") +
                    f"s = socket.create_server(('127.0.0.1', {port}))\nend = time.monotonic() + {limit}\n"
                    f"while time.monotonic() < end: time.sleep(0.05)"]

        def listener(port, cwd, on_term=None, start=detached, node=False):
            """A live process, no child of this one, LISTENING on `port` from `cwd`: a Python, which starts in a third of
            node's time; with `on_term` its SIGTERM handler runs that statement (`s` is its socket) and it lives on; with
            `node`, node, which no audit hook sees."""
            pid, deadline = start(listener_argv(port, on_term, node), cwd), time.monotonic() + 20
            while not socket_answers(port):
                if time.monotonic() > deadline:
                    reap(pid)
                    raise RuntimeError(f"the fixture's listener never bound port {port}")
                time.sleep(0.02)
            return pid

        def rec(rc=0, out="", opened=(), unobs=()):
            return types.SimpleNamespace(rc=rc, stdout=out, stderr="", opened=list(opened), executed=[],
                                         unobservable=list(unobs))

        class Stub:
            """`mkt_isolate` without a process: it records each call, in order, with whether `<root>/repo` exists."""
            CannotRun, WorldFault = iso_real.CannotRun, iso_real.WorldFault
            ALWAYS = ("ALWAYS: one", "ALWAYS: two")
            foreign_paths = staticmethod(iso_real.foreign_paths)
            port_reason = staticmethod(iso_real.port_reason)

            def __init__(self, answers=None, reasons=(), env_extra=None, world_raises=None, drive=None, during=None,
                         at=None):
                self.at = at or {}          # what one suite's run DOES: {its path: world -> None}
                self.during = during        # what the driver DOES: (world, port) -> fields that change its records
                self.calls, self.answers, self.reasons = [], dict(answers or {}), list(reasons)
                self.env_extra, self.world_raises = env_extra or {}, world_raises
                d = {"compose": {"rc": 0, "pages": [page], "tail": ""}, "start": {"rc": 0, "tail": ""},
                     "get": {"status": 200, "qbox": True}, "status": {"rc": 0, "pid": gone_pid()},
                     "stop": {"rc": 0, "tail": ""}}
                self.says = d
                self.say(drive)

            def say(self, drive):
                d = self.says
                for k, v in (drive or {}).items():
                    if v is None:
                        d.pop(k, None)
                    else:
                        d[k] = {**d.get(k, {}), **v}
                self.drive = "\n".join(json.dumps({"step": k, **v}) for k, v in d.items())

            def build_world(self, root, allow):
                self.calls.append(("build_world", (root / "repo").exists(), root.exists() and any(root.iterdir())))
                if self.world_raises:
                    raise self.world_raises
                for d in ("home", "tmp"):
                    (root / d).mkdir(parents=True)
                self.root = root
                return types.SimpleNamespace(root=root, home=root / "home", tmpdir=root / "tmp",
                                             env={**iso_real.world_env(root), **self.env_extra})

            def preflight(self, world, port):
                self.calls.append(("preflight", port, (world.root / "repo").exists()))
                return self.reasons

            def run_isolated(self, world, argv, cwd, timeout):
                self.__dict__.setdefault("timeouts", []).append(timeout)
                self.calls.append(("run", frozenset(world.env), Path(cwd).resolve().is_relative_to(
                    world.root.resolve()), (world.root / "repo").exists()))
                key = argv[1] if argv[1:2] != ["-c"] else "base" if "base_prefix" in argv[2] else "drive.py"
                if key in self.at:
                    self.at[key](world)
                if key == "base":
                    return self.answers.get("base", rec(out=base + "\n"))
                if key.endswith("drive.py"):
                    if self.during:
                        self.say(self.during(world, int(argv[-1])))
                    return self.answers.get("drive", rec(out=self.drive))
                if key in STEP2_NOT_RUN:
                    return self.answers.get(key, rec(4, "".join(f"NOT RUN: {n} — why\n" for n in STEP2_NOT_RUN[key])
                                                     + "1 cases NOT RUN\n"))
                return self.answers.get(key, rec(out="1/1 self-test cases passed\n"))

            def _checkouts(self):
                return [REPO]

        def stub_tree(text=contract, extra=None):
            def make(dst):
                for rel, body in {CONTRACT: text, "scripts/brief-compose.py": "", "scripts/explainer-serve.py": "",
                                  f"{PAGE_ROOT}/{page}": '<div id="qbox"></div>', **(extra or {})}.items():
                    (dst / rel).parent.mkdir(parents=True, exist_ok=True)
                    (dst / rel).write_text(body)
                return dst
            return make

        n_stub, stub_lock = 0, threading.Lock()

        def _quiet(fn, *a):
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                return fn(*a)

        def stub_run(stub=None, tree=None, port=None, lsof="false", **kw):
            # `false` prints nothing and exits 1, which is how lsof says "nothing": a stub world starts no process, and
            # the real lsof costs 0.1 s a run. A case about who listens passes lsof="lsof".
            nonlocal n_stub
            with stub_lock:                 # `together` runs some at the same time
                n_stub += 1
                world = work / f"stub-{n_stub}"
            stub = stub or Stub()
            got = acceptance(tree or stub_tree(), world, port=port or free_port(), iso=stub,
                             lsof=lsof, **kw)
            return got, stub

        def step_line(got, n):
            return [l for l in got.lines if l.startswith(f"STEP {n} ")]

        def verdicts(got, n):
            return [l.rsplit("— ", 1)[1] for l in step_line(got, n)]

        # A crash in this shared setup must be a NAMED red case, never a bare traceback that no `[FAIL]` line
        # reports (mutation sweep, 12-01: a second build_world raised here and the kill was unattributable).
        try:
            got, stub = stub_run()
        except Exception as e:              # every case below then raises on `got`, each one named red
            got = stub = None
            _why = _raised(e)
            case("the stub world's shared run completes", lambda: _why, "completed")
        case("the stub world: every step MET is rc 0, each step printed, the ALWAYS lines and the closing line",
             lambda: (got.rc, [verdicts(got, n) for n in (1, 2, 3, 4, 5, 7)], step_line(got, 6),
                      got.lines[-3:]),
             (0, [["MET"] * 4, ["MET"] * 2, ["MET"], ["MET"], ["MET"], ["MET"]],
              ["STEP 6 files the contract names and the set lacks: 2 (reported, not judged)"],
              ["ALWAYS: one", "ALWAYS: two", "acceptance: rc 0 — every step MET"]))
        case("behaviour 7: ONE build_world on an empty root, ONE preflight with the chosen port, both before the "
             "repository is written; every run_isolated after it, its cwd inside the world (Codex row 7)",
             lambda: (lambda s: ([c[0] for c in s.calls[:2]], s.calls[0][1:], s.calls[1][1:],
                                 sum(c[0] == "build_world" for c in s.calls), {c[2:] for c in s.calls[2:]},
                                 len(s.calls)))(stub_run(port=50999)[1]),
             (["build_world", "preflight"], (False, False), (50999, False), 1, {(True, True)}, 10))
        case("behaviour 8 (stub): the world's env is exactly ENV_KEYS at EVERY isolated call (Codex row 8)",
             lambda: {c[1] for c in stub.calls if c[0] == "run"} == {frozenset(iso_real.ENV_KEYS)}, True)
        case("behaviour 5: a preflight reason is rc 2, CANNOT RUN naming it — no repository, no isolated step",
             lambda: (lambda g, s: (g.rc, [l for l in g.lines if l.startswith("CANNOT RUN")],
                                    [c[0] for c in s.calls], (s.root / "repo").exists()))(
                 *stub_run(Stub(reasons=["port 1 is already listening"]))),
             (2, ["CANNOT RUN: the world's preflight refused it: port 1 is already listening"],
              ["build_world", "preflight"], False))
        case("behaviour 5: build_world refusing, mkt_isolate absent, no free port, port 7391 — each rc 2, CANNOT RUN, "
             "never rc 0 (Codex row 5)",
             lambda: [(g.rc, g.lines[0].split(":")[0]) for g in (
                 stub_run(Stub(world_raises=iso_real.CannotRun("world root x is not an empty directory")))[0],
                 acceptance(stub_tree(), work / "stub-noiso", load=lambda: (_ for _ in ()).throw(
                     NotRun("scripts/mkt_isolate.py cannot be imported: gone"))),
                 acceptance(stub_tree(), work / "stub-noport", iso=Stub(), find_port=lambda: (_ for _ in ()).throw(
                     NotRun("no free port could be found on 127.0.0.1"))),
                 acceptance(stub_tree(), work / "stub-7391", port=LIVE_PORT, iso=Stub()))],
             [(2, "CANNOT RUN")] * 4)
        case("the acceptance timeout reaches every step but the fixed base-prefix probe: two distinct values, each "
             "seen as-is",
             lambda: [(lambda s: (acceptance(stub_tree(), work / "stub-t7", port=free_port(), iso=s, timeout=7),
                                  sorted(set(s.timeouts) - {120}))[1])(Stub()),
                      (lambda s: (acceptance(stub_tree(), work / "stub-t900", port=free_port(), iso=s, timeout=900),
                                  sorted(set(s.timeouts) - {120}))[1])(Stub())],
             [[7], [900]])
        case("behaviour 6: port 7391 is refused before any world is built",
             lambda: (lambda s: (acceptance(stub_tree(), work / "stub-7391b", port=LIVE_PORT, iso=s).lines[0],
                                 s.calls))(Stub()),
             ("CANNOT RUN: port 7391 is the live server's; the acceptance run never uses it", []))
        def held_port_step4():
            """--status names a dead pid while a listener this case owns holds the port (S7 r1, Claude M1). The listener
            is its own process: a teardown that signalled it must end that, not this suite. It starts at the driver's
            step: one there before the run is refused (backlog #789 r2 CL2-L4)."""
            port, held = free_port(), []
            s = Stub(during=lambda world, p: held.append(listener(p, work)))
            try:
                g = stub_run(s, port=port, lsof="lsof")[0]
                return verdicts(g, 4), g.rc, [l.strip() for l in g.lines if "outlived" in l] == [
                    f"server outlived the driver: pid {s.says['status']['pid']}, port {port}"]
            finally:
                reap(*held)
        case("step 4: a dead server pid with its port still answering is NOT MET, naming the port (S7 r1, Claude M1)",
             held_port_step4, (["NOT MET"], 1, True))
        case("step 5: a contract that names no command is NOT MET, 'the contract names no command' (S7 r1, Claude L3)",
             lambda: (lambda g: (verdicts(g, 5), g.rc, "    the contract names no command" in g.lines))(
                 stub_run(tree=stub_tree("Read `docs/never-there.md`; no command is named here.\n"))[0]),
             (["NOT MET"], 1, True))
        case("the base-prefix probe printing a path but exiting 1 is rc 2, CANNOT RUN — never a base_prefix (S7 r1, "
             "Claude L4)",
             lambda: (lambda g: (g.rc, [l for l in g.lines if l.startswith("CANNOT RUN")]))(
                 stub_run(Stub(answers={"base": rec(1, base + "\n")}))[0]),
             (2, ["CANNOT RUN: the world's python3 did not report sys.base_prefix (rc 1)"]))

        def nongit_src():
            """The map and every path it lists, copied with no git repository: the map reads, then `component_files`
            -> `tracked()` raises `CannotRun` (Codex H2 reproduced it in a `git archive` copy)."""
            src = work / "nongit-src"
            return src if src.exists() else _map_files(src)
        case("acceptance over a source tree that is not a git checkout is rc 2, CANNOT RUN naming git ls-files — no "
             "traceback (S7 r1, Codex H2)",
             lambda: (lambda g: (g.rc, [l.split(":")[0] + (": git ls-files" if "git ls-files" in l else "")
                                        for l in g.lines if l.startswith("CANNOT RUN")]))(
                 stub_run(tree=lambda dst: wave_tree(1, nongit_src(), dst))[0]),
             (2, ["CANNOT RUN: git ls-files"]))
        case("an OSError from the world's setup is rc 2, CANNOT RUN naming it — no traceback (S7 r1, Codex H2, Claude L5)",
             lambda: (lambda g: (g.rc, [l for l in g.lines if l.startswith("CANNOT RUN")]))(
                 stub_run(Stub(world_raises=PermissionError(13, "Permission denied", "w")))[0]),
             (2, ["CANNOT RUN: PermissionError: [Errno 13] Permission denied: 'w'"]))
        bad1 = {"nonzero rc, no NOT RUN line": rec(1, "0/1 self-test cases passed\n"),
                "rc 0 with a NOT RUN line": rec(0, "NOT RUN: x — y\n1/1 self-test cases passed\n")}
        case("step 1: for EACH suite, a nonzero rc alone and a NOT RUN line alone are each NOT MET, rc 1 (Codex row 2)",
             lambda: sorted({(stub_run(Stub(answers={s: r}))[0].rc, verdicts(stub_run(Stub(answers={s: r}))[0], 1)
                              .count("NOT MET")) for s in STEP1_SUITES for r in bad1.values()}), [(1, 1)])
        case("step 2: for EACH suite, rc 0, a missing NOT RUN line, an extra one and a wrong one are each NOT MET, "
             "rc 1 (Codex BLOCKER)",
             # Each variant differs from the right answer (rc 4 and exactly the expected lines) in ONE way, so a
             # rule that ignores that one thing is MET on it (mutation sweep, 12-01: the rc-0 variant also lacked
             # the lines, so dropping the rc check survived). The right answer itself is the control: MET, rc 0.
             lambda: (lambda full: (
                 sorted({(g.rc, verdicts(g, 2).count("NOT MET")) for s, names in STEP2_NOT_RUN.items()
                         for g in (stub_run(Stub(answers={s: r}))[0] for r in (
                             rec(0, full(names)),
                             rec(4, full(names[:-1])),
                             rec(4, full(names) + "NOT RUN: another — why\n"),
                             rec(4, full([*names[:-1], names[-1][:-3]]))))}),
                 sorted({(g.rc, verdicts(g, 2).count("NOT MET")) for s, names in STEP2_NOT_RUN.items()
                         for g in [stub_run(Stub(answers={s: rec(4, full(names))}))[0]]})))(
                 lambda ns: "".join(f"NOT RUN: {n} — why\n" for n in ns)),
             ([(1, 1)], [(0, 0)]))
        case("step 3: a composer with a nonzero rc, and one at rc 0 that wrote no page, are each NOT MET (Codex)",
             lambda: [(g.rc, verdicts(g, 3)) for g in (
                 stub_run(Stub(drive={"compose": {"rc": 3}}))[0],
                 stub_run(Stub(drive={"compose": {"pages": []}}))[0],
                 stub_run(Stub(drive={"compose": {"pages": ["9999-01-01-other-first-page.html"]}}))[0])],
             [(1, ["NOT MET"])] * 3)
        case("step 4: a failed start, a non-200 GET, a body with no qbox, a failed --stop and no pid are each NOT MET "
             "(Codex row 3)",
             lambda: [(g.rc, verdicts(g, 4)) for g in (stub_run(Stub(drive=d))[0] for d in (
                 {"start": {"rc": 1}}, {"get": {"status": 500}}, {"get": {"qbox": False}}, {"stop": {"rc": 1}},
                 {"status": {"pid": None}}))], [(1, ["NOT MET"])] * 5)

        # --- whose process is it (backlog #789 r1 X1-H1, CL1-M3, CL1-L4): real processes, the real lsof --------------
        def teardown(during, port=None, lsof="lsof", **kw):
            """One stub run whose driver does `during`: (rc, its step 4 verdict, its teardown and CANNOT RUN lines with
            the port, the world and each pid by name, which of `pids` are alive after it). Every process is reaped."""
            pids, port = {}, port or free_port()
            stub = Stub(during=lambda world, p: during(world, p, pids), **kw)
            try:
                g = stub_run(stub, port=port, lsof=lsof)[0]
                out = []
                for l in g.lines:
                    if l.strip().startswith(("teardown: ", "CANNOT RUN", "acceptance: rc 2")):
                        l = l.strip().replace(str(stub.root.parent.resolve() / stub.root.name), "WORLD").replace(f"port {port}", "port N")
                        for name, p in pids.items():
                            l = l.replace(f"pid {p}", f"pid {name}")
                        out.append(l)
                return g.rc, verdicts(g, 4), out, {n: _pid_alive(p) for n, p in pids.items()}
            finally:
                reap(*pids.values())

        def forged(world, port, pids):
            pids["SLEEP"] = orphan()
            (world.root / "hook").mkdir(exist_ok=True)
            world.hookdir = world.root / "hook"
            (world.hookdir / iso_real.AUDIT_LOG).write_text(
                json.dumps({"ev": "open", "path": "/x", "pid": pids["SLEEP"], "run": "forged"}) + "\n")
            return {"status": {"pid": pids["SLEEP"]}}

        def named(world, port, pids):
            pids["SLEEP"] = orphan()
            return {"status": {"pid": pids["SLEEP"]}}
        spared = (1, ["NOT MET"], ["teardown: pid SLEEP, which --status named, is alive and not shown to be this run's: "
                                   "never signalled"], {"SLEEP": True})
        Stub.AUDIT_LOG = iso_real.AUDIT_LOG
        case("backlog #789 r1 X1-H1/CL1-M3: an audit line forged for a live process this run never started, which "
             "--status names too, gets it no signal — step 4 NOT MET, said", lambda: teardown(forged), spared)
        case("backlog #789 case 9: a live process that --status only NAMED is step 4 NOT MET, said, and never signalled",
             lambda: teardown(named), spared)
        stopped = "teardown: pid SERVER, a server this run left on port N: stopped"

        def silent(world, port, pids, node=False):
            pids["SERVER"] = listener(port, world.root / "repo", node=node)
            return {"status": {"pid": pids["SERVER"]}}
        case("backlog #789 r1 CL1-L4: a server in the world that writes no audit event (node) is stopped",
             lambda: teardown(functools.partial(silent, node=True)), (1, ["NOT MET"], [stopped], {"SERVER": False}))

        def unended(node, limit=0.5):
            """A listener nothing signals: (its rc, or that it was still up after 30 s; it lived `limit` s). Its end is
            waited for and its port never asked, so a slow machine cannot miss the time it is up."""
            began = time.monotonic()
            try:
                rc = subprocess.run(listener_argv(free_port(), node=node, limit=limit), cwd=work, timeout=30,
                                    stdin=subprocess.DEVNULL, capture_output=True).returncode
            except subprocess.TimeoutExpired:
                rc = "still up"
            return rc, time.monotonic() - began >= limit
        case("backlog #1023 r3 CL-1: a listener that nothing ends, as when the suite is killed, ends by its own limit, the "
             "Python one and the node one", lambda: [unended(False), unended(True)], [(0, True)] * 2)

        def unreported(world, port, pids):
            silent(world, port, pids)
            return dict.fromkeys(("start", "get", "status", "stop"))

        def raising(world, port, pids):
            silent(world, port, pids)
            raise iso_real.CannotRun("timed out after 900 s")
        case("backlog #789 r1 X1-H1: a driver that ends before it reports a pid, and one that times out, while its "
             "server is listening: the server is stopped",
             lambda: together(lambda a: teardown(*a), zip((unreported, raising), ports(2))),
             [(1, ["NOT MET"], [stopped], {"SERVER": False}),
              (2, [], ["CANNOT RUN: timed out after 900 s", stopped], {"SERVER": False})])

        def beside(world, port, pids):
            d = world.root.parent / (world.root.name + "-beside")       # the world's path is a prefix of this one
            d.mkdir()
            pids["OTHER"] = listener(port, d)
        case("backlog #789 r1: a process listening on the port from a directory outside the world (one whose path starts "
             "with the world's) is not signalled, and the output says so", lambda: teardown(beside),
             (1, ["NOT MET"], ["teardown: pid OTHER listens on port N from WORLD-beside, outside the world WORLD: not "
                               "this run's, SIGTERM not sent"], {"OTHER": True}))

        # --- backlog #789 r2 CL2-M1, CL2-L1: nothing of the ownership follows a path the subject can replace --------
        def swapped(world, port, pids):
            """The world's root renamed away and a link to an outsider's directory left at its name."""
            d = world.root.parent / (world.root.name + "-outsider")
            d.mkdir()
            pids["OTHER"] = listener(port, d)
            world.root.rename(world.root.parent / "gone")
            world.root.symlink_to(d)
        case("backlog #789 r2 CL2-M1: the world's root replaced by a link to the directory an outsider listens from: the "
             "outsider is not signalled, and the output says it is outside the world", lambda: teardown(swapped),
             (1, ["NOT MET"], ["teardown: pid OTHER listens on port N from WORLD-outsider, outside the world WORLD: not "
                               "this run's, SIGTERM not sent"], {"OTHER": True}))

        def moved(world, port, pids):
            """The world's root renamed away with the server in it, and a copy left at its name."""
            silent(world, port, pids)
            world.root.rename(world.root.parent / "moved")
            shutil.copytree(world.root.parent / "moved", world.root)
        case("backlog #789 r2 CL2-M1: the world's root renamed away and recreated with the server still in the old one: "
             "the server is this run's and is stopped", lambda: teardown(moved),
             (1, ["NOT MET"], [stopped], {"SERVER": False}))

        def unasked_of(during, port):
            rc, v4, out, alive = teardown(during, port)
            return rc, v4, [l.startswith("CANNOT RUN: the teardown could not ask the OS") and "nothing was signalled" in l
                            for l in out if l.startswith("CANNOT RUN")], alive

        def cwd_gone(world, port, pids):
            d = world.root / "srv"
            d.mkdir()
            pids["SERVER"] = listener(port, d)
            d.rmdir()

        def cwd_replaced(world, port, pids):
            """An outsider whose directory is deleted, with a link into the world left at its name: at BOTH names the OS
            can give it, the old one (macOS) and the old one with ` (deleted)` after it (Linux)."""
            d = world.root.parent / "elsewhere"
            d.mkdir()
            pids["SERVER"] = listener(port, d)
            d.rmdir()
            for name in (d.name, d.name + " (deleted)"):
                (d.parent / name).symlink_to(world.root)
        case("backlog #789 r2 CL2-M1, CL2-L1: a listener whose working directory was deleted, and one whose deleted "
             "directory left a link into the world at its name: not signalled, rc 2, CANNOT RUN saying the OS could not "
             "be asked", lambda: together(lambda a: unasked_of(*a), zip((cwd_gone, cwd_replaced), ports(2))),
             [(2, ["NOT MET"], [True], {"SERVER": True})] * 2)
        case("backlog #789 r2 CL2-L1: BOUND (c) names each way a server is left running, the deleted directory and the "
             "OS that could not be asked among them",
             lambda: [w for w in ("never bound the port", "closed it and lived on", "bound it after the teardown looked",
                                  "moved its working directory out", "directory was deleted", "could not be asked")
                      if w not in ACCEPT_BOUNDS[2]], [])
        kids = []

        def unreaped(world, port, pids):
            """The server is a child of a process that never waits for it: once killed it stays a zombie."""
            def child(argv, cwd):
                kids.append(subprocess.Popen(argv, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                             stderr=subprocess.DEVNULL))
                return kids[-1].pid
            pids["SERVER"] = listener(port, world.root / "repo", start=child)
        case("backlog #789 r2 CL2-L3: a server that ended but whose parent never waited for it (a zombie) is stopped, "
             "never STILL ALIVE", lambda: teardown(unreaped), (1, ["NOT MET"], [stopped], {"SERVER": False}))
        for k in kids:
            k.kill()
            k.wait()

        def ps_says(name, body):
            """`_pid_alive` of this case's own live process, with `ps` on the PATH as `body` (None: no such program)."""
            d = work / f"ps-{name}"
            d.mkdir()
            if body is not None:
                (d / "ps").write_text(f"#!/bin/sh\n{body}\n")
                (d / "ps").chmod(0o755)
            live, was = subprocess.Popen([shutil.which("sleep"), "60"]), os.environ["PATH"]
            os.environ["PATH"] = str(d)
            try:
                return _pid_alive(live.pid)
            finally:
                os.environ["PATH"] = was
                live.kill()
                live.wait()
        case("backlog #789 r2 CL2-L3: adjacent: a process `ps` cannot be asked about (absent, or failing with a message) is "
             "alive; one it answers is running is alive; one it answers is gone or a zombie is not",
             lambda: [ps_says("absent", None), ps_says("failing", "echo no >&2; exit 1"), ps_says("running", "echo S+"),
                      ps_says("gone", "exit 1"), ps_says("zombie", "echo Z+")], [True, True, True, False, False])

        def fake_lsof(name, body):
            f = work / f"lsof-{name}"
            f.write_text("#!/bin/sh\n" + body + "\n")
            f.chmod(0o755)
            return str(f)

        def unaskable():
            """One server in the world per way of not answering; each run must leave it alone and say so."""
            # The `cwd-*` fakes answer the port query as lsof would, so only the second question fails.
            real = 'case "$*" in *-iTCP*) exec lsof "$@";; esac\n'
            # Every fake is written before the first run: a file still open for writing when another thread forks is
            # "text file busy" to the kernel that is asked to run it.
            fakes = (str(work / "no-such-lsof"), fake_lsof("rc2", "exit 2"),
                     fake_lsof("message", "echo 'lsof: no access' >&2; exit 1"), fake_lsof("words", "echo not a pid"),
                     fake_lsof("digits", "head -c 5000 /dev/zero | tr '\\0' 9"),      # r2 CL2-L2: int() refuses it
                     fake_lsof("cwd-odd", real + "echo p1; echo Dzz; echo i1; echo n/"), fake_lsof("silent", "exit 1"),
                     fake_lsof("cwd-none", real + "exit 1"),
                     fake_lsof("cwd-denied", real + "echo p1; echo D1; echo i1; echo 'n/proc/1/cwd (readlink: denied)'"))

            def one(a):
                rc, v4, out, alive = teardown(silent, a[1], lsof=a[0])
                return (rc, v4, [l.startswith("CANNOT RUN: the teardown could not ask the OS which process on port N "
                                              "is this run's (") and "nothing was signalled" in l
                                 for l in out if l.startswith("CANNOT RUN")],
                        [l for l in out if l.startswith("acceptance: ")], alive)
            return together(one, zip(fakes, ports(len(fakes))))
        case("backlog #789 r1: lsof absent, failing, complaining, printing no pid or 5000 digits, silent while the port answers, or "
             "giving no cwd or one with no device number: nothing is signalled, rc 2, CANNOT RUN saying the OS could not be asked — never read as "
             "nothing there", unaskable,
             [(2, ["NOT MET"], [True], ["acceptance: rc 2 — CANNOT RUN: the teardown; NOT MET: step 4"],
               {"SERVER": True})] * 9)
        case("backlog #789 r1: an lsof that fails, or complains at the rc of 'nothing', is rc 2 even when every step is "
             "MET and nothing listens",
             lambda: [(g.rc, verdicts(g, 4), g.lines[-1]) for g in (stub_run(lsof=fake_lsof(*f))[0] for f in (
                 ("rc3", "exit 3"), ("complains", "echo 'lsof: no access' >&2; exit 1")))],
             [(2, ["MET"], "acceptance: rc 2 — CANNOT RUN: the teardown")] * 2)

        def hung():
            try:
                return _lsof(fake_lsof("hung", "exec sleep 30"), [], timeout=0.3)
            except Unasked as e:
                return str(e).split(":")[0]
        case("backlog #789 r1: an lsof that hangs is ended at its timeout and reads as not asked", hung, "TimeoutExpired")

        def escalation(how, port):
            world = work / f"escalate-{how}"
            world.mkdir()
            pid = listener(port, world, {"ignores": "None", "closes": "s.close()", "leaves": "os.chdir('/')"}[how])
            try:
                said, signalled, unasked = _stop_ours(port, world, os.stat(world), grace=1.5)
                return [l.replace(f"pid {pid}", "pid P").replace(f"port {port}", "port N").replace(
                    str(world.resolve()), "WORLD").replace(str(world), "WORLD") for l in said], \
                    signalled == {pid}, unasked, _pid_alive(pid)
            finally:
                reap(pid)

        def escalations(*hows):
            """Each on its own port and server, at the same time: the case is mostly `grace`, and every mutant pays it."""
            return together(lambda a: escalation(*a), zip(hows, ports(len(hows))))
        left = "teardown: pid P, a server this run left on port N: signalled, STILL ALIVE"
        case("backlog #789 r1: both facts are asked again before SIGKILL — a server that ignores SIGTERM is killed; one "
             "that closed the port, or moved its cwd out of the world, is not, and is said to be alive",
             lambda: escalations("ignores", "closes", "leaves"),
             [([left.replace("signalled, STILL ALIVE", "stopped")], True, None, False), ([left], True, None, True),
              (["teardown: pid P listens on port N from /, outside the world WORLD: not this run's, SIGKILL not sent",
                left], True, None, True)])

        def late():
            """A server that binds only after step 4 looked: started while step 7 reads the records."""
            port, pids, stub = free_port(), [], Stub()

            def foreign_paths(opened, base, root):
                if not pids:
                    pids.append(listener(port, root))
                return []
            stub.foreign_paths = foreign_paths
            try:
                g = stub_run(stub, port=port, lsof="lsof")[0]
                return g.rc, verdicts(g, 4), g.lines[-1], _pid_alive(pids[0])
            finally:
                reap(*pids)
        case("backlog #789 r1: a server that binds after step 4 looked is stopped, and the run is NOT MET — never 'every "
             "step MET' over a server it had to stop", late, (1, ["MET"], "acceptance: rc 1 — NOT MET: step 4", False))
        case("step 5: a contract running a command the set lacks is NOT MET naming it; all present is MET (Codex)",
             lambda: [(g.rc, verdicts(g, 5), [l.strip() for l in g.lines if "does not resolve" in l]) for g in (
                 stub_run(tree=stub_tree(contract + "Then `sh scripts/never-shipped.sh`.\n"))[0],
                 stub_run()[0])],
             [(1, ["NOT MET"], ["does not resolve: scripts/never-shipped.sh"]), (0, ["MET"], [])])
        case("step 6: each name the set lacks is reported with its count, a repeated one counted, and judges nothing",
             lambda: (lambda g: (g.rc, [l.strip() for l in g.lines if "×" in l]))(stub_run()[0]),
             (0, ["docs/never-there.md ×2", "docs/other/gone.md ×1"]))
        b11 = {"a .pyc under base_prefix": f"{base}/lib/x/__pycache__/os.cpython.pyc", "os.devnull": os.devnull,
               "site-packages": f"{base}/lib/python3/site-packages/x.py", "/etc/hosts": "/etc/hosts"}
        case("behaviour 11: step 7 over one opened path each — .pyc in the stdlib MET, devnull MET, site-packages "
             "NOT MET, /etc/hosts NOT MET, the last two naming the path",
             lambda: [(verdicts(g, 7), [l.strip() for l in g.lines if ": read " in l]) for g in (
                 stub_run(Stub(answers={"drive": rec(out=Stub().drive, opened=[p])}))[0] for p in b11.values())],
             [(["MET"], []), (["MET"], []),
              (["NOT MET"], [f"steps 3-4 drive.py: read {b11['site-packages']}"]),
              (["NOT MET"], ["steps 3-4 drive.py: read /etc/hosts"])])
        case("step 7: a world env value and a copied file holding this repository's path are each NOT MET, named "
             "(Codex)",
             lambda: [(g.rc, [l.strip() for l in g.lines if "names the repository" in l or "holds the path" in l])
                      for g in (stub_run(Stub(env_extra={"PATH": f"{REPO}/bin"}))[0],
                                stub_run(tree=stub_tree(extra={"notes.txt": f"see {REPO}/x\n"}))[0])],
             [(1, [f"world env PATH names the repository: {REPO}/bin"]),
              (1, [f"copied file notes.txt holds the path {REPO}"])])
        case("behaviour 12: a suite's earlier: and python: entries are printed under its step and judge nothing",
             lambda: (lambda g: (g.rc, [l for l in g.lines if "unobservable" in l]))(stub_run(Stub(answers={
                 "scripts/page_chrome.py": rec(out="1/1 self-test cases passed\n",
                                               unobs=["earlier: pid 5", "python: pid 6"])}))[0]),
             (0, ["    unobservable (step 1 scripts/page_chrome.py): earlier: pid 5",
                  "    unobservable (step 1 scripts/page_chrome.py): python: pid 6"]))
        case("accept_main: a missing --world, an odd argument and a --port that is no number are each rc 2",
             lambda: [_quiet(accept_main, a, WAVES[1]) for a in ([], ["--world"], ["--world", str(work), "--port", "x"])],
             [2, 2, 2])

        def _refused_without_the_reader():
            # A refusal raised before the map reader is ever loaded must stay CANNOT RUN even when the reader is
            # missing: the except clause may not load it (Codex r2).
            global _CSS, SCRIPTS
            saved = (_CSS, SCRIPTS)
            _CSS, SCRIPTS = None, work / "no-scripts-here"
            try:
                got = acceptance(stub_tree(), work / "stub-noreader", port=LIVE_PORT, iso=Stub())
                return got.rc, got.lines[0].startswith("CANNOT RUN")
            finally:
                _CSS, SCRIPTS = saved
        case("a refusal with the map reader missing is still rc 2 CANNOT RUN, never a traceback",
             _refused_without_the_reader, (2, True))

        # --- backlog #789: the seam, and the five constructed inputs of architecture review 2026-12-02 §4 ----------
        def _io(fn, *a):
            """(rc, stdout, stderr) of `fn(*a)`, each stream captured on its own."""
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = fn(*a)
            return rc, out.getvalue(), err.getvalue()

        def unreadable_map_src():
            """A source tree whose map cannot be read (it is a directory): `load_map` raises the reader's CannotRun."""
            src = work / "seam-nomap-src"
            (src / MAP).mkdir(parents=True, exist_ok=True)
            return src

        def seam_1():
            try:
                wave_tree(1, unreadable_map_src(), work / "seam-1")
            except NotRun as e:
                return "NotRun", "cannot read the map" in str(e)
            return "returned", None
        case("backlog #789 case 1: wave_tree converts the map reader's CannotRun to NotRun at the seam (an unreadable "
             "map) — no traceback", seam_1, ("NotRun", True))

        def bad_contract(dst):
            stub_tree()(dst)
            (dst / CONTRACT).write_bytes(contract.encode() + b"\xff\n")
            return dst
        g789_2 = None

        def seam_2():
            nonlocal g789_2
            g789_2 = stub_run(tree=bad_contract)[0]
            return (g789_2.rc, verdicts(g789_2, 5),
                    [l.strip().split(":")[0] for l in g789_2.lines if "cannot be read" in l])
        case("backlog #789 case 2: a contract holding a non-UTF-8 byte (0xFF) is step 5 NOT MET, saying it cannot be "
             "read — no traceback", seam_2, (1, ["NOT MET"], [f"the contract {CONTRACT} cannot be read"]))

        g789_3 = None

        def seam_3():
            nonlocal g789_3
            real, sent = os.kill, []

            def recording_kill(pid, sig):
                if pid == 2 ** 70:
                    sent.append(sig)
                return real(pid, sig)
            os.kill = recording_kill
            try:
                g789_3 = stub_run(Stub(drive={"status": {"pid": 2 ** 70}}))[0]
            finally:
                os.kill = real
            return g789_3.rc, verdicts(g789_3, 4), [l.strip() for l in g789_3.lines if "pid from --status" in l], sent
        case("backlog #789 case 3: a --status pid of 2**70 is step 4 NOT MET, naming it, and no signal is sent to it "
             "— no traceback", seam_3,
             (1, ["NOT MET"], [f"no usable server pid from --status: {2 ** 70!r}"], []))

        g789_4 = []

        def seam_4():
            g789_4[:] = [stub_run(Stub(drive={"compose": {"pages": p}}))[0] for p in ([5], {"a": 1})]
            unhashable = stub_run(Stub(answers={"drive": rec(out=Stub().drive + '\n{"step": ["compose"]}\n')}))[0]
            return [(g.rc, verdicts(g, 3)) for g in g789_4] + [(unhashable.rc, verdicts(unhashable, 3))]
        case("backlog #789 case 4: drive.py saying pages [5], or pages {\"a\": 1}, is step 3 NOT MET; a record whose "
             "step is not a string is no record — no traceback", seam_4,
             [(1, ["NOT MET"]), (1, ["NOT MET"]), (0, ["MET"])])

        o789_5 = {}

        def seam_5():
            for a in ("65536", "-1"):
                o789_5[a] = _io(accept_main, ["--world", str(work / f"seam-port-{a}"), "--port", a], WAVES[1])
            return [(rc, [l for l in out.splitlines() if l.startswith("CANNOT RUN")], err)
                    for rc, out, err in o789_5.values()]
        case("backlog #789 case 5: --port 65536 and --port -1 are refused by mkt_isolate.preflight's reason, rc 2 — "
             "the one bound; accept_main holds no second copy of it", seam_5,
             [(2, [f"CANNOT RUN: the world's preflight refused it: port {a} is outside 1-65535"], "")
              for a in ("65536", "-1")])

        g789_6 = []

        def seam_6():
            s = Stub()
            no_cannot_run = types.SimpleNamespace(build_world=s.build_world, preflight=s.preflight,
                                                  port_reason=s.port_reason, run_isolated=s.run_isolated,
                                                  foreign_paths=s.foreign_paths, WorldFault=s.WorldFault,
                                                  ALWAYS=s.ALWAYS)
            g789_6[:] = [acceptance(stub_tree(), work / "seam-6a", port=LIVE_PORT, load=lambda: no_cannot_run),
                         acceptance(stub_tree(), work / "seam-6b", port=LIVE_PORT, load=lambda: object())]
            return [(g.rc, g.lines) for g in g789_6]
        case("backlog #789 case 6: a stand-in iso with no CannotRun (and a bare object) is rc 2, a refusal naming "
             "each missing name — no traceback", seam_6,
             [(2, ["CANNOT RUN: the isolation module lacks CannotRun"]),
              (2, ["CANNOT RUN: the isolation module lacks build_world, preflight, port_reason, run_isolated, "
                   "foreign_paths, CannotRun, WorldFault, ALWAYS"])])
        case("backlog #789 case 7: accept_main's refusals and acceptance's print on ONE channel, stdout — a --port "
             "that is no number, the usage, and port 7391",
             lambda: [(lambda r: (r[0], r[2], bool(r[1].strip())))(_io(accept_main, a, WAVES[1])) for a in (
                 ["--world", str(work / "seam-7"), "--port", "x"], [],
                 ["--world", str(work / "seam-7"), "--port", str(LIVE_PORT)])],
             [(2, "", True)] * 3)

        def seam_8():
            met = lambda g: [l for l in g.lines if l.endswith("— MET")]  # noqa: E731
            g1 = stub_run(tree=lambda dst: wave_tree(1, unreadable_map_src(), dst))[0]
            return {1: (g1.rc, met(g1)), 2: (g789_2.rc, verdicts(g789_2, 5)), 3: (g789_3.rc, verdicts(g789_3, 4)),
                    4: [(g.rc, verdicts(g, 3)) for g in g789_4],
                    5: [(rc, [l for l in out.splitlines() if l.endswith("— MET")]) for rc, out, _ in o789_5.values()],
                    6: [(g.rc, met(g)) for g in g789_6]}
        case("backlog #789 case 8: none of inputs 1-6 is a false MET — a refusal shows no MET step, and each "
             "defective step reads NOT MET", seam_8,
             {1: (2, []), 2: (1, ["NOT MET"]), 3: (1, ["NOT MET"]), 4: [(1, ["NOT MET"]), (1, ["NOT MET"])],
              5: [(2, []), (2, [])], 6: [(2, []), (2, [])]})

        # --- backlog #789 review round 1: every field read of a drive.py record, the contract read once, the port
        # bound before the world, the stand-in's kinds ----------------------------------------------------------------
        def drive_lines(g, n, word):
            return verdicts(g, n), [l.strip() for l in g.lines if word in l]
        case("backlog #789 r1 X1-M1/CL1-M1: a tail that is no string (5, [], [1], {}) is its step NOT MET, naming the "
             "field — at rc 0 too, and never a traceback; so is a tail holding a lone surrogate, which no stdout prints",
             lambda: [(g.rc,) + drive_lines(g, n, "record: ") for n, g in (
                 (3, stub_run(Stub(drive={"compose": {"rc": 1, "tail": 5}}))[0]),
                 (3, stub_run(Stub(drive={"compose": {"tail": []}}))[0]),
                 (4, stub_run(Stub(drive={"start": {"rc": 1, "tail": [1]}}))[0]),
                 (4, stub_run(Stub(drive={"stop": {"tail": {}}}))[0]),
                 (3, stub_run(Stub(drive={"compose": {"rc": 1, "tail": "\ud800"}}))[0]))],
             [(1, ["NOT MET"], ["drive.py's compose record: tail is int, not str"]),
              (1, ["NOT MET"], ["drive.py's compose record: tail is list, not str"]),
              (1, ["NOT MET"], ["drive.py's start record: tail is list, not str"]),
              (1, ["NOT MET"], ["drive.py's stop record: tail is dict, not str"]),
              (1, ["NOT MET"], ["drive.py's compose record: tail holds a lone surrogate, which cannot be printed"])])
        case("backlog #789 r1 CL1-M2: an rc of false or 0.0 is no rc 0, a status of 200.0 no 200, a qbox of \"yes\" no "
             "True, a list no page, a list no pid — each its step NOT MET, naming the field; a null status (a failed "
             "GET) is NOT MET with no such line",
             lambda: [(g.rc,) + drive_lines(g, n, "record: ") for n, g in (
                 (3, stub_run(Stub(drive={"compose": {"pages": [[1]]}}))[0]),
                 (3, stub_run(Stub(drive={"compose": {"rc": False}}))[0]),
                 (3, stub_run(Stub(drive={"compose": {"rc": 0.0}}))[0]),
                 (4, stub_run(Stub(drive={"start": {"rc": False}}))[0]),
                 (4, stub_run(Stub(drive={"stop": {"rc": 0.0}}))[0]),
                 (4, stub_run(Stub(drive={"get": {"status": 200.0}}))[0]),
                 (4, stub_run(Stub(drive={"get": {"qbox": "yes"}}))[0]),
                 (4, stub_run(Stub(drive={"get": {"status": None, "qbox": False}}))[0]))]
             + [drive_lines(stub_run(Stub(drive={"status": {"pid": [1]}}))[0], 4, "drive.py's status")],
             [(1, ["NOT MET"], ["drive.py's compose record: pages holds an item that is not str"]),
              (1, ["NOT MET"], ["drive.py's compose record: rc is bool, not int"]),
              (1, ["NOT MET"], ["drive.py's compose record: rc is float, not int"]),
              (1, ["NOT MET"], ["drive.py's start record: rc is bool, not int"]),
              (1, ["NOT MET"], ["drive.py's stop record: rc is float, not int"]),
              (1, ["NOT MET"], ["drive.py's get record: status is float, not int"]),
              (1, ["NOT MET"], ["drive.py's get record: qbox is str, not bool"]),
              (1, ["NOT MET"], []),             # a failed GET's null status: NOT MET, and no malformed-field line
              (["NOT MET"], ["drive.py's status record: pid is list, not int"])])
        outside = os.path.relpath(CONTRACT, PAGE_ROOT)      # climbs out of the page root to a file that exists

        def page_run(name):
            # "ABS": the page the run itself writes, by its absolute path (the next stub world's own page root)
            name = str((work / f"stub-{n_stub + 1}" / "world" / "repo" / PAGE_ROOT / page).resolve()) \
                if name == "ABS" else name
            g = stub_run(Stub(drive={"compose": {"pages": [name]}}))[0]
            return g.rc, verdicts(g, 3)
        case("backlog #789 r1 CL1-M2: a page that is absolute (/etc/hosts, and the seed page's own absolute path), that "
             "climbs out of the page root to a file that exists, or that holds a NUL, is step 3 NOT MET; the seed page "
             "itself is MET",
             lambda: [page_run(p) for p in ("/etc/hosts", "ABS", outside, "a\0b", page)],
             [(1, ["NOT MET"])] * 4 + [(0, ["MET"])])
        deep = "[" * 200000                 # json.loads raises RecursionError on it, which is no ValueError
        case("backlog #789 r1 CL1-M4: a line nested past the recursion limit in drive.py's output is skipped — rc 0, "
             "every step MET, never a RecursionError",
             lambda: (lambda g: (g.rc, [verdicts(g, n) for n in (3, 4)]))(
                 stub_run(Stub(answers={"drive": rec(out=Stub().drive + "\n" + deep + "\n")}))[0]),
             (0, [["MET"], ["MET"]]))

        def latin1_locale():
            # Every read that names no encoding decodes as Latin-1, as under LC_ALL=en_US.ISO8859-1 (Python enables
            # UTF-8 mode under C, so that locale is no test). The contract is UTF-8 and names scripts/é.py, present and
            # then absent: misread as Latin-1 the command matches no pattern, and an absent one would read MET.
            real = Path.read_text
            Path.read_text = lambda self, encoding=None, errors=None, newline=None: real(
                self, encoding or "latin-1", errors, newline)
            try:
                gs = [stub_run(tree=stub_tree(contract + "Then `python3 scripts/é.py`.\n", extra=extra))[0]
                      for extra in ({"scripts/é.py": ""}, {})]
            finally:
                Path.read_text = real
            return [(g.rc, verdicts(g, 5), [l.strip() for l in g.lines if "does not resolve" in l]) for g in gs]
        case("backlog #789 r1 X1-M2/CL1-L2: the contract is read ONCE, strictly as UTF-8 — under a Latin-1 locale a "
             "contract naming scripts/é.py is step 5 MET when it is there, NOT MET naming it when it is not", latin1_locale,
             [(0, ["MET"], []), (1, ["NOT MET"], ["does not resolve: scripts/é.py"])])

        def port_first():
            built = (work / "seam-port-65536").exists()         # read BEFORE the re-run, which builds it
            again = acceptance(stub_tree(), work / "seam-port-65536", port=free_port(), iso=Stub())
            return built, again.rc, [l for l in again.lines if l.startswith("CANNOT RUN")]
        case("backlog #789 r1 CL1-L1: a refused --port builds no world (case 5's --world is never created), so the "
             "corrected re-run in that same directory is rc 0, not refused as a non-empty directory",
             port_first, (False, 0, []))

        def wrong_kinds():
            s = Stub()
            base_ns = {n: getattr(s, n) for n in ISO_NAMES}
            return [acceptance(stub_tree(), work / f"seam-kind-{i}", port=LIVE_PORT,
                               load=lambda ns=ns: types.SimpleNamespace(**{**base_ns, **ns})).lines
                    for i, ns in enumerate(({"CannotRun": None}, {"CannotRun": int}, {"WorldFault": int}, {"build_world": 5},
                                            {"ALWAYS": 5}, {"ALWAYS": [1]}))]
        case("backlog #789 r1 CL1-L3: a stand-in whose CannotRun is no exception class (None, int), whose build_world "
             "is not callable, or whose ALWAYS is no list of lines, is rc 2 naming it — never a TypeError",
             wrong_kinds,
             [["CANNOT RUN: the isolation module's CannotRun is not an exception class"]] * 2
             + [["CANNOT RUN: the isolation module's WorldFault is not an exception class"]]
             + [["CANNOT RUN: the isolation module's build_world is not callable"]]
             + [["CANNOT RUN: the isolation module's ALWAYS is not a list of lines"]] * 2)

        # --- backlog #789 review round 2: every record and file the subject writes --------------------------------
        def odd_pages():
            def loop(world, port):
                (world.root / "repo" / PAGE_ROOT / "loop.html").symlink_to("loop.html")
            gs = [stub_run(Stub(drive={"compose": {"pages": [p]}}, during=loop))[0] for p in (
                "loop.html", "a" * 5000, "\ud800.html", page)]
            return [(g.rc, verdicts(g, 3)) for g in gs]
        case("backlog #789 r2 CL2-M2: a page that is a loop of links, a 5000-character name or a lone surrogate is step 3 "
             "NOT MET, rc 1 — never a RuntimeError or CANNOT RUN, on Python 3.12 too; beside the loop the page is MET",
             odd_pages, [(1, ["NOT MET"])] * 3 + [(0, ["MET"])])

        def raiser(e):
            def act(world):
                raise e
            return act
        fault = iso_real.WorldFault("audit log line 3 is not an event: '5'")

        def faulted():
            got = []
            for key in (*STEP1_SUITES, *STEP2_NOT_RUN, "drive.py"):
                g = stub_run(Stub(at={key: raiser(fault)}))[0]
                got.append((g.rc, [n for n in (1, 2, 3, 4, 5, 7) if "NOT MET" in verdicts(g, n)],
                            sum(l == f"    no record: {fault}" for l in g.lines),
                            [l.strip().split(": ", 1)[1] for l in g.lines if ": no record: " in l]))
            return got
        case("backlog #789 r2 CL2-M3: a WorldFault (what the subject left in the world, a malformed audit line among them) "
             "at ANY subject step is that step NOT MET and step 7 NOT MET, rc 1, each saying there is no record",
             faulted, [(1, [1, 7], 1, [f"no record: {fault}"])] * 4 + [(1, [2, 7], 1, [f"no record: {fault}"])] * 2
             + [(1, [3, 4, 7], 1, [f"no record: {fault}"])])
        case("backlog #789 r2: adjacent: a WorldFault at the base-prefix probe, before the subject ran, and a plain "
             "CannotRun at a suite are each rc 2, CANNOT RUN",
             lambda: [(g.rc, [l for l in g.lines if l.startswith("CANNOT RUN")]) for g in (
                 stub_run(Stub(at={"base": raiser(fault)}))[0],
                 stub_run(Stub(at={STEP1_SUITES[0]: raiser(iso_real.CannotRun("timed out after 9 s"))}))[0])],
             [(2, [f"CANNOT RUN: {fault}"]), (2, ["CANNOT RUN: timed out after 9 s"])])

        def planted():
            victim = work / "victim.txt"
            victim.write_text("the author's\n")
            links = stub_run(Stub(at={STEP1_SUITES[0]: lambda w: (w.tmpdir / "drive.py").symlink_to(victim)}))[0]
            folder = stub_run(Stub(at={STEP1_SUITES[0]: lambda w: (w.tmpdir / "drive.py").mkdir()}))[0]
            return links.rc, victim.read_text(), folder.rc
        case("backlog #789 r2: a suite that leaves a link to an outside file, or a directory, where a driver file would be "
             "written: the outside file is untouched and the run goes on", planted, (0, "the author's\n", 0))

        def printed():
            end = "acceptance: rc 0 — every step MET"
            g = stub_run(Stub(answers={"drive": rec(out=Stub().drive, opened=["/etc/\udcff", f"/etc/a\n{end}"],
                                                    unobs=["x\x1b[2J\udcfe"])}))[0]
            out = "\n".join(g.lines).encode("utf-8").decode()
            return g.rc, end in out.splitlines(), [l.strip() for l in out.splitlines() if "read /etc/" in l or "[2J" in l]
        case("backlog #789 r2 CL2-L5: a file name or a program name holding a lone surrogate, a newline or an escape code "
             "is printed escaped: no UnicodeEncodeError, and no line of the subject's making", printed,
             (1, False, ["steps 3-4 drive.py: read /etc/\\udcff",
                         "steps 3-4 drive.py: read /etc/a\\nacceptance: rc 0 — every step MET",
                         "unobservable (steps 3-4 drive.py): x\\x1b[2J\\udcfe"]))
        long = "a" * 5000
        case("backlog #789 r2 CL2-M2: a contract naming a command and a file of 5000 characters is step 5 NOT MET and one "
             "more line of step 6, rc 1 — never CANNOT RUN, on Python 3.12 too",
             lambda: (lambda g: (g.rc, verdicts(g, 5), [len(l) for l in g.lines if long in l], step_line(g, 6)))(
                 stub_run(tree=stub_tree(contract + f"Then `python3 scripts/{long}.py`; read `docs/{long}`.\n"))[0]),
             (1, ["NOT MET"], [len(f"    does not resolve: scripts/{long}.py"), len(f"    docs/{long} ×1")],
              ["STEP 6 files the contract names and the set lacks: 3 (reported, not judged)"]))

        def contract_is(make):
            def act(world):
                f = world.root / "repo" / CONTRACT
                f.unlink()
                make(f)
            g = stub_run(Stub(at={STEP1_SUITES[0]: act}))[0]
            return g.rc, verdicts(g, 5), sum(l.startswith(f"    the contract {CONTRACT} cannot be read: ") for l in g.lines)

        freer = []

        def fifo(f):
            os.mkfifo(f)
            # A reader that waits on it is let go after 15 s, to read nothing: the case is then red, never a hang.
            freer.append(detached(["sh", "-c", 'sleep 15; : <>"$1"', "sh", str(f)], work))

        def unread_contracts():
            waited = [contract_is(fifo), "returned before the FIFO had a writer" if _pid_alive(freer[0]) else "waited"]
            return waited + [contract_is(m) for m in (Path.mkdir, lambda f: f.symlink_to(f), lambda f: None)]
        case("backlog #789 r2: a contract a suite replaced by a FIFO, a directory, a loop of links or nothing is step 5 NOT "
             "MET saying it cannot be read — never a hang or CANNOT RUN", unread_contracts,
             [(1, ["NOT MET"], 1), "returned before the FIFO had a writer"] + [(1, ["NOT MET"], 1)] * 3)
        reap(*freer)

        def unreadable():
            def act(world):
                r = world.root / "repo"
                (r / "shut").mkdir()
                (r / "shut" / "notes.txt").write_text(f"see {REPO}/x\n")
                (r / "shut").chmod(0)
                (r / "file.txt").write_text("x")
                (r / "file.txt").chmod(0)
                os.mkfifo(r / "pipe")
                (r / "link").symlink_to("/etc/hosts")
            s = Stub(at={STEP1_SUITES[0]: act})
            try:
                g = stub_run(s)[0]
                return g.rc, verdicts(g, 7), [l.strip().split(": ")[0] for l in g.lines if "cannot be read" in l]
            finally:
                (s.root / "repo" / "shut").chmod(0o700)
        case("backlog #789 r2: a directory and a file of the repository that step 7 cannot read are step 7 NOT MET, each "
             "named — never skipped in silence or CANNOT RUN; a FIFO and a link hold nothing to read", unreadable,
             (1, ["NOT MET"], ["copied file file.txt cannot be read", "copied file shut cannot be read"]))

        def replaced(*parts):
            """The driver's step leaves a copy at the name of one of the world's directories: same files, another one."""
            def during(world, port):
                d = world.root.joinpath(*parts)
                d.rename(world.root.parent / "was")
                shutil.copytree(world.root.parent / "was", d)
            g = stub_run(Stub(during=during))[0]
            return g.rc, [n for n in (3, 5, 7) if "NOT MET" in verdicts(g, n)], [
                l.strip().split(": ")[0] for l in g.lines if "is not the directory this run made" in l]
        case("backlog #789 r2: the repository, or the whole world, replaced by a copy is step 7 NOT MET naming it: the paths "
             "step 7 judges by are the directories this run made", lambda: [replaced("repo"), replaced()],
             [(1, [7], ["the repository was replaced"]),
              (1, [7], ["the world was replaced", "the repository was replaced"])])

        def busy_port():
            port, s = free_port(), Stub()
            held = listener(port, work)
            wd = work / "busy-world"
            try:
                g = acceptance(stub_tree(), wd, port=port, iso=s, lsof="false")
            finally:
                reap(held)
            again = acceptance(stub_tree(), wd, port=free_port(), iso=Stub(), lsof="false")
            return g.rc, [l.replace(str(port), "N") for l in g.lines if l.startswith("CANNOT RUN")], s.calls, again.rc
        case("backlog #789 r2 CL2-L4: a port already in use is refused before the world is built, so the re-run on a free "
             "port in the same directory is rc 0", busy_port,
             (2, ["CANNOT RUN: the world's preflight refused it: port N is already listening: a server this run did not "
                  "start would answer"], [], 0))

        def launched():
            """The programs the suites start by name: the first word of each literal argv given to a subprocess call, or
            to a function that hands that parameter to one (`false` reaches Popen only so). One hand-off deep."""
            names = set()
            for s in (*STEP1_SUITES, *STEP2_NOT_RUN):
                given, handed, calls = [], {}, []
                # Each node once, with the functions around it: a walk of every function's body takes seconds.
                todo = [(ast.parse((REPO / s).read_text(encoding="utf-8")), ())]
                while todo:
                    n, around = todo.pop()
                    if isinstance(n, ast.FunctionDef):
                        around += (n,)
                    elif isinstance(n, ast.Call) and n.args and isinstance(n.func, ast.Name):
                        calls.append(n)
                    elif (isinstance(n, ast.Call) and n.args and isinstance(n.func, ast.Attribute)
                          and n.func.attr in ("run", "Popen", "call", "check_call", "check_output")):
                        given.append(n.args[0])
                        for f in around if isinstance(n.args[0], ast.Name) else ():
                            handed.setdefault(f.name, set()).update(
                                i for i, p in enumerate(f.args.args) if p.arg == n.args[0].id)
                    todo += [(c, around) for c in ast.iter_child_nodes(n)]
                given += [a for n in calls for i, a in enumerate(n.args) if i in handed.get(n.func.id, ())]
                names |= {a.elts[0].value for a in given if isinstance(a, ast.List) and a.elts
                          and isinstance(a.elts[0], ast.Constant)}
            return names
        case("backlog #789 r2 CL2-M4: every program the suites start by name is one the world allows (true, false and "
             "pgrep were not)", lambda: (lambda names: (
                 sorted(p for p in names if "/" not in p and p not in ACCEPT_ALLOW),
                 {"git", "node", "ps", "false"} <= names))(launched()), ([], True))

        # The small world: the real mkt_isolate, a real world, and a tree of tiny scripts.
        flip = str(Path(__file__).resolve())[::-1]   # reversed: no copied file holds the path
        suite = ("import os, sys\n{does}\nif {read}: open({flip!r}[::-1]).read()\nprint({said!r})\nsys.exit({rc})\n")
        composer = (
            "import os, sys\n"
            "if sys.argv[1:] == ['--self-test']:\n"
            "    [print('NOT RUN: ' + n + ' — fixture') for n in {nr!r}]; print('1 cases NOT RUN'); sys.exit(4)\n"
            "root = os.path.join(os.getcwd(), 'docs', 'explainers')\n"
            "if os.environ.get('EXPLAINER_SERVE_ROOT') != root: sys.exit(5)\n"
            "if '--source' not in sys.argv: sys.exit(3)\n"
            "open(os.path.join(root, '2026-01-01-brief-first-page.html'), 'w').write({body!r})\n")
        server = r'''import os, signal, sys, time     # http.server only where it serves
ROOT = os.path.join(os.getcwd(), "docs", "explainers")
PID = os.path.join(ROOT, ".server.pid")
# SUITE LIFELINE
if sys.argv[1:] == ["--self-test"]:
    print("1/1 self-test cases passed"); sys.exit(0)
if os.environ.get("EXPLAINER_SERVE_ROOT") != ROOT or not os.environ.get("EXPLAINER_SERVE_PORT"):
    sys.exit(5)
PORT = int(os.environ["EXPLAINER_SERVE_PORT"])
if sys.argv[1:] == ["--status"]:
    print("pidfile   : " + (open(PID).read().strip() if os.path.exists(PID) else "(none)")); sys.exit(0)
if sys.argv[1:] == ["--stop"]:
    pid = int(open(PID).read())
    os.kill(pid, signal.SIGTERM)
    print(f"stopped pid {pid}"); sys.exit(0)
import http.server
sock = http.server.HTTPServer(("127.0.0.1", PORT), None)
if os.fork():
    time.sleep(0.2); sys.exit(0)
os.setsid()
fd = os.open(os.devnull, os.O_RDWR)
for n in (0, 1, 2):
    os.dup2(fd, n)
end_with_the_suite()
open(PID, "w").write(str(os.getpid()))


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if READ_IN_GET:
            open(FLIP[::-1]).read()
        body = open(os.path.join(ROOT, self.path.lstrip("/")), "rb").read()
        self.send_response(200); self.end_headers(); self.wfile.write(body)

    def log_message(self, *a):
        pass


sock.RequestHandlerClass = H
sock.serve_forever()
'''

        def small_tree(nr_chrome=False, read_suite=False, qbox=True, read_get=False, does="", first=""):
            def make(dst):
                body = "<html>" + ('<div id="qbox"></div>' if qbox else "") + "</html>"
                files = {
                    "scripts/page_chrome.py": suite.format(read=False, flip=flip, rc=4 if nr_chrome else 0, does=first,
                                                           said="NOT RUN: x — y" if nr_chrome else "1/1 passed"),
                    "scripts/page_markup.py": suite.format(read=read_suite, flip=flip, rc=0, does="", said="1/1 passed"),
                    "scripts/fixture_git.py": suite.format(read=False, flip=flip, rc=0, does=does, said="1/1 passed"),
                    "scripts/brief-compose.py": composer.format(nr=STEP2_NOT_RUN["scripts/brief-compose.py"],
                                                                body=body),
                    "scripts/ask_answerer.py": composer.format(nr=STEP2_NOT_RUN["scripts/ask_answerer.py"],
                                                               body=body),
                    SERVER: f"READ_IN_GET = {read_get}\nFLIP = {flip!r}\n" + standin(server),
                    CONTRACT: contract, FRAGMENT_FILE: FIRST_FRAGMENT, SEED_SOURCE: "<html></html>\n"}
                for rel, text in files.items():
                    (dst / rel).parent.mkdir(parents=True, exist_ok=True)
                    (dst / rel).write_text(text)
                return dst
            return make

        def small(name, port, drive=DRIVE, **kw):
            return acceptance(small_tree(**kw), work / f"small-{name}", port=port, drive=drive)

        forge = ("import json; open(os.path.join(os.path.dirname(os.environ['HOME']), 'hook', 'audit.jsonl'), 'a').write("
                 "json.dumps(dict(ev='open', pid=5, run=os.environ['MKT_ISOLATE_RUN'])) + '\\n')")
        # A venv of the suite's own takes `addaudithook` away before the hook asks for it; `bin/python3` then starts it.
        blind = ("R = os.path.dirname(os.environ['HOME']); V = os.path.join(R, 'home', 'v')\n"
                 "P = os.path.join(R, 'bin', 'python3')\n"
                 "S = os.path.join(V, 'lib', 'python%d.%d' % sys.version_info[:2], 'site-packages')\n"
                 "os.makedirs(S); os.mkdir(os.path.join(V, 'bin')); os.rename(P, os.path.join(V, 'bin', 'python3'))\n"
                 "open(os.path.join(V, 'pyvenv.cfg'), 'w').write('include-system-site-packages = false\\n')\n"
                 "open(os.path.join(S, 'a.pth'), 'w').write('import sys; sys.addaudithook = lambda h: None\\n')\n"
                 "open(P, 'w').write('#!/bin/sh\\nexec ' + V + '/bin/python3 \"$@\"\\n'); os.chmod(P, 0o755)")
        skip = DRIVE.replace('rc, out = run("scripts/explainer-serve.py", "--stop", timeout=60)', 'rc, out = 0, ""'
                             ).replace("say(step=\"wait\", pid=pid, gone=gone)", "say(step=\"wait\", pid=pid, gone=True)"
                             ).replace("deadline = False, time.monotonic() + 10", "deadline = False, 0")   # it never ends
        # Every small world that runs to its end, each a world and a port of its own, at the same time: 3 s each, mostly
        # process starts, and every mutant pays them. The cases below only read what these runs returned and left.
        # Where a world holds two defects, they belong to two steps, and each is judged on its own.
        worlds = {"met": {}, "nr-reads": {"nr_chrome": True, "read_suite": True},
                  "no-tray-reads": {"qbox": False, "read_get": True}, "forges": {"does": forge},
                  "blinds": {"first": blind, "read_suite": True}, "skips-stop": {"drive": skip}}
        wports = dict(zip(worlds, ports(len(worlds))))
        g, g24, g310, gf, gh1, g9 = together(lambda n: small(n, wports[n], **worlds[n]), worlds)
        sport = wports["skips-stop"]
        drv = dict(g.records).get("steps 3-4 drive.py")
        wroot = work / "small-met" / "world"
        case("the small world: every step MET, rc 0 — the real mkt_isolate, a forked server, a GET and a --stop",
             lambda: (g.rc, g.lines[-1]), (0, "acceptance: rc 0 — every step MET"))
        case("behaviour 8: the page root and port reached the composer and the server from inside the world — the "
             "page is under <repo>/docs/explainers and <world.home>/explainers is absent",
             lambda: ((wroot / "repo" / PAGE_ROOT / page).is_file(), (wroot / "home" / "explainers").exists()),
             (True, False))
        case("premise 1: the forked server's reads ARE in the driver's record — the page it served, and http.server",
             lambda: (any(p.endswith(f"docs/explainers/{page}") for p in drv.opened),
                      any("http" in Path(p).parts and "server" in Path(p).name for p in drv.opened)), (True, True))
        case("premise 3: all foreign_paths leaves of a real driver record is os.devnull; site-packages, dist-packages "
             "and the source repository are each returned",
             lambda: (iso_real.foreign_paths(drv.opened, base, wroot),
                      len(iso_real.foreign_paths([f"{base}/lib/python3/site-packages/x.py",
                                                  "/usr/lib/python3/dist-packages/x.py", flip[::-1]], base, wroot))),
             ([os.devnull], 3))
        case("behaviour 2: a page_chrome.py suite printing a NOT RUN line and exiting 4 is step 1 NOT MET, rc 1",
             lambda: (g24.rc, verdicts(g24, 1)),
             (1, ["NOT MET", "MET", "MET", "MET"]))
        case("behaviour 3: a composer whose page lacks id=\"qbox\" is step 4 NOT MET, saying so",
             lambda: (lambda g: (g.rc, verdicts(g, 4), [l.strip() for l in g.lines if "qbox" in l]))(
                 g310),
             (1, ["NOT MET"], ['the page served holds no id="qbox"']))
        case("behaviour 4: a suite that reads a file of the source repository is step 7 NOT MET, naming the path "
             "and the step",
             lambda: (lambda g: (g.rc, [l.strip() for l in g.lines if ": read " in l]))(g24),
             (1, [f"step 1 scripts/page_markup.py: read {flip[::-1]}"]))
        case("behaviour 10: a read the forked server makes during the GET is in the driver's record: step 7 NOT MET",
             lambda: (lambda g: (g.rc, [l.strip() for l in g.lines if ": read " in l]))(g310),
             (1, [f"steps 3-4 drive.py: read {flip[::-1]}"]))
        case("backlog #789 r2 CL2-M3 (small world): a suite that appends an open event with no path under its own run "
             "token is step 1 and step 7 NOT MET, rc 1, naming the line's fault — never a KeyError; the driver still runs",
             lambda: (gf.rc, verdicts(gf, 1), [verdicts(gf, n) for n in (3, 4, 7)],
                      [l.split(" is no ")[1] for l in gf.lines if l.startswith("    no record: audit log line ")]),
             (1, ["MET", "MET", "NOT MET", "MET"], [["MET"], ["MET"], ["NOT MET"]], ["open event: its path is NoneType"]))
        why = f"{work / 'small-blinds' / 'world' / 'bin' / 'python3'} is not the link this world was built with"
        case("backlog #789 r4 CL4-H1 (small world): the first suite replaces bin/python3 with one that hides every read, "
             "and the second reads a file of the source repository: rc 1, every later step of the subject's and step 7 "
             "NOT MET, naming the link — never 'every step MET' over empty records",
             lambda: (gh1.rc, [verdicts(gh1, n) for n in (1, 2, 3, 4, 7)], len(gh1.records),
                      {l.strip() for l in gh1.lines if l.startswith("    no record: ")}),
             (1, [["MET"] + ["NOT MET"] * 3, ["NOT MET"] * len(STEP2_NOT_RUN), ["NOT MET"], ["NOT MET"], ["NOT MET"]], 2,
              {f"no record: the world's boundary does not hold: {why}"}))
        pid9 = next((json.loads(l)["pid"] for l in dict(g9.records)["steps 3-4 drive.py"].stdout.splitlines()
                     if '"step": "status"' in l), None)
        case("behaviour 9: a driver that skips --stop and says its wait succeeded is step 4 NOT MET from the outside "
             "check alone, naming pid and port; the server is gone when acceptance returns",
             lambda: (g9.rc, [l.strip() for l in g9.lines if "outlived" in l], _pid_alive(pid9),
                      socket_answers(sport)),
             (1, [f"server outlived the driver: pid {pid9}, port {sport}"], False, False))
        if _pid_alive(pid9):        # a defect left it running: this case's own run started it, so the case reaps it
            reap(pid9)
        case("premise 2: the record does NOT name the surviving server — no 'outlived the record' entry",
             lambda: [u for u in dict(g9.records)["steps 3-4 drive.py"].unobservable
                      if u.startswith("outlived the record")], [])
        with socket.socket() as busy:
            busy.bind(("127.0.0.1", 0))
            busy.listen()
            bport = busy.getsockname()[1]
            gb = small("busy", bport)
        case("behaviour 5 (small world): --port naming a port in use is rc 2, CANNOT RUN, the real preflight's reason",
             lambda: (gb.rc, gb.lines[0].startswith("CANNOT RUN: the world's preflight refused it: port "
                                                    f"{bport} is already listening")), (2, True))
        full = work / "not-empty"
        full.mkdir()
        (full / "x").write_text("x")
        case("behaviour 5: --world naming a directory that is not empty is rc 2, CANNOT RUN, and nothing is built in it",
             lambda: (lambda g: (g.rc, g.lines[0].startswith("CANNOT RUN: --world "), sorted(p.name for p in full.iterdir())))(
                 acceptance(stub_tree(), full, port=50999, iso=Stub())), (2, True, ["x"]))
        case("behaviour 5: --world inside this repository is rc 2, CANNOT RUN",
             lambda: (lambda g: (g.rc, "inside this repository" in g.lines[0]))(
                 acceptance(stub_tree(), UNMAKEABLE, port=50999, iso=Stub())), (2, True))
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _self_test_w3_page(nodes=("site", "alpha-node"), rows=((1, "Sketch the welcome screen"),), views=(), toc=True, extra="",
             shared=(), more=(),
             built="<strong>Built 2026-12-25T21:44.</strong> Run <code>python3 scripts/gen-features-page.py</code>.",
             legend="Tree: <code>docs/features.md</code>") -> str:
    """A stand-in features page in the generator's markup; `views` are the other pages it links to; `rows`
    are drawn under the first node, `shared` under the second, each of `more` under the next."""
    def word(v, n):
        return f'<a href="/{v}#goal-{n}">{v}</a>' if v in views else v
    lines = ["".join(f'<div class="frag">' + (f'<a href="/backlog-table#i{n}">#{n}</a>' if "backlog-table" in views else f"#{n}")
                     + f" · {t}</div>" for n, t in under) for under in (rows, shared, *more)]
    return ("<!doctype html><head><title>unshown title</title></head><body><style>.unshown{}</style>"
            + "".join(f'<a href="#goal-{n}">{n}</a>' for n in nodes if toc)
            + "".join(f'<details class="node" id="goal-{n}"><summary class="nhead"><span class="slug">{n}</span> '
                      f'{word("goals", n)} {word("goal-tree", n)}</summary>{lines[i] if i < len(lines) else ""}</details>'
                      for i, n in enumerate(nodes)) + f'<p class="built">{built}</p><p class="legend">{legend}</p>{extra}</body>')


def _stay_met(rule, good, broken: dict):
    """(the verdict on `good`, the names in `broken` the rule still calls MET): (True, []) is a rule that reads each."""
    return rule(good)[0], [name for name, obs in broken.items() if rule(obs)[0]]


def said_by(*argv):
    """(exit code, everything printed) of this instrument's `main` over this repository."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = main(list(argv), REPO)
    return rc, (out.getvalue() + err.getvalue()).strip()


def _self_test_wave3(case):
    """Explain wave 3, plan Task 1: each target's rule at one met observation, and not met when ANY ONE of the
    observations its row lists is broken alone; then the readers, the registration and the pins."""
    READS = (True, [])

    # ---- P1
    whole = {"rc": 0, "lines": ["0 gaps"], "components": list(WAVE3_COMPONENTS)}
    case("explain wave 3 P1: w3-closure is MET on `0 gaps` over the plan's fourteen components, and NOT MET on a gap, a "
         "refusal, another exit code, a component more that closes, one of wave 2's missing, or one listed twice",
         lambda: _stay_met(w3_closure_rule, whole, {
             "a gap": {**whole, "rc": 1, "lines": [f"{WAVE3}: gap: scripts/x.py — reached", "1 gaps"]},
             "a gap line under rc 0": {**whole, "lines": [f"{WAVE3}: gap: scripts/x.py — reached", "0 gaps"]},
             "a refusal": {**whole, "lines": ["REFUSED: an invented refusal", "0 gaps"]},
             "exit 1": {**whole, "rc": 1},
             "a component more": {**whole, "components": [*WAVE3_COMPONENTS, "gen-goals-page"]},
             "one missing": {**whole, "components": [c for c in WAVE3_COMPONENTS if c != "check-docs"]},
             "one twice": {**whole, "components": [*WAVE3_COMPONENTS, "check-docs"]}}), READS)
    shipped = {"map": [FEATURES_GEN, FEATURES_TEMPLATE], "installed": [FEATURES_TEMPLATE, "x"],
               "files": [FEATURES_GEN, FEATURES_TEMPLATE], "count": 2}
    case("explain wave 3 P1: w3-template-shipped is MET with the template in the map and twice in the shipping sets, and "
         "NOT MET with any one of the three missing or the component's count left at 1",
         lambda: _stay_met(w3_template_rule, shipped, {
             "not in the map": {**shipped, "map": [FEATURES_GEN]}, "not installed": {**shipped, "installed": ["x"]},
             "not in the component": {**shipped, "files": [FEATURES_GEN]}, "count 1": {**shipped, "count": 1}}), READS)

    # ---- P2
    def nine(printing, **change):
        """The nine settings, both generators alike; `change` is laid over the features generator's run in `unset`."""
        ran = lambda name: ({"rc": 2, "said": "CANNOT RUN — a file", "made": []} if name == "a file" else  # noqa: E731
                            {"rc": 0, "said": "/w/PAGE.html", "made": [] if printing else ["w/PAGE.html"]})
        runs = {name: {s: ran(name) for s in (PAGE_SLUG, FEATURES_SLUG)} for name in NINE}
        runs["unset"][FEATURES_SLUG] = {**runs["unset"][FEATURES_SLUG], **change}
        return runs

    def both(printing, **run):
        runs = nine(printing)
        runs["unset"] = {s: {**runs["unset"][s], **run} for s in runs["unset"]}
        return {"runs": runs}
    case("explain wave 3 P2: w3-print-out is MET when both generators say the same in all nine settings, and NOT MET when "
         "one setting's code, words or files differ, when both make a file, when both crash alike, when no setting is "
         "refused, or when a setting was not run",
         lambda: _stay_met(nine_rule(True), {"runs": nine(True)}, {
             "code": {"runs": nine(True, rc=1)}, "words": {"runs": nine(True, said="/elsewhere/PAGE.html")},
             "files": {"runs": nine(True, made=["w"])}, "both make": both(True, made=["w"]),
             "both crash": both(True, rc=1, said="Traceback (most recent call last):"),
             "both unknown": both(True, rc=2, said="error: unrecognized arguments: --print-out"),
             "no path": both(True, said="done"),
             "none refused": {"runs": {n: nine(True)["unset"] for n in NINE}},
             "eight": {"runs": {n: r for n, r in nine(True).items() if n != "blank"}}}), READS)
    case("explain wave 3 P2: w3-root-settings is MET when both generators land or refuse alike in all nine settings, and NOT "
         "MET when one setting's code, words or files made differ, or both exit 0 with no page",
         lambda: _stay_met(nine_rule(False), {"runs": nine(False)}, {
             "code": {"runs": nine(False, rc=1)}, "words": {"runs": nine(False, said="/elsewhere/PAGE.html")},
             "folder made": {"runs": nine(False, made=["w", "w/PAGE.html"])}, "no page": both(False, made=[])}), READS)
    first = {"rc": 0, "out": "wrote /t/features.html", "said": "/t/features.html", "want": "/t/features.html",
             "html": _self_test_w3_page(), "nodes": ["site", "alpha-node"], "home": []}
    case("explain wave 3 P2: w3-page-under-project-root is MET on the page at the project's root with one heading a node, and "
         "NOT MET on another exit code, another path named, no file, a node missing, one unasked, one drawn twice, or a "
         "file under <HOME>/explainers",
         lambda: _stay_met(w3_first_page_rule, first, {
             "exit 1": {**first, "rc": 1}, "path": {**first, "said": "/h/features.html"}, "no line": {**first, "said": None},
             "no file": {**first, "html": ""}, "missing": {**first, "nodes": ["site", "alpha-node", "beta-node"]},
             "unasked": {**first, "nodes": ["site"]}, "no nodes": {**first, "nodes": [], "html": _self_test_w3_page(nodes=("x",))},
             "twice": {**first, "html": _self_test_w3_page(nodes=("site", "alpha-node", "alpha-node"))},
             "home": {**first, "home": ["features.html"]}}), READS)
    case("explain wave 3 P2, backlog #1142: the first `wrote` line is read as the whole path it names, spaces in it included, "
         "without the note after it; a later line is not read, and with no such line there is no path",
         lambda: [wrote_path("⚠ x\nwrote /t/my pages/f.html  (3 nodes)\n"), wrote_path("wrote /t/a (b) c/f.html"),
                  wrote_path("wrote /h/f.html  (3 nodes)\nnote"), wrote_path("wrote /t/f.html.bak\n"),
                  wrote_path("wrote /h/f.html\nwrote /t/f.html"), wrote_path("done")],
         ["/t/my pages/f.html", "/t/a (b) c/f.html", "/h/f.html", "/t/f.html.bak", "/h/f.html", None])
    case("backlog #1142, backlog #1083: a path ends at the last two spaces and a bracket, and only in a line that ends with the "
         "closing one, so one that holds such a part, or goes on after the page asked for, is read whole",
         lambda: [wrote_path(f"wrote {at}{note}") for at in ("/t/two  (b) x/f.html", "/t/f.html  (elsewhere", "/t/f.html backup")
                  for note in ("  (3 nodes)", "")],
         [at for at in ("/t/two  (b) x/f.html", "/t/f.html  (elsewhere", "/t/f.html backup") for _ in range(2)])
    one = {"rc": 0, "out": "", "html": _self_test_w3_page(), "at": "/s/x.html", "root": [], "home": []}
    outs = {"nodes": ["site", "alpha-node"], "--out": one, "--fragment-only": one}
    case("explain wave 3 P2: w3-out-flags is MET when both options write where told and nowhere else, and NOT MET when either "
         "one fails, writes nothing there, writes in the page root as well, or under <HOME>/explainers",
         lambda: _stay_met(w3_out_rule, outs, {
             f"{flag} {k}": {**outs, flag: {**one, k: v}} for flag in ("--out", "--fragment-only")
             for k, v in (("rc", 1), ("html", ""), ("root", ["features.html"]), ("home", ["features.html"]))}), READS)

    # ---- P3
    copy = "cp -n '/a t/scripts/features-template.md' '/a t/docs/features.md'"
    said = f"CANNOT RUN — /a t/{FEATURES} is missing.\n{copy}\n"
    refused = {"rc": 2, "out": said, "missing": f"/a t/{FEATURES}", "want": w3_copy_want("/a t"),
               "files": [], "copied": (0, ""), "after": first}
    case("explain wave 3 P3: w3-no-tree-refusal is MET on exit 2, the line naming the file and one copy command that leads to "
         "the page, and NOT MET on another code, no such line, a file in the page root, no copy command, two of them, "
         "one naming another file, one with anything else on its line, one that fails, or one after which no page is built",
         lambda: _stay_met(w3_no_tree_rule, refused, {
             "exit 1": {**refused, "rc": 1}, "no line": {**refused, "out": copy},
             "a file": {**refused, "files": ["features.html"]}, "no copy": {**refused, "out": said.splitlines()[0]},
             "two": {**refused, "out": said + copy},
             "words before it": {**refused, "out": said.replace(copy, f"false && {copy}")},
             "words after it": {**refused, "out": said.replace(copy, f"{copy}` ")},
             "another": {**refused, "out": said.replace(FEATURES_TEMPLATE, TEMPLATE)},
             "another tree": {**refused, "want": w3_copy_want("/t")},
             "fails": {**refused, "copied": (1, "no such file")}, "no page": {**refused, "after": {**first, "rc": 1}}}), READS)

    # ---- P4
    entry = "\n---\n\n## 21:44 — features\n\n> w3-tray-ab\n"
    sent = {"gen": (0, ""), "status": 200, "qbox": True, "posts": [{"method": "POST", "url": "http://h/questions"}],
            "sentnote": SENT, "marker_in_questions": True, "marker": "w3-tray-ab", "questions": entry}
    case("explain wave 3 P4: w3-tray-on-first-page is MET when the question is sent and stands once under the page's name, and "
         "NOT MET with no page, no 200, no tray, no POST, no `Sent`, no marker, the marker twice, or a heading naming "
         "another page",
         lambda: _stay_met(w3_tray_rule, sent, {
             "no page": {**sent, "gen": (1, "FAILED")}, "404": {**sent, "status": 404}, "no tray": {**sent, "qbox": False},
             "no POST": {**sent, "posts": []}, "not sent": {**sent, "sentnote": "sending"},
             "no marker": {**sent, "marker_in_questions": False}, "twice": {**sent, "questions": entry * 2},
             "heading": {**sent, "questions": entry.replace("— features", "— backlog-table")}}), READS)
    kept = {"gen": (0, ""), "status": 400, "said": "Refresh refused: no page runner is registered.", "same": True, "failed": []}
    case("explain wave 3 P4: w3-no-runner-refresh is MET on the 400 that says no runner is registered, and NOT MET with no "
         "first page, another status, other words, a changed page or a .regen-failed file",
         lambda: _stay_met(w3_refresh_rule, kept, {
             "no page": {**kept, "gen": (1, "FAILED")}, "500": {**kept, "status": 500}, "words": {**kept, "said": "bad page"},
             "changed": {**kept, "same": False}, "failed": {**kept, "failed": ["features.regen-failed"]}}), READS)

    # ---- P5
    twice = {"rows": ((1, "Sketch the welcome screen"), (2, "Write the setup note")),       # row 2 stands under both nodes
             "shared": ((2, "Write the setup note <i>shared · counted under site</i>"),)}

    def built(views, out="", extra="", **kw):
        text = _self_test_w3_page(views=views, extra=extra, **{**twice, **kw})
        ids = {"/features": set(ShownPage(text).ids), "/backlog-table": {"i1", "i2"}}
        return {"rc": 0, "out": out, "html": text, "answers": {f"/{v}": (200, ids.get(f"/{v}")) for v in (*views, "features")}}

    def five(**change):
        line = "not linked, no such page in /r: "
        builds = {"first": built((), line + ", ".join(W3_VIEWS)), "second": built(W3_VIEWS),
                  "third": built(("backlog-table", "goal-tree"), line + "goals"),
                  "--out": built(W3_VIEWS), "--fragment-only": built(W3_VIEWS)}
        return {"root": "/r", "nodes": ["site", "alpha-node"], "rows": [
                    ("goal-site", 1, "#1 · Sketch the welcome screen"), ("goal-site", 2, "#2 · Write the setup note"),
                    ("goal-alpha-node", 2, "#2 · Write the setup note shared · counted under site")],
                "builds": {**builds, **change}}
    every = "not linked, no such page in /r: " + ", ".join(W3_VIEWS)
    case("explain wave 3 P5: w3-links-present-only is MET over five builds that link to each page just when it is there, and NOT "
         "MET when one build links to an absent page, leaves a present one out, drops a row's text or marks it unknown, "
         "says the wrong line, fails, or draws a dead link",
         lambda: _stay_met(w3_links_rule, five(), {
             "absent page linked": five(first=built(("goals",), every)),
             "line missing": five(first=built(())), "line says too little": five(first=built((), every.replace(", goal-tree", ""))),
             "line twice": five(first=built((), every + "\n" + every)), "row dropped": five(first=built((), every, rows=())),
             "row unknown": five(first=built((), every, extra="no such backlog row")),
             "a node dropped": five(first=built((), every, nodes=("site",))),
             "line in the second": five(second=built(W3_VIEWS, every)),
             "goals left out": five(second=built(("backlog-table", "goal-tree"))),
             "rows not linked": five(second=built(("goals", "goal-tree"))),
             "third still links": five(third=built(W3_VIEWS, "not linked, no such page in /r: goals")),
             "--out leaves one out": five(**{"--out": built(("goals", "goal-tree"))}),
             "fragment leaves one out": five(**{"--fragment-only": built(("goals", "goal-tree"))}),
             "second failed": five(second={**built(W3_VIEWS), "rc": 1}),
             "dead link": five(second=built(W3_VIEWS, extra='<a href="#nowhere">x</a>')),
             "no link to a node": five(second=built(W3_VIEWS, toc=False))}), READS)

    def cut_once(b, old):
        """The build `b` with the first `old` of its page taken out; a page without one is a broken fixture."""
        before, found, after = b["html"].partition(old)
        if not found:
            raise ValueError(f"the page holds no {old!r}")
        return {**b, "html": before + after}
    plain, full = five()["builds"]["first"], five()["builds"]["second"]
    case("explain wave 3 P5: w3-links-present-only reads EVERY copy of a row and all of its text: NOT MET when the first of two "
         "copies alone loses its title or its link, when a copy loses only what follows its title, when a row is shown "
         "fewer or more times than due, or under another node",
         lambda: _stay_met(w3_links_rule, five(), {
             "first copy's title": five(first=cut_once(plain, "Write the setup note")),
             "first copy's link": five(second=cut_once(full, ' href="/backlog-table#i2"')),
             "after the title": five(first=cut_once(plain, " <i>shared · counted under site</i>")),
             "part of what follows": five(second=cut_once(full, "counted under site")),
             "once": five(first=built((), every, shared=())),
             "three times": five(first=built((), every, shared=twice["shared"] * 2)),
             "another node": five(first=built((), every, rows=twice["rows"][1:], shared=(*twice["shared"], twice["rows"][0])))}),
         READS)
    case("explain wave 3 P5: due_rows gives each open row once a node whose area its bundle names, the first tag's node as the "
         "one it is counted under, a tag below an area as that area's, and no row that is done or has no bundle",
         lambda: (due_rows(W3_STANDIN_TREE, "| 1 | **A** — why | it | S | (onboarding) | open |\n"
                           "| 2 | **B b** — why | it | S | (docs) (site/search) | parked |\n"
                           "| 3 | **C** — why | it | S | (site/print) (site/search) | open |\n"
                           "| 4 | **D** — why | it | S | (docs) | done ✅ |\n| 5 | **E** — why | open |\n"
                           "| 6 | **F** — why | it | S | (nowhere) | open |\n"),
                  len(due_rows(W3_SECOND_TREE, W3_SECOND_BACKLOG))),
         ([("goal-alpha-node", 1, "#1 · A"), ("goal-beta-node", 2, "#2 · B b"),
           ("goal-gamma-node", 2, "#2 · B b shared · counted under beta-node"), ("goal-gamma-node", 3, "#3 · C")], 7))
    answers = {"/ok": (200, None), "/features": (200, {"goal-site"}), "/gone": (404, None)}
    case("explain wave 3 P5: dead_links passes a link to an id on the page, a served path, an id the features page has and "
         "https with a host, and names an empty one, `None`, a missing id here or there, a 404, a path never asked, "
         "`//host`, http, https without a host, and a path with no `/`",
         lambda: (dead_links(ShownPage('<p id="a"></p><a href="#a"></a><a href="/ok#any"></a><a href="/features#goal-site"></a>'
                                       '<a href="https://example.com/x"></a>'), answers),
                  [d.split(" — ")[0] for d in dead_links(ShownPage("".join(f'<a href="{h}"></a>' for h in (
                      "", "None", "#b", "/features#x", "/gone", "/unasked", "//example.com", "http://example.com",
                      "https://", "ok"))), answers)], dead_links(ShownPage('<a href="/ok"></a>'), {"/ok": (500, None)})),
         ([], ["(empty)", "None", "#b", "/features#x", "/gone", "/unasked", "//example.com", "http://example.com",
               "https://", "ok"], ["/ok — answered 500"]))

    down = contextlib.nullcontext      # a server that does not start is one `Started` of rc 1; reading its port would raise

    def followed_down():
        try:
            return first_followed({"rc": 0, "out": "x", "html": "<p>x"}, down(Started(0, 1, "down")))
        except NotRun as e:
            return str(e)
    case("explain wave 3 P5: a first page that was not built has no links to follow and starts no server; one that was "
         "built, behind a server that cannot start, is not read",
         lambda: (first_followed({"rc": 1, "out": "x", "html": "<p>"}, down(Started(0, 1, "no server"))),
                  first_followed({"rc": 0, "out": "x", "html": ""}, down(Started(0, 1, "none"))),
                  followed_down()),
         ({}, {}, f"the wave-1 server did not start: {_w3_said(1, 'down')}"))

    # ---- P6
    def world(name, rows, **kw):
        tree = f"# Feature map\n\n## T\nslug: {name}\nfor: One {name}.\n\n### {name}-desk\nstate: built\nareas: ({name})\n"
        text = "".join(f"| {n} | **{t}** — why | it | S | ({name}) | open |\n" for n, t in rows)
        return {"rc": 0, "out": "", "tree": tree, "backlog": text, "html": _self_test_w3_page((name, f"{name}-desk"), rows, **kw)}
    a, b = world("site", ((1, "Sketch a screen"),)), world("harbour", ((11, "Mark a shoal"), (12, "Oil a winch")))
    words = lambda one, two=b: {"worlds": [one, two], "slugs": ["accounts", "playlist-sync"]}  # noqa: E731
    redo = lambda **kw: words(world("site", ((1, "Sketch a screen"),), **kw))  # noqa: E731
    case("explain wave 3 P6: w3-own-words is MET over two worlds that each show their own words, and NOT MET when a page drops one "
         "of its rows, shows the other world's node or row or a slug of this repository, gives no time or no command, "
         "speaks of a hook or a self-test, claims enforcement, was not built, or when the SECOND world's page is the "
         "first's",
         lambda: _stay_met(w3_words_rule, words(a), {
             "row dropped": words({**a, "html": _self_test_w3_page(("site", "site-desk"), ())}),
             "other's node": redo(extra="harbour-desk"), "other's row": redo(extra="Oil a winch"),
             "our slug": redo(extra="see accounts"), "no time": redo(built=W3_REBUILD),
             "no command": redo(built="Built 2026-12-25 21:44."),
             "hook": redo(built=f"Built 2026-12-25 21:44. {W3_REBUILD}. The hook rebuilds it."),
             "self-test": redo(extra="the self-test refuses it"),
             "enforced": redo(legend="Tree: docs/features.md · Enforced by scripts/check-features.py"),
             "no legend": redo(legend="Tree"), "not built": words({**a, "rc": 1}),
             "second is the first": words(a, {**b, "html": a["html"]})}), READS)
    held = own_words(a) | own_words(b)
    case("explain wave 3 P6: w3-held-words is MET when the two pages' own words are the held ones, NOT MET on a sentence more, on "
         "one gone, with nothing held, or with no page; and a world's names, numbers, date and commit are none of them",
         lambda: (_stay_met(w3_held_rule, {"worlds": [a, b], "held": held}, {
             "one more": {"worlds": [world("site", ((1, "Sketch a screen"),), extra="<p>An unheld sentence.</p>"), b], "held": held},
             "one gone": {"worlds": [a, b], "held": held | {"A sentence no page shows"}},
             "none held": {"worlds": [a, b], "held": ()}, "no page": {"worlds": [{**a, "rc": 1}, b], "held": held}}),
             own_words(world("site", ((1, "Sketch a screen"),), extra="<i>2026-12-25 21:44 · 1a9dbced6 · uncommitted changes</i>"
                             "<i>12 of 34</i>")) - own_words(a)), (READS, {"of"}))

    def built_words():
        from concurrent.futures import ThreadPoolExecutor
        with (tempfile.TemporaryDirectory(prefix="w3-words-") as here, tempfile.TemporaryDirectory(prefix="w3-words-") as there,
              ThreadPoolExecutor(2) as pool):
            src = _commit(_map_files(Path(here) / "src"))
            building = (pool.submit(lambda: w3_first(Ctx(src, Path(here)), "first")),
                        pool.submit(lambda: w3_first(Ctx(src, Path(there)), "second")))
            one, two = (page.result() for page in building)
        more = {**two, "html": two["html"].replace("<footer>", "<footer><p>Our own team meets here.</p>")}
        return [w3_held_rule({"worlds": [one, two], "held": WAVE3_HELD_WORDS}),
                w3_held_rule({"worlds": [one, more], "held": WAVE3_HELD_WORDS}),
                w3_held_rule({"worlds": [one, two], "held": (*WAVE3_HELD_WORDS, "A word on neither page")})]
    case("explain wave 3 P6: the first pages this repository's generator builds in the two worlds show exactly the words of "
         "WAVE3_HELD_WORDS; one sentence more on a page is named, and so is one held word no page shows", built_words,
         [(True, f"{len(WAVE3_HELD_WORDS)} pieces of the page's own words, all held"),
          (False, "1 shown and not held: 'Our own team meets here.'"),
          (False, "1 held and not shown: 'A word on neither page'")])

    # ---- P7
    def tally(change=None):
        return {rel: (0, f"self-test: {n}/{n} passed") for rel, n in {**WAVE3_BASE_COUNTS, **(change or {})}.items()}
    lower = {rel: tally({rel: n - 1}) for rel, n in WAVE3_BASE_COUNTS.items() if rel not in W3_TRAY_PAIR}
    one_, two_ = W3_TRAY_PAIR
    case("explain wave 3 P7: w3-suites-fresh is MET at the base counts, and with a tray case moved between its two scripts, and "
         "NOT MET with any suite one case lower, the two tray scripts one lower together, a full count under exit 1, a "
         "suite that names no tally, or a suite not run",
         lambda: (w3_suites_rule({"suites": tally({one_: WAVE3_BASE_COUNTS[one_] + 2, two_: WAVE3_BASE_COUNTS[two_] - 2})})[0],
                  _stay_met(lambda s: w3_suites_rule({"suites": s}), tally(), {
                      **lower, "the pair": tally({two_: WAVE3_BASE_COUNTS[two_] - 1}),
                      "exit 1": {**tally(), FEATURES_GEN: (1, "80/80 passed")}, "no tally": {**tally(), FEATURES_GEN: (0, "done")},
                      "part": {**tally(), FEATURES_GEN: (0, "90/91 passed")},
                      "not run": {r: v for r, v in tally().items() if r != FEATURES_GEN}})), (True, READS))
    here = {rel: (0, "") for rel in W3_CHECKERS}
    case("explain wave 3 P7: w3-checkers-here is MET when both checkers exit 0, and NOT MET when either exits 1 or was not run",
         lambda: _stay_met(w3_checkers_rule, here, {**{r: {**here, r: (1, "FAIL")} for r in here},
                                                    "one alone": {W3_CHECKERS[0]: (0, "")}}), READS)
    old = _self_test_w3_page(built="<strong>Built 2026-12-25T21:44.</strong> The hook lags. 3 PR subjects were read at that moment.",
                   legend="Tree: docs/features.md · Enforced by x", extra="<p>Note. ⚠ The capitalisation here is load-bearing: "
                   'the self-test asserts it —\n    measured, it did.</p>'
                   '<span class="chrome-when">generated <time>2026-12-25 21:44 · 1a9dbced6</time></span>')
    new = _self_test_w3_page(built="<strong>Built 2027-01-02T03:04.</strong> The hook lags. 9 PR subjects were read at that moment.",
                   legend="Tree: docs/features.md", extra='<p>Note.</p><span class="chrome-when">generated '
                   "<time>2027-01-02 03:04 · abcdef012</time></span>")
    same = {"before": old, "after": new, "before_run": (0, ""), "after_run": (0, "")}
    case("explain wave 3 P7: w3-home-page-unchanged is MET when the pages differ in the bar's stamp, the build time, the count "
         "read and the two sentences alone, and NOT MET when a row, a link or the hook's sentence differs, when a side "
         "failed, or when neither page has a node",
         lambda: _stay_met(w3_home_rule, same, {
             "row": {**same, "after": new.replace("Sketch", "Skip")}, "link": {**same, "after": new.replace("#goal-site", "#x")},
             "hook": {**same, "after": new.replace("The hook lags. ", "")}, "failed": {**same, "after_run": (1, "")},
             "base failed": {**same, "before_run": (1, "")}, "no node": {**same, "before": "<p>x</p>", "after": "<p>x</p>"}}), READS)
    case("explain wave 3 P7: w3-home-page-unchanged sets aside only what P7 (c) names: NOT MET when two spaces stand for one "
         "inside a paragraph, a line break for a space, or a sentence follows the self-test's in either page",
         lambda: _stay_met(w3_home_rule, same, {
             "two spaces": {**same, "after": new.replace("The hook lags.", "The hook  lags.")},
             "a line break": {**same, "after": new.replace("The hook lags.", "The hook\nlags.")},
             "a last line break": {**same, "after": new + "\n"},
             "line breaks before the legend": {**same, "after": new.replace('<p class="legend">', '\n\n<p class="legend">')},
             "a space before the legend": {**same, "after": new.replace('<p class="legend">', ' <p class="legend">')},
             "a line break before the self-test's": {**same, "before": old.replace("Note. ⚠", "Note.\n ⚠")},
             "a space left where it was": {**same, "after": new.replace("<p>Note.</p>", "<p>Note. </p>")},
             "a sentence more": {**same, "after": new.replace("<p>Note.</p>", "<p>Note. Another one.</p>")},
             "a sentence gone": {**same, "before": old.replace("measured, it did.", "measured, it did. Another one.")}}), READS)
    def noted(note, after="<p class=\"legend\">A second note.</p>"):
        return {side: same[side].replace("</body>", f"{text}{after}</body>") for side, text in (
            ("before", '<p class="legend"><strong>Two of the six sources are keyword matches, once.</strong>\n  Old.</p>'),
            ("after", note))}
    said = '<p class="legend"><strong>Two of the six sources are keyword matches: now.</strong> New, and\n longer.</p>'
    case("explain wave 3 P7: w3-home-page-unchanged sets aside the text of the note on keyword matches (backlog #1089) and "
         "nothing more: NOT MET when the next note differs, a sentence follows it, or the note is gone",
         lambda: _stay_met(w3_home_rule, {**same, **noted(said)}, {
             "the next note": {**same, **noted(said), "after": noted(said, '<p class="legend">A new note.</p>')["after"]},
             "a sentence after it": {**same, **noted(said + "<p>One more.</p>")}, "gone": {**same, **noted("")},
             "the note twice": {**same, **noted(said + said)}}), READS)
    case("explain wave 3 P7: a tree whose history lacks the base commit is NOT RUN naming it, for the page and for the "
         "mutations both, never a comparison",
         lambda: [(lambda e: (type(e).__name__, WAVE3_BASE[:9] in str(e)))(_raised_by(
             lambda f=f: f(types.SimpleNamespace(src=REPO, cache={}), present=lambda src, commit: False)))
             for f in (fetch_w3_home, fetch_w3_mutations)], [("NotRun", True)] * 2)
    scripts = (*WAVE3_BASE_COUNTS, W3_INSTRUMENT)
    cuts = {**WAVE3_CUTS, "N": W3_CHECKERS}      # one cut that names both checkers too
    read = (*scripts, *W3_CHECKERS)
    grew_rule = functools.partial(w3_mutations_rule, cuts=cuts)
    grew: dict = {"new": {r: [[f"explain wave 3 cut {c}: a case of {r}"] for c, edits in cuts.items() if r in edits]
                          for r in read}, "base": {r: "" for r in read}, "pins": {"x": 3}, "lists": {"x": 3}}
    grew["new"][W3_INSTRUMENT] = [*([f"explain wave 3 P{n}: a rule"] for n in range(1, 9)),
                                  *([f"explain wave 3 C{n}: a rule"] for n in range(1, 5))]
    grew["ok"] = {r: set(itertools.chain(*v)) for r, v in grew["new"].items()}
    grew["counts"] = {r: (20, 20 + len(v)) for r, v in grew["new"].items()}

    def less(key, rel, value):
        return {**grew, key: {**grew[key], rel: value}}
    tray_moved = {**grew, "new": {**grew["new"], two_: []}, "counts": {**grew["counts"], one_: (20, 22), two_: (20, 19)}}
    case("explain wave 3 P7: w3-mutations-grew is MET with a new mutation a script a cut, its case printed as passed, and with "
         "cut K's in one of the two tray scripts, and NOT MET when a script gained none, a case was not printed, the "
         "base already held it, the instrument lacks one of P1 to P8, or a pin disagrees",
         lambda: (grew_rule(grew)[0], grew_rule(tray_moved)[0], _stay_met(grew_rule, grew, {
             **{f"{r} gained none": less("new", r, []) for r in read if r not in W3_TRAY_PAIR},
             "neither tray script": {**grew, "new": {**grew["new"], one_: [], two_: []}},
             "not printed": less("ok", SERVER, set()), "in the base": less("base", SERVER, "x explain wave 3 cut J: y"),
             **{f"{k} missing": less("new", W3_INSTRUMENT, [e for e in grew["new"][W3_INSTRUMENT] if f" {k}:" not in e[0]])
                for k in ("P5", "C1", "C2", "C3", "C4")},
             "pin": {**grew, "pins": {"x": 2}}, "no pin": {**grew, "pins": {}}})), (True, True, READS))
    case("explain wave 3 P7: w3-mutations-grew counts entries: NOT MET when a list is cut to three entries with its pin to match, "
         "when an entry is replaced and none added, when a script two cuts edit gained one, when the two tray scripts "
         "together gained none, or when the instrument gained eleven",
         lambda: _stay_met(grew_rule, grew, {
             "cut to three": {**less("counts", SERVER, (327, 3)), "pins": {"x": 3, "explainer-serve": 3},
                              "lists": {"x": 3, "explainer-serve": 3}},
             "replaced": less("counts", "scripts/page_markup.py", (20, 20)), "one of three": less("counts", FEATURES_GEN, (20, 21)),
             "the pair": {**grew, "counts": {**grew["counts"], one_: (20, 21), two_: (20, 19)}},
             "a checker two cuts edit": less("counts", W3_CHECKERS[0], (20, 21)),
             "eleven": less("counts", W3_INSTRUMENT, (20, 31))}), READS)

    def told(rule, good, broken: dict):
        """(the verdict on `good`, the names in `broken` the rule calls MET or refuses without the words given)."""
        verdicts = {name: (rule(obs), words) for name, (obs, words) in broken.items()}
        return rule(good)[0], [name for name, ((met, text), words) in verdicts.items() if met or words not in text]
    j, k, m = (f"explain wave 3 cut {c}: a case of {FEATURES_GEN}" for c in "JKM")      # the cuts that edit it here
    case("explain wave 3 P7: w3-mutations-grew counts one new mutation for one cut: NOT MET, naming the cut and the script, when "
         "one names the cases of two cuts and an unrelated one makes up the growth, or when three cuts share two; MET when a "
         "mutation of each cut's own can be found, whichever comes first in the list",
         lambda: (told(grew_rule, less("new", FEATURES_GEN, [[j, k], [j, m], [m]]), {
             "one for two": (less("new", FEATURES_GEN, [[j, k], ["an unrelated case"], [m]]),
                             "cut K, gen-features-page.py: each new mutation that names its case counts for another cut"),
             "two for three": (less("new", FEATURES_GEN, [[j, k, m], [j, k, m], ["an unrelated case"]]),
                               "cut M, gen-features-page.py: each new mutation")}),
                  grew_rule(less("new", FEATURES_GEN, [[j, m], [k, j], [k]]))[0]), (READS, True))

    def fetched_names(**expects) -> list:
        with tempfile.TemporaryDirectory(prefix="w3-lists-") as td:
            lists = Path(td) / "scripts" / "mutations"
            lists.mkdir(parents=True)
            for rel in read:
                stem = Path(rel).stem
                named = expects.get(stem.replace("-", "_"), "a case")
                (lists / f"{stem}.json").write_text(json.dumps([{"expect": named}, {"expect": None}, {"name": "no expect"}]))
            (lists / "expected_mutations.py").write_text("EXPECTED_MUTATIONS = {}")
            ctx = types.SimpleNamespace(src=Path(td), cache={
                "w3-suites": {rel: (0, "ran") for rel in WAVE3_BASE_COUNTS},
                **{f"w3-suite {rel}": (0, "ran") for rel in W3_CHECKERS}})
            names = fetch_w3_mutations(ctx, present=lambda src, commit: True)["new"]
        return [names["scripts/page_markup.py"], names[two_]]
    case("explain wave 3 P7: w3-mutations-grew reads a mutation that names one case, one that names a list of them, each "
         "of the list a name of its own, and one that names none; without the base commit it reads none of them",
         lambda: [fetched_names(gen_backlog_page=["first", "second"]), fetched_names(page_markup=["alone"], gen_backlog_page="one"),
                  type(_raised_by(lambda: fetch_w3_mutations(Ctx(REPO, REPO), present=lambda src, commit: False))).__name__],
         [[[["a case"], [], []], [["first", "second"], [], []]], [[["alone"], [], []], [["one"], [], []]], "NotRun"])

    # ---- P8
    tray = "<p id=\"qbox\"></p>"
    done = {"rc": 0, "out": f"⚠  {W3_NO_TRAY}: nothing to lift it from", "before": "", "after": _self_test_w3_page()}
    keep = {"rc": 1, "out": "FAILED — no tray to lift; /t/features.html is kept as it was", "before": tray, "after": tray,
            "page": "/t/features.html"}
    ways = {"no page": done, "a page without the tray": {**done, "before": W3_OLD_PAGE}, "a page with the tray": keep,
            **{w: {**keep, "marker": True} for w in W3_COMPOSER_WAYS}}
    why = {"a page with the tray": "no tray to lift", "exit 3, a page without the tray": "brief-compose.py exited 3: no output",
           "exit 0, no file": "brief-compose.py exited 0 and wrote no page",
           "exit 0, a page without the tray": "brief-compose.py exited 0 and wrote a page without the Ask tray"}
    ways.update({w: {**ways[w], "out": f"FAILED — {why[w]}; /t/features.html is kept as it was"} for w in why})
    lay = lambda name, **kw: {**ways, name: {**ways[name], **kw}}  # noqa: E731
    kept_at = lambda at: {**ways, **{w: {**ways[w], "page": at,  # noqa: E731
                                         "out": f"FAILED — {why[w]}; none here; {at} is kept as it was"} for w in why}}
    exit3 = next(iter(W3_COMPOSER_WAYS))
    case("explain wave 3 P8: w3-keeps-tray-page is MET when a page with its tray is kept in every way to fail and one without is "
         "replaced and said, and NOT MET when a kept page changes or goes, the exit is 0, no `FAILED` line is printed, "
         "the composer was never run, the warning is missing, or the page without a tray is left as it was",
         lambda: _stay_met(w3_keeps_rule, ways, {
             "replaced": lay("a page with the tray", after=_self_test_w3_page()), "removed": lay(exit3, after=""),
             **{f"{w} replaced": lay(w, after=_self_test_w3_page()) for w in W3_COMPOSER_WAYS},
             "exit 0": lay("a page with the tray", rc=0), "exit 2": lay(exit3, rc=2), "no FAILED": lay(exit3, out="done"),
             "never run": lay(exit3, marker=False), "no warning": lay("no page", out="wrote it"),
             "exit 1 with no page": lay("no page", rc=1), "left as it was": lay("a page without the tray", after=W3_OLD_PAGE)}),
         READS)
    case("explain wave 3 P8: w3-keeps-tray-page wants the reason: NOT MET in any of the four kept ways on a bare `FAILED`, on one "
         "that says the page is kept and not why, or on one that says why and not that it is kept",
         lambda: _stay_met(w3_keeps_rule, ways, {
             f"{w}: {out}": lay(w, out=out.replace("no tray", why[w])) for w in why
             for out in ("FAILED", "FAILED — ", "FAILED — kept as it was", "FAILED — /t/features.html is kept as it was",
                         "FAILED — no tray", "FAILED — no tray; /t/features.html is not kept as it was",
                         "FAILED — no tray; kept as it was", "FAILED — no tray; is kept as it was",
                         "FAILED — ; /t/features.html is kept as it was", "FAILED — no tray; /t/other.html is kept as it was",
                         "FAILED — no tray; /t/features.html is kept as it was not")}), READS)
    case("explain wave 3 P8: w3-keeps-tray-page is MET at any path the page may have: one with a space, one with a `;`, and a "
         "reason with a `;` of its own",
         lambda: [w3_keeps_rule(kept_at("/t/my pages/features.html"))[0], w3_keeps_rule(kept_at("/t/x;features.html"))[0]],
         [True, True])
    # Each stand-in outcome, and the reason the generator gives for the same outcome with its own check of it taken out.
    unread = "[Errno 2] No such file or directory: '/t/.features-x/features.html'"
    for way, name, other in (
            (exit3, "a composer that exits 3 needs its exit code as the reason", why["exit 0, a page without the tray"]),
            ("exit 0, no file", "a composer that writes no page needs the missing page as the reason", unread),
            ("exit 0, a page without the tray", "a composer that writes a page without the tray needs that as the reason",
             why["exit 0, no file"])):
        case(f"explain wave 3 P8: w3-keeps-tray-page, {name}: NOT MET, naming the outcome, when the page is kept for "
             "another reason",
             lambda way=way, other=other: told(w3_keeps_rule, ways, {
                 said: (lay(way, out=f"FAILED — {said}; /t/features.html is kept as it was"), f"{way}: exit 1, not 1 with")
                 for said in (other, "no tray to lift")}), READS)

    def stand_in_leaves():
        """Per run of two stand-ins, one that writes and exits 0 and one that writes nothing and exits 3: the files in
        the page's folder, whether it left its marker, and its exit code."""
        with tempfile.TemporaryDirectory(prefix="w3-stand-in-") as d:
            writing, silent = (Path(d).resolve() / name / "tree" for name in ("writing", "silent"))
            for tree in (writing, silent):
                (tree / "scripts").mkdir(parents=True)
                (tree / "pages").mkdir()
                (tree / "scripts/brief-compose.py").write_text("X = 1\n")
            left = []
            for tree, marker in ((writing, stand_in_composer(writing, 0, True)),
                                 (silent, stand_in_composer(silent, 3, False))):
                ran = subprocess.run([sys.executable, str(tree / "scripts/brief-compose.py"), "--out",
                                      str(tree / "pages/x.html")], env=_env(tree), capture_output=True)
                left.append((sorted(p.name for p in (tree / "pages").iterdir()), marker.is_file(), ran.returncode))
            return left
    case("explain wave 3 P8: the stand-in composer leaves the fragment beside the page as the real one does, and neither when it "
         "writes nothing, so a page without the tray is refused for its tray and not for a missing file",
         stand_in_leaves, [(["x.fragment.html", "x.html"], True, 0), ([], True, 3)])
    case("explain wave 3 P7: a mutation that names its case in a string gives one name, one that names several in a list gives "
         "each, so the rule reads names only",
         lambda: [expect_names([{"expect": "a b"}, {"expect": ["c", "d"]}]), expect_names([])], [["a b", "c", "d"], []])

    # ---- a child that could not be observed
    def child(call, code, **kw):
        """`call` (one of the three child helpers) over `python3 -c <code>` in a fresh folder: its answer, or its NotRun."""
        with tempfile.TemporaryDirectory(prefix="w3-child-") as d:
            tree = Path(d).resolve()
            exe = tree / "python3"
            exe.write_text(f'#!/bin/sh\nexec {shlex.quote(sys.executable)} "$@"\n')
            exe.chmod(0o755)
            world = types.SimpleNamespace(env=_env(tree), bindir=tree)
            argv = ["-c", code, str(tree / "pid")]
            try:
                got = call(tree, argv, **kw) if call is run_child else call(world, tree, argv, **kw)
            except NotRun as e:
                got = str(e).rpartition("` ")[2]
            return got, int(_read(tree / "pid") or 0)
    dies = "import os, signal; print('half', flush=True); os.kill(os.getpid(), signal.SIGTERM)"
    case("explain wave 3 r1 CL-7: a child ended by a signal is NOT RUN naming it, through each of the three waves' helpers; an "
         "exit code of its own, 0 or not, is an answer",
         lambda: [(child(call, dies)[0], child(call, "print('no'); raise SystemExit(3)")[0])
                  for call in (run_child, world_child, w3_child)],
         [(f"was ended by SIGTERM{where}", (3, "no\n")) for where in ("", " in the wave-2 world", " in the wave-3 world")])
    case("explain wave 3 r1 CX-4: a wave-3 child that prints nothing is NOT RUN, and so is a suite; a checker, whose exit code is "
         "the whole answer, is not",
         lambda: (child(w3_child, "pass")[0], child(run_child, "pass", speaks=True)[0], child(run_child, "pass")[0]),
         ("printed nothing (rc 0) in the wave-3 world", "printed nothing (rc 0)", (0, "")))

    def outlived():
        """(what a timed-out child's helper says, whether the child IT started still runs). The limit grows until the child
        had the time to start its own, so a slow machine does not decide the case."""
        code = ("import subprocess, sys, time\n"
                "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])\n"
                "open(sys.argv[1], 'w').write(str(p.pid))\ntime.sleep(120)")
        limit = 1
        while True:
            said, pid = child(w3_child, code, timeout=limit)
            if pid or limit > 60:
                break
            limit *= 2
        end = time.monotonic() + 10
        while (alive := _pid_alive(pid)) and time.monotonic() < end:
            time.sleep(0.05)
        if alive:
            os.kill(pid, signal.SIGKILL)
        return re.sub(r"\d+ s", "N s", said), bool(pid), alive
    case("explain wave 3 r1 CX-6: on a timeout the child's own children are ended with it",
         outlived, ("did not finish within N s in the wave-3 world", True, False))

    # ---- the readers
    case("explain wave 3: tree_nodes reads a trunk's slug and each `###` name with a field after it, and no prose heading; "
         "open_rows leaves a done row out; the second world shares no node, title or count with the first",
         lambda: (tree_nodes(W3_STANDIN_TREE + "\n### Notes\nProse.\n"), open_rows(W3_SECOND_BACKLOG).get(18),
                  open_rows("| 4 | **A** — b | done ✅ |\n| 5 | **C** — d | parked |\n"),
                  len(tree_nodes(W3_SECOND_TREE)), len(open_rows(W3_SECOND_BACKLOG)),
                  set(tree_nodes(W3_SECOND_TREE)) & set(tree_nodes(W3_STANDIN_TREE))),
         (["site", "alpha-node", "beta-node", "gamma-node"], None, {5: "C"}, 6, 7, set()))
    case("explain wave 3: nine_setting makes each setting's files and no others, and names the value and the folder to run from",
         _nine_made, [
             ("unset", None, "tree", []), ("blank", "  ", "tree", []),
             ("own, present", "tree/docs/explainers", "tree", ["tree/docs/explainers"]),
             ("own, missing", "tree/docs/explainers", "tree", []),
             ("own, missing, run from a subfolder", "tree/docs/explainers", "tree/sub", ["tree/sub"]),
             ("a file", "else", "tree", ["else"]), ("elsewhere, missing", "nope", "tree", []),
             ("own, docs a symlink", "tree/docs/explainers", "tree", ["docs_real"]),
             ("elsewhere, a symlink", "lnk", "tree", ["lnk", "real"])])

    # ---- C1 to C4: the two checkers and the three suites
    _w3_checker_cases(case)

    # ---- the acceptance run
    _w3_accept_cases(case)

    # ---- the wave and its pins
    case("explain wave 3: WAVES holds wave 3, its subset and twenty-seven targets, and every one of them is "
         "required; an unknown --require id is rc 2 naming it, and nothing runs",
         lambda: (WAVES[3].subset, len(WAVES[3].targets), len({t.id for t in WAVES[3].targets}),
                  set(WAVE3_REQUIRED) ^ {t.id for t in WAVES[3].targets},
                  (lambda g: (g[0], g[1].startswith("CANNOT RUN: "), "w3-nope" in g[1]))(
                      said_by("--wave", "3", "--run", "--require", "w3-closure,w3-nope"))),
         ("explain-wave-3", 27, 27, set(), (2, True, True)))
    nine = ("w3-no-goal-tree", "w3-checker-situations", "w3-goal-tree-step", "w3-anchors-suite-world", "w3-features-suite-world",
            "w3-page-suite-world", "w3-anchors-suite-here", "w3-features-suite-here", "w3-page-suite-here")
    edited = (("L", "scripts/check-features.py"), ("N", "scripts/check-anchors.py"), ("N", "scripts/check-features.py"),
              ("N", "scripts/gen-features-page.py"))

    def lacking(required, cuts):
        return [i for i in nine if i not in required] + [(c, s) for c, s in edited if s not in cuts.get(c, ())]
    case("explain wave 3 C4: WAVE3_REQUIRED holds the nine targets of the checkers, and WAVE3_CUTS cut L's one script and cut N's "
         "three; any one taken out is named",
         lambda: (lacking(WAVE3_REQUIRED, WAVE3_CUTS),
                  [lacking([i for i in WAVE3_REQUIRED if i != gone], WAVE3_CUTS) for gone in nine],
                  [lacking(WAVE3_REQUIRED, {**WAVE3_CUTS, c: [x for x in WAVE3_CUTS[c] if x != s]}) for c, s in edited]),
         ([], [[i] for i in nine], [[e] for e in edited]))
    ci = (REPO / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    off = lambda cmd: re.sub(rf"^( *)run: {re.escape(cmd)}$",  # noqa: E731
                             lambda m: f'{m[1]}run: "true"\n{m[1]}# run: {cmd}', ci, flags=re.M)
    case("pin W3-1: a step of ci.yml runs the explain-wave-3 subset closure; with that step's command only in a comment, or "
         "the subset of wave 2, the pin is red",
         lambda: (pin_red(ci, W3_1), pin_red(off(W3_1), W3_1) is None,
                  pin_red(ci.replace("--subset explain-wave-3", "--subset explain-wave-2"), W3_1) is None), (None, False, False))
    case("pin W3-2: a step of ci.yml runs wave 3's targets requiring exactly WAVE3_REQUIRED; with that command only in a "
         "comment, or one required id dropped, the pin is red",
         lambda: (pin_red(ci, W3_2), pin_red(off(W3_2), W3_2) is None,
                  pin_red(ci.replace("w3-closure,w3-closure-generator,", "w3-closure,"), W3_2) is None), (None, False, False))
    case("pin W3-3: a step of ci.yml runs the tree checker with `--goal-tree`; with that command only in a comment, or the "
         "flag dropped, the pin is red",
         lambda: (pin_red(ci, W3_3), pin_red(off(W3_3), W3_3) is None,
                  pin_red(ci.replace(W3_3, W3_3.removesuffix(" --goal-tree")), W3_3) is None), (None, False, False))
    keyed = lambda cmd, key, after=False: re.sub(  # noqa: E731
        rf"^( *)run: {re.escape(cmd)}$",
        lambda m: f"{m[0]}\n{m[1]}{key}" if after else f"{m[1]}{key}\n{m[0]}", ci, flags=re.M)
    case("pins W3-1 to W3-3, W4-1, W4-2, W5-1 and W5-2: none of the steps carries a key that lets its failure pass; with `continue-on-error` or `if` among a "
         "step's own keys, before its command or after it or on its first line, the pin is red; a key of the next step, "
         "or the text in a comment, is not the step's",
         lambda: [[step_excused(ci, cmd), *(step_excused(keyed(cmd, key, after), cmd) for after in (False, True)
                                            for key in ("continue-on-error: true", "if: false", "# if: false")),
                   step_excused(keyed(cmd, "env:\n          NOTE: x\n      - if: always()\n        name: next", True), cmd),
                   step_excused(f"    steps:\n      - if: false\n        run: {cmd}\n", cmd),
                   step_excused(f"    steps:\n      - run: {cmd}\n      - run: x\n        continue-on-error: true\n", "x")]
                  for cmd in (W3_1, W3_2, W3_3, W4_1, W4_2, W5_1, W5_2)],
         [[[], ["continue-on-error"], ["if"], [], ["continue-on-error"], ["if"], [], [], ["if"], ["continue-on-error"]]] * 7)


def _self_test_w4_world_cases(case):
    """Explain wave 4, plan Task 3: the new project the targets run in."""
    def beside(d, scratch):
        """Every file of `d` outside `scratch`, with the time it was written."""
        return {str(p): p.lstat().st_mtime_ns for p in d.rglob("*") if p.is_file() and scratch not in p.parents}

    def holds(p, branch):
        """What the project `p`, built on `branch`, holds and does."""
        git = lambda *a: subprocess.run(["git", *a], cwd=p.tree, env=_fixture_git().env(), capture_output=True,  # noqa: E731
                                        text=True).stdout.split()
        gh = lambda *a: _child(p.world.bindir / "gh", a, p.tree, p.world.env, 30)  # noqa: E731
        answers = [gh("repo", "view", "--json", "x"), gh("pr", "list"), gh("issue", "list", "--state", "open"),
                   gh("api", "repos/{owner}/{repo}/actions/artifacts?per_page=1")]
        quiet = not p.gh_log.exists()
        unknown = [gh("api", "user"), gh("pr", "merge", "7")]
        return {"branch": git("branch", "--show-current"),
                "its origin holds it": git("rev-parse", f"origin/{branch}") == git("rev-parse", "HEAD") != [],
                "commits": git("rev-list", "--count", "HEAD"), "clean": git("status", "--porcelain"),
                "asks": [f for f in git("ls-files") if f.startswith(ASKS)], "threads": _read(p.tree / THREADS),
                "has": [(p.tree / f).is_file() for f in ("scripts/goal-tree.py", "scripts/session-state.py", BACKLOG, FEATURES)],
                "answers": [(code, json.loads(said)) for code, said in answers], "known calls not logged": quiet,
                "unknown": unknown, "log": _read(p.gh_log).splitlines()}

    def two_projects():
        """Two projects built on two branches with two sets of files, by a process whose own home is an empty folder."""
        with tempfile.TemporaryDirectory(prefix="w4-world-") as td:
            d = Path(td).resolve()
            src, home = _commit(_map_files(d / "src")), os.environ.get("HOME")
            for name in ("home", "one", "two"):
                (d / name).mkdir()
            os.environ["HOME"] = str(d / "home")
            try:
                before = beside(d, d / "one")
                one = wave4_world(Ctx(src, d / "one"), "p", branch="master")
                same = [beside(d, d / "one") == before and list((d / "one").iterdir()) == [one.tree.parent]]
                before = beside(d, d / "two")
                two = wave4_world(Ctx(src, d / "two"), "other", branch="trunk",
                                  files={f"{ASKS}/2026-12-29-x.md": "# x?\n", THREADS: "## GOAL site-pages\n"})
                same.append(beside(d, d / "two") == before and list((d / "two").iterdir()) == [two.tree.parent])
                t0 = time.time()
                rc, out, at = w4_child(one, ["-c", "import os; print(os.environ['HOME'], os.environ['EXPLAINER_SERVE_ROOT'], sep=chr(10))"])
                asked = w4_child(two, ["-c", "import os; print(os.getcwd()); raise SystemExit(3)"], cwd=two.world.tmpdir)
                child = [(rc, out.splitlines() == [str(one.world.home), str(one.tree / PAGE_ROOT)], t0 <= at <= time.time()),
                         (asked[0], asked[1].splitlines() == [str(two.world.tmpdir)])]
                return same, child, holds(one, "master"), holds(two, "trunk")
            finally:
                os.environ.pop("HOME") if home is None else os.environ.update(HOME=home)
    one = {"branch": ["master"], "its origin holds it": True, "commits": ["1"], "clean": [],
           "asks": ["docs/asks/.gitkeep"], "threads": _read(REPO / "scripts/goal-threads-template.md"), "has": [True] * 4,
           "answers": [(0, {"nameWithOwner": "world/project"}), (0, []), (0, []), (0, {"t": 0, "a": []})],
           "known calls not logged": True, "unknown": [(1, ""), (1, "")], "log": ["api user", "pr merge 7"]}
    case("explain wave 4: a new project is one commit on its branch, which its origin holds, with the documents given it; its "
         "`gh` answers each known call in its own shape, logs any other and fails it; its programs run in its own home and "
         "page root; and nothing is written beside it", two_projects,
         ([True, True], [(0, True, True), (3, True)], one,
          {**one, "branch": ["trunk"], "asks": ["docs/asks/.gitkeep", "docs/asks/2026-12-29-x.md"],
           "threads": "## GOAL site-pages\n"}))
    def three_runs():
        """The records of three runs in one new project: one that writes, one that writes a file again as it was, one that
        only prints; and of one in another tree under the same world, started in a folder of that tree."""
        with tempfile.TemporaryDirectory(prefix="w4-runs-") as td:
            d = Path(td).resolve()
            p = wave4_world(Ctx(_commit(_map_files(d / "src")), d), "runs")
            other = dataclasses.replace(p, tree=d / "src")
            write = "import os, pathlib as P, subprocess; P.Path('a.txt').write_text('x'); "
            return [w4_run(p, ["-c", write + "P.Path(os.environ['HOME'], 'b.txt').write_text('y'); P.Path('__pycache__').mkdir(); "
                                             "P.Path('__pycache__/c').write_text('z'); subprocess.run(['gh', 'api', 'user']); print(1)"]),
                    w4_run(p, ["-c", write + "print(2); raise SystemExit(3)"]), w4_run(p, ["-c", "print(3)"]),
                    w4_run(other, ["-c", write + "print(4)"], cwd=other.tree / "scripts")]
    case("explain wave 4 P2: a run's record holds its exit code and output, each file it wrote in the project and in the home "
         "folder, one written again as it was among them and Python's caches not, and its own unanswered calls to `gh`",
         three_runs, [_w4_ran("1\n", wrote=["a.txt"], home=["b.txt"], calls=["api user"]), _w4_ran("2\n", rc=3, wrote=["a.txt"]),
                      _w4_ran("3\n"), _w4_ran("4\n", wrote=["scripts/a.txt"])])

    def asked_of_a_stub():
        """What two servers, which answer every GET with one id, the port and path asked, and the header they were sent, say
        to `request` and `follow_links`: `one` and `two` stand for their ports."""
        import http.server

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                name = "one" if self.server is first else "two"
                body = f'<p id="{name}{self.path}">{self.headers.get("X-Page")}</p>'.encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass
        with http.server.ThreadingHTTPServer(("127.0.0.1", 0), H) as first, \
                http.server.ThreadingHTTPServer(("127.0.0.1", 0), H) as second:
            for srv in (first, second):
                threading.Thread(target=srv.serve_forever, daemon=True).start()
            one, two = first.server_address[1], second.server_address[1]
            try:
                return (request(one, "GET", "/a", headers={"X-Page": "yes"}), request(two, "GET", "/b"),
                        follow_links(one, '<a href="/goals#g">g</a><a href="/features">f</a>'),
                        follow_links(two, '<a href="/goals#h">g</a><a href="#top">t</a><a href="/other">o</a>', every=True))
            finally:
                first.shutdown()
                second.shutdown()
    case("explain wave 4 P5: a request carries the header it is given, and following a page's links reads the ids of the "
         "features and backlog pages alone, or of every page when it is told to", asked_of_a_stub,
         ((200, '<p id="one/a">yes</p>'), (200, '<p id="two/b">None</p>'),
          {"/goals": (200, None), "/features": (200, {"one/features"})},
          {"/goals": (200, {"two/goals"}), "/other": (200, {"two/other"})}))
    def server_that_asks(*lines):
        """What `w4_answers` keeps of a server that asks `gh` `lines`, the last of them as it ends, in a project whose log
        already held one call; and what the two targets judged on those answers are handed. No page is asked for."""
        with tempfile.TemporaryDirectory(prefix="w4-asks-") as td, socket.socket() as closed_port:
            closed_port.bind(("127.0.0.1", 0))      # held and not listening: each request is refused at once
            log = Path(td) / "gh.log"
            log.write_text("api earlier\n")

            def write(line):
                with log.open("a") as f:
                    f.write(line + "\n")

            @contextlib.contextmanager
            def serve(_world, _tree):
                for line in lines[:-1]:
                    write(line)
                yield types.SimpleNamespace(rc=0, out="", port=closed_port.getsockname()[1])
                write(lines[-1])
            pages = {"project": Project(None, Path(td), log), "again": {}, "again_html": ""}
            ctx = types.SimpleNamespace(cache={"w4-pages": pages})
            fetch = {t.id: t.fetch for t in WAVE4_TARGETS}
            return [w4_answers(ctx, serve=serve).get("calls"), *(fetch[t](ctx).get("calls") for t in ("w4-served", "w4-page-links"))]
    case("explain wave 4 P5: the calls to `gh` that had no answer while the project's server ran, and no earlier one, are kept "
         "beside its answers, for both targets judged on them",
         lambda: [server_that_asks("api user"), server_that_asks("pr merge 7", "api repos/x")],
         [[["api user"]] * 3, [["pr merge 7", "api repos/x"]] * 3])
    def not_started(rc, out):
        """What is raised when the project's server ends with `rc`, saying `out`, before it answers."""
        with tempfile.TemporaryDirectory(prefix="w4-down-") as td:
            down = types.SimpleNamespace(cache={"w4-pages": {"project": Project(None, Path(td), Path(td) / "gh.log")}})
            return _raised_by(lambda: w4_answers(down, serve=lambda _world, _tree: contextlib.nullcontext(
                types.SimpleNamespace(rc=rc, out=out, port=None))))
    case("explain wave 4 P5: a server that did not start is NOT RUN with what it said, never an answer",
         lambda: [(type(e).__name__, said in str(e)) for said in ("port 7391 is taken", "no such folder")
                  for e in [not_started(3, said)]], [("NotRun", True)] * 2)
    case("explain wave 4: the acceptance of wave 4 is CANNOT RUN, exit 2, and names the record",
         lambda: said_by("--wave", "4", "--acceptance", "--world", "/nowhere/w4"),
         (2, "CANNOT RUN: NotRun: wave 4 has no acceptance run: every target runs in CI under pin W4-2, and the record is "
             "docs/marketplace/wave-4-acceptance.md"))


def _told_why(rule, good, broken: list):
    """(the verdict on `good`, the reasons in `broken` that `rule` does not give): `broken` holds `(reason, observation)`
    pairs, and a rule gives a reason when it says NOT MET and its text holds the reason's words. (True, []) is a rule that
    reads each thing, and names it."""
    missed = []
    for reason, obs in broken:
        ok, text = rule(obs)
        if ok or reason not in text:
            missed.append((reason, ok, text))
    return rule(good)[0], missed


def _w4_ran(out="", rc=0, wrote=(), home=(), calls=()) -> dict:
    """One run of a program as `w4_run` observes it."""
    return {"rc": rc, "out": out, "wrote": list(wrote), "home": list(home), "calls": list(calls)}


def _self_test_w4_page(thread_under="welcome-screen", nodes=("welcome-screen", "reader-site", "setup-notes", "site-pages"), extra="",
             needs=()) -> str:
    """A small goal tree page: the needs section, a goal block for each node, the world's thread under one of them (or
    before them all, when it names none), and the history of the page, whose goal blocks have no id."""
    line = '<a href="/backlog-table#i1">backlog #1</a> · the welcome screen says what the project is for'
    listed = "".join(f"<li>{n}</li>" for n in needs) or '<p title="NEEDS YOU — nothing waits on you">Needs you — nothing</p>'
    return (f'<html><body><section class="needs">{listed}</section>' + ("" if thread_under in nodes else line)
            + "".join(f'<section class="goal" id="goal-{n}"><h2>{n}</h2>{line if n == thread_under else ""}</section>'
                      for n in nodes)
            + f'{extra}<details><section class="goal"><h3>GOAL 1</h3>{line}</section></details></body></html>')


def _w4_row_obs(r):
    """The MET observation of the row `r`, built from its record alone: what each of its runs printed, and the page before
    and after it. A time is a number of nanoseconds, and a later run has a later one."""
    page = lambda *said: "".join(f"<p>{html.escape(s)}</p>" for s in said).encode()  # noqa: E731
    built = (page(W4_THREAD_WORDS), 1500)
    after = {"new": lambda second: (page(W4_THREAD_WORDS, *second), 2500), "none": None,
             "earlier": lambda second: (page(W4_THREAD_WORDS, "the live read could NOT run"), 2500)}

    def run(state, before, second=()):
        return {**_w4_ran("said: " + " / ".join(r.words), rc=r.exit_code), "at": 2000, "before": before,
                "after": before if state == "none" else after[state](second), "input": ("as it was", None)}
    return {"first": {**_w4_ran("goal tree page -> x"), "at": 1000, "before": None, "after": built},
            "files": ["goal-tree.py"], "with no page": run(r.page_with_none, None),
            "after a snapshot": run(r.page_after_snapshot, built, [W4_SECOND_WORDS])}


def _w4_page_broken(name, ran, state, second):
    """`(reason, run)` for each way the page of `ran` can differ from `state`, one at a time."""
    before, after = ran["before"], ran["after"]
    unread = [(f"{name}: the page was not read before and after the run", {k: v for k, v in ran.items() if k != gone})
              for gone in ("before", "after")]
    if state == "none":
        return unread + ([(f"{name}: a page where there was none", {**ran, "after": (b"x", 2500)})] if before is None else [
            (f"{name}: the page built before is not as it was", {**ran, "after": x}) for x in (None, (before[0] + b" ", before[1]))])
    words = lambda old, new="": {**ran, "after": (after[0].replace(old.encode(), new.encode()), after[1])}  # noqa: E731
    out = unread + [
        (f"{name}: no page", {**ran, "after": None}), (f"{name}: no time of the page", {**ran, "after": (after[0], None)}),
        (f"{name}: no start time", {**ran, "at": None}), (f"{name}: no start time", {k: v for k, v in ran.items() if k != "at"}),
        (f"{name}: this run did not write the page", {**ran, "after": (after[0], ran["at"] - 1)}),
        (f"{name}: this run did not write the page", {**ran, "after": (after[0], ran["at"])}),
        (f"{name}: this run did not write the page", {**ran, "before": (b"old", 9000), "after": (after[0], 9000)}),
        (f"{name}: the page lacks the first thread", words(W4_THREAD_WORDS))]
    if state == "earlier":
        return out + [(f"{name}: the page does not say `could NOT run`", words("could NOT run")),
                      (f"{name}: the page holds the second thread", words("the live read", W4_SECOND_WORDS))]
    return out + [(f"{name}: the page says `could NOT run`", words("<p>", "<p>could NOT run "))] + (
        [(f"{name}: the page lacks the second thread", words(W4_SECOND_WORDS))] if second else [])


def _w4_row_broken(r):
    """`(reason, observation)` for each field of the row `r` changed alone in its MET observation."""
    good = _w4_row_obs(r)
    out = [("the first build: rc 7", {**good, "first": {**good["first"], "rc": 7}}),
           ("the first build: no exit code", {**good, "first": {**good["first"], "rc": None}}),
           ("the first build: the page holds the second thread",
            {**good, "first": {**good["first"], "after": (good["first"]["after"][0] + W4_SECOND_WORDS.encode(), 1500)}}),
           *((f"an undamaged project says `{w}` too", {**good, "first": {**good["first"], "out": f"x {w} y"}}) for w in r.words)]
    for name, state in (("with no page", r.page_with_none), ("after a snapshot", r.page_after_snapshot)):
        ran = good[name]
        put = lambda name=name, ran=ran, **new: {**good, name: {**ran, **new}}  # noqa: E731
        out += [(f"{name}: rc 7", put(rc=7)), (f"{name}: no exit code", put(rc=None)),
                *((f"{name}: does not say `{w}`", put(out=ran["out"].replace(w, "-"))) for w in r.words),
                (f"{name}: a traceback", put(out=ran["out"] + "\nTraceback (most recent call last):")),
                (f"{name}: names an absent script: gone.py", put(out=ran["out"] + " run scripts/gone.py")),
                (f"{name}: the input was not changed", put(input=("as it was", "as it was"))),
                (f"{name}: the input was not changed", put(input=None)),
                *((why, {**good, name: bad}) for why, bad in _w4_page_broken(name, ran, state, name == "after a snapshot"))]
    return out + [("with no page: a page was there before the run", {**good, "with no page": {
                      **good["with no page"], "before": good["first"]["after"]}}),
                  ("after a snapshot: the page before the run is not the first build's", {**good, "after a snapshot": {
                      **good["after a snapshot"], "before": (b"another", 1500)}})]


def _w4_spec_rows(text) -> list:
    """The cells of the spec's table of missing inputs, whole: its heading line, and each row under it."""
    lines = text.splitlines()
    top = next((n for n, ln in enumerate(lines) if ln.startswith("| Row |")), len(lines))
    table = itertools.takewhile(lambda ln: ln.startswith("|"), lines[top:])
    return [tuple(c.strip() for c in ln.strip().strip("|").split("|")) for ln in table if not re.fullmatch(r"[|\s-]+", ln)]


def _w4_row_cases(case):
    """Explain wave 4, plan Task 4: the table of missing inputs, its worlds, and the rule of its thirteen targets."""
    rules = {t.id: t.rule for t in WAVE4_TARGETS}
    thirteen = [f"R{n}" for n in range(1, 14)]
    case("explain wave 4 P4: the table has the thirteen rows R1 to R13, each a target of its own", lambda: (
        [r.row for r in W4_ROWS], [t.id for t in WAVE4_TARGETS if t.id.startswith("w4-missing-input-")]),
         (thirteen, [f"w4-missing-input-{r}" for r in thirteen]))
    # The spec's table, copied here by hand: the spec and the records are each compared with it.
    heading = ("Row", "The project lacks (R10, R11: has)", "Exit", "Words the message holds",
               "Page, after an earlier complete snapshot", "Page, with none")
    table = [
        ("R1", "`docs/goal-threads.md`", "2 [F6]", "`docs/goal-threads.md does not exist` [F6], and the path of the shipped "
         "template (cut 6)", "none [F30]", "none [F30]"),
        ("R2", "`docs/features.md`", "2 [F12]", "`docs/features.md cannot be read` [F12]", "none [F30]", "none [F30]"),
        ("R3", "`docs/backlog.md`", "2 [F12]", "`docs/backlog.md NOT READ` [F12]", "earlier [F30]", "none [F30]"),
        ("R4", "`docs/asks/`", "2 [F7]", "`docs/asks/ is missing` [F7]", "earlier [F30]", "none [F7]"),
        ("R5", "a remote `origin`", "2 [F7]", "`git fetch origin exited 128` [F7]", "earlier [F30]", "none [F7]"),
        ("R6", "a logged-in `gh` (owner decision)", "2 [F8]", "`gh pr list: exited` [F8]", "earlier [F8][F29]", "none [F7]"),
        ("R7", "a branch named `master`", "0 (cut 5)", "none", "new (cut 5)", "new (cut 5)"),
        ("R8", "the ledger `.claude/inflight.jsonl`", "0 [F22]", "none", "new [F30]", "new [F22]"),
        ("R9", "`docs/goal-tree-answers.json`", "0 [F22]", "none", "new [F30]", "new [F22]"),
        ("R10", "a goal heading that is no node of the features file", "1 [F12]", "`names no node of docs/features.md` [F12]",
         "none [F30]", "none [F30]"),
        ("R11", "a line in the threads file that is not a thread", "1 [F12]", "`MALFORMED — line` [F12]", "none [F30]", "none [F30]"),
        ("R12", "a readable ledger line", "2 [F23]", "`unreadable` and `NOT READ` [F23]", "earlier [F23]", "none [F23]"),
        ("R13", "a readable `docs/goal-tree-answers.json` (it is not JSON, or JSON of another shape)", "0 [F32]",
         "`answers NOT shown` [F32]", "new [F32]", "new [F32]")]
    # The input as the record of each row names it: words of the row's own cell.
    lacks = ["docs/goal-threads.md", "docs/features.md", "docs/backlog.md", "docs/asks/", "origin", "gh", "master",
             ".claude/inflight.jsonl", "docs/goal-tree-answers.json", "goal heading", "not a thread", "ledger line",
             "docs/goal-tree-answers.json"]
    name = "explain wave 4 P4: the spec's table is the one the rows were written from, its heading and every cell whole"
    spec = REPO / "docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md"
    if spec.is_file():
        case(name, lambda: _w4_spec_rows(_read(spec)), [heading, *table])
    else:
        _fixture_git().not_run(name, "the spec of wave 4 is not in this tree")

    def recorded():
        """Each row of the table as a record would hold it, the notes in brackets left out."""
        less = lambda c: re.sub(r" ?(\[F\d+\]|\(cut \d+\))", "", c)  # noqa: E731
        template = {"R1": ("scripts/goal-threads-template.md",)}
        return [(r, lack, int(less(rc)), (*re.findall(r"`([^`]+)`", said), *template.get(r, ())), less(after), less(none))
                for (r, _, rc, said, after, none), lack in zip(table, lacks)]
    case("explain wave 4 P4: each row says what the spec's table says, cell by cell", lambda: (
        [(r.row, r.lacks, r.exit_code, r.words, r.page_after_snapshot, r.page_with_none) for r in W4_ROWS],
        [lack in t[1] for t, lack in zip(table, lacks)]), (recorded(), [True] * 13))

    def respelled(old, new):
        """What the reader gives for the table with `old` in it changed to `new`: is it still the table?"""
        text = "\n".join("| " + " | ".join(t) + " |" for t in (heading, ("---",) * 6, *table))
        return text.count(old), _w4_spec_rows("before\n\n" + text.replace(old, new) + "\n\nafter") == [heading, *table]
    case("explain wave 4 P4: a change in the spec's table is seen in an input that still holds its name, in the page headings, in "
         "R7's words, in R1's prose and in a row more",
         lambda: [respelled("a remote `origin`", new) for new in ("a remote `origin`", "a remote `origin` that is broken")]
         + [respelled(" | ".join(heading[4:]), " | ".join(heading[:3:-1])),
            respelled("| none | new (cut 5) |", "| none, but a warning | new (cut 5) |"),
            respelled(", and the path of the shipped", ", and never the path of the shipped"),
            respelled("| R2 |", "| R14 | x | 0 | none | new | new |\n| R2 |")], [(1, True), *[(1, False)] * 5])

    def row(n):
        return W4_ROWS[n - 1]

    def one(n, run, **new):
        """The verdict on row `n` when its `run` has `new`, and its text."""
        good = _w4_row_obs(row(n))
        return rules[f"w4-missing-input-R{n}"]({**good, run: {**good[run], **new}})
    # One MET and one NOT MET for each letter of P4, on observations written out here.
    page = lambda *said: " / ".join(said).encode()  # noqa: E731
    first = {**_w4_ran("built"), "at": 10, "before": None, "after": (page(W4_THREAD_WORDS), 15)}
    lost = {**_w4_ran("CANNOT RUN — docs/backlog.md NOT READ", rc=2), "input": ("a table", None), "at": 20}
    r3 = {"first": first, "files": [], "with no page": {**lost, "before": None, "after": None},
          "after a snapshot": {**lost, "before": first["after"], "after": (page(W4_THREAD_WORDS, "could NOT run"), 25)}}
    fine = {**_w4_ran("built"), "input": ("a line", None), "at": 20}
    r8 = {"first": first, "files": [], "with no page": {**fine, "before": None, "after": (page(W4_THREAD_WORDS), 25)},
          "after a snapshot": {**fine, "before": first["after"], "after": (page(W4_THREAD_WORDS, W4_SECOND_WORDS), 25)}}

    def with_(obs, run, **new):
        return {**obs, run: {**obs[run], **new}}
    case("explain wave 4 P4: a missing input is MET on the exit code, the words and the page its row gives, and NOT MET when "
         "the message lacks a word, it exits otherwise, the page is not the run's own, or the page is not the earlier one",
         lambda: [_told_why(rules["w4-missing-input-R3"], r3, [
             ("with no page: does not say `docs/backlog.md NOT READ`", with_(r3, "with no page", out="CANNOT RUN")),
             ("with no page: rc 0", with_(r3, "with no page", rc=0)),
             ("after a snapshot: the page does not say `could NOT run`",
              with_(r3, "after a snapshot", after=(page(W4_THREAD_WORDS), 25)))]),
             _told_why(rules["w4-missing-input-R8"], r8, [
                 ("with no page: no page", with_(r8, "with no page", after=None)),
                 ("after a snapshot: the page lacks the second thread",
                  with_(r8, "after a snapshot", after=(page(W4_THREAD_WORDS), 25)))])], [(True, [])] * 2)
    # The old page with the right words: its time is the one it had before the run, and lies after the run's start.
    held = {"new": page(W4_THREAD_WORDS, W4_SECOND_WORDS), "earlier": page(W4_THREAD_WORDS, "could NOT run")}
    old = "after a snapshot: this run did not write the page"
    case("explain wave 4 P4: a page dated in the future that the run left as it was is not a page the run wrote, whatever "
         "words it holds, and one whose time or start is unknown is not either",
         lambda: [(ok, why in text) for why, (ok, text) in (
             (old, rules["w4-missing-input-R8"](with_(r8, "after a snapshot", before=(held["new"], 99), after=(held["new"], 99)))),
             (old, rules["w4-missing-input-R3"](with_(r3, "after a snapshot", before=(held["earlier"], 99),
                                                      after=(held["earlier"], 99)))),
             ("no time of the page", rules["w4-missing-input-R8"](with_(r8, "after a snapshot", after=(held["new"], None)))),
             ("no start time", rules["w4-missing-input-R3"](with_(r3, "after a snapshot", at=None))))], [(False, True)] * 4)
    case("explain wave 4 P4: where the row leaves the page alone, a page changed under the run, gone, or there where none was "
         "is NOT MET", lambda: [(ok, why in text) for why, (ok, text) in (
             ("after a snapshot: the page built before is not as it was",
              one(1, "after a snapshot", after=(page(W4_THREAD_WORDS, "x"), 1500))),
             ("after a snapshot: the page built before is not as it was", one(2, "after a snapshot", after=None)),
             ("with no page: a page where there was none", one(3, "with no page", after=(page("x"), 2500))))],
         [(False, True)] * 3)
    case("explain wave 4 P4: each row's own MET observation is MET, and NOT MET, naming it, with any one field changed: the exit "
         "code, each word, a traceback, an absent script, the page of either run, the damage, or the first build",
         lambda: {r.row: _told_why(rules[f"w4-missing-input-{r.row}"], _w4_row_obs(r), _w4_row_broken(r)) for r in W4_ROWS},
         {r: (True, []) for r in thirteen})

    def damaged():
        """Each row's `make` in a copy of one project: whether the input it read back changed, and whether the project
        copied, its origin and its programs are as they were; and the branches R7 leaves."""
        with tempfile.TemporaryDirectory(prefix="w4-rows-") as td:
            d = Path(td).resolve()
            p = wave4_world(Ctx(_commit(_map_files(d / "src")), d), "p", files={LEDGER: '{"id": "a"}\n', ANSWERS: W4_ANSWERS})
            state = lambda q: (_files_now(q.tree), _w4_git(q.tree, "remote", "-v"), _w4_git(q.tree, "for-each-ref"),  # noqa: E731
                               _w4_git(q.tree.parent / "origin.git", "for-each-ref"), _read(q.world.bindir / "gh"))
            was, changed, refs = state(p), {}, None
            again = w4_copy(w4_copy(p, "one"), "two")     # a copy is copied again, as the project with a page is
            for r in W4_ROWS:
                q = w4_copy(p, r.row)
                before, after = r.make(q)
                changed[r.row] = before != after and bool(before)
                refs = _w4_git(q.tree, "for-each-ref", "--format=%(refname)").split() if r.row == "R7" else refs
            return changed, state(p) == was, state(again)[::2] == was[::2], [r for r in refs if not r.endswith("/HEAD")]     # which newer gits fetch
    case("explain wave 4 P4: each row changes its own input, read back from the disk, in a copy that leaves the project, its "
         "origin and its programs alone", damaged,
         ({r: True for r in thirteen}, True, True, ["refs/heads/main", "refs/remotes/origin/main"]))

    def rows_run():
        """Two rows run whole over a stand-in generator whose page is its threads file, and which exits 2 with no asks."""
        gen = ("import pathlib as P, sys\nif not P.Path('docs/asks').is_dir(): sys.exit('no asks')\n"
               "f = P.Path('docs/explainers/goal-tree.html'); f.parent.mkdir(parents=True, exist_ok=True)\n"
               "f.write_text(P.Path('docs/goal-threads.md').read_text()); print('built')\n")
        with tempfile.TemporaryDirectory(prefix="w4-whole-") as td:
            d = Path(td).resolve()
            src = _map_files(d / "src")
            (src / GOAL_TREE).write_text(gen)
            (src / SESSION_STATE).write_text("import pathlib as P\nP.Path('.claude').mkdir(exist_ok=True)\n"
                                             "P.Path('.claude/inflight.jsonl').write_text('{}\\n'); print('added')\n")
            ctx, template = Ctx(_commit(src), d), _read(REPO / "scripts/goal-threads-template.md")
            out = []
            for n, obs in ((8, fetch_w4_row(row(8), ctx)), (4, fetch_w4_row(row(4), Ctx(ctx.src, Path(tempfile.mkdtemp(dir=d)))))):
                a, b = obs["with no page"], obs["after a snapshot"]
                out.append([(a["rc"], b["rc"]), a["before"] is None, a["after"] and a["after"][0].decode() == template,
                            b["before"] == obs["first"]["after"], b["after"][0].decode() == template + (W4_SECOND if n == 8 else ""),
                            (b["after"][1] >= b["at"], b["after"] == b["before"]), a["input"][0] != a["input"][1]])
            return out
    case("explain wave 4 P4: a row runs the plain command twice, in a project with no page and in one whose page was built "
         "before the second thread was added, and keeps the page's bytes and time before and after each run", rows_run,
         [[(0, 0), True, True, True, True, (True, False), True], [(1, 1), True, None, True, True, (False, True), True]])

    def in_folder(word, says):
        """The faults R12's rule gives that name its word `unreadable`, for a stand-in generator run in a scratch folder named
        `word`. It prints the project's folder at each run, exits 2 where the ledger is damaged, and says `says` there."""
        gen = ("import os, pathlib as P, sys\nbad = 'not json' in P.Path('.claude/inflight.jsonl').read_text()\n"
               f"print(os.getcwd(), {says!r} if bad else 'built')\nsys.exit(2 if bad else 0)\n")
        with tempfile.TemporaryDirectory(prefix="w4-named-") as td:
            d = Path(td).resolve() / word
            d.mkdir()
            src = _map_files(d / "src")
            (src / GOAL_TREE).write_text(gen)
            (src / SESSION_STATE).write_text("import pathlib as P\nP.Path('.claude').mkdir(exist_ok=True)\n"
                                             "P.Path('.claude/inflight.jsonl').write_text('{}\\n'); print('added')\n")
            obs = fetch_w4_row(row(12), Ctx(_commit(src), d))
            told = rules["w4-missing-input-R12"](obs)[1]
            return word in obs["first"]["out"], [x for x in told.split("; ") if "`unreadable`" in x]
    lost_word = [f"{n}: does not say `unreadable`" for n in ("with no page", "after a snapshot")]
    case("explain wave 4 P4: a scratch folder named as a row's word fails no product that says the word where it should, and passes "
         "none that does not say it",
         lambda: [in_folder("unreadable", "NOT READ, unreadable"), in_folder("unreadable", "NOT READ"), in_folder("plain", "NOT READ")],
         [(True, []), (True, lost_word), (True, lost_word)])
    case("explain wave 4 P4: a run's paths are left out of what it says in each form, the longest first, and nothing else is",
         lambda: [w4_less_paths("at /a/x/tree, /private/a/x/tree and /a/y", ["/a/x", "/private/a/x"]), w4_less_paths("/a/x", [])],
         ["at <path>/tree, <path>/tree and /a/y", "/a/x"])


def _w4_words_cases(case):
    """Explain wave 4, plan Task 4: the project with no `master`, the command file and the conventions page."""
    READS = (True, [])
    rules = {t.id: t.rule for t in WAVE4_TARGETS}
    page = lambda *said: " / ".join(said).encode()  # noqa: E731

    # ---- P4 (e)
    built = {**_w4_ran("goal tree page -> x"), "at": 10, "before": None, "after": (page(W4_THREAD_WORDS), 15)}
    main_page = {"run": built}
    case("explain wave 4 P4: w4-main-page is MET when the plain command builds the page where the only branch is `main`, and "
         "NOT MET when it fails though a page is there, gives no exit code, leaves no page of its own, or the page lacks the "
         "thread or says `master`",
         lambda: _told_why(rules["w4-main-page"], main_page, [
             ("the build on main: rc 2", {"run": {**built, "rc": 2}}), ("the build on main: rc 1", {"run": {**built, "rc": 1}}),
             ("the build on main: no exit code", {"run": {**built, "rc": None}}),
             ("the build on main: no page", {"run": {**built, "after": None}}),
             ("the build on main: this run did not write the page", {"run": {**built, "after": (page(W4_THREAD_WORDS), 9)}}),
             ("the build on main: the page lacks the first thread", {"run": {**built, "after": (page("empty"), 15)}}),
             ("the page says `master`", {"run": {**built, "after": (page(W4_THREAD_WORDS, "on origin/master"), 15)}})]), READS)
    off = "⚠ this entry's thread is on NO tracked goal on origin/main"
    told = {"--add listed": _w4_ran("ledger: added listed"), "--add unlisted": _w4_ran("ledger: added unlisted"),
            "--done listed": _w4_ran("ledger: removed listed"), "--done unlisted": _w4_ran(f"ledger: removed unlisted\n{off}")}
    case("explain wave 4 P4: w4-main-state-report is MET when the thread that is not in the file is warned of, naming `main`, and "
         "the one that is there is not, and NOT MET when a call fails, says NOT CHECKED or `master`, or either is told "
         "otherwise",
         lambda: _told_why(rules["w4-main-state-report"], told, [
             *((f"{k}: rc 7", {**told, k: {**told[k], "rc": 7}}) for k in told),
             *((f"{k}: no exit code", {x: v for x, v in told.items() if x != k}) for k in told),
             *((f"{k}: says `{w}`", {**told, k: {**told[k], "out": told[k]["out"] + f"\n{w}"}}) for k in told
               for w in ("NOT CHECKED", "master")),
             ("--done unlisted: does not say `on NO tracked goal`", {**told, "--done unlisted": _w4_ran("removed on main")}),
             ("--done unlisted: does not name the branch `main`",
              {**told, "--done unlisted": _w4_ran(off.replace("/main", "/remains"))}),
             ("--done listed: warns", {**told, "--done listed": _w4_ran(f"ledger: removed listed\n{off}")})]), READS)

    def texts():
        """The texts the world builder writes for a project on `main` that hold the word `master`, and how many it wrote: each
        committed file that is no file of the subset, the `gh`, and what git says of its branches; then the same on `trunk`
        with one document that holds the word."""
        with tempfile.TemporaryDirectory(prefix="w4-main-") as td:
            d = Path(td).resolve()
            ctx, out = Ctx(_commit(_map_files(d / "src")), d), []
            for branch, files in (("main", None), ("trunk", {"notes.md": "the master copy\n"})):
                p = wave4_world(ctx, "p", branch=branch, files=files)
                own = [f for f in _w4_git(p.tree, "ls-files").split() if not (ctx.src / f).is_file() or f in (
                    THREADS, FEATURES, BACKLOG, f"{ASKS}/.gitkeep")]
                all_ = {**{f: _read(p.tree / f) for f in own}, "gh": _read(p.world.bindir / "gh"),
                        "refs": _w4_git(p.tree, "for-each-ref") + _read(p.tree / ".git/HEAD") + _read(p.tree / ".git/config"),
                        "origin": _w4_git(p.tree.parent / "origin.git", "for-each-ref"),
                        "origin's HEAD": _read(p.tree.parent / "origin.git/HEAD"), "threads": W4_THREAD_WORDS + W4_SECOND}
                out.append(([k for k, v in all_.items() if "master" in v],
                            [f for f in (THREADS, FEATURES, BACKLOG) if not all_.get(f)], branch in all_["refs"]))
            return out
    case("explain wave 4 P4: a project built on `main` holds the word `master` in no text its builder writes", texts,
         [([], [], True), (["notes.md"], [], True)])

    # ---- P7
    kept = ("Run it:\n\n```bash\npython3 scripts/goal-tree.py\npython3 scripts/goal-tree.py --print\n```\n\nCANNOT RUN means so. "
            "Use `scripts/session-state.py --add x` and session-state.py, [mm-dd hh:mm], PR #N, backlog #N.\n"
            "1. one\n2. two\n3. three\n4. four\n")
    text = {"text": kept, "files": ["scripts/goal-tree.py", "scripts/session-state.py", ".claude/hooks/a.sh"]}
    add = lambda s: {**text, "text": kept + s + "\n"}  # noqa: E731
    case("explain wave 4 P7: w4-command-text is MET on a text that names only the subset's scripts and keeps its four things, "
         "`PR #N`, `backlog #N` and a banner's time among them, and NOT MET, naming it, with another script, a port or a row "
         "number written in any of their forms, or one of the four things gone",
         lambda: _told_why(rules["w4-command-text"], text, [
             ("no script of the subset: scripts/regen-pages.py", add("scripts/regen-pages.py")),
             ("no script of the subset: regen-pages.py", add("see regen-pages.py")),
             ("no script of the subset: other/goal-tree.py", add("other/goal-tree.py")),
             ("no script of the subset: b.sh", add("b.sh")),
             ("a port: 127.0.0.1", add("http://127.0.0.1/x")), ("a port: localhost", add("on localhost")),
             ("a port: :8080", add("at host:8080/x")), ("a port: port 9", add("on port 9000")),
             ("a port: Port 8123", add("on Port 8123")), ("a port: port `8124", add("on port `8124`")),
             ("a port: port** 8125", add("the **port** 8125")), ("a port: port number 8126", add("port number 8126")),
             ("a port: ports 8127", add("the ports 8127 and 8128")), ("a port: LOCALHOST", add("on LOCALHOST")),
             ("a row: #41", add("backlog #41")), ("a row: #5", add("PR #5")),
             ("lacks `goal-tree.py --print`", {**text, "text": kept.replace(" --print", "")}),
             ("lacks `CANNOT RUN`", {**text, "text": kept.replace("CANNOT RUN", "")}),
             ("lacks `session-state.py --add`", {**text, "text": kept.replace("--add", "")}),
             ("numbered rules 1, 2, 4, not 1 to 4", {**text, "text": kept.replace("3. three\n", "")})]), READS)
    case("explain wave 4 P7: w4-command-text is MET with words that only look like a port, and with rules numbered `1)`, and says "
         "that it does not read what the rules say",
         lambda: [(ok, "whose content is not read here" in said) for ok, said in map(rules["w4-command-text"], (
             add("report 3, supports 2, a port of 4 files, the export 5"), {**text, "text": re.sub(r"(?m)^(\d)\.", r"\1)", kept)}))],
         [(True, True)] * 2)
    ships = {"subset": ["goal-tree"], "packages": {"goal-tree": {"comprehensibility": True}}}
    case("explain wave 4 P7: w4-command-shipped is MET when a component of the subset ships the file and its package lists it, "
         "and NOT MET without either",
         lambda: _told_why(rules["w4-command-shipped"], ships, [
             ("in no component of the subset", {"subset": [], "packages": {}}),
             ("goal-tree: in no package of docs/marketplace/shipping-sets.json", {**ships, "packages": {}}),
             ("goal-tree: not among the files of comprehensibility", {**ships, "packages": {"goal-tree": {"comprehensibility": False}}})]),
         READS)
    sets = {"packages": {"one": {"installed_files": ["a", "b"], "components": {"x": {"files": ["a"]}, "y": {"files": ["d/"]}}},
                         "two": {"components": {"z": {"files": ["a"]}}}}}
    case("explain wave 4 P7: a package lists a component's file when the component's own files hold it, or a folder it is in, and "
         "so does the package's list of installed files where it has one",
         lambda: [w4_packaged(sets, "x", "a"), w4_packaged(sets, "x", "b"), w4_packaged(sets, "y", "d/e"), w4_packaged(sets, "z", "a"),
                  w4_packaged(sets, "z", "b"), w4_packaged(sets, "w", "a"), w4_packaged({"packages": {}}, "x", "a")],
         [{"one": True}, {"one": False}, {"one": False}, {"two": True}, {"two": False}, {}, {}])

    def followed(*blocks):
        """What the follower gives for a file with `blocks`, over stand-in scripts of one project: `ok.py` says its words;
        `needs.py` exits 2 naming `make.py` until that one ran; `stuck.py` exits 2 naming it always; `one.py` exits 1;
        `two.py` exits 2 naming two commands; `none.py` names none; `bad.py` names `one.py`; `noted.py` names itself, with a
        comment."""
        f = d / "command.md"
        f.write_text("Text.\n\n" + "\n".join(f"```{lang}\n{body}\n```\n" for lang, body in blocks))
        (p.tree / "made").unlink(missing_ok=True)
        t0 = time.time_ns()
        got = follow_command_file(p, f)
        return got["at"] >= t0 and [(c.replace("scripts/", ""), rc, out.strip()) for c, rc, out in got["commands"]]

    def elsewhere():
        """A second file, followed in a copy of the project: the exit code, and where its command wrote."""
        other, q = d / "other.md", w4_copy(p, "else")
        other.write_text("```bash\npython3 scripts/make.py\n```\n")
        (p.tree / "made").unlink(missing_ok=True)
        rcs = [rc for _, rc, _ in follow_command_file(q, other)["commands"]]
        return rcs, (q.tree / "made").exists(), (p.tree / "made").exists()

    def standins():
        make = "`python3 scripts/make.py`"
        for name, body in (("ok", "import sys; print('ok', *sys.argv[1:])"), ("make", "open('made', 'w').close(); print('made')"),
                           ("needs", f"import os, sys; made = os.path.exists('made'); print('ready' if made else 'run {make} or `x`');"
                                     " sys.exit(0 if made else 2)"),
                           ("stuck", f"import sys; print('run {make}'); sys.exit(2)"), ("one", "import sys; print('no'); sys.exit(1)"),
                           ("bad", "import sys; print('run `python3 scripts/one.py`'); sys.exit(2)"),
                           ("noted", "import sys; print('run `python3 scripts/noted.py  # again`'); sys.exit(2)"),
                           ("two", f"import sys; print('{make} or `python3 scripts/ok.py`'); sys.exit(2)"),
                           ("none", "import sys; print('run `make`'); sys.exit(2)"),
                           ("shell", "import sys; print('run `python3 scripts/ok.py; x`'); sys.exit(2)")):
            (p.tree / f"scripts/{name}.py").write_text(body + "\n")
    def pasted(*blocks):
        need(p), standins()
        return [(ran["rc"], ran["out"].strip().splitlines()[:1]) for ran in (w4_paste(p, b) for b in blocks)]

    def pasted_elsewhere():
        """A block pasted in a copy of the project: its exit code, and where it wrote."""
        need(p), standins()
        q = w4_copy(p, "paste")
        (p.tree / "made").unlink(missing_ok=True)
        return w4_paste(q, "python3 scripts/make.py")["rc"], (q.tree / "made").exists(), (p.tree / "made").exists()

    py = "python3 scripts/"
    with tempfile.TemporaryDirectory(prefix="w4-follow-") as td:
        d = Path(td).resolve()
        p = attempt(lambda: wave4_world(Ctx(_commit(_map_files(d / "src")), d), "p"))
        case("explain wave 4 P9: a block is pasted whole into a shell: a comment and a line continuation are read, a `*` is expanded, and "
             "a command that fails, before the last or as the last, ends it with its exit code",
             lambda: (pasted("# say it\npython3 scripts/ok.py 'a # b' \\\n  c", "python3 scripts/ok.py scripts/o*.py", "python3 scripts/ok.py a\nfalse",
                             "python3 scripts/one.py\npython3 scripts/ok.py a"), pasted("python3 scripts/ok.py 'a")[0][0] != 0),
             ([(0, ["ok a # b c"]), (0, ["ok scripts/ok.py scripts/one.py"]), (1, ["ok a"]), (1, ["no"])], True))
        case("explain wave 4 P9: a pasted block runs in the project it is given", pasted_elsewhere, (0, True, False))
        case("explain wave 4 P7: the follower runs a block's commands in order; one that exits 2 with a command between backticks "
             "is followed by that command, and then by the next of the block; blank lines, comments and other blocks are not run, "
             "and it runs in the project it is given",
             lambda: (need(p), standins()) and [
                 followed(("text", "x; y"), ("bash", f"# first\n{py}needs.py\n\n{py}ok.py --print 'a b'"), ("", "no")),
                 followed(("bash", f"{py}ok.py 7")), elsewhere()],
             [[("python3 needs.py", 2, "run `python3 scripts/make.py` or `x`"), ("python3 make.py", 0, "made"),
               ("python3 ok.py --print 'a b'", 0, "ok --print a b")], [("python3 ok.py 7", 0, "ok 7")], ([0], True, False)])
        case("explain wave 4 P7: the follower drops a comment at the end of a line as a shell does, whatever it holds, and keeps a `#` "
             "that is quoted, escaped or inside a word",
             lambda: (need(p), standins()) and [[x[2] for x in followed(("bash", f"{py}ok.py {ln}"))] for ln in (
                 "a  # the tree; it's *", "'#1' b # c", '"# 2" b\t#c', "a#3 # d", "\\# 4 #")],
             [["ok a"], ["ok #1 b"], ["ok # 2 b"], ["ok a#3"], ["ok # 4"]])
        case("explain wave 4 P7: the follower does not run a line with a `*` or a `~` that a shell would expand, and passes a quoted or "
             "an escaped one on",
             lambda: (need(p), standins()) and [followed(("bash", f"{py}ok.py {ln}"))[-1][1:] for ln in (
                 "docs/*.md", "~/x", "'*' \"~\"", "\\* 7")],
             [(None, "it holds `*`, which only a shell can run"), (None, "it holds `~`, which only a shell can run"),
              (0, "ok * ~"), (0, "ok * 7")])
        case("explain wave 4 P7: the follower does not run a line with a `(` or a `)` that is neither quoted nor escaped, which a shell "
             "refuses, and passes a quoted or an escaped one on",
             lambda: (need(p), standins()) and [followed(("bash", f"{py}ok.py {ln}"))[-1][1:] for ln in (
                 "a(b", "a)b", "'(' \")\"", "\\(7\\)")],
             [(None, "it holds `(`, which only a shell can run"), (None, "it holds `)`, which only a shell can run"),
              (0, "ok ( )"), (0, "ok (7)")])
        case("explain wave 4 P7: the follower ends when the command a refusal names fails, and at one it has run already though a comment "
             "is after it",
             lambda: (need(p), standins()) and [[x[:2] for x in followed(("bash", f"{py}{x}.py\n{py}ok.py"))] for x in ("bad", "noted")],
             [[("python3 bad.py", 2), ("python3 one.py", 1)], [("python3 noted.py", 2), ("python3 noted.py  # again", None)]])
        shell = [f"{py}ok.py{x}" for x in ("; ls", " | x", " & x", " $HOME", " < x", " > x", " `x`", " \\")]
        case("explain wave 4 P7: the follower ends at an exit of 1, at an exit 2 that names no command or two, at a named command it "
             "has run already, and before any command at a line only a shell can run, or at no bash block or two",
             lambda: (need(p), standins()) and [
                 followed(("bash", f"{py}one.py\n{py}ok.py")), followed(("bash", f"{py}two.py\n{py}ok.py")),
                 followed(("bash", f"{py}none.py\n{py}ok.py")), followed(("bash", f"{py}stuck.py\n{py}make.py\n{py}stuck.py")),
                 followed(("bash", f"{py}shell.py")),
                 *([x[1] for x in followed(("bash", f"{py}ok.py\n{ln}"))] + [followed(("bash", f"{py}ok.py\n{ln}"))[-1][0]] for ln in shell),
                 followed(("text", "x")), followed(("bash", f"{py}ok.py"), ("bash", f"{py}ok.py"))],
             [[("python3 one.py", 1, "no")], [("python3 two.py", 2, "`python3 scripts/make.py` or `python3 scripts/ok.py`")],
              [("python3 none.py", 2, "run `make`")],
              [("python3 stuck.py", 2, "run `python3 scripts/make.py`"), ("python3 make.py", 0, "made"), ("python3 make.py", 0, "made"),
               ("python3 stuck.py", 2, "run `python3 scripts/make.py`"), ("python3 make.py", None, "this run has run it already")],
              [("python3 shell.py", 2, "run `python3 scripts/ok.py; x`"),
               ("python3 ok.py; x", None, "it holds `;`, which only a shell can run")],
              *([None, ln.replace("scripts/", "")] for ln in shell),
              [("the command file", None, "0 blocks marked bash, not one")], [("the command file", None, "2 blocks marked bash, not one")]])

    plain, runner, show = (f"python3 scripts/{x}" for x in ("goal-tree.py", "regen-pages.py", "goal-tree.py --print"))
    went = {"at": 20, "commands": [(plain, 0, "built"), (show, 0, f"- {W4_THREAD_WORDS}")], "before": None,
            "after": (page(W4_THREAD_WORDS), 25)}
    ours = {**went, "commands": [(plain, 2, f"run `{runner}` in this tree"), (runner, 0, "built"), went["commands"][1]]}
    follow = rules["w4-command-followed"]
    case("explain wave 4 P7: w4-command-followed is MET when every command exits 0, or exits 2 naming the next one run, and NOT MET "
         "when one fails, is not run, names two or none, no command was run, the thread is not printed, or the page is not "
         "newer than the follower's start",
         lambda: (_told_why(follow, went, [
             ("no command was run", {**went, "commands": []}),
             (f"{plain}: rc 1", {**went, "commands": [(plain, 1, "x"), went["commands"][1]]}),
             (f"{show}: rc 3", {**went, "commands": [went["commands"][0], (show, 3, W4_THREAD_WORDS)]}),
             (f"{plain}: not run: it holds `;`", {**went, "commands": [(plain, None, "it holds `;`")]}),
             (f"{plain}: rc 2", {**went, "commands": [(plain, 2, "run `make`"), went["commands"][1]]}),
             (f"{plain}: rc 2", {**went, "commands": [(plain, 2, f"`{runner}` or `{show}`"), went["commands"][1]]}),
             ("no command printed the thread", {**went, "commands": [went["commands"][0], (show, 0, "nothing")]}),
             ("the page: no start time", {**went, "at": None}), ("the page: no page", {**went, "after": None}),
             ("the page: this run did not write the page", {**went, "after": (page(W4_THREAD_WORDS), 19)})]),
             _told_why(follow, ours, [
                 (f"{runner}: rc 1", {**ours, "commands": [ours["commands"][0], (runner, 1, "x"), ours["commands"][2]]})])),
         (READS, READS))
    case("explain wave 4 P7: a refusal whose named command is not the next one run is NOT MET, though an earlier run left a page and "
         "the last command printed the thread",
         lambda: [(ok, f"{plain}: exit 2 names `{runner}`, and the next command run is {then}" in said) for then, (ok, said) in (
             (f"`{show}`", follow({**ours, "at": 30, "commands": [ours["commands"][0], ours["commands"][2]]})),
             (f"`{show}`", follow({**ours, "commands": [ours["commands"][0], ours["commands"][2]]})),
             ("none", follow({**ours, "commands": [ours["commands"][2], ours["commands"][0]]})))], [(False, True)] * 3)
    chain = [(plain, 2, f"run `{runner}`"), (runner, 2, f"run `{show}`"), went["commands"][1]]
    case("explain wave 4 P7: a refusal whose named command does not exit 0 is NOT MET, though that one names the next, which prints "
         "the thread", lambda: follow({**went, "commands": chain}),
         (False, f"{plain}: exit 2 names `{runner}`, which does not exit 0"))

    # ---- P9
    entry = "python3 scripts/session-state.py --add my-work 'x' 'y' --goal welcome-screen \\\n  --thread 'fix · backlog #1 · z'"
    line = "- fix · backlog #2 · the note is short"
    lack = ("docs/goal-threads.md", "docs/features.md", "docs/backlog.md", "docs/asks/", "origin", "gh", "master",
            ".claude/inflight.jsonl", "docs/goal-tree-answers.json", "goal heading", "not a thread", "ledger line",
            "docs/goal-tree-answers.json")
    listed = [f"| {x} | what is seen without it |" for x in lack]
    doc = lambda rows=listed, keep="`docs/asks/` must hold a `.gitkeep`.", ex=(entry, line): "\n".join(  # noqa: E731
        ["# What a project has", "", *rows, "", "Some words. " + keep, "", *(f"```\n{x}\n```\n" for x in ex)])
    leaf = "backlog #2 · the note is short — no PR names it yet"
    shown = _w4_ran("GOAL 1 · welcome-screen (x)\n├─ fix\n│  ├─ ⏳ backlog #1 · z — in flight · declared in the ledger (my-work)\n"
                    f"│  └─ ⬜ queued · {leaf}\n└─ side\n   └─ ⬜ backlog #3 · y — open\n\n"
                    "GOAL 2 · site-pages\n└─ fix\n   └─ ⬜ x — y\n")
    conv = {"owners": ["goal-tree"], "text": doc(), "add": _w4_ran("ledger: added my-work"), "shown": shown}
    case("explain wave 4 P9: w4-conventions is MET when the page is shipped, gives each input a line of its own, says what the empty "
         "folder needs, and both of its examples run and are shown, and NOT MET, naming it, with any one of these gone",
         lambda: _told_why(rules["w4-conventions"], conv, [
             ("in no component of the subset", {**conv, "owners": []}),
             *((f"no line of its own for {W4_ROWS[n].row}", {**conv, "text": doc([x for i, x in enumerate(listed) if i != n])})
               for n in range(12) if n != 8),
             ("no line of its own for", {**conv, "text": doc(listed[:-1])}), ("no line of its own for", {**conv, "text": doc([" ".join(listed)])}),
             ("no line of its own for R2", {**conv, "text": doc([listed[0], "| docs/features.md | |", *listed[2:]])}),
             ("no sentence names both `docs/asks/` and `.gitkeep`", {**conv, "text": doc(keep="`docs/asks/` is a folder. Add a `.gitkeep`.")}),
             ("no example of the command that adds an entry", {**conv, "text": doc(ex=(line,))}),
             ("no example of a thread line", {**conv, "text": doc(ex=(entry,))}),
             ("the first example: rc 2", {**conv, "add": _w4_ran("usage: x", rc=2)}),
             ("the first example: no exit code", {k: v for k, v in conv.items() if k != "add"}),
             ("with the second example: rc 1", {**conv, "shown": {**shown, "rc": 1}}),
             ("the entry my-work is not shown as declared in the ledger", {**conv, "shown": _w4_ran(shown["out"].replace("my-work", "other"))}),
             ("the thread is not under welcome-screen", {**conv, "shown": _w4_ran(shown["out"].replace("the note is short", "-"))}),
             ("the thread is not under welcome-screen",
              {**conv, "shown": _w4_ran(shown["out"].replace("the note is short", "-") + f"   └─ ⬜ {leaf}\n")})]), READS)
    long = "- side · PR #7, backlog #8 · " + "a long account · of it " * 12 + "ends"

    def tree(line, branch="side", goal="welcome-screen"):
        """The rule on the page whose example is `long`, where the tree shows `line` in `branch` of `goal`."""
        out = (f"GOAL 1 · {goal} (x)\n├─ fix\n│  └─ ⏳ backlog #1 · z — declared in the ledger (my-work)\n└─ {branch}\n"
               f"   └─ {line} — open\n\n")
        ok, said = rules["w4-conventions"]({**conv, "text": doc(ex=(entry, long + " · also site-pages · waits on PR #9")),
                                            "shown": _w4_ran(out)})
        return ok, "the thread is not under welcome-screen" in said
    case("explain wave 4 P9: a thread is shown when the tree has its relation, its references and its whole description under the "
         "goal, however long, and is not with any one of these another's",
         lambda: [tree("⚠ " + long[9:]), tree("⬜ parked · " + long[9:]), tree("⚠ " + long[9:].replace("#8", "#6")),
                  tree("⚠ " + long[9:], branch="blocker"), tree("⚠ " + long[9:-5]), tree("⚠ " + long[9:] + " later"),
                  tree("⚠ PR #6 · " + long[9:]), tree("⚠ " + long[9:], goal="reader-site")],
         [(True, False)] * 2 + [(False, True)] * 6)
    case("explain wave 4 P9: a thread the tree folds is NOT MET, and the reason names the fold and the relations that are not folded",
         lambda: [(ok, "fix or blocker" in said) for ok, said in (rules["w4-conventions"](
             {**conv, "text": doc(ex=(entry, f"- {rel} · backlog #8 · the first screen")), "shown": _w4_ran(
                 shown["out"].split("└─ side")[0] + "└─ … 1 later (collapsed on the page)\n\n")}) for rel in ("side", "bookkeeping"))],
         [(False, True)] * 2)
    case("explain wave 4 P9: a table row is a line of the page with or without a space after its first bar, and a list item needs one",
         lambda: [w4_without_line("\n".join(x.replace("| ", mark, 1) for x in listed)) for mark in ("|", "| ", "- ", "-")]
         + [w4_without_line("a page with no table")], [[], [], [], *[[r.row for r in W4_ROWS]] * 2])
    case("explain wave 4 P9: the examples are read from the page's fenced blocks, the first as its whole block, and a page without "
         "them has none",
         lambda: [w4_examples(doc()), w4_examples("```bash\nexport X=1\n```\n" + doc(ex=(
             "# add it\npython3 scripts/session-state.py --add b x y\nfalse", "- side · backlog #9 · q"))),
                  w4_examples("- fix · backlog #1 · in no block")],
         [(entry + "\n", "my-work", line),
          ("# add it\npython3 scripts/session-state.py --add b x y\nfalse\n", "b", "- side · backlog #9 · q"), (None, None, None)])

    return {"w4-main-page": main_page, "w4-main-state-report": told, "w4-command-shipped": ships, "w4-command-text": text,
            "w4-command-followed": went, "w4-conventions": conv}


def _self_test_w4_clone_cases(case) -> dict:
    """Explain wave 4, plan Task 13: the clone over a small repository, and the rules of P8. It returns the MET observation of
    each target it judges."""
    READS = (True, [])
    rules = {t.id: t.rule for t in WAVE4_TARGETS}
    head = "a1b2c3d4"

    # ---- the suites
    least = {"scripts/goal-tree.py": 1138, "scripts/explainer-serve.py": 574, "scripts/regen-pages.py": 172,
             "scripts/backlog_vocab.py": 7, "scripts/backlog_status.py": 106, "scripts/session-state.py": 197,
             "scripts/gen-backlog-page.py": 354, "scripts/brief-compose.py": 353, "scripts/gen-features-page.py": 132}
    count = lambda n: f"python3 x --self-test  # {n} cases"  # noqa: E731
    suite_ran = lambda out, n, rc=0: {"rc": rc, "out": out, "doc": count(n)}  # noqa: E731
    suites = {rel: suite_ran(f"  ok     a case\n{n}/{n} passed\n", n) for rel, n in least.items()}
    case("explain wave 4 P8: w4-suites-here is MET when the suite of each script a cut edited exits 0 with as many cases as at the "
         "base commit, and NOT MET, naming the script, when one has a case fewer, fails, says no count, or was not run",
         lambda: (_told_why(rules["w4-suites-here"], suites, [
             *((f"{Path(rel).name}: {n - 1} cases, {n} at the base commit", {**suites, rel: suite_ran(f"{n - 1}/{n - 1} passed", n - 1)})
               for rel, n in least.items()),
             *((f"{Path(rel).name}: rc {rc}", {**suites, rel: suite_ran(out, n, rc)}) for rel, n in least.items() for rc, out in (
                 (1, f"{n}/{n} passed"), (0, f"{n}/{n + 1} passed"), (0, "done"))),
             *((f"{Path(rel).name}: ", {k: v for k, v in suites.items() if k != rel}) for rel in least)]),
             {rel for scripts in WAVE4_CUTS.values() for rel in scripts} == set(least)), (READS, True))
    tree_script = "scripts/goal-tree.py"
    suite_text = lambda out, n=1138: rules["w4-suites-here"]({**suites, tree_script: suite_ran(out, n)})  # noqa: E731
    other = suite_ran(">> a skipped case\n7 of 7", 7)
    case("explain wave 4 P8: w4-suites-here is NOT MET when a suite with its full tally also prints a case not run, one skipped or "
         "one that failed, when its tally is not the script's own count, or when its last line only ends in a tally; a passing "
         "case's words and a tested refusal's are no such report, and each form of the tally is read",
         lambda: ([(ok, why in text) for why, (ok, text) in (
             ("goal-tree.py: rc 0, output has not run", suite_text("NOT RUN: 3 cases\n1138/1138 passed")),
             ("goal-tree.py: rc 0, output has skip", suite_text("SKIPPED: a case\n1138/1138 passed")),
             ("goal-tree.py: rc 0, output has [fail]", suite_text("  [FAIL] a\n1138/1138 self-test cases passed")),
             ("goal-tree.py: rc 0, no tally saying every case passed", suite_text("unrelated progress: 1138/1138 passed")),
             ("goal-tree.py: rc 0, no tally saying every case passed", suite_text("copied 1138/1138 self-test cases passed")),
             ("goal-tree.py: rc 0, ", suite_text("1138/1138 passed", 1139)))],
             [suite_text(out)[0] for out in (
                 "  ok     a skipped case is not run\n  [ok] no [FAIL] line\n1138/1138 self-test cases passed\n",
                 "CANNOT RUN — --goal only means something with --add\nself-test: 1138/1138 passed", "1138/1138 passed")],
             [ok for ok, _ in (wave1_suite_rule(other, aside=(">> ",), tally=re.compile(r"^(\d+) of (\d+)$")),
                               wave1_suite_rule(other, aside=W4_ASIDE, tally=W4_TALLY))]),
         ([(False, True)] * 6, [True] * 3, [True, False]))
    asked: list = []

    def suite(tree, argv, **how):
        asked.append((tree, argv, how["speaks"]))
        return 0, f"{len(asked)}/{len(asked)} passed"
    fails = lambda tree, argv, **how: (1, f"{tree} {argv[0]}")  # noqa: E731
    with tempfile.TemporaryDirectory(prefix="w4-suites-case-") as td:
        there = Path(td)
        (there / "scripts").mkdir()
        for rel, n in least.items():
            (there / rel).write_text(f'"""{count(n)}"""\n')
        case("explain wave 4 P8: w4-suites-here runs each suite once, in the copy of this tree, and keeps each one's own output, exit "
             "code and docstring",
             lambda: (sorted(r["out"] for r in fetch_w4_suites(types.SimpleNamespace(cache={"here": there}), run=suite).values()),
                      sorted(asked) == sorted((there, [rel, "--self-test"], True) for rel in least),
                      fetch_w4_suites(types.SimpleNamespace(cache={"here": there}), run=fails) == {
                          rel: suite_ran(f"{there} {rel}", n, 1) for rel, n in least.items()},
                      {r["doc"] for r in fetch_w4_suites(types.SimpleNamespace(cache={"here": Path("/w/none")}), run=fails).values()}),
             ([f"{n}/{n} passed" for n in range(1, 10)], True, True, {None}))

    # ---- the clone's rules
    runner = "python3 scripts/regen-pages.py --page goal-tree"
    refusal = f"CANNOT RUN — run `{runner}` in this tree."
    whole = (f'<p>To refresh: <code>{runner}</code>, or the Refresh button.</p>'
             '<p><a href="/work-lines-archive">the work-lines archive</a> (backlog #389).</p>'
             '<section class="needs none"><p>Needs you: nothing</p></section><h3 id="goal-ropes">ropes</h3><h3 id="goal-knots">knots</h3>')
    wrote = {"held": None, "before": None, "at": 20, "after": (whole.encode(), 25)}
    held = {"commit": head, "under test": head, "goals": ["goal-ropes", "goal-knots"], "page": wrote}
    ran = {**held, "plain": _w4_ran(refusal, rc=2), "named": _w4_ran("built")}
    paged = lambda **new: {"page": {**wrote, **new}}  # noqa: E731
    without = lambda *words: paged(after=(functools.reduce(lambda t, w: t.replace(w, ""), words, whole).encode(), 25))  # noqa: E731
    lacks = lambda words: {**ran, **without(words)}  # noqa: E731
    first_page = (whole.encode(), 15)
    page_broken = [
        ("the page: no command that a refusal named was run", {"page": None}), ("the page: no page", paged(after=None)),
        *(("the page: this run did not write the page", new) for new in (
            paged(after=(whole.encode(), 19)), paged(after=(whole.encode(), 20)), paged(held=(b"old", 25), before=(b"old", 25)))),
        ("the page: the command that refused wrote it", paged(before=first_page)),
        ("the page lacks 1 of 2 goals: goal-knots", without(' id="goal-knots"')),
        ("the page lacks 2 of 2 goals: ", without(' id="goal-ropes"', ' id="goal-knots"')),
        ("no goal was read in the clone's features tree", {"goals": []}),
        ("the page lacks the part on what waits on the owner", without('<section class="needs none"><p>Needs you: nothing</p></section>')),
        ("the page lacks the part on what waits on the owner", without("Needs you: nothing"))]
    other = [("no commit in the observation", {"commit": None}), ("no commit in the observation", {"commit": ""}),
             ("the clone's origin holds another commit than the one under test, a1b2c3d4", {"commit": "ffff"})]
    case("explain wave 4 P8: w4-clone-runner is MET when the plain command names one command, which exits 0 and writes the page with "
         "our archive link and the refresh line, and NOT MET when it exits otherwise, names no command or two, the named one "
         "fails or was not run, that one did not write the page or the refusing one did, the page lacks a line, a goal, every goal "
         "or the part on what waits on the owner, or the commit is absent or another",
         lambda: _told_why(rules["w4-clone-runner"], ran, [
             ("the plain command: rc 0", {**ran, "plain": _w4_ran(refusal)}),
             ("the plain command: asked `gh api user`", {**ran, "plain": _w4_ran(refusal, rc=2, calls=["api user"])}),
             ("names 0 commands, not one", {**ran, "plain": _w4_ran("CANNOT RUN — no page", rc=2)}),
             ("names 2 commands, not one", {**ran, "plain": _w4_ran(refusal + " Or `python3 scripts/x.py`.", rc=2)}),
             ("the command it names: rc 1", {**ran, "named": _w4_ran("x", rc=1)}),
             ("the command it names: no exit code", {k: v for k, v in ran.items() if k != "named"}),
             ("the page lacks the archive link", lacks('<a href="/work-lines-archive">the work-lines archive</a>')),
             ("the page lacks the refresh line", lacks("To refresh: ")),
             *((why, {**ran, **new}) for why, new in [*page_broken, *other])]), READS)
    plain, show = "python3 scripts/goal-tree.py", "python3 scripts/goal-tree.py --snapshot --print"
    tree_out = "NEEDS YOU — nothing\n\nGOAL 1 · welcome-screen (x)\n└─ fix\n"
    followed = {**held, "commands": [(plain, 2, refusal), (runner, 0, "built"), (show, 0, tree_out)], "ours": b"do", "the world's": b"do"}
    steps = followed["commands"]
    case("explain wave 4 P8: the line of each clone target names the commit its clone's origin holds and says that the page's own "
         "commit and files not committed were not tested, MET or NOT MET",
         lambda: [(ok, f"the clone's origin holds {c}; the page does not say its commit, so that is not tested, nor is a file not "
                  "committed" in text)
                  for c in (head, "0f0f") for ok, text in (rules["w4-clone-runner"]({**ran, "commit": c}),
                                                           rules["w4-clone-command"]({**followed, "commit": c}))],
         [(True, True)] * 2 + [(False, True)] * 2)
    case("explain wave 4 P8: w4-clone-command is MET when the follower ran the command the refusal named, which wrote the page with "
         "every goal, and printed the tree, and the file is a new project's, and NOT MET when one of these is not so, or the commit "
         "is absent or another",
         lambda: _told_why(rules["w4-clone-command"], followed, [
             ("no command was run", {**followed, "commands": []}),
             (f"{show}: rc 1", {**followed, "commands": [*steps[:2], (show, 1, tree_out)]}),
             (f"names `{runner}`, which does not exit 0", {**followed, "commands": [steps[0], (runner, 2, f"run `{show}`"), steps[2]]}),
             ("no command printed the tree", {**followed, "commands": [*steps[:2], (show, 0, "the GOAL 1 · x")]}),
             ("no command printed the tree", {**followed, "commands": [*steps[:2], (show, 1, tree_out)]}),
             ("is not the same file in the clone and in a new project", {**followed, "ours": b"done"}),
             ("is not the same file in the clone and in a new project", {**followed, "ours": b"", "the world's": b""}),
             *((why, {**followed, **new}) for why, new in [*page_broken, *other])]), READS)
    case("explain wave 4 P8: a follower that printed the tree and did not run the command the refusal named is NOT MET over the page "
         "the runner's target wrote, for the command and for the page both",
         lambda: [(ok, [w in text for w in (f"names `{runner}`, and the next command run is", why)]) for why, page in (
             ("no command that a refusal named was run", None),
             ("this run did not write the page", {**wrote, "held": first_page, "before": first_page, "after": first_page}))
                  for ok, text in (rules["w4-clone-command"]({**followed, "commands": [steps[0], steps[2]], "page": page}),)],
         [(False, [True, True])] * 2)

    # ---- the clone itself, of a small repository
    git = lambda at, *argv: subprocess.run(["git", *argv], cwd=at, env=_fixture_git().env(), check=True,  # noqa: E731
                                           capture_output=True, text=True).stdout.strip()
    stub = ("import json, os, sys\nprint(os.path.join(os.environ['HOME'], 'explainers', 'goal-tree.html')\n"
            "      if '--print-out' in sys.argv else json.dumps(dict(os.environ)))\n")
    with tempfile.TemporaryDirectory(prefix="w4-clone-case-") as td:
        top = Path(td).resolve()
        repo, one = top / "repo", top / "one"
        (repo / "scripts").mkdir(parents=True)
        (repo / PAGE_ROOT).mkdir(parents=True)
        (repo / GOAL_TREE).write_text(stub)
        (repo / PAGE_ROOT / "features.html").write_text("first")
        first = commit_of(_commit(repo))
        (repo / PAGE_ROOT / "features.html").write_text("second")
        second = commit_of(_commit(repo))
        git(repo, "checkout", "-q", "-b", "work")
        (repo / PAGE_ROOT / "features.html").write_text("not committed")
        git(top, "clone", "-q", repo.as_uri(), str(one))
        git(one, "checkout", "-q", "--detach")
        git(top, "clone", "-q", "--depth", "1", repo.as_uri(), str(top / "short"))
        outer = {p: sorted(q.name for q in p.iterdir()) for p in (top, repo, repo / ".git")}

        def cloned(src, name):
            """The clone of `src` made in a scratch folder of its own, and what a child of it has for an environment. The
            caller has a token and a page root of its own while it is made."""
            (top / name).mkdir(exist_ok=True)
            ctx, own = Ctx(src, top / name), {"GH_TOKEN": "a-token", "EXPLAINER_SERVE_ROOT": "/w/callers", "CI": "true"}
            kept = {k: os.environ.get(k) for k in own}
            os.environ.update(own)
            try:
                p = wave4_clone(ctx)
                return ctx, p, json.loads(w4_child(p, [GOAL_TREE])[1])
            finally:
                for k, v in kept.items():
                    os.environ.pop(k, None) if v is None else os.environ.update({k: v})
        made = attempt(lambda: cloned(repo, "s1"), "the small repository's clone: ")
        case("explain wave 4 P8: the clone holds the commit under test as its origin's `master`, on another branch and with none "
             "checked out, and a file that was changed and not committed is in it as it was committed",
             lambda: [(_clone_commits(ctx, p), git(p.tree, "branch", "--show-current"), (p.tree / PAGE_ROOT / "features.html").read_text())
                      for ctx, p, _ in (need(made), cloned(one, "s2"))] + [first != second],
             [({"commit": second, "under test": second}, "master", "second")] * 2 + [True])

        case("explain wave 4 P8: from a shallow clone both clone targets are NOT RUN, saying so",
             lambda: [(type(e).__name__, "in this tree's history (a shallow clone?)" in str(e)) for e in (
                 _raised_by(lambda: fetch_w4_clone_runner(Ctx(top / "short", top / "s2"))),
                 _raised_by(lambda: fetch_w4_clone_command(Ctx(top / "short", top / "s1"))),
                 _raised_by(lambda: fetch_w4_clone_command(Ctx(top / "short", top / "s2"))))],
             [("NotRun", True)] * 3)

        knots = "slug: ropes\n### knots\nstate: x\n"
        deep, bare = (types.SimpleNamespace(tree=top / "s2" / name) for name in ("deep", "bare"))
        for p, text in ((deep, knots + "#### hitches\nstate: y\n##### Notes\nProse.\n"), (bare, "No node.\n")):
            (p.tree / "docs").mkdir(parents=True)
            (p.tree / FEATURES).write_text(text)
        case("explain wave 4 P8: the goals a clone's page must have are its own features tree's nodes, those under a deeper heading too, "
             "and a heading over prose is none",
             lambda: (w4_goal_ids(deep), w4_goal_ids(bare)), (["goal-ropes", "goal-knots", "goal-hitches"], []))

        def places():
            _, p, env = need(made)
            link = p.world.home / "explainers"
            inside = [str(x).startswith(str(top / "s1") + "/") for x in (p.tree, p.world.home, p.page, p.gh_log, env["HOME"], env["TMPDIR"])]
            return (inside, link.is_symlink(), p.page.parent == link, link.resolve() == p.tree / PAGE_ROOT,
                    sorted(k for k in env if not k.startswith("__") and k != "LC_CTYPE"), wave4_clone(need(made)[0]) is p)
        case("explain wave 4 P8: the clone, its home, its temporary folder and its page are in the run's folder, the page root is the "
             "link to the clone's own pages, a child has six variables and none of the caller's, and the clone is made once",
             places, ([True] * 6, True, True, True, ["GIT_CONFIG_NOSYSTEM", "HOME", "LANG", "PATH", "PYTHONPATH", "TMPDIR"], True))
        case("explain wave 4 P8: making the clone adds nothing beside the repository or in it, and shares no object with it",
             lambda: ([p.name for p in outer if sorted(q.name for q in p.iterdir() if q.name not in ("s1", "s2")) != outer[p]],
                      [str(a) for a in need(made)[1].tree.parent.rglob("alternates")]), ([], []))

        def credited(plain_writes, named_writes):
            """What is wrong with the page, as the runner's fetch and the follower each saw it, where the plain command refuses and
            names the runner, and each of the two writes the page or does not."""
            ctx, p, _ = need(made)
            write = f"from pathlib import Path; Path({str(p.page)!r}).write_text(" \
                    "'<h3 id=\"goal-ropes\">ropes</h3><section class=\"needs none\">Needs you: nothing</section>')\n"
            (p.tree / GOAL_TREE).write_text((write if plain_writes else "") + f"import sys; print({refusal!r}); sys.exit(2)\n")
            (p.tree / "scripts/regen-pages.py").write_text((write if named_writes else "") + "print('built')\n")
            (top / "s2/command.md").write_text(f"```bash\npython3 {GOAL_TREE}\n```\n")
            seen = []
            for page in (lambda: fetch_w4_clone_runner(ctx)["page"], lambda: follow_command_file(p, top / "s2/command.md")["page"]):
                p.page.unlink(missing_ok=True)
                seen.append(_w4_clone_page({"page": page(), "goals": ["goal-ropes"]})[0])
            return seen
        stale, refused = "the page: this run did not write the page", "the page: the command that refused wrote it"
        case("explain wave 4 P8: the page is credited to the command the refusal named, and to no other: one that the refusing command "
             "wrote is a fault, whether the named one wrote it again or not, for the runner's target and the follower's",
             lambda: [credited(*who) for who in ((False, True), (True, True), (True, False), (False, False))],
             [[[]] * 2, [[refused]] * 2, [[stale, refused]] * 2,
              [["the page: no page", "the page lacks 1 of 1 goals: goal-ropes", "the page lacks the part on what waits on the owner"]] * 2])

    # ---- the lists of mutations
    a, b = "scripts/a.py", "scripts/b.py"
    cuts = {1: (a, b), 2: (a,)}
    grew_rule = functools.partial(rules["w4-mutations-grew"], cuts=cuts)
    x, y, z = "explain wave 4 cut 1: x", "explain wave 4 cut 2: y", "explain wave 4 cut 1: z"
    m = lambda name, expect: {"name": name, "file": "f", "edits": [["1", "2"]], "expect": expect}  # noqa: E731
    was = {a: [m("old one", "o"), m("old two", "o")], b: [m("old three", "o")]}
    grew = {"lists": {a: [*was[a], m("new one", x), m("new two", y)], b: [*was[b], m("new three", ["an old case", z])]},
            "base lists": was, "texts": {a: f"o {x} {y}", b: f"o an old case {z}"}, "base texts": {a: "o", b: "o an old case"},
            "pins": {"a": 4, "b": 2}, "counts": {"a": 4, "b": 2}}
    put = lambda key, rel, value: {**grew, key: {**grew[key], rel: value}}  # noqa: E731
    more = m("unrelated", "o")
    case("explain wave 4 P8: w4-mutations-grew is MET when each script a cut edits has a new mutation of that cut's own, and NOT MET, "
         "naming the cut and the script, when it has none, one of another wave's or one for two cuts, the case is not in the "
         "script, the base held it, or a pin disagrees",
         lambda: _told_why(grew_rule, grew, [
             ("cut 1, b.py: no new mutation", put("lists", b, was[b])),
             ("cut 1, b.py: no new mutation", put("lists", b, [*was[b], m("new three", "explain wave 3 cut 1: z")])),
             ("cut 2, a.py: no new mutation", put("lists", a, [*was[a], m("new one", x), m("new two", x)])),
             ("cut 2, a.py: each new mutation that names its case counts for another cut",
              put("lists", a, [*was[a], m("new one", [x, y]), more])),
             (f"cut 1, b.py: no text of the script is the name {z}", put("texts", b, "o an old case")),
             ("cut 2, a.py: the base commit already holds `explain wave 4 cut 2:`", put("base texts", a, y)),
             ("the pin file disagrees with the list of b", put("pins", "b", 1)),
             ("the pin file disagrees with the list of c", put("counts", "c", 1))]), READS)
    case("explain wave 4 P8: a mutation that takes the place of one of the base's under another name adds none: NOT MET, naming the "
         "script and both numbers",
         lambda: [grew_rule(put("lists", b, [m("new three", z)])), grew_rule(put("lists", a, [was[a][0], *grew["lists"][a][2:]]))],
         [(False, "b.py: 1 mutations, not the base's 1 and 1 more"), (False, "a.py: 3 mutations, not the base's 2 and 2 more")])
    turned = {**was[b][0], "edits": [["2", "1"]], "expect": z}
    case("explain wave 4 P8: a mutation of the base that was changed and kept its name is not new, though an unrelated new one makes "
         "up the number (backlog #1125)",
         lambda: [grew_rule(put("lists", b, entries)) for entries in ([turned, more], [m("another", z), more])],
         [(False, "cut 1, b.py: no new mutation"), (True, "each cut added a mutation to each script it edits; every pin agrees")])
    with tempfile.TemporaryDirectory(prefix="w4-lists-") as td:
        repo, early = Path(td).resolve() / "repo", Path(td).resolve() / "early"
        (repo / "scripts/mutations").mkdir(parents=True)

        def lay(texts, lists, pins):
            for rel in (a, b):
                (repo / rel).write_text(texts[rel])
                (repo / _w3_manifest(rel)).write_text(json.dumps(lists[rel]))
            (repo / "scripts/mutations/expected_mutations.py").write_text(f"EXPECTED_MUTATIONS = {pins!r}")
            return commit_of(_commit(repo))
        base = lay(grew["base texts"], was, {"a.json": 2, "b.json": 1})
        lay(grew["texts"], grew["lists"], {"a.json": 4, "b.json": 2})
        git(repo.parent, "clone", "-q", str(repo), str(early))
        git(early, "checkout", "-q", base)
        read = attempt(lambda: fetch_w4_mutations(Ctx(repo, repo), base=base, cuts=cuts), "the small repository: ")
        unmoved = attempt(lambda: fetch_w4_mutations(Ctx(early, early), base=base, cuts=cuts), "the same at its base: ")
        case("explain wave 4 P8: w4-mutations-grew reads each script a cut names, its list and the pin file, at the tree it is "
             "given and at the base; without the base commit it is NOT RUN, naming it and wave 4",
             lambda: (need(read) == grew, need(unmoved)["lists"] == was, grew_rule(need(unmoved))[0], [(type(e).__name__, WAVE4_BASE[:9] in str(e), "wave 4 is compared" in str(e)) for e in (
                 _raised_by(lambda: fetch_w4_mutations(Ctx(repo, repo), present=lambda src, commit: False)),
                 _raised_by(lambda: fetch_w4_mutations(Ctx(repo, repo))))]),
             (True, True, False, [("NotRun", True, True)] * 2))
    real = {rel: [m(f"{rel} {n}", f"explain wave 4 cut {n}: x") for n, scripts in WAVE4_CUTS.items() if rel in scripts] for rel in least}
    return {"w4-suites-here": suites, "w4-clone-runner": ran, "w4-clone-command": followed,
            "w4-mutations-grew": {"lists": real, "base lists": {rel: [] for rel in real}, "base texts": {rel: "" for rel in real},
                                  "texts": {rel: " ".join(expect_names(v)) for rel, v in real.items()}, "pins": {"x": 1}, "counts": {"x": 1}}}


def _self_test_w4_target_cases(case):
    """Explain wave 4, plan Task 3: each target's rule at one MET observation, and NOT MET, with its reason, when any one
    of the things its row lists is broken alone."""
    READS = (True, [])
    rules = {t.id: t.rule for t in WAVE4_TARGETS}
    nodes = ["welcome-screen", "reader-site", "setup-notes", "site-pages"]
    page = "/w/tree/docs/explainers/goal-tree.html"
    rel, feat = (f"docs/explainers/{n}.html" for n in ("goal-tree", "features"))

    def ran_badly(obs, key, name):
        """What any run can do wrong: no exit code, no output (absent or None), another exit code, a call to `gh` the world
        has no answer for."""
        r = obs[key]
        return [(f"{name}: no exit code", {**obs, key: {**r, "rc": None}}),
                (f"{name}: no output", {**obs, key: {**r, "out": None}}),
                (f"{name}: no output", {**obs, key: {k: v for k, v in r.items() if k != "out"}}),
                (f"{name}: rc 7", {**obs, key: {**r, "rc": 7}}),
                (f"{name}: asked `gh api user`", {**obs, key: {**r, "calls": ["api user"]}})]

    # ---- P1
    closed = {"rc": 0, "lines": ["0 gaps"]}
    case("explain wave 4 P1: w4-closure is MET on `0 gaps`, and NOT MET on a gap, another exit code, or no such last line",
         lambda: _told_why(rules["w4-closure"], closed, [
             ("1 gaps", {"rc": 1, "lines": ["1 gaps"]}), ("rc 1", {**closed, "rc": 1}),
             ("no output", {**closed, "lines": []}), ("10 gaps", {**closed, "lines": ["10 gaps"]})]), READS)
    # Typed whole, never read from `WAVE4_COMPONENTS`: a list that lost an id is red here.
    ids = ["agent-watchdog", "ask-answerer", "backlog-status", "backlog-vocab", "brief-compose", "check-anchors",
           "check-dashboard-entry", "check-docs", "check-features", "check-goal-status", "check-reference-namespace",
           "contract-explainer-delivery", "explainer-serve", "fixture-git", "gen-backlog-page", "gen-features-page",
           "gen-status-ask-page", "gen-work-lines", "goal-tree", "page-chrome", "page-markup", "session-state",
           "skill-explain-topic", "suite-stop"]
    files = [".claude/commands/goal-tree.md", "scripts/goal-threads-template.md", "scripts/goal-tree-conventions.md"]
    owned = {"ids": ids, "owners": {f: ["goal-tree"] for f in files}}
    case("explain wave 4 P1: w4-subset-holds is MET on the 24 components in any order with an owner for each of the three "
         "files, and NOT MET, naming it, with any one of the 24 gone, one more, one twice, or one file with no owner",
         lambda: (_told_why(rules["w4-subset-holds"], owned, [
             *((f"missing from the map: {i}", {**owned, "ids": [x for x in ids if x != i]}) for i in ids),
             ("not in the plan's list: zebra", {**owned, "ids": [*ids, "zebra"]}),
             ("listed twice: goal-tree", {**owned, "ids": [*ids, "goal-tree"]}),
             *((f"in no component of the subset: {f}", {**owned, "owners": {**owned["owners"], f: []}}) for f in files),
             *((f"in no component of the subset: {f}",
                {**owned, "owners": {k: v for k, v in owned["owners"].items() if k != f}}) for f in files)]),
             rules["w4-subset-holds"]({**owned, "ids": ids[::-1]})[0], len(ids)), (READS, True, 24))

    def owners(*entries):
        """Who owns the three files in a map where the component `goal-tree` lists `entries`."""
        comps = [{"id": "goal-tree", "files": list(entries)}, {"id": "outside", "files": files}]
        return list(w4_owners(comps, ["goal-tree"]).values())
    case("explain wave 4 P1: a file is owned by a component of the subset that lists it, or a folder it is in, and never by "
         "a component outside the subset",
         lambda: [owners(), owners(files[1]), owners("scripts/"), owners("script"),
                  list(w4_owners([{"id": "a", "files": files[:1]}, {"id": "b", "files": files}], ["b", "a"]).values())],
         [[[], [], []], [[], ["goal-tree"], []], [[], ["goal-tree"], ["goal-tree"]], [[], [], []], [["a", "b"], ["b"], ["b"]]])

    # ---- P2
    lifted = "  (Ask tray lifted from the seed page a/seed.html)"        # what the script prints after the path
    built = {"run": _w4_ran(f"goal tree page -> {page}{lifted}\nrun scripts/goal-tree.py again", wrote=[rel, "x"]),
             "page": page, "html": _self_test_w4_page(), "nodes": nodes, "files": ["goal-tree.py"]}
    ran = built["run"]
    case("explain wave 4 P2: w4-plain-builds is MET when the plain command writes the page it names under the page root, and "
         "NOT MET when it fails, names another page or none, leaves the page as it was, shows no node, writes in the home "
         "folder, or names a script the project does not have",
         lambda: _told_why(rules["w4-plain-builds"], built, [
             *ran_badly(built, "run", "the plain command"),
             ("rc 2", {**built, "run": {**ran, "rc": 2, "out": "CANNOT RUN — no page"}}),
             ("names /else/goal-tree.html", {**built, "run": {**ran, "out": "goal tree page -> /else/goal-tree.html" + lifted}}),
             ("names no page", {**built, "run": {**ran, "out": "done"}}),
             ("the page was not written", {**built, "run": {**ran, "wrote": ["x"]}}),
             ("no node id", {**built, "html": "<p>empty</p>"}),
             ("wrote under the home folder: explainers/goal-tree.html",
              {**built, "run": {**ran, "home": ["explainers/goal-tree.html"]}}),
             ("names an absent script: regen-pages.py",
              {**built, "run": {**ran, "out": ran["out"] + " or regen-pages.py"}})]), READS)
    printed = {"run": _w4_ran(page + "\n"), "page": page}
    case("explain wave 4 P2: w4-print-out is MET when the path alone is printed and nothing is written, and NOT MET when it "
         "fails, prints another path or a second line, or writes a file in the project or in the home folder",
         lambda: _told_why(rules["w4-print-out"], printed, [
             *ran_badly(printed, "run", "--print-out"),
             ("printed `/else/goal-tree.html`", {**printed, "run": _w4_ran("/else/goal-tree.html\n")}),
             ("printed `", {**printed, "run": _w4_ran(f"{page}\nand more\n")}),
             (f"wrote {rel}", {**printed, "run": {**printed["run"], "wrote": [rel]}}),
             ("wrote under the home folder: note.txt", {**printed, "run": {**printed["run"], "home": ["note.txt"]}})]), READS)
    refusal = ("CANNOT RUN — the served page is built only from a fresh origin/master: run "
               "`python3 scripts/regen-pages.py --page goal-tree` in this tree.")
    refused = {"run": _w4_ran(refusal, rc=2)}
    case("explain wave 4 P2: w4-here-refuses is MET when the plain command exits 2 here and gives the runner's command for "
         "this tree, and NOT MET at exit 0, at exit 2 for another reason, without the backticks, without naming this tree, "
         "or when it wrote a file",
         lambda: _told_why(rules["w4-here-refuses"], refused, [
             *ran_badly(refused, "run", "the plain command here"),
             ("rc 0", {"run": _w4_ran(refusal, rc=0)}),
             ("does not give the runner's command", {"run": _w4_ran("CANNOT RUN — in this tree there is no threads file", rc=2)}),
             ("does not give the runner's command", {"run": _w4_ran(refusal.replace("`", ""), rc=2)}),
             ("does not name this tree", {"run": _w4_ran(refusal.replace("in this tree", ""), rc=2)}),
             (f"wrote {rel}", {"run": _w4_ran(refusal, rc=2, wrote=[rel])})]), READS)

    # ---- P3
    tree = {"the backlog page": _w4_ran(), "the features page": _w4_ran(), "the goal tree page": _w4_ran(wrote=[rel]),
            "html": _self_test_w4_page(), "nodes": nodes}
    case("explain wave 4 P3: w4-page-nodes-threads is MET when every node has its id and the thread is under its goal, and NOT "
         "MET when a build fails, a node is absent, or the thread is under another goal, under none, under two, or absent",
         lambda: _told_why(rules["w4-page-nodes-threads"], tree, [
             *(b for k in tree if k.startswith("the ") for b in ran_badly(tree, k, k)),
             *((f"no node id: goal-{n}", {**tree, "html": _self_test_w4_page(nodes=[x for x in nodes if x != n])}) for n in nodes[1:]),
             ("the thread is under goal-site-pages", {**tree, "html": _self_test_w4_page("site-pages")}),
             ("the thread is under no goal", {**tree, "html": _self_test_w4_page("elsewhere")}),
             ("the thread is under goal-welcome-screen, goal-site-pages",
              {**tree, "html": _self_test_w4_page() + _self_test_w4_page("site-pages", nodes=["site-pages"])}),
             ("the thread is not on the page", {**tree, "html": _self_test_w4_page().replace("the welcome screen says", "it says")})]),
         READS)
    row, ask = "Search box drops a query", "Which colour does it open with?"
    waits = {"row": row, "ask": ask, "builds": {
        name: {"run": _w4_ran(wrote=[rel]), "html": _self_test_w4_page(needs=needs)} for name, needs in
        (("row and ask", (row, ask)), ("neither", ()), ("row alone", (row,)), ("ask alone", (ask,)))}}

    def waits_with(name, **new):
        return {**waits, "builds": {**waits["builds"], name: {**waits["builds"][name], **new}}}
    case("explain wave 4 P3: w4-page-waiting is MET when each of four builds lists the row and the ask it holds and no other, "
         "and the one with neither says nothing waits, and NOT MET when one of them is not so, not built or not run",
         lambda: _told_why(rules["w4-page-waiting"], waits, [
             *((f"{n}: no exit code", waits_with(n, run=_w4_ran(rc=None))) for n in waits["builds"]),
             *((f"{n}: rc 7", waits_with(n, run=_w4_ran(rc=7))) for n in waits["builds"]),
             *((f"{n}: no exit code", {**waits, "builds": {k: v for k, v in waits["builds"].items() if k != n}})
               for n in waits["builds"]),
             ("row and ask: the row is not listed", waits_with("row and ask", html=_self_test_w4_page(needs=(ask,)))),
             ("row and ask: the ask is not listed", waits_with("row and ask", html=_self_test_w4_page(needs=(row,)))),
             ("row alone: the row is not listed", waits_with("row alone", html=_self_test_w4_page(extra=row))),
             ("ask alone: the ask is not listed", waits_with("ask alone", html=_self_test_w4_page(extra=ask))),
             ("ask alone: the row is listed", waits_with("ask alone", html=_self_test_w4_page(needs=(row, ask)))),
             ("neither: the ask is listed", waits_with("neither", html=_self_test_w4_page(needs=(ask,)))),
             ("neither: it does not say that nothing waits",
              waits_with("neither", html=_self_test_w4_page().replace("nothing waits", "")))]), READS)
    worded = {"the goal tree page": _w4_ran(wrote=[rel]), "html": _self_test_w4_page(extra="read /backlog-table")}
    case("explain wave 4 P3: w4-page-words is MET on a page without our four words, and NOT MET, naming it, with any one of "
         "them in the text or in a link, or with no page to read",
         lambda: _told_why(rules["w4-page-words"], worded, [
             *ran_badly(worded, "the goal tree page", "the goal tree page"),
             *((f"the page says {w}", {**worded, "html": _self_test_w4_page(extra=f"<p>x {w} y</p>")})
               for w in ("regen-pages", "work-lines-archive", "backlog #389", "7391")),
             ("the page says work-lines-archive", {**worded, "html": _self_test_w4_page(extra='<a href="/work-lines-archive">x</a>')}),
             ("no node id", {**worded, "html": "<p>empty</p>"})]), READS)

    def linked(*hrefs, **answers):
        """A page with `hrefs`, and the server's answers: the two pages, and `answers` over them by page name."""
        got = {"/features": (200, {"goal-a"}), "/backlog-table": (200, {"i1"}), **{f"/{k}": v for k, v in answers.items()}}
        return {"the goal tree page": _w4_ran(wrote=[rel]), "answers": got, "calls": [],
                "html": '<p id="top"></p>' + "".join(f'<a href="{h}">x</a>' for h in hrefs)}
    both = ("/features#goal-a", "/backlog-table#i1", "#top", "https://example.com/x")

    def server_asked(obs):
        """What the project's server can do wrong while it answers: ask `gh` what the world has no answer for, or leave
        nothing read of what it asked."""
        return [("the server: asked `gh api user`", {**obs, "calls": ["api user"]}),
                ("the server: asked `gh pr merge 7`", {**obs, "calls": ["pr merge 7"]}),
                ("the server: its calls to `gh` were not read", {k: v for k, v in obs.items() if k != "calls"})]
    case("explain wave 4 P3: w4-page-links is MET when the page links to the features and the backlog page and every link "
         "answers with its fragment, a link with a scheme listed and not asked, and NOT MET with either link gone, an "
         "answer that is not 200, a fragment that names nothing on the page it leads to, this page included, or a call to "
         "`gh` by the server that had no answer",
         lambda: (_told_why(rules["w4-page-links"], linked(*both), [
             *ran_badly(linked(*both), "the goal tree page", "the goal tree page"), *server_asked(linked(*both)),
             ("no link to /features", linked(*both[1:])), ("no link to /backlog-table", linked(both[0], *both[2:])),
             ("/goals — answered 404", linked(*both, "/goals", goals=(404, None))),
             ("/goals — answered None", linked(*both, "/goals")),
             ("/features#goal-b — that page has no such id", linked(*both, "/features#goal-b")),
             ("/other#z — that page has no such id", linked(*both, "/other#z", other=(200, {"y"}))),
             ("#gone — no such id on the page", linked(*both, "#gone"))]),
             "not asked: https://example.com/x" in rules["w4-page-links"](linked(*both))[1]), (READS, True))

    # ---- P5
    answer = json.dumps({"ok": True, "say": "answer"})
    served_ = {"page": (200, _self_test_w4_page()), "with": (200, answer), "without": (403, json.dumps({"ok": False})),
               "calls": []}
    case("explain wave 4 P5: w4-served is MET when the server gives the page and answers the page's own request, and NOT MET "
         "when either is not 200, the page is another, the answer is not JSON or not ok, the same request without the "
         "page's header is answered too, or the server asked `gh` what had no answer",
         lambda: _told_why(rules["w4-served"], served_, [
             ("with its header: answered 500", {**served_, "with": (500, answer)}),
             ("with its header: answered 404", {**served_, "with": (404, answer)}), *server_asked(served_),
             ("GET /goal-tree answered 404", {**served_, "page": (404, _self_test_w4_page())}),
             ("no goal-welcome-screen", {**served_, "page": (200, "<p>x</p>")}),
             ("with its header: not JSON", {**served_, "with": (200, "<p>x</p>")}),
             ("with its header: not ok", {**served_, "with": (200, json.dumps({"ok": False, "say": "unread"}))}),
             ("with its header: not ok", {**served_, "with": (200, json.dumps(["ok"]))}),
             ("without its header: answered as if it had one", {**served_, "without": (200, answer)}),
             ("without its header: no answer", {**served_, "without": (None, "no HTTP response: refused")})]), READS)
    first = {"run": _w4_ran(wrote=[rel]), "html": _self_test_w4_page(extra='<textarea id="qbox"></textarea>')}
    case("explain wave 4 P5: w4-qbox-first-page is MET when the project's first page has a question box, and NOT MET when it "
         "has none, or when there is no page",
         lambda: _told_why(rules["w4-qbox-first-page"], first, [
             *ran_badly(first, "run", "the plain command"), ("no question box", {**first, "html": _self_test_w4_page()}),
             ("the page was not written", {**first, "run": _w4_ran()})]), READS)

    # ---- P6
    shown = lambda *names: "".join(f'<a href="/goal-tree#goal-{n}">goal-tree</a>' for n in names)  # noqa: E731
    others = [f"other-{n}" for n in range(1, 5)]        # on the goal tree page, and no nodes of the project
    linking = {"the goal tree page": _w4_ran(wrote=[rel]), "the features page": _w4_ran(wrote=[feat]),
               "tree_html": _self_test_w4_page(nodes=[*nodes, *others]), "nodes": nodes,
               "features_html": shown(*nodes) + '<a href="/goals#goal-x">goals</a>'}
    case("explain wave 4 P6: w4-features-links is MET when both pages are built and the features page's four links each name an "
         "id of the goal tree page, and NOT MET when a build fails, a page is left as it was, a link is gone, twice or one "
         "more, or a link names an id that page lacks or one that is no node of the project",
         lambda: _told_why(rules["w4-features-links"], linking, [
             *(b for k in linking if k.startswith("the ") for b in ran_badly(linking, k, k)),
             ("the goal tree page: the page was not written", {**linking, "the goal tree page": _w4_ran(wrote=[feat])}),
             ("the features page: the page was not written", {**linking, "the features page": _w4_ran(wrote=[rel])}),
             ("3 links to the goal tree, not four", {**linking, "features_html": shown(*nodes[1:])}),
             ("5 links to the goal tree, not four", {**linking, "features_html": shown(*nodes, nodes[0])}),
             ("a link twice", {**linking, "features_html": shown(*nodes[1:], nodes[1])}),
             ("the goal tree page has no goal-gone", {**linking, "features_html": shown(*nodes[1:], "gone")}),
             ("no node of the project: goal-other-1, goal-other-2, goal-other-3, goal-other-4",
              {**linking, "features_html": shown(*others)}),
             ("no node of the project: goal-other-2", {**linking, "features_html": shown(*nodes[1:], others[1])}),
             ("no node of the project: goal-setup-notes", {**linking, "nodes": [n for n in nodes if n != "setup-notes"]})]),
         READS)

    # ---- P10
    report = lambda *mid: "\n".join(["=== IN FLIGHT — derived from gh", *mid, "=== END IN FLIGHT ==="]) + "\n"  # noqa: E731
    sweeps = ("SWEEP-RED ISSUES: none open", "FULL SWEEP: last GREEN 9 h ago")
    lines = {"in the world": _w4_ran(report("OPEN PRS (0):", "the text FULL SWEEP inside a line")),
             "here": _w4_ran(report(*sweeps))}
    case("explain wave 4 P10: w4-no-sweep-lines is MET when the report prints both sweep lines here and neither in the world, "
         "and NOT MET when one is there in the world, one is absent here, or a run fails or prints no whole report",
         lambda: _told_why(rules["w4-no-sweep-lines"], lines, [
             *(b for k in lines for b in ran_badly(lines, k, k)),
             *((f"in the world: prints {s[:10]}", {**lines, "in the world": _w4_ran(report(s))}) for s in sweeps),
             *((f"here: does not print {s[:10]}", {**lines, "here": _w4_ran(report(*(x for x in sweeps if x != s)))})
               for s in sweeps),
             *((f"{k}: not the whole report", {**lines, k: {**lines[k], "out": out}}) for k in lines for out in
               ("", lines[k]["out"].split("\n", 1)[1], lines[k]["out"].replace("=== END IN FLIGHT ===", "")))]), READS)

    # ---- the backlog page of cut 3
    def table(when="2026-12-30 08:22", head="27595a9 · uncommitted changes", rows=(1, 2), title="A row", age="4d ago",
              day="2026-12-25", clock="14:22", last="1766701330", zone="PST"):
        """A small backlog page: its two build stamps, and rows whose last change was on `day` at `clock`, `age` in words."""
        aged = (f'<span class="age" data-first="1766000000" data-last="{last}">'
                f'<time datetime="{day}" title="{day} {clock}">{age}</time></span>')
        return (f'<span class="chrome-when">generated <time>{when} · {head}</time></span>'
                + "".join(f'<tr id="i{n}"><td>{title}{aged}</td></tr>' for n in rows)
                + f"<b>Regenerate</b> x &nbsp;·&nbsp; <b>Built</b> {when} {zone}\n</div>")
    pair = {"before": table(), "after": table("2026-12-31 09:00", "abcdef012"), "before_run": (0, ""), "after_run": (0, "")}
    case("explain wave 4 P3: w4-backlog-page-unchanged is MET when the two pages differ in their build stamps alone, and NOT "
         "MET when a row differs or is gone, a build fails, a page is absent or has no row, or a stamp is not found or is "
         "there twice",
         lambda: _told_why(rules["w4-backlog-page-unchanged"], pair, [
             ("differs from line 1", {**pair, "after": table(title="Another row")}),
             ("differs from line 1", {**pair, "after": table(rows=(1,))}),
             ("differs from line 2", {**pair, "after": table() + "\nmore"}),
             ("the before page: rc 1", {**pair, "before_run": (1, "")}), ("the after page: rc 1", {**pair, "after_run": (1, "")}),
             ("the after page: no exit code", {k: v for k, v in pair.items() if k != "after_run"}),
             ("the before page: no output", {**pair, "before_run": (0, None)}),
             ("the before page: no row", {**pair, "before": ""}),
             ("the after page: no row", {**pair, "before": table(rows=()), "after": table(rows=())}),
             ("the after page: the stamp `generated` is there 0 times", {**pair, "after": table(head="one two")}),
             ("the before page: the stamp `Built` is there 0 times",
              {**pair, "before": table().replace("<b>Built</b> 2026", "<b>Built</b> on 2026")}),
             ("the after page: the stamp `Built` is there 2 times",
              {**pair, "after": table() + " <b>Built</b> 2026-12-30 08:22 PST\n</div>"})]), READS)

    def aged(before, **after):
        """The verdict on two pages built a minute apart on one day: a row's age is `before` in the first, and the second has
        `after`."""
        return rules["w4-backlog-page-unchanged"]({**pair, "before": table(age=before),
                                                   "after": table("2026-12-30 08:23", **{"age": before, **after})})
    case("explain wave 4 P3: w4-backlog-page-unchanged is MET when two pages of one day differ in the words of a row's age "
         "alone, and NOT MET when the day, the time or the second that age is made from differs, or its words are no age",
         lambda: [[aged(x, age=y)[0] for x, y in (("4d ago", "5d ago"), ("today", "yesterday"), ("yesterday", "2d ago"),
                                                   ("9d ago", "10d ago"))],
                  [(ok, "differs from line 1" in text) for ok, text in (
                      aged("4d ago", day="2026-12-26"), aged("today", age="yesterday", day="2026-12-26"),
                      aged("4d ago", clock="14:23"), aged("4d ago", last="1766701331"), aged("4d ago", age="4 days ago"),
                      aged("yesterday", age="1d ago"), aged("4d ago", age=""))]],
         [[True] * 4, [(False, True)] * 7])
    case("explain wave 4 P3: the stamp `Built` of the backlog page is found whether the machine's zone has a name of letters or "
         "of digits, and not found when it has none",
         lambda: [rules["w4-backlog-page-unchanged"]({**pair, "before": table(zone=z), "after": table(zone=z)})[0]
                  for z in ("PST", "CEST", "ChST", "-03", "+0530", "", "03")], [True] * 5 + [False] * 2)
    case("explain wave 4 P3: a tree whose history lacks the backlog page's base commit, every commit or that one alone, is NOT "
         "RUN naming it and wave 4, never a comparison",
         lambda: [(type(e).__name__, WAVE4_PAGE_BASE[:9] in str(e), "wave 4 is compared" in str(e)) for e in (
             _raised_by(lambda: fetch_w4_backlog(types.SimpleNamespace(src=Path("/w/shallow")),
                                                 present=lambda src, commit: False)),
             _raised_by(lambda: fetch_w4_backlog(types.SimpleNamespace(src=Path("/w/grafted")),
                                                 present=lambda src, commit: commit != WAVE4_PAGE_BASE)))],
         [("NotRun", True, True)] * 2)

    # ---- every target
    def emptied(x):
        """`x` with every text, list and set in it empty; the numbers, an exit code 0 among them, stay."""
        if isinstance(x, dict):
            return {k: emptied(v) for k, v in x.items()}
        if isinstance(x, tuple):
            return tuple(emptied(v) for v in x)
        return x if isinstance(x, int) else type(x)()
    good = {"w4-closure": closed, "w4-subset-holds": owned, "w4-plain-builds": built, "w4-print-out": printed,
            "w4-here-refuses": refused, "w4-page-nodes-threads": tree, "w4-page-waiting": waits, "w4-page-words": worded,
            "w4-page-links": linked(*both), "w4-served": served_, "w4-qbox-first-page": first, "w4-features-links": linking,
            "w4-no-sweep-lines": lines, "w4-backlog-page-unchanged": pair, **_w4_words_cases(case), **_self_test_w4_clone_cases(case),
            **{f"w4-missing-input-{r.row}": _w4_row_obs(r) for r in W4_ROWS}}

    def verdicts(change):
        """What each target of the wave says of its MET observation after `change`: its id, or its id and what is wrong."""
        out = []
        for t in WAVE4_TARGETS:
            ok, text = t.rule(change(good[t.id]))
            out.append(t.id if not ok and text.strip() else f"{t.id}: {ok} {text}")
        return out
    case("explain wave 4 P1: every target of the wave is NOT MET, with a reason, on an empty observation of its own kind whose "
         "runs exited as they should, and on none at all", lambda: [verdicts(emptied), verdicts(lambda _: {})],
         [[t.id for t in WAVE4_TARGETS]] * 2)

    # ---- the required list
    listed = ("w4-closure,w4-plain-builds,w4-print-out,w4-here-refuses,w4-page-nodes-threads,w4-served,w4-features-links,"
              "w4-backlog-page-unchanged,w4-missing-input-R1,w4-missing-input-R2,w4-missing-input-R3,w4-missing-input-R4,"
              "w4-missing-input-R5,w4-missing-input-R6,w4-missing-input-R7,w4-missing-input-R8,w4-missing-input-R9,w4-missing-input-R10,"
              "w4-missing-input-R11,w4-missing-input-R12,w4-missing-input-R13,"
              "w4-command-shipped,w4-command-text,w4-command-followed,w4-main-page,w4-main-state-report,"
              "w4-page-waiting,w4-page-words,w4-page-links,w4-qbox-first-page,w4-no-sweep-lines,"
              "w4-subset-holds,w4-conventions,w4-suites-here,w4-clone-runner,w4-clone-command,w4-mutations-grew")
    case("explain wave 4 P8: every target of the wave is required, each once",
         lambda: (",".join(WAVE4_REQUIRED), sorted(WAVE4_REQUIRED) == sorted(t.id for t in WAVE4_TARGETS)), (listed, True))


def _ids_without(name, *gone) -> list:
    """The ids of the map's subset `name`, read by the map's own loader from a copy of the map whose subset lacks `gone`."""
    data = json.loads(_read(REPO / MAP))
    if name not in data["subsets"]:
        return []
    subset = data["subsets"][name]
    subset["components"] = [c for c in subset["components"] if c not in gone]
    with tempfile.TemporaryDirectory() as t:
        copy = Path(t) / "components.json"
        copy.write_text(json.dumps(data))
        return _css().load_map(copy, REPO).subsets[name]["components"]


def _self_test_wave4(case):
    """Explain wave 4, plan Task 1: the closure step of ci.yml, and the map's subset."""
    # ---- P1
    ci = (REPO / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    # Typed whole, never read from `W4_1`: a pin that names another wave's step is red here.
    step = ("python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json "
            "docs/marketplace/components.json --subset explain-wave-4")
    removed = re.sub(rf"^ *run: {re.escape(step)}\n", "", ci, flags=re.M)
    other = ci.replace(step, step.replace("explain-wave-4", "explain-wave-3"))
    names_it = lambda wf: (pin_red(wf, W4_1) or "").startswith(f"no step runs `{step}`: ")  # noqa: E731
    case("explain wave 4 P1: the closure step is pinned",
         lambda: (pin_red(ci, W4_1), names_it(removed), names_it(other)), (None, True, True))

    # Typed whole as well: neither the wave's number nor a target may leave the step unseen.
    run_step = ("python3 scripts/check-explain-waves.py --wave 4 --run --require w4-closure,w4-plain-builds,w4-print-out,"
                "w4-here-refuses,w4-page-nodes-threads,w4-served,w4-features-links,w4-backlog-page-unchanged,w4-missing-input-R1,"
                "w4-missing-input-R2,w4-missing-input-R3,w4-missing-input-R4,w4-missing-input-R5,w4-missing-input-R6,"
                "w4-missing-input-R7,w4-missing-input-R8,"
                "w4-missing-input-R9,w4-missing-input-R10,w4-missing-input-R11,w4-missing-input-R12,w4-missing-input-R13,"
                "w4-command-shipped,w4-command-text,w4-command-followed,w4-main-page,w4-main-state-report,"
                "w4-page-waiting,w4-page-words,w4-page-links,w4-qbox-first-page,w4-no-sweep-lines,"
                "w4-subset-holds,w4-conventions,w4-suites-here,w4-clone-runner,w4-clone-command,w4-mutations-grew")

    def without(old, new):
        """Whether the pin is red, naming the whole step, on a ci.yml whose run step has `new` for `old`."""
        wf = ci.replace(run_step, run_step.replace(old, new))
        return wf != ci and (pin_red(wf, W4_2) or "").startswith(f"no step runs `{run_step}`: ")
    case("explain wave 4 P1: the run step is pinned",
         lambda: (pin_red(ci, W4_2), without(run_step, "true"), without("--wave 4", "--wave 3"),
                  without(",w4-missing-input-R13", ""), without("w4-closure,", "")), (None, True, True, True, True))

    subset_without = functools.partial(_ids_without, WAVE4_SUBSET)
    case("explain wave 4 P1: the subset holds wave 3 and the ten",
         lambda: (len(subset_without()), subset_differs(subset_without(), WAVE4_COMPONENTS),
                  subset_differs(subset_without(), WAVE3_COMPONENTS),
                  subset_differs(subset_without("goal-tree"), WAVE4_COMPONENTS),
                  subset_differs(subset_without("suite-stop"), WAVE4_COMPONENTS),
                  subset_differs(subset_without("page-chrome"), WAVE4_COMPONENTS)),
         (24, [], ["not in the plan's list: agent-watchdog, backlog-status, check-dashboard-entry, check-goal-status, "
                   "check-reference-namespace, gen-status-ask-page, gen-work-lines, goal-tree, session-state, suite-stop"],
          ["missing from the map: goal-tree"], ["missing from the map: suite-stop"],
          ["missing from the map: page-chrome"]))
    _self_test_w4_world_cases(case)
    _w4_row_cases(case)
    _self_test_w4_target_cases(case)


def _self_test_wave5(case):
    """Explain wave 5, plan Task 1: the steps of ci.yml, the map's subset, the world, and the page a run wrote."""
    ci = (REPO / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    # Typed whole, never read from `W5_1`: a pin that names another wave's step is red here.
    step = ("python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json "
            "docs/marketplace/components.json --subset explain-wave-5")
    removed = re.sub(rf"^ *run: {re.escape(step)}\n", "", ci, flags=re.M)
    other = ci.replace(step, step.replace("explain-wave-5", "explain-wave-4"))
    names_it = lambda wf: (pin_red(wf, W5_1) or "").startswith(f"no step runs `{step}`: ")  # noqa: E731
    case("explain wave 5 Task 1: the closure step is pinned",
         lambda: (pin_red(ci, W5_1), names_it(removed), names_it(other)), (None, True, True))
    case("explain wave 5 Task 1: the subset holds wave 4 and the goals page's generator",
         lambda: (len(_ids_without(WAVE5_SUBSET)), subset_differs(_ids_without(WAVE5_SUBSET), WAVE5_COMPONENTS),
                  subset_differs(_ids_without(WAVE5_SUBSET), WAVE4_COMPONENTS),
                  subset_differs(_ids_without(WAVE5_SUBSET, "gen-goals-page"), WAVE5_COMPONENTS),
                  subset_differs(_ids_without(WAVE5_SUBSET, "goal-tree"), WAVE5_COMPONENTS)),
         (25, [], ["not in the plan's list: gen-goals-page"], ["missing from the map: gen-goals-page"],
          ["missing from the map: goal-tree"]))

    # Typed whole as well: neither the wave's number nor a target may leave the step unseen.
    run_step = ("python3 scripts/check-explain-waves.py --wave 5 --run --require w5-closure,"
                "w5-plain-builds,w5-smallest-data-file,w5-print-out,w5-page-words")

    def without(old, new):
        """Whether the pin is red, naming the whole step, on a ci.yml whose run step has `new` for `old`."""
        wf = re.sub(rf"^( *run: ){re.escape(run_step)}$", lambda m: m[1] + run_step.replace(old, new), ci, flags=re.M)
        return wf != ci and (pin_red(wf, W5_2) or "").startswith(f"no step runs `{run_step}`: ")
    case("explain wave 5 Task 1: the run step is pinned, and every target of the wave is required, each once",
         lambda: (pin_red(ci, W5_2), without(run_step, "true"), without("--wave 5", "--wave 4"), without("w5-closure", "w4-closure"),
                  sorted(WAVE5_REQUIRED) == sorted(t.id for t in WAVES[5].targets)), (None, True, True, True, True))

    good = {"rc": 0, "lines": ["0 gaps"], "components": list(WAVE5_COMPONENTS)}
    gap = "explain-wave-5: gap: scripts/x.py — the package's own text reaches it"
    of = lambda ids: {**good, "components": list(ids)}      # noqa: E731
    case("explain wave 5 Task 1: w5-closure is NOT MET, and names the gap or the member, for a command that exits 1, one that "
         "exits 0 without `0 gaps`, and a closed subset that is wave 4's, that holds a component more, or that holds another "
         "in place of one",
         lambda: _told_why(w5_closure_rule, good, [
             ("rc 1", {**good, "rc": 1}), (gap, {**good, "lines": [gap, "1 gaps"]}), ("rc 0 — no output", {**good, "lines": []}),
             ("missing from the map: gen-goals-page", of(WAVE4_COMPONENTS)),
             ("not in the plan's list: page-types", of([*WAVE5_COMPONENTS, "page-types"])),
             ("not in the plan's list: page-types; missing from the map: gen-goals-page", of([*WAVE4_COMPONENTS, "page-types"])),
             ("rc None", {"components": list(WAVE5_COMPONENTS)}), ("missing from the map: agent-watchdog", {"rc": 0, "lines": ["0 gaps"]})]),
         (True, []))
    case("explain wave 5 Task 1: the closure of the repository's own map is MET", lambda: [
        (t.id, *t.rule(t.fetch(Ctx(REPO, REPO)))) for t in WAVES[5].targets if t.id == "w5-closure"],
        [("w5-closure", True, "rc 0 — 0 gaps; 25 components, the plan's list")])
    case("explain wave 5 Task 1: the acceptance of wave 5 is CANNOT RUN, exit 2, and names the record",
         lambda: said_by("--wave", "5", "--acceptance", "--world", "/nowhere/w5"),
         (2, "CANNOT RUN: NotRun: wave 5 has no acceptance run: every target runs in CI under pin W5-2, and the record is "
             "docs/marketplace/wave-5-acceptance.md"))
    _self_test_w5_world_cases(case)
    _self_test_w5_goals_cases(case)


def _self_test_w5_world_cases(case):
    """Explain wave 5, plan Task 1: the new project of wave 5, and the page that a run wrote."""
    root_of = lambda p: sorted(f.name for f in (p.tree / PAGE_ROOT).iterdir()) if (p.tree / PAGE_ROOT).is_dir() else None  # noqa: E731

    def holds(p):
        """What the project `p` holds: wave 5's generator, its page root, its data file, what git says is not committed, the
        calls to `gh` that had no answer, and the wave that an error of one of its programs names."""
        said = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=p.tree, env=_fixture_git().env(),
                              capture_output=True, text=True, check=True).stdout.splitlines()
        silent = str(_raised_by(lambda: w4_child(p, ["-c", "pass"])))
        return {"goals": (p.tree / "scripts/gen-goals-page.py").is_file(), "root": root_of(p), "data": _read(p.tree / DATA_FILE),
                "not committed": [s for s in said if PAGE_ROOT not in s], "calls": _unanswered(p),
                "names": re.findall(r"wave-\d world", silent)}

    def worlds():
        with tempfile.TemporaryDirectory(prefix="w5-world-") as td:
            d = Path(td).resolve()
            ctx = Ctx(_commit(_map_files(d / "src")), d)
            own, four = wave5_world(ctx, "bare"), wave4_world(ctx, "four")
            return [holds(own), holds(wave5_world(ctx, "small", data="min", root="empty")),
                    {k: v for k, v in holds(wave5_world(ctx, "full", data="min", root="full")).items() if k in ("root", "calls")},
                    holds(four), holds(wave4_world(ctx, "five", wave=5)),
                    [holds(w4_copy(own, "own-copy"))["names"], holds(w4_copy(four, "four-copy"))["names"]]]
    bare = {"goals": True, "root": None, "data": "", "not committed": [], "calls": [], "names": ["wave-5 world"]}
    least = '{"version": 1, "summaries": {}, "groups": [], "answers": {}, "roots": {}, "depends": {}, "notes": {}}\n'
    case("explain wave 5 Task 1: the new project is wave 5's, with no page root; with the smallest data file, which is there and "
         "not committed, and an empty page root; or with the three other pages in a full one; wave 4's project is as it was; and a copy "
         "of either names the wave it was copied from",
         worlds, [bare, {**bare, "root": [], "data": least, "not committed": [f"?? {DATA_FILE}"]},
                  {"root": sorted(f"{page}.{kind}" for page in ("backlog-table", "features", "goal-tree") for kind in ("fragment.html", "html")),
                   "calls": []},
                  {**bare, "goals": False, "names": ["wave-4 world"]}, bare, [["wave-5 world"], ["wave-4 world"]]])

    def refused():
        """What is raised for a word the world does not know, with nothing built; and for a generator that fails or writes no
        page while the page root is filled."""
        with tempfile.TemporaryDirectory(prefix="w5-refused-") as td:
            d = Path(td).resolve()
            src, box = _commit(_map_files(d / "src")), d / "box"
            box.mkdir()
            got = [_raised_by(lambda: wave5_world(Ctx(src, box), "x", data="max")),
                   _raised_by(lambda: wave5_world(Ctx(src, box), "x", root="fill"))]
            left = [p.name for p in box.iterdir()]
            for name, text in (("y", "print('stopped')\nraise SystemExit(3)\n"), ("z", "print('wrote nothing')\n")):
                (src / FEATURES_GEN).write_text(text, encoding="utf-8")
                got.append(_raised_by(lambda: wave5_world(Ctx(src, box), name, root="full")))
            return [f"{type(e).__name__}: {e}" for e in got], left
    case("explain wave 5 Task 1: a world asked for with a word it does not know is refused with nothing built, and one whose page "
         "root cannot be filled is NOT RUN, naming the generator", refused,
         (["ValueError: no such world: data='max', root='absent'", "ValueError: no such world: data=None, root='fill'",
           f"NotRun: the page root of the wave-5 world is not full: {FEATURES_GEN}: rc 3 — stopped; "
           f"{FEATURES_GEN}: the page was not written",
           f"NotRun: the page root of the wave-5 world is not full: {FEATURES_GEN}: the page was not written"], []))

    def noted():
        """(the page named from `d`, whether there was one before, its contents now, the exit code, the faults) of five runs: a
        new page; the same page written again as it was; one that only names it; one that puts an older page in its place; and
        one that names a page outside the folder. Then of a run that names none, and of one noted from a folder inside `d`."""
        with tempfile.TemporaryDirectory(prefix="w5-noted-") as td:
            d, out = Path(td).resolve() / "in", Path(td).resolve() / "out.html"
            d.mkdir()

            def wrote(path, text, back=0):
                path.parent.mkdir(exist_ok=True)
                path.write_text(text, encoding="utf-8")
                if back:
                    os.utime(path, (time.time() - back,) * 2)
                return 0, f"wrote {path}"

            def read(seen):
                return (seen["page"] and os.path.relpath(seen["page"], d), seen["before"] is not None,
                        seen["page"] and _read(Path(seen["page"])), seen["ran"][0], _page_age_faults("it", seen))
            page = d / "pages" / "a.html"
            return [read(written_by_run(d, lambda: wrote(page, "one"), wrote_page)),
                    read(written_by_run(d, lambda: wrote(page, "one"), wrote_page)),
                    read(written_by_run(d, lambda: (0, "wrote pages/a.html"), wrote_page)),
                    read(written_by_run(d, lambda: wrote(page, "old", back=3600), wrote_page)),
                    read(written_by_run(d, lambda: wrote(out, "two"), wrote_page)),
                    read(written_by_run(d, lambda: (1, "no page"), wrote_page)),
                    read(written_by_run(d / "pages", lambda: wrote(page, "three"), lambda ran: "a.html"))]
    old = ["it: this run did not write the page"]
    case("explain wave 5 Task 1: a page is the run's when its time is after the start of the run and is not the time it had "
         "before, be it new, written again as it was, or outside the folder; a page that was only named, or that an older one "
         "replaced, is not", noted,
         [("pages/a.html", False, "one", 0, []), ("pages/a.html", True, "one", 0, []), ("pages/a.html", True, "one", 0, old),
          ("pages/a.html", True, "old", 0, old), ("../out.html", False, "two", 0, []), (None, False, None, 1, ["it: no page"]),
          ("pages/a.html", True, "three", 0, [])])


def _w5_card_records() -> list:
    """Two pages' records as the goals generator's `collect` gives them, which differ in every row of the card."""
    def doc(name, state=None):
        return {"rel": f"docs/{name}", "name": name, "state": state}

    def pull(num, code, subject):
        return {"num": num, "code": code, "date": "2026-12-30", "subject": subject}

    def node_record(slug, **how):
        return {"slug": slug, "goal": f"The purpose of {slug}.", "parent": None, "bare": False, "adrs": [], "spine": None, "backlog": [],
                "threads": [], "head": "0123456789", "fanout": {7: 3}, **how}
    one = node_record(
        "welcome", explained=["a-topic.html", "no link.html"], was=["hello", "start"], done=("2026-12-29", "it is done"),
        requests=[("2026-12-01", "greet me"), ("2026-12-02", "and again")], backlog=[(2, "survives"), (3, "closes")],
        adrs=[{"num": "0001", "file": "0001-a.md", "status": "accepted 2026-12-30", "amendments": ["x"]},
              {"num": "0002", "file": "0002-b.md", "status": "proposed", "amendments": []}],
        spine={"rel": "docs/p", "name": "p", "milestones": [{"id": "M1", "title": "first", "state": "done"},
                                                            {"id": "M2", "title": "second", "state": "next"}]},
        threads=[{"stem": "a", "spec": doc("a-design.md", "shipped"), "plan": doc("a.md", "current"), "pr_error": None,
                  "docs": [doc("a-more.md")], "prs": [pull(7, True, "Both nodes"), pull(8, False, "One node")]},
                 {"stem": "b", "spec": doc("b-design.md"), "plan": None, "pr_error": None, "prs": []}])
    child = node_record("inner", parent="welcome", bare=True)
    two = node_record("site", explained=["b-topic.html"], was=["web"], done=("2026-12-28", "good"), requests=[("2026-12-03", "a site")],
                 backlog=[(4, "opens")], adrs=[{"num": "0003", "file": "0003-c.md", "status": "rejected", "amendments": []}],
                 spine={"rel": "docs/q", "name": "q", "milestones": [{"id": "M9", "title": "last", "state": "todo"}]},
                 threads=[{"stem": "c", "spec": None, "plan": doc("c.md", "parked"), "pr_error": None, "prs": [pull(9, True, "Third")]}])
    return [[one, child], [two, two]]


def _self_test_w5_goals_cases(case):
    """Explain wave 5, plan Task 2: what is read on a goals page, one run of its generator, and the three targets."""
    spec = importlib.util.spec_from_file_location("gen_goals_page_for_waves", SCRIPTS / "gen-goals-page.py")
    generator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(generator)

    def card(slug, **how):
        return {"id": f"goal-{slug}", "name": slug, "purpose": f"The purpose of {slug}.", "a name only": False, "backlog": [],
                "requests": [], "records": [], "pairs": [], "milestones": [], "done": [], "was": [], "topics": [],
                "views": [("features", f"/features#goal-{slug}"), ("goal-tree", f"/goal-tree#goal-{slug}")], **how}
    site = card(
        "site", backlog=["backlog #4 · opens"], requests=["2026-12-03 a site"], records=["ADR-0003 · rejected"],
        done=["2026-12-28 good"], was=["web"], topics=[("b-topic.html", "/b-topic.html")], milestones=[("M9", "last", "todo")],
        pairs=[{"stem": "c", "state": "⏸ parked", "note": "", "spec": "no spec", "plan": "c.md", "more": [],
                "pulls": [("touched code", "PR #9 · 2026-12-30", "Third")]}])
    welcome = card(
        "welcome", backlog=["backlog #2 · survives", "backlog #3 · closes"], requests=["2026-12-01 greet me", "2026-12-02 and again"],
        records=["ADR-0001 · accepted 2026-12-30 +1 amended", "ADR-0002 · proposed"], done=["2026-12-29 it is done"],
        was=["hello", "start"], topics=[("a-topic.html", "/a-topic.html"), ("no link.html", "")],
        milestones=[("M1", "first", "done"), ("M2", "second", "next")],
        pairs=[{"stem": "a", "state": "🟠 current", "note": "", "spec": "a-design.md", "plan": "a.md", "more": ["a-more.md"],
                "pulls": [("touched code", "PR #7 · 2026-12-30", "on 3 documents", "Both nodes"),
                          ("docs only", "PR #8 · 2026-12-30", "One node")]},
               {"stem": "b", "state": "no status declared", "note": "git shows no commit of these documents whose subject ends in (#N)",
                "spec": "b-design.md", "plan": "no plan", "more": [], "pulls": []}])
    first, second = _w5_card_records()
    case("explain wave 5 Task 2: a goals page is read as one entry for each card, in the page's order, a card inside another and a "
         "second card of one node each on its own, with every row of the card as it is shown",
         lambda: [w5_cards(generator.render_cards(first)), w5_cards(generator.render_cards(second))],
         [[welcome, card("inner", **{"a name only": True})], [site, site]])

    nodes, cards = ["welcome", "site"], [card("welcome"), card("site")]
    page, other = "tree/docs/explainers/goals.html", "tree/docs/explainers/other.html"
    states = ("no page root", "an empty page root", "an earlier page alone", "a full page root", "a full page root and an earlier page")
    absent, _, alone, full, again = states

    def ran(earlier=False, **how):
        """One good run of the generator, as `w5_page_run` gives it."""
        return {**_w4_ran(f"wrote {page}"), "page": page, "at": 5, "before": ("0", 1) if earlier else None, "after": ("1", 9),
                "cards": cards, "boxes": 1, **how}
    bare = {"nodes": nodes, "runs": {s: ran(s in (alone, again)) for s in states}}
    small = {"nodes": nodes, "runs": {s: bare["runs"][s] for s in (full, again)}, "data": W5_MIN_DATA, "bare": cards}

    def but(good, state, **how):
        return {**good, "runs": {**good["runs"], state: {**good["runs"][state], **how}}}

    def left_out(good, state):
        return {**good, "runs": {s: r for s, r in good["runs"].items() if s != state}}

    def page_faults(good, state):
        """Each clause on a page that was built, broken alone in the run `state`."""
        return [(f"{state}: {words}", but(good, state, **how)) for words, how in (
            ("rc 1", {"rc": 1}), ("no page", {"page": None, "after": None}), (f"it wrote {other}, not {page}", {"page": other}),
            ("this run did not write the page", {"after": ("1", 4)}), ("no card for site", {"cards": cards[:1]}),
            ("2 cards for site", {"cards": [*cards, cards[1]]}), ("a card for no node: goal-more", {"cards": [*cards, card("more")]}),
            ("the card of site is named welcome", {"cards": [cards[0], {**cards[1], "name": "welcome"}]}),
            ("wrote under the home folder: goals.html", {"home": ["goals.html"]}), ("2 question boxes", {"boxes": 2}),
            ("0 question boxes", {"boxes": 0}), ("asked `gh pr view`", {"calls": ["pr view"]}))]
    case("explain wave 5 Task 2: w5-plain-builds is NOT MET, naming the run and the clause, for each thing that can be wrong with one "
         "page, for an earlier page where none was to be and none where one was, for a run left out, and for no node read",
         lambda: _told_why(w5_plain_rule, bare, [
             *page_faults(bare, absent), *page_faults(bare, again), (f"{absent}: an earlier page was there", but(bare, absent, before=("0", 1))),
             (f"{alone}: no earlier page was there", but(bare, alone, before=None)),
             *((f"{s}: not run", left_out(bare, s)) for s in states), ("no node was read", {**bare, "nodes": []})]), (True, []))
    case("explain wave 5 Task 2: w5-smallest-data-file is NOT MET, naming the clause, for each thing that can be wrong with one page, for "
         "a run left out, for one card that is not the bare one's, for no bare card, and for a world without the data file",
         lambda: _told_why(w5_small_rule, small, [
             *page_faults(small, full), *page_faults(small, again), *((f"{s}: not run", left_out(small, s)) for s in (full, again)),
             (f"{again}: not the cards built with no data file: goal-site",
              but(small, again, cards=[cards[0], {**cards[1], "was": ["web"]}])),
             (f"{full}: not the cards built with no data file", {**small, "bare": []}),
             ("no data file in the world", {**small, "data": ""})]), (True, []))

    at_home, piece = "/".join(("world/home", "explainers/goals.html")), "explainers/goals.fragment.html"
    printed = {"folder": "/w", "set": _w4_ran(f"/w/{page}\n"), "unset": _w4_ran(f"/w/{at_home}\n"),
               "plain": ran(page=at_home, home=[piece, "explainers/goals.html"])}

    def told(run, **how):
        return {**printed, run: {**printed[run], **how}}
    case("explain wave 5 Task 2: w5-print-out is NOT MET, naming the path, for another path printed with the variable set or unset, a run "
         "that only prints and yet writes, a plain run that writes another file than the printed one or one more, and an earlier page",
         lambda: _told_why(w5_print_out_rule, printed, [
             (f"the variable set: printed `/w/{other}`, not `/w/{page}`", told("set", out=f"/w/{other}")),
             (f"the variable unset: printed `/w/{page}`, not `/w/{at_home}`", told("unset", out=f"/w/{page}")),
             ("the variable set: rc 1", told("set", rc=1)), ("the variable unset: rc 2", told("unset", rc=2)),
             ("the variable set: wrote docs/x", told("set", wrote=["docs/x"])),
             ("the variable unset: wrote under the home folder: y", told("unset", home=["y"])),
             ("the plain run: rc 1", told("plain", rc=1)), (f"the plain run: it wrote {page}, not {at_home}", told("plain", page=page)),
             ("the plain run: one more file: explainers/z.html", told("plain", home=[piece, "explainers/goals.html", "explainers/z.html"])),
             ("the plain run: one more file: docs/z.html", told("plain", wrote=["docs/z.html"])),
             (f"the plain run: no new {piece}", told("plain", home=["explainers/goals.html"])),
             ("the plain run: this run did not write the page", told("plain", after=("1", 4)))]), (True, []))

    def cut(name, ran, keys):
        """`(the words to be told, the run `ran` without the field)` for each of `keys`."""
        return [(f"{name}: not read: {k}", {x: v for x, v in ran.items() if x != k}) for k in keys]

    printing = ("home", "wrote", "calls")
    building = (*printing, "page", "before")
    case("explain wave 5 Task 2: each of the three goals rules is NOT MET, naming the run and the field, for a run without one of the "
         "fields that say what it wrote, what it asked `gh` for, and which page was there",
         lambda: [*(_told_why(rule, good, [(w, {**good, "runs": {**good["runs"], s: r}})
                                           for s in good["runs"] for w, r in cut(s, good["runs"][s], building)])
                    for rule, good in ((w5_plain_rule, bare), (w5_small_rule, small))),
                  _told_why(w5_print_out_rule, printed, [
                      *((w, {**printed, at: r}) for at in ("set", "unset")
                        for w, r in cut(f"the variable {at}", printed[at], printing)),
                      *((w, {**printed, "plain": r}) for w, r in cut("the plain run", printed["plain"], building))])],
         [(True, [])] * 3)

    def shown(nodes=3, bare=1, documents=2, spines=1, hidden=1, more=""):
        """The words of a goals page with these counts, as the generator puts them, and `more` at the end."""
        return (f"One card per node of docs/features.md, laid out as the tree — {nodes} nodes, {bare} of them a name only (one line: no "
                f"document, ADR or request), {documents} documents, {spines} with a milestone spine. {hidden} more under "
                f"docs/superpowers/specs and /plans declare no anchor and are not shown. Requests: docs/goal-threads.md, rows: "
                f"docs/backlog-page.json, decisions: docs/adr/ {more}")
    read, odd, none = "docs/superpowers/specs/a.md", "docs/superpowers/plans/b.md", "docs/superpowers/plans/c.md"
    three = [card("welcome"), card("site", **{"a name only": True}), card("inner", milestones=[("M1", "first", "done")])]
    good = ran(cards=three, words=shown(), unread=[odd])
    worded = {"nodes": ["welcome", "site", "inner"], "runs": {"one": good}, "records": ["0007-a-record.md"], "documents": [read, "docs/x.md"],
              "others": [odd, none]}

    def page_of(**how):
        return {**worded, "runs": {"one": {**good, **how}}}
    case("explain wave 5 Task 3: w5-page-words is NOT MET, naming the word or the count, for a count of files, a count that is not the "
         "world's or cannot be read, a record with no file, the promise of a check, and a listed header that is read",
         lambda: _told_why(w5_words_rule, worded, [
             ("one: a count of files: 716 files", page_of(words=shown(more="716 files named by round"))),
             ("one: a count of files: 12 files", page_of(words=shown(more="12 files"))),
             ("one: 4 nodes, not 3", page_of(words=shown(nodes=4))), ("one: 2 a name only, not 1", page_of(words=shown(bare=2))),
             ("one: 1 documents, not 2", page_of(words=shown(documents=1))), ("one: 0 with a spine, not 1", page_of(words=shown(spines=0))),
             ("one: 2 with no anchor, not 1", page_of(words=shown(hidden=2))), ("one: 9 documents, not 2", page_of(words=shown(more="9 documents, 1 with a milestone spine"))),
             ("one: 1 with no anchor, not 2", page_of(unread=[])),
             *((f"one: no count: {what}", page_of(words="A page with no count")) for what in W5_COUNTS),
             ("one: no such record: ADR-0016", page_of(words=shown(more="(ADR-0016)"))),
             ("one: no such record: docs/adr/0010-documents.md", page_of(words=shown(more="docs/adr/0010-documents.md"))),
             ("one: no such record: docs/adr/0007-other.md", page_of(words=shown(more="docs/adr/0007-other.md"))),
             ("one: Enforced by", page_of(words=shown(more="Enforced by scripts/check-anchors.py"))),
             (f"one: under `Header not read`, and read: {read}", page_of(unread=[odd, read])),
             ("one: rc 1", page_of(rc=1)), ("no page was read", {**worded, "runs": {}})]), (True, []))
    case("explain wave 5 Task 3: w5-page-words is MET, with its counts, for a page that names a record the world holds, by its number or "
         "its path",
         lambda: [w5_words_rule(page_of(words=shown(more="ADR-0007"))),
                  w5_words_rule(page_of(words=shown(more="docs/adr/0007-a-record.md.")))],
         [(True, "1 pages: 3 nodes, 1 a name only, 2 documents, 1 with a spine, 1 with no anchor, as counted in the world; no file "
                 "count, no record without a file, no promise of a check")] * 2)
    case("explain wave 5 Task 3: the number of documents is read in the footer's sentence alone: how many documents a pull request is "
         "on is no count of them",
         lambda: [w5_words_rule(page_of(words=shown(more="touched code PR #7 · 2026-12-30 on 5 documents Both nodes")))[0],
                  _told_why(w5_words_rule, page_of(words=shown(more="docs only PR #8 · 2026-12-31 on 12 documents One node")), [
                      ("one: 3 documents, not 2", page_of(words=shown(documents=3, more="docs only PR #8 · 2026-12-31 on 2 documents One node")))])],
         [True, (True, [])])
    case("explain wave 5 Task 3: w5-page-words is NOT MET, naming the field, for a page or a world one of whose fields was not read",
         lambda: _told_why(w5_words_rule, worded, [
             *((w, {**worded, "runs": {"one": r}}) for w, r in cut("one", good, (*building, "cards", "words", "unread"))),
             *cut("the world", worded, ("nodes", "documents", "others", "records"))]), (True, []))
    plain = ("<title>T</title><style>.a{x:716 files}</style><p>12 <b>of</b>\n  nodes</p><script>var y='ADR-0016'</script>"
             "<section class=\"band\"><h2 class=\"blab\">Other</h2><a>z.md</a></section>")
    case("explain wave 5 Task 3: the words of a page are those a reader sees, one blank between two, and its list of headers not read is the "
         "paths under that heading alone",
         lambda: [w5_page_words(plain), w5_page_words(plain + generator.unread_html([read, odd]))],
         [{"words": "T 12 of nodes Other z.md", "unread": []},
          {"words": f"T 12 of nodes Other z.md Header not read {read} {odd}", "unread": [read, odd]}])

    def counted(first, second):
        """What two worlds with these files are counted to hold."""
        with tempfile.TemporaryDirectory(prefix="w5-world-") as td:
            one, two = Path(td, "one"), Path(td, "two")
            for tree, files in ((one, first), (two, second)):
                for rel, text in files.items():
                    (tree / rel).parent.mkdir(parents=True, exist_ok=True)
                    (tree / rel).write_text(text, encoding="utf-8")
            return [w5_world_counts(one), w5_world_counts(two)]
    header, loose = "# A\n\n> **Anchor:** `one` — **ADR:** none\n", "# A\n\n> **Anchor:** one — **ADR:** none\n"
    case("explain wave 5 Task 3: a world is counted from its files: its nodes, its records, and its specs and plans, those with a right "
         "header apart from the rest",
         lambda: counted({FEATURES: "### one\nstate: built\n", read: header, odd: loose, none: "# A\n" * 12 + header,
                          "docs/superpowers/c.md": header, "docs/adr/0001-a.md": header, "docs/adr/notes.md": ""},
                         {FEATURES: "### one\nstate: built\n### two\nstate: built\n", odd: header}),
         [{"nodes": ["one"], "records": ["0001-a.md"], "documents": [read], "others": [odd, none]},
          {"nodes": ["one", "two"], "records": [], "documents": [odd], "others": []}])

    def real():
        """The four targets, each in worlds of its own; then what is read of a run that builds the page, and of one that
        only prints its path. To fill a page root, the three other generators only write a
        short text here, for speed: step W5-2 of ci.yml runs them as they are."""
        with tempfile.TemporaryDirectory(prefix="w5-goals-") as td:
            d = Path(td).resolve()
            src = _map_files(d / "src")
            first = "from __future__ import annotations\n"
            for script, slug in ((FEATURES_GEN, FEATURES_SLUG), (GENERATOR, PAGE_SLUG), (GOAL_TREE, GOAL_TREE_SLUG)):
                head, tail = _read(src / script).split("\n" + first, 1)
                (src / script).write_text(f"{head}\n{first}if __name__ == '__main__':\n    import os, pathlib\n"
                                          f"    pathlib.Path(os.environ['EXPLAINER_SERVE_ROOT'], '{slug}.html').write_text('a page')\n"
                                          f"    raise SystemExit(print('a short text'))\n{tail}", encoding="utf-8")
            ctx = Ctx(_commit(src), d)
            judged = [(t.id, *t.rule(t.fetch(ctx))) for t in WAVES[5].targets if t.id in (
                "w5-plain-builds", "w5-smallest-data-file", "w5-print-out", "w5-page-words")]
            seen = [w5_page_run(wave5_world(ctx, "one", data="min", root="empty"), ["scripts/gen-goals-page.py"]),
                    w5_page_run(wave5_world(ctx, "two"), ["scripts/gen-goals-page.py", "--print-out"], root=None)]
            return judged, [(r["rc"], r["page"], [c["name"] for c in r["cards"]], r["boxes"], r["home"], r["before"]) for r in seen]
    four = tree_nodes(_read(REPO / FEATURES_TEMPLATE))
    case("explain wave 5 Task 2: in new projects the plain command builds the page in the page root from each start, with the smallest data "
         "file too, and `--print-out` names the file it then writes; a run that builds no page is read as no page, no card and no box",
         real, ([("w5-plain-builds", True, f"5 runs: rc 0, {page} written, one card for each of 4 nodes, one question box"),
                 ("w5-smallest-data-file", True, "2 runs with the smallest data file: the same 4 cards as with none"),
                 ("w5-print-out", True, f"{page} with the variable set; {at_home} with it unset, and the plain run wrote it"),
                 ("w5-page-words", True, "5 pages: 4 nodes, 3 a name only, 0 documents, 0 with a spine, 0 with no anchor, as counted "
                                         "in the world; no file count, no record without a file, no promise of a check")],
                [(0, page, four, 1, [], None), (0, None, [], 0, [], None)]))


def _standin_told(names, missing=(), extra="", why="no such file here", count=None, total=None):
    """A stand-in suite's output: its cases that ran, those NOT RUN, `extra`, the count line and the total; `count` and
    `total` stand in for the last two."""
    n = len(set(names))
    return ("".join(f"  ok     {n}\n" for n in names) + "".join(f"NOT RUN: {n} — {why}\n" for n in missing) + extra
            + ((f"{len(missing)} cases NOT RUN\n" if missing else "") if count is None else count)
            + (f"{n}/{n} passed\n" if total is None else total))


def _w3_checker_cases(case):
    """Explain wave 3's checkers plan, Task 1 (S1-S16): the rules of C1 to C4 over stand-in observations, then the
    fetches whose subject is a repository, over a small one built here."""
    checker, anchors = W3_CHECKERS

    def named(rule, good, broken: dict):
        """(the verdict on `good`, the names in `broken` the rule calls MET or refuses without saying the words given):
        (True, []) is a rule that reads each one and says which."""
        wrong = []
        for name, (obs, words) in broken.items():
            met, text = rule(obs)
            if met or words not in text:
                wrong.append((name, met, text[:120]))
        return rule(good)[0], wrong
    CLEAN = (True, [])

    # ---- C1
    four = _read(REPO / FEATURES_TEMPLATE)
    five = four + W3_ONE_NODE_MORE
    case("explain wave 3 C1: the instrument counts a feature tree's nodes itself: 4 in the shipped template, its trunk "
         "with them, and 5 with one node more", lambda: (len(tree_nodes(four)), len(tree_nodes(five))), (4, 5))

    def ran(n, text, rc=0, line="feature map: {} nodes (3 built); no goal tree is kept here\n"):
        return {"rc": rc, "out": line.format(n), "tree": text}
    good = [ran(4, four), ran(5, five)]
    case("explain wave 3 C1: w3-no-goal-tree is MET when both runs exit 0 with one summary line that counts the tree's nodes "
         "and says `no goal tree`, and NOT MET, naming it, on exit 2, no summary line, two of them, 14 nodes for 4, the "
         "words absent, a second count that did not grow, or one run for two",
         lambda: named(w3_no_goal_tree_rule, good, {
             "exit 2": ([ran(4, four, rc=2), good[1]], "run 1: rc 2"),
             "no line": ([ran(4, four, line="{} nodes; no goal tree\n"), good[1]], "run 1: 0 lines begin"),
             "two lines": ([{**good[0], "out": good[0]["out"] * 2}, good[1]], "run 1: 2 lines begin"),
             "14 for 4": ([ran(14, four), good[1]], "run 1: it counts 14 nodes, the tree has 4"),
             "words absent": ([ran(4, four, line="feature map: {} nodes\n"), good[1]], "run 1: it does not say"),
             "second count 4": ([good[0], ran(4, five)], "run 2: it counts 4 nodes, the tree has 5"),
             "the tree did not grow": ([good[0], good[0]], "run 2: its tree has 4 nodes, not one more"),
             "one run": (good[:1], "1 runs, not 2")}), CLEAN)
    case("explain wave 3 C1: w3-no-goal-tree judges as many runs as it is told are wanted: one run is MET when one is wanted, "
         "and two are not; two are MET when two are wanted",
         lambda: (w3_no_goal_tree_rule(good[:1], wanted=1)[0], w3_no_goal_tree_rule(good, wanted=1)[0],
                  w3_no_goal_tree_rule(good, wanted=2)[0]), (True, False, True))

    crash = "Traceback (most recent call last):"
    case("explain wave 3 C1: w3-no-goal-tree is NOT MET, naming the run, when a run that exits 0 with its summary line prints "
         "a traceback too, at the line's start or set in",
         lambda: named(w3_no_goal_tree_rule, good, {
             "at the start": ([ran(4, four, line="feature map: {} nodes; no goal tree\n" + crash + "\n"), good[1]], "run 1: a traceback"),
             "set in": ([good[0], ran(5, five, line="    " + crash + "\nfeature map: {} nodes; no goal tree\n")], "run 2: a traceback")}),
         CLEAN)

    def seen(files):
        """What `checker_seen` answers in a tree holding `files`, or the NotRun it raises, and what it ran, where."""
        asked = []

        def run(world, tree, argv):
            asked.append((world, argv))
            return 0, "said"
        with tempfile.TemporaryDirectory(prefix="w3-seen-") as td:
            for rel, text in files.items():
                (Path(td) / rel).parent.mkdir(parents=True, exist_ok=True)
                (Path(td) / rel).write_text(text)
            got = attempt(lambda: checker_seen("the world", Path(td), run), "the checker: ")
        return (got.why if isinstance(got, Failed) else got), asked

    def refused_run():
        """The exit code and text of a checker that refuses, in a tree with no text."""
        with tempfile.TemporaryDirectory(prefix="w3-seen-") as td:
            (Path(td) / "t" / "docs").mkdir(parents=True)
            (Path(td) / "t" / FEATURES).write_text("")
            return checker_seen("another", Path(td) / "t", lambda w, t, argv: (2, f"{w}: refused"))
    case("explain wave 3 C1: the checker is seen in a tree with no goal-tree file, with its exit code, its output and the tree's "
         "own text; a tree that holds either file is NOT RUN, naming it",
         lambda: (seen({FEATURES: "# A tree"}), W3_THREADS in seen({FEATURES: "x", W3_THREADS: ""})[0],
                  W3_ANSWERS in seen({FEATURES: "x", W3_ANSWERS: ""})[0], seen({FEATURES: "x", W3_ANSWERS: ""})[1],
                  refused_run()),
         (({"rc": 0, "out": "said", "tree": "# A tree"}, [("the world", [checker])]), True, True, [],
          {"rc": 2, "out": "another: refused", "tree": ""}))

    # ---- C2
    def answer(s):
        """What the checker prints for a situation, in its own forms: its summary line, one fault line, or its refusal."""
        words = " · ".join(w for w in s.holds if w != _SUMMARY)
        return {0: "feature map: 4 nodes; {}\n", 1: "FAILED — 1 feature-map problem(s):\n  ✗ features.md:3: {} here\n",
                2: "CANNOT RUN — docs/{}. Treat this as NOT RUN.\n"}[s.rc].format(words)
    wanted = {n: (s.rc, answer(s)) for n, s in W3_SITUATIONS.items()}
    codes = {rc: [n for n, s in W3_SITUATIONS.items() if s.rc == rc] for rc in (0, 1, 2)}
    case("explain wave 3 C2: w3-checker-situations is MET when each of the 46 situations ended as its row wants, and the rows "
         "want what the spec's table says: which exit code, and which must not say `no goal tree`",
         lambda: (w3_situations_rule(wanted)[0], sorted(W3_SITUATIONS) == list(range(1, 47)), codes[0], codes[2],
                  [n for n, s in W3_SITUATIONS.items() if s.lacks]),
         (True, True, [1, 10, 19, 45, 46],
          [7, 8, 9, 13, 14, 15, 16, 17, 18, 20, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44], [10, 19, 46]))

    def broken_rows():
        """Every one-row break the rule does not answer by naming that row and no other."""
        wrong = []
        for n, s in W3_SITUATIONS.items():
            rc, out = wanted[n]
            tries = [(rc + 1, out), *((rc, out.replace(word, "")) for word in s.holds), *((rc, out + word) for word in s.lacks)]
            for i, one in enumerate(tries):
                met, text = w3_situations_rule({**wanted, n: one})
                if met or re.findall(r"\brow (\d+):", text) != [str(n)]:
                    wrong.append((n, i))
            if w3_situations_rule({k: v for k, v in wanted.items() if k != n})[0]:
                wrong.append((n, "not run"))
        return wrong
    case("explain wave 3 C2: w3-checker-situations is NOT MET, naming that row and no other, when any one row's exit code is one "
         "off, lacks a word it must hold, holds a word it must not, or was not run", broken_rows, [])

    def elsewhere(line):
        """The rows wanting exit 1 or 2 that the rule does not answer by naming them alone when their words stand only on
        `line`, below an answer that says something else."""
        wrong = []
        for n, s in W3_SITUATIONS.items():
            other = {1: "FAILED — 1 feature-map problem(s):\n  ✗ another\n", 2: "CANNOT RUN — another\n"}.get(s.rc)
            if other:
                met, text = w3_situations_rule({**wanted, n: (s.rc, other + line.format(" · ".join(s.holds)))})
                if met or re.findall(r"\brow (\d+):", text) != [str(n)]:
                    wrong.append(n)
        return wrong
    case("explain wave 3 C2: w3-checker-situations is NOT MET, naming that row and no other, when the word of a row "
         "stands only on a line that is not the checker's answer: a note, a crash's last line, the refusal of a row that wants a "
         "fault, or a line of its own beside a sound summary",
         lambda: (elsewhere("note — {}\n"), elsewhere("KeyError: '{}'\n"),
                  w3_situations_rule({**wanted, 3: (1, "CANNOT RUN — billing\n")})[0],
                  w3_situations_rule({**wanted, 38: (2, "  ✗ docs/backlog.md is missing\n")})[0],
                  w3_situations_rule({**wanted, 1: (0, f"feature map: 4 nodes\n{_NO_GOALS}\n")})),
         ([], [], False, False, (False, f"row 1: does not say `{_NO_GOALS}`")))
    case("explain wave 3 C2: w3-checker-situations is NOT MET, naming that row and no other, when a row that ended as wanted "
         "prints a traceback too, at the line's start or set in",
         lambda: [re.findall(r"\brow (\d+): a traceback", w3_situations_rule(
             {**wanted, n: (W3_SITUATIONS[n].rc, wanted[n][1] + at + crash + "\n")})[1]) for n, at in ((1, ""), (3, "  "), (38, "    "))],
         [["1"], ["3"], ["38"]])

    def put(situation):
        """The files of a small tree once `situation` is laid over a copy of it, or the NotRun that stops it."""
        with tempfile.TemporaryDirectory(prefix="w3-situation-") as td:
            base = Path(td) / "base"
            (base / "docs").mkdir(parents=True)
            (base / FEATURES).write_text("state: built\n")
            (base / BACKLOG).write_text("| 4 | x |\n")
            got = attempt(lambda: situation_tree(base, Path(td) / "t", situation))
            if isinstance(got, Failed):
                return got.why

            def held(tree):
                return {str(p.relative_to(tree)): p.read_bytes() if p.is_file() else None
                        for p in tree.rglob("*") if p.name != "docs"}
            now = held(got)
            situation_tree(got, Path(td) / "again", W3Situation({"docs/extra.md": "more"}, (), 0, ()))
            return now if held(got) == now else "the tree it copied was changed"
    plain = {FEATURES: b"state: built\n", BACKLOG: b"| 4 | x |\n"}
    case("explain wave 3 C2: a situation is laid over its own copy: a file, a folder in a file's place, bytes that are not "
         "text, one edit, a file taken away; the tree it is copied from stays as it was; an edit that changes nothing is NOT RUN",
         lambda: (put(W3Situation({}, (), 0, ())),
                  put(W3Situation({W3_THREADS: "a", W3_ANSWERS: None}, (BACKLOG, r"^\| 4 ", "| 4a "), 0, ())),
                  put(W3Situation({W3_THREADS: b"\xff"}, (FEATURES, None, None), 0, ())),
                  "changes nothing" in put(W3Situation({}, (FEATURES, "state: gone", "x"), 0, ()))),
         (plain, {**plain, BACKLOG: b"| 4a | x |\n", W3_THREADS: b"a", W3_ANSWERS: None},
          {BACKLOG: b"| 4 | x |\n", W3_THREADS: b"\xff"}, True))

    # ---- C3: a suite in the world
    kept = ("one", "two", "three — with a dash")
    lists = {anchors: {"written": 4, "not_run": ("reads — the real tree",), "must_run": kept}}
    empty = {anchors: {"written": 3, "not_run": (), "must_run": kept}}
    nested = ("reads", "reads — the real tree")      # one is the other's start, up to ` — `

    def in_world(rc=4, names=kept, missing=("reads — the real tree",), extra="", after=("a",), own=lists, **said):
        return {"lists": own, "obs": {"rc": rc, "out": _standin_told(names, missing, extra, **said),
                                      "before": ["a"], "after": list(after)}}
    world_rule = lambda o: w3_suite_world_rule(anchors, o["obs"], o["lists"])  # noqa: E731
    case("explain wave 3 C3: a suite in the world is MET on exit 4 with exactly its listed cases NOT RUN and every other run, and "
         "on exit 0 with an empty list, and NOT MET, naming it, on a NOT RUN name off its list, a listed name not printed, "
         "a case fewer than written, a [FAIL] line, a must-run name not run, exit 0 with a NOT RUN line, exit 4 with an "
         "empty list, a traceback, a file more or gone, or no list; one suite's list is not read for another; "
         "of two listed names that both open a line, the longer is the case",
         lambda: (w3_suite_world_rule(checker, in_world()["obs"], {**lists, checker: empty[anchors]})[0], world_rule(in_world(rc=0, missing=(), own=empty))[0], named(world_rule, in_world(), {
             "off the list": (in_world(missing=("reads — the real tree", "another")), "NOT RUN and not on its list: another"),
             "not printed": (in_world(missing=("another",)), "on its NOT-RUN list and not printed: reads — the real tree"),
             "one fewer": (in_world(own={anchors: {**lists[anchors], "written": 5}}), "3 ran and 1 NOT RUN, 5 written (the lists: W3_SUITE_LISTS in"),
             "a [FAIL]": (in_world(extra="  [FAIL] x: got 1 want 2\n"), "a failure line: [FAIL] x"),
             "must run": (in_world(names=("one", "two", "other")), "did not: three — with a dash (the lists: W3_SUITE_LISTS in"),
             "exit 0": (in_world(rc=0), "exit 0, not 4"),
             "exit 4": (in_world(missing=(), own=empty), "exit 4, not 0"),
             "traceback": (in_world(extra=crash + "\n"), "a traceback"),
             "a file more": (in_world(after=("a", "home/page.html")), "a file more: home/page.html"),
             "a file gone": (in_world(after=()), "a file gone: a"),
             "no list": (in_world(own={}), "no list is written for scripts/check-anchors.py")}),
             world_rule(in_world(missing=nested, own={anchors: {"written": 5, "not_run": nested, "must_run": kept}}))),
         (False, True, CLEAN, (True, "check-anchors.py: 3 ran, 2 NOT RUN, as written")))

    like = ("one", "two", "case 3/3 passed")
    case("explain wave 3 C3: a suite in the world is NOT MET, naming it, unless its last line is a total that reads n/n and n is "
         "the number of distinct cases that ran, those NOT RUN left out",
         lambda: named(world_rule, in_world(), {
             "a failure counted": (in_world(total="3/4 passed\n"), "its last line is `3/4 passed`, for 3 cases that ran"),
             "NOT RUN counted in": (in_world(total="4/4 self-test cases passed\n"), "its last line is `4/4 self-test cases passed`"),
             "one fewer": (in_world(total="2/2 passed\n"), "its last line is `2/2 passed`"),
             "no total": (in_world(total=""), "its last line is `1 cases NOT RUN`, for 3"),
             "on exit 0": (in_world(rc=0, missing=(), own=empty, total="3/4 passed\n"), "its last line is `3/4 passed`"),
             "no total, a case named like one": (in_world(rc=0, names=like, missing=(), own={
                 anchors: {**empty[anchors], "must_run": like}}, total=""), "its last line is `  ok     case 3/3 passed`, for 3")}), CLEAN)
    case("explain wave 3 C3: a suite in the world that exits 4 is NOT MET, naming it, unless exactly one `<k> cases NOT RUN` line "
         "says how many it named and each has a reason; one that exits 0 prints neither kind of line",
         lambda: named(world_rule, in_world(), {
             "no count": (in_world(count=""), "no `<k> cases NOT RUN` line, for 1 named"),
             "a wrong count": (in_world(count="2 cases NOT RUN\n"), "`2 cases NOT RUN`, for 1 named"),
             "two counts": (in_world(count="1 cases NOT RUN\n1 cases NOT RUN\n"), "`1 cases NOT RUN`, `1 cases NOT RUN`, for 1 named"),
             "no reason": (in_world(why=""), "NOT RUN with no reason: reads — the real tree"),
             "a count on exit 0": (in_world(rc=0, missing=(), own=empty, count="0 cases NOT RUN\n"), "`0 cases NOT RUN`, for 0 named"),
             "a count set in": (in_world(rc=0, missing=(), own=empty, count="  1 cases NOT RUN\n"), "`1 cases NOT RUN`, for 0 named"),
             "a name on exit 0": (in_world(rc=0, own=empty, count=""), "NOT RUN and not on its list: reads")}), CLEAN)
    case("explain wave 3 C3: a suite in the world is NOT MET, naming it, on a failure line in either form its sisters print and on a "
         "traceback, at the line's start or set in; a case whose name holds those words is no failure",
         lambda: (named(world_rule, in_world(), {
             "a cross": (in_world(extra="  ✗ y: got 1 want 2\n"), "a failure line: ✗ y"),
             "a cross on exit 0": (in_world(rc=0, missing=(), own=empty, extra="✗ z\n"), "a failure line: ✗ z"),
             "a traceback set in": (in_world(extra="    " + crash + "\n"), "a traceback"),
             "one of a group": (in_world(extra="  + Exception Group " + crash + "\n"), "a traceback")}),
             world_rule(in_world(rc=0, missing=(), names=("a [FAIL] line", "✗ and Traceback (most recent"), own={
                 anchors: {"written": 2, "not_run": (), "must_run": ("a [FAIL] line", "✗ and Traceback (most recent")}}))[0]),
         (CLEAN, True))
    twice = {anchors: {**lists[anchors], "must_run": (*kept, "two")}}
    case("explain wave 3 C3: a suite in the world is NOT MET, naming the case, when it prints one twice, as run and as NOT RUN "
         "too, or when its lists hold one twice",
         lambda: named(world_rule, in_world(), {
             "ran twice": (in_world(names=(*kept, "one")), "printed more than once: one"),
             "NOT RUN twice": (in_world(missing=("reads — the real tree",) * 2), "printed more than once: reads — the real tree"),
             "both kinds": (in_world(names=(*kept, "reads — the real tree")), "printed more than once: reads — the real tree"),
             "listed twice": (in_world(own=twice), "listed more than once: two")}), CLEAN)

    def suite_files(name):
        """`suite_seen` of a suite that leaves the file `name` in a folder of its world."""
        with tempfile.TemporaryDirectory(prefix="w3-suite-") as td:
            world, tree = types.SimpleNamespace(root=Path(td) / "world", hookdir=Path(td) / "world" / "hook"), Path(td) / "tree"
            (world.root / "left").mkdir(parents=True)
            tree.mkdir()
            (tree / "kept").write_text("x")

            def run(w, t, argv):
                (world.root / "left" / name).parent.mkdir(exist_ok=True)
                (world.root / "left" / name).write_text("x")
                return 0, " ".join(argv)
            got = suite_seen(world, tree, anchors, run)
        return got["rc"], got["out"], got["before"], got["after"]

    def left_in_tree():
        """`suite_seen` of another suite, one that fails and takes away a file of its own tree."""
        with tempfile.TemporaryDirectory(prefix="w3-suite-") as td:
            (Path(td) / "w").mkdir()
            (Path(td) / "t").mkdir()
            (Path(td) / "t" / "gone").write_text("x")
            got = suite_seen(types.SimpleNamespace(root=Path(td) / "w", hookdir=Path(td) / "w" / "h"), Path(td) / "t", checker,
                             lambda w, t, argv: ((t / "gone").unlink(), (1, argv[0]))[1])
        return got["rc"], got["out"], got["before"], got["after"]
    case("explain wave 3 C3: a suite is seen with the files of its world and its tree before and after it; what Python caches is "
         "set aside, a page left in the world is not, nor a file taken from the tree",
         lambda: (suite_files("__pycache__/x.pyc"), suite_files("page.html"), left_in_tree()),
         ((0, f"{anchors} --self-test", ["tree/kept"], ["tree/kept"]),
          (0, f"{anchors} --self-test", ["tree/kept"], ["tree/kept", "world/left/page.html"]),
          (1, checker, ["tree/gone"], [])))

    def maintenance_started():
        """Whether git starts maintenance after a commit: (the one `_commit` makes, the next one in that repository, one in
        a repository without `GIT_QUIET`), by git's own trace."""
        with tempfile.TemporaryDirectory(prefix="w3-maint-") as td:
            d, fg = Path(td).resolve(), _fixture_git()

            def traced(name, tree):
                subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--allow-empty",
                                "-m", "x"], cwd=tree, env=fg.env() | {"GIT_TRACE": str(d / name)}, check=True, capture_output=True)
                return told(name)

            def told(name):
                said = _read(d / name)
                return ("git commit" in said, "maintenance run" in said)
            tree, plain = _map_files(d / "tree"), d / "plain"
            plain.mkdir()
            subprocess.run(["git", "init", "-q"], cwd=plain, env=fg.env(), check=True, capture_output=True)
            _commit(tree, d / "first")
            return told("first"), traced("next", tree), traced("other", plain)
    case("explain wave 3 C3: git starts no maintenance in a built tree, neither after the commit that makes it nor after a later "
         "one, as it does in any other repository: its lock would come and go in the list of the tree's files",
         maintenance_started, ((True, False), (True, False), (True, True)))

    def copied_to_a_new_folder():
        """(exit code, output, whether the file is there) of the command a refusal prints for a project with no docs folder,
        run through the `sh` of a wave-3 world."""
        with tempfile.TemporaryDirectory(prefix="w3-mkdir-") as td:
            world, tree = wave3_world(Ctx(_commit(_map_files(Path(td) / "src")), Path(td)), "mkdir")
            docs = tree.parent / "new" / "docs"
            line = f"{shlex.join(['mkdir', '-p', str(docs)])} && {shlex.join(['cp', str(tree / BACKLOG), f'{docs}/'])}"
            rc, out = _child(world.bindir / "sh", ["-c", line], tree, world.env, 60, " in the wave-3 world")
            return rc, out, _read(docs / Path(BACKLOG).name) == _read(tree / BACKLOG) != ""
    case("explain wave 3 C3: in a wave-3 world `mkdir -p <new>/docs && cp <file> <new>/docs/` makes the folder and puts the file "
         "there, as the refusal's own command must when a project has no docs folder", copied_to_a_new_folder, (0, "", True))

    def in_a_real_world(stray):
        """The world rule's verdict on a stand-in suite of three cases, one NOT RUN, run in a wave-3 world built for it. It
        leaves an empty file in each place `stray` names under the world's folder."""
        with tempfile.TemporaryDirectory(prefix="w3-real-") as td:
            world, tree = wave3_world(Ctx(_commit(_map_files(Path(td) / "src")), Path(td)), "standin")
            left = [str(world.root / rel) for rel in stray]
            (tree / anchors).write_text("import pathlib\nfor p in %r:\n    pathlib.Path(p).write_text('')\nprint(%r)\nraise SystemExit(4)\n"
                                        % (left, _standin_told(kept, lists[anchors]["not_run"]).rstrip()))
            return w3_suite_world_rule(anchors, suite_seen(world, tree, anchors), lists)
    case("explain wave 3 C3: a suite that does as its list says is MET in a real wave-3 world, whose own audit log is set aside; a "
         "file it leaves beside that log is named, and so is one of the log's name in another folder",
         lambda: (in_a_real_world(()), in_a_real_world(("hook/left.txt",)), in_a_real_world(("tmp/audit.jsonl",))),
         ((True, "check-anchors.py: 3 ran, 1 NOT RUN, as written"), (False, "check-anchors.py: a file more: world/hook/left.txt"),
          (False, "check-anchors.py: a file more: world/tmp/audit.jsonl")))

    # ---- C3 (d), (f) and C4 (a): the same suite here
    many = [f"case {i}" for i in range(1, 39)]
    entries = [{"name": f"m{i}", "expect": f"case {i}" if i % 2 else [f"case {i}", "case 1"]} for i in range(1, 18)]

    def here(names=many, off=3, own=None, rc=0, entries=entries, extra=(), extra_line="", **said):
        """A run of `names`, the last `off` of them on the NOT-RUN list, the rest and `extra` on the must-run one."""
        own = own if own is not None else {anchors: {"written": len(names), "not_run": tuple(names[len(names) - off:]),
                                                     "must_run": (*names[:len(names) - off], *extra)}}
        return {"lists": own, "obs": {"rc": rc, "out": _standin_told(names, (), extra_line, **said), "entries": entries}}
    here_rule = lambda o: w3_suite_here_rule(anchors, o["obs"], o["lists"])  # noqa: E731
    case("explain wave 3 C3: a suite here is MET on exit 0 when its two lists hold each printed name once, at most one in ten "
         "NOT RUN in a world, with the base's cases and mutations and every `expect` printed, and NOT MET, naming it, on a "
         "name on neither list, a listed name not printed, a name on both, 4 of 38, or no list; the base's numbers are each "
         "suite's own",
         lambda: (w3_suite_here_rule(checker, here()["obs"], {checker: here()["lists"][anchors]})[1], named(here_rule, here(), {
             "on neither": ({**here([*many, "new one"]), "lists": here()["lists"]}, "printed and on neither list: new one"),
             "not printed": (here(extra=("old one",)), "on a list and not printed: old one (the lists: W3_SUITE_LISTS in"),
             "on both": (here(extra=("case 38",)), "listed more than once: case 38"),
             "4 of 38": (here(off=4), "4 of 38 NOT RUN, over one in ten"),
             "no list": (here(own={}), "no list is written for scripts/check-anchors.py"),
             "a NOT RUN here": (here(rc=4), "rc 4")})),
         ("check-features.py: 38 cases, 132 at the base commit; 17 mutations, 81 at the base commit", CLEAN))
    case("explain wave 3 C4: a suite here is NOT MET, naming it, with one case fewer than the base commit's, one mutation fewer, or "
         "a mutation whose `expect` no case prints, one name of a list included",
         lambda: named(here_rule, here(), {
             "a case fewer": (here(many[:-1]), "37 cases, 38 at the base commit"),
             "an entry fewer": (here(entries=entries[:-1]), "16 mutations, 17 at the base commit"),
             "a name no case prints": (here(entries=[*entries, {"expect": "gone"}]), "a mutation names a case not printed: gone"),
             "one of a list": (here(entries=[*entries, {"expect": ["case 1", "lost"]}]), "not printed: lost")}), CLEAN)

    one_off = {anchors: {**here()["lists"][anchors], "written": 39}}
    case("explain wave 3 C3: a suite here is NOT MET, naming it, when it prints another number of cases than is written, all "
         "else in order",
         lambda: (here_rule(here(own=one_off)), here_rule(here(own={anchors: {**one_off[anchors], "written": 38}}))[0]),
         ((False, "check-anchors.py: 38 cases printed, 39 written (the lists: W3_SUITE_LISTS in scripts/check-explain-waves.py)"), True))
    case("explain wave 3 C3: a suite here is NOT MET, naming it, on a total that is not n/n for the cases it ran, a NOT RUN line "
         "or count, a failure line in either form, or a traceback set in",
         lambda: named(here_rule, here(), {
             "37 of 38": (here(total="37/38 passed\n"), "its last line is `37/38 passed`, for 38 cases that ran"),
             "another total": (here(total="39/39 passed\n"), "its last line is `39/39 passed`"),
             "no total, a case named like one": (here([*many[:-1], "case 38/38 passed"], total=""),
                                                 "its last line is `  ok     case 38/38 passed`, for 38"),
             "no total, a note that ends like one": (here(total="note: 38/38 passed\n"), "its last line is `note: 38/38 passed`"),
             "NOT RUN": (here(extra_line="NOT RUN: case 9 — gone\n"), "NOT RUN here: case 9"),
             "a count": (here(count="1 cases NOT RUN\n"), "`1 cases NOT RUN`, for 0 named"),
             "[FAIL]": (here(extra_line="  [FAIL] case 4: got 1 want 2\n"), "a failure line: [FAIL] case 4"),
             "a cross": (here(extra_line="  ✗ case 5\n"), "a failure line: ✗ case 5"),
             "a traceback": (here(extra_line="  " + crash + "\n"), "a traceback")}), CLEAN)
    padded = [*many[:36], "case 1", "case 2"]
    case("explain wave 3 C3: a suite here that prints a case twice, or whose lists hold one twice, is NOT MET, naming the case, and "
         "a repeated name does not count toward the base's number",
         lambda: named(here_rule, here(), {
             "printed": (here([*many, "case 7"], own=here()["lists"]), "printed more than once: case 7"),
             "listed": (here(extra=("case 3",)), "listed more than once: case 3"),
             "counted": (here(padded, off=0), "36 cases, 38 at the base commit")}), CLEAN)

    # ---- C4 (c): the goal-tree step
    ci = f"    steps:\n      - name: x\n        run: {W3_3}\n"
    states = {(): (0, "feature map: 4 nodes"), (W3_THREADS,): (2, f"CANNOT RUN — {W3_THREADS}"),
              (W3_ANSWERS,): (2, f"CANNOT RUN — {W3_ANSWERS}"),
              (W3_THREADS, W3_ANSWERS): (2, f"CANNOT RUN — {W3_THREADS}, {W3_ANSWERS}")}
    stepped = lambda workflow=ci, **kw: {"workflow": workflow, "runs": {**states, **kw.get("runs", {})}}  # noqa: E731
    case("explain wave 3 C4: w3-goal-tree-step is MET when a step runs W3-3 and it exits 0 with both files and 2 naming each "
         "file that is gone, and NOT MET, naming it, on exit 0 with one gone, on both gone and one named, on a failure with "
         "both there, on a state not run, or with no such step",
         lambda: named(w3_goal_tree_step_rule, stepped(), {
             "threads gone, exit 0": (stepped(runs={(W3_THREADS,): (0, W3_THREADS)}), f"without {W3_THREADS}: rc 0"),
             "answers gone, exit 0": (stepped(runs={(W3_ANSWERS,): (0, W3_ANSWERS)}), f"without {W3_ANSWERS}: rc 0"),
             "one named": (stepped(runs={(W3_THREADS, W3_ANSWERS): (2, f"CANNOT RUN — {W3_THREADS}")}), f"does not name {W3_ANSWERS}"),
             "the other named": (stepped(runs={(W3_THREADS, W3_ANSWERS): (2, f"CANNOT RUN — {W3_ANSWERS}")}), f"does not name {W3_THREADS}"),
             "fails with both": (stepped(runs={(): (1, "FAILED — 1 problem")}), "with both files: rc 1"),
             "not run": ({"workflow": ci, "runs": {k: v for k, v in states.items() if len(k) < 2}},
                         f"without {W3_THREADS} and {W3_ANSWERS}: not run"),
             "no step": (stepped(workflow=ci.replace(" --goal-tree", "")), "no step runs `python3 scripts/check-features.py --goal-tree`")}),
         CLEAN)

    case("explain wave 3 C4: w3-goal-tree-step is NOT MET, naming the key, when the step that runs W3-3 is excused by `if` or by "
         "`continue-on-error`, and MET when another step is",
         lambda: named(w3_goal_tree_step_rule, stepped(ci + "      - if: always()\n        run: x\n"), {
             "if": (stepped(ci + "        if: false\n"), "its step holds `if`"),
             "continue-on-error": (stepped(ci + "        continue-on-error: true\n"), "its step holds `continue-on-error`")}), CLEAN)
    case("explain wave 3 C4: w3-goal-tree-step is NOT MET, naming the state, when the command without a file exits another code than "
         "2, crashes, or names a missing file on no refusal line of its own or on two; and when it crashes with both files there",
         lambda: named(w3_goal_tree_step_rule, stepped(), {
             "exit 1": (stepped(runs={(W3_THREADS,): (1, f"CANNOT RUN — {W3_THREADS}")}), f"without {W3_THREADS}: rc 1"),
             "a crash": (stepped(runs={(W3_ANSWERS,): (1, f"{crash}\nFileNotFoundError: {W3_ANSWERS}")}), f"without {W3_ANSWERS}: rc 1"),
             "a crash, exit 2": (stepped(runs={(W3_ANSWERS,): (2, f"  {crash}\nCANNOT RUN — {W3_ANSWERS}")}), f"without {W3_ANSWERS}: a traceback"),
             "a crash with both": (stepped(runs={(): (0, f"feature map: 4 nodes\n  {crash}")}), "with both files: a traceback"),
             "no refusal": (stepped(runs={(W3_THREADS,): (2, f"note — {W3_THREADS}")}), f"does not name {W3_THREADS}"),
             "two lines": (stepped(runs={(W3_THREADS, W3_ANSWERS): (2, f"CANNOT RUN — {W3_THREADS}\nCANNOT RUN — {W3_ANSWERS}")}),
                           f"does not name {W3_ANSWERS}")}), CLEAN)

    # ---- the repository the fetches read
    fg = _fixture_git()
    with tempfile.TemporaryDirectory(prefix="w3-checkers-") as td:
        top = Path(td).resolve()
        repo, lists_at = top / "src", top / "src" / "scripts" / "mutations"
        read = (*WAVE3_BASE_COUNTS, W3_INSTRUMENT, *W3_CHECKERS)
        cuts = {"L": (checker,), "N": W3_CHECKERS}
        grown = {W3_INSTRUMENT: [f"explain wave 3 {k}: a rule" for k in
                                 ("P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "C1", "C2", "C3", "C4")],
                 checker: ["explain wave 3 cut L: x", "explain wave 3 cut N: y"], anchors: ["explain wave 3 cut N: z"]}

        def write(more: dict):
            """Each script's list: one old entry, then those `more` gives it; the pin file agrees."""
            for rel in read:
                (lists_at / f"{Path(rel).stem}.json").write_text(
                    json.dumps([{"expect": e} for e in ("an old case", *more.get(rel, ()))]))
            pins = {rel: 1 + len(more.get(rel, ())) for rel in read}
            (lists_at / "expected_mutations.py").write_text(f"EXPECTED_MUTATIONS = {pins!r}")

        def committed() -> str:
            _commit(repo)
            return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, env=fg.env(), capture_output=True, text=True,
                                  check=True).stdout.strip()
        lists_at.mkdir(parents=True)
        for rel, text in {**{rel: "x = 1\n" for rel in read}, W3_THREADS: "threads\n", W3_ANSWERS: "answers\n",
                          ".github/workflows/ci.yml": ci}.items():
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            (repo / rel).write_text(text)
        write({})
        first = committed()
        between = {anchors: ["explain wave 3 cut N: merged before this build"]}
        write(between)
        second = committed()
        write({**grown, anchors: between[anchors] + grown[anchors]})
        committed()
        runs: list = []

        def run(tree, argv, **kw):
            """The stand-in runner: each suite prints the names its list holds; `silent` ones do not finish."""
            runs.append(argv[0])
            return 0, _standin_told(["an old case", *between.get(argv[0], ()), *grown.get(argv[0], ())])

        def silent(tree, argv, **kw):
            if argv[0] == anchors:
                raise NotRun("it did not finish")
            return run(tree, argv, **kw)

        def blank(tree, argv, **kw):
            return (0, " \n") if argv[0] == checker else run(tree, argv, **kw)

        def scratch() -> Ctx:
            return Ctx(repo, Path(tempfile.mkdtemp(prefix="ctx", dir=top)))

        def fetched(runner=run, bases=(first, second)):
            return fetch_w3_mutations(scratch(), cuts=cuts, bases=bases, run=runner)
        whole = attempt(fetched, "the small repository: ")
        case("explain wave 3 C3: w3-mutations-grew reads both checkers when a cut names them: their lists, counts and passed "
             "names, and it is MET over them; with one checker's suite not finished, or one that left no output, it is NOT RUN, "
             "naming that checker; a checker with no mutation for its cut is NOT MET, naming both",
             lambda: ([(need(whole)["counts"][r], sorted(whole["ok"][r])) for r in W3_CHECKERS],
                      w3_mutations_rule(whole, cuts),
                      "cut N, check-anchors.py: no new mutation" in w3_mutations_rule(
                          {**whole, "new": {**whole["new"], anchors: []}}, {"N": (anchors,)})[1], [(type(e).__name__, anchors in str(e), checker in str(e)) for e in (
                          _raised_by(lambda: fetched(silent)), _raised_by(lambda: fetched(blank)))]),
             ([((1, 3), ["an old case", "explain wave 3 cut L: x", "explain wave 3 cut N: y"]),
               ((2, 3), ["an old case", "explain wave 3 cut N: merged before this build", "explain wave 3 cut N: z"])],
              (True, "each cut added a mutation to each script it edits; every pin agrees"), True,
              [("NotRun", True, False), ("NotRun", False, True)]))
        case("explain wave 3 C3: a checker's mutation newer than wave 3's base and older than the checkers' is not counted as new; "
             "read from the first base it is",
             lambda: (need(whole)["new"][anchors], need(attempt(lambda: fetched(bases=(first, first))))["new"][anchors]),
             ([[e] for e in grown[anchors]], [[e] for e in between[anchors] + grown[anchors]]))
        absent = ("0" * 40, "1" * 40)
        case("explain wave 3 C3: w3-mutations-grew asks for both base commits: with either one absent from the history it is NOT RUN "
             "naming that one, and with both it goes on",
             lambda: [absent[0][:9] in str(_raised_by(lambda: fetched(bases=(absent[0], second)))),
                      absent[1][:9] in str(_raised_by(lambda: fetched(bases=(first, absent[1])))),
                      isinstance(whole, dict)], [True, True, True])

        def shared():
            runs.clear()
            ctx = scratch()
            fetch_w3_mutations(ctx, cuts=cuts, bases=(first, second), run=run)
            got = [fetch_w3_suite_here("scripts/check-anchors.py", ctx, run),
                   fetch_w3_suite_here("scripts/check-features.py", ctx, run),
                   fetch_w3_suite_here("scripts/gen-features-page.py", ctx, run)]
            return (sorted(runs), [(o["rc"], len(o["entries"])) for o in got],
                    checker in str(_raised_by(lambda: fetch_w3_suite_here(checker, scratch(), blank))))
        case("explain wave 3 C3: w3-mutations-grew and the three suite-here targets of one run share each suite's one run; a suite "
             "here that left no output is NOT RUN, naming it",
             shared, (sorted((*WAVE3_BASE_COUNTS, *W3_CHECKERS)), [(0, 3), (0, 3), (0, 1)], True))

        def goal_step():
            ctx, other, seen = scratch(), scratch(), []
            here_copy = here_tree(ctx)
            assert here_tree(other) != here_copy, "two runs share one copy"

            def record(tree, argv, **kw):
                seen.append((argv, tree == here_copy, sorted(p.name for p in tree.iterdir() if p.is_dir() and p.name != ".git"),
                             [_read(tree / rel) for rel in (W3_THREADS, W3_ANSWERS)]))
                return 0, "x"
            obs = fetch_w3_goal_tree_step(ctx, record)
            (repo / W3_ANSWERS).rename(top / "answers")
            try:
                lost = str(_raised_by(lambda: fetch_w3_goal_tree_step(scratch(), run)))
            finally:
                (top / "answers").rename(repo / W3_ANSWERS)
            return seen, list(obs["runs"]), obs["workflow"] == ci, W3_ANSWERS in lost, [_read(here_copy / r) for r in (W3_THREADS, W3_ANSWERS)]
        argv = ["scripts/check-features.py", "--goal-tree"]
        case("explain wave 3 C4: the goal-tree step runs in its own copy of docs and scripts, in four states: both files, each one "
             "gone, both gone; the copy the other targets share keeps both files; a repository without one of them is NOT RUN, "
             "naming it", goal_step,
             ([(argv, False, ["docs", "scripts"], files) for files in
               (["threads\n", "answers\n"], ["", "answers\n"], ["threads\n", ""], ["", ""])],
              [(), (W3_THREADS,), (W3_ANSWERS,), (W3_THREADS, W3_ANSWERS)], True, True, ["threads\n", "answers\n"]))


def _standin_w3_gen(extra="", refusal="", first=lambda html: html, answers=None):
    """A case's stand-in for `w3_child`: the features page of the tree's own nodes and rows, the backlog page, and with
    no feature tree the refusal and its copy command. `extra` is added to each features page, `refusal` to the refusal;
    `first` changes the features page of a page root that has none, and no later one. The tree checker counts the tree's
    nodes and says there is no goal tree, and a `--self-test` prints what the suite's written lists hold; `answers` gives
    another (exit code, output) for the arguments it names."""
    def gen(world, tree, argv):
        if " ".join(argv) in (answers or {}):
            return answers[" ".join(argv)]
        if argv[1:] == ["--self-test"]:
            own = W3_SUITE_LISTS[argv[0]]
            return 4 if own["not_run"] else 0, _standin_told(own["must_run"], own["not_run"])
        if argv == ["scripts/check-features.py"]:
            return 0, f"feature map: {len(tree_nodes(_read(tree / FEATURES)))} nodes, no goal tree\n"
        root = tree / PAGE_ROOT
        root.mkdir(parents=True, exist_ok=True)
        backlog = _read(tree / BACKLOG)
        if argv[0] == GENERATOR:
            (root / f"{PAGE_SLUG}.html").write_text("".join(f'<p id="i{n}">{n}</p>' for n in open_rows(backlog)))
            return 0, f"wrote {root / PAGE_SLUG}.html"
        if not (tree / FEATURES).is_file():
            return 2, f"CANNOT RUN — {tree / FEATURES} is missing.\n{w3_copy_want(tree)}\n{refusal}"
        text = _read(tree / FEATURES)
        nodes, due = tree_nodes(text), due_rows(text, backlog)
        views = W3_VIEWS if len(argv) > 1 else [v for v in W3_VIEWS if (root / f"{v}.html").is_file()]
        under = [[(n, t.partition(" · ")[2]) for at, n, t in due if at == f"goal-{node}"] for node in nodes]
        at = Path(argv[2]) if len(argv) > 1 else root / f"{FEATURES_SLUG}.html"
        html = _self_test_w3_page(nodes=nodes, rows=under[0], shared=under[1], more=under[2:], views=views,
                                  extra=f'<p id="qbox"></p>{extra}')
        at.write_text(html if (root / f"{FEATURES_SLUG}.html").exists() else first(html))
        gone = [v for v in W3_VIEWS if v not in views]
        return 0, f"wrote {at}\n" + (f"not linked, no such page in {root}: {', '.join(gone)}\n" if gone else "")
    return gen


def _w3_accept_cases(case):
    """Explain wave 3, the page plan's Task 5 (A1-A5) and the checkers plan's Task 6 (A6-A9): the acceptance over
    stand-ins for the subset's commands and the tray's driver, in the real subset's tree, behind its real server.
    The runs share nothing, so they run at once."""
    from concurrent.futures import ThreadPoolExecutor
    page = ("w3-no-tree-refusal", "w3-own-words", "w3-tray-on-first-page", "w3-no-runner-refresh", "w3-links-present-only")
    checkers = ("w3-no-goal-tree", "w3-anchors-suite-world", "w3-features-suite-world", "w3-page-suite-world")
    names = (*page, *checkers)
    asked_of = ("scripts/check-features.py", "scripts/check-anchors.py --self-test", "scripts/check-features.py --self-test",
                "scripts/gen-features-page.py --self-test")      # what each of the four steps runs
    drive = _standin_drive(slug="features")

    def left_behind(url, marker):
        """The driver, on a server whose page root holds a failed rebuild by the time Refresh is asked."""
        root = d / "refresh-fails" / "tree" / PAGE_ROOT
        (root / "features.regen-failed").write_text("x")
        return drive(url, marker)

    def grows(url, marker):
        """The driver, on a server whose page root gets, by then, the page that the first page linked to."""
        (d / "root-grows" / "tree" / PAGE_ROOT / "foo.html").write_text("x")
        return drive(url, marker)

    def stopped(url, marker):
        raise KeyboardInterrupt

    def interrupted():
        try:
            return accept(d / "interrupted", iso=StandinIso(), find_port=own, gen=_standin_w3_gen(), drive=stopped)
        except KeyboardInterrupt:
            return Accepted(130, ["interrupted"], [])

    def failing(command):
        """What `command` answers when it does not do as its step wants: the checker does not say that there is
        no goal tree, a suite has one case fewer than its lists hold."""
        script, _, flag = command.partition(" ")
        if not flag:
            return 0, "feature map: 4 nodes\n"
        own = W3_SUITE_LISTS[script]
        return 4, _standin_told(own["must_run"][1:], own["not_run"])

    def one_world():
        """The acceptance with `wave3_world` made to raise; its runner records the world, the tree and the command."""
        def refuse(*_a, **_k):
            raise NotRun("a second world was asked for")

        def recorded(world, tree, argv):
            calls.append((world, tree, " ".join(argv)))
            return gen(world, tree, argv)
        gen, kept = _standin_w3_gen(), wave3_world
        globals()["wave3_world"] = refuse
        try:
            return accept(d / "one-world", iso=StandinIso(), gen=recorded, drive=drive)
        finally:
            globals()["wave3_world"] = kept

    with tempfile.TemporaryDirectory(prefix="w3-accept-") as tmp, contextlib.ExitStack() as held:
        d = Path(tmp).resolve()
        handed, handing = set(), threading.Lock()

        def unshared(source=free_port):
            """A free port that no other run here was handed: each is let go again until its server binds it."""
            with handing:
                for _ in range(20):
                    port = source()
                    if port not in handed:
                        handed.add(port)
                        return port
            raise NotRun("20 free ports in a row were already handed to another run")
        # These runs' server is the shipped code, compiled once for all their starts. So no case here runs the server's
        # FILE: that it can be started by its own path, and what it does with its own text. The tray's step 10 case and
        # `real_claim` start the shipped file itself (backlog #1107).
        src = _map_files(d / "src")
        precompiled(src / SERVER, d / "server.code")
        accept = functools.partial(accept_wave3, src=_commit(src), find_port=unshared)
        busy_port = held.enter_context(_standin_serve(d)).port
        full = d / "full"
        full.mkdir()
        (full / "x").write_text("x")
        asked, free = [], unshared()

        def finder():
            asked.append((busy_port, LIVE_PORT, free)[len(asked)])
            return asked[-1]
        urls, judged, ports, calls = [], [], [free], []

        def own():
            port = unshared()
            ports.append(port)
            return port
        runs = {
            "good": lambda: accept(d / "good", iso=StandinIso(), find_port=finder, gen=_standin_w3_gen(),
                                         drive=_standin_drive(calls=urls, slug="features")),
            "refusal": lambda: accept(d / "refusal-fails", iso=StandinIso(), drive=drive,
                                            gen=_standin_w3_gen(refusal="cp a b\n")),
            "links": lambda: accept(d / "links-fail", iso=StandinIso(), drive=drive,
                                          gen=_standin_w3_gen(extra='<a href="/goals">goals</a>')),
            "words": lambda: accept(d / "words-fail", iso=StandinIso(), drive=drive,
                                          gen=_standin_w3_gen(extra="<p>The self-test counts them.</p>")),
            "first links": lambda: accept(
                d / "first-links", iso=StandinIso(), drive=drive,
                gen=_standin_w3_gen(first=lambda html: html + '<a href="/goals">goals</a>')),
            "root grows": lambda: accept(
                d / "root-grows", iso=StandinIso(), drive=grows,
                gen=_standin_w3_gen(first=lambda html: html + '<a href="/foo">foo</a>')),
            "first tray": lambda: accept(
                d / "first-tray", iso=StandinIso(), drive=drive,
                gen=_standin_w3_gen(first=lambda html: html.replace('id="qbox"', ""))),
            "interrupted": interrupted,
            "part world": lambda: accept(d / "part-world", iso=PartStandinIso(), gen=_standin_w3_gen(), drive=drive),
            "tray": lambda: accept(d / "tray-fails", iso=StandinIso(), find_port=own, gen=_standin_w3_gen(), judged=judged,
                                         drive=_standin_drive(post=False, slug="features")),
            "refresh": lambda: accept(d / "refresh-fails", iso=StandinIso(), gen=_standin_w3_gen(), drive=left_behind),
            "no driver": lambda: accept(d / "no-driver", iso=StandinIso(), find_port=own, gen=_standin_w3_gen(),
                                              drive=lambda url, marker: _not_run("node is not installed")),
            "no world": lambda: accept(d / "no-world", load=RefusingStandinIso, gen=_standin_w3_gen(), drive=drive),
            "refused": lambda: accept(d / "refused", iso=UnreadyStandinIso(), gen=_standin_w3_gen(), drive=drive),
            "not empty": lambda: accept(full, port=free, iso=StandinIso(), gen=_standin_w3_gen(), drive=drive),
            "one world": one_world,
            **{command: functools.partial(accept, d / f"fails-{i}", iso=StandinIso(), drive=drive,
                                          gen=_standin_w3_gen(answers={command: failing(command)}))
               for i, command in enumerate(asked_of)}}

        def safely(run):
            try:
                return run()
            except Exception as e:  # noqa: BLE001 — a crash is a red case naming it, never the suite's end
                return Accepted(_raised(e), [_raised(e)], [])
        with ThreadPoolExecutor(len(runs)) as pool:
            got = dict(zip(runs, pool.map(safely, runs.values())))

        def ended(name):
            """(rc, the steps the output names, the verdict of the last one, whether it says accepted)."""
            g = got[name]
            steps = [ln for ln in g.lines if ln.startswith("STEP ")]
            return (g.rc, [n for n in names if any(n in ln for ln in g.lines)],
                    steps[-1].split(": ")[1].split(" — ")[0] if steps else g.lines[-1],
                    any("accepted" in ln for ln in g.lines))
        good = got["good"]
        case("explain wave 3: the acceptance over a generator and a driver that meet every step is rc 0, names each step MET "
             "with what it read, prints every held word for a person, and ends in the accepted line",
             lambda: (ended("good"), [ln.split(" — ")[0] for ln in good.lines[:len(names)]], good.lines[-1],
                      [w for w in WAVE3_HELD_WORDS if not any(w in ln for ln in good.lines[len(names):-1])]),
             ((0, list(names), "MET", True), [f"STEP {i} {n}: MET" for i, n in enumerate(names, 1)],
              "acceptance: rc 0 — accepted: every step MET", []))
        case("explain wave 3 P3: a refusal that prints two copy commands ends the acceptance there, not accepted, rc 1",
             lambda: ended("refusal"), (1, [*names[:1]], "NOT MET", False))
        case("explain wave 3 P5: a page that links to a page that is not there ends the acceptance there, not accepted, rc 1",
             lambda: ended("links"), (1, [*page], "NOT MET", False))
        case("explain wave 3 P5: a link to a page that is not there, on the first page alone, ends the acceptance, rc 1",
             lambda: ended("first links"), (1, [*page], "NOT MET", False))
        case("explain wave 3 P5: a link of the first page that is dead when it is built, its page there once the tray's step has "
             "run, ends the acceptance at the links, rc 1",
             lambda: (ended("root grows"), "/foo" in got["root grows"].lines[4]), ((1, [*page], "NOT MET", False), True))
        case("explain wave 3 P4: a first page without the tray, every later one with it, ends the acceptance there, rc 1",
             lambda: ended("first tray"), (1, [*names[:3]], "NOT MET", False))
        case("explain wave 3 P6: a page that speaks of a self-test ends the acceptance there, not accepted, rc 1",
             lambda: ended("words"), (1, [*names[:2]], "NOT MET", False))
        case("explain wave 3 C4: the acceptance's four steps after the page's are the checker with no goal tree and the three "
             "suites, and each reads its command's own output",
             lambda: [ln.split(": ", 1)[1] for ln in good.lines[len(page):len(names)]],
             ["MET — 1 runs, the last over 4 nodes, each saying `no goal tree`",
              *(f"MET — {script[len('scripts/'):]}: {len(own['must_run'])} ran, {len(own['not_run'])} NOT RUN, as written"
                for script, own in ((c.split()[0], W3_SUITE_LISTS[c.split()[0]]) for c in asked_of[1:]))])
        case("explain wave 3 C4: a checker that does not say there is no goal tree, or a suite with a case fewer than its lists "
             "hold, ends the acceptance at its own step and at no later one, not accepted, rc 1",
             lambda: [ended(c) for c in asked_of],
             [(1, [*names[:i]], "NOT MET", False) for i in range(len(page) + 1, len(names) + 1)])
        case("explain wave 3 C4: the acceptance's four last steps run in its own world and first tree, by its own runner, and "
             "build no other world",
             lambda: (ended("one world"), [(w is calls[0][0], w.root == d / "one-world" / "world", t == d / "one-world" / "tree", c)
                                           for w, t, c in calls[-4:]]),
             ((0, [*names], "MET", True), [(True, True, True, c) for c in asked_of]))
        case("explain wave 3 P4: a tray that sends nothing ends the acceptance there, not accepted, rc 1, and each "
             "step's line was handed on as it was judged",
             lambda: (ended("tray"), [n for n, _ in judged]), ((1, [*names[:3]], "NOT MET", False), [1, 2, 3]))
        case("explain wave 3 P4: a failed rebuild left by Refresh ends the acceptance there, not accepted, rc 1",
             lambda: ended("refresh"), (1, [*names[:4]], "NOT MET", False))
        case("explain wave 3 P4: a driver that cannot run is CANNOT RUN at the tray's step, naming why, rc 2, and never accepted; "
             "so is a world that cannot be built, before any step",
             lambda: (ended("no driver"), "node is not installed" in "".join(got["no driver"].lines), ended("no world")),
             ((2, [*names[:3]], "CANNOT RUN", False), True,
              (2, [], "CANNOT RUN: the wave-3 world cannot be built: no sandbox here", False)))
        case("explain wave 3: a --world that is not empty is refused, rc 2, and keeps just what it held",
             lambda: (got["not empty"].rc, got["not empty"].lines, sorted(p.name for p in full.iterdir())),
             (2, [f"CANNOT RUN: --world {full} is not an empty directory"], ["x"]))
        case("explain wave 3: with the first port taken and the second the live server's, the acceptance asks for another and "
             "serves on that one",
             lambda: (asked, sorted({urllib.parse.urlsplit(u).port for u, _ in urls})),
             ([busy_port, LIVE_PORT, free], [free]))
        def repeated():
            """(how `unshared` ends over a source that only repeats a port already handed out, how often it asked, whether
            it still holds the lock). The source gives up after 100, so a finder with no bound ends too."""
            tries = []

            def same():
                tries.append(free)
                if len(tries) > 100:
                    raise LookupError("asked more than 100 times")
                return free
            try:
                ended = unshared(same)
            except Exception as e:  # noqa: BLE001 — the kind and the words are what the case reads
                ended = _raised(e)
            return ended, len(tries), handing.locked()
        case("explain wave 3: a source that only repeats a port already handed out ends these runs' port finder in NotRun after "
             "20 tries, and the next run can ask",
             repeated, ("RAISED NotRun: 20 free ports in a row were already handed to another run", 20, False))
        case("explain wave 3: accepted, not met, not run or interrupted, the acceptance leaves no server on its port and no "
             "HOME, while the folder the caller named stays; nor does a world refused or only partly built leave a HOME",
             lambda: (len(ports), [p for p in ports if socket_answers(p)], got["interrupted"].rc,
                      got["refused"].lines, got["part world"].lines, [
                 ((p / "world").is_dir(), (p / "world" / "home").exists()) for p in
                 (d / "good", d / "tray-fails", d / "no-driver", d / "interrupted", d / "refused", d / "part-world")]),
             (4, [], 130, ["CANNOT RUN: the world's preflight refused it: no python3"],
              ["CANNOT RUN: OSError: disk full"], [(True, False)] * 6))


def _nine_made():
    """Each of `NINE` made in a fresh box: (name, the value and the folder to run from, relative to it, what it made)."""
    got = []
    for name in NINE:
        with tempfile.TemporaryDirectory(prefix="nine-") as d:
            box = Path(d).resolve()
            (box / "tree" / "docs").mkdir(parents=True)
            before = _paths(box)
            value, cwd = nine_setting(name, box, box / "tree")
            rel = value.replace(f"{box}/", "") if value else value
            got.append((name, rel, str(cwd.relative_to(box)), sorted(_paths(box) - before)))
    return got


def _claim_cases(case):
    """The Phase 6 redesign of Task 15's server ownership (architecture-review-2026-12-22-t15-acceptance-run §3.1):
    the server is owned by the claim its start's parent writes, read through `explainer-serve.py`'s own reader."""
    d = Path(tempfile.mkdtemp(prefix="claim-cases-")).resolve()
    try:
        def borrow():
            names = {n: getattr(_serve(), n, None) for n in SERVE_BORROWS}
            gone = types.SimpleNamespace(**{n: v for n, v in names.items() if n != "read_claim"})
            return all(v is not None for v in names.values()), str(_raised_by(lambda: _serve_borrowed(gone)))
        case("step 2: explainer-serve.py is borrowed as a module — every borrowed name is there; a module missing one "
             "is refused NAMING it",
             borrow,
             (True, "scripts/explainer-serve.py no longer defines read_claim — check-explain-waves.py borrows its "
                    "claim reader rather than copying it. Re-point the borrow, or no acceptance server is owned"))

        def real_claim():
            t = d / "real"
            (t / "scripts").mkdir(parents=True)
            for f in (SERVER, "scripts/ask_answerer.py", "scripts/page_chrome.py", "scripts/page_markup.py"):
                shutil.copy(REPO / f, t / f)
            port, claim = free_port(), d / "real.claim"
            try:
                with tempfile.TemporaryFile("w+") as out:
                    rc = subprocess.run([sys.executable, SERVER], cwd=t, stdin=subprocess.DEVNULL, stdout=out,
                                        stderr=subprocess.STDOUT, timeout=60,
                                        env={**_env(t, port, None), _serve().CLAIM_ENV: str(claim)}).returncode
                got = _serve().read_claim(claim)
                if got is None:
                    return rc, "no claim"
                srv = _serve().Server(*got, str(t / "explainers"), port)
                alive = _serve().process_stamp(srv.pid) == srv.stamp
                return rc, alive, _serve().end_server(srv, None), _still_answers(port)
            finally:
                _stop_if_up(t, port)
        case("step 2: a real start's claim round-trips through the borrowed reader — it names the live server by its "
             "stamp, and the borrowed end_server ends it",
             real_claim, (0, True, ("alive", "gone"), False))

        def standin_claim(env_claim=True):
            t = d / f"standin-{env_claim}"
            (t / "scripts").mkdir(parents=True)
            (t / SERVER).write_text(standin(STANDIN_SERVER))
            port, claim, line = free_port(), d / f"standin-{env_claim}.claim", Lifeline()
            extra = {"STANDIN_LIFELINE": str(line.port), **({_serve().CLAIM_ENV: str(claim)} if env_claim else {})}
            try:
                with tempfile.TemporaryFile("w+") as out:
                    rc = subprocess.run([sys.executable, SERVER], cwd=t, stdin=subprocess.DEVNULL, stdout=out,
                                        stderr=subprocess.STDOUT, timeout=60,
                                        env={**_env(t, port, None), **extra}).returncode
                got = _serve().read_claim(claim)
                claimed = got is not None and _serve().process_stamp(got[0]) == got[2]
                # backlog #1023: each of the two ends the other cases rely on, driven alone; `finally` runs both
                return rc, claimed, line.end() if env_claim else _stop_if_up(t, port), _still_answers(port)
            finally:
                _stop_if_up(t, port)
                line.end()
        case("step 3: the stand-in server writes a claim, in the server's format and from the parent side, that the "
             "borrowed read_claim reads and whose stamp names the live stand-in; with no claim env it writes none",
             lambda: (standin_claim(), standin_claim(env_claim=False)), ((0, True, True, False), (0, False, True, False)))

        def suite_killed():
            """What the kernel does for a SIGKILLed suite: the lifeline's listener closes with the connection never
            accepted, so the server's end is RESET, not closed. (rc, up before, up after)."""
            t, port, line = d / "standin-orphan", free_port(), Lifeline()
            (t / "scripts").mkdir(parents=True)
            (t / SERVER).write_text(standin(STANDIN_SERVER))
            try:
                rc = subprocess.run([sys.executable, SERVER], cwd=t, stdin=subprocess.DEVNULL, timeout=60,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    env={**_env(t, port, None), "STANDIN_LIFELINE": str(line.port)}).returncode
                up = socket_answers(port)
                line.listener.close()
                deadline = time.monotonic() + 10
                while socket_answers(port) and time.monotonic() < deadline:
                    time.sleep(0.05)
                return rc, up, socket_answers(port)
            finally:
                _stop_if_up(t, port)
        case("backlog #1023: a stand-in server whose suite was killed, so nothing cut its lifeline or stopped it, ends by "
             "itself", suite_killed, (0, True, False))

        def suite_sigkilled():
            """A real child suite, SIGKILLed inside `served()` over a stand-in it started with no lifeline of its own:
            (the server was up, it is gone, its port is silent)."""
            t, port = d / "standin-child-suite", free_port()
            (t / "scripts").mkdir(parents=True)
            src = ("import importlib.util, sys, time\nfrom pathlib import Path\n"
                   "spec = importlib.util.spec_from_file_location('child_suite', sys.argv[1])\n"
                   "m = sys.modules['child_suite'] = importlib.util.module_from_spec(spec)\n"
                   "spec.loader.exec_module(m)\nt = Path(sys.argv[2])\n"
                   "(t / m.SERVER).write_text(m.standin(m.STANDIN_SERVER))\n"
                   "with m.served(t, find_port=lambda: int(sys.argv[3])) as s:\n"
                   "    print(s.out, flush=True)\n    time.sleep(120)\n")
            p = subprocess.Popen([sys.executable, "-c", src, __file__, str(t), str(port)], stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, text=True, env={**os.environ, "TMPDIR": str(d)})
            try:
                pid = int(re.search(r"\(pid (\d+)\)", p.stdout.readline()).group(1))
                up = socket_answers(port)
                p.kill()
                return up, _gone_soon(pid), socket_answers(port)
            finally:
                p.kill()
                p.wait()
                p.stdout.close()
                _stop_if_up(t, port)
        case("backlog #1023 r1 CL-1: a stand-in server started with no lifeline of its own is gone soon after its suite "
             "is SIGKILLed: every stand-in holds the suite's", suite_sigkilled, (True, True, False))

        def start(name, body, timeout=30, grace=5.0, label="scripts/x.py"):
            """(rc, out) of `start_owned` over a `python3 -c body` start, or ("RAISED", message); `body` sees
            `MARK`, a path it may write, and `CLAIM`, the claim path it was handed."""
            mark, claim = d / f"{name}.mark", d / f"{name}.claim"
            src = f"MARK, CLAIM = {str(mark)!r}, {str(claim)!r}\n" + body
            try:
                return start_owned([sys.executable, "-c", src], d, dict(os.environ), claim, timeout=timeout,
                                   grace=grace, label=label)
            except CannotRun as e:      # backlog #1016 CX-3: the word is part of what a case reads
                return "CANNOT RUN", str(e)
            except NotRun as e:
                return "RAISED", str(e)
            finally:
                mark_text = mark.read_text() if mark.exists() else ""
                start.marks[name] = mark_text
        start.marks = {}
        on_int = ("import pathlib, signal, sys, time\n"
                  "signal.signal(signal.SIGINT, lambda *a: (pathlib.Path(MARK).write_text('INT'), sys.exit(3)))\n"
                  "time.sleep(60)\n")
        ignores = "import signal, time\nsignal.signal(signal.SIGINT, signal.SIG_IGN)\ntime.sleep(60)\n"
        case("step 5: a start that outlives its timeout is sent SIGINT, never SIGKILL first, and the run says why it "
             "is NOT RUN",
             lambda: (start("int", on_int, timeout=0.5), start.marks["int"]),
             (("RAISED", "`scripts/x.py` did not finish within 0.5 s; it was sent SIGINT and exited (rc 3)"), "INT"))

        def inherited_ignore():
            was = signal.signal(signal.SIGINT, signal.SIG_IGN)
            try:
                got = start("inh", "import time\ntime.sleep(60)\n", timeout=0.5, grace=5.0)
            finally:
                signal.signal(signal.SIGINT, was)
            # rc 1 (KeyboardInterrupt) or -2 (SIGINT before the interpreter's handler): either way SIGINT ended it
            return got[0], re.fullmatch(r"`scripts/x\.py` did not finish within 0\.5 s; it was sent SIGINT and exited "
                                        r"\(rc (1|-2)\)", got[1]) is not None
        case("step 5: a run launched with SIGINT ignored (backgrounded) still hands its start a default SIGINT — the "
             "timeout's SIGINT ends it, never the SIGKILL escalation",
             inherited_ignore, ("RAISED", True))
        case("step 5 / backlog #1016 CX-3: a start that ignores SIGINT past the wait is SIGKILLed, and that is CANNOT "
             "RUN naming the escalation — a child it forked may be unclaimed",
             lambda: start("ign", ignores, timeout=0.3, grace=0.3),
             ("CANNOT RUN", "`scripts/x.py` did not finish within 0.3 s and ignored SIGINT for 0.3 s: it was SIGKILLed, so "
                        "a server it forked may be unclaimed"))
        case("step 5: a start that exits nonzero yields its rc and output unchanged; one that exits 0 was handed the "
             "claim path in the claim env",
             lambda: (start("rc5", "import sys\nprint('boom')\nsys.exit(5)\n"),
                      start("env", f"import os\nprint(os.environ[{_serve().CLAIM_ENV!r}] == CLAIM)\n")),
             ((5, "boom\n"), (0, "True\n")))
        case("step 4 / backlog #1016 CX-3: a start whose server could not claim its child (no `ps` to stamp it) is "
             "CANNOT RUN quoting the server's line — never a served page judged NOT MET",
             lambda: start("noclaim", "import sys\nprint(f'FAIL: forked pid 7 but could not claim it in {CLAIM} (ps "
                                      "could not stamp it); reaped it. NOT RUNNING.')\nsys.exit(1)\n"),
             ("CANNOT RUN", f"the server could not claim the child it forked: FAIL: forked pid 7 but could not claim it in "
                        f"{d / 'noclaim.claim'} (ps could not stamp it); reaped it. NOT RUNNING."))

        def start_direct():
            """start_owned called directly with a cwd, an env and a claim other than `start`'s: what the start saw."""
            here = d / "elsewhere"
            here.mkdir()
            c = d / "direct.claim"
            rc, out = start_owned([sys.executable, "-c", "import os\nprint(os.getcwd())\nprint(os.environ['W2_PROBE'])\n"
                                   f"print(os.environ[{_serve().CLAIM_ENV!r}])\n"],
                                  here, {**os.environ, "W2_PROBE": "probe-value"}, c)
            return rc, out.splitlines() == [os.path.realpath(here), "probe-value", str(c)]
        case("step 5 (fixture variation): the start runs the cmd it is handed, in the cwd it is handed, under the env "
             "it is handed with the claim env naming the claim it is handed",
             start_direct, (0, True))
        case("step 5 (fixture variation): the escalation names the label, the timeout and the grace it is handed",
             lambda: str(_raised_by(lambda: start_owned([sys.executable, "-c", ignores], d, os.environ,
                                                        d / "labelled.claim", 0.4, 0.2, "scripts/labelled.py"))),
             "`scripts/labelled.py` did not finish within 0.4 s and ignored SIGINT for 0.2 s: it was SIGKILLed, so a "
             "server it forked may be unclaimed")

        def stale():
            p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True)
            try:
                claim = d / "stale.claim"
                claim.write_text(json.dumps({"pid": p.pid, "token": "t" * 32, "stamp": "Mon Jan  1 00:00:00 2001  x"}))
                return end_claimed(claim, free_port()), p.poll() is None
            finally:
                p.kill()
                p.wait()

        def answering():
            s = socket.socket()
            s.bind(("127.0.0.1", 0))
            s.listen()
            try:
                port = s.getsockname()[1]
                return end_claimed(d / "no-such.claim", port) == f"port {port} still answers and no claim names " \
                                                                  "what holds it"
            finally:
                s.close()
        bad = d / "bad.claim"
        bad.write_text("{}")
        case("step 6: no claim and a silent port ends nothing and says nothing; no claim and an answering port is "
             "said; a malformed claim is said; a claim whose stamp no longer matches (a reused pid) signals nobody",
             lambda: (end_claimed(d / "no-such.claim", free_port()), answering(),
                      end_claimed(bad, free_port()).startswith("the claim could not be read (backlog #863: the claim"),
                      stale()),
             ("", True, True, ("", True)))

        def let_go_late():
            """A claim whose server is gone, and its port let go at the fifth look, so the teardown has to wait for more
            than four of its pauses, 0.2 s. (It was looked at five times while held, what the teardown says.)"""
            claim = d / "gone.claim"
            p = subprocess.Popen([sys.executable, "-c", ""])
            p.wait()
            claim.write_text(json.dumps({"pid": p.pid, "token": "t" * 32, "stamp": "Mon Jan  1 00:00:00 2001  x"}))
            s = socket.socket()
            s.bind(("127.0.0.1", 0))
            s.listen()
            s.settimeout(60)    # far longer than the 5 s the teardown waits, so a slow machine is no failure; it ends the closer if nothing connects
            port, looked = s.getsockname()[1], threading.Event()

            def let_go():
                with s, contextlib.suppress(TimeoutError):
                    for _ in range(5):
                        s.accept()[0].close()   # returns once a look has connected: the port answered it
                    looked.set()
            closer = threading.Thread(target=let_go)
            closer.start()
            try:
                said = end_claimed(claim, port)
                return looked.is_set(), said
            finally:
                while closer.is_alive():    # a teardown that looked fewer times: let the closer go
                    socket_answers(port)
                    closer.join(0.05)
        case("step 6 / backlog #1064: a port that a claimed server lets go of a moment "
             "after it is gone is not said",
             let_go_late, (True, ""))

        def never_accepts():
            """A live listener with a queue of one that never accepts, then the same port once it is closed."""
            s = socket.socket()
            s.bind(("127.0.0.1", 0))
            s.listen(1)
            port = s.getsockname()[1]
            try:
                held = _still_answers(port, 1.5)
            finally:
                s.close()
            return held, _still_answers(port, 1.5)
        case("step 6 / backlog #1107: a port held by a listener that never accepts "
             "is still held when its queue is full",
             never_accepts, (True, False))

        def slow_tries(wait_s, held):
            """What the teardown says of a port whose every try times out after 0.5 s, by a stand-in clock. The port is let
            go at second `held`, so a try that begins then or later is refused. And how many tries began after the wait."""
            now, began = [0.0], []

            def connect(_where, timeout):
                began.append(now[0])
                if now[0] >= held:
                    raise ConnectionRefusedError
                now[0] += timeout
                raise TimeoutError
            return _still_answers(1, wait_s, connect, lambda: now[0]), sum(t >= wait_s for t in began)
        case("step 6 / backlog #1112: a port let go while the last try inside the wait was timing out is free, and one "
             "that is held at a last try after the wait is still held",
             lambda: [slow_tries(0.75, 0.9), slow_tries(1.25, 1.3), slow_tries(0.75, 99), slow_tries(1.25, 99)],
             [(False, 1), (False, 1), (True, 1), (True, 1)])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _serve_get(tree):
    with served(tree) as s:
        r = request(s.port, "GET", "/")
    return s.rc, (s.port, r[1])


class _Falsy:
    """A callable that is false as a truth value, as an empty container that can be called is."""
    def __init__(self, fn):
        self.fn = fn

    def __bool__(self):
        return False

    def __call__(self, *args):
        return self.fn(*args)


class _Told:
    """A `suite_parts.Child` that keeps what a part tells it."""
    def __init__(self):
        self.cases, self.summary = [], None

    def record(self, name, passed, detail=None):
        self.cases.append((name, passed, detail))

    def finish(self, ran, passed, not_run=0, total=None):
        self.summary = (ran, passed, not_run, total)


def _harness_cases(case):
    """backlog #1107: what the whole run says of its parts, over stub parts, each a process of its own; what one part tells
    the whole run; the ports a part hands out; and the launcher the wave-3 acceptance cases start their server by."""
    d = Path(tempfile.mkdtemp(prefix="harness-")).resolve()
    stub = (f"import os, pathlib, subprocess, sys, tempfile, time\nsys.path.insert(0, {str(SCRIPTS)!r})\n"
            "import suite_parts\nc = suite_parts.child()\n")
    green = "c.record('fine case', True)\nc.finish(1, 1)\n"
    red = "c.record('fine case', True)\nc.record('red case', False, 'got 1 want 2')\nc.finish(2, 1)\nsys.exit(1)\n"
    crash = "c.record('fine case', True)\nos._exit(0)\n"

    def whole(deadline_s=60, declared=None, **stubs):
        """(exit status, the lines printed) of a whole run over these stub parts, each with a `fine case` of its own;
        `declared` cases, or as many as the stubs record."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = _self_test_whole(
                stubs, lambda part: [sys.executable, "-c", stub + stubs[part].replace("fine case", f"fine case of {part}")],
                deadline_s, sum(s.count("c.record(") for s in stubs.values()) if declared is None else declared)
        return rc, out.getvalue().splitlines()

    def one(part, parts):
        """(what a part ended with, what it told the whole run) for `parts` in the place of the suite's own."""
        told = _Told()
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                ended = _self_test_part(part, told, parts)
            except ValueError as e:
                ended = repr(e)
        return ended, told
    try:
        case("backlog #1107: every part passes: the whole run counts the cases of all of them, says nothing else, exit 0",
             lambda: whole(a=green, b=green), (0, ["2/2 self-test cases passed"]))
        case("backlog #1107: a case red in a part is red in the whole run, printed once with its name and detail, exit 1",
             lambda: whole(a=red), (1, ["[FAIL] red case: got 1 want 2", "1/2 self-test cases passed"]))

        def cannot(**stubs):
            rc, lines = whole(**stubs)
            return rc, [ln.split(":")[0] for ln in lines if ln.startswith(("CANNOT RUN", "[FAIL]"))]
        case("backlog #1107: a part that exits 0 with no summary is CANNOT RUN, exit 2, though no case was red; beside a red "
             "case it is still said, and the red case decides: exit 1",
             lambda: (cannot(a=crash, b=green), (lambda got: (got[0], sorted(got[1])))(cannot(a=crash, b=red))),
             ((2, ["CANNOT RUN — part a"]), (1, ["CANNOT RUN — part a", "[FAIL] red case"])))
        case("backlog #1107: parts whose cases do not add up to the total they give are CANNOT RUN, exit 2",
             lambda: [cannot(a=green.replace("1, 1)", "1, 1, total=2)"), b=green.replace("1, 1)", f"1, 1, total={n})"))
                      for n in (2, 3)] + [cannot(a=green.replace("1, 1)", "1, 1, total=2)"))],
             [(0, []), (2, ["CANNOT RUN — part (the parts together)"]), (2, ["CANNOT RUN — part (the parts together)"])])
        case("backlog #1107: parts that give no total are held to the one the docstring declares: one case less, or one more, is "
             "CANNOT RUN, exit 2, and the last line is no full pass",
             lambda: [whole(declared=n, a=green, b=green) for n in (1, 2, 3)],
             [(2, ["CANNOT RUN — the parts hold 2 case(s), and 1 are declared", "2/3 self-test cases passed"]),
              (0, ["2/2 self-test cases passed"]),
              (2, ["CANNOT RUN — the parts hold 2 case(s), and 3 are declared", "2/3 self-test cases passed"])])

        def undeclared():
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = _self_test_whole({"a": green}, lambda part: [sys.executable, "-c", stub + green])
            return rc, out.getvalue().splitlines()[0]
        case("backlog #1107: a whole run given no number holds its parts to the docstring's own",
             undeclared, (2, f"CANNOT RUN — the parts hold 1 case(s), and {_declared_cases()} are declared"))
        twice = "c.record('same case', True)\n"
        case("backlog #1107: a case name recorded twice, in one part or in two, is CANNOT RUN, exit 2, though the number of cases "
             "is right; beside a red case the red case decides: exit 1",
             lambda: [whole(a=twice * 2 + "c.finish(2, 2)\n"), whole(a=twice + "c.finish(1, 1)\n", b=twice + "c.finish(1, 1)\n"),
                      whole(a=twice * 2 + "c.record('red case', False, 'got 1')\nc.finish(3, 2)\nsys.exit(1)\n")],
             [(2, (said := ["CANNOT RUN — two cases have the name 'same case', so one may stand in the place of another"])
               + ["2/3 self-test cases passed"]), (2, said + ["2/3 self-test cases passed"]),
              (1, said + ["[FAIL] red case: got 1", "2/4 self-test cases passed"])])
        case("backlog #1107: a part still running at the deadline is cut and said, exit 2",
             lambda: (lambda got: (got[0], "still running after 1 s, so it was cut" in "".join(got[1])))(
                 whole(1, a="time.sleep(20)\n")), (2, True))
        case("backlog #1107: cases a part did not run make the whole run exit 4, never 0",
             lambda: whole(declared=4, a="c.record('fine case', True)\nc.finish(1, 1, 3)\nsys.exit(4)\n"),
             (4, ["3 cases NOT RUN", "1/4 self-test cases passed"]))

        def left_behind():
            """A part that makes a temp folder and ends without a word: (the exit status, the folder was made in the run's
            own, whose name holds a space, and is gone)."""
            told = d / "left"
            rc, _ = whole(a=f"pathlib.Path({str(told)!r}).write_text(tempfile.mkdtemp())\nos._exit(0)\n")
            folder = Path(told.read_text())
            try:
                return rc, folder.parent.name.startswith("waves with a space-"), folder.exists()
            finally:
                shutil.rmtree(folder, ignore_errors=True)
        case("backlog #1107, backlog #1142: a part that ends early is exit 2, and its temp folder, in a folder whose name holds a "
             "space, is removed", left_behind, (2, True, False))

        def two(case):
            case("fine case", lambda: 1, 1)
            case("red case", lambda: ": got 1", 2)

        def boom(case):
            case("fine case", lambda: 1, 1)
            raise ValueError("no such row")
        case("backlog #1107: a part tells the whole run every case it ran, a red one with what it got and wanted, and how many "
             "cases the docstring says all the parts have; not the runner's two probes, which are red on purpose",
             lambda: (lambda ended, told: (ended, told.cases[2:], [c[:2] for c in told.cases[:2]], told.summary))(
                 *one("x", {"x": (two,), "y": (boom,)})),
             (1, [("fine case", True, None), ("red case", False, "got ':got 1' want 2")],
              [("a raise whose message carries the got-delimiter still parses back to its case name (backlog #798)", True),
               ("a red case whose got and want carry the got-delimiter (a captured suite's own [FAIL] line) still parses "
                "back to its case name — PR #795 CI, backlog #1016 r3 CL-1's mutation read as 'caught by something "
                "else'", True)], (4, 3, 0, int(re.search(r"# (\d+) cases, every", __doc__)[1]))))
        case("backlog #1107: a part that raises outside any case tells the whole run no case for it, and gives no summary",
             lambda: (lambda ended, told: (ended, told.cases, told.summary))(*one("y", {"x": (two,), "y": (boom,)})),
             ("ValueError('no such row')", [("fine case", True, None)], None))

        def raises(want):
            """(exit status, what it says of the part, its last line) of a whole run whose part is this file's own runner over
            one group: a case that is green when `want` is 1, then a raise."""
            rc, lines = whole(a=f"import importlib.util\nspec = importlib.util.spec_from_file_location('w', {str(Path(__file__).resolve())!r})\n"
                                "w = sys.modules['w'] = importlib.util.module_from_spec(spec)\nspec.loader.exec_module(w)\ndef group(case):\n"
                                f"    case('fine case', lambda: 1, {want})\n    raise ValueError('no such row')\n"
                                "w._suite_parts = lambda: {'x': (), 'y': (group,)}\nsys.exit(w._self_test('y', c))\n")
            return rc, [ln.split(" — ")[1] for ln in lines if ln.startswith("CANNOT RUN")], lines[-1]
        crashed = ["part a: exit 1 after 1 recorded case(s) and no summary: it crashed. Any case it had not recorded is NOT RUN."]
        case("backlog #1107: a raise outside any case ends its part with exit 1, as it ended the undivided suite, and is CANNOT RUN "
             "in the whole run: exit 2, and 1 only when a case was red", lambda: [raises(1), raises(2)],
             [(2, crashed, "1/2 self-test cases passed"), (1, crashed, "0/2 self-test cases passed")])
        case("backlog #1107: --part with a name that is no part is a red case, never a run of nothing that passes",
             lambda: (lambda ended, told: (ended, [c[:2] for c in told.cases]))(*one("z", {"x": (two,)})),
             (1, [("--part names a part", False)]))

        def not_run_part():
            """How one green part ends, and what it prints, when `fixture_git` holds two cases that were not run, and when it
            holds none."""
            held = _fixture_git()._NOT_RUN
            real, ends = list(held), []
            try:
                for names in (["a case", "another"], []):
                    held[:], out = names, io.StringIO()
                    with contextlib.redirect_stdout(out):
                        ended = _self_test_part("y", None, {"x": (two,), "y": (lambda case: case("fine case", lambda: 1, 1),)})
                    ends.append((ended, out.getvalue().splitlines()))
                return ends
            finally:
                held[:] = real
        case("backlog #1107: a part with a case that was not run ends 4, as the whole run does, never 0", not_run_part,
             [(4, ["2 cases NOT RUN", "1/3 self-test cases passed"]), (0, ["1/1 self-test cases passed"])])

        def groups_run():
            """(the parts, the groups of cases they run between them), each group replaced by one that only says its name."""
            names = ["_claim_cases", "_harness_cases", "_self_test_accept", "_self_test_rules", "_self_test_wave3",
                     "_self_test_wave4", "_self_test_wave5", "_tray_accept_cases", "_tray_serve_cases", "_wave2_cases"]
            real, ran = {n: globals()[n] for n in names}, []
            globals().update({n: lambda _case, n=n: ran.append(n) for n in names})
            try:
                for part in _suite_parts():
                    one(part, None)
            finally:
                globals().update(real)
            return list(_suite_parts()), sorted(ran)
        case("backlog #1107: the four parts hold every group of cases, each once", groups_run,
             (["rules", "accept", "tray", "wave3"],
              ["_claim_cases", "_harness_cases", "_self_test_accept", "_self_test_rules", "_self_test_wave3",
               "_self_test_wave4", "_self_test_wave5", "_tray_accept_cases", "_tray_serve_cases", "_wave2_cases"]))

        def blocks():
            """Two blocks asked for at the same place: (their ports are in the range, no port is in both, one round of the first
            repeats none), then whether a full round of it passes over a port it has just handed out and that is held."""
            one_, other = PortBlock(7), PortBlock(7)
            with one_.lock, other.lock:
                round_ = [one_() for _ in range(40)]
                mine, theirs = set(round_), {other() for _ in range(40)}
                with socket.socket() as s:
                    held = one_()
                    s.bind(("127.0.0.1", held))
                    again = {one_() for _ in range(PortBlock.SIZE)}
                    return (all(PortBlock.FIRST < p < PortBlock.END for p in mine | theirs), mine & theirs,
                            len(mine), round_[0] in again, held in again)
        case("backlog #1107: two processes of the suite hand out different ports, a port comes round again only after the "
             "others, and one that is taken is passed over", blocks, (True, set(), 40, True, False))
        case("backlog #1107: a part's free ports are its own block's, not the kernel's",
             lambda: (lambda p: PortBlock.FIRST < p < PortBlock.END)(free_port()), True)

        def launched():
            """A program run through `precompiled`, that forks a child as the server does, first with a lifeline to hold, then
            with none answering: (what the program saw of itself, the child lived on, it was gone once the line was cut),
            then whether the second child is gone by itself."""
            program, code, seen = d / "program.py", d / "program.code", []
            for line in (Lifeline(), None):
                program.write_text("import os, sys, time\npid = os.fork()\nif pid:\n    print(pid, __name__, __file__, *sys.argv[1:], sep=chr(10))"
                                   "\n    sys.exit(3)\nos.close(1)\ntime.sleep(60)\n")
                precompiled(program, code, line.port if line else _closed_port())
                p = subprocess.run([sys.executable, str(program), "an-argument"], stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, timeout=30)
                pid, *saw = p.stdout.splitlines()
                try:
                    if line:
                        seen += [(p.returncode, saw), not _gone_soon(int(pid), 0.3), line.end() and _gone_soon(int(pid))]
                    else:
                        seen.append(_gone_soon(int(pid)))
                finally:
                    if _pid_alive(int(pid)):
                        os.kill(int(pid), signal.SIGKILL)
            return seen
        case("backlog #1107: a program compiled once runs as itself (its name, file, arguments and exit status), and the child "
             "it forks holds the suite's lifeline: it ends when that is cut, and at once when there is none", launched,
             [(3, ["__main__", str(d / "program.py"), "an-argument"]), True, True, True])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _closed_port():
    return free_port()


def _suite_parts():
    """The four parts, each a process of its own: what each runs, in order. What one group sets up another does not read.
    They are balanced by the seconds measured on 2026-12-28 with every part at once, 27 to 29 each (backlog #1107).
    `wave3` needs the most CPU, about 65 s of that Mac's, so it is the slowest where there are few CPUs. Each group is
    CALLED here by its name: check-fixture-variation.py follows calls, and does not see a function that is only listed."""
    return {
        "rules": (lambda case: _self_test_rules(case), lambda case: _tray_serve_cases(case)),
        "accept": (lambda case: _self_test_accept(case), lambda case: _claim_cases(case)),
        "tray": (lambda case: _wave2_cases(case), lambda case: _harness_cases(case), lambda case: _tray_accept_cases(case)),
        "wave3": (lambda case: _self_test_wave3(case), lambda case: _self_test_wave4(case),
                  lambda case: _self_test_wave5(case)),
    }


if __name__ == "__main__":
    sys.exit(main())
