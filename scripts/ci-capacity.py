#!/usr/bin/env python3
"""The CI capacity gate: at most ONE heavy CI run in flight (backlog #811, slice S1; spec
`docs/superpowers/specs/2026-12-03-concurrency-control-design.md` §5).

WHAT IT OWNS. One rule, in one place: what a heavy run is, how many fit, and whether a start is admitted.

  A HEAVY RUN is one run of the workflow named `CI` (`.github/workflows/ci.yml`) whose event is
  `pull_request`, or `push` to a branch under `batch/`, that is not completed. Whoever started it.
  THE LIMIT is 1 heavy run in flight: a pull-request run OR a batch run, not one of each (spec §9 Q1).
  It counts workflow RUNS, never pull requests.

The resource table is `scripts/ci-capacity.json`; its job counts are checked against the workflow files by
this script's own cases, so a table that drifts from `ci.yml` goes red.

BOUND (spec §5.4), stated: the gate is a best-effort choke point on the commands typed as the outer command.
NOT covered, each by name: a `git push` or `gh` call inside any other script, behind a shell alias or
function, or made by a git hook; a run started from GitHub's web page, another clone or another machine; a
scheduled run. The gate reads GitHub at one moment, and a reservation covers one clone. A merge is not gated.

    python3 scripts/ci-capacity.py --self-test  # 37 cases

EXIT CODES: 0 ok · 1 refused or failed · 2 CANNOT RUN.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Callable, NamedTuple, Optional

ROOT = Path(__file__).resolve().parent.parent
TABLE = ROOT / "scripts" / "ci-capacity.json"
WORKFLOWS = ROOT / ".github" / "workflows"

Run = Callable[[list], tuple]   # run(argv) -> (rc, stdout, stderr); injected, as in batch-ci.py

HEAVY_WORKFLOW = "CI"
RESERVATION_TTL_S = 600
CLOCK_SKEW_S = 60
LOCK_DEADLINE_S = 15
INVOCATION_DEADLINE_S = 40      # below the hook's 60-second timeout (P14)
PR_LIMIT = 1000
OVERRIDE = "ALLOW_CI_OVER_CAPACITY"
IN_FLIGHT_STATUSES = ("queued", "in_progress", "waiting", "requested", "pending")


class CannotRun(Exception):
    """The gate cannot answer. Exit 2; never a pass."""


class WorkflowRun(NamedTuple):
    id: int
    workflow: str        # the workflow's name, e.g. "CI"
    event: str           # "pull_request", "push", "schedule", "workflow_dispatch"
    branch: str          # gh's headBranch
    sha: str             # gh's headSha
    status: str          # anything but "completed" is in flight
    conclusion: str      # "" while in flight
    created: float       # epoch seconds, from createdAt


class Start(NamedTuple):
    kind: str            # "pr-create" "push" "pr-reopen" "pr-ready" "pr-update" "rerun" "api" "batch" "land" "dispatch" "unread" "none"
    branch: Optional[str]
    sha: Optional[str]
    counts: bool         # True: this command starts a heavy run, or it is in doubt
    replaces: frozenset  # run ids this start replaces; empty unless kind == "push"
    run_id: Optional[int] = None   # the run a "rerun" names


# --- the resource table -----------------------------------------------------------------------------------

_TABLE_KEYS = (("schema",), ("runner_slots", "value"), ("heavy_jobs_per_heavy_run", "value"),
               ("heavy_runs_in_flight", "limit"), ("not_limited",))


def load_table(path) -> dict:
    """The resource table. A missing key, a non-integer count, or a limit below 1 is CannotRun naming the key."""
    try:
        doc = json.loads(Path(path).read_text())
    except (OSError, ValueError) as exc:
        raise CannotRun(f"the resource table {path} cannot be read: {exc}") from None
    if not isinstance(doc, dict):
        raise CannotRun(f"the resource table {path} is not a JSON object")
    for keys in _TABLE_KEYS:
        node = doc
        for k in keys:
            if not isinstance(node, dict) or k not in node:
                raise CannotRun(f"the resource table {path} has no key {'.'.join(keys)}")
            node = node[k]
    limit = doc["heavy_runs_in_flight"]["limit"]
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        raise CannotRun(f"the resource table {path}: heavy_runs_in_flight.limit is {limit!r}, not an integer >= 1")
    for keys in (("runner_slots", "value"), ("heavy_jobs_per_heavy_run", "value")):
        v = doc[keys[0]][keys[1]]
        if not isinstance(v, int) or isinstance(v, bool) or v < 1:
            raise CannotRun(f"the resource table {path}: {'.'.join(keys)} is {v!r}, not an integer >= 1")
    return doc


# --- the count --------------------------------------------------------------------------------------------

def is_heavy(r: WorkflowRun) -> bool:
    """A `CI` run for a pull request, or for a push to a `batch/` branch."""
    if r.workflow != HEAVY_WORKFLOW:
        return False
    return r.event == "pull_request" or (r.event == "push" and (r.branch or "").startswith("batch/"))


def in_flight(runs: list) -> list:
    """Every run whose status is not `completed` (a status word GitHub adds later is in flight too)."""
    return [r for r in runs if r.status != "completed"]


def heavy_in_flight(runs: list) -> list:
    return [r for r in in_flight(runs) if is_heavy(r)]


def decide(start: Start, runs: list, reservations: list, limit: int) -> str:
    """ADMIT or REFUSE one start. A start that does not count is always admitted; a counted one is admitted only
    while the heavy runs in flight plus the reservations held are below the limit. (Task 1: a start with an
    empty `replaces`; the push exception is a later task's.)"""
    if not start.counts:
        return "ADMIT"
    heavy = heavy_in_flight(runs)
    return "REFUSE" if len(heavy) + len(reservations) >= limit else "ADMIT"


# --- the workflow scans (a line scan: PyYAML is not installed) --------------------------------------------

def _code(line: str) -> str:
    """The line without a trailing comment (a `#` at the start or after whitespace)."""
    return re.split(r"(?:^|\s)#", line, maxsplit=1)[0].rstrip()


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _on_block(text: str) -> list:
    """The code lines of the top-level `on:` block, as (indent, text). An inline `on: …` is one pseudo-line."""
    out, inside = [], False
    for raw in text.splitlines():
        line = _code(raw)
        if not line.strip():
            continue
        if _indent(line) == 0:
            m = re.match(r"""^(?:on|"on"|'on')\s*:\s*(.*)$""", line)
            inside = bool(m)
            if m and m.group(1):
                out.append((1, m.group(1)))
            continue
        if inside:
            out.append((_indent(line), line.strip()))
    return out


def pull_request_types(text: str) -> list:
    """Each `types:` filter under a `pull_request` trigger. A filter means some pull-request event starts NO run,
    which this gate's rule does not model, so the case wants the repository's files to report none."""
    found, pr_indent = [], None
    for ind, line in _on_block(text):
        if pr_indent is not None and ind <= pr_indent:
            pr_indent = None
        if re.match(r"^pull_request\s*:", line):
            pr_indent = ind
            if "types" in line.split(":", 1)[1]:
                found.append(line)
            continue
        if pr_indent is not None and re.match(r"^types\s*:", line):
            found.append(line)
    return found


def dispatch_triggers(text: str) -> list:
    """Each `workflow_dispatch` trigger in the `on:` block (a manual start the gate does not count)."""
    return [line for _, line in _on_block(text) if re.search(r"\bworkflow_dispatch\b", line)]


def _shards(text: str, job: str) -> list:
    """The `shard: [...]` list of one job's matrix."""
    block = _job_block(text, job)
    lists = [m.group(1) for m in re.finditer(r"^\s*shard:\s*\[([^\]]*)\]", block, re.M)]
    if len(lists) != 1:
        raise CannotRun(f"job {job!r} has {len(lists)} `shard: [...]` lines, not one")
    return [s.strip() for s in lists[0].split(",") if s.strip()]


def _job_block(text: str, job: str) -> str:
    lines, out, inside = text.splitlines(), [], False
    for line in lines:
        if re.match(r"^  [A-Za-z0-9_-]+:\s*(#.*)?$", line):
            inside = line.strip().split(":")[0] == job
            continue
        if inside and line.strip() and _indent(line) < 2:
            inside = False
        if inside:
            out.append(line)
    if not out:
        raise CannotRun(f"no job {job!r} in the workflow")
    return "\n".join(out)


def ci_heavy_jobs(ci_text: str) -> int:
    """`verify` plus the mutation sweep's shard list: the jobs one heavy run asks for."""
    _job_block(ci_text, "verify")
    return 1 + len(_shards(ci_text, "mutation-sweep"))


def ci_schedule_parallel(ci_text: str) -> int:
    """The nightly sweep's `max-parallel` (the value chosen when the event is `schedule`)."""
    m = re.findall(r"max-parallel:\s*\$\{\{\s*github\.event_name\s*==\s*'schedule'\s*&&\s*(\d+)", ci_text)
    if len(m) != 1:
        raise CannotRun(f"ci.yml has {len(m)} schedule `max-parallel` values, not one")
    return int(m[0])


def strace_jobs(strace_text: str) -> int:
    return len(_shards(strace_text, "strace-measure"))


def table_drift(table: dict, ci_text: str, strace_text: str) -> list:
    """Each count in the table that the workflow files no longer agree with, as `<key>: table N, workflow M`."""
    not_limited = {d.get("what"): d for d in table["not_limited"]}
    pairs = (
        ("heavy_jobs_per_heavy_run", table["heavy_jobs_per_heavy_run"]["value"], ci_heavy_jobs(ci_text)),
        ("the nightly sweep", not_limited.get("the nightly sweep", {}).get("jobs_at_once"),
         ci_schedule_parallel(ci_text)),
        ("a strace-measure run", not_limited.get("a strace-measure run", {}).get("jobs"), strace_jobs(strace_text)),
    )
    return [f"{key}: table {want}, workflow {got}" for key, want, got in pairs if want != got]


# --- self-test --------------------------------------------------------------------------------------------

def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()` (backlog #382): the repo's rule for every suite."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    import tempfile
    ok = fail = 0

    def case(name, got, want):
        nonlocal ok, fail
        if got == want:
            ok += 1
        else:
            fail += 1
            print(f"[FAIL] {name}: got {got!r}, want {want!r}")

    def wr(rid=1, workflow="CI", event="pull_request", branch="feat", status="in_progress"):
        return WorkflowRun(rid, workflow, event, branch, "a" * 40, status, "", 0.0)

    def st(kind="pr-create", counts=True):
        return Start(kind, "feat", None, counts, frozenset())

    # rows 1-3: what is heavy
    case("row 1: a pull-request run of CI is heavy", is_heavy(wr()), True)
    case("row 2: a push to a batch/ branch is heavy", is_heavy(wr(event="push", branch="batch/x")), True)
    case("row 2: a push to master is not heavy", is_heavy(wr(event="push", branch="master")), False)
    case("row 2: a push to a branch merely containing batch/ is not heavy",
         is_heavy(wr(event="push", branch="feat/batch/x")), False)
    case("row 2: a schedule run of CI is not heavy", is_heavy(wr(event="schedule", branch="master")), False)
    case("row 3: another workflow's pull-request run is light", is_heavy(wr(workflow="strace-measure")), False)

    # row 4: in flight
    statuses = ["queued", "in_progress", "waiting", "requested", "pending", "brand-new-word", "completed"]
    runs = [wr(rid=i, status=s) for i, s in enumerate(statuses)]
    case("row 4: every status but completed is in flight",
         in_flight(runs), runs[:6])
    case("row 4: heavy_in_flight drops a completed run and a light one",
         heavy_in_flight([wr(1), wr(2, status="completed"), wr(3, workflow="schema-gates")]), [wr(1)])
    case("row 4: heavy_in_flight keeps a batch push and drops a master push",
         heavy_in_flight([wr(4, event="push", branch="master"), wr(5, event="push", branch="batch/y", status="queued")]),
         [wr(5, event="push", branch="batch/y", status="queued")])
    case("row 4: nothing in flight from only completed runs", in_flight([wr(status="completed")]), [])

    # rows 5-8: decide
    case("row 5: below the limit a counted start is admitted", decide(st(), [], [], 1), "ADMIT")
    case("row 5: a completed heavy run leaves room", decide(st(), [wr(status="completed")], [], 1), "ADMIT")
    case("row 6: at the limit a counted start is refused", decide(st(), [wr()], [], 1), "REFUSE")
    case("row 6: a held reservation fills the limit too", decide(st(), [], ["r1"], 1), "REFUSE")
    case("row 6: a limit of 2 admits beside one run", decide(st(), [wr()], [], 2), "ADMIT")
    case("row 7: a batch run in flight refuses a pr-create start",
         decide(st("pr-create"), [wr(event="push", branch="batch/x")], [], 1), "REFUSE")
    case("row 7: a pull-request run in flight refuses a batch start",
         decide(st("batch"), [wr(event="pull_request")], [], 1), "REFUSE")
    case("row 8: a start that does not count is admitted at the limit",
         decide(st("none", counts=False), [wr()], [], 1), "ADMIT")

    # rows 9-12: the table against the workflow files
    table = load_table(TABLE)
    ci_text = (WORKFLOWS / "ci.yml").read_text()
    strace_text = (WORKFLOWS / "strace-measure.yml").read_text()
    case("rows 9-10: the table agrees with the repository's ci.yml and strace-measure.yml",
         table_drift(table, ci_text, strace_text), [])
    case("row 9: verify + ci.yml's shard list is 39, read from the workflow", ci_heavy_jobs(ci_text), 39)
    case("row 9: verify + a two-shard list is 3",
         ci_heavy_jobs("jobs:\n  verify:\n    runs-on: x\n  mutation-sweep:\n    strategy:\n      matrix:\n"
                       "        shard: [1, 2]\n"), 3)
    stale = json.loads(json.dumps(table))
    stale["heavy_jobs_per_heavy_run"]["value"] = 40
    case("row 9: a table whose 39 became 40 is drift against the real ci.yml",
         table_drift(stale, ci_text, strace_text), ["heavy_jobs_per_heavy_run: table 40, workflow 39"])
    case("row 9: a shard added to ci.yml's list is drift on the 39",
         table_drift(table, ci_text.replace("shard: [1, 2,", "shard: [0, 1, 2,", 1), strace_text),
         ["heavy_jobs_per_heavy_run: table 39, workflow 40"])
    case("row 10: a changed schedule max-parallel is drift on the 12",
         table_drift(table, ci_text.replace("'schedule' && 12 ||", "'schedule' && 13 ||", 1), strace_text),
         ["the nightly sweep: table 12, workflow 13"])
    case("row 10: a shard added to strace-measure.yml is drift on the 6",
         table_drift(table, ci_text, strace_text.replace("shard: [1, 2,", "shard: [0, 1, 2,", 1)),
         ["a strace-measure run: table 6, workflow 7"])
    case("row 10: the table's limit is 1", table["heavy_runs_in_flight"]["limit"], 1)

    fixture_types = "name: X\non:\n  pull_request:\n    types: [ready_for_review]\n    branches: [master]\njobs:\n  a:\n    types: x\n"
    case("row 11: a types: filter under pull_request is reported",
         pull_request_types(fixture_types), ["types: [ready_for_review]"])
    case("row 11: an inline pull_request types filter is reported",
         pull_request_types("on:\n  pull_request: {types: [opened]}\n"), ["pull_request: {types: [opened]}"])
    case("row 11: a types: line outside the on: block is not reported",
         pull_request_types("on:\n  pull_request:\n    branches: [master]\njobs:\n  a:\n    types: [x]\n"), [])
    for wf in ("ci.yml", "schema-gates.yml", "strace-measure.yml"):
        case(f"row 11: the repository's {wf} has no pull_request types: filter",
             pull_request_types((WORKFLOWS / wf).read_text()), [])
    case("row 12: workflow_dispatch under on: of CI is reported",
         dispatch_triggers("name: CI\non:\n  pull_request:\n  workflow_dispatch:\njobs:\n  a:\n"),
         ["workflow_dispatch:"])
    case("row 12: a workflow_dispatch only in a comment is not reported",
         dispatch_triggers("on:\n  # workflow_dispatch: is not here\n  pull_request:\n"), [])
    case("row 12: the real ci.yml has no dispatch trigger", dispatch_triggers(ci_text), [])

    # row 13: a bad table
    def load_err(doc):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "t.json"
            p.write_text(json.dumps(doc))
            try:
                load_table(p)
                return None
            except CannotRun as exc:
                return str(exc)

    good = json.loads(TABLE.read_text())
    missing = {k: v for k, v in good.items() if k != "heavy_runs_in_flight"}
    err = load_err(missing)
    case("row 13: a table with a missing key is CannotRun naming the key",
         err is not None and "heavy_runs_in_flight" in err, True)
    low = json.loads(json.dumps(good))
    low["heavy_runs_in_flight"]["limit"] = 0
    err = load_err(low)
    case("row 13: a limit below 1 is CannotRun naming the key",
         err is not None and "heavy_runs_in_flight.limit" in err, True)

    print(f"\n{ok}/{ok + fail} self-test cases passed")
    return 0 if fail == 0 else 1


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--self-test" in argv:
        return _self_test()
    print("usage: ci-capacity.py --self-test", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
