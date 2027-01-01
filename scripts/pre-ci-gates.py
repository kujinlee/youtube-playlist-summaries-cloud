#!/usr/bin/env python3
"""Run, locally and before a push, the fast steps of CI's `verify`. ONE command (backlog #1024).

    python3 scripts/pre-ci-gates.py                        # run every selected step
    python3 scripts/pre-ci-gates.py --pr-body-file <path>  # ...and check-review-recorded against that PR body
    python3 scripts/pre-ci-gates.py --list                 # the plan; runs nothing
    python3 scripts/pre-ci-gates.py --only <text>          # the steps whose name or command contains <text>
    python3 scripts/pre-ci-gates.py --self-test            # 114 cases

    0 = every step that ran PASSED   1 = a step FAILED
    2 = CANNOT RUN: the plan could not be derived, nothing ran, or a step ended CANNOT RUN / TIMEOUT / KILLED

WHY. On 2026-12-22 two branches went red in CI on steps a laptop runs in seconds (PR #795 check-fixture-variation,
PR #796 check-review-recorded). The steps are DERIVED from ci.yml on every run, over each job `verify` joins.

SHARED with `gates-for-pr.py`: the halves, workflow soundness, local scoping, statuses. HOW IT DIFFERS: that one runs
every Python gate serially plus the mutation slices of moved files, in the caller's own environment; this one leaves
out what is slow, runs in parallel in an isolated environment, and takes the PR body. A quick check, not a replacement.

WHAT MAY RUN is an allow rule; anything else is listed NOT RUN with its reason, so a step added to ci.yml tomorrow is
either plainly runnable or visibly absent. A line at job or step depth that `unknown_line` does not know refuses the plan:
  * EVERY line of the step is read: it matches `STEP`, or the step's whole text equals its entry in `LIVE.replayed`;
  * its command is one `python3 scripts/<x>.py ...` with plain arguments, or is in `LIVE.local_commands`;
  * a Python script runs as `--self-test` alone, or holds no `gh` or github.com in a string, or is in `LIVE.names_gh`;
  * it runs with no GitHub token, an empty HOME and `gh` replaced by a refusal, and git gets no credential helper
    (the repository's own config included) and refuses every transport but local files.
⚠ BOUND, GitHub: only that one script's strings are read, not what it imports or builds from parts. A `gh` started by an
absolute path is not stopped by the refusal on PATH, only by having no credentials. A token inside `.git/config` can
still be read by a program that opens the file, and an anonymous network call is not stopped.
⚠ BOUND, writes: a step runs with your permissions. The last line says so when git sees this worktree change during the
run (its status, or the content of a tracked file). A write to an ignored file, to an untracked file that was there
before, a new file in a folder that was already untracked, outside this worktree, or one that was undone, is NOT reported.
⚠ BOUND, the plan: nothing is fetched, so `origin/master` is as old as the last fetch. A workflow- or job-level `env:`
or `defaults:` is not reproduced. The steps run in THIS worktree on this machine's tools, not on a clean Ubuntu checkout.
A line that only looks like a step, inside a multi-line quoted value, would be read as one.
`excluded`, `needs` and `NOT_LOCAL` go by step NAME: give such a step another command and it is still listed NOT RUN, with a
reason written for the old one.
"""

from __future__ import annotations

import argparse
import ast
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
from collections.abc import Iterable
from pathlib import Path
from typing import NamedTuple

import fixture_git

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TIMEOUT = 240            # a step that has its own `timeout-minutes` in ci.yml gets twice that instead
DEFAULT_JOBS = 4
TAIL_LINES = 25
COUNTS_RUN = "python3 scripts/check-selftest-counts.py --jobs 4"     # the one step run narrower than CI, and only as this command
SCOPED = "SCOPED to the scripts this branch changed; CI runs it in full"


class Rules(NamedTuple):
    """Every hand-written list the plan uses. Each key must match a step of ci.yml, or the plan is refused."""
    never: dict[str, str]                       # script -> reason. In ANY job; never runs, whatever its arguments
    excluded: dict[str, str]                    # step name -> reason
    local_commands: dict[str, str]              # exact non-Python command -> a file it needs ("" = none)
    replayed: dict[str, tuple[str, str, tuple[int, ...]]]  # step name -> (its whole text, what runs here, codes that pass)
    serial: dict[str, str]                      # step name -> why it may not run beside another step
    needs: dict[str, str]                       # step name -> a file it cannot run without; absent here = NOT RUN
    names_gh: dict[str, str]                    # command whose script holds `gh` or github.com -> why it calls neither


