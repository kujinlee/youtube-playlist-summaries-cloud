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

READING GITHUB. `gh` only, through an injected `Run`; the default kills its process group at the
INVOCATION_DEADLINE_S deadline. The heavy count's completeness rests on five self-certifying `--status`
queries (exactly `limit` rows is CANNOT RUN); `gh` unreachable, a non-zero exit, empty or malformed output, a
row missing a field, or an open-pull-request list that fills its limit is CANNOT RUN, never silence. No query
names GitHub's `mergeable` field.

    python3 scripts/ci-capacity.py --status     # the heavy runs in flight against the limit, and the light ones
    python3 scripts/ci-capacity.py --self-test  # 193 cases

EXIT CODES: 0 ok · 1 refused or failed · 2 CANNOT RUN.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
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
    empty `replaces`; the push exception is a later task's.)"""
    if not start.counts:
        return "ADMIT"
    heavy = heavy_in_flight(runs)
    return "REFUSE" if len(heavy) + len(reservations) >= limit else "ADMIT"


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


def deadline_run(seconds: float = INVOCATION_DEADLINE_S) -> Run:
    """The default `Run`: ONE monotonic deadline from now for every call it makes (P14). Each call is its own
    PROCESS GROUP, killed whole when the deadline passes (the pattern of `Budget` in check-stalled-work.py: a
    plain timeout kills the child and then waits on a pipe a grandchild still holds). A child that cannot start
    or outlives the deadline is CannotRun. Safe to call from several threads at once (`run_all`)."""
    end = time.monotonic() + seconds

    def run(argv: list) -> tuple:
        left = end - time.monotonic()
        if left <= 0:
            raise CannotRun(f"the {seconds:g}s deadline passed before {argv[:3]}")
        try:
            p = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                                 text=True, errors="surrogateescape", start_new_session=True)
        except OSError as exc:
            raise CannotRun(f"{argv[0]} failed to start: {exc}") from None
        try:
            out, err = p.communicate(timeout=left)
        except subprocess.TimeoutExpired:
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
            raise CannotRun(f"the {seconds:g}s deadline passed during {argv[:3]}") from None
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
# surrogate keeps its digits.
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


def _spells(text):
    """`gh`, or `git` with a later `push`, as WORDS of the text, lower-cased, `/`-paths by their last part."""
    found = []                                                   # (word, first piece, last piece) in order
    for w in _WORD.findall(text.lower()):
        pieces = w.split(_MARK)
        for i in range(len(pieces)):
            for j in range(i, len(pieces)):
                found.append(("".join(pieces[i:j + 1]).rsplit("/", 1)[-1], len(found), j))
    if any(p == "gh" for p, _, _ in found):
        return True
    return any(p == "git" and any(q == "push" for q, _, _ in found[k + 1:]) for p, k, _ in found)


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
    if _spells(_reading_a(text)) or _spells(_reading_b(text)):
        return True
    spans = _nul_spans(text)                                     # round 12: B again, each NUL run truncated
    return len(spans) > NUL_RUNS_LIMIT or any(_spells(_reading_b(t)) for t in _truncated(text, spans))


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
# It is a drift detector for the gate's rule (a pull-request event starts a `CI` run; no manual start exists), so a MISS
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
    try:                                   # a table the loader refuses is red HERE, not a crash of the suite
        table, table_err = load_table(TABLE), None
    except CannotRun as exc:
        table, table_err = json.loads(TABLE.read_text()), str(exc)
    case("rows 9-13: load_table accepts the repository's table", table_err, None)
    ci_text = (WORKFLOWS / "ci.yml").read_text()
    strace_text = (WORKFLOWS / "strace-measure.yml").read_text()
    case("rows 9-10: the table agrees with the repository's ci.yml and strace-measure.yml",
         table_drift(table, ci_text, strace_text), [])
    case("row 9: verify + ci.yml's shard list is 39, read from the workflow", ci_heavy_jobs(ci_text), 39)
    case("row 9: verify + a two-shard list is 3",
         ci_heavy_jobs("jobs:\n  verify:\n    runs-on: x\n  mutation-sweep:\n    strategy:\n      matrix:\n"
                       "        shard: [1, 2]\n"), 3)
    sweep = "  mutation-sweep:\n    strategy:\n      matrix:\n"
    case("row 9: a repeated shard is a job of its own: verify + [1, 1, 2] is 4",
         ci_heavy_jobs("jobs:\n  verify:\n    runs-on: x\n" + sweep + "        shard: [1, 1, 2]\n"), 4)

    def scan_err(fn, *args):
        try:
            return f"no CannotRun: {fn(*args)!r}"
        except CannotRun as exc:
            return str(exc)
        except Exception as exc:
            return f"NOT CannotRun: {type(exc).__name__}"

    for name, text in (("an empty shard list []", "        shard: []\n"),
                       ("a shard list with an empty element [1,,2]", "        shard: [1,,2]\n"),
                       ("a shard list with a trailing empty element [1, 2, ]", "        shard: [1, 2, ]\n")):
        err = scan_err(ci_heavy_jobs, "jobs:\n  verify:\n    runs-on: x\n" + sweep + text)
        case(f"row 9: {name} is CannotRun naming the shard list", "shard list" in err, True)
    err = scan_err(ci_heavy_jobs, "jobs:\n  verify:\n    runs-on: x\n" + sweep
                   + "        shard: [1, 2]\n        shard: [3]\n")
    case("row 9: a job with two shard lines is CannotRun", "2 `shard: [...]` lines" in err, True)
    err = scan_err(ci_heavy_jobs, "jobs:\n  verify:\n    runs-on: x\n" + sweep + "        os: [a]\n")
    case("row 9: a job with no shard line is CannotRun", "0 `shard: [...]` lines" in err, True)
    err = scan_err(ci_heavy_jobs, "jobs:\n  verify:\n    x: 1\n  mutation-sweep:\n    x: 1\nother:\n        shard: [1]\n")
    case("row 9: a shard line after the job's block ended is not the job's (CannotRun)",
         "0 `shard: [...]` lines" in err, True)
    err = scan_err(ci_heavy_jobs, ci_text.replace("\n  verify:\n", "\n  verify-renamed:\n", 1))
    case("row 9: a ci.yml with no verify job is CannotRun naming verify", "no job 'verify'" in err, True)
    case("row 9: ci.yml's jobs are exactly verify, mutation-sweep, mutation-sweep-complete (a new job: re-check the 39)",
         ci_job_names(ci_text), ["verify", "mutation-sweep", "mutation-sweep-complete"])
    case("row 9: a job added to ci.yml is seen by the job-name scan",
         ci_job_names(ci_text.replace("\n  verify:\n", "\n  extra:\n    runs-on: x\n  verify:\n", 1)),
         ["extra", "verify", "mutation-sweep", "mutation-sweep-complete"])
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
    sched = "max-parallel: ${{ github.event_name == 'schedule' && 12 || 256 }}"
    err = scan_err(ci_schedule_parallel, sched + "\n" + sched.replace("12", "5") + "\n")
    case("row 10: two schedule max-parallel values are CannotRun", "2 schedule `max-parallel`" in err, True)
    err = scan_err(ci_schedule_parallel, "jobs:\n")
    case("row 10: no schedule max-parallel value is CannotRun", "0 schedule `max-parallel`" in err, True)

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
    case("row 12: the real ci.yml has no dispatch trigger", dispatch_triggers(ci_text), [])
    case("row 12: the real ci.yml with a workflow_dispatch injected under on: reports it",
         dispatch_triggers(re.sub(r"^on:\n", "on:\n  workflow_dispatch:\n", ci_text, count=1, flags=re.M)),
         ["workflow_dispatch:"])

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

    print(f"\n{ok}/{ok + fail} self-test cases passed")
    return 0 if fail == 0 else 1


