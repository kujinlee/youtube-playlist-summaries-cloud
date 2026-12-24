#!/usr/bin/env python3
"""Run, locally and before a push, the fast steps of CI's `verify`. ONE command (backlog #1024).

    python3 scripts/pre-ci-gates.py                        # run every selected step
    python3 scripts/pre-ci-gates.py --pr-body-file <path>  # ...and check-review-recorded against that PR body
    python3 scripts/pre-ci-gates.py --list                 # the plan; runs nothing
    python3 scripts/pre-ci-gates.py --only <text>          # the steps whose name or command contains <text>
    python3 scripts/pre-ci-gates.py --self-test            # 84 cases

    0 = every step that ran PASSED   1 = a step FAILED
    2 = CANNOT RUN: the plan could not be derived, nothing ran, or a step ended CANNOT RUN / TIMEOUT / KILLED

WHY. On 2026-12-22 two branches went red in CI on steps a laptop runs in seconds (PR #795 check-fixture-variation,
PR #796 check-review-recorded). The steps are DERIVED from ci.yml on every run, over each job `verify` joins.

READERS ARE SHARED, NEVER REWRITTEN: `gates-for-pr.py` (the halves, step keys, workflow soundness, local scoping,
statuses) and `check-merge-ready.py` (the PR-only condition, the review-recorded command). HOW IT DIFFERS from
`gates-for-pr.py`, which runs every Python gate serially plus the mutation slices of moved files, in the caller's
own environment: this one leaves out what is slow, runs in parallel in an isolated environment, reads one-command
blocks, and takes the PR body. It is the quick check before a push, not a replacement.

WHAT MAY RUN is an allow rule; anything else is listed NOT RUN with its reason, so a step added to ci.yml tomorrow is
either plainly runnable or visibly absent:
  * ONE `python3 scripts/<x>.py ...` command with plain arguments, no `env:`/`shell:`/`${{ }}`, and either
    `--self-test` alone or a script that does not call `gh` or the GitHub API; or a command in `LIVE.local_commands`;
  * run with no GitHub token, an empty HOME, `gh` replaced by a refusal, and git given no credential helper or ssh.
⚠ BOUND: the script text is read for `gh` in that one file, not in what it imports; past that the missing credentials
are what stops a write. A program that carries its own credentials, or an anonymous network call, is not stopped.
⚠ BOUND: nothing is fetched, so `origin/master` is as old as the last fetch. A workflow- or job-level `env:` or
`defaults:` is not reproduced. The steps run in THIS worktree on this machine's tools, not on a clean Ubuntu checkout.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import contextlib
import importlib.util
import io
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import NamedTuple

import fixture_git

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TIMEOUT = 240
DEFAULT_JOBS = 4
TAIL_LINES = 25


COUNTS = "Declared self-test counts match the suites"


class Rules(NamedTuple):
    """Every hand-written list the plan uses. Each key must match a step of ci.yml, or the plan is refused."""
    never: dict[str, str]                       # script -> reason. In ANY job; never runs, whatever its arguments
    excluded: dict[str, str]                    # step name -> reason
    local_commands: dict[str, str]              # exact non-Python command -> a file it needs ("" = none)
    replayed: dict[str, tuple[str, tuple[int, ...]]]   # multi-line step -> (a line its body must hold, codes that pass)
    serial: dict[str, str]                      # step name -> why it may not run beside another step
    needs: dict[str, str]                       # step name -> a file it cannot run without; absent here = NOT RUN
    gh_is_data: dict[str, str]                  # script that names `gh` without calling it -> how that was checked


# WHAT IS SLOW: a step that took 40 s or more on 2026-12-24, one at a time, stopped at 60 s (one at 240), on 12 CPUs shared
# with other agents (load average 7 to 76; read each number as "at the load beside it", not as the step's own cost).
# Four such steps RUN all the same, because each reads the whole repository and no other step answers for it: the
# parameter-variation gate (the red of PR #795), the self-test counts, the component map and the decision scheme.
# A slow self-test left out here is still run when the branch changes ITS script, by the self-test counts step (see
# `narrow`). A change to a library it imports is not covered.
LIVE = Rules(
    never={"scripts/sweep-red-alert.py": "it writes a label and an issue on GitHub; never run it from here"},
    excluded={
        "Install dependencies": "setup: `npm ci` rewrites node_modules",
        "Unit and component tests": "slow: the whole jest suite; run the test files your change touches",
        "explain wave-1 targets hold (the ratchet)": "slow: a mutation run",
        "explain wave-2 regression guards hold (W-5)": "slow: a mutation run",
        "check-explain-waves self-test": "slow: over 60 s at load 40",
        "check-fixture-variation self-test": "slow: over 60 s at load 68",
        "check-main-drivable self-test": "slow: 52 s at load 72",
        "check-page-links (built pages, what a checkout can build)": "slow: over 60 s at load 30",
        "check-page-links self-test": "slow: 51 s at load 25",
        "check-plan-code self-test": "slow: over 60 s at load 14",
        "check-plan-leak self-test": "slow: 53 s at load 29",
        "check-publishability scan (red on CANNOT RUN)": "slow: 54 s at load 12",
        "check-publishability self-test": "slow: over 60 s at load 24",
        "check-rc-contract self-test": "slow: 40 s at load 57",
        "check-run-hook self-test": "slow: 202 s at load 35",
        "check-shipping-sets self-test": "slow: over 60 s at load 76",
        "ci-capacity self-test": "slow: 74 s at load 34",
        "goal-tree self-test": "slow: 59 s at load 26",
        "push-command self-test": "slow: 47 s at load 10",
        "regen-pages self-test": "slow: 48 s at load 27",
    },
    local_commands={
        "npx tsc --noEmit": "node_modules/.bin/tsc",
        "npm run check:confinement": "node_modules/.bin/ts-node",
        "bash .claude/hooks/block-default-branch-push.sh --self-test": "",
    },
    replayed={"check-inventory (live)": ('if [ "$rc" -eq 3 ]; then', (0, 3))},
    serial={"Reader sentences guard self-test": "it writes fixture files in .claude/hooks, which other steps read"},
    needs=dict.fromkeys(("build-shipped-corpus self-test", "shipping-set declaration is closed"),
                        "node_modules/markdown-it/dist/markdown-it.min.js"),
    gh_is_data={"scripts/check-publishability.py":
                "names `gh` in its list of programs to look for in other files; it starts only `git` and `claude --version`"},
)


def _load(alias: str, filename: str):
    if alias in sys.modules:
        return sys.modules[alias]
    spec = importlib.util.spec_from_file_location(alias, Path(__file__).with_name(filename))
    if spec is None or spec.loader is None:
        raise ImportError(f"{filename} cannot be loaded beside {Path(__file__).name}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[alias] = mod
    spec.loader.exec_module(mod)
    return mod


def _gates():
    return _load("_preci_gates", "gates-for-pr.py")


# ── the plan ──────────────────────────────────────────────────────────────────────────────────────


class Step(NamedTuple):
    name: str
    job: str
    argv: tuple[str, ...]        # empty = NOT RUN
    reason: str                  # why it is NOT RUN; for a step that runs, a note or ""
    ok: tuple[int, ...] = (0,)   # the exit codes CI's step reads as green


# The keys a step may carry and still mean what its `run:` says. `env:`, `shell:`, `working-directory:` and any other
# change what runs, so a step carrying one is not reproduced here.
PLAIN_KEYS = frozenset({"name", "run", "if", "timeout-minutes"})
SHELL_META = re.compile(r"[|&;<>()$`\\*?\[\]{}#~!\n]")
CALLS_GH = re.compile(r"""["']gh["']|api\.github\.com""")
REVIEW_SCRIPT = "scripts/check-review-recorded.py"


def steps_of(block: str) -> tuple[list[tuple], str | None]:
    """PURE. ([(step, its raw lines)], an error) for one job's text. The shared reader blanks a `run: |` body, so the
    raw lines are paired with its steps BY POSITION, and only when both see the same number of step lines: a step the
    reader cannot see would otherwise be dropped silently."""
    steps = _gates()._pin()._steps(block)
    lines = block.split("\n")
    at = next((i for i, ln in enumerate(lines) if re.match(r"^    steps:\s*$", ln)), None)
    if at is None:
        return [], "it has no `steps:` list this reader can place"
    indents = [len(ln) - len(ln.lstrip()) if ln.strip() and not ln.strip().startswith("#") else -1 for ln in lines]
    dash = min((n for n in indents[at + 1:] if n >= 0), default=0)
    starts = [i for i in range(at + 1, len(lines)) if indents[i] == dash]
    if not starts or len(starts) != len(steps) or any(st.indent != dash for st in steps):
        return [], f"it holds {len(starts)} step line(s) and the reader opened {len(steps)}"
    ends = [*starts[1:], len(lines)]
    return [(st, lines[i:j]) for st, i, j in zip(steps, starts, ends)], None


def commands_of(step, raw: list[str]) -> list[str]:
    """PURE. A step's command lines: its one-line `run:`, or each line of its block that is neither blank nor a comment."""
    run = _gates().step_keys(step)["run"]
    if run[:1] not in ("|", ">"):
        return [run]
    out: list[str] = []
    inside = False
    for ln in raw:
        if inside:
            if ln.strip() and len(ln) - len(ln.lstrip()) <= step.indent + 2:
                break
            if ln.strip() and not ln.strip().startswith("#"):
                out.append(ln.strip())
        elif re.match(r"^\s*(?:-\s+)?run:\s*[|>]", ln):
            inside = True
    return out


def python_command(command: str) -> tuple[tuple[str, ...], str]:
    """PURE. (argv, "") for one plain `python3 scripts/<x>.py ...` line, else ((), the reason it is not one)."""
    line = command.replace(_gates().BASE_REF, _gates()._merge_ready().BASE_REF)
    if "${{" in line:
        return (), "it holds a `${{ }}` expression, which only GitHub resolves"
    if SHELL_META.search(line):
        return (), "it is not one plain command (shell syntax, or a variable only CI sets)"
    m = _gates().PY_RUN.match(line)
    if not m:
        return (), f"not a command this script knows is safe to run here: `{line[:80]}`"
    try:
        return ("python3", m.group(1), *shlex.split(m.group(2))), ""
    except ValueError as e:
        return (), f"its arguments cannot be read ({e})"


def gh_reason(argv: tuple[str, ...], source: str | None, rules: Rules) -> str:
    """PURE. Why a Python step may write to GitHub, or "". `--self-test` alone drives fixtures and stubs; any other
    mode of a script that names `gh` is refused unless `gh_is_data` records that it only mentions it."""
    if argv[2:] == ("--self-test",) or argv[1] in rules.gh_is_data:
        return ""
    if source is None:
        return ""                # no such file: python itself answers exit 2, CANNOT RUN
    return "its script calls `gh` or the GitHub API, and this mode is not its self-test" \
        if CALLS_GH.search(source) else ""


def _source(root: Path, script: str) -> str | None:
    p = root / script
    return p.read_text(errors="replace") if p.is_file() else None


def _one(name: str, job: str, step, raw: list[str], root: Path, body_file: Path | None, rules: Rules) -> Step:
    g = _gates()
    keys = g.step_keys(step)
    run = keys["run"]
    commands = commands_of(step, raw)
    text = "\n".join(commands)

    def no(reason: str) -> Step:
        return Step(name, job, (), reason)

    for script, why in rules.never.items():
        if script in text:
            return no(why)
    if name in rules.excluded:
        return no(rules.excluded[name])
    if name in g.NOT_LOCAL:
        return no(g.NOT_LOCAL[name])
    cond = re.sub(r"^\$\{\{\s*(.*?)\s*\}\}$", r"\1", keys.get("if", ""))
    if cond and not g._merge_ready().PR_ONLY_COND.fullmatch(cond):
        return no(f"it runs only when `{cond}`")
    if any(REVIEW_SCRIPT in c and "--self-test" not in c for c in commands):
        if body_file is None:
            return no("it reads the PR body: pass --pr-body-file <path>")
        cmd = next((c for label, c in g._merge_ready().replayed_gates(body_file) if label == "review recorded"), None)
        return Step(name, job, tuple(cmd), "") if cmd else no("check-merge-ready.py no longer replays it")
    if name in rules.needs and not (root / rules.needs[name]).exists():
        return no(f"it needs {rules.needs[name]}, absent from this worktree (npm ci)")
    extra = sorted(set(keys) - PLAIN_KEYS)
    if extra:
        return no(f"it carries `{extra[0]}:`, which changes what runs or how its result is read")
    if run in rules.local_commands:
        need = rules.local_commands[run]
        if need and not (root / need).exists():
            return no(f"it needs {need}, which this worktree does not have (npm ci)")
        return Step(name, job, tuple(shlex.split(run)), "")
    ok: tuple[int, ...] = (0,)
    note = ""
    if name in rules.replayed:
        line, ok = rules.replayed[name]
        if not any(c.startswith(line) for c in commands):
            return no(f"its block changed: it no longer holds `{line}`, so its exit codes cannot be read here")
        commands = [c for c in commands if c.startswith("python3 ")]
        note = f"exit codes read as green: {', '.join(map(str, ok))}"
    if len(commands) != 1:
        return no(f"a multi-line step of {len(commands)} commands, not one")
    argv, why = python_command(commands[0])
    if not argv:
        return no(why)
    if name in g.SCOPED_LOCALLY:
        base = g._merge_ready().BASE_REF.split("/", 1)[1]
        argv = (*argv[:2], *(a.format(base=base) for a in g.SCOPED_LOCALLY[name]))
        note = "SCOPED to the scripts this branch changed; CI runs it in full"
    why = gh_reason(argv, _source(root, argv[1]), rules)
    return no(why) if why else Step(name, job, argv, note, ok)


def stale_rules(workflow: str, rules: Rules) -> list[str]:
    """PURE. Every hand-written entry that matches no step in ci.yml. A dead entry is an error, never ignored."""
    g = _gates()
    names: set[str] = set()
    runs: list[str] = []
    for block in g._pin().job_blocks(workflow).values():
        for st, raw in steps_of(block)[0]:
            k = g.step_keys(st)
            if "run" in k:
                names.add(k.get("name") or k["run"])
                runs += commands_of(st, raw)
    out = [f"{label} names a step ci.yml does not have: {n}"
           for label, table in (("excluded", rules.excluded), ("replayed", rules.replayed), ("serial", rules.serial),
                             ("needs", rules.needs))
           for n in table if n not in names]
    out += [f"local_commands names a command ci.yml does not run: {c}" for c in rules.local_commands if c not in runs]
    out += [f"{label} names a script ci.yml does not run: {s}"
            for label, table in (("never", rules.never), ("gh_is_data", rules.gh_is_data))
            for s in table if not any(s in r for r in runs)]
    return out


def plan(workflow: str, root: Path, body_file: Path | None, rules: Rules = LIVE) -> tuple[list[Step], str | None]:
    """(every step of every job, in ci.yml's order, an error that makes the plan underivable). A step repeated by a
    second half (gates-for-pr's SETUP_STEPS) appears once; every job outside `verify`'s halves is one NOT RUN line."""
    g = _gates()
    problems = g.workflow_problems(workflow)
    if problems:
        return [], f"ci.yml cannot be read soundly: {problems[0]}"
    halves, err = g.verify_halves(workflow)
    if err:
        return [], err
    blocks = g._pin().job_blocks(workflow)
    for job in halves:
        bad = steps_of(blocks[job])[1]
        if bad:
            return [], f"the job `{job}` cannot be read: {bad}"
    stale = stale_rules(workflow, rules)
    if stale:
        return [], stale[0]
    out: list[Step] = []
    seen: set[str] = set()
    for job in halves:
        for st, raw in steps_of(blocks[job])[0]:
            keys = g.step_keys(st)
            if "run" not in keys:
                out.append(Step(keys.get("name") or keys.get("uses", "(unnamed step)"), job, (),
                                "a `uses:` action: checkout, setup or cache"))
                continue
            name = keys.get("name") or keys["run"]
            if name in seen and name in g.SETUP_STEPS:
                continue
            seen.add(name)
            out.append(_one(name, job, st, raw, root, body_file, rules))
    if not any(s.argv for s in out):
        return [], "no step of `verify` can run here; a plan that finds nothing is not a pass"
    out += [Step(f"every step of the job `{j}`", j, (), g.OTHER_JOBS.get(j, "not one of the jobs `verify` joins"))
            for j in blocks if j not in halves]
    return out, None


# ── running ───────────────────────────────────────────────────────────────────────────────────────

ENV_KEPT = ("PATH", "LANG", "LC_ALL", "LC_CTYPE", "USER", "LOGNAME", "SHELL", "TERM", "TZ")
FAKE_GH = "#!/bin/sh\necho 'gh: refused by pre-ci-gates.py (no GitHub access here)' >&2\nexit 4\n"


def step_env(parent: dict[str, str], work: Path) -> dict[str, str]:
    """PURE. A step's environment, built from an ALLOW-list, so no token of any name reaches it. HOME and TMPDIR are
    the step's own; `gh` is a refusal; git gets no system config (where a credential helper lives) and no ssh."""
    env = {k: parent[k] for k in ENV_KEPT if k in parent}
    env.update(HOME=str(work / "home"), TMPDIR=str(work / "tmp"), GH_CONFIG_DIR=str(work / "home" / "gh"),
               PATH=f"{work / 'bin'}{os.pathsep}{parent.get('PATH', os.defpath)}",
               GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0", GIT_SSH_COMMAND="false")
    return env


class Done(NamedTuple):
    step: Step
    status: str
    rc: int | None
    secs: float
    log: Path


_LIVE_LOCK = threading.Lock()
_RUNNING: set = set()
_STOP = threading.Event()


def _kill_tree(p: subprocess.Popen) -> None:
    """Kill `p`'s process group, and the group of every descendant `ps` still links to it. A gate here starts each suite
    in its own session (check-selftest-counts.py), and those outlived the step's group on 2026-12-24.
    ⚠ BOUND: a process whose parent has already ended is no longer linked to `p`, so one in its own session lives on."""
    groups: set[int] = set()
    if p.poll() is None:         # read the tree BEFORE the kill: afterwards every child's parent is process 1
        try:
            ps = subprocess.run(["ps", "-axo", "pid=,ppid=,pgid="], capture_output=True, text=True, timeout=30).stdout
        except (OSError, subprocess.TimeoutExpired):
            ps = ""
        rows = [tuple(map(int, ln.split())) for ln in ps.splitlines()]
        tree, size = {p.pid}, 0
        while len(tree) > size:
            size = len(tree)
            tree |= {pid for pid, parent, _ in rows if parent in tree}
        groups = {pgid for pid, _, pgid in rows if pid in tree} - {p.pid, os.getpgrp()}
    _gates()._kill(p)
    for g in groups:
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(g, signal.SIGKILL)


def run_step(step: Step, root: Path, timeout: float, logs: Path, index: int) -> Done:
    """Run one step in its own process group, HOME and TMPDIR. Every way out is a status."""
    g = _gates()
    log = logs / f"{index:03d}-{re.sub(r'[^A-Za-z0-9]+', '-', step.name)[:60]}.log"
    work = Path(tempfile.mkdtemp(prefix="pci-"))
    start = time.monotonic()
    timed_out = False
    try:
        for d in ("home", "tmp", "bin"):
            (work / d).mkdir()
        (work / "bin" / "gh").write_text(FAKE_GH)
        (work / "bin" / "gh").chmod(0o755)
        argv = [sys.executable if a == "python3" and i == 0 else a for i, a in enumerate(step.argv)]
        with open(log, "wb") as out:
            try:
                with _LIVE_LOCK:
                    if _STOP.is_set():
                        return Done(step, "KILLED", None, 0.0, log)
                    p = subprocess.Popen(argv, cwd=root, stdout=out, stderr=subprocess.STDOUT,
                                         stdin=subprocess.DEVNULL, start_new_session=True,
                                         env=step_env(dict(os.environ), work))
                    _RUNNING.add(p)
            except OSError as e:
                out.write(f"pre-ci-gates: the step could not be started: {e}\n".encode())
                return Done(step, "CANNOT RUN", None, time.monotonic() - start, log)
            try:
                p.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
            finally:             # at the limit, on an interrupt, and after a normal end (a child it left behind)
                _kill_tree(p)
                _RUNNING.discard(p)
        rc = p.returncode
        status = g.status_of(0 if rc in step.ok else rc, timed_out)
        return Done(step, status, rc, time.monotonic() - start, log)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def run_all(steps: list[Step], root: Path, timeout: float, jobs: int, logs: Path, serial: dict[str, str]) -> list[Done]:
    """The parallel steps on `jobs` workers, then each `serial` step alone. Results in the plan's order."""
    order = {id(s): i for i, s in enumerate(steps)}
    together = [s for s in steps if s.name not in serial]
    done: list[Done] = []

    def go(s: Step) -> Done:
        d = run_step(s, root, timeout, logs, order[id(s)])
        print(f"  {d.status:<10} {d.secs:6.1f}s  {s.name}", flush=True)
        return d

    _STOP.clear()
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
        try:
            done += pool.map(go, together)
        except BaseException:
            with _LIVE_LOCK:     # an interrupt: nothing new starts, and nothing started is left running
                _STOP.set()
                for p in list(_RUNNING):
                    _kill_tree(p)
            raise
    done += [go(s) for s in steps if s.name in serial]
    return sorted(done, key=lambda d: order[id(d.step)])


# ── the report ────────────────────────────────────────────────────────────────────────────────────


def tail(log: Path) -> str:
    lines = log.read_text(errors="replace").rstrip().split("\n") if log.is_file() else []
    return "\n".join(f"    {ln[:300]}" for ln in lines[-TAIL_LINES:])


def final_line(tally: dict[str, int], not_run: int, dirty: int | None) -> str:
    """PURE. The counts. It speaks of the steps that ran and of nothing CI will do."""
    names = (("PASS", "passed"), ("FAIL", "failed"), ("CANNOT RUN", "CANNOT RUN"), ("TIMEOUT", "timed out"),
             ("KILLED", "killed"))
    text = "pre-ci-gates: " + " · ".join(f"{tally.get(s, 0)} {w}" for s, w in names
                                         if tally.get(s) or s in ("PASS", "FAIL")) + f" · {not_run} NOT RUN here"
    if dirty is None:
        return text + " · ⚠ git could not say whether the worktree is clean"
    if dirty:
        text += (f" · ⚠ the worktree is DIRTY ({dirty} path(s)): steps that read the commits did not see it, and "
                 f"steps that read files saw what a push would not send")
    return text


def _git(root: Path, *a: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, timeout=120)


def narrow(steps: list[Step], changed: set[str] | None, pinned: frozenset[str]) -> list[Step]:
    """PURE. The self-test counts step, cut to the suites whose OWN script the branch changed (`None`: git could not
    say). Its `--changed` follows imports and names, and on 2026-12-24 any one script reached 65 suites, over 240 s."""
    out = []
    for s in steps:
        if s.name == COUNTS and s.argv:
            own = sorted(n for n in pinned if changed is not None and f"scripts/{n}" in changed)
            why = "git could not list what this branch changed" if changed is None else \
                "this branch changes no script on check-selftest-counts.py's list"
            s = s._replace(argv=(*s.argv[:2], "--only", *own),
                           reason=f"ONLY the {len(own)} suite(s) whose own script changed; CI runs every suite") if own \
                else s._replace(argv=(), reason=why)
        out.append(s)
    return out


def _changed(root: Path) -> set[str] | None:
    counts = _load("_preci_counts", "check-selftest-counts.py")
    try:
        return counts.changed_paths(root, _gates()._merge_ready().BASE_REF)
    except counts.CannotScope:
        return None


def main(argv: list[str] | None = None, root: Path = ROOT, rules: Rules = LIVE) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "pre-ci-gates").split("\n")[0])
    ap.add_argument("--pr-body-file", type=Path, help="the body the PR will carry, for check-review-recorded")
    ap.add_argument("--list", action="store_true", help="print the plan and run nothing")
    ap.add_argument("--only", metavar="TEXT", help="only the steps whose name or command contains TEXT")
    ap.add_argument("--jobs", type=int, default=DEFAULT_JOBS)
    ap.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="seconds per step")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()

    def cannot(why: str) -> int:
        print(f"CANNOT RUN — {why}. Treat this as NOT RUN.")
        return 2

    if a.jobs < 1 or a.timeout <= 0:
        return cannot("--jobs must be at least 1 and --timeout more than 0")
    body = a.pr_body_file.resolve() if a.pr_body_file else None
    if body is not None and not body.is_file():
        return cannot(f"--pr-body-file {a.pr_body_file} is not a file")
    wf = root / _gates().WORKFLOW
    if not wf.is_file():
        return cannot(f"{_gates().WORKFLOW} is missing")
    steps, err = plan(wf.read_bytes().decode(errors="replace"), root, body, rules)
    if err:
        return cannot(err)
    steps = narrow(steps, _changed(root), _load("_preci_counts", "check-selftest-counts.py").POPULATION)
    if a.only:
        steps = [s for s in steps if a.only in s.name or a.only in " ".join(s.argv)]
    runs = [s for s in steps if s.argv]
    skipped = [s for s in steps if not s.argv]
    if a.list:
        for s in runs:
            print(f"RUN      {s.name}  `{' '.join(s.argv)[:120]}`" + (f" — {s.reason}" if s.reason else ""))
        for s in skipped:
            print(f"NOT RUN  {s.name} — {s.reason}")
        print(f"pre-ci-gates --list: {len(runs)} would run · {len(skipped)} would not · nothing ran")
        return 0
    if not runs:
        for s in skipped:
            print(f"NOT RUN  {s.name} — {s.reason}")
        return cannot("no step was selected" + (f" by --only {a.only!r}" if a.only else ""))
    base = _gates()._merge_ready().BASE_REF
    if _git(root, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}").returncode:
        return cannot(f"{base}, the local stand-in for the PR's base, does not resolve here")

    def dirty_paths() -> int | None:
        st = _git(root, "status", "--porcelain")
        return len(st.stdout.splitlines()) if st.returncode == 0 else None

    dirty = dirty_paths()
    logs = Path(tempfile.mkdtemp(prefix="pre-ci-gates-logs-"))
    start = time.monotonic()
    print(f"pre-ci-gates: {len(runs)} steps, {a.jobs} at a time · logs {logs} (kept unless all pass)", flush=True)
    done = run_all(runs, root, a.timeout, a.jobs, logs, rules.serial)
    print("\n| step | result | seconds |\n|---|---|---|")
    for d in done:
        print(f"| {d.step.name}{f' ({d.step.reason})' if d.step.reason else ''} | {d.status}{f' (rc {d.rc})' if d.rc else ''} | {d.secs:.1f} |")
    for s in skipped:
        print(f"| {s.name} | NOT RUN: {s.reason} | |")
    tally: dict[str, int] = {}
    for d in done:
        tally[d.status] = tally.get(d.status, 0) + 1
        if d.status != "PASS":
            print(f"\n{d.status} — {d.step.name} (rc {d.rc}, {d.secs:.1f}s) · {d.log}\n{tail(d.log)}")
    if set(tally) == {"PASS"}:
        shutil.rmtree(logs, ignore_errors=True)
    print(f"\ntotal {time.monotonic() - start:.0f}s")
    after = dirty_paths()
    print(final_line(tally, len(skipped), None if dirty is None or after is None else max(dirty, after)))
    return _gates().exit_code(tally)