# WHAT IS SLOW: a step that took 40 s or more on 2026-12-24, one at a time, stopped at 60 s (one at 240), on 12 CPUs shared
# with other agents (load average 7 to 76; read each number as "at the load beside it", not as the step's own cost).
# Four such steps RUN all the same, because each reads the whole repository and no other step answers for it: the
# parameter-variation gate (the red of PR #795), the self-test counts, the component map and the decision scheme.
# A slow self-test left out here is still run when the branch changes ITS script, by the self-test counts step (see
# `narrow`). A change to a library it imports is not covered.
LIVE = Rules(
    never={"scripts/sweep-red-alert.py": "it writes a label and an issue on GitHub; never run it from here"},
    excluded={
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
    replayed={
        "check-inventory (live)": ("""\
        run: |
          set +e
          python3 scripts/check-inventory.py
          rc=$?
          if [ "$rc" -eq 3 ]; then echo "::warning::check-inventory rc 3: the D1 checkpoint fired, unanswered or answered over a different checkpoint, and its ask is open (owner's stop, not a CI failure)"; exit 0; fi
          exit "$rc\"""", "python3 scripts/check-inventory.py", (0, 3)),
        "check-review-recorded (PR only)": ("""\
        if: github.event_name == 'pull_request'
        env:
          BODY: ${{ github.event.pull_request.body }}
        run: |
          printf '%s' "$BODY" > /tmp/review-pr-body.md
          python3 scripts/check-review-recorded.py \\
            --base "origin/$GITHUB_BASE_REF" --pr-body-file /tmp/review-pr-body.md""",
                                            "python3 scripts/check-review-recorded.py --base origin/master --pr-body-file BODY_FILE", (0,)),
    },
    serial={"Reader sentences guard self-test": "it writes fixture files in .claude/hooks, which other steps read"},
    needs=dict.fromkeys(("build-shipped-corpus self-test", "shipping-set declaration is closed"),
                        "node_modules/markdown-it/dist/markdown-it.min.js"),
    names_gh={
        "scripts/check-fixture-variation.py": "the names of parameters called `gh`; it starts no process",
        "scripts/check-page-links.py --sources": "a self-test string; this mode reads the generators' text and returns",
        "scripts/check-reference-namespace.py --base origin/master": "a self-test string; it starts only `git`",
    },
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
    limit: float = 0             # seconds, twice the step's own `timeout-minutes`; 0 = the run's `--timeout`


# THE ONLY SHAPE THAT IS READ, as ci.yml writes its steps today: `name:`, perhaps `if:` and `timeout-minutes:`, then `run:`
# with one command, on its line or alone in a `|` block. Every raw line must match, so a quoted key, a continued line, an
# `env:` or a wide dash is NOT RUN, never half read. `isprintable()` also refuses a tab, a no-break space and U+2028.
_TEXT = r"[A-Za-z0-9](?:(?!: ).)*(?<![: ])"            # plain YAML on one line: no quote, `&`, `*`, `{` or `|` opens it
_NOTE = r"(?: *(?:#.*)?\n)*"                           # blank and comment lines, only between keys
STEP = re.compile(rf"      - name: {_TEXT}\n{_NOTE}(?:        if: (?P<cond>{_TEXT})\n{_NOTE})?"
                  rf"(?:        timeout-minutes: (?P<minutes>\d+)\n{_NOTE})?"
                  rf"        run: (?:\|\n          )?(?P<command>{_TEXT})")
NOT_READ = "not a shape this script reads"
PLAIN_COMMAND = re.compile(r"""[A-Za-z0-9 "'=,./:_-]+""")
CALLS_GH = re.compile(r"(?<![\w-])gh(?![\w-])|github\.com")


def steps_of(block: str) -> tuple[list[list[str]], str | None]:
    """PURE. (each step's raw lines, an error) for one job's text. A step runs from its `- ` at indent 6 to the next;
    `unknown_line` has refused every other line that could open one."""
    _, found, body = f"\n{block}".partition("\n    steps:\n")
    lead, *steps = re.split(r"\n(?=      - )", f"\n{body}")
    if not found or not steps or re.search(r"^ *[^ #\n]", lead, re.M):
        return [], "it has no `steps:` list this reader can place"
    return [s.split("\n") for s in steps], None


def unknown_line(workflow: str, jobs: Iterable[str]) -> str | None:
    """PURE. The first line of `jobs:` that is no shape the splitters know: shallower than a job's keys it must open one of
    `jobs`; after `    steps:`, at a step's depth or shallower, it must open a step on that line. Else it would be read as
    part of the job or step above it. Blank and comment lines are neither."""
    in_steps, opens = False, tuple(f"  {j}:" for j in jobs)
    for ln in f"\n{workflow}".partition("\njobs:")[2].split("\n")[1:]:
        depth = len(ln) - len(ln.lstrip(" "))
        if ln[depth:][:1] in ("", "#"):
            continue
        if depth < 4:
            in_steps = False
            if not ln.startswith(opens):
                return ln
        elif in_steps and depth < 7 and not re.match(r"      - +\S", ln):
            return ln
        in_steps = in_steps or ln == "    steps:"
    return None


def name_of(raw: list[str]) -> str:
    return re.sub(r"^ +- (?:name: |uses: )?", "", raw[0])


def text_of(raw: list[str]) -> str:
    return re.sub(r"(?:\n *(?:#.*)?)+\Z", "", "\n".join(raw))      # without the comments above the NEXT step


def python_command(command: str) -> tuple[tuple[str, ...], str]:
    """PURE. (argv, "") for one plain `python3 scripts/<x>.py ...` line, else ((), the reason it is not one)."""
    if "${{" in command:
        return (), "it holds a `${{ }}` expression, which only GitHub resolves"
    if not PLAIN_COMMAND.fullmatch(command):
        return (), "it is not one plain command (shell syntax, or a variable only CI sets)"
    m = _gates().PY_RUN.match(command)
    if not m:
        return (), f"not a command this script knows is safe to run here: `{command[:80]}`"
    try:
        words = shlex.split(command)
    except ValueError as e:
        return (), f"its arguments cannot be read ({e})"
    if words[1] != m.group(1):
        return (), f"the shell runs `{words[1]}`, which is not a script this one knows"
    return tuple(words), ""


def gh_reason(argv: tuple[str, ...], source: str, rules: Rules) -> str:
    """PURE. Why a Python step may reach GitHub, or "". `--self-test` alone drives fixtures and stubs; any other mode of a
    script with `gh` (as a word, so in a path too) or github.com in a string is refused unless `names_gh` holds it."""
    if argv[2:] == ("--self-test",) or " ".join(argv[1:]) in rules.names_gh:
        return ""
    try:
        nodes = list(ast.walk(ast.parse(source)))
    except (SyntaxError, ValueError):
        return ""                # python refuses it too: the step runs none of it and is red
    docs = {id(n.value) for n in nodes if isinstance(n, ast.Expr)}
    return "its script holds `gh` or github.com in a string, and this mode is not its self-test nor in `names_gh`" \
        if any(isinstance(n, ast.Constant) and isinstance(n.value, (str, bytes)) and id(n) not in docs
               and CALLS_GH.search(str(n.value)) for n in nodes) else ""


def _one(name: str, job: str, raw: list[str], root: Path, body_file: Path | None, rules: Rules) -> Step:
    g = _gates()

    def no(reason: str) -> Step:
        return Step(name, job, (), reason)

    for table in (rules.excluded, g.NOT_LOCAL):
        if name in table:
            return no(table[name])
    if any(re.match(r"      (?:- |  )uses: ", ln) for ln in raw):
        return no("a `uses:` action: checkout, setup or cache")
    if not all(ln.isprintable() for ln in raw):
        return no(NOT_READ)
    text = text_of(raw)
    ok: tuple[int, ...] = (0,)
    note, limit = "", 0
    if name in rules.replayed:
        known, command, ok = rules.replayed[name]
        if text != f"      - name: {name}\n{known}":
            return no(f"{NOT_READ}: its text is no longer the one recorded in `replayed`")
        if "BODY_FILE" in command and body_file is None:
            return no("it reads the PR body: pass --pr-body-file <path>")
        if ok != (0,):
            note = f"exit codes read as green: {', '.join(map(str, ok))}"
    else:
        m = STEP.fullmatch(text)
        if not m:
            return no(NOT_READ)
        if m["cond"] and not g._merge_ready().PR_ONLY_COND.fullmatch(m["cond"]):
            return no(f"it runs only when `{m['cond']}`")
        command = m["command"].replace(g.BASE_REF, g._merge_ready().BASE_REF)
        limit = 2 * 60 * int(m["minutes"] or 0)     # twice CI's: the same step can be slower here than on CI's runner
    for script, why in rules.never.items():
        if script in command:
            return no(why)
    need = rules.needs.get(name) or rules.local_commands.get(command)
    if need and not (root / need).exists():
        return no(f"it needs {need}, absent from this worktree (npm ci)")
    if command in rules.local_commands:
        return Step(name, job, tuple(shlex.split(command)), "", ok, limit)
    argv, why = python_command(command)
    if not argv:
        return no(why)
    if name in g.SCOPED_LOCALLY and command == COUNTS_RUN:
        base = g._merge_ready().BASE_REF.split("/", 1)[1]
        argv = (*argv[:2], *(a.format(base=base) for a in g.SCOPED_LOCALLY[name]))
        note = SCOPED
    script = root / argv[1]      # a missing one is run all the same: python answers exit 2, CANNOT RUN
    why = gh_reason(argv, script.read_text(errors="replace") if script.is_file() else "", rules)
    return no(why) if why else \
        Step(name, job, tuple(str(body_file) if a == "BODY_FILE" else a for a in argv), note, ok, limit)


def stale_rules(workflow: str, rules: Rules) -> list[str]:
    """PURE. Every hand-written entry that matches nothing in ci.yml. A dead entry is an error, never ignored."""
    g = _gates()
    names = {name_of(raw) for block in g._pin().job_blocks(workflow).values() for raw in steps_of(block)[0]}
    code = "".join(f"{ln}\n" for ln in workflow.split("\n") if not ln.lstrip().startswith("#")) \
        .replace(g.BASE_REF, g._merge_ready().BASE_REF)
    out = [f"{label} names a step ci.yml does not have: {n}"
           for label, table in (("excluded", rules.excluded), ("replayed", rules.replayed), ("serial", rules.serial),
                                ("needs", rules.needs))
           for n in table if n not in names]
    return out + [f"{label} names a command ci.yml does not run: {c}"
                  for label, table, form in (("local_commands", rules.local_commands, " {}\n"),
                                             ("names_gh", rules.names_gh, " python3 {}\n"), ("never", rules.never, "{}"))
                  for c in table if form.format(c) not in code]


def plan(workflow: str, root: Path, body_file: Path | None, rules: Rules = LIVE) -> tuple[list[Step], str | None]:
    """(every step of every job, in ci.yml's order, an error that makes the plan underivable). A setup step (by
    name AND command, gates-for-pr's SETUP_STEPS) repeated word for word appears once; any other repeat has its own line.
    Every job outside `verify`'s halves is one NOT RUN line."""
    g = _gates()
    problems = g.workflow_problems(workflow)
    if problems:
        return [], f"ci.yml cannot be read soundly: {problems[0]}"
    halves, err = g.verify_halves(workflow)
    if err:
        return [], err
    blocks = g._pin().job_blocks(workflow)
    odd = unknown_line(workflow, blocks)
    if odd is not None:
        return [], f"ci.yml has a line at job or step depth that this script does not know: `{odd}`"
    for job in halves:
        bad = steps_of(blocks[job])[1]
        if bad:
            return [], f"the job `{job}` cannot be read: {bad}"
    stale = stale_rules(workflow, rules)
    if stale:
        return [], stale[0]
    pins, here = g._pin().declared_pins(workflow), g._pin().running_version(sys.version_info[:2])
    out: list[Step] = []
    seen: set[str] = set()
    for job in halves:
        for raw in steps_of(blocks[job])[0]:
            name, text = name_of(raw), text_of(raw)
            if text in seen and f"        run: {g.SETUP_STEPS.get(name)}" in raw:
                continue
            seen.add(text)
            step = _one(name, job, raw, root, body_file, rules)
            if step.argv[1:] == ("scripts/check-python-pin.py",) and pins and here not in pins:
                step = step._replace(reason=f"ADVISORY here: this machine runs Python {here}, CI runs {', '.join(sorted(set(pins)))}")
            out.append(step)
    if not any(s.argv for s in out):
        return [], "no step of `verify` can run here; a plan that finds nothing is not a pass"
    others = {**g.OTHER_JOBS, "mutation-sweep": "the mutation sweep; NOTHING of it runs here (`gates-for-pr.py` runs the "
                                                "slices for moved files)"}
    out += [Step(f"every step of the job `{j}`", j, (), others.get(j, "not one of the jobs `verify` joins"))
            for j in blocks if j not in halves]
    return out, None


# ── running ───────────────────────────────────────────────────────────────────────────────────────

ENV_KEPT = ("PATH", "LANG", "LC_ALL", "LC_CTYPE", "USER", "LOGNAME", "SHELL", "TERM", "TZ")
FAKE_GH = "#!/bin/sh\necho 'gh: refused by pre-ci-gates.py (no GitHub access here)' >&2\nexit 4\n"


def step_env(parent: dict[str, str], work: Path) -> dict[str, str]:
    """PURE. A step's environment, built from an ALLOW-list, so no token of any name reaches it. HOME and TMPDIR are
    the step's own; `gh` is a refusal. GIT_ALLOW_PROTOCOL outranks every config file, so git refuses https and ssh; the
    empty credential.helper, read last, clears the helpers the repository's own config names."""
    env = {k: parent[k] for k in ENV_KEPT if k in parent}
    env.update(HOME=str(work / "home"), TMPDIR=str(work / "tmp"), GH_CONFIG_DIR=str(work / "home" / "gh"),
               PATH=f"{work / 'bin'}{os.pathsep}{parent.get('PATH', os.defpath)}",
               GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="file",
               GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="credential.helper", GIT_CONFIG_VALUE_0="")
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
                p.wait(timeout=step.limit or timeout)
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


def final_line(tally: dict[str, int], not_run: int, dirty: int | None, moved: bool, missed: list[str]) -> str:
    """PURE. The counts, and what the reader must not miss. It says nothing of what CI will do."""
    names = (("PASS", "passed"), ("FAIL", "failed"), ("CANNOT RUN", "CANNOT RUN"), ("TIMEOUT", "timed out"),
             ("KILLED", "killed"))
    text = "pre-ci-gates: " + " · ".join(f"{tally.get(s, 0)} {w}" for s, w in names
                                         if tally.get(s) or s in ("PASS", "FAIL")) + f" · {not_run} NOT RUN here"
    text += "".join(f" · ⚠ {m}" for m in missed)
    if moved:
        text += " · ⚠ this worktree CHANGED during the run (a step wrote to it, or you did): see `git status`"
    if dirty is None:
        return text + " · ⚠ git could not say whether the worktree is clean"
    if dirty:
        text += (f" · ⚠ the worktree is DIRTY ({dirty} path(s)): steps that read the commits did not see it, and "
                 f"steps that read files saw what a push would not send")
    return text


def _git(root: Path, *a: str) -> subprocess.CompletedProcess[bytes]:      # bytes: a file may hold any
    return subprocess.run(["git", "-C", str(root), *a], capture_output=True, timeout=120)


def narrow(steps: list[Step], changed: set[str] | None, pinned: frozenset[str]) -> list[Step]:
    """PURE. The self-test counts step, cut to the suites whose OWN script the branch changed (`None`: git could not
    say). Its `--changed` follows imports and names, and on 2026-12-24 any one script reached 65 suites, over 240 s."""
    out = []
    for s in steps:
        if s.reason == SCOPED:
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
    ap.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="seconds per step without its own `timeout-minutes`")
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

    def worktree() -> tuple[int | None, bytes]:
        st, diff = _git(root, "status", "--porcelain"), _git(root, "diff", "HEAD")
        return (None if st.returncode or diff.returncode else len(st.stdout.splitlines())), st.stdout + diff.stdout

    before = worktree()
    logs = Path(tempfile.mkdtemp(prefix="pre-ci-gates-logs-"))
    start = time.monotonic()
    print(f"pre-ci-gates: {len(runs)} steps, {a.jobs} at a time · logs {logs} (kept unless all pass)", flush=True)
    for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGQUIT):      # each cleans up as Ctrl-C does: no step is left running
        if signal.getsignal(sig) != signal.SIG_IGN:                 # `nohup` ignores SIGHUP
            signal.signal(sig, signal.default_int_handler)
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
    after = worktree()
    print(final_line(tally, len(skipped), after[0], after != before,
                     [f"{s.name} did NOT run: {s.reason}" for s in skipped if s.name in rules.replayed]))
    return _gates().exit_code(tally)