def _task2_cases(case) -> None:
    """Task 2: reading GitHub, and CANNOT RUN. Every `gh` answer comes from a fake `run`; one real child."""
    import os
    import tempfile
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
        pidfile = Path(d) / "pid"
        t0 = time.monotonic()
        got = attempt(lambda: deadline_run(1)(["sh", "-c", f"sleep 30 & echo $! > {pidfile}; wait"]))
        took = time.monotonic() - t0
        case("T2 row 4: a real child past a 1-second deadline is CannotRun",
             raised_cannot(got, "deadline"), True)
        case("T2 row 4: the deadline returned within a few seconds, not the child's 30", took < 5, True)
        pid = int(pidfile.read_text().strip()) if pidfile.exists() else None

        def alive(p):
            try:
                os.kill(p, 0)
            except ProcessLookupError:
                return False
            except PermissionError:
                return True
            return True
        end = time.monotonic() + 3
        while pid is not None and alive(pid) and time.monotonic() < end:
            time.sleep(0.05)                                    # a killed grandchild is reaped by init
        case("T2 row 4: the sleeping grandchild is dead afterwards", pid is not None and not alive(pid), True)
        case("T2 row 4: a real child within the deadline answers (rc, stdout, stderr)",
             attempt(lambda: deadline_run(5)(["sh", "-c", "echo out; echo err >&2; exit 3"])), (3, "out\n", "err\n"))
        case("T2 row 4: a missing executable through the real runner is CannotRun",
             raised_cannot(attempt(lambda: deadline_run(5)([str(Path(d) / "no-such-gh")]))), True)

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
    t0 = time.monotonic()
    shared = deadline_run(1)
    first = attempt(lambda: shared(["sleep", "0.7"]))
    second = attempt(lambda: shared(["sleep", "0.7"]))
    took = time.monotonic() - t0
    case("T2 row 4: ONE deadline for every call: the second 0.7 s call past a shared 1 s deadline is CannotRun",
         (first[0] if isinstance(first, tuple) else first, raised_cannot(second, "deadline"), took < 2),
         (0, True, True))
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


def main(argv=None, run: Run = None, stdin_text: Optional[str] = None, now: Optional[float] = None,
         out=print) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--self-test" in argv:
        return _self_test()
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
    print("usage: ci-capacity.py --status | --self-test", file=sys.stderr)
    return 1                                                     # a usage error is "failed" (1), never CANNOT RUN (2)


if __name__ == "__main__":
    sys.exit(main())