def self_test() -> int:
    with fixture_git.isolated():
        return _self_test_body()


WF = """\
on: [pull_request]
jobs:
  verify-1:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v4
      - name: Install dependencies
        run: fixture-setup ci
      - name: ok one
        run: python3 scripts/ok.py --self-test
      - name: hook suite
        run: bash hooks/h.sh --self-test
      - name: typecheck
        run: npx tsc --noEmit
      - name: slow suite
        run: python3 scripts/slow.py --self-test
      - name: alert suite
        run: python3 scripts/alert.py --self-test
      - name: three is fine
        run: |
          # a comment
          set +e
          python3 scripts/three.py
          rc=$?
          if [ "$rc" -eq 3 ]; then exit 0; fi
          exit "$rc"
  verify-2:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v4
      - name: Install dependencies
        run: fixture-setup ci
      - name: pr only
        if: github.event_name == 'pull_request'
        run: python3 scripts/ok.py --base "origin/$GITHUB_BASE_REF"
      - name: push only
        if: github.event_name == 'push'
        run: python3 scripts/ok.py --base x
      - name: pr and more
        if: github.event_name == 'pull_request' && always()
        run: python3 scripts/ok.py --base y
      - name: one in a block
        run: |
          python3 scripts/ok.py --block
      - name: two in a block
        run: |
          python3 scripts/ok.py --first
          python3 scripts/ok.py --second
      - name: Roadmap test counts match the suite
        run: python3 scripts/ok.py --results jest-results.json
      - name: Declared self-test counts match the suites
        run: python3 scripts/ok.py
      - name: with a secret
        env:
          BODY: x
        run: python3 scripts/ok.py --env
      - name: an expression
        run: python3 scripts/ok.py --sha ${{ github.sha }}
      - name: a pipe
        run: python3 scripts/ok.py | tee out
      - name: new unknown tool
        run: curl -X POST https://example.com
      - name: talks to github
        run: python3 scripts/talks.py --scan
      - name: talks to github, suite
        run: python3 scripts/talks.py --self-test
      - name: only names github
        run: python3 scripts/names.py --scan
      - name: review recorded
        if: github.event_name == 'pull_request'
        env:
          BODY: ${{ github.event.pull_request.body }}
        run: |
          printf '%s' "$BODY" > body.md
          python3 scripts/check-review-recorded.py --base "origin/$GITHUB_BASE_REF" \\
            --pr-body-file body.md
  verify:
    needs: [verify-1, verify-2]
    if: always()
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
      - name: Every half of verify succeeded
        env:
          NEEDS: ${{ toJSON(needs) }}
        run: python3 scripts/gates-for-pr.py --results
  mutation-sweep:
    runs-on: ubuntu-latest
    steps:
      - name: red alert
        run: python3 scripts/alert.py
"""

