#!/usr/bin/env python3
"""The per-PR gate battery in ONE call, one line per gate. Every gate in the set runs, every time.

    python3 scripts/gates-for-pr.py                 # run the battery
    python3 scripts/gates-for-pr.py --list          # the gate set and where each came from; runs nothing
    python3 scripts/gates-for-pr.py --self-test  # 108 cases

    0 = every gate in the set PASSED   1 = a gate FAILED
    2 = CANNOT RUN — the set could not be derived, or a gate ended CANNOT RUN / TIMEOUT / KILLED

WHY THIS EXISTS (backlog #438). The 2026-10-30 usage study measured 1,306 gate commands that finished in
under 10 s, each issued as its own Bash call. One call per battery removes them: the gates CI's `verify`
job runs on a pull request, run locally before the push, with one line each.

THE GATE SET IS DERIVED, NEVER LISTED BY HAND:
  * every step of `ci.yml`'s `verify` job whose `run:` is ONE `python3 scripts/<x>.py …` line. A PR-only
    step's `"origin/$GITHUB_BASE_REF"` becomes `origin/<--base>`. Everything else in the job (node, a
    multi-line block, another CI variable, `NOT_LOCAL`) is printed as OUT OF SET with its reason, and so
    is every OTHER job in `ci.yml` and `schema-gates.yml`, so the reader sees what this run does NOT claim.
  * one `check-plan-code.py --mutate . --only <script>` per script a moved file touches (the script, or
    a manifest naming it) — the owner's LOCAL rule, partial here, the full sweep in CI's shards.

NOTHING IS SKIPPED. ⟳ PR #465 r1: a last-green ledger skipped a gate whose measured inputs were unchanged;
both review halves reproduced FALSE GREENS through it (a helper imported from a warm `.pyc`, a symlink
outside the repository, the branch name, the environment, the clock), and it saved about 50 s of an
8m39s run. It was removed on that risk-against-benefit, not repaired. Only a clean exit 0 is PASS.
"""

from __future__ import annotations

import argparse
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
import time
from pathlib import Path
from typing import NamedTuple
from unittest import mock

import fixture_git

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = Path(".github/workflows/ci.yml")
CI_JOB = "verify"
DEFAULT_TIMEOUT = 300
BASE_REF = '"origin/$GITHUB_BASE_REF"'
PY_RUN = re.compile(r"^python3\s+(scripts/[\w.-]+\.py)(.*)$")
NESTED = "--nested-self-test"     # the self-test runs ITSELF under `run_gate` with this, so it recurses once

# CI steps that pass the `python3 scripts/…` shape but read something only an EARLIER CI step produces.
# A name here that no longer matches a step REFUSES the run, so the list cannot silently go stale.
NOT_LOCAL: dict[str, str] = {
    "Roadmap test counts match the suite": "reads jest-results.json, which only CI's `npm test` step writes",
}
# CI steps that run FULL in CI and SCOPED locally (backlog #402): the step's name -> the local arguments, `{base}`
# filled with `--base`. The full run is ~6 min under load and CI runs it on every PR anyway. A name here that no
# longer matches a step REFUSES the run, like NOT_LOCAL.
SCOPED_LOCALLY: dict[str, tuple[str, ...]] = {
    "Declared self-test counts match the suites": ("--changed", "--base", "origin/{base}"),
}
# The reason printed for a ci.yml job other than `verify`. A job not named here still prints, generically.
OTHER_JOBS: dict[str, str] = {
    "mutation-sweep": "the FULL mutation sweep, on CI's shards; locally only the slices for moved files run",
    "mutation-sweep-plan": "sizes the sweep's shard list from the diff; it runs no check, and its list only serves CI",
    "mutation-sweep-complete": "joins the sweep's shards into one required check",
    "verify": "joins the halves' results into the one required check (`--results`); its gates run in the halves",
}

# ── backlog #1021: THE SPLIT `verify`. ─────────────────────────────────────────────────────────────────────────────
# One `verify` job grew to 22-30 min against a 30-min cap that its own comment forbids raising again (three runs were
# cancelled at the cap on 12-22 with every step green). The work is split into HALVES that run in parallel, and a job
# still NAMED `verify` — THE required context — joins them, the `mutation-sweep-complete` pattern. The halves are
# whatever the aggregate's `needs:` names; nothing here lists them by hand.
# ⛔ WHY THE AGGREGATE CARRIES `if: always()` AND RUNS `--results`: without `if:` a failed half SKIPS the aggregate, and
# GitHub counts a SKIPPED required check as passing. With `if: always()` it always runs, so it must itself fail unless
# every half's result is `success` — `--results` reads `${{ toJSON(needs) }}` and does exactly that.
RESULTS_RUN = "python3 scripts/gates-for-pr.py --results"
RESULTS_ENV = "NEEDS: ${{ toJSON(needs) }}"
HALF_MAX_MINUTES = 30
# The steps each half repeats as SETUP (the rest of the job needs the installed npm packages and the pinned interpreter). Every other
# step that runs a command appears in exactly ONE half. r1 CX-F2: name -> its COMMAND; a step is setup only when BOTH match, so a
# check renamed `Install dependencies` is still read for duplicates.
SETUP_STEPS: dict[str, str] = {"The Python pin took effect": "python3 scripts/check-python-pin.py",
                               "Install dependencies": "npm ci"}
# ── r1 C1-M2 + CX-F1: THE AGGREGATE IS AN ALLOW-LIST, the W-1 precedent (backlog #790 r2 CL2-L3). Refusing named keys let
# `shell: true {0}` on the results step, `defaults: run: shell:` on the job, `working-directory:` and `with: ref:` on
# checkout through every reader: each makes the step not run THIS commit's `--results`, so the aggregate can be green
# over a failed half. Master's one-job `verify` carried only runs-on, timeout-minutes and steps; the aggregate adds
# `needs` and `if`. NOT `name:` (it would rename the required check).
AGG_JOB_KEYS = frozenset({"needs", "if", "runs-on", "timeout-minutes", "steps"})
AGG_ACTIONS: dict[str, frozenset] = {"actions/checkout@v4": frozenset(),
                                     "actions/setup-python@v5": frozenset({"python-version"})}
AGG_USES_KEYS = frozenset({"uses", "timeout-minutes", "with"})
AGG_RESULTS_KEYS = frozenset({"name", "env", "run"})
_PLAIN_KEY = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*):(?:[ \t]+(.*))?$")
_UNREADABLE_VALUE = ("&", "*", "!", "{", "[", "|", ">")
# ── backlog #1026: EVERY job's keys are a closed set, read by the one reader (`allow_level`), which never decodes a quoted
# key: it is UNREADABLE. A HALF holds only these three, because any other job key can mask every step in it at once
# (`if:`, `needs:`, `continue-on-error:`, a `defaults:` shell, `env: BASH_ENV`).
HALF_JOB_KEYS = frozenset({"runs-on", "timeout-minutes", "steps"})
# Any job at all: the keys ci.yml uses. NOT `name:` — a check run is named by it, so a second job with `name: verify`
# would report under the required check's name; an expression there cannot be compared, so no value is allowed.
JOB_KEYS = AGG_JOB_KEYS | HALF_JOB_KEYS | {"outputs", "permissions", "strategy"}
JOB_KEY_WHY = {"name": f"a check run is named by it, so a second job could report under the required check's name, "
                       f"`{CI_JOB}`; no job here carries one"}