def self_test() -> int:
    with fixture_git.isolated():
        return _self_test_body()


THREE = """\
        run: |
          set +e
          python3 scripts/three.py
          rc=$?
          if [ "$rc" -eq 3 ]; then exit 0; fi
          exit "$rc\""""
REVIEW = """\
        if: github.event_name == 'pull_request'
        env:
          BODY: ${{ github.event.pull_request.body }}
        run: |
          printf '%s' "$BODY" > body.md
          python3 scripts/check-review-recorded.py --base "origin/$GITHUB_BASE_REF" --pr-body-file body.md"""
REPLAY_REVIEW = (REVIEW, "python3 scripts/check-review-recorded.py --base origin/master --pr-body-file BODY_FILE", (0,))
PIN = "      - name: The Python pin took effect\n        run: python3 scripts/check-python-pin.py\n"
OK_ONE = "      - name: ok one\n        run: python3 scripts/ok.py --self-test\n"
WF = """\
on: [pull_request]
jobs:
  verify-1:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v4
      - name: The Python pin took effect
        run: python3 scripts/check-python-pin.py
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
""" + THREE + """
  verify-2:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v4
      - name: The Python pin took effect
        run: python3 scripts/check-python-pin.py
      # why the next step is here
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
        run: python3 scripts/check-selftest-counts.py --jobs 4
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
""" + REVIEW + """

      # ── a comment above the next job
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
           replayed={"three is fine": (THREE, "python3 scripts/three.py", (0, 3)), "review recorded": REPLAY_REVIEW},
           serial={"one in a block": "writes the tree"}, needs={},
           names_gh={"scripts/names.py --scan": "data only"})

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
      - name: review recorded
""" + REVIEW + """
  verify:
    needs: [verify-1, verify-2]
    if: always()
    timeout-minutes: 5
    steps:
      - name: Every half of verify succeeded
        run: python3 scripts/gates-for-pr.py --results
"""
FX_MAIN = Rules(never={"scripts/alert.py": "it writes a GitHub issue"}, excluded={"slow suite": "slow: 90 s"},
                local_commands={}, replayed={"review recorded": REPLAY_REVIEW}, serial={"alone": "writes the tree"},
                needs={}, names_gh={})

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