FX = Rules(never={"scripts/alert.py": "it writes a GitHub issue"},
           excluded={"slow suite": "slow: 90 s"},
           local_commands={"bash hooks/h.sh --self-test": "", "npx tsc --noEmit": "node_modules/.bin/tsc"},
           replayed={"three is fine": ('if [ "$rc" -eq 3 ]; then', (0, 3))},
           serial={"one in a block": "writes the tree"}, needs={},
           gh_is_data={"scripts/names.py": "data only"})

# A small one for the runs of `main`, so a wrong selection rule reddens its own case above and not these.
# ⛔ `main` RUNS this workflow's steps, and under a mutant any of them, so it names only stub scripts. On 2026-12-24 a
# mutant ran a fixture's `npm ci`, which emptied a real node_modules reached through a symlink above the fixture.
WF_MAIN = """\
jobs:
  verify-1:
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v4
      - name: alone
        run: python3 scripts/alone.py
      - name: slow suite
        run: python3 scripts/slow.py --self-test
      - name: alert suite
        run: python3 scripts/alert.py --self-test
  verify-2:
    timeout-minutes: 30
    steps:
      - name: ok one
        run: python3 scripts/ok.py --self-test
      - name: bad suite
        run: python3 scripts/bad.py --self-test
      - name: nap
        run: python3 scripts/nap.py
  verify:
    needs: [verify-1, verify-2]
    if: always()
    timeout-minutes: 5
    steps:
      - name: Every half of verify succeeded
        run: python3 scripts/gates-for-pr.py --results
"""
FX_MAIN = Rules(never={"scripts/alert.py": "it writes a GitHub issue"}, excluded={"slow suite": "slow: 90 s"},
                local_commands={}, replayed={}, serial={"alone": "writes the tree"}, needs={}, gh_is_data={})