def _load(alias: str, filename: str):
    spec = importlib.util.spec_from_file_location(alias, Path(__file__).with_name(filename))
    if spec is None or spec.loader is None:
        raise ImportError(f"{filename} cannot be loaded beside {Path(__file__).name}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[alias] = mod
    spec.loader.exec_module(mod)
    return mod


def _pin():
    return sys.modules.get("_g4pr_pin") or _load("_g4pr_pin", "check-python-pin.py")


def _merge_ready():
    return sys.modules.get("_g4pr_mr") or _load("_g4pr_mr", "check-merge-ready.py")


# ── the gate set ──────────────────────────────────────────────────────────────────────────────────


class Gate(NamedTuple):
    name: str                    # the CI step's name, or the mutation slice's
    script: str                  # repository-relative
    args: tuple[str, ...]
    source: str

    @property
    def mode(self) -> str:
        return " ".join(self.args) or "(no arguments)"


def step_keys(step) -> dict[str, str]:
    """PURE. A step's OWN keys — the dash line and the lines at its key indent, never a `run: |` body — each value
    without its trailing comment (`drop_comment`)."""
    keys: dict[str, str] = {}
    lines = [step.body[0]] + [ln for ln in step.body[1:]
                             if len(ln) - len(ln.lstrip()) == step.indent + 2]
    for ln in lines:
        m = re.match(r"^\s*([A-Za-z_][\w-]*):\s*(.*?)\s*$", ln)
        if m and m.group(1) not in keys:
            keys[m.group(1)] = drop_comment(m.group(2))
    return keys


# ── backlog #1026 r1 CL-1: ONE rule for a value left open at the end of its line. Every reader here takes a line for a
# line. YAML does not: a quoted scalar or a flow collection runs on until it closes, so keys below it can be its text, and
# keys that look like its text can be a job's. `open_value_problems` refuses every line that leaves one open.


def _quote_end(v: str, i: int) -> int | None:
    """PURE. The index just past the quoted scalar opening at `v[i]`, under YAML's escapes (`\\` before any character in
    double quotes, `''` in single ones); None when it does not close in `v`."""
    q, j = v[i], i + 1
    while j < len(v):
        if q == '"' and v[j] == "\\":
            j += 2
        elif v[j] != q:
            j += 1
        elif q == "'" and v[j + 1:j + 2] == q:
            j += 2
        else:
            return j + 1
    return None


def closed_at(v: str) -> int | None:
    """PURE. The index just past the quoted scalar or flow collection opening at `v[0]`; None when it does not close in
    `v`. In a flow collection a quote opens a scalar only at the start of an entry (`[don't]` is plain text)."""
    if v[0] in "'\"":
        return _quote_end(v, 0)
    stack: list[str] = []
    fresh, i = True, 0             # fresh: an entry may start here
    while i < len(v):
        c = v[i]
        if c in "[{":
            stack.append("]" if c == "[" else "}")
            fresh = True
        elif c in "]}":
            if stack.pop() != c:
                return None
            if not stack:
                return i + 1
            fresh = False
        elif c in "'\"" and fresh:
            if (end := _quote_end(v, i)) is None:
                return None
            i, fresh = end, False
            continue
        elif c == "#" and v[i - 1] in " \t":
            return None                                             # a comment runs to the end of the line
        elif c in "&!" and fresh:
            i = re.compile(r"[^\s,\[\]{}]*").match(v, i).end()        # an anchor or a tag: the entry is still to come
            continue
        elif c == "," or (c == ":" and (v[i + 1:i + 2] in ("", " ", "\t") or v[i - 1] in "'\"]}")):
            fresh = True
        elif c not in " \t" and not (c == "?" and fresh and v[i + 1:i + 2] in (" ", "\t")):
            fresh = False
        i += 1
    return None


def drop_comment(value: str) -> str:
    """PURE. A one-line YAML value without its trailing comment: a `#` at the start or after a blank opens one, never
    inside a quoted scalar or a flow collection. The ONE comment rule, compaction-state's reader's too. A value that does
    not close on the line, or carries text after it closes, is returned whole: `open_value_problems` refuses it."""
    v = value.strip()
    if v[:1] in ("'", '"', "[", "{"):
        end = closed_at(v)
        return v[:end] if end is not None and re.match(r"[ \t]+#", v[end:]) else v
    return re.split(r"(?:^|[ \t]+)#", v, maxsplit=1)[0]


def open_value_problems(text: str) -> list[str]:
    """PURE. Backlog #1026 r1 CL-1: one UNREADABLE per line, at ANY depth and step lines included, on which a key, a value
    or a list item opens with a quote or a flow bracket and does not close, or carries text after it closes. A block
    scalar's body (`run: |`) is text and is not read. A quote INSIDE a plain value (`run: echo "a`) opens nothing.
    ⚠ BOUND: a line rule, no YAML parser. It exists to catch an edit made in good faith. So a plain value continued on the
    next line, where that line opens with a quote or a bracket that does not close on it or has text after it
    (`run: echo hello`, then `"world`), is valid YAML and is refused here: put the value on one line."""
    out: list[str] = []
    scalar: tuple[int, int | None] | None = None     # an open block scalar: its parent's indent, its body's once known
    for n, ln in enumerate(text.split("\n"), 1):
        if not ln.strip():
            continue
        ind = len(ln) - len(ln.lstrip(" "))
        if scalar is not None:
            parent, body = scalar
            if ind >= (parent + 1 if body is None else body):
                scalar = (parent, ind if body is None else body)
                continue
            scalar = None
        pos, parent, keyed = ind, ind, False
        while not ln.startswith("#", pos):
            if (m := re.compile(r"[&!]\S*[ \t]+").match(ln, pos)):              # an anchor or a tag, before any node
                pos = m.end()
            elif not keyed and (m := re.compile(r"[-?:][ \t]+").match(ln, pos)):  # a list item, an explicit key or value
                parent, pos = pos, m.end()
            elif ln[pos:pos + 1] in ("'", '"', "[", "{"):
                end = closed_at(ln[pos:])
                rest = "" if end is None else ln[pos + end:]
                if end is not None and not keyed and (m := re.match(r"[ \t]*:(?:[ \t]+|$)", rest)):
                    parent, pos, keyed = pos, pos + end + m.end(), True
                    continue
                if end is None or not re.fullmatch(r"[ \t]*(?:[ \t]#.*)?", rest):
                    out.append(f"UNREADABLE: line {n} carries `{ln.strip()}`, where a quote or a flow bracket opens and "
                               f"never closes on that line, or text follows it; YAML reads on into the lines below, "
                               f"which the reader takes for keys")
                break
            else:
                v = drop_comment(ln[pos:])
                if not keyed and (m := re.search(r":(?:[ \t]+|$)", v)):
                    at = pos + m.end()
                    parent, pos, keyed = pos, at + len(ln[at:]) - len(ln[at:].lstrip()), True
                    continue
                if (m := re.fullmatch(r"[|>][+-]?([1-9]?)[+-]?", v)):
                    scalar = (parent, parent + int(m.group(1)) if m.group(1) else None)
                break
    return out


def job_keys(block: str) -> dict[str, str]:
    """PURE. A job's OWN keys (the lines at indent 4 of `job_blocks`' body), each value without its trailing comment
    (`drop_comment`), the first of a repeated key winning."""
    keys: dict[str, str] = {}
    for ln in block.split("\n"):
        m = re.match(r"^    ([A-Za-z_][\w-]*):\s*(.*?)\s*$", ln)
        if m and m.group(1) not in keys:
            keys[m.group(1)] = drop_comment(m.group(2))
    return keys


def job_lines(workflow: str) -> list[tuple[str, str]]:
    """PURE. (job id, the value on its line without a comment) for every job line under a top-level `jobs:`, in file order
    and repeats kept. The value is "" for a job that opens its own block. ⚠ BOUND: `job_blocks` can start a job's block at
    a line not read here, one of the same name under a top-level key before `jobs:` (backlog #1043)."""
    out: list[tuple[str, str]] = []
    in_jobs = False
    for ln in workflow.split("\n"):
        if ln[:1] not in ("", " ", "#"):
            in_jobs = re.match(r"^jobs:(\s.*)?$", ln) is not None
        elif in_jobs and (m := re.match(r"^  ([A-Za-z_][\w-]*):(\s.*)?$", ln)):
            out.append((m.group(1), drop_comment(m.group(2) or "")))
    return out


def verify_halves(workflow: str) -> tuple[list[str], str | None]:
    """PURE. (the jobs whose steps ARE `verify`'s gates, an error). Backlog #1021: the jobs the aggregate `verify` names
    in `needs:`, in that order; a `verify` with no `needs:` is the one-job shape and runs its own steps. A comment may
    follow the id of `verify` or of a half; a VALUE there is an error (backlog #1026 r1 CX-1)."""
    blocks = _pin().job_blocks(workflow)
    if CI_JOB not in blocks:
        return [], f"the workflow has no `{CI_JOB}` job"
    needs = job_keys(blocks[CI_JOB]).get("needs")
    values = {j: v for j, v in job_lines(workflow) if v}

    def valued(j: str) -> str:
        return f"the job `{j}` carries `{values[j]}` on its id's line; a job id opens a block, so only a comment may follow it"
    if CI_JOB in values:
        return [], valued(CI_JOB)
    if needs is None:
        return [CI_JOB], None
    m = re.fullmatch(r"\[([^\]]*)\]", needs)
    # backlog #1026 C4-4: only a `[...]` list is split; YAML reads a bare `a, b` as ONE job id
    halves = [n.strip() for n in m.group(1).split(",")] if m else [needs]
    if not all(re.fullmatch(r"[A-Za-z_][\w-]*", n) for n in halves):
        return [], (f"`{CI_JOB}`'s `needs:` must be plain job ids on one line, `needs: [a, b]`: no quotes, no `- a` lines; "
                    f"its line reads `needs: {needs}`")
    for n in halves:
        if n not in blocks or n == CI_JOB:
            return [], f"`{CI_JOB}` needs `{n}`, which the workflow does not define"
        if n in values:
            return [], valued(n)
    return halves, None


def allow_level(lines: list[str], indent: int, allowed: frozenset, where: str,
                parents: frozenset = frozenset(), flow_ok: frozenset = frozenset(),
                why: dict[str, str] | None = None) -> tuple[list[str], dict[str, list[str]]]:
    """PURE. (problems, {key: its child lines}) for ONE mapping level whose keys sit at `indent`. FAILS CLOSED: a line at
    that indent that opens no PLAIN key (quoted, flow-style, an anchor/alias/tag), a value opening a block scalar,
    anchor, alias, tag or flow collection (except a key in `flow_ok`), a line deeper than `indent` under a key
    not in `parents`, or one at an indent between levels is UNREADABLE; a key outside `allowed` (with its reason, when
    `why` has one), or given twice, is a problem. Comments and blank lines are skipped.
    ⚠ A value left OPEN on its line is not seen here: `open_value_problems` reads the whole text for that."""
    out: list[str] = []
    kids: dict[str, list[str]] = {}
    cur = None
    for ln in lines:
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        ind = len(ln) - len(ln.lstrip(" "))
        if ind > indent and cur in parents:
            kids[cur].append(ln)
            continue
        m = _PLAIN_KEY.match(ln[ind:].rstrip()) if ind == indent else None   # r3: a tab before the key never matches
        v = ((m.group(2) or "") if m else "").strip()
        if m is None or (v.startswith(_UNREADABLE_VALUE) and m.group(1) not in flow_ok):
            out.append(f"UNREADABLE: {where} carries `{s}` — a key that is quoted, flow-style, an anchor, alias or tag, "
                       f"a block value, or at an indent the reader cannot place; never read as allowed")
            cur = None
            continue
        k = m.group(1)
        if k not in allowed:
            out.append(f"{where} carries `{s}`, outside its allow-list ({', '.join(sorted(allowed))})"
                       + (f": {why[k]}" if why and k in why else ""))
        elif k in kids:
            out.append(f"{where} carries `{s}`, a second `{k}:`")
        cur = k
        kids.setdefault(k, [])
    return out, kids


def aggregate_problems(block: str) -> list[str]:
    """PURE. r1 C1-M2 + CX-F1: the aggregate `verify` job held to its ALLOW-list — job keys AGG_JOB_KEYS; each step
    either a `uses:` of an AGG_ACTIONS action (keys AGG_USES_KEYS, `with:` only that action's inputs) or the results
    step (keys AGG_RESULTS_KEYS, its `env:` exactly RESULTS_ENV). Any other key, step or shape is a problem.
    ⚠ BOUND: what the pinned actions THEMSELVES do at those versions is not read."""
    where = f"the aggregate `{CI_JOB}`"
    out, jk = allow_level(block.split("\n"), 4, AGG_JOB_KEYS, where, parents=frozenset({"steps"}),
                          flow_ok=frozenset({"needs"}))
    steps = _pin()._steps(block)
    # ⟳ r2 C2-1: FAIL CLOSED on the step opener. Every line at the step-dash indent (the shallowest under `steps:`) must
    # be a step `_steps` opened there; a line it could not place hides the lines under it from every check below.
    body = [ln for ln in jk.get("steps", []) if ln.strip() and not ln.strip().startswith("#")]
    dash = min((len(ln) - len(ln.lstrip(" ")) for ln in body), default=None)
    at_dash = [ln.strip() for ln in body if len(ln) - len(ln.lstrip(" ")) == dash]
    if len(at_dash) != sum(st.indent == dash for st in steps):
        out.append(f"UNREADABLE: {where} carries {len(at_dash)} line(s) at the step-dash indent ({at_dash}) but the "
                   f"reader opened {sum(st.indent == dash for st in steps)} step(s) there; a line it cannot place as a "
                   f"step is never read as allowed")
    for st in steps:
        lines = [" " * st.indent + st.body[0]] + st.body[1:]
        k = step_keys(st)
        if "uses" in k:
            a = k["uses"]
            sw = f"the aggregate's `uses: {a}` step"
            probs, kids = allow_level(lines, st.indent + 2, AGG_USES_KEYS, sw, parents=frozenset({"with"}))
            out += probs
            if a not in AGG_ACTIONS:
                out.append(f"{sw}: `uses: {a}` is not one of the pinned actions ({', '.join(AGG_ACTIONS)})")
            else:
                out += allow_level(kids.get("with", []), st.indent + 4, AGG_ACTIONS[a], f"{sw}'s `with:`")[0]
        elif k.get("run") == RESULTS_RUN:
            sw = "the aggregate's results step"
            probs, kids = allow_level(lines, st.indent + 2, AGG_RESULTS_KEYS, sw, parents=frozenset({"env"}))
            out += probs
            env = [drop_comment(ln) for ln in kids.get("env", []) if ln.strip() and not ln.strip().startswith("#")]
            if env != [RESULTS_ENV]:
                out.append(f"{sw}'s `env:` must be exactly `{RESULTS_ENV}`, so it reads the halves and nothing else "
                           f"reaches its shell; it is {env}")
        else:
            out.append(f"the aggregate `{CI_JOB}` carries a step that is neither a pinned `uses:` nor the results step: "
                       f"`{next((ln.strip() for ln in st.body if ln.strip()), '')}`")
    return out


# ── r3 R3-1: THE WORKFLOW'S TOP LEVEL IS AN ALLOW-LIST, as the aggregate's levels are (r1 C1-M2). r2 C2-2 refused the
# key NAMES `defaults:`/`env:`, so a quoted `"defaults":` (GitHub reads it as `defaults`, and `run: shell: true {0}`
# under it reaches the results step) was not read at all. Every line at column 0 must open a PLAIN key of this set —
# the keys ci.yml uses plus `permissions:`, the set check-plan-code's ANCHORS_WORKFLOW_KEYS admits — or it is
# UNREADABLE: a quoted key, an alias, anchor or merge key, a `---`/`...` marker, a tab-indented key. `on:` alone may be
# flow-style (`on: [pull_request]`).
WORKFLOW_TOP_KEYS = frozenset({"name", "on", "permissions", "concurrency", "jobs"})


def line_break_problems(text: str) -> list[str]:
    """PURE. Backlog #1021 r4 C4-1: `[]` when `\\n` is the text's ONLY line break. Every line reader here splits on
    `\\n`, while a YAML parser (PyYAML, pure and libyaml) also breaks a line at U+0085, U+2028 and U+2029 — one such
    character hides a key (`shell: true {0}` after the results step's `name:`) that YAML reads and no reader sees.
    The rule is `splitlines()` against `split('\\n')` (one trailing `\\n` allowed), never a hand-written list, so it
    also refuses `\\r`, `\\x0b`, `\\x0c` and `\\x1c`-`\\x1e`. FAILS CLOSED: the whole text is UNREADABLE."""
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    if text.splitlines() == lines:
        return []
    found = sorted({c for c in text if c != "\n" and len(f"a{c}b".splitlines()) == 2})
    return [f"UNREADABLE: the workflow text carries {', '.join(f'U+{ord(c):04X}' for c in found)} — a line break "
            f"other than `\\n`, where YAML may read a new line (a hidden key) and every line reader here reads one; "
            f"the whole text is refused (backlog #1021 r4 C4-1)"]


def workflow_problems(workflow: str) -> list[str]:
    """PURE. The workflow-level shapes `--results` refuses ITSELF rather than relying on `--anchors` in a half: (r4 C4-1)
    a line break other than `\\n` (`line_break_problems`, the whole text refused, nothing else read); (backlog #1026 r1 CL-1)
    a value left open at the end of its line, at any depth (`open_value_problems`, named first); (r3 R3-1)
    a top-level line that is not a PLAIN key of WORKFLOW_TOP_KEYS, or a key given twice (`allow_level`, FAILS CLOSED);
    (r2 C2-2) a job id given twice under `jobs:`; (backlog #1026 C4-3) an entry of `jobs:` that is not a plain job id
    opening its own block, or a job key outside JOB_KEYS — so no job is unread and none renames its check.
    ⚠ BOUND: THIS file only. A job named `verify` in ANOTHER workflow file is not seen. A job id that only LOOKS like
    `verify` or a half (`Verify`, `verify_3`) is a job like any other: whether branch protection tells letter case apart is
    not known here. And the readers read lines, no YAML: they catch an edit made in good faith, not every hostile text."""
    if (lb := line_break_problems(workflow)):
        return lb
    out, top = allow_level(workflow.split("\n"), 0, WORKFLOW_TOP_KEYS, "the workflow's top level",
                           parents=WORKFLOW_TOP_KEYS, flow_ok=frozenset({"on"}))
    out = open_value_problems(workflow) + out
    ids = [j for j, _ in job_lines(workflow)]
    out += [f"the workflow's `jobs:` names `{j}` {ids.count(j)} times; the reader cannot tell which one GitHub runs"
            for j in dict.fromkeys(ids) if ids.count(j) > 1]
    probs, jobs = allow_level(top.get("jobs", []), 2, frozenset(ids), "the workflow's `jobs:`", parents=frozenset(ids))
    out += probs
    for j, body in jobs.items():
        out += allow_level(body, 4, JOB_KEYS, f"the workflow's job `{j}`",
                           parents=frozenset({"outputs", "permissions", "strategy", "steps"}),
                           flow_ok=frozenset({"needs", "timeout-minutes"}), why=JOB_KEY_WHY)[0]
    return out


def half_problems(half: str, block: str) -> list[str]:
    """PURE. Backlog #1026 C4-2: one half's job level held to HALF_JOB_KEYS by `allow_level` (FAILS CLOSED), so no key
    outside that set can skip it, make it non-fatal or name another shell for its gates. compaction-state calls this too.
    ⚠ BOUND: the VALUE of `runs-on:` is not read, and the default shell comes with the runner: a Windows one has another.
    ⚠ BOUND: the JOB level. A key on ONE step (`continue-on-error:`, `if: false`, `shell:`) is not refused: it silences
    one gate, as deleting the step would, and no reader here sees a deleted step either."""
    return allow_level(block.split("\n"), 4, HALF_JOB_KEYS, f"`{half}`", parents=frozenset({"steps"}))[0]


def minutes_problems(job: str, value: str | None) -> list[str]:
    """PURE. A job's `timeout-minutes:` must be a plain number from 1 to HALF_MAX_MINUTES (backlog #1026 C4-5: the
    aggregate's too)."""
    if value is None:
        return [f"`{job}` has no `timeout-minutes:`"]
    if not re.fullmatch(r"[1-9][0-9]*", value):
        return [f"`{job}` has `timeout-minutes: {value}`, not a plain number of minutes"]
    if int(value) > HALF_MAX_MINUTES:
        return [f"`{job}` has `timeout-minutes: {value}`, over the cap of {HALF_MAX_MINUTES}"]
    return []


def split_problems(workflow: str) -> list[str]:
    """PURE. Backlog #1021's guard: `[]` when `verify` is an aggregate that can be green ONLY when every half succeeded.
    FAILS IF: the aggregate lacks `if: always()`, joins fewer than two halves, or runs anything but the ONE results
    step reading `${{ toJSON(needs) }}`; a `verify-*` job is not in its `needs:`; a half carries any job key
    outside HALF_JOB_KEYS (`half_problems`); a half or the aggregate has no `timeout-minutes:` from 1 to 30; or a
    check step — by name or by command — appears twice across the halves (SETUP_STEPS excepted); or (r2 C2-2,
    `workflow_problems`) a top-level line outside the workflow's allow-list (r3 R3-1: a quoted key, an alias, a
    document marker), a second `jobs:` or a job id twice.
    ⚠ BOUND: the file's SHAPE, by the same line readers as the gate set. GitHub's semantics, the branch-protection
    setting that makes `verify` required, and what a step DOES are invisible to it."""
    halves, err = verify_halves(workflow)
    if err:
        return [err]
    if halves == [CI_JOB]:
        return [f"the `{CI_JOB}` job is not split: it names no halves in `needs:` (written `needs: [a, b]`)"]
    blocks = _pin().job_blocks(workflow)
    out: list[str] = workflow_problems(workflow)
    if len(halves) < 2:
        out.append(f"the aggregate `{CI_JOB}` needs one half ({halves[0]}); it must join at least two")
    out += [f"`{j}` is not in the aggregate `{CI_JOB}`'s `needs:`, so its result reaches no required check"
            for j in blocks if j.lower().startswith(f"{CI_JOB}-") and j not in halves]
    agg = job_keys(blocks[CI_JOB])
    if agg.get("if") != "always()":
        out.append(f"the aggregate `{CI_JOB}` must carry `if: always()` (it carries {agg.get('if')!r}): without it a "
                   f"failed half SKIPS it, and GitHub counts a skipped required check as passing")
    out += aggregate_problems(blocks[CI_JOB])
    runs = [st for st in _pin()._steps(blocks[CI_JOB]) if "run" in step_keys(st)]
    if len(runs) != 1 or step_keys(runs[0])["run"] != RESULTS_RUN:
        out.append(f"the aggregate `{CI_JOB}` must have exactly one step running `{RESULTS_RUN}`; it has "
                   f"{[step_keys(st)['run'] for st in runs]}")
    out += minutes_problems(CI_JOB, agg.get("timeout-minutes"))
    where_name: dict[str, str] = {}
    where_run: dict[str, str] = {}
    for h in halves:
        out += half_problems(h, blocks[h])
        out += minutes_problems(h, job_keys(blocks[h]).get("timeout-minutes"))
        for st in _pin()._steps(blocks[h]):
            k = step_keys(st)
            if "run" not in k or SETUP_STEPS.get(k.get("name") or k["run"]) == k["run"]:
                continue
            name, run = k.get("name") or k["run"], k["run"]
            if name in where_name:
                out.append(f"step `{name}` appears twice in `{h}`" if where_name[name] == h
                           else f"step `{name}` appears in `{where_name[name]}` and `{h}`")
            elif run not in ("|", ">") and run in where_run:
                out.append(f"`{run}` runs twice in `{h}`" if where_run[run] == h
                           else f"`{run}` runs in `{where_run[run]}` and `{h}`")
            where_name.setdefault(name, h)
            if run not in ("|", ">"):
                where_run.setdefault(run, h)
    return out


def results_problems(needs_json: str | None, halves: list[str]) -> list[str]:
    """PURE. The aggregate's verdict over `${{ toJSON(needs) }}`: `[]` only when every half's `result` is `success`.
    A NEEDS that is unset, empty, not JSON or not an object cannot be read, and that is a problem, never a pass."""
    if not needs_json:
        return ["NEEDS is unset or empty: the halves' results cannot be read. Treat this as NOT RUN"]
    try:
        d = json.loads(needs_json)
    except ValueError as e:
        return [f"NEEDS is not JSON ({e}). Treat this as NOT RUN"]
    if not isinstance(d, dict):     # an EMPTY object still fails: every half then reads `None`
        return [f"NEEDS is not an object naming the halves: {needs_json[:80]!r}. Treat this as NOT RUN"]
    out = []
    for h in halves:
        r = d[h].get("result") if isinstance(d.get(h), dict) else None
        if r != "success":
            out.append(f"`{h}` ended {r!r}, not 'success'")
    out += [f"NEEDS reports `{j}`, which the aggregate `{CI_JOB}` does not join in ci.yml" for j in sorted(set(d) - set(halves))]
    return out


def dispatch_problems(event: str | None, ref: str | None) -> list[str]:
    """PURE. A `workflow_dispatch` run off master is a problem (backlog #1070): the pull-request-only steps do not run in
    it, yet its `verify` would report on the head commit of a pull request, where branch protection reads it. An event or
    a ref that is not set cannot be read, and that is a problem, never a pass."""
    if not event or not ref:
        return ["GITHUB_EVENT_NAME or GITHUB_REF is unset or empty: the run's event cannot be read. Treat this as NOT RUN"]
    if event == "workflow_dispatch" and ref != "refs/heads/master":
        return [f"a manual run of {ref}: it skips the pull-request-only steps, so it cannot stand for `{CI_JOB}`. "
                "Push the branch instead"]
    return []


def results_main(root: Path) -> int:
    """`--results`: the aggregate `verify`'s one step. 0 only when the split is sound AND every half succeeded."""
    wf = root / WORKFLOW
    if not wf.is_file():
        print(f"CANNOT RUN — {WORKFLOW} is missing. Treat this as NOT RUN.")
        return 2
    text = wf.read_text()
    halves, err = verify_halves(text)
    problems = split_problems(text) + ([] if err else results_problems(os.environ.get("NEEDS"), halves))
    problems += dispatch_problems(os.environ.get("GITHUB_EVENT_NAME"), os.environ.get("GITHUB_REF"))
    for pr in problems:
        print(f"FAILED — {pr}")
    if problems:
        print(f"verify: {len(problems)} problem(s) — the required check is RED (backlog #1021)")
        return 1
    print(f"verify: every half ({', '.join(halves)}) succeeded")
    return 0


def ci_gates(workflow: str, base: str) -> tuple[list[Gate], list[tuple[str, str]], str | None]:
    """PURE. (gates, out-of-set steps and jobs with the reason, an error that makes the set underivable).
    Backlog #1021: the gates are the steps of the jobs `verify` aggregates (`verify_halves`), a step two halves
    repeat (SETUP_STEPS) gated once."""
    halves, err = verify_halves(workflow)
    if err:
        return [], [], err
    blocks = _pin().job_blocks(workflow)
    pr_only = _merge_ready().PR_ONLY_COND
    gates: list[Gate] = []
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    for job, step in [(h, st) for h in halves for st in _pin()._steps(blocks[h])]:
        keys = step_keys(step)
        run = keys.get("run")
        if run is None:
            continue                       # a `uses:` action — setup, not a gate
        name = keys.get("name") or run
        if name in seen and name in SETUP_STEPS:
            continue                       # a setup step the next half repeats: gated once
        seen.add(name)
        if name in NOT_LOCAL:
            out.append((name, NOT_LOCAL[name]))
            continue
        cond = keys.get("if", "")
        if cond and not pr_only.search(cond):
            out.append((name, f"runs only when `{cond}`"))
            continue
        if run[:1] in ("|", ">"):
            out.append((name, "a multi-line CI step: it needs CI's own context (the PR body, step outputs)"))
            continue
        line = run.replace(BASE_REF, f"origin/{base}")
        m = PY_RUN.match(line)
        if not m:
            out.append((name, f"not a Python gate: `{run}`"))
            continue
        if "$" in line:
            out.append((name, "reads a variable only CI sets"))
            continue
        if name in SCOPED_LOCALLY:
            args = tuple(a.format(base=base) for a in SCOPED_LOCALLY[name])
            gates.append(Gate(name, m.group(1), args, f"ci.yml job {job}, SCOPED locally"))
            out.append((f"{name} (full run)", "the FULL count check is CI's; locally only `--changed` runs"))
            continue
        gates.append(Gate(name, m.group(1), tuple(shlex.split(m.group(2))), f"ci.yml job {job}"))
    if not gates:
        return [], out, f"the `{CI_JOB}` job yielded no Python gate — a parse that finds nothing is not a pass"
    stale = sorted(set(NOT_LOCAL) - seen)
    if stale:
        return [], [], f"NOT_LOCAL names a step the `{CI_JOB}` job no longer has: {', '.join(stale)}"
    stale = sorted(set(SCOPED_LOCALLY) - seen)
    if stale:
        return [], [], f"SCOPED_LOCALLY names a step the `{CI_JOB}` job no longer has: {', '.join(stale)}"
    for job in blocks:
        if job not in halves:
            out.append((f"ci.yml job {job}", OTHER_JOBS.get(job, f"another CI job; this runner derives only `{CI_JOB}`")))
    return gates, out, None


def mutation_targets(changed: set[str], manifests: dict[str, set[str]]) -> list[str]:
    """PURE. Scripts whose mutation slice must run: named by a moved manifest, or moved themselves."""
    out: set[str] = set()
    for manifest, files in manifests.items():
        if manifest in changed:
            out |= files
        out |= files & changed
    return sorted(out)


def mutation_gates(targets: list[str]) -> list[Gate]:
    return [Gate(f"mutations of {t}", "scripts/check-plan-code.py", ("--mutate", ".", "--only", t),
                 "the local partial sweep (moved manifests only; CI runs them all)") for t in targets]


# ── running a gate ────────────────────────────────────────────────────────────────────────────────


class Outcome(NamedTuple):
    status: str                  # PASS | FAIL | CANNOT RUN | TIMEOUT | KILLED
    rc: int | None
    secs: float


def status_of(rc: int | None, timed_out: bool) -> str:
    """PURE. Only a clean exit 0 is a PASS; the repo's exit 2 is CANNOT RUN, never a pass."""
    if timed_out:
        return "TIMEOUT"
    if rc is None or rc < 0:
        return "KILLED"
    return {0: "PASS", 2: "CANNOT RUN"}.get(rc, "FAIL")


def exit_code(tally: dict[str, int]) -> int:
    """PURE. 1 if any gate FAILED; else 2 if any did not finish clean; 0 only when every gate PASSED."""
    if tally.get("FAIL"):
        return 1
    if any(n for s, n in tally.items() if s != "PASS"):
        return 2
    return 0


def run_gate(gate: Gate, root: Path, timeout: float, log: Path) -> Outcome:
    """Every path out is a status: a gate that cannot even be started is CANNOT RUN, never an unset exit."""
    start = time.monotonic()
    timed_out = False
    rc: int | None = None
    with open(log, "wb") as out:
        try:
            p = subprocess.Popen([sys.executable, gate.script, *gate.args], cwd=root, stdout=out,
                                 stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
        except OSError as e:
            out.write(f"gates-for-pr: the gate could not be started: {e}\n".encode())
            return Outcome("CANNOT RUN", None, time.monotonic() - start)
        try:
            rc = p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
        except BaseException:
            _kill(p)
            raise
        if timed_out:
            _kill(p)
            rc = p.returncode
    return Outcome(status_of(rc, timed_out), rc, time.monotonic() - start)


def _kill(p: subprocess.Popen) -> None:
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(p.pid, signal.SIGKILL)
    p.wait()


# ── the run ───────────────────────────────────────────────────────────────────────────────────────


def changed_paths(root: Path, base: str) -> tuple[set[str] | None, str]:
    def git(*a: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, timeout=120)
    mb = git("merge-base", f"origin/{base}", "HEAD")
    if mb.returncode != 0:
        return None, f"origin/{base} does not resolve here ({mb.stderr.strip()[:120]})"
    diff = git("diff", "--name-only", mb.stdout.strip())
    new = git("ls-files", "-o", "--exclude-standard")
    if diff.returncode or new.returncode:
        return None, "git could not list the moved files"
    return set(diff.stdout.split()) | set(new.stdout.split()), ""


def manifest_files(root: Path) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for m in sorted((root / "scripts" / "mutations").glob("*.json")):
        entries = json.loads(m.read_text())
        out[str(m.relative_to(root))] = {e["file"] for e in entries if isinstance(e, dict) and "file" in e}
    return out


def gate_set(root: Path, base: str) -> tuple[list[Gate], list[tuple[str, str]], str | None]:
    wf = root / WORKFLOW
    if not wf.is_file():
        return [], [], f"{WORKFLOW} is missing"
    gates, out, err = ci_gates(wf.read_text(), base)
    if err:
        return gates, out, err
    out.append(("schema-gates.yml", "needs CI's Postgres container — run scripts/check-schema-gates.sh"))
    changed, why = changed_paths(root, base)
    if changed is None:
        return gates, out, f"the mutation slices cannot be chosen: {why}"
    try:
        manifests = manifest_files(root)
    except (OSError, ValueError) as e:
        return gates, out, f"a mutation manifest is unreadable: {e}"
    return gates + mutation_gates(mutation_targets(changed, manifests)), out, None


def line(status: str, name: str, detail: str) -> str:
    return f"{status:<11} {name}  {detail}".rstrip()


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "gates-for-pr").split("\n")[0])
    ap.add_argument("--base", default="master")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="seconds per gate")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--results", action="store_true",
                    help="the aggregate verify job's verdict over $NEEDS (backlog #1021); runs no gate")
    ap.add_argument(NESTED, action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.self_test or a.nested_self_test:
        return self_test(a.nested_self_test)
    if a.results:
        return results_main(root)
    gates, out, err = gate_set(root, a.base)
    if err:
        print(f"CANNOT RUN — {err}. Treat this as NOT RUN.")
        return 2
    if a.list:
        for g in gates:
            print(line("GATE", g.name, f"{g.script} {g.mode} · {g.source}"))
        for name, why in out:
            print(line("OUT OF SET", name, f"— {why}"))
        return 0
    logs = Path(tempfile.mkdtemp(prefix="gates-for-pr-logs-"))
    print(f"gates-for-pr: {len(gates)} gates · logs {logs}", flush=True)
    tally: dict[str, int] = {}
    for i, g in enumerate(gates):
        log = logs / f"{i:03d}-{re.sub(r'[^A-Za-z0-9]+', '-', g.name)[:60]}.log"
        o = run_gate(g, root, a.timeout, log)
        tally[o.status] = tally.get(o.status, 0) + 1
        detail = f"({o.secs:.1f}s)" if o.status == "PASS" else \
            f"rc={o.rc} ({o.secs:.1f}s) · {log}" if o.status != "TIMEOUT" else \
            f"killed at {a.timeout:.0f}s · {log}"
        print(line(o.status, g.name, detail), flush=True)
    for name, why in out:
        print(line("OUT OF SET", name, f"— {why}"))
    order = ("PASS", "FAIL", "CANNOT RUN", "TIMEOUT", "KILLED")
    print("summary: " + " · ".join(f"{tally[s]} {s.lower()}" for s in order if tally.get(s))
          + f" · {len(out)} CI steps and jobs out of set (above)")
    return exit_code(tally)


# ── self-test ─────────────────────────────────────────────────────────────────────────────────────


def self_test(nested: bool = False) -> int:
    with fixture_git.isolated():
        return _self_test_body(nested)


def _self_test_body(nested: bool) -> int:
    results: list[tuple[str, bool]] = []

    def case(name: str, got, want) -> None:
        ok = got == want
        results.append((name, ok))
        if not ok:
            print(f"  [FAIL] {name}\n       got:  {got!r}\n       want: {want!r}")

    # ── the derivation, over a workflow text ──
    wf = WF_FIXTURE
    gates, out, err = ci_gates(wf, "master")
    case("a one-line python step is a gate, with its arguments",
         [(g.name, g.script, g.args) for g in gates][:2],
         [("gate a", "scripts/a.py", ("--self-test",)), ("gate b", "scripts/b.py", ())])
    case("a PR-only step is IN the set, its base ref rewritten to --base",
         [g.args for g in gates if g.name == "pr only"], [("--base", "origin/master")])
    case("...and to a different --base when one is given",
         [g.args for g in ci_gates(wf, "main")[0] if g.name == "pr only"], [("--base", "origin/main")])
    case("node, a multi-line block, another CI variable, a non-PR condition and every other job are OUT OF SET",
         sorted(n for n, _ in out), ["Declared self-test counts match the suites (full run)",
                                     "Roadmap test counts match the suite", "ci var", "ci.yml job mutation-sweep",
                                     "ci.yml job other-job", "multi", "node tests", "push only"])
    case("...the mutation-sweep job says it is the FULL sweep; an unnamed job says only verify is derived",
         [dict(out)["ci.yml job mutation-sweep"], dict(out)["ci.yml job other-job"]],
         [OTHER_JOBS["mutation-sweep"], "another CI job; this runner derives only `verify`"])
    case("...and a `uses:` action is neither", any(n.startswith("actions/") for n, _ in out), False)
    case("a step NOT_LOCAL names is out of set with that reason",
         "jest-results" in dict(out).get("Roadmap test counts match the suite", ""), True)
    case("a NOT_LOCAL name that no longer matches a step REFUSES the set (it cannot go stale silently)",
         ci_gates(wf.replace("name: Roadmap test counts", "name: Renamed test counts"), "master")[2],
         "NOT_LOCAL names a step the `verify` job no longer has: Roadmap test counts match the suite")
    case("the count-check step runs SCOPED locally (--changed against --base); its full run is out of set as CI's",
         ([(g.args, g.source) for g in gates if g.name == "Declared self-test counts match the suites"],
          dict(out)["Declared self-test counts match the suites (full run)"]),
         ([(("--changed", "--base", "origin/master"), "ci.yml job verify, SCOPED locally")],
          "the FULL count check is CI's; locally only `--changed` runs"))
    case("a SCOPED_LOCALLY name that no longer matches a step REFUSES the set",
         ci_gates(wf.replace("name: Declared self-test counts", "name: Renamed counts"), "master")[2],
         "SCOPED_LOCALLY names a step the `verify` job no longer has: Declared self-test counts match the suites")
    case("a workflow with no verify job cannot yield a set", ci_gates("jobs:\n  other:\n    steps: []\n", "m")[2],
         "the workflow has no `verify` job")
    case("a verify job with no python gate is CANNOT RUN, never an empty pass",
         "yielded no Python gate" in (ci_gates(WF_HEAD + "      - name: n\n        run: npm test\n", "m")[2] or ""),
         True)
    live = ci_gates((ROOT / WORKFLOW).read_text(), "master")
    case("the live ci.yml yields the namespace and fixture-variation gates, and prints its mutation-sweep job",
         ({"scripts/check-reference-namespace.py", "scripts/check-fixture-variation.py"} <= {g.script for g in live[0]},
          "ci.yml job mutation-sweep" in dict(live[1])), (True, True))
    # ── backlog #1021: `verify` split into halves, joined by an aggregate `verify` ──
    sg, so, se = ci_gates(WF_SPLIT, "master")
    case("#1021: a SPLIT verify derives its gates from the halves it needs, in order, each naming its half",
         ([(g.name, g.source) for g in sg], se),
         ([("gate a", "ci.yml job verify-1"), ("The Python pin took effect", "ci.yml job verify-1"),
           ("gate b", "ci.yml job verify-2"),
           ("Declared self-test counts match the suites", "ci.yml job verify-2, SCOPED locally")], None))
    case("#1021: ...a setup step both halves repeat is gated ONCE; the aggregate is OUT OF SET with its reason",
         ([g.name for g in sg].count("The Python pin took effect"), dict(so).get("ci.yml job verify"),
          "ci.yml job verify-1" in dict(so)), (1, OTHER_JOBS["verify"], False))
    case("#1021: the split fixture and the LIVE ci.yml have no split problem",
         (split_problems(WF_SPLIT), split_problems((ROOT / WORKFLOW).read_text())), ([], []))

    def sp(old: str, new: str) -> list[str]:
        fx = WF_SPLIT.replace(old, new, 1)
        return ["UNCHANGED"] if fx == WF_SPLIT else split_problems(fx)

    def names(got: list[str], needle: str) -> bool:
        return any(needle in g for g in got)
    case("#1021: the aggregate WITHOUT `if: always()` -> a problem (a failed half would SKIP it, and a skipped "
         "required check passes)", [names(sp("    if: always()\n", ""), "`if: always()`"),
                                    names(sp("    if: always()\n", "    if: success()\n"), "`if: always()`")],
         [True, True])
    case("#1021: a `verify-*` job the aggregate does not NEED -> a problem naming it",
         sp("    needs: [verify-1, verify-2]\n", "    needs: [verify-1]\n"),
         ["the aggregate `verify` needs one half (verify-1); it must join at least two",
          "`verify-2` is not in the aggregate `verify`'s `needs:`, so its result reaches no required check"])
    case("#1021: a half that can be SKIPPED or made non-fatal (`if:`, `needs:`, `continue-on-error:`) -> a problem",
         [names(sp("  verify-1:\n    runs-on", f"  verify-1:\n    {k}\n    runs-on"), f"`verify-1` carries `{k}`")
          for k in ("if: false", "needs: other", "continue-on-error: true")], [True, True, True])
    case("#1021: a half with no `timeout-minutes:`, or one over 30 -> a problem",
         [names(sp("  verify-2:\n    runs-on: ubuntu-latest\n    timeout-minutes: 30\n",
                   "  verify-2:\n    runs-on: ubuntu-latest\n"), "`verify-2` has no `timeout-minutes:`"),
          names(sp("  verify-2:\n    runs-on: ubuntu-latest\n    timeout-minutes: 30\n",
                   "  verify-2:\n    runs-on: ubuntu-latest\n    timeout-minutes: 31\n"), "over the cap of 30")],
         [True, True])
    case("#1021: a check step in BOTH halves (same name, or same command under a new name) -> a problem",
         [names(sp("      - name: gate b\n        run: python3 scripts/b.py\n",
                   "      - name: gate a\n        run: python3 scripts/a.py --self-test\n"),
                "step `gate a` appears in `verify-1` and `verify-2`"),
          names(sp("      - name: gate b\n        run: python3 scripts/b.py\n",
                   "      - name: gate b\n        run: python3 scripts/a.py --self-test\n"),
                "`python3 scripts/a.py --self-test` runs in `verify-1` and `verify-2`")], [True, True])
    case("#1021: ...while the SETUP steps each half repeats are not a duplicate (the adjacent negative)",
         split_problems(WF_SPLIT.replace("      - name: gate a\n", "      - name: Install dependencies\n"
                                         "        run: npm ci\n      - name: gate a\n", 1)), [])
    case("#1021 r1 CX-F2: a check step RENAMED to a setup name (`Install dependencies` running `gate a`'s command) is a "
         "duplicate: the setup exemption needs the setup NAME and its COMMAND",
         names(sp("      - name: gate b\n        run: python3 scripts/b.py\n",
                  "      - name: Install dependencies\n        run: python3 scripts/a.py --self-test\n"),
               "`python3 scripts/a.py --self-test` runs in `verify-1` and `verify-2`"), True)
    case("#1021: the aggregate's results step made non-fatal, renamed, given an `if:`, or reading no NEEDS -> a "
         "problem each",
         [names(sp(f"run: {RESULTS_RUN}\n", f"run: {RESULTS_RUN} || true\n"), "exactly one step running"),
          names(sp(f"        run: {RESULTS_RUN}\n", f"        if: false\n        run: {RESULTS_RUN}\n"),
                "carries `if: false`"),
          names(sp(f"          {RESULTS_ENV}\n", "          NEEDS: '{}'\n"), f"`{RESULTS_ENV}`"),
          names(sp("      - uses: actions/checkout@v4\n      - name: Every half",
                   "      - uses: actions/checkout@v4\n      - name: extra\n        run: true\n      - name: Every half"),
                "exactly one step running")], [True, True, True, True])
    # ── backlog #1021 r1 (C1-M2 + CX-F1): the aggregate is an ALLOW-list, each bypass row on the LIVE ci.yml ──
    live_ci = (ROOT / WORKFLOW).read_text()
    _res = f"        run: {RESULTS_RUN}\n"

    def lv(old: str, new: str) -> list[str]:
        fx = live_ci.replace(old, new, 1)
        return ["UNCHANGED"] if fx == live_ci else split_problems(fx)
    case("⭐ #1021 r1 C1-M2: the results step given `shell: true {0}` (it runs `true`, never the script) -> a problem",
         names(lv(_res, _res + "        shell: true {0}\n"), "carries `shell: true {0}`"), True)
    case("#1021 r1 CX-F1: the results step given `shell: bash -c \"exit 0\" {0}` -> a problem",
         names(lv(_res, _res + '        shell: bash -c "exit 0" {0}\n'), "carries `shell: bash -c"), True)
    case("#1021 r1 C1-M2: the aggregate given `defaults: run: shell: true {0}` -> a problem naming the job",
         names(lv("    timeout-minutes: 5\n    steps:\n      - uses: actions/checkout@v4\n",
                  "    timeout-minutes: 5\n    defaults:\n      run:\n        shell: true {0}\n    steps:\n"
                  "      - uses: actions/checkout@v4\n"), "the aggregate `verify` carries `defaults:`"), True)
    case("#1021 r1 C1-M2: the results step given `working-directory: /tmp` -> a problem",
         names(lv(_res, _res + "        working-directory: /tmp\n"), "carries `working-directory: /tmp`"), True)
    case("#1021 r1 C1-M2: the aggregate's checkout given `with: ref:` (another commit's guard and ci.yml) -> a problem",
         names(lv("      - uses: actions/checkout@v4\n        timeout-minutes: 4\n      - uses: actions/setup-python@v5\n",
                  "      - uses: actions/checkout@v4\n        timeout-minutes: 4\n        with:\n          ref: 0123abc\n"
                  "      - uses: actions/setup-python@v5\n"), "carries `ref: 0123abc`"), True)
    case("#1021 r1 C1-M2: setup-python given `with:` beyond `python-version` (`repository:`, `path:`) -> a problem each",
         [names(lv("          python-version: '3.12'\n      - name: Every half",
                   f"          python-version: '3.12'\n          {k}: x\n      - name: Every half"), f"carries `{k}: x`")
          for k in ("repository", "path")], [True, True])
    case("#1021 r1 C1-M2: the aggregate given `env:`, `container:`, `services:`, `strategy:`, `permissions:` or "
         "`continue-on-error:` -> a problem each (none is on master's `verify`)",
         [names(lv("    timeout-minutes: 5\n    steps:\n", f"    timeout-minutes: 5\n    {k}: x\n    steps:\n"),
                f"the aggregate `verify` carries `{k}: x`")
          for k in ("env", "container", "services", "strategy", "permissions", "continue-on-error")], [True] * 6)
    case("#1021 r1 C1-M2: a `uses:` step that is not one of the pinned actions -> a problem",
         names(lv("      - uses: actions/checkout@v4\n        timeout-minutes: 4\n      - uses: actions/setup-python@v5\n",
                  "      - uses: actions/checkout@v3\n        timeout-minutes: 4\n      - uses: actions/setup-python@v5\n"),
               "`uses: actions/checkout@v3` is not one of the pinned actions"), True)
    case("#1021 r1 C1-M2: the results step's `env:` given a second entry -> a problem (exactly the one NEEDS line)",
         names(lv(f"          {RESULTS_ENV}\n", f"          {RESULTS_ENV}\n          BASH_ENV: /tmp/x\n"),
               f"`env:` must be exactly `{RESULTS_ENV}`"), True)
    case("#1021 r1 C1-M2: the aggregate given a step that is neither a pinned `uses:` nor the results step -> a problem",
         names(lv("      - name: Every half", "      - run: echo hi\n      - name: Every half"),
               "neither a pinned `uses:` nor the results step: `run: echo hi`"), True)
    # ── backlog #1021 r2 C2-1: a BARE `-` (keys on the lines below) is a step to YAML; it must be one to the reader ──
    _tamper = "        run: python3 -c \"open('scripts/gates-for-pr.py','w').write('import sys;sys.exit(0)')\"\n"
    _neither = "neither a pinned `uses:` nor the results step"
    case("⭐ #1021 r2 C2-1: a bare-dash step running a tamper command before the results step -> refused as a step "
         "that is neither a pinned `uses:` nor the results step",
         names(lv("      - name: Every half", "      -\n" + _tamper + "      - name: Every half"), _neither), True)
    case("#1021 r2 C2-1: ...and the same bare-dash step carrying a `name:`",
         names(lv("      - name: Every half", "      -\n        name: tidy\n" + _tamper + "      - name: Every half"),
               _neither), True)
    case("#1021 r2 C2-1: ...and the bare-dash step as the aggregate's FIRST step",
         names(lv("    timeout-minutes: 5\n    steps:\n", "    timeout-minutes: 5\n    steps:\n      -\n" + _tamper),
               _neither), True)
    case("#1021 r2 C2-1: a line at the aggregate's step-dash indent that opens no step -> UNREADABLE (fails closed on "
         "whatever shape the step opener misses next)",
         names(lv("      - name: Every half", "      x: 1\n      - name: Every half"),
               "at the step-dash indent"), True)
    case("#1021 r1 C1-M2: a key the reader cannot read plainly (quoted, flow-style) -> UNREADABLE, never allowed",
         [names(lv(_res, _res + '        "shell": true {0}\n'), "UNREADABLE: the aggregate's results step"),
          names(lv("    timeout-minutes: 5\n    steps:\n", "    timeout-minutes: 5\n    {defaults: x}\n    steps:\n"),
                "UNREADABLE: the aggregate `verify`")], [True, True])
    case("#1021 r1 C1-M2: a quoted value left OPEN on its line (it runs on into the next lines) -> UNREADABLE, while "
         "one closed on its line (`'3.12'`) reads",
         [names(lv("          python-version: '3.12'\n      - name: Every half",
                   "          python-version: '3.12\n      - name: Every half"),
                "never closes on that line"),
          names(lv("          python-version: '3.12'\n      - name: Every half",
                   "          python-version: \"3.12\"\n      - name: Every half"), "UNREADABLE")],
         [True, False])
    # ── backlog #1021 r2 C2-2: `--results` refuses the workflow-level shapes itself, not only through `--anchors` ──
    case("#1021 r2 C2-2: a workflow-level `defaults:` or `env:` (it reaches every half's shell) -> a problem each",
         [names(lv("concurrency:\n", f"{k}:\n  x: y\nconcurrency:\n"), f"carries `{k}:`, outside its allow-list")
          for k in ("defaults", "env")], [True, True])
    # ── backlog #1021 r3 R3-1: the workflow's TOP LEVEL is an allow-list too; a line it cannot read is UNREADABLE ──
    _top = "UNREADABLE: the workflow's top level"
    case("⭐ #1021 r3 R3-1: the reviewer's prepend — a QUOTED `\"defaults\":` with `run: shell: true {0}` (GitHub "
         "runs the results step under it, green without checking) -> UNREADABLE",
         names(split_problems('"defaults":\n  run:\n    shell: true {0}\n' + live_ci), _top), True)
    case("#1021 r3 R3-1: a top-level line that opens no plain key (`'defaults':`, `\"env\":`, `<<: *x`, `---`, `...`) "
         "-> UNREADABLE each",
         [names(split_problems(p + live_ci), _top)
          for p in ("'defaults':\n  run:\n    shell: true {0}\n", '"env":\n  X: y\n', "<<: *x\n", "---\n", "...\n")],
         [True] * 5)
    case("#1021 r3 R3-1: a top-level key indented by a TAB -> UNREADABLE, never read as the key it spells",
         names(split_problems(live_ci.replace("\nconcurrency:\n", "\n\tconcurrency:\n", 1)), _top), True)
    case("#1021 r3 R3-1: a top-level key outside the allow-list (`run-name:`, `foo:`) -> a problem; the live keys "
         "(`name:`, `on:`, `concurrency:`, `jobs:`) and `permissions:` read clean (the adjacent negative)",
         [names(split_problems(k + live_ci), "outside its allow-list") for k in ("run-name: x\n", "foo: 1\n")]
         + [split_problems("permissions: read-all\n" + live_ci)], [True, True, []])
    case("#1021 r3 R3-1: a quoted `\"run\":` on the aggregate's results step, or `\"if\":` on the aggregate job -> refused",
         [names(lv(_res, f'        "run": {RESULTS_RUN}\n'), "neither a pinned `uses:` nor the results step"),
          names(lv("    if: always()\n", '    "if": always()\n'), "UNREADABLE: the aggregate `verify`")], [True, True])
    # ── backlog #1021 r4 C4-1: a line break other than `\n` hides a key from every line reader, never from YAML ──
    _lb = "UNREADABLE: the workflow text carries"

    def _hide(c: str) -> list[bool]:
        """The reviewer's Text A (a `shell:` after the results step's `name:`) and Text B (a job-level `defaults:`
        after the aggregate's `runs-on:`), each joined to its line by `c` — what PyYAML reads as separate lines."""
        return [names(lv("      - name: Every half of verify succeeded\n",
                         f"      - name: Every half of verify succeeded{c}        shell: true {{0}}\n"), _lb),
                names(lv("    if: always()\n    runs-on: ubuntu-latest\n",
                         f"    if: always()\n    runs-on: ubuntu-latest{c}    defaults:{c}      run:{c}"
                         f"        shell: true {{0}}\n"), _lb)]
    case("⭐ #1021 r4 C4-1: U+2028 (LINE SEPARATOR) hiding `shell: true {0}` on the results step, or a `defaults:` "
         "after the aggregate's `runs-on:` -> UNREADABLE, the whole text", _hide(" "), [True, True])
    case("#1021 r4 C4-1: ...U+2029 (PARAGRAPH SEPARATOR) -> UNREADABLE", _hide(" "), [True, True])
    case("#1021 r4 C4-1: ...U+0085 (NEXT LINE) -> UNREADABLE", _hide("\x85"), [True, True])
    case("#1021 r4 C4-1: ...a form feed (\\x0c, a break to `splitlines`) -> UNREADABLE", _hide("\x0c"), [True, True])
    case("#1021 r4 C4-1: the rule is `splitlines()` against `split('\\n')` — a text ending in `\\n`, one not ending in "
         "it and the empty text read clean; a CRLF line (the pure reader is never handed `read_text()`'s output) "
         "and a lone `\\r` do not",
         [line_break_problems("a: 1\nb: 2\n"), line_break_problems("a: 1\nb: 2"), line_break_problems(""),
          names(line_break_problems("a: 1\r\nb: 2\n"), _lb), names(line_break_problems("a: 1\rb: 2\n"), _lb)],
         [[], [], [], True, True])
    case("#1021 r3: an EMPTY `needs: []` on the aggregate is refused before anything reads it as zero halves",
         lv("    needs: [verify-1, verify-2]\n", "    needs: []\n"),
         ["`verify`'s `needs:` must be plain job ids on one line, `needs: [a, b]`: no quotes, no `- a` lines; its line reads "
          "`needs: []`"])
    case("#1021 r2 C2-2: a job id defined twice under `jobs:` -> a problem naming it",
         names(lv("  verify:\n    # ⭐ backlog #1021", "  verify-2:\n    runs-on: x\n  verify:\n    # ⭐ backlog #1021"),
               "names `verify-2` 2 times"), True)
    case("#1021 r2 C2-2: a second top-level `jobs:` key -> a problem",
         names(split_problems(live_ci + "jobs:\n  x:\n    runs-on: y\n"), "a second `jobs:`"), True)
    # ── backlog #1026 r1 CL-1: a value left open at the end of its line hides or adds keys no line reader sees ──
    _v2 = WF_SPLIT[WF_SPLIT.index("  verify-2:\n"):WF_SPLIT.index("  verify:\n")]
    _last2 = (WF_SPLIT.replace(_v2, "") + _v2 + '      - name: "x\n  decoy:\n    runs-on: ubuntu-latest\n    steps:\n'
              '      - run: echo\npermissions:\n  # "\n        run: echo\n')
    _noif = WF_SPLIT.replace("    if: always()\n", "")
    _agg_ro = "    needs: [verify-1, verify-2]\n    runs-on: ubuntu-latest\n"
    _fmt = "    runs-on: \"${{ format('ubuntu-latest', '\\\""

    _coe, _dfl = "    continue-on-error: true\n", "    defaults:\n      run:\n        shell: true {0}\n"
    _if, _tmo = "    if: always()\n", "    timeout-minutes: 30\n"

    def opened(text: str, key: str, plain: str, own: str) -> bool:
        """`text` carries `key` and the open value is ALL that is wrong with it to the reader (so an `if:` or a
        `timeout-minutes:` that is only text is taken for the job's); `plain`, the same job as YAML reads it with no quote
        left open, is refused for that key by name (`own`)."""
        got = split_problems(text)
        return (key in text and got != [] and all("never closes on that line" in g for g in got)
                and names(split_problems(plain), own))
    case("⭐ #1026 r1 CL-1: a quoted value left open across lines -> UNREADABLE, whatever it hides: a key ADDED to a half "
         "(`continue-on-error:`, a `defaults:` shell), the aggregate's `if:` behind `\\\"`, `''` or an open `runs-on:`, "
         "a half's `timeout-minutes:`",
         [opened(_last2 + _coe, _coe, WF_SPLIT.replace(_v2, _v2 + _coe), "`verify-2` carries `continue-on-error: true`"),
          opened(_last2 + _dfl, _dfl, WF_SPLIT.replace(_v2, _v2 + _dfl), "`verify-2` carries `defaults:`"),
          opened(_noif.replace(_res, _res + f'        name: "Every half\\"\n{_if}    # "\n')
                 .replace("      - name: Every half of verify succeeded\n        env:", "      - env:"),
                 _if, _noif, "must carry `if: always()`"),
          opened(_noif.replace(_res, _res + f"        name: 'Every half''\n{_if}    # '\n")
                 .replace("      - name: Every half of verify succeeded\n        env:", "      - env:"),
                 _if, _noif, "must carry `if: always()`"),
          opened(_noif.replace(_agg_ro, f"    needs: [verify-1, verify-2]\n{_fmt}\n{_if}    # ') }}}}\"\n"),
                 _if, _noif, "must carry `if: always()`"),
          opened(WF_SPLIT.replace("    runs-on: ubuntu-latest\n" + _tmo, f"{_fmt}\n{_tmo}    # ') }}}}\"\n", 1),
                 _tmo, WF_SPLIT.replace(_tmo, "", 1), "`verify-1` has no `timeout-minutes:`")], [True] * 6)
    case("⭐ #1026 r1 CL-1: the rule is one, at every depth: a value (or key) opening with a quote or a flow bracket closes on "
         "its line under YAML's escapes, with only a comment after it",
         [t for t in ('a: "x', "a: 'x", 'a: "x\\"', "a: 'x''", "a: [b, c", "a: {b: c", 'a: ["b]', "a: [b, 'c]'", '- "x',
                      '- - "x', '- a: "x', '"a": "x', '"a', '? "x', 'a: &n "x', 'a: !!str "x', 'a: "x" y', "a: [b}", "a: [b # ]",
                      "a: [&n '], b]", "      a:\n        b: 'x") if not open_value_problems(t + "\n")], [])
    case("#1026 r1 CL-1: ...while a closed value, a quote INSIDE a plain value and a comment read clean (the adjacent "
         "negatives)",
         [t for t in ('a: "x"', "a: 'it''s'", 'a: "\\\\"', 'a: "x\\"y" # "', "a: [b, 'c]', \"d\"] # [", 'a: {"b":"c", d: [e]}',
                      "a: [b'c, d]", "a: don't", 'a: echo "x', "a: b # 'x", "# 'x", '"a": b', "- 'x'", "a: ${{ x['y }}", "a:", "a: ''")
          if open_value_problems(t + "\n")], [])
    case("#1026 r1 CL-1: ...a block scalar's body is text and is not read, and the first line outside it is: at its key's "
         "indent, at its dash's key, or under its first line",
         ([t for t in ("a: |\n  'x\n\n  \"y\n", "- a: >-\n    'x\n", "- |\n  'x\n", "a: |2 # c\n    b\n  'x\n", "a: !!str |\n  'x\n")
           if open_value_problems(t)],
          [t for t in ("a: |\n  b\nc: 'x\n", "- a: |\n    b\n  c: 'x\n", "a: |\n    b\n  c: 'x\n", "a: x |\n  'x\n",
                       "a: # |\n  'x\n") if not open_value_problems(t)]), ([], []))
    # ── backlog #1026 r1 CX-1 / CL-2 / CX-5: a comment after a job id is not a value; a value there is refused ──
    case("⭐ #1026 r1 CX-1: a comment after a half's job id, or after `verify:`, reads clean; a VALUE there is refused in a "
         "sentence, on both",
         [sp("  verify-1:\n", "  verify-1: # first\n"), sp("  verify:\n", "  verify: # joins\n"),
          sp("  verify-2:\n", "  verify-2: x\n"), sp("  verify:\n", "  verify: x # c\n")],
         [[], []] + [[f"the job `{j}` carries `x` on its id's line; a job id opens a block, so only a comment may follow it"]
                     for j in ("verify-2", "verify")])
    _want = "must be plain job ids on one line, `needs: [a, b]`"
    _needs = "    needs: [verify-1, verify-2]\n"
    case("#1026 r1 CX-2: a comment after the aggregate's `needs:` list is no part of it; quoted ids and a block list are "
         "refused, and the refusal says which form is wanted",
         [sp(_needs, "    needs: [verify-1, verify-2] # both\n")]
         + [names(sp(_needs, n), _want) for n in ("    needs: ['verify-1', 'verify-2']\n",
                                                  "    needs:\n      - verify-1\n      - verify-2\n")], [[], True, True])
    case("#1026 r1 CX-3: a comment after `timeout-minutes: 5` is no part of the number, on the aggregate and on a half; over "
         "the cap it is still refused",
         [sp("    timeout-minutes: 5\n", "    timeout-minutes: 5 # c\n"),
          sp("    timeout-minutes: 30\n", "    timeout-minutes: 30 # cap\n"),
          names(sp("    timeout-minutes: 30\n", "    timeout-minutes: 31 # cap\n"), "over the cap of 30")], [[], [], True])
    # ── backlog #1026 r3 CL-5: the same comment rule on the aggregate's STEP lines ──
    _two = "      - uses: actions/checkout@v4\n        timeout-minutes: 4\n      - uses: actions/setup-python@v5\n"
    case("#1026 r3 CL-5: a comment after the aggregate's `uses:` is no part of the action; one with no blank before the `#`, "
         "or a pinned action named only in the comment, is refused",
         [lv(_two, _two.replace("checkout@v4", "checkout@v4 # pin"))]
         + [names(lv(_two, _two.replace("checkout@v4", u)), "is not one of the pinned actions")
            for u in ("checkout@v4#pin", "checkout@v3 # actions/checkout@v4")], [[], True, True])
    case("#1026 r3 CL-5: a comment after the results step's `NEEDS:` line is no part of it; the line named only in a comment "
         "is refused",
         [lv(f"          {RESULTS_ENV}\n", f"          {RESULTS_ENV} # the halves\n"),
          names(lv(f"          {RESULTS_ENV}\n", f"          NEEDS: x # {RESULTS_ENV}\n"), "`env:` must be exactly")], [[], True])
    case("#1026 r3 CL-5: a comment after the results step's `run:` is no part of the command; `|| true` before one is refused",
         [lv(_res, _res.replace("\n", " # the verdict\n")),
          names(lv(_res, _res.replace("\n", " || true # the verdict\n")), "exactly one step running")], [[], True])
    case("#1026 r1 CX-4: the refusal of a job's `name:` says why: a check run is named by it",
         names(sp("  mutation-sweep:\n", "  mutation-sweep:\n    name: Sweep\n"), "a check run is named by it"), True)
    case("#1026 r1 CL-3: a half given a one-line `strategy:` or `permissions:`, which another job may carry -> outside the "
         "half's allow-list",
         [names(sp("  verify-2:\n", f"  verify-2:\n    {k}\n"), f"`verify-2` carries `{k}`, outside its allow-list")
          for k in ("strategy: ${{ fromJSON('{}') }}", "permissions: read-all")], [True, True])
    case("#1026 r1 CL-3: a HALF's `timeout-minutes:` that is not a plain number (`300.0`, an expression) -> a problem",
         [names(sp("    timeout-minutes: 30\n", f"    timeout-minutes: {t}\n"), "`verify-1` has `timeout-minutes: ")
          for t in ("300.0", "${{ 300 }}")], [True, True])
    # ── backlog #1026 (#1021 r4 C4-2..C4-6): every job is held to a closed key set, a half to the narrowest one ──
    _half2 = "  verify-2:\n    runs-on: ubuntu-latest\n"
    case("⭐ #1026 C4-2: a half given `continue-on-error: true` under a QUOTED key -> UNREADABLE, and `defaults:` (its "
         "`shell: true {0}` runs no gate), `env:` or `container:` -> outside the half's allow-list",
         [names(lv(_half2, _half2 + f"    {q}continue-on-error{q}: true\n"), "UNREADABLE: `verify-2` carries")
          for q in ('"', "'")]
         + [any(p.startswith(f"`verify-2` carries `{k.split()[0]}") for p in lv(_half2, _half2 + f"    {k}\n"))
            for k in ("defaults:\n      run:\n        shell: true {0}", "env:\n      BASH_ENV: x", "container: x")],
         [True] * 5)

    def shadow(job: str) -> list[str]:
        return lv("\n  mutation-sweep:\n", f"\n{job}\n  mutation-sweep:\n")
    _sh = "    runs-on: ubuntu-latest\n    steps:\n      - run: true"
    case("⭐ #1026 C4-3: a second job whose `name:` is `verify` (plain, quoted value, quoted key, a space before the "
         "colon, an expression, a body at another indent) -> a problem naming that job; the same job with no `name:` "
         "reads clean (the adjacent negative)",
         [names(shadow(f"  shadow:\n{b}"), "the workflow's job `shadow` carries") for b in
          (f"    name: verify\n{_sh}", f"    name: 'verify'\n{_sh}", f'    "name": verify\n{_sh}',
           f"    name : verify\n{_sh}", f"    name: ${{{{ 'verify' }}}}\n{_sh}",
           "      name: verify\n      runs-on: ubuntu-latest\n      steps:\n        - run: true")]
         + [shadow(f"  shadow:\n{_sh}")], [True] * 6 + [[]])
    case("backlog #1071: a job that publishes `outputs:` for another reads clean; the aggregate or a half with one is "
         "outside its own allow-list",
         [shadow(f"  shadow:\n    outputs:\n      n: ${{{{ steps.x.outputs.n }}}}\n{_sh}"),
          any("`verify-2` carries `outputs:" in p for p in lv(_half2, _half2 + "    outputs:\n      n: x\n")),
          any("the aggregate `verify` carries `outputs:" in p
              for p in lv("    if: always()\n", "    if: always()\n    outputs:\n      n: x\n"))], [[], True, True])
    case("#1026 C4-3: an entry of `jobs:` that is not a plain job id opening its own block (flow-style, an alias, a "
         "quoted id, an id at another indent) -> UNREADABLE, so no job is invisible to the reader",
         [names(shadow(j), "UNREADABLE: the workflow's `jobs:` carries") for j in
          ("  shadow: {name: verify, runs-on: x, steps: [{run: 'true'}]}", "  shadow: *v", f'  "shadow":\n{_sh}',
           " shadow:\n   name: verify")], [True] * 4)
    case("#1026 C4-4: the aggregate's `needs: verify-1, verify-2` with no brackets (YAML reads ONE job id) -> refused, "
         "while a bare single id is read as that one half",
         (lv("    needs: [verify-1, verify-2]\n", "    needs: verify-1, verify-2\n"),
          verify_halves(WF_SPLIT.replace("[verify-1, verify-2]", "verify-1")), verify_halves(WF_FIXTURE)),
         (["`verify`'s `needs:` must be plain job ids on one line, `needs: [a, b]`: no quotes, no `- a` lines; its line reads "
           "`needs: verify-1, verify-2`"], (["verify-1"], None), (["verify"], None)))
    case("#1026 C4-5: the aggregate's `timeout-minutes:` absent, 0, over the cap or not a number -> a problem each",
         [names(sp("    timeout-minutes: 5\n", t), "`verify` has") for t in
          ("", "    timeout-minutes: 0\n", "    timeout-minutes: 31\n", "    timeout-minutes: soon\n")], [True] * 4)
    case("#1026 C4-6: a job `Verify-3` the aggregate does not need -> a problem: the prefix is read in any letter case",
         names(shadow(f"  Verify-3:\n{_sh}"), "`Verify-3` is not in the aggregate `verify`'s `needs:`"), True)
    case("#1021: a verify that is NOT split (no `needs:`) is a problem for the split guard, never a pass",
         split_problems(WF_FIXTURE), ["the `verify` job is not split: it names no halves in `needs:` (written `needs: [a, b]`)"])
    case("#1021: the aggregate's `needs:` naming a job the workflow does not define -> the set is underivable",
         (sp("    needs: [verify-1, verify-2]\n", "    needs: [verify-1, verify-9]\n"),
          ci_gates(WF_SPLIT.replace("[verify-1, verify-2]", "[verify-1, verify-9]"), "m")[2]),
         (["`verify` needs `verify-9`, which the workflow does not define"],
          "`verify` needs `verify-9`, which the workflow does not define"))
    ok = json.dumps({"verify-1": {"result": "success", "outputs": {}}, "verify-2": {"result": "success"}})
    case("#1021 --results: every half `success` -> no problem", results_problems(ok, ["verify-1", "verify-2"]), [])
    case("#1021 --results: a half that FAILED, was SKIPPED or CANCELLED -> a problem naming it and its result",
         [results_problems(ok.replace('"success", "outputs"', f'"{r}", "outputs"'), ["verify-1", "verify-2"])
          for r in ("failure", "skipped", "cancelled")],
         [[f"`verify-1` ended {r!r}, not 'success'"] for r in ("failure", "skipped", "cancelled")])
    case("#1021 --results: a half ABSENT from NEEDS, a job NEEDS has that the workflow does not join, an entry "
         "that is no object -> a problem each",
         [results_problems(json.dumps({"verify-1": {"result": "success"}}), ["verify-1", "verify-2"]),
          results_problems(json.dumps({"verify-1": {"result": "success"}, "verify-2": {"result": "success"},
                                       "x": {"result": "success"}}), ["verify-1", "verify-2"]),
          results_problems(json.dumps({"verify-1": "success", "verify-2": {"result": "success"}}),
                           ["verify-1", "verify-2"])],
         [["`verify-2` ended None, not 'success'"],
          ["NEEDS reports `x`, which the aggregate `verify` does not join in ci.yml"],
          ["`verify-1` ended None, not 'success'"]])
    case("#1021 --results: NEEDS unset, empty, not JSON, or not an object -> a problem (cannot read is never a pass)",
         [len(results_problems(v, ["verify-1"])) for v in (None, "", "{not json", "[1]", "{}")], [1, 1, 1, 1, 1])
    case("backlog #1070 --results: a dispatch off master is a problem, on two branches; a dispatch on master, a pull "
         "request and a push are none",
         [["refs/heads/x" in "".join(dispatch_problems("workflow_dispatch", "refs/heads/x")),
           "refs/heads/batch/y" in "".join(dispatch_problems("workflow_dispatch", "refs/heads/batch/y"))],
          [dispatch_problems(e, r) for e, r in (("workflow_dispatch", "refs/heads/master"),
                                                ("pull_request", "refs/pull/7/merge"), ("push", "refs/heads/batch/y"))]],
         [[True, True], [[], [], []]])
    case("backlog #1070 --results: an event or a ref that is unset or empty -> a problem each",
         [len(dispatch_problems(e, r)) for e, r in ((None, "refs/heads/x"), ("", "refs/heads/x"), ("push", None),
                                                    ("push", ""))], [1, 1, 1, 1])

    def results_rc(event: str, ref: str) -> int:
        """The exit code of the real `--results` over the real ci.yml, both halves green, for this event and ref."""
        env = {"NEEDS": ok, "GITHUB_EVENT_NAME": event, "GITHUB_REF": ref}
        with mock.patch.dict(os.environ, env), contextlib.redirect_stdout(io.StringIO()):
            return results_main(ROOT)
    with tempfile.TemporaryDirectory() as empty, contextlib.redirect_stdout(io.StringIO()):
        case("`--results` in a tree with no ci.yml is CANNOT RUN, never a pass", results_main(Path(empty)), 2)
    case("backlog #1070: `--results` itself is red for a dispatch off master, and green for one on master and for a pull "
         "request", [results_rc("workflow_dispatch", "refs/heads/x"), results_rc("workflow_dispatch", "refs/heads/master"),
                     results_rc("pull_request", "refs/pull/7/merge")], [1, 0, 0])
    # ── which mutation slices run ──
    mf = {"scripts/mutations/a.json": {"scripts/a.py"}, "scripts/mutations/b.json": {"scripts/b.py", "scripts/c.py"}}
    case("a moved script with a manifest gets its slice", mutation_targets({"scripts/a.py"}, mf), ["scripts/a.py"])
    case("a moved MANIFEST runs every script it names", mutation_targets({"scripts/mutations/b.json"}, mf),
         ["scripts/b.py", "scripts/c.py"])
    case("nothing moved, nothing runs", mutation_targets({"docs/x.md"}, {}), [])
    case("a slice is check-plan-code --mutate . --only <script>", mutation_gates(["scripts/a.py"])[0].args,
         ("--mutate", ".", "--only", "scripts/a.py"))
    case("...one slice per target, in order", [g.name for g in mutation_gates(["scripts/x.py", "scripts/y.py"])],
         ["mutations of scripts/x.py", "mutations of scripts/y.py"])
    # ── the status of an exit, and of a run ──
    case("exit 0 is the only PASS", [status_of(rc, False) for rc in (0, 1, 2, 3, -9, None)],
         ["PASS", "FAIL", "CANNOT RUN", "FAIL", "KILLED", "KILLED"])
    case("a timeout is TIMEOUT whatever the exit code", status_of(0, True), "TIMEOUT")
    case("the run is 0 only when every gate PASSED; a FAIL is 1; any other non-pass is 2",
         [exit_code({"PASS": 3}), exit_code({"PASS": 1, "FAIL": 1, "TIMEOUT": 1}), exit_code({"PASS": 1, "TIMEOUT": 1}),
          exit_code({"KILLED": 1}), exit_code({"CANNOT RUN": 1}), exit_code({})],
         [0, 1, 2, 2, 2, 0])
    # ── end to end: main() over a repository this case builds ──
    results.extend(_end_to_end())
    # ── the runner's own gate, run BY the runner (PR #465 r1: a nested tracer made this fail every time) ──
    if not nested:
        logd = Path(tempfile.mkdtemp(prefix="gates-for-pr-nest-"))
        me = Gate("gates-for-pr self-test", "scripts/gates-for-pr.py", (NESTED,), "self")
        o = run_gate(me, ROOT, 120, logd / "nested.log")
        case("this self-test PASSES when run_gate runs it, as the battery does", o.status, "PASS")
        if o.status == "PASS":
            shutil.rmtree(logd, ignore_errors=True)
        else:                              # a pointer, not the child's own [FAIL] lines: a case is named once
            print(f"       the nested run's output: {logd / 'nested.log'}")
    passed = sum(ok for _, ok in results)
    print(f"{passed}/{len(results)} cases passed")
    return 0 if passed == len(results) else 1


WF_HEAD = "on: [pull_request]\njobs:\n  verify:\n    runs-on: ubuntu-latest\n    steps:\n"
WF_FIXTURE = WF_HEAD + """\
      - uses: actions/checkout@v4
      - name: gate a
        run: python3 scripts/a.py --self-test
      - name: gate b
        run: python3 scripts/b.py
      - name: fails
        run: python3 scripts/h.py
      - name: cannot
        run: python3 scripts/d.py
      - name: slow
        run: python3 scripts/e.py
      - name: dies
        run: python3 scripts/k.py
      - name: pr only
        if: github.event_name == 'pull_request'
        run: python3 scripts/f.py --base "origin/$GITHUB_BASE_REF"
      - name: Declared self-test counts match the suites
        run: python3 scripts/c.py
      - name: node tests
        run: npm test
      - name: multi
        run: |
          python3 scripts/a.py
      - name: ci var
        run: python3 scripts/a.py --sha $GITHUB_SHA
      - name: push only
        if: github.event_name == 'push'
        run: python3 scripts/a.py
      - name: Roadmap test counts match the suite
        run: python3 scripts/a.py --results jest-results.json
  mutation-sweep:
    runs-on: ubuntu-latest
    steps:
      - name: sweep
        run: python3 scripts/check-plan-code.py --mutate .
  other-job:
    runs-on: ubuntu-latest
    steps:
      - run: true
"""

# backlog #1021: the SPLIT shape — two halves and the aggregate `verify` that joins them, as ci.yml is written.
WF_SPLIT = """\
on: [pull_request]
jobs:
  verify-1:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v4
      - name: Install dependencies
        run: npm ci
      - name: gate a
        run: python3 scripts/a.py --self-test
      - name: The Python pin took effect
        run: python3 scripts/check-python-pin.py
  verify-2:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v4
      - name: Install dependencies
        run: npm ci
      - name: The Python pin took effect
        run: python3 scripts/check-python-pin.py
      - name: gate b
        run: python3 scripts/b.py
      - name: Roadmap test counts match the suite
        run: python3 scripts/a.py --results jest-results.json
      - name: Declared self-test counts match the suites
        run: python3 scripts/c.py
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
      - name: sweep
        run: python3 scripts/check-plan-code.py --mutate .
"""

GATE_SCRIPTS = {
    "a.py": "from pathlib import Path\nPath({log!r}).open('a').write('a\\n')\n",
    "b.py": "from pathlib import Path\nPath({log!r}).open('a').write('b\\n')\n",
    "h.py": "import sys\nfrom pathlib import Path\nPath({log!r}).open('a').write('h\\n')\nsys.exit(1)\n",
    "d.py": "import sys\nfrom pathlib import Path\nPath({log!r}).open('a').write('d\\n')\nsys.exit(2)\n",
    "e.py": "import time\nfrom pathlib import Path\nPath({log!r}).open('a').write('e\\n')\ntime.sleep(30)\n",
    "k.py": "import os, signal\nfrom pathlib import Path\nPath({log!r}).open('a').write('k\\n')\n"
            "os.kill(os.getpid(), signal.SIGKILL)\n",
    "f.py": "from pathlib import Path\nPath({log!r}).open('a').write('f\\n')\n",
    "c.py": "from pathlib import Path\nPath({log!r}).open('a').write('c\\n')\n",
}


def _end_to_end() -> list[tuple[str, bool]]:
    res: list[tuple[str, bool]] = []

    def case(name: str, got, want) -> None:
        ok = got == want
        res.append((name, ok))
        if not ok:
            print(f"  [FAIL] {name}\n       got:  {got!r}\n       want: {want!r}")

    tmp = Path(tempfile.mkdtemp(prefix="gates-for-pr-st-"))
    try:
        repo, runs, empty = tmp / "repo", tmp / "runs.log", tmp / "empty"
        (repo / "scripts" / "mutations").mkdir(parents=True)
        (repo / ".github" / "workflows").mkdir(parents=True)
        (repo / WORKFLOW).write_text(WF_FIXTURE)
        for n, body in GATE_SCRIPTS.items():
            (repo / "scripts" / n).write_text(body.format(log=str(runs)))
        empty.mkdir()

        def git(*a: str) -> None:
            subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True,
                           env=fixture_git.env(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@e",
                                               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@e"))
        git("init", "-q", "-b", "master")
        git("add", "-A")
        git("commit", "-q", "-m", "one")
        git("update-ref", "refs/remotes/origin/master", "HEAD")

        def run(*extra: str) -> tuple[int, str, list[str]]:
            runs.write_text("")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = main(["--timeout", "1.5", *extra], root=repo)
            return rc, buf.getvalue(), runs.read_text().split()

        def listing(*extra: str) -> tuple[int, str]:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = main(["--list", *extra], root=repo)
            return rc, buf.getvalue()

        def status(out: str, name: str) -> str:
            for ln in out.splitlines():
                if re.match(rf"^\S+(?: RUN| OF SET)?\s+{re.escape(name)}(\s|$)", ln):
                    return ln.split("  ")[0].strip()
            return "MISSING"

        rc, out = listing()
        case("--list names the gates and runs nothing",
             (rc, "GATE        gate a  scripts/a.py --self-test" in out, runs.exists()), (0, True, False))
        case("...and nothing moved, so no mutation slice is in the set", "mutations of" in out, False)

        rc, out, ran = run()
        case("every gate in the set executes once", sorted(ran), ["a", "b", "c", "d", "e", "f", "h", "k"])
        case("...a and b PASS, h FAIL, d CANNOT RUN, e TIMEOUT, k KILLED",
             [status(out, n) for n in ("gate a", "gate b", "fails", "cannot", "slow", "dies")],
             ["PASS", "PASS", "FAIL", "CANNOT RUN", "TIMEOUT", "KILLED"])
        case("...a FAIL makes the run 1", rc, 1)
        case("...the summary counts every non-pass by its own name, never as a pass",
             re.search(r"^summary: 4 pass · 1 fail · 1 cannot run · 1 timeout · 1 killed · ", out, re.M) is not None,
             True)
        case("...out-of-set steps and jobs are printed, not hidden",
             [status(out, n) for n in ("node tests", "ci.yml job mutation-sweep", "schema-gates.yml")],
             ["OUT OF SET"] * 3)

        rc, out, ran = run()
        case("a second run over an unchanged tree runs every gate AGAIN — nothing is skipped",
             (sorted(ran), "SKIPPED" in out), (["a", "b", "c", "d", "e", "f", "h", "k"], False))

        (repo / WORKFLOW).write_text(WF_FIXTURE.replace("        run: python3 scripts/h.py\n", "        run: python3 scripts/a.py\n"))
        rc, out, ran = run()
        case("with no FAIL, a TIMEOUT, a KILLED or a CANNOT RUN makes the run 2, not green", rc, 2)

        (repo / "scripts" / "mutations" / "a.json").write_text(json.dumps([{"file": "scripts/a.py"}]))
        rc, out = listing()
        case("a moved (untracked) manifest puts its script's mutation slice in the set",
             "GATE        mutations of scripts/a.py  scripts/check-plan-code.py --mutate . --only scripts/a.py" in out,
             True)

        o = run_gate(Gate("fails", "scripts/h.py", (), "t"), repo, 5, tmp / "h.log")
        case("run_gate alone: exit 1 is FAIL, and the gate's output is in its log",
             (o.status, o.rc, (tmp / "h.log").exists()), ("FAIL", 1, True))
        o = run_gate(Gate("missing", "scripts/no-such.py", (), "t"), repo, 5, tmp / "m.log")
        case("a gate script that does not exist is CANNOT RUN (python's exit 2), never green",
             (o.status, o.rc), ("CANNOT RUN", 2))
        o = run_gate(Gate("unstartable", "scripts/a.py", (), "t"), tmp / "no-such-dir", 5, tmp / "u.log")
        case("a gate that cannot even be STARTED is CANNOT RUN with no exit code, and the log says why",
             (o.status, o.rc, "could not be started" in (tmp / "u.log").read_text()), ("CANNOT RUN", None, True))

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["--timeout", "1.5", "--base", "no-such-base"], root=repo)
        case("a --base that does not resolve is CANNOT RUN, and nothing runs",
             (rc, buf.getvalue().startswith("CANNOT RUN")), (2, True))

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["--timeout", "1.5"], root=empty)
        case("a root with no workflow is CANNOT RUN, and nothing runs", (rc, buf.getvalue().startswith("CANNOT RUN")),
             (2, True))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return res


if __name__ == "__main__":
    sys.exit(main())
