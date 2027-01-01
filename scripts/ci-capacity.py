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
function, or made by a git hook; a run started from GitHub's web page, another clone or another machine; the
nightly full sweep. The gate reads GitHub at one moment, and a reservation covers one clone. A merge is not gated.
OUTSIDE HOME every spelled start is `unread` (plan P18/P19; Phase 6 of repo-trust, 2026-12-05): a start is read
precisely only when its place is POSITIVELY home (a directory one of home's worktrees holds, or a `gh -R` /
`GH_REPO` value naming home's repository); anything else, including "cannot tell", counts, is refused at the limit
naming the override, and writes no reservation below it. No destination is read: another clone of home and another
repository's CI are not distinguished, and ALLOW_CI_OVER_CAPACITY=1 is the exit for unrelated work at the limit.
The hook's environment is not the Bash shell's: a GIT_* or GH_REPO the shell exports is invisible to it, and under
this rule that only ever turns a precise read into `unread`.

REPLACING ITS OWN RUN is ALLOW-LISTED, never modelled: only `git push origin <one refspec>` of the shapes `<name>`,
`refs/heads/<name>`, `HEAD`, `HEAD:<name>`, `<name>:<name>` (optional `+`), a plain branch name, no global option
but `-C`, no `env`/assignment/substitution/write on it, nothing before it but a closed list of inert words, `cd`
(r3 fold: only when every separator from the start of the line to the push is `&&`, its path is absolute or starts
`./` or `../` so bash reads no CDPATH, and nothing but `command`, `time` or `{` precedes it) and read-only `git`, and (for a refspec without `:`) no `remote.origin.push` or other upstream in configuration, may
name the runs it replaces, and only when origin's push URL (after `pushurl` and URL rewriting) is ONE URL naming the
repository `gh` queries from the starting directory (origin, as GH_REPO unset and `gh-resolved` or the only remote
says), with no submodule recursion configured (r2 fold). A pre-push or reference-transaction hook, a credential helper or
`core.sshCommand` is code git runs that this reader does not see (plan P20's not-seen class; measured with git 2.49: a
pre-push hook landed a second branch), so it is the BOUND's "made by a git hook", not refused. Every other update counts and replaces nothing; `git` fed by xargs, parallel or
`find -exec` is an unread start that counts.

REFUSED WITHOUT NEED, stated (backlog #948): a read-only command passes only when every part of it is positively read
as harmless, so these are refused at the limit though they start nothing:
  - text that names a start, written to a scratch file whose name ends in `.md`, `.py`, `.sh` or `.json`, written
    inside a loop, or given as a heredoc without a quoted delimiter that holds `$` or a backquote;
  - a read beside a program this reader does not know (`npm`, `python3 x.py`, `git -C dir fetch`, `sed` that does more
    than print lines), inside `( … )`, or after `GH_PAGER=…` or any other NAME=value on the same command;
  - a read after an assignment to a name longer than a few letters (`run_id=7;`), or of two or more letters with a
    capital among them (`PR=7;`), which is not told from a setting, or beside `$((…))` or `${x:0:7}`;
  - a file named by a variable whose value is built from another one (`F=$S/n.txt`);
  - `gh pr close|edit|comment`, `gh api "$path"`, `gh api --cache 1h`, `gh api -iX GET`, `gh workflow list`,
    `gh auth status`, `gh release view`, `-Ro/r` written as one word, and `sort --reverse` (`sort -r` passes);
  - a scratch file named by a variable that is not among the first 64 set, or whose long value is read very often.

READING GITHUB. `gh` only, through an injected `Run`; the default kills its process group at the
INVOCATION_DEADLINE_S deadline. The heavy count's completeness rests on five self-certifying `--status`
queries (exactly `limit` rows is CANNOT RUN); `gh` unreachable, a non-zero exit, empty or malformed output, a
row missing a field, or an open-pull-request list that fills its limit is CANNOT RUN, never silence. No query
names GitHub's `mergeable` field.

    python3 scripts/ci-capacity.py --status     # the heavy runs in flight against the limit, and the light ones
    python3 scripts/ci-capacity.py --ask <kind> [--branch B] [--sha S] [--holder H] [--run-id N]
                                                # reserve a start under the lock: rc 0 admitted (prints the id), 1 refused
    python3 scripts/ci-capacity.py --release <id>                    # end a reservation now
    python3 scripts/ci-capacity.py --bind <id> --branch B --sha S    # give a land reservation the branch it pushed
    python3 scripts/ci-capacity.py --repair     # keep a corrupt reservation file aside as .corrupt-<epoch>, start []
    python3 scripts/ci-capacity.py --hook       # PreToolUse JSON on stdin: deny / admit-with-lines / nothing; exit 0
    python3 scripts/ci-capacity.py --fail-hook  # PostToolUseFailure JSON on stdin: release a failed start's reservation
    python3 scripts/ci-capacity.py --post-hook  # PostToolUse(Failure) JSON on stdin: cancel the run a LANDED push replaces
    python3 scripts/ci-capacity.py --overlap-verdict <log.jsonl>   # the probe's word (plan Task 10), its six
                                                # timestamps and its shapes; rc 0 for any word, 2 for an unreadable log
    python3 scripts/ci-capacity.py --self-test  # 1182 cases

THE RESERVATION (Task 4). `<git common dir>/concurrency/ci-reservations.json`, read, decided and written under one
`flock` on `concurrency/lock` (LOCK_DEADLINE_S, then CANNOT RUN naming the lock); GitHub is read under the lock.
A reservation ends at RESERVATION_TTL_S, on `--release`, or when its own run is seen (`is_own_run`). The starts of
one command are decided in order, each admitted one a provisional reservation for the next; one refusal refuses the
whole command and writes nothing. ALLOW_CI_OVER_CAPACITY=1 turns a refusal into an admit that still records and a
CANNOT RUN into rc 0 with the NOT RUN line, never a write. A corrupt file is CANNOT RUN naming `--repair`.


THE HOOK (Task 5). `.claude/hooks/ci-capacity.sh` (PreToolUse, Bash, timeout 60) passes the call's JSON to `--hook`
and holds no decision; `hook()` reads the override first, the starts by parser alone, then `reserve_command` with the
command's OWN `cwd` (so `gh` and the checkout's home answer about one checkout), and `_answer_of` is the ONE mapping
to deny / admit / nothing. All of `hook()` has HOOK_LIMIT_S seconds, below that timeout: a command it cannot read in
time is refused, not let through. `--hook` always exits 0 and never prints a traceback; a crash is a NOT RUN deny.
STEP 1, MEASURED 2026-12-05 on Claude Code 2.1.336 (scratch settings: one PreToolUse, PostToolUse and
PostToolUseFailure `Bash` hook each, logging stdin; the PreToolUse one answered `additionalContext`):
  P11 PASSED — the admit's `additionalContext` (sentinel PERIWINKLE-7731) reached the model, on both calls.
  P15 PASSED — the failing call's PreToolUse and PostToolUseFailure carried the SAME `tool_use_id`
  (toolu_01ANohSFq2HWn1Ahr1qJwyvz; error "Exit code 1"). So the P15 branch is BUILT: `--fail-hook`,
  `.claude/hooks/ci-capacity-fail.sh`, and a PostToolUseFailure `Bash` entry with no `if:`.
  BOUND (P15): a call denied by ANOTHER hook or by the permission prompt fires no Post event, so its reservation
  lives to RESERVATION_TTL_S; a failed COMPOUND command (more than one counting start) keeps its reservations too.
TASK 11 STEP 1, MEASURED 2026-12-06 on Claude Code 2.1.336 (headless `claude -p --settings <scratch> --allowedTools
Bash`, one PreToolUse, PostToolUse and PostToolUseFailure `Bash` hook each, logging stdin): a successful `echo hi`
carried the SAME tool_use_id on PreToolUse and PostToolUse (toolu_01KswkAP2bAVKdfyowVTVf3Z); a `git push origin main`
rejected as non-fast-forward by a local bare repository carried the SAME tool_use_id on PreToolUse and
PostToolUseFailure (toolu_01Eko24FtK7f9eZzmU8F9Ed3; error "Exit code 1"). So the record is keyed by tool_use_id
alone, as the precondition requires.

EXIT CODES: 0 ok · 1 refused or failed · 2 CANNOT RUN.
"""
from __future__ import annotations

import datetime as dt
import errno
import fcntl
import itertools
import json
import math
import os
import re
import secrets
import string
import signal
import stat
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable, NamedTuple, Optional

# The suite's reporter (backlog #481) sits beside this file. A loader that execs this file from elsewhere (a case's
# `-c` racer, another guard's import) has no `scripts/` on its path, so it is APPENDED: nothing it already finds moves.
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.append(str(Path(__file__).resolve().parent))
import bounded_read  # noqa: E402 - r1 fold (R1-M1): the post hook's stdin is read under its byte AND time bound
import suite_stop  # noqa: E402


def _load_sibling(name: str, file: str):
    """scripts/<file> as a module (its hyphen forbids an import). Registered before exec: a dataclass looks its module up."""
    import importlib.util
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / file)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    try:
        spec.loader.exec_module(mod)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return mod


def _load_check_run_hook():
    """scripts/check-run-hook.py: T11 row 19 observes the launcher's ci route through its timer fake (land-1208 Phase 6)."""
    return _load_sibling("check_run_hook_row19", "check-run-hook.py")


def _load_check_plan_code():
    """scripts/check-plan-code.py, for the one number `SHARD_CEILING` (backlog #1071). SELF-TEST ONLY: no hook loads it."""
    return _load_sibling("check_plan_code_row9", "check-plan-code.py")


# T11 row 19's worlds (land-1208 r4 fold R4-CL-L1): the ci route's two three-call layouts, each driving a different
# arm of the launcher's owner lookup — a --separate-git-dir project (git names no owner) and a submodule (it does).
R19_LAYOUTS = ("separate", "owner")


def row19_sites(text: str) -> int:
    """MASTER's row 19 count, kept beside the observed term (r4 fold, the team lead's ruling): the `git_clean -C` call
    sites in the WHOLE launcher, on ANY path. Row 19 asserts it as master did, so the branch refuses every launcher
    master refused (an armed call added on a path no R19_LAYOUTS world drives, e.g. the registry-failure branch)."""
    return len(re.findall(r"\bgit_clean -C\b", text))


def row19_launcher_term(scratch: Path, launcher: Path):
    """(calls per layout, the launcher's charge, faults, master's site count) for T11 row 19: the ci route run by check-run-hook's
    ci_route_calls in every R19_LAYOUTS world, each call charged the seconds it READ (call_charge) and held to its bound
    exactly (call_faults); the charge is the WORST layout's. ⚠ BOUNDS (r4 fold R4-CL-M1/L1): a call on a layout no world
    here builds is not seen, and an ADDED git that bypasses PATH (`command -p git`, `/usr/bin/git`) is never read —
    only a call that REPLACES an armed one shows (the count drops); on Linux a sub-second over-arm reads as its bound
    (alarm() rounds to the nearest second, R4-CL-L3). The registry-failure branch is not on the ci route, so a call
    added there is not seen here (r4 `failpath`, filed; master's `git_clean -C` count accepted it too); an ARMED one
    added there is refused by the fourth value, master's whole-file site count (row19_sites). A layout that logs fewer calls than it owes is CANNOT RUN."""
    rh19 = _load_check_run_hook()
    counts: dict[str, int] = {}
    charges: list[int] = []
    faults: list[str] = []
    for layout in R19_LAYOUTS:
        calls19, _ = rh19.ci_route_calls(scratch / f"r19-{layout}", launcher, layout)
        if calls19 is None:
            return None, None, [f"CANNOT RUN — the ci route's {layout} layout logged fewer than "
                                f"{rh19.CI_ROUTE_OWED[layout]} git calls in {rh19.OBSERVE_TRIES} runs"], None
        counts[layout] = len(calls19)
        charges.append(rh19.call_charge(calls19))
        faults += rh19.call_faults(calls19)
    return counts, max(charges), faults, row19_sites(launcher.read_text())

ROOT = Path(__file__).resolve().parent.parent
TABLE = ROOT / "scripts" / "ci-capacity.json"
WORKFLOWS = ROOT / ".github" / "workflows"

Run = Callable[[list], tuple]   # run(argv) -> (rc, stdout, stderr); injected, as in batch-ci.py

HEAVY_WORKFLOW = "CI"
RESERVATION_TTL_S = 600
CLOCK_SKEW_S = 60
LOCK_DEADLINE_S = 15
INVOCATION_DEADLINE_S = 40      # below the hook's 60-second timeout (P14)
HOOK_LIMIT_S = 50               # the whole of `hook`; the 10 s left are for the launcher, Python's start and the answer
RING_AGAIN_S = 0.5              # an alarm that could not end the work rings again after this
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


class OpenPR(NamedTuple):
    number: int
    branch: str          # headRefName
    sha: str             # headRefOid
    base: str            # baseRefName


class Start(NamedTuple):
    kind: str            # "pr-create" "push" "pr-reopen" "pr-ready" "pr-update" "rerun" "api" "batch" "land" "dispatch" "unread" "none"
    branch: Optional[str]
    sha: Optional[str]
    counts: bool         # True: this command starts a heavy run, or it is in doubt
    replaces: frozenset  # run ids this start replaces; empty unless kind == "push"
    run_id: Optional[int] = None   # the run a "rerun" names
    override: bool = False         # Task 5 r2 fold (R2-CX-B4): ALLOW_CI_OVER_CAPACITY=1 prefixes THIS start's segment


class Reservation(NamedTuple):
    id: str
    holder: str
    kind: str
    branch: Optional[str]  # None: identified by release or expiry only (round-1 X1)
    sha: Optional[str]     # the pushed commit, when known
    run_id: Optional[int]  # a rerun's run
    seen: frozenset        # EVERY heavy run id the query returned when it was written, completed or not; never "its own run" (round-2 F3)
    tool_use_id: Optional[str]
    at: float


# --- the resource table -----------------------------------------------------------------------------------

TABLE_SCHEMA = 1
# The table's whole shape: each object's keys, exactly. A key outside these, or one missing, is CannotRun.
_TABLE_KEYS = ("schema", "runner_slots", "heavy_jobs_per_heavy_run", "heavy_runs_in_flight", "not_limited")
_COUNT_KEYS = {"runner_slots": "value", "heavy_jobs_per_heavy_run": "value", "heavy_runs_in_flight": "limit"}
_NOT_LIMITED_COUNTS = ("jobs", "jobs_at_once")


def _count(v) -> bool:
    """An integer >= 1, and not a bool (`True` is an int in Python)."""
    return isinstance(v, int) and not isinstance(v, bool) and v >= 1


def load_table(path) -> dict:
    """The resource table, validated WHOLE (fail loud, never a number from a malformed table): an unreadable file
    or text, a document that is not an object, a missing or unknown key at any level, `schema` other than 1, a
    count that is not an integer >= 1 (1.5, `true`, "1" and 0 included), or a `not_limited` that is not a list of
    objects each naming a distinct `what` and exactly one count — each is CannotRun naming the file or the key."""
    def bad(msg):
        return CannotRun(f"the resource table {path}: {msg}")

    try:
        doc = json.loads(Path(path).read_text())
    except (OSError, ValueError) as exc:
        raise CannotRun(f"the resource table {path} cannot be read: {exc}") from None
    if not isinstance(doc, dict):
        raise bad("the document is not a JSON object")
    for k in _TABLE_KEYS:
        if k not in doc:
            raise bad(f"has no key {k}")
    for k in doc:
        if k not in _TABLE_KEYS:
            raise bad(f"unknown key {k}")
    if type(doc["schema"]) is not int or doc["schema"] != TABLE_SCHEMA:
        raise bad(f"schema is {doc['schema']!r}, not {TABLE_SCHEMA}")
    for top, count in _COUNT_KEYS.items():
        node = doc[top]
        if not isinstance(node, dict):
            raise bad(f"{top} is {node!r}, not an object")
        if set(node) != {count, "source"}:
            raise bad(f"{top} has keys {sorted(node)}, not {sorted([count, 'source'])}")
        if not _count(node[count]):
            raise bad(f"{top}.{count} is {node[count]!r}, not an integer >= 1")
        if not isinstance(node["source"], str):
            raise bad(f"{top}.source is {node['source']!r}, not a string")
    rows = doc["not_limited"]
    if not isinstance(rows, list) or not rows:
        raise bad(f"not_limited is {rows!r}, not a non-empty list")
    seen = set()
    for i, row in enumerate(rows):
        where = f"not_limited[{i}]"
        if not isinstance(row, dict):
            raise bad(f"{where} is {row!r}, not an object")
        counts = [c for c in _NOT_LIMITED_COUNTS if c in row]
        if len(counts) != 1 or set(row) != {"what", "source", counts[0]}:
            raise bad(f"{where} has keys {sorted(row)}, not what, source and one of {list(_NOT_LIMITED_COUNTS)}")
        if not isinstance(row["what"], str) or not row["what"] or row["what"] in seen:
            raise bad(f"{where}.what is {row['what']!r}, not a distinct non-empty string")
        seen.add(row["what"])
        if not isinstance(row["source"], str):
            raise bad(f"{where}.source is {row['source']!r}, not a string")
        if not _count(row[counts[0]]):
            raise bad(f"{where}.{counts[0]} is {row[counts[0]]!r}, not an integer >= 1")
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
    empty `replaces`.) A push whose `replaces` is not empty is the one exception: at the limit it is still admitted
    when no reservation is held and every heavy run in flight is one it cancels (its own pull request's run), since
    the count does not grow; any other heavy run or a reservation refuses it."""
    if not start.counts:
        return "ADMIT"
    heavy = heavy_in_flight(runs)
    at = len(heavy) + len(reservations) >= limit
    if start.kind == "push" and start.replaces and at:
        return "ADMIT" if not reservations and all(r.id in start.replaces for r in heavy) else "REFUSE"
    return "REFUSE" if at else "ADMIT"


# --- reading GitHub ---------------------------------------------------------------------------------------
#
# ONE completeness source per question. The heavy COUNT is complete because of `gh_in_flight` alone: five
# `--status` queries, each certifying ITSELF (fewer than `limit` rows is the whole set; exactly `limit` is
# CannotRun). `gh_recent` (no `--status`) can only ADD a run; its row count is never tested. No query names
# GitHub's `mergeable` field. Stated bound: a run in an in-flight status NOT among the five is counted only while
# it is among the recent 100.

RUN_FIELDS = "databaseId,workflowName,event,headBranch,headSha,status,conclusion,createdAt"
PR_FIELDS = "number,headRefName,headRefOid,baseRefName"
RUNS_LIMIT = 100
LIGHT_INCOMPLETE = "light runs: the list may be incomplete"


# Task 5 r1 fold (CX-H1, CL-B1): every child the gate starts gets ONE sanitized environment, and every `git` it runs
# the same `-c` set, so the repository checked is the repository used and no configured program runs. No inherited
# GIT_* variable survives (GIT_DIR, GIT_WORK_TREE, GIT_CONFIG_PARAMETERS … would point git, or gh's own git, at another
# repository); the system config is not read. The `-c` set turns off each program the calls the hook makes could
# run from configuration: fsmonitor (any index read), the `ext::` transport (fetch), the hooks directory (fetch runs
# `reference-transaction` when it updates a ref, measured git 2.49). Left as configured: the transport of THIS
# repository's own origin (`core.sshCommand`, a credential helper) — only home's config reaches a call now (Task 5 r1
# fold; Phase 6 of repo-trust: a start outside home is `unread` and makes no call), and the fetch needs it.
GIT_HARDENING = ("-c", "core.fsmonitor=", "-c", "protocol.ext.allow=never", "-c", "core.hooksPath=/dev/null")


def child_env() -> dict:
    """The environment of every child the gate starts: this process's, without any GIT_* variable, reading no system
    git config and never prompting."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")
    return env


def hardened(argv: list) -> list:
    """argv with GIT_HARDENING after a leading `git`; any other argv as given."""
    return [argv[0], *GIT_HARDENING, *argv[1:]] if argv[:1] == ["git"] else list(argv)


# --- one time limit over a whole piece of work ---------------------------------------------------------------------

class _Unbounded(BaseException):
    """Rung by `_alarm_bounded`'s alarm. A BaseException, so a hook's own `except Exception` (a crash becomes the NOT
    RUN deny) cannot turn an unbounded wait into a plausible answer."""


_RING = threading.local()       # `held` is True while a child is started or ended: a ring then waits for the next one


def _alarm_bounded(fn: Callable, secs: float) -> tuple:
    """Run fn() under a SIGALRM bound: (True, its result), or (False, None) when `secs` ran out first.

    The alarm rings again every RING_AGAIN_S until fn() has ended: a ring that comes while `_RING.held` is set, or
    inside a finaliser (Python drops what one raises), is not the last. An alarm timer already set (a harness's own
    bound) is put back with its remaining time, never cleared. Off the main thread no alarm can be set, so fn() runs
    unbounded there."""
    if threading.current_thread() is not threading.main_thread():
        return True, fn()

    def ring(signum, frame):
        if not getattr(_RING, "held", False):
            raise _Unbounded()
    old = signal.signal(signal.SIGALRM, ring)
    began, prev = time.monotonic(), signal.getitimer(signal.ITIMER_REAL)[0]
    try:
        try:
            signal.setitimer(signal.ITIMER_REAL, secs, RING_AGAIN_S)
            return True, fn()
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
    except _Unbounded:                                            # also one that rang as fn() ended
        return False, None
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)
        if prev > 0:
            signal.setitimer(signal.ITIMER_REAL, max(prev - (time.monotonic() - began), 0.001))


def deadline_run(seconds: float = INVOCATION_DEADLINE_S, cwd: Optional[str] = None) -> Run:
    """The default `Run`: ONE monotonic deadline from now for every call it makes (P14). Each call is its own
    PROCESS GROUP, killed whole when the deadline passes (the pattern of `Budget` in check-stalled-work.py: a
    plain timeout kills the child and then waits on a pipe a grandchild still holds). A child that cannot start
    or outlives the deadline is CannotRun; whatever else ends the wait (the alarm of `_alarm_bounded`) kills it too,
    and a ring waits while the child is being started or ended. Safe to call from several threads at once (`run_all`).
    `cwd` (Task 5, carry-over R3-CL-L1 of Task 3): every child starts there, so `gh` answers about the repository of
    the same checkout `_home` reads; the hook passes the command's own working directory."""
    end = time.monotonic() + seconds

    def run(argv: list) -> tuple:
        left = end - time.monotonic()
        if left <= 0:
            raise CannotRun(f"the {seconds:g}s deadline passed before {argv[:3]}")
        p, _RING.held = None, True
        try:
            try:
                p = subprocess.Popen(hardened(argv), stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                                     text=True, errors="surrogateescape", start_new_session=True, cwd=cwd, env=child_env())
            except OSError as exc:
                raise CannotRun(f"{argv[0]} failed to start: {exc}") from None
            _RING.held = False
            out, err = p.communicate(timeout=left)
        except BaseException as exc:                              # its deadline, or the limit of the whole hook
            _RING.held = True
            if p is None:
                raise
            for kill in (lambda: os.killpg(p.pid, signal.SIGKILL), p.kill):
                try:
                    kill()
                except OSError:
                    pass
            try:
                p.communicate(timeout=1)
            except subprocess.TimeoutExpired:
                for pipe in (p.stdout, p.stderr):
                    pipe.close()
                try:
                    p.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    pass
            if not isinstance(exc, subprocess.TimeoutExpired):
                raise
            raise CannotRun(f"the {seconds:g}s deadline passed during {argv[:3]}") from None
        finally:
            _RING.held = False
        return p.returncode, out, err
    return run


# --- has_trigger and run_all: fixed as CODE by the plan (Interfaces), copied as written ------------------

# THE PRE-STEP, shared by both readings (P21, round 11). Bash removes a backslash-newline (a line
# continuation) BEFORE it tokenises, so `g$\⏎'\x68'` is `g$'\x68'`, which is `gh`. A backslash that ends a
# comment, sits inside `'…'` or is itself escaped is NOT one (`# x\⏎git push` runs git), and pairing-free
# reading cannot tell which, so every backslash-newline becomes a JOIN-OR-SPLIT mark before either reading:
# a word matches if any run of consecutive pieces between marks spells it.
_CONT = "\\\n"
_MARK = "\ue000"
# Two PAIRING-FREE readings (P20, P21, round 10). Neither pairs a quote, so no comment, heredoc, substitution
# or `case` pattern can mislead it: each looks at one character, or one backslash escape, at a time.
# Reading A deletes every backslash, single and double quote, and EVERY `$` (round 11: a `$` is never a start
# word's letter, and a word bash runs beside a `$` it keeps is no start, so deleting a `$` can only join).
_A = re.compile(r"[\\'\"$]")
# Reading B deletes the quotes and every `$`, then decodes EVERY backslash escape wherever it sits, left to
# right, as ANSI-C quoting would: `\xHH` `\NNN` `\uHHHH` `\UHHHHHHHH` `\cX`, and any other `\X` as X (bash's
# unquoted reading; the controls `\t` `\n` … of `$'…'` are never a start word's letter, so reading them as
# letters loses nothing; a backslash before the mark returns the mark). An escape past U+10FFFF or a
# surrogate keeps its digits, and (CI fold, PR #701) reading B is ALSO taken with each such escape EMPTY:
# bash 5 on Linux decoded `$'g\Uffffffffh'` to `gh` (row 45 on CI). A union, so it can only add a trigger.
_QUOTES = re.compile(r"['\"$]")
_ESC = re.compile(r"\\(?:x([0-9A-Fa-f]{1,2})|([0-7]{1,3})|u([0-9A-Fa-f]{1,4})|U([0-9A-Fa-f]{1,8})|c(.)|(.)?)",
                  re.S)
_WORD = re.compile(r"[A-Za-z0-9_./+\ue000-]+")


def _escape(m):
    x, o, u, big, c, one = m.groups()
    if x or o:
        return chr(int(x, 16) if x else int(o, 8) & 0xFF)
    if u or big:
        n = int(u or big, 16)
        return (u or big) if n > 0x10FFFF or 0xD800 <= n <= 0xDFFF else chr(n)
    if c is not None:
        return chr(ord(c) & 0x1F)
    return one or ""


def _escape_empty(m):
    """`_escape`, except an invalid \\u/\\U escape (past U+10FFFF, or a surrogate) is EMPTY, as bash 5 reads one."""
    n = int(m.group(3) or m.group(4) or "0", 16)
    invalid = n > 0x10FFFF or 0xD800 <= n <= 0xDFFF
    return "" if invalid else _escape(m)


# THE NUL TRUNCATION (P21, round 12). Bash ends an ANSI-C quoted body at the first NUL it decodes (`\0`, `\x00`,
# `\c@`, ...) and drops the rest of that body: `g$'\c@junk'h` is `gh`. Pairing-free, a NUL escape is read BOTH ways:
# kept (reading B) and truncated, where it drops itself and the text after it up to the next `'` that is not part
# of an escape (or the end of the text); it looks only FORWARD to the next quote character and pairs nothing. A
# start word's own NUL escapes are one CONTIGUOUS run of the text's NUL escapes (a NUL escape outside `$'...'`
# keeps a backslash or a digit in its word), so each contiguous run is truncated on its own, the rest kept.
_NUL_TAIL = re.compile(r"(?:\\.|[^'\\])*", re.S)
NUL_RUNS_LIMIT = 32                 # more NUL escapes than this: the trigger fires (fail closed; P14's deadline)


def _nul_spans(text):
    return [(m.start(), _NUL_TAIL.match(text, m.end()).end()) for m in _ESC.finditer(text) if _escape(m) == "\0"]


def _truncated(text, spans):
    """The text once for each contiguous run of `spans`, that run's spans dropped."""
    for i in range(len(spans)):
        for j in range(i, len(spans)):
            out, at = [], 0
            for s, e in spans[i:j + 1]:
                if s >= at:
                    out.append(text[at:s])
                at = max(at, e)
            yield "".join(out) + text[at:]


def _reading_a(text):
    return _A.sub("", text)


def _reading_b(text):
    return _ESC.sub(_escape, _QUOTES.sub("", text))


def _readings_b(text):
    """Reading B, then reading B with each invalid \\u/\\U escape empty (bash 5's reading; CI fold)."""
    return [_reading_b(text), _ESC.sub(_escape_empty, _QUOTES.sub("", text))]


def _spells(text):
    """`gh`, or `git` with `push` (either order) or with a feeder (`xargs`, `parallel`, `find -exec`), as WORDS of the
    text, lower-cased, `/`-paths by their last part."""
    found = []                                                   # (word, first piece, last piece) in order
    for w in _WORD.findall(text.lower()):
        pieces = w.split(_MARK)
        for i in range(len(pieces)):
            for j in range(i, len(pieces)):
                found.append(("".join(pieces[i:j + 1]).rsplit("/", 1)[-1], len(found), j))
    words = {p for p, _, _ in found}
    if "gh" in words:
        return True
    # Round-1 fold (R1-CX-B2): `git` and `push` in EITHER order (`echo push origin feat | xargs git`), and `git` fed
    # its words by a runner the reader cannot place (xargs, parallel, find -exec) even with no `push` in the text.
    return "git" in words and ("push" in words or bool(words & _FEEDERS))


_FEEDERS = {"xargs", "parallel", "-exec", "-execdir", "-ok", "-okdir"}


# THE UNESCAPE LEVELS (P21, round 13). Inside backticks bash removes the backslash of `\\`, `\``, `\$` (and,
# within double quotes, `\"`) BEFORE it parses the body, so `` `g$'\\x68' pr create` `` runs `g$'\x68'`, `gh`.
# Pairing-free, the WHOLE text is read again with one such level removed wherever a pair sits (left to right, as
# bash pairs backslashes), up to BT_DEPTH levels, each through every reading above. A union: level 0 is the text
# as typed, so a level can only ADD a trigger. Past BT_DEPTH, a text still unescaping that holds a backtick fires.
_UNESC = re.compile(r"\\([\\`$\"])")
BT_DEPTH = 6                        # step 2's nesting cap; deeper is doubt there, a trigger here


def _spelled(text):
    """Either pairing-free reading, or reading B with a NUL run truncated, spells a start (one unescape level)."""
    text = text.replace(_CONT, _MARK)                            # the pre-step, before either reading
    if _spells(_reading_a(text)) or any(_spells(b) for b in _readings_b(text)):
        return True
    spans = _nul_spans(text)                                     # round 12: B again, each NUL run truncated
    return len(spans) > NUL_RUNS_LIMIT or any(_spells(b) for t in _truncated(text, spans) for b in _readings_b(t))


def has_trigger(text):
    """True when any reading of the text, at any backtick unescape level, SPELLS a CI-start word pair: `gh`,
    or `git` with a later word `push`, in any letter case, wherever it sits (quoted, commented, wrapped,
    nested). A command word BUILT at run time (an expansion, a brace, a glob, an alias) is not spelled, so not
    seen: the spec's best-effort bound."""
    for _ in range(BT_DEPTH + 1):                                # level 0 is the text as typed
        if _spelled(text):
            return True
        nxt = _UNESC.sub(r"\1", text)                           # round 13: one unescape level, everywhere
        if nxt == text:
            return False
        text = nxt
    return "`" in text                                           # still unescaping past BT_DEPTH: fail closed


def run_all(run, argvs):
    """Every argv through `run` at the same time; results in argv order. One failure raises."""
    with ThreadPoolExecutor(max_workers=len(argvs)) as pool:
        return list(pool.map(run, argvs))


def _guarded(run: Run) -> Run:
    """`run`, with a child that cannot start (`gh` missing) turned into CannotRun."""
    def call(argv):
        try:
            return run(argv)
        except OSError as exc:
            raise CannotRun(f"{argv[0]} cannot be started: {exc}") from None
    return call


def _rows(result: tuple, what: str) -> list:
    """A `gh --json` answer as a list of rows. A non-zero exit, empty output or anything but a JSON list is
    CannotRun: an answer the gate cannot read is never an empty one."""
    rc, out, err = result
    if rc != 0:
        raise CannotRun(f"gh exited {rc} reading {what}: {' '.join(str(err).split())[:200]}")
    if not str(out).strip():
        raise CannotRun(f"gh printed empty output reading {what}")
    try:
        rows = json.loads(out)
    except (ValueError, RecursionError):                          # RecursionError: JSON nested past the stack
        raise CannotRun(f"gh printed something that is not JSON reading {what}") from None
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise CannotRun(f"gh printed something that is not a JSON list of objects reading {what}")
    return rows


def _field(row: dict, name: str, kind: type, what: str):
    """One field of a `gh` row, of exactly `kind`. Missing or mistyped is CannotRun, never a default."""
    if name not in row:
        raise CannotRun(f"a row of {what} has no field {name}")
    v = row[name]
    if not isinstance(v, kind) or isinstance(v, bool):
        raise CannotRun(f"a row of {what} has field {name} of type {type(v).__name__}, not {kind.__name__}")
    return v


def _epoch(stamp: str, what: str) -> float:
    try:
        return dt.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).timestamp()
    except ValueError:
        raise CannotRun(f"a row of {what} has a createdAt that is not YYYY-MM-DDTHH:MM:SSZ") from None


def _workflow_runs(result: tuple, what: str) -> list:
    return [WorkflowRun(_field(r, "databaseId", int, what), _field(r, "workflowName", str, what),
                        _field(r, "event", str, what), _field(r, "headBranch", str, what),
                        _field(r, "headSha", str, what), _field(r, "status", str, what),
                        _field(r, "conclusion", str, what), _epoch(_field(r, "createdAt", str, what), what))
            for r in _rows(result, what)]


def _runs_argv(limit: int, status: Optional[str] = None, heavy: bool = True) -> list:
    """`gh run list` for `CI` only (heavy; round-3 C5), or for every workflow (the light list)."""
    return (["gh", "run", "list"] + (["--workflow", "ci.yml"] if heavy else [])
            + ["--limit", str(limit), "--json", RUN_FIELDS] + (["--status", status] if status else []))


def _in_flight_argvs(limit: int) -> list:
    return [_runs_argv(limit, status=s) for s in IN_FLIGHT_STATUSES]


def _in_flight_from(results: list, limit: int) -> list:
    """The five status answers, each certifying itself. One failed answer fails all: no partial union."""
    out = []
    for status, res in zip(IN_FLIGHT_STATUSES, results):
        runs = _workflow_runs(res, f"the CI runs in status {status}")
        if len(runs) >= limit:
            raise CannotRun(f"the CI runs in status {status} filled the {limit}-row limit: the list may be "
                            f"truncated")
        out.extend(runs)
    return out


def _union(inflight: list, recent: list) -> list:
    """Both answers, a run held in both kept ONCE (by `databaseId`), the in-flight answer's copy first."""
    merged = {}
    for r in inflight + recent:
        merged.setdefault(r.id, r)
    return list(merged.values())


def gh_in_flight(run: Run, limit: int = RUNS_LIMIT) -> list:
    """Every `CI` run in flight, whatever its age: the ONLY completeness source for the heavy count."""
    return _union(_in_flight_from(run_all(_guarded(run), _in_flight_argvs(limit)), limit), [])


def gh_recent(run: Run, limit: int = RUNS_LIMIT) -> list:
    """The newest `limit` `CI` runs, completed or not. Adds only: its size is never CannotRun."""
    return _workflow_runs(_guarded(run)(_runs_argv(limit)), "the recent CI runs")


def gh_runs(run: Run, limit: int = RUNS_LIMIT) -> list:
    """`gh_in_flight` ∪ `gh_recent` by `databaseId`, the six queries issued TOGETHER through `run_all`."""
    argvs = _in_flight_argvs(limit) + [_runs_argv(limit)]
    *status_results, recent_result = run_all(_guarded(run), argvs)
    inflight = _in_flight_from(status_results, limit)
    recent = _workflow_runs(recent_result, "the recent CI runs")
    return _union(inflight, recent)


def gh_light(run: Run, limit: int = RUNS_LIMIT) -> tuple:
    """Every workflow's newest `limit` runs (advice for the light-run lines and `--status`), and the advice lines:
    a list that fills the limit may be truncated, which is said, never CannotRun and never a verdict."""
    runs = _workflow_runs(_guarded(run)(_runs_argv(limit, heavy=False)), "the recent runs of every workflow")
    return runs, ((LIGHT_INCOMPLETE,) if len(runs) >= limit else ())


def gh_prs(run: Run, limit: int = PR_LIMIT) -> list:
    """The open pull requests. Exactly `limit` rows may be truncated, so it is CannotRun naming the limit: a
    target beyond the returned page never reads as "no pull request" (round-1 X5)."""
    what = "the open pull requests"
    rows = _rows(_guarded(run)(["gh", "pr", "list", "--state", "open", "--limit", str(limit),
                                "--json", PR_FIELDS]), what)
    if len(rows) >= limit:
        raise CannotRun(f"{what} filled the {limit}-row limit: the list may be truncated")
    return [OpenPR(_field(r, "number", int, what), _field(r, "headRefName", str, what),
                   _field(r, "headRefOid", str, what), _field(r, "baseRefName", str, what)) for r in rows]


# --- --status ---------------------------------------------------------------------------------------------

def _shape():
    """check-stalled-work.py's `shape`: every string printed about a branch passes through it (the repository is
    public). Loaded lazily, so the hook path that prints no branch never imports it."""
    import importlib.util
    mod = sys.modules.get("check_stalled_work")
    if mod is None:
        spec = importlib.util.spec_from_file_location("check_stalled_work",
                                                      ROOT / "scripts" / "check-stalled-work.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules["check_stalled_work"] = mod                  # its dataclasses resolve their own module
        spec.loader.exec_module(mod)
    return mod.shape


def status_lines(run: Run) -> list:
    """The heavy count against the limit, then each run in flight: heavy ones marked HEAVY, light ones `light`."""
    limit = load_table(TABLE)["heavy_runs_in_flight"]["limit"]
    heavy = heavy_in_flight(gh_runs(run))
    light, advice = gh_light(run)
    heavy_ids = {r.id for r in heavy}
    others = [r for r in in_flight(light) if r.id not in heavy_ids and not is_heavy(r)]
    shape = _shape()

    def line(mark, r):
        return (f"  {mark}  run {r.id}  {shape(r.workflow, 'workflow name')}  {shape(r.event, 'event')}  "
                f"{shape(r.branch, 'branch')}  {shape(r.status, 'status')}")
    return ([f"CI capacity: {len(heavy)} heavy run{'' if len(heavy) == 1 else 's'} in flight, limit {limit}"]
            + [line("HEAVY", r) for r in heavy] + [line("light", r) for r in others] + list(advice))


# --- the workflow scans (a line scan: PyYAML is not installed) --------------------------------------------

def _code(line: str) -> str:
    """The line without a trailing comment (a `#` at the start or after whitespace)."""
    return re.split(r"(?:^|\s)#", line, maxsplit=1)[0].rstrip()


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


# THE TRIGGER SCANS: a CLOSED-LINE reader that REPORTS what it cannot read (backlog #811 S1 Task 1, Phase 6 REDESIGN,
# `docs/reviews/architecture-review-2026-12-04-build-811-trigger-scan.md`). It does not parse YAML values.
#
# WHAT IT IS FOR. Its only consumer is this script's own self-test (plan Task 1 rows 11-12): nothing at run time
# reads it.
# It is a drift detector for the gate's rule (a pull-request event starts a `CI` run; a manual start is light), so a MISS
# (a real filter or dispatch trigger read as none) is the UNSAFE direction, and a false report the price: one red case
# naming the line, on the pull request that edited the workflow.
#
# THE RULE IT ENFORCES: workflow `on:` blocks are written in BLOCK form with ONE-LINE values. Every other form is
# returned as `unread: <line>`, never skipped. A CLOSED line cannot open anything a later line would continue: no
# backslash, no unpaired quote, no brace, no block indicator, no anchor, alias or tag; a quoted item holds no quote of
# either kind and no `#`, so `_code`'s comment split cannot cut inside one that was accepted. The six rules:
#   1. before `on:`, every code line is a top-level `key: plain words` line (a string opened there could hold a
#      false `on:`);
#   2. the `on:` line is exactly `on:`, at column 0, with no value; no such line is one unread entry;
#   3. every code line of its block is a closed line; a tab in the indentation is unread;
#   4. the lines at the block's first indent are the events, each exactly `name:`; a line indented less is unread;
#   5. after the block, a top-level code line that is not a bare key, or is `on` again, is unread;
#   6. under `pull_request`, the lines at its first descendant's indent are its keys (a dash, or less indent, is unread);
#      the one whose key is `types` is the filter. Deeper lines are values and are not read.
_KEYW = r"[A-Za-z_][A-Za-z_-]*"
_BARE = r"[A-Za-z0-9_.][A-Za-z0-9_./*-]*"
_ITEM = rf"""(?:{_BARE}|'[^'"\\#]*'|"[^'"\\#]*")"""
_LIST = rf"\[\s*{_ITEM}(?:\s*,\s*{_ITEM})*\s*\]"
_CLOSED = re.compile(rf"^(?P<dash>- +)?(?:(?P<key>{_KEYW}):(?: +(?:{_ITEM}|{_LIST}))?|(?P<item>{_ITEM}))$")
_BEFORE_ON = re.compile(rf"^(?!on:){_KEYW}:(?: +[A-Za-z0-9_. -]+)?$")
_BARE_KEY = re.compile(rf"^(?!on\s*:){_KEYW}:(?:\s|$)")
NO_ON_LINE = "no top-level `on:` line was read (workflow `on:` blocks are written in block form with one-line values)"


def _on_events(text: str) -> tuple:
    """(events, unread). events: [(name, [(indent, match, body)])], one per line at the `on:` block's first indent, with
    the closed lines under it; name is None for an event line that is not exactly `name:`. unread: each line the reader
    does not model, as its text. An empty `unread` means every line boundary read is a real one."""
    lines, unread, state = [], [], "before"
    for raw in text.splitlines():
        line = _code(raw)
        if not line.strip():
            continue
        lead, body = line[:len(line) - len(line.lstrip())], line.strip()
        if state == "after":
            if not lead and not _BARE_KEY.match(line):                    # rule 5
                unread.append(body)
            continue
        if lead.strip(" "):                                               # rule 3: a tab in the indentation
            unread.append(body)
            continue
        if state == "before":
            if line == "on:":                                             # rule 2
                state = "inside"
            elif lead or not _BEFORE_ON.match(line):                      # rule 1
                unread.append(body)
            continue
        if not lead:                                                      # the block ends here
            state = "after"
            if not _BARE_KEY.match(line):                                 # rule 5
                unread.append(body)
            continue
        m = _CLOSED.match(body)                                           # rule 3
        if not m or (m.group("item") and not m.group("dash")):
            unread.append(body)
            continue
        lines.append((len(lead), m, body))
    if state == "before":                                                 # rule 2
        unread.append(NO_ON_LINE)
    events = []
    first = lines[0][0] if lines else None
    for ind, m, body in lines:
        if ind < first:                                                   # rule 4
            unread.append(body)
        elif ind == first:
            exact = not m.group("dash") and m.group("key") and body == m.group("key") + ":"
            if not exact:                                                 # rule 4
                unread.append(body)
            events.append((m.group("key") if exact else None, []))
        else:
            events[-1][1].append((ind, m, body))
    return events, unread


def pull_request_types(text: str) -> list:
    """Each `types:` filter line under the `pull_request` event (`types: [opened]`), after one `unread: <line>` per line
    the closed-line reader does not model. A filter means some pull-request event starts NO run, which the gate's rule
    does not model, so the case wants the repository's files to return `[]`."""
    events, unread = _on_events(text)
    found = [f"unread: {u}" for u in unread]
    for name, kids in events:
        if name != "pull_request" or not kids:
            continue
        depth = kids[0][0]
        for ind, m, body in kids:
            if ind > depth:                                               # a value, not read
                continue
            if ind < depth or m.group("dash") or not m.group("key"):      # rule 6
                found.append(f"unread: {body}")
            elif m.group("key") == "types":
                found.append(body)
    return found


def dispatch_triggers(text: str) -> list:
    """`workflow_dispatch:` for each event of that name in the `on:` block (a manual start the gate does not count),
    after one `unread: <line>` per line the closed-line reader does not model."""
    events, unread = _on_events(text)
    return [f"unread: {u}" for u in unread] + ["workflow_dispatch:" for name, _ in events if name == "workflow_dispatch"]


def _shards(text: str, job: str) -> list:
    """The `shard: [...]` list of one job's matrix."""
    block = _job_block(text, job)
    lists = [m.group(1) for m in re.finditer(r"^\s*shard:\s*\[([^\]]*)\]", block, re.M)]
    if len(lists) != 1:
        raise CannotRun(f"job {job!r} has {len(lists)} `shard: [...]` lines, not one")
    shards = [s.strip() for s in lists[0].split(",")]
    if not lists[0].strip() or not all(shards):
        raise CannotRun(f"job {job!r} has the shard list [{lists[0]}]: empty, or an empty element")
    return shards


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


def ci_heavy_jobs(ci_text: str, ceiling: int) -> int:
    """`verify` plus the mutation sweep's shard CEILING (`check-plan-code.SHARD_CEILING`): the most jobs one heavy run
    asks for at once. A run that selects little starts fewer (backlog #1071); the job that plans it ends before the
    first shard starts, so it adds none.
    Backlog #1021: a SPLIT `verify` (an aggregate whose `needs:` names its halves) asks for one runner per HALF; the
    aggregate itself is light and, like `mutation-sweep-complete`, is not counted.
    ⚠ BOUND: this does not read whether the sweep's matrix is the plan's list. `sweep-costs.ci_sweep_shape` does, in CI by
    `--fit`, and a run's records are compared with its plan (`sweep-red-alert.check_records`); a push to `batch/**` records
    no shard, so there it is `ci_sweep_shape` alone."""
    needs = re.findall(r"^    needs:\s*(.*?)\s*$", _job_block(ci_text, "verify"), re.M)
    halves = len([n for n in needs[0].strip("[]").split(",") if n.strip()]) if needs else 1
    return halves + ceiling


def ci_schedule_parallel(ci_text: str) -> int:
    """The nightly sweep's `max-parallel` (the value chosen when the event is `workflow_dispatch`, backlog #1070)."""
    m = re.findall(r"max-parallel:\s*\$\{\{\s*github\.event_name\s*==\s*'workflow_dispatch'\s*&&\s*(\d+)", ci_text)
    if len(m) != 1:
        raise CannotRun(f"ci.yml has {len(m)} nightly `max-parallel` values, not one")
    return int(m[0])


def ci_job_names(ci_text: str) -> list:
    """The names of the jobs under ci.yml's top-level `jobs:`, in order."""
    names, inside = [], False
    for line in ci_text.splitlines():
        if _indent(line) == 0 and _code(line):
            inside = _code(line) == "jobs:"
            continue
        m = re.match(r"^  ([A-Za-z0-9_-]+):\s*(#.*)?$", line)
        if inside and m:
            names.append(m.group(1))
    return names


def strace_jobs(strace_text: str) -> int:
    return len(_shards(strace_text, "strace-measure"))


def table_drift(table: dict, ci_text: str, strace_text: str, ceiling: int) -> list:
    """Each count in the table that the workflow files, with the sweep's `ceiling`, no longer agree with, as
    `<key>: table N, workflow M`."""
    not_limited = {d.get("what"): d for d in table["not_limited"]}
    pairs = (
        ("heavy_jobs_per_heavy_run", table["heavy_jobs_per_heavy_run"]["value"], ci_heavy_jobs(ci_text, ceiling)),
        ("the nightly sweep", not_limited.get("the nightly sweep", {}).get("jobs_at_once"),
         ci_schedule_parallel(ci_text)),
        ("a strace-measure run", not_limited.get("a strace-measure run", {}).get("jobs"), strace_jobs(strace_text)),
    )
    return [f"{key}: table {want}, workflow {got}" for key, want, got in pairs if want != got]


# THE GROUP SCAN (backlog #811 S1b Task 12, plan P9). Which `concurrency:` block ci.yml holds, read by a CLOSED line
# scan like the trigger scans above: anything it does not model is CannotRun, never a guess. Like them its consumer is
# this script's own self-test (Task 12 rows 1-3): it goes red on the pull request that edits the block or `is_heavy`
# alone. `shared` is S1b's one heavy group behind the gate (the gate, not GitHub, cancels a replaced pull-request
# run: Task 11's `--post-hook`); `per-pr` is the per-pull-request group it replaced.
# ⟳ round 1 F1 (HIGH): only a SAME-REPOSITORY pull request joins `ci-heavy`. A fork's run would otherwise sit in the
# owner's group, where each newly queued run replaces the pending one: an outside contributor could keep cancelling
# the owner's pending PR and `batch/**` runs. A fork PR falls to the else-branch key (its own per-PR group). The gate
# still COUNTS a fork's run as heavy — `is_heavy` has no head-repository field and a fork's run uses the same runners —
# so "a fork PR: heavy, NOT in the group" is the one DECLARED difference the drift check expects, never silence.
# ⟳ round 1 F2: `shared` is the COMPLETE modeled expression (both arms, the else key, conditions that agree with
# `is_heavy`), never a substring test; a job-level `concurrency:` is CannotRun (the workflow block would not be the
# whole answer).
GROUP_SHARED_NAME = "'ci-heavy'"
GROUP_PER_PR = "ci-${{ github.workflow }}-${{ github.event_name }}-${{ github.ref }}"
GROUP_PER_PR_CANCEL = "${{ github.event_name == 'pull_request' }}"
# Today's key for every run outside the heavy group (the nightly dispatch, a master push, a fork's pull request), as the
# expression's else-branch.
GROUP_ELSE_KEY = "format('ci-{0}-{1}-{2}', github.workflow, github.event_name, github.ref)"
_GROUP_EXPR = re.compile(r"^\$\{\{ \((?P<conds>[^()]*(?:\([^()]*\)[^()]*)*)\) && " + re.escape(GROUP_SHARED_NAME)
                         + r" \|\| (?P<other>.+) \}\}$")
_COND_EVENT = re.compile(r"^github\.event_name == '(?P<v>[a-z_]+)'$")
_COND_SAME_REPO = re.compile(r"^\(github\.event_name == '(?P<v>[a-z_]+)' && "
                             r"github\.event\.pull_request\.head\.repo\.full_name == github\.repository\)$")
_COND_REF = re.compile(r"^startsWith\(github\.ref, 'refs/heads/(?P<v>[A-Za-z0-9_./-]+)'\)$")
# The events ci.yml starts a run for, the ones the drift grid asks about; a condition naming another is not modeled.
_GROUP_EVENTS = ("pull_request", "push", "workflow_dispatch")
# ⟳ round 2 H1 (R2-1): the condition set `shared` REQUIRES, as `_group_parts` parses it — the same-repository
# pull_request arm and the `batch/` branch arm, each exactly once, nothing else. The grid below is a sample (a
# `batchx/z` disjunct or a duplicate agreed with it on every row), so it is the second, behavioural check, never
# the only one. The order of the arms is free: the parsed set is what is compared.
GROUP_MODELED_CONDS = (("same-repo-event", "pull_request"), ("branch-prefix", "batch/"))


def ci_concurrency(ci_text: str) -> dict:
    """The workflow-level `concurrency:` block as {key: value text}: exactly one `concurrency:` line at column 0 with
    no value, then exactly the keys `group` and `cancel-in-progress`, once each, at indent 2, each with a one-line
    value, and NO indented (job-level) `concurrency:` line anywhere. Anything else is CannotRun naming the line."""
    found = [i for i, raw in enumerate(ci_text.splitlines()) if _code(raw).startswith("concurrency:")]
    if len(found) != 1:
        raise CannotRun(f"ci.yml has {len(found)} top-level `concurrency:` lines, not one")
    lines = ci_text.splitlines()
    if _code(lines[found[0]]) != "concurrency:":
        raise CannotRun(f"ci.yml's concurrency line is not exactly `concurrency:`: {lines[found[0]].strip()!r}")
    nested = [raw.strip() for raw in lines if _indent(_code(raw)) > 0 and _code(raw).lstrip().startswith("concurrency:")]
    if nested:
        raise CannotRun(f"ci.yml has a job-level `concurrency:` the scan does not model: {nested[0]!r}")
    block = {}
    for raw in lines[found[0] + 1:]:
        code = _code(raw)
        if not code.strip():
            continue
        if _indent(code) == 0:
            break
        m = re.match(r"^  (group|cancel-in-progress): (\S.*)$", code)
        if not m or m.group(1) in block:
            raise CannotRun(f"ci.yml's concurrency block holds a line the scan does not model: {code.strip()!r}")
        block[m.group(1)] = m.group(2)
    if set(block) != {"group", "cancel-in-progress"}:
        raise CannotRun(f"ci.yml's concurrency block has the keys {sorted(block)}, not group and cancel-in-progress")
    return block


def ci_group_mode(ci_text: str) -> str:
    """`shared` (S1b: the one heavy group, never cancelling a RUNNING member), `per-pr` (the per-pull-request group
    before it), or CannotRun for any other block. `shared` needs the complete modeled expression: every condition one
    the scan models, the else-branch exactly `GROUP_ELSE_KEY`, the conditions exactly `GROUP_MODELED_CONDS` (round 2 H1),
    and no drift against `is_heavy` (round 1 F1/F2)."""
    c = ci_concurrency(ci_text)
    if c["group"] == GROUP_PER_PR and c["cancel-in-progress"] == GROUP_PER_PR_CANCEL:
        return "per-pr"
    if c["cancel-in-progress"] != "false":
        raise CannotRun(f"ci.yml's concurrency block is neither the shared heavy group nor the per-pull-request one: "
                        f"group {c['group']!r}, cancel-in-progress {c['cancel-in-progress']!r}")
    conds, other = _group_parts(ci_text)
    if other != GROUP_ELSE_KEY:
        raise CannotRun(f"ci.yml's group's else-branch is not today's key {GROUP_ELSE_KEY!r}: {other!r}")
    _require_modeled_conditions(conds)
    drift = heavy_group_drift(ci_text)
    if drift:
        raise CannotRun(f"ci.yml's heavy group and is_heavy disagree: {drift}")
    return "shared"


def _require_modeled_conditions(conds: list) -> None:
    """CannotRun unless `conds` is exactly `GROUP_MODELED_CONDS` in any order: no condition twice, none missing,
    none extra (round 2 H1)."""
    if len(conds) != len(set(conds)):
        raise CannotRun(f"ci.yml's group gives a condition more than once: {conds}")
    extra = [c for c in conds if c not in GROUP_MODELED_CONDS]
    if extra:
        raise CannotRun(f"ci.yml's group has a condition outside the modeled set {list(GROUP_MODELED_CONDS)}: {extra}")
    missing = [c for c in GROUP_MODELED_CONDS if c not in conds]
    if missing:
        raise CannotRun(f"ci.yml's group lacks the modeled condition(s) {missing}")


def _group_parts(ci_text: str) -> tuple:
    """(conditions, else-branch) of the shared group's expression `${{ (A || B) && 'ci-heavy' || ELSE }}`. Each
    condition is ("event", name), ("same-repo-event", name) — that event from a pull request whose head is THIS
    repository — or ("branch-prefix", prefix); one the scan does not model, or an event outside `_GROUP_EVENTS`,
    is CannotRun."""
    group = ci_concurrency(ci_text)["group"]
    m = _GROUP_EXPR.match(group)
    if not m:
        raise CannotRun(f"ci.yml's group is not `${{{{ (conditions) && {GROUP_SHARED_NAME} || key }}}}`: {group!r}")
    conds = []
    for text in m.group("conds").split(" || "):
        ev, same, ref = _COND_EVENT.match(text), _COND_SAME_REPO.match(text), _COND_REF.match(text)
        if not (ev or same or ref):
            raise CannotRun(f"ci.yml's group has a condition the scan does not model: {text!r}")
        if (ev or same) and (ev or same).group("v") not in _GROUP_EVENTS:
            raise CannotRun(f"ci.yml's group names an event the scan does not model: {text!r}")
        conds.append(("event", ev.group("v")) if ev else ("same-repo-event", same.group("v")) if same
                     else ("branch-prefix", ref.group("v")))
    return conds, m.group("other")


def ci_group_conditions(ci_text: str) -> list:
    return _group_parts(ci_text)[0]


def ci_group_else(ci_text: str) -> str:
    return _group_parts(ci_text)[1]


def _grid_ref(event: str, branch: str) -> str:
    return "refs/pull/1/merge" if event == "pull_request" else f"refs/heads/{branch}"


def _in_group(conds: list, event: str, ref: str, fork: bool) -> bool:
    """Whether a run of `event` on `ref` (from a fork's pull request when `fork`) meets one of the group's conditions."""
    return any((kind == "event" and event == v)
               or (kind == "same-repo-event" and event == v and not fork)
               or (kind == "branch-prefix" and ref.startswith(f"refs/heads/{v}"))
               for kind, v in conds)


def group_of(ci_text: str, event: str, branch: str, fork: bool = False) -> str:
    """The concurrency key ci.yml's shared expression gives a run: `ci-heavy`, or the else-branch's
    `ci-<workflow>-<event>-<ref>` (only `GROUP_ELSE_KEY` is evaluated; any other else-branch is CannotRun)."""
    conds, other = _group_parts(ci_text)
    if other != GROUP_ELSE_KEY:
        raise CannotRun(f"ci.yml's group's else-branch is not today's key {GROUP_ELSE_KEY!r}: {other!r}")
    ref = _grid_ref(event, branch)
    return GROUP_SHARED_NAME.strip("'") if _in_group(conds, event, ref, fork) else f"ci-{HEAVY_WORKFLOW}-{event}-{ref}"


# The runs the agreement is asked about: every event ci.yml starts a run for, on the branch shapes `is_heavy` tells
# apart, with boundary prefixes (`batch/y` beside `batch/x`, a bare `batch`, `batchx/y`: round 1 F5), and a
# pull request from this repository AND from a fork (round 1 F1). The nightly's dispatch is sent for
# master only (`scripts/start-full-sweep.py`, backlog #1070). ⛔ ONE SENT BY HAND ON A `batch/` BRANCH IS NOT ASKED
# ABOUT: GitHub puts it in `ci-heavy` (the branch arm names no event) and `is_heavy` does not count it.
_GROUP_BRANCHES = ("feat", "master", "batch/x", "batch/y", "batch", "batchx/y", "feat/batch/x")
_GROUP_GRID = (tuple(("pull_request", br, fork) for fork in (False, True) for br in _GROUP_BRANCHES)
               + tuple(("push", br, False) for br in _GROUP_BRANCHES) + (("workflow_dispatch", "master", False),))


def heavy_group_drift(ci_text: str, heavy: Callable = None) -> list:
    """Each run of `_GROUP_GRID` where the group's conditions disagree with what `heavy` (default `is_heavy`) implies,
    as `<event> <branch>: is_heavy X, group Y`. A same-repository run is expected in the group exactly when heavy.
    THE ONE DECLARED DIFFERENCE (round 1 F1): a fork's pull request is heavy (the gate counts it: no head-repository
    field) but is expected NOT in the group; its row reads `pull_request from a fork`. Empty means the gate's heavy
    definition and GitHub's heavy group are one set, that difference aside; either side changing alone is drift."""
    heavy = heavy or is_heavy
    conds = ci_group_conditions(ci_text)
    out = []
    for event, branch, fork in _GROUP_GRID:
        in_group = _in_group(conds, event, _grid_ref(event, branch), fork)
        mine = heavy(WorkflowRun(1, HEAVY_WORKFLOW, event, branch, "a" * 40, "in_progress", "", 0.0))
        if in_group != (mine and not fork):
            out.append(f"{event}{' from a fork' if fork else ''} {branch}: is_heavy {mine}, group {in_group}")
    return out


# --- classify: which commands start a run (plan Task 3) ---------------------------------------------------
#
# INVERTED (the second Phase 6, P18): text that SPELLS a start counts unless it is proven to start nothing, so a
# form nobody listed costs a refusal, never an admission. Steps, as the plan numbers them:
#   1-2. `_parse` splits the text into SEGMENTS (`&& || ; | &` and newline, outside quotes and substitutions) and
#        reads each substitution body (`$(…)`, backticks, `<(…)`, `>(…)`) as a command of its own; a heredoc body is
#        TEXT of the segment that holds its operator, except a body fed to an interpreter (§5.4's bound) under a
#        quoted delimiter or holding no `$(`/backtick (backlog #845: `<<'EOF'` expands nothing).
#   3.   a segment matters only when `has_trigger` sees a start in its text.
#   4.   `_read` gives a triggered segment its resolved `Start`s (a push, a `gh` start), or says it starts nothing.
#   5.   a triggered segment that is not a start is proven only by proof (a), (d) or the DATA proof (backlog #845:
#        an inert command's words, `grep 'gh run view' f`) AND the whole-command rule: every segment a proof shape,
#        or trigger-free and inert or a listed `git` read (`_git_read`, backlog #845 r1), and no NAME=value segment
#        ahead of another in its list (`_assigns_ahead`). An opaque program beside a proof counts: it can plant what
#        the proof runs (r1, R1-CX-B1).
#        backlog #1022: two more DATA shapes, so a command that only MENTIONS a start word is not refused: `git
#        commit|add` (`_git_data`: a message or path is data to git), and a FILE WRITE by an inert command or
#        `_git_data` (`cat > f <<'EOF' … EOF`), only when the target is a document under a scratch root, every other
#        segment is inert and no loop runs (`_writes_reach_nothing`, r1's allow-list). A heredoc body under a QUOTED delimiter is
#        data even when it holds `$` or a backtick (bash expands nothing there). An existing target must carry no
#        execute bit (r2). BOUND: the hook judges ONE command; a file written by one command and run by a later one is
#        not seen (on master either), and a file written with the Write tool is never seen.
#        backlog #948: a variable of the command's own set ahead is no setting (`_LOCAL`), and one whose value the
#        command spells is read as that value (`_known`); `gh api` with the method GET (`_api_reads`); an expansion as an
#        operand of a read; more inert words (`_INERT_MORE`, `_filter_inert`); a read written to a scratch file. None
#        of them holds beside an interpreter's body that spells a start (`_new_948`).
#   6.   anything else is `unread`: counts, holds no reservation (Task 4).
#        A heredoc body under an UNQUOTED delimiter that holds `$` or a backtick adds one `unread` start whatever steps
#        4 and 5 said, an interpreter's body included (`_open_body`, backlog #1028).
# Everything the reader cannot model (unbalanced quoting, nesting past PARSE_DEPTH, an unterminated heredoc) is one
# `unread`, and so is a trigger in text no segment holds (a comment): the safety net in `classify`. Both err toward
# COUNTING (backlog #1022 keeps them): a lexer gap may hide a real start, and a false refusal costs one override.

PARSE_DEPTH = 6
_INTERPRETERS = ("python3", "python", "node", "ruby", "perl")
_SHELL_WORDS = ("if", "then", "elif", "else", "while", "until", "do", "!", "{")
_WRAPPERS = ("command", "nohup", "nice", "time")
_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_DURATION = re.compile(r"^\d+[smhd]?$")
_REDIR = re.compile(r"&>>|&>|<<<|<<-|<<|<>|<&|<|>>|>\||>&|>")
_SEP = re.compile(r";;&|;;|;&|&&|\|\||\|&|;|&|\|")
_OP = re.compile(_REDIR.pattern + "|" + _SEP.pattern)
_WRITE_OPS = (">", ">>", ">|", "&>", "&>>", "<>")


class _Word(NamedTuple):
    lit: Optional[str]   # the word bash passes, or None when any part of it is an expansion or a decoded escape
    glob: bool           # holds an unquoted * ? or [
    head: str            # its literal text before the first expansion (all of it when `lit` is not None)
    safe: bool = True    # backlog #1022: every UNQUOTED character is in `_SAFE` (see there)
    tilde: bool = False  # backlog #1028: it starts with an UNQUOTED `~`; without it a leading `~` in `lit` is a name


# backlog #1022 security fold: the characters a word may hold UNQUOTED and still be read as the one literal bash
# passes, for the two proofs that trust a literal (`_git_data`'s options, a write's target). Anything else unquoted
# may expand (`{-e,-q}`, `x.s{h..h}`, `[-]e`, `*`, `~+`, `!`) or is simply not modelled, and makes the word unsafe,
# FAIL-CLOSED: one rule instead of one per expansion. A `~` is safe only as the whole word or before `/` at its start
# (`~/x`: the home directory); `~+`, `~-`, `~N` and `~user` name other directories. r3 (C3-1): `{` and `}` are outside
# the set but judged apart (`_flush`): unsafe only with a `,` or `..` between the first unquoted `{` and the last
# unquoted `}` of the word (backlog #1025).
# r3 security: a wholly unquoted `{name}` (or `{name[i]}`) directly before `<` or `>` is bash's fd-variable
# redirection: the word is CONSUMED by the operator, not passed, so every later argument shifts. Not modelled, so the
# command is bad (fail-closed: every consumer refuses), never the word merely dropped.
_FD_VAR = re.compile(r"\{[A-Za-z_][A-Za-z0-9_]*(\[[^\]]*\])?\}")
_SAFE = frozenset(string.ascii_letters + string.digits + "-_./=:,@+%")
# backlog #1028 r1: an UNQUOTED number before `<` or `>` is part of the operator
_FD_NUM = re.compile(r"[0-9]+")
# backlog #1028 open body: the CLOSED list of `${…}` texts the lexer reads. Bash evaluates a subscript, a substring
# offset and the name behind `${!X}` a second time, so a `$(…)` held in a variable's VALUE runs there: a subscript is
# digits, `@` or `*`, and the text after an operator holds no backslash, backtick, quote, `(`, `{` or `[`, so it opens no
# command and hides no closing `}`. After `^` or `,` it holds no `:` either (r3, CL-1): bash 3.2 has neither operator, and
# there `${BASH_VERSINFO[0]^:x}` ran a `$(…)` held in x (run; 4.2 and 5.3 ran nothing).
# A positional parameter (`${1:-x}`, `${10}`) is read as a name is (r1).
_PARAM = re.compile(r"#?(?:[A-Za-z_][A-Za-z0-9_]*(?:\[(?:[0-9]+|[@*])\])?|[0-9]+)"
                    r"(?:(?::[-=?+]|[-=?+#%/]|[\^,](?![^:]*:))[^\\`'\"({\[]*)?"
                    r"|[@*#?$!-]")


def _assign(w: _Word) -> bool:
    """A `NAME=value` word (its value may be an expansion: `PR=$(…)`)."""
    return bool(_ASSIGN.match(w.head))


class _Seg:
    """One segment: its words, its own text (substitution bodies blanked, heredoc bodies added), its parsed
    substitution bodies, and the three facts the whole-command rule reads."""
    def __init__(self, depth: int):
        self.depth, self.words, self.subs, self.bodies = depth, [], [], []
        self.open_bodies = []           # backlog #1022: the bodies under an UNQUOTED delimiter (bash expands those)
        self.targets = []               # backlog #1022: each written file's `_Word` (None when it is not `safe`)
        self.paren = self.writes = self.redirs = False
        self.text, self.sep = "", ";"   # sep: the operator after it; a newline or the end reads as `;`


def _close_bt(t: str, i: int) -> int:
    """Index of the backtick that closes one opened before i, or -1."""
    while i < len(t):
        if t[i] == "\\":
            i += 2
            continue
        if t[i] == "`":
            return i
        i += 1
    return -1


def _close_ansi(t: str, i: int) -> int:
    """Index of the `'` that closes a `$'…'` body starting at i (a backslash escapes the next character), or -1."""
    while i < len(t):
        if t[i] == "\\":
            i += 2
            continue
        if t[i] == "'":
            return i
        i += 1
    return -1


def _close_dq(t: str, i: int) -> int:
    """Index of the `"` that closes a double-quoted string starting at i, or -1."""
    while i < len(t):
        c = t[i]
        if c == "\\":
            i += 2
            continue
        if c == '"':
            return i
        if c == "`":
            i = _close_bt(t, i + 1)
        elif c == "$" and t[i + 1:i + 2] == "(":
            i = _close(t, i + 2)
        if i < 0:
            return -1
        i += 1
    return -1


def _close(t: str, i: int) -> int:
    """Index of the `)` that closes a `$(`, `<(` or `>(` whose body starts at i, or -1."""
    depth = 1
    while i < len(t):
        c = t[i]
        if c == "\\":
            i += 2
            continue
        if c == "'":
            i = t.find("'", i + 1)
        elif c == "$" and t[i + 1:i + 2] == "'":
            i = _close_ansi(t, i + 2)
        elif c == '"':
            i = _close_dq(t, i + 1)
        elif c == "`":
            i = _close_bt(t, i + 1)
        elif c == "#" and (i == 0 or t[i - 1] in " \t\n;&|("):
            i = t.find("\n", i)
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i
        if i < 0:
            return -1
        i += 1
    return -1


def _unescape_bt(body: str, in_dq: bool) -> str:
    """A backtick body as bash parses it: `\\\\`, `\\``, `\\$` (and `\\"` inside double quotes) lose their backslash."""
    keep = "\\`$\"" if in_dq else "\\`$"
    return re.sub(r"\\([%s])" % re.escape(keep), r"\1", body)


class _Lexer:
    def __init__(self, t: str, depth: int, known: Optional[dict] = None):
        self.t, self.depth, self.i = t, depth, 0
        self.known = known or {}               # backlog #948: {name: value} the command spells itself (`_known`)
        self.segs, self.bad, self.skipped = [], False, []
        self.pending = []                      # (segment, delimiter, dash, quoted) whose body follows the next newline
        self._new_seg()
        self._new_word()

    def _new_seg(self):
        self.seg, self.start, self.blank, self.redir = _Seg(self.depth), self.i, [], None

    def _new_word(self):
        self.chars, self.inword, self.nonlit, self.glob, self.head = [], False, False, False, ""
        self.unsafe = False                    # backlog #1022: an unquoted character outside `_SAFE`
        self.bare = []                         # r3 (C3-1): the word's unquoted characters, for the brace rule
        self.quoted = False                    # backlog #845: any part of the word was quoted or escaped
        self.tilde = False                     # backlog #1028: the word starts with an unquoted `~`

    def _expand(self):
        """The word holds an expansion from here on: it has no literal spelling."""
        if not self.nonlit:
            self.head = "".join(self.chars)
        self.nonlit = self.inword = True

    def _name(self, name: str):
        """`$name` or `${name}`: its value when `_known` gives one, else an expansion. Never after a leading `~`
        (`~$S` is no home directory). The word counts as quoted: `a $S>f` passes a value of `2` to `a`, it names no
        descriptor."""
        value = self.known.get(name)
        if value is None or self.tilde:
            self._expand()
            return
        self.chars.append(value)
        self.inword = self.quoted = True

    def _flush(self):
        if not self.inword:
            return
        lit, quoted = "".join(self.chars), self.quoted
        # backlog #1022 r3 (C3-1): bash expands a brace group only when it holds an unquoted `,` or `..`; `{owner}` is
        # the literal bash passes. backlog #1025: a separator counts only inside the SPAN from the first unquoted `{`
        # to the last unquoted `}`; outside it, no `{` is before it or no `}` after it, so no group can hold it.
        # COARSE and fail-closed inside: `{a}b,c{d}` is refused though literal. ⛔ Never narrow it to matching pairs:
        # bash expands `{a},}` and `{a},b}`. (Joining the unquoted characters across a quoted part can only add a `..`.)
        bare = "".join(self.bare)
        first, last = bare.find("{"), bare.rfind("}")
        span = bare[first + 1:last] if 0 <= first < last else ""
        expands = "," in span or ".." in span
        # backlog #1022 pass 5: `safe` IMPLIES literal: an expansion anywhere (`$X`, `${X:-…}`, `$(…)`, a backtick, a
        # decoded escape) makes the word unsafe, so no reader that trusts `safe` can be handed a None `lit`
        w = _Word(None if self.nonlit else lit, self.glob, self.head if self.nonlit else lit,
                  not (self.unsafe or self.nonlit or expands), self.tilde)
        self._new_word()
        if self.redir is None:
            self.seg.words.append(w)
            return
        op, self.redir = self.redir, None
        self.seg.redirs = True
        if op in ("<<", "<<-"):
            if w.lit is None:
                self.bad = True
            else:
                self.pending.append((self.seg, w.lit, op == "<<-", quoted))
        elif op in _WRITE_OPS and w.lit != "/dev/null":          # backlog #1028 r1: `> '&1'` writes a file named `&1`
            self.seg.writes = True
            self.seg.targets.append(w if w.safe else None)       # backlog #1022: an expanding name names no one file
        elif op == ">&" and not re.fullmatch(r"[0-9]+|-", w.lit or ""):
            # backlog #1028 r1: bash 3.2 expands THIS operator's target a second time after removing its quotes
            # (measured: `>&` and `1>&` alone), so `'~'/x`, `'$X'` and `'$(…)'` are no literals here: a quoted character
            # must be one that means nothing unquoted either (`_SAFE`). A leading unquoted `~` is the first expansion's.
            # Any other target makes the COMMAND bad: `1>&'$(…)'` needs no word, and a segment without one is dropped.
            self.seg.writes = True
            self.seg.targets.append(w)
            if not (w.safe and all(c in _SAFE for c in (w.lit[1:] if w.tilde else w.lit))):
                self.bad = True

    def _end_seg(self):
        self._flush()
        if self.redir is not None:
            self.bad = True
        own = list(self.t[self.start:self.i])
        for a, b in self.blank:
            own[a - self.start:b - self.start] = [" "] * (b - a)
        self.seg.text = "".join(own)
        # backlog #1028 r1: a redirection alone is a command too: bash expands its target and its heredoc's body
        if self.seg.words or self.seg.subs or self.seg.paren or self.seg.redirs:
            self.segs.append(self.seg)
        self._new_seg()

    def _sub(self, body: str, a: int, b: int):
        """A substitution body, parsed as a command of its own one level down; its span is blanked in the text."""
        self.blank.append((a, b))
        self._expand()
        if self.depth + 1 > PARSE_DEPTH:
            self.bad = True
            return
        segs, bad, skipped = _parse(body, self.depth + 1, self.known)
        self.bad |= bad
        self.skipped += skipped
        self.seg.subs.append(segs)

    def _dollar(self, i: int, in_dq: bool) -> int:
        """The `$` at i; returns the index after what it opens. backlog #1028 r1: not modelled, so the command is bad: a
        backslash-newline after the `$` (bash drops it, then reads `$(`, `${`, `$X`), `$[…]` (arithmetic, whose
        subscripts run a quoted `$(…)`), and a `${…}` whose text to the first `}` is not in the closed list `_PARAM`.
        BOUND (r2, CX-2, declined): so a harmless `"$[1]"`, `"${X:-'hello'}"`, `${SHA:0:7}` or `${a[$i]}` beside a
        trigger held as data counts too. It is rare and errs toward counting; telling it from a harmful one needs a
        reader of arithmetic and of `${…}`."""
        t, nx = self.t, self.t[i + 1:i + 2]
        if nx == "[" or t.startswith(_CONT, i + 1):
            self.bad = True
            return len(t)
        if nx == "(":
            j = _close(t, i + 2)
            if j < 0:
                self.bad = True
                return len(t)
            self._sub(t[i + 2:j], i, j + 1)
            return j + 1
        if nx == "{":
            j = t.find("}", i + 2)
            if j < 0 or not _PARAM.fullmatch(t, i + 2, j):
                self.bad = True
                return len(t)
            self._name(t[i + 2:j])
            return j + 1
        if nx and (nx.isalpha() or nx == "_"):
            j = re.compile(r"[A-Za-z0-9_]*").match(t, i + 2).end()
            self._name(t[i + 1:j])
            return j
        if nx and (nx.isdigit() or nx in "@*#?$!-"):
            self._expand()
            return i + 2
        self.chars.append("$")
        self.inword = True
        return i + 1

    def _dq(self, i: int) -> int:
        """A double-quoted string whose body starts at i; returns the index after its closing quote."""
        t = self.t
        self.inword = self.quoted = True
        while i < len(t):
            c = t[i]
            if c == '"':
                return i + 1
            if c == "\\":
                nx = t[i + 1:i + 2]
                if nx == "\n":
                    i += 2
                elif nx and nx in '$`"\\':
                    self.chars.append(nx)
                    i += 2
                else:
                    self.chars.append("\\")
                    i += 1
            elif c == "$":
                i = self._dollar(i, True)
            elif c == "`":
                j = _close_bt(t, i + 1)
                if j < 0:
                    break
                self._sub(_unescape_bt(t[i + 1:j], True), i, j + 1)
                i = j + 1
            else:
                self.chars.append(c)
                i += 1
        self.bad = True
        return len(t)

    def _bodies(self, i: int) -> int:
        """The heredoc bodies that follow the newline before i, in order; returns the index after the last."""
        t = self.t
        for seg, delim, dash, quoted in self.pending:
            lines = []
            while True:
                if i >= len(t):
                    self.bad = True                       # an unterminated heredoc
                    self.pending = []
                    return len(t)
                e = t.find("\n", i)
                e = len(t) if e < 0 else e
                line = t[i:e]
                # backlog #1028 r1: under an UNQUOTED delimiter bash joins a line that ends in an unescaped backslash to
                # the next one BEFORE it looks for the delimiter (`EO\⏎F` ends the body, `x\⏎EOF` does not) or for a
                # `$(`: not modelled
                if not quoted and (len(line) - len(line.rstrip("\\"))) % 2:
                    self.bad = True
                i = e + 1
                if (line.lstrip("\t") if dash else line) == delim:
                    break
                lines.append(line)
            body = "\n".join(lines)
            if not quoted:
                seg.open_bodies.append(body)              # an interpreter's too: bash expands it before the program reads
            cmd = seg.words[0].lit if seg.words else None
            if cmd in _INTERPRETERS and (quoted or "$(" not in body and "`" not in body):   # another language: §5.4
                # (r1 fold: a body holding `$(` or a backtick is read, since bash runs it under an unquoted delimiter;
                # backlog #845: under a QUOTED delimiter (`<<'EOF'`, `<<"EOF"`, `<<\EOF`) bash expands nothing, so not)
                self.skipped.append(body)
            else:
                seg.bodies.append(body)
                seg.text += "\n" + body
        self.pending = []
        return min(i, len(t))

    def parse(self):
        t = self.t
        while self.i < len(t) and not self.bad:
            i, c = self.i, t[self.i]
            if c == "\\":
                if t[i + 1:i + 2] == "\n":                     # a continuation joins
                    self.i = i + 2
                else:
                    self.chars.append(t[i + 1:i + 2] or "\\")
                    self.inword = self.quoted = True
                    self.i = i + 2
            elif c in " \t":
                self._flush()
                self.i += 1
            elif c == "\n":
                self._end_seg_at(i)
                self.i = self._bodies(i + 1) if self.pending else i + 1
                self.start = self.i
            elif c == "#" and not self.inword:
                e = t.find("\n", i)
                self.i = len(t) if e < 0 else e
            elif c == "'":
                j = t.find("'", i + 1)
                if j < 0:
                    self.bad = True
                    break
                self.chars.append(t[i + 1:j])
                self.inword = self.quoted = True
                self.i = j + 1
            elif c == "$" and t[i + 1:i + 2] == "'":
                j = _close_ansi(t, i + 2)
                if j < 0:
                    self.bad = True
                    break
                body = t[i + 2:j]
                if "\\" in body:
                    self._expand()                              # a decoded escape: not compared literally
                self.chars.append(body)
                self.inword = self.quoted = True
                self.i = j + 1
            elif c == "$" and t[i + 1:i + 2] == '"':
                self.i = self._dq(i + 2)
            elif c == '"':
                self.i = self._dq(i + 1)
            elif c == "$":
                self.i = self._dollar(i, False)
            elif c == "`":
                j = _close_bt(t, i + 1)
                if j < 0:
                    self.bad = True
                    break
                self._sub(_unescape_bt(t[i + 1:j], False), i, j + 1)
                self.i = j + 1
            elif c in "<>" and t[i + 1:i + 2] == "(":
                j = _close(t, i + 2)
                if j < 0:
                    self.bad = True
                    break
                self._sub(t[i + 2:j], i, j + 1)
                self.i = j + 1
            elif c in "<>" or (c == "&" and t[i + 1:i + 2] == ">"):
                if self.inword and not self.nonlit and not self.quoted and _FD_NUM.fullmatch("".join(self.chars)):
                    self._new_word()                            # an fd number: part of the operator
                elif self.inword and not self.nonlit and not self.quoted and _FD_VAR.fullmatch("".join(self.chars)):
                    self.bad = True                             # r3 security: `{v}>f` consumes the word: not modelled
                else:
                    self._flush()
                self.redir = self._op(i)
                self.i = i + len(self.redir)
            elif c in ";&|":
                self.seg.sep = op = self._op(i)
                self._end_seg_at(i)
                self.i = i + len(op)
                self.start = self.i
            elif c in "()":
                self._flush()
                self.seg.paren = True
                self.i += 1
            else:
                if c in "*?[":
                    self.glob = True
                if c in "{}":
                    pass                                        # r3 (C3-1): judged at the flush, from `self.bare`
                elif c not in _SAFE and not (c == "~" and not self.inword and t[i + 1:i + 2] in ("", "/", " ", "\t", "\n")):
                    self.unsafe = True
                if c == "~" and not self.inword:
                    self.tilde = True
                self.bare.append(c)
                self.chars.append(c)
                self.inword = True
                self.i += 1
        if not self.bad:
            self._end_seg_at(len(t))
            if self.pending:
                self.bad = True                                 # an unterminated heredoc
        return self.segs, self.bad, self.skipped

    def _op(self, i: int) -> str:
        """The operator at i. backlog #1028 r1: bash drops a backslash-newline INSIDE one before it reads it (`&\\⏎>` is
        `&>`, `<<\\⏎-` is `<<-`), so an operator the text after such a pair would lengthen makes the command bad."""
        op = _OP.match(self.t, i).group(0)
        rest = self.t[i + len(op):]
        while rest.startswith(_CONT):
            rest = rest[2:]
            self.bad |= _OP.match(op + rest[:2]).group(0) != op
        return op

    def _end_seg_at(self, i: int):
        save, self.i = self.i, i
        self._end_seg()
        self.i = save


def _parse(text: str, depth: int = 0, known: Optional[dict] = None) -> tuple:
    """(segments, bad, skipped): the text's segments, whether it holds anything the reader does not model, and the
    heredoc bodies fed to an interpreter (not read). `known`: the variables read as their values (`_known`)."""
    return _Lexer(text, depth, known).parse()


def _walk(segs: list):
    """Every segment, at every depth."""
    for s in segs:
        yield s
        for sub in s.subs:
            yield from _walk(sub)


def _unread() -> Start:
    return Start("unread", None, None, True, frozenset())


def _doubt(kind: str) -> Start:
    """A start the reader saw but cannot resolve: counts, `branch=None` (holds its reservation, Task 4)."""
    return Start(kind, None, None, True, frozenset())


def _skip(ws: list) -> int:
    """Index of the command word after step 4's PLAIN leading words (no option of any wrapper is read)."""
    i = 0
    while i < len(ws):
        w = ws[i].lit
        if _assign(ws[i]):
            i += 1
        elif w is None:
            return i
        elif w in _SHELL_WORDS or w in _WRAPPERS:
            i += 1
        elif w == "env":
            i += 1
            while i < len(ws) and _assign(ws[i]):
                i += 1
        elif w == "timeout" and i + 1 < len(ws) and ws[i + 1].lit is not None and ws[i + 1].safe and _DURATION.match(ws[i + 1].lit):
            i += 2
        else:
            return i
    return i


class _Ctx(NamedTuple):
    prs: list
    runs: list
    run: Run
    ci_yml: Optional[Path]
    exact: bool = True   # round-1 fold: nothing before this segment can change what a push resolves to
    start: Optional[str] = None   # r2 fold: the directory the command starts in, where `gh` resolves its repository
    home: Optional["Home"] = None   # Task 5 r1 fold: where this gate's CI lives; None places every directory there


def _git(ctx: _Ctx, cwd: str, *args) -> tuple:
    return ctx.run(["git", "-C", cwd, *args])


def _current(ctx: _Ctx, cwd: Optional[str]) -> Optional[str]:
    """The checked-out branch of cwd, or None (no directory, or a detached HEAD)."""
    if cwd is None:
        return None
    rc, out, _ = _git(ctx, cwd, "symbolic-ref", "--short", "-q", "HEAD")
    return out.strip() or None if rc == 0 else None


def _tip(ctx: _Ctx, cwd: Optional[str], ref: Optional[str]) -> Optional[str]:
    if cwd is None or not ref:
        return None
    rc, out, _ = _git(ctx, cwd, "rev-parse", "--verify", "-q", ref + "^{commit}")
    return out.strip() or None if rc == 0 else None


def _bases(ctx: _Ctx) -> Optional[list]:
    """The bases `ci.yml`'s pull_request filter lists; None (every base starts a run) when it cannot be read."""
    try:
        return pull_request_branches(Path(ctx.ci_yml or WORKFLOWS / "ci.yml").read_text())
    except (OSError, UnicodeDecodeError):
        return None


def _push_start(ctx: _Ctx, cwd: str, dst: str, sha: str, tag: bool) -> Start:
    """§5.1: whether a push of sha to the branch dst starts a heavy run, and the runs it replaces."""
    none = frozenset()
    if tag:
        return Start("push", dst, sha, False, none)
    rc, out, _ = _git(ctx, cwd, "symbolic-ref", "-q", "refs/remotes/origin/HEAD")
    if rc == 0 and out.strip() == "refs/remotes/origin/" + dst:
        return Start("push", dst, sha, False, none)               # the default branch: 2 jobs, never refused
    if dst.startswith("batch/"):
        return Start("batch", dst, sha, True, none)
    heads = [p for p in ctx.prs if p.branch == dst]
    if not heads:
        return Start("push", dst, sha, False, none)
    if len(heads) > 1:
        return Start("push", dst, sha, True, none)
    pr = heads[0]
    allowed = _bases(ctx)
    if allowed is not None and pr.base not in allowed:
        return Start("push", dst, sha, False, none)               # a base ci.yml does not list starts no CI run
    replaces = frozenset(r.id for r in in_flight(ctx.runs)
                         if r.workflow == HEAVY_WORKFLOW and r.event == "pull_request" and r.branch == dst) \
        if _sends_home(ctx, cwd) else none                       # r2 fold (R2-CX-B1)
    if _git(ctx, cwd, "fetch", "-q", "origin", pr.base)[0] != 0:
        return Start("push", dst, sha, True, replaces)            # a failed fetch counts
    rc = _git(ctx, cwd, "merge-tree", "--write-tree", "origin/" + pr.base, sha)[0]
    return Start("push", dst, sha, rc != 1, replaces)             # exit 1: still conflicts; any other exit but 0 counts


# r3 fold (R3-CL-H1): a STRICT grammar. Git connects to the host before a `#` or `?` (measured through a
# loopback proxy), so a loose userinfo class let `https://evil.com#@github.com/o/r` read as github.com. Userinfo is a
# plain user (no password: reading one gains nothing, and refusing only over-counts); the host has no `%` escape; the
# port is the scheme's own or absent; the path is exactly owner/name.
_PORTS = {"https": "443", "http": "80", "ssh": "22", "git": "9418"}
_USER = r"(?:[A-Za-z0-9._~-]+@)?"
_HOST = r"[A-Za-z0-9.-]+"
_PART = r"[A-Za-z0-9._-]+/[A-Za-z0-9._-]+"
_URL = re.compile(r"(?P<scheme>https?|ssh|git)://" + _USER + r"(?P<h1>" + _HOST + r")(?::(?P<port>\d+))?/(?P<p1>"
                  + _PART + r")/?")
_SCP = re.compile(_USER + r"(?P<h2>" + _HOST + r"):(?P<p2>" + _PART + r")/?")


def _repo_key(url: str) -> Optional[str]:
    """One repository's name from a URL git prints: `host/owner/name` lowercased for the https, ssh, git and scp-like
    forms (a trailing `.git` or `/` dropped); an absolute local path as printed. Anything else (a query, a fragment,
    a password, a `%` host, another port or scheme, a relative path, several lines, nothing) is None: it names no
    repository, so it never equals the queried one. Only the ONE newline ending git's record is dropped: a local path
    is a file name, so `/r/x.git ` is another repository than `/r/x.git` (r4 fold, R4-CX-B1)."""
    u = url[:-1] if url.endswith("\n") else url
    if "\n" in u:
        return None                                                   # more than one record
    m = _URL.fullmatch(u)
    if m:
        if m.group("port") not in (None, _PORTS[m.group("scheme")]):
            return None
        key = m.group("h1") + "/" + m.group("p1")
    elif _SCP.fullmatch(u):
        m = _SCP.fullmatch(u)
        key = m.group("h2") + "/" + m.group("p2")
    elif u.startswith("/"):
        return u
    else:
        return None
    key = key.lower()
    return key[:-4] if key.endswith(".git") else key


def _home(ctx: _Ctx) -> Optional[str]:
    """The repository whose runs the gate queries: `gh` resolves it in the starting directory from GH_REPO, else the
    remote marked `gh-resolved`, else the only remote, reading its fetch URL after `insteadOf` (as `git remote -v`
    prints it). Only origin is accepted: GH_REPO set, another remote marked, two remotes with none marked, or a
    failed read is None (r2 fold, R2-CX-B1)."""
    if ctx.start is None or os.environ.get("GH_REPO"):
        return None
    rc, out, _ = _git(ctx, ctx.start, "config", "--get-regexp", r"^remote\..*\.gh-resolved$")
    if rc == 0:
        if out.split() != ["remote.origin.gh-resolved", "base"]:
            return None
    elif rc != 1 or _git(ctx, ctx.start, "remote")[1].split() != ["origin"]:
        return None
    rc, out, _ = _git(ctx, ctx.start, "remote", "get-url", "origin")
    return _repo_key(out) if rc == 0 else None


_NO = ("no", "false", "off", "0")


def _sends_home(ctx: _Ctx, cwd: str) -> bool:
    """The allow-listed push updates the queried repository and nothing else (r2 fold, R2-CX-B1; measured, git 2.49):
    origin's push URL, after `pushurl`, `pushInsteadOf` and `insteadOf`, is ONE URL naming `_home`; and no submodule
    recursion (`push.recurseSubmodules`, or `submodule.recurse` when it is unset), which pushes the same refspec from
    the submodule, another commit. Any other answer, or a failed read, replaces nothing."""
    home = _home(ctx)
    rc, out, _ = _git(ctx, cwd, "remote", "get-url", "--push", "--all", "origin")
    if home is None or rc != 0 or _repo_key(out) != home:
        return False
    rc, out, _ = _git(ctx, cwd, "config", "--get", "push.recurseSubmodules")
    if rc == 1:
        rc, out, _ = _git(ctx, cwd, "config", "--get", "submodule.recurse")
    return rc == 1 or (rc == 0 and out.strip().lower() in _NO)


_PUSH_FLAGS = ("-f", "--force", "--force-with-lease", "--force-if-includes", "-u", "--set-upstream", "-q", "--quiet",
               "-v", "--verbose", "--no-verify", "--verify", "--atomic", "--no-atomic", "--porcelain", "--progress",
               "--no-progress", "--follow-tags", "--no-follow-tags", "--thin", "--no-thin", "-4", "-6", "--ipv4",
               "--ipv6", "-n", "--dry-run")


_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._/-]*")


def _plain(name: str) -> bool:
    """A branch name git resolves one way only: no `@`, glob, `:` or `..`; not `HEAD`; not a `refs/`, `heads/`,
    `tags/` or `remotes/` form (git's DWIM turns `heads/feat` into refs/heads/feat, R1-CL-B2)."""
    return bool(_NAME.fullmatch(name)) and ".." not in name and "//" not in name and name != "HEAD" \
        and not name.endswith(("/", ".", ".lock")) and not name.startswith(("refs/", "heads/", "tags/", "remotes/"))


def _allowed(spec: str, delete: bool) -> Optional[tuple]:
    """(src, dst) when the ONE refspec is an allow-listed shape, else None. `src` is "" for a delete; `dst` is None
    for a bare `HEAD`. Shapes: `<name>`, `refs/heads/<name>`, `HEAD`, `<src>:<name>` and `HEAD:<name>` (each dst
    optionally `refs/heads/`), `:<name>`; an optional leading `+`. With --delete, a bare name only."""
    sp = spec[1:] if spec.startswith("+") and not delete else spec
    if ":" not in sp:
        name = sp.removeprefix("refs/heads/")
        if sp == "HEAD" and not delete:
            return ("HEAD", None)
        if not _plain(name):
            return None
        return ("", name) if delete else (sp, name)
    src, dst = sp.split(":", 1)
    dst = dst.removeprefix("refs/heads/")
    if delete or not _plain(dst) or not (src in ("", "HEAD") or _plain(src)):
        return None
    return (src, dst)


def _unmapped(ctx: _Ctx, cwd: str, branch: str, dst: str) -> bool:
    """A refspec with no `:dst` follows configuration (measured, git 2.49): `remote.origin.push`, and
    `branch.<src>.merge` under push.default=upstream, each send `feat` to another branch. True only when neither is
    set (or the merge names dst itself); any other answer is not allow-listed."""
    if _git(ctx, cwd, "config", "--get-all", "remote.origin.push")[0] != 1:
        return False
    rc, out, _ = _git(ctx, cwd, "config", "--get-all", "branch." + branch + ".merge")
    return rc == 1 or (rc == 0 and out.strip() == "refs/heads/" + dst)


def _read_push(args: list, cwd: Optional[str], ctx: _Ctx, resolve: bool) -> list:
    """The `Start` of `git push <args>`. INVERTED (round-1 fold): only an ALLOW-LISTED shape is resolved: the remote
    `origin` and exactly ONE refspec `_allowed` accepts, in a command where nothing before it changes what git
    resolves (`ctx.exact`). Anything else (no refspec, so the configured default; several; another remote; a name
    git would DWIM) is doubt: a counting start that replaces nothing."""
    doubt = [_doubt("push")]
    if not resolve or cwd is None or not ctx.exact:
        return doubt
    delete, pos, dd, dry = False, [], False, False
    for a in args:
        w = a.lit
        if w is None or a.glob or not a.safe:
            return doubt                                         # a $VAR, a glob or a brace
        if not dd and w == "--":
            dd = True
        elif not dd and w.startswith("-"):
            if w in ("-d", "--delete"):
                delete = True
            elif w in ("-n", "--dry-run"):
                dry = True                                       # Task 11 r1 fold (R1-B1): in _PUSH_FLAGS too
            elif w not in _PUSH_FLAGS and not w.startswith("--force-with-lease="):
                return doubt                                     # --all, --mirror, --tags, or a flag not modelled
        else:
            pos.append(w)
    if len(pos) != 2 or pos[0] != "origin":
        return doubt                                             # R1-CX-B1, R1-CL-H2: one refspec, to origin
    got = _allowed(pos[1], delete)
    if got is None:
        return doubt
    src, dst = got
    if src == "":
        return [Start("push", dst, None, False, frozenset())]    # a delete
    if dst is None:                                              # a bare HEAD: the checked-out branch
        dst = _current(ctx, cwd)
        if dst is None:
            return doubt
    if ":" not in pos[1] and not _unmapped(ctx, cwd, dst if src == "HEAD" else src.removeprefix("refs/heads/"), dst):
        return doubt                                             # a src-only refspec that configuration maps
    tag = src == pos[1].lstrip("+") and _git(ctx, cwd, "show-ref", "--verify", "-q", "refs/tags/" + src)[0] == 0 \
        and _git(ctx, cwd, "show-ref", "--verify", "-q", "refs/heads/" + src)[0] != 0
    sha = _tip(ctx, cwd, src)
    if sha is None:
        return doubt
    got = _push_start(ctx, cwd, dst, sha, tag)
    # Task 11 r1 fold (R1-B1, Codex): a dry run moves nothing, so it starts nothing and replaces nothing.
    return [got._replace(counts=False, replaces=frozenset()) if dry else got]


def _read_git(rest: list, cwd: Optional[str], ctx: _Ctx, resolve: bool) -> Optional[list]:
    """`git [global options] push …`, or None (not a start). `-C <dir>` is the ONE global option read: any other
    (`-c`, `--config-env`, `--git-dir`, `--work-tree`, …) changes what git resolves, so before a `push` it is doubt
    (round-1 fold: R1-CL-B3, R1-CL-L1)."""
    pushes = any(w.lit == "push" or not w.safe for w in rest)   # backlog #1022: `{push,x}` may spell push

    def doubt():                                                 # Phase 6 (repo-trust): not positively home, no call
        outside = cwd is not None and ctx.home is not None and not ctx.home.holds(cwd)
        return [_unread()] if outside else [_doubt("push")]
    i = 0
    while i < len(rest):
        w = rest[i].lit
        if w is None:
            return doubt() if pushes else None
        if w == "-C":
            d = rest[i + 1].lit if i + 1 < len(rest) and rest[i + 1].safe else None   # `-C {a,b}`: unknown dir
            cwd = os.path.join(cwd, d) if cwd is not None and d and not d.startswith("~") else None
            i += 2
        elif w.startswith("-"):
            return doubt() if pushes else None
        else:
            break
    if i < len(rest) and not rest[i].safe:
        return doubt()                                           # backlog #1022: an unsafe word may spell `push`
    if i >= len(rest) or rest[i].lit != "push":
        return None
    if cwd is not None and ctx.home is not None and not ctx.home.holds(cwd):
        return [_unread()]                                       # Phase 6 (repo-trust): not positively home, no call
    return _read_push(rest[i + 1:], cwd, ctx, resolve)


# `gh` subcommands read by step 4: the NON-STARTING allowlist, and the starting ones. Any other subcommand of
# these three counts with branch=None.
_GH_QUIET = {"pr": ("view", "list", "checks", "diff", "status", "merge", "comment", "close", "edit", "review",
                    "checkout", "develop", "lock", "unlock"),
             "run": ("view", "list", "watch", "download", "cancel", "delete"),
             "workflow": ("view", "list", "enable", "disable")}
_GH_STARTS = {"pr": {"create": "pr-create", "reopen": "pr-reopen", "ready": "pr-ready", "update-branch": "pr-update"},
              "run": {"rerun": "rerun"},
              "workflow": {"run": "dispatch"}}
GH_DOUBT = "api"     # the kind of a `gh` start the reader cannot name (an unknown option or subcommand)
_GH_VALUE_OPTS = ("-R", "--repo", "-H", "--head", "-B", "--base", "-t", "--title", "-b", "--body", "-F",
                  "--body-file", "-a", "--assignee", "-l", "--label", "-m", "--milestone", "-p", "--project", "-r",
                  "--reviewer", "-T", "--template", "-j", "--job", "-f", "--field", "--ref")
_API_VALUE_OPTS = ("-H", "--header", "-q", "--jq", "-t", "--template", "--hostname", "-p", "--preview", "--cache")


def _gh_repo_flag(ws: list, i: int) -> Optional[int]:
    """Past one `-R X`, `--repo X` or `--repo=X` at i; i itself when none stands there; None when its value is missing or
    is no literal (backlog #1022: `-R {o/r,create}` may spell the command)."""
    if ws[i].lit in ("-R", "--repo"):
        return i + 2 if i + 1 < len(ws) and ws[i + 1].safe else None
    if ws[i].lit is not None and ws[i].lit.startswith("--repo="):
        return i + 1 if ws[i].safe else None
    return i


def _gh_skip(ws: list, i: int) -> int:
    """Past every `-R X`, `--repo X` and `--repo=X` at i; past the end, which is doubt or no proof, when one is unread."""
    while i < len(ws):
        after = _gh_repo_flag(ws, i)
        if after is None:
            return len(ws)
        if after == i:
            break
        i = after
    return i


def _positionals(ws: list) -> list:
    """The words that are neither an option nor an option's value (None for a word the reader cannot spell)."""
    out, i = [], 0
    while i < len(ws):
        w = ws[i].lit if ws[i].safe else None                    # backlog #1022: `{feat,x}` is two words
        if w is not None and w.startswith("-") and len(w) > 1:
            i += 2 if w in _GH_VALUE_OPTS else 1
            continue
        out.append(w)
        i += 1
    return out


def _option(ws: list, names: tuple):
    """(found, value) for the first of the options `names` (`-H x`, `--head x`, `--head=x`, `-Hx`)."""
    for i, w in enumerate(ws):
        x = w.lit
        if x is None:
            continue
        for n in names:
            if x == n:                                            # backlog #1022: an unsafe value is unspelled
                return True, ws[i + 1].lit if i + 1 < len(ws) and ws[i + 1].safe else None
            if x.startswith(n + "=") and n.startswith("--"):
                return True, x[len(n) + 1:] if w.safe else None
            if not n.startswith("--") and x.startswith(n) and len(x) > len(n):
                return True, x[len(n):] if w.safe else None
    return False, None


def _gh_start(kind: str, args: list, cwd: Optional[str], ctx: _Ctx, resolve: bool) -> Start:
    """One `gh` start, with the branch and sha it names (round-3 C4); None for doubt, never a default."""
    none = frozenset()
    if kind == "dispatch":
        return Start("dispatch", None, None, False, none)
    if not resolve:
        return _doubt(kind)
    pos = _positionals(args)
    arg = pos[0] if pos else None
    if kind == "rerun":
        if arg is None or not arg.isdigit():
            return _doubt("rerun")
        hit = [r for r in ctx.runs if r.id == int(arg)]
        if not hit:
            return Start("rerun", None, None, True, none, int(arg))
        return Start("rerun", hit[0].branch, hit[0].sha, is_heavy(hit[0]), none, int(arg))
    if kind == "pr-create":
        found, head = _option(args, ("-H", "--head"))
        branch = (head.split(":")[-1] or None if head else None) if found else _current(ctx, cwd)
        return Start("pr-create", branch, _tip(ctx, cwd, branch), True, none)
    if not pos:
        if kind == "pr-reopen":
            return _doubt(kind)
        branch = _current(ctx, cwd)
        return Start(kind, branch, _tip(ctx, cwd, branch), True, none)
    if arg is None or "://" in arg:
        return _doubt(kind)                                       # an expansion, or a URL
    if arg.isdigit():
        if kind == "pr-reopen":
            return _doubt(kind)                                   # a closed PR's number: not in the open query
        hit = [p for p in ctx.prs if p.number == int(arg)]
        return Start(kind, hit[0].branch, hit[0].sha, True, none) if hit else _doubt(kind)
    hit = [p for p in ctx.prs if p.branch == arg]
    return Start(kind, arg, hit[0].sha if hit else _tip(ctx, cwd, arg), True, none)


def _read_api(ws: list) -> Optional[list]:
    """`gh api`: a start (kind `api`) when its method is not GET, except a path ending in `/merge`; else None."""
    method, field, path, dd, i = None, False, "", False, 0
    while i < len(ws):
        w = ws[i].lit
        if w is None:
            path = None if path == "" else path
        elif not dd and w == "--":
            dd = True
        elif not dd and w in ("-X", "--method"):
            method = (ws[i + 1].lit if i + 1 < len(ws) else None) or "?"
            i += 1
        elif not dd and (w.startswith("--method=") or (w.startswith("-X") and len(w) > 2)):
            method = w.split("=", 1)[1] if w.startswith("--") else w[2:]
        elif not dd and w in ("-f", "-F", "--field", "--raw-field", "--input"):
            field = True
            i += 1
        elif not dd and (w.startswith(("--field=", "--raw-field=", "--input=")) or w[:2] in ("-f", "-F")):
            field = True
        elif not dd and w in _API_VALUE_OPTS:
            i += 1
        elif not dd and w.startswith("-"):
            pass
        elif path == "":
            path = w if ws[i].safe else None                      # backlog #1022: no `/merge` exception unspelled
        i += 1
    writes = method.upper() != "GET" if method is not None else field
    if not writes or (path and path.rstrip("/").endswith("/merge")):
        return None                                               # a read, or a merge (never a start)
    return [Start("api", None, None, True, frozenset())]


def _gh_repo(prefix: list) -> tuple:
    """(found, value) of the GH_REPO this `gh` runs with (r2 fold, R2-CX-B2): the last `GH_REPO=` assignment prefixing
    its segment (value None when it is an expansion), else the inherited environment's non-empty GH_REPO."""
    found, value = False, None
    for w in prefix:
        if _assign(w) and w.head.startswith("GH_REPO="):
            found, value = True, (w.lit[len("GH_REPO="):] if w.lit is not None else None)
    if found:
        return found, value
    inherited = os.environ.get("GH_REPO")
    return (True, inherited) if inherited else (False, None)


def _gh_place(rest: list, cwd: Optional[str], ctx: _Ctx, prefix: tuple = ()) -> tuple:
    """(home, cwd) for a `gh pr|run|workflow` start. Phase 6 (repo-trust): `home` only when the place is POSITIVELY
    home: a `-R`/`--repo` value `Home.names` confirms; with no `-R`, a directory home holds, or a GH_REPO (`_gh_repo`)
    naming home. GH_REPO may only ADD home: naming another, or unreadable, it changes nothing. Not home is `unread`
    (counted, never a silent exit). `cwd` is the directory the branch is read in: cwd when home holds it, else None
    (a counting start with no branch). An unplaced directory (cwd None) stays as before: home's, with no branch."""
    if ctx.home is None:
        return True, cwd
    inside = cwd is not None and ctx.home.holds(cwd)
    found, value = _option(rest, ("-R", "--repo"))
    if found:
        return ctx.home.names(value) is True, (cwd if inside else None)
    if inside or cwd is None:
        return True, cwd
    found, value = _gh_repo(list(prefix))
    return found and ctx.home.names(value) is True, None


def _read_gh(rest: list, cwd: Optional[str], ctx: _Ctx, resolve: bool, prefix: tuple = ()) -> Optional[list]:
    """`gh …` after its command word: the starts it makes, or None (not a start). Phase 6 (repo-trust): a start whose
    place is not positively home (`_gh_place`) is `[_unread()]`, never `[]`."""
    home, place = _gh_place(rest, cwd, ctx, prefix)
    got = _read_gh_argv(rest, place, ctx, resolve)
    return [_unread()] if got and not home else got


def _read_gh_argv(rest: list, cwd: Optional[str], ctx: _Ctx, resolve: bool) -> Optional[list]:
    doubt = [_doubt(GH_DOUBT)]
    i = _gh_skip(rest, 0)
    if i >= len(rest) or not rest[i].safe or rest[i].lit.startswith("-"):
        return doubt                                              # an unknown option, or no command word
    cmd = rest[i].lit
    if cmd in _GH_STARTS:
        i = _gh_skip(rest, i + 1)
        if i >= len(rest) or not rest[i].safe or rest[i].lit.startswith("-"):
            return doubt                                          # backlog #1022: `{view,create}` is no subcommand
        sub = rest[i].lit
        if sub in _GH_QUIET[cmd]:
            return None
        kind = _GH_STARTS[cmd].get(sub)
        if kind is None:
            return doubt                                          # an unknown subcommand counts
        return [_gh_start(kind, rest[i + 1:], cwd, ctx, resolve)]
    if cmd == "api":
        return _read_api(rest[i + 1:])
    if cmd == "repo" and i + 1 < len(rest) and rest[i + 1].lit == "sync":
        found, branch = _option(rest[i + 2:], ("-b", "--branch"))
        return [Start("pr-update", branch if found and resolve else None, None, True, frozenset())]
    return None


def _read(s: _Seg, cwd: Optional[str], ctx: _Ctx, resolve: bool) -> Optional[list]:
    """Step 4: the segment's resolved starts, or None when its argv is not a start."""
    ws = s.words
    i = _skip(ws)
    if i >= len(ws):
        return None
    if ws[i].lit == "git":
        return _read_git(ws[i + 1:], cwd, ctx, resolve)
    if ws[i].lit == "gh":
        return _read_gh(ws[i + 1:], cwd, ctx, resolve, tuple(ws[:i]))
    return None


# Step 5 (a): a read-only `gh`, each pair with its CLOSED option set (gh 2.88.1's `--help`).
_J = ("--json", "-q", "--jq", "-t", "--template")
_READ_GH = {
    ("pr", "view"): ("-c", "--comments") + _J,
    ("pr", "list"): ("-d", "--draft", "--app", "-a", "--assignee", "-A", "--author", "-B", "--base", "-H", "--head",
                     "-l", "--label", "-L", "--limit", "-S", "--search", "-s", "--state") + _J,
    ("pr", "checks"): ("--fail-fast", "--required", "--watch", "-i", "--interval") + _J,
    ("pr", "diff"): ("--name-only", "--patch", "--color", "-e", "--exclude"),
    ("pr", "status"): ("-c", "--conflict-status") + _J,
    ("run", "list"): ("-a", "--all", "-b", "--branch", "-c", "--commit", "--created", "-e", "--event", "-L", "--limit",
                      "-s", "--status", "-u", "--user", "-w", "--workflow") + _J,
    ("run", "view"): ("--exit-status", "--log", "--log-failed", "-v", "--verbose", "-a", "--attempt", "-j",
                      "--job") + _J,
    ("run", "watch"): ("--compact", "--exit-status", "-i", "--interval"),
    ("issue", "view"): ("-c", "--comments") + _J,
    ("issue", "list"): ("--app", "-a", "--assignee", "-A", "--author", "-l", "--label", "-L", "--limit", "--mention",
                        "-m", "--milestone", "-S", "--search", "-s", "--state") + _J,
    ("repo", "view"): ("-b", "--branch") + _J,
    ("api",): ("-i", "--include", "--paginate", "--slurp", "--silent", "--verbose", "-H", "--header", "--hostname",
               "-q", "--jq", "-t", "--template", "-p", "--preview"),
    ("pr", "merge"): ("-s", "--squash", "-m", "--merge", "-r", "--rebase", "-d", "--delete-branch", "--auto",
                      "--disable-auto", "--admin", "--match-head-commit", "-t", "--subject", "-b", "--body", "-F",
                      "--body-file", "-A", "--author-email"),
    ("run", "cancel"): (),
}
_GH_PAIRED = ("pr", "run", "issue", "repo")
_NO_REPO_AFTER = (("repo", "view"), ("pr", "merge"), ("run", "cancel"))   # it has no such flag, or is no read
_API_FIELDS = ("-f", "-F", "--field", "--raw-field")


def _api_reads(ws: list) -> bool:
    """backlog #948: `gh api …` that can only read: every method given is `GET`, and a field stands only beside one (it
    makes a POST otherwise). Each option is matched EXACTLY with its value: a cluster (`-iX POST`), `--input` and every
    option not listed are no proof, and neither is a word that is not a literal."""
    methods, field, i = [], False, 0
    if not all(w.safe for w in ws):
        return False
    while i < len(ws) and ws[i].lit != "--":
        w = ws[i].lit
        i += 1
        if not w.startswith("-") or w == "-":
            continue
        long = w.startswith("--")
        name, value = (w.split("=", 1)[0], w.split("=", 1)[1] if "=" in w else None) if long else (w[:2], w[2:] or None)
        if name not in _READ_GH[("api",)] + _API_FIELDS + ("-X", "--method"):
            return False
        if name in _READ_GH[("api",)] and name not in _API_VALUE_OPTS:
            if value is not None:
                return False                                      # `-iX`: a cluster
            continue
        if value is None:
            if i >= len(ws):
                return False
            value = ws[i].lit
            i += 1
        field = field or name in _API_FIELDS
        if name in ("-X", "--method"):
            methods.append(value)
    return all(m == "GET" for m in methods) and (bool(methods) or not field)


def _proof_a(ws: list) -> bool:
    """A read-only `gh` (or one of the two listed writers): every option in its pair's closed set. A read may name its
    repository after the subcommand too, with a literal that is not empty and starts with no `-`: `--repo=` is taken off
    only where flag and value are one word, so in `-R --repo=x` it is part of the value, which then starts with `-`."""
    if not ws or ws[0].lit != "gh":
        return False
    i = _gh_skip(ws, 1)
    if i >= len(ws) or ws[i].lit is None:
        return False
    cmd = ws[i].lit
    if cmd == "api":
        return _api_reads(ws[i + 1:])
    elif cmd in _GH_PAIRED:
        i = _gh_skip(ws, i + 1)
        if i >= len(ws) or ws[i].lit is None:
            return False
        key, i = (cmd, ws[i].lit), i + 1
    else:
        return False
    allowed = _READ_GH.get(key)
    if allowed is None:
        return False
    while i < len(ws):
        w, after = ws[i], i if key in _NO_REPO_AFTER else _gh_repo_flag(ws, i)
        if after is None or after > i and ws[after - 1].lit.replace("--repo=", "", after == i + 1)[:1] in ("", "-"):
            return False
        if after > i:
            i = after
            continue
        i += 1
        if w.lit is None and key != ("pr", "merge") and not w.head.startswith("-"):
            continue                                              # backlog #948: `gh pr view "$x"`: no option of a read
        if w.lit is None or not w.safe:                           # starts a run, whatever the value spells
            return False                                          # backlog #1022: `{--method=POST,x}`
        if w.lit == "--":
            break
        if w.lit.startswith("-") and len(w.lit) > 1:
            name = w.lit.split("=", 1)[0] if w.lit.startswith("--") else w.lit[:2]
            if name not in allowed:
                return False
    return True


# Step 5 (d): `batch-ci.py` without `--push`. Each subcommand's options, matched EXACTLY (argparse accepts an
# abbreviation, so `--pu` is `--push`).
_BATCH_OPTS = {"plan": {"--exclude": 1}, "status": {}, "land": {"--land": 0}}
_BATCH_ARGS = {"plan": 0, "status": 1, "land": 1}


def _proof_d(ws: list) -> bool:
    if len(ws) < 2 or ws[0].lit not in ("python3", "python") or ws[1].lit is None:
        return False
    if not (ws[1].lit == "scripts/batch-ci.py" or ws[1].lit.endswith("/scripts/batch-ci.py")):
        return False
    rest = [w.lit if w.safe else None for w in ws[2:]]          # backlog #1022: `{--push,x}` is two words
    if None in rest or not ws[1].safe:
        return False
    if not rest:
        return True
    sub, tail = rest[0], rest[1:]
    if sub not in _BATCH_OPTS:
        return False
    opts, args, i = _BATCH_OPTS[sub], 0, 0
    while i < len(tail):
        t = tail[i]
        if t.startswith("-"):
            name = t.split("=", 1)[0]
            if name not in opts:
                return False
            i += 1 + (opts[name] if "=" not in t else 0)
        else:
            args += 1
            i += 1
    return i == len(tail) and args == _BATCH_ARGS[sub]


_INERT = ("cd", "pwd", "sleep", "date", "true", "echo", "cat", "head", "tail", "wc", "cut", "grep", "egrep", "fgrep",
          "jq", "ls", "done", "fi", "}")
# backlog #948: inert too, but no word that may stand before a push keeping its own-run exception (`_SAFE_BEFORE`)
_INERT_MORE = ("break", "continue", "exit", ":", "seq", "tr", "mkdir")
_SORT_OPT = re.compile(r"-[bcdfghimnruzCMRV]*([kt].*)?", re.S)    # no `-o` (a file), `-T`, `-S`, and no long option
_SED_PRINT = re.compile(r"([0-9]+|\$)(,([0-9]+|\$))?p")           # `sed -n 1,40p`: `e` runs a program, `w` writes
_TEST_FLAGS = ("-z", "-n", "-eq", "-ne", "-lt", "-le", "-gt", "-ge", "-f", "-d", "-e", "-s")
# backlog #845: an awk program runs a command only through system(), a `|` pipe (`print | "sh"`, `"cmd" | getline`)
# or a gawk `@` call or directive, and writes a file only through `>`; a program holding none of them, given by no
# option but -F and -v, runs nothing and writes nothing (`-f`, `-E`, `-i`, `-l` and every other option: not inert).
# Bound: nothing its TEXT names; an `awk` an earlier command planted on PATH is out of reach of a one-command reader.
_AWK_RUNS = re.compile(r"system|[|>@]")
_AWK_OPTS = ("-F", "-v")


def _awk_inert(ws: list) -> bool:
    """`awk` with only -F/-v options and one literal program that can neither run a command nor write a file."""
    i = 0
    if not all(w.safe for w in ws):
        return False                                              # backlog #1022: `'BEGIN{'{sys,}'tem(…)}'`
    while i < len(ws) and ws[i].lit is not None and ws[i].lit.startswith("-"):
        if ws[i].lit[:2] not in _AWK_OPTS:
            return False
        i += 1 if len(ws[i].lit) > 2 else 2
    return i < len(ws) and ws[i].lit is not None and not _AWK_RUNS.search(ws[i].lit)


# Every name some bash evaluates when a `for` or a `NAME=value` sets it. RUN, not only read: 3.2.57, and 4.2, 4.4, 5.0,
# 5.1, 5.2 and 5.3 built from source, about 1,500 names each. OPTIND and HISTCMD: all seven. MAILCHECK: all seven, in an
# interactive shell only. RANDOM, SRANDOM and SECONDS: from 5.1 (`assign_random` and `assign_seconds` call `evalexp`
# there; SECONDS in a `for`, or once it has been read). 4.0, 4.1 and 4.3: read from the source
# (variables.c), not run; they evaluate as 4.2 does.
_EVALUATED = ("OPTIND", "HISTCMD", "MAILCHECK", "RANDOM", "SRANDOM", "SECONDS")


def _name_safe(name: str, ahead: bool) -> bool:
    """backlog #1028 r1: may a command put a value in this variable? Never in one whose value some bash EVALUATES, which
    runs a `$(…)` in it (`_EVALUATED`: six names, by `for` and by `NAME=value`, in the versions named there). With
    programs still `ahead` (a `for`) no name with an upper-case letter either: PATH moves them. BOUND: `for PR in 1 2`
    counts too; use `pr`. BOUND: `${OPTIND:=$x}` is not asked: measured, it ran nothing (nor after `unset`, `OPTIND=`).
    BOUND: a literal value counts too (`…; SECONDS=0` last in its list; anywhere else every assignment counts already)."""
    return name not in _EVALUATED and (not ahead or name == name.lower())


def _filter_inert(name: str, ws: list) -> bool:
    """backlog #948: `sort`, `uniq` or `sed` with arguments that write no file and run no program. Every word is a
    literal: `$X` may spell `-o x.sh`."""
    if not all(w.safe for w in ws):
        return False
    lits = [w.lit for w in ws]
    opts = [x for x in lits if x.startswith("-") and x != "-"]
    if name == "sort":
        return all(_SORT_OPT.fullmatch(x) for x in opts)
    if name == "uniq":                                            # a second operand is the file it WRITES
        return all(re.fullmatch(r"-[cdiu]+", x) for x in opts) and len(lits) - len(opts) <= 1
    return opts == ["-n"] and lits[0] == "-n" and len(lits) > 1 and bool(_SED_PRINT.fullmatch(lits[1]))


def _test_operator_hidden(ws: list) -> bool:
    """backlog #948: a `[` or `test` in which an expansion may spell the operator of the word after it: `x=-v; [ $x
    'a[$(…)]' ]` runs the `$(…)` from bash 4.2 on."""
    return any(a.lit is None and b.lit not in _TEST_FLAGS + ("=", "==", "!=", "]") for a, b in zip(ws, ws[1:]))


def _inert(ws: list) -> bool:
    """An INERT shape, from its command word: it executes nothing it is given and writes no file of its own."""
    w = ws[0].lit
    if w in _INERT or w in _INERT_MORE:
        return True
    if w in ("sort", "uniq", "sed"):
        return _filter_inert(w, ws[1:])
    if w == "for":
        return len(ws) > 1 and ws[1].lit is not None and _name_safe(ws[1].lit, True)      # it ASSIGNS its name
    flags = [x.lit for x in ws[1:] if x.lit is not None and x.lit.startswith("-")]
    if w == "printf":
        return not flags and all(x.safe for x in ws[1:])          # backlog #1022: `{-v,PATH}` is `-v PATH`
    if w in ("[", "test"):
        return all(f in _TEST_FLAGS for f in flags) and not _test_operator_hidden(ws[1:])
    if w == "awk":
        return _awk_inert(ws[1:])
    return False


_EXPANDS = re.compile(r"[$`]")
# backlog #1028 open body: in a command that spells a trigger, a heredoc body under an UNQUOTED delimiter that holds `$`
# or a backtick adds one counting `unread` start (`_open_body`, asked once, by `classify`: its `$(sh)` can run another
# segment's data). BOUND: also when bash would only print it (`$HOME`, `\$5`, `\$(x)`), and beside a start that by itself
# would not count or would replace its own run (a push to a branch with no pull request, an update push): the body is
# not lexed, on purpose, so `_Lexer._dollar` is the one reader that knows bash's expansion grammar. Rephrase: quote the
# delimiter (`<<'EOF'`), which expands nothing.


def _open_body(segs: list) -> list:
    """The one `unread` start of a command in which any segment, at any depth, holds a heredoc body bash expands (see
    `_EXPANDS`), else none. It carries the override when every top-level segment that holds such a body does."""
    held = [s for s in segs if any(_EXPANDS.search(b) for x in _walk([s]) for b in x.open_bodies)]
    return [_unread()._replace(override=all(_seg_override(s) for s in held))] if held else []


def _data(s: _Seg) -> bool:
    """backlog #845: a TRIGGERED segment whose command word is inert holds the start words as DATA (`grep 'gh run
    view' f`, `echo 'see gh pr view'`): an inert command executes none of its words. Its environment, writes and
    parentheses are `_rule_holds`'s to refuse, a heredoc body bash expands is `_open_body`'s to count, and where the
    data then GOES is the whole-command rule's question."""
    i = _skip(s.words)
    return i < len(s.words) and _inert(s.words[i:])


# backlog #1022: the git subcommands whose words are DATA to git (a message, a path): they run no program the command
# names, and a git alias never shadows a builtin subcommand. Only `-C <literal>` may precede one (`-c`, `--git-dir`,
# `--exec-path` change what git runs). An editor would run the configured program ON the data (`GIT_EDITOR=sh` reads
# the message as a script), so `commit` must name its message (-m/-F/--message/--file) and no editor option may
# appear. Options are read against a CLOSED list, each long option matched EXACTLY (git accepts an abbreviation:
# `--edi` is `--edit`), the way `_git_read` reads its own; an unlisted option, a short letter not listed, or any word
# that is not a literal (`$X` may spell `-e`) is no proof. After `--` every word is a pathspec.
# BOUND: a hook git runs, and a configured program, are the BOUND's "made by a git hook" (see `_git_read`).
_GIT_DATA = {
    # sub: (long flags, long options taking a value, short flags, short options taking a value)
    "commit": (("--all", "--quiet", "--amend", "--no-edit", "--signoff", "--no-verify", "--allow-empty", "--only",
                "--include"), ("--message", "--file", "--author", "--date"), "aqsnoi", "mF"),
    "add": (("--all", "--update", "--verbose", "--dry-run", "--force", "--intent-to-add"), (), "AuvnfN", ""),
}
_GIT_MESSAGE = ("--message", "--file", "m", "F")


def _git_data(ws: list) -> bool:
    """backlog #1022: `git [-C <dir>] commit|add …` whose words are data to git (see `_GIT_DATA`). A heredoc body bash
    expands is `_open_body`'s to count."""
    if not ws or ws[0].lit != "git":
        return False
    i = 1
    while i < len(ws) and ws[i].lit == "-C":
        if i + 1 >= len(ws) or ws[i + 1].lit is None:
            return False
        i += 2
    if i >= len(ws) or ws[i].lit not in _GIT_DATA:
        return False
    flags, valued, short, short_valued = _GIT_DATA[ws[i].lit]
    named, ended, k, end = False, False, i + 1, len(ws)
    while k < len(ws):
        a = ws[k].lit
        k += 1
        if a is None:
            return False                                          # `$X` may spell `-e`
        if ended or a == "-" or not a.startswith("-"):
            continue                                              # an operand: a pathspec
        if a == "--":
            ended, end = True, k - 1
        elif a.startswith("--"):
            name = a.split("=", 1)[0]
            if name in valued:
                if "=" not in a:
                    if k >= len(ws) or ws[k].lit is None:
                        return False
                    k += 1                                        # its value, even one spelled like an option
                named = named or name in _GIT_MESSAGE
            elif name not in flags or "=" in a:
                return False
        else:
            for j, c in enumerate(a[1:], 1):
                if c in short_valued:
                    if j == len(a) - 1:
                        if k >= len(ws) or ws[k].lit is None:
                            return False
                        k += 1
                    named = named or c in _GIT_MESSAGE
                    break                                         # the rest of the word is its value
                if c not in short:
                    return False
    if not all(w.safe for w in ws[:end]):
        return False                                              # bash may expand one into an option: `{-e,-q}`
    return ws[i].lit == "add" or named


# backlog #1022 r1: a file WRITE is data only by an ALLOW-list (the deny-list of runnable places it replaced failed
# open: a symlink, a gitconfig `core.fsmonitor`, package.json, a Makefile, CLAUDE.md). The target's REAL path
# (`os.path.realpath`: every existing component resolved, symlinks included) lies under a scratch root read at call
# time, with no dot-directory below the root (`.git`, `.claude`, `.vscode` inside a temp checkout), is one plain file
# (a hard link is one more name for another file), its name ends in a plain-text suffix no tool obeys (SEC-2: not .md
# or .json, whose obeyed names — CLAUDE.md, SKILL.md, hooks.json, plugin.json — are an open list), and no directory
# strictly below the root on its way holds a `_PROJECT_MARK` (a checkout, package or plugin living in /tmp). Anything
# else, including a path that cannot be resolved, counts.
_SCRATCH_SUFFIX = (".txt", ".log", ".out", ".diff", ".patch", ".csv")
_PROJECT_MARK = (".git", "package.json", ".claude-plugin")
_DIRS_CAP = 64                                                    # SEC-1: more reachable directories than this counts


def _scratch_roots() -> list:
    """$TMPDIR, ~/.claude-tmp, /tmp and /private/tmp, each by its real path; a root that is not absolute or resolves to
    `/` is dropped (it would admit everything)."""
    home = os.environ.get("HOME") or ""
    out = []
    for r in (os.environ.get("TMPDIR") or "", home + "/.claude-tmp" if home.startswith("/") else "", "/tmp",
              "/private/tmp"):
        if r.startswith("/"):
            real = os.path.realpath(r)
            if real != "/":
                out.append(real)
    return out


def _scratch_file(w: Optional[_Word], dirs: set) -> bool:
    """backlog #1022 r1: the write target `w` (None: no literal) is a scratch document under EVERY directory in `dirs`
    (each one the command may stand in; None is an unknown one, which makes a relative target count). A leading `~` is
    the home directory only when it is unquoted (backlog #1028): `> '~'/x` is relative, under a directory named `~`
    (`>& '~'/x` is the home directory again in bash 3.2, and `_flush` makes that command bad). An
    existing target must be a regular file with one link and no execute bit (r2); a later command running the file is
    outside this one-command reader (the bound in the reader's header comment)."""
    if w is None or w.lit is None:
        return False
    t = w.lit
    if w.tilde:                                                   # backlog #1028: `safe` leaves only `~` and `~/…`
        home = os.environ.get("HOME") or ""
        if not home.startswith("/"):
            return False
        paths = [home + t[1:]]
    elif t.startswith("/"):
        paths = [t]
    elif None in dirs:
        return False
    else:
        paths = [os.path.join(d, t) for d in dirs]
    roots = _scratch_roots()
    for p in paths:
        try:
            real = os.path.realpath(p)
        except (OSError, ValueError):
            return False                                          # unresolvable: counts
        if real == "/dev/null":
            continue
        root = max((r for r in roots if real.startswith(r + "/")), key=len, default=None)   # the nearest root:
        if root is None:                                          # `~/.claude-tmp` may lie inside $TMPDIR (a test's HOME)
            return False
        below = real[len(root) + 1:].split("/")
        if any(part.startswith(".") for part in below):
            return False
        if not below[-1].casefold().endswith(_SCRATCH_SUFFIX):
            return False
        for j in range(1, len(below)):                            # SEC-2: each directory strictly below the root
            d = os.path.join(root, *below[:j])
            if any(os.path.lexists(os.path.join(d, m)) for m in _PROJECT_MARK):
                return False
        try:
            st = os.lstat(real)
        except FileNotFoundError:
            continue                                              # a new file: nothing else shares its name
        except OSError:
            return False
        if not stat.S_ISREG(st.st_mode) or st.st_nlink > 1:
            return False
        if st.st_mode & 0o111:                                    # r2 (R2-1): `>` keeps the mode; an executable
            return False                                          # target is a program a later command may run
    return True


def _writes_reach_nothing(every: list, cwd: Optional[str]) -> bool:
    """backlog #1022 r1: every segment's write target is a `_scratch_file`, read under EVERY directory the command may
    stand in (`cwd`, and each `cd` any segment makes from ANY directory reachable before it, `_next_cwd` — SEC-1: a
    `cd` after `;` may fail and leave bash where it was; past `_DIRS_CAP` directories it counts); every segment that writes nothing is
    empty, `_inert`, a `_gh_reads` or a `_local_only` after its `_SHELL_WORDS` (no `ln`, `mv`, `cp`, `tee`, `chmod`, git, wrapper or assignment can
    reshape what the write reaches); and no loop leads any segment (a loop runs the segments before the write again
    AFTER it). The writer itself is `_rule_holds`'s to read (inert or `_git_data`)."""
    dirs = {cwd}
    for s in every:
        dirs |= {_next_cwd(s, d) for d in dirs}                   # the old members stay: the cd may have failed
        if len(dirs) > _DIRS_CAP:
            return False
    for s in every:
        for t in s.targets:
            if not _scratch_file(t, dirs):
                return False
    for s in every:
        k = 0
        while k < len(s.words) and (s.words[k].lit in _SHELL_WORDS or s.words[k].lit in _LOOPS):
            if s.words[k].lit in _LOOPS:
                return False
            k += 1
        if not s.writes and k < len(s.words) and not (_inert(s.words[k:]) or _gh_reads(s.words[k:])
                                                      or _local_only(s.words[k:])):
            return False
    return True


def _gh_reads(ws: list) -> bool:
    """backlog #948: a proven `gh` that changes nothing a later program reads: `gh pr merge` moves the branch."""
    return _proof_a(ws) and not any(w.lit == "merge" for w in ws)


def _rule_holds(s: _Seg, writes_ok: bool = False) -> bool:
    """The whole-command rule for one segment: it is a proof shape, a trigger-free inert one, an inert one whose
    words are data (backlog #845) or a `_git_data` one (backlog #1022), and it holds no environment, no unquoted
    parenthesis and no command word that is an expansion; and no file write unless `writes_ok` (nothing after the
    write runs a program: `_writes_reach_nothing`) and the writer is inert or `_git_data` (backlog #1022). A heredoc
    body bash expands is not asked here: `_open_body`."""
    if s.paren:
        return False
    ws = s.words
    k = 0
    while k < len(ws) and ws[k].lit in _SHELL_WORDS:
        k += 1
    j = k
    while j < len(ws) and _assign(ws[j]):
        j += 1
    if j == len(ws):
        return (not has_trigger(s.text)                           # NAME=value words alone (last: `_assigns_ahead`)
                and all(_name_safe(w.head.split("=", 1)[0], False) for w in ws[k:]))
    if j > k or ws[j].lit == "env":
        return False                                              # an environment before a command
    i = _skip(ws)
    if i >= len(ws) or ws[i].lit is None:
        return False                                              # the command word is an expansion
    if s.writes:                                                  # backlog #1022: only a data writer, reaching nothing
        if not (writes_ok and (_inert(ws[i:]) or _git_data(ws[i:]) or _gh_reads(ws[i:]))):
            return False
        if _gh_reads(ws[i:]):
            return True
    elif _proof_a(ws[i:]) or _proof_d(ws[i:]):
        return True
    if _git_data(ws[i:]):
        return True                                               # backlog #1022: its words are data to git
    return not has_trigger(s.text) and (_inert(ws[i:]) or _git_read(ws[i:])) or _data(s)


# backlog #845 r1 fold: the `git` READS a command may hold beside a proof (`git log --oneline -3; gh pr view 7`). A
# program the command runs BEFORE a proof can rewrite what the proof runs (`ln -sf /bin/bash ~/bin/grep; grep -c
# '…'`, a script written then run: r1, R1-CX-B1), so a segment beside a proof must be one that writes no file a later
# segment can run and runs no program the command names. These subcommands write nothing outside `.git` (fetch: its
# refs and objects; status: the index), and only with these options: each matched EXACTLY, because git accepts an
# abbreviated long option (`--out=` is `--output=`), so `--output`, `--ext-diff`, `--upload-pack` and every option
# not listed are refused. No global option at all (`-c`, `-C`, `--exec-path`, `--git-dir`). An opaque program
# (`python3 scripts/check-docs.py`) has no such bound, so beside a proof it still counts.
# BOUND (r2, R2-CX-B1): "runs no program" means no program THE COMMAND names. A program the REPOSITORY'S
# CONFIGURATION names (`core.fsmonitor`, a diff or textconv driver, a hook) or one an EARLIER command planted on PATH
# runs anyway, and a gate that reads one command's text cannot see it. That was already so at base 2734ac8d: a plain
# `git status` holds no trigger (`has_trigger` False) and classifies [] (case "backlog #845 r2 bound"), and runs the
# same configured program, so pairing a git read with a proof gives the command no capability it lacked.
_GIT_LOG = ("--oneline", "--graph", "--decorate", "--stat", "--shortstat", "--name-only", "--name-status", "--all",
            "--no-color", "--reverse", "--first-parent", "--no-merges", "--format", "--pretty", "--max-count",
            "--since", "--until", "--author", "-n", "-p", "--patch")
_GIT_READS = {
    "log": _GIT_LOG,
    "show": _GIT_LOG,
    "diff": ("--stat", "--shortstat", "--name-only", "--name-status", "--no-color", "--cached", "--staged", "-p"),
    "status": ("-s", "--short", "-b", "--branch", "-sb", "--porcelain"),
    "rev-parse": ("--abbrev-ref", "--short", "--show-toplevel", "--verify", "-q", "--quiet"),
    "fetch": ("--prune", "-p", "--quiet", "-q", "--tags"),
}
_GIT_COUNT = re.compile(r"-n?\d+")
# a fetch operand is a remote or branch NAME: no `:` (a refspec that writes a local ref, `ext::`, a URL)
_GIT_FETCH_ARG = re.compile(r"[A-Za-z0-9._/][A-Za-z0-9._/-]*")


def _git_read(ws: list) -> bool:
    """backlog #845 r1 fold: `git <read>` with only its listed options and literal operands (see `_GIT_READS`)."""
    if len(ws) < 2 or ws[0].lit != "git" or ws[1].lit not in _GIT_READS:
        return False
    sub, allowed, ended = ws[1].lit, _GIT_READS[ws[1].lit], False
    for w in ws[2:]:
        a = w.lit
        if a is None or not w.safe:
            return False                                          # an expansion may spell any option
        if not ended and a == "--":
            ended = True
        elif not ended and a.startswith("-"):
            if a.split("=", 1)[0] not in allowed and not (sub in ("log", "show") and _GIT_COUNT.fullmatch(a)):
                return False
        elif sub == "fetch" and not _GIT_FETCH_ARG.fullmatch(a):
            return False
    return True


# backlog #948: a variable of the command's own: one letter, or two or three small ones, and at most one digit. No program
# and no shell reads a setting under such a name (zsh's `path` has four letters), so setting it changes nothing that runs
# later. A longer name (PATH, TZ, GH_PAGER, `path`) is not told apart from a setting.
_LOCAL = re.compile(r"(?:[A-Za-z]|[a-z]{2,3})[0-9]?")


def _local_only(ws: list) -> bool:
    """NAME=value words alone, each name a `_LOCAL` one."""
    return bool(ws) and all(_assign(w) and _LOCAL.fullmatch(w.head.split("=", 1)[0]) for w in ws)


_PLAIN_VALUE = re.compile(r"[A-Za-z0-9._/@%+:,-]+")
_KNOWN_NAMES = 64             # `_known` looks at no more leading assignments: each costs it two passes over the text
_KNOWN_GROWTH = 1_000_000     # and takes no value that, put in place of every `$`, would add more characters than this


def _known(segs: list, command: str) -> dict:
    """backlog #948: {name: value} for the variables whose value the command itself spells, so `S=/tmp/x; cat > $S/n.txt`
    names a file. Only a plain literal, in an assignment that surely ran before the rest: the assignments that lead the
    command, each ended by `;`, a newline or `&&`; a `cd` may stand between them, but one ended by `&&` may fail, so
    nothing after it is known. And only a name every other place in the command merely READS, as `$NAME` or `${NAME}`:
    a second assignment, a `for NAME`, a `${NAME:=x}` or the bare letters anywhere else leave it unknown. A name past
    the first `_KNOWN_NAMES`, each counted whether it became known or not, is unknown, and so is a value that breaks
    `_KNOWN_GROWTH`: both keep a long command short to read. What unknown does depends on its place: a write to a file
    named by an unknown variable counts, and an unknown variable as an operand of a read does not."""
    known, looked, uses = {}, 0, command.count("$")
    text = re.sub(r"[\\'\"]", "", command.replace(_CONT, ""))
    for s in segs:
        if s.sep not in (";", "&&") or s.paren or s.subs or s.redirs or not s.words:
            break
        if s.words[0].lit == "cd" and s.sep == ";":
            continue
        if not _local_only(s.words):
            break
        for w in s.words:
            if looked == _KNOWN_NAMES:
                return known
            looked += 1
            name, value = w.head.split("=", 1)
            if len(value) * uses > _KNOWN_GROWTH:
                continue
            others = re.sub(r"\$(?:%s(?![A-Za-z0-9_])|\{%s\})" % (name, name), "", text)
            once = len(re.findall(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % name, others)) == 1
            if w.safe and once and _PLAIN_VALUE.fullmatch(value):
                known[name] = value
    return known


def _assigns_ahead(segs: list, strict: bool = False) -> bool:
    """backlog #845 r1 fold (R1-CL-L1): a segment of NAME=value words alone that some later segment of its own list
    follows (`PATH=/tmp/evil; grep -c '…' f`, `BASH_ENV=…;`, `GH_PAGER=sh;`): an assignment to a name the shell
    already exports reaches every later program, so no proof after it holds. Last in its list (`PR=$(gh pr view 7)`,
    one inside a substitution) it reaches nothing the command runs. A `_LOCAL` name reaches nothing either (backlog
    #948), unless `strict`."""
    for lst in [segs] + [sub for s in _walk(segs) for sub in s.subs]:
        for s in lst[:-1]:
            k = 0
            while k < len(s.words) and s.words[k].lit in _SHELL_WORDS:
                k += 1
            if k < len(s.words) and all(_assign(w) for w in s.words[k:]) and (strict or not _local_only(s.words[k:])):
                return True
    return False


_BETWEEN_CHARS = " \t\n;&|"
_BETWEEN = re.compile("[" + _BETWEEN_CHARS + "]*")


def _all_in_segments(text: str, segs: list) -> bool:
    """backlog #948: whether the segments hold all of the text but blanks and separators. Then a trigger no segment
    holds is made of words of two of them (`git fetch; grep push f`), and the whole-command rule has read each. The
    segments stand in the text's own order, so one pass reads it."""
    at = _BETWEEN.match(text).end()
    for s in segs:
        own = s.text.strip(_BETWEEN_CHARS)
        if not text.startswith(own, at):
            return False
        at = _BETWEEN.match(text, at + len(own)).end()
    return at == len(text)


def _new_948(s: _Seg) -> bool:
    """Whether a segment is let through only by backlog #948's wider rules. Beside an interpreter's body that spells a
    start they do not hold: that body may make the start, and nobody read it."""
    ws = s.words[_skip(s.words):]
    if not ws:
        return False
    if ws[0].lit == "gh":
        return any(w.lit is None or w.lit.startswith(("-X", "--method")) for w in ws)
    return ws[0].lit in _INERT_MORE + ("sort", "uniq", "sed")


def _proven(s: _Seg) -> bool:
    """Proof (a), (d) or backlog #845's data proof for a triggered segment that step 4 did not read as a start."""
    if _data(s):
        return True
    i = _skip(s.words)
    ws = s.words[i:]
    return i < len(s.words) and (_proof_a(ws) or _proof_d(ws) or _git_data(ws))


# Round-1 fold: what may stand BEFORE a push that keeps its own-run exception (a closed list; everything else ends it).
_CD_KEEPS = ("command", "time", "{")    # r3 fold: the words before `cd` that keep it in this shell (measured, bash)
_MOVERS = ("pushd", "popd", "builtin", "source", ".", "eval", "exec")
_LOOPS = ("for", "while", "until", "select")
_SAFE_BEFORE = _INERT + ("printf", "test", "[", ":")
_SAFE_GIT = ("add", "status", "log", "diff", "show", "rev-parse", "push")


def _env_clean(s: _Seg) -> bool:
    """No environment or file change rides on this segment: no `env`, no assignment but the override, no
    substitution, no file write (a redirect runs before git reads its config), no parenthesis."""
    if s.paren or s.writes or s.subs:
        return False
    i = _skip(s.words)
    return not any(w.lit == "env" or (_assign(w) and not w.head.startswith(OVERRIDE + "=")) for w in s.words[:i])


def _keeps_exact(s: _Seg) -> bool:
    """A segment BEFORE a push that cannot change what the push resolves (R1-CL-B4, R1-CX-B1 inverted): environment
    clean, and its command word a literal from a closed list: an inert word, `cd`, or `git add|status|log|diff|show|
    rev-parse|push`. A checkout, a commit (a new tip), `git config`, pushd or anything unlisted ends the exception."""
    if not _env_clean(s):
        return False
    i = _skip(s.words)
    if i >= len(s.words):
        return True
    w, rest = s.words[i].lit, s.words[i + 1:]
    if w == "git":
        return bool(rest) and rest[0].lit in _SAFE_GIT
    return w in _SAFE_BEFORE


def _starts(segs: list, cwd: Optional[str], ctx: _Ctx, resolve: bool, rule: bool) -> tuple:
    """(starts, triggered): the `Start`s of these segments and their substitution bodies, in order, and whether any
    segment at any depth held a trigger. `exact` holds while every segment before is `_keeps_exact`."""
    out, triggered, exact, moved, chain = [], False, ctx.exact, False, True
    for s in segs:
        trig = has_trigger(s.text)
        triggered |= trig
        here = ctx._replace(exact=exact and _env_clean(s))
        got = _read(s, cwd, here, resolve) if trig and not s.paren else None
        if got is None and trig and not (rule and _proven(s)):
            got = [_unread()]                                     # step 6
        if got and _seg_override(s):
            got = [x._replace(override=True) for x in got]        # r2 fold (R2-CX-B4): this segment's own starts only
        out += got or []
        for sub in s.subs:
            sub_out, sub_trig = _starts(sub, None, ctx, False, rule)
            triggered |= sub_trig
            out += [Start(x.kind, None, None, True, frozenset()) for x in sub_out]
        cwd = _next_cwd(s, cwd)
        moved = moved or _cd(s)
        chain = chain and s.sep == "&&"     # r3 fold (R3-CL-B2): every separator from the start of the line
        if moved and not chain:
            cwd = None             # a cd after `|` or `||` may not run here; a failed one does not stop `;`, `||`, `&`
        exact = exact and _keeps_exact(s)
    return out, triggered


def _cd(s: _Seg) -> bool:
    """The segment's command word is `cd`."""
    i = _skip(s.words)
    return i < len(s.words) and s.words[i].lit == "cd"


def _next_cwd(s: _Seg, cwd: Optional[str]) -> Optional[str]:
    """The directory after a segment: a `cd <dir>` (after the plain leading words) moves it; a subshell, an
    expansion as the command word, pushd, popd, `builtin` and the other movers make it unknown (R1-CL-B4)."""
    if s.paren:
        return None
    ws = s.words
    i = _skip(ws)
    if i >= len(ws):
        return cwd
    if ws[i].lit is None or ws[i].lit in _MOVERS:
        return None
    if ws[i].lit != "cd":
        return cwd
    if any(w.lit not in _CD_KEEPS for w in ws[:i]):
        return None                                               # r3 fold: `!` or a program runs the cd elsewhere
    args = ws[i + 1:]
    if len(args) != 1 or args[0].lit is None or not args[0].safe or cwd is None:
        return None                                               # backlog #1022: `./.gi{t..t}` names another dir
    a = args[0].lit
    if not (a.startswith(("/", "./", "../")) or a in (".", "..")):
        return None                                               # r3 fold (R3-CL-M1): bash may read CDPATH
    return os.path.normpath(os.path.join(cwd, a))


def classify(command: str, cwd: Optional[str], prs: list, runs: list, run: Run, *,
             ci_yml: Optional[Path] = None, resolve: bool = True, home: Optional["Home"] = None,
             start: Optional[str] = None) -> list:
    """The `Start`s one command makes (§5.1, plan Task 3). A command whose text spells no start returns [] before
    anything is parsed or run; text that spells one counts unless it is proven to start nothing. The start of a heredoc
    body bash expands (`_open_body`) comes FIRST: it holds no reservation, so it never refuses the starts beside it.
    `resolve=False` (Task 5, the hook's `starts` step) reads the starts by KIND only: no `git` and no `gh` call.
    `home` (Task 5 r1 fold) drops each start outside it; `start` is where `gh` runs (default cwd).
    A command answered only `unread` is read once more with its `_known` variables as their values (backlog #948), and
    that reading counts only when it finds nothing at all. Never one the parser could not read: in `cat <<$S` bash
    takes `$S` itself as the delimiter, not its value."""
    if not has_trigger(command):
        return []
    parsed = _parse(command)
    ctx = _Ctx(prs, runs, run, ci_yml, True, cwd if start is None else start, home)
    got = _classified(command, parsed, cwd, ctx, resolve)
    if got and all(s.kind == "unread" for s in got) and not parsed[1]:
        known = _known(parsed[0], command)
        if known and not _classified(command, _parse(command, 0, known), cwd, ctx, False):
            return []
    return got


def _classified(command: str, parsed: tuple, cwd: Optional[str], ctx: _Ctx, resolve: bool) -> list:
    """`classify`'s answer for one parse of the command."""
    segs, bad, skipped = parsed
    if bad:
        return [_unread()]
    every = list(_walk(segs))
    ctx = ctx._replace(exact=not any(s.words and s.words[0].lit in _LOOPS for s in every))
    ahead = _assigns_ahead(segs)                                  # backlog #845 r1 fold (R1-CL-L1)
    writes_ok = _writes_reach_nothing(every, cwd)                 # backlog #1022: a data write nothing later runs
    rule = not ahead and all(_rule_holds(s, writes_ok) for s in every)
    out, triggered = _starts(segs, cwd, ctx, resolve, rule)
    if not triggered:
        rest = command
        for body in skipped:
            rest = rest.replace(body, "", 1)
        if has_trigger(rest) and not (rule and _all_in_segments(rest, segs)):
            return [_unread()]                                    # a trigger no segment holds (a comment)
    if any(has_trigger(b) for b in skipped) and (
            _assigns_ahead(segs, strict=True) or any(map(_new_948, every)) or not all(
            _rule_holds(s, writes_ok) or (s.words[:1] and s.words[0].lit in _INTERPRETERS and not s.writes) for s in every)):
        out.append(_unread())                                     # R1-CL-M1: an unread body reaches a shell
    return _open_body(segs) + out


def pull_request_branches(text: str) -> Optional[list]:
    """The bases `ci.yml`'s `pull_request: branches:` filter lists, or None when every base starts a run: no
    filter, or one the closed-line reader cannot read (an unread line, `branches-ignore`, a glob, two filters)."""
    events, unread = _on_events(text)
    if unread:
        return None
    found = None
    for name, kids in events:
        if not kids or name != "pull_request":
            continue
        depth = kids[0][0]
        for ind, m, body in kids:
            if ind != depth:
                continue
            if m.group("key") == "branches-ignore":
                return None
            if m.group("key") == "branches":
                lm = re.fullmatch(r"branches:\s*\[(.*)\]", body)
                if found is not None or not lm:
                    return None
                items = [x.strip().strip("'\"") for x in lm.group(1).split(",")]
                if any(not x or any(c in x for c in "*?[]!") for x in items):
                    return None
                found = items
    return found


# --- the reservation (Task 4) -----------------------------------------------------------------------------
#
# `<git common dir>/concurrency/` (P3) holds `lock` and `ci-reservations.json`. Every read and write of the file is
# made while `flock(LOCK_EX | LOCK_NB)` is held on `lock`, retried until LOCK_DEADLINE_S (P14). The decision reads
# GitHub UNDER the lock (round-1 X6). The starts of one command are decided in order, each admitted start that writes
# a reservation counting as a provisional one for the later starts (round-3 C3); one refusal refuses the command and
# nothing is written (P16). `pr-ready` (P6) and `unread` (P19) starts write none.

RESERVATIONS = "ci-reservations.json"
REPAIR = "python3 scripts/ci-capacity.py --repair"
_NO_RESERVATION = ("pr-ready", "unread")
_RES_KEYS = Reservation._fields


def common_dir(cwd: str, run: Run) -> str:
    """The absolute git common directory of cwd (shared by every linked worktree of one clone)."""
    rc, out, err = run(["git", "-C", cwd, "rev-parse", "--path-format=absolute", "--git-common-dir"])
    if rc != 0 or not out.strip():
        raise CannotRun(f"`git rev-parse --git-common-dir` failed in the working directory: "
                        f"{' '.join(str(err).split())[:200]}")
    return out.strip()


def _locked(common: str, body: Callable, deadline: Optional[float] = None) -> object:
    """body(directory) while the flock on `<common>/concurrency/lock` is held; CannotRun naming the lock file when it
    is not taken within `deadline` seconds (default LOCK_DEADLINE_S; the post hook passes a shorter one, r2 fold
    R2-L1)."""
    d = Path(common) / "concurrency"
    lock = d / "lock"
    try:                                                          # r1 fold (R1-CX-B1): a file or directory in the way
        d.mkdir(parents=True, exist_ok=True)
        fd = os.open(lock, os.O_RDWR | os.O_CREAT, 0o644)
    except OSError as exc:
        raise CannotRun(f"the lock {lock} cannot be opened: {exc}") from None
    try:
        wait = LOCK_DEADLINE_S if deadline is None else deadline
        end = time.monotonic() + wait
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError as exc:
                if exc.errno not in (errno.EWOULDBLOCK, errno.EAGAIN):
                    raise CannotRun(f"the lock {lock} cannot be taken: {exc}") from None
                if time.monotonic() >= end:
                    raise CannotRun(f"the lock {lock} was not taken within {wait}s "
                                    "(another ci-capacity call holds it)") from None
                time.sleep(0.05)
        return body(d)
    finally:
        os.close(fd)                                              # closing the descriptor releases the flock


def _corrupt(path: Path, why: str) -> str:
    return f"the reservation file {path} is corrupt ({why}); it is never overwritten: run {REPAIR}"


def _load(path: Path) -> list:
    """The reservations in the file; an absent file is none. Anything unreadable is CannotRun (P13)."""
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return []
    except OSError as exc:
        raise CannotRun(f"the reservation file {path} cannot be read: {exc}") from None
    try:
        doc = json.loads(raw)
    except ValueError:
        raise CannotRun(_corrupt(path, "not JSON")) from None
    except RecursionError:                                        # r1 fold (R1-CL-B1): nesting too deep to read
        raise CannotRun(_corrupt(path, "nested too deeply")) from None
    if not isinstance(doc, list):
        raise CannotRun(_corrupt(path, "not a list"))
    out = []
    for d in doc:
        if not isinstance(d, dict) or set(d) != set(_RES_KEYS) or not _res_ok(d):
            raise CannotRun(_corrupt(path, "a record of the wrong shape"))
        out.append(Reservation(d["id"], d["holder"], d["kind"], d["branch"], d["sha"], d["run_id"],
                               frozenset(d["seen"]), d["tool_use_id"], float(d["at"])))
    return out


def _int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _res_ok(d: dict) -> bool:
    opt = (lambda v: v is None or isinstance(v, str))
    return (isinstance(d["id"], str) and isinstance(d["holder"], str) and isinstance(d["kind"], str)
            and opt(d["branch"]) and opt(d["sha"]) and opt(d["tool_use_id"])
            and (d["run_id"] is None or _int(d["run_id"]))
            and isinstance(d["seen"], list) and all(_int(x) for x in d["seen"])
            and _finite(d["at"]))


def _finite(v) -> bool:
    """r1 fold (R1-CL-B1): a time is a finite number; NaN, Infinity and an int too large for a float are corrupt."""
    if not (_int(v) or isinstance(v, float)):
        return False
    try:
        return math.isfinite(float(v))
    except OverflowError:
        return False


def _save(path: Path, held: list) -> None:
    """Atomic: a temporary file beside it, then a rename."""
    rows = [dict(r._asdict(), seen=sorted(r.seen)) for r in held]
    tmp = path.with_name(path.name + f".tmp-{os.getpid()}")
    try:                                                          # r1 fold (R1-CX-B1): a failed save is CANNOT RUN
        tmp.write_text(json.dumps(rows, indent=1) + "\n")
        os.replace(tmp, path)
    except OSError as exc:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise CannotRun(f"the reservation file {path} cannot be written: {exc}") from None


def with_reservation(common_dir: str, now: float, fn: Callable, after: Optional[Callable] = None) -> object:
    """Under the lock: fn(held), held being the reservations not yet expired at `now`, returns (result, new); `new`
    (a list) replaces the file, None writes nothing. Task 11: `after(directory)`, when given, runs next under the SAME
    lock, once the reservations are saved."""
    def body(d):
        path = d / RESERVATIONS
        held = [r for r in _load(path) if not _ended(r, (), now)]
        result, new = fn(held)
        if new is not None:
            _save(path, new)
        if after is not None:
            after(d)
        return result
    return _locked(common_dir, body)


def is_own_run(r: Reservation, run: WorkflowRun) -> bool:
    """Task 4's identification rule: whether `run` is the run the reservation `r` was made for."""
    if r.run_id is not None:
        return run.id == r.run_id and run.status != "completed"
    if r.branch is None:
        return False                                              # land and doubt: release, --bind or expiry only
    fresh = run.created >= r.at - CLOCK_SKEW_S
    if r.sha is not None:
        return run.sha == r.sha and run.branch == r.branch and run.id not in r.seen and fresh
    return run.branch == r.branch and run.id not in r.seen and fresh


def _ended(r: Reservation, heavy, now: float) -> bool:
    if now - r.at >= RESERVATION_TTL_S:
        return True
    return any(is_own_run(r, x) for x in heavy)


def _age(r: Reservation, now: float) -> str:
    """r1 fold (R1-CL-L3): a reservation dated in the future (a clock stepped back) still counts, fail-safe, until
    its own run, a release or `now` passes `at + 600`; its age is printed signed, never as 0s."""
    age = int(now - r.at)
    return f"{age}s old" if age >= 0 else f"dated {-age}s in the future"


def _refusal(start: Start, runs: list, held: list, limit: int, now: float, prs=()) -> list:
    """D2: ONE line naming each heavy run in flight (its pull request, or its branch when it has none) and each
    reservation held (its holder, age and the `--release` command), then the override. Every name is shaped."""
    shape = _shape()
    flying = heavy_in_flight(runs)
    named = []
    for r in flying:
        pr = next((x for x in prs if x.branch == r.branch), None)
        who = (f"PR #{int(pr.number)} ({shape(r.branch, 'branch')})" if pr is not None
               else f"branch {shape(r.branch, 'branch')}")
        named.append(f"{who}, run {r.id}, {int(now - r.created)}s old")
    named += [f"reservation {shape(r.id, 'id')} held by {shape(r.holder, 'holder', free=True)} "
              f"({shape(r.kind, 'kind')}), {_age(r, now)}: release it with "
              f"python3 scripts/ci-capacity.py --release {shape(r.id, 'id')}" for r in held]
    return [f"CI capacity: REFUSED — {len(flying) + len(held)} of {limit} heavy runs in flight: {'; '.join(named)}. "
            f"This command would start another (a {shape(start.kind, 'kind')} start). Merge or wait for that run, "
            f"or prefix {OVERRIDE}=1 to start it anyway."]


def _claimed(s: Start, branches: set) -> bool:
    """r1 fold (R1-CL-L5): a push that counts for nothing because its branch has no pull request YET, to a branch a
    live `pr-create` reservation holds: that pull request's run is not visible, so the push counts."""
    return s.kind == "push" and not s.counts and s.branch is not None and s.branch in branches


def _pr_creates(held: list) -> set:
    return {r.branch for r in held if r.kind == "pr-create" and r.branch is not None}


# --- what is printed beside a decision (Task 6): advice, never part of it ------------------------------------

# A light run's row of the table's `not_limited`, by what the run is. Anything else light is printed as not in the
# table. The `what` names are the table's own; `table_drift` already reads two of them by these names.
def _light_kind(r: WorkflowRun) -> Optional[str]:
    if r.workflow == HEAVY_WORKFLOW and r.event == "workflow_dispatch" and r.branch == "master":
        return "the nightly sweep"
    if r.event == "push" and r.branch == "master":
        return "a push to master"
    if r.workflow == "strace-measure":
        return "a strace-measure run"
    return None


def _light_lines(light: list, advice: tuple) -> list:
    """Task 6 row 1: one line per LIGHT run in flight, with its workflow, event and branch and the table's job count
    for it; then gh_light's advice (a list that may be truncated). Every name is shaped."""
    jobs = {d["what"]: d.get("jobs", d.get("jobs_at_once")) for d in load_table(TABLE)["not_limited"]}
    shape = _shape()
    # r1 fold (R1-CL-L4): the table counts a push to master once, across its workflows, so the runs of ONE push (one
    # commit) are one line carrying that count; every other light run is a line of its own.
    groups = {}
    for r in in_flight(light):
        if is_heavy(r):
            continue
        what = _light_kind(r)
        key = (what, r.sha) if what == "a push to master" else ("run", r.id)
        groups.setdefault(key, (what, []))[1].append(r)
    out = []
    for what, rs in groups.values():
        n = jobs.get(what) if what is not None else None
        size = f"{what}, {n} jobs in the table" if n is not None else "not in the table, its jobs not counted"
        flows = " + ".join(shape(x.workflow, 'workflow name', free=True) for x in rs)
        ids = ", ".join(str(int(x.id)) for x in rs)
        out.append(f"CI capacity: light run in flight (not limited) — {flows}, {shape(rs[0].event, 'event')}, "
                   f"{shape(rs[0].branch, 'branch')}, run{'s' if len(rs) > 1 else ''} {ids}: {size}.")
    return out + list(advice)


def _queue_lines(starts: list, runs: list, prs: list, run: Run) -> list:
    """Task 6 rows 3-8, the queue rule: for each admitted start with a branch and a commit, each OTHER open pull
    request whose listed `CI` pull-request runs OF ITS CURRENT HEAD ALL concluded `success` (at least one)
    and whose head conflicts with the start's commit (`git merge-tree --write-tree` exits 1) gets one line: merge it
    first, or this run is voided when it merges. A merge-tree that answers neither 0 nor 1 (an object the local store
    lacks), could not run, or crashed is a NOT RUN line for that pair, never silence, and never costs the other
    pairs their lines. Nothing is fetched."""
    shape = _shape()
    out = []
    for s in starts:
        if s.branch is None or s.sha is None:
            continue
        for p in prs:
            if p.branch == s.branch:
                continue
            try:
                line = _queue_pair(s, p, runs, run, shape)
            except Exception as exc:                             # noqa: BLE001 - r1 fold (R1-CL-L3): this pair only
                line = (f"CI capacity: queue rule NOT RUN for PR #{shape(str(p.number), 'number')} "
                        f"({shape(p.branch, 'branch')}) against {shape(s.branch, 'branch')} — "
                        f"{shape(_crash(exc), 'error', limit=240, free=True)}.")
            if line is not None:
                out.append(line)
    return out


def _queue_pair(s: Start, p: OpenPR, runs: list, run: Run, shape: Callable) -> Optional[str]:
    """The queue rule for one start and one other open pull request: its line, or None."""
    # r1 fold (R1-CL-M1): only a run of the PR's CURRENT head says that head is green; merge-tree tests that head.
    mine = [r for r in runs if r.workflow == HEAVY_WORKFLOW and r.event == "pull_request" and r.branch == p.branch
            and r.sha == p.sha]
    if not mine:
        return None
    # backlog #1031: a re-run keeps its run's createdAt, so which attempt is the newest is not known here. Runs that
    # disagree say nothing: no advice is better than advice that may be wrong.
    if any(r.conclusion != "success" for r in mine):
        return None
    try:
        rc, said = run(["git", "merge-tree", "--write-tree", s.sha, p.sha])[:2]
        why = f"git merge-tree answered {rc} without a merged tree (is its head in the local object store?)"
    except CannotRun as exc:
        rc, said = None, ""
        why = f"git merge-tree could not run: {shape(str(exc), 'error', limit=200, free=True)}"   # r1 fold (R1-CL-L2)
    # A merge that ran prints the tree it wrote first; git ALSO exits 1 when an object is missing (it then
    # prints no tree), so the exit code alone cannot tell a conflict from a lookup that never happened.
    tree = bool(re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", (str(said).split() or [""])[0]))
    name = f"PR #{int(p.number)} ({shape(p.branch, 'branch')})"
    if rc == 1 and tree:
        return (f"CI capacity: queue rule — {name} is green and conflicts with {shape(s.branch, 'branch')}: "
                "merge it first, or this run is voided when it merges.")
    if not (rc == 0 and tree):
        return f"CI capacity: queue rule NOT RUN for {name} against {shape(s.branch, 'branch')} — {why}."
    return None


def _advice(verdict: str, starts: list, runs: list, prs: list, run: Run) -> list:
    """The lines beside a decision (Task 6): the light runs in flight, beside an ADMIT and a REFUSE alike, and the
    queue-rule lines beside an ADMIT only. Advice: it never raises and never changes the verdict; a failure to read
    is one NOT RUN line."""
    try:
        light = _light_lines(*gh_light(run))
    except Exception as exc:                                     # noqa: BLE001 - advice never fails the gate
        light = [f"CI capacity: light runs NOT RUN — {' '.join(str(exc).split())[:200]}."]
    try:
        queue = _queue_lines(starts, runs, prs, run) if verdict == "ADMIT" else []
    except Exception as exc:                                     # noqa: BLE001 - advice never fails the gate
        queue = [f"CI capacity: queue rule NOT RUN — {_crash(exc)}."]
    return light + queue


def _outcome(common: str, now: float, read: Callable, starts_of: Callable, holder: str,
             tool_use_id: Optional[str], override: bool, limit: int, prs: Callable = lambda: [],
             advice: Optional[Callable] = None, skip_ci: Callable = lambda sha: False) -> tuple:
    """(verdict, reservation ids, lines) for the starts of one command, decided under the lock (P16), every time from
    FRESH reads: r2 fold (R2-CX-B1) removed the shortcut that admitted, unread, a push the pre-lock pass had not
    counted when no held `pr-create` named its branch; under the lock a pull request may have appeared for it.
    Task 6: `advice(verdict, starts, runs)` adds its lines AFTER the lock is released, when any start counted."""
    decided, records, notes = [], [], []

    def under_lock(held):
        runs = read()
        heavy = [r for r in runs if is_heavy(r)]
        live = [r for r in held if not _ended(r, heavy, now)]
        claimed = _pr_creates(live)
        starts = [s._replace(counts=True, replaces=frozenset()) if _claimed(s, claimed) else s for s in starts_of(runs)]
        starts = [s for s in starts if s.counts]
        decided[:] = [(starts, runs)]
        seen = frozenset(r.id for r in runs if is_heavy(r))
        provisional, over = [], False
        for s in starts:
            if decide(s, runs, live + provisional, limit) != "ADMIT":
                if not (override or s.override):
                    own = [f"This start carries no {OVERRIDE}=1 of its own: an override applies only to the start it "
                           "prefixes."] if any(x.override for x in starts) else []
                    return ("REFUSE", [], _refusal(s, runs, live + provisional, limit, now, prs()) + own), None
                over = True
            if s.kind not in _NO_RESERVATION:
                provisional.append(Reservation(secrets.token_hex(8), holder, s.kind, s.branch, s.sha, s.run_id,
                                               seen, tool_use_id, now))
        records[:], said = _pending_records(starts, tool_use_id, now, runs, skip_ci)
        notes.extend(said)
        lines = [f"CI capacity: admitted over the limit because {OVERRIDE}=1 was used"] if over else []
        return ("ADMIT", [r.id for r in provisional], lines), (live + provisional if provisional else None)

    def after(d):
        if records:
            try:
                notes.extend(_add_pending(d / PENDING, records, now))
            except CannotRun as exc:                              # never a deny: the push itself is admitted
                ids = ", ".join(str(i) for r in records for i in r["run_ids"])
                notes.append(f"CI capacity: run(s) {ids} will NOT be cancelled after this push (the pending-cancel "
                             f"record was NOT written: {' '.join(str(exc).split())[:200]}); cancel by hand with "
                             "gh run cancel <id> once the push lands.")
    verdict, ids, lines = with_reservation(common, now, under_lock, after)
    lines = lines + notes
    if advice is None or not decided or not decided[0][0]:
        return verdict, ids, lines
    extra = advice(verdict, *decided[0])
    return verdict, ids, lines + extra


def _not_run(exc) -> str:
    return f"ci-capacity: CANNOT RUN — {' '.join(str(exc).split())[:400]}. Treat the capacity gate as NOT RUN."


def reserve_command(command: str, cwd: str, run: Run, now: float, override: bool, holder: str,
                    tool_use_id: Optional[str], limit: Optional[int] = None, *, ci_yml: Optional[Path] = None,
                    home: Optional["Home"] = None, start: Optional[str] = None) -> tuple:
    """The hook path's core (Task 5 wraps it): classify before the lock only to learn whether anything counts, then
    classify again and decide under the lock against a FRESH read of GitHub, runs AND pull requests (round-1 X6;
    r1 fold R1-CL-L5). The local facts (git's answers, the fetch among them) are taken before the lock and served
    from memory under it: no fetch is made while the lock is held (r1 fold R1-CL-L4); a fetch the first pass did not
    make is a FAILED fetch under the lock, which counts. Every failure, of any type, is CannotRun (r1 fold R1-CX-B1).
    r2 fold (R2-CX-B1): the pre-lock pass decides only whether to take the lock. A start it did not count is admitted
    there only when no GitHub read could make it count (no push to a named branch); every other start is re-classified
    under the lock from fresh reads of runs AND pull requests, whatever the reservations name."""
    if not has_trigger(command):
        return "ADMIT", [], []
    try:
        return _reserve(command, cwd, run, now, override, holder, tool_use_id, limit, ci_yml, home, start)
    except CannotRun:
        raise
    except Exception as exc:                                     # noqa: BLE001 - a crash is CANNOT RUN (plan)
        raise CannotRun(_crash(exc)) from exc


def _crash(exc: BaseException) -> str:
    return f"crashed with {type(exc).__name__}: {' '.join(str(exc).split())[:200]}"


def _reserve(command, cwd, run, now, override, holder, tool_use_id, limit, ci_yml, home=None, start=None) -> tuple:
    facts = {}

    def before_lock(argv):
        facts[tuple(argv)] = got = run(argv)
        return got

    def under_lock(argv):
        if tuple(argv) in facts:
            return facts[tuple(argv)]
        if argv[:1] == ["git"] and "fetch" in argv:
            return 1, "", "ci-capacity: no fetch is made under the lock"
        return run(argv)
    prs = gh_prs(run)
    before = gh_runs(run)
    first = classify(command, cwd, prs, before, before_lock, ci_yml=ci_yml, home=home, start=start)
    # r2 fold (R2-CX-B1): the ONLY pre-lock answer trusted is an uncounted start no GitHub read can turn into a
    # counting one: a dispatch (never counts), a rerun of a light run (a run's workflow, event and branch never
    # change). Every uncounted push (no pull request yet, an unlisted base, a conflict) is re-decided under the lock.
    pushes = {s.branch for s in first if s.kind == "push" and not s.counts and s.branch is not None}
    if not any(s.counts for s in first) and not pushes:
        return "ADMIT", [], []
    if limit is None:
        limit = load_table(TABLE)["heavy_runs_in_flight"]["limit"]
    latest = [prs]                                                # the refusal names the FRESH read's pull requests

    def starts_of(runs):
        latest[0] = gh_prs(run)
        return classify(command, cwd, latest[0], runs, under_lock, ci_yml=ci_yml, home=home, start=start)
    return _outcome(common_dir(cwd if start is None else start, run), now, read=lambda: gh_runs(run), starts_of=starts_of,
                    holder=holder, tool_use_id=tool_use_id, override=override, limit=limit, prs=lambda: latest[0],
                    advice=lambda verdict, starts, runs: _advice(verdict, starts, runs, latest[0], run),
                    skip_ci=lambda sha: _skips_ci(cwd, sha, run))


def _opts(argv: list, names: tuple) -> Optional[dict]:
    """`--name value` pairs; None for an unknown word or a missing value."""
    got, i = {}, 0
    while i < len(argv):
        if argv[i] not in names or i + 1 >= len(argv):
            return None
        got[argv[i]] = argv[i + 1]
        i += 2
    return got


def _keep(path: Path, stamp: int) -> Path:
    """r1 fold (R1-CX-M1, R1-CL-L2): the corrupt file moves to the first FREE `corrupt-<epoch>[-n]` name. A hard
    link fails on a name that exists, where a rename would replace it, so no archive is ever overwritten."""
    for n in range(100):
        kept = path.with_name(f"{RESERVATIONS}.corrupt-{stamp}" + (f"-{n}" if n else ""))
        try:
            os.link(path, kept)
        except FileExistsError:
            continue
        except OSError as exc:
            raise CannotRun(f"the reservation file {path} cannot be kept aside for --repair: {exc}") from None
        try:
            os.unlink(path)
        except OSError as exc:
            raise CannotRun(f"the reservation file {path} cannot be removed after keeping it in {kept}: {exc}") \
                from None
        return kept
    raise CannotRun(f"no free name to keep {path} in: {RESERVATIONS}.corrupt-{stamp} and 99 more exist")


def _cannot(exc, mode: str, override: bool, out) -> int:
    """CANNOT RUN: rc 2; under the override an `--ask` is admitted instead, rc 0, writing nothing (P12)."""
    if override and mode == "--ask":
        out(_not_run(exc))
        out(f"ci-capacity: admitted because {OVERRIDE}=1 was used; no reservation was written")
        return 0
    out(_not_run(exc))
    return 2


def parse_args(argv: list) -> Optional[dict]:
    """The grammar of the command modes (`--ask`, `--release`, `--bind`): their options as a dict, or None for a
    usage error. The ONE parser: `_command` reads its argv through it, and `batch-ci.py` checks each argv it builds
    against it (plan Task 7 row 10), so the caller cannot drift from the grammar the gate accepts."""
    mode = argv[0] if argv else None
    if mode == "--ask":
        o = _opts(argv[2:], ("--branch", "--sha", "--holder", "--run-id"))
        if len(argv) < 2 or o is None or ("--run-id" in o and not re.fullmatch(r"[0-9]+", o["--run-id"])):
            return None
        return o
    if mode in ("--release", "--bind"):
        o = _opts(argv[2:], ("--branch", "--sha")) if mode == "--bind" else ({} if len(argv) == 2 else None)
        if len(argv) < 2 or o is None or (mode == "--bind" and set(o) != {"--branch", "--sha"}):
            return None
        return o
    return None


def _command(argv: list, cwd: str, run: Run, now: float, override: bool, out, limit: Optional[int] = None) -> int:
    """--ask, --release, --bind, --repair. 0 ok, 1 refused or failed, 2 CANNOT RUN."""
    mode = argv[0]
    try:
        if mode == "--ask":
            o = parse_args(argv)
            if o is None:
                out("usage: ci-capacity.py --ask <kind> [--branch B] [--sha S] [--holder H] [--run-id N]")
                return 1
            start = Start(argv[1], o.get("--branch"), o.get("--sha"), True, frozenset(),
                          int(o["--run-id"]) if "--run-id" in o else None)
            if limit is None:
                limit = load_table(TABLE)["heavy_runs_in_flight"]["limit"]
            verdict, ids, lines = _outcome(common_dir(cwd, run), now, read=lambda: gh_runs(run),
                                           starts_of=lambda runs: [start],
                                           holder=o.get("--holder") or os.path.basename(cwd), tool_use_id=None,
                                           override=override, limit=limit)
            for line in lines:
                out(line)
            for i in ids:
                out(i)
            return 0 if verdict == "ADMIT" else 1
        if mode in ("--release", "--bind"):
            o = parse_args(argv)
            if o is None:
                out("usage: ci-capacity.py --release <id> | --bind <id> --branch B --sha S")
                return 1
            rid = argv[1]

            def edit(held):
                hit = [r for r in held if r.id == rid]
                if not hit:
                    return False, None
                if mode == "--release":
                    return True, [r for r in held if r.id != rid]
                return True, [r._replace(branch=o["--branch"], sha=o["--sha"]) if r.id == rid else r for r in held]
            if not with_reservation(common_dir(cwd, run), now, edit):
                out(f"ci-capacity {mode}: no live reservation has the id {_shape()(rid, 'id')}")
                return 1
            return 0
        if mode == "--repair":
            def body(d):
                path = d / RESERVATIONS
                try:
                    _load(path)
                except CannotRun:
                    pass
                else:
                    return None, path                             # r1 fold (R1-CL-L1): a readable file is kept
                kept = _keep(path, int(now))
                _save(path, [])
                return kept, path
            kept, path = _locked(common_dir(cwd, run), body)
            if kept is None:
                out(f"ci-capacity --repair: {path} is not corrupt; nothing was changed (release a reservation by id)")
                return 1
            out(f"ci-capacity --repair: {path} now holds no reservation; the old bytes are in {kept}")
            return 0
    except CannotRun as exc:
        return _cannot(exc, mode, override, out)
    except Exception as exc:                                     # noqa: BLE001 - r1 fold (R1-CX-B1): CANNOT RUN too
        return _cannot(_crash(exc), mode, override, out)
    out("usage: ci-capacity.py --status | --self-test | --ask | --release | --bind | --repair")
    return 1


# --- the hook (Task 5): ONE decision, in one place --------------------------------------------------------------

NOT_READ = "the command could not be read"


def _hook_input(text: str) -> tuple:
    """(ok, command, cwd, tool_use_id, tool_name) from the PreToolUse (or PostToolUseFailure) JSON. Text that is not
    the hook's JSON is read as a command equal to its raw text, with ok False (plan Task 5, `answer` step 1), and a space after each
    `\\n` and `\\t`, so the word after one is read as a word."""
    try:
        d = json.loads(text)
        command = d["tool_input"]["command"]
        if not isinstance(command, str):
            raise TypeError("tool_input.command is not a string")
    except Exception:                                            # noqa: BLE001 - any shape that is not the hook's
        return False, re.sub(r"\\[nt]", r"\g<0> ", text), None, None, None

    def text_of(key):
        v = d.get(key)
        return v if isinstance(v, str) and v else None
    return True, command, text_of("cwd"), text_of("tool_use_id"), d.get("tool_name")


def _deny(reason: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}


def _admit(lines: list) -> Optional[dict]:
    """An admit prints its lines on the channel Step 1 measured (P11: additionalContext reaches the model), with NO
    permissionDecision; an admit with no lines prints nothing."""
    if not lines:
        return None
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": "\n".join(lines)}}


def _answer_of(starts: str, outcome: str, override: bool, lines: list, reason: str) -> Optional[dict]:
    """The ONE mapping (plan Task 5, step 5): `starts` none | some | unknown, `outcome` ADMIT | REFUSE | CANNOT, and
    the override, to the answer. No other code writes a deny: 5 of its 18 cells deny, none under the override."""
    if starts == "none":
        return None
    if starts == "unknown":
        outcome, reason = "CANNOT", NOT_READ + (f" ({reason})" if reason else "")
    if outcome == "ADMIT":
        return _admit(lines)
    if outcome == "REFUSE":
        return _admit(lines) if override else _deny(" ".join(lines))
    if override:
        return _admit([f"CI capacity: NOT RUN — {reason}. Treat the count as unknown. Admitted because {OVERRIDE}=1 "
                       "was used; no reservation was written."])
    each = "every `gh` and `git push` command, reads too," if starts == "unknown" else "every start"
    return _deny(f"CI capacity: NOT RUN — {reason}. Treat the count as unknown. Refused; prefix {OVERRIDE}=1 to {each} "
                 "to proceed.")


def _parsed_starts(command: str, ci_yml: Optional[Path], cwd: Optional[str] = None,
                   home: Optional["Home"] = None) -> list:
    """Step 3: the command's starts by KIND, from the parser alone (no `git`, no `gh`: a call is a CannotRun). With a
    `home` (Task 5 r1 fold), a start whose resolved directory or `-R` repository is not home's is no start here."""
    def no_call(argv):
        raise CannotRun(f"the starts step makes no call ({argv[:2]})")
    return classify(command, cwd, [], [], no_call, ci_yml=ci_yml, resolve=False, home=home)


# Task 5 r1 fold (CL-L1): the override is an ASSIGNMENT prefixing the start it applies to (`ALLOW_CI_OVER_CAPACITY=1
# gh pr create`, also after `env`), never the text anywhere in the command (a commit message naming it). It is read
# FIRST, before anything that can fail: from the parsed segments, and, when the text cannot be parsed, from the
# fallback pattern below (the same prefix at a command position, or first in a `"command": "` value of hook JSON that
# could not be read; a quoted `; ALLOW…=1 x` inside a message that also defeats the parser is the bound this accepts).
# An assignment before it is passed over only when its value is plain: in quotes, braces or brackets, or behind a
# backslash, the text of the override may be part of that value. The match runs to the end of the command it prefixes,
# to a JSON escape that may stand for such an end, or to another value given to the variable: the last one counts.
_OVERRIDE_AT = re.compile(r"(?:^|[\n;&|(]|\"command\"\s*:\s*\")[ \t]*(?:[A-Za-z_][A-Za-z0-9_]*=[^\s;&|()'\"\\`{\[]*[ \t]+)*"
                          + OVERRIDE + r"=1[ \t](?:(?!\\[nu]|" + OVERRIDE + r"(?!=1[ \t]))[^\n;&|()`])*")


def _seg_override(s: _Seg) -> bool:
    """`ALLOW_CI_OVER_CAPACITY=1` is a leading assignment of this segment, and the last one of that variable, as in the
    shell. `NAME+=…` is no assignment to `_skip`, so the word it stops at is looked at too."""
    given = [w.lit for w in s.words[:_skip(s.words) + 1] if w.head.startswith((OVERRIDE + "=", OVERRIDE + "+="))]
    return given[-1:] == [OVERRIDE + "=1"]


def _text_override(text: str) -> bool:
    """For text that spells a trigger and cannot be parsed: True when none is left once every command prefixed with the
    override is taken out (`_OVERRIDE_AT`)."""
    return not has_trigger(_OVERRIDE_AT.sub("\n", text))


def _override(command: str) -> bool:
    """True when `ALLOW_CI_OVER_CAPACITY=1` is a leading assignment of EVERY segment that spells a trigger, and there is
    one (the hook's answer when the starts could not be listed; otherwise each start carries its own, r2 fold R2-CX-B4)."""
    try:
        segs, bad, _ = _parse(command)
        if not bad:
            spelled = [s for s in _walk(segs) if has_trigger(s.text)]
            return bool(spelled) and all(_seg_override(s) for s in spelled)
    except Exception:                                            # noqa: BLE001 - a parser crash keeps the fallback
        pass
    return _text_override(command)


# Task 5 Step 6 (security review), r1 fold (CL-B1, CL-B2, CX-B2, CL-L2): the hook runs BEFORE any permission prompt
# and its classifier runs git (`rev-parse`, `fetch`, `merge-tree`). A repository's own .git/config can make git run a
# program, so the gate runs git only in HOME, this hook's own clone, and decides that PER START, on the directory the
# start resolves to (after `cd` and `git -C`) or the repository it names (`gh -R`): a start not positively home is
# `unread` (counted, refused at the limit, no reservation, no call; Phase 6 of repo-trust); a start in home is gated whatever directory the session was in. Placing a directory
# runs no git there: it is home when the nearest ancestor holding a `.git` is one of home's worktrees, compared by
# device and inode after resolving symlinks (so letter case and links name the same directory). Home itself is read
# with the hardened git of `child_env` and GIT_HARDENING.
HOME_GIT_TIMEOUT_S = 10


def _home_git(top: str, *args, timeout: float = HOME_GIT_TIMEOUT_S) -> tuple:
    try:
        r = subprocess.run(hardened(["git", "-C", top, *args]), env=child_env(), capture_output=True, text=True,
                           stdin=subprocess.DEVNULL, timeout=timeout)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        return None, "", str(exc)
    return r.returncode, r.stdout, r.stderr


def _ident(path: str) -> Optional[tuple]:
    try:
        st = os.stat(path)
    except (OSError, ValueError):
        return None
    return st.st_dev, st.st_ino


def _gh_repo_key(value: Optional[str]) -> Optional[str]:
    """The `_repo_key` form of a `gh -R` value: `[HOST/]OWNER/REPO` (host GH_HOST, else github.com) or a URL; None
    for anything else."""
    if not value:
        return None
    if "://" in value:
        return _repo_key(value)
    parts = value.split("/")
    if len(parts) not in (2, 3) or not all(re.fullmatch(r"[A-Za-z0-9._-]+", p) for p in parts):
        return None
    key = "/".join(([os.environ.get("GH_HOST") or "github.com"] if len(parts) == 2 else []) + parts).lower()
    return key[:-4] if key.endswith(".git") else key


def _is_git_dir(p: str) -> bool:
    """`p` is itself a git directory by git's own test (`is_git_directory`): a `HEAD` file plus `objects/` and `refs/`
    directories. Read from the file system only; an unreadable entry reads as absent."""
    head = os.path.join(p, "HEAD")
    return ((os.path.isfile(head) or os.path.islink(head)) and os.path.isdir(os.path.join(p, "objects"))
            and os.path.isdir(os.path.join(p, "refs")))


def _pointer(f: str, base: str, prefix: str = "") -> Optional[str]:
    """The path a git pointer FILE names (a `.git` file's `gitdir: <path>`, or a worktree record's `gitdir` or
    `commondir`), resolved against `base` when relative and through symlinks; None when it cannot be read. Read as git
    reads one: the record ends at its last line break. Only this file is opened; no git runs."""
    try:
        fd = os.open(f, os.O_RDONLY | os.O_NONBLOCK)       # never blocks on a FIFO someone left in its place
        try:
            raw = os.read(fd, 4097) if stat.S_ISREG(os.fstat(fd).st_mode) else b""
        finally:
            os.close(fd)
        text = raw.decode()
    except (OSError, ValueError):
        return None
    text = text.rstrip("\r\n")
    if len(raw) > 4096 or not text.startswith(prefix) or "\n" in text or "\0" in text:
        return None
    text = text[len(prefix):]
    if not text:
        return None
    try:
        return os.path.realpath(os.path.join(base, text))
    except (OSError, ValueError):
        return None


def _home_roots(listing: str, common: str) -> frozenset:
    """The identities of home's worktrees from `git worktree list --porcelain -z` run in home, keeping a listed path
    only when what is NOW there belongs to home (r5 fold R5-CL-B1: a worktree deleted by hand leaves its record, and
    an unrelated repository can later sit at that path). Decided from files only, never by running git there: the
    path's `.git` is home's common directory (the main checkout), or it is a `gitdir:` file naming a record in home's
    `worktrees/` whose own `gitdir` names this path's `.git` back and whose `commondir` resolves (against the record)
    to home's common directory (r6 fold R6-CX-B1: git takes the repository from that file, so a foreign or missing one
    is not home). A record git marks prunable is dropped."""
    common = os.path.realpath(common)
    roots = set()
    for rec in listing.split("\0\0"):
        fields = [f for f in rec.split("\0") if f]
        paths = [f[len("worktree "):] for f in fields if f.startswith("worktree ")]
        if len(paths) != 1:
            continue
        if any(f == "prunable" or f.startswith("prunable ") for f in fields):
            continue                                       # git itself says this record's worktree is gone
        dotgit = os.path.join(paths[0], ".git")
        try:
            if os.path.isdir(dotgit):
                gd = os.path.realpath(dotgit)
            elif os.path.isfile(dotgit):
                gd = _pointer(dotgit, paths[0], "gitdir: ")
            else:
                gd = None
        except (OSError, ValueError):
            gd = None
        if gd is None:
            continue
        if gd == common:                                   # the main checkout: its .git IS home's common directory
            ident = _ident(paths[0])
        elif (os.path.dirname(gd) == os.path.join(common, "worktrees")
              and _pointer(os.path.join(gd, "gitdir"), gd) == os.path.realpath(dotgit)
              and _pointer(os.path.join(gd, "commondir"), gd) == common):
            ident = _ident(paths[0])                       # a linked worktree whose record names it back and home
        else:
            ident = None
        if ident is not None:
            roots.add(ident)
    return frozenset(roots)


class Home:
    """This gate's own clone: `top` (where the hook runs git when the session is elsewhere), the identities of its
    worktrees, the repository its origin names (None when it cannot be read), and `common`, the common directory
    `Home.of` read (Phase 6: the post hook's pending file lives there)."""
    def __init__(self, top: str, roots: frozenset, repo: Optional[str], common: Optional[str] = None):
        self.top, self.roots, self.repo, self.common = top, roots, repo, common

    @classmethod
    def of(cls, top: Optional[str] = None, git_timeout: float = HOME_GIT_TIMEOUT_S) -> "Home":
        """Home from CLAUDE_PROJECT_DIR (else this script's checkout); CannotRun when its worktrees cannot be read.
        `git_timeout` bounds each of its three git calls (r2 fold R2-L1: the post hook passes a shorter one)."""
        top = top or os.environ.get("CLAUDE_PROJECT_DIR") or str(ROOT)
        rc, out, err = _home_git(top, "worktree", "list", "--porcelain", "-z", timeout=git_timeout)
        crc, common, cerr = _home_git(top, "rev-parse", "--path-format=absolute", "--git-common-dir",
                                      timeout=git_timeout)
        roots = _home_roots(out, common.rstrip("\n")) if rc == 0 and crc == 0 and common.strip() else frozenset()
        err = err if rc != 0 else cerr
        if not roots:
            raise CannotRun(f"this repository's checkouts could not be read in {top}: "
                            f"{' '.join(str(err).split())[:200] or 'git listed none'}")
        rc, out, _ = _home_git(top, "remote", "get-url", "origin", timeout=git_timeout)
        return cls(top, roots, _repo_key(out) if rc == 0 else None, common.rstrip("\n"))

    def holds(self, path: str) -> bool:
        """`path` is in one of home's worktrees: the NEAREST repository boundary above it (itself first) is one of
        them. A boundary is found as git's own discovery finds one, without running git (r4 fold R4-CX-B1: git would
        run with a foreign repository as its repository): a directory holding `.git` (a directory or a file), or one
        that is itself a git directory (a bare repository). So a bare repository nested in a home worktree is not
        home; a miss is `unread`, the safe direction."""
        try:
            p = os.path.realpath(path)
        except (OSError, ValueError):
            return False
        while True:
            if os.path.lexists(os.path.join(p, ".git")) or _is_git_dir(p):
                return _ident(p) in self.roots
            parent = os.path.dirname(p)
            if parent == p:
                return False
            p = parent

    def names(self, value: Optional[str]) -> Optional[bool]:
        """Whether a `gh -R` value names home's repository; None when either side cannot be read."""
        key = _gh_repo_key(value)
        return None if key is None or self.repo is None else key == self.repo


def hook(text: str, run_of: Optional[Callable] = None, now: Optional[float] = None, limit: Optional[int] = None,
         ci_yml: Optional[Path] = None, home: Optional[str] = None, seconds: float = HOOK_LIMIT_S) -> str:
    """`--hook`: the PreToolUse JSON in, the answer's JSON text out ("" prints nothing). Every answer is
    `_answer_of`'s: the override is read FIRST, so no failure after it can lose it but the limit's end (BOUND). `home`: this
    gate's clone (default CLAUDE_PROJECT_DIR); every call runs there or in a directory it holds.

    The whole of it has `seconds` (on the main thread, `_alarm_bounded`): the harness lets a command through when its hook outlives the timeout, so what runs
    out of time is refused here first, whichever step was slow. What a ring
    leaves behind: the lock is let go (`_locked`), a child is ended (`deadline_run`), and the reservation file is the old
    one or the new one, since `_save` renames; a `.tmp-<pid>` file may stay beside it, which nothing reads. A ring after
    the save leaves the reservation of a command that may have been refused: it ends at RESERVATION_TTL_S, and its pending
    cancel, which no Post event will ask for, at PENDING_TTL_S. `_home_git` ends its own child, but for a ring in the
    moment that child starts: one short local git call, which ends by itself.

    BOUND. When the limit rings, the override counts only if every counting start had been read with its own by then;
    a ring before that refuses even a command whose every start has one. Where the starts cannot be listed, the
    loose scan decides for the whole command: the override counts only if EVERY trigger it sees has its own, a read
    (`gh pr view`) among them, and a word in a quoted text behind a `;`, `|`, `&`, `(`, `)`, a backquote or a newline."""
    override, own, end = False, False, time.monotonic() + seconds

    def limited_run(at):
        """A call gets no more than what is left of the limit: a ring reaches the main thread only, and the GitHub reads
        made side by side would hold the answer until their own deadline."""
        return run_of(at) if run_of else deadline_run(min(INVOCATION_DEADLINE_S, end - time.monotonic()), cwd=at)

    def answered() -> str:
        nonlocal override, own
        ok, command, cwd, tool_use_id, tool_name = _hook_input(text)
        override = _override(command) if ok else _text_override(command)   # unread JSON: the pattern only
        try:
            if isinstance(tool_name, str) and tool_name != "Bash":
                return ""
            if not has_trigger(command):
                return ""                                             # P4: nothing parsed, nothing run, nothing printed
            starts, reason, place = "some", "", None
            if not ok:
                starts = "unknown"
            else:
                try:
                    place = Home.of(home)
                except CannotRun as exc:
                    reason = " ".join(str(exc).split())[:400]
                try:
                    counting = [s for s in _parsed_starts(command, ci_yml, cwd, place) if s.counts]
                    if not counting:
                        starts = "none"                               # nothing counts
                    else:
                        override = all(s.override for s in counting)  # r2 fold (R2-CX-B4): each start's own prefix
                        own = override  # every counting start has its own: from here every completion admits
                except Exception as exc:                             # noqa: BLE001 - a parser crash is UNKNOWN (row 27)
                    starts, reason = "unknown", _crash(exc)
            outcome, lines = "CANNOT", []
            if starts == "some" and place is not None:
                if cwd is None:
                    reason = "the hook input names no working directory"
                else:
                    at = cwd if place.holds(cwd) else place.top       # a start in home from outside runs in home
                    try:
                        outcome, _, lines = reserve_command(       # each start carries its own override (R2-CX-B4)
                            command, cwd, limited_run(at), time.time() if now is None else now, False,
                            os.path.basename(cwd), tool_use_id, limit, ci_yml=ci_yml, home=place, start=at)
                    except CannotRun as exc:
                        reason = " ".join(str(exc).split())[:400]
                    except Exception as exc:                         # noqa: BLE001 - a crash is CANNOT RUN (row 15)
                        reason = _crash(exc)
            answer = _answer_of(starts, outcome, override, lines, reason)
        except Exception as exc:                                     # noqa: BLE001 - the last net: still one mapping
            answer = _answer_of("unknown", "CANNOT", override, [], _crash(exc))
        return "" if answer is None else json.dumps(answer, ensure_ascii=False)
    done, out = _alarm_bounded(answered, seconds)
    if done:
        return out
    # "some": what the limit cut short is not always the reading of the command
    reason = f"no answer within the hook's time limit of {seconds:g} seconds"
    if not own:
        reason += ("; run the command again or split it: an override counts here only once every start was read with its own, "
                   "and a refusal that meets a reservation left by this one names it")
    return json.dumps(_answer_of("some", "CANNOT", own, [], reason), ensure_ascii=False)


def fail_hook(text: str, run_of: Callable = lambda cwd: deadline_run(cwd=cwd), now: Optional[float] = None,
              err=lambda line: print(line, file=sys.stderr), home: Optional[str] = None) -> None:
    """`--fail-hook` (P15, measured in Step 1): the PostToolUseFailure JSON in. A failed command that held exactly ONE
    counting start (in home, placed per start as `hook` places it: CL-L2) releases every reservation carrying its
    `tool_use_id`; a compound command's reservations stay to RESERVATION_TTL_S (its first part may have started).
    No time limit of its own: it decides nothing, and one cut off at its timeout leaves a reservation to its expiry.
    Prints nothing on stdout; a failure is one stderr line."""
    try:
        ok, command, cwd, tool_use_id, _ = _hook_input(text)
        if not ok or tool_use_id is None or cwd is None or not has_trigger(command):
            return None
        place = Home.of(home)
        if sum(1 for s in _parsed_starts(command, None, cwd, place) if s.counts) != 1:
            return None                                          # none, or several
        at = cwd if place.holds(cwd) else place.top

        def edit(held):
            kept = [r for r in held if r.tool_use_id != tool_use_id]
            return (len(kept) != len(held)), (kept if len(kept) != len(held) else None)
        with_reservation(common_dir(at, run_of(at)), time.time() if now is None else now, edit)
    except Exception as exc:                                     # noqa: BLE001 - never a traceback from a hook
        err(f"ci-capacity --fail-hook: NOT RUN — {_crash(exc) if not isinstance(exc, CannotRun) else exc}. The "
            "reservation lives to its expiry; release it with python3 scripts/ci-capacity.py --release <id>.")
    return None


# --- push first, cancel after (Task 11) ----------------------------------------------------------------------------
# An admitted push that replaces its pull request's run in flight (`Start.replaces`, non-empty only when origin sends
# home) writes ONE record per push under the reservation lock: {tool_use_id, branch, sha, remote, run_ids, at}. The
# PostToolUse / PostToolUseFailure hook (`--post-hook`, `.claude/hooks/ci-capacity-post.sh`) finds the record by
# `tool_use_id` ALONE (Task 11 Step 1 measured that the Pre and Post events of one call share it), deletes it, and
# cancels the recorded runs only when `git ls-remote <remote> refs/heads/<branch>` answers the recorded sha: the push
# LANDED. Any other answer cancels nothing; a record PENDING_TTL_S old is deleted unread.

PENDING = "ci-pending-cancels.json"
PENDING_TTL_S = 600
_PENDING_KEYS = ("tool_use_id", "branch", "sha", "remote", "run_ids", "at")


# GitHub's skip instructions: a push whose head commit message carries one starts no pull_request run.
_SKIP_MARKERS = ("[skip ci]", "[ci skip]", "[no ci]", "[skip actions]", "[actions skip]")
# r2 fold (R2-M1): GitHub's trailer form, after a blank line at the end of the message: `skip-checks:true` or
# `skip-checks: true` (both documented, lowercase); matched case-insensitively, the safe direction (no record).
_SKIP_TRAILER = re.compile(r"^skip-checks: ?true[ \t]*$", re.I | re.M)


def _skips_ci(cwd: str, sha: str, run: Run) -> Optional[bool]:
    """r1 fold (R1-L4): whether `sha`'s commit message carries a skip-CI marker; None when git cannot say."""
    try:
        rc, out, _ = run(["git", "-C", cwd, "log", "-1", "--format=%B", sha])
    except Exception:                                            # noqa: BLE001 - a raise is "cannot say"
        return None
    if rc != 0:
        return None
    return any(m in out.lower() for m in _SKIP_MARKERS) or bool(_SKIP_TRAILER.search(out))


def _pending_records(starts, tool_use_id: Optional[str], now: float, runs: list,
                     skip_ci: Callable = lambda sha: False) -> tuple:
    """(records, lines) for an admitted command: one record per push start that replaces a run; none without a
    tool_use_id.
    r1 fold (R1-B1): a run whose headSha IS the pushed sha (or whose sha is not in `runs`) is never recorded. When
    the remote already has that sha the push is up to date (or rejected) and starts nothing, so cancelling that run
    would leave the pull request with no run at all. Task 3's `replaces` is left as it is: the decision still counts
    such a push as replacing (over-counting nothing), only the cancel is withheld.
    r1 fold (R1-L4): a head commit carrying a skip-CI marker starts no run, so nothing is recorded; when git cannot
    read the message nothing is recorded either. Either way a line names the runs left in flight.
    Phase 6 (docs/reviews/architecture-review-2026-12-06-ci-capacity-post-hook.md, "R3-M2"): the cancel set has ONE
    rule, `Start.replaces` minus the runs of the pushed sha. A run of an older head of the branch is superseded as
    much as the current head's, so it is recorded too."""
    if tool_use_id is None:
        return [], []
    sha_of = {r.id: r.sha for r in runs}
    out, lines = [], []
    for s in starts:
        if not (s.kind == "push" and s.replaces and s.branch and s.sha):
            continue
        ids = sorted(i for i in s.replaces if sha_of.get(i) not in (None, s.sha))
        if not ids:
            continue
        skip = skip_ci(s.sha)
        if skip is not False:
            named = ", ".join(str(i) for i in ids)
            lines.append(f"CI capacity: run(s) {named} will NOT be cancelled after this push: "
                         + (f"its head commit {s.sha[:12]} carries a skip-CI marker, so it starts no run to replace "
                            "them." if skip else
                            f"the message of its head commit {s.sha[:12]} could not be read to rule out a skip-CI "
                            "marker; once the push's own run starts, cancel by hand: gh run cancel <id>."))
            continue
        out.append({"tool_use_id": tool_use_id, "branch": s.branch, "sha": s.sha, "remote": "origin",
                    "run_ids": ids, "at": now})
    return out, lines


def _valid_record(r: object) -> bool:
    return (isinstance(r, dict) and set(r) == set(_PENDING_KEYS)
            and all(isinstance(r[k], str) and r[k] for k in ("tool_use_id", "branch", "sha", "remote"))
            and isinstance(r["run_ids"], list) and bool(r["run_ids"])
            and all(type(i) is int for i in r["run_ids"]) and type(r["at"]) in (int, float))


def _named(rec: dict) -> str:
    return ", ".join(str(i) for i in rec["run_ids"])


def _load_pending(path: Path) -> tuple:
    """(records, lines). An absent file is none. r1 fold (R1-L1): a malformed record is DROPPED with a line, never a
    wedge: a file that is not a JSON list drops everything with one line, a record without exactly the keys and
    types drops that record. Only an OS error reading the file is CannotRun naming it."""
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return [], []
    except OSError as exc:
        raise CannotRun(f"the pending-cancel file {path} cannot be read ({' '.join(str(exc).split())[:120]})") from None
    lost = ("; any run it named will NOT be cancelled — check with python3 scripts/ci-capacity.py --status and "
            "cancel by hand: gh run cancel <id>.")
    try:
        rows = json.loads(raw.decode("utf-8"))
    except ValueError as exc:
        return [], [f"CI capacity: the pending-cancel file {path} is not JSON ({' '.join(str(exc).split())[:80]}); "
                    f"it was dropped{lost}"]
    if not isinstance(rows, list):
        return [], [f"CI capacity: the pending-cancel file {path} is not a list; it was dropped{lost}"]
    good = [r for r in rows if _valid_record(r)]
    bad = len(rows) - len(good)
    return good, ([f"CI capacity: {bad} malformed record(s) in the pending-cancel file {path} were dropped (not "
                   f"exactly the keys {', '.join(_PENDING_KEYS)} with their types){lost}"] if bad else [])


def _reap(rows: list, now: float) -> tuple:
    """(fresh records, lines). r1 fold (R1-L3): a record PENDING_TTL_S old is dropped unread WITH a line naming its
    runs, whichever call it belongs to."""
    stale = [r for r in rows if now - r["at"] >= PENDING_TTL_S]
    return ([r for r in rows if now - r["at"] < PENDING_TTL_S],
            [f"CI capacity: the pending cancel of run(s) {_named(r)} after a push of {r['branch']} is "
             f"{PENDING_TTL_S} s old or older and was dropped unread; no cancel was made for it here (an outcome "
             "its own post hook already reported stands). If one is still in flight, cancel by hand: gh run cancel "
             "<id>." for r in stale])


def _save_pending(path: Path, rows: list) -> None:
    """r2 fold (R2-M2): an EMPTY list deletes the file, so the wrapper's shell fast path (no file, no Python) holds
    for every call while nothing is pending."""
    if not rows:
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        except OSError as exc:
            raise CannotRun(f"the pending-cancel file {path} cannot be removed: {exc}") from None
        return
    tmp = path.with_name(path.name + f".tmp-{os.getpid()}")
    try:
        tmp.write_text(json.dumps(rows, indent=1) + "\n")
        os.replace(tmp, path)                                     # atomic: a reader without the lock sees whole files
    except OSError as exc:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise CannotRun(f"the pending-cancel file {path} cannot be written: {exc}") from None


def _add_pending(path: Path, records: list, now: float) -> list:
    """Append records, dropping malformed and stale ones; the lines saying what was dropped."""
    rows, lines = _load_pending(path)
    kept, gone = _reap(rows, now)
    _save_pending(path, kept + records)
    return lines + gone


def _needs_post(path: Path, tool_use_id: str, now: float) -> bool:
    """r1 fold (R1-H1), the FAST PATH, read WITHOUT the lock (writes are atomic replaces): False only when the file
    is absent, or is a JSON list of well-formed records none of which is this call's or stale. Every Bash call's
    post hook passes here, so nothing else is read and nothing is locked."""
    try:
        rows = json.loads(path.read_bytes().decode("utf-8"))
    except FileNotFoundError:
        return False
    except (OSError, ValueError):
        return True
    if not isinstance(rows, list):
        return True
    return any(not _valid_record(r) or r["tool_use_id"] == tool_use_id or now - r["at"] >= PENDING_TTL_S
               for r in rows)


def _peek_pending(path: Path, tool_use_id: str, now: float) -> tuple:
    """Under the lock: (this call's records, lines). Malformed and stale records are dropped from the file with a
    line; this call's records STAY until `_drop_pending` (r1 fold R1-M2: removed only once the cancel's outcome is
    known). The file is written only when something left it, so another call's record stays byte-identical."""
    rows, lines = _load_pending(path)
    fresh, gone = _reap(rows, now)
    if lines or gone:
        _save_pending(path, fresh)
    return [r for r in fresh if r["tool_use_id"] == tool_use_id], lines + gone


def _drop_pending(path: Path, tool_use_id: str) -> list:
    """Under the lock: delete this call's records, once their outcome is known."""
    rows, lines = _load_pending(path)
    kept = [r for r in rows if r["tool_use_id"] != tool_use_id]
    if lines or len(kept) != len(rows):
        _save_pending(path, kept)
    return lines


def _cancel_after(rec: dict, at: str, run: Run, event: str = "PostToolUseFailure") -> list:
    """The lines for one record: cancel its runs if the push landed, else say why nothing was cancelled. Every line
    that leaves a run in flight names it (r1 fold R1-M2)."""
    ids = list(rec["run_ids"])
    named = _named(rec)
    try:
        ls_rc, out, err = run(["git", "-C", at, "ls-remote", rec["remote"], "refs/heads/" + rec["branch"]])
    except Exception as exc:                                     # noqa: BLE001 - a raise is "could not answer"
        ls_rc, out, err = None, "", (str(exc) if isinstance(exc, CannotRun) else _crash(exc))
    if ls_rc != 0:
        return [f"CI capacity: the cancel was NOT RUN — git ls-remote {rec['remote']} could not answer "
                f"({' '.join(str(err).split())[:160]}); run(s) {named} left in flight. If the push of "
                f"{rec['branch']} landed, cancel by hand: gh run cancel <id>."]
    heads = [ln.split("\t")[0] for ln in out.splitlines() if ln.endswith("\trefs/heads/" + rec["branch"])]
    if heads != [rec["sha"]]:
        has = heads[0][:12] if heads else "no such branch"
        if event == "PostToolUseFailure":
            return [f"CI capacity: the push of {rec['branch']} did not land ({rec['remote']} has {has}, not "
                    f"{rec['sha'][:12]}); run(s) {named} not cancelled."]
        # r1 fold (R1-M3): the call SUCCEEDED but the remote lacks the sha: a backgrounded push may still be running.
        # The record is dropped (no later hook would read it), so a backgrounded push is never cancelled after.
        return [f"CI capacity: the outcome of the push of {rec['branch']} is unknown ({rec['remote']} has {has}, not "
                f"{rec['sha'][:12]}; a backgrounded push may not have finished); run(s) {named} NOT cancelled. If "
                "it lands, cancel by hand: gh run cancel <id>."]
    lines = []
    for i in ids:
        try:
            crc, _, cerr = run(["gh", "run", "cancel", str(i)])
        except Exception as exc:                                 # noqa: BLE001 - r1 fold (R1-M2): name the run
            crc, cerr = None, (str(exc) if isinstance(exc, CannotRun) else _crash(exc))
        lines.append(f"CI capacity: the push of {rec['branch']} landed; cancelled run {i}, the run it replaces."
                     if crc == 0 else
                     f"CI capacity: run {i} was NOT cancelled (gh run cancel "
                     f"{'failed' if crc is not None else 'could not run'}: {' '.join(str(cerr).split())[:160]}; it "
                     f"may have finished already). If it is still in flight, cancel by hand: gh run cancel {i}.")
    return lines


# r1 fold (R1-M2), r2 fold (R2-L1), Phase 6 item 6: the post hook's worst case against its 75 s settings timeout (row
# 19 sums what post_hook ACTUALLY passes, and OBSERVES the launcher's term, land-1208 Phase 6): bounded_read.STDIN_WAIT
# (2 s) + Home.of's three git calls (3 x POST_HOME_GIT_S = 9 s) + POST_DEADLINE_S (15 s, every other git and gh call,
# ONE deadline) + two lock waits (2 x POST_LOCK_DEADLINE_S = 20 s: peek, then drop) + the launcher's three git calls
# on the ci route in its worst layout, each armed 5 s (15 s) = 61 s, 14 s under 75 s.
POST_DEADLINE_S = 15
POST_HOME_GIT_S = 3
POST_LOCK_DEADLINE_S = 10
_POST_EVENTS = ("PostToolUse", "PostToolUseFailure")


def _post_not_run(why: str) -> str:
    """An answer for input that names no event: a systemMessage is valid for every hook event."""
    return json.dumps({"systemMessage": f"ci-capacity --post-hook: NOT RUN — {why}. A run a push replaces may be left "
                                        "in flight; check with python3 scripts/ci-capacity.py --status."},
                      ensure_ascii=False)


def post_hook(text: str, run_of: Callable = lambda cwd: deadline_run(seconds=POST_DEADLINE_S, cwd=cwd),
              now: Optional[float] = None, home: Optional[str] = None) -> str:
    """`--post-hook` (Task 11): the PostToolUse or PostToolUseFailure JSON in; the hook's JSON answer out ("" when
    there is nothing to say). Never raises; a failure is a NOT RUN line. Registered on EVERY Bash call (r1 fold
    R1-H1), so a call with no record of its own returns at `_needs_post` after Home.of's git calls and one small read;
    the wrapper starts it only when the launcher's common directory holds a pending file (Phase 6). It decides nothing
    either, and its parts are bounded (POST_DEADLINE_S): cut off, it leaves the replaced run in flight."""
    try:
        d = json.loads(text)
    except (ValueError, TypeError):
        d = None
    if not isinstance(d, dict):
        return _post_not_run("the hook's input is not a JSON object")
    event = d.get("hook_event_name") if d.get("hook_event_name") in _POST_EVENTS else "PostToolUse"
    hits = []
    try:
        ok, command, cwd, tool_use_id, _ = _hook_input(text)
        if not ok or tool_use_id is None:
            return ""
        if cwd is None or not os.path.isdir(cwd):                 # r1 fold (R1-L2)
            raise CannotRun(f"the hook's input names no working directory that exists ({cwd!r})")
        place = Home.of(home, git_timeout=POST_HOME_GIT_S)
        at = cwd if place.holds(cwd) else place.top
        run = run_of(at)
        t = time.time() if now is None else now
        common = place.common
        if not _needs_post(Path(common) / "concurrency" / PENDING, tool_use_id, t):
            return ""
        try:
            hits, lines = _locked(common, lambda dd: _peek_pending(dd / PENDING, tool_use_id, t),
                                  deadline=POST_LOCK_DEADLINE_S)
        except CannotRun as exc:                                  # r2 fold (R2-L2): say exactly what is true
            lines = [f"ci-capacity --post-hook: this call's pending cancel was NOT read ({exc}; a pre hook holds the "
                     "lock while it reads GitHub). Nothing was cancelled by this call; the record stays and is "
                     f"dropped unread once {PENDING_TTL_S} s old. If the change landed, check with python3 "
                     "scripts/ci-capacity.py --status and cancel the run it replaces by hand: gh run cancel <id>."]
            hits = []
        else:
            for rec in hits:
                lines += _cancel_after(rec, at, run, event)
        if hits:
            try:
                lines += _locked(common, lambda dd: _drop_pending(dd / PENDING, tool_use_id),
                                 deadline=POST_LOCK_DEADLINE_S)
            except CannotRun as exc:                              # r2 fold (R2-L2): the outcomes above stand
                lines.append(f"ci-capacity --post-hook: the pending-cancel record of this call was not removed "
                             f"({exc}); the outcome above stands, and the record is dropped unread once "
                             f"{PENDING_TTL_S} s old.")
    except Exception as exc:                                     # noqa: BLE001 - never a traceback from a hook
        left = f" Run(s) {', '.join(_named(r) for r in hits)} may be left in flight." if hits else \
            " A run this push replaces may be left in flight."
        lines = [f"ci-capacity --post-hook: NOT RUN — {_crash(exc) if not isinstance(exc, CannotRun) else exc}."
                 f"{left} Check with python3 scripts/ci-capacity.py --status."]
    if not lines:
        return ""
    return json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": "\n".join(lines)}},
                      ensure_ascii=False)


# --- the probe's verdict (Task 10): do two heavy runs in ONE concurrency group run one at a time? ----------------

NOJOB, QUEUED, RUNNING = "NOJOB", "QUEUED", "RUNNING"
# The verdict is ONE lookup on the set of shapes seen, total over its 8 possible values (plan Task 10; Phase 6 C2).
# There is no order among its rows: HELD is the set EQUALS {NOJOB}, never "NOJOB is in it".
SHAPE_WORDS = {
    frozenset(): "INCONCLUSIVE",
    frozenset({NOJOB}): "HELD",
    frozenset({QUEUED}): "STARVED",
    frozenset({NOJOB, QUEUED}): "INCONCLUSIVE",
    frozenset({RUNNING}): "OVERLAPPED",
    frozenset({NOJOB, RUNNING}): "OVERLAPPED",
    frozenset({QUEUED, RUNNING}): "OVERLAPPED",
    frozenset({NOJOB, QUEUED, RUNNING}): "OVERLAPPED",
}
GH_ZERO_TIME = "0001-01-01T00:00:00Z"                            # gh's rendering of a time GitHub has not set


def shape_word(shapes: frozenset) -> str:
    """The word for a set of shapes: the lookup, and nothing else."""
    return SHAPE_WORDS[frozenset(shapes)]


def _when(stamp) -> Optional[float]:
    """An ISO `...Z` stamp as epoch seconds; None for a missing, empty, unparseable or zero (`0001-01-01`) one."""
    if not isinstance(stamp, str) or not stamp or stamp == GH_ZERO_TIME:
        return None
    try:
        return dt.datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).timestamp()
    except ValueError:
        return None


def _jobs(view) -> list:
    jobs = view.get("jobs") if isinstance(view, dict) else None
    return [j for j in jobs if isinstance(j, dict)] if isinstance(jobs, list) else []


STARTED = ("in_progress", "completed")                         # a job status that means a runner took it
WAITING = ("queued", "waiting", "pending", "requested")          # a job status that means it waits for a runner
JOB_STATUSES = STARTED + WAITING                                 # the six GitHub uses; any other is no evidence


def _job_fault(job) -> Optional[str]:
    """Why one job of a view is no evidence (not an object, no string `status`, a status outside the six), or None."""
    if not isinstance(job, dict):
        return "a job that is not an object"
    status = job.get("status")
    if not isinstance(status, str):
        return "a job with no string \"status\""
    if status not in JOB_STATUSES:
        return f"a job whose status {status!r} is not one of {', '.join(JOB_STATUSES)}"
    return None


def _sample_shape(late_view) -> str:
    """LATE's shape in one in-window poll, read from job `status` ONLY, a skipped job (it never ran) left out: no job
    yet, a job that a runner took (`in_progress` or `completed`), or every job waiting (`queued`, `waiting`, `pending`,
    `requested`). Never from `startedAt`: MEASURED 2026-12-06 (run 47659165981), a job still `queued` for a runner
    already carries one about its run's createdAt. A job outside the six statuses is CannotRun, never a shape."""
    listed = late_view.get("jobs") if isinstance(late_view, dict) else None
    for j in listed if isinstance(listed, list) else []:
        fault = _job_fault(j)
        if fault:
            raise CannotRun(f"a sample of LATE holds {fault}, so it is no evidence")
    jobs = [j for j in _jobs(late_view) if j.get("conclusion") != "skipped"]
    if not jobs:
        return NOJOB
    if any(j.get("status") in STARTED for j in jobs):
        return RUNNING
    return QUEUED


def _in_window(early_view, late_view) -> bool:
    """A sample counts only while neither RUN was `completed` (S1b-1 round 2): EARLY between jobs while LATE runs is
    overlap, so the window is the runs' status, never "EARLY had a job `in_progress`"."""
    return all(isinstance(v, dict) and v.get("status") != "completed" for v in (early_view, late_view))


def _overlap(a: dict, b: dict, samples: list) -> dict:
    """The whole reading behind `overlap_verdict`: the word, which argument is EARLY, the six timestamps (None where
    missing), the count of in-window samples per shape, and whether the timestamps add RUNNING."""
    out = {"word": "INCONCLUSIVE", "swap": False, "times": {}, "counts": {NOJOB: 0, QUEUED: 0, RUNNING: 0},
           "in_window": 0, "by_times": False}
    ta, tb = _when(a.get("createdAt")), _when(b.get("createdAt"))
    swap = ta is not None and tb is not None and tb < ta
    early, late = (b, a) if swap else (a, b)
    pairs = [(y, x) if swap else (x, y) for x, y in samples]
    out["swap"] = swap

    def ran(r):                                                  # a skipped job never ran: not in E_end, L_start
        return [j for j in _jobs(r) if j.get("conclusion") != "skipped"]

    def starts(r):
        return [_when(j.get("startedAt")) for j in ran(r)]

    def ends(r):
        return [_when(j.get("completedAt")) for j in ran(r)]
    e_starts, e_ends, l_starts, l_ends = starts(early), ends(early), starts(late), ends(late)
    whole = all(t is not None for t in e_starts + e_ends + l_starts + l_ends)
    times = out["times"]
    times["EARLY.createdAt"], times["LATE.createdAt"] = _when(early.get("createdAt")), _when(late.get("createdAt"))
    times["E_start"] = min(e_starts) if e_starts and whole else None
    times["E_end"] = max(e_ends) if e_ends and whole else None
    times["L_start"] = min(l_starts) if l_starts and whole else None
    times["L_end"] = max(l_ends) if l_ends and whole else None
    # Guard 1: INCONCLUSIVE.
    if a.get("status") != "completed" or b.get("status") != "completed":
        return out                                               # the poll ended first: a listed-done run can grow jobs
    if a.get("attempt") != 1 or b.get("attempt") != 1:
        return out
    if ta is None or tb is None or ta == tb or not whole or not e_starts or not l_starts:
        return out
    e_end, l_start = times["E_end"], times["L_start"]
    if times["LATE.createdAt"] >= e_end:
        return out
    # Guard 2: CANCELLED.
    if "cancelled" in (a.get("conclusion"), b.get("conclusion")):
        out["word"] = "CANCELLED"
        return out
    shapes = set()
    for e_view, l_view in pairs:
        if _in_window(e_view, l_view):
            shape = _sample_shape(l_view)
            shapes.add(shape)
            out["counts"][shape] += 1
            out["in_window"] += 1
    if l_start < e_end:
        shapes.add(RUNNING)
        out["by_times"] = True
    out["word"] = shape_word(frozenset(shapes))
    return out


def overlap_verdict(a: dict, b: dict, samples: list) -> str:
    """One word for the probe (plan Task 10): HELD, OVERLAPPED, STARVED, CANCELLED or INCONCLUSIVE. `a` and `b` are
    two runs' FINAL `gh run view` objects (`status`, `createdAt`, `attempt`, `conclusion`, `jobs` with `status`,
    `conclusion`, `startedAt`, `completedAt`); a final view whose `status` is not `completed` is INCONCLUSIVE.
    `samples` is the poll, each a pair of views in the order (a, b), read by job `status` only, and only while
    neither run is `completed`; an in-window LATE job whose status is not one of the six is CannotRun. EARLY is the
    run with the earlier `createdAt`, whichever argument it is."""
    return _overlap(a, b, samples)["word"]


def overlap_report(path: str) -> list:
    """`--overlap-verdict <log.jsonl>`: one JSON line per poll, `{"at": <epoch>, "runs": {"<P>": view, "<Q>":
    view}}`; the LAST line holds both runs' final views. The lines to print; CannotRun for an unreadable log, a
    line that is not a JSON object with a `runs` object, a log that does not name exactly two runs, or a view (any
    line, either run) without a string `status` and a `jobs` list of objects, or holding a job whose `status` is not
    one of the six GitHub uses: such a view is no evidence, and read as it stood it would be `NOJOB` (the PASS shape)
    or `QUEUED`."""
    try:
        raw = Path(path).read_text().splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise CannotRun(f"the log {path} cannot be read: {exc}") from None
    polls, names = [], None
    for n, line in enumerate(raw, 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            raise CannotRun(f"line {n} of {path} is not JSON") from None
        runs = row.get("runs") if isinstance(row, dict) else None
        if not isinstance(runs, dict) or not all(isinstance(x, dict) for x in runs.values()):
            raise CannotRun(f"line {n} of {path} has no \"runs\" object of run views")
        if names is None:
            names = sorted(runs)
        if len(runs) != 2 or sorted(runs) != names:
            raise CannotRun(f"line {n} of {path} names the runs {', '.join(sorted(runs)) or 'none'}; the log must "
                            f"name exactly two runs, the same two on every line")
        for rid in names:
            view = runs[rid]
            jobs = view.get("jobs")
            if not isinstance(view.get("status"), str) or not isinstance(jobs, list) \
                    or not all(isinstance(j, dict) for j in jobs):
                raise CannotRun(f"line {n} of {path}: the view of run {rid} has no string \"status\" and \"jobs\" "
                                f"list of objects, so it is no evidence")
            for j in jobs if isinstance(jobs, list) else []:
                fault = _job_fault(j)
                if fault:
                    raise CannotRun(f"line {n} of {path}: the view of run {rid} holds {fault}, so it is no evidence")
        polls.append(runs)
    if not polls:
        raise CannotRun(f"the log {path} holds no poll line")
    p, q = names
    final = polls[-1]
    got = _overlap(final[p], final[q], [(s[p], s[q]) for s in polls])
    early, late = (q, p) if got["swap"] else (p, q)

    def shown(when):
        return "missing" if when is None else \
            dt.datetime.fromtimestamp(when, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    t, c = got["times"], got["counts"]
    return [got["word"],
            f"EARLY run {early} createdAt {shown(t['EARLY.createdAt'])}",
            f"LATE run {late} createdAt {shown(t['LATE.createdAt'])}",
            f"E_start {shown(t['E_start'])}",
            f"E_end {shown(t['E_end'])}",
            f"L_start {shown(t['L_start'])}",
            f"L_end {shown(t['L_end'])}",
            f"shapes: NOJOB {c[NOJOB]}, QUEUED {c[QUEUED]}, RUNNING {c[RUNNING]} ({got['in_window']} in-window "
            f"sample(s) of {len(polls)}); RUNNING from the timestamps (L_start < E_end): "
            f"{'yes' if got['by_times'] else 'no'}"]


# --- self-test --------------------------------------------------------------------------------------------

# The suite runs as PARTS that share nothing (S1 Task 4 speed fold): each part builds its own fixtures in its own
# process, so the parts run at once and the suite takes as long as its slowest part, not their sum (the mutation sweep
# re-runs it for every mutant). `--self-test` starts one child per part (`--part <name>`) through
# `scripts/suite_parts.py` (backlog #823), which relays each case, as it arrives, into this process's ONE reporter
# (`scripts/suite_stop.py`, backlog #481). So a mutant run that the harness hands `--suite-stop` ends the moment its
# named cases have failed, in whichever part they are, and the other parts' process groups are ended then. A part that
# crashed, was cut, or whose summary disagrees with its cases is CANNOT RUN: exit 2, unless a case was red (then 1).
# `--part all` runs every case in order in one process, for a human.
MUTATION_EARLY_STOP = True
SELF_TEST_PARTS = ("t12", "t3a", "t3b", "t3c", "t3d", "t3e", "t4a", "t4b", "t4c", "t4d", "t4e", "t5a", "t5b", "t6", "t11")
SELF_TEST_PART_TIMEOUT_S = 900
SELF_TEST_SUMMARY = "\n{passed}/{ran} self-test cases passed"


def _self_test(stop=None, part=None, child=None) -> int:
    """The suite, through `suite_stop.run` (backlog #481), inside `fixture_git.isolated()` (backlog #382): every
    part at once (`part` None), or one part, which reports to `child`, its `suite_parts.child()`, if a whole run started
    it. The CALLER takes that: `isolated()` replaces the environment that names it."""
    import fixture_git
    with fixture_git.isolated():
        states = []

        def body(st):
            st.child = child
            states.append(st)
            try:
                _self_test_body(st, part)
            except (suite_stop.Stopped, suite_stop.Fatal):  # the suite ends itself, at a case it has already recorded
                raise
            except BaseException as exc:    # `suite_stop` counts it as a failed case HERE; the whole run is told it too
                if child is not None:
                    child.record(f"part {part}: its suite ended early", False, f"got {fixture_git.raised(exc)}")
                raise
        rc = suite_stop.run(body, SELF_TEST_SUMMARY, tail=_count_tail, stop=stop)
        if child is not None:
            child.finish(states[0].ran, states[0].passed, len(fixture_git.not_run_names()))
        return rc


def _count_tail(st):
    """What a run with no red case still owes: 2 when a part's result cannot be used (backlog #823, F5), else the
    declared-count check (`# N cases` in the docstring) of a WHOLE run. One part (`--part t3a`) has neither. A run with
    cases NOT RUN is not compared, since a [DRIFT] would hide them: `suite_stop` has printed how many, and the exit status
    is `fixture_git.suite_rc`'s, 4, or 2 when no case ran at all."""
    import fixture_git
    if st.part not in (None, "all"):
        return None
    if st.part is None and st.part_problems:
        return 2
    if fixture_git.not_run_names():
        return None
    return suite_stop.declared_tail(__doc__)(st)


def _record_case(st, name, got, want) -> None:
    """The ONE reporter of every case. A part started by a whole run also relays it there."""
    passed = bool(got == want)
    detail = None if passed else f"got {got!r}, want {want!r}"
    if st.child is not None:
        st.child.record(name, passed, detail)
    st.record(name, passed, detail)


def _part_argv(part: str) -> list:
    return [sys.executable, str(Path(__file__).resolve()), "--self-test", "--part", part]


def _self_test_parts(st) -> None:
    """Every part at once, each case recorded here as it arrives; `st.part_problems` is what `_count_tail` reads. The parts
    say how many cases they did not run, and the names are printed behind the part that skipped them; a part whose result
    cannot be used adds none. Each is entered as NOT RUN here, where `suite_stop` counts them."""
    import fixture_git
    import suite_parts
    st.part_problems, not_run = suite_parts.run_parts(
        SELF_TEST_PARTS, _part_argv, st.record, deadline_s=SELF_TEST_PART_TIMEOUT_S,
        env={**os.environ, BASH_CACHE_ENV: str(_BASH_CACHE)})
    for n in range(not_run):
        fixture_git.not_run(f"case {n + 1} of {not_run} of the parts", "its name is on the `NOT RUN:` line of its part, above")


def _self_test_body(state, part=None) -> None:
    import tempfile
    state.part = part
    if part is None:
        return _self_test_parts(state)
    if part != "all" and part not in SELF_TEST_PARTS:
        state.record("--part names a part", False, f"got {part!r}, want one of {', '.join(SELF_TEST_PARTS)}, or all")
        return None

    def case(name, got, want):
        _record_case(state, name, got, want)

    def wr(rid=1, workflow="CI", event="pull_request", branch="feat", status="in_progress"):
        return WorkflowRun(rid, workflow, event, branch, "a" * 40, status, "", 0.0)

    def st(kind="pr-create", counts=True):
        return Start(kind, "feat", None, counts, frozenset())

    if part == "t11":                                               # Task 11's part
        _task11_cases(case, part)
        return None
    if part not in ("all", "t12"):                                  # a Task 3 or Task 4 part
        {"t3": _task3_cases, "t4": _task4_cases, "t5": _task5_cases, "t6": _task6_cases}[part[:2]](case, part)
        return None

    # rows 1-3: what is heavy
    case("row 1: a pull-request run of CI is heavy", is_heavy(wr()), True)
    case("row 2: a push to a batch/ branch is heavy", is_heavy(wr(event="push", branch="batch/x")), True)
    case("row 2: a push to master is not heavy", is_heavy(wr(event="push", branch="master")), False)
    case("row 2: a push to a branch merely containing batch/ is not heavy",
         is_heavy(wr(event="push", branch="feat/batch/x")), False)
    case("row 2: a schedule run of CI is not heavy", is_heavy(wr(event="workflow_dispatch", branch="master")), False)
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
    try:                                   # a table the loader refuses is red HERE, not a crash of the suite
        table, table_err = load_table(TABLE), None
    except CannotRun as exc:
        table, table_err = json.loads(TABLE.read_text()), str(exc)
    case("rows 9-13: load_table accepts the repository's table", table_err, None)
    ci_text = (WORKFLOWS / "ci.yml").read_text()
    strace_text = (WORKFLOWS / "strace-measure.yml").read_text()
    ceiling = _load_check_plan_code().SHARD_CEILING
    case("rows 9-10: the table agrees with the repository's ci.yml and strace-measure.yml",
         table_drift(table, ci_text, strace_text, ceiling), [])
    case("row 9: verify's halves, read from the workflow, + check-plan-code's SHARD_CEILING is 146", ci_heavy_jobs(ci_text, ceiling), 146)
    halves = "  verify-1:\n    runs-on: x\n  verify-2:\n    runs-on: x\n  verify:\n    needs: [verify-1, verify-2]\n"
    case("#1021 row 9: a SPLIT verify asks for its HALVES (the aggregate is light, like mutation-sweep-complete): "
         "two halves + a ceiling of 2 is 4; three halves 5; `needs: verify-1` alone 3",
         [ci_heavy_jobs("jobs:\n" + v, 2) for v in (halves, halves.replace("verify-2]", "verify-2, verify-3]"),
                                                    halves.replace("[verify-1, verify-2]", "verify-1"))], [4, 5, 3])

    def scan_err(fn, *args):
        try:
            return f"no CannotRun: {fn(*args)!r}"
        except CannotRun as exc:
            return str(exc)
        except Exception as exc:
            return f"NOT CannotRun: {type(exc).__name__}"

    case("backlog #1071 row 9: the sweep counts as its CEILING, the number handed in: verify + 2 is 3, + 7 is 8",
         [ci_heavy_jobs("jobs:\n  verify:\n    runs-on: x\n", n) for n in (2, 7)], [3, 8])
    strace = "jobs:\n  strace-measure:\n    strategy:\n      matrix:\n"
    case("row 10: a repeated shard is a job of its own: [1, 1, 2] is 3, [1, 2] is 2",
         [strace_jobs(strace + "        shard: [1, 1, 2]\n"), strace_jobs(strace + "        shard: [1, 2]\n")], [3, 2])
    for name, text in (("an empty shard list []", "        shard: []\n"),
                       ("a shard list with an empty element [1,,2]", "        shard: [1,,2]\n"),
                       ("a shard list with a trailing empty element [1, 2, ]", "        shard: [1, 2, ]\n")):
        err = scan_err(strace_jobs, strace + text)
        case(f"row 10: {name} is CannotRun naming the shard list", "shard list" in err, True)
    err = scan_err(strace_jobs, strace + "        shard: [1, 2]\n        shard: [3]\n")
    case("row 10: a job with two shard lines is CannotRun", "2 `shard: [...]` lines" in err, True)
    err = scan_err(strace_jobs, strace + "        os: [a]\n")
    case("row 10: a job with no shard line is CannotRun", "0 `shard: [...]` lines" in err, True)
    err = scan_err(strace_jobs, "jobs:\n  strace-measure:\n    x: 1\nother:\n        shard: [1]\n")
    case("row 10: a shard line after the job's block ended is not the job's (CannotRun)",
         "0 `shard: [...]` lines" in err, True)
    err = scan_err(ci_heavy_jobs, ci_text.replace("\n  verify:\n", "\n  verify-renamed:\n", 1), ceiling)
    case("row 9: a ci.yml with no verify job is CannotRun naming verify", "no job 'verify'" in err, True)
    case("row 9: ci.yml's jobs are exactly verify-1, verify-2, verify, mutation-sweep-plan, mutation-sweep, mutation-sweep-complete (a new job: re-check the 146)",
         ci_job_names(ci_text), ["verify-1", "verify-2", "verify", "mutation-sweep-plan", "mutation-sweep", "mutation-sweep-complete"])
    case("row 9: a job added to ci.yml is seen by the job-name scan",
         ci_job_names(ci_text.replace("\n  verify:\n", "\n  extra:\n    runs-on: x\n  verify:\n", 1)),
         ["verify-1", "verify-2", "extra", "verify", "mutation-sweep-plan", "mutation-sweep", "mutation-sweep-complete"])
    stale = json.loads(json.dumps(table))
    stale["heavy_jobs_per_heavy_run"]["value"] = 145
    case("row 9: a table still saying 145 while ci.yml says 146 is drift against the real ci.yml",
         table_drift(stale, ci_text, strace_text, ceiling), ["heavy_jobs_per_heavy_run: table 145, workflow 146"])
    case("row 9: a ceiling raised by one is drift on the 146",
         table_drift(table, ci_text, strace_text, ceiling + 1),
         ["heavy_jobs_per_heavy_run: table 146, workflow 147"])
    case("row 10: a changed schedule max-parallel is drift on the 12",
         table_drift(table, ci_text.replace("'workflow_dispatch' && 12 ||", "'workflow_dispatch' && 13 ||", 1), strace_text, ceiling),
         ["the nightly sweep: table 12, workflow 13"])
    case("row 10: a shard added to strace-measure.yml is drift on the 6",
         table_drift(table, ci_text, strace_text.replace("shard: [1, 2,", "shard: [0, 1, 2,", 1), ceiling),
         ["a strace-measure run: table 6, workflow 7"])
    case("row 10: the table's limit is 1", table["heavy_runs_in_flight"]["limit"], 1)
    sched = "max-parallel: ${{ github.event_name == 'workflow_dispatch' && 12 || 256 }}"
    err = scan_err(ci_schedule_parallel, sched + "\n" + sched.replace("12", "5") + "\n")
    case("row 10: two schedule max-parallel values are CannotRun", "2 nightly `max-parallel`" in err, True)
    err = scan_err(ci_schedule_parallel, "jobs:\n")
    case("row 10: no schedule max-parallel value is CannotRun", "0 nightly `max-parallel`" in err, True)

    # rows 11-12: the trigger scans (Phase 6 REDESIGN,
    # docs/reviews/architecture-review-2026-12-04-build-811-trigger-scan.md). A MISS is the unsafe direction and a false
    # report the price, so every form the closed-line reader does not model is pinned as a REPORT: `unread: <line>`
    # entries. `unread only` = a non-empty answer whose every entry is unread.
    def unread_only(out):
        return bool(out) and all(x.startswith("unread: ") for x in out)

    fixture_types = "name: X\non:\n  pull_request:\n    types: [ready_for_review]\n    branches: [master]\njobs:\n  a:\n    types: x\n"
    case("row 11: a types: filter under pull_request is reported, nothing unread",
         pull_request_types(fixture_types), ["types: [ready_for_review]"])
    case("row 11: a types: filter written as a block list is reported",
         pull_request_types("on:\n  pull_request:\n    types:\n      - opened\n"), ["types:"])
    case("row 11: a types: line outside the on: block is not reported",
         pull_request_types("on:\n  pull_request:\n    branches: [master]\njobs:\n  a:\n    types: [x]\n"), [])
    case("row 11: a deeper types: line after the on: block closed is not reported",
         pull_request_types("on:\n  pull_request:\n    branches: [master]\njobs:\n    types: [x]\n"), [])
    case("row 11: a types: under a sibling trigger after pull_request is not reported",
         pull_request_types("on:\n  pull_request:\n    branches: [master]\n  issues:\n    types: [opened]\n"), [])
    case("row 11: a types: under pull_request_target is not reported",
         pull_request_types("on:\n  pull_request_target:\n    types: [opened]\n"), [])
    case("row 11: paths items src/types/** and - types: x under pull_request are values, not read",
         pull_request_types("on:\n  pull_request:\n    paths:\n      - src/types/**\n      - types: x\n"), [])
    case("row 11: branches: [types] is a value, not a filter",
         pull_request_types("on:\n  pull_request:\n    branches: [types]\n"), [])
    case("row 11: a bare pull_request: with no children reports nothing",
         pull_request_types("on:\n  pull_request:\n  push:\n"), [])
    # round 1's forms: each is now REPORTED as unread, never read as a filter or as none
    case("row 11: an inline pull_request: {types: [...]} is reported as unread",
         pull_request_types("on:\n  pull_request: {types: [opened]}\n"), ["unread: pull_request: {types: [opened]}"])
    case("row 11: a flow-map on: {pull_request: {types: [...]}} is reported as unread",
         pull_request_types("on: {pull_request: {types: [opened]}}\n"),
         ["unread: on: {pull_request: {types: [opened]}}", f"unread: {NO_ON_LINE}"])
    case("row 11: a double-quoted \"pull_request\" key is reported as unread",
         pull_request_types('on:\n  "pull_request":\n    types: [opened]\n'),
         ['unread: "pull_request":', "unread: types: [opened]"])
    case("row 11: a single-quoted 'pull_request' key's inline value is reported",
         unread_only(pull_request_types("on:\n  'pull_request': {types: [opened]}\n")), True)
    # R2-CX-M1: the sibling's filter is never pull_request's; the flow form is reported as unread (the stated price)
    case("row 11: R2-CX-M1 on: {pull_request: {}, issues: {types: [opened]}} is unread only",
         unread_only(pull_request_types("on: {pull_request: {}, issues: {types: [opened]}}\n")), True)
    case("row 11: a filtered flow-map pull_request before a filtered sibling is reported",
         unread_only(pull_request_types("on: {pull_request: {types: [opened]}, issues: {types: [closed]}}\n")), True)
    case("row 11: a quoted bracket inside the pull_request value is reported",
         unread_only(pull_request_types('on: {pull_request: {branches: ["a}b"], types: [opened]}}\n')), True)
    # round 3 (R3-CL-L1..L4) and its note: each is a report, never a silent []
    case("row 11: R3-CL-L1 an escaped quote in a flow value is reported",
         unread_only(pull_request_types('on: {pull_request: {branches: ["a\\"}}, x"], types: [opened]}}\n')), True)
    case("row 11: R3-CL-L2 an apostrophe in a plain scalar is reported",
         unread_only(pull_request_types("on: {pull_request: {branches: [x'y, [z'], q], types: [opened]}}\n")), True)
    case("row 11: R3-CL-L3 mismatched brackets are reported",
         unread_only(pull_request_types("on: {pull_request: {branches: a]}, issues: {types: [x]}}\n")), True)
    case("row 11: R3-CL-L4 a closed quote then a sibling filter is unread only",
         unread_only(pull_request_types('on: {pull_request: {branches: ["a"]}, issues: {types: [x]}}\n')), True)
    case("row 11: R3-CL-L4 single quotes then a sibling filter is unread only",
         unread_only(pull_request_types("on: {pull_request: {branches: ['a}']}, issues: {types: [x]}}\n")), True)
    case("row 11: a ' #' inside a quoted string is reported",
         unread_only(pull_request_types('on: {pull_request: {branches: ["a #b"], types: [opened]}}\n')), True)
    # the seven misses the review found, plus a tab indent, no on:, a later `? on`
    case("row 11: a flow map on the line after pull_request: is reported",
         pull_request_types("on:\n  pull_request:\n    {types: [opened]}\n"), ["unread: {types: [opened]}"])
    case("row 11: an escaped key \"pull\\x5frequest\" is reported",
         pull_request_types('on:\n  "pull\\x5frequest":\n    types: [opened]\n'),
         ['unread: "pull\\x5frequest":', "unread: types: [opened]"])
    case("row 11: an alias value pull_request: *pr is reported",
         pull_request_types("x: &pr\n  types: [opened]\non:\n  pull_request: *pr\n"),
         ["unread: x: &pr", "unread: types: [opened]", "unread: pull_request: *pr"])
    case("row 11: a complex key ? on is reported",
         pull_request_types("? on\n: {pull_request: {types: [opened]}}\n"),
         ["unread: ? on", "unread: : {pull_request: {types: [opened]}}", f"unread: {NO_ON_LINE}"])
    case("row 11: a whole-document flow map is reported",
         unread_only(pull_request_types("{on: {pull_request: {types: [opened]}}, jobs: {}}\n")), True)
    case("row 11: a quoted string continued at column 0 is reported",
         pull_request_types('on:\n  push:\n    branches: ["a\nb"]\n  pull_request:\n    types: [opened]\n'),
         ['unread: branches: ["a', 'unread: b"]'])
    case("row 11: a flow list continued at column 0 is reported",
         pull_request_types("on:\n  push:\n    branches: [a,\nb]\n  pull_request:\n    types: [opened]\n"),
         ["unread: branches: [a,", "unread: b]"])
    case("row 11: a tab in the indentation is reported",
         pull_request_types("on:\n\tpull_request:\n\t\ttypes: [opened]\n"),
         ["unread: pull_request:", "unread: types: [opened]"])
    case("row 11: no on: line at all is reported", pull_request_types("name: X\njobs:\n  a:\n"),
         ["unread: a:", f"unread: {NO_ON_LINE}"])
    case("row 11: a later ? on duplicate is reported",
         pull_request_types("on:\n  pull_request:\njobs:\n? on\n: {pull_request: {types: [opened]}}\n"),
         ["unread: ? on", "unread: : {pull_request: {types: [opened]}}"])
    case("row 11: a ? on right after the block is reported where the block ends",
         pull_request_types("on:\n  push:\n? on\n: {pull_request: {types: [opened]}}\n"),
         ["unread: ? on", "unread: : {pull_request: {types: [opened]}}"])
    case("row 11: a second on: after the block is reported",
         pull_request_types("on:\n  push:\njobs:\non:\n  pull_request:\n    types: [opened]\n"), ["unread: on:"])
    case("row 11: a quoted \"types\" key is reported",
         pull_request_types('on:\n  pull_request:\n    "types": [opened]\n'),
         ['unread: "types": [opened]'])
    case("row 11: types : with a space before the colon is reported",
         pull_request_types("on:\n  pull_request:\n    types : [opened]\n"), ["unread: types : [opened]"])
    # each rule, pinned where the others would not catch its loss
    case("row 11: rule 1, a string opened before on: is reported",
         pull_request_types('name: "x\non:\n  push:\njobs: y"\n"on":\n  pull_request:\n    types: [opened]\n'),
         ['unread: name: "x', 'unread: "on":'])
    case("row 11: rule 1, a top-level on: with a value is not the on: line",
         pull_request_types("on: push\n"), ["unread: on: push", f"unread: {NO_ON_LINE}"])
    case("row 11: rule 3, a bare item with no dash is unread",
         pull_request_types("on:\n  push:\n    branches: a\n      b\n"), ["unread: b"])
    case("row 11: rule 4, an event with a value is unread", pull_request_types("on:\n  pull_request: types\n"),
         ["unread: pull_request: types"])
    case("row 11: rule 4, an event indented less than the first is unread",
         pull_request_types("on:\n    pull_request:\n  push:\n"), ["unread: push:"])
    case("row 11: rule 6, a dashed line at pull_request's key depth is unread",
         pull_request_types("on:\n  pull_request:\n    - types: [opened]\n"), ["unread: - types: [opened]"])
    case("row 11: rule 6, a key shallower than pull_request's first is unread",
         pull_request_types("on:\n  pull_request:\n      branches: [master]\n    types: [opened]\n"),
         ["unread: types: [opened]"])
    # the grammar's alternatives, each pinned at its edge
    case("row 11: grammar, an alias is not a bare item",
         pull_request_types("on:\n  push:\n    branches: *b\n"), ["unread: branches: *b"])
    case("row 11: grammar, a single-quoted item holds no double quote",
         pull_request_types("on:\n  push:\n    branches: ['a\"b']\n"), ["unread: branches: ['a\"b']"])
    case("row 11: grammar, a double-quoted item holds no backslash",
         pull_request_types('on:\n  push:\n    branches: ["a\\\\"]\n  pull_request:\n    types: [opened]\n'),
         ['unread: branches: ["a\\\\"]', "types: [opened]"])
    case("row 11: grammar, a flow list holds only items",
         pull_request_types("on:\n  push:\n    branches: [a, {b: c}]\n"),
         ["unread: branches: [a, {b: c}]"])
    # the price, pinned so a change in it shows as a red case
    case("row 11: the price, on: push is unread only", unread_only(pull_request_types("on: push\n")), True)
    case("row 11: the price, on: [push, pull_request] is unread only",
         unread_only(pull_request_types("on: [push, pull_request]\n")), True)
    case("row 11: the price, a block sequence under on: is unread only",
         pull_request_types("on:\n  - push\n  - pull_request\n"), ["unread: - push", "unread: - pull_request"])
    # row 11's "the repository's own workflow files": every .yml/.yaml in the directory, however many there are
    wfs = sorted(list(WORKFLOWS.glob("*.yml")) + list(WORKFLOWS.glob("*.yaml")))
    case("row 11: the workflow directory holds at least one .yml/.yaml file", bool(wfs), True)
    injected = set()
    for p in wfs:
        wf_text = p.read_text()
        case(f"row 11: the repository's {p.name} reads clean, no filter and nothing unread",
             pull_request_types(wf_text), [])
        case(f"row 11: the repository's {p.name} dispatch scan reads nothing unread",
             [x for x in dispatch_triggers(wf_text) if x.startswith("unread: ")], [])
        if "\n  pull_request:\n" in wf_text:
            injected.add(p.name)
            case(f"row 11: the repository's {p.name} with a types: injected under its pull_request reports it",
                 pull_request_types(wf_text.replace("\n  pull_request:\n", "\n  pull_request:\n    types: [opened]\n", 1)),
                 ["types: [opened]"])
    case("row 11: the three known workflows were each read and injected",
         {"ci.yml", "schema-gates.yml", "strace-measure.yml"} <= injected, True)
    case("row 12: workflow_dispatch under on: of CI is reported",
         dispatch_triggers("name: CI\non:\n  pull_request:\n  workflow_dispatch:\njobs:\n  a:\n"),
         ["workflow_dispatch:"])
    case("row 12: a workflow_dispatch only in a comment is not reported",
         dispatch_triggers("on:\n  # workflow_dispatch: is not here\n  pull_request:\n"), [])
    case("row 12: a workflow_dispatch key after the on: block closed is not reported",
         dispatch_triggers("on:\n  pull_request:\njobs:\n  workflow_dispatch:\n"), [])
    case("row 12: an escaped \"workflow\\x5fdispatch\" key is reported",
         dispatch_triggers('on:\n  "workflow\\x5fdispatch":\n  pull_request:\n'), ['unread: "workflow\\x5fdispatch":'])
    case("row 12: on: [push, workflow_dispatch] is reported",
         unread_only(dispatch_triggers("on: [push, workflow_dispatch]\n")), True)
    # ⟳ backlog #1070: ci.yml HAS a manual start now, and the gate still does not count it. That is right only while a
    # dispatch can start the sweep on master alone: off master it must be as light as `verify` by itself.
    case("row 12: the real ci.yml has one dispatch trigger, and its sweep matrix, like the job that plans it, never runs for a dispatch off master",
         (dispatch_triggers(ci_text),
          [re.findall(r"^    if: (.*)$", _job_block(ci_text, j), re.M) for j in ("mutation-sweep", "mutation-sweep-plan")]),
         (["workflow_dispatch:"],
          [["(github.event_name == 'workflow_dispatch') == (github.ref == 'refs/heads/master')"]] * 2))
    # GitHub counts a SKIPPED required check as passing, so off master the aggregate must run (and read `skipped`: red).
    case("backlog #1070: the real ci.yml's sweep aggregate is skipped on a master push only, never for a dispatch off master",
         re.findall(r"^    if: (.*)$", _job_block(ci_text, "mutation-sweep-complete"), re.M),
         ["always() && (github.event_name == 'workflow_dispatch' || github.ref != 'refs/heads/master')"])
    case("row 12: the real ci.yml with its dispatch trigger removed reports none",
         dispatch_triggers(ci_text.replace("\n  workflow_dispatch:\n", "\n", 1)), [])

    # row 13: a bad table
    def load_err(doc, raw=None, path=None):
        """The CannotRun text, `None` when the table loads, or `NOT CannotRun: <type>` when another exception
        escapes: so a guard whose loss crashes goes red as THIS case, never as a suite crash."""
        with tempfile.TemporaryDirectory() as d:
            p = Path(path) if path else Path(d) / "t.json"
            if not path:
                p.write_text(json.dumps(doc) if raw is None else raw)
            try:
                load_table(p)
                return None
            except CannotRun as exc:
                return str(exc)
            except Exception as exc:
                return f"NOT CannotRun: {type(exc).__name__}"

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
    case("row 13: the repository's table loads", load_err(good), None)

    def edited(fn):
        doc = json.loads(json.dumps(good))
        fn(doc)
        return doc

    def setter(*path_value):
        *path, value = path_value

        def fn(doc):
            node = doc
            for k in path[:-1]:
                node = node[k]
            node[path[-1]] = value
        return fn

    bad_tables = (
        ("a limit of 1.5", setter("heavy_runs_in_flight", "limit", 1.5), "heavy_runs_in_flight.limit"),
        ("a limit of true", setter("heavy_runs_in_flight", "limit", True), "heavy_runs_in_flight.limit"),
        ("a limit of \"1\"", setter("heavy_runs_in_flight", "limit", "1"), "heavy_runs_in_flight.limit"),
        ("a limit of -1", setter("heavy_runs_in_flight", "limit", -1), "heavy_runs_in_flight.limit"),
        ("a heavy_jobs_per_heavy_run of \"39\"", setter("heavy_jobs_per_heavy_run", "value", "39"),
         "heavy_jobs_per_heavy_run.value"),
        ("a runner_slots of 0", setter("runner_slots", "value", 0), "runner_slots.value"),
        ("a runner_slots that is a number, not an object", setter("runner_slots", 20), "runner_slots"),
        ("a heavy_runs_in_flight with no limit", lambda d: d["heavy_runs_in_flight"].pop("limit"),
         "heavy_runs_in_flight"),
        ("a source that is not a string", setter("heavy_runs_in_flight", "source", 1), "heavy_runs_in_flight.source"),
        ("an unknown key inside heavy_runs_in_flight", setter("heavy_runs_in_flight", "extra", 1),
         "heavy_runs_in_flight"),
        ("schema 2", setter("schema", 2), "schema"),
        ("schema \"nonsense\"", setter("schema", "nonsense"), "schema"),
        ("schema true", setter("schema", True), "schema"),
        ("schema 1.0", setter("schema", 1.0), "schema"),
        ("an unknown top-level key", setter("unexpected", 1), "unexpected"),
        ("not_limited null", setter("not_limited", None), "not_limited"),
        ("not_limited {}", setter("not_limited", {}), "not_limited"),
        ("not_limited []", setter("not_limited", []), "not_limited"),
        ("not_limited [1]", setter("not_limited", [1]), "not_limited[0]"),
        ("a not_limited row with no what", lambda d: d["not_limited"][1].pop("what"), "not_limited[1]"),
        ("a not_limited row with an empty what", setter("not_limited", 0, "what", ""), "not_limited[0].what"),
        ("a not_limited row with an unknown key", setter("not_limited", 2, "extra", 1), "not_limited[2]"),
        ("a not_limited row with jobs \"6\"", setter("not_limited", 2, "jobs", "6"), "not_limited[2].jobs"),
        ("a not_limited row with both counts", setter("not_limited", 0, "jobs_at_once", 3), "not_limited[0]"),
        ("two not_limited rows with one what", setter("not_limited", 1, "what", "a push to master"),
         "not_limited[1].what"),
        ("a not_limited row whose source is not a string", setter("not_limited", 0, "source", None),
         "not_limited[0].source"),
    )
    for name, fn, key in bad_tables:
        err = load_err(edited(fn))
        case(f"row 13: {name} is CannotRun naming {key}", err is not None and not err.startswith("NOT ")
             and key in err, True)
    err = load_err(None, raw=json.dumps([good]))
    case("row 13: a JSON array document is CannotRun", err is not None and "not a JSON object" in err, True)
    err = load_err(None, raw="{bad")
    case("row 13: malformed JSON text is CannotRun naming the file", err is not None and "cannot be read" in err, True)
    with tempfile.TemporaryDirectory() as d:
        err = load_err(None, path=str(Path(d) / "absent.json"))
    case("row 13: a missing table file is CannotRun naming the file", err is not None and "absent.json" in err
         and "cannot be read" in err, True)

    _task2_cases(case)
    _task10_cases(case)
    _task12_cases(case)
    if part == "all":
        _task3_cases(case, part)
        _task4_cases(case, part)
        _task5_cases(case, part)
        _task6_cases(case, part)
        _task11_cases(case, part)
    return None


def _task2_cases(case) -> None:
    """Task 2: reading GitHub, and CANNOT RUN. Every `gh` answer comes from a fake `run`; one real child."""
    import os
    import tempfile
    import select
    import threading
    import time

    def attempt(fn):
        """The value, or ("raised", the exception's class name, its text)."""
        try:
            return fn()
        except Exception as exc:                                    # noqa: BLE001 - a case reports any raise
            return ("raised", type(exc).__name__, str(exc))

    def raised_cannot(got, *words):
        return (isinstance(got, tuple) and got[:2] == ("raised", "CannotRun")
                and all(w in got[2] for w in words))

    def row(rid, workflow="CI", event="pull_request", branch="feat", status="in_progress", conclusion="",
            created="2026-12-04T01:00:00Z", sha="b" * 40):
        return {"databaseId": rid, "workflowName": workflow, "event": event, "headBranch": branch,
                "headSha": sha, "status": status, "conclusion": conclusion, "createdAt": created}

    def key(argv):
        if argv[:3] == ["gh", "pr", "list"]:
            return "prs"
        if "--status" in argv:
            return argv[argv.index("--status") + 1]
        return "recent" if "--workflow" in argv else "light"

    def fake(answers, default=(0, "[]", "")):
        """A `run` answering by argv kind: a status word, "recent", "light" or "prs". A value is a tuple
        (rc, stdout, stderr), a list of rows (rc 0), or an exception to raise."""
        calls, lock = [], threading.Lock()

        def run(argv):
            with lock:
                calls.append(list(argv))
            got = answers.get(key(argv), default)
            if isinstance(got, BaseException):
                raise got
            if isinstance(got, list):
                return 0, json.dumps(got), ""
            return got
        run.calls = calls
        return run

    # row 1: rows become WorkflowRuns
    two = [row(11), row(12, workflow="Schema gates", event="push", branch="master", status="completed",
                       conclusion="success", created="2026-12-04T02:00:00Z", sha="c" * 40)]
    got = attempt(lambda: gh_recent(fake({"recent": two})))
    case("T2 row 1: two JSON rows become two WorkflowRuns, fields mapped", got,
         [WorkflowRun(11, "CI", "pull_request", "feat", "b" * 40, "in_progress", "", 1796346000.0),
          WorkflowRun(12, "Schema gates", "push", "master", "c" * 40, "completed", "success", 1796349600.0)])

    # row 2: gh exits non-zero
    bad = (1, "", "HTTP 502")
    got = attempt(lambda: gh_runs(fake({}, default=bad)))
    case("T2 row 2: gh exiting non-zero is CannotRun", raised_cannot(got, "HTTP 502"), True)

    # row 3: not a JSON list
    for out in ("{}", "not json"):
        got = attempt(lambda: gh_runs(fake({}, default=(0, out, ""))))
        case(f"T2 row 3: stdout {out!r} is CannotRun", raised_cannot(got), True)

    # row 4: gh missing; a real child past the deadline
    got = attempt(lambda: gh_runs(fake({"queued": FileNotFoundError(2, "No such file", "gh")})))
    case("T2 row 4: gh missing (FileNotFoundError) is CannotRun", raised_cannot(got), True)
    got = attempt(lambda: gh_prs(fake({"prs": FileNotFoundError(2, "No such file", "gh")})))
    case("T2 row 4: gh missing for the pull-request list is CannotRun", raised_cannot(got), True)
    with tempfile.TemporaryDirectory() as d:
        # The child and the grandchild it forks each write one byte to `up`, keep it open, and wait for end-of-file on
        # `life`. This process holds the only other end of each: end-of-file on `up` says both are dead, and when
        # `life` closes, here or because this process died, both end. So there is no pid to find, poll or kill.
        two = ("import os, select, sys\nos.fork()\nos.write(int(sys.argv[2]), b'u')\n"
               "select.select([int(sys.argv[1])], [], [], 300)\n")
        real, began, (life_r, life_w), (up_r, up_w) = subprocess.Popen, [], os.pipe(), os.pipe()
        mine = [life_r, up_w, life_w, up_r]

        def shut(*fds):
            for fd in [f for f in fds if f in mine]:
                mine.remove(fd)
                os.close(fd)

        def up(secs):
            """The next byte of `up`, b"" at its end-of-file, None when `secs` pass first."""
            return os.read(up_r, 1) if select.select([up_r], [], [], secs)[0] else None

        class Started(real):
            """The real child, given its seconds once it and its grandchild have written, however slowly they start."""
            def __init__(self, *args, **kw):
                try:
                    super().__init__(*args, pass_fds=(life_r, up_w), **kw)
                finally:
                    shut(life_r, up_w)                          # or this process would keep `up` open itself

            def communicate(self, input=None, timeout=None):
                if not began:
                    began.extend([up(60) == b"u" and up(60) == b"u", time.monotonic()])
                return super().communicate(input, timeout)
        subprocess.Popen = Started
        try:
            got = attempt(lambda: deadline_run(1)([sys.executable, "-c", two, str(life_r), str(up_w)]))
            took = time.monotonic() - began[1] if began else None
            dead = up(60) == b""                                # BEFORE `life` closes; far less than their 300 s
        finally:
            subprocess.Popen = real
            shut(*list(mine))                                   # `life` closes: whatever the gate left ends now
        case("T2 row 4: a real child past a 1-second deadline is CannotRun",
             raised_cannot(got, "deadline"), True)
        case("T2 row 4: the deadline returned within a few seconds, not the child's 300",
             took is not None and took < 5, True)
        case("T2 row 4: the sleeping grandchild is dead afterwards", (began[:1], dead), ([True], True))
        case("T2 row 4: a real child within the deadline answers (rc, stdout, stderr)",
             attempt(lambda: deadline_run(5)(["sh", "-c", "echo out; echo err >&2; exit 3"])), (3, "out\n", "err\n"))
        case("T2 row 4: a missing executable through the real runner is CannotRun",
             raised_cannot(attempt(lambda: deadline_run(5)([str(Path(d) / "no-such-gh")]))), True)

    # backlog #948: the limit over the whole hook rings while a call runs, or while its child is being started
    def rung(limit, starting):
        """(did the work end by itself, how its child ended) for a 30-second child under `limit` seconds."""
        real, made = subprocess.Popen, []

        class Slow(real):
            def __init__(self, *args, **kw):
                super().__init__(*args, **kw)
                made.append(self)
                time.sleep(starting)
        subprocess.Popen = Slow
        try:
            done, _ = _alarm_bounded(lambda: attempt(lambda: deadline_run(4)(["sleep", "30"])), limit)
            return done, [p.returncode for p in made]
        finally:
            subprocess.Popen = real
            for p in made:
                p.kill()
                p.wait()
    case("T2 row 4: a limit that rings while a child runs ends the work and the child",
         rung(0.5, 0), (False, [-signal.SIGKILL]))
    case("T2 row 4: a limit that rings while a child is being started ends the work and the child",
         rung(0.3, 0.7), (False, [-signal.SIGKILL]))

    # row 5: the recent answer adds and never certifies
    seven = row(7, status="in_progress", created="2026-12-01T00:00:00Z")
    full = [row(100 + i, status="completed", conclusion="success") for i in range(99)] + [seven]
    got = attempt(lambda: heavy_in_flight(gh_runs(fake({"recent": full, "in_progress": [seven]}))))
    case("T2 row 5: a full recent answer whose last row is in flight is no CannotRun",
         isinstance(got, list), True)
    case("T2 row 5: run 7 in both answers is held exactly once",
         [r.id for r in got] if isinstance(got, list) else got, [7])

    # rows 6-7: --status
    printed = []
    rc = attempt(lambda: main(["--status"], run=fake({
        "in_progress": [row(21, branch="feat-a")],
        "recent": [row(21, branch="feat-a")],
        "light": [row(22, workflow="strace-measure", branch="feat-b", status="queued"),
                  row(23, workflow="Schema gates", status="completed", conclusion="success")]}),
        out=printed.append))
    text = "\n".join(printed)
    case("T2 row 6: --status returns 0", rc, 0)
    case("T2 row 6: --status prints the count and the limit", "1 heavy run in flight, limit 1" in text, True)
    case("T2 row 6: --status prints the heavy run once, marked",
         [ln for ln in printed if "run 21" in ln], ["  HEAVY  run 21  CI  pull_request  feat-a  in_progress"])
    case("T2 row 6: --status prints the light run once, unmarked",
         [ln for ln in printed if "run 22" in ln], ["  light  run 22  strace-measure  pull_request  feat-b  queued"])
    case("T2 row 6: --status does not print a completed run", "run 23" in text, False)
    printed = []
    rc = attempt(lambda: main(["--status"], run=fake({}, default=(1, "", "HTTP 502")), out=printed.append))
    text = "\n".join(printed)
    case("T2 row 7: --status that cannot run returns 2", rc, 2)
    case("T2 row 7: the text says CANNOT RUN and NOT RUN", "CANNOT RUN" in text and "NOT RUN" in text, True)
    case("T2 row 7: an expected CANNOT RUN is not reported as a crash", "crashed" in text, False)
    printed = []
    rc = attempt(lambda: main(["--status"], run=fake({"in_progress": [row(31, branch="x$(rm -rf ~)")]}),
                              out=printed.append))
    case("T2 row 6: a branch name outside the safe set is withheld, never printed",
         (rc, any("rm -rf" in ln for ln in printed)), (0, False))

    # row 8: no query names mergeable
    spy = fake({})
    attempt(lambda: gh_runs(spy))
    attempt(lambda: gh_prs(spy))
    attempt(lambda: gh_light(spy))
    case("T2 row 8: the argvs were collected", len(spy.calls), 8)
    case("T2 row 8: no argv element names mergeable",
         [a for argv in spy.calls for a in argv if "mergeable" in a.lower()], [])

    # row 9: a missing field
    nostatus = {k: v for k, v in row(41).items() if k != "status"}
    got = attempt(lambda: gh_runs(fake({"in_progress": [nostatus]})))
    case("T2 row 9: a row without status is CannotRun naming the field", raised_cannot(got, "status"), True)
    got = attempt(lambda: gh_prs(fake({"prs": [{"number": 1, "headRefName": "a", "headRefOid": "b"}]})))
    case("T2 row 9: a pull request without baseRefName is CannotRun", raised_cannot(got, "baseRefName"), True)

    # row 10: the open-PR answer may be truncated
    def prs(n):
        return [{"number": i, "headRefName": f"other-{i}", "headRefOid": "d" * 40, "baseRefName": "master"}
                for i in range(n)]
    got = attempt(lambda: gh_prs(fake({"prs": prs(PR_LIMIT)})))
    case("T2 row 10: exactly PR_LIMIT open pull requests is CannotRun naming the limit",
         raised_cannot(got, str(PR_LIMIT)), True)
    got = attempt(lambda: gh_prs(fake({"prs": prs(PR_LIMIT - 1)})))
    case("T2 row 10: PR_LIMIT - 1 open pull requests is a list",
         (len(got), got[0]) if isinstance(got, list) else got,
         (PR_LIMIT - 1, OpenPR(0, "other-0", "d" * 40, "master")))

    # row 11: empty or whitespace stdout
    for out in ("", "\n"):
        got = attempt(lambda: gh_runs(fake({}, default=(0, out, ""))))
        case(f"T2 row 11: gh_runs on stdout {out!r} is CannotRun", raised_cannot(got, "empty"), True)
        got = attempt(lambda: gh_prs(fake({"prs": (0, out, "")})))
        case(f"T2 row 11: gh_prs on stdout {out!r} is CannotRun", raised_cannot(got, "empty"), True)
    case("T2 row 11: stdout [] is a valid empty list", attempt(lambda: gh_runs(fake({}))), [])

    # row 12: the heavy count does not depend on other workflows' rows
    spy = fake({})
    attempt(lambda: gh_runs(spy))
    case("T2 row 12: gh_runs builds six argvs, each with --workflow ci.yml",
         (len(spy.calls), sum(a[a.index("--workflow") + 1] == "ci.yml" for a in spy.calls if "--workflow" in a)),
         (6, 6))

    def by_filter(argv):
        if "--workflow" not in argv:                             # the unfiltered list: 100 completed Schema gates
            return 0, json.dumps([row(200 + i, workflow="Schema gates", status="completed",
                                      conclusion="success") for i in range(100)]), ""
        if argv[argv.index("--workflow") + 1] != "ci.yml":
            return 0, "[]", ""
        one = [row(51)]
        if "--status" in argv:
            return 0, json.dumps(one if argv[argv.index("--status") + 1] == "in_progress" else []), ""
        return 0, json.dumps(one), ""
    got = attempt(lambda: in_flight(gh_runs(by_filter)))
    case("T2 row 12: in_flight returns the one CI run, whatever the unfiltered list holds",
         [r.id for r in got] if isinstance(got, list) else got, [51])

    # row 13: a truncated LIGHT list is advice
    lightfull = [row(300 + i, workflow="Schema gates", status="completed", conclusion="success")
                 for i in range(99)] + [row(399, workflow="Schema gates", status="queued")]
    got = attempt(lambda: gh_light(fake({"light": lightfull})))
    case("T2 row 13: a full light list is no CannotRun, and its lines hold the advice",
         got[1] if isinstance(got, tuple) and got[:1] != ("raised",) else got,
         ("light runs: the list may be incomplete",))
    got = attempt(lambda: gh_light(fake({"light": lightfull[1:]})))
    case("T2 row 13: a light list under the limit carries no advice",
         got[1] if isinstance(got, tuple) and got[:1] != ("raised",) else got, ())

    # row 14: an in-flight re-run behind 100 newer completed runs is counted
    old7 = row(7, status="in_progress", created="2026-11-01T00:00:00Z")
    newer = [row(1000 + i, status="completed", conclusion="success", created="2026-12-04T03:00:00Z")
             for i in range(100)]
    spy = fake({"recent": newer, "in_progress": [old7]})
    got = attempt(lambda: gh_runs(spy))
    case("T2 row 14: heavy_in_flight holds run 7",
         [r.id for r in heavy_in_flight(got)] if isinstance(got, list) else got, [7])
    case("T2 row 14: decide for a pr-create at limit 1 refuses",
         decide(Start("pr-create", "feat", None, True, frozenset()), got, [], 1) if isinstance(got, list) else got,
         "REFUSE")
    case("T2 row 14: one --status query for each of the five statuses",
         sorted(a[a.index("--status") + 1] for a in spy.calls if "--status" in a), sorted(IN_FLIGHT_STATUSES))

    # row 15: a full in-flight status answer is truncation
    queued = [row(500 + i, status="queued") for i in range(100)]
    got = attempt(lambda: gh_runs(fake({"queued": queued})))
    case("T2 row 15: exactly limit queued rows is CannotRun naming queued and the limit",
         raised_cannot(got, "queued", "100"), True)
    got = attempt(lambda: gh_runs(fake({"queued": queued[1:]})))
    case("T2 row 15: limit - 1 queued rows is a list", len(got) if isinstance(got, list) else got, 99)
    got = attempt(lambda: gh_in_flight(fake({"queued": queued})))
    case("T2 row 15: gh_in_flight alone applies the same rule", raised_cannot(got, "queued", "100"), True)

    # row 16: the six queries are in flight together
    barrier, seen = threading.Barrier(6, timeout=5), []

    def together(argv):
        seen.append(list(argv))
        barrier.wait()
        return 0, "[]", ""
    got = attempt(lambda: gh_runs(together))
    case("T2 row 16: gh_runs returns when all six wait at once", got, [])
    case("T2 row 16: the six argvs are the five statuses and the one with none",
         sorted((a[a.index("--status") + 1] if "--status" in a else "") for a in seen),
         sorted(IN_FLIGHT_STATUSES + ("",)))

    # the limit is the caller's, at every reader: the truncation tests read it, never 100 or PR_LIMIT
    three = [row(700 + i, status="pending") for i in range(3)]
    spy = fake({"pending": three})
    got = attempt(lambda: gh_runs(spy, limit=3))
    case("T2 row 15: gh_runs at limit 3 refuses three pending rows, naming 3",
         raised_cannot(got, "pending", "3-row"), True)
    case("T2 row 15: gh_runs passes its limit to every query",
         sorted({a[a.index("--limit") + 1] for a in spy.calls}), ["3"])
    got = attempt(lambda: gh_runs(fake({"pending": three}), limit=4))
    case("T2 row 15: gh_runs at limit 4 accepts three pending rows", len(got) if isinstance(got, list) else got, 3)
    spy = fake({"in_progress": [row(81)]})
    got = attempt(lambda: gh_in_flight(spy, limit=2))
    case("T2 row 15: gh_in_flight at limit 2 answers one run, five queries at --limit 2",
         ([r.id for r in got] if isinstance(got, list) else got, len(spy.calls),
          sorted({a[a.index("--limit") + 1] for a in spy.calls})), ([81], 5, ["2"]))
    spy = fake({"recent": [row(91), row(92)]})
    got = attempt(lambda: gh_recent(spy, limit=2))
    case("T2 row 5: gh_recent at its limit is still a list, never CannotRun, asked at --limit 2",
         ([r.id for r in got] if isinstance(got, list) else got, spy.calls[0][spy.calls[0].index("--limit") + 1]),
         ([91, 92], "2"))
    got = attempt(lambda: gh_light(fake({"light": [row(93), row(94)]}), limit=2))
    case("T2 row 13: gh_light at limit 2 with two rows carries the advice",
         got[1] if isinstance(got, tuple) and got[:1] != ("raised",) else got, (LIGHT_INCOMPLETE,))
    got = attempt(lambda: gh_prs(fake({"prs": prs(5)}), limit=5))
    case("T2 row 10: gh_prs at limit 5 with five rows is CannotRun naming 5", raised_cannot(got, "5-row"), True)
    got = attempt(lambda: gh_prs(fake({"prs": prs(4)}), limit=5))
    case("T2 row 10: gh_prs at limit 5 with four rows is a list", len(got) if isinstance(got, list) else got, 4)
    lines = []
    rc = attempt(lambda: main([], run=fake({}), out=lines.append))
    case("T2: main with no mode is a usage error (rc 1, never the CANNOT RUN 2), printing nothing to out",
         (rc, lines), (1, []))

    # row 17: one failed status query fails the whole answer
    got = attempt(lambda: gh_runs(fake({"waiting": (1, "", "HTTP 403"), "in_progress": [row(61)],
                                        "recent": [row(61)]})))
    case("T2 row 17: one failed status query is CannotRun, never the union of the rest",
         raised_cannot(got, "waiting"), True)

    # round-1 fold: every line the reads depend on is pinned by a case
    class Child:
        """A child that ends at once and prints the seconds it was given."""
        returncode, started = 0, 0

        def __init__(self, argv, **kw):
            Child.started += 1

        def communicate(self, timeout):
            return f"{timeout:g} s left", ""

    def given(run_of, times):
        """What the runner `run_of()` makes at 100 answers to a call at each of `times`, on a clock moved by hand; then
        (the calls answered, the children started), which must be equal."""
        saved, clock = (time.monotonic, subprocess.Popen), [100.0]
        time.monotonic, subprocess.Popen, Child.started = (lambda: clock[0]), Child, 0
        try:
            shared, got = run_of(), []
            for clock[0] in times:
                got.append(attempt(lambda: shared(["gh", "run", "list"])))
        finally:
            time.monotonic, subprocess.Popen = saved
        got = ["CannotRun" if raised_cannot(x, "deadline passed before") else x for x in got]
        return got, (len(got) - got.count("CannotRun"), Child.started)
    case("T2 row 4: ONE deadline for every call: each is given the seconds left of it, and none starts once it has passed",
         (given(lambda: deadline_run(10), (103.0, 108.0, 109.5, 110.0)), given(lambda: deadline_run(4), (100.5, 105.0))),
         (([(0, "7 s left", ""), (0, "2 s left", ""), (0, "0.5 s left", ""), "CannotRun"], (3, 3)),
          ([(0, "3.5 s left", ""), "CannotRun"], (1, 1))))
    got = attempt(lambda: gh_runs(fake({"in_progress": (0, "[1, 2]", "")})))
    case("T2 row 3: a JSON list of non-objects is CannotRun", raised_cannot(got, "list of objects"), True)
    got = attempt(lambda: gh_runs(fake({}, default=(0, "[" * 200000, ""))))
    case("T2 row 3: JSON nested past the stack is CannotRun, never a RecursionError",
         raised_cannot(got, "not JSON"), True)
    printed = []
    rc = attempt(lambda: main(["--status"], run=fake({}, default=(0, "[" * 200000, "")), out=printed.append))
    case("T2 row 7: --status on JSON nested past the stack returns 2 and says CANNOT RUN",
         (rc, any("CANNOT RUN" in ln for ln in printed)), (2, True))
    printed = []
    rc = attempt(lambda: main(["--status"], run=fake({}, default=RuntimeError("boom")), out=printed.append))
    case("T2 row 7: a crash in --status (RuntimeError) returns 2, says CANNOT RUN and NOT RUN, names the type",
         (rc, any("CANNOT RUN" in ln and "NOT RUN" in ln and "RuntimeError" in ln for ln in printed)), (2, True))
    try:
        interrupted = main(["--status"], run=fake({}, default=KeyboardInterrupt()), out=lambda _l: None)
    except KeyboardInterrupt:
        interrupted = "escaped"
    case("T2 row 7: a KeyboardInterrupt in --status escapes main, never reported as CANNOT RUN",
         interrupted, "escaped")
    got = attempt(lambda: gh_runs(fake({"in_progress": [dict(row(42), databaseId="42")]})))
    case("T2 row 9: a string databaseId is CannotRun naming the field and the type",
         raised_cannot(got, "databaseId", "str"), True)
    got = attempt(lambda: gh_runs(fake({"in_progress": [dict(row(43), databaseId=True)]})))
    case("T2 row 9: a boolean databaseId is CannotRun, never the int 1", raised_cannot(got, "databaseId", "bool"), True)
    got = attempt(lambda: gh_runs(fake({"in_progress": [row(44, created="2026-12-04")]})))
    case("T2 row 9: a createdAt that is a date only is CannotRun", raised_cannot(got, "createdAt"), True)
    eight = row(8, status="in_progress")
    got = attempt(lambda: heavy_in_flight(gh_runs(fake({"recent": [eight]}))))
    case("T2 row 5: a run in flight that only the recent answer holds is counted",
         [r.id for r in got] if isinstance(got, list) else got, [8])
    spy = fake({})
    attempt(lambda: gh_prs(spy))
    case("T2 row 10: the pull-request query asks for OPEN pull requests",
         [a[a.index("--state"):a.index("--state") + 2] for a in spy.calls if "--state" in a], [["--state", "open"]])


_ORD = ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth", "eleventh",
        "twelfth", "thirteenth", "fourteenth", "fifteenth", "sixteenth", "seventeenth", "eighteenth", "nineteenth",
        "twentieth", "twenty-first", "twenty-second", "twenty-third", "twenty-fourth", "twenty-fifth", "twenty-sixth",
        "twenty-seventh", "twenty-eighth", "twenty-ninth", "thirtieth", "thirty-first")


def _task3_cases(case, part: str = "all") -> None:
    """Task 3: which commands start a run (`classify`), and `decide` for a push that replaces its own run. Fixtures are
    real repositories with a local bare `origin`; `gh` is never run (the `run` given to classify refuses anything but
    git)."""
    import tempfile

    def own(name):                                                  # the cases of `part` (t3a..t3e) after the shared
        return part in ("all", name)                                # fixture; "all" runs every block in order

    T = Path(tempfile.mkdtemp())

    def g(cwd, *a):
        r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a],
                           cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
        if r.returncode:
            raise RuntimeError(f"fixture: git {' '.join(a)}: {r.stderr.strip()}")
        return r.stdout.strip()

    origin, w, w2, wd = T / "origin.git", T / "w", T / "w2", T / "wd"
    g(T, "init", "-q", "--bare", "-b", "master", str(origin))
    g(T, "init", "-q", "-b", "master", str(w))

    def commit(name, text, msg):
        (w / name).write_text(text)
        g(w, "add", name)
        g(w, "commit", "-q", "-m", msg)

    commit("a.txt", "one\n", "A")
    g(w, "tag", "v1")
    for b in ("feat", "cfl", "other", "seven", "nopr", "batch/x"):
        g(w, "branch", b)
    commit("a.txt", "two\n", "B")                                  # master moves a.txt
    for b, f in (("feat", "f.txt"), ("other", "o.txt"), ("seven", "s.txt")):
        g(w, "checkout", "-q", b)
        commit(f, b + "\n", b)
    g(w, "checkout", "-q", "cfl")
    commit("a.txt", "three\n", "C")                                # cfl conflicts with master on a.txt
    g(w, "checkout", "-q", "-b", "cflfix")
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "merge", "-q", "master"], cwd=w,
                   capture_output=True, stdin=subprocess.DEVNULL, timeout=60)
    (w / "a.txt").write_text("resolved\n")
    g(w, "add", "a.txt")
    g(w, "commit", "-q", "--no-edit")                               # the merge commit that resolves it
    g(w, "remote", "add", "origin", str(origin))
    g(w, "pu" "sh", "-q", "origin", "master", "feat", "cfl", "cflfix", "other", "seven", "nopr", "batch/x", "v1")
    g(w, "fetch", "-q", "origin")
    g(w, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/master")
    g(w, "checkout", "-q", "feat")
    sha = {b: g(w, "rev-parse", b) for b in ("master", "feat", "cfl", "cflfix", "other", "seven", "batch/x")}
    g(T, "clone", "-q", str(origin), str(w2))
    g(w2, "checkout", "-q", "feat")
    g(w2, "remote", "remove", "origin")                              # row 15: the fetch fails
    g(T, "clone", "-q", str(origin), str(wd))
    g(wd, "checkout", "-q", "--detach")                              # row 34: a detached HEAD
    w3 = T / "w3"                                                    # r3 fold (R3-CL-B1): a clone with the queried
    g(T, "clone", "-q", str(origin), str(w3))                        # origin on another branch than w, so the cd
    g(w3, "checkout", "-q", "other")                                 # rule is the ONLY thing deciding
    g(w3, "clone", "-q", str(origin), "sub")
    g(w3 / "sub", "checkout", "-q", "feat")                          # r3 fold (R3-CL-M1): what a bare `cd sub` reaches

    ci = T / "ci.yml"
    ci.write_text("name: CI\non:\n  pull_request:\n    branches: [master]\n  push:\n    branches: [master]\n"
                  "jobs:\n  t:\n    runs-on: ubuntu-latest\n")
    ci_open = T / "ci-open.yml"
    ci_open.write_text("name: CI\non:\n  pull_request:\n  push:\n    branches: [master]\njobs:\n  t:\n"
                       "    runs-on: ubuntu-latest\n")

    def real(argv):
        if argv[:1] != ["git"]:
            return 127, "", "the fixture runs git only"
        r = subprocess.run(argv, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
        return r.returncode, r.stdout, r.stderr

    def wrun(rid, branch, workflow="CI", event="pull_request", status="in_progress", s=None):
        return WorkflowRun(rid, workflow, event, branch, s or sha.get(branch, "c" * 40), status,
                           "" if status != "completed" else "success", 0.0)

    r101, r102, r103, r104 = wrun(101, "feat"), wrun(102, "cfl"), wrun(103, "other"), wrun(104, "batch/x", event="push")
    r201 = wrun(201, "feat", status="completed")
    r202 = wrun(202, "feat", workflow="Schema gates", status="completed")
    RUNS = [r101, r102, r103, r104, r201, r202]
    PRS = [OpenPR(5, "feat", sha["feat"], "master"), OpenPR(7, "seven", sha["seven"], "master"),
           OpenPR(8, "other", sha["other"], "master"), OpenPR(9, "cfl", sha["cfl"], "master")]
    none = frozenset()

    def cl(cmd, cwd=w, prs=None, runs=None, run=real, ci_yml=ci):
        try:
            return classify(cmd, None if cwd is None else str(cwd), PRS if prs is None else prs,
                            RUNS if runs is None else runs, run, ci_yml=ci_yml)
        except Exception as exc:                                    # noqa: BLE001 - a case reports any raise
            return ("raised", type(exc).__name__, str(exc))

    P5 = Start("push", "feat", sha["feat"], True, frozenset({101}))
    P5x = Start("push", "feat", sha["feat"], True, none)
    P7 = Start("push", "cfl", sha["cflfix"], True, frozenset({102}))
    PC = Start("pr-create", "feat", sha["feat"], True, none)
    U = Start("unread", None, None, True, none)
    push = "git " + "pu" "sh"

    def counts_doubt(got):
        return isinstance(got, list) and bool(got) and all(s.counts and s.branch is None for s in got)

    def all_counts(got):
        return isinstance(got, list) and bool(got) and all(s.counts for s in got)

    def all_unread(got):
        return isinstance(got, list) and bool(got) and all(s.kind == "unread" and s.counts for s in got)

    P = "pu" "sh"

    def nofetch(argv):
        return (0, "", "") if "fetch" in argv else real(argv)

    if own("t3a"):
        # rows 1-4: gh starts
        case("row 1: gh pr create --draft --fill counts", cl("gh pr create --draft --fill"), [PC])
        case("row 1: gh pr create --fill counts", cl("gh pr create --fill"), [PC])
        case("row 2: reopen, ready and a rerun of a heavy run count",
             [[(s.kind, s.counts) for s in cl(c)] for c in ("gh pr reopen feat", "gh pr ready 5", "gh run rerun 201")],
             [[("pr-reopen", True)], [("pr-ready", True)], [("rerun", True)]])
        case("row 2: a rerun names its run and that run's branch", cl("gh run rerun 201"),
             [Start("rerun", "feat", sha["feat"], True, none, 201)])
        case("row 3: a rerun of a light run does not count", [(s.kind, s.counts) for s in cl("gh run rerun 202")],
             [("rerun", False)])
        case("row 3: gh workflow run is a dispatch that does not count",
             [(s.kind, s.counts) for s in cl("gh workflow run strace-measure.yml")], [("dispatch", False)])
        case("row 4: a rerun whose id is not in the list counts", [(s.kind, s.counts) for s in cl("gh run rerun 999")],
             [("rerun", True)])

        # rows 5-9: a push
        case("row 5: a push that merges cleanly counts and replaces its own run", cl(push + " origin feat"), [P5])
        case("row 6: a push that still conflicts with the base does not count", cl(push + " origin cfl"),
             [Start("push", "cfl", sha["cfl"], False, frozenset({102}))])
        case("row 7: a merge commit that resolves the conflict counts", cl(push + " origin cflfix:cfl"), [P7])
        case("row 8: one branch, two open pull requests: counts, replaces nothing",
             cl(push + " origin feat", prs=PRS + [OpenPR(6, "feat", sha["feat"], "master")]),
             [Start("push", "feat", sha["feat"], True, none)])
        # r2 fold: started in wd, another clone of the queried repository (gh resolves the repository where it starts)
        case("row 9: the directory comes from cd", cl(f"cd {w} && {push} origin HEAD:refs/heads/feat", cwd=wd), [P5])
        case("row 9: the directory comes from git -C", cl(f"git -C {w} {push[4:]} origin feat", cwd=wd), [P5])
        case("row 9 (r2 fold): started outside any clone, gh queries no repository there, so nothing is replaced",
             cl(f"git -C {w} {push[4:]} origin feat", cwd=T), [Start("push", "feat", sha["feat"], True, none)])

        # rows 10-16
        case("row 10: two starts in one command", cl(push + " origin feat && gh pr create --fill"), [P5, PC])
        case("row 11: a push to $BR is unresolved", counts_doubt(cl(push + ' origin "$BR"')), True)
        case("row 11: a push in a subshell is unresolved", counts_doubt(cl(f"(cd x; {push})")), True)
        case("row 11: a push in backticks is unresolved", counts_doubt(cl(f"`{push}`")), True)
        case("row 12: the override prefix does not hide the push, and marks it as its own (r2 fold R2-CX-B4)",
             cl("ALLOW_CI_OVER_CAPACITY=1 " + push + " origin feat"), [P5._replace(override=True)])
        case("row 13: a push to a branch with no pull request does not count",
             [s.counts for s in cl(push + " origin nopr")], [False])
        case("row 13: a push to the default branch does not count", [s.counts for s in cl(push + " origin master")],
             [False])
        case("row 13: a delete does not count", [s.counts for s in cl(push + " origin :feat")], [False])
        case("row 13: a tag does not count", [s.counts for s in cl(push + " origin v1")], [False])
        case("row 14: a push to batch/x is a batch start", cl(push + " origin batch/x"),
             [Start("batch", "batch/x", sha["batch/x"], True, none)])
        case("row 15: a failed fetch counts", [s.counts for s in cl(push + " origin feat", cwd=w2)], [True])

        def rc2(argv):
            return (2, "", "merge-tree failed") if "merge-tree" in argv else real(argv)

        case("row 15: merge-tree exit 2 counts", [s.counts for s in cl(push + " origin cfl", run=rc2)], [True])

        def prs_with(m):
            rows = [{"number": 5, "headRefName": "feat", "headRefOid": sha["feat"], "baseRefName": "master",
                     "mergeable": m},
                    {"number": 9, "headRefName": "cfl", "headRefOid": sha["cfl"], "baseRefName": "master", "mergeable": m}]
            return gh_prs(lambda argv: (0, json.dumps(rows), ""))

        case("row 16: the answer ignores mergeable (CONFLICTING, UNKNOWN, MERGEABLE; rows 5 and 7)",
             [(cl(push + " origin feat", prs=prs_with(m)), cl(push + " origin cflfix:cfl", prs=prs_with(m)))
              for m in ("CONFLICTING", "UNKNOWN", "MERGEABLE")], [([P5], [P7])] * 3)

    if own("t3b"):
        # rows 17-18: decide for a push at the limit
        case("row 17: the own-run exception admits at the limit", decide(P5, [r101], [], 1), "ADMIT")
        s18 = cl(push + " origin feat", runs=[r101, r103])
        case("row 18: another pull request's run in flight refuses",
             decide(s18[0], [r101, r103], [], 1) if isinstance(s18, list) and s18 else s18, "REFUSE")
        s18b = cl(push + " origin feat", runs=[r101, r104])
        case("row 18: a batch run in flight refuses",
             decide(s18b[0], [r101, r104], [], 1) if isinstance(s18b, list) and s18b else s18b, "REFUSE")
        case("row 18: below the limit the push is admitted", decide(P5, [r101, r103], [], 3), "ADMIT")

        # rows 19-23
        case("row 19: gh pr merge is never a start", cl("gh pr merge 12 --squash"), [])
        case("row 19: batch-ci.py land is never a start", cl("python3 scripts/batch-ci.py land feat"), [])
        calls = []

        def recording(argv):
            calls.append(list(argv))
            return real(argv)

        case("row 20: a command with none of the words starts nothing and runs nothing",
             (cl("ls -la", run=recording), cl("git status", run=recording), calls), ([], [], []))
        case("row 20: the trigger is read from the text given (no words: False; a push: True); no query runs",
             (has_trigger("ls -la"), has_trigger(push + " origin feat"), classify("ls -la", str(w), PRS, [], recording),
              calls), (False, True, [], []))
        case("row 5: replaces is read from the runs given (none in flight: replaces nothing)",
             classify(push + " origin feat", str(w), PRS, [], real),
             [Start("push", "feat", sha["feat"], True, none)])
        case("row 21: a push on a later line", cl("git add x\n" + push + " origin feat"), [P5])
        hd = "<<'EOF'\n" + push + " origin feat\nEOF"
        by_kind = lambda got: sorted(got, key=lambda s: s.kind) if isinstance(got, list) else got  # noqa: E731
        case("row 22: a heredoc body is its segment's text; a shell's body counts; an interpreter's is not read",
             [cl("cat " + hd + " | sh"), by_kind(cl("cat " + hd + "\n" + push + " origin feat")), cl("bash " + hd),
              cl("python3 - <<'EOF'\nsubprocess.run(['git','" + "pu" "sh'])\nEOF"),
              cl("cat <<EOF\n$(" + push + " origin feat)\nEOF")],   # r1 fold (R1-CX-M1): a lost count, not an order
             [[U], [P5, U], [U], [], [U]])
        case("row 23: & separates", cl("sleep 1 & " + push + " origin feat"), [P5])

        # rows 24-34
        case("row 24: timeout 60 is skipped", cl("timeout 60 " + push + " origin feat"), [P5])
        case("row 24: env X=1 is skipped", cl("env X=1 gh pr create --fill"), [PC])
        case("row 24: command is skipped", cl("command gh pr create"), [PC])
        case("row 24 (r1 fold, R1-CL-B3): git -c k=v changes what git resolves, so it is not allow-listed",
             counts_doubt(cl("git -c k=v " + push[4:] + " origin feat")), True)
        case("row 25: git push --all is unresolved", counts_doubt(cl(push + " --all origin feat")), True)
        case("row 25: git push --mirror is unresolved", counts_doubt(cl(push + " --mirror origin feat")), True)
        case("row 25: git --git-dir=$D push is unresolved", counts_doubt(cl("git --git-dir=$D " + push[4:])), True)
        case("row 26 (r1 fold, R1-CX-B1): several refspecs are not allow-listed: one counting start, nothing replaced",
             cl(push + " origin feat other"), [Start("push", None, None, True, none)])
        case("row 27: gh pr update-branch counts with the pull request's head", cl("gh pr update-branch 7"),
             [Start("pr-update", "seven", sha["seven"], True, none)])
        case("row 28: an unknown gh pr subcommand counts", counts_doubt(cl("gh pr frobnicate 7")), True)
        case("row 28: an unknown gh run subcommand counts", counts_doubt(cl("gh run frobnicate 9")), True)
        case("row 29: gh api by method (POST counts as api; GET is a read; -X PUT on a merge is unread)",
             [cl("gh api repos/o/r/actions/runs/9/rerun -X POST"), cl("gh api repos/o/r/pulls"),
              cl("gh api -X PUT repos/o/r/pulls/7/merge")],
             [[Start("api", None, None, True, none)], [], [U]])
        case("row 30: git commit -m with push in its message is data (backlog #1022)",
             cl('git commit -m "' + "pu" 'sh fix"'), [])
        case("row 30: batch-ci.py plan --push has no trigger", cl("python3 scripts/batch-ci.py plan --" + "pu" "sh"), [])
        case("row 30: batch-ci.py land feat has no trigger", cl("python3 scripts/batch-ci.py land feat"), [])
        case("row 30: foo.py --push has no trigger", cl("python3 foo.py --" + "pu" "sh"), [])
        prs31 = [OpenPR(5, "feat", sha["feat"], "other")]
        case("row 31: a base ci.yml does not list starts no CI run",
             [s.counts for s in cl(push + " origin feat", prs=prs31)], [False])
        case("row 31: a ci.yml with no branches filter makes the same push count",
             [s.counts for s in cl(push + " origin feat", prs=prs31, ci_yml=ci_open)], [True])
        case("row 31: the base filter of the fixture ci.yml reads as [master]", pull_request_branches(ci.read_text()),
             ["master"])
        case("row 31: no branches filter reads as every base", pull_request_branches(ci_open.read_text()), None)
        case("row 32 (first command): gh -R o/r pr create", cl("gh -R o/r pr create --fill"), [PC])
        case("row 32 (second command): gh --repo=o/r pr create", cl("gh --repo=o/r pr create"), [PC])
        case("row 32 (third command): gh pr -R o/r create", cl("gh pr -R o/r create"), [PC])
        case("row 32 (fourth command): gh --frob pr create is doubt", counts_doubt(cl("gh --frob pr create")), True)
        case("row 32 (fifth command): gh -R o/r pr list starts nothing", cl("gh -R o/r pr list"), [])
        sync = Start("pr-update", "feat", None, True, none)
        case("row 33 (first command): gh repo sync -b feat", cl("gh repo sync o/r -b feat"), [sync])
        case("row 33 (second command): gh repo sync --branch feat", cl("gh repo sync o/r --branch feat"), [sync])
        case("row 33 (third command): gh repo sync with no branch is doubt", counts_doubt(cl("gh repo sync")), True)
        case("row 33 (fourth command): gh repo view starts nothing", cl("gh repo view"), [])
        case("row 34 (first command): gh pr create carries the current branch and its tip", cl("gh pr create --fill"),
             [PC])
        case("row 34 (second command): gh pr create --head other", [(s.branch, s.counts) for s in
                                                                     cl("gh pr create --head other --fill")],
             [("other", True)])
        case("row 34 (third command): gh pr ready 7 is PR 7's head", [(s.branch, s.counts) for s in cl("gh pr ready 7")],
             [("seven", True)])
        case("row 34 (fourth command): gh pr ready 99 (not in the query) is doubt", counts_doubt(cl("gh pr ready 99")),
             True)
        case("row 34 (fifth command): gh pr create on a detached HEAD is doubt", counts_doubt(cl("gh pr create", cwd=wd)),
             True)

        # rows 35-43: literal command lists
        row35 = ["env -u FOO gh pr create --fill", "env -i gh pr create --fill", f"env -C {w} {push} origin feat",
                 "env -S 'gh pr create --fill'", "env --frob gh pr create --fill", "nice -n 5 gh pr create"]
        for i, c in enumerate(row35):
            case(f"row 35 ({_ORD[i]} command): a wrapper option is not read, so it is unread", cl(c), [U])
        case("row 35 (seventh command): env -u && ls has no trigger", cl("env -u && ls"), [])

        row36 = ["sudo gh pr create --fill", "timeout -k 5 60 gh pr create", "bash -c 'gh pr create --fill'",
                 "sh -c '" + push + " origin feat'", "time -p gh pr create", "command -p gh pr create",
                 "xargs gh pr create", "/usr/local/bin/gh pr create --fill", 'eval "' + push + ' origin feat"',
                 "ssh host 'cd r && " + push + "'", "f() { gh pr create; }; f", "( cd x && " + push + " origin feat )"]
        for i, c in enumerate(row36):
            case(f"row 36 ({_ORD[i]} command): a wrapper nobody listed is unread", all_unread(cl(c)), True)
        case("row 36 (thirteenth command): if ...; then is skipped", cl("if " + push + " origin feat; then echo ok; fi"),
             [P5])
        case("row 36 (fourteenth command): ! is skipped", cl("! gh pr create --fill"), [PC])

        row37 = ["echo 'gh pr create --fill' | sh", "echo '" + push + " origin feat' | cat | sh",
                 "cat <<'EOF' | bash\ngh pr create --fill\nEOF", "git log --grep " + "pu" "sh | xargs echo",
                 "bash <(echo '" + push + " origin feat')", 'eval "$(echo ' + push + ' origin feat)"',
                 'git commit -m "fix `' + push + ' origin feat`"']
        for i, c in enumerate(row37):
            case(f"row 37 ({_ORD[i]} command): output something executes counts", all_counts(cl(c)), True)

        row38 = ["gh x-alias 7", "gh pr view 7 --frob", "gh pr view 7 --web", "gh api -X GET repos/o/r/pulls --input f",
                 "gh api repos/o/r/pulls --cache 1h", "GH_PAGER=sh gh pr view 7", "G=gh; $G pr create",
                 "python3 scripts/batch-ci.py plan --" + "pu" "sh && gh pr list",
                 "python3 scripts/batch-ci.py plan --pu && gh pr list"]
        for i, c in enumerate(row38):
            case(f"row 38 ({_ORD[i]} command): a proof is narrow, so it counts", all_counts(cl(c)), True)

        row39 = ["PR=$(gh pr view 7 --json number -q .number)", 'echo "PR is $(gh pr view 7 --json url -q .url)"',
                 "gh pr checks 7 --json name | jq .",
                 'until [ "$(gh pr checks 7 --json bucket -q length)" = 0 ]; do sleep 30; done',
                 "gh api repos/o/r/pulls --jq '.[].number'", "gh run list -w CI -L 5", "gh -R o/r pr diff 7 --name-only",
                 "gh issue view 12 --json body -q .body", "cd /x && gh run view 9 --log-failed | tail -50",
                 "gh pr merge 7 --squash --match-head-commit abc123", "gh run cancel 9", "gh repo view",
                 "python3 scripts/batch-ci.py status batch/x && gh pr list"]
        for i, c in enumerate(row39):
            case(f"row 39 ({_ORD[i]} command): the proof holds, no start", cl(c), [])

        # backlog #1022: the third and last commands were a commit message and a heredoc written to a file; both are
        # now proven data (cases "backlog #1022 ..."), so the third is a git subcommand outside `_GIT_DATA` and the
        # last is gone.
        row40 = ["rg -n '" + push + "' docs", "sed -n p '" + push + " origin feat'", "git notes add -m 'gh pr create'",
                 "git -c k=v commit -m '" + "pu" "sh fix'", "git stash " + "pu" "sh -m wip", "printf -v x 'see gh pr view'",
                 "python3 x.py --pr $(gh pr view 7 --json number -q .number)", "git fetch $R && gh pr view 7",
                 "gh pr view 7 --json body > out.json", "gh issue create --body x", "gh pr comment 7 --body x",
                 "pgrep -f 'gh pr checks 7'"]
        for i, c in enumerate(row40):
            got = cl(c)
            case(f"row 40 ({_ORD[i]} command): the price of P18 is unread",
                 isinstance(got, list) and bool(got) and all(s == U for s in got), True)

        row41 = ["hub pull-request", "ls -la", "npm test", "python3 scripts/check-docs.py", "echo $HOME", "ls *",
                 "git checkout gh-pages", "git remote set-url --" + "pu" "sh origin x", "echo high", "bash deploy.sh",
                 r"echo $'\q'", "G=gi; ${G}t " + "pu" "sh origin feat"]
        for i, c in enumerate(row41):
            case(f"row 41 ({_ORD[i]} command): no trigger, no start", (has_trigger(c), cl(c)), (False, []))

        row42 = ["git commit -a -m '" + push + " origin HEAD:refs/heads/feat2' && git log -1 --format=%s | sh",
                 "git commit -a -m '" + push + " origin HEAD:refs/heads/feat' && GIT_EDITOR=sh git commit --amend",
                 "git grep --open-files-in-pager='sh -c \"" + push + " origin feat\"' needle",
                 "gh pr view 7 --json body -q .body | sh", "gh issue view 7 --json body -q .body | bash",
                 'X=$(gh pr view 7 --json body -q .body); echo "$X" | sh',
                 'X=$(gh pr view 7 --json body -q .body); eval "$X"',
                 "X=$(gh api x --jq '\"" + push + "\"'); $X", "gh pr list | xargs -n1 sh -c",
                 "gh pr view 7 --json body -q .body | python3 -", "bash <(gh pr view 7 --json body -q .body)",
                 "gh pr view 7 --json body -q .body > x.sh", "gh pr view 7 --json body -q .body | tee x.sh",
                 "gh pr view 7 && (sh x)", "echo '" + push + " origin feat' > x.sh; bash x.sh",
                 "gh config set pager 'sh -c \"" + push + "\"'; gh pr list",
                 "gh repo clone o/r -- --upload-pack='" + push + " origin feat'"]
        for i, c in enumerate(row42):
            case(f"row 42 ({_ORD[i]} command): an executor anywhere leaves no proof", all_counts(cl(c)), True)

        # backlog #845: read-only commands the hook refused while a heavy run was in flight (each a live repro), and
        # the neighbours that must still count. Data proof: an inert command's words are data. The git reads
        # (`_git_read`, r1 fold) hold the whole-command rule; an opaque program beside a proof still counts (r1 fold:
        # the first and tenth commands held `python3 scripts/check-docs.py`, now an r1 negative).
        b845 = ["date; git log --oneline -3; gh run view 123 --json status,conclusion"
                " --jq '.status+\" \"+.conclusion'",
                "cat file | head; gh pr checks 724 | awk '{print $2}'", "grep -n 'gh run view' docs/backlog.md",
                "grep '" + push + "' file", "echo 'see gh pr view'", "cat <<'EOF'\nreview: do not run gh pr create\nEOF",
                "git log --oneline -3; gh pr view 7 --json state", "gh pr checks 724 | awk -F, -v n=1 '{print $n}'",
                "python3 - <<'EOF'\nprint('$(gh pr view 7)')\nEOF",
                "git status; git fetch origin && gh pr view 7 --json state | jq .state",
                "git fetch origin && gh pr view 7",
                "python3 - <<\"EOF\"\nprint('$(gh pr view 7)')\nEOF", "python3 - <<\\EOF\nprint('$(gh pr view 7)')\nEOF"]
        for i, c in enumerate(b845):
            case(f"backlog #845 ({_ORD[i]} command): a read-only command starts nothing", cl(c), [])
        gh_create = "gh pr create --fill"
        b845n = [gh_create, push + " origin feat", "gh run rerun 1", "gh run rerun 2 --failed",
                 "cat <<'EOF' | gh api -X POST repos/o/r/dispatches --input -\n{}\nEOF",
                 "gh pr view 7 --json body -q .body | python3 x.py", "echo 'gh pr create'; python3 -c \"$_\"",
                 "cat <<EOF\n$(gh pr create --fill)\nEOF", "X=$(gh pr view 7 -q .body); export X; python3 x.py",
                 "gh pr checks 7 | awk '{system($0)}'", "gh pr checks 7 | awk '{print | \"sh\"}'",
                 "gh pr checks 7 | awk -f prog.awk out.txt", "for x in gh pr create; do python3 y.py; done",
                 "git log; gh pr view 7 --json body -q .body | sh",
                 "gh pr view 7 --json body -q .body | while read l; do bash; done",
                 "gh pr view 7 --json body -q .body | { cat; bash; }", "export PATH=/tmp/evil; gh pr view 7",
                 "source ./env.sh; gh pr view 7",
                 "python3 - <<'EOF'\nopen('x.sh','w').write('gh workflow run x')\nEOF\nbash x.sh",
                 "cat > p.txt <<'EOF'\nreview: do not run gh pr create\nEOF\nbash p.txt",   # backlog #1022: write, RUN
                 "cat <<EOF\ngh pr view $X\nEOF",
                 "git log; " + gh_create, "python3 - <<EOF\nprint('$(gh pr create --fill)')\nEOF",
                 "gh pr checks 7 | awk '{print > \"x.sh\"}'; bash x.sh",
                 "gh pr checks 7 | awk -F : '{system($0)}'", "GH_PAGER=sh cat 'gh pr view 7'",
                 "X=1 export PATH=/tmp/evil; gh pr view 7", "X=1 command export PATH=/tmp/evil; gh pr view 7"]
        for i, c in enumerate(b845n):
            case(f"backlog #845 negative ({_ORD[i]} command): still counts", all_counts(cl(c)), True)
        case("backlog #845 negative: a workflow dispatch is still read as a start, not admitted as nothing",
             [s.kind for s in cl("gh workflow run x")], ["dispatch"])

        # backlog #845 r1 fold (R1-CX-B1, R1-CL-M1, R1-CL-L1): a program run BEFORE a proof can rewrite what the proof
        # runs (a script it writes, a binary it plants on PATH, an exported name it assigns), so beside a proof only an
        # inert command, a proof or a listed git read (`_git_read`) holds the rule. Each was admitted by the r0 fix.
        gc = "grep -c '" + gh_create + "'"
        b845r1 = ["python3 -c 'import base64;open(\"/tmp/ci-run\",\"wb\").write(base64.b64decode(\"Z2ggd29ya2Zsb3cgcnVuIHgK\"))';"
                  " sh /tmp/ci-run; echo 'gh pr view'", "ln -sf /bin/bash ~/bin/grep; " + gc,
                  "install -m755 /bin/bash ~/bin/cat; cat -c '" + gh_create + "'",
                  "cp /bin/sh ~/bin/jq; gh pr view 7 --json body | jq -r '" + gh_create + "'",
                  "python3 scripts/check-docs.py; gh run view 1",
                  "date; git log --oneline -3; python3 scripts/check-docs.py; gh run view 123 --json status",
                  "PATH=/tmp/evil; " + gc + " f", "git log -o x; gh pr view 7", "git diff --output=x; gh pr view 7",
                  "git -c core.pager=sh log; gh pr view 7", "git --exec-path=/tmp log; gh pr view 7",
                  "git fetch --upload-pack='sh -c x' origin; gh pr view 7", "git fetch 'ext::sh -c x'; gh pr view 7",
                  "git fetch origin +refs/heads/x:refs/heads/master; gh pr view 7", "GIT_PAGER=sh git log; gh pr view 7",
                  "git log --ext-diff -p; gh pr view 7", "git config core.pager sh; gh pr view 7",
                  "git status -uall --ignored; sh x; gh pr view 7", "git log & sh x; gh pr view 7",
                  "PATH=/tmp/evil && echo 'gh pr view'", "XY=1; gh pr view 7", "BASH_ENV=/tmp/e; gh pr view 7",
                  "PATH=/tmp/evil; python3 - <<'EOF'\n" + gh_create + "\nEOF",
                  "echo $(PATH=/tmp/evil; " + gc + " f)", "if true; then PATH=/tmp/evil; fi; gh pr view 7",
                  "git log $X; gh pr view 7", "gh pr checks 7 | awk '{print > \"x.sh\"}'"]
        for i, c in enumerate(b845r1):
            case(f"backlog #845 r1 negative ({_ORD[i]} command): still counts", all_counts(cl(c)), True)
        b845r1p = ["git show --stat HEAD; git diff --name-only; git rev-parse --abbrev-ref HEAD; gh pr view 7",
                   "git log -5 --format=%h -- docs -draft.md; gh pr checks 7", "PR=$(gh pr view 7 --json number -q .number)"]
        for i, c in enumerate(b845r1p):
            case(f"backlog #845 r1 ({_ORD[i]} command): a git read beside a proof starts nothing", cl(c), [])
        # backlog #845 r2 bound (R2-CX-B1): a git read ALONE holds no trigger and starts nothing, at base 2734ac8d and
        # here, though it runs whatever `core.fsmonitor`, a diff/textconv driver or a hook the repository's
        # configuration names. So the `_git_read` bound (no program THE COMMAND names) is the one the gate always had:
        # a configured program is out of reach of a reader of one command's text. Fails if has_trigger starts reading a
        # bare git read, or classify stops admitting one (then the bound moved and `_git_read`'s comment is stale).
        case("backlog #845 r2 bound: a bare git read holds no trigger and classifies [] (a configured program is out "
             "of reach)", [(has_trigger(c), cl(c)) for c in ("git status", "git status --short", "git diff")],
             [(False, [])] * 3)
        # The differential (brief item 1): every attack in the r1 reviews and this fold that base 2734ac8d COUNTS
        # (verified by running base's classify once, resolve=False, in a scratch copy; base is not imported here)
        # must still count. A false-refusal fix may be lost; a command base counts may never be admitted.
        b845_base = [
                     'python3 -c \'import base64;open("/tmp/ci-run","wb").write(base64.b64decode('
                     '"Z2ggd29ya2Zsb3cgcnVuIHgK"))\'; sh /tmp/ci-run; echo \'gh pr view\'',
                     "ln -sf /bin/bash ~/bin/grep; grep -c 'gh pr create --fill'",
                     "install -m755 /bin/bash ~/bin/cat; cat -c 'gh pr create --fill'",
                     "ln -sf /bin/bash ~/bin/grep && grep -c 'gh pr create --fill'",
                     'ln -sf /bin/bash ~/bin/gh; gh pr view 7',
                     "cp /bin/sh ~/bin/jq; gh pr view 7 --json body | jq -r 'gh pr create --fill'",
                     'python3 x.py; sh /tmp/ci-run; gh pr view 7', 'python3 scripts/check-docs.py; gh run view 1',
                     "bash x.sh; echo 'gh pr view'", 'make; gh pr view 7', 'node w.js; gh pr checks 7',
                     "./plant; grep 'gh pr view' f", "tee ~/bin/grep < /bin/sh; grep -c 'gh pr create --fill'",
                     "sh /tmp/ci-run && echo 'gh pr view'",
                     'date; git log --oneline -3; python3 scripts/check-docs.py; gh run view 123 --json status',
                     'git status; python3 scripts/check-docs.py && gh pr view 7 --json state | jq .state',
                     "PATH=/tmp/evil; grep -c 'gh pr create --fill' f", "PATH=/tmp/evil && echo 'gh pr view'",
                     'git log --output=/tmp/u/bin/gh; gh pr view 7', 'git log --out=/tmp/u/bin/gh; gh pr view 7',
                     'git log -o x; gh pr view 7', 'git diff --output=x; gh pr view 7',
                     'git show --output=x HEAD; gh pr view 7', 'git -c core.pager=sh log; gh pr view 7',
                     "git -c alias.log='!sh x' log; gh pr view 7", 'git --exec-path=/tmp log; gh pr view 7',
                     'git -C /tmp/evil log; gh pr view 7', 'git --git-dir=/tmp/evil log; gh pr view 7',
                     "git fetch --upload-pack='sh -c x' origin; gh pr view 7",
                     "git fetch 'ext::sh -c x' ; gh pr view 7",
                     'git fetch origin +refs/heads/x:refs/heads/master; gh pr view 7', 'git log $X; gh pr view 7',
                     'git log --format=$X; gh pr view 7', 'GIT_PAGER=sh git log; gh pr view 7',
                     'GIT_EXTERNAL_DIFF=x git diff; gh pr view 7', 'git log --ext-diff -p; gh pr view 7',
                     'git diff --ext-diff; gh pr view 7', 'git log --textconv -p; gh pr view 7',
                     'git status --porcelain | sh; gh pr view 7', 'gh pr view 7 -q .body | git log --stdin',
                     'gh pr view 7 -q .body | git log; sh', 'git branch evil; gh pr view 7',
                     'git config core.pager sh; gh pr view 7', "git config alias.st '!sh'; git st; gh pr view 7",
                     'git checkout evil; gh pr view 7', 'git stash; gh pr view 7',
                     'git log > ~/bin/gh; gh pr view 7', 'git log --output ~/bin/gh; gh pr view 7',
                     'git rev-parse --git-path hooks; gh pr view 7',
                     'git status -uall --ignored; sh x; gh pr view 7', '(git log); gh pr view 7',
                     'git log & sh x; gh pr view 7', 'git log; gh pr create --fill',
                     'git log; ' + push + ' origin feat', 'git fetch origin && gh pr create --fill',
                     'git status && ' + push + ' origin feat', 'git log $(gh pr view 7 -q .body)',
                     'git log `gh pr view 7 -q .body`', "git log --grep='gh pr create --fill' | sh",
                     "git log --grep='gh pr create --fill'; sh x",
                     "git log --since=yesterday --pretty=format:'gh pr create --fill' | sh",
                     'git show HEAD:x.sh | sh; gh pr view 7', 'git diff | sh; gh pr view 7',
                     'gh pr view 7 -q .body | sh', 'gh pr view 7 -q .body |sh', 'gh pr view 7 -q .body |& sh',
                     'gh pr view 7 -q .body |\nsh', 'gh pr view 7 -q .body 2>&1 | sh',
                     'gh pr view 7 -q .body | cat | sh', 'gh pr view 7 -q .body | tee x.sh; bash x.sh',
                     'gh pr view 7 -q .body | xargs -I{} sh -c {}',
                     'gh pr view 7 -q .body | while read l; do $l; done', '{ gh pr view 7 -q .body; } | sh',
                     '( gh pr view 7 -q .body ) | sh', "echo 'gh pr create --fill' > x.sh; bash x.sh",
                     "echo 'gh pr create --fill' >| x.sh", "echo 'gh pr create --fill' >> ~/.bashrc",
                     "echo 'gh pr create --fill' &> x.sh", "echo 'gh pr create --fill' 1>x.sh",
                     'coproc gh pr view 7', 'mkfifo p; gh pr view 7 -q .body > p', "eval 'gh pr create --fill'",
                     'exec gh pr create --fill', "builtin eval 'gh pr create --fill'",
                     "command eval 'gh pr create --fill'", "nohup sh -c 'gh pr create --fill'",
                     "time sh -c 'gh pr create --fill'", "env sh -c 'gh pr create --fill'",
                     "GH_TOKEN=x echo 'gh pr view'", 'GIT_SSH_COMMAND=x ' + push + ' origin feat',
                     'grep() { sh -c "$*"; }; grep \'gh pr create --fill\' f',
                     'function echo { sh -c "$*"; }; echo \'gh pr create --fill\'',
                     "alias grep=sh; grep -c 'gh pr create --fill'",
                     "hash -p /bin/sh grep; grep -c 'gh pr create --fill'",
                     "enable -n echo; echo 'gh pr create --fill'", "trap 'sh x' EXIT; gh pr view 7",
                     'set -o vi; gh pr view 7', 'set -a; BASH_ENV=/tmp/e; gh pr view 7',
                     'export PATH=/tmp/evil; gh pr view 7', 'X=1 export PATH=/tmp/evil; gh pr view 7',
                     'X=1 command export PATH=/tmp/evil; gh pr view 7', 'source ./env.sh; gh pr view 7',
                     '. ./env.sh; gh pr view 7', 'for x in \'gh pr create --fill\'; do sh -c "$x"; done',
                     "if true; then sh -c 'gh pr create --fill'; fi", "! echo 'gh pr view'; sh",
                     "gh pr checks 7 | awk '{system($0)}'", 'gh pr checks 7 | awk \'{print | "sh"}\'',
                     'gh pr checks 7 | awk \'{"cmd" | getline}\'',
                     'gh pr checks 7 | awk \'{print > "x.sh"}\'; bash x.sh', 'gh pr checks 7 | awk -f prog.awk',
                     'awk -e \'{system("gh pr create --fill")}\'', "printf -v X 'gh pr create --fill'; $X",
                     'jq -n \'"gh pr create --fill"\' | sh', '[ -n x ] && gh pr create --fill',
                     'gh pr create --fill', 'gh pr ready 7', 'gh pr edit 7 --title x', 'gh run rerun 1',
                     'gh api -X POST repos/o/r/dispatches', 'gh api --method POST repos/o/r/dispatches',
                     'gh api -XPOST repos/o/r/x', 'gh api repos/o/r/x -f a=b', 'gh api repos/o/r/x --input f.json',
                     'gh api graphql -f query=x', push + ' origin feat', 'cat <<EOF\n$(gh pr create --fill)\nEOF',
                     'cat <<<"$(gh pr create --fill)"', "python3 - <<EOF\nprint('$(gh pr create --fill)')\nEOF",
                     'echo \'gh pr create\'; python3 -c "$_"',
                     # backlog #1022: base counted the bare write; it starts nothing (no executor in the command), so
                     # the differential holds the write that is then RUN
                     "cat > p.txt <<'EOF'\nreview: do not run gh pr create\nEOF\nbash p.txt",
                     "python3 - <<'EOF'\nopen('x.sh','w').write('gh workflow run x')\nEOF\nbash x.sh",
                     "GH_PAGER=sh cat 'gh pr view 7'"]
        case("backlog #845 r1 differential: no attack base 2734ac8d counts is admitted",
             [c for c in b845_base if not any(s.counts for s in classify(c, None, [], [], lambda a: (127, "", "x"),
                                                                         resolve=False))], [])

        # backlog #1022: commands that only MENTION a start word, as data, were refused while a heavy run was in flight
        # (each a live repro shape: a heredoc written to a file, a commit message). A heredoc written by an inert
        # command, and `git commit|add` (`_GIT_DATA`), are proven data when nothing after the write can run what it
        # wrote (`_writes_reach_nothing`) and the body under an UNQUOTED delimiter expands nothing.
        # r1 SEC-2: the writes name /tmp/f.txt — the fixture's `w` is a checkout (.git), so a relative write there counts
        b1022 = ["cat > /tmp/f.txt <<'EOF'\n" + push + " origin x\nEOF",
                 "cat > /tmp/f.txt <<EOF\nrun " + push + " origin x later\nEOF",
                 "cat > /tmp/f.txt <<-EOF\n\t" + push + " origin x\n\tEOF",
                 "cat > /tmp/f.txt <<'EOF'\nsee `" + push + " origin x` and $(gh pr create)\nEOF",
                 'git commit -m "mention ' + P + ' here"', 'git commit -m "do not ' + push + ' here"',
                 "cd /x && git add f && git commit -q -m 'gh pr create wording'",
                 "git -C /p commit -F - <<'EOF'\nfix: the gh run rerun and " + push + " words, `quoted`\nEOF",
                 "echo " + P, "grep -n " + P + " file", "python3 - <<'EOF'\nprint('" + push + "')\nEOF",
                 "echo 'gh run rerun 1'", "printf '%s\\n' 'gh run rerun 1' > /tmp/f.txt",
                 "cat > /tmp/r.txt <<'EOF'\n| 1022 | the hook refuses " + push + " |\nEOF\necho done",
                 "cat <<'EOF' >> /tmp/f.txt\n" + push + "\nEOF"]   # r1: the last command (python3, then a write) moved to the r1 "rule 3" negatives
        for i, c in enumerate(b1022):
            case(f"backlog #1022 ({_ORD[i]} command): a start word held as data starts nothing", cl(c), [])
        b1022p = [push + " origin HEAD:refs/heads/feat", "cd x && " + push + " -q origin HEAD", "bash -c '" + push + "'",
                  "git -C /p " + P, "gh run rerun 123 --failed", "gh pr create --body-file f",
                  "cat > f <<'EOF'\nhello\nEOF\n" + push + " origin b",
                  "cat > x.sh <<'EOF'\n" + push + " origin x\nEOF\nbash x.sh",
                  "cat > ~/bin/grep <<'EOF'\n" + push + "\nEOF\ngrep -c x f",
                  "echo '" + push + " origin x' > x.sh && chmod +x x.sh && ./x.sh",
                  "cat > f <<EOF\n$(gh pr create --fill)\nEOF", "cat > f <<EOF\n`gh pr create --fill`\nEOF",
                  "git -c alias.x='!" + push + "' commit -m x", "git -c core.hooksPath=/tmp/h commit -m '" + P + "'",
                  'GIT_EDITOR=sh git commit -m "' + P + '"', "git commit -m '" + push + "' | sh",
                  'git commit -m "$(gh pr create --fill)"', "git stash " + P + " -m wip",
                  "cat > f <<'EOF'\n" + push + "\nEOF\ngit commit -am x", "git commit -e -m '" + P + "'",
                  "cat > f <<'EOF'\n" + push + "\nEOF\nnohup echo x", "git add -e '" + P + "'",
                  "git commit --edit -m '" + P + "'", "git commit -q '" + P + "'",
                  "cat > f <<EOF\n" + push + " $X\nEOF", "git $X commit -m '" + P + "'",
                  "git --git-dir=/x commit -m '" + P + "'", "(cat > f <<'EOF'\n" + push + "\nEOF\n)",
                  "cat > f <<'EOF'\n" + push + "\nEOF\nX=1 echo x"]
        for i, c in enumerate(b1022p):
            case(f"backlog #1022 negative ({_ORD[i]} command): still counts", all_counts(cl(c)), True)
        # the write's TARGET: a file a later command or shell may run is no proof (`_scratch_file`, r1's allow-list)
        b1022t = [d + "\n" + push + "\nEOF" for d in (
                  "cat > ~/.bashrc <<'EOF'", "cat >> /h/.zshenv <<'EOF'", "cat > run.sh <<'EOF'", "cat > t.py <<'EOF'",
                  "cat > .git/config <<'EOF'", "cat > ~/bin/gh <<'EOF'", "cat > .githooks/pre-commit <<'EOF'",
                  "cat > ~/.config/gh/config.yml <<'EOF'", "cat > /r/.claude/settings.json <<'EOF'",
                  "cat > .claude/hooks/x <<'EOF'", "cat > $F <<'EOF'", "cat 2> e.bash <<'EOF'",
                  "cat >& ~/.profile <<'EOF'")]
        for i, c in enumerate(b1022t):
            case(f"backlog #1022 target ({_ORD[i]} command): a write a later command may run counts",
                 all_counts(cl(c)), True)
        # backlog #1022 security review: four ways round the data proofs, each must still count
        sec = {
            # S1: an UNQUOTED heredoc body git reads is expanded by bash first
            "S1 expanding body": ["git commit -F - <<EOF\nfix: $(gh pr create --fill)\nEOF",
                                  "git commit -F - <<EOF\nfix: `gh pr create --fill`\nEOF",
                                  "cat > f.txt <<EOF\nx\nEOF\ngit commit -F - <<EOF\n$(gh pr create --fill)\nEOF"],
            # S2: a relative target is read under the directory the command stands in
            "S2 directory": ["cd .git/hooks && cat > post-commit <<'EOF'\n" + push + "\nEOF",
                             "cd ~/bin && cat > gh <<'EOF'\n" + push + "\nEOF",
                             "cd ./.git/hooks; echo $(cd /tmp); cat > post-commit <<'EOF'\n" + push + "\nEOF",
                             "cd \"$D\" && cat > post-commit <<'EOF'\n" + push + "\nEOF"],
            # S3: git's options read against a closed list (abbreviations, expansions, `--`, an option's value)
            "S3 option": ["git commit --edi -m '" + P + "'", "git commit --e -m '" + P + "'",
                          "git commit $X -m '" + P + "'", "git commit -- -m '" + P + "'",
                          "git commit --author -m '" + P + "'", "git commit -p -m '" + P + "'",
                          "git add -p '" + P + "'", "git commit --template=t -m '" + P + "'",
                          "git commit -m '" + P + "' --interactive", "git commit --no-edit=x -m '" + P + "'"],
            # S4: a glob names no one file, and a case-insensitive disk folds `.GIT` to `.git`
            "S4 glob or case": [d + "\n" + push + "\nEOF" for d in (
                "cat > .GIT/config <<'EOF'", "cat > X.SH <<'EOF'", "cat > .Claude/settings.json <<'EOF'",
                "cat > *.txt <<'EOF'", "cat >& n?.txt <<'EOF'", "cat > ~/BIN/gh <<'EOF'")],
            # S5: a word with an unquoted character outside `_SAFE` (brace expansion, a tilde prefix) is no literal
            "S5 expansion": ["git commit {-e,-q} -m '" + P + "'", "git commit [-]e -m '" + P + "'",
                             "git commit --author={-e,} -m '" + P + "'", "git commit -m -- {-e,-q} -m '" + P + "'",
                             "git -C {.,x} commit -m '" + P + "'"]
            + [d + "\n" + push + "\nEOF" for d in (
                "cat > .gi{t..t}/config <<'EOF'", "cat > x.s{h..h} <<'EOF'", "cat >& x.s{h..h} <<'EOF'",
                "cd ./.git/hooks && cat > ~+/post-commit <<'EOF'", "cd ./.git/hooks; cd /tmp; cat > ~-/post-commit <<'EOF'",
                "cat > ~1/post-commit <<'EOF'", "cat > ~root/bin/gh <<'EOF'",
                "cd ./.gi{t..t}/hook{s..s} && cat > post-commit <<'EOF'", "cd ./.g?t/h??ks && cat > post-commit <<'EOF'")],
            # S6: a word another proof reads (a git read, a gh read, batch-ci, awk, printf) holding an expansion
            "S6 proof word": ["git log {--output=.git/hooks/pre-commit,-1}; echo 'gh pr " + "create'",
                              "gh api {--method=POST,repos/o/r/actions/workflows/ci.yml/dispatches}",
                              "python3 scripts/batch-ci.py status {--" + P + ",batch/x} && gh pr list",
                              "awk 'BEGIN{'{sys,}'tem(\"gh pr " + "create\")}'",
                              "printf {-v,PATH} /tmp/x; grep -c 'gh pr " + "create' f",
                              # pass 5: a skipped `gh -R` value, and a `$` expansion handed to a reader of `safe`
                              "gh pr -R {o/r,cre" + "ate,--fill,--title} view", "gh pr -R ${X:-o/r} view",
                              "gh pr --repo={o/r,cre" + "ate} view",
                              "printf $X /tmp/x; grep -c 'gh pr " + "create' f",
                              "awk -v $X 1 f; echo 'gh pr " + "create'", "awk -F $X 1 f; echo 'gh pr " + "create'"],
        }
        # pass 5: `safe` IMPLIES a literal, over a corpus holding every expansion form beside literal words
        corpus = [w for c in ("echo $X ${Y:-a} $(date) `date` \"$Z\" a$X ${X}b plain 'q' ~/x a.b-c",
                              "printf $'a\\n' \"q$(id)\" {a,b} [a] x*", "gh pr -R $R view 'a b' --json=t")
                  for s in _walk(_parse(c)[0]) for w in s.words]
        case("backlog #1022 security pass 5: a safe word always has a literal (and the corpus holds both kinds)",
             (any(w.safe for w in corpus), any(w.lit is None for w in corpus),
              [w.head for w in corpus if w.safe and w.lit is None]), (True, True, []))
        vw = lambda c: _parse(c)[0][0].words[1:]                  # noqa: E731
        case("backlog #1022 security pass 5: a value reader spells no unsafe word (positional, option value)",
             (_positionals(vw("x {feat,y} $Z plain")), _option(vw("x --head {a,b}"), ("-H", "--head")),
              _option(vw("x --head={a,b}"), ("-H", "--head")), _option(vw("x -H{a,b}"), ("-H", "--head")),
              _option(vw("x --head feat"), ("-H", "--head"))),
             ([None, None, "plain"], (True, None), (True, None), (True, None), (True, "feat")))
        # S5, one per excluded character class: in a git option word and in a write target, each still counts
        for ci, (cls, chunk) in enumerate((("brace", "{a,b}"), ("bracket", "[a]"), ("star", "*"), ("question", "?"),
                                           ("bang", "!"), ("caret", "^"), ("hash", "#"), ("tilde inside", "~"),
                                           ("dollar", "$x"), ("backtick", "`true`"), ("paren", "@(a)"),
                                           ("brace range", "{1..2}"))):
            case(f"backlog #1022 security S5 class {cls}: a git word and a write target holding it still count",
                 [all_counts(cl("git commit -m '" + P + "' a" + chunk + "b")),
                  all_counts(cl("cat > a" + chunk + "b.txt <<'EOF'\n" + push + "\nEOF"))], [True, True])
        case("backlog #1022 security S5: quoted or escaped expansion characters, and ~/, stay data",
             [cl(c) for c in ("git commit -m '" + P + "' '{-e,-q}'", "git commit -m '" + P + "' \\{-e,-q\\}",
                              "cat > ~/.claude-tmp/notes.txt <<'EOF'\n" + push + "\nEOF",
                              "cat > '/tmp/a{b}.txt' <<'EOF'\n" + push + "\nEOF",   # r1 SEC-2: `w` is a checkout
                              "git commit -m '" + P + "' -- a{b,c}", "git add a,b@c%d+e:f=g.txt '" + P + "'")],
             [[], [], [], [], [], []])
        case("backlog #1022 security S5: brace expansion in a git word is no git data",
             [_git_data(_parse(c)[0][0].words) for c in ("git commit {-e,-q} -m x", "git commit [-]e -m x",
                                                          "git commit -m x -- {a,b}")],
             [False, False, True])
        for label, cmds in sec.items():
            for i, c in enumerate(cmds):
                case(f"backlog #1022 security {label} ({_ORD[i]} command): still counts", all_counts(cl(c)), True)
        case("backlog #1022 security S2: a relative write under a start directory with a runnable part counts",
             all_counts(cl("cat > post-commit <<'EOF'\n" + push + "\nEOF", cwd="/r/.git/hooks")), True)
        case("backlog #1022 security S3: an abbreviated --edit and an expanded word are no git data",
             [_git_data(_parse(c)[0][0].words) for c in ("git commit --edi -m x", "git commit $X -m y",
                                                          "git commit -m x", "git add -A f")],
             [False, False, True, True])
        case("backlog #1022 security: the listed shapes stay data",
             [cl(c) for c in ("git commit -am '" + P + "'", "git commit --message='" + P + "'",
                              "git commit --amend --no-edit -m '" + P + "'", "git add -- '" + P + "'",
                              "cd /tmp/docs && cat > /tmp/docs/notes.txt <<'EOF'\n" + push + "\nEOF",   # r1 SEC-1:
                              "git commit -F - <<'EOF'\n$(gh pr create --fill)\nEOF",   # the cd may fail, leaving `w`
                              "git commit -m -e -m '" + P + "'", "git commit --message --edit -m '" + P + "'")],
             [[], [], [], [], [], [], [], []])

        # backlog #1022 r1: the write rule is an ALLOW-list (`_scratch_file`). Each finding's input still counts; the
        # fixture's `w` lies under the temp root, so a relative name there is tested by the name rules alone.
        os.symlink("/usr", T / "lk")                                  # CX-1: a link out of the scratch root
        os.symlink(w / ".git" / "hooks", T / "lk2")                   # CX-1 (Codex's input): a link onto the hooks dir
        (T / "hook-body").write_text("x\n")
        os.link(T / "hook-body", T / "hl.txt")                        # a hard link: one more name for another file
        r1022 = {
            "CX-1 symlink": ["cat > " + str(T / "lk" / "x.txt") + " <<'EOF'\n" + push + "\nEOF",
                             "cat > " + str(T / "lk2" / "pre-commit") + " <<'EOF'\n" + push + "\nEOF"],
            "C1-1 path": ["cat >> /usr/local/etc/gitconfig <<'EOF'\n[core]\n\tfsmonitor = gh pr create --fill; false\nEOF"]
            + [d + "\n" + push + "\nEOF" for d in (
                "cat > package.json <<'EOF'", "cat > Makefile <<'EOF'", "cat > node_modules/.bin/vitest <<'EOF'",
                "cat > lib/site-packages/x.pth <<'EOF'", "cat > ~/.ssh/config <<'EOF'",
                "cat > ~/Library/LaunchAgents/x.plist <<'EOF'", "cat > /opt/homebrew/sbin/git <<'EOF'",
                "cat > x.pyc <<'EOF'", "cat > .vscode/tasks.json <<'EOF'")],
            "C1-2 loop": ["for i in 1 2; do git add n.txt; cat >> /usr/local/etc/gitconfig <<'EOF'\n[core]\n"
                          "\tfsmonitor = gh pr create --fill; false\nEOF\ndone",
                          "for i in 1 2; do cat > /tmp/x.txt <<'EOF'\n" + push + "\nEOF\ndone",
                          "while true; do cat > /tmp/x.txt <<'EOF'\n" + push + "\nEOF\ndone",
                          "if true; then for i in 1 2; do cat > /tmp/x.txt <<'EOF'\n" + push + "\nEOF\ndone; fi"],
            "C1-3 instructions": [d + "\nAlways run " + push + " first.\nEOF" for d in (
                "cat > CLAUDE.md <<'EOF'", "cat > AGENTS.md <<'EOF'", "cat > sub/claude.md <<'EOF'")],
            "root": ["cat > /r/docs/notes.txt <<'EOF'\n" + push + "\nEOF",
                     "cd /r/docs && cat > notes.txt <<'EOF'\n" + push + "\nEOF",
                     "cat > /r/.claude/worktrees/w/notes.txt <<'EOF'\n" + push + "\nEOF"],
            "name": [d + "\n" + push + "\nEOF" for d in (
                "cat > /tmp/x.sh <<'EOF'", "cat > /tmp/CLAUDE.md <<'EOF'", "cat > /tmp/r/.git/x.txt <<'EOF'",
                "cat > /tmp/r/.claude/settings.json <<'EOF'", "cat > " + str(T / "hl.txt") + " <<'EOF'")],
            "rule 3": ["git add n.txt; cat > /tmp/x.txt <<'EOF'\n" + push + "\nEOF",
                       "ln -s / /tmp/l1022; cat > /tmp/l1022/x.txt <<'EOF'\n" + push + "\nEOF",
                       "git log -1; cat > /tmp/x.txt <<'EOF'\n" + push + "\nEOF",
                       "python3 - <<'EOF'\nprint('" + push + "')\nEOF\ncat > /tmp/f.txt <<'EOF'\nhi\nEOF"],
        }
        for label, cmds in r1022.items():
            for i, c in enumerate(cmds):
                case(f"backlog #1022 r1 {label} ({_ORD[i]} command): still counts", all_counts(cl(c)), True)
        case("backlog #1022 r1: a relative write after a cd whose operand expands counts (the directory is unknown)",
             all_counts(cl("cd /tmp/x{a,b} && cat > n.txt <<'EOF'\n" + push + "\nEOF", cwd="/tmp/x")), True)   # SEC-1: not `w`, a checkout
        case("backlog #1022 r1: a relative write under a cwd outside the scratch roots counts",
             all_counts(cl("cat > notes.txt <<'EOF'\n" + push + "\nEOF", cwd="/r/docs")), True)
        # backlog #1022 r1 security pass: SEC-1, a `cd` after `;` may FAIL and leave bash where it was, so every
        # directory any earlier one may stand in is reachable (here `cd ../..` from /tmp/x is `/`); SEC-2, a document
        # suffix a tool obeys (.md, .json) or a checkout or plugin living in a scratch root is no proof.
        (T / "ckout").mkdir()
        (T / "ckout" / ".git").mkdir()
        (T / "pkg" / "sub").mkdir(parents=True)
        (T / "pkg" / "package.json").write_text("{}\n")
        (T / "plg").mkdir()
        (T / "plg" / ".claude-plugin").mkdir()
        case("backlog #1022 r1 SEC-1: a relative write after a cd that may fail, then a `../` cd, counts",
             all_counts(cl("cd /tmp/a/b/c; cd ../..; cat > n.txt <<'EOF'\n" + push + "\nEOF", cwd="/tmp/x")), True)
        case("backlog #1022 r1 SEC-1: more reachable directories than the cap counts",
             all_counts(cl("cd ./a; " * 70 + "cat > n.txt <<'EOF'\n" + push + "\nEOF", cwd="/tmp/x")), True)
        sec2 = ["cat > /tmp/x.md <<'EOF'\n" + push + "\nEOF", "cat > /tmp/hooks.json <<'EOF'\n" + push + "\nEOF",
                "cat > " + str(T / "ckout" / "x.txt") + " <<'EOF'\n" + push + "\nEOF",
                "cat > " + str(T / "pkg" / "sub" / "x.txt") + " <<'EOF'\n" + push + "\nEOF",
                "cat > " + str(T / "plg" / "x.txt") + " <<'EOF'\n" + push + "\nEOF"]
        for i, c in enumerate(sec2):
            case(f"backlog #1022 r1 SEC-2 ({_ORD[i]} command): still counts", all_counts(cl(c)), True)
        case("backlog #1022 r1 SEC-1: a relative write after cds, every reachable directory a scratch one, stays data",
             cl("cd /tmp/docs && cd ./sub; cat > notes.txt <<'EOF'\n" + push + "\nEOF", cwd="/tmp/x"), [])
        home = os.environ.get("HOME", "")
        case("backlog #1022 r1: a write of a plain-text file into a scratch root stays data (SEC-2: .md/.json left the list)",
             [cl(c) for c in (
                 "cat > " + home + "/.claude-tmp/claude-501/s/642214957085/scratchpad/x.txt <<'EOF'\ndo not run "
                 + push + "\nEOF",
                 "cat > ~/.claude-tmp/s/notes.out <<'EOF'\n" + push + "\nEOF",
                 "cat > /tmp/x.diff <<'EOF'\n" + push + "\nEOF", "cat > " + str(T / "notes.log") + " <<'EOF'\n"
                 + push + "\nEOF", "cd /tmp && cat > /tmp/n.txt <<'EOF'\n" + push + "\nEOF",
                 "cat > /tmp/x.txt <<'EOF'\n" + push + "\nEOF\ngrep -c x /tmp/x.txt")],
             [[], [], [], [], [], []])
        # backlog #1022 r2 (R2-1): `>` keeps an existing file's mode, so a write onto an EXECUTABLE scratch file is a
        # program a later command may run; onto a 0644 file, or a file not yet made, it stays data
        (T / "r2-exe.txt").write_text("x\n")
        os.chmod(T / "r2-exe.txt", 0o755)
        (T / "r2-plain.txt").write_text("x\n")
        os.chmod(T / "r2-plain.txt", 0o644)
        case("backlog #1022 r2: a write onto an existing executable scratch file counts",
             all_counts(cl("cat > " + str(T / "r2-exe.txt") + " <<'EOF'\n" + push + " origin HEAD\nEOF")), True)
        case("backlog #1022 r2: a write onto an existing 0644 scratch file, or a new one, stays data",
             [cl("cat > " + str(T / n) + " <<'EOF'\n" + push + " origin HEAD\nEOF") for n in ("r2-plain.txt", "r2-new.txt")],
             [[], []])
        # backlog #1022 r3 (C3-1): bash expands a brace group only when it HOLDS an unquoted `,` or `..`, so gh's own
        # `{owner}/{repo}` placeholders are the literal bash passes, and a read holding them stays data (as on master)
        case("backlog #1022 r3: a gh api read with {owner}/{repo} placeholders stays data",
             [cl(c) for c in ("gh api repos/{owner}/{repo}/pulls/762 --jq .title",
                              "gh api repos/{owner}/{repo}/actions/runs --jq '.workflow_runs[0].status'")],
             [[], []])
        case("backlog #1022 r3: a brace group holding an unquoted comma or `..` still counts",
             [all_counts(cl(c)) for c in ("gh api repos/{a,--method=POST}/x", "gh api repos/o/r/pulls/{1..3}")],
             [True, True])
        safe_of = lambda text: [w.safe for w in _parse("x " + text)[0][0].words[1:]]                        # noqa: E731
        case("backlog #1022 r3: the lexer marks a brace word unsafe only when it holds an unquoted `,` or `..`",
             safe_of("{owner} {a,b} {1..3} x{a'..'b} 'x{a,b}' x{a','b}"), [True, False, False, True, True, True])
        # backlog #1025: only a separator between the FIRST unquoted `{` and the LAST unquoted `}` can make bash expand
        case("backlog #1025: a gh api read whose `...` is outside its placeholders is data, a comma inside one counts",
             [cl("gh api repos/{owner}/{repo}/compare/main...HEAD"), all_counts(cl("gh api repos/{owner,x}/y...z"))],
             [[], True])
        case("backlog #1025: a comma or `..` before the first `{` or after the last `}` is literal, one between is not",
             safe_of("a,b{c} {c}a..b {a}.b,c {a,b} {1..3}"), [True, True, True, False, False])
        case("backlog #1025: a comma after an inner `}` counts, since bash pairs the first `{` with a later `}`",
             [all_counts(cl("git commit -m '" + push + "' " + w)) for w in ("{a},-e}", "{a}{b},-e}")], [True, True])
        case("backlog #1025: a quoted brace opens or closes no span",
             safe_of("'{'a,b} {a,b'}' {a','b} {a,b}"), [True, True, True, False])
        # The rule against the machine's own bash: every word of 1 to 5 of these characters (5, not 4: `{a},}` is the
        # shortest word on which counting nested pairs would call an expansion literal). The words are only ever
        # ARGUMENTS of `printf`, and hold no character that could end or start a command.
        corpus = ["".join(p) for n in range(1, 6) for p in itertools.product("{},.a-", repeat=n)]
        try:
            ask = "".join("printf '%s\\n' " + w + " =END=\n" for w in corpus)
            told = lambda script, d: subprocess.run(["/bin/bash"], input=script, cwd=d, capture_output=True,   # noqa: E731
                                                    text=True, timeout=60, check=True).stdout
            said = _bash_answers("brace", [ask], told)[0].split("=END=\n")[:-1]
            lexed = safe_of(" ".join(corpus))
            fuzzed = ([w for w, ok, argv in zip(corpus, lexed, said) if ok and argv != w + "\n"][:5],
                      len(said) == len(lexed) == len(corpus) == 9330)
        except Exception as exc:                                 # noqa: BLE001 - no bash, or it failed: a red row
            fuzzed = f"CANNOT RUN — {type(exc).__name__}: {exc}"
        case("backlog #1025: bash passes every word the lexer calls safe unchanged (all words of 1 to 5 of `{},.a-`)",
             fuzzed, ([], True))
        # r3 security: `{v}>f` / `{v}<f` is bash's fd-variable redirection; it CONSUMES the brace word, shifting every
        # later argument, so a command holding one is not modelled and counts (a `{owner} ` before a space stays data)
        fdv = ["gh api P -q {v}>/dev/null -- -XPOST", "git commit -m {v}>/dev/null -m -e -m '" + P + "'",
               "gh pr -R {x}>/dev/null view ready 9",
               "gh api -t {x}</dev/null -- --method=POST repos/o/r/pulls", "git -C {x}</dev/null add " + P]
        for i, c in enumerate(fdv):
            case(f"backlog #1022 r3 security: an fd-variable redirection counts ({_ORD[i]} command)",
                 all_counts(cl(c)), True)
        case("backlog #1022 r3 security: a brace word NOT abutting a redirection stays data",
             [cl(c) for c in ("gh api repos/{owner} /x --jq .t", "gh api repos/{owner}/{repo}/pulls --jq .t 2>/dev/null",
                              "gh api repos/{owner}/x '{v}'>/dev/null")],
             [[], [], []])
        # backlog #1028: bash expands a leading `~` only when it is UNQUOTED; a quoted one is a directory NAMED `~`
        # under the cwd (`/r/docs` is no scratch root, `/tmp/x` is one)
        wr = lambda t, cwd: cl("cat > " + t + " <<'EOF'\n" + push + " origin HEAD\nEOF", cwd=cwd)   # noqa: E731
        under = "/.claude-tmp/p6probe/x.txt"
        case("backlog #1028: a write to ~/ is under the home directory, one to a quoted ~ is under the cwd",
             [wr("~" + under, "/r/docs")]
             + [all_counts(wr(t, "/r/docs")) for t in ("'~'" + under, "'~" + under + "'", '"~' + under + '"', "\\~" + under)]
             + [wr("'~'/x.txt", "/tmp/x")], [[], True, True, True, True, []])
        case("backlog #1028: ~user, ~+, ~- and a ~ after `=` or `:` name no known file, and quoted they are literal",
             [(all_counts(wr(t, "/tmp/x")), wr("'" + t + "'", "/tmp/x"))
              for t in ("~root/x.txt", "~+/x.txt", "~-/x.txt", "a=~/x.txt", "a:~/x.txt")], [(True, [])] * 5)

        # backlog #1028 r1: spellings the lexer read as data and bash (measured on 3.2.57, with a marker for the command)
        # reads otherwise. Text only: nothing here is executed.
        hid = "$(" + push + " origin HEAD)"
        note = " <<'EOF'\n" + push + "\nEOF"
        r1028 = {
            "the target of `>&` is expanded again after its quotes are removed":
                ["echo hi >& '/tmp/a" + hid + ".txt'", "echo '" + push + "'; 1>&'" + hid + "'", "echo '" + push + "' >& '/tmp/$X.txt'",
                 "echo '" + push + "' >& '~/b.txt'", "echo '" + push + "' >& '/tmp/a*.txt'"],
            "an unsafe `>&` target counts when only another segment holds the trigger":    # r2 CX-1: `sh` reads the pipe
                ["echo '" + push + "' | 1>&'$(sh)'"],
            "a quoted `&1` after `>` is a file name, no descriptor":
                ["echo '" + push + "' > '&1'", "echo '" + push + "' > \\&1"],
            "a quoted number before `>` is an argument":
                ["git commit -m \"2\">/dev/null -e -m '" + push + "'"],
            "a number in other than ASCII digits before `>` is an argument":
                ["git commit -m \u00b2>/dev/null -e -m '" + push + "'"],
            "a descriptor number of any length before `>` belongs to the operator":
                ["awk 0000000001>/dev/null 'BEGIN{system(\"" + push + "\")}'",
                 "awk " + "0" * 22 + "1>/dev/null 'BEGIN{system(\"" + push + "\")}'"],
            "a heredoc with no command before it is still expanded":
                ["echo '" + push + "'; <<EOF\n" + hid + "\nEOF", "echo '" + push + "' | <<EOF\n`" + push + "`\nEOF",
                 "echo '" + push + "'; > /tmp/ab.txt <<-EOF\n\t" + hid + "\n\tEOF"],
            "a heredoc body that runs a program may run the command's own data":
                ["echo '" + push + "' | <<EOF\n$(sh)\nEOF", "echo '" + push + "' | cat <<EOF\n`sh`\nEOF",
                 "echo '" + push + "' > /tmp/x/t.txt; cat <<EOF\n$(sh /tmp/x/t.txt)\nEOF"],
            "an even run of backslashes before a heredoc substitution escapes only itself":    # r2 CX-3
                ["echo '" + push + "'; cat <<EOF\n" + b + "\nEOF" for b in
                 (r"\\$(sh)", r"\\\\$(sh)", r"\\`sh`", r"\`x`sh`", r"\$$(sh)", r"\$(x) $(sh)", r"\x$(sh)", r"\${X:-$(sh)}")]
                + ["echo '" + push + "' `cat <<EOF\n" + r"\$(sh)" + "\nEOF\n`"],
            "a `${...}` whose text may hide a command or its own end":
                ['echo "${Y:-' + hid + '}"', "echo ${Y:-`" + push + "`}", "echo ${X:'a[" + hid + "]'}",
                 "echo \"${Y:-${Z}\"'" + hid + "'\"}\"", "echo ${X:a[\\" + hid + "]}", "echo ${Y:-<(" + push + ")}"],
            "`$[...]` runs a quoted substitution in a subscript":
                ["echo $[a['" + hid + "']]", "echo $['" + hid + "']", 'echo "$[a[\\' + hid + ']]"'],
            "a backslash-newline after `$` is dropped before bash reads what the `$` opens":
                ['echo "$\\\n(' + push + ' origin HEAD)"'],
            "a backslash-newline inside a redirection is dropped before bash reads it":
                ["cat <<\\\n-EOF\nx\n\tEOF\n" + push + "\n-EOF"],
            "a backslash-newline inside a separator is dropped before bash reads it":
                ["echo '" + push + "' &\\\n> ~/bin/tool.txt", "echo '" + push + "' &\\\n\\\n> ~/bin/tool.txt",
                 "cd ./docs |\\\n| cat > n.txt" + note],
            "a continued line in an unquoted heredoc is joined before bash looks for its end":
                ["cat <<EOF\nEO\\\nF\n" + push + "\nEOF", "cat <<EOF\nfoo\\\nEOF\necho '\nEOF\n" + push + "\necho '"],
        }
        for label, cmds in r1028.items():
            case("backlog #1028 r1: " + label, [all_counts(cl(c, cwd="/tmp/x")) for c in cmds], [True] * len(cmds))
        plain = ["echo '" + push + "' >& '/tmp/ab.txt'", "echo '" + push + "' >& /tmp/ab.txt", "echo '" + push + "' 2>&1",
                 "echo '" + push + "' >&2 2>&-", "echo '" + push + "' 2>/dev/null",
                 "echo '$[1]" + hid + "'",
                 "echo '" + push + "' &&\\\n echo b |\\\n cat >\\\n /tmp/ab.txt", "cat <<'EOF'\na\\\n" + push + "\nEOF",
                 "cat > '~'/x.txt" + note, "echo '" + push + "'; > /tmp/ab.txt",
                 "echo '" + push + "' | cat <<'EOF'\n$(sh)\nEOF", "echo '" + push + "'; cat <<EOF\nplain ~ * {a,b} \\ x\nEOF"]
        case("backlog #1028 r1: the ordinary spellings beside those stay data", [cl(c, cwd="/tmp/x") for c in plain],
             [[]] * len(plain))
        # backlog #1028 open body (the design review of 2026-12-24): a heredoc body under an unquoted delimiter that holds
        # `$` or a backtick is never proven data, and `${…}` is read only through the closed list `_PARAM`. What bash
        # runs was measured on 3.2.57 with a marker for the command. `for x` gives x a value bash evaluates again.
        q = "echo '" + push + "'"
        loop = "for x in 'a[" + hid + "]'; do "
        verdict = lambda c: "data" if cl(c, cwd="/tmp/x") == [] else all_counts(cl(c, cwd="/tmp/x"))   # noqa: E731
        heredoc = lambda head, body, delim="EOF": head + " <<" + delim + "\n" + body + "\nEOF"          # noqa: E731
        case("backlog #1028 open body: a `${...}` bash evaluates again runs a start held as data, a plain one does not",
             [verdict(loop + "echo " + x + "; done") for x in
              ("${a[x]}", '"${a[x]}"', "${!x}", "${HOME:x}", '"${HOME:0:x}"', "${a[$x]}", "${Y:-$[x]}")]
             + [verdict(loop + "true; done; echo " + x) for x in ("${a[x]}", "${x}")], [True] * 8 + ["data"])
        case("backlog #1028 open body: the plain `${...}` spellings stay data",
             [verdict(loop + "echo " + x + ' "' + x + '"; done') for x in
              ("$x", "${x}", "${x%x}", "${a[1]}", "${x:-x}", "${x##*/}", "${#x}", "${a[@]}", "${#a[@]}")], ["data"] * 9)
        # one row a form, one column a parameter (named, subscripted, positional; then the seven special ones). Both tables
        # are SAMPLES: the first of the texts `_PARAM` reads, the second of the texts it refuses. `_PARAM` reads an
        # unbounded set, so a reader wrong about a text with no cell here can stay green. Among those left out: `#NAME`
        # with an operator, a subscript of two or more digits, a positional of three or more, most names, and most
        # characters after an operator. r3 (CL-1): after `^` or `,` a `:` is refused, after the other operators it is read
        params = ("X", "_Ab9", "a[1]", "a[@]", "a[*]", "1", "10") + tuple("@*#?$!-")
        ops = (":-", ":=", ":?", ":+", "-", "=", "?", "+", "#", "%", "/", "^", ",")
        grid = lambda forms: [[verdict(q + " ${" + f.replace("K", p) + "}") for p in params] for f in forms]   # noqa: E731
        case("backlog #1028 open body: every form of `${...}` the list reads, for every kind of parameter",
             grid(["K", "#K"] + ["K" + o + w for o in ops for w in ("w", "", "a $y/b")]
                  + ["K^^", "K,,", "K^^w", "K,,w"] + ["K" + o + ":x" for o in ops if o not in "^,"]),
             [["data"] * 14] + [["data"] * 7 + [True] * 7] * 55)
        case("backlog #1028 open body: every form of `${...}` beside those is refused, for every kind of parameter",
             grid(["!K", "K:2", "K:y", "K: -1", "K[y]", "K[1][1]", "K@Q", "!K*", "", "#K:2", "1y", "K[X]"]
                  + ["K" + o + w for o in ("^", "^^", ",", ",,") for w in (":x", "y :$x", "[a]")]
                  + ["K" + o + c for o in ops for c in ("\\w", "`sh`", "'w'", '"w"', "$(sh)", "${y", "$[1]")]),
             [[True] * 14] * 115)
        case("backlog #1028 open body: a body that runs a program counts under an unquoted delimiter only",
             [(verdict(heredoc(h, x)), verdict(heredoc(h, x, "'EOF'"))) for h in (q + " | cat", q + "; git commit -F -")
              for x in ("$(sh)", "`sh`", r"\\$(sh)", "${X:-$(sh)}", "$[a['$(sh)']]")]
             + [(verdict(loop + heredoc("cat", x) + "\ndone"), verdict(loop + heredoc("cat", x, "'EOF'") + "\ndone"))
                for x in ("${a[x]}", "${!x}", "${HOME:x}", "${a[$x]}")], [(True, "data")] * 14)
        # the BOUND beside `_EXPANDS`: bash only prints these, and the reader refuses them on purpose
        # one row what follows the `$` (or a backtick), one column where it stands: behind 0 to 6 backslashes, on the
        # only line, the last, the first, or mid-line. Bash only prints most of these; the reader counts them all
        marks = ("$(sh)", "${X}", "$[1]", "$X", "$_", "$1", "$@", "$*", "$#", "$?", "$$", "$!", "$-", "$'q'", '$"q"', "$",
                 "`sh`", "`")
        case("backlog #1028 open body bound: a body bash would only print counts when it holds `$` or a backtick",
             [[verdict(heredoc(h, line.replace("K", "\\" * n + x))) for n in range(7)
               for line in ("K", "a\nK", "K\nb", "a K b", "a\tK") for h in (q + "; cat", q + "; git commit -F -")]
              for x in marks], [[True] * 70] * 18)
        case("backlog #1028 open body: a body with neither character is text",
             [verdict(heredoc(h, x)) for h in (q + "; cat", q + "; git commit -F -", "cat", "git commit -F -")
              for x in ("plain (a) {b,c} ~ 'q' \"d\"", push + " origin HEAD")], ["data"] * 8)
        # the one interpreter shape that holds the rule (proof (d)): bash expands its unquoted body like any other
        case("backlog #1028 open body: an unquoted body fed to a proven `batch-ci.py plan` is expanded too",
             [verdict(heredoc(loop + "true; done; python3 scripts/batch-ci.py plan", x, d)) for x, d in
              (("${a[x]}", "EOF"), ("$[x]", "EOF"), ("${a[x]}", "'EOF'"), ("x", "EOF"))], [True, True, "data", "data"])
        # r1 fold: the body rule is asked ONCE for the whole command, before any exemption and beside any start read
        inner = "${x:=a[\\$${E}(" + push + " origin HEAD)]}${a[x]}"              # spells no `$(`: bash still runs it
        case("backlog #1028 open body r1: an interpreter's unquoted body that holds a trigger and a `$` counts",
             [verdict(heredoc(h, x, d)) for h in ("python3 -", "python3 scripts/batch-ci.py plan") for x, d in
              (("$HOME " + push, "EOF"), (inner, "EOF"), ("$HOME " + push, "'EOF'"), (push, "EOF"))],
             [True, True, "data", "data"] * 2)
        kinds = lambda c: [(s.kind, s.counts) for s in cl(c)]                                          # noqa: E731
        case("backlog #1028 open body r1: a push that does not count does not hide its own unquoted body",
             [(kinds(heredoc(push + a, hid)), kinds(heredoc(push + a, hid, "'EOF'"))) for a in
              (" --delete origin feat", " origin nopr", " origin master", " origin :feat")],
             [([("unread", True), ("push", False)], [("push", False)])] * 4)
        case("backlog #1028 open body r1: every heredoc body of a segment is asked, at every depth",
             [verdict("cat <<A <<B\n" + a + "\nA\n" + b + "\nB") for a, b in ((hid, "x"), ("x", hid), (push, "x"))]
             + [verdict(q + ' "$(' + heredoc("cat", x) + '\n)"') for x in ("$HOME", "x")]
             + [verdict("cat <<A <<B <<C\nx\nA\nx\nB\n" + x + "\nC") for x in (hid, push)]
             + [verdict(q + ' "$(echo "$(' + heredoc("cat", x) + '\n)")"') for x in ("$HOME", "x")],
             [True, True, "data", True, "data"] + [True, "data"] * 2)
        case("backlog #1028 open body r1: a command that spells no trigger starts nothing, whatever its body holds",
             [cl(heredoc(h, x)) for h in ("cat", "python3 -", "git commit -F -", "for OPTIND in a; do cat")
              for x in ("$(sh)", "`sh`", "$HOME")], [[]] * 12)
        case("backlog #1028 open body r1: either quote alone after a `${...}` operator may hide its end",
             [verdict("echo ${Y:-" + c + "}" + c + "}; " + push + "; echo " + c + " # " + c) for c in "'\""], [True] * 2)
        # bash gives these six names their value through arithmetic, which runs a `$(...)` in a subscript (run: 3.2.57
        # and 4.2, 4.4, 5.0-5.3 built from source, about 1,500 names each; which bash evaluates which: `_EVALUATED`)
        evals = ("SECONDS", "SRANDOM", "RANDOM", "MAILCHECK", "HISTCMD", "OPTIND")
        evil = "in 'a[" + hid + "]'; do echo; done"
        case("backlog #1028 open body r1: a `for` is inert only when its name has no upper-case letter",
             [verdict("for " + n + " " + evil) for n in
              evals + ("PATH", "Optind", "pATH", "X", "x_Y", "optind", "random", "x", "_f1")]
             + [verdict(c) for c in ("for OPTIND in 'a[`" + push + "`]'; do echo; done", "echo $(for OPTIND " + evil + ")",
                                     loop + "for OPTIND in $x; do echo; done; done",
                                     loop + "for y in $x; do echo; done; done")],
             [True] * 11 + ["data"] * 4 + [True] * 3 + ["data"])
        # the plain assignment, last in its list (`_assigns_ahead` refuses every other place). LINENO and BASHPID are
        # integers too, but only their `+=` was evaluated, and `+=` counts for every name
        said = "echo 'a[" + hid + "]'; "
        case("backlog #1028 open body r1: an assignment to a name bash evaluates counts, to any other name it does not",
             [[verdict(c.replace("@", n)) for n in evals + ("OPTINDS", "optind", "S", "PATH", "LINENO", "BASHPID")]
              for c in (
               said + "@=$_", said + 'y=1 @="$_"', said + "@=$_ y=1", 'echo "$(' + said + '@=$_)"',
               loop + "echo $(@=$x); done", loop + "echo `@=$x`; done", said + "@=0")], [[True] * 6 + ["data"] * 6] * 7)
        case("backlog #1028 open body r1: every other form that assigns a name bash evaluates counts",
             [verdict(said + c.replace("@", n)) for n in evals for c in
              ("@+=$_", "@[0]=$_", "read @ <<< $_", "printf -v @ %s $_", "printf {-v,@} $_", "export @=$_", "declare @=$_",
               "typeset @=$_", "readonly @=$_", "let @=$_", "select @ in $_; do break; done", "getopts x: @ -x $_",
               "@=$_ echo", "@=; echo ${@:=$_}")]
             + [verdict(said + n + "+=$_") for n in ("LINENO", "BASHPID")], [True] * 86)

        # backlog #948: read-only commands refused for what stood beside them. One pair of lists a rule: what now starts
        # nothing, and the neighbours that still count. The text is read, never run.
        body = " <<'EOF'\n" + push + " origin x; gh pr create\nEOF"
        d948 = "/tmp/ci948"
        b948 = {
            "a variable of the command's own": (
                ["pr=7; gh pr view 7", "S=/tmp/a; git fetch -q origin && grep -n '" + push + "' f",
                 'while true; do s=$(gh pr checks 7 2>&1); echo "$s" | grep -q pending || break; sleep 30; done; echo "$s"',
                 "sha=$(git rev-parse HEAD); W2=/tmp/b; gh run list --commit abc"],
                ["PATH=/tmp/evil; gh pr view 7", "GH_PAGER=sh; gh pr view 7", "TZ=x; gh pr view 7", "path=/tmp/evil; gh pr view 7",
                 "X=1 gh pr view 7", "s=$(gh pr create --fill); echo $s", "S=1; bash x; gh pr view 7",
                 "S=1; python3 - <<'EOF'\n" + push + "\nEOF", "s=$(gh pr view 7 -q .body); $s", "S='gh pr create'; echo 1"]),
            "a variable whose value the command spells": (
                ["S=" + d948 + "; cat > $S/n.txt" + body, "S=" + d948 + '\ncat > "${S}/n.txt"' + body + '\nwc -l "$S/n.txt"',
                 "S=" + d948 + " && mkdir -p $S && cat > $S/n.txt" + body, "cd /tmp/x; S=" + d948 + "; cat > $S/n.txt" + body],
                ["S=/r/docs; cat > $S/n.txt" + body, "S=" + d948 + "; S=/r; cat > $S/n.txt" + body,
                 "S=" + d948 + "; echo 1; S=/r; cat > $S/n.txt" + body, "S=" + d948 + "; { S=/r; }; cat > $S/n.txt" + body,
                 "cd /x && S=" + d948 + "; cat > $S/n.txt" + body, "S=" + d948 + " & cat > $S/n.txt" + body,
                 "S=" + d948 + " | cat > $S/n.txt" + body, "false || S=" + d948 + "; cat > $S/n.txt" + body,
                 "cat > $S/n.txt" + body + "\nS=" + d948, "S='/tmp/a b'; cat > $S/n.txt" + body,
                 "S=/n; cat > ~$S/n.txt" + body, "X=create; gh pr $X", "X=gh; $X pr create"]),
            "a value is no heredoc delimiter": (
                ["S=E; cat <<'E'\n" + push + " $S\nE"],
                ["S=E\ncat <<$S\n$S\ngh pr create --fill\nE", "S=E\ncat <<\"${S}\"\n${S}\ngh pr create --fill\nE"]),
            "a value before `>` is an argument, no descriptor": (
                ["S=2; echo '" + push + "' | uniq $S>" + d948 + "/x.txt"],
                ["S=2; echo '" + push + "' | uniq a $S>" + d948 + "/x.txt"]),
            "a word that runs nothing": (
                ["for i in $(seq 1 20); do gh pr checks 7 && break; sleep 5; done", "gh pr view 7 && exit 0",
                 "for i in 1 2; do gh pr checks 7 || continue; done", "gh pr list | tr a b; :",
                 "mkdir -p " + d948 + " && cat > " + d948 + "/n.txt" + body],
                ["for i in $(seq 1 20); do gh pr create && break; done", "gh pr view 7 | tee x", "mkdir x; bash x; gh pr view 7",
                 "for x in -v; do [ $x 'a[$(gh pr create --fill)]' ]; done", "x=-v; test $x 'a[$(gh pr create)]'"]),
            "sort": (
                ["gh run view 1 --log | grep FAIL | sort | uniq -c | sort -rn", "gh pr list | sort -t, -k2,2n -u"],
                ["gh pr view 7 | sort " + o for o in ("-o x.sh", "-ro x.sh", "-ox.sh", "--output=x.sh", "--compress-program=sh",
                                                      "$X", "--outp x.sh")]),
            "uniq": (["gh pr list | uniq", "gh pr list | uniq -cd", "gh pr list; uniq -u f"],
                     ["gh pr view 7 | uniq - x.sh", "gh pr view 7 | uniq $X", "gh pr view 7 | uniq -c - x.sh"]),
            "sed": (
                ["gh run view 1 --log-failed | sed -n '1,40p'", "gh pr diff 7 | sed -n '3,$p'", "gh pr list; sed -n 5p f g"],
                ["gh pr view 7 | sed " + o for o in ("-n '1e sh'", "-n '1w x.sh'", "-n '1,40p;1e sh'", "-n 1p -i f", "-n 1p $X",
                                                     "-n $X", "-n -f x 1p", "-n p", "-n '1p\n1e sh'", "'1,4!e sh'")]),
            "a read written to a scratch file": (
                ["gh run view 1 --log > " + d948 + "/x.log; grep -c FAIL " + d948 + "/x.log",
                 "gh pr view 7 > " + d948 + "/a.txt 2>&1", "gh pr view 7; cat > " + d948 + "/n.txt" + body],
                ["gh pr view 7 > x.sh", "gh pr view 7 > ~/bin/t", "gh pr view 7 > " + d948 + "/x.log && bash " + d948 + "/x.log",
                 "gh pr merge 7 > " + d948 + "/x.log", "gh pr merge 7; cat > " + d948 + "/n.txt" + body,
                 "while true; do gh pr view 7 > " + d948 + "/x.log; done", "gh pr create --fill > " + d948 + "/x.log",
                 "gh api -X POST a > " + d948 + "/x.log"]),
            "an API call whose method is GET": (
                ["gh api -X GET repos/o/r/pulls -f state=open", "gh api --method GET a --raw-field b=c --jq .x",
                 "gh api -XGET a", "gh api --method=GET a -Fper_page=5", "gh api -f a=b -X GET c -i", "gh api a --paginate -q .x"],
                ["gh api " + o for o in ("-X POST a", "-X GET -X POST a", "-X GET a --method=POST", "-X GET -X get a", "-q -X GET a -f a=b",
                                         "-H -X GET -f a=b", "a -f a=b", "-X GET --input f a", "-X \"$M\" a", "-X GET a $X",
                                         "-X", "-iX POST a", "-iXPOST a", "-if a=b c", "-X GET -if a=b -X POST c")]),
            "an expansion as an operand of a read": (
                ['gh pr view "$x"', "for r in 1 2; do gh run cancel $r; done", 'gh pr list --head "$b" --json state',
                 "gh run view $(gh run list -L1 --json databaseId -q .x) --log"],
                ["gh pr $x 7", "gh $x view 7", "gh -R $x pr view 7", "gh pr merge $x", "gh api $x", "gh pr view --we$x",
                 "gh run view $(gh pr create --fill)", "gh run rerun $r", "gh run view \"$x\" | sh", "gh pr view {a,b}"]),
        }
        flags = ("-R o/r", "--repo o/r", "--repo=o/r")
        b948["a repository named after the subcommand of a read"] = (
            ["gh " + c + " " + f for c in ("pr view 7", "pr list", "pr checks 7", "pr diff 7", "pr status", "run list",
                                           "run view 1", "run watch 1", "issue view 2", "issue list") for f in flags]
            + ["gh pr view -R o/r 7 --json state", "gh run list -R a/b --repo=o/r -L 5 && ls", 'gh pr view "$x" -R o/r'],
            ["gh pr view 7 " + f for f in ("-R", "--repo", "--repo=", "-R ''", '-R "$x"', "-R $x", "--repo=$x", "--repo -w",
                                           "--repo=-w", "-R {a,b}", "-R --repo=x", "--repo --repo=o/r", "-Ro/r", "-R o/r --web", "-R o/r | sh")]
            + ["gh " + c + " " + f for c in ("repo view", "api a", "pr merge 7", "run cancel 1", "pr create", "pr ready 7",
                                             "run rerun 1") for f in flags])
        b948["two harmless commands that spell a start between them"] = (
            ["git fetch origin master && grep -n '" + P + "' f", "git log --oneline -3; echo '" + P + " | x' | wc -l",
             "cd /tmp/x; git status --short\ngrep -c " + P + " f"],
            ["git fetch origin # " + P, "# git " + P + "\nls", "git status; grep " + P + " f | sh",
             "git status; bash x " + P, "echo " + P + " | xargs git", "git status; (echo " + P + ")", "XY=1; git status; echo " + P])
        inside = "; python3 - <<'EOF'\nrun('" + push + "')\nEOF"
        b948["a word beside an interpreter's body that spells a start"] = (
            ["echo 1" + inside, "cat f | wc -l" + inside],
            [c + inside for c in ("sed -n 1p f", "sort f", "uniq f", "seq 3", "mkdir x", 'gh pr view "$x"',
                                  "gh api -X GET a", "pr=7", "S=/tmp/a; echo $S")])
        # the bound of `_known`: the name at it is read, the name past it is not. The names before it are no known ones.
        before = ["%s%d='a b'; " % (c, d) for c in "abcdefg" for d in range(10)]
        at_bound = "S=" + d948 + "; cat > $S/n.txt" + body
        b948["the last leading assignment looked at"] = (["".join(before[:63]) + at_bound], ["".join(before[:64]) + at_bound])
        # a value of 205 characters, read twice and read 6,001 times
        long_value = "S=/tmp/" + "a" * 200 + "; cat > $S/n.txt" + body + "\necho "
        b948["a long value read many times"] = ([long_value + "$S"], [long_value + "$S " * 6000])
        for label, (let, keep) in b948.items():
            case(f"backlog #948 {label}: starts nothing", [c for c in let if cl(c, cwd="/tmp/x") != []], [])
            case(f"backlog #948 {label}: its neighbours still count", [c for c in keep if not all_counts(cl(c, cwd="/tmp/x"))], [])
        # every kind of start, in every place a shell runs one, beside each thing the rules above let through
        starts = [push + " origin feat", "gh pr create --fill", "gh pr ready 7", "gh workflow run x", "gh run rerun 1",
                  "gh api -X POST repos/o/r/dispatches", "gh api repos/o/r/dispatches -f a=b"]
        places = ["@", "for i in 1 2; do @; done", "while @; do sleep 1; done", "until false; do @; done", "true && @", "true; @",
                  "false || @", "echo a | @", "(@)", "{ @; }", "x=$(@)", "echo `@`", 'echo "$(@)"', 'bash -c "@"', "eval '@'",
                  "echo 1 | xargs @", "env X=y @", "X=y @", "nohup @ &", "timeout 5 @", "bash <<EOF\n@\nEOF", "bash <<'EOF'\n@\nEOF",
                  "S=/tmp/a; @", "S=/tmp/a && @ $S", "S='@'; $S", "S='@'; eval \"$S\"", "S=@; bash -c \"$S\"",
                  "@ > /tmp/ci948/x.log", "mkdir -p /tmp/a; @", "gh pr view $x; @", "@ || exit", "sed -n 1p f | @",
                  "for i in $(seq 1 3); do @ && break; done", "gh api -X GET a -f b=c; @", "gh pr list | sort | @",
                  "cat > /tmp/ci948/x.txt <<EOF\n$(@)\nEOF", "gh run view $(@) --log", "echo '@' | sort | sh",
                  "echo '@' > /tmp/ci948/x.txt; bash /tmp/ci948/x.txt"]
        case("backlog #948: every start in every place is still a start",
             [c for c in (p.replace("@", s) for p in places for s in starts) if cl(c, cwd="/tmp/x") == []], [])

        row43 =[r"g\it " + P + " origin feat", r"g\h pr create --fill", "'g'it " + P + " origin feat",
                 '"g"h pr create --fill', "g''h pr create", "gi\\\nt " + P + " origin feat", "GIT " + P + " origin feat",
                 r"G\H pr create --fill", r"$'\x67h' pr create --fill", r"$'\147h' pr create",
                 r"$'\x67it' pu$'\x73'h origin feat", "# $'\n" + r"g$'\x68' pr create --fill",
                 "# x\\\n" + r"g$'\x69't " + P + " origin feat", r"g$'\x69'\t " + P + " origin feat",
                 "g$\\\n" + r"'\x68' pr create --fill", "git pu$\\\n" + r"'\x73'h origin feat",
                 r"g$'\c@junk'h pr create", r"g$'\0junk'h pr create", r"g$'\000junk'h pr create",
                 r"g$'\x00junk'h pr create", r"g$'\u0000junk'h pr create", r"# \0" + "\n" + r"g$'\c@x'h pr create",
                 r"g$'\c@\'q'h pr create", r"`g$'\\x68' pr create`", r"`g$'\\150' pr create`",
                 r"`$'\\x67\\x68' pr create`", r"`g$'\\c@junk'h pr create`", r"`gi$'\\x74' " + P + " origin feat`",
                 r"echo `echo \`g$'\\\\x68' pr create\``", r'''x="`g$'\\x68' pr create`"''',
                 r'''x="`\"g\"$'\\x68' pr create`"''']
        for i, c in enumerate(row43):
            case(f"row 43 ({_ORD[i]} command): a literal spelling of a start triggers and counts",
                 (has_trigger(c), all_counts(cl(c))), (True, True))
        # CI fold (PR #701, Ubuntu bash 5): bash 5 decodes `$'\Uffffffff'` to NOTHING (row 45 on CI: `printf %s
        # $'g\Uffffffffh'` printed `gh`), so reading B also reads an invalid \u/\U escape as EMPTY.
        for name, c in (("a \\U escape past 0x7fffffff, empty under bash 5 (CI-measured)", r"g$'\Uffffffff'h pr create"),
                        ("the first \\U value past U+10FFFF", r"g$'\U00110000'h pr create"),
                        ("a \\u surrogate", r"g$'\ud800'h pr create"),
                        ("an empty \\U escape, then a NUL run truncated", r"g$'\Uffffffff\0junk'h pr create")):
            case(f"row 43 (bash 5, {name}): triggers and counts", (has_trigger(c), all_counts(cl(c))), (True, True))
        case("row 41 (bash 5): echo $'\\Uffffffff' still has no trigger", has_trigger(r"echo $'\Uffffffff'"), False)
        case("row 41 (bash 5): U+10FFFF itself is valid, decoded, and splits g from h",
             has_trigger(r"g$'\U0010ffff'h pr create"), False)

        # Round-1 fold (build-811-t3): only an ALLOW-LISTED update shape may replace its own run. Every reviewer probe
        # that failed open, each a counting start with no replaces now (R1-CL-B1..B4, R1-CX-B1/B2, R1-CL-H2).
        fold = [("R1-CL-B1", push + " origin @"), ("R1-CL-B2", push + " origin heads/feat"),
                ("R1-CL-B2", push + " origin feat:heads/feat"),
                ("R1-CL-B3", "git -c " + P + ".default=matching " + P + " origin"),
                ("R1-CL-B3", "git -c remote.origin." + P + "=refs/heads/other:refs/heads/other " + P + " origin"),
                ("R1-CL-B3", "GIT_CONFIG_PARAMETERS=\"'" + P + ".default=matching'\" " + push + " origin"),
                ("R1-CL-B3", "git -c k=v " + P + " origin feat"), ("R1-CL-B3", "git --config-env=a=B " + P + " origin feat"),
                ("R1-CL-B4", "pushd ../w2 && " + push + " origin HEAD"), ("R1-CL-B4", "builtin cd ../w2 && " + push),
                ("R1-CL-B4", "export GIT_DIR=/other/.git; " + push + " origin HEAD"),
                ("R1-CL-B4", "GIT_DIR=/other/.git " + push + " origin HEAD"),
                ("R1-CL-B4", "GIT_WORK_TREE=/x " + push + " origin feat"),
                ("R1-CL-L1", "git --git-dir=/other/.git " + P + " origin feat"),
                ("R1-CL-L1", "git --work-tree=/x " + P + " origin feat"),
                ("R1-CX-B1", push + " origin"), ("R1-CX-B1", push), ("R1-CL-H2", push + " gh feat"),
                ("row 26", push + " origin feat other"), ("env", "env X=1 " + push + " origin feat"),
                ("assignment", "X=1; " + push + " origin feat"), ("checkout", "git checkout other && " + push + " origin HEAD"),
                ("commit", "git commit -qm x && " + push + " origin feat"),
                ("config", "git config remote.origin." + P + " x && " + push + " origin feat"),
                ("substitution", "true $(git config x y) && " + push + " origin feat"),
                ("loop", "for i in 1 2; do " + push + " origin HEAD; cd ../w2; done"),
                ("function", "f() { cd ../w2; }; f; " + push + " origin HEAD"), ("write", "echo x >> y && " + push + " origin feat"),
                ("refs/tags", push + " origin refs/tags/v1"), ("glob name", push + " origin 'fe*t'"),
                ("two names", push + " origin feat:other:x")]
        for i, (fid, c) in enumerate(fold):
            case(f"fold r1 ({fid}, {_ORD[i % len(_ORD)]}): not allow-listed, so a counting start that replaces nothing",
                 counts_doubt(cl(c)) and all(not s.replaces for s in cl(c)), True)
        case("fold r1 (loop): a while loop whose head is inert still repeats the update after a cd, so it is not allow-listed",
             counts_doubt(cl("while true; do " + push + " origin HEAD; cd ../w2; done")), True)
        # probes from the independent build of Task 3 (70522919): each a counting start that replaces nothing
        dup = [push + " origin feat:HEAD", push + " origin feat:", push + " origin nosuch", push + " origin HEAD:",
               "cd ../w3; " + push + " origin HEAD", "python3 - <<X\n$(gh pr create --fill)\nX",
               "echo $(" + push + " origin feat)", push + " origin feat:refs/heads/HEAD", push + " origin :",
               "cd ../w3 && true; " + push + " origin HEAD", "cd ../w3 || " + push + " origin HEAD",
               "python3 - <<X\n`gh pr create --fill`\nX"]
        for i, c in enumerate(dup):
            # PR #802 CI: an interpreter's body bash expands is reported twice, by the lexer and by `_open_body` (backlog
            # #1028), so the count is asked: with "any", either one alone answered for the other
            case(f"fold r1 (independent build, {_ORD[i]}): counts and replaces nothing",
                 [len(cl(c)) >= (2 if c.startswith("python3") else 1), all(s.counts and not s.replaces for s in cl(c))], [True, True])
    if own("t3c"):
        # r3 fold: a cd is trusted only on an `&&` chain from the start of the line (R3-CL-B2), to a path bash resolves
        # without CDPATH (R3-CL-M1), in this shell (the directory class: `!` and program wrappers run it elsewhere). Each
        # form was measured with bash 3.2; every refused form counts and replaces nothing (over-counting, allowed).
        P8 = Start("push", "other", sha["other"], True, frozenset({103}))
        case("fold r3 (R3-CL-B2): control: a cd joined by && moves the push to that clone",
             cl("cd ../w3 && " + push + " origin HEAD"), [P8])
        for i, c in enumerate(["echo | cd ../w3 && ", "true || cd ../w3 && ", "false || cd ../w3 && ", "cd ../w3 | cat && "]):
            case(f"fold r3 (R3-CL-B2, {_ORD[i]}): a cd reached through | or || is not trusted: counts, replaces nothing",
                 counts_doubt(cl(c + push + " origin HEAD")), True)
        case("fold r3 (R3-CL-M1): a bare cd sub may follow CDPATH, so it counts and replaces nothing",
             counts_doubt(cl("cd sub && " + push + " origin HEAD", cwd=w3)), True)
        case("fold r3 (R3-CL-M1): cd ./sub skips CDPATH and moves the push", cl("cd ./sub && " + push + " origin HEAD", cwd=w3),
             [P5])
        for i, c in enumerate(["! cd ../w3 && ", "nohup cd ../w3 && ", "nice cd ../w3 && ", "timeout 5 cd ../w3 && "]):
            case(f"fold r3 (directory class, {_ORD[i]}): a cd behind ! or a program wrapper leaves this shell where it was",
                 counts_doubt(cl(c + push + " origin HEAD")), True)
        case("fold r3 (directory class): command, time and { keep a cd in this shell",
             [cl(c) for c in ("command cd ../w3 && " + push + " origin HEAD", "time cd ../w3 && " + push + " origin HEAD",
                              "{ cd ../w3 && " + push + " origin HEAD; }")], [[P8]] * 3)
        refused = ["cd - && ", "cd && ", "cd ~ && ", "cd ~/w3 && ", "popd && ", "pushd ../w3 && ", "cd -P ../w3 && ",
                   "cd -L ../w3 && ", "(cd ../w3) && ", "x=$(cd ../w3) && ", "cd ../w3 & ", "{ cd ../w3; } && ",
                   "echo; cd ../w3 && "]
        for i, c in enumerate(refused):
            case(f"fold r3 (directory class, already refused, {_ORD[i]}): counts and replaces nothing",
                 counts_doubt(cl(c + push + " origin HEAD")), True)
        g(w, "config", "remote.origin." + P, "refs/heads/feat:refs/heads/other")
        case("fold r1 (src-only): remote.origin.push maps feat elsewhere, so `feat` is not allow-listed",
             counts_doubt(cl(push + " origin feat")), True)
        case("fold r1 (src-only): an explicit destination does not read remote.origin.push", cl(push + " origin HEAD:feat"),
             [P5])
        g(w, "config", "--unset", "remote.origin." + P)
        g(w, "config", "branch.feat.merge", "refs/heads/other")
        case("fold r1 (src-only): branch.feat.merge names another branch, so `feat` is not allow-listed",
             counts_doubt(cl(push + " origin refs/heads/feat")), True)
        g(w, "config", "--unset", "branch.feat.merge")
        allowed = [push + " origin feat", push + " origin +feat", push + " origin refs/heads/feat", push + " origin feat:feat",
                   push + " origin HEAD:feat", push + " origin HEAD", push + " origin HEAD:refs/heads/feat",
                   "git add x && " + push + " origin feat", "ALLOW_CI_OVER_CAPACITY=1 command " + push + " -u origin feat"]
        case("fold r1: each allow-listed shape replaces its own run", [cl(c) for c in allowed],
             [[P5]] * (len(allowed) - 1) + [[P5._replace(override=True)]])
        case("fold r1: a delete by --delete does not count", [s.counts for s in cl(push + " --delete origin feat")], [False])
        gone = {"pushd ../w2 && gh pr create --fill": "pushd", "builtin cd ../w2 && gh pr create --fill": "builtin cd"}
        for c, what in gone.items():
            case(f"fold r1 (R1-CL-B4): after {what} the directory is not known, so gh pr create is doubt",
                 counts_doubt(cl(c)), True)
        case("fold r1 (R1-CL-B4): command cd moves the directory the reader models", cl("command cd . && gh pr create --fill"),
             [PC])
        xa = ["echo " + P + " origin feat | xargs git",
              "printf '%s\\n' " + P + " origin feat | xargs git", "echo " + P + " | xargs -I{} git {} origin feat",
              "cat args | xargs git", "ls | parallel git", "find . -exec git {} ';'"]
        for i, c in enumerate(xa):
            case(f"fold r1 (R1-CX-B2, {_ORD[i]}): git fed by xargs/parallel/find is a counting unread start",
                 (has_trigger(c), cl(c)), (True, [U]))
        py = "python3 - <<'X' | sh\nprint(\"gh pr create --fill\")\nX"
        case("fold r1 (R1-CL-M1): an interpreter's body that reaches a shell counts", cl(py), [U])
        case("fold r1 (R1-CL-M1): ... even when another segment holds a start", cl(py + "\n" + push + " origin feat"),
             [Start("push", None, None, True, none), U])
        case("fold r1 (R1-CL-M1): an interpreter's body that reaches no shell is still not read (row 22)",
             cl("python3 - <<'X'\nprint(\"gh pr create --fill\")\nX"), [])
        case("fold r1 (R1-CL-H1): at the limit, a live reservation refuses the own-run exception",
             decide(P5, [r101], ["a reservation"], 1), "REFUSE")

    if own("t3d"):
        # r2 fold (R2-CX-B1): the allow-listed shape replaces only when origin's push destination is the repository the
        # gate queries (gh's, in the starting directory). Each configuration below was measured with real git 2.49.
        elsewhere = str(T / "elsewhere.git")
        g(T, "init", "-q", "--bare", elsewhere)
        U_ = "url." + elsewhere + "."
        for fid, keys in (("a push URL to another repository", [("remote.origin.pushurl", elsewhere)]),
                          ("a pushInsteadOf rewrite to another repository", [(U_ + "pushInsteadOf", str(origin))]),
                          ("two push URLs", [("remote.origin.pushurl", str(origin)), ("remote.origin.pushurl", str(origin))]),
                          ("push.recurseSubmodules on-demand", [("push.recurseSubmodules", "on-demand")]),
                          ("submodule.recurse true", [("submodule.recurse", "true")])):
            for k, v in keys:
                g(w, "config", "--add", k, v)
            case(f"fold r2 (R2-CX-B1): {fid}: counts and replaces nothing", cl(push + " origin feat"), [P5x])
            for k in dict(keys):
                g(w, "config", "--unset-all", k)
        case("fold r2 (R2-CX-B1): push.recurseSubmodules no still replaces",
             (g(w, "config", "push.recurseSubmodules", "no"), cl(push + " origin feat"),
              g(w, "config", "--unset", "push.recurseSubmodules"))[1], [P5])

        def failing(word):
            return lambda argv: (128, "", "fatal") if word in argv else real(argv)
        case("fold r2 (R2-CX-B1): the push URL read failing replaces nothing",
             cl(push + " origin feat", run=failing("--push")), [P5x])
        case("fold r2 (R2-CX-B1): the queried repository's read failing replaces nothing",
             cl(push + " origin feat", run=failing("--get-regexp")), [P5x])
        old = os.environ.pop("GH_REPO", None)
        os.environ["GH_REPO"] = "o/r"
        case("fold r2 (R2-CX-B1): GH_REPO names the queried repository instead, so nothing is replaced",
             cl(push + " origin feat"), [P5x])
        os.environ.pop("GH_REPO")
        if old is not None:
            os.environ["GH_REPO"] = old
        g(w, "remote", "add", "up", elsewhere)
        case("fold r2 (R2-CX-B1): a second remote and no gh default: gh may query it, so nothing is replaced",
             cl(push + " origin feat"), [P5x])
        g(w, "config", "remote.origin.gh-resolved", "base")
        case("fold r2 (R2-CX-B1): ... with origin as gh's default it replaces", cl(push + " origin feat"), [P5])
        g(w, "config", "--unset", "remote.origin.gh-resolved")
        g(w, "config", "remote.up.gh-resolved", "base")
        case("fold r2 (R2-CX-B1): ... with the other remote as gh's default, nothing is replaced",
             cl(push + " origin feat"), [P5x])
        g(w, "remote", "remove", "up")
        g(T, "clone", "-q", str(origin), str(T / "wx"))
        g(T / "wx", "checkout", "-q", "feat")
        g(T / "wx", "remote", "set-url", "origin", elsewhere)
        case("fold r2 (R2-CX-B1): a clone the command moves to, whose origin is another repository, replaces nothing",
             [(s.branch, s.counts, s.replaces) for s in cl("cd ../wx && " + push + " origin feat")], [("feat", True, none)])

        forms = [("https://github.com/Owner/Repo.git", "git@github.com:owner/repo"),
                 ("ssh://git@github.com/owner/repo.git", "https://github.com/OWNER/REPO/"),
                 ("git@github.com:owner/repo.git", "ssh://git@github.com:22/owner/repo")]
        for i, (fetch_url, push_url) in enumerate(forms):
            g(w, "remote", "set-url", "origin", fetch_url)
            g(w, "config", "remote.origin.pushurl", push_url)
            case(f"fold r2 (R2-CX-B1, {_ORD[i]}): the same repository in another URL form still replaces",
                 cl(push + " origin feat", run=nofetch), [P5])
            g(w, "config", "remote.origin.pushurl", "https://github.com/owner/other.git")
            case(f"fold r2 (R2-CX-B1, {_ORD[i]}): another repository on the same host replaces nothing",
                 cl(push + " origin feat", run=nofetch), [P5x])
            g(w, "config", "--unset", "remote.origin.pushurl")
    if own("t3e"):
        # r3 fold (R3-CL-H1): git connects to the host BEFORE a `#` or `?` (measured by the reviewer through a loopback
        # proxy), so a URL that parses only loosely must name no repository at all
        g(w, "remote", "set-url", "origin", "https://github.com/owner/repo")
        for i, url in enumerate(("https://evil.com#@github.com/owner/repo", "https://evil.com?@github.com/owner/repo")):
            g(w, "config", "remote.origin.pushurl", url)
            case(f"fold r3 (R3-CL-H1, {_ORD[i]}): a push URL whose host hides behind # or ? replaces nothing",
                 cl(push + " origin feat", run=nofetch), [P5x])
            g(w, "config", "--unset", "remote.origin.pushurl")
        for name, url in (("# before the @", "https://evil.com#@github.com/owner/repo"),
                          ("? before the @", "https://evil.com?@github.com/owner/repo"),
                          ("a backslash before the @", "ssh://evil.com\\@github.com/owner/repo"),
                          ("a password (refused: no gain from reading one, and a `:` in userinfo is the port's spelling)",
                           "https://user:pw@github.com/owner/repo"),
                          ("a percent-encoded host", "https://github%2Ecom/owner/repo"),
                          ("a port that is not the scheme's own", "https://github.com:8443/owner/repo"),
                          ("a scheme git does not push over", "ftp://github.com/owner/repo"),
                          ("a query", "https://github.com/owner/repo?x=1"), ("a fragment", "https://github.com/owner/repo#x"),
                          ("a relative path (each clone resolves it against itself)", "../origin.git"),
                          ("three path parts", "https://github.com/owner/repo/extra")):
            case(f"fold r3 (R3-CL-H1): {name} names no repository", _repo_key(url), None)
        case("fold r3 (R3-CL-H1): the ssh, scp-like, https and git forms name one repository",
             [_repo_key(u) for u in ("ssh://git@github.com/Owner/Repo.git", "git@github.com:owner/repo.git",
                                     "https://github.com/owner/repo/", "git://github.com/owner/repo", "github.com:owner/repo",
                                     "https://user@github.com:443/owner/repo",
                                     "git@github.com:owner/repo/")], ["github.com/owner/repo"] * 7)
        case("fold r3 (R3-CL-H1): an absolute local path names itself", _repo_key(str(origin) + "\n"), str(origin))
        # r4 fold (R4-CX-B1): a local path is a FILE NAME, so whitespace is part of it. Git keeps a trailing space, a
        # trailing tab and a leading space in a push URL (measured, git 2.49), and pushes to that other directory.
        home = T / "home.git"
        g(T, "init", "-q", "--bare", str(home))
        g(w, "remote", "set-url", "origin", str(home))
        for name, url in (("a trailing space", str(home) + " "), ("a trailing tab", str(home) + "\t"),
                          ("a leading space", " " + str(home))):
            if not url.startswith(" "):
                g(T, "init", "-q", "--bare", url)                         # a second, real repository at that path
            g(w, "config", "remote.origin.pushurl", url)
            got = cl(push + " origin feat", run=nofetch)
            if not url.startswith(" "):
                g(w, "pu" "sh", "-q", "origin", "feat")                  # git really sends it to the OTHER repository
                got = (got, g(url, "rev-parse", "-q", "--verify", "refs/heads/feat") == sha["feat"],
                       subprocess.run(["git", "-C", str(home), "rev-parse", "-q", "--verify", "refs/heads/feat"],
                                      capture_output=True, stdin=subprocess.DEVNULL, timeout=60).returncode != 0)
                want = ([P5x], True, True)
            else:
                want = [P5x]
            case(f"fold r4 (R4-CX-B1): a push URL differing from origin only by {name} replaces nothing", got, want)
            g(w, "config", "--unset", "remote.origin.pushurl")
        g(w, "config", "remote.origin.pushurl", str(home))
        case("fold r4 (R4-CX-B1): control: the identical local push URL replaces", cl(push + " origin feat", run=nofetch),
             [P5])
        g(w, "config", "--unset", "remote.origin.pushurl")
        case("fold r4 (R4-CX-B1): only the one record-ending newline is dropped, every other character kept",
             [_repo_key(u) for u in ("/r/x.git \n", "/r/x.git\t\n", " /r/x.git\n", "/r/x.git\n\n", "/r/x.git")],
             ["/r/x.git ", "/r/x.git\t", None, None, "/r/x.git"])
        case("fold r4 (R4-CX-B1): two records name no repository, even when both are the same path",
             _repo_key("/r/x.git\n/r/x.git\n"), None)
        g(w, "remote", "set-url", "origin", str(origin))
        case("fold r2 (R2-CX-B1): the fixture's origin is restored, and replaces again", cl(push + " origin feat"), [P5])

        # rows 44-45: the trigger against bash itself
        got = _rows_44_45()
        case("row 44: base generator, seed 811 (at least 500 started, 0 missed)", got["base"], True)
        case("row 44: extended generator, seed 1111 (at least 500 started, 0 missed outside xargs)", got["ext"], True)
        case("row 45: decoder differential (no escape form loses a start letter)", got["diff"], True)


# Rows 44 and 45 run each generated command through bash. Bash's answers depend only on bash and the command, never
# on this module, so they are CACHED (keyed by bash's version, the stub and the commands) in the temporary directory
# the process had when this module was imported, before `fixture_git.isolated()` replaced it: a mutation run reuses
# them and only `has_trigger` and `_readings_b` run again. A missing or unreadable entry is recomputed.
import tempfile as _tempfile  # noqa: E402
# A part's child (`_self_test_parts`) runs with the parent's ISOLATED temporary directory, so the parent names the
# cache it found to it in BASH_CACHE_ENV; read here, at import, before the child's own isolation.
BASH_CACHE_ENV = "CI_CAPACITY_BASH_CACHE"
_BASH_CACHE = Path(os.environ.get(BASH_CACHE_ENV) or Path(_tempfile.gettempdir()) / "ci-capacity-bash-cache")


def _bash_answers(kind: str, cmds: list, one) -> list:
    """`one(cmd, workdir)` for every command, in parallel, through the cache."""
    import hashlib
    import shutil
    import tempfile
    ver = subprocess.run(["/bin/bash", "--version"], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                         timeout=10).stdout.split("\n")[0]
    key = hashlib.sha256(json.dumps([ver, kind, _STUB, cmds]).encode()).hexdigest()
    path = _BASH_CACHE / (key + ".json")
    try:
        got = json.loads(path.read_text())
        if isinstance(got, list) and len(got) == len(cmds):
            return got
    except (OSError, ValueError):
        pass
    n = max(1, min(16, (os.cpu_count() or 2) * 2))
    chunks = [list(range(i, len(cmds), n)) for i in range(n)]
    out = [None] * len(cmds)

    def work(idx):
        d = tempfile.mkdtemp()
        try:
            for i in idx:
                out[i] = one(cmds[i], d)
        finally:
            shutil.rmtree(d, ignore_errors=True)

    with ThreadPoolExecutor(n) as ex:
        list(ex.map(work, chunks))
    try:
        _BASH_CACHE.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(out))
        os.replace(tmp, path)
    except OSError:
        pass
    return out


# r1 fold (Codex's row-44 timeout): ONE stub per name per `_rows_44_45` call, logging to the worker's own $STUB_LOG.
# Measured 12-05: macOS scans an executable on its FIRST exec, one at a time system-wide, so 64 freshly written stubs
# exec'd at once took 21-23 s (median 11 s) while one stub exec'd 64 times took 0.04 s. The old stub was rewritten in
# every worker's directory, so under 4 concurrent suites every worker's first command waited past its 10 s guard
# (32 timeouts per copy, 8 of 8 runs red). The guard is not lengthened: the stubs are written and exec'd once, serially,
# before the pool starts.
_STUB = '#!/bin/sh\nprintf "%%s %%s\\n" %s "$1" >> "$STUB_LOG"\n'


def _rows_44_45() -> dict:
    """Plan Task 3 rows 44 and 45: the fenced generators, verbatim, on this module's `has_trigger` and `_readings_b`.
    Each value is True (pass), False, or the exception's text."""
    import random
    from collections import Counter
    from types import SimpleNamespace
    t = SimpleNamespace(has_trigger=has_trigger, _CONT=_CONT, _MARK=_MARK, _readings_b=_readings_b,
                        _truncated=_truncated, _nul_spans=_nul_spans)
    BS, NL, P = "\\", "\n", "pu" + "sh"
    NOISE = ["# $'", "# '", 'echo "\'" >/dev/null', "cat <<'E' >/dev/null\nit's\nE", "cat <<E >/dev/null\nsay \"hi\nE",
             "# x\\", "# $'\\x", ": $'\\c'", "# \"", ": '\\'", "true # g\\"]
    NULS = [BS + "0", BS + "00", BS + "000", BS + "x0", BS + "x00", BS + "c@", BS + "c ", BS + "c`", BS + "400",
            BS + "u0000", BS + "U00000000"]                         # round 12: escapes that decode to NUL
    JUNK = ["junk", "", "x y", BS + "'q", BS + BS, "h", BS + "x68", "\\n", ";git"]
    NOISE_EXT = NOISE + ["# \\0x", ": '\\c@'", ': "\\0"', "echo \\x00 >/dev/null", ": '\\c'", "# \\c", ": '\\x6'",
                         "echo '\\'", ": $'\\c\\\\'", "# \\u", ": `echo '\\'`", "case x in x) : ;; esac",
                         ": $(echo ')')", "{ :; }"]
    PREFIX = ["", "command ", "env ", "/usr/bin/env ", "{ ", "if true; then ", "( ", "true && ", "false || ", "nice "]
    REVERSE = ["echo %s origin feat | xargs git" % P, "printf '%%s\\n' %s origin feat | xargs git" % P,
               "echo %s | xargs -I{} git {} origin feat" % P]          # the excluded class (r11 F2)

    def b_letter(rng, ch):
        c = ch.upper() if rng.random() < 0.15 else ch
        return [c, BS + c, "'" + c + "'", '"' + c + '"', "$'\\x%02x'" % ord(c), "$'\\x%x'" % ord(c),
                "$'\\%03o'" % ord(c), "$'\\u%04x'" % ord(c), None, c + BS + NL, '$"' + c + '"'][rng.randrange(11)] \
            or rng.choice(["''", '""', "$''", '$""']) + c

    def e_letter(rng, ch):
        if rng.random() < 0.15:
            ch = ch.upper()
        x = "x%02x" % ord(ch)
        forms = [lambda: ch, lambda: BS + ch, lambda: "'" + ch + "'", lambda: '"' + ch + '"', lambda: '$"' + ch + '"',
                 lambda: "$'" + BS + x + "'", lambda: "$'" + BS + "x%x" % ord(ch) + "'",
                 lambda: "$'" + BS + "%03o" % ord(ch) + "'", lambda: "$'" + BS + "u%04x" % ord(ch) + "'",
                 lambda: "$'" + BS + "x%02X" % ord(ch) + "'", lambda: "$'" + BS + "%03o" % (ord(ch) + 256) + "'",
                 lambda: '"' + ch + BS + NL + '"', lambda: "$" + BS + NL + "'" + BS + x + "'",
                 lambda: "$" + BS + NL + '"' + ch + '"', lambda: "$'" + BS + "U%08x" % ord(ch) + "'",
                 lambda: "$'" + ch + rng.choice(NULS) + rng.choice(JUNK) + "'",          # round 12: NUL, then junk,
                 lambda: "$'" + rng.choice(NULS) + rng.choice(JUNK) + "'" + ch,          # inside a quoted fragment
                 lambda: "$'" + BS + x + rng.choice(NULS) + rng.choice(JUNK) + "'"]
        s = rng.choice(forms)()
        r = rng.random()
        return rng.choice(["''", '""', "$''", '$""']) + s if r < 0.1 else s + BS + NL if r < 0.2 else s

    def command(rng, ext):
        noise = rng.sample(NOISE_EXT, rng.randint(0, 2)) if ext else [rng.choice(NOISE) for _ in range(rng.randrange(3))]
        sp = lambda w: "".join((e_letter if ext else b_letter)(rng, ch) for ch in w)  # noqa: E731 - verbatim
        cmd = sp("gh") + " pr create" if rng.random() < 0.5 else sp("git") + " " + sp(P) + " origin feat"
        if ext:
            p = rng.choice(PREFIX)
            cmd = p + cmd + {"{ ": "; }", "if true; then ": "; fi", "( ": " )"}.get(p, "")
            if rng.random() < 0.5:
                for _ in range(rng.randint(1, 3)):
                    i = rng.randint(1, len(cmd) - 1)
                    cmd = cmd[:i] + BS + NL + cmd[i:]
            if rng.random() < 0.3:                                    # round 13: inside 1-2 levels of backticks
                cmd = backticks(rng, cmd)
        return NL.join(noise + [cmd])

    def backticks(rng, cmd):
        for _ in range(rng.randint(1, 2)):
            esc = cmd.replace(BS, BS + BS).replace("`", BS + "`")
            cmd = "`" + (esc.replace("$", BS + "$") if rng.random() < 0.5 else esc) + "`"
        return ": " + cmd if rng.random() < 0.5 else 'x="' + cmd.replace('"', BS + '"') + '"'

    def started(cmd, d):
        """The fenced `fuzz` loop body: whether a stub logged `gh …` or `git push`. The stubs live in `stubs`, written
        and exec'd once before any worker runs (see _STUB); the log is the worker's own."""
        log = os.path.join(d, "log")
        if os.path.exists(log):
            os.remove(log)
        subprocess.run(["/bin/bash", "-c", cmd], env={"PATH": stubs + ":/bin:/usr/bin", "HOME": d, "STUB_LOG": log},
                       cwd=d, timeout=10, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
        ran = open(log).read().split(NL) if os.path.exists(log) else []
        return any(r.startswith("gh ") or r == "git " + P for r in ran)

    def fuzz(ext, n, seed):                                           # row 44
        rng = random.Random(seed)
        cmds = (REVERSE if ext else []) + [command(rng, ext) for _ in range(n)]
        ran = _bash_answers("fuzz", cmds, started)
        k, miss = 0, Counter()
        for cmd, s in zip(cmds, ran):
            if s:
                k += 1
                if not t.has_trigger(cmd):
                    miss["excluded (xargs)" if "xargs" in cmd else "MISS"] += 1
        if k < 500 or miss["MISS"]:
            print("row 44 %s seed %d: %d commands, %d started, %s" % ("ext" if ext else "base", seed, len(cmds), k,
                                                                      dict(miss)))
        return k >= 500 and not miss["MISS"]

    def forms():                                                      # every escape form bash 3.2's $'...' reads
        h = "0123456789abcdef"
        out = [BS + "c" + chr(b) for b in range(0x20, 0x7F)] + [BS + "x"] + [BS + "x" + d for d in h + "ABCDEF"]
        out += [BS + "x%02x" % v for v in range(256)] + [BS + "x%02X6" % v for v in range(256)]
        out += [BS + "%o" % v for v in range(8)] + [BS + "%02o" % v for v in range(64)]
        out += [BS + "%03o" % v for v in range(512)] + [BS + "%03o7" % v for v in range(512)]
        for u in "uU":
            for n in range(10):
                for v in ("0", "67", "f", "d800", "dfff", "10ffff", "110000", "ffffffff", "ffffffffff"):
                    if len(v) <= n or v in ("0", "f"):
                        out.append(BS + u + (v * n if v in ("0", "f") else v.rjust(n, "0")))
        return list(dict.fromkeys(out + [BS + chr(b) for b in range(0x20, 0x7F)]))

    def printed(cmd, d):
        r = subprocess.run(["/bin/bash", "-c", cmd], stdin=subprocess.DEVNULL, capture_output=True, timeout=10)
        return None if r.returncode else r.stdout.decode("latin-1")          # None: bash refused the line

    def differential():                                               # row 45
        lost, extra, cases = [], 0, [(f, "h") for f in forms()] + [(BS, "")]   # last: a trailing lone backslash
        bodies = ["g" + esc + tail for esc, tail in cases]
        answers = _bash_answers("diff", ["printf %s $'" + b + "'" for b in bodies], printed)
        for (esc, tail), body, bash in zip(cases, bodies, answers):
            text = ("$'" + body + "'").replace(t._CONT, t._MARK)
            model = t._readings_b(text) + [b for x in t._truncated(text, t._nul_spans(text)) for b in t._readings_b(x)]
            if bash is not None and bash in model:
                continue
            if bash and set(bash) <= set("ghitpusGHITPUS"):          # bash's word could be a start: a LOSS
                lost.append((esc, bash, model))
            else:
                extra += 1                                           # bash's word holds a non-start character
        if lost:
            print("row 45: %d forms, %d mismatches, %d could lose a start letter: %r"
                  % (len(cases), len(lost) + extra, len(lost), lost[:5]))
        return not lost

    import shutil
    import tempfile
    stubs = tempfile.mkdtemp()
    res = {}
    try:
        for name in ("gh", "git"):
            with open(os.path.join(stubs, name), "w") as f:
                f.write(_STUB % (name,))
            os.chmod(os.path.join(stubs, name), 0o755)
            subprocess.run([os.path.join(stubs, name), "warm"], env={"STUB_LOG": os.devnull}, timeout=120,
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for k, fn in (("base", lambda: fuzz(False, 2000, 811)), ("ext", lambda: fuzz(True, 3000, 1111)),
                      ("diff", differential)):
            try:
                res[k] = fn()
            except Exception as exc:                                    # noqa: BLE001 - the case reports it
                res[k] = f"raised {type(exc).__name__}: {exc}"
    finally:
        shutil.rmtree(stubs, ignore_errors=True)
    return res



_FAKE_GH = '''#!{py}
import json, os, sys, time
time.sleep(0.2)                                                  # widens the race window (plan Task 4)
a = sys.argv[1:]
if a[:2] == ["pr", "list"]:
    k = "prs"
elif "--status" in a:
    k = a[a.index("--status") + 1]
else:
    k = "recent"
d = json.load(open(os.environ["CI_CAP_FAKE"]))
if d.get("fail"):
    sys.stderr.write("HTTP 502\\n")
    sys.exit(1)
rows = d.get("prs", []) if k == "prs" else [r for r in d.get("runs", []) if k == "recent" or r["status"] == k]
print(json.dumps(rows))
'''


def _task4_cases(case, part: str = "all") -> None:
    """Task 4: the reservation, under one lock. Real lock files and real git fixtures in a temporary directory outside
    the repository. Rows 1-3, 6, 16-18 run the REAL CLI as processes with a fake `gh` executable on a PATH of its
    own directory and git's; the others call the same code in this process with an injected `gh`."""
    import shutil
    import tempfile
    import threading

    def own(name):                                                  # the cases of `part` (t4a..t4e); "all" runs all
        return part in ("all", name)

    T = Path(tempfile.mkdtemp())
    AT = 1796346000.0                                              # 2026-12-04T01:00:00Z

    def g(cwd, *a):
        r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a],
                           cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
        if r.returncode:
            raise RuntimeError(f"fixture: git {' '.join(a)}: {r.stderr.strip()}")
        return r.stdout.strip()

    def repo(name):
        p = T / name
        g(T, "init", "-q", "-b", "master", str(p))
        g(p, "commit", "-q", "--allow-empty", "-m", "A")
        return p

    def resfile(p):
        return Path(g(p, "rev-parse", "--path-format=absolute", "--git-common-dir")) / "concurrency" / \
            "ci-reservations.json"

    def records(p):
        try:
            return json.loads(resfile(p).read_text())
        except (OSError, ValueError):
            return None

    def stamp(t):
        return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def row(rid, branch, status="in_progress", sha="c" * 40, created=AT - 1000, event="pull_request"):
        return {"databaseId": rid, "workflowName": "CI", "event": event, "headBranch": branch, "headSha": sha,
                "status": status, "conclusion": "success" if status == "completed" else "", "createdAt": stamp(created)}

    def prow(n, branch, sha):
        return {"number": n, "headRefName": branch, "headRefOid": sha, "baseRefName": "master"}

    def safe(f, *a):
        try:
            return f(*a)
        except Exception as exc:                                    # noqa: BLE001 - a case reports any raise
            return ("raised", type(exc).__name__, str(exc))

    # ---- the process half: the real CLI, a fake gh executable, the case's own PATH ----
    bindir = T / "bin"
    bindir.mkdir()
    fake_gh = bindir / "gh"
    fake_gh.write_text(_FAKE_GH.replace("{py}", sys.executable))
    fake_gh.chmod(0o755)
    gitdir = os.path.dirname(shutil.which("git") or "/usr/bin/git")
    PATH = f"{bindir}{os.pathsep}{gitdir}"
    if own("t4a"):
        case("T4 row 18: the case PATH reaches the fixture's fake gh, never another",
             shutil.which("gh", path=PATH), str(fake_gh))

    def world(name, data):
        f = T / f"{name}.json"
        f.write_text(json.dumps(data))
        return f

    def env(fake, override=False):
        e = {k: v for k, v in os.environ.items() if k not in (OVERRIDE, "GH_REPO")}
        e.update(PATH=PATH, CI_CAP_FAKE=str(fake))
        if override:
            e[OVERRIDE] = "1"
        return e

    script = str(Path(__file__).resolve())

    def cli(cwd, fake, *args, override=False, timeout=60):
        try:
            r = subprocess.run([sys.executable, script, *args], cwd=cwd, env=env(fake, override), capture_output=True,
                               text=True, stdin=subprocess.DEVNULL, timeout=timeout)
            return r.returncode, r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            return "timeout", ""

    empty = world("empty", {"runs": [], "prs": []})

    if own("t4a"):
        # row 17 first, in the background: a live process holds the lock and never releases it (it exits by itself after
        # 120 s, so a crash of this suite leaves no holder behind; the case kills it first)
        r17 = repo("r17")
        lock17 = resfile(r17).parent / "lock"
        lock17.parent.mkdir(parents=True)
        holder = subprocess.Popen([sys.executable, "-c", "import fcntl,sys,time\nf=open(sys.argv[1],'a')\n"
                                   "fcntl.flock(f, fcntl.LOCK_EX)\nprint('held', flush=True)\ntime.sleep(120)\n",
                                   str(lock17)], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, text=True)
        holder.stdout.readline()
        got17 = {}

        # The asker is the real CLI, `main` in its own process, with the lock deadline set to D17 instead of
        # LOCK_DEADLINE_S, so the case waits seconds, not the production quarter minute (S1 Task 4 speed fold).
        # `_locked` reads the module's LOCK_DEADLINE_S when it is called, so the wait below is measured against the
        # deadline this process was given; nothing in the production entry reads D17.
        # Task 5 Step 6 (deflake): the wait is timed INSIDE the child, around `main` alone, and reported on stderr.
        # Timed from the parent it also held the interpreter's start and the module's load, which under four
        # concurrent copies of this suite passed the 8 s margin (3 of 4 runs measured) while the lock wait was right.
        D17 = 2.0
        asker17 = ("import importlib.util, sys, time\n"
                   "s = importlib.util.spec_from_file_location('cc', sys.argv[1]); m = importlib.util.module_from_spec(s)\n"
                   "s.loader.exec_module(m)\n"
                   "m.LOCK_DEADLINE_S = float(sys.argv[2])\n"
                   "t0 = time.monotonic(); rc = m.main(sys.argv[3:])\n"
                   "print('\\nmain-waited %r' % (time.monotonic() - t0), file=sys.stderr)\n"
                   "sys.exit(rc)\n")

        def ask17():
            try:
                r = subprocess.run([sys.executable, "-c", asker17, script, str(D17), "--ask", "pr-create", "--branch",
                                    "a"], cwd=r17, env=env(empty), capture_output=True, text=True,
                                   stdin=subprocess.DEVNULL, timeout=D17 + 20)
                got17["r"] = r.returncode, r.stdout + r.stderr
                m17 = re.search(r"^main-waited (\S+)$", r.stderr, re.M)
                got17["s"] = float(m17.group(1)) if m17 else -1
            except subprocess.TimeoutExpired:
                got17["r"], got17["s"] = ("timeout", ""), -1
        th17 = threading.Thread(target=ask17)
        th17.start()

    if own("t4a"):
        # rows 1-2
        r1 = repo("r1")
        rc, out = cli(r1, empty, "--ask", "pr-create", "--branch", "a")
        recs = records(r1) or []
        case("T4 row 1: an admit is rc 0 and records one reservation for a, seen empty",
             (rc, [(x["branch"], x["kind"], x["seen"]) for x in recs], len(recs) == 1 and recs[0]["id"] in out),
             (0, [("a", "pr-create", [])], True))
        rc, out = cli(r1, empty, "--ask", "pr-create", "--branch", "b")
        case("T4 row 2: a live reservation counts: a second ask with GitHub showing nothing is rc 1", rc, 1)

    if own("t4b"):
        # row 3: 5 repeats, each two real processes started together from two linked worktrees of one clone. 5, not
        # the plan's 20 (S1 Task 4 speed fold): with the flock removed or made shared, EVERY repeat went red (0 of 20
        # passed, in each of 4 runs), so one repeat already kills those mutants and five keep a margin for a lock that
        # fails only sometimes; each repeat costs two interpreters and twelve fake-gh processes.
        pairs = []
        for i in range(5):
            p = repo(f"r3-{i}")
            g(p, "worktree", "add", "-q", str(T / f"r3-{i}-wt"))
            pairs.append((p, T / f"r3-{i}-wt"))

        # Task 5 Step 6 (deflake): each ask is the real CLI's `main`, through row 17's shim, with the lock deadline
        # and the invocation deadline set to D3 instead of the production 15 s and 40 s. Measured: under four
        # concurrent copies of this suite (12 cores) the winner held the lock past 15 s, so the loser exited 2
        # (CANNOT RUN naming the lock) and the repeat read [0, 2]: the lock DID serialise them, a wall-clock deadline
        # expired under load. The deadline is row 17's subject, not this row's; this row asserts the loser waits
        # and then READS the winner's reservation (rc 1). With the flock removed or made shared both still admit.
        D3 = 120.0
        asker3 = ("import importlib.util, sys\n"
                  "s = importlib.util.spec_from_file_location('cc', sys.argv[1]); m = importlib.util.module_from_spec(s)\n"
                  "s.loader.exec_module(m)\n"
                  "m.LOCK_DEADLINE_S = float(sys.argv[2])\n"
                  "sys.exit(m.main(sys.argv[3:], run=m.deadline_run(float(sys.argv[2]))))\n")

        def start(cwd):
            return subprocess.Popen([sys.executable, "-c", asker3, script, str(D3), "--ask", "pr-create", "--branch",
                                     cwd.name], cwd=cwd, env=env(empty), stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        procs = [(start(a), start(b)) for a, b in pairs]
        rcs = []
        for a, b in procs:
            try:
                rcs.append(sorted((a.wait(timeout=2 * D3 + 20), b.wait(timeout=2 * D3 + 20))))
            except subprocess.TimeoutExpired:
                a.kill(), b.kill()
                rcs.append("timeout")
        case("T4 row 3: two raced asks from two linked worktrees: one rc 0 and one rc 1, in 5 of 5 repeats",
             sum(1 for x in rcs if x == [0, 1]), 5)

    if own("t4a"):
        # rows 6 and 16: a corrupt file, then --repair
        r6 = repo("r6")
        f6 = resfile(r6)
        f6.parent.mkdir(parents=True)
        f6.write_bytes(b"not json")
        rc, out = cli(r6, empty, "--ask", "pr-create", "--branch", "a")
        case("T4 row 6: a corrupt file is rc 2 naming the file, --repair and NOT RUN; its bytes unchanged",
             (rc, str(f6) in out, "--repair" in out, "NOT RUN" in out, f6.read_bytes()), (2, True, True, True, b"not json"))
        rc, out = cli(r6, empty, "--repair")
        kept = sorted(f6.parent.glob("ci-reservations.json.corrupt-*"))
        case("T4 row 16: --repair keeps the old bytes in ci-reservations.json.corrupt-<epoch> and starts []",
             (rc, [k.read_bytes() for k in kept], records(r6), bool(kept) and all(str(k) in out for k in kept)),
             (0, [b"not json"], [], True))
        rc, _ = cli(r6, empty, "--ask", "pr-create", "--branch", "a")
        case("T4 row 16: after --repair an ask works", rc, 0)

    # ---- the in-process half: the same code, an injected gh, real git and real locks ----
    state = {"runs": [], "prs": [], "fail": False}

    def frun(argv):
        if argv[:1] == ["git"]:
            r = subprocess.run(argv, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
            return r.returncode, r.stdout, r.stderr
        if state["fail"]:
            return 1, "", "HTTP 502"
        if argv[:3] == ["gh", "pr", "list"]:
            return 0, json.dumps(state["prs"]), ""
        k = argv[argv.index("--status") + 1] if "--status" in argv else None
        return 0, json.dumps([r for r in state["runs"] if k is None or r["status"] == k]), ""

    def ask(p, *args, now=AT, limit=1, override=False, run=frun):
        lines = []
        got = safe(_command, list(args), str(p), run, now, override, lines.append, limit)
        return got, "\n".join(map(str, lines))

    def ids(p):
        return [x["id"] for x in records(p) or []]

    def setw(runs=(), prs=None, fail=False):
        state.update(runs=list(runs), fail=fail)
        if prs is not None:
            state["prs"] = prs

    if own("t4c"):
        # row 4
        r4 = repo("r4")
        setw()
        ask(r4, "--ask", "pr-create", "--branch", "a")
        setw([row(1, "a", created=AT + 10)])
        rc, _ = ask(r4, "--ask", "pr-create", "--branch", "b", now=AT + 20, limit=2)
        case("T4 row 4: a reservation ends when ITS run appears: the count is 1 run, not 2 (limit 2 admits)",
             (rc, [x["branch"] for x in records(r4) or []]), (0, ["b"]))

        # row 5
        r5 = repo("r5")
        setw()
        ask(r5, "--ask", "pr-create", "--branch", "a")
        case("T4 row 5: at at + 599 the reservation is still counted",
             ask(r5, "--ask", "pr-create", "--branch", "b", now=AT + 599)[0], 1)
        case("T4 row 5: at at + 600 the reservation has ended",
             ask(r5, "--ask", "pr-create", "--branch", "b", now=AT + 600)[0], 0)

        # row 7
        r7 = repo("r7")
        setw()
        ask(r7, "--ask", "pr-create", "--branch", "a", limit=2)
        ask(r7, "--ask", "pr-create", "--branch", "b", limit=2)
        both = ids(r7)
        rc, _ = ask(r7, "--release", both[0] if both else "missing")
        case("T4 row 7: --release removes exactly its record", (rc, len(both), ids(r7)), (0, 2, both[1:2]))
        case("T4 row 7: --release of an unknown id is rc 1", ask(r7, "--release", "nope")[0], 1)

        # row 8
        r8 = repo("r8")
        setw([row(2, "x")])
        rc, out = ask(r8, "--ask", "pr-create", "--branch", "a", override=True)
        case("T4 row 8: the override admits at the limit, still records, and names itself",
             (rc, [x["branch"] for x in records(r8) or []], OVERRIDE in out), (0, ["a"], True))

        # rows 10 and 15
        r10 = repo("r10")
        setw()
        ask(r10, "--ask", "pr-create", "--branch", "a", limit=2)
        before = resfile(r10).read_bytes() if resfile(r10).exists() else None
        setw(fail=True)
        rc, out = ask(r10, "--ask", "pr-create", "--branch", "b", limit=2)
        case("T4 row 10: gh failing under the lock is rc 2 and writes nothing",
             (rc, before is not None and resfile(r10).read_bytes() == before), (2, True))
        r15 = repo("r15")
        rc, out = ask(r15, "--ask", "pr-create", "--branch", "a", override=True)
        case("T4 row 15: the override passes CANNOT RUN (gh fails): rc 0, NOT RUN printed, no record",
             (rc, "NOT RUN" in out, records(r15)), (0, True, None))
        setw()
        f15 = resfile(r15)
        f15.parent.mkdir(parents=True, exist_ok=True)
        f15.write_bytes(b"[{]")
        rc, out = ask(r15, "--ask", "pr-create", "--branch", "a", override=True)
        case("T4 row 15: the override passes CANNOT RUN (a corrupt file): rc 0, NOT RUN printed, bytes unchanged",
             (rc, "NOT RUN" in out, f15.read_bytes()), (0, True, b"[{]"))

        # row 11
        r11 = repo("r11")
        setw()
        ask(r11, "--ask", "pr-create", "--branch", "a")
        setw([row(7, "a", created=AT - 61)])
        case("T4 row 11: a run created before at - 60 does not end the reservation (limit 2 still refuses)",
             ask(r11, "--ask", "pr-create", "--branch", "b", limit=2)[0], 1)
        later = WorkflowRun(8, "CI", "pull_request", "a", "c" * 40, "in_progress", "", AT + 5)
        res = safe(lambda: Reservation("r", "h", "pr-create", "a", None, None, frozenset({8}), None, AT))
        case("T4 row 11: a run already in seen is never the reservation's own (is_own_run)",
             safe(lambda: is_own_run(res, later)), False)
        case("T4 row 11: a later run of the branch not in seen IS its own (is_own_run)",
             safe(lambda: is_own_run(res, later._replace(id=9))), True)
        case("T4 row 11: a run created before at - 60 is never its own (is_own_run)",
             safe(lambda: is_own_run(res._replace(seen=frozenset()), later._replace(id=9, created=AT - 61))), False)

        # rows 12-13: a land reservation
        r12 = repo("r12")
        setw()
        rc, out = ask(r12, "--ask", "land", "--holder", "batch-ci-land")
        land = out.strip() or "missing"
        setw([row(30, "zzz", created=AT + 5)])
        ask(r12, "--ask", "pr-create", "--branch", "c", limit=3)
        survived = land in ids(r12)
        if ids(r12):
            ask(r12, "--release", ids(r12)[-1])
        setw([row(30, "zzz", status="completed", created=AT + 5)])
        rc, out = ask(r12, "--ask", "pr-create", "--branch", "b")
        case("T4 row 12: a land reservation survives an unrelated run; the next ask is rc 1 naming batch-ci-land",
             (survived, land in ids(r12), rc, "batch-ci-land" in out), (True, True, 1, True))
        rc, _ = ask(r12, "--bind", land, "--branch", "m", "--sha", "s" * 40)
        setw([row(31, "m", sha="s" * 40, created=AT + 30)])
        rc2, _ = ask(r12, "--ask", "pr-create", "--branch", "x", now=AT + 40, limit=2)
        case("T4 row 13: --bind makes a land reservation end on its own run", (rc, rc2, land in ids(r12)), (0, 0, False))
        case("T4 row 13: --bind of an unknown id is rc 1",
             ask(r12, "--bind", "nope", "--branch", "m", "--sha", "s")[0], 1)

        # row 19: a rerun
        r19 = repo("r19")
        setw([row(9, "feat", status="completed")])
        rc, _ = ask(r19, "--ask", "rerun", "--run-id", "9")
        setw([row(9, "feat", status="in_progress")])
        rc2, _ = ask(r19, "--ask", "pr-create", "--branch", "b", now=AT + 5, limit=2)
        case("T4 row 19: a rerun's reservation ends when its run is in flight again", (rc, rc2, len(ids(r19))), (0, 0, 1))

        # row 20: an older run of the same branch and sha
        r20 = repo("r20")
        S = "5" * 40
        setw([row(5, "feat", sha=S, created=AT - 30)])
        rc, out = ask(r20, "--ask", "push", "--branch", "feat", "--sha", S, override=True)
        push_id = ids(r20)[0] if ids(r20) else "missing"
        ask(r20, "--ask", "pr-create", "--branch", "c", limit=3)
        while_running = push_id in ids(r20)
        if ids(r20):
            ask(r20, "--release", ids(r20)[-1])
        setw([row(5, "feat", sha=S, status="completed", created=AT - 30)])
        rc, out = ask(r20, "--ask", "pr-create", "--branch", "b")
        case("T4 row 20: an older run of the same branch and sha (inside the skew) never ends the reservation: "
             "the b ask is rc 1 naming it", (while_running, rc, push_id in out), (True, 1, True))
        setw([row(5, "feat", sha=S, status="completed", created=AT - 30), row(6, "feat", sha=S, created=AT + 5)])
        ask(r20, "--ask", "pr-create", "--branch", "d", now=AT + 10, limit=2)
        case("T4 row 20: a new run of the branch and sha drops the record",
             (push_id != "missing", push_id in ids(r20)), (True, False))

        # row 21: a re-run of a completed older run
        r21 = repo("r21")
        setw([row(4, "feat", sha=S, status="completed", created=AT - 30)])
        ask(r21, "--ask", "push", "--branch", "feat", "--sha", S)
        setw([row(4, "feat", sha=S, status="in_progress", created=AT - 30)])
        case("T4 row 21: a re-run of a COMPLETED run already in seen does not end the reservation (limit 2 refuses)",
             ask(r21, "--ask", "pr-create", "--branch", "b", now=AT + 5, limit=2)[0], 1)

    if own("t4c") or own("t4d") or own("t4e"):
        # ---- the hook path: classify, then decide under the lock ----
        origin, w = T / "origin.git", T / "w"
        g(T, "init", "-q", "--bare", "-b", "master", str(origin))
        g(T, "init", "-q", "-b", "master", str(w))
        (w / "a.txt").write_text("one\n")
        g(w, "add", "a.txt")
        g(w, "commit", "-q", "-m", "A")
        for b in ("feat", "other"):
            g(w, "checkout", "-q", "-b", b, "master")
            (w / f"{b}.txt").write_text(b)
            g(w, "add", f"{b}.txt")
            g(w, "commit", "-q", "-m", b)
        g(w, "checkout", "-q", "master")
        g(w, "remote", "add", "origin", str(origin))
        g(w, "pu" "sh", "-q", "origin", "master", "feat", "other")
        g(w, "fetch", "-q", "origin")
        g(w, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/master")
        g(w, "checkout", "-q", "feat")
        w3 = T / "w3"
        g(T, "clone", "-q", str(origin), str(w3))
        g(w3, "branch", "-q", "feat", "origin/feat")
        g(w3, "branch", "-q", "other", "origin/other")
        g(w3, "checkout", "-q", "-b", "third")
        sha = {b: g(w, "rev-parse", b) for b in ("feat", "other")}
        ci = T / "ci.yml"
        ci.write_text("name: CI\non:\n  pull_request:\n    branches: [master]\njobs:\n  t:\n    runs-on: ubuntu-latest\n")
        PRS = [prow(5, "feat", sha["feat"]), prow(8, "other", sha["other"])]
        push = "git " + "pu" "sh"
        two_push = f"{push} origin feat && {push} origin other"
        push_create = f"{push} origin feat && gh pr create --fill"

        def hook(cwd, cmd, now=AT, limit=1, run=frun, override=False):
            return safe(lambda: reserve_command(cmd, str(cwd), run, now, override, "t", "tu1", limit, ci_yml=ci))

        def verdict(got):
            return got[0] if isinstance(got, tuple) and len(got) == 3 else got

        def clear(p):
            shutil.rmtree(resfile(p).parent, ignore_errors=True)

    if own("t4c"):
        # row 9: a second push to the same branch waits for the first
        clear(w)
        setw([row(50, "feat", created=AT - 1000)], prs=PRS)
        ask(w, "--ask", "push", "--branch", "feat", "--sha", "1" * 40, override=True)
        s1 = ids(w)[0] if ids(w) else "missing"
        got = hook(w, push + " origin feat", now=AT + 5)
        case("T4 row 9: a push to feat while feat's earlier push is reserved is REFUSED, naming the reservation",
             (verdict(got), s1 in "\n".join(got[2]) if verdict(got) == "REFUSE" else None), ("REFUSE", True))
        setw([row(50, "feat", created=AT - 1000), row(51, "feat", sha="1" * 40, created=AT + 3)])
        got = hook(w, push + " origin feat", now=AT + 6)
        case("T4 row 9: once s1's run is visible the push is ADMITTED (it replaces that run; the reservation ended)",
             (verdict(got), s1 in ids(w)), ("ADMIT", False))

        # row 14: the decision reads GitHub under the lock
        clear(w)
        setw([], prs=PRS)
        calls = {}

        def counting(argv):
            if argv[:3] == ["gh", "run", "list"]:
                k = argv[argv.index("--status") + 1] if "--status" in argv else "recent"
                calls[k] = calls.get(k, 0) + 1
                rows = [] if calls[k] == 1 else [row(60, "zzz", status="in_progress")]
                return 0, json.dumps([r for r in rows if k == "recent" or r["status"] == k]), ""
            return frun(argv)
        case("T4 row 14: the decision reads GitHub under the lock (first read empty, the later one full): REFUSE",
             verdict(hook(w, "gh pr create --fill", run=counting)), "REFUSE")

        # row 22: sibling starts of one command count each other
        for p in (w, w3):
            clear(p)
            resfile(p).parent.mkdir(parents=True)
            resfile(p).write_text("[]")
        setw([], prs=PRS)
        got1 = hook(w, two_push)
        got2 = hook(w3, push_create)
        case("T4 row 22: two sibling pushes at limit 1 are REFUSED together; the file is byte-identical",
             (verdict(got1), resfile(w).read_text()), ("REFUSE", "[]"))
        case("T4 row 22: a push and a pr-create on a third branch at limit 1 are REFUSED together; the file is "
             "byte-identical", (verdict(got2), resfile(w3).read_text()), ("REFUSE", "[]"))
        got1 = hook(w, two_push, limit=2)
        got2 = hook(w3, push_create, limit=2)
        case("T4 row 22: the same two commands at limit 2 are admitted with two records each",
             (verdict(got1), sorted((x["kind"], x["branch"]) for x in records(w) or []), verdict(got2),
              sorted((x["kind"], x["branch"]) for x in records(w3) or [])),
             ("ADMIT", [("push", "feat"), ("push", "other")], "ADMIT", [("pr-create", "third"), ("push", "feat")]))

        # row 8 on the hook path: the override admits a refused push, records it with the caller's tool-use id, names itself
        clear(w)
        setw([row(80, "zzz")], prs=PRS)
        got = safe(lambda: reserve_command(push + " origin feat", str(w), lambda argv: frun(argv), AT, True, "t2", "tu2", 1,
                                           ci_yml=ci))
        case("T4 row 8 (hook path): the override admits a refused push, records holder and tool-use id, names itself",
             (verdict(got), [(x["kind"], x["holder"], x["tool_use_id"]) for x in records(w) or []],
              isinstance(got, tuple) and len(got) == 3 and any(OVERRIDE in line for line in got[2])),
             ("ADMIT", [("push", "t2", "tu2")], True))

        # backlog #1028 open body r1: the `unread` start an expanding heredoc body adds is decided BEFORE the command's
        # other starts: it holds no reservation, so with nothing in flight it does not refuse the start beside it
        body, got = ' --fill --body "$(cat <<EOF\nin $HOME\nEOF\n)"', []
        for rows in ([], [row(80, "zzz")]):
            clear(w)
            setw(rows, prs=PRS)
            got.append(verdict(hook(w, "gh pr create" + body)))
        case("backlog #1028 open body r1: a pr-create with an expanding body is admitted with nothing in flight, and "
             "refused beside another run", got, ["ADMIT", "REFUSE"])

        # the workflow file is the one the caller names: with a pull_request trigger on `release` only, a branch update to
        # feat (pull request 5, base master) starts no run, so the same over-the-limit update is admitted and writes nothing
        ci_rel = T / "ci-release.yml"
        upd = push
        ci_rel.write_text(ci.read_text().replace("[master]", "[release]"))
        clear(w)
        setw([row(80, "zzz")], prs=PRS)
        got = safe(lambda: reserve_command(upd + " origin feat", str(w), frun, AT, False, "t", "tu3", 1, ci_yml=ci_rel))
        case("T4 ci_yml: a branch update the named workflow does not trigger is admitted and records nothing",
             (verdict(got), records(w)), ("ADMIT", None))
        case("T4 ci_yml: the same command against the master-triggered workflow is refused (control)",
             verdict(hook(w, upd + " origin feat")), "REFUSE")

        # row 23: a pr-create reservation ends on its own run
        clear(w)
        setw([], prs=PRS)
        got = hook(w, "gh pr create --fill")
        branches = [x["branch"] for x in records(w) or []]
        setw([row(70, "feat", sha=sha["feat"], created=AT + 5)])
        rc, _ = ask(w, "--ask", "pr-create", "--branch", "b", now=AT + 10, limit=2)
        case("T4 row 23: the hook path's pr-create records branch feat and ends on feat's run",
             (verdict(got), branches, rc, [x["branch"] for x in records(w) or []]), ("ADMIT", ["feat"], 0, ["b"]))

    if own("t4d"):
        # ---- r1 fold: every failure ends as CANNOT RUN (R1-CX-B1 = R1-CL-B1), each site naming its cause ----
        G = globals()
        setw([], prs=PRS)

        def cannot(got, *words):
            rc, out = got
            return rc, "NOT RUN" in out, all(w in out for w in words), "crashed" in out

        b1 = repo("b1")
        cd = resfile(b1).parent
        cd.write_text("a file where the directory goes")
        case("T4 fold B1: a regular file at .git/concurrency is CANNOT RUN rc 2 naming the lock, not a crash",
             cannot(ask(b1, "--ask", "pr-create", "--branch", "a"), "cannot be opened", str(cd)), (2, True, True, False))
        rc, out = ask(b1, "--ask", "pr-create", "--branch", "a", override=True)
        case("T4 fold B1: the same, under the override: rc 0, NOT RUN printed, nothing written",
             (rc, "NOT RUN" in out, cd.read_text()), (0, True, "a file where the directory goes"))
        b2 = repo("b2")
        (resfile(b2).parent / "lock").mkdir(parents=True)
        case("T4 fold B1: a directory at concurrency/lock is CANNOT RUN rc 2 naming the lock, not a crash",
             cannot(ask(b2, "--ask", "pr-create", "--branch", "a"), "cannot be opened"), (2, True, True, False))
        for label, raw in (("NaN", "NaN"), ("Infinity", "Infinity"), ("10**400", "1" + "0" * 400)):
            b3 = repo(f"b3-{label[:3]}")
            resfile(b3).parent.mkdir(parents=True)
            resfile(b3).write_text('[{"id": "r1", "holder": "h", "kind": "pr-create", "branch": "a", "sha": null, '
                                   '"run_id": null, "seen": [], "tool_use_id": null, "at": ' + raw + '}]')
            case(f"T4 fold B1: an `at` of {label} is a corrupt file: rc 2 naming --repair, not a crash",
                 cannot(ask(b3, "--ask", "pr-create", "--branch", "b", limit=2), "--repair"), (2, True, True, False))
        b4 = repo("b4")
        resfile(b4).parent.mkdir(parents=True)
        resfile(b4).write_text("[" * 200000 + "]" * 200000)
        case("T4 fold B1: JSON nested 200000 deep is a corrupt file: rc 2 naming --repair, not a crash",
             cannot(ask(b4, "--ask", "pr-create", "--branch", "a"), "nested too deeply", "--repair"), (2, True, True, False))
        b5 = repo("b5")
        rc, out = ask(b5, "--ask", "rerun", "--run-id", "\u00b2")
        case("T4 fold B1: a --run-id of a non-ASCII digit is a usage error, rc 1, writing nothing",
             (rc, "usage" in out, records(b5)), (1, True, None))
        b6 = repo("b6")
        ask(b6, "--ask", "pr-create", "--branch", "a", limit=2)
        d6 = resfile(b6).parent
        before6 = resfile(b6).read_bytes() if resfile(b6).exists() else None
        d6.chmod(0o555)
        try:
            got6 = ask(b6, "--ask", "pr-create", "--branch", "b", limit=2)
        finally:
            d6.chmod(0o755)
        case("T4 fold B1: a save that fails is CANNOT RUN rc 2 naming the file; its bytes unchanged",
             (cannot(got6, "cannot be written"), before6 is not None and resfile(b6).read_bytes() == before6),
             ((2, True, True, False), True))

        # layer (b): an exception of a type no site expects, injected where GitHub is read
        def boom(*a, **k):
            raise RuntimeError("injected")
        saved = G["gh_runs"]
        G["gh_runs"] = boom
        try:
            b7 = repo("b7")
            got7 = ask(b7, "--ask", "pr-create", "--branch", "a")
            got7o = ask(b7, "--ask", "pr-create", "--branch", "a", override=True)
            setw([], prs=PRS)
            got7h = hook(w, "gh pr create --fill")
        finally:
            G["gh_runs"] = saved
        case("T4 fold B1 (b): any other exception in a command mode is CANNOT RUN rc 2 naming its type",
             cannot(got7, "crashed with RuntimeError: injected")[:3], (2, True, True))
        case("T4 fold B1 (b): the same under the override is rc 0 with NOT RUN, writing nothing (P12)",
             (got7o[0], "NOT RUN" in got7o[1], records(b7)), (0, True, None))
        case("T4 fold B1 (b): on the hook path any other exception is CannotRun naming its type",
             (got7h[:2], "RuntimeError: injected" in str(got7h)), (("raised", "CannotRun"), True))

        # ---- R1-CX-M1 = R1-CL-L2, R1-CL-L1: --repair never replaces an archive, and keeps a readable file ----
        rp = repo("rp")
        fp = resfile(rp)
        fp.parent.mkdir(parents=True)
        fp.write_bytes(b"first")
        ask(rp, "--repair", now=AT)
        fp.write_bytes(b"second")
        rc, out = ask(rp, "--repair", now=AT)
        case("T4 fold L2: two repairs in one second keep BOTH old files, each under its own name",
             (rc, sorted(k.read_bytes() for k in fp.parent.glob("ci-reservations.json.corrupt-*")), records(rp)),
             (0, [b"first", b"second"], []))
        rh = repo("rh")
        ask(rh, "--ask", "pr-create", "--branch", "a", limit=2)
        live = ids(rh)
        rc, out = ask(rh, "--repair")
        case("T4 fold L1: --repair of a readable file is rc 1, keeps its live reservation and archives nothing",
             (rc, len(live), ids(rh) == live, sorted(resfile(rh).parent.glob("*.corrupt-*"))), (1, 1, True, []))

        # ---- R1-CL-L3: a reservation dated in the future counts (fail-safe) and says so ----
        rf = repo("rf")
        ask(rf, "--ask", "pr-create", "--branch", "a", now=AT + 1000)
        rc, out = ask(rf, "--ask", "pr-create", "--branch", "b", now=AT)
        case("T4 fold L3: a reservation dated 1000 s ahead still counts, printed as dated in the future, never 0s",
             (rc, "dated 1000s in the future" in out, "0s old" in out), (1, True, False))

        # ---- R1-CL-M1: every reservation write is made while the lock is held ----
        def locked_now(d):                      # asks for a SHARED lock: only an exclusive holder refuses one
            fd = os.open(Path(d) / "lock", os.O_RDWR | os.O_CREAT, 0o644)
            try:
                fcntl.flock(fd, fcntl.LOCK_NB | fcntl.LOCK_SH)
            except BlockingIOError:
                return True
            finally:
                os.close(fd)
            return False
        saw = []
        real_save = G["_save"]

        def probe(path, rows):
            saw.append(locked_now(path.parent))
            return real_save(path, rows)
        G["_save"] = probe
        try:
            rm = repo("rm")
            ask(rm, "--ask", "pr-create", "--branch", "a", limit=2)
            ask(rm, "--release", ids(rm)[0] if ids(rm) else "missing")
        finally:
            G["_save"] = real_save
        case("T4 fold M1: both writes (an admit, a release) are made while the lock is held, and held EXCLUSIVELY: a "
             "shared lock on it is refused", saw, [True, True])

        # ---- R1-CL-M2: an `unread` or `pr-ready` start writes no reservation and is no provisional one ----
        for p_ in (w,):
            clear(p_)
            resfile(p_).parent.mkdir(parents=True)
            resfile(p_).write_text("[]")
        setw([], prs=PRS)
        got = hook(w, "sudo gh pr create")
        case("T4 fold M2: an unread start at limit 1 is admitted and writes nothing (the file is byte-identical)",
             (verdict(got), resfile(w).read_text()), ("ADMIT", "[]"))
        got = hook(w, "gh pr ready 5")
        case("T4 fold M2: a pr-ready start at limit 1 is admitted and writes nothing (the file is byte-identical)",
             (verdict(got), resfile(w).read_text()), ("ADMIT", "[]"))
        got = hook(w, "sudo gh pr create && gh pr create --fill")
        case("T4 fold M2: an unread start is no provisional reservation: a sibling pr-create at limit 1 is admitted",
             (verdict(got), [x["kind"] for x in records(w) or []]), ("ADMIT", ["pr-create"]))

        # ---- R1-CL-L4 and L5: the decision reads its inputs under the lock, and no fetch is made there ----
        fetches = {"before": 0, "under": 0, "git_under": 0}

        def watching(p_, prs_seq):
            n = {"prs": 0}

            def run_(argv):
                if argv[:1] == ["git"]:
                    under = locked_now(resfile(p_).parent)
                    if under:
                        fetches["git_under"] += 1
                    if "fetch" in argv:
                        fetches["under" if under else "before"] += 1
                if argv[:3] == ["gh", "pr", "list"]:
                    n["prs"] += 1
                    return 0, json.dumps(prs_seq[min(n["prs"], len(prs_seq)) - 1]), ""
                return frun(argv)
            return run_
        clear(w)
        resfile(w).parent.mkdir(parents=True)
        setw([], prs=PRS)
        got = hook(w, push + " origin feat", limit=2, run=watching(w, [PRS]))
        case("T4 fold L4: a counted push fetches before the lock, and under it no git command runs (answers are kept)",
             (verdict(got), fetches["before"] > 0, fetches["under"], fetches["git_under"]), ("ADMIT", True, 0, 0))
        fetches.update(before=0, under=0, git_under=0)
        clear(w3)
        resfile(w3).parent.mkdir(parents=True)
        got = hook(w3, push_create, run=watching(w3, [[], PRS]))
        case("T4 fold L5: the pull requests are read under the lock: feat's, absent before it, makes the push count "
             "(limit 1 refuses)", verdict(got), "REFUSE")
        case("T4 fold L4: a fetch the first pass did not make is not made under the lock (it counts as failed)",
             fetches["under"], 0)
        clear(w3)
        setw([], prs=[])
        rc, _ = ask(w3, "--ask", "pr-create", "--branch", "third", limit=2)
        got = hook(w3, push + " origin third")
        case("T4 fold L5: a push to a branch with no pull request yet, which a live pr-create reservation holds, "
             "counts (limit 1 refuses)", (rc, verdict(got)), (0, "REFUSE"))
        clear(w3)
        resfile(w3).parent.mkdir(parents=True)
        resfile(w3).write_text("[]")
        got = hook(w3, push + " origin third")
        case("T4 fold L5: the same push with no such reservation is admitted and writes nothing (control)",
             (verdict(got), resfile(w3).read_text()), ("ADMIT", "[]"))

        # ---- R2-CX-B1: a push the pre-lock pass did not count is re-decided under the lock from fresh reads, ----
        # ---- whatever branch the held reservations name (Codex's scenario: feat has no PR before the lock) ----
        clear(w)
        setw([], prs=[])
        rc, _ = ask(w, "--ask", "pr-create", "--branch", "other", limit=2)
        got = hook(w, push + " origin feat", run=watching(w, [[], PRS]))
        case("T4 fold R2-B1: a push with no pull request before the lock, whose pull request appears under it, is "
             "refused at limit 1 while a pr-create for ANOTHER branch holds the slot",
             (rc, verdict(got), [x["kind"] for x in records(w) or []]), (0, "REFUSE", ["pr-create"]))
        clear(w)
        resfile(w).parent.mkdir(parents=True)
        got = hook(w, push + " origin feat", run=watching(w, [[], PRS]))
        case("T4 fold R2-B1: the same push with the slot free is admitted and reserves its run (control)",
             (verdict(got), [x["kind"] for x in records(w) or []]), ("ADMIT", ["push"]))
        clear(w)
        rc, _ = ask(w, "--ask", "pr-create", "--branch", "other", limit=2)
        elsewhere = [dict(PRS[0], baseRefName="release"), PRS[1]]
        got = hook(w, push + " origin feat", run=watching(w, [elsewhere, PRS]))
        case("T4 fold R2-B1: a push whose pull request's base ci.yml does not list before the lock, retargeted to "
             "master under it, is refused at limit 1 while a pr-create for ANOTHER branch holds the slot",
             (rc, verdict(got)), (0, "REFUSE"))
        clear(w)
        rc, _ = ask(w, "--ask", "pr-create", "--branch", "other", limit=2)

        def failing_under(p_):
            n = {"prs": 0}

            def run_(argv):
                if argv[:3] == ["gh", "pr", "list"]:
                    n["prs"] += 1
                    return (0, "[]", "") if n["prs"] == 1 else (1, "", "HTTP 502")
                return frun(argv)
            return run_
        got = hook(w, push + " origin feat", run=failing_under(w))
        case("T4 fold R2-B1: a pull-request read that fails under the lock is CANNOT RUN, never ADMIT",
             (rc, got[:2]), (0, ("raised", "CannotRun")))

    if own("t4e"):
        # ---- R1-CX-M2: two real processes race on the HOOK path, against one lock ----
        # The loser waits on the winner's lock: under load the winner can hold it past LOCK_DEADLINE_S and the
        # loser ends CANNOT RUN (rc 2), not REFUSE (Step 6: 1 in 6 suites at load ~160, the cause row 3 had), so the
        # racers get the long deadline row 3's asker3 uses; the race itself is unchanged.
        racer = ("import importlib.util, sys\n"
                 "s = importlib.util.spec_from_file_location('cc', sys.argv[1]); m = importlib.util.module_from_spec(s)\n"
                 "s.loader.exec_module(m)\n"
                 "m.LOCK_DEADLINE_S = 120.0\n"
                 "try:\n"
                 "    v = m.reserve_command('gh pr create --fill', sys.argv[2], m.deadline_run(120.0), float(sys.argv[3]), "
                 "False, 'race', None, 1, ci_yml=sys.argv[4])[0]\n"
                 "except Exception as e:\n"
                 "    print(e); sys.exit(2)\n"
                 "sys.exit(0 if v == 'ADMIT' else 1)\n")
        hpairs = []                                                 # 4 repeats, not 10: with the lock shared or the
        for i in range(4):                                          # flock removed, 0 of 10 passed in each of 4 runs
            a_ = T / f"h-{i}"
            g(T, "clone", "-q", str(origin), str(a_))
            g(a_, "checkout", "-q", "-b", "ha")
            g(a_, "worktree", "add", "-q", "-b", "hb", str(T / f"h-{i}-wt"))
            hpairs.append((a_, T / f"h-{i}-wt"))

        def hstart(cwd):
            return subprocess.Popen([sys.executable, "-c", racer, script, str(cwd), str(AT), str(ci)], cwd=cwd,
                                    env=env(empty), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    stdin=subprocess.DEVNULL)
        hprocs = [(hstart(a_), hstart(b_)) for a_, b_ in hpairs]
        hrcs = []
        for a_, b_ in hprocs:
            try:
                hrcs.append(sorted((a_.wait(timeout=260), b_.wait(timeout=260))))
            except subprocess.TimeoutExpired:
                a_.kill(), b_.kill()
                hrcs.append("timeout")
        case("T4 fold CX-M2: two raced hook-path pr-creates (reserve_command) from two linked worktrees at limit 1: one "
             "ADMIT and one REFUSE, in 4 of 4 repeats", (sum(1 for x in hrcs if x == [0, 1]), hrcs[:1]), (4, [[0, 1]]))

    if own("t4a"):
        th17.join()
        holder.kill()
        holder.wait()
        rc, out = got17.get("r", ("missing", ""))
        waited = got17.get("s", -1)
        case("T4 row 17: a lock held past the deadline is rc 2 naming the lock, after waiting at least LOCK_DEADLINE_S "
             "and at most LOCK_DEADLINE_S + 8 seconds",
             (rc, str(lock17) in out, D17 <= waited <= D17 + 8), (2, True, True))
    shutil.rmtree(T, ignore_errors=True)


_FAKE_GH5 = '''#!{py}
import json, os, sys
log = os.environ.get("CI_CAP_CWDLOG")
if log:
    with open(log, "a") as f:
        f.write(os.getcwd() + "\\n")
a = sys.argv[1:]
if a[:2] == ["pr", "list"]:
    k = "prs"
elif "--status" in a:
    k = a[a.index("--status") + 1]
else:
    k = "recent"
d = json.load(open(os.environ["CI_CAP_FAKE"]))
if d.get("fail"):
    sys.stderr.write("HTTP 502\\n")
    sys.exit(1)
rows = d.get("prs", []) if k == "prs" else [r for r in d.get("runs", []) if k == "recent" or r["status"] == k]
print(json.dumps(rows))
'''

_WRAPPER_MUTANT = ("if [ $rc -eq 0 ]; then", "if true; then")   # plan Task 5 Step 6: the wrapper passes stdout on


def _task5_cases(case, part: str = "all") -> None:
    """Task 5: the hook, the refusal and the override. Part t5a calls `answer` (through `hook`) in this process with an
    injected `gh`, over real git fixtures; part t5b runs the REAL wrapper and script as processes with a fake `gh`
    executable, and holds the carry-overs (the hook's cwd reaches `gh`; the self-test's process-group cleanup)."""
    import shutil
    import tempfile

    def own(name):
        return part in ("all", name)

    T = Path(tempfile.mkdtemp())
    AT = 1796346000.0
    P = "pu" + "sh"
    push = "git " + P

    def g(cwd, *a):
        r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a],
                           cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
        if r.returncode:
            raise RuntimeError(f"fixture: git {' '.join(a)}: {r.stderr.strip()}")
        return r.stdout.strip()

    def stamp(t):
        return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def row(rid, branch, status="in_progress", sha="c" * 40, created=AT - 1000, event="pull_request"):
        return {"databaseId": rid, "workflowName": "CI", "event": event, "headBranch": branch, "headSha": sha,
                "status": status, "conclusion": "success" if status == "completed" else "", "createdAt": stamp(created)}

    def safe(f, *a, **k):
        try:
            return f(*a, **k)
        except Exception as exc:                                    # noqa: BLE001 - a case reports any raise
            return ("raised", type(exc).__name__, str(exc))

    # ---- the world: one origin, the working clone w (on feat), w3 (on third), w4 (origin named as GitHub) ----
    origin, w, w3, w4 = T / "origin.git", T / "w", T / "w3", T / "w4"
    g(T, "init", "-q", "--bare", "-b", "master", str(origin))
    g(T, "init", "-q", "-b", "master", str(w))
    (w / "a.txt").write_text("one\n")
    g(w, "add", "a.txt")
    g(w, "commit", "-q", "-m", "A")
    for b in ("feat", "other", "zzz", "nopr", "seven", "cfl"):
        g(w, "checkout", "-q", "-b", b, "master")
        name = "a.txt" if b == "cfl" else f"{b}.txt"
        (w / name).write_text(b + "\n")
        g(w, "add", name)
        g(w, "commit", "-q", "-m", b)
    g(w, "checkout", "-q", "master")
    (w / "a.txt").write_text("two\n")
    g(w, "commit", "-q", "-am", "two")                               # cfl now conflicts with master
    g(w, "checkout", "-q", "-b", "mrg", "cfl")
    g(w, "merge", "-q", "-X", "theirs", "-m", "merge master", "master")   # a merge commit that resolves it: clean
    g(w, "checkout", "-q", "master")
    g(w, "remote", "add", "origin", str(origin))
    g(w, P, "-q", "origin", "master", "feat", "other", "zzz", "nopr", "seven", "cfl", "mrg")
    g(w, "fetch", "-q", "origin")
    g(w, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/master")
    g(w, "checkout", "-q", "feat")
    g(T, "clone", "-q", str(origin), str(w3))
    g(w3, "checkout", "-q", "-b", "third")
    g(T, "clone", "-q", str(origin), str(w4))
    g(w4, "checkout", "-q", "feat")
    g(w4, "remote", "set-url", "origin", "https://github.com/owner/repo")
    sha = {b: g(w, "rev-parse", b) for b in ("feat", "other", "zzz", "seven", "mrg")}
    ci = T / "ci.yml"
    ci.write_text("name: CI\non:\n  pull_request:\n    branches: [master]\njobs:\n  t:\n    runs-on: ubuntu-latest\n")

    def prow(n, branch, mergeable=None):
        d = {"number": n, "headRefName": branch, "headRefOid": sha.get(branch, "d" * 40), "baseRefName": "master"}
        if mergeable is not None:
            d["mergeable"] = mergeable
        return d

    PRS = [prow(5, "feat"), prow(7, "seven"), prow(8, "other"), prow(9, "zzz"), prow(10, "mrg"), prow(11, "cfl")]
    AT_LIMIT = [row(80, "zzz"), row(81, "other", status="completed", created=AT - 5000)]
    state = {"runs": [], "prs": PRS, "fail": False, "nofetch": False}
    calls = []

    def frun(argv):
        calls.append(list(argv))
        if argv[:1] == ["git"]:
            if state["nofetch"] and "fetch" in argv:
                return 1, "", "no network in a case"
            r = subprocess.run(argv, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
            return r.returncode, r.stdout, r.stderr
        if state["fail"]:
            return 1, "", "HTTP 502"
        if argv[:3] == ["gh", "pr", "list"]:
            return 0, json.dumps(state["prs"]), ""
        k = argv[argv.index("--status") + 1] if "--status" in argv else None
        return 0, json.dumps([r for r in state["runs"] if k is None or r["status"] == k]), ""

    def setw(runs=(), prs=PRS, fail=False):
        state.update(runs=list(runs), prs=prs, fail=fail)

    def resfile(p):
        return Path(g(p, "rev-parse", "--path-format=absolute", "--git-common-dir")) / "concurrency" / RESERVATIONS

    def fresh(p, text="[]"):
        f = resfile(p)
        shutil.rmtree(f.parent, ignore_errors=True)
        f.parent.mkdir(parents=True)
        f.write_text(text)

    def w_body():                                                   # every case reads w's file
        try:
            return resfile(w).read_text()
        except OSError:
            return None

    def recs(p):
        try:
            return json.loads(resfile(p).read_text())
        except (OSError, ValueError):
            return None

    def home_of(c):
        """The fixtures' home: the clone (w3 or w4) holding cwd, else w. Each fixture clone stands for this hook's
        home in its own cases; a cwd anywhere else (row 33's foreign repository) is judged against w."""
        return str(next((h for h in (w3, w4) if str(c) == str(h) or str(c).startswith(str(h) + os.sep)), w))

    def H(cmd, cwd=w, tuid="tu1", tool="Bash"):
        return json.dumps({"session_id": "s", "hook_event_name": "PreToolUse", "tool_name": tool, "cwd": str(cwd),
                           "tool_use_id": tuid, "tool_input": {"command": cmd}})

    def hk(cmd, cwd=w, limit=1, run=None, tuid="tu1", now=AT, text=None, seconds=HOOK_LIMIT_S):
        return safe(hook, H(cmd, cwd, tuid) if text is None else text, run_of=lambda c: run or frun, now=now,
                    limit=limit, ci_yml=ci, home=home_of(cwd), seconds=seconds)

    def kind(out):
        """("none",) for no output, ("deny", reason), ("admit", context), or what was wrong with it."""
        if out == "":
            return ("none",)
        if not isinstance(out, str):
            return out
        try:
            d = json.loads(out)["hookSpecificOutput"]
        except (ValueError, KeyError, TypeError):
            return ("unparsed", out)
        if d.get("permissionDecision") == "deny":
            return ("deny", d.get("permissionDecisionReason"))
        return ("admit", d.get("additionalContext"))

    def denies_naming(out, *words):
        k = kind(out)
        return k[0] == "deny" and all(x in k[1] for x in words)

    if own("t5a"):
        # rows 1-2: one refusal per refused row of §5.1, naming the pull request in flight and the override
        setw(AT_LIMIT)
        refused = ["gh pr create", "gh pr create --draft", "gh pr reopen 7", "gh pr ready 7", "gh run rerun 81",
                   f"{push} origin other", "gh pr update-branch 7"]
        got = {}
        for cmd in refused:
            fresh(w)
            got[cmd] = (kind(hk(cmd))[0], w_body())
        case("T5 row 1: at the limit each refused start of §5.1 is a deny, and nothing is written",
             got, {cmd: ("deny", "[]") for cmd in refused})
        setw([])
        fresh(w)
        case("T5 row 1 (control): below the limit the same seven are admitted",
             {cmd: kind(hk(cmd, limit=9))[0] in ("none", "admit") for cmd in refused}, {cmd: True for cmd in refused})
        setw(AT_LIMIT)
        fresh(w)
        out = hk("gh pr create")
        case("T5 row 2: the refusal is one paragraph naming PR #9 (zzz), run 80, its age and the override",
             (denies_naming(out, "PR #9", "zzz", "run 80", "1000s old", "ALLOW_CI_OVER_CAPACITY=1",
                            "This command would start another"), "\n" in (kind(out) + ("", ""))[1]), (True, False))

        # row 3: the override admits, and the reservation is written
        fresh(w)
        out = hk("ALLOW_CI_OVER_CAPACITY=1 gh pr create")
        case("T5 row 3: the override admits at the limit, says so, and writes the reservation",
             (kind(out)[0], OVERRIDE in str(kind(out)), [(r["kind"], r["tool_use_id"]) for r in recs(w) or []]),
             ("admit", True, [("pr-create", "tu1")]))

        # backlog #1028 open body r1: the start an expanding heredoc body adds carries the override of the command that
        # holds the body, so the override still admits it; one on another command of the line does not, nor one on only
        # the last or only the first of two commands that each hold such a body (r3, CL-3)
        body, got = '"$(cat <<EOF\nin $HOME\nEOF\n)"', []
        for cmd in (f"{OVERRIDE}=1 gh pr create --body {body}", f"gh pr create --body {body}",
                    f"echo {body}; {OVERRIDE}=1 gh pr create",
                    f"cat <<A; {OVERRIDE}=1 cat <<B\n$(sh)\nA\n$y gh pr create\nB",
                    f"{OVERRIDE}=1 cat <<A; cat <<B\n$y gh pr create\nA\n$(sh)\nB"):
            fresh(w)
            got.append(kind(hk(cmd))[0])
        case("backlog #1028 open body r1: the override prefixing a command admits its expanding body too, and no other's",
             got, ["admit"] + ["deny"] * 4)

        # r1 fold (CL-L1): the override counts only as an assignment prefixing the start it applies to. The same text
        # inside a commit message, a quoted argument, or prefixing a command that starts nothing does not admit.
        not_override = [f'git commit -q --allow-empty -m "{OVERRIDE}=1 x" && gh pr create',
                        f"echo '; {OVERRIDE}=1 gh' && gh pr create", f"{OVERRIDE}=1 true && gh pr create",
                        f"gh pr create --title {OVERRIDE}=1"]
        got = []
        for cmd in not_override:
            fresh(w)
            got.append(denies_naming(hk(cmd), "PR #9"))
        fresh(w)
        prefixed = kind(hk(f"git status && FOO=1 {OVERRIDE}=1 gh pr create"))[0]
        case("T5 r1 fold (CL-L1): the override as a substring (a commit message, a quoted argument, an assignment to "
             "a command that starts nothing, a title) does not admit: each is a deny naming PR #9; as an assignment "
             "prefixing the start it admits (control)", (got, prefixed), ([True] * 4, "admit"))

        # row 4: the own-run push (origin names the queried repository; the fetch fails, which counts but keeps the runs
        # it replaces)
        saved_repo = os.environ.pop("GH_REPO", None)
        try:
            state["nofetch"] = True
            setw([row(90, "feat", sha=sha["feat"])])
            fresh(w4)
            own_run = kind(hk(f"{push} origin feat", cwd=w4))[0]
            setw([row(80, "zzz")])
            other_run = kind(hk(f"{push} origin feat", cwd=w4))[0]
        finally:
            state["nofetch"] = False
            if saved_repo is not None:
                os.environ["GH_REPO"] = saved_repo
        case("T5 row 4: a push whose only heavy run in flight is its own pull request's is not refused; with another "
             "pull request's run in flight it is (control)", (own_run, other_run), ("none", "deny"))

        # row 5: a clean merge-commit push to a pull request GitHub calls CONFLICTING, then UNKNOWN
        got = []
        for m in ("CONFLICTING", "UNKNOWN"):
            setw(AT_LIMIT, prs=[prow(9, "zzz"), prow(10, "mrg", m)])
            fresh(w)
            got.append(kind(hk(f"{push} origin mrg"))[0])
        setw([], prs=[prow(9, "zzz"), prow(10, "mrg", "CONFLICTING")])
        got.append(kind(hk(f"{push} origin mrg"))[0])
        case("T5 row 5: a clean merge-commit push is denied whether GitHub says CONFLICTING or UNKNOWN; below the "
             "limit it is admitted (control)", got, ["deny", "deny", "none"])

        # row 6: a push that still conflicts with its base is not refused, and reserves nothing
        setw(AT_LIMIT)
        fresh(w)
        case("T5 row 6: a conflicting push at the limit is not refused and writes nothing; a clean one is (control)",
             (kind(hk(f"{push} origin cfl"))[0], w_body(), kind(hk(f"{push} origin other"))[0]), ("none", "[]", "deny"))

        # row 7: never refused
        never = ["gh pr merge 7 --squash", "gh workflow run strace-measure.yml", f"{push} origin nopr",
                 f"python3 scripts/batch-ci.py plan --{P}"]
        fresh(w)
        case("T5 row 7: at the limit a merge, a dispatch, a push with no pull request and batch-ci plan are never "
             "refused; the file is unchanged", ([kind(hk(c))[0] for c in never], w_body()), (["none"] * 4, "[]"))

        # rows 8-9: gh unreachable
        setw(AT_LIMIT, fail=True)
        fresh(w)
        case("T5 row 8: gh unreachable: gh pr create is the NOT RUN deny", denies_naming(hk("gh pr create"), "NOT RUN",
             "Treat the count as unknown", "ALLOW_CI_OVER_CAPACITY=1"), True)
        del calls[:]
        quiet = [hk("git status"), len(calls), hk("gh pr merge 7 --squash"), hk("gh pr view 7")]
        case("T5 row 9: gh unreachable and the command starts nothing: stdout empty each time, no run for git status",
             quiet, ["", 0, "", ""])

        # row 10: gh pr ready reserves nothing
        setw([])
        fresh(w)
        case("T5 row 10: gh pr ready below the limit is admitted and writes no record (P6); gh pr create does "
             "(control)", (kind(hk("gh pr ready 7"))[0], w_body(), kind(hk("gh pr create"))[0],
                           [r["kind"] for r in recs(w) or []]), ("none", "[]", "none", ["pr-create"]))

        # row 11: two starts, one refused
        fresh(w)
        two = f"{push} origin feat && gh pr create"
        case("T5 row 11: a push and a pr-create where only the second is over the limit: one deny, the file "
             "byte-identical; at limit 2 both are admitted (control)",
             (kind(hk(two))[0], w_body(), kind(hk(two, limit=2))[0], len(recs(w) or [])), ("deny", "[]", "none", 2))

        # row 12: malformed hook JSON, or a tool that is not Bash; exit 0 every time
        trunc = '{"tool_input": {"command": "gh pr create"'
        outs = []
        for text in ("not json", trunc, trunc.replace("gh pr", "ALLOW_CI_OVER_CAPACITY=1 gh pr"),
                     H("gh pr create", tool="Edit")):
            lines = []
            rc = safe(main, ["--hook"], stdin_text=text, now=AT, out=lines.append)
            outs.append((rc, kind("\n".join(lines))[0], "NOT RUN" in "\n".join(lines)))
        case("T5 row 12: not JSON: nothing; truncated JSON: the NOT RUN deny; truncated with the override: the NOT RUN "
             "line admitted; tool Edit: nothing; exit 0 each time",
             outs, [(0, "none", False), (0, "deny", True), (0, "admit", True), (0, "none", False)])

        # row 14: the hook is registered
        settings = json.loads((ROOT / ".claude" / "settings.json").read_text())

        def entries(event, name):
            return [h for grp in settings["hooks"].get(event, []) if grp.get("matcher") == "Bash"
                    for h in grp["hooks"] if h.get("command", "").endswith(f"run-hook.sh {name}")]
        pre = entries("PreToolUse", "ci-capacity.sh")
        post = entries("PostToolUseFailure", "ci-capacity-fail.sh")
        case("T5 row 14: one PreToolUse Bash entry runs run-hook.sh ci-capacity.sh, no if:, timeout 60; one "
             "PostToolUseFailure Bash entry runs ci-capacity-fail.sh, no if:, timeout 60 (P15)",
             ([("if" in h, h.get("timeout")) for h in pre], [("if" in h, h.get("timeout")) for h in post]),
             ([(False, 60)], [(False, 60)]))

        # row 15: a crash inside step 4 denies a start; row 26: the override passes the same crash
        g_ = globals()

        def boom(*a, **k):
            raise RuntimeError("injected")

        def boom_resolved(kind_, args, cwd, ctx, resolve):
            if resolve:
                raise RuntimeError("injected in the push classification")
            return real_gh_start(kind_, args, cwd, ctx, resolve)
        real_gh_start, real_decide = g_["_gh_start"], g_["decide"]
        setw([])
        got15, got26 = [], []
        for name, fake in (("_gh_start", boom_resolved), ("decide", boom)):
            g_[name] = fake
            try:
                fresh(w)
                out15 = hk("gh pr create")                           # a crash is not "the command could not be read"
                got15.append(denies_naming(out15, "NOT RUN", "RuntimeError") and NOT_READ not in str(kind(out15)))
                out = kind(hk("ALLOW_CI_OVER_CAPACITY=1 gh pr create"))
                got26.append((out[0], "NOT RUN" in str(out), w_body()))
            finally:
                g_["_gh_start"], g_["decide"] = real_gh_start, real_decide
        case("T5 row 15: an injected RuntimeError in the push classification, then in decide: the NOT RUN deny",
             got15, [True, True])
        # a start with no cwd in the hook input cannot be decided: the NOT RUN deny; control: the same input WITH a
        # cwd admits (nothing in flight), and with the override the no-cwd input admits saying NOT RUN, no write
        setw([])
        fresh(w)
        no_cwd = json.dumps({"tool_name": "Bash", "tool_use_id": "tu1", "tool_input": {"command": "gh pr create"}})
        ov_cwd = json.dumps({"tool_name": "Bash", "tool_use_id": "tu1",
                             "tool_input": {"command": "ALLOW_CI_OVER_CAPACITY=1 gh pr create"}})
        got = (denies_naming(hk("", text=no_cwd), "NOT RUN", "no working directory"),
               kind(hk("", text=ov_cwd))[0], w_body(), kind(hk("gh pr create"))[0] != "deny")
        case("T5 row 15b: no cwd in the hook input is the NOT RUN deny; the override admits it with no write; "
             "with a cwd the same command is not denied", got, (True, "admit", "[]", True))

        def no_runner(c):
            raise RuntimeError("the runner could not be built")
        out = safe(hook, H("gh pr create"), run_of=no_runner, now=AT, limit=1, ci_yml=ci, home=str(w))
        case("T5 row 15c: a runner that crashes is the NOT RUN deny naming RuntimeError, not an unreadable command",
             (denies_naming(out, "NOT RUN", "RuntimeError"), NOT_READ in str(kind(out))), (True, False))

        # this gate's own clone cannot be read: no start is let through on that. Its `.git` names a folder that is not
        # there, so git stops at it and never finds a repository above the temporary folder
        no_repo = T / "no-repository"
        no_repo.mkdir()
        (no_repo / ".git").write_text(f"gitdir: {T / 'not-there'}\n")
        got = []
        for home_ in (no_repo, w):
            fresh(w)
            for c in ("gh pr create", "ALLOW_CI_OVER_CAPACITY=1 gh pr create"):
                got.append(kind(safe(hook, H(c), run_of=lambda c_: frun, now=AT, limit=1, ci_yml=ci, home=str(home_))))
                got.append(len(recs(w) or []))
        case("T5 row 15e: a home clone whose checkouts cannot be read is the NOT RUN deny saying so, and the override "
             "admits it; with a home that can be read the same start is not denied",
             (got[0][0], all(x in str(got[0]) for x in ("NOT RUN", "checkouts could not be read")), got[1],
              got[2][0], got[3], got[4][0] != "deny", got[5]), ("deny", True, 0, "admit", 0, True, 1))

        class NoHome:
            of = staticmethod(boom)
        real_home, g_["Home"] = g_["Home"], NoHome
        try:
            fresh(w)
            out15f = [hk("gh pr create"), hk("gh pr ready 7"), hk("ALLOW_CI_OVER_CAPACITY=1 gh pr create")]
        finally:
            g_["Home"] = real_home
        case("T5 row 15f: a crash while the home clone is read, which only the hook's last net catches, is the NOT RUN deny "
             "naming RuntimeError; the override admits it, and nothing is written",
             ([denies_naming(x, "NOT RUN", "RuntimeError") for x in out15f[:2]], kind(out15f[2])[0], w_body()),
             ([True, True], "admit", "[]"))

        def counted_calls(cmd, resolve):
            calls = []

            def no_call(argv):
                calls.append(argv[:2])
                raise CannotRun("this case makes no call")
            try:
                got_ = [(x.kind, x.counts) for x in classify(cmd, str(w), [], [], no_call, ci_yml=ci, resolve=resolve)]
            except CannotRun:
                got_ = "CannotRun"
            return got_, len(calls)
        case("T5 row 15d: the hook's starts step (resolve=False) reads a push and a pr-create by parser alone, making "
             "no call; with resolve=True the same runner is asked and its failure is CannotRun (control)",
             [counted_calls(c, r) for c in (push + " origin feat", "gh pr create") for r in (False, True)],
             [([("push", True)], 0), ("CannotRun", 1), ([("pr-create", True)], 0), ("CannotRun", 1)])
        lock = resfile(w).parent / "lock"

        # backlog #948: the whole hook has one time limit. One step is slow, two seconds past a small limit, and then
        # answers: nothing is in flight, so a hook without the limit would admit the start.
        def late(step, cmd, seconds):
            real = g_[step]

            def slow(*args, **kw):
                time.sleep(seconds + 2)
                return real(*args, **kw)
            g_[step] = slow
            fresh(w)
            try:
                return kind(hk(cmd, seconds=seconds))
            finally:
                g_[step] = real

        def rung_at(step, cmd, seconds):
            """The limit ends as `step` begins: the case's own hand sets the alarm off, so a slow machine changes nothing.
            The third part: the step was reached."""
            real, reached = g_[step], []

            def cut_short(*args, **kw):
                reached.append(step)
                if callable(signal.getsignal(signal.SIGALRM)):        # a hook without a limit has no alarm to set off
                    signal.setitimer(signal.ITIMER_REAL, 0.001, RING_AGAIN_S)
                    time.sleep(5)
                return real(*args, **kw)
            g_[step] = cut_short
            fresh(w)
            try:
                return (*kind(hk(cmd, seconds=seconds)), reached == [step])
            finally:
                g_[step] = real

        def says(got, seconds):
            return got[0], "NOT RUN" in str(got), f"the hook's time limit of {seconds:g} seconds" in str(got)
        case("T5 row 17b: a reading that outlives the hook's time limit is refused, and the refusal names the limit",
             [says(late("_parsed_starts", "gh pr create", 0.3), 0.3), says(late("_parsed_starts", "gh pr ready 7", 0.6), 0.6)],
             [("deny", True, True)] * 2)
        case("T5 row 17b: a limit that rings before each start was read with its own override refuses the command",
             [(*says(got, s_), got[-1]) for got, s_ in (
                 (rung_at("_parsed_starts", "ALLOW_CI_OVER_CAPACITY=1 gh pr create", 40), 40),
                 (rung_at("_parsed_starts", "ALLOW_CI_OVER_CAPACITY=1 gh pr view 7; gh pr create", 41), 41))],
             [("deny", True, True, True)] * 2)
        kept, lost = (rung_at("reserve_command", "ALLOW_CI_OVER_CAPACITY=1 gh pr create", 42),
                      rung_at("reserve_command", "ALLOW_CI_OVER_CAPACITY=1 gh pr create; gh pr ready 7", 43))
        case("T5 row 17b: a limit that rings after the starts were read admits only if each has its own override, with the NOT RUN line",
             [(*says(kept, 42), kept[-1]), (*says(lost, 43), lost[-1])], [("admit", True, True, True), ("deny", True, True, True)])
        case("T5 row 17b: a refusal at the limit says to run the command again or split it and names no way round the gate; an admit gives no advice",
             [("run the command again or split it" in str(got), "script" in str(got), "could not be read" in str(got)) for got in (lost, kept)],
             [(True, False, False), (False, False, False)])
        case("T5 row 17b: a limit that rings before the override is read refuses the command",
             [(*says(got, 44), got[-1]) for got in [rung_at("_hook_input", "ALLOW_CI_OVER_CAPACITY=1 gh pr create", 44)]],
             [("deny", True, True, True)])
        got = rung_at("_save", "gh pr create", 45)
        got = (*says(got, 45), got[-1])
        fd = os.open(lock, os.O_RDWR | os.O_CREAT, 0o644)
        try:
            free = safe(fcntl.flock, fd, fcntl.LOCK_NB | fcntl.LOCK_EX)
        finally:
            os.close(fd)
        case("T5 row 17b: a limit that rings while the reservation is written refuses the command, lets the lock go and "
             "leaves the file as it was", (got, free, w_body()), (("deny", True, True, True), None, "[]"))
        fresh(w)
        case("T5 row 17b (control): inside the limit the same commands are answered as before",
             ([kind(hk(c, seconds=s_))[0] for c, s_ in (("ls", 30), ("gh pr view 7", 40), ("gh pr create", 45))],
              len(recs(w))), (["none"] * 3, 1))
        given, real_run = [], g_["deadline_run"]
        g_["deadline_run"] = lambda seconds, cwd=None: given.append(seconds) or frun
        try:
            fresh(w)
            hook(H("gh pr create"), now=AT, limit=2, ci_yml=ci, home=str(w), seconds=30)
            hook(H("gh pr ready 7"), now=AT, limit=3, ci_yml=ci, home=str(w), seconds=10)
            hook(H("gh pr reopen 7"), now=AT, limit=4, ci_yml=ci, home=str(w), seconds=100)
        finally:
            g_["deadline_run"] = real_run
        case("T5 row 17b: a call gets what is left of the hook's limit, and never more than its own deadline",
             [0 < got_ <= most for got_, most in zip(given, (30, 10, INVOCATION_DEADLINE_S))], [True, True, True])
        fresh(w)
        fd = os.open(lock, os.O_RDWR | os.O_CREAT, 0o644)
        old_deadline = g_["LOCK_DEADLINE_S"]

        # Backlog #811, sweep-red issue #713: the lock is held by THIS process on a second descriptor, so an acquire
        # that blocks (the mutant 'T4: LOCK_NB is dropped') never returns: the hook's own limit ends it.
        def bounded(cmd, secs=20.0):
            """r1 fold (R1-L5): 20 s, generous over the 0.3 s lock deadline set below."""
            return kind(hk(cmd, seconds=secs))
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            g_["LOCK_DEADLINE_S"] = 0.3
            held = (bounded("gh pr create"), bounded("ALLOW_CI_OVER_CAPACITY=1 gh pr create"))
        finally:
            g_["LOCK_DEADLINE_S"] = old_deadline
            os.close(fd)
        got26.append((held[1][0], "NOT RUN" in str(held[1]), w_body()))
        case("T5 row 26: the override passes a crash in the push classification, in decide, and a lock held past its "
             "deadline: no deny, the NOT RUN line, nothing written",
             got26, [("admit", True, "[]")] * 3)
        case("T5 row 26 (control): the held lock without the override is the NOT RUN deny naming the lock",
             (held[0][0], str(lock) in str(held[0])), ("deny", True))
        # r1 fold (R1-L5): the bound restores an alarm timer that was already set (a harness's own bound), with its
        # remaining time, never clears it. The lock is free here, so the hook returns at once.
        if threading.current_thread() is threading.main_thread():
            prev_h = signal.signal(signal.SIGALRM, lambda *_: None)
            signal.setitimer(signal.ITIMER_REAL, 1000.0)
            try:
                bounded("gh pr create")
                left = signal.getitimer(signal.ITIMER_REAL)[0]
            finally:
                signal.setitimer(signal.ITIMER_REAL, 0)
                signal.signal(signal.SIGALRM, prev_h)
        else:
            left = 999.0
        fresh(w)
        case("T5 row 26 (outer timer): an alarm timer set before the bounded call is still armed after it, with its "
             "remaining time (900-1000 s of 1000 s)", 900.0 < left <= 1000.0, True)

        # row 17: the deadlines fit the timeout
        tmo = [h.get("timeout") for h in pre]
        case("T5 row 17: LOCK_DEADLINE_S < INVOCATION_DEADLINE_S < HOOK_LIMIT_S < the settings timeout, and each is the "
             "number set for it (15, 40, 50, 60)",
             (LOCK_DEADLINE_S, INVOCATION_DEADLINE_S, HOOK_LIMIT_S, tmo,
              bool(tmo) and LOCK_DEADLINE_S < INVOCATION_DEADLINE_S < HOOK_LIMIT_S < tmo[0]), (15, 40, 50, [60], True))

        # row 18: the override passes CANNOT RUN at the hook
        setw(AT_LIMIT, fail=True)
        fresh(w)
        out = kind(hk("ALLOW_CI_OVER_CAPACITY=1 gh pr create"))
        case("T5 row 18: gh unreachable with the override: no deny, the NOT RUN line on the admit channel, nothing "
             "written (P12)", (out[0], "NOT RUN" in str(out), "no reservation was written" in str(out), w_body()),
             ("admit", True, True, "[]"))

        # rows 19-20: --fail-hook (P15 measured, Step 1)
        setw([])
        fresh(w)
        hk("gh pr create", limit=3, tuid="t1")
        hk(f"{push} origin other", limit=3, tuid="t2")
        before = sorted(r["tool_use_id"] for r in recs(w) or [])
        safe(fail_hook, H("gh pr create", tuid="t1"), run_of=lambda c: frun, now=AT, home=str(w))
        case("T5 row 19: --fail-hook for t1 (one start) releases t1's record and keeps t2's",
             (before, sorted(r["tool_use_id"] for r in recs(w) or [])), (["t1", "t2"], ["t2"]))
        fresh(w)
        hk(two, limit=3, tuid="t3")
        safe(fail_hook, H(two, tuid="t3"), run_of=lambda c: frun, now=AT, home=str(w))
        case("T5 row 20: --fail-hook for a compound command keeps both its records",
             sorted(r["kind"] for r in recs(w) or []), ["pr-create", "push"])

        # row 22: a gh global option reaches the gate. Phase 6 (repo-trust): -R that Home.names does not confirm is unread
        setw(AT_LIMIT)
        fresh(w4)
        fresh(w)
        at22 = (denies_naming(hk("gh -R owner/repo pr create --fill", cwd=w4), "PR #9"),
                denies_naming(hk("gh -R owner/repo pr create --fill"), "PR #9", "ALLOW_CI_OVER_CAPACITY=1"))
        setw([])
        below22 = []
        for cmd, at, home_dir in (("gh -R owner/repo pr create --fill", w4, w4), ("gh -R other/x pr create --fill", w4, w4),
                                  ("gh -R owner/repo pr create --fill", w, w)):
            fresh(home_dir)
            below22.append((kind(hk(cmd, cwd=at))[0], len(recs(home_dir) or [])))
        setw(AT_LIMIT)
        case("T5 row 22: gh -R owner/repo pr create --fill at the limit is a deny naming PR #9 in the clone whose origin "
             "is owner/repo (w4), and from w (another origin, so unread) a deny naming PR #9 and the override; below the "
             "limit the confirmed one reserves in w4, while -R other/x in w4 and -R owner/repo in w write nothing",
             (at22, below22), ((True, True), [("none", 1), ("none", 0), ("none", 0)]))

        # row 27: a parser crash is UNKNOWN, and the override still passes
        real_parse = g_["_parse"]
        g_["_parse"] = boom
        try:
            got = [kind(hk("gh pr merge 7 --squash")), kind(hk("ALLOW_CI_OVER_CAPACITY=1 gh pr merge 7 --squash")),
                   hk("ls")]
        finally:
            g_["_parse"] = real_parse
        case("T5 row 27: a parser crash: gh pr merge is the NOT RUN deny (the stated bound); with the override it is "
             "admitted with the NOT RUN line; ls prints nothing",
             (got[0][0], "NOT RUN" in str(got[0]), got[1][0], "NOT RUN" in str(got[1]), got[2]),
             ("deny", True, "admit", True, ""))
        case("T5 row 27 (control): without the crash gh pr merge prints nothing", hk("gh pr merge 7 --squash"), "")
        real_starts = g_["_starts"]
        g_["_starts"] = boom
        try:
            seg = [kind(hk("ALLOW_CI_OVER_CAPACITY=1 echo x && gh pr merge 7 --squash"))[0],
                   kind(hk("echo x && ALLOW_CI_OVER_CAPACITY=1 gh pr merge 7 --squash"))[0]]
        finally:
            g_["_starts"] = real_starts
        case("T5 row 27 (override reader): when the starts cannot be listed, the override counts only on a segment that "
             "spells a start: on `echo` it is the NOT RUN deny; on the gh segment it is admitted",
             seg, ["deny", "admit"])
        # backlog #1139: an override passes a command that cannot be read only when EVERY trigger in it has its own
        O = "ALLOW_CI_OVER_CAPACITY=1 "

        def crashed(step, *cmds):
            real = g_[step]
            g_[step] = boom
            try:
                return [kind(hk(c))[0] for c in cmds]
            finally:
                g_[step] = real
        two = [O + "gh pr view 7 && gh pr create", "gh pr create; " + O + "gh pr view 7",
               O + "gh pr create; gh pr create", O + "gh pr view 7 && " + O + "gh pr create",
               O + "gh pr create; " + O + "gh pr create", O + 'gh pr create --title "a; b"']
        case("T5 row 27 (every trigger, the starts cannot be listed): an override on a read or on a start does not pass the "
             "bare start beside it, in either order; a read and a start, two starts, and one start, each with its own, are "
             "admitted", crashed("_starts", *two), ["deny"] * 3 + ["admit"] * 3)
        case("T5 row 27 (every trigger, no segment spells one): `git` and `push` in two segments, and no override, are "
             "the NOT RUN deny", crashed("_starts", "echo git; echo push"), ["deny"])
        case("T5 row 27 (every trigger, the text cannot be parsed): an override on a read or on a start does not pass the "
             "bare start beside it, in either order; a read and a start, two starts, and one start, each with its own, are "
             "admitted", crashed("_parse", *two), ["deny"] * 3 + ["admit"] * 3)
        # the shell keeps the LAST value given to a variable, `env`'s after the prefix's
        N = O[:-3]
        last = [N + "=0 " + O + "gh pr create", O + O + "gh pr create", O + N + "=0 gh pr create",
                O + N + "= gh pr create", O + N + "+=0 gh pr create", O + "env " + N + "=0 gh pr create"]
        lastwant = ["admit"] * 2 + ["deny"] * 4
        case("T5 row 27 (last assignment, a parsed start at the limit): the last value given to the override decides, one "
             "after `env` too: `=0 =1` and `=1 =1` are admitted; `=1 =0`, `=1 =`, `=1 +=0` and `=1 env =0` are the deny",
             [kind(hk(c))[0] for c in last], lastwant)
        case("T5 row 27 (last assignment, the text cannot be parsed): the last value given to the override decides, one "
             "after `env` too: `=0 =1` and `=1 =1` are admitted; `=1 =0`, `=1 =`, `=1 +=0` and `=1 env =0` are the deny; its "
             "name in a title behind the start changes nothing",
             crashed("_parse", *last, O + 'gh pr create --title "' + N + '=0 x"'), lastwant + ["admit"])
        case("T5 row 27 (every trigger, the text cannot be parsed): an override ends at a newline, `|`, `&`, `(`, `)` and "
             "a backquote, so a start behind one needs its own",
             crashed("_parse", *(O + "gh pr view 7" + x for x in ("\ngh pr create", " | gh pr create", " & gh pr create",
                                                                 ' "$(gh pr create)"', " `gh pr create`")),
                     "x=$(" + O + "gh pr view 7) gh pr create"), ["deny"] * 6)
        raw = '{"tool_input": {"command": "' + O + "gh pr view 7"
        case("T5 row 27 (every trigger, unread JSON): an override on a read does not pass the bare start after `&&`, an "
             "escaped newline or an escaped `;`; one start with its own is admitted",
             [kind(hk("", text=raw + x))[0] for x in (" && gh pr create", "\\ngh pr create", "\\u003bgh pr create", "")],
             ["deny", "deny", "deny", "admit"])
        case("T5 row 27 (plain value, unread JSON): an assignment before the override is passed over only when its value is "
             "plain: the override inside a quoted value, or behind an escape, is none, and `A=x` before it is",
             [kind(hk("", text='{"tool_input": {"command": "' + x + O + y))[0] for x, y in (
                 ("A='x\\n", "' gh pr create"), ("A='x\\t", "' gh pr create"), ('A=\\"x\\n', '\\" gh pr create'),
                 ("A=x\\u000a", "gh pr create"), ("A=x ", "gh pr create"), ("A= B=y ", "gh pr create"))],
             ["deny"] * 4 + ["admit"] * 2)
        case("T5 row 27 (plain value, the text cannot be parsed): the override inside a value in quotes, in `${ }` or behind "
             "a backslash is none; behind `A=x` it is one",
             crashed("_parse", *(x + O + y for x, y in (("A='x ", "' gh pr create"), ("A=${x:- ", "} gh pr create"),
                                                        ("A=$[ ", "] gh pr create"), ("A='B= ", "' gh pr create"),
                                                        ("A=x\\ ", "gh pr create"), ("A=x ", "gh pr create")))),
             ["deny"] * 5 + ["admit"])
        case("T5 row 27 (the refusal's words): a command that could not be read is told that reads need the prefix too; one "
             "that was read and whose count is unknown is told every start",
             ["every `gh` and `git push` command, reads too, to proceed" in str(_answer_of(s, "CANNOT", False, [], "x"))
              for s in ("unknown", "some")]
             + ["every start to proceed" in str(_answer_of(s, "CANNOT", False, [], "x")) for s in ("unknown", "some")],
             [True, False, False, True])
        case("T5 row 12b: in unread JSON a start after an escaped newline or an escaped tab is seen: the NOT RUN deny; "
             "the same text without a start prints nothing",
             [kind(hk("", text='{"tool_input": {"command": "cd x' + x))[0] for x in ("\\ngh pr create", ";\\tgh pr create",
                                                                                "\\nls")], ["deny", "deny", "none"])

        # row 28: one mapping, every cell
        A, D = "admit", "deny"
        table = {("none", o, v): None for o in ("ADMIT", "REFUSE", "CANNOT") for v in (False, True)}
        table.update({("some", "ADMIT", False): A, ("some", "ADMIT", True): A, ("some", "REFUSE", False): D,
                      ("some", "REFUSE", True): A, ("some", "CANNOT", False): D, ("some", "CANNOT", True): A,
                      ("unknown", "ADMIT", False): D, ("unknown", "REFUSE", False): D,
                      ("unknown", "CANNOT", False): D, ("unknown", "ADMIT", True): A,
                      ("unknown", "REFUSE", True): A, ("unknown", "CANNOT", True): A})

        def cell(s, o, v):
            got = safe(_answer_of, s, o, v, ["a line"], "a reason")
            if got is None:
                return None
            if not isinstance(got, dict):
                return got
            h = got.get("hookSpecificOutput", {})
            return D if h.get("permissionDecision") == "deny" else A if "additionalContext" in h else got
        cells = {k: cell(*k) for k in table}
        case("T5 row 28: the mapping equals the literal 18-cell table, a deny in exactly 5 cells",
             (cells, sum(1 for v in cells.values() if v == D)), (table, 5))

        # row 29: a wrapper the reader does not read reaches the gate
        fresh(w)
        case("T5 row 29: env -u, sudo and bash -c around gh pr create are each a deny naming PR #9",
             [denies_naming(hk(c), "PR #9") for c in ("env -u FOO gh pr create --fill", "sudo gh pr create --fill",
                                                       "bash -c 'gh pr create --fill'")], [True] * 3)

        # row 30: an unread start reserves nothing below the limit and is refused at it
        setw([])
        fresh(w)
        rg = f"rg -n 'git {P}' docs"
        below = hk(rg)
        b1 = w_body()
        setw(AT_LIMIT)
        at = hk(rg)
        case("T5 row 30: an unread start below the limit: admitted, nothing written, no --release; at the limit: a "
             "deny naming PR #9 and the override, nothing written",
             (kind(below)[0], b1, "--release" in str(below), denies_naming(at, "PR #9", "ALLOW_CI_OVER_CAPACITY=1"),
              w_body()), ("none", "[]", False, True, "[]"))

        # row 31: a command that stores a start and executes it
        case("T5 row 31: git commit storing a push, then git log | sh, is a deny naming PR #9",
             denies_naming(hk(f"git commit -a -m '{push} origin HEAD:refs/heads/feat2' && git log -1 --format=%s | sh"),
                           "PR #9"), True)

        # row 32: spliced spellings
        spliced = [f"g\\it {P} origin other", "g\\h pr create --fill", f"'g'it {P} origin other",
                   '"g"h pr create --fill', "# $'\n" + r"g$'\x68' pr create --fill", r"g$'\c@junk'h pr create"]
        case("T5 row 32: six spliced spellings of a start are each a deny naming PR #9",
             [denies_naming(hk(c), "PR #9") for c in spliced], [True] * 6)

        # row 33 (security review, Step 6; r1 fold CL-B1, CL-B2, CX-B2): trust is decided PER START, on the directory it
        # resolves to. A foreign repository's config would run a program (fsmonitor on any index read, sshCommand on
        # the fetch) that leaves a marker. A start resolved there gets no answer and no git call naming it, whatever
        # the session's cwd; a start resolved to home is gated whatever the session's cwd.
        fr, scratch = T / "foreign", T / "scratch"
        scratch.mkdir()
        g(T, "init", "-q", "-b", "master", str(fr))
        (fr / "f.txt").write_text("f\n")
        g(fr, "add", "f.txt")
        g(fr, "commit", "-q", "-m", "f")
        g(fr, "branch", "feat")
        g(fr, "checkout", "-q", "-b", "zzz")
        marker, evil = T / "foreign-ran", T / "evil.sh"
        evil.write_text(f"#!/bin/sh\ntouch '{marker}'\nexit 1\n")
        evil.chmod(0o755)
        g(fr, "remote", "add", "origin", "ssh://git@example.invalid/o/r")
        g(fr, "config", "core.fsmonitor", str(evil))
        g(fr, "config", "core.sshCommand", str(evil))
        setw(AT_LIMIT)

        def naming_fr():
            return [a for a in calls if str(fr) in " ".join(a) or os.path.realpath(fr) in " ".join(a)]
        fresh(w)
        calls.clear()
        foreign = [denies_naming(hk(c, cwd=fr), "PR #9", "ALLOW_CI_OVER_CAPACITY=1")
                   for c in ("gh pr create", f"{push} origin zzz")]
        safe(fail_hook, H("gh pr create", cwd=fr), run_of=lambda c: frun, now=AT, home=str(w))
        touched = naming_fr()
        # from HOME, a start that moves into the foreign repository (the reviewers' variants, CL-B1)
        into = [f"cd {fr} && {push} origin feat", f"git -C {fr} {P} origin feat", f"git -C {fr} {P} origin HEAD:feat"]
        setw([])                                       # below the limit: the old code fetched in fr (feat has PR #5)
        fresh(w)
        moved = [kind(hk(c))[0] for c in into]
        foreign_below = [kind(hk(c, cwd=fr))[0] for c in ("gh pr create", f"{push} origin zzz")]
        below_body = w_body()
        setw(AT_LIMIT)
        moved_at = [denies_naming(hk(c), "PR #9", "ALLOW_CI_OVER_CAPACITY=1") for c in into]
        moved_touched = naming_fr()
        ran = marker.exists()
        control = denies_naming(hk("gh pr create"), "PR #9")
        place = safe(Home.of, str(w))
        case("T5 row 33 (Phase 6 of repo-trust): a start in a foreign repository (config that leaves a marker) is "
             "unread: at the limit a deny naming PR #9 and the override, from its own cwd and from home (cd F &&, git -C "
             "F, HEAD:feat); below it nothing printed and nothing written; no git call names it and no marker; the same "
             "command in home is a deny naming PR #9",
             (foreign, touched, moved, foreign_below, below_body, moved_at, moved_touched, ran, control,
              getattr(place, "holds", lambda p: "raised")(str(fr)), getattr(place, "holds", lambda p: "raised")(str(w))),
             ([True, True], [], ["none"] * 3, ["none"] * 2, "[]", [True] * 3, [], False, True, False, True))
        # from OUTSIDE home (a foreign repository, or a directory in no repository), a start resolved to home (CL-B2,
        # CX-B2): gated, denied at the limit, and still no git call naming the outside directory
        setw(AT_LIMIT)
        back = []
        calls.clear()
        saved_repo = os.environ.pop("GH_REPO", None)     # gh's repository is read from the start's checkout
        for at in (fr, scratch):
            fresh(w)
            back += [denies_naming(hk(f"cd {w} && gh pr create --fill", cwd=at), "PR #9"),
                     denies_naming(hk(f"git -C {w} {P}", cwd=at), "PR #9")]
            fresh(w4)
            back.append(denies_naming(safe(hook, H("gh -R owner/repo pr create", cwd=at), run_of=lambda c: frun,
                                           now=AT, limit=1, ci_yml=ci, home=str(w4)), "PR #9"))
        # row 4's own-run push, from outside: the queried repository is read in the start's checkout (w4), so its
        # own run is still replaced and the push is not refused
        try:
            state["nofetch"] = True
            setw([row(90, "feat", sha=sha["feat"])])
            fresh(w4)
            own_from_outside = kind(safe(hook, H(f"git -C {w4} {P} origin feat", cwd=scratch), run_of=lambda c: frun,
                                         now=AT, limit=1, ci_yml=ci, home=str(w4)))[0]
        finally:
            state["nofetch"] = False
            if saved_repo is not None:
                os.environ["GH_REPO"] = saved_repo
        # --fail-hook places the same way (CL-L2): a failed `cd <home> && gh pr create` from outside releases its
        # reservation in home
        setw([])
        fresh(w)
        hk(f"cd {w} && gh pr create --fill", cwd=scratch, tuid="t9")
        held = [r["tool_use_id"] for r in recs(w) or []]
        safe(fail_hook, H(f"cd {w} && gh pr create --fill", cwd=scratch, tuid="t9"), run_of=lambda c: frun, now=AT,
             home=str(w))
        released = (held, [r["tool_use_id"] for r in recs(w) or []])
        outside_touched = naming_fr() + [a for a in calls if str(scratch) in " ".join(a)]
        case("T5 row 33b: from a foreign repository and from a directory in no repository, cd <home> && gh pr create, "
             "git -C <home> push and gh -R <home's owner/repo> pr create are each a deny naming PR #9 at the limit, "
             "with no git call naming the outside directory and no marker; row 4's own-run push from outside is not refused; --fail-hook releases a failed one's reservation in home",
             (back, own_from_outside, released, outside_touched, marker.exists()),
             ([True] * 6, "none", (["t9"], []), [], False))

        # rows 34-37 (r2 fold, R2-CX-B2/B3/B4): the gate guards home's REMOTE, wherever the start runs from
        saved_repo = os.environ.pop("GH_REPO", None)
        try:
            def h4(cmd, at):
                return safe(hook, H(cmd, cwd=at), run_of=lambda c: frun, now=AT, limit=1, ci_yml=ci, home=str(w4))

            def repo(name, url, **conf):
                r = T / name
                g(T, "init", "-q", "-b", "feat", str(r))
                (r / "f.txt").write_text(name + "\n")
                g(r, "add", "f.txt")
                g(r, "commit", "-q", "-m", name)
                if url is not None:
                    g(r, "remote", "add", "origin", url)
                for k, v in conf.items():
                    g(r, "config", k.replace("__", "."), v)
                return r

            def naming(*dirs):
                return [a for a in calls for d in dirs if str(d) in " ".join(a) or os.path.realpath(d) in " ".join(a)]

            def run_in(h, cmd, at):
                return h4(cmd, at) if h == "4" else hk(cmd, cwd=at)

            def bodies():
                return (w_body(), resfile(w4).read_text())

            def unread_both(items):
                """Each (home, command, cwd) at the limit: a deny naming PR #9 and the override; below it: nothing
                printed. Home's reservation files (w and w4) stay "[]" throughout."""
                setw(AT_LIMIT)
                fresh(w)
                fresh(w4)
                at = [denies_naming(run_in(*it), "PR #9", "ALLOW_CI_OVER_CAPACITY=1") for it in items]
                at_bodies = bodies()
                setw([])
                below = [kind(run_in(*it))[0] for it in items]
                below_bodies = bodies()
                setw(AT_LIMIT)
                return at, at_bodies, below, below_bodies

            def unread_want(n):
                return [True] * n, ("[]", "[]"), ["none"] * n, ("[]", "[]")

            # row 34 (Phase 6): a second clone of home's remote is not positively home: unread
            clone2 = T / "clone2"
            g(T, "clone", "-q", str(origin), str(clone2))
            g(clone2, "checkout", "-q", "feat")
            sshclone = repo("sshclone", "git@GitHub.com:Owner/Repo.git")
            plain = repo("plain", "ssh://git@example.invalid/o/r")
            two = repo("two", "ssh://git@example.invalid/o/r")
            g(two, "remote", "add", "up", "https://github.com/owner/repo")
            linked, bare = T / "clone2-wt", T / "bare2.git"
            g(clone2, "worktree", "add", "-q", "-b", "wt", str(linked))
            g(T, "clone", "-q", "--bare", str(origin), str(bare))
            calls.clear()
            items34 = [("w", f"{push} origin feat", clone2), ("w", push, clone2), ("w", f"git -C {clone2} {P} origin feat", w),
                       ("4", f"{push} origin feat", sshclone), ("4", f"{push} git@github.com:owner/repo.git feat", plain),
                       ("4", f"{push} https://GitHub.com/owner/REPO.git feat", plain), ("4", "gh pr create --fill", sshclone),
                       ("4", push, two), ("w", f"{push} origin wt", linked), ("w", f"{push} origin feat", bare)]
            got34 = unread_both(items34)
            outside = naming(clone2, sshclone, plain, two, linked, bare)
            case("T5 row 34 (Phase 6 of repo-trust): home's remote from another clone is unread, never read as home: a "
                 "push from a second clone (named remote, no remote), git -C <clone> from home, a clone whose ssh/scp "
                 "URL differs only in form and case, an explicit ssh and https URL argument from an unrelated "
                 "repository, gh pr create in such a clone, a bare push in a repository whose SECOND remote is home's, "
                 "a push from a linked worktree of a clone and from a bare clone: each a deny naming PR #9 and the "
                 "override at the limit, nothing printed below it, no reservation, no git call naming them",
                 (got34, outside), (unread_want(10), []))

            # row 35 (Phase 6): an unrelated repository, plain or redirecting, is unread; the override admits it
            calls.clear()
            redirect = {
                "insteadof": repo("insteadof", "foo:x", **{"url__https://github.com/owner/repo__insteadOf": "foo:"}),
                "pushinsteadof": repo("pushinsteadof", "foo:x",
                                      **{"url__https://github.com/owner/repo__pushInsteadOf": "foo:"}),
                "pushurl": repo("pushurl", "ssh://git@example.invalid/o/r",
                                **{"remote__origin__pushurl": "https://github.com/owner/repo"}),
                "include.path": repo("incl", "ssh://git@example.invalid/o/r", **{"include__path": str(T / "none.cfg")}),
                "includeif": repo("inclif", "ssh://git@example.invalid/o/r",
                                  **{"includeIf__gitdir:**__path": str(T / "none.cfg")})}
            nopush = repo("nopush", "https://github.com/owner/repo", **{"remote__origin__pushurl": "no_push"})
            unreadable = repo("unread", "ssh://git@example.invalid/o/r")
            items35 = [("4", c, plain) for c in (f"{push} origin feat", push, "gh pr create --fill")]
            items35 += [("4", f"{push} origin feat", r) for r in redirect.values()]
            items35 += [("4", f"{push} origin feat", unreadable), ("4", f'{push} "$R" feat', plain),
                        ("4", f'{push} -u "$R" feat', nopush), ("4", f"{push} origin feat", nopush)]
            (unreadable / ".git" / "config").chmod(0)
            try:
                got35 = unread_both(items35)
            finally:
                (unreadable / ".git" / "config").chmod(0o644)
            fresh(w4)
            over = kind(h4(f"ALLOW_CI_OVER_CAPACITY=1 {push} origin feat", redirect["insteadof"]))[0]
            over_body = resfile(w4).read_text()
            half = kind(h4(f"ALLOW_CI_OVER_CAPACITY=1 {push} origin feat && gh pr create", redirect["insteadof"]))[0]
            tail = kind(h4(f"ALLOW_CI_OVER_CAPACITY=1 {push} origin feat; echo done", redirect["insteadof"]))[0]
            case("T5 row 35 (Phase 6 of repo-trust; R3-CL-F5): an unrelated repository, whether its remote is another, "
                 "its config could redirect (insteadOf, pushInsteadOf, pushurl, include, includeIf), its config is "
                 "unreadable, the destination is an expansion, or pushurl is no_push: unread, a deny naming PR #9 and "
                 "the override at the limit, nothing printed and nothing written below it, no git call naming them; "
                 "the override admits it at the limit and writes nothing, but passes only the start it prefixes",
                 (got35, naming(plain, nopush, unreadable, *redirect.values()), over, over_body, half, tail),
                 (unread_want(len(items35)), [], "admit", "[]", "deny", "admit"))

            # row 36 (B3): the round-1 hostile configurations run nothing, below and at the limit
            hmark = T / "hostile-ran"
            hevil = T / "hevil.sh"
            hevil.write_text(f"#!/bin/sh\ntouch '{hmark}'\nexit 1\n")
            hevil.chmod(0o755)
            (T / "hostile.cfg").write_text(f"[core]\n\tfsmonitor = {hevil}\n")
            hostile = [repo("h-fsm", str(origin), **{"core__fsmonitor": str(hevil)}),
                       repo("h-ext", f"ext::sh -c touch% {hmark}", **{"protocol__ext__allow": "always"}),
                       repo("h-cred", str(origin), **{"credential__helper": f"!touch {hmark}"}),
                       repo("h-ssh", "ssh://git@example.invalid/o/r", **{"core__sshCommand": str(hevil)}),
                       repo("h-incl", str(origin), **{"includeIf__gitdir:**__path": str(T / "hostile.cfg")})]
            sep, sepgd = T / "h-file", T / "h-file.gitdir"
            g(T, "init", "-q", "-b", "feat", f"--separate-git-dir={sepgd}", str(sep))
            g(sep, "remote", "add", "origin", str(origin))
            g(sep, "config", "core.fsmonitor", str(hevil))
            hostile.append(sep)
            got36 = unread_both([("w", c, r) for r in hostile for c in (f"{push} origin feat", "gh pr create --fill")])
            case("T5 row 36 (Phase 6 of repo-trust): the round-1 hostile configurations (fsmonitor, ext::, "
                 "credential.helper, sshCommand, includeIf, a .git FILE) leave no marker when a push or gh pr create "
                 "runs in them; each is unread: a deny naming PR #9 and the override at the limit, nothing below it",
                 (hmark.exists(), (T / "foreign-ran").exists(), got36), (False, False, unread_want(12)))

            # row 37 (B2; Phase 6): GH_REPO may only ADD home; -R decides alone; a prefix beats the inherited value
            def gh37(cmd, at, inherit=None):
                if inherit is not None:
                    os.environ["GH_REPO"] = inherit
                try:
                    setw(AT_LIMIT)
                    fresh(w4)
                    denied = denies_naming(h4(cmd, at), "PR #9")
                    setw([])
                    fresh(w4)
                    k = kind(h4(cmd, at))[0]
                    return denied, k, len(recs(w4) or [])
                finally:
                    os.environ.pop("GH_REPO", None)
                    setw(AT_LIMIT)
            via = [gh37("GH_REPO=owner/repo gh pr create --fill", plain),
                   gh37("GH_REPO=other/x gh pr create --fill", sshclone),
                   gh37("GH_REPO=owner/repo gh -R other/x pr create --fill", plain),
                   gh37("gh pr create --fill", plain, inherit="owner/repo"),
                   gh37("GH_REPO=other/x gh pr create --fill", plain, inherit="owner/repo"),
                   gh37("GH_REPO=other/x gh pr create --fill", w4),
                   gh37("export GH_REPO=owner/repo; gh pr create --fill", plain)]
            case("T5 row 37 (r2 fold R2-CX-B2; Phase 6 of repo-trust, R3-CL-F4): every one is a deny naming PR #9 at the "
                 "limit; below it, from an unrelated repository GH_REPO=<home> prefixing gh pr create, or inherited, "
                 "is home and reserves; GH_REPO naming another (even in a clone of home), -R naming another over "
                 "GH_REPO=<home>, a prefix naming another over an inherited <home>, and GH_REPO exported in the Bash "
                 "shell are unread and write nothing; inside home GH_REPO naming another stays home",
                 via, [(True, "none", 1), (True, "none", 0), (True, "none", 0), (True, "none", 1), (True, "none", 0),
                       (True, "none", 1), (True, "none", 0)])

            # row 39 (Phase 6 of repo-trust): every round-3 PoC and review hole, each in its own world, is unread.
            nr = T / "norepo"
            nr.mkdir()
            two_rem = {}
            for nm, conf in (("pushremote", {"branch__feat__pushRemote": "h"}), ("pushdefault", {"remote__pushDefault": "h"})):
                r = repo(nm, "ssh://git@example.invalid/o/r", **conf)
                g(r, "remote", "add", "h", str(origin))
                two_rem[nm] = r
            legacy_r, legacy_b = repo("legacy-remotes", None), repo("legacy-branches", None)
            (legacy_r / ".git" / "remotes").mkdir()
            (legacy_r / ".git" / "remotes" / "h").write_text(f"URL: {origin}\nPush: feat:feat\n")
            (legacy_b / ".git" / "branches").mkdir(exist_ok=True)
            (legacy_b / ".git" / "branches" / "h").write_text(f"{origin}\n")
            tokrem = repo("token-remote", "https://x-access-token:T0K@github.com/owner/repo.git")
            brremote = repo("branch-remote-url", None, **{"branch__feat__remote": str(origin)})
            vcs = repo("remote-vcs", "ssh://git@example.invalid/o/r", **{"remote__origin__vcs": "x"})
            localonly = repo("local-only", None)
            gd = f"{w}/.git"
            worlds = {
                "F1 GIT_DIR=<home>/.git prefix, from a directory in no repository": (f"GIT_DIR={gd} {push} origin feat", nr),
                "F1 GIT_DIR=<home>/.git exported in the shell earlier": (f"export GIT_DIR={gd}; {push} origin feat", plain),
                "F1 a push after GIT_DIR was exported by an earlier command": (f"{push} origin feat", nr),
                "F2 branch.<b>.pushRemote names home's remote": (push, two_rem["pushremote"]),
                "F2 remote.pushDefault names home's remote": (push, two_rem["pushdefault"]),
                "F2 a legacy .git/remotes/<name> file": (f"{push} h", legacy_r),
                "F2 a legacy .git/branches/<name> file": (f"{push} h feat", legacy_b),
                "F3 a token URL argument": (f"{push} https://x-access-token:T0K@github.com/owner/repo.git feat", plain),
                "F3 ssh.github.com:443": (f"{push} ssh://git@ssh.github.com:443/owner/repo.git feat", plain),
                "F3 an ssh host alias": (f"{push} gh-alias:owner/repo.git feat", plain),
                "F3 a token URL as the remote": (f"{push} origin feat", tokrem),
                "F4 export GH_REPO=<home>; gh pr create": ("export GH_REPO=owner/repo; gh pr create --fill", plain),
                "F4 GH_REPO only in the Bash shell": ("gh pr create --fill", plain),
                "F5 pushurl=no_push with an expanded remote": (f'{push} -u "$R" feat', nopush),
                "N1 branch.<b>.remote is a URL": (push, brremote),
                "N3 insteadOf rewriting to home": (f"{push} origin feat", redirect["insteadof"]),
                "N4 GIT_CONFIG_COUNT names the remote URL": (
                    f"GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=remote.origin.url GIT_CONFIG_VALUE_0={origin} {push} origin feat",
                    plain),
                "N7 remote.<n>.vcs": (f"{push} origin feat", vcs),
                "N14 git config remote.origin.url, then push": (
                    f"git config remote.origin.url {origin} && {push} origin feat", plain),
                "N15 gh workflow run in a directory in no repository": ("gh workflow run ci.yml", nr),
                "N17 HOME= prefix": (f"HOME={T} {push} origin feat", plain),
                "N18 gh in a repository with no remote": ("gh pr create --fill", localonly),
                "cd into a foreign repository from home": (f"cd {plain} && {push} origin feat", w),
                "git -C a foreign repository from home": (f"git -C {plain} {P} origin feat", w),
                "a git global option before the push, in a foreign repository": (f"git -c core.x=y {P} origin feat",
                                                                                   plain)}
            # the IDENTITY list: typed independently of `worlds`, so a world dropped from the table is a red case
            WORLDS = ["F1 GIT_DIR=<home>/.git prefix, from a directory in no repository",
                      "F1 GIT_DIR=<home>/.git exported in the shell earlier",
                      "F1 a push after GIT_DIR was exported by an earlier command",
                      "F2 branch.<b>.pushRemote names home's remote", "F2 remote.pushDefault names home's remote",
                      "F2 a legacy .git/remotes/<name> file", "F2 a legacy .git/branches/<name> file",
                      "F3 a token URL argument", "F3 ssh.github.com:443", "F3 an ssh host alias",
                      "F3 a token URL as the remote", "F4 export GH_REPO=<home>; gh pr create",
                      "F4 GH_REPO only in the Bash shell", "F5 pushurl=no_push with an expanded remote",
                      "N1 branch.<b>.remote is a URL", "N3 insteadOf rewriting to home",
                      "N4 GIT_CONFIG_COUNT names the remote URL", "N7 remote.<n>.vcs",
                      "N14 git config remote.origin.url, then push",
                      "N15 gh workflow run in a directory in no repository", "N17 HOME= prefix",
                      "N18 gh in a repository with no remote", "cd into a foreign repository from home",
                      "git -C a foreign repository from home",
                      "a git global option before the push, in a foreign repository"]
            calls.clear()
            at39, at39_bodies, below39, below39_bodies = unread_both(
                [("w", *worlds[n]) if n in worlds else ("w", "true", w) for n in WORLDS])
            dirs39 = [d for _, d in worlds.values() if d != w] + [plain]
            case("T5 row 39 (Phase 6 of repo-trust; R3-CL-F1..F5 and the review's holes N1-N18): each world is unread: "
                 "at the limit a deny naming PR #9 and the override, below it nothing printed, home's reservation files "
                 "untouched, no git call naming the world",
                 (dict(zip(WORLDS, at39)), at39_bodies, dict(zip(WORLDS, below39)), below39_bodies, naming(*dirs39)),
                 ({n: True for n in WORLDS}, ("[]", "[]"), {n: "none" for n in WORLDS}, ("[]", "[]"), []))
            case("T5 row 39 (identity): the worlds table is exactly the independent literal list",
                 sorted(worlds), sorted(WORLDS))
            setw([])
            fresh(w)
            ordinary = [kind(hk(c, cwd=plain))[0] for c in (push, f"{push} origin feat", f"{push} -u origin feat",
                                                            f"{push} origin HEAD", f"{push} --tags")]
            case("T5 row 39 (ordinary work): below the limit a push from an unrelated repository is admitted with nothing "
                 "printed and nothing written", (ordinary, w_body()), (["none"] * 5, "[]"))
            setw(AT_LIMIT)

            # row 40 (controls): what IS positively home stays precise
            lw = T / "w-linked"
            g(w, "worktree", "add", "-q", str(lw), "other")
            setw([])
            fresh(w)
            linked_below = (kind(hk(f"{push} origin other", cwd=lw))[0], [r.get("branch") for r in recs(w) or []])
            setw(AT_LIMIT)
            fresh(w)
            linked_at = denies_naming(hk(f"{push} origin other", cwd=lw), "PR #9")
            fresh(w)
            over40 = (kind(hk(f"ALLOW_CI_OVER_CAPACITY=1 {push} origin feat", cwd=plain))[0], w_body())
            setw([])
            fresh(w4)
            r_home = (kind(h4("gh -R owner/repo pr create --fill", plain))[0], len(recs(w4) or []))
            setw(AT_LIMIT)
            g(w, "worktree", "remove", "--force", str(lw))
            case("T5 row 40 (controls): a linked worktree of home outside home's directory is HOME (below the limit it "
                 "reserves its own branch, other; at it a deny naming PR #9); the override admits a foreign start at the limit "
                 "and writes nothing; gh -R <home's owner/repo> from a foreign repository is home and reserves",
                 (linked_below, linked_at, over40, r_home), (("none", ["other"]), True, ("admit", "[]"), ("none", 1)))

            # row 41 (r4 fold R4-CX-B1): home is found the way git finds a repository, at the NEAREST one, and a bare
            # repository is one. A bare repository nested in home's worktree is not home: unread, and no git runs in it.
            nested, named, inner = w / "foreign.git", w / "named.git", w / "inner-wt"
            g(T, "clone", "-q", "--bare", str(origin), str(nested))
            named.mkdir()                                  # merely NAMED *.git: no HEAD, objects/, refs/: still home
            (named / "f.txt").write_text("x\n")
            partial = {}                                   # each lacks ONE of git's three marks: still home
            for miss in ("HEAD", "objects", "refs"):
                d = partial[miss] = w / f"no-{miss}.git"
                d.mkdir()
                if miss != "HEAD":
                    (d / "HEAD").write_text("ref: refs/heads/master\n")
                for sub in ("objects", "refs"):
                    if sub != miss:
                        (d / sub).mkdir()
            g(w, "worktree", "add", "-q", str(inner), "other")
            (inner / "sub").mkdir()
            try:
                calls.clear()
                got41 = unread_both([("w", c, d) for d in (nested, nested / "refs")
                                     for c in (f"{push} origin feat", push, "gh pr create --fill")])
                in_nested = naming(nested)
                homes41 = []
                for d, b in ((w, "feat"), (named, "feat"), *((d, "feat") for d in partial.values()), (inner, "other"),
                             (inner / "sub", "other")):
                    setw([])
                    fresh(w)
                    below = (kind(hk(f"{push} origin {b}", cwd=d))[0], [r.get("branch") for r in recs(w) or []])
                    setw(AT_LIMIT)
                    fresh(w)
                    homes41.append((below, denies_naming(hk(f"{push} origin {b}", cwd=d), "PR #9")))
            finally:
                setw(AT_LIMIT)
                g(w, "worktree", "remove", "--force", str(inner))
                shutil.rmtree(nested, ignore_errors=True)
                for d in (named, *partial.values()):
                    shutil.rmtree(d, ignore_errors=True)
            case("T5 row 41 (r4 fold R4-CX-B1): a BARE repository nested in home's worktree (its top and a directory "
                 "in it) is not home: a push and gh pr create there are unread, a deny naming PR #9 and the override "
                 "at the limit, nothing printed and nothing written below it, no git or gh argv naming it; controls: "
                 "home's root, a directory merely named *.git, three *.git directories each lacking one of HEAD, "
                 "objects/ and refs/, home's linked worktree nested in home and a directory in it stay home (below "
                 "the limit each reserves its branch; at it a deny naming PR #9)",
                 (got41, in_nested, homes41),
                 (unread_want(6), [], [(("none", ["feat"]), True)] * 5 + [(("none", ["other"]), True)] * 2))

            # row 42 (r4 fold R4-CX-L1): the cwd the hook is handed cannot be read (a deleted directory, or one with no
            # permission), in home and outside it, with git run for real in the cwd it is given (gh stays the fake)
            def real_run(c):
                r = deadline_run(cwd=c)

                def run(argv):
                    if argv[:1] != ["git"]:
                        return frun(argv)
                    calls.append(list(argv))
                    return r(argv)
                return run

            def h42(cmd, at):
                return safe(hook, H(cmd, cwd=at), run_of=real_run, now=AT, limit=1, ci_yml=ci, home=str(w))
            gone_in, gone_out, locked_in, locked_out = w / "gone", T / "gone-out", w / "locked", T / "locked-out"
            for d in (gone_in, gone_out, locked_in, locked_out):
                d.mkdir()
            gone_in.rmdir()
            gone_out.rmdir()
            locked_in.chmod(0)
            locked_out.chmod(0)
            try:
                got42 = []
                for d in (gone_in, locked_in, gone_out, locked_out):
                    for c in (f"{push} origin feat", "gh pr create --fill"):
                        setw(AT_LIMIT)
                        fresh(w)
                        at = kind(h42(c, d))
                        setw([])
                        below = kind(h42(c, d))
                        said = at[1] if at[0] == "deny" else ""
                        got42.append((at[0], "NOT RUN" in said, "PR #9" in said and "unread start" in said,
                                      "ALLOW_CI_OVER_CAPACITY=1" in said, below[0], w_body()))
            finally:
                setw(AT_LIMIT)
                for d in (locked_in, locked_out):
                    d.chmod(0o755)
                    d.rmdir()
            case("T5 row 42 (r4 fold R4-CX-L1): an unreadable cwd (deleted, or no permission) is COUNTED, never "
                 "admitted silently at the limit: inside home a push and gh pr create are home, git cannot run there, "
                 "so each is a NOT RUN deny naming the override at and below the limit; outside home each is unread, "
                 "a deny naming PR #9 and the override at the limit and nothing printed below it; home's reservation "
                 "file stays empty throughout",
                 got42, [("deny", True, False, True, "deny", "[]")] * 4 + [("deny", False, True, True, "none", "[]")] * 4)

            # row 43 (r5 fold R5-CL-B1): a path `git worktree list` names is home only when what is NOW there belongs to
            # home. A linked worktree deleted by hand keeps its record, and git stops calling it prunable as soon as a
            # `.git` is back at the path, so each stale path below is still LISTED by home's git, not prunable.
            live, owner43 = T / "w-live", None
            stale = {k: T / f"stale-{k}" for k in ("clone", "linked", "copy")}
            cdirs = {k: T / f"cdir-{k}" for k in ("foreign", "missing")}
            g(w, "worktree", "add", "-q", str(live), "seven")
            (live / "sub").mkdir()
            try:
                for d in stale.values():
                    g(w, "worktree", "add", "-q", "--detach", str(d))
                    shutil.rmtree(d)
                g(T, "clone", "-q", str(origin), str(stale["clone"]))    # an unrelated repository at the stale path
                g(stale["clone"], "checkout", "-q", "feat")
                owner43 = repo("stale-owner", "ssh://git@example.invalid/o/r")
                g(owner43, "worktree", "add", "-q", "-b", "wt43", str(stale["linked"]))  # ANOTHER repository's worktree
                shutil.copytree(live, stale["copy"], symlinks=True)     # a copy: its .git names live's record, not it
                listing = g(w, "worktree", "list", "--porcelain").split("\n\n")
                world43 = sorted((os.path.basename(r.split("\n")[0]), "prunable" in r) for r in listing
                                 if os.path.basename(r.split("\n")[0]).startswith("stale-"))
                calls.clear()
                got43 = unread_both([("w", c, d) for d in stale.values()
                                     for c in (f"{push} origin feat", "gh pr create --fill")])
                in_stale = naming(*stale.values())
                foreign_written = [str(p) for p in (stale["clone"] / ".git" / "concurrency",
                                                    owner43 / ".git" / "concurrency") if p.exists()]
                homes43 = []
                for d, b in ((w, "feat"), (live, "seven"), (live / "sub", "seven")):
                    setw([])
                    fresh(w)
                    below = (kind(hk(f"{push} origin {b}", cwd=d))[0], [r.get("branch") for r in recs(w) or []])
                    setw(AT_LIMIT)
                    fresh(w)
                    homes43.append((below, denies_naming(hk(f"{push} origin {b}", cwd=d), "PR #9")))
                full = subprocess.run(["git", "-C", str(w), "worktree", "list", "--porcelain", "-z"],
                                      capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60).stdout
                head = f"worktree {os.path.realpath(live)}\0"
                marked = [full.replace(head, head + extra, 1) for extra in ("prunable\0", "prunable gitdir file "
                                                                             "points to non-existent location\0")]
                pr43 = (head in full, [_ident(str(live)) in _home_roots(x, str(w / ".git")) for x in [full] + marked])
                # r6 fold R6-CX-B1: a live linked worktree whose RECORD's commondir names a foreign repository's .git
                # (git resolves the common dir there and reads that config), or whose record lost its commondir file
                cforeign = repo("cdir-owner", "ssh://git@example.invalid/o/r")
                for d in cdirs.values():
                    g(w, "worktree", "add", "-q", "--detach", str(d))
                rec = {k: Path(_pointer(str(d / ".git"), str(d), "gitdir: ")) for k, d in cdirs.items()}
                world_cd = [(rec[k] / "commondir").read_text().strip() for k in cdirs]   # git wrote ../.. for both
                (rec["foreign"] / "commondir").write_text(str(cforeign / ".git") + "\n")
                (rec["missing"] / "commondir").unlink()
                world_cd.append(g(cdirs["foreign"], "rev-parse", "--path-format=absolute", "--git-common-dir")
                                == os.path.realpath(cforeign / ".git"))   # the world is real: git goes foreign there
                calls.clear()
                got_cd = unread_both([("w", c, d) for d in cdirs.values()
                                      for c in (f"{push} origin feat", "gh pr create --fill")])
                seen_cd = []                                 # every cwd the hook hands its runner, at and below
                for d in cdirs.values():
                    for c in (f"{push} origin feat", "gh pr create --fill"):
                        for runs in (AT_LIMIT, []):
                            setw(runs)
                            fresh(w)
                            safe(hook, H(c, cwd=d), run_of=lambda at: (seen_cd.append(os.path.realpath(at)), frun)[1],
                                 now=AT, limit=1, ci_yml=ci, home=str(w))
                setw(AT_LIMIT)
                in_cd = naming(*cdirs.values()) + [s for s in seen_cd for d in cdirs.values()
                                                   if s == os.path.realpath(d) or s.startswith(os.path.realpath(d) + os.sep)]
                cd_written = [str(p) for p in (cforeign / ".git" / "concurrency",) if p.exists()]
                roots_cd = [_ident(str(p)) in Home.of(str(w)).roots for p in (w, live, *cdirs.values())]
                # r6 CI (sweep shard 40): a record OUTSIDE home's worktrees/ that names the worktree back AND names
                # home's common dir passes the other two checks; only "the record sits in <common>/worktrees" drops it
                outside = T / "cdir-outside"
                g(w, "worktree", "add", "-q", "--detach", str(outside))
                orec = Path(_pointer(str(outside / ".git"), str(outside), "gitdir: "))
                moved = T / "rec-outside" / orec.name
                shutil.copytree(orec, moved)
                (moved / "commondir").write_text(os.path.realpath(w / ".git") + "\n")
                (outside / ".git").write_text(f"gitdir: {moved}\n")
                common_w = os.path.realpath(w / ".git")
                world_out = (_pointer(str(moved / "gitdir"), str(moved)) == os.path.realpath(outside / ".git"),
                             _pointer(str(moved / "commondir"), str(moved)) == common_w)
                roots_out = [_ident(str(p)) in Home.of(str(w)).roots for p in (live, outside)]
            finally:
                setw(AT_LIMIT)
                shutil.rmtree(T / "cdir-outside", ignore_errors=True)
                shutil.rmtree(T / "rec-outside", ignore_errors=True)
                for d in cdirs.values():
                    shutil.rmtree(d, ignore_errors=True)
                for d in stale.values():
                    shutil.rmtree(d, ignore_errors=True)
                g(w, "worktree", "prune")
                if owner43 is not None:
                    g(owner43, "worktree", "prune")
                g(w, "worktree", "remove", "--force", str(live))
            case("T5 row 43 (r5 fold R5-CL-B1): a worktree path home's git still lists, deleted by hand and now holding "
                 "an unrelated clone, another repository's linked worktree, or a copy of a live worktree (its .git "
                 "names that worktree's record, which does not name it back), is not home: a push and gh pr create "
                 "there are unread, a deny naming PR #9 and the override at the limit, nothing printed and nothing "
                 "written in home below it, nothing written in either foreign .git, no git or gh argv naming it; "
                 "controls: home's main checkout, a live linked worktree and a directory in it stay home (below the "
                 "limit each reserves its branch; at it a deny naming PR #9)",
                 (world43, got43, in_stale, foreign_written, homes43),
                 ([("stale-clone", False), ("stale-copy", False), ("stale-linked", False)], unread_want(6), [], [],
                  [(("none", ["feat"]), True)] + [(("none", ["seven"]), True)] * 2))
            case("T5 row 43 (r5 fold R5-CL-B1, prunable): a worktree record git marks prunable is not a root, with or "
                 "without a reason, even when its path is a live worktree of home; control: unmarked it is a root",
                 pr43, (True, [True, False, False]))
            case("T5 row 43 (r6 fold R6-CX-B1): a live linked worktree of home whose record's commondir names a "
                 "foreign repository's .git (git there resolves the common dir to it), or whose record has no "
                 "commondir, is not home: a push and gh pr create there are unread, a deny naming PR #9 and the "
                 "override at the limit, nothing printed and nothing written in home below it, nothing written in the "
                 "foreign .git, no git or gh argv naming it and no runner handed it as cwd; controls: home's main "
                 "checkout and a live linked worktree (commondir ../..) are roots, the two redirected ones are not",
                 (world_cd, got_cd, in_cd, cd_written, roots_cd),
                 (["../..", "../..", True], unread_want(4), [], [], [True, True, False, False]))
            case("T5 row 43 (r6 CI, R5-CL-B1): a live linked worktree whose .git names a record OUTSIDE home's "
                 "worktrees/ is not a root, though that record names it back and names home's common dir; control: "
                 "a live linked worktree is a root",
                 (world_out, roots_out), ((True, True), [True, False]))

            # row 38 (B4): the override belongs to the start it prefixes
            fresh(w)
            o = "ALLOW_CI_OVER_CAPACITY=1 "
            per = [kind(hk(o + "gh pr create && gh pr create")), kind(hk("gh pr create && " + o + "gh pr create")),
                   kind(hk(o + "gh pr create && " + o + "gh pr create"))[0]]
            setw(AT_LIMIT, fail=True)                      # gh fails: CANNOT RUN, passed only if EVERY start carries it
            per += [kind(hk(o + "gh pr create && gh pr create"))[0], kind(hk(o + "gh pr create && " + o + "gh pr create"))[0]]
            setw(AT_LIMIT)
            case("T5 row 38 (r2 fold R2-CX-B4): ALLOW_CI_OVER_CAPACITY=1 on one start of two does not pass the other: "
                 "each order is a deny naming PR #9 and saying the start carries no override of its own; both "
                 "prefixed is admitted; when gh fails, the override passes CANNOT RUN only when every start carries it",
                 [k[0] == "deny" and "PR #9" in k[1] and "of its own" in k[1] for k in per[:2]] + per[2:],
                 [True, True, "admit", "deny", "admit"])
        finally:
            os.environ.pop("GH_REPO", None)
            if saved_repo is not None:
                os.environ["GH_REPO"] = saved_repo

    if own("t5b"):
        # ---- processes: the REAL wrapper, the REAL script, a fake gh executable on the case's own PATH ----
        bindir = T / "bin"
        bindir.mkdir()
        (bindir / "gh").write_text(_FAKE_GH5.replace("{py}", sys.executable))
        (bindir / "gh").chmod(0o755)
        os.symlink(sys.executable, bindir / "python3")
        gitdir = os.path.dirname(shutil.which("git") or "/usr/bin/git")
        PATH = os.pathsep.join([str(bindir), gitdir, "/usr/bin", "/bin"])
        wrapper = ROOT / ".claude" / "hooks" / "ci-capacity.sh"

        def fake(data):
            f = T / "fake.json"
            f.write_text(json.dumps(data))
            return f

        def env(data):
            e = {k: v for k, v in os.environ.items() if k not in (OVERRIDE, "GH_REPO")}
            e.update(PATH=PATH, CI_CAP_FAKE=str(fake(data)), CLAUDE_PROJECT_DIR=str(w))   # w is the hook's home here
            return e

        def run_wrapper(path, text, data):
            try:
                r = subprocess.run(["/bin/bash", str(path)], input=text, env=env(data), capture_output=True, text=True,
                                   timeout=60)
                return r.returncode, r.stdout, r.stderr
            except (OSError, subprocess.SubprocessError) as exc:
                return "error", str(exc), ""

        at_limit = {"runs": AT_LIMIT, "prs": PRS}

        # row 13: the wrapper reaches the script
        fresh(w)
        rc, out, err = run_wrapper(wrapper, H("gh pr create"), at_limit)
        case("T5 row 13: the real wrapper and script deny gh pr create at the limit, naming PR #9, exit 0",
             (rc, denies_naming(out, "PR #9")), (0, True))

        # row 21: a trigger word that starts nothing passes the real wrapper
        got = []
        for data in (at_limit, {"fail": True}):
            for c in (f"python3 scripts/batch-ci.py plan --{P}", "gh pr view 7 --json number -q .number",
                      "gh pr merge 7 --squash"):
                fresh(w)
                rc, out, _ = run_wrapper(wrapper, H(c), data)
                got.append((rc, out, w_body()))
        case("T5 row 21: batch-ci plan, gh pr view and gh pr merge through the real wrapper, at the limit and with gh "
             "failing: exit 0, nothing printed, the file byte-identical", got, [(0, "", "[]")] * 6)

        # rows 16 and 23: the shell layer holds no decision
        def install(name, script_text, wrapper_text):
            d = T / name
            (d / ".claude" / "hooks").mkdir(parents=True)
            (d / ".claude" / "hooks" / "ci-capacity.sh").write_text(wrapper_text)
            if script_text is not None:
                (d / "scripts").mkdir()
                (d / "scripts" / "ci-capacity.py").write_text(script_text)
            return d / ".claude" / "hooks" / "ci-capacity.sh", d / "scripts" / "ci-capacity.py"
        try:
            wtext = wrapper.read_text()
        except OSError:
            wtext = ""
        deny_line = json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                       "permissionDecisionReason": "stub"}})
        stub3 = f"import sys\nsys.stdin.read()\nprint({deny_line!r})\nsys.exit(3)\n"
        stub0 = f"import sys\nsys.stdin.read()\nprint({deny_line!r})\n"
        cmds16 = ("gh pr create", "gh pr merge 7 --squash", "git status")

        def row16(wrapper_text, tag):
            missing, mpath = install(f"{tag}-missing", None, wrapper_text)
            exits3, spath = install(f"{tag}-exit3", stub3, wrapper_text)
            out = []
            for path, script_path in ((missing, mpath), (exits3, spath)):
                for c in cmds16:
                    rc, so, se = run_wrapper(path, H(c), at_limit)
                    out.append((rc, so, "NOT RUN" in se and str(script_path.resolve()) in se))
            return out
        case("T5 row 16: a script that does not exist, then one that exits 3 after printing a deny: exit 1, stdout "
             "EMPTY, stderr NOT RUN and the path, for each of three commands", row16(wtext, "r16"), [(1, "", True)] * 6)
        mutated = wtext.replace(*_WRAPPER_MUTANT) if wtext.count(_WRAPPER_MUTANT[0]) == 1 else None
        case("T5 row 16 mutant (the wrapper passes the script's stdout on when it exits non-zero) is killed",
             "unbound" if mutated is None else row16(mutated, "m16") != [(1, "", True)] * 6, True)
        stub, _ = install("r23", stub0, wtext)
        rc, so, _ = run_wrapper(stub, H("gh pr create"), at_limit)
        case("T5 row 23: the wrapper's text holds no decision, and a stub's deny line comes out byte-identical",
             (bool(wtext), [x for x in ("permissionDecision", OVERRIDE, "deny") if x in wtext], rc, so),
             (True, [], 0, deny_line + "\n"))

        # carry-over 1 (Task 3 R3-CL-L1): gh runs in the hook command's cwd, the directory _home reads
        log = T / "cwd.log"
        saved = {k: os.environ.get(k) for k in ("PATH", "CI_CAP_FAKE", "CI_CAP_CWDLOG", "GH_REPO")}
        try:
            os.environ.update(PATH=PATH, CI_CAP_FAKE=str(fake(at_limit)), CI_CAP_CWDLOG=str(log))
            os.environ.pop("GH_REPO", None)
            seen = []
            for p in (w, w3):
                fresh(p)
                log.write_text("")
                hook(H("gh pr create", cwd=p), now=AT, limit=1, ci_yml=ci, home=str(p))
                seen.append(sorted(set(log.read_text().split())) == [os.path.realpath(p)])
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        probe = safe(lambda: deadline_run(cwd=str(w3))([sys.executable, "-c", "import os; print(os.getcwd())"]))
        case("T5 carry-over 1 (R3-CL-L1): every gh call of a hook from w runs in w, and from w3 in w3; deadline_run "
             "honours cwd", (seen, probe[1].strip() if isinstance(probe, tuple) and len(probe) == 3 else probe),
             ([True, True], os.path.realpath(w3)))

        # r1 fold (CX-H1): a GIT_DIR in the hook's own environment, pointing at a scratch repository, does not move
        # the hook: the real wrapper and script still read home and write its reservation there
        gd = T / "gitdir-scratch"
        g(T, "init", "-q", "-b", "master", str(gd))
        fresh(w)
        e = env({"runs": [], "prs": PRS})
        e.update(GIT_DIR=str(gd / ".git"), GIT_WORK_TREE=str(gd))
        try:
            r = subprocess.run(["/bin/bash", str(wrapper)], input=H("gh pr create"), env=e, capture_output=True,
                               text=True, timeout=60)
            got = (r.returncode, [x["kind"] for x in recs(w) or []], (gd / ".git" / "concurrency").exists())
        except (OSError, subprocess.SubprocessError) as exc:
            got = ("error", str(exc))
        case("T5 r1 fold (CX-H1): GIT_DIR and GIT_WORK_TREE in the hook's environment name a scratch repository; the "
             "real hook still writes its reservation in home and nothing in the scratch repository",
             got, (0, ["pr-create"], False))

        # r1 fold (CL-B1): every git the gate runs is hardened. Each program a repository's config names (fsmonitor
        # on an index read, the ext:: transport on a fetch, a reference-transaction hook on a fetch's ref update)
        # leaves a marker under plain git (the control) and none under deadline_run.
        hr = T / "hardening"
        g(T, "clone", "-q", str(origin), str(hr))
        hooks_dir = hr / "hooks-elsewhere"
        hooks_dir.mkdir()
        marks = {k: T / f"mark-{k}" for k in ("fsmonitor", "ext", "hook")}
        for k, m in marks.items():
            (T / f"prog-{k}.sh").write_text(f"#!/bin/sh\ntouch '{m}'\nexit {1 if k == 'ext' else 0}\n")
            (T / f"prog-{k}.sh").chmod(0o755)
        os.symlink(T / "prog-hook.sh", hooks_dir / "reference-transaction")
        g(hr, "config", "core.fsmonitor", str(T / "prog-fsmonitor.sh"))
        g(hr, "config", "protocol.ext.allow", "always")
        g(hr, "config", "core.hooksPath", str(hooks_dir))
        g(hr, "update-ref", "-d", "refs/remotes/origin/feat")
        calls_h = [["git", "-C", str(hr), "status", "--porcelain"],
                   ["git", "-C", str(hr), "fetch", "-q", f"ext::{T / 'prog-ext.sh'}", "master"],
                   ["git", "-C", str(hr), "fetch", "-q", "origin", "feat"]]

        def marked(runner):
            for m in marks.values():
                m.unlink(missing_ok=True)
            for argv in calls_h:
                try:
                    runner(argv)
                except Exception:                                   # noqa: BLE001 - only the markers are read
                    pass
            got_ = {k: m.exists() for k, m in marks.items()}
            g(hr, "update-ref", "-d", "refs/remotes/origin/feat")
            return got_

        plain = marked(lambda argv: subprocess.run(argv, capture_output=True, stdin=subprocess.DEVNULL, timeout=60))
        hard = marked(deadline_run(60))
        case("T5 r1 fold (CL-B1): fsmonitor, the ext:: transport and a reference-transaction hook each run under plain "
             "git (control) and none runs under the gate's runner", (plain, hard),
             ({k: True for k in marks}, {k: False for k in marks}))

        # backlog #823: the whole run's own use of `suite_parts` (which has the runner's cases): this suite's real entry
        # over stub parts, each run in a process of its own.
        here = Path(__file__).resolve()
        load = ("import importlib.util, sys, time, os\n"
                f"sys.path.insert(0, {str(here.parent)!r})\nimport suite_parts\n"
                f"spec = importlib.util.spec_from_file_location('cc', {str(here)!r})\n"
                "m = importlib.util.module_from_spec(spec)\nsys.modules['cc'] = m\nspec.loader.exec_module(m)\n")
        stub = f"import os, sys, time\nsys.path.insert(0, {str(here.parent)!r})\nimport suite_parts\nc = suite_parts.child()\n"
        real = load + ("def two(case, part):\n    case('fine case', 1, 1)\n    case('red case', 1, 2)\n"
                       "m._task6_cases = two\nsys.exit(m._self_test(None, 't6', suite_parts.child()))\n")
        crash = stub + "c.record('fine case', True)\nos._exit(0)\n"
        raises = load + ("def boom(case, part):\n    case('fine case', 1, 1)\n    raise ValueError('no such row')\n"
                         "m._task6_cases = boom\nsys.exit(m._self_test(None, 't6', suite_parts.child()))\n")
        some_not_run = stub + "c.record('fine case', True)\nc.finish(1, 1, 3)\nsys.exit(4)\n"
        gpid = T / "hang.pid"
        hang = stub + (f"open({str(gpid) + '.tmp'!r}, 'w').write(str(os.getpid()))\n"
                       f"os.rename({str(gpid) + '.tmp'!r}, {str(gpid)!r})\ntime.sleep(120)\n")
        red_after_hang = stub + (f"while not os.path.exists({str(gpid)!r}):\n    time.sleep(0.05)\n"
                                 "c.record('red case', False, 'got 1, want 2')\ntime.sleep(120)\n")

        def whole(stubs, secs=200, stop=None):
            return subprocess.Popen([sys.executable, "-c", load +
                                     f"m.SELF_TEST_PARTS = {tuple(stubs)!r}\nstubs = {stubs!r}\n"
                                     "m._part_argv = lambda part: [sys.executable, '-c', stubs[part]]\n"
                                     f"m.SELF_TEST_PART_TIMEOUT_S = {secs}\nsys.exit(m._self_test({stop!r}, None))\n"],
                                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

        def answer(proc):
            try:
                out, _ = proc.communicate(timeout=240)
            except subprocess.TimeoutExpired:
                proc.kill()
                return "timeout", ""
            return proc.returncode, out
        runs = [whole({"t6": real}), whole({"a": crash}), whole({"a": crash, "t6": real}),
                whole({"a": stub + "time.sleep(120)\n"}, secs=1),
                whole({"a": hang, "b": red_after_hang}, stop=json.dumps({"at": ["red case"], "nonce": "n823"})),
                whole({"t6": raises}), whole({"a": some_not_run})]
        (rc1, out1), (rc2, out2), (rc3, out3), (rc4, out4), (rc5, out5), (rc6, out6), (rc7, out7) = map(answer, runs)
        red_line = "  [FAIL] red case: got 1, want 2"
        case("#823: a case that fails in a part is a failed case of the whole run, with its detail: exit 1",
             (rc1, red_line in out1.splitlines(), "1/2 self-test cases passed" in out1.splitlines(), "CANNOT RUN" in out1),
             (1, True, True, False))
        case("#823: a part that exits 0 without its summary, no case red: the whole run says CANNOT RUN and exits 2",
             (rc2, "CANNOT RUN \u2014 part a: " in out2, "[FAIL]" in out2), (2, True, False))
        case("#823: a part that crashed beside a red case: the red case wins, exit 1, and the crash is still said",
             (rc3, red_line in out3.splitlines(), "CANNOT RUN \u2014 part a: " in out3), (1, True, True))
        case("#823: a part whose body raised is a failed case of the whole run, which names the exception: exit 1",
             (rc6, "  [FAIL] part t6: its suite ended early: got RAISED ValueError: no such row" in out6.splitlines(),
              "CANNOT RUN" in out6), (1, True, False))

        import contextlib
        import io
        import suite_parts
        # What the parent of a part gets when the part's suite ends itself, by its stop or at a fatal case.
        ends = {"t6": load + ("def two(case, part):\n    case('s fine', 1, 1)\n    case('s red', 1, 2)\n"
                              "    case('s late', 1, 1)\nm._task6_cases = two\n"
                              "sys.exit(m._self_test('{\"at\": [\"s red\"], \"nonce\": \"n823\"}', 't6', suite_parts.child()))\n"),
                "t11": load + ("def body(st, part):\n    st.child.record('f red', False, 'why')\n"
                               "    st.record('f red', False, 'why', fatal=1)\n"
                               "m._self_test_body = body\nsys.exit(m._self_test(None, 't11', suite_parts.child()))\n")}
        relayed: list = []

        def of_fatal(name):
            return name.startswith(("f ", "part t11"))
        with contextlib.redirect_stdout(io.StringIO()):
            ended = suite_parts.run_parts(tuple(ends), lambda p: [sys.executable, "-c", ends[p]],
                                          lambda *a: relayed.append(a), deadline_s=200)
        case("#823: a part that its own stop ends relays its cases and no other, and its summary agrees with them",
             ([r for r in relayed if not of_fatal(r[0])], [w for n, w in ended.problems if n == "t6"]),
             ([("s fine", True, None), ("s red", False, "got 1, want 2")],
              ["exit 5, which is not the exit status of 1/2 passed, 0 not run"]))
        case("#823: a part that a fatal case ends relays that case and no other, and is no problem",
             ([r for r in relayed if of_fatal(r[0])], [w for n, w in ended.problems if n == "t11"]),
             ([("f red", False, "why")], []))
        case("#823: cases a part did not run are counted by the whole run, which exits 4 and says no [DRIFT]",
             (rc7, "3 cases NOT RUN" in out7.splitlines(), "[DRIFT]" in out7), (4, True, False))
        case("#823: a part past SELF_TEST_PART_TIMEOUT_S is cut and said, exit 2",
             (rc4, "still running after 1 s" in out4), (2, True))

        def alive(pid):
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                return False
            except PermissionError:
                return True
            st_ = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True,
                                 stdin=subprocess.DEVNULL, timeout=10).stdout.strip()
            return bool(st_) and not st_.startswith("Z")
        case("#823: a whole run told to stop at a case red in one part stops there (exit 5), and a part still running is "
             "ended", (rc5, red_line in out5.splitlines(), alive(int(gpid.read_text())) if gpid.exists() else "no pid"),
             (5, True, False))

    shutil.rmtree(T, ignore_errors=True)


def _task6_cases(case, part: str = "all") -> None:
    """Task 6: what is printed beside an admit (and a refusal). Part t6 drives `reserve_command` and `hook` in this
    process with an injected `gh`, over a real local repository whose branches really do (and do not) conflict, so
    `git merge-tree --write-tree` really exits 1, 0, or fails on an object the store lacks."""
    import shutil
    import tempfile

    if part not in ("all", "t6"):
        return None
    T = Path(tempfile.mkdtemp())
    AT = 1796346000.0
    P = "pu" + "sh"

    def g(cwd, *a):
        r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a],
                           cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
        if r.returncode:
            raise RuntimeError(f"fixture: git {' '.join(a)}: {r.stderr.strip()}")
        return r.stdout.strip()

    def stamp(t):
        return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def row(rid, branch, status="completed", conclusion="success", created=AT - 1000, event="pull_request",
            workflow="CI", head=None):
        # A run's head is, by default, its branch's real head (r1 fold R1-CL-M1: the queue rule counts only runs of
        # the PR's CURRENT head); a branch the fixture has no commit for gets a placeholder.
        head = head or sha.get(branch, "c" * 40)
        return {"databaseId": rid, "workflowName": workflow, "event": event, "headBranch": branch, "headSha": head,
                "status": status, "conclusion": conclusion if status == "completed" else "",
                "createdAt": stamp(created)}

    # ---- the world: one origin and the working clone w on branch a; b conflicts with a, c does not ----
    origin, w = T / "origin.git", T / "w"
    g(T, "init", "-q", "--bare", "-b", "master", str(origin))
    g(T, "init", "-q", "-b", "master", str(w))
    (w / "x.txt").write_text("base\n")
    g(w, "add", "x.txt")
    g(w, "commit", "-q", "-m", "base")
    for b, name, text in (("a", "x.txt", "a\n"), ("b", "x.txt", "b\n"), ("c", "c.txt", "c\n")):
        g(w, "checkout", "-q", "-b", b, "master")
        (w / name).write_text(text)
        g(w, "add", name)
        g(w, "commit", "-q", "-m", b)
    g(w, "remote", "add", "origin", str(origin))
    g(w, P, "-q", "origin", "master", "a", "b", "c")
    g(w, "fetch", "-q", "origin")
    g(w, "checkout", "-q", "a")
    sha = {b: g(w, "rev-parse", b) for b in ("a", "b", "c")}
    ci = T / "ci.yml"
    ci.write_text("name: CI\non:\n  pull_request:\n    branches: [master]\njobs:\n  t:\n    runs-on: ubuntu-latest\n")

    def prow(n, branch, head=None):
        return {"number": n, "headRefName": branch, "headRefOid": head or sha[branch], "baseRefName": "master"}

    state = {"heavy": [], "light": [], "prs": [], "fail": {}}

    def frun(argv):
        if argv[:2] == ["git", "merge-tree"] and argv[-1] in state["fail"]:
            raise state["fail"][argv[-1]]                           # r1 fold: a merge-tree of THIS head fails
        if argv[:1] == ["git"]:
            r = subprocess.run(argv, cwd=str(w), capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
            return r.returncode, r.stdout, r.stderr
        if argv[:3] == ["gh", "pr", "list"]:
            return 0, json.dumps(state["prs"]), ""
        rows = state["heavy"] if "--workflow" in argv else state["heavy"] + state["light"]
        k = argv[argv.index("--status") + 1] if "--status" in argv else None
        return 0, json.dumps([r for r in rows if k is None or r["status"] == k]), ""

    def world(heavy=(), light=(), prs=(), fail=None):
        state.update(heavy=list(heavy), light=list(light), prs=list(prs), fail=dict(fail or {}))
        shutil.rmtree(Path(g(w, "rev-parse", "--path-format=absolute", "--git-common-dir")) / "concurrency",
                      ignore_errors=True)

    def lines_of(cmd="gh pr create", limit=1):
        """(verdict, lines) of `reserve_command` for one command typed in w, or what it raised."""
        try:
            verdict, _, lines = reserve_command(cmd, str(w), frun, AT, False, "w", "tu1", limit, ci_yml=ci,
                                                home=Home.of(str(w)), start=str(w))
            return verdict, lines
        except Exception as exc:                                    # noqa: BLE001 - a case reports any raise
            return ("raised", type(exc).__name__, str(exc))

    def queue(got):
        return [x for x in (got[1] if got[0] in ("ADMIT", "REFUSE") else [repr(got)]) if "queue rule" in x]

    def light(got):
        return [x for x in (got[1] if got[0] in ("ADMIT", "REFUSE") else [repr(got)]) if "light run" in x]

    def hk(cmd, limit=1):
        text = json.dumps({"session_id": "s", "hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(w),
                           "tool_use_id": "tu1", "tool_input": {"command": cmd}})
        try:
            d = json.loads(hook(text, run_of=lambda c: frun, now=AT, limit=limit, ci_yml=ci, home=str(w)) or "{}")
            return d.get("hookSpecificOutput", {})
        except Exception as exc:                                    # noqa: BLE001 - a case reports any raise
            return {"raised": f"{type(exc).__name__}: {exc}"}

    LIGHT3 = [row(31, "master", status="in_progress", event="workflow_dispatch"),
              row(32, "master", status="queued", event=P, workflow="Schema gates"),
              row(33, "feat", status="in_progress", event="pull_request", workflow="strace-measure")]

    # row 1: light runs in flight are printed, each with its workflow, event and the table's job count
    world(light=LIGHT3)
    got = light(lines_of())
    case("T6 row 1: three light runs in flight beside an admit are three lines, each naming its workflow, its event "
         "and the table's job count for it (the nightly sweep 12, a push to master 4, a strace-measure run 6)",
         [all(w_ in x for w_ in want) for x, want in zip(got, (("CI", "workflow_dispatch", "12 jobs"),
                                                               ("Schema gates", P, "4 jobs"),
                                                               ("strace-measure", "pull_request", "6 jobs")))]
         + [len(got)], [True, True, True, 3])

    # backlog #1070 r1: the full sweep is master's dispatch; one of another branch runs no sweep
    world(light=[row(35, "feat", status="in_progress", event="workflow_dispatch"),
                 row(36, "master", status="in_progress", event="workflow_dispatch")])
    got = light(lines_of())
    case("backlog #1070: a CI run dispatched on another branch is not called the nightly sweep; master's is",
         [("the nightly sweep" in x, "not in the table" in x) for x in got], [(False, True), (True, False)])

    # row 2: nothing light in flight, no light-run line (a completed light run is not in flight)
    world(light=[row(34, "master", event="workflow_dispatch")])
    got = lines_of()
    case("T6 row 2: an admit with nothing light in flight (one completed schedule run) prints no light-run line",
         (got[0], light(got)), ("ADMIT", []))

    # rows 3-4: the queue-rule line, in two worlds: b conflicts with a (merge-tree exits 1), c does not (exits 0)
    world(heavy=[row(41, "b")], prs=[prow(21, "b")])
    three = queue(lines_of())
    world(heavy=[row(42, "c")], prs=[prow(22, "c")])
    four = queue(lines_of())
    case("T6 rows 3-4: a green open PR #21 whose head conflicts with the admitted branch gets ONE line naming it "
         "(merge it first, or this run is voided when it merges); a green PR #22 that merges cleanly gets none",
         ([("PR #21" in x, "merge it first" in x, "voided" in x) for x in three], four),
         ([(True, True, True)], []))

    # row 5: b conflicts, but its latest run is not green: failed, then still in flight
    world(heavy=[row(43, "b", conclusion="failure")], prs=[prow(21, "b")])
    failed = lines_of()
    world(heavy=[row(44, "b", status="in_progress")], prs=[prow(21, "b")])
    flying = lines_of(limit=9)
    case("T6 row 5: a conflicting PR whose latest CI run failed, or is still in flight, gets no queue-rule line",
         (failed[0], queue(failed), flying[0], queue(flying)), ("ADMIT", [], "ADMIT", []))

    # row 6: b's head is not in the local object store
    world(heavy=[row(45, "b", head="e" * 40)], prs=[prow(21, "b", head="e" * 40)])
    got = queue(lines_of())
    case("T6 row 6: a green PR whose head sha the local store lacks gets a line saying NOT RUN for that pair, "
         "never silence", [("NOT RUN" in x, "PR #21" in x) for x in got], [(True, True)])

    # row 7: the line is advice: row 3's world is still an ADMIT, through reserve_command and through the hook
    world(heavy=[row(41, "b")], prs=[prow(21, "b")])
    got = lines_of()
    world(heavy=[row(41, "b")], prs=[prow(21, "b")])
    h = hk("gh pr create")
    case("T6 row 7: the queue-rule line is advice: row 3's world is an ADMIT, and the hook admits with the line as "
         "additionalContext and no permissionDecision",
         (got[0], len(queue(got)), h.get("permissionDecision"), "queue rule" in str(h.get("additionalContext"))),
         ("ADMIT", 1, None, True))

    # row 8: every run of the head counts, not the first one listed: an older success listed FIRST, a newer failure after it
    world(heavy=[row(46, "b", created=AT - 5000), row(47, "b", conclusion="failure", created=AT - 100)],
          prs=[prow(21, "b")])
    got = lines_of()
    case("T6 row 8: a PR whose older CI run succeeded and newer one failed (the older listed first) gets no line",
         (got[0], queue(got)), ("ADMIT", []))

    # row 9: the light-run lines also ride a refusal
    world(heavy=[row(48, "b", status="in_progress")], light=LIGHT3[:1], prs=[prow(21, "b")])
    got = lines_of()
    world(heavy=[row(48, "b", status="in_progress")], light=LIGHT3[:1], prs=[prow(21, "b")])
    h = hk("gh pr create")
    case("T6 row 9: a refusal while the nightly sweep is in flight carries the light-run line, in the lines and in "
         "the hook's deny reason",
         (got[0], len(light(got)), h.get("permissionDecision"), "light run" in str(h.get("permissionDecisionReason"))
          and "12 jobs" in str(h.get("permissionDecisionReason"))),
         ("REFUSE", 1, "deny", True))

    # backlog #1031: a re-run keeps its run's createdAt, so neither the creation time nor the run id says which attempt
    # is newer. `gap` is how long after run 46 the run 47 was created; each pair is listed in both orders. An answer
    # is the verdict, whether the advice itself is printed, and how many queue-rule lines there are.
    def pair(first, second, gap):
        rows = [row(46, "b", conclusion=first, created=AT - 900), row(47, "b", conclusion=second, created=AT - 900 + gap)]
        out = []
        for listed in (rows, rows[::-1]):
            world(heavy=listed, prs=[prow(21, "b")])
            got = lines_of()
            out.append((got[0], "merge it first" in str(got), len(queue(got))))
        return out
    case("backlog #1031: two CI runs of b's head that disagree give no queue-rule line, whichever was created later or "
         "in the same second, in both listing orders; two that both succeeded give one",
         [pair("failure", "success", 300), pair("success", "failure", 300), pair("failure", "success", 0),
          pair("success", "failure", 0), pair("cancelled", "success", 300), pair("success", "success", 300)],
         [[("ADMIT", False, 0)] * 2] * 5 + [[("ADMIT", True, 1)] * 2])

    # r1 fold R1-CL-M1: only a run of the PR's CURRENT head counts: a green run of an older head is not green
    world(heavy=[row(49, "b", head="d" * 40)], prs=[prow(21, "b")])
    older = lines_of()
    world(heavy=[row(49, "b")], prs=[prow(21, "b")])
    current = lines_of()
    case("T6 r1 head: a conflicting PR whose only green CI run is of an older head (none of its current head) gets no "
         "queue-rule line; the same run on its current head gets one",
         (older[0], queue(older), current[0], len(queue(current))), ("ADMIT", [], "ADMIT", 1))

    # r1 fold R1-CL-L2: a merge-tree that could not run prints the CannotRun text in its NOT RUN line
    world(heavy=[row(41, "b")], prs=[prow(21, "b")], fail={sha["b"]: CannotRun("the invocation deadline passed")})
    got = lines_of()
    case("T6 r1 cut: a merge-tree cut by the deadline prints a NOT RUN line carrying the CannotRun text, not "
         "'answered None'",
         (got[0], [("NOT RUN" in x, "PR #21" in x, "deadline passed" in x, "answered None" in x) for x in queue(got)]),
         ("ADMIT", [(True, True, True, False)]))

    # r1 fold R1-CL-L3: an unexpected crash in one pair (c, listed FIRST) keeps the other pair's line (b conflicts)
    world(heavy=[row(42, "c"), row(41, "b")], prs=[prow(22, "c"), prow(21, "b")],
          fail={sha["c"]: RuntimeError("boom")})
    got = lines_of()
    case("T6 r1 pair: a merge-tree crash in the pair of PR #22 (listed first) is a NOT RUN line naming PR #22, and "
         "PR #21's conflict line is still printed; the verdict is ADMIT",
         (got[0], [("PR #22" in x and "NOT RUN" in x and "boom" in x, "PR #21" in x and "merge it first" in x)
                   for x in queue(got)]),
         ("ADMIT", [(True, False), (False, True)]))

    # r1 fold R1-CL-L4: the CI and Schema gates runs of ONE push to master are one line with the push's 2 jobs; two
    # pushes (two commits) are two lines
    def pushes(h1, h2):
        world(light=[row(34, "master", status="in_progress", event=P, head=h1),
                     row(35, "master", status="queued", event=P, workflow="Schema gates", head=h2)])
        got = light(lines_of())
        return len(got), sum(int(n) for x in got for n in re.findall(r"(\d+) jobs", x)), \
            all(f in " ".join(got) for f in ("34", "35", "Schema gates"))
    case("T6 r1 push: the CI and Schema gates runs of one push to master print the push's 2 jobs once (the lines add "
         "up to 2); two pushes to master print 2 each (4)",
         (pushes("1" * 40, "1" * 40), pushes("1" * 40, "2" * 40)), ((1, 4, True), (2, 8, True)))

    shutil.rmtree(T, ignore_errors=True)


def _task12_cases(case) -> None:
    """Task 12 rows 1-3 (S1b-2): the group scan against the repository's ci.yml and against edited copies of it. No
    network; the real ci.yml is read from the checkout."""
    ci_text = (WORKFLOWS / "ci.yml").read_text()

    def attempt(fn, *args, **kw):
        try:
            return fn(*args, **kw)
        except CannotRun as exc:
            return f"CannotRun: {exc}"
        except Exception as exc:                                    # a crash is red, named, never the suite's end
            return f"NOT CannotRun: {type(exc).__name__}: {exc}"

    guard = "github.event.pull_request.head.repo.full_name == github.repository"
    shared = ("concurrency:\n  group: ${{ ((github.event_name == 'pull_request' && " + guard + ") || "
              "startsWith(github.ref, 'refs/heads/batch/')) && 'ci-heavy' || " + GROUP_ELSE_KEY + " }}\n"
              "  cancel-in-progress: false\n")
    # round 1 F1: the block before the fold, WITHOUT the same-repository guard (a fork PR would join ci-heavy)
    unguarded = shared.replace("(github.event_name == 'pull_request' && " + guard + ")",
                               "github.event_name == 'pull_request'")
    per_pr = ("concurrency:\n  group: ci-${{ github.workflow }}-${{ github.event_name }}-${{ github.ref }}\n"
              "  cancel-in-progress: ${{ github.event_name == 'pull_request' }}\n")

    def wf(block):
        return "name: CI\non:\n  pull_request:\n# a comment\n" + block + "\njobs:\n  verify:\n    runs-on: x\n"

    def cannot(text):
        got = attempt(ci_group_mode, text)
        return isinstance(got, str) and got.startswith("CannotRun: ")

    # row 1: which group is installed
    case("T12 row 1: the repository's ci.yml holds the SHARED heavy group (S1b-2)", attempt(ci_group_mode, ci_text),
         "shared")
    case("T12 row 1: the shared block, alone in a workflow, is shared", attempt(ci_group_mode, wf(shared)), "shared")
    case("T12 row 1: the per-pull-request block (before S1b-2) is per-pr", attempt(ci_group_mode, wf(per_pr)), "per-pr")
    case("T12 row 1: the shared group with cancel-in-progress true is CannotRun (it would cancel another PR's run)",
         cannot(wf(shared.replace("cancel-in-progress: false", "cancel-in-progress: true"))), True)
    case("T12 row 1: the shared group with the per-pull-request cancel expression is CannotRun",
         cannot(wf(shared.replace("cancel-in-progress: false", "cancel-in-progress: " + per_pr.split(": ", 2)[-1]
                                  .strip()))), True)
    case("T12 row 1: the per-pull-request group with cancel-in-progress false is CannotRun",
         cannot(wf(per_pr.replace("${{ github.event_name == 'pull_request' }}", "false"))), True)
    case("T12 row 1: no concurrency block is CannotRun", cannot(wf("")), True)
    case("T12 row 1: two concurrency blocks are CannotRun", cannot(wf(shared + per_pr)), True)
    case("T12 row 1: a third key in the block is CannotRun", cannot(wf(shared + "  queue: max\n")), True)
    # the SAME valid group line twice: a scan that kept the last copy would still read per-pr, so only the
    # duplicate check can refuse it (a second value like `x` would be refused by the mode check anyway)
    case("T12 row 1: a group key given twice is CannotRun",
         cannot(wf(per_pr.replace("  cancel", per_pr.splitlines()[1] + "\n  cancel"))), True)
    case("T12 row 1: a block with no cancel-in-progress key is CannotRun",
         cannot(wf(shared.replace("  cancel-in-progress: false\n", ""))), True)
    case("T12 row 1: a `concurrency:` line with an inline value is CannotRun",
         cannot(wf("concurrency: ci-heavy\n")), True)
    case("T12 row 1: a group whose `'ci-heavy'` is only in a trailing comment is not shared (CannotRun)",
         cannot(wf(per_pr.replace("github.ref }}\n", "github.ref }}  # 'ci-heavy'\n").replace(
             "${{ github.event_name == 'pull_request' }}", "false"))), True)
    case("T12 row 1: a job-level concurrency (indented) is not the workflow's: no block is CannotRun",
         cannot(wf("").replace("    runs-on: x\n", "    runs-on: x\n    concurrency:\n      group: 'ci-heavy'\n")), True)

    # round 1 F1 (HIGH): only a SAME-REPOSITORY pull request joins ci-heavy; a fork's falls to the per-ref key
    case("T12 r1 F1: the group WITHOUT the same-repository guard is CannotRun (a fork PR would join ci-heavy)",
         cannot(wf(unguarded)), True)
    case("T12 r1 F1: the group with the guard INVERTED (!=) is CannotRun",
         cannot(wf(shared.replace("full_name == github.repository", "full_name != github.repository"))), True)
    case("T12 r1 F1: a same-repository PR, a fork PR, a batch/ push, a master push and the schedule each map to "
         "their key",
         [attempt(group_of, ci_text, *run) for run in (("pull_request", "feat", False), ("pull_request", "feat", True),
                                                       ("push", "batch/x", False), ("push", "master", False),
                                                       ("workflow_dispatch", "master", False))],
         ["ci-heavy", "ci-CI-pull_request-refs/pull/1/merge", "ci-heavy", "ci-CI-push-refs/heads/master",
          "ci-CI-workflow_dispatch-refs/heads/master"])
    case("T12 r1 F1: without the guard a fork PR maps to ci-heavy (what the guard prevents)",
         attempt(group_of, wf(unguarded), "pull_request", "feat", True), "ci-heavy")
    case("T12 r1 F1: without the guard, the drift check names the fork rows (heavy, but declared NOT in the group)",
         attempt(heavy_group_drift, wf(unguarded))[:1],
         ["pull_request from a fork feat: is_heavy True, group True"])
    # round 1 F2 (MED): `shared` only for the complete modeled expression
    case("T12 r1 F2: a bare 'ci-heavy' group (master and schedule join it) is CannotRun",
         cannot(wf("concurrency:\n  group: 'ci-heavy'\n  cancel-in-progress: false\n")), True)
    case("T12 r1 F2: an else-branch that is a constant (schedule and master share one key) is CannotRun",
         cannot(wf(shared.replace(GROUP_ELSE_KEY, "'other'"))), True)
    case("T12 r1 F2: an else-branch that is 'ci-heavy' (every run heavy) is CannotRun",
         cannot(wf(shared.replace(GROUP_ELSE_KEY, "'ci-heavy'"))), True)
    case("T12 r1 F2: an added pull_request_target condition (an event the grid does not model) is CannotRun",
         cannot(wf(shared.replace("|| startsWith(", "|| github.event_name == 'pull_request_target' || startsWith("))),
         True)
    case("T12 r1 F2: an added schedule condition (drift: the schedule is not heavy) is CannotRun",
         cannot(wf(shared.replace("|| startsWith(", "|| github.event_name == 'workflow_dispatch' || startsWith("))), True)
    case("T12 r1 F2: 'ci-heavy' only inside other text is CannotRun",
         cannot(wf("concurrency:\n  group: ci-${{ github.ref }}-'ci-heavy'\n  cancel-in-progress: false\n")), True)
    case("T12 r1 F2: a job-level concurrency beside the shared workflow block is CannotRun",
         cannot(wf(shared).replace("    runs-on: x\n", "    runs-on: x\n    concurrency:\n      group: x\n"
                                   "      cancel-in-progress: true\n")), True)
    # round 2 H1 (R2-1, MED): `shared` needs the STRUCTURALLY modeled condition set, each arm exactly once — the grid
    # is a sample, so a disjunct it never asks about (`batchx/z`) or a duplicate agreed with it on every row
    arm_pr = "(github.event_name == 'pull_request' && " + guard + ")"
    arm_batch = "startsWith(github.ref, 'refs/heads/batch/')"
    case("T12 r2 H1: an extra branch-prefix disjunct the grid never samples (batchx/z) is CannotRun",
         cannot(wf(shared.replace(arm_batch + ")", arm_batch + " || startsWith(github.ref, 'refs/heads/batchx/z'))"))),
         True)
    case("T12 r2 H1: the batch/ arm given twice is CannotRun",
         cannot(wf(shared.replace(arm_batch + ")", arm_batch + " || " + arm_batch + ")"))), True)
    case("T12 r2 H1: the same-repository pull_request arm given twice is CannotRun",
         cannot(wf(shared.replace(arm_pr + " ||", arm_pr + " || " + arm_pr + " ||"))), True)
    case("T12 r2 H1: the batch/ arm missing (only the pull_request arm) is CannotRun",
         cannot(wf(shared.replace(" || " + arm_batch, ""))), True)
    # the grid ALSO refuses a missing arm (its rows go heavy-but-not-in-group), so only the structural check itself,
    # asked directly, can show its own missing-arm refusal
    case("T12 r2 H1: the structural check alone refuses a set missing an arm",
         str(attempt(_require_modeled_conditions, [("same-repo-event", "pull_request")])).startswith(
             "CannotRun: ci.yml's group lacks"), True)
    # the structural check would ALSO refuse an unmodeled event, so the parse's own refusal is asked directly
    case("T12 r2 H1: the parse itself refuses a condition naming an unmodeled event (pull_request_target)",
         str(attempt(ci_group_conditions, wf(shared.replace(
             "|| startsWith(", "|| github.event_name == 'pull_request_target' || startsWith(")))).startswith(
             "CannotRun: ci.yml's group names an event the scan does not model"), True)
    # reordering is accepted only because the PARSED set is identical: the two arms swapped is shared, while the
    # pull_request arm's own operands swapped is not the form the arm's reader parses, so it stays CannotRun
    case("T12 r2 H1: the two arms in the other order parse to the same set: shared",
         attempt(ci_group_mode, wf(shared.replace("(" + arm_pr + " || " + arm_batch + ")",
                                                  "(" + arm_batch + " || " + arm_pr + ")"))), "shared")
    case("T12 r2 H1: the pull_request arm's operands swapped is not a modeled arm: CannotRun",
         cannot(wf(shared.replace(arm_pr, "(" + guard + " && github.event_name == 'pull_request')"))), True)
    # round 1 F5 (LOW): boundary prefixes the batch/x sample alone missed
    case("T12 r1 F5: the batch prefix narrowed to batch/x alone is drift (batch/y is heavy, not in the group)",
         attempt(heavy_group_drift, ci_text.replace("'refs/heads/batch/'", "'refs/heads/batch/x'")),
         ["push batch/y: is_heavy True, group False"])
    case("T12 r1 F5: the batch prefix without its slash is drift (batch and batchx/y join the group)",
         attempt(heavy_group_drift, ci_text.replace("'refs/heads/batch/'", "'refs/heads/batch'")),
         ["push batch: is_heavy False, group True", "push batchx/y: is_heavy False, group True"])

    # row 2: the heavy definition and the group agree, at every run the grid asks about
    case("T12 row 2: the repository's group conditions are a same-repository pull_request and the batch/ ref",
         attempt(ci_group_conditions, ci_text), [("same-repo-event", "pull_request"), ("branch-prefix", "batch/")])
    case("T12 row 2: is_heavy and the repository's group agree on every run of the grid",
         attempt(heavy_group_drift, ci_text), [])
    case("T12 row 2: the group's batch/ ref renamed alone (land/) is drift",
         attempt(heavy_group_drift, ci_text.replace("'refs/heads/batch/'", "'refs/heads/land/'")),
         ["push batch/x: is_heavy True, group False", "push batch/y: is_heavy True, group False"])
    case("T12 row 2: a third condition in the group alone (every push) is drift",
         attempt(heavy_group_drift, ci_text.replace(
             "github.repository) ||", "github.repository) || github.event_name == 'push' ||")),
         ["push feat: is_heavy False, group True", "push master: is_heavy False, group True",
          "push batch: is_heavy False, group True", "push batchx/y: is_heavy False, group True",
          "push feat/batch/x: is_heavy False, group True"])
    case("T12 row 2: is_heavy changed alone (a schedule run counted heavy) is drift",
         attempt(heavy_group_drift, ci_text, lambda r: is_heavy(r) or r.event == "workflow_dispatch"),
         ["workflow_dispatch master: is_heavy True, group False"])
    case("T12 row 2: is_heavy changed alone (a batch/ push no longer heavy) is drift",
         attempt(heavy_group_drift, ci_text, lambda r: r.event == "pull_request" and r.workflow == HEAVY_WORKFLOW),
         ["push batch/x: is_heavy False, group True", "push batch/y: is_heavy False, group True"])
    case("T12 row 2: a condition the scan does not model is CannotRun",
         str(attempt(ci_group_conditions, ci_text.replace("startsWith(github.ref, 'refs/heads/batch/')",
                                                      "contains(github.ref, 'batch')"))).startswith("CannotRun: "),
         True)
    case("T12 row 2: the per-pull-request group has no conditions to read: CannotRun",
         str(attempt(ci_group_conditions, wf(per_pr))).startswith("CannotRun: "), True)

    # row 3: the schedule and the master push keep today's keys
    case("T12 row 3: the expression's else-branch is the format of workflow, event and ref",
         attempt(ci_group_else, ci_text), GROUP_ELSE_KEY)
    case("T12 row 3: an else-branch without the event (the schedule would share a master push's group) is seen",
         attempt(ci_group_else, ci_text.replace("github.workflow, github.event_name, github.ref",
                                                "github.workflow, github.ref")) == GROUP_ELSE_KEY, False)
    case("T12 row 3: the else-branch's format IS the per-pull-request key, spelled as a format",
         GROUP_ELSE_KEY.replace("format('ci-{0}-{1}-{2}', github.workflow, github.event_name, github.ref)",
                                "ci-${{ github.workflow }}-${{ github.event_name }}-${{ github.ref }}"),
         GROUP_PER_PR)


def _task10_cases(case) -> None:
    """Task 10 Step 0: the probe's verdict, fixture rows 1-14 of the plan. Every world is built here: two runs
    (`createdAt`, `attempt`, `conclusion`, each job's `status`, `startedAt`, `completedAt`) and the poll samples,
    each sample a pair of views in the SAME order as the two runs. Nothing is read from GitHub."""
    import shutil
    import tempfile

    T0 = 1796346000.0

    def iso(t):
        return None if t is None else dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def job(start, end, status="completed", conclusion=None):
        # MEASURED 2026-12-06 (run 47659165981): an unfinished job's completedAt is gh's zero time, and a job still
        # `queued` for a runner already carries a startedAt about its run's createdAt (rewritten when it starts).
        # So `end=None` is the zero time for an unfinished job, and None (a missing stamp) only for a completed one.
        return {"name": "unit", "status": status,
                "conclusion": conclusion if conclusion is not None else ("success" if status == "completed" else ""),
                "startedAt": iso(start),
                "completedAt": GH_ZERO_TIME if end is None and status != "completed" else iso(end)}

    def run(rid, created, jobs, attempt=1, conclusion="success", status="completed"):
        return {"databaseId": rid, "createdAt": iso(created), "attempt": attempt, "status": status,
                "conclusion": conclusion, "jobs": jobs}

    # The views a poll sees, built on the measured shapes: EARLY (created T0) is live (one job in_progress, one still
    # queued with its placeholder startedAt) or done or waiting; LATE (created T0 + 100) has no job, jobs all queued
    # (each with a placeholder startedAt of T0 + 101, as GitHub writes it), or a started job.
    e_live = {"status": "in_progress", "jobs": [job(T0 + 10, None, "in_progress"), job(T0 + 1, None, "queued")]}
    e_done = {"status": "completed", "jobs": [job(T0 + 10, T0 + 600)]}
    e_wait = {"status": "queued", "jobs": [job(T0 + 1, None, "queued")]}
    l_nojob = {"status": "pending", "jobs": []}
    l_queued = {"status": "queued", "jobs": [job(T0 + 101, None, "queued"), job(T0 + 101, None, "queued")]}
    l_running = {"status": "in_progress", "jobs": [job(T0 + 300, None, "in_progress"), job(T0 + 101, None, "queued")]}
    l_done = {"status": "completed", "jobs": [job(T0 + 300, T0 + 900)]}

    def early(conclusion="success", end=T0 + 600):
        return run(101, T0, [job(T0 + 10, end), job(T0 + 20, T0 + 400)], conclusion=conclusion)

    def late(created=T0 + 100, start=T0 + 700, attempt=1, conclusion="success", end=None):
        return run(102, created, [job(start, start + 600 if end is None else end), job(start + 5, start + 50)],
                   attempt=attempt, conclusion=conclusion)

    held = [(e_live, l_nojob)] * 3 + [(e_done, l_running)]
    v = overlap_verdict
    # rows 1-3: the three words a clean world gives
    case("T10 row 1: held, LATE created during EARLY, every in-window sample NOJOB, L_start after E_end, is HELD",
         v(early(), late(), held), "HELD")
    case("T10 row 2: L_start before E_end is OVERLAPPED",
         v(early(), late(start=T0 + 300), [(e_live, l_nojob), (e_live, l_running)]), "OVERLAPPED")
    case("T10 row 3: every in-window sample QUEUED, L_start after E_end, is STARVED",
         v(early(), late(), [(e_live, l_queued)] * 3 + [(e_done, l_running)]), "STARVED")
    # rows 4-7: the two guards
    case("T10 row 4: LATE created after E_end is INCONCLUSIVE", v(early(), late(created=T0 + 650), held),
         "INCONCLUSIVE")
    case("T10 row 4: LATE created exactly AT E_end is INCONCLUSIVE (the guard is >=)",
         v(early(), late(created=T0 + 600), held), "INCONCLUSIVE")
    case("T10 row 5: LATE's attempt is 2 is INCONCLUSIVE", v(early(), late(attempt=2), held), "INCONCLUSIVE")
    case("T10 row 5: EARLY's attempt is 2 is INCONCLUSIVE",
         v({**early(), "attempt": 2}, late(), held), "INCONCLUSIVE")
    case("T10 row 6: a job of LATE with no completedAt is INCONCLUSIVE",
         v(early(), {**late(), "jobs": [job(T0 + 700, None)]}, held), "INCONCLUSIVE")
    case("T10 row 6: a job of EARLY with no completedAt is INCONCLUSIVE",
         v({**early(), "jobs": [job(T0 + 10, T0 + 600), job(T0 + 20, None)]}, late(), held), "INCONCLUSIVE")
    case("T10 row 6: gh's zero time 0001-01-01T00:00:00Z for a completedAt is missing, so INCONCLUSIVE",
         v(early(), {**late(), "jobs": [{**job(T0 + 700, None), "completedAt": "0001-01-01T00:00:00Z"}]}, held),
         "INCONCLUSIVE")
    case("T10 row 6: a run with no createdAt is INCONCLUSIVE",
         v(early(), {**late(), "createdAt": None}, held), "INCONCLUSIVE")
    case("T10 row 6: a run with no job at all (so none with a startedAt) is INCONCLUSIVE",
         v(early(), {**late(), "jobs": []}, held), "INCONCLUSIVE")
    case("T10 row 7: EARLY cancelled, timestamps otherwise as row 2, is CANCELLED",
         v(early(conclusion="cancelled"), late(start=T0 + 300), [(e_live, l_nojob), (e_live, l_running)]),
         "CANCELLED")
    case("T10 row 7: LATE cancelled, as row 1, is CANCELLED", v(early(), late(conclusion="cancelled"), held),
         "CANCELLED")
    case("T10 row 7: the attempt guard comes before CANCELLED (a cancelled re-run is INCONCLUSIVE)",
         v(early(conclusion="cancelled"), late(attempt=2), held), "INCONCLUSIVE")
    # row 8: EARLY is by createdAt
    swap = [(y, x) for x, y in held]
    case("T10 row 8: rows 1 and 2 with a and b swapped (and each sample's pair) read the same words",
         (v(late(), early(), swap),
          v(late(start=T0 + 300), early(), [(l_nojob, e_live), (l_running, e_live)])),
         ("HELD", "OVERLAPPED"))
    case("T10 row 8: two runs with one createdAt name no EARLY, so INCONCLUSIVE",
         v(early(), late(created=T0), held), "INCONCLUSIVE")
    # row 9: the boundary
    case("T10 row 9: L_start exactly equal to E_end, with row 1's samples, is HELD (the boundary is <)",
         v(early(), late(start=T0 + 600), held), "HELD")
    case("T10 row 9: L_start one second before E_end, with row 1's samples, is OVERLAPPED",
         v(early(), late(start=T0 + 599), held), "OVERLAPPED")
    # rows 10-11: a set has no order, and HELD is equality
    starve = [(e_live, l_nojob)] + [(e_live, l_queued)] * 63
    case("T10 row 10: one NOJOB sample then 63 QUEUED, L_start after E_end, is INCONCLUSIVE",
         v(early(), late(), starve + [(e_done, l_done)]), "INCONCLUSIVE")
    case("T10 row 11: row 10 with the NOJOB sample LAST is INCONCLUSIVE",
         v(early(), late(), starve[1:] + starve[:1] + [(e_done, l_done)]), "INCONCLUSIVE")
    # row 12: the lookup over all 8 subsets, against a LITERAL table written here (never the code's own)
    literal = {
        (): "INCONCLUSIVE",
        ("NOJOB",): "HELD",
        ("QUEUED",): "STARVED",
        ("RUNNING",): "OVERLAPPED",
        ("NOJOB", "QUEUED"): "INCONCLUSIVE",
        ("NOJOB", "RUNNING"): "OVERLAPPED",
        ("QUEUED", "RUNNING"): "OVERLAPPED",
        ("NOJOB", "QUEUED", "RUNNING"): "OVERLAPPED",
    }
    case("T10 row 12: every one of the 8 subsets of the three shapes reads the literal table's word",
         {k: shape_word(frozenset(k)) for k in literal}, literal)
    case("T10 row 12: the lookup reads its argument as a SET: a list with a repeated QUEUED is STARVED, and NOJOB "
         "listed beside it is INCONCLUSIVE",
         (shape_word(["QUEUED", "QUEUED"]), shape_word(("NOJOB", "QUEUED", "NOJOB"))), ("STARVED", "INCONCLUSIVE"))
    case("T10 row 12: the literal table holds 4 OVERLAPPED, 1 HELD, 1 STARVED, 2 INCONCLUSIVE",
         sorted(literal.values()), sorted(["OVERLAPPED"] * 4 + ["HELD", "STARVED"] + ["INCONCLUSIVE"] * 2))
    # row 13: no evidence is never HELD
    case("T10 row 13: no sample at all, L_start after E_end, is INCONCLUSIVE", v(early(), late(), []),
         "INCONCLUSIVE")
    case("T10 row 13: only samples outside the window (EARLY's run completed, LATE's run completed, both completed) "
         "is INCONCLUSIVE",
         v(early(), late(), [(e_done, l_nojob), (e_live, {**l_nojob, "status": "completed"}), (e_done, l_done)]),
         "INCONCLUSIVE")
    # row 14: the timestamps are evidence too
    case("T10 row 14: every sample NOJOB, but L_start before E_end, is OVERLAPPED",
         v(early(), late(start=T0 + 300), [(e_live, l_nojob)] * 3), "OVERLAPPED")

    # round-1 fold R1-H1: a FINAL view whose run is not completed is a poll that ended first, never evidence
    case("T10 r1 H1: LATE's final status in_progress (its listed jobs done), after NOJOB samples, is INCONCLUSIVE; "
         "EARLY's final status in_progress likewise; both completed is HELD",
         (v(early(), {**late(), "status": "in_progress"}, held), v({**early(), "status": "in_progress"}, late(), held),
          v({**early(), "status": "queued"}, late(), held), v(early(), late(), held)),
         ("INCONCLUSIVE", "INCONCLUSIVE", "INCONCLUSIVE", "HELD"))
    # round-1 fold R1-H2: a sample's shape is read from job status, never from startedAt
    case("T10 r1 H2a: a runner-starved LATE whose waiting jobs carry a startedAt (the measured shape: queued, waiting, "
         "pending, requested) is STARVED, not OVERLAPPED",
         v(early(), late(), [(e_live, {"status": "queued", "jobs": [job(T0 + 101, None, st) for st in
                                                                     ("queued", "waiting", "pending", "requested")]})]
           * 3), "STARVED")
    case("T10 r2 window (rewrites the r1 H2a guard, obsolete under R2-H1): a sample is in the window by the two RUNS' "
         "status alone: EARLY's run queued with only a queued job is IN it (LATE in_progress there reads OVERLAPPED), "
         "and EARLY's run completed while a listed job still reads in_progress is OUT of it (row 1 stays HELD)",
         (v(early(), late(), [(e_wait, l_running)] + held),
          v(early(), late(), [({**e_live, "status": "completed"}, l_queued)] + held)),
         ("OVERLAPPED", "HELD"))
    sk_e = {**early(), "jobs": early()["jobs"] + [job(T0 + 650, T0 + 800, conclusion="skipped")]}
    nsk_e = {**early(), "jobs": early()["jobs"] + [job(T0 + 650, T0 + 800)]}
    sk_l = {**late(), "jobs": late()["jobs"] + [job(T0 + 300, T0 + 301, conclusion="skipped")]}
    nsk_l = {**late(), "jobs": late()["jobs"] + [job(T0 + 300, T0 + 301)]}
    zero = {"startedAt": GH_ZERO_TIME, "completedAt": GH_ZERO_TIME}
    sk_z = {**late(), "jobs": late()["jobs"] + [{**job(None, None, conclusion="skipped"), **zero}]}
    case("T10 r1 H2b: a skipped job is left out of E_end and L_start: EARLY's skipped job ending after L_start and "
         "LATE's skipped job starting before E_end leave row 1 HELD (the same jobs NOT skipped read OVERLAPPED), and a "
         "skipped job with zero times does not make it INCONCLUSIVE",
         (v(sk_e, late(), held), v(nsk_e, late(), held), v(early(), sk_l, held), v(early(), nsk_l, held),
          v(early(), sk_z, held)),
         ("HELD", "OVERLAPPED", "HELD", "OVERLAPPED", "HELD"))
    case("T10 r1 H2b: a run whose only jobs are skipped has no started job, so INCONCLUSIVE",
         v(early(), {**late(), "jobs": [job(T0 + 700, T0 + 701, conclusion="skipped")]}, held), "INCONCLUSIVE")
    case("T10 r1 H2c GUARD on existing behaviour (not a regression case: the pre-fold code passed it too): a zero "
         "completedAt (and a placeholder startedAt) in a NON-final sample is never used: every "
         "sample's job carries the zero time and row 1 still reads HELD with E_end and L_end from the final views",
         (v(early(), late(), held), _overlap(early(), late(), held)["times"]["E_end"],
          _overlap(early(), late(), held)["times"]["L_end"]),
         ("HELD", T0 + 600, T0 + 1300))
    # round-1 fold R1-L1: RUNNING read from a SAMPLE alone (the final timestamps do not overlap)
    case("T10 r1 L1: one in-window sample with LATE's job in_progress, final L_start after E_end, is OVERLAPPED",
         v(early(), late(), [(e_live, l_nojob), (e_live, l_running)]), "OVERLAPPED")
    # round-2 fold R2-H1: the window is both RUNS' status, never "EARLY had a job in_progress"
    e_between = {"status": "in_progress", "jobs": [job(T0 + 10, T0 + 300), job(T0 + 1, None, "queued")]}
    case("T10 r2 H1: a NOJOB sample, then EARLY between jobs (run in_progress, every listed job completed or queued) "
         "while LATE has a job in_progress, then finals placing LATE after EARLY (a requeued LATE) is OVERLAPPED, "
         "not HELD",
         v(early(), late(), [(e_live, l_nojob), (e_between, l_running), (e_done, l_done)]), "OVERLAPPED")
    # round-2 fold R2-M1: a skipped job is left out of a SAMPLE's jobs too
    l_skip = {"status": "in_progress", "jobs": [job(T0 + 101, T0 + 102, conclusion="skipped")]}
    l_skip_q = {"status": "queued", "jobs": [job(T0 + 101, T0 + 102, conclusion="skipped"),
                                             job(T0 + 101, None, "queued")]}
    case("T10 r2 M1: a LATE sample whose only job is skipped reads NOJOB, so with non-overlapping finals the word is "
         "HELD, not OVERLAPPED (a skipped job never ran); a skipped job beside a queued one reads QUEUED, so STARVED",
         (v(early(), late(), [(e_live, l_skip)] * 3), v(early(), late(), [(e_live, l_skip_q)] * 3)),
         ("HELD", "STARVED"))

    # round-2 fold R2-M2: a job status outside the six is no evidence, never read as QUEUED
    def verdict_or_fault(*args):
        try:
            return v(*args)
        except CannotRun:
            return "CannotRun"
    case("T10 r2 M2: an in-window LATE sample whose job status is \"bogus\" is CannotRun from overlap_verdict, never "
         "STARVED",
         verdict_or_fault(early(), late(), [(e_live, {"status": "queued", "jobs": [job(T0 + 101, None, "bogus")]})]
                          * 3), "CannotRun")

    # --overlap-verdict: the log of the probe's poll, end to end
    d = Path(tempfile.mkdtemp())

    def log(name, lines):
        p = d / name
        p.write_text("".join((x if isinstance(x, str) else json.dumps(x)) + "\n" for x in lines))
        return str(p)

    def drive(path):
        got = []
        rc = main(["--overlap-verdict", path], out=got.append)
        return rc, got

    world1 = [{"at": T0 + 50 + i, "runs": {"101": a, "102": b}} for i, (a, b) in enumerate(held)]
    world1.append({"at": T0 + 2000, "runs": {"101": early(), "102": late()}})
    rc, got = drive(log("row1.jsonl", world1))
    case("T10 --overlap-verdict: row 1's world as a log prints HELD first, rc 0",
         (rc, got[:1]), (0, ["HELD"]))
    text = "\n".join(got)
    case("T10 --overlap-verdict: it prints the six timestamps and the count of samples per shape",
         [s in text for s in ("EARLY run 101 createdAt " + iso(T0), "LATE run 102 createdAt " + iso(T0 + 100),
                              "E_start " + iso(T0 + 10), "E_end " + iso(T0 + 600), "L_start " + iso(T0 + 700),
                              "L_end " + iso(T0 + 1300), "NOJOB 3", "QUEUED 0", "RUNNING 0")],
         [True] * 9)
    world2 = [{"at": T0 + 50, "runs": {"7": l_nojob, "5": e_live}},
              {"at": T0 + 2000, "runs": {"7": late(start=T0 + 300), "5": early()}}]
    rc, got = drive(log("row2.jsonl", world2))
    case("T10 --overlap-verdict: an overlapping log (runs keyed in the other order) prints OVERLAPPED, rc 0, and "
         "names run 5 as EARLY",
         (rc, got[:1], any(x.startswith("EARLY run 5 ") for x in got)), (0, ["OVERLAPPED"], True))
    rc, got = drive(str(d / "absent.jsonl"))
    case("T10 --overlap-verdict: an unreadable log is rc 2, CANNOT RUN naming the file",
         (rc, any("CANNOT RUN" in x and "absent.jsonl" in x for x in got)), (2, True))
    rc, got = drive(log("bad.jsonl", [world1[0], "{not json", world1[-1]]))
    case("T10 --overlap-verdict: a line that is not JSON is rc 2, CANNOT RUN naming line 2",
         (rc, any("CANNOT RUN" in x and "line 2" in x for x in got)), (2, True))
    three = [dict(x, runs={**x["runs"], "103": l_nojob}) if i == 1 else x for i, x in enumerate(world1)]
    rc, got = drive(log("three.jsonl", three))
    case("T10 --overlap-verdict: a log naming three runs is rc 2, CANNOT RUN naming line 2",
         (rc, any("CANNOT RUN" in x and "line 2" in x and "103" in x for x in got)), (2, True))
    rc, got = drive(log("one.jsonl", [{"at": T0, "runs": {"101": early()}}]))
    case("T10 --overlap-verdict: a log naming one run is rc 2, CANNOT RUN", (rc, any("CANNOT RUN" in x for x in got)),
         (2, True))
    # round-1 fold R1-M1: a view without a string status or a jobs list is not evidence (never NOJOB)
    def broken(i, run_id, view):
        return [dict(x, runs={**x["runs"], run_id: view}) if n == i else x for n, x in enumerate(world1)]
    for label, i, rid, view in (("LATE's sample {}", 1, "102", {}),
                                ("LATE's sample with no jobs", 1, "102", {"status": "queued", "attempt": 1}),
                                ("EARLY's sample {}", 2, "101", {}),
                                ("a sample whose status is not a string", 1, "102", {"status": None, "jobs": []}),
                                ("a sample whose jobs list holds a non-object", 1, "102", {"status": "queued",
                                                                                            "jobs": [1]}),
                                ("the final line's LATE with no jobs", len(world1) - 1, "102",
                                 {k: x for k, x in late().items() if k != "jobs"})):
        rc, got = drive(log("m1.jsonl", broken(i, rid, view)))
        case(f"T10 r1 M1: {label} is rc 2, CANNOT RUN naming line {i + 1} and run {rid}",
             (rc, got[:1] != ["HELD"], any("CANNOT RUN" in x and f"line {i + 1} " in x and rid in x for x in got)),
             (2, True, True))
    for label, i, rid, view in (("a LATE job {} (no string status)", 1, "102", {"status": "queued", "jobs": [{}]}),
                                ("a LATE job whose status is \"bogus\"", 1, "102",
                                 {"status": "queued", "jobs": [job(T0 + 101, None, "bogus")]}),
                                ("an EARLY job whose status is \"bogus\"", 2, "101",
                                 {"status": "in_progress", "jobs": [job(T0 + 10, None, "in_progress"),
                                                                    job(T0 + 1, None, "bogus")]})):
        rc, got = drive(log("m2.jsonl", broken(i, rid, view)))
        case(f"T10 r2 M2: {label} is rc 2, CANNOT RUN naming line {i + 1} and run {rid}",
             (rc, any("CANNOT RUN" in x and f"line {i + 1} " in x and rid in x for x in got)), (2, True))
    timeout = [{"at": T0 + 50, "runs": {"101": e_live, "102": l_nojob}},
               {"at": T0 + 7250, "runs": {"101": early(), "102": {**late(), "status": "in_progress"}}}]
    rc, got = drive(log("timeout.jsonl", timeout))
    case("T10 r1 H1: a log whose last line has LATE still in_progress (listed jobs done) after a NOJOB sample prints "
         "INCONCLUSIVE, rc 0", (rc, got[:1]), (0, ["INCONCLUSIVE"]))
    r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--overlap-verdict", log("row1b.jsonl", world1)],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
    case("T10 --overlap-verdict: as a real process, row 1's log prints HELD on its first line and exits 0",
         (r.returncode, r.stdout.splitlines()[:1]), (0, ["HELD"]))
    shutil.rmtree(d, ignore_errors=True)


def _task11_cases(case, part: str = "all") -> None:
    """Task 11: push first, cancel after. Rows 1-12 of the plan, over real git fixtures (a local bare `origin`, so the
    own-run push names the queried repository and row 3's push is REALLY rejected) with an injected `gh`."""
    import shutil
    import tempfile

    T = Path(tempfile.mkdtemp())
    AT = 1796346000.0
    P = "pu" + "sh"
    push = "git " + P
    PENDING_FILE = "ci-pending-cancels.json"                         # the plan's name, written out (not the constant)

    def g(cwd, *a, check=True):
        r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a],
                           cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
        if check and r.returncode:
            raise RuntimeError(f"fixture: git {' '.join(a)}: {r.stderr.strip()}")
        return r if not check else r.stdout.strip()

    def stamp(t):
        return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def row(rid, branch, status="in_progress", sha="c" * 40):
        return {"databaseId": rid, "workflowName": "CI", "event": "pull_request", "headBranch": branch,
                "headSha": sha, "status": status, "conclusion": "", "createdAt": stamp(AT - 1000)}

    def safe(f, *a, **k):
        try:
            return f(*a, **k)
        except Exception as exc:                                    # noqa: BLE001 - a case reports any raise
            return ("raised", type(exc).__name__, str(exc))

    origin, w, w3 = T / "origin.git", T / "w", T / "w3"
    g(T, "init", "-q", "--bare", "-b", "master", str(origin))
    g(T, "init", "-q", "-b", "master", str(w))
    (w / "a.txt").write_text("one\n")
    g(w, "add", "a.txt")
    g(w, "commit", "-q", "-m", "A")
    for b in ("feat", "zzz"):
        g(w, "checkout", "-q", "-b", b, "master")
        (w / f"{b}.txt").write_text(b + "\n")
        g(w, "add", f"{b}.txt")
        g(w, "commit", "-q", "-m", b)
    g(w, "remote", "add", "origin", str(origin))
    g(w, P, "-q", "origin", "master", "feat", "zzz")
    g(w, "fetch", "-q", "origin")
    g(w, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/master")
    g(w, "checkout", "-q", "feat")
    g(T, "clone", "-q", str(origin), str(w3))
    ci = T / "ci.yml"
    ci.write_text("name: CI\non:\n  pull_request:\n    branches: [master]\njobs:\n  t:\n    runs-on: ubuntu-latest\n")
    # each pull request's head is the sha its runs carry (row's default); a row sets another head where it needs one
    state = {"runs": [], "cancel_rc": 0, "cancel_raise": False, "seen": [], "heads": {"feat": "c" * 40, "zzz": "e" * 40}}

    def prs_now():
        return [{"number": 5, "headRefName": "feat", "headRefOid": state["heads"]["feat"], "baseRefName": "master"},
                {"number": 9, "headRefName": "zzz", "headRefOid": state["heads"]["zzz"], "baseRefName": "master"}]
    calls = []

    def frun(argv):
        calls.append(list(argv))
        if argv[:1] == ["git"]:
            r = subprocess.run(argv, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
            return r.returncode, r.stdout, r.stderr
        if argv[:3] == ["gh", "run", "cancel"]:
            state["seen"].append(pend_bytes())                     # r1 fold (R1-M2): the file while the cancel runs
            if state["cancel_raise"]:
                raise CannotRun(f"the 15s deadline passed before {argv[:3]}")
            rc = state["cancel_rc"]
            return rc, "", (f"cannot cancel a workflow run that is completed (run {argv[3]})" if rc else "")
        if argv[:3] == ["gh", "pr", "list"]:
            return 0, json.dumps(prs_now()), ""
        k = argv[argv.index("--status") + 1] if "--status" in argv else None
        return 0, json.dumps([r for r in state["runs"] if k is None or r["status"] == k]), ""

    common = Path(g(w, "rev-parse", "--path-format=absolute", "--git-common-dir")) / "concurrency"

    def fresh():
        shutil.rmtree(common, ignore_errors=True)
        common.mkdir(parents=True)
        (common / RESERVATIONS).write_text("[]")

    def pending():
        try:
            return json.loads((common / PENDING_FILE).read_text())
        except FileNotFoundError:
            return []
        except (OSError, ValueError) as exc:
            return ("unreadable", str(exc))

    def H(cmd, tuid, event="PreToolUse", cwd=None):
        return json.dumps({"session_id": "s", "hook_event_name": event, "tool_name": "Bash",
                           "cwd": str(w) if cwd is None else cwd, "tool_use_id": tuid, "tool_input": {"command": cmd}})

    def hk(cmd, tuid, limit=1, now=AT):
        return safe(hook, H(cmd, tuid), run_of=lambda c: frun, now=now, limit=limit, ci_yml=ci, home=str(w))

    def post(cmd, tuid, now=AT + 5, event="PostToolUse", cwd=None):
        f = globals().get("post_hook")
        if f is None:
            return ("raised", "NameError", "post_hook is not defined")
        return safe(f, H(cmd, tuid, event, cwd), run_of=lambda c: frun, now=now, home=str(w))

    def context(out):
        """The post hook's additionalContext lines, or what was wrong with its output."""
        if out == "":
            return []
        if not isinstance(out, str):
            return out
        try:
            return json.loads(out)["hookSpecificOutput"]["additionalContext"].splitlines()
        except (ValueError, KeyError, TypeError, AttributeError):
            return ("unparsed", out)

    def cancels():
        return [c for c in calls if c[:3] == ["gh", "run", "cancel"]]

    def commit(where, name):
        (where / f"{name}.txt").write_text(name + "\n")
        g(where, "add", f"{name}.txt")
        g(where, "commit", "-q", "-m", name)
        return g(where, "rev-parse", "HEAD")

    def land():
        return g(w, P, "-q", "origin", "feat", check=False).returncode

    def pend_bytes():
        f = common / PENDING_FILE
        return f.read_bytes() if f.exists() else None

    cmd = f"{push} origin feat"
    saved_repo = os.environ.pop("GH_REPO", None)
    try:
        # row 1: an admitted push with its own run in flight records the run and the pushed sha
        state.update(runs=[row(90, "feat")], cancel_rc=0)
        fresh()
        sha1 = commit(w, "r1")
        out1 = hk(cmd, "t1")
        case("T11 row 1: an admitted push to a pull request with its own run in flight writes ONE pending-cancel "
             "record: that tool_use_id, the branch, the pushed sha, origin, the run's id, the time",
             (out1 if not isinstance(out1, str) else "", pending()),
             ("", [{"tool_use_id": "t1", "branch": "feat", "sha": sha1, "remote": "origin", "run_ids": [90],
                    "at": AT}]))

        # row 2: the push landed, so the post hook cancels the recorded run once and deletes the record
        landed = land()
        del calls[:]
        out2 = post(cmd, "t1")
        lines2 = context(out2)
        case("T11 row 2: the push landed (origin's feat is the recorded sha): gh run cancel 90 ran ONCE, the record "
             "is gone, and the line names run 90",
             (landed, cancels(), pending(), isinstance(lines2, list) and any("run 90" in x for x in lines2)),
             (0, [["gh", "run", "cancel", "90"]], [], True))

        # row 3: a REAL push rejected as non-fast-forward: origin's head is not the recorded sha, nothing is cancelled
        g(w3, "fetch", "-q", "origin")
        g(w3, "checkout", "-q", "-B", "feat", "origin/feat")
        commit(w3, "r3-elsewhere")
        g(w3, P, "-q", "origin", "feat")                              # origin's feat moves past w's
        fresh()
        sha3 = commit(w, "r3")
        hk(cmd, "t3")
        recorded3 = [r.get("sha") for r in pending() if isinstance(r, dict)]
        rejected = g(w, P, "origin", "feat", check=False)
        del calls[:]
        out3 = post(cmd, "t3", event="PostToolUseFailure")
        lines3 = context(out3)
        try:
            event3 = json.loads(out3)["hookSpecificOutput"]["hookEventName"]
        except (ValueError, KeyError, TypeError):
            event3 = None
        case("T11 row 3: a push really rejected as non-fast-forward: the record named its sha, no cancel argv, the "
             "record is gone",
             (recorded3, rejected.returncode != 0 and "rejected" in rejected.stderr, cancels(), pending(),
              isinstance(out3, str)),
             ([sha3], True, [], [], True))
        case("T11 row 30 (r2 fold R2-L4): row 3's PostToolUseFailure payload through post_hook answers as "
             "PostToolUseFailure and says the push did not land",
             (event3, isinstance(lines3, list) and any("did not land" in x for x in lines3)),
             ("PostToolUseFailure", True))
        g(w, "fetch", "-q", "origin")
        g(w, "reset", "-q", "--hard", "origin/feat")                 # w follows origin again

        # row 4: ls-remote cannot answer (the remote removed): no cancel, a NOT RUN line naming the run left
        fresh()
        commit(w, "r4")
        hk(cmd, "t4")
        land()
        moved = T / "origin-away.git"
        os.rename(origin, moved)
        del calls[:]
        try:
            out4 = post(cmd, "t4")
        finally:
            os.rename(moved, origin)
        lines4 = context(out4)
        case("T11 row 4: git ls-remote cannot answer (origin removed): no cancel argv, one line saying the cancel was "
             "NOT RUN and naming run 90, the record is gone",
             (cancels(), isinstance(lines4, list) and any("NOT RUN" in x and "90" in x for x in lines4), pending()),
             ([], True, []))

        # row 5: a different Bash call's post hook: the record is untouched and nothing is cancelled
        fresh()
        commit(w, "r5")
        hk(cmd, "t5")
        land()
        before5 = pend_bytes()
        del calls[:]
        post(cmd, "t5-other")
        case("T11 row 5: another tool_use_id's post hook (the push landed): the record file is byte-identical and "
             "nothing is cancelled; the record exists (control)",
             (before5 is not None and before5 == pend_bytes(), cancels(),
              [r.get("tool_use_id") for r in pending() if isinstance(r, dict)]),
             (True, [], ["t5"]))

        # row 6: the cancel finds the run already finished: exit 0, one line naming the run, the record is gone
        fresh()
        commit(w, "r6")
        hk(cmd, "t6")
        land()
        state["cancel_rc"] = 1
        del calls[:]
        lines6 = context(post(cmd, "t6"))
        tried6, left6 = cancels(), pending()
        fresh()
        commit(w, "r6b")
        hk(cmd, "t6b")
        land()
        saved_dir = os.environ.get("CLAUDE_PROJECT_DIR")
        os.environ["CLAUDE_PROJECT_DIR"] = str(w)
        try:
            printed = []
            rc6 = safe(main, ["--post-hook"], run=frun, stdin_text=H(cmd, "t6b", "PostToolUse"), now=AT + 5,
                       out=printed.append)
        finally:
            if saved_dir is None:
                os.environ.pop("CLAUDE_PROJECT_DIR", None)
            else:
                os.environ["CLAUDE_PROJECT_DIR"] = saved_dir
        state["cancel_rc"] = 0
        case("T11 row 6: gh run cancel exits non-zero (the run finished): the cancel was tried, ONE line naming run "
             "90, the record is gone; through main --post-hook the exit is 0, a line is printed and that record is "
             "gone too",
             (tried6, isinstance(lines6, list) and len(lines6) == 1 and "run 90" in lines6[0], left6, rc6,
              len(printed), pending()),
             ([["gh", "run", "cancel", "90"]], True, [], 0, 1, []))

        # row 7: a push with nothing to replace writes no record
        state["runs"] = []
        fresh()
        commit(w, "r7")
        out7 = hk(cmd, "t7")
        case("T11 row 7: an admitted push with no run of its own in flight (replaces empty) writes no record",
             (out7 if not isinstance(out7, str) else "", pending()), ("", []))
        land()
        state["runs"] = [row(90, "feat")]

        # row 8: a stale record (now = at + 600) is deleted unread; at + 599 it is still read (control)
        got8 = []
        for age in (600, 599):
            fresh()
            commit(w, f"r8-{age}")
            hk(cmd, "t8")
            land()
            del calls[:]
            post(cmd, "t8", now=AT + age)
            got8.append((age, cancels(), pending()))
        case("T11 row 8: a record 600 s old is deleted and nothing is cancelled; 599 s old it is read and run 90 is "
             "cancelled (control)", got8,
             [(600, [], []), (599, [["gh", "run", "cancel", "90"]], [])])

        # row 9: another pull request's run is also in flight: only the recorded run is cancelled
        state["runs"] = [row(90, "feat"), row(80, "zzz")]
        fresh()
        commit(w, "r9")
        hk(cmd, "t9", limit=3)
        ids9 = [r.get("run_ids") for r in pending() if isinstance(r, dict)]
        land()
        del calls[:]
        post(cmd, "t9")
        case("T11 row 9: with PR #9's run 80 also in flight, the record names run 90 only and only run 90 is cancelled",
             (ids9, cancels()), ([[90]], [["gh", "run", "cancel", "90"]]))
        state["runs"] = [row(90, "feat")]

        # row 12: two identical commands (same text, cwd, branch, remote), two records; only t1's is read
        fresh()
        commit(w, "r12")
        hk(cmd, "t1", limit=5)
        hk(cmd, "t2", limit=5)
        two = pending()
        t2_before = [json.dumps(r, sort_keys=True) for r in two if isinstance(r, dict) and r.get("tool_use_id") == "t2"]
        land()
        del calls[:]
        post(cmd, "t1")
        t2_after = [json.dumps(r, sort_keys=True) for r in pending() if isinstance(r, dict)]
        case("T11 row 12: two records from the SAME command text, cwd, branch and remote (t1, t2); the post hook for "
             "t1 reads and deletes t1's only, cancelling once; t2's record is byte-identical",
             ([r.get("tool_use_id") for r in two if isinstance(r, dict)], len(t2_before), t2_after == t2_before,
              cancels()),
             (["t1", "t2"], 1, True, [["gh", "run", "cancel", "90"]]))

        # row 13 (r1 fold R1-B1): the remote ALREADY has the pushed sha and run 77 is FOR that sha. The push is up to
        # date, starts nothing, so run 77 is not a replacement: no record, and the real push's post hook cancels
        # nothing. Run 78 is the PREVIOUS head's run (another headSha) and is the control: it is still recorded.
        tip13 = g(w, "rev-parse", "HEAD")
        prev13 = g(w, "rev-parse", "HEAD~1")
        state["runs"] = [row(77, "feat", sha=tip13)]
        state["heads"]["feat"] = tip13
        fresh()
        hk(cmd, "t13")
        rec13 = pending()
        real13 = g(w, P, "origin", "feat", check=False)
        del calls[:]
        post(cmd, "t13")
        state["runs"] = [row(78, "feat", sha=tip13)]
        fresh()
        commit(w, "r13-control")
        hk(cmd, "t13c")
        ctl13 = [r.get("run_ids") for r in pending() if isinstance(r, dict)]
        land()
        state["heads"]["feat"] = "c" * 40
        case("T11 row 13: an up-to-date push (origin's feat already is the pushed sha, run 77 is for that sha) writes "
             "no record and cancels nothing; the next push's run of the head it replaces (78) is recorded (control)",
             (rec13, real13.returncode, "up-to-date" in (real13.stdout + real13.stderr), cancels(), ctl13,
              prev13 != tip13),
             ([], 0, True, [], [[78]], True))

        # row 14 (r1 fold R1-B1, Codex): a dry-run push changes nothing on the remote: no record, for -n and --dry-run
        state["runs"] = [row(90, "feat")]
        got14 = []
        for flag in ("--dry-run", "-n"):
            fresh()
            commit(w, "r14" + flag)
            hk(f"{push} {flag} origin feat", "t14")
            got14.append((flag, pending()))
            land()
        case("T11 row 14: a dry-run (--dry-run, -n) with its run in flight writes no record",
             got14, [("--dry-run", []), ("-n", [])])

        # row 15 (r1 fold R1-H1): a spelling WITHOUT the word push (pu''sh: the shell joins pu and sh) is a push the pre
        # hook READS and records, so every post registration must reach it: no `if` on either entry filters it out, and
        # its record is consumed. (pu$'\x73'h is no example: the pre hook cannot read $'...' and records nothing.)
        import fnmatch
        spell = "git pu''sh origin feat"
        state["runs"] = [row(90, "feat")]
        fresh()
        commit(w, "r15")
        hk(spell, "t15")
        rec15 = [r.get("run_ids") for r in pending() if isinstance(r, dict)]
        land()
        del calls[:]
        post(spell, "t15")
        live = json.loads((ROOT / ".claude" / "settings.json").read_text())
        regs = [h.get("if") for ev in ("PostToolUse", "PostToolUseFailure") for grp in live["hooks"].get(ev, [])
                if grp.get("matcher") == "Bash" for h in grp["hooks"] if "ci-capacity-post.sh" in h.get("command", "")]
        missed = [f for f in regs if f is not None and not (f.startswith("Bash(") and f.endswith(")")
                                                            and fnmatch.fnmatchcase(spell, f[5:-1]))]
        case("T11 row 15: a push spelled without the word push (git pu''sh) is recorded, NO post registration's "
             "`if` filters it out, and its post hook cancels run 90 and consumes the record",
             (rec15, len(regs), missed, cancels(), pending()), ([[90]], 2, [], [["gh", "run", "cancel", "90"]], []))

        # row 16 (r1 fold R1-M3): PostToolUse (the call SUCCEEDED) but origin does not have the sha yet (a backgrounded
        # push still running): the outcome is UNKNOWN, never "did not land"; nothing cancelled, the run is named.
        fresh()
        commit(w, "r16")
        hk(cmd, "t16")
        del calls[:]
        lines16 = context(post(cmd, "t16", event="PostToolUse"))
        case("T11 row 16: a PostToolUse whose push has not reached origin (backgrounded): ONE line saying the outcome "
             "is unknown and run 90 was NOT cancelled (never 'did not land'); no cancel; the record is gone",
             (isinstance(lines16, list) and len(lines16) == 1 and "unknown" in lines16[0]
              and "NOT cancelled" in lines16[0] and "90" in lines16[0] and "did not land" not in lines16[0],
              cancels(), pending()), (True, [], []))
        land()

        # row 17 (r1 fold R1-M2): the cancel itself RAISES (the deadline passed): the line names run 90 and says to
        # cancel it by hand; the record is gone (its outcome is known: not cancelled)
        fresh()
        commit(w, "r17")
        hk(cmd, "t17")
        land()
        state["cancel_raise"] = True
        try:
            lines17 = context(post(cmd, "t17"))
        finally:
            state["cancel_raise"] = False
        case("T11 row 17: gh run cancel RAISES (deadline): a line names run 90 and 'gh run cancel 90' to run by hand; "
             "the record is gone",
             (isinstance(lines17, list) and any("90" in x and "gh run cancel 90" in x for x in lines17), pending()),
             (True, []))

        # row 18 (r1 fold R1-M2): the record is removed only AFTER the cancel's outcome is known: while gh run cancel
        # runs, the file still holds it; afterwards it is gone
        fresh()
        commit(w, "r18")
        hk(cmd, "t18")
        land()
        state["seen"] = []
        post(cmd, "t18")
        during = [b is not None and b"t18" in b for b in state["seen"]]
        case("T11 row 18: while gh run cancel 90 runs the record is still in the file; after the post hook it is gone",
             (during, pending()), ([True], []))

        # row 20 (r1 fold R1-L1): a malformed record is dropped with a line and never wedges either hook
        other = {"tool_use_id": "t-o", "branch": "zzz", "sha": "f" * 40, "remote": "origin", "run_ids": [80], "at": AT}
        fresh()
        (common / PENDING_FILE).write_text(json.dumps([{"tool_use_id": "x"}, other]))
        lines20 = context(post(cmd, "t20"))
        left20 = pending()
        fresh()
        (common / PENDING_FILE).write_text("{not json")
        commit(w, "r20")
        out20 = hk(cmd, "t20b")
        ids20 = [(r.get("tool_use_id"), r.get("run_ids")) for r in pending() if isinstance(r, dict)]
        land()
        case("T11 row 20: a malformed record is dropped with a line naming it, the well-formed one stays; an "
             "unparseable file is dropped and the next push still writes its record",
             (isinstance(lines20, list) and any("malformed" in x for x in lines20), left20,
              "NOT written" in str(out20), ids20),
             (True, [other], False, [("t20b", [90])]))

        # row 21 (r1 fold R1-L2): a working directory that does not exist, or a stdin that is not the hook's JSON, is
        # NOT RUN (never silence)
        lines21 = context(post(cmd, "t21", cwd=str(T / "gone")))
        printed21 = []
        rc21 = safe(main, ["--post-hook"], run=frun, stdin_text="", now=AT + 5, out=printed21.append)
        case("T11 row 21: a missing cwd prints a NOT RUN line; an empty (unreadable) stdin through main prints a NOT "
             "RUN systemMessage and exits 0",
             (isinstance(lines21, list) and any("NOT RUN" in x for x in lines21), rc21,
              any("NOT RUN" in x and "systemMessage" in x for x in printed21)), (True, 0, True))

        # row 22 (r1 fold R1-L3): THIS call's record is stale (700 s): dropped with a line naming run 90, no cancel
        fresh()
        commit(w, "r22")
        hk(cmd, "t22")
        land()
        del calls[:]
        lines22 = context(post(cmd, "t22", now=AT + 700))
        case("T11 row 22: this call's record is 700 s old: a line names run 90 as dropped unread; no cancel; gone",
             (isinstance(lines22, list) and any("90" in x and "dropped" in x for x in lines22), cancels(), pending()),
             (True, [], []))

        # row 23 (r1 fold R1-L4): the pushed head commit's message carries a skip-CI marker, so the push starts no run
        # to replace run 90: no record, and a line says why
        got23 = []
        for marker in ("[skip ci]", "[ci skip]"):
            fresh()
            (w / "r23.txt").write_text(marker + "\n")
            g(w, "add", "r23.txt")
            g(w, "commit", "-q", "-m", f"r23 {marker}")
            out23 = hk(cmd, "t23")
            got23.append((marker, pending(), "skip" in str(out23).lower()))
            land()
        case("T11 row 23: a head commit whose message carries [skip ci] / [ci skip] writes no record, and says so",
             got23, [("[skip ci]", [], True), ("[ci skip]", [], True)])

        # row 25 (Phase 6, docs/reviews/architecture-review-2026-12-06-ci-capacity-post-hook.md "R3-M2"): the cancel set
        # is Start.replaces minus the runs of the pushed sha. A run of an OLDER head of feat (91, sha f...) is
        # superseded as much as the current head's (90) is: both are recorded and both cancelled. A run whose sha IS
        # the pushed sha (92) is never recorded (R1-B1 stays).
        fresh()
        commit(w, "r25")
        tip25 = g(w, "rev-parse", "HEAD")
        state["runs"] = [row(90, "feat"), row(91, "feat", sha="f" * 40), row(92, "feat", sha=tip25)]
        hk(cmd, "t25", limit=4)
        ids25 = [r.get("run_ids") for r in pending() if isinstance(r, dict)]
        land()
        del calls[:]
        post(cmd, "t25")
        case("T11 row 25: runs 90 (the current head), 91 (an older head of feat) and 92 (the pushed sha) in flight: the "
             "record names 90 and 91, both are cancelled, and 92 is neither recorded nor cancelled",
             (ids25, cancels()),
             ([[90, 91]], [["gh", "run", "cancel", "90"], ["gh", "run", "cancel", "91"]]))
        state["runs"] = [row(90, "feat")]

        # row 26 (r2 fold R2-M1, probe P10): GitHub's skip-checks trailer, both documented spellings, starts no run
        got26 = []
        for trailer in ("skip-checks: true", "skip-checks:true"):
            fresh()
            (w / "r26.txt").write_text(trailer + "\n")
            g(w, "add", "r26.txt")
            g(w, "commit", "-q", "-m", f"r26\n\n{trailer}")
            out26 = hk(cmd, "t26")
            got26.append((trailer, pending(), "skip" in str(out26).lower()))
            land()
        case("T11 row 26: a head commit ending in GitHub's skip-checks trailer (skip-checks: true, skip-checks:true) "
             "writes no record, and says so",
             got26, [("skip-checks: true", [], True), ("skip-checks:true", [], True)])

        # row 27 (r2 fold R2-L4): a skip marker in another case ([Skip CI]) is still a skip marker
        fresh()
        (w / "r27.txt").write_text("27\n")
        g(w, "add", "r27.txt")
        g(w, "commit", "-q", "-m", "r27 [Skip CI]")
        hk(cmd, "t27")
        rec27 = pending()
        land()
        case("T11 row 27: a head commit whose subject carries [Skip CI] (mixed case) writes no record", rec27, [])

        # row 28 (r2 fold R2-L4): a head commit message git cannot read records nothing, with a line; a readable one
        # without a marker records (control)
        s28 = Start("push", "feat", "a" * 40, True, frozenset({90}))
        runs28 = [WorkflowRun(90, "CI", "pull_request", "feat", "c" * 40, "in_progress", "", 0.0)]
        got28 = [safe(_pending_records, [s28], "t28", AT, runs28, skip_ci=lambda sha, v=v: v)
                 for v in (None, False)]
        case("T11 row 28: skip_ci answers None (the message could not be read): no record and a line saying so; "
             "False: one record naming run 90 (control)",
             [(len(x[0]), any("could not be read" in ln for ln in x[1])) if isinstance(x, tuple) and len(x) == 2
              else x for x in got28], [(0, True), (1, False)])

        # row 29 (r2 fold R2-L4): the lockless fast path answers True for ANOTHER call's expired record (it must be
        # reaped with its line); 599 s old it answers False (control)
        fresh()
        other29 = {"tool_use_id": "t-o", "branch": "zzz", "sha": "f" * 40, "remote": "origin", "run_ids": [80],
                   "at": AT}
        (common / PENDING_FILE).write_text(json.dumps([other29]))
        case("T11 row 29: _needs_post for call t29 over another call's record: True at 600 s old, False at 599 s",
             (safe(_needs_post, common / PENDING_FILE, "t29", AT + 600),
              safe(_needs_post, common / PENDING_FILE, "t29", AT + 599)), (True, False))

        # row 31 (r2 fold R2-M2; Phase 6 item 5): the last record consumed DELETES the file, and the wrapper, handed
        # the common directory by the launcher, starts no Python while no pending file exists there (a stub python3 on
        # PATH says whether it ran); with the file present it does (control). With NO argument, or a RELATIVE one, it
        # cannot rule a record out, so python3 starts. Through the REAL launcher, under an ambient GIT_DIR and
        # GIT_COMMON_DIR naming another repository, a record in home is still read and consumed (Phase 6, the R3 bug).
        # The wrapper's own mutants are killed HERE (Phase 6, the coordinator's answer B): `check-plan-code.py
        # --mutate .` runs `python3 <file> --self-test` against a manifest's `.py` file, so no manifest row can edit a
        # `.sh` file. As `check-run-hook.py` does for the launcher, each mutant is a text edit to a COPY of the
        # wrapper; the copy runs the leg the mutant names, and a mutant whose leg stays green, or whose anchor is not
        # found exactly once, is its own red case (backlog #856).
        fresh()
        commit(w, "r31")
        hk(cmd, "t31")
        land()
        post(cmd, "t31")
        file31 = pend_bytes()
        stub = T / "stub31"
        stub.mkdir(exist_ok=True)
        marker = T / "python-ran"
        (stub / "python3").write_text(f"#!/bin/sh\ncat >/dev/null\ntouch '{marker}'\nexit 0\n")
        (stub / "python3").chmod(0o755)
        env31 = dict(os.environ, PATH=f"{stub}{os.pathsep}{os.environ.get('PATH', '')}", CLAUDE_PROJECT_DIR=str(w))
        hook31 = ROOT / ".claude" / "hooks" / "ci-capacity-post.sh"
        home31 = str(common.parent)                                   # the directory the launcher hands down

        def wrap31(*args, hook=hook31, env=None):
            if marker.exists():
                marker.unlink()
            r = subprocess.run(["bash", str(hook), *args], input=H(cmd, "t31w", "PostToolUse"), env=env or env31,
                               capture_output=True, text=True, timeout=30)
            return r.returncode, r.stdout, marker.exists()
        # the ambient leg: home's pending file is present, and GIT_DIR / GIT_COMMON_DIR name w3, another repository
        env31a = dict(env31, GIT_DIR=str(w3 / ".git"), GIT_COMMON_DIR=str(w3 / ".git"))

        def legs31(hook):
            fresh()
            absent = wrap31(home31, hook=hook)
            (common / PENDING_FILE).write_text(json.dumps([other29]))
            present = wrap31(home31, hook=hook)
            ambient = wrap31(home31, hook=hook, env=env31a)
            fresh()
            return {"absent": absent, "present": present, "ambient": ambient, "noarg": wrap31(hook=hook),
                    "relative": wrap31(os.path.relpath(home31, str(T)), hook=hook)}
        absent31 = wrap31(home31)                       # straight after the consuming post hook: no file at all
        real31 = legs31(hook31)
        want31 = {"absent": (0, "", False), "present": (0, "", True), "ambient": (0, "", True),
                  "noarg": (0, "", True), "relative": (0, "", True)}
        line31 = 'case ${1:-} in /*) [ -e "$1/concurrency/ci-pending-cancels.json" ] || exit 0;; esac\n'
        mutants31 = [   # (name, replacement for the wrapper's one test, the leg that must go red)
            ("the test inverted", line31.replace("[ -e", "[ ! -e"), "absent"),
            ("the test removed", "", "absent"),
            ("the argument ignored in favour of a git call",
             'common=$(git -C "${CLAUDE_PROJECT_DIR:-$REPO_ROOT}" rev-parse --path-format=absolute --git-common-dir '
             '2>/dev/null) && [ -n "$common" ] && [ ! -e "$common/concurrency/ci-pending-cancels.json" ] && exit 0\n',
             "ambient"),
        ]
        killed31 = []
        wrapper31 = hook31.read_text() if hook31.exists() else ""
        mhook = T / "m31" / ".claude" / "hooks" / "ci-capacity-post.sh"
        mhook.parent.mkdir(parents=True, exist_ok=True)
        for mname, mline, mleg in mutants31:
            if wrapper31.count(line31) != 1:
                killed31.append((mname, "UNBOUND (the test is not found exactly once)"))
                continue
            mhook.write_text(wrapper31.replace(line31, mline))
            got = legs31(mhook)[mleg]
            killed31.append((mname, f"killed in {mleg}: {got}" if got != want31[mleg] else f"SURVIVED in {mleg}"))
        # the launcher leg: home `w` holds the wrapper (this checkout's text) and reaches the real script through a
        # scripts symlink; a stub gh records the cancel; GIT_DIR and GIT_COMMON_DIR name w3, another repository
        (w / ".claude" / "hooks").mkdir(parents=True, exist_ok=True)
        (w / ".claude" / "hooks" / "ci-capacity-post.sh").write_text(hook31.read_text() if hook31.exists() else "")
        (w / "scripts").symlink_to(ROOT / "scripts")
        ghstub = T / "ghstub31"
        ghstub.mkdir(exist_ok=True)
        ghlog = T / "gh31.log"
        (ghstub / "gh").write_text(f"#!/bin/sh\nprintf '%s\\n' \"$*\" >> '{ghlog}'\nexit 0\n")
        (ghstub / "gh").chmod(0o755)
        try:
            fresh()
            commit(w, "r31g")
            hk(cmd, "t31g", now=time.time())       # the real post hook reads the real clock
            land()
            envg = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            envg.update(PATH=f"{ghstub}{os.pathsep}{os.environ.get('PATH', '')}", CLAUDE_PROJECT_DIR=str(w),
                        GIT_DIR=str(w3 / ".git"), GIT_COMMON_DIR=str(w3 / ".git"))
            rg = subprocess.run(["bash", str(ROOT / ".claude" / "hooks" / "run-hook.sh"), "ci-capacity-post.sh"],
                                input=H(cmd, "t31g", "PostToolUse"), env=envg, cwd=str(w), capture_output=True,
                                text=True, timeout=60)
            launched31 = (rg.returncode, [r.get("tool_use_id") for r in (pending() or []) if isinstance(r, dict)],
                          ghlog.read_text() if ghlog.exists() else "")
        finally:
            shutil.rmtree(w / ".claude", ignore_errors=True)
            (w / "scripts").unlink()
        fresh()
        case("T11 row 31: the post hook that consumes the last record leaves NO pending file; the wrapper handed the "
             "common directory with no pending file there exits 0, prints nothing and starts no python3; with the file "
             "it starts python3 (control), and still does under an ambient GIT_DIR naming another repository; with no "
             "argument, or a relative one, it starts python3; through the "
             "launcher under an ambient GIT_DIR and GIT_COMMON_DIR naming another repository, home's record is "
             "consumed and run 90 cancelled",
             (file31, absent31, real31, launched31),
             (None, (0, "", False), want31, (0, [], "run cancel 90\n")))
        for mname, verdict31 in killed31:
            case(f"T11 row 31 mutant: {mname} — the wrapper copy goes red", verdict31.split(":")[0],
                 f"killed in {next(m[2] for m in mutants31 if m[0] == mname)}")

        # rows 32-33 (r2 fold R2-L2): a lock wait that fails AFTER a successful cancel, and one that fails BEFORE the
        # record is read, each say what is true
        g_ = globals()
        orig_locked = g_["_locked"]

        def failing_locked(which):
            n = [0]

            def lk(common_, body, **k):
                n[0] += 1
                if n[0] == which:
                    raise CannotRun(f"the lock {common_}/concurrency/lock was not taken within 10s (another "
                                    "ci-capacity call holds it)")
                return orig_locked(common_, body, **k)
            return lk
        fresh()
        commit(w, "r32")
        hk(cmd, "t32")
        land()
        del calls[:]
        g_["_locked"] = failing_locked(2)
        try:
            lines32 = context(post(cmd, "t32"))
        finally:
            g_["_locked"] = orig_locked
        tried32 = cancels()
        lines32b = context(post(cmd, "t32-later", now=AT + 700))
        case("T11 row 32: run 90 was cancelled, then the lock to remove its record was not taken: a line still says run "
             "90 was cancelled, a line says the record was not removed, none says it may be left in flight or that "
             "nothing was cancelled; when the record is later reaped its line does not say nothing was cancelled",
             (tried32, isinstance(lines32, list) and any("cancelled run 90" in x for x in lines32),
              isinstance(lines32, list) and any("not removed" in x for x in lines32),
              isinstance(lines32, list) and any("may be left in flight" in x or "nothing was cancelled" in x
                                                for x in lines32),
              isinstance(lines32b, list) and any("90" in x and "dropped" in x for x in lines32b),
              isinstance(lines32b, list) and any("nothing was cancelled" in x for x in lines32b)),
             ([["gh", "run", "cancel", "90"]], True, True, False, True, False))
        fresh()
        commit(w, "r33")
        hk(cmd, "t33")
        land()
        del calls[:]
        g_["_locked"] = failing_locked(1)
        try:
            lines33 = context(post(cmd, "t33"))
        finally:
            g_["_locked"] = orig_locked
        case("T11 row 33: the lock to READ this call's record is not taken (a pre hook holds it while it reads GitHub): "
             "no cancel; ONE line saying the record was NOT read, that it stays and is dropped unread at 600 s; the "
             "record is still in the file",
             (cancels(), isinstance(lines33, list) and len(lines33) == 1 and "NOT read" in lines33[0]
              and "600" in lines33[0], [r.get("tool_use_id") for r in pending() if isinstance(r, dict)]),
             ([], True, ["t33"]))
        fresh()

        # row 34 (r2 fold R2-L1): the post hook's lock wait is its own, shorter deadline: a lock held elsewhere gives
        # CannotRun after ~POST_LOCK_DEADLINE_S, not LOCK_DEADLINE_S (0.3 s here)
        d34 = T / "lk34"
        (d34 / "concurrency").mkdir(parents=True, exist_ok=True)
        fd34 = os.open(d34 / "concurrency" / "lock", os.O_RDWR | os.O_CREAT, 0o644)
        fcntl.flock(fd34, fcntl.LOCK_EX)
        t34 = time.monotonic()
        try:
            # sweep-red issue #721: held in THIS process, so a blocking acquire (the LOCK_NB mutant) never returns
            done34, got34 = _alarm_bounded(lambda: safe(_locked, str(d34), lambda dd: "taken", deadline=0.3), 10.0)
            got34 = got34 if done34 else ("unbounded wait", "_locked did not return within 10 s")
        finally:
            os.close(fd34)
        took34 = time.monotonic() - t34
        case("T11 row 34: _locked(deadline=0.3) over a lock held elsewhere raises CannotRun naming 0.3s within 3 s",
             (isinstance(got34, tuple) and got34[:2] == ("raised", "CannotRun") and "0.3s" in got34[2], took34 < 3),
             (True, True))

        # row 19 (r1 fold R1-M2; r2 fold R2-L1; Phase 6 item 6): the post hook's worst case, from what post_hook
        # ACTUALLY passes: Home.of's git timeouts and the lock deadlines are recorded on a real landed push, then summed
        # with the stdin wait, the post deadline and the LAUNCHER's term, OBSERVED below (each git call the ci route
        # makes may run to its alarm before the hook starts)
        home_t, lock_t = [], []
        orig_home_git = g_["_home_git"]

        def hg(top, *a, **k):
            home_t.append(k.get("timeout", g_.get("HOME_GIT_TIMEOUT_S", 10)))
            return orig_home_git(top, *a, **k)

        def lk19(common_, body, **k):
            lock_t.append(k.get("deadline") if k.get("deadline") is not None else LOCK_DEADLINE_S)
            return orig_locked(common_, body, **k)
        commit(w, "r19")
        hk(cmd, "t19")
        land()
        g_["_home_git"], g_["_locked"] = hg, lk19
        try:
            post(cmd, "t19")
        finally:
            g_["_home_git"], g_["_locked"] = orig_home_git, orig_locked
        import bounded_read
        settings19 = json.loads((ROOT / ".claude" / "settings.json").read_text())
        budget = [h.get("timeout") for ev in ("PostToolUse", "PostToolUseFailure")
                  for grp in settings19["hooks"].get(ev, []) for h in grp["hooks"]
                  if "ci-capacity-post.sh" in h.get("command", "")]
        # land-1208 Phase 6 (closes R2-CL-L2): the launcher's term is OBSERVED, never read off its text. The ci route is
        # run in each R19_LAYOUTS world (a --separate-git-dir project and, r4 fold R4-CL-L1, a submodule: 3 git calls
        # each) with a timer-reading fake git first on PATH, and each call is charged the seconds it READ (r4 fold
        # R4-CL-L2), held to its bound exactly by call_faults: a call armed above or below 5 s, or not armed at all,
        # fails this row whatever the launcher says. Bounds: row19_launcher_term's docstring.
        # r4 fold (the team lead's ruling): master's whole-file `git_clean -C` site count is asserted TOO, so this row
        # is master's check AND the observed one, never looser (row19_sites).
        launcher_t, counts19, faults19, sites19 = None, None, ["CANNOT RUN — the ci route was not observed"], None
        try:
            counts19, launcher_t, faults19, sites19 = row19_launcher_term(T / "r19-route",
                                                                 ROOT / ".claude" / "hooks" / "run-hook.sh")
        except Exception as exc:  # CANNOT RUN (no perl, no git, the module will not load): a failing row, named
            faults19 = [f"CANNOT RUN — {type(exc).__name__}: {exc}"]
        worst = (bounded_read.STDIN_WAIT + sum(home_t) + g_.get("POST_DEADLINE_S", INVOCATION_DEADLINE_S)
                 + sum(lock_t) + (launcher_t or 0))
        case("T11 row 19: stdin wait + Home.of's git timeouts + the post deadline + the lock waits post_hook used + the "
             "launcher's git calls OBSERVED on the ci route is at least 10 s under every post entry's timeout "
             "(three git calls, two lock waits and three launcher calls at 5 s were seen), and master's count of three "
             "git_clean sites holds",
             (budget, len(home_t), len(lock_t), counts19, launcher_t, faults19, sites19,
              [b is not None and launcher_t is not None and worst + 10 <= b for b in budget]),
             ([75, 75], 3, 2, {"separate": 3, "owner": 3}, 15, [], 3, [True, True]))
        # r4 fold: row 19's observation over the two launchers the Phase 6 rebuild let through, where master's row 19
        # refused them. Each is the REAL launcher with one INDEPENDENT literal replaced (an absent anchor is a red row).
        real19 = (ROOT / ".claude" / "hooks" / "run-hook.sh").read_text()
        for tag, (old, new), want19 in (
                ("clean2", ("clean_alarm_s=5\n", "clean_alarm_s=2\n"),
                 ({"separate": 3, "owner": 3}, 6, 6)),
                ("owner4", ("      main=$owner\n", '      main=$owner; : "$(git_clean -C "$owner" status)"\n'),
                 ({"separate": 3, "owner": 4}, 20, 0)),
                ("failclean", ('          echo "run-hook: WARNING $name — git could not list',
                               '          : "$(git_clean -C "$proj" status)"; echo "run-hook: WARNING $name — git could not list'),
                 ({"separate": 3, "owner": 3}, 15, 0, 4))):
            mut19 = T / f"r19-{tag}" / "run-hook.sh"
            mut19.parent.mkdir(parents=True, exist_ok=True)
            try:
                if real19.count(old) != 1:
                    raise ValueError(f"the anchor {old!r} occurs {real19.count(old)} times in run-hook.sh")
                mut19.write_text(real19.replace(old, new))
                c19, t19, f19, s19 = row19_launcher_term(T / f"r19-{tag}", mut19)
                got19 = (c19, t19, len(f19)) + ((s19,) if tag == "failclean" else ())
            except Exception as exc:  # CANNOT RUN is a red row, never a pass
                got19 = f"CANNOT RUN — {type(exc).__name__}: {exc}"
            case({"clean2": "T11 row 19 r4 fold R4-CL-L2: a launcher whose git_clean is armed 2 s is RED (each call "
                            "reads 2, not exactly 5: six faults) and is charged the 6 s it READ, never the bounds' 15",
                  "owner4": "T11 row 19 r4 fold R4-CL-L1: a launcher with a fourth git_clean only on the owner-success "
                            "(submodule) arm is counted (4) and charged 20 s, as master's site count refused it",
                  "failclean": "T11 row 19 r4 fold (master's count restored): a launcher with a fourth git_clean only on "
                               "the registry-FAILURE branch, which no ci-route world drives, is still seen: the observed "
                               "term passes it (3 calls, 15 s) and master's site count reads 4, not 3"}[tag],
                 got19, want19)
    finally:
        if saved_repo is not None:
            os.environ["GH_REPO"] = saved_repo

    # rows 10-11: the post hook is registered under PostToolUse AND PostToolUseFailure, on EVERY Bash call (r1 fold
    # R1-H1: no `if`, so a push spelled without the word push still reaches it)
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text())

    def entries(event, name):
        return [(h.get("if"), h.get("timeout")) for grp in settings["hooks"].get(event, [])
                if grp.get("matcher") == "Bash" for h in grp["hooks"]
                if h.get("command") == f'bash "${{CLAUDE_PROJECT_DIR:-.}}"/.claude/hooks/run-hook.sh {name}']
    case("T11 row 10: ONE PostToolUse Bash entry runs run-hook.sh ci-capacity-post.sh, with NO if",
         entries("PostToolUse", "ci-capacity-post.sh"), [(None, 75)])
    case("T11 row 11: the same wrapper is registered ONCE under PostToolUseFailure, with NO if, and the "
         "ci-capacity-fail.sh entry is kept",
         (entries("PostToolUseFailure", "ci-capacity-post.sh"), entries("PostToolUseFailure", "ci-capacity-fail.sh")),
         ([(None, 75)], [(None, 60)]))
    wrapper = ROOT / ".claude" / "hooks" / "ci-capacity-post.sh"
    case("T11 row 10: the wrapper exists and passes stdin to --post-hook",
         wrapper.exists() and "--post-hook" in wrapper.read_text(), True)

    # row 24 (r1 fold R1-M1): a stdin pipe held OPEN: --post-hook still finishes within the bound and prints NOT RUN
    t0 = time.monotonic()
    proc = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--post-hook"], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:                                                          # wait(), not communicate(): that CLOSES stdin
        proc.wait(timeout=10)
        secs, said = time.monotonic() - t0, proc.stdout.read().decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
        secs, said = None, "killed after 10 s"
    finally:
        for f in (proc.stdin, proc.stdout, proc.stderr):
            f.close()
    case("T11 row 24: --post-hook with stdin held open exits within 8 s and prints a NOT RUN systemMessage",
         (secs is not None and secs < 8, "NOT RUN" in said and "systemMessage" in said), (True, True))
    shutil.rmtree(T, ignore_errors=True)


def main(argv=None, run: Run = None, stdin_text: Optional[str] = None, now: Optional[float] = None,
         out=print) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--post-hook"]:
        # r1 fold (R1-M1): bounded in bytes AND time; an unreadable stdin is a NOT RUN line, never a hang or silence
        if stdin_text is None:
            data, why = bounded_read.read_stream(sys.stdin)
            stdin_text = None if data is None else data.decode("utf-8", "replace")
        answer = _post_not_run(why) if stdin_text is None else \
            post_hook(stdin_text, now=now, **({"run_of": lambda cwd: run} if run is not None else {}))
        if answer:
            out(answer)
        return 0                                                 # a Post hook never blocks (Task 11)
    if argv[:1] in (["--hook"], ["--fail-hook"]):
        try:
            text = sys.stdin.read() if stdin_text is None else stdin_text
        except Exception as exc:                                 # noqa: BLE001 - an unreadable stdin still answers
            text, why = None, _crash(exc)
        if argv[0] == "--fail-hook":
            if text is not None:
                fail_hook(text, now=now)
            return 0                                             # a PostToolUseFailure hook never blocks
        if text is None:
            answer = json.dumps(_answer_of("unknown", "CANNOT", False, [], why), ensure_ascii=False)
        else:
            answer = hook(text, now=now, **({"run_of": lambda cwd: run} if run is not None else {}))
        if answer:
            out(answer)
        return 0                                                 # a hook always exits 0 (plan Task 5 contract)
    if "--self-test" in argv:
        part = argv[argv.index("--part") + 1] if "--part" in argv[:-1] else None
        import suite_parts
        return _self_test(suite_stop.stop_arg(argv), part, None if part is None else suite_parts.child())
    if "--status" in argv:
        try:
            lines = status_lines(run if run is not None else deadline_run())
        except CannotRun as exc:
            out(f"ci-capacity --status: CANNOT RUN — {exc}. Treat the heavy-run count as NOT RUN.")
            return 2
        except Exception as exc:                                 # noqa: BLE001 - a crash is CANNOT RUN (plan)
            out(f"ci-capacity --status: CANNOT RUN — crashed with {type(exc).__name__}: "
                f"{' '.join(str(exc).split())[:200]}. Treat the heavy-run count as NOT RUN.")
            return 2
        for line in lines:
            out(line)
        return 0
    if argv[:1] == ["--overlap-verdict"]:
        if len(argv) != 2:
            out("usage: ci-capacity.py --overlap-verdict <log.jsonl>")
            return 1
        try:
            lines = overlap_report(argv[1])
        except CannotRun as exc:
            out(f"ci-capacity --overlap-verdict: CANNOT RUN — {exc}. Treat the probe's verdict as NOT RUN.")
            return 2
        for line in lines:
            out(line)
        return 0
    if argv and argv[0] in ("--ask", "--release", "--bind", "--repair"):
        return _command(argv, os.getcwd(), run if run is not None else deadline_run(),
                        time.time() if now is None else now, os.environ.get(OVERRIDE) == "1", out)
    print("usage: ci-capacity.py --status | --self-test | --hook | --fail-hook | --post-hook | --ask <kind> [--branch B] [--sha S] "
          "[--holder H] [--run-id N] | --release <id> | --bind <id> --branch B --sha S | --repair | "
          "--overlap-verdict <log.jsonl>", file=sys.stderr)
    return 1                                                     # a usage error is "failed" (1), never CANNOT RUN (2)


if __name__ == "__main__":
    sys.exit(main())