# Each stub leaves a file in ../ran, so a case can tell which steps RAN from which were only listed.
STUB = """\
import json, os, subprocess, sys, time
from pathlib import Path
ran = Path.cwd().parent / "ran"
t0 = time.time()
"""
STUB_END = """
(ran / (Path(__file__).stem + "".join(a for a in sys.argv[1:2]))).write_text(json.dumps([t0, time.time()]))
sys.exit(RC)
"""


def _fixture_repo(tmp: Path, bodies: dict[str, tuple[str, int]], workflow: str) -> Path:
    repo = tmp / "repo"
    (repo / "scripts").mkdir(parents=True)
    (repo / "hooks").mkdir()
    (tmp / "ran").mkdir()
    (repo / _gates().WORKFLOW).parent.mkdir(parents=True)
    (repo / _gates().WORKFLOW).write_text(workflow)
    (repo / "hooks" / "h.sh").write_text("exit 0\n")
    for name, (body, rc) in bodies.items():
        (repo / "scripts" / f"{name}.py").write_text(STUB + body + STUB_END.replace("RC", str(rc)))
    env = fixture_git.env(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com", GIT_COMMITTER_NAME="t",
                          GIT_COMMITTER_EMAIL="t@example.com")
    for args in (["init", "-q", "-b", "work"], ["add", "."], ["commit", "-q", "-m", "x"],
                 ["update-ref", "refs/remotes/origin/master", "HEAD"]):
        subprocess.run(["git", *args], cwd=repo, env=env, check=True, capture_output=True)
    return repo