# `ok` also changes the file `../write` names, if there is one: a step that writes to the worktree.
STUBS = {"ok": ('w = ran.parent / "write"\nif w.exists():\n    Path(w.read_text()).write_text("changed")', 0), "slow": ("", 0), "alert": ("", 0), "three": ("", 3), "names": ('X = "gh"', 0),
         "talks": ('X = ["gh", "issue"]', 0), 
         "check-review-recorded": ('(ran / "body").write_text(json.dumps([sys.argv[1:4], Path(sys.argv[-1]).read_text()]))', 0)}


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
         + [n for n in ("typecheck", "slow suite", "alert suite", "push only", "a pipe",
                        "new unknown tool", "review recorded", "actions/checkout@v4") if n not in p], [])
    case("a step in the never list does not run even as a self-test", why("alert suite"), ((), "it writes a GitHub issue"))
    case("an excluded step does not run, and carries its written reason", why("slow suite"), ((), "slow: 90 s"))
    case("a step that needs CI's own output file does not run", why("Roadmap test counts match the suite"),
         ((), _gates().NOT_LOCAL["Roadmap test counts match the suite"]))
    case("a step for another event does not run", why("push only"), ((), "it runs only when `github.event_name == 'push'`"))
    case("a condition that only CONTAINS the pull-request test does not run", p["pr and more"].argv, ())
    case("CI's base ref is replaced by origin/master", p["pr only"].argv,
         ("python3", "scripts/ok.py", "--base", "origin/master"))
    case("a step that sets `env:` does not run", why("with a secret"), ((), NOT_READ))

    def shape(text: str) -> str:
        """What becomes of verify-1's third step when `text` stands in its place."""
        got, err = plan(WF.replace(OK_ONE, text + "\n"), root, None, FX)
        return err or got[2].reason or " ".join(got[2].argv[1:])

    run, cmd = "        run: python3 scripts/ok.py --self-test", "python3 scripts/ok.py --self-test"
    head = "      - name: ok one\n"
    case("every shape ci.yml uses for a plain step is read", {t: shape(t) for t in (
        head + run, f"{head}        run: |\n          {cmd}", f"      - name: ok — one (warn-only, backlog #98)\n{run}",
        f"{head}        # why\n\n        timeout-minutes: 4\n{run}\n\n      # ── the next part",
        f"{head}        if: github.event_name == 'pull_request'\n{run}") if shape(t) != cmd.replace("python3 ", "")}, {})
    odd = {
        "quoted key": f'{head}        "env": {{A: b}}\n{run}', "quoted if": f"{head}        'if': false\n{run}",
        "space before the colon": f"{head}        env : {{A: b}}\n{run}", "wide dash": f"      -   name: ok one\n          {run.strip()}",
        "continued run": f"{head}{run}\n          --more", "continued name": f"{head}          and more\n{run}",
        "shell": f"{head}        shell: python\n{run}", "working-directory": f"{head}        working-directory: lib\n{run}",
        "continue-on-error": f"{head}        continue-on-error: true\n{run}", "with": f"{head}        with: x\n{run}",
        "id": f"{head}        id: x\n{run}", "key after run": f"{head}{run}\n        if: false",
        "a key twice": f"{head}{run}\n{run}", "quoted run": f'{head}        run: "{cmd}"', "folded run": f"{head}        run: >\n          {cmd}",
        "chomped block": f"{head}        run: |-\n          {cmd}", "comment in a block": f"{head}        run: |\n          # x\n          {cmd}",
        "deeper block": f"{head}        run: |\n            {cmd}", "anchor": f"{head}        run: &a {cmd}",
        "alias": "      - *step", "flow step": f"      - {{name: ok one, run: {cmd}}}", "no name": f"      - run: {cmd}",
        "tab": f"{head}{run}\t", "tab in a comment": f"{head}        #\tx\n{run}", "no-break space": f"{head}        run:\u00a0{cmd}",
        "zero-width space": f"{head}{run}\u200b", "`: ` in a value": f"{head}{run} a: b", "`uses:` inside a block": f"{head}        run: |\n          uses: x",
        "less indent": f"{head}       run: {cmd}"}
    case("any other shape does not run, and says it is not read", {k: s for k, t in odd.items() if (s := shape(t)) != NOT_READ}, {})
    case("a line break only YAML knows refuses the plan or the step",
         [c for c in ("\r", "\x85", "\u2028", "\u2029") if shape(f"{head}        # x{c}        env: y\n{run}").startswith("scripts/")], [])
    case("`uses:` is given as the reason only for a step that has that key",
         ["`uses:` action" in shape(t) for t in (f"{head}        uses: a/b@v1", "      - uses: a/b@v1", f"{head}{run} uses:x")], [True, True, False])
    case("a step's limit here is twice its own `timeout-minutes`",
         [next(s.limit for s in steps(w).values() if s.name == "ok one") for w in (
             WF, *(WF.replace(OK_ONE, f"{head}        timeout-minutes: {n}\n{run}\n") for n in (4, 15)))], [0, 480, 1800])
    case("an unresolved expression does not run, and says so", why("an expression"),
         ((), "it holds a `${{ }}` expression, which only GitHub resolves"))
    case("shell syntax does not run", [x for x in ("&& b", "; b", "$X", "> f", "| b", "`b`", "(b)", "*", "?", "~", "{a,b}", "\\\\", "# b", "&", "!b", "< f")
                                       if python_command(f"python3 scripts/ok.py --a {x}")[0]], [])
    case("a plain argument in quotes is one argument", python_command("python3 scripts/ok.py --a 'b c' x/y.json")[0],
         ("python3", "scripts/ok.py", "--a", "b c", "x/y.json"))
    case("a command whose words the shell reads otherwise does not run", [t for t in (
        ".py--self-test", ".pyc", ".py.bak", ".py/../two.py", ".py'c'", '.py"" --a') if python_command(f"python3 scripts/ok{t}")[0]], ['.py"" --a'])
    case("an unknown command does not run", p["new unknown tool"].argv, ())
    case("a block of one Python command runs, a block of two does not",
         (p["one in a block"].argv, p["two in a block"].argv), (("python3", "scripts/ok.py", "--block"), ()))
    case("a script that calls gh does not run outside its self-test", p["talks to github"].argv, ())
    case("the self-test of a script that calls gh runs", p["talks to github, suite"].argv,
         ("python3", "scripts/talks.py", "--self-test"))
    case("a script recorded as only naming gh runs", p["only names github"].argv, ("python3", "scripts/names.py", "--scan"))
    said = [gh_reason(("python3", "scripts/x.py", "--go"), s, FX) != "" for s in (
        "x = 'gh'", 'x = "gh issue create"', "x = '/usr/local/bin/gh'", "x = f'gh {y}'", "x = b'gh'", "x = 'https://api.github.com/x'",
        "x = 'https://github.com/api/graphql'", "def f():\n    '''Doc.'''\n    return ['gh']")]
    case("`gh` or github.com in any string of a script counts as calling GitHub", said, [True] * 8)
    case("a comment, a docstring, a longer word or a file python refuses does not count as calling GitHub",
         [gh_reason(("python3", "scripts/x.py", "--stop"), s, LIVE) for s in
          ("x = 1  # gh", "'''Runs gh.'''", "x = 'high gh_x gh-pages'", "x = 'gh")], [""] * 4)
    case("a script is recorded for ONE command, not for every mode",
         [bool(gh_reason(("python3", "scripts/names.py", a), "x = 'gh'", FX)) for a in ("--scan", "--other")], [False, True])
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
    case("another command under the self-test counts step's name runs as written, and is not narrowed",
         [narrow([steps(WF.replace("check-selftest-counts.py --jobs 4", c))[scoped.name]], None, frozenset())[0].argv[1:]
          for c in ("ok.py --scan", "check-selftest-counts.py --self-test")],
         [("scripts/ok.py", "--scan"), ("scripts/check-selftest-counts.py", "--self-test")])
    case("without a list of changed files the self-test counts step does not run", narrow([scoped], None, frozenset())[0].argv, ())
    case("only a changed script that is on the list is named",
         [narrow([scoped], {"scripts/a.py", "scripts/b.py", "lib/c.ts"}, frozenset(pinned))[0].argv[2:]
          for pinned in (("a.py", "z.py"), ("z.py",))], [("--only", "a.py"), ()])
    case("only the self-test counts step is narrowed", narrow([p["ok one"]], None, frozenset()), [p["ok one"]])
    case("a replayed block keeps the exit codes CI reads as green", (p["three is fine"].argv, p["three is fine"].ok),
         (("python3", "scripts/three.py"), (0, 3)))
    changed = [("-eq 3", "-eq 4"), ("exit 0; fi", "exit 1; fi"), ('exit "$rc"', "exit 0"), ("rc=$?", "rc=$?\n          # x"),
               ("BODY: ${{", "BODY: x${{"), ("        env:\n          BODY", "        env:\n          SECRET: x\n          BODY"),
               ("== 'pull_request'\n        env", "== 'push'\n        env"), (" --pr-body-file body.md", " --pr-body-file body.md --more")]
    case("a replayed step whose text changed anywhere does not run", [
        old for old, new in changed for wf in (WF.replace(old, new),) for q in (steps(wf, body),)
        if wf == WF or sum(q[n].reason.startswith(NOT_READ) for n in ("three is fine", "review recorded")) != 1], [])
    case("check-review-recorded without a body does not run, and asks for one", why("review recorded"),
         ((), "it reads the PR body: pass --pr-body-file <path>"))
    case("check-review-recorded runs against the given body", steps(body_file=body)["review recorded"].argv,
         ("python3", "scripts/check-review-recorded.py", "--base", "origin/master", "--pr-body-file", str(body)))
    listed = plan(WF, root, None, FX)[0]
    case("a setup step both halves repeat is listed once", [s.name for s in listed].count("The Python pin took effect"), 1)

    def pins(first: str, second: str) -> list[str]:
        """What becomes of each step under the pin's name, when `first` and `second` stand in the two halves."""
        one, two, three = WF.split(PIN)
        return [s.reason or " ".join(s.argv[1:]) for s in plan(one + first + two + second + three, root, None, FX)[0]
                if s.name == "The Python pin took effect"]

    pin, other = "scripts/check-python-pin.py", PIN.replace("check-python-pin.py", "ok.py --more")
    keys = ("env:\n          A: b", "if: github.event_name == 'push'", "shell: python", "working-directory: lib")
    case("a step under a setup step's name that differs from it in any way has its own line",
         [pins(PIN, other), pins(other, PIN), pins(PIN + other, PIN), pins(PIN, other + PIN)]
         + [pins(PIN, PIN.replace("        run", f"        {k}\n        run")) for k in keys],
         [[pin, "scripts/ok.py --more"], ["scripts/ok.py --more", pin]] + [[pin, "scripts/ok.py --more"]] * 2
         + [[pin, NOT_READ], [pin, "it runs only when `github.event_name == 'push'`"], [pin, NOT_READ], [pin, NOT_READ]])
    case("a repeat is setup by its command too, not by its name alone", pins(other, other), ["scripts/ok.py --more"] * 2)
    here = f"{sys.version_info[0]}.{sys.version_info[1]}"
    case("the Python pin step says when this machine's Python is not CI's", [
        [s.reason for s in plan(WF.replace(
            "      - uses: actions/checkout@v4\n", f"      - uses: actions/setup-python@v5\n        with:\n          python-version: '{v}'\n"),
            root, None, FX)[0] if s.name in ("The Python pin took effect", "ok one")] for v in ("3.0", here)],
        [[f"ADVISORY here: this machine runs Python {here}, CI runs 3.0", ""], ["", ""]])
    case("each job outside the halves is listed and never selected",
         [(s.job, s.argv) for s in listed if s.name.startswith("every step of the job")], [("verify", ()), ("mutation-sweep", ())])
    case("the sweep's reason says that nothing of it runs here", "NOTHING of it runs here" in listed[-1].reason, True)

    case("a step whose needed file is absent does not run, and runs where the file is",
         [bool(s.argv) for need in ("no/such/file", "scripts/ok.py")
          for s in plan(WF, root, None, FX._replace(needs={"ok one": need}))[0] if s.name == "ok one"], [False, True])
    for label, value in (("excluded", {"gone": "r"}), ("replayed", {"gone": ("x", "y", (0,))}), ("serial", {"gone": "r"}), ("needs", {"gone": "f"}),
                         ("local_commands", {"gone": ""}), ("never", {"gone": "r"}), ("names_gh", {"gone": "r"})):
        err = error(rules=FX._replace(**{label: {**getattr(FX, label), **value}}))
        case(f"a stale {label} entry refuses the plan", (err.split(" ")[0], err.endswith(": gone")), (label, True))
    case("a workflow the shared reader calls unsound refuses the plan",
         error(WF.replace(OK_ONE, OK_ONE.replace("\n", "\r\n"))).startswith("ci.yml cannot be read soundly: "), True)
    case("a `verify` that needs a job ci.yml does not define refuses the plan",
         error(WF.replace("[verify-1, verify-2]", "[verify-1, verify-9]")),
         "`verify` needs `verify-9`, which the workflow does not define")
    case("a step is every raw line from its dash to the next", steps_of("    steps:\n      - name: a\n        ? odd\n      - b"),
         ([["      - name: a", "        ? odd"], ["      - b"]], None))
    case("a job whose steps cannot be placed is an error", [steps_of(b)[1] is None for b in (
        "    steps:\n      - name: a\n", "    x: 1\n", "    steps:\n", "    steps:\n      ? odd\n      - name: a\n", "    steps:\n      # x\n\n      - a\n")],
        [True, False, False, False, True])
    case("a half with no readable steps refuses the plan",
         error(WF.replace("    steps:\n", "    steps: \n", 1)).split(": it has")[0], "the job `verify-1` cannot be read")
    bad = "        name: broken\n        run: python3 scripts/bad.py\n"
    slow = "        run: python3 scripts/slow.py --self-test\n"
    lines = [(at, line) for at in ("      - uses: actions/checkout@v4\n", slow, OK_ONE)
             for line in ("      -", "      - ", "      -\tid: x", "     - id: x", "      ? odd", "    env: x", "    steps:")] \
        + [(at, line) for at in ("jobs:\n", "  verify:\n    needs: [verify-1, verify-2]\n", OK_ONE)
           for line in ('  "other":', "  other :", "  ? other", "   other:", " other:")]
    case("a line at job or step depth that this script does not know refuses the plan, and is quoted",
         [(at, line) for at, line in lines for wf in (WF, WF.partition("\n")[2]) for t in [wf.replace(at, f"{at}{line}\n{bad}", 1)]
          if unknown_line(t, ("verify-1", "verify-2", "verify", "mutation-sweep")) != line      # the shared reader may refuse it first
          or not (error(t).endswith(f": `{line}`") or error(t).startswith("ci.yml cannot be read soundly: "))], [])
    case("a job line is known only when the plan names that job",
         [unknown_line("jobs:\n  a:\n    steps:\n", ("a",)), unknown_line("jobs:\n  a:\n  b:\n", ("a",))], [None, "  b:"])
    case("a comment or a blank line at any depth refuses nothing",
         error(WF.replace(OK_ONE, "".join(f"{' ' * n}# x\n{' ' * n}\n" for n in range(9)) + OK_ONE)), "no error")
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
        "env": ('askless = {k: v for k, v in os.environ.items() if "ASKPASS" not in k}   # never open a prompt\n'
                'def git(*a, text=""): return subprocess.run(["git", *a], input=text, env=askless, capture_output=True, text=True, timeout=20)\n'
                '(ran / "git.json").write_text(json.dumps([git("credential", "fill", text="protocol=https\\nhost=example.invalid\\n\\n").stdout,'
                ' "not allowed" in git("ls-remote", "https://example.invalid/x").stderr]))\n'
                '(ran / "env.json").write_text(json.dumps(dict(os.environ)))\n'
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
    own = run_step(st("nap")._replace(limit=0.2), repo, 30, logs, 11)
    case("a step's own limit comes before the run's", own.status, "TIMEOUT")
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
    for k, v in (("credential.helper", "!f() { echo username=u; echo password=FAKE; }; f"), ("protocol.https.allow", "always")):
        subprocess.run(["git", "config", "--local", k, v], cwd=repo, env=fixture_git.env(), check=True)
    run_step(st("env"), repo, 30, logs, 9)
    env = json.loads((ran / "env.json").read_text())
    case("no token, under any name, reaches a step", [k for k in ("GH_TOKEN", "A_NEW_SECRET") if k in env], [])
    case("a step's HOME is its own temporary directory, removed afterwards",
         (env.get("HOME") not in (None, os.environ.get("HOME")), Path(env.get("HOME", "/")).exists()), (True, False))
    case("a step's TMPDIR is its own, removed afterwards",
         (env.get("TMPDIR") not in (None, os.environ.get("TMPDIR")), Path(env.get("TMPDIR", "/")).exists()), (True, False))
    case("`gh` is the refusal, whatever the machine has installed", (ran / "gh.rc").read_text(), "4")
    password, refused = json.loads((ran / "git.json").read_text())
    case("a credential helper in the repository's own config gives a step nothing", password, "")
    case("git refuses https, even where the repository's own config allows it", refused, True)
    case("git gets no system config and no prompt",
         [step_env({"PATH": "/x"}, tmp).get(k) for k in ("GIT_CONFIG_NOSYSTEM", "GIT_TERMINAL_PROMPT")], ["1", "0"])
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
    ran, write, body = tmp / "main" / "ran", tmp / "main" / "write", tmp / "the-body.md"
    body.write_text("REVIEW GAP: claude")

    def cli(*argv: str, root: Path = repo) -> tuple[int, str]:
        for x in ran.iterdir():
            x.unlink()
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main([*argv], root=root, rules=FX_MAIN)
        return rc, buf.getvalue()

    case("the workflow whose steps are run here names only stub scripts",
         [c for c in re.findall(r"run: (.*)", wf.replace(REVIEW, "")) + [r[1] for r in FX_MAIN.replayed.values()]
          if not c.startswith("python3 scripts/")], [])
    rc, out = cli("--only", "review recorded", "--pr-body-file", str(body))
    case("the PR body given to `main` reaches check-review-recorded",
         (rc, json.loads((ran / "body").read_text()) if (ran / "body").exists() else out),
         (0, [["--base", "origin/master", "--pr-body-file"], "REVIEW GAP: claude"]))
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
         "pre-ci-gates: 3 passed · 1 failed · 5 NOT RUN here · ⚠ review recorded did NOT run: it reads the PR body: "
         "pass --pr-body-file <path>")
    case("the table lists a step that ran and one that did not",
         ("| slow suite | NOT RUN: slow: 90 s | |" in out, "| bad suite | FAIL (rc 1) | " in out), (True, True))
    rc, out = cli("--only", "ok one")
    case("--only runs the matching steps alone, and all passing is exit 0",
         (rc, "pre-ci-gates: 1 passed · 0 failed · 0 NOT RUN here" in out), (0, True))
    said = []
    for path, before in (("made.txt", None), ("scripts/names.py", "mine")):
        if before:
            (repo / path).write_text(before)
        write.write_text(path)
        said.append([w in cli("--only", "ok one")[1].rstrip().split("\n")[-1] for w in ("CHANGED", "DIRTY (1 path(s))")])
        write.unlink()
        said.append(["CHANGED" in cli("--only", "ok one")[1]])
        subprocess.run(["git", "checkout", "-q", "."], cwd=repo, env=fixture_git.env(), check=True)
        (repo / "made.txt").unlink(missing_ok=True)
    case("a step that writes to the worktree is reported, in a clean tree and in a file already modified", said,
         [[True, True], [False]] * 2)
    (repo / "scripts/names.py").write_bytes(b"\xe9")
    write.write_text("scripts/names.py")
    try:
        rc, out = cli("--only", "ok one")
        got = (rc, "CHANGED" in out)
    except UnicodeDecodeError as e:
        got = type(e).__name__
    case("a changed file that is not UTF-8 is compared like any other", got, (0, True))
    write.unlink()
    subprocess.run(["git", "checkout", "-q", "."], cwd=repo, env=fixture_git.env(), check=True)
    name = "Declared self-test counts match the suites"
    counts = wf.replace("name: ok one\n        run: python3 scripts/ok.py --self-test", f"name: {name}\n        run: {COUNTS_RUN}")
    (repo / _gates().WORKFLOW).write_text(counts)
    own = [cli("--list", "--only", "Declared")[1]]
    (repo / "scripts" / "check-docs.py").write_text("")
    own.append(cli("--list", "--only", "Declared")[1])
    (repo / "scripts" / "check-docs.py").unlink()
    (repo / _gates().WORKFLOW).write_text(wf)
    case("the self-test counts step takes the scripts this branch changed, and no others",
         [o.split("`")[1] if "`" in o else o.split(" — ")[0] for o in own],
         [f"NOT RUN  {name}", "python3 scripts/check-selftest-counts.py --only check-docs.py"])
    rc, out = cli("--only", "nap", "--timeout", "0.3")
    case("--timeout reaches the steps, and a step over it is exit 2", (rc, "1 timed out" in out), (2, True))
    (repo / _gates().WORKFLOW).write_text(wf.replace("scripts/ok.py --self-test", "scripts/cannot.py --self-test"))
    rc, out = cli("--only", "ok one")
    case("a step that answers CANNOT RUN is shown as such and is exit 2", (rc, "0 passed · 0 failed · 1 CANNOT RUN" in out),
         (2, True))
    case("a dirty worktree is a warning in the final line", "the worktree is DIRTY (1 path(s))" in out.rstrip().split("\n")[-1],
         True)
    case("a worktree git cannot read is a warning too",
         final_line({"PASS": 1}, 0, None, False, []).endswith("⚠ git could not say whether the worktree is clean"), True)
    case("the final line names each replayed step that did not run, then a changed worktree",
         final_line({"PASS": 1}, 2, 0, True, ["a", "b"]).split(" · ")[2:],
         ["2 NOT RUN here", "⚠ a", "⚠ b", "⚠ this worktree CHANGED during the run (a step wrote to it, or you did): see `git status`"])
    case("the final line counts every status that is not a pass", final_line({"FAIL": 2, "TIMEOUT": 1, "KILLED": 3}, 4, 0, False, []),
         "pre-ci-gates: 0 passed · 2 failed · 1 timed out · 3 killed · 4 NOT RUN here")
    (repo / _gates().WORKFLOW).write_text(wf)

    (repo / _gates().WORKFLOW).write_text(wf.replace("scripts/ok.py --self-test", "scripts/hang.py"))
    code = "import importlib.util as u, sys, pathlib\ns = u.spec_from_file_location('m', sys.argv[1]); m = u.module_from_spec(s)\n" \
           "sys.modules['m'] = m; s.loader.exec_module(m); m.main(['--jobs', '1'], root=pathlib.Path(sys.argv[2]), rules=m.FX_MAIN)"

    def signalled(sig: signal.Signals, nap: float, before=None) -> tuple[bool, list[str]]:
        """`sig` sent to a runner whose step naps: (its step is gone, what ran)."""
        (repo / "scripts" / "hang.py").write_text(STUB + f'(ran / "hang.pid").write_text(str(os.getpid()))\ntime.sleep({nap})\n')
        for x in ran.iterdir():
            x.unlink()
        runner = subprocess.Popen([sys.executable, "-c", code, __file__, str(repo)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                  env={**os.environ, "TMPDIR": str(tmp), "PYTHONPATH": str(Path(__file__).resolve().parent)}, preexec_fn=before)
        end = time.monotonic() + 30
        while time.monotonic() < end and not ((ran / "hang.pid").exists() and (ran / "hang.pid").read_text()):
            time.sleep(0.05)
        runner.send_signal(sig)
        gone = _gone(ran / "hang.pid")
        if not gone and (ran / "hang.pid").exists():       # leave nothing behind when the case is red
            os.kill(int((ran / "hang.pid").read_text()), signal.SIGKILL)
        with contextlib.suppress(subprocess.TimeoutExpired):
            runner.wait(timeout=20)
        runner.kill()
        return gone, sorted(x.name for x in ran.iterdir())

    for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGQUIT):
        case(f"a {sig.name} kills the running step and starts no other", signalled(sig, 60), (True, ["hang.pid"]))
    case("under `nohup` a SIGHUP ends nothing", signalled(signal.SIGHUP, 2, lambda: signal.signal(signal.SIGHUP, signal.SIG_IGN))[1],
         ["alone", "bad--self-test", "hang.pid", "nap"])
    (repo / "scripts" / "hang.py").unlink()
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
    steps, err = plan(text, ROOT, Path("/the/body.md"))
    case("the real ci.yml yields a plan", err, None)
    picked = {s.name: s.argv for s in steps if s.argv}
    # An independent list, written by hand: the red of 2026-12-22 (PR #795) and one step of each other kind.
    wanted = {"Every parameter of a function under test is varied by its cases": ("python3", "scripts/check-fixture-variation.py"),
              "ask store (pull request)": ("python3", "scripts/check-ask-store.py", "--base", "origin/master"),
              "Declared self-test counts match the suites":
                  ("python3", "scripts/check-selftest-counts.py", "--changed", "--base", "origin/master"),
              "check-inventory (live)": ("python3", "scripts/check-inventory.py"),
              "check-review-recorded (PR only)": ("python3", "scripts/check-review-recorded.py", "--base", "origin/master",
                                                  "--pr-body-file", "/the/body.md"),
              "block-default-branch-push hook self-test": ("bash", ".claude/hooks/block-default-branch-push.sh", "--self-test")}
    case("the real ci.yml yields the steps named here by hand", {n: picked.get(n) for n in wanted}, wanted)
    swapped = text.replace("        run: npm ci\n", "        run: python3 scripts/check-docs.py\n", 1)
    case("npm ci never runs, and another command under its step's name is judged as itself",
         [s.reason or s.argv[1] for s in plan(swapped, ROOT, None)[0] if s.name == "Install dependencies"],
         ["scripts/check-docs.py", "not a command this script knows is safe to run here: `npm ci`"])
    planted = text.replace("run: python3 scripts/gates-for-pr.py --self-test", "run: python3 scripts/sweep-red-alert.py --self-test", 1)
    case("sweep-red-alert never runs: not from the real ci.yml, and not when moved into a half of verify",
         ("scripts/sweep-red-alert.py" in text, planted != text,
          [s.name for wf in (text, planted) for s in plan(wf, ROOT, None)[0] if any("sweep-red-alert" in a for a in s.argv)]),
         (True, True, []))


if __name__ == "__main__":
    sys.exit(main())