def _gone(pid_file: Path) -> bool:
    """Whether the process whose pid is in the file is dead within 5 s."""
    if not pid_file.is_file():
        return False
    end = time.monotonic() + 5
    while time.monotonic() < end:
        try:
            os.kill(int(pid_file.read_text()), 0)
        except ProcessLookupError:
            return True
        time.sleep(0.05)
    return False


def _self_test_body() -> int:
    results: list[bool] = []

    def case(name: str, got, want) -> None:
        results.append(got == want)
        if got != want:
            print(f"  [FAIL] {name}\n       got:  {got!r}\n       want: {want!r}")

    tmp = Path(tempfile.mkdtemp(prefix="pre-ci-gates-test-"))
    try:
        _plan_cases(case, tmp)
        _run_cases(case, tmp)
        _main_cases(case, tmp)
        _live_cases(case)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"{sum(results)}/{len(results)} cases passed")
    return 0 if all(results) else 1


STUBS = {"ok": ("", 0), "slow": ("", 0), "alert": ("", 0), "three": ("", 3), "names": ('X = "gh"', 0),
         "talks": ('X = ["gh", "issue"]', 0), "check-review-recorded": ("", 0)}


def _plan_cases(case, tmp: Path) -> None:
    root = _fixture_repo(tmp / "plan", STUBS, WF)
    body = tmp / "body.md"
    body.write_text("text")

    def steps(wf: str = WF, body_file: Path | None = None, at: Path = root) -> dict[str, Step]:
        got, err = plan(wf, at, body_file, FX)
        return {s.name: s for s in got} if err is None else {}

    def error(wf: str = WF, rules: Rules = FX) -> str:
        return plan(wf, root, None, rules)[1] or "no error"

    def why(name: str) -> tuple:
        return p[name].argv, p[name].reason

    p = steps()
    case("a plain fast step runs, and each half of verify is read", [bool(p[n].argv) for n in ("ok one", "one in a block")],
         [True, True])
    case("every step that is not selected is listed, with a reason",
         [n for n, s in p.items() if not s.argv and not s.reason]
         + [n for n in ("Install dependencies", "typecheck", "slow suite", "alert suite", "push only", "a pipe",
                        "new unknown tool", "review recorded", "actions/checkout@v4") if n not in p], [])
    case("a step in the never list does not run even as a self-test", why("alert suite"), ((), "it writes a GitHub issue"))
    case("an excluded step does not run, and carries its written reason", why("slow suite"), ((), "slow: 90 s"))
    case("a step that needs CI's own output file does not run", why("Roadmap test counts match the suite"),
         ((), _gates().NOT_LOCAL["Roadmap test counts match the suite"]))
    case("a step for another event does not run", why("push only"), ((), "it runs only when `github.event_name == 'push'`"))
    case("a condition that only CONTAINS the pull-request test does not run", p["pr and more"].argv, ())
    case("CI's base ref is replaced by origin/master", p["pr only"].argv,
         ("python3", "scripts/ok.py", "--base", "origin/master"))
    case("a step that sets `env:` does not run", why("with a secret"),
         ((), "it carries `env:`, which changes what runs or how its result is read"))
    case("an unresolved expression does not run, and says so", why("an expression"),
         ((), "it holds a `${{ }}` expression, which only GitHub resolves"))
    case("shell syntax does not run", p["a pipe"].argv, ())
    case("an unknown command does not run", p["new unknown tool"].argv, ())
    case("a block of one Python command runs, a block of two does not",
         (p["one in a block"].argv, p["two in a block"].argv), (("python3", "scripts/ok.py", "--block"), ()))
    case("a script that calls gh does not run outside its self-test", p["talks to github"].argv, ())
    case("the self-test of a script that calls gh runs", p["talks to github, suite"].argv,
         ("python3", "scripts/talks.py", "--self-test"))
    case("a script recorded as only naming gh runs", p["only names github"].argv, ("python3", "scripts/names.py", "--scan"))
    case("an api.github.com address counts as calling GitHub",
         [bool(x) for x in (gh_reason(("python3", "scripts/x.py", "--go"), "u = 'https://api.github.com/x'", FX),
                            gh_reason(("python3", "scripts/x.py", "--stop"), "u = 1", LIVE))], [True, False])
    case("a local command runs only where the file it needs exists", (p["typecheck"].argv, p["hook suite"].argv),
         ((), ("bash", "hooks/h.sh", "--self-test")))
    with_tsc = tmp / "with-tsc"
    (with_tsc / "node_modules/.bin").mkdir(parents=True)
    (with_tsc / "node_modules/.bin/tsc").write_text("")
    case("with the file present the same local command is selected", steps(at=with_tsc)["typecheck"].argv,
         ("npx", "tsc", "--noEmit"))
    scoped = p["Declared self-test counts match the suites"]
    case("a scoped step says it is scoped, and takes gates-for-pr's arguments", (scoped.argv[2:], "SCOPED" in scoped.reason),
         (("--changed", "--base", "origin/master"), True))
    case("without a list of changed files the self-test counts step does not run", narrow([scoped], None, frozenset())[0].argv, ())
    case("only a changed script that is on the list is named",
         [narrow([scoped], {"scripts/a.py", "scripts/b.py", "lib/c.ts"}, frozenset(pinned))[0].argv[2:]
          for pinned in (("a.py", "z.py"), ("z.py",))], [("--only", "a.py"), ()])
    case("only the self-test counts step is narrowed", narrow([p["ok one"]], None, frozenset()), [p["ok one"]])
    case("a replayed block keeps the exit codes CI reads as green", (p["three is fine"].argv, p["three is fine"].ok),
         (("python3", "scripts/three.py"), (0, 3)))
    case("a replayed block whose exit-code line changed does not run",
         steps(WF.replace('"$rc" -eq 3', '"$rc" -eq 4'))["three is fine"].argv, ())
    case("check-review-recorded without a body does not run, and asks for one", why("review recorded"),
         ((), "it reads the PR body: pass --pr-body-file <path>"))
    case("check-review-recorded runs against the given body", steps(body_file=body)["review recorded"].argv,
         ("python3", "scripts/check-review-recorded.py", "--base", "origin/master", "--pr-body-file", str(body)))
    listed = plan(WF, root, None, FX)[0]
    case("a setup step both halves repeat is listed once", [s.name for s in listed].count("Install dependencies"), 1)
    case("each job outside the halves is listed and never selected",
         [(s.job, s.argv) for s in listed if s.name.startswith("every step of the job")], [("verify", ()), ("mutation-sweep", ())])

    case("a step whose needed file is absent does not run, and runs where the file is",
         [bool(s.argv) for need in ("no/such/file", "scripts/ok.py")
          for s in plan(WF, root, None, FX._replace(needs={"ok one": need}))[0] if s.name == "ok one"], [False, True])
    for label, value in (("excluded", {"gone": "r"}), ("replayed", {"gone": ("x", (0,))}), ("serial", {"gone": "r"}), ("needs", {"gone": "f"}),
                         ("local_commands", {"gone": ""}), ("never", {"gone": "r"}), ("gh_is_data", {"gone": "r"})):
        err = error(rules=FX._replace(**{label: {**getattr(FX, label), **value}}))
        case(f"a stale {label} entry refuses the plan", (err.split(" ")[0], err.endswith(": gone")), (label, True))
    case("a workflow the shared reader calls unsound refuses the plan",
         error(WF.replace("run: fixture-setup ci", "run: fixture-setup ci\r", 1)).startswith("ci.yml cannot be read soundly: "), True)
    case("a `verify` that needs a job ci.yml does not define refuses the plan",
         error(WF.replace("[verify-1, verify-2]", "[verify-1, verify-9]")),
         "`verify` needs `verify-9`, which the workflow does not define")
    odd = "    steps:\n      - name: a\n        run: x\n      ? odd\n"
    case("a line where a step should start, that the reader opened no step for, is an error",
         [steps_of(odd)[1], steps_of(odd.replace("      ? odd\n", ""))[1], steps_of("    x: 1\n")[1]],
         ["it holds 2 step line(s) and the reader opened 1", None, "it has no `steps:` list this reader can place"])
    err = error(WF.replace("      - name: slow suite\n", "      ? odd\n      - name: slow suite\n"))
    case("a half with an unread step refuses the plan", err.split(": it holds")[0], "the job `verify-1` cannot be read")
    none = FX._replace(excluded={n: "r" for n, s in p.items() if s.argv or n == "slow suite"})
    case("a plan that selects nothing is an error, not an empty pass", error(rules=none),
         "no step of `verify` can run here; a plan that finds nothing is not a pass")


def _run_cases(case, tmp: Path) -> None:
    child = 'p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"]); ' \
            '(ran / "PID").write_text(str(p.pid))\n'
    repo = _fixture_repo(tmp / "run", {
        "ok": ("", 0), "bad": ('print("the reason it failed")', 1), "cannot": ("", 2), "three": ("", 3),
        "nap": ("time.sleep(0.6)", 0), "nap2": ("time.sleep(0.6)", 0), "alone": ("time.sleep(0.1)", 0),
        "hang": (child.replace("PID", "hang.pid") + "time.sleep(60)", 0), "leaves": (child.replace("PID", "leaves.pid"), 0),
        "escapes": (child.replace("PID", "escapes.pid").replace("Popen(", "Popen(start_new_session=True, args=")
                    + "time.sleep(60)", 0),
        "env": ('(ran / "env.json").write_text(json.dumps(dict(os.environ)))\n'
                '(ran / "gh.rc").write_text(str(subprocess.run(["g" + "h", "api"], capture_output=True).returncode))', 0)}, WF)
    ran, logs = tmp / "run" / "ran", tmp / "logs"
    logs.mkdir()

    def st(name: str, ok: tuple[int, ...] = (0,)) -> Step:
        return Step(name, "j", ("python3", f"scripts/{name}.py"), "", ok)

    got = [run_step(st(n), repo, 30, logs, i) for i, n in enumerate(("ok", "bad", "cannot", "three"))]
    case("exit 0, 1, 2 and 3 are PASS, FAIL, CANNOT RUN and FAIL", [(d.status, d.rc) for d in got],
         [("PASS", 0), ("FAIL", 1), ("CANNOT RUN", 2), ("FAIL", 3)])
    case("an exit code CI's step reads as green is a PASS", run_step(st("three", (0, 3)), repo, 30, logs, 5).status, "PASS")
    case("a failed step's output is in its log, and a missing log is an empty tail",
         (tail(got[1].log), tail(logs / "none.log")), ("    the reason it failed", ""))
    d = run_step(st("hang"), repo, 3, logs, 6)
    case("a step over its limit is TIMEOUT", (d.status, d.secs < 30), ("TIMEOUT", True))
    case("a child of a timed-out step is killed with it", _gone(ran / "hang.pid"), True)
    run_step(st("escapes"), repo, 3, logs, 10)
    case("a child in its OWN session is killed at the limit too", _gone(ran / "escapes.pid"), True)
    d = run_step(st("ok"), tmp / "no-such-dir", 30, logs, 8)
    case("a step that cannot be started is CANNOT RUN, and the log says why",
         (d.status, "could not be started" in d.log.read_text()), ("CANNOT RUN", True))
    (tmp / "logs2").mkdir()
    d = run_step(st("leaves"), repo, 30, tmp / "logs2", 7)
    case("a child left behind by a step that passed is killed", (d.status, _gone(ran / "leaves.pid")), ("PASS", True))

    os.environ["GH_TOKEN"] = os.environ["A_NEW_SECRET"] = "x"      # isolated() restores the environment
    run_step(st("env"), repo, 30, logs, 9)
    env = json.loads((ran / "env.json").read_text())
    case("no token, under any name, reaches a step", [k for k in ("GH_TOKEN", "A_NEW_SECRET") if k in env], [])
    case("a step's HOME is its own temporary directory, removed afterwards",
         (env.get("HOME") not in (None, os.environ.get("HOME")), Path(env.get("HOME", "/")).exists()), (True, False))
    case("a step's TMPDIR is its own, removed afterwards",
         (env.get("TMPDIR") not in (None, os.environ.get("TMPDIR")), Path(env.get("TMPDIR", "/")).exists()), (True, False))
    case("`gh` is the refusal, whatever the machine has installed", (ran / "gh.rc").read_text(), "4")
    case("git gets no system config, no prompt and no ssh",
         [step_env({"PATH": "/x"}, tmp).get(k) for k in ("GIT_CONFIG_NOSYSTEM", "GIT_TERMINAL_PROMPT", "GIT_SSH_COMMAND")],
         ["1", "0", "false"])
    case("the refusal comes first on PATH, before the caller's own",
         step_env({"PATH": "/y", "HTTPS_PROXY": "z"}, Path("/w"))["PATH"], f"/w/bin{os.pathsep}/y")

    def span(name: str) -> list[float]:
        return json.loads((ran / name).read_text())

    with contextlib.redirect_stdout(io.StringIO()):
        done = run_all([st("alone"), st("nap"), st("nap2")], repo, 30, 3, logs, {"alone": "writes the tree"})
    case("results come back in the plan's order", [d.step.name for d in done], ["alone", "nap", "nap2"])
    case("a serial step starts after every parallel step has ended", span("alone")[0] >= max(span("nap")[1], span("nap2")[1]),
         True)
    other = _fixture_repo(tmp / "other", {"nap": ("time.sleep(0.3)", 0), "nap2": ("time.sleep(0.3)", 0),
                                          "hang": ("time.sleep(60)", 0)}, WF)
    with contextlib.redirect_stdout(io.StringIO()):
        done = run_all([st("nap"), st("nap2"), st("hang")], other, 4, 1, tmp / "logs2", {})
    a, b = (json.loads((tmp / "other" / "ran" / n).read_text()) for n in ("nap", "nap2"))
    case("with one job the steps run one after another, and the limit reaches each",
         (b[0] >= a[1], [d.status for d in done]), (True, ["PASS", "PASS", "TIMEOUT"]))
    _STOP.set()
    try:
        case("after an interrupt nothing new starts", run_step(st("ok"), repo, 30, logs, 10).status, "KILLED")
    finally:
        _STOP.clear()


def _main_cases(case, tmp: Path) -> None:
    wf = WF_MAIN
    repo = _fixture_repo(tmp / "main", {**STUBS, "bad": ('print("the reason it failed")', 1), "cannot": ("", 2),
                                        "alone": ("", 0), "nap": ("time.sleep(1)", 0)}, wf)
    ran = tmp / "main" / "ran"

    def cli(*argv: str, root: Path = repo) -> tuple[int, str]:
        for x in ran.iterdir():
            x.unlink()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main([*argv], root=root, rules=FX_MAIN)
        return rc, buf.getvalue()

    case("the workflow whose steps are run here names only stub scripts",
         [c for c in re.findall(r"run: (.*)", wf) if not c.startswith("python3 scripts/")], [])
    rc, out = cli("--list")
    case("--list runs nothing and names every step",
         (rc, list(ran.iterdir()), "NOT RUN  slow suite — slow: 90 s" in out,
          "RUN      ok one  `python3 scripts/ok.py --self-test`" in out), (0, [], True, True))
    rc, out = cli()
    case("a failure is exit 1, and the end of its output is printed", (rc, "    the reason it failed" in out), (1, True))
    case("the selected steps ran and no other did", sorted(x.name for x in ran.iterdir()),
         ["alone", "bad--self-test", "nap", "ok--self-test"])
    alone, nap = (json.loads((ran / n).read_text()) for n in ("alone", "nap"))
    case("a run keeps its serial steps apart from the others", alone[0] >= nap[1], True)
    case("the final line gives the counts and speaks only of this run", out.rstrip().split("\n")[-1],
         "pre-ci-gates: 3 passed · 1 failed · 4 NOT RUN here")
    case("the table lists a step that ran and one that did not",
         ("| slow suite | NOT RUN: slow: 90 s | |" in out, "| bad suite | FAIL (rc 1) | " in out), (True, True))
    rc, out = cli("--only", "ok one")
    case("--only runs the matching steps alone, and all passing is exit 0",
         (rc, "pre-ci-gates: 1 passed · 0 failed · 0 NOT RUN here" in out), (0, True))
    counts = wf.replace("name: ok one\n        run: python3 scripts/ok.py --self-test", f"name: {COUNTS}\n        run: python3 scripts/ok.py")
    (repo / _gates().WORKFLOW).write_text(counts)
    own = [cli("--list", "--only", "Declared")[1]]
    (repo / "scripts" / "check-docs.py").write_text("")
    own.append(cli("--list", "--only", "Declared")[1])
    (repo / "scripts" / "check-docs.py").unlink()
    (repo / _gates().WORKFLOW).write_text(wf)
    case("the self-test counts step takes the scripts this branch changed, and no others",
         [o.split("`")[1] if "`" in o else o.split(" — ")[0] for o in own],
         [f"NOT RUN  {COUNTS}", "python3 scripts/ok.py --only check-docs.py"])
    rc, out = cli("--only", "nap", "--timeout", "0.3")
    case("--timeout reaches the steps, and a step over it is exit 2", (rc, "1 timed out" in out), (2, True))
    (repo / _gates().WORKFLOW).write_text(wf.replace("scripts/ok.py --self-test", "scripts/cannot.py --self-test"))
    rc, out = cli("--only", "ok one")
    case("a step that answers CANNOT RUN is shown as such and is exit 2", (rc, "0 passed · 0 failed · 1 CANNOT RUN" in out),
         (2, True))
    case("a dirty worktree is a warning in the final line", "the worktree is DIRTY (1 path(s))" in out.rstrip().split("\n")[-1],
         True)
    case("a worktree git cannot read is a warning too",
         final_line({"PASS": 1}, 0, None).endswith("⚠ git could not say whether the worktree is clean"), True)
    case("the final line counts every status that is not a pass", final_line({"FAIL": 2, "TIMEOUT": 1, "KILLED": 3}, 4, 0),
         "pre-ci-gates: 0 passed · 2 failed · 1 timed out · 3 killed · 4 NOT RUN here")
    (repo / _gates().WORKFLOW).write_text(wf)

    def refused(*argv: str, root: Path = repo) -> tuple[int, bool, int]:
        try:
            rc, out = cli(*argv, root=root)
        except Exception as e:
            return -1, False, len(repr(e))
        return rc, "CANNOT RUN — " in out, len(list(ran.iterdir()))

    no = (2, True, 0)
    case("--only that matches nothing is CANNOT RUN", refused("--only", "no such step"), no)
    case("--jobs below 1 is refused", refused("--jobs", "0"), no)
    case("a limit of no time is refused", refused("--timeout", "0"), no)
    case("a PR body file that is missing is refused", refused("--pr-body-file", str(tmp / "nope.md")), no)
    case("a root with no workflow is refused", refused(root=tmp), no)
    (repo / _gates().WORKFLOW).write_text(wf.replace("slow suite", "renamed"))
    rc, out = cli()
    case("a plan error stops the run, and is what it prints",
         (rc, "CANNOT RUN — excluded names a step ci.yml does not have: slow suite" in out, list(ran.iterdir())), (2, True, []))
    (repo / _gates().WORKFLOW).write_text(wf)
    subprocess.run(["git", "update-ref", "-d", "refs/remotes/origin/master"], cwd=repo, env=fixture_git.env(), check=True)
    case("a missing origin/master is refused", refused(), no)


def _live_cases(case) -> None:
    text = (ROOT / _gates().WORKFLOW).read_text()
    steps, err = plan(text, ROOT, None)
    case("the real ci.yml yields a plan", err, None)
    picked = {s.name: s.argv for s in steps if s.argv}
    # An independent list, written by hand: the red of 2026-12-22 (PR #795) and one step of each other kind.
    wanted = {"Every parameter of a function under test is varied by its cases": ("python3", "scripts/check-fixture-variation.py"),
              "ask store (pull request)": ("python3", "scripts/check-ask-store.py", "--base", "origin/master"),
              "Declared self-test counts match the suites":
                  ("python3", "scripts/check-selftest-counts.py", "--changed", "--base", "origin/master"),
              "check-inventory (live)": ("python3", "scripts/check-inventory.py"),
              "block-default-branch-push hook self-test": ("bash", ".claude/hooks/block-default-branch-push.sh", "--self-test")}
    case("the real ci.yml yields the steps named here by hand", {n: picked.get(n) for n in wanted}, wanted)
    planted = text.replace("run: python3 scripts/gates-for-pr.py --self-test", "run: python3 scripts/sweep-red-alert.py --self-test", 1)
    case("sweep-red-alert never runs: not from the real ci.yml, and not when moved into a half of verify",
         ("scripts/sweep-red-alert.py" in text, planted != text,
          [s.name for wf in (text, planted) for s in plan(wf, ROOT, None)[0] if any("sweep-red-alert" in a for a in s.argv)]),
         (True, True, []))


if __name__ == "__main__":
    sys.exit(main())
