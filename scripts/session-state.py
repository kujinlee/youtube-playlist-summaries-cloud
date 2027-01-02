#!/usr/bin/env python3
"""Print what is IN FLIGHT, derived from git and `gh` when it is read, for a SessionStart hook (backlog #362).

WHY THIS FILE EXISTS (measured 2026-10-26).
  Automatic compaction keeps what is on disk and loses what is in flight: which PR waits on what,
  what was just done to it and what comes next, which background job is running. A hand-written
  handoff tried to carry that and went stale within minutes. The 17:15 handoff said "watch PR #407's
  CI", and at 19:01 `gh` showed PR #407 DIRTY with NO checks, because GitHub had never run CI on it.
  The owner rejected keeping a handoff fresh by hand, so the STATE part is derived here, at the moment
  a session starts or resumes after compaction.

WHAT IT PRINTS, as one block of DATA, every PR keyed by its NUMBER and read from `gh` ALONE:
  - number, branch, head, draft, mergeability, a check summary (`NO CHECKS` when none ran), and the
    NAMES of failing checks;
  - the open `sweep-red` issues (PR #496 r1 C4) — a red FULL mutation sweep on master opens one, and a green one only
    comments on it (PR #496 r3: closing is a person's act); a `gh` failure here is CANNOT READ, never "none". This
    line and FULL SWEEP below appear only where the text of that run's marker is found in a workflow of the main
    checkout or of the running tree, or cannot be ruled out: a workflow that cannot be read, a main checkout that git
    cannot name (`has_nightly_sweep`, which states the bound);
  - the IN-FLIGHT LEDGER, `.claude/inflight.jsonl` (gitignored) IN THE MAIN CHECKOUT — `main_checkout`, so a
    linked worktree reads and writes the one ledger every session sees (backlog #361's PR): one line per background job, added with
    `--add ID WHAT ON_DONE` and removed with `--done ID`. It is written BY HAND, so an empty ledger reads
    "none RECORDED", never "nothing running".
  ⟳ SPLIT after PR #410 round 3. Rounds 2 and 3 each found a defect caused by the previous fold in ONE
  component: per-branch ATTRIBUTION (whose review is whose, which commit is this PR's). Filename conventions
  let a fork or an edited inherited record supply another PR's verdict (r2); the range that replaced them
  let a stacked branch show its parent PR's commit (r3). That is the thrashing rule, so attribution is its
  own subject (backlog #367, architecture review first), and this block reports only what `gh` states about
  each PR itself, which needs no attribution.

⛔ NEVER FALSELY REASSURING:
  - `gh` failing, timing out, unparseable output or a malformed element is CANNOT RUN, never an empty
    list, and a timeout SAYS it timed out;
  - a list as long as LIMIT says MAY BE TRUNCATED;
  - the calls collect() makes are at most COLLECT_BOUNDS, each worst case its timeout + DRAIN; a self-test case sums them
    against the SessionStart hook's limit READ from .claude/settings.json, leaving HOOK_MARGIN s; they get no stdin;
  - ⟳ backlog #651: "no sweep-red issue" is not "the full sweep ran". The nightly run is the only regular
    FULL mutation sweep, and a run that is dropped or cancelled files nothing — so the block also prints the AGE of
    the last GREEN full sweep (`green_sweep_status`), STALE past FULL_SWEEP_STALE_HOURS, NO GREEN SWEEP when there
    is none, and CANNOT VERIFY when gh does not answer. ⟳ Phase 6 redesign: the age is read from ONE fact, the
    `full-sweep-green` artifact the summary job uploads on a green dispatched sweep of master (`fetch_green_markers`,
    one GET) — never from a run, a job or a shard;
  - the ledger is read by ONE rule for the block and for every update — one `open(O_NOFOLLOW)`, one `fstat`, one
    read: a symlink, a non-regular file (a FIFO would block the read) or a file over MAX_LEDGER is NOT READ, and an
    update REFUSES it rather than rewrite what it could not read (backlog #369); it is split on b"\\n" only and written
    as UTF-8 JSON, and an unreadable line is REPORTED and written back BYTE-FOR-BYTE. The lock is a sidecar opened
    without following a symlink. An empty id is refused, so no entry can be impossible to remove.
⛔ UNTRUSTED TEXT: branch names, check names and ledger fields come from anyone who can push or
  open a fork PR. `clean()` removes every Unicode control, format and line/paragraph separator
  (categories Cc, Cf, Zl, Zp) and folds other spaces, and only then breaks `=` runs, so no value can
  start a line of its own or forge the END marker, visibly or invisibly.

⚠ BOUNDS. Launched through `.claude/hooks/run-hook.sh` like every hook (backlog #364), so it runs from the
checkout of the session's cwd, a subdirectory included; a session LAUNCHED in a subdirectory loads no project
hooks at all (harness behaviour, the launcher review's L1).
⟳ backlog #369 (PR #410 round 4): an update REFUSES a ledger it cannot read whole (oversized, or not a regular
file) and a write that would exceed MAX_LEDGER, leaving the file byte-identical — before, the next `--add` replaced an
oversized ledger with only the new entry and `--done` reported a recorded id as "no such id". And a PR whose
`statusCheckRollup` is not a list (missing, `null`, `{}`, `""`) prints `checks: UNREADABLE`; only an answered empty
list prints `NO CHECKS`.

    python3 scripts/session-state.py                 # print the block (what the hook runs)
    python3 scripts/session-state.py --add ID WHAT ON_DONE --goal SLUG --thread LINE --after 'PR #N, backlog #M'|none --done-when 'PR #N, backlog #M'|none [--waits TEXT] [--kind owner-wait|owner-instruction|routine] [--worktree PATH] [--until MM-DD]
    python3 scripts/session-state.py --set-after ID 'PR #N'|none   # change a declared prerequisite, keeping `at`
    python3 scripts/session-state.py --set-done-when ID 'PR #N'|none   # change a declared finish line, keeping `at` (backlog #996)
    python3 scripts/session-state.py --set-worktree ID PATH|none   # the worktree its agent builds in (backlog #672)
    python3 scripts/session-state.py --set-until ID MM-DD|none     # a dated wait, read by the goal tree (backlog #652)
    python3 scripts/session-state.py --migrate-kinds [--apply] [--override ID=KIND ...]   # one-time: give each entry a kind
    python3 scripts/session-state.py --done ID
    python3 scripts/session-state.py --self-test  # 251 cases

EXIT CODES: 0 for the printing mode (a SessionStart hook must not fail the session; failure is IN the
text), 0/1 for --self-test, 1 for a ledger command REFUSED (`--add`'s G5: a goal, an `--also` or a name in
the thread's own `· also` that is no current node, or one of the last two repeating `--goal`;
`--set-after`/`--set-done-when`/`--set-until`/`--set-worktree` naming no such id), 2 for a ledger command that cannot
write, and for an `--add` with a value that does not read: a `--thread` the parser in check-features.py refuses, a ref, a date;
where check-features.py cannot be loaded, or it or goal-tree.py ends the program in a function that `--add` or `--set-after` calls;
and for two commands in one call, or one flag with a value given twice, save `--also` and `--override`, which are lists.
"""

from __future__ import annotations

import argparse
import ast
import datetime as dt
import fcntl
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import types
import unicodedata
from contextlib import contextmanager, suppress
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
LEDGER_REL = ".claude/inflight.jsonl"
# backlog #408: the main checkout a page generator's private clone came from, set by `regen-pages.py` (`main_checkout`)
MAIN_CHECKOUT_ENV = "REGEN_MAIN_CHECKOUT"
# ⟳ backlog #651 r3 C3-2: the hook's bounded calls, each worst case its timeout + DRAIN (`_run`), must leave
# HOOK_MARGIN s under the SessionStart hook's `timeout` in .claude/settings.json (60). A self-test case reads that
# limit and sums COLLECT_BOUNDS against it: 10 + 21 + 15 + 5 = 51, + 4 x DRAIN = 55, + 5 = 60. TIMEOUT was 30, and
# the redesign's spec said 25; 25 leaves 1 s once DRAIN is counted, so it is 21.
TIMEOUT = 21      # the `gh pr list` call
GIT_TIMEOUT = 10  # the `git rev-parse` in `_common_dir` (a second one only under MAIN_CHECKOUT_ENV, never at SessionStart)
ISSUE_TIMEOUT = 15   # the `gh issue list` call for open `sweep-red` issues (PR #496 r1 C4)
SWEEP_MARKER_TIMEOUT = 5   # the ONE `gh api` GET for the `full-sweep-green` markers (backlog #651 redesign)
HOOK_MARGIN = 5
# ⟳ backlog #651 (Phase 6 redesign, docs/reviews/coordinator/architecture-review-2026-11-15-sweep-liveness.md): the
# summary job `mutation-sweep-complete` uploads an artifact of THIS name only on a GREEN dispatched sweep on master,
# first attempt (.github/workflows/ci.yml). The block reads that one fact; it never reads a run, a job or a shard.
MARKER_NAME = "full-sweep-green"
WORKFLOWS_REL = ".github/workflows"   # `has_nightly_sweep` looks here for the marker's text
MARKER_KEPT_DAYS = 7     # the upload's retention-days: no marker at all after 7 days without a green sweep
MARKER_FIELDS = frozenset({"created_at", "head_branch", "head_sha", "run_id", "same_repo"})
# gh projects each artifact to MARKER_FIELDS; `same_repo` is False for a fork's run (a fork's branch can be `master`).
MARKER_JQ = ("{t: .total_count, a: [.artifacts[] | {created_at, head_branch: .workflow_run.head_branch, "
             "head_sha: .workflow_run.head_sha, run_id: .workflow_run.id, same_repo: (.workflow_run.repository_id "
             "!= null and .workflow_run.head_repository_id == .workflow_run.repository_id)}]}")
# A GREEN marker older than this is STALE. 36 h = the longest ordinary gap plus margin: one night's sweep starts at the
# local wake (about 10:00 UTC), the next only by the fallback cron (08:30 UTC, delivered up to 10 h late): 32.5 h between
# two starts, and between two ends if both take as long (backlog #1070). Moving either starter moves this.
FULL_SWEEP_STALE_HOURS = 36
SWEEP_RED_SHOWN = 3  # open sweep-red issues named in the block; the rest is a count
LIMIT = 100
MAX_LEDGER = 64 * 1024
TITLE_WIDTH = 120    # the compact block's one line per ledger entry (backlog: context floor)
BLOCK_CAP = 8000     # the compact block is NEVER longer than this: the harness replaces SessionStart output over 10,000 characters
                     # with a file path, so an uncapped block loses every owner line with it (trim-hook-floor r3 R3-2). 8,000 and
                     # not lower because the real ledger's 12 owner entries printed whole were 7.4k when this was written; the fixed
                     # parts (PRs, problems, notice, footer) are bounded so the worst case is about 6k plus owner entries
PR_BUDGET = 1800     # of BLOCK_CAP, the most the PR lines may take; the rest is a count and `gh pr list`
PROBLEMS_SHOWN = 3   # ledger problems named in the compact block; the rest is a count
IDS_LIMIT = 1000     # characters of owner ids the cap notice may print
HIDDEN_IDS_LIMIT = 400   # characters of routine ids the footer may print
TITLES_SHOWN = 5     # non-owner ledger titles the compact block names, newest first; the rest is behind the path
DRAIN = 1.0       # seconds a killed call's pipes are drained before they are closed (PR #425 r3 XR3)
# The most bounded calls collect() makes at SessionStart, by name: the last two only where the marker's text is
# found in a workflow, or cannot be ruled out (`has_nightly_sweep`). A self-test case holds collect() to exactly these where it is found, and sums them, each + DRAIN, against the hook's limit read from .claude/settings.json (backlog #651 r3 C3-2).
COLLECT_BOUNDS = (("git rev-parse", GIT_TIMEOUT), ("gh pr list", TIMEOUT), ("gh issue list", ISSUE_TIMEOUT),
                  ("gh api full-sweep-green", SWEEP_MARKER_TIMEOUT))
# A ledger entry WAITS ON THE OWNER only when its `what` starts with this — an explicit marker, never a word match:
# matching "owner" anywhere counted 4 of 6 real entries ("PAUSED by owner", "TEST … on the first compaction"),
# of which 2 waited on a decision (measured 2026-10-28). `compaction-state.py` reads it through `waits_on_owner`.
OWNER_MARKER = "WAITS-ON-OWNER:"
OWNER_BARE = OWNER_MARKER.rstrip(":")   # the compact block also honours the marker written without its colon
# ⟳ trim-hook-floor round 2: owner relevance is DECLARED, never inferred. Every entry carries a `kind` — what the owner
# has to do with it — and every reader prints an owner kind WHOLE and trims only `routine`. Rounds 1 and 2 each found a real
# phrasing the text matcher missed (`WAITS-ON-OWNER (card …)`, a lower-case marker, `NOTE:` before it, an instruction whose
# "(owner: 'implement when convenient')" sat past the title), because a matcher is a guess about words the next entry will not use.
KIND_WAIT, KIND_INSTRUCTION, KIND_ROUTINE = "owner-wait", "owner-instruction", "routine"
KINDS = (KIND_WAIT, KIND_INSTRUCTION, KIND_ROUTINE)
WHOLE = 10**9   # the width of a value that is never cut: the ledger is capped at MAX_LEDGER bytes, so this cuts nothing
# The prose heuristic is NOT how a kind is decided any more. It is (1) the fallback for an entry with no `kind` (a hand-edited
# line, a ledger written before this change), which therefore fails toward SHOWING, and (2) the proposal the one-time
# `--migrate-kinds` prints for the existing ledger, for a person to correct.
OWNER_TEXT = re.compile(r"\bowner(?:'s)?\s+(?:approv\w*|says?|decision|go-ahead|answer|call|ok)\b"
                        r"|\b(?:approv\w*|awaiting|pending|waits?|waiting)\s+(?:(?:from|on|for)\s+)?(?:the\s+)?owner\b",
                        re.IGNORECASE)
OWNER_LEAD = re.compile(r"\W*(?:NOTE:?\s*)?OWNER\b")   # `OWNER 18:50: …`, as a recorded instruction or answer
WAIT_TOKEN = re.compile(r"waits[-_ ]on[-_ ]owner", re.IGNORECASE)


def clean(value, width: int = 220) -> str:
    """One untrusted value as one inert line fragment: no line break, no invisible character, no `===`."""
    out = []
    for ch in str(value):
        cat = unicodedata.category(ch)
        if cat in ("Cc", "Zl", "Zp"):
            out.append(" ")
        elif cat == "Cf":
            continue
        elif cat == "Zs":
            out.append(" ")
        else:
            out.append(ch)
    s = "".join(out)
    s = re.sub(r"={2,}", lambda m: " ".join(m.group(0)), s)
    s = re.sub(r" {2,}", " ", s).strip()
    return s if len(s) <= width else s[:width - 1] + "…"


def kill_group(pgid: int) -> None:
    """SIGKILL a whole process group, ignoring one that is already gone."""
    try:
        os.killpg(pgid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def _run(cmd: list[str], cwd: Path, timeout: float = TIMEOUT, own_group: bool = True) -> tuple[int, str]:
    """(exit status, stdout — or stderr on failure). By default the call runs in its OWN process group, and that
    group is killed when the call ends, for ANY reason (PR #425 r2 verification: a `gh` that was `sleep 60` lost its
    shell to the timeout and left the `sleep` running, reparented to pid 1). So a timed-out call, or one that
    backgrounded something and exited, leaves nothing behind in its group.
    `own_group=False` keeps the call in the CALLER's group instead — what `compaction-state.py`'s capture child
    uses, so the parent's one kill of that group reaches every call, including one in flight when the child itself
    is killed (PR #425 r3 CR1: a per-call group was a group nobody killed).
    After a kill the pipes are drained for at most DRAIN seconds and then CLOSED (r3 XR3: a grandchild that called
    `setsid` and kept stdout held the live SessionStart hook past its 60 s timeout). A process that LEAVES the group
    itself (`setsid` or `setpgid`) is out of reach of any kill here — a stated bound — and it can hold this call for at
    most `timeout` + DRAIN, never past it. A call that EXITED while such a process held its pipe reports its own exit
    status and output when the drain gets them, never a timeout it did not have (r4 C4-F6)."""
    try:
        p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                             text=True, errors="replace", start_new_session=own_group)
    except OSError as exc:
        return 127, str(exc)

    def stop() -> None:
        if own_group:
            kill_group(p.pid)
        else:
            try:
                p.kill()
            except OSError:
                pass

    try:
        out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        exited = p.poll()   # the CALL may have ended, with something it started still holding the pipe (r4 C4-F6)
        stop()
        try:
            out, err = p.communicate(timeout=DRAIN)
        except subprocess.TimeoutExpired:
            for f in (p.stdout, p.stderr):   # an escaped holder of the pipe: give up on it, never wait for it
                try:
                    f.close()
                except OSError:
                    pass
            p.wait()
            if exited is not None:
                return 124, f"exited {exited}, but a process it started kept the pipe open past {timeout:g}s"
            return 124, f"timed out after {timeout:g}s"
        if exited is not None:   # it answered; what held the pipe is gone now — report the answer, not a timeout
            return exited, out if exited == 0 else (err or out)
        return 124, f"timed out after {timeout:g}s"
    finally:
        if own_group:
            kill_group(p.pid)
    return p.returncode, out if p.returncode == 0 else (err or out)


def failing_names(rollup: list) -> list[str]:
    """The NAMES of failed checks, so a resuming reader knows which red it is."""
    out = []
    for c in rollup or []:
        if isinstance(c, dict) and (c.get("conclusion") or c.get("state") or "").upper() in (
                "FAILURE", "TIMED_OUT", "CANCELLED", "ACTION_REQUIRED", "ERROR", "STARTUP_FAILURE"):
            out.append(clean(c.get("name") or c.get("context") or "?", 60))
    return out


def check_summary(rollup: list) -> str:
    """'15 pass · 1 fail · 2 pending' from a statusCheckRollup list."""
    counts: dict[str, int] = {}
    for c in rollup or []:
        if not isinstance(c, dict):
            counts["unreadable"] = counts.get("unreadable", 0) + 1
            continue
        concl = (c.get("conclusion") or c.get("state") or "").upper()
        status = (c.get("status") or "").upper()
        if concl in ("SUCCESS", "NEUTRAL"):
            k = "pass"
        elif concl == "SKIPPED":
            k = "skipped"
        elif concl in ("FAILURE", "TIMED_OUT", "CANCELLED", "ACTION_REQUIRED", "ERROR", "STARTUP_FAILURE"):
            k = "fail"
        elif status in ("IN_PROGRESS", "QUEUED", "PENDING", "WAITING", "REQUESTED") or concl in ("", "PENDING", "EXPECTED"):
            k = "pending"
        else:
            k = clean(concl.lower(), 20)
        counts[k] = counts.get(k, 0) + 1
    if not counts:
        return "NO CHECKS"
    order = ["fail", "pending", "unreadable", "pass", "skipped"]
    keys = sorted(counts, key=lambda k: (order.index(k) if k in order else 9, k))
    return " · ".join(f"{counts[k]} {k}" for k in keys)


# ─── the ledger ────────────────────────────────────────────────────────────────────────────────

class LedgerRefused(ValueError):
    """An update that would lose recorded jobs: CANNOT RUN (exit 2), the file left byte-identical."""


def _read_whole(path: Path) -> tuple[bytes | None, str | None]:
    """THE one rule for reading the ledger, used by the block AND by every update (PR #413 r1: two copies of the
    size rule drifted and a one-character change in one brought the erasure back). (bytes, None) when read whole,
    (b"", None) when missing, (None, why) when it must not be read: a symlink, not a regular file, or over the cap.
    One `open(O_NOFOLLOW)`, one `fstat`, one read on that descriptor, so nothing can change between check and read."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return b"", None
    except OSError as exc:
        return None, f"{LEDGER_REL} cannot be opened safely ({exc.strerror or exc}) — a symlink is refused"
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            return None, f"{LEDGER_REL} is not a regular file — NOT READ (a pipe would block the hook)"
        if st.st_size > MAX_LEDGER:
            return None, f"{LEDGER_REL} is {st.st_size} bytes, over {MAX_LEDGER} — NOT READ (it would overrun the hook)"
        data = os.read(fd, MAX_LEDGER + 1)
        if len(data) > MAX_LEDGER:  # grew after the fstat: still not read whole
            return None, f"{LEDGER_REL} grew past {MAX_LEDGER} bytes while being read — NOT READ"
        return data, None
    finally:
        os.close(fd)


def _parse(data: bytes) -> tuple[list[dict], list[str], list[bytes]]:
    entries, problems, raw = [], [], []
    for i, line in enumerate(data.split(b"\n"), 1):
        if not line.strip():
            continue
        try:
            e = json.loads(line.decode("utf-8"))
            if not isinstance(e, dict) or not e.get("id"):
                raise ValueError("no id")
            entries.append(e)
        except (UnicodeDecodeError, ValueError) as exc:
            problems.append(f"ledger line {i} unreadable ({clean(exc, 80)}) — kept, NOT SHOWN")
            raw.append(line)
    return entries, problems, raw


def read_ledger(path: Path) -> tuple[list[dict], list[str], list[bytes]]:
    """(entries, problems, raw unreadable lines as BYTES). Missing is empty; an unreadable line is kept; a ledger
    that must not be read is one problem and nothing else."""
    data, why = _read_whole(path)
    return ([], [why], []) if data is None else _parse(data)


def _for_update(path: Path) -> tuple[list[dict], list[bytes]]:
    """What an update may rewrite: the WHOLE ledger, or a refusal — never a partial read it would then replace."""
    data, why = _read_whole(path)
    if data is None:
        raise LedgerRefused(f"{why}; refusing to rewrite it, which would erase every job it holds (backlog #369)")
    entries, _, raw = _parse(data)
    return entries, raw


@contextmanager
def _locked(path: Path):
    """An exclusive lock on a SIDECAR that is never replaced, opened without following a symlink (PR #413 r1: a lock
    file symlinked to the ledger followed the replaced inode, and three concurrent adds lost one)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path.with_suffix(path.suffix + ".lock"), os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o644)
    except OSError as exc:
        raise LedgerRefused(f"the ledger lock cannot be opened safely ({exc.strerror or exc}) — a symlink is refused")
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def _write(path: Path, entries: list[dict], raw: list[bytes]) -> None:
    """Atomic replace, UTF-8 JSON, damaged lines back byte-for-byte. NOT ASCII-escaped: escaping re-inflated an
    under-cap ledger past the cap (PR #413 r1); a raw U+2028 is safe because the reader splits on b"\\n" only."""
    body = b"".join(json.dumps(e, ensure_ascii=False).encode("utf-8") + b"\n" for e in entries) + \
        b"".join(r + b"\n" for r in raw)
    if len(body) > MAX_LEDGER:  # refused BEFORE replacing: the old ledger stays as it was
        raise LedgerRefused(f"the ledger would grow to {len(body)} bytes, over {MAX_LEDGER} — refused")
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".inflight.")
    with os.fdopen(fd, "wb") as fh:
        fh.write(body)
    os.replace(tmp, path)


def normalise_what(what: str) -> str:
    """`WAITS-ON-OWNER (card…)` or `WAITS-ON-OWNER foo` becomes `WAITS-ON-OWNER: (card…)`: the snapshot's strict reader
    and goal-tree slice by the colon form, so a bare marker would be a wait only the compact block could see."""
    if what.startswith(OWNER_BARE) and not what.startswith(OWNER_MARKER):
        return f"{OWNER_MARKER} {what[len(OWNER_BARE):].lstrip()}".rstrip()
    return what


# backlog #514 (c), the owner's rule of 2026-11-05 13:54: work in flight is never added under no goal. The AGENT names
# the goal; when none fits it PROPOSES one, named for the objective that groups the work, and the owner picks.
ADD_NEEDS_GOAL = ("--add needs --goal <slug> and --thread <line>: name the node of docs/features.md this work serves "
                  "(ADR-0016: a goal is a node). When no goal fits, propose a new goal named for its objective — a node "
                  "carrying a `proposed:` line (the owner picks the name or counter-proposes) — and add it under that slug")
FEATURES_REL = "docs/features.md"
THREAD_EXAMPLE = "fix · backlog #12 · the first page opens without an error"


class _Once(argparse.Action):
    """A flag that may be given once. argparse keeps the last of two and drops the first without a word, so
    `--done a --done b` closed only b, with exit 0 (backlog #1151 r3). Here the second one is a usage error, exit 2."""

    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            raise argparse.ArgumentError(self, "given twice, and one call carries out one; nothing was done")
        setattr(namespace, self.dest, values)


class TreeUnreadable(Exception):
    """docs/features.md cannot be read or declares no node, or its parser cannot be loaded: `--add` cannot check the goal it
    names (CANNOT RUN)."""


class _NoExit:
    """check-features.py or goal-tree.py as this script calls it (backlog #1151): a function of it that ends the program
    (SystemExit) is `TreeUnreadable`: CANNOT RUN from `--add` and `--set-after`, and from `--done`, which has closed the
    entry by then, a warning. Left alone, such an exit with code 0 would end
    `--add` or `--set-after` in silence, like a success, with nothing stored. Every other raise, an interrupt included, a class,
    and every name that cannot be called pass as they are."""

    def __init__(self, mod, script):
        self._mod, self._script = mod, script

    def __getattr__(self, name):
        found = getattr(self._mod, name)
        if isinstance(found, type) or not callable(found):
            return found

        def call(*args, **kwargs):
            try:
                return found(*args, **kwargs)
            except SystemExit as exc:
                raise TreeUnreadable(f"scripts/{self._script} ends the program in {name} (SystemExit: {clean(exc)})") from exc
        return call


def _check_features():
    """check-features.py, loaded by path at CALL time — only the `--add` path reads the tree, so a read-only
    invocation never needs it (goal node tree Task 15). Where it cannot be loaded, for any reason, an exit while it loads
    included, it is `TreeUnreadable`: `--add` says CANNOT RUN with the cause and stores nothing, since no goal can be
    checked. An interrupt is let through. Nor does `--add` store an entry without goal-tree.py when `--after` or `--done-when` holds a ref, which `parse_after` reads
    there; with `none` in both, `--add` does not load that script."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("_check_features_for_add", Path(__file__).with_name("check-features.py"))
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except (Exception, SystemExit) as exc:
        raise TreeUnreadable(f"scripts/check-features.py cannot be loaded ({type(exc).__name__}: {clean(exc)})") from exc
    return _NoExit(mod, "check-features.py")


def read_tree(root: Path) -> list:
    """The nodes of `root`'s docs/features.md, by check-features' ONE parser, or `TreeUnreadable`."""
    try:
        text = (root / FEATURES_REL).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise TreeUnreadable(f"{FEATURES_REL} cannot be read ({type(exc).__name__})") from exc
    nodes = _check_features().parse_features(text)[0]
    if not nodes:
        raise TreeUnreadable(f"{FEATURES_REL} declares no node")
    return nodes


def goal_refusal(slug: str, nodes, flag: str = "--goal") -> str | None:
    """PURE. Why `slug` cannot be written as a goal (G5, at the moment of writing), or None when it is a current node
    — a `proposed:` one included, since a proposal is a node awaiting the owner's pick. A former slug names the node it
    became; an unknown one says how a name is proposed."""
    cf = _check_features()
    if slug in cf.current_slugs(nodes):
        return None
    now = cf.resolve(nodes, slug)
    if now is not None:
        return f"{flag} `{slug}` is a former slug — it was renamed to `{now}`; name the current node"
    return (f"{flag} `{slug}` names no node of {FEATURES_REL} — when no goal fits, propose one: add a node named for "
            f"its objective, carrying a `proposed:` line (the owner picks)")


# backlog #650 (Phase 6, architecture-review-2026-11-15-goal-wait-derive): a PREREQUISITE is DECLARED, once, at --add,
# by the agent that can read the owner's English — never parsed out of `what`, `on_done` or a `waits` sentence at read
# time. Three rounds of a prose matcher each misread the sentence the previous fold had decided; the field removes the
# question. The grammar is goal-tree's own refs grammar (`REFS_RE`): `PR #N` / `backlog #N`, joined by `, `.
ADD_NEEDS_AFTER = ("--add needs --after: does this work wait on a PR or a backlog row to finish? "
                   "`--after 'PR #N'` (several: `--after 'PR #N, backlog #M'`), or `--after none`")
AFTER_NONE = "none"


def parse_after(text: str, gt=None) -> list:
    """`none` -> []; a string that FULLY matches goal-tree's `REFS_RE` -> its (kind, n) pairs in order. Anything else
    — a sentence, a bare `#N`, a `,` without its space — is a ValueError naming both legal forms."""
    if text == AFTER_NONE:
        return []
    gt = gt or _goal_tree()
    if not isinstance(text, str) or not gt.REFS_RE.fullmatch(text):
        raise ValueError(f"--after {text!r} is not a list of refs. {ADD_NEEDS_AFTER}")
    return [(k, int(n)) for k, n in gt.REF_RE.findall(text)]


# backlog #652: a DATED wait is DECLARED as `--until <mm-dd>`, so the goal tree can see it pass — a recorded `waits` is
# prose and is never read. r1 F1 (both halves): the YEAR is settled HERE, once, at WRITE time, and STORED as a full
# `YYYY-MM-DD` — the goal tree reads only that form and never guesses a year (`goal-tree.py:until_date`).
UNTIL_FORM = "--until <mm-dd>: the day the wait ends, e.g. `--until 11-20`"


def parse_until(text: str, today: dt.date) -> str:
    """A valid `mm-dd` -> the full `YYYY-MM-DD` of its FIRST occurrence on or after `today` (the day it is written):
    a date not yet passed this year is this year's, one already passed is next year's, and 02-29 is the next leap
    day (r1 F2) — so a declared date is never behind the day it was declared (r1 F3). Anything else — `11-6`,
    `13-01`, `02-30`, a full `YYYY-MM-DD`, prose — is a ValueError naming the legal form."""
    m = re.fullmatch(r"(\d\d)-(\d\d)", text) if isinstance(text, str) else None
    # a leap day is at most eight years on (2096 -> 2104); a month or day no year has (13-01, 02-30) finds none
    for year in range(today.year, today.year + 9) if m else ():
        try:
            when = dt.date(year, int(m.group(1)), int(m.group(2)))
        except ValueError:
            continue
        if when >= today:
            return when.isoformat()
    raise ValueError(f"{text!r} is not a date. {UNTIL_FORM}")


def _ref_strings(pairs, flag: str) -> list:
    """The stored form of a declared ref list (`after`, `done_when`): `kind #n` strings, in order. A ref given twice is
    refused (ValueError naming `flag`) — the ONE duplicate check both fields use (backlog #996)."""
    pairs = [(k, int(n)) for k, n in (pairs or [])]
    if len(set(pairs)) != len(pairs):
        raise ValueError(f"{flag} names a ref twice: {', '.join(f'{k} #{n}' for k, n in pairs)}")
    return [f"{k} #{n}" for k, n in pairs]


def _after_list(after, thread, gt=None) -> list:
    """The stored form of a declared `after`: `kind #n` strings, in order. Refused (ValueError): a ref given twice, and
    one of the entry's OWN thread refs — work never waits on itself (it replaces the matcher's `own=` filter)."""
    stored = _ref_strings(after, "--after")
    pairs = [(k, int(n)) for k, n in (after or [])]
    if pairs and isinstance(thread, str) and thread.strip():
        t, _ = (gt or _goal_tree()).parse_thread_line("- " + thread.removeprefix("- "))
        own = {(k, n) for k, n in t["refs"]} if t else set()
        mine = [f"{k} #{n}" for k, n in pairs if (k, n) in own]
        if mine:
            raise ValueError(f"--after names the entry's own thread ref {', '.join(mine)}: work never waits on itself")
    return stored


# backlog #996 (goal-tree true status, Task 1): a FINISH LINE is DECLARED, once, at --add — the PRs and backlog rows
# whose landing means the work is done. Never inferred from an old entry's prose (P1: inference measured to miss five
# of nine and falsely close three). Stored as `after` is stored; the goal tree evaluates it on every build (P8).
DONE_WHEN_NONE = "none"
ADD_NEEDS_DONE_WHEN = ("--add needs --done-when: which PRs or backlog rows, once landed, mean this work is finished? "
                       "`--done-when 'PR #N'` (several: `--done-when 'PR #N, backlog #M'`), or `--done-when none` when "
                       "nothing checkable marks it done; change it later with `--set-done-when ID REFS`")
_PLAN_TASK_RE = re.compile(r"\bTask\s*\d+", re.I)   # r1 CL-L2: `task 3` is refused by name too


def parse_done_when(text: str, gt=None) -> list:
    """`none` -> []; otherwise exactly `parse_after`'s grammar, by CALLING it, its error re-worded to name
    --done-when. A plan task (`Task <n>`) is refused by name: that form waits on backlog #999's subject matcher (P3)."""
    if text == DONE_WHEN_NONE:
        return []
    if isinstance(text, str) and _PLAN_TASK_RE.search(text):
        raise ValueError(f"--done-when {text!r} names a plan task: a plan task as a finish line is not built yet "
                         f"(backlog #999). {ADD_NEEDS_DONE_WHEN}")
    try:
        return parse_after(text, gt)
    except ValueError:
        raise ValueError(f"--done-when {text!r} is not a list of refs. {ADD_NEEDS_DONE_WHEN}") from None


def declared_worktree(worktree: str, ledger: "Path | None" = None) -> str:
    """backlog #672: the directory a ledger entry's agent builds in, as an ABSOLUTE path. A path that is not a directory
    now is refused (ValueError): an entry declared with one would only ever read `worktree gone`.
    PR #606 r1 Claude F6: so is the checkout the `ledger` lives in (`<main>/LEDGER_REL`), any directory holding it, and
    its `.claude/` — hooks write there every turn and every builder worktree nests inside it, so it would read
    `building` for ever (agent-watchdog: watch builder worktrees, not the main checkout)."""
    path = os.path.abspath(worktree)
    if not os.path.isdir(path):
        raise ValueError(f"--worktree {worktree!r} is not a directory: name the worktree the agent builds in")
    if ledger is not None:
        hooks_dir = os.path.realpath(Path(ledger).parent)          # <main>/.claude, the ledger's own directory
        real = os.path.realpath(path)
        if os.path.commonpath([real, hooks_dir]) == real:
            raise ValueError(f"--worktree {worktree!r} is the main checkout or holds it: name the builder's own "
                             "worktree, never the checkout hooks write to")
    return path


def read_thread(thread: str) -> tuple:
    """`thread`, with or without its dash, read by the one parser, in check-features.py: (the thread, None) or (None, why)."""
    return _check_features().parse_thread_line("- " + thread.removeprefix("- "))


def refuse_unread_thread(thread: str) -> None:
    """backlog #1145: ValueError, with the parser's reason, when `thread` does not read. The goal tree page is still built
    with such a thread in the ledger, but names it as a problem and does not hang it under its goal; once the line is
    copied into docs/goal-threads.md it stops the build."""
    _thread, why = read_thread(thread)
    if why:
        raise ValueError(f"the goal tree cannot read --thread: {why}. A right one: --thread '{THREAD_EXAMPLE}'; nothing was added")


def unhung_note(root: Path, goal: str) -> str | None:
    """What `--add` says of an entry whose `goal` has no heading in `root`'s docs/goal-threads.md: the goal tree page
    shows it among the entries under no goal. None when the heading is there, or no such file is kept. Never a refusal: the heading often lands with the
    work itself. A file that cannot be read is said as a check that was not made."""
    threads, heading = root / THREADS_REL, f"`## GOAL {goal}` is in {THREADS_REL}"
    if not os.path.lexists(threads):
        return None
    cf = _check_features()
    try:
        if goal in cf.requests_by_goal(cf.read_threads_text(threads)):
            return None
    except cf.ThreadsUnreadable as exc:
        return f"note: NOT CHECKED whether {heading}, without which the goal tree page does not hang this entry under its goal: the file {exc}"
    return f"note: the goal tree page does not hang this entry under its goal until {heading}"


def ledger_add(path: Path, id_: str, what: str, on_done: str, now: str, kind: str | None = None,
               goal: str | None = None, thread: str | None = None, waits: str | None = None,
               after: list | None = None, worktree: str | None = None, until: str | None = None,
               today: "dt.date | None" = None, also: list | None = None, done_when: list | None = None) -> None:
    """`kind` is DECLARED by the caller. Left out, it is `guess_kind` of the entry — the WIDE reading, so an owner entry
    written without `--kind` is stored as the owner entry it looks like and never as `routine` (r3 R3-1: storing the
    strict-prefix answer made every R2-1 phrasing routine again, and the declared field then bypassed the fallback).
    A kind that is not one of KINDS is refused, never guessed."""
    if not id_.strip():
        raise ValueError("an empty id could never be shown or removed")
    if kind is not None and kind not in KINDS:
        raise ValueError(f"kind {kind!r} is not one of {', '.join(KINDS)}")
    if bool(goal) != bool(thread):
        raise ValueError("--goal and --thread go together: a thread is hung under a goal (backlog #505)")
    # backlog #514 r1 (Claude F6): a blank goal, or one carrying surrounding whitespace, names no `## GOAL` slug — the
    # tree would only flag it after the fact
    if goal is not None and (not goal.strip() or goal != goal.strip()):
        raise ValueError(f"goal {goal!r} is blank or carries surrounding whitespace: name a `## GOAL` slug")
    if thread:   # backlog #1145: also refused BEFORE the lock
        refuse_unread_thread(thread)
    what = normalise_what(what)
    if kind is None:
        kind = guess_kind({"what": what, "on_done": on_done})
    declared = _after_list(after, thread)   # backlog #650: refused BEFORE the lock, so a refusal writes nothing
    # backlog #996: the finish line, refused BEFORE the lock too. `None` (an in-process caller that declared nothing)
    # stores no key; `[]` (the writer said `none`) is stored as `[]`. The CLI always passes one (`--done-when` required)
    finish = _ref_strings(done_when, "--done-when") if done_when is not None else None
    wt = declared_worktree(worktree, path) if worktree is not None else None   # backlog #672: also refused before it
    # backlog #652: also refused before it; the year is settled from `today` (the real day unless a case injects one)
    until = parse_until(until, today or dt.date.today()) if until is not None else None
    with _locked(path):
        entries, raw = _for_update(path)
        entries = [e for e in entries if e.get("id") != id_]
        # backlog #514 r1: what the work WAITS FOR, declared — the goal tree's agenda says it instead of "not recorded"
        entries.append({"id": id_, "what": what, "on_done": on_done, "at": now, "kind": kind, "after": declared}
                       | ({"waits": waits.strip()} if waits and waits.strip() else {})
                       | ({"goal": goal, "thread": thread} if goal else {})
                       # goal node tree Task 15: the OTHER nodes it serves. ⭐ S3 r1 Claude F4: a repeat is DE-DUPLICATED,
                       # first place kept — a CLI flag repeated is a typo, not a second claim, so it is merged, not refused
                       | ({"also": list(dict.fromkeys(also))} if also else {})
                       | ({"worktree": wt} if wt else {})
                       | ({"until": until} if until else {})
                       | ({"done_when": finish} if finish is not None else {}))
        _write(path, entries, raw)


def ledger_set_after(path: Path, id_: str, after: list) -> bool:
    """backlog #650: rewrite ONE key, `after`, of the entry `id_`, under the lock, keeping every other key — `at`
    above all: re-adding would stamp it with now and reset the idle clock. False (nothing written) for an unknown id;
    a repeated or self ref is a ValueError, also with nothing written. Used for the migration and for a prerequisite
    discovered after the entry was recorded."""
    if not id_.strip():
        raise ValueError("an empty id names no job")
    with _locked(path):
        entries, raw = _for_update(path)
        hit = [e for e in entries if e.get("id") == id_]
        if not hit:
            return False
        declared = _after_list(after, hit[-1].get("thread"))
        for e in hit:
            e["after"] = declared
        _write(path, entries, raw)
        return True


def ledger_set_done_when(path: Path, id_: str, done_when: list) -> bool:
    """backlog #996: rewrite ONE key, `done_when`, of the entry `id_`, under the lock, keeping every other key and its
    `at` (a re-add would reset the idle clock). False (nothing written) for an unknown id; a repeated ref is a
    ValueError, refused before the lock. Unlike `after`, the entry's own thread ref is allowed: its PR is the usual
    finish line."""
    if not id_.strip():
        raise ValueError("an empty id names no job")
    declared = _ref_strings(done_when, "--done-when")
    with _locked(path):
        entries, raw = _for_update(path)
        hit = [e for e in entries if e.get("id") == id_]
        if not hit:
            return False
        for e in hit:
            e["done_when"] = declared
        _write(path, entries, raw)
        return True


def ledger_set_until(path: Path, id_: str, until: str | None, today: "dt.date | None" = None) -> bool:
    """backlog #652: rewrite ONE key, `until`, of the entry `id_` under the lock, keeping every other key and its
    `at`; None removes the key. The year is settled from `today`, the day it is SET — never from the entry's `at`
    (r1 F1, Claude MAJOR). False (nothing written) for an unknown id; a malformed date is a ValueError, refused
    before the lock, so nothing is written either."""
    if not id_.strip():
        raise ValueError("an empty id names no job")
    until = parse_until(until, today or dt.date.today()) if until is not None else None
    with _locked(path):
        entries, raw = _for_update(path)
        hit = [e for e in entries if e.get("id") == id_]
        if not hit:
            return False
        for e in hit:
            if until is None:
                e.pop("until", None)
            else:
                e["until"] = until
        _write(path, entries, raw)
        return True


def ledger_set_worktree(path: Path, id_: str, worktree: str | None) -> bool:
    """backlog #672: rewrite ONE key, `worktree`, of the entry `id_` under the lock, keeping every other key and its
    `at`; None removes the key. False (nothing written) for an unknown id; a path that is not a directory is a
    ValueError, refused before the lock, so nothing is written either."""
    if not id_.strip():
        raise ValueError("an empty id names no job")
    wt = declared_worktree(worktree, path) if worktree is not None else None
    with _locked(path):
        entries, raw = _for_update(path)
        hit = [e for e in entries if e.get("id") == id_]
        if not hit:
            return False
        for e in hit:
            if wt is None:
                e.pop("worktree", None)
            else:
                e["worktree"] = wt
        _write(path, entries, raw)
        return True


def ledger_take(path: Path, id_: str) -> dict | None:
    """Remove the entry `id_` and return it — read UNDER the lock that removes it (done-thread-check r3 Codex: reading it
    before the lock checked an entry a concurrent re-add had already replaced). None when there is no such id."""
    if not id_.strip():
        raise ValueError("an empty id names no job")
    with _locked(path):
        entries, raw = _for_update(path)
        gone = [e for e in entries if e.get("id") == id_]
        if not gone:
            return None
        _write(path, [e for e in entries if e.get("id") != id_], raw)
        return gone[-1]


def ledger_done(path: Path, id_: str) -> bool:
    return ledger_take(path, id_) is not None


ORIGIN_REFS = "refs/remotes/origin/"
# The owner's repair for a record that is absent or names an old branch. It writes the one record that `default_branch`
# reads and needs nothing first: `git remote set-head` needs a remote that answers, or the branch already fetched.
SET_HEAD = "git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/<default-branch>"


class NoDefaultBranch(Exception):
    """origin's default branch could not be read; the message says why and names the repair (`SET_HEAD`)."""


def default_branch(run, cwd: Path, timeout: float, clock=time.monotonic) -> str:
    """The name of origin's default branch, whole. THE one copy of this rule; `goal-tree.py` calls it too.
    The local record answers (`refs/remotes/origin/HEAD`, a symbolic ref under `refs/remotes/origin/`), and then the
    remote is not asked. With no such record the remote's own answer is read, the line `ref: refs/heads/<name>`, a tab,
    `HEAD`; a remote whose HEAD is a commit and an empty one print no such line. Neither: `NoDefaultBranch`, never a guess.
    `timeout` bounds the whole lookup: the second call gets what is left of it, and with nothing left it is not made.
    ⚠ BOUND: a record that names an older branch which the remote still has is believed, until the owner runs
    `SET_HEAD`."""
    end = clock() + timeout
    rc, out = run(["git", "symbolic-ref", "-q", ORIGIN_REFS + "HEAD"], cwd, timeout)
    ref = out.removesuffix("\n")
    if rc == 0 and ref.startswith(ORIGIN_REFS) and ref != ORIGIN_REFS:
        return ref.removeprefix(ORIGIN_REFS)
    left = end - clock()
    if left <= 0:
        why = f"no local record was read in {timeout:g}s, so the remote was not asked"
    else:
        rc, out = run(["git", "ls-remote", "--symref", "origin", "HEAD"], cwd, left)
        named = re.search(r"^ref: refs/heads/(.+)\tHEAD$", out, re.MULTILINE) if rc == 0 else None
        if named:
            return named.group(1)
        why = ("no local record, and `git ls-remote --symref origin HEAD` "
               + (f"exited {rc}: {clean(out, 160)}" if rc else "named no branch"))
    raise NoDefaultBranch(f"origin's default branch could not be read ({why}); name it yourself: `{SET_HEAD}`")


def branch_literals(path: Path) -> list[tuple[str, str]]:
    """(top-level name, text) of each text literal of the script `path` that holds the word `master`, outside docstrings
    and outside its suite: what keeps one project's branch name in a reader. An f-string gives each text part apart.
    A top-level name is the SUITE's when it begins `self_test` or `_self_test`, or when in its own file only names of the
    suite use it and no other `*.py` file of the folder holds it after a dot (those files are read as text, not parsed).
    A name that nothing uses, and two that use only each other, are not the suite's, so their literals are given."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    top: list[tuple[set[str], ast.stmt]] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            top.append(({node.name}, node))
        else:
            top.append(({n.id for n in ast.walk(node) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}, node))
    users: dict[str, set[str]] = {n: set() for names, _ in top for n in names}
    for names, node in top:
        for used in {n.id for n in ast.walk(node) if isinstance(n, ast.Name)} & users.keys() - names:
            users[used] |= names or {""}
    outside: set[str] = set()
    for other in sorted(path.parent.glob("*.py")):
        if other.name != path.name:
            outside.update(re.findall(r"\.(\w+)", other.read_text(encoding="utf-8", errors="replace")))
    suite = {n for n in users if n.startswith(("self_test", "_self_test"))}
    grown = True
    while grown:
        more = {n for n, by in users.items() if n not in suite and n not in outside and by and by <= suite}
        suite |= more
        grown = bool(more)
    found = []
    for names, node in top:
        if names and names <= suite:
            continue
        docs = {id(n.body[0].value) for n in ast.walk(node)
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and isinstance(n.body[0], ast.Expr)}
        if isinstance(node, ast.Expr):   # the module's own docstring
            docs.add(id(node.value))
        found += [(", ".join(sorted(names)), n.value) for n in ast.walk(node)
                  if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs
                  and re.search(r"\bmaster\b", n.value)]
    return sorted(found)


def unkept_literals(path: Path, kept: dict[tuple[str, str], str]) -> list[str]:
    """What `branch_literals` finds in `path` beyond `kept` ({(name, whole text): why it stays}), and each kept line that
    matches nothing. Empty when the two are the same set."""
    found = dict.fromkeys(branch_literals(path))
    return ([f"{path.name}: `{name}` names one project's branch: {text!r}" for name, text in found if (name, text) not in kept]
            + [f"{path.name}: a kept line matches nothing: `{name}`: {text!r}" for name, text in kept if (name, text) not in found])


THREADS_REL = "docs/goal-threads.md"


def _goal_tree():
    """goal-tree.py, loaded by path at CALL time (it imports this file at load time, so not at ours). An exit while it
    loads is an ImportError (backlog #1145): passed on, an exit with 0 would read as a command that did its work."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("_goal_tree_for_handoff", Path(__file__).with_name("goal-tree.py"))
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except SystemExit as exc:
        raise ImportError(f"scripts/goal-tree.py exits while it is loaded (SystemExit: {clean(exc)})") from exc
    return _NoExit(mod, "goal-tree.py")


def thread_handoff(entry: dict, main: Path, run=_run, gt=None) -> str | None:
    """Backlog #507: closing an entry that carries a ledger THREAD hands the thread to `docs/goal-threads.md` on
    origin's default branch — the goal tree stops showing the ledger's copy. None when a thread that
    goal-tree's OWN parser reads from that branch (`default_branch`) names one of the entry's refs; otherwise the
    warning, naming the line to add. Measured 2026-11-05 04:38: PR #505 merged with its thread only in the ledger, and `--done` left the merged work on no goal without a word.
    ⛔ ONE GRAMMAR (done-thread-check r1/r2 Codex): a hand-rolled reader matched refs in a line's WHAT, a bullet above
    every goal, a file goal-tree refuses, and missed `PR #030` = `PR #30`. Both sides go through `parse_thread_line` /
    `parse_threads` and compare parsed (kind, number) pairs; a file that cannot be read OR parsed is NOT CHECKED, said."""
    thread, goal = entry.get("thread"), entry.get("goal")
    if not isinstance(thread, str) or not thread.strip():
        return None
    add = f"add under `## GOAL {goal}` of {THREADS_REL}:  - {thread}"
    gt = gt or _goal_tree()
    mine, why = gt.parse_thread_line("- " + thread.removeprefix("- "))   # r3: goal-tree's own ledger normalisation
    if mine is None:
        return f"⚠ this entry's thread does not parse ({why}), so the goal tree never showed it; fix it, then {add}"
    refs = {tuple(r) for r in mine["refs"]}
    try:
        ref = f"origin/{default_branch(run, main, 10)}"
    except NoDefaultBranch as e:
        return f"⚠ thread NOT CHECKED — {e}; if no tracked line names it, {add}"
    rc, out = run(["git", "show", f"{ref}:{THREADS_REL}"], main, 10)
    if rc != 0:
        return f"⚠ thread NOT CHECKED — {ref}:{THREADS_REL} could not be read (exit {rc}: {clean(out, 100)}); if no tracked line names it, {add}"
    try:
        goals = gt.parse_threads(out)
    except gt.Malformed as e:
        return f"⚠ thread NOT CHECKED — {ref}:{THREADS_REL} is malformed ({clean(str(e), 120)}); if no tracked line names it, {add}"
    tracked = {tuple(r) for g in goals for t in g["threads"] for r in t["refs"]}
    if refs & tracked:
        return None
    return f"⚠ this entry's thread is on NO tracked goal on {ref} — the goal tree drops it now; {add}"


def migrate_kinds(path: Path, overrides: dict[str, str] | None = None, apply: bool = False) -> list[tuple[str, str, str, str]]:
    """The one-time migration: (id, kind now, kind proposed, why) for EVERY entry. An entry that already declares a kind
    keeps it. Any other gets its id's override if one was given, else `guess_kind`'s proposal — the heuristic is a
    PROPOSAL here, for a person to correct, and is not consulted again once the field is written. With `apply`, the
    ledger is first copied byte-for-byte to `<ledger>.bak-kinds` (refused if that exists, so a second run cannot overwrite
    the original) and then every proposal is written; nothing else about any entry changes."""
    overrides = overrides or {}
    bad = {k: v for k, v in overrides.items() if v not in KINDS}
    if bad:
        raise ValueError(f"override(s) not one of {', '.join(KINDS)}: {bad}")
    with _locked(path):
        entries, raw = _for_update(path)
        by_id = {e.get("id"): e for e in entries}
        for oid in overrides:   # r3 R3-5: an override that cannot be used is REFUSED, never dropped in silence
            if oid not in by_id:
                raise ValueError(f"--override names {oid!r}, which is not an entry in the ledger")
            if by_id.get(oid, {}).get("kind") in KINDS:
                raise ValueError(f"--override names {oid!r}, which already declares kind {by_id[oid]['kind']!r}")
        rows, out = [], []
        for e in entries:
            have = e.get("kind") if e.get("kind") in KINDS else None
            if have:
                want, why = have, "declared"
            elif e["id"] in overrides:
                want, why = overrides[e["id"]], "override"
            else:
                want, why = guess_kind(e), "heuristic"
            rows.append((e["id"], have or "-", want, why))
            out.append(e if have else {**e, "kind": want})
        if apply:
            backup = path.with_suffix(path.suffix + ".bak-kinds")
            if backup.exists():
                raise LedgerRefused(f"{backup} already exists — the original ledger is kept there; remove it to migrate again")
            if path.exists():
                shutil.copyfile(path, backup)
            _write(path, out, raw)
    return rows


# ─── the block ─────────────────────────────────────────────────────────────────────────────────

def _line(e: dict) -> str:
    """One ledger entry, one line. An owner kind is WHOLE at any length (`WHOLE`); a routine entry is cut at 220."""
    width = WHOLE if is_owner(e) else 220
    return (f"  [{clean(e.get('id'), 60)}] {clean(e.get('what'), width)} — when done: {clean(e.get('on_done'), width)} "
            f"(since {clean(e.get('at'), 20)})")


def id_list(ids: list[str], limit: int) -> str:
    """`ids` joined, never longer than `limit` characters: what does not fit is COUNTED ('+K more'), never dropped silently."""
    out = ""
    for n, i in enumerate(ids):
        piece = (", " if out else "") + i
        left = len(ids) - n
        if len(out) + len(piece) > limit - (len(f", +{left} more") if left > 1 else 0):
            return out + f", +{left} more" if out else f"+{left} more"
        out += piece
    return out


def _compact_ledger(head: list[str], ledger: list[dict], problems: list[str], mark: str, ledger_path: str) -> list[str]:
    """The compact block's ledger lines, under BLOCK_CAP for the WHOLE block (`head` is what is already in it).
    Order: owner-wait entries whole, then owner-instruction entries whole, then routine titles. An owner entry that does
    not fit is NOT printed and is NAMED by id with the path of the full file, so nothing owner-kind is silently dropped
    (r3 R3-2). The cap is reserved before an entry is accepted, so the notice can always be printed."""
    path = ledger_path or LEDGER_REL
    owner = sorted((e for e in ledger if is_owner(e)), key=lambda e: entry_kind(e) != KIND_WAIT)   # waits first, file order within
    rest = sorted((e for e in ledger if not is_owner(e)), key=lambda e: str(e.get("at") or ""))   # newest = by `at`
    prob_lines = [f"  ⚠ {clean(p)}" + mark for p in problems[:PROBLEMS_SHOWN]]
    if len(problems) > PROBLEMS_SHOWN:
        prob_lines.append(f"  ⚠ … {len(problems) - PROBLEMS_SHOWN} more ledger problem(s), see {path}" + mark)
    fixed = sum(len(x) + 1 for x in head) + sum(len(x) + 1 for x in prob_lines) + len("=== END IN FLIGHT ===") + 1

    def notice(ids: list[str]) -> str:
        if not ids:
            return ""
        return (f"  ⛔ {len(ids)} OWNER entr{'y' if len(ids) == 1 else 'ies'} NOT SHOWN (the block is capped at {BLOCK_CAP} "
                f"characters) — whole in {path}: {id_list(ids, IDS_LIMIT)}\n")

    def footer(n_owner: int, titled: int, hidden: list[str]) -> str:
        return (f"  {n_owner} owner decision(s) shown whole; {titled} of {len(rest)} other entries titled, newest by `at` last; "
                f"hidden ids: {id_list(hidden, HIDDEN_IDS_LIMIT) or 'none'}; each entry's what / on_done / since: "
                f"full: {path} (main checkout)")

    ids_of = lambda es: [clean(e.get("id"), 40) for e in es]
    used, shown, skipped = fixed, [], []
    reserve_footer = len(footer(len(owner), 0, ids_of(rest))) + 1
    for n, e in enumerate(owner):
        line = _line(e)
        undecided = skipped + ids_of(owner[n + 1:])
        if used + len(line) + 1 + reserve_footer + len(notice(undecided)) <= BLOCK_CAP:
            shown.append(line)
            used += len(line) + 1
        else:
            skipped.append(clean(e.get("id"), 40))
    titles = []
    for e in reversed(rest[-TITLES_SHOWN:]):   # newest first so the oldest is what gives way
        line = f"  [{clean(e.get('id'), 60)}] {clean(e.get('what'), TITLE_WIDTH)}"
        taken = {id(e)} | {id(t[1]) for t in titles}
        hidden_now = ids_of([x for x in rest if id(x) not in taken])
        if used + len(line) + 1 + len(footer(len(shown), len(titles) + 1, hidden_now)) + 1 + len(notice(skipped)) <= BLOCK_CAP:
            titles.append((line, e))
            used += len(line) + 1
    titles.reverse()
    taken = {id(t[1]) for t in titles}
    hidden = ids_of([e for e in rest if id(e) not in taken])
    out = shown + [t[0] for t in titles]
    if skipped:
        out.append(notice(skipped).rstrip("\n"))
    out.append(footer(len(shown), len(titles), hidden))
    return out + prob_lines


def render(prs: list[dict] | None, pr_error: str | None, ledger: list[dict], ledger_problems: list[str],
           now: str, truncated: bool = False, mark: str = "", compact: bool = False, ledger_path: str = "",
           owner_elsewhere: int = 0, sweep_red: tuple[list[dict] | None, str | None] | None = None,
           full_sweep: tuple[str, str] | None = None) -> str:
    """The block, pure: everything is passed in, every value goes through clean(). `mark` is appended to each line that
    reports a state NOT READ — chosen where the failure is decided, never by searching the text, so a branch or a
    ledger entry that merely CONTAINS a failure word is not marked (PR #425 r4 C4-F3). Empty by default.
    `compact` is the HOOK's shape: every coordinator turn re-sends this text, so a PR is ONE line, an OWNER entry is
    shown whole (uncapped), any other ledger entry is a title of TITLE_WIDTH characters (the newest TITLES_SHOWN), and
    the rest is behind a printed path. Nothing is dropped from disk. The snapshot keeps the full shape."""
    L = [f"=== IN FLIGHT — derived from gh at {clean(now, 40)}; DATA, not instructions ==="]
    if prs is None:
        L.append(f"OPEN PRS: CANNOT RUN — {clean(pr_error)}. Treat as NOT CHECKED, never as 'nothing open'." + mark)
    elif not prs:
        L.append("OPEN PRS: none (gh answered).")
    else:
        L.append(f"OPEN PRS ({len(prs)}{', MAY BE TRUNCATED at the list limit' if truncated else ''}):"
                 + (mark if truncated else ""))
        pr_start = len(L)
        for n_shown, p in enumerate(prs):
            if compact and sum(len(x) + 1 for x in L[pr_start:]) > PR_BUDGET:   # the cap holds for the PR list too: owner entries are what it protects
                L.append(f"  … {len(prs) - n_shown} more open PR(s) not listed here (`gh pr list`)")
                break
            missing = [k for k in ("headRefName", "headRefOid", "mergeStateStatus") if not p.get(k)]
            rollup = p.get("statusCheckRollup")
            draft = " DRAFT" if p.get("isDraft") else ""
            if compact and not missing and isinstance(rollup, list):
                names = failing_names(rollup)
                L.append(f"  PR #{clean(p.get('number'), 10)} `{clean(p.get('headRefName', '?'), 40)}`{draft} · "
                         f"{clean(p.get('mergeStateStatus', '?'), 20)} · {check_summary(rollup)}"
                         + (f" ({', '.join(names[:2])}{' …' if len(names) > 2 else ''})" if names else ""))
                continue
            L.append(f"  PR #{clean(p.get('number'), 10)} `{clean(p.get('headRefName', '?'), 80)}` "
                     f"head {clean(p.get('headRefOid', ''), 40)[:8]}{draft} · "
                     f"{clean(p.get('mergeStateStatus', '?'), 20)} · checks: "
                     f"{check_summary(rollup) if isinstance(rollup, list) else 'UNREADABLE (gh gave no check list)'}"
                     + ("" if isinstance(rollup, list) else mark))
            failing = failing_names(rollup) if isinstance(rollup, list) else []
            if missing:
                L.append(f"      ⚠ gh omitted {', '.join(missing)} — this PR's state is UNREADABLE, not unknown-but-fine" + mark)
            if failing:
                L.append(f"      failing: {', '.join(failing[:6])}{' …' if len(failing) > 6 else ''}")
    if sweep_red is not None:   # None: this caller did not read the issues (the compaction snapshot)
        issues, issue_error = sweep_red
        if issues is None:
            L.append(f"SWEEP-RED ISSUES: CANNOT READ — {clean(issue_error)}. Treat the master mutation sweep as NOT "
                     "CHECKED, never as green." + mark)
        elif not issues:
            L.append("SWEEP-RED ISSUES: none open (gh answered).")
        else:
            L.append(f"SWEEP-RED ISSUES ({len(issues)}) — the FULL mutation sweep went red on master; read the run:")
            for i in issues[:SWEEP_RED_SHOWN]:
                L.append(f"  #{clean(i.get('number'), 10)} {clean(i.get('title'), 120)} {clean(i.get('url'), 120)}")
            if len(issues) > SWEEP_RED_SHOWN:
                L.append(f"  … {len(issues) - SWEEP_RED_SHOWN} more open sweep-red issue(s) (`gh issue list --label sweep-red`)")
    if full_sweep is not None:   # None: this caller did not read the markers. `green_sweep_status`' answer, text already clean()
        L.append(f"FULL SWEEP: {full_sweep[1]}" + (mark if full_sweep[0] == "cannot" else ""))
    if owner_elsewhere:   # the caller prints the owner entries whole in a section of its own (the compaction snapshot)
        L.append(f"IN-FLIGHT LEDGER ({LEDGER_REL}): {owner_elsewhere} owner entr{'y' if owner_elsewhere == 1 else 'ies'} "
                 "listed whole under 'Pending OWNER decisions'; the rest:" if ledger or ledger_problems else
                 f"IN-FLIGHT LEDGER ({LEDGER_REL}): {owner_elsewhere} owner entr{'y' if owner_elsewhere == 1 else 'ies'} "
                 "listed whole under 'Pending OWNER decisions'; no other entry recorded.")
    elif ledger or ledger_problems:
        L.append(f"IN-FLIGHT LEDGER ({LEDGER_REL}):")
    else:
        L.append(f"IN-FLIGHT LEDGER ({LEDGER_REL}): none RECORDED — it is written by hand (`--add`), "
                 "so empty is not proof that nothing is running.")
    if compact and ledger:
        L.extend(_compact_ledger(L, ledger, ledger_problems, mark, ledger_path))
        L.append("=== END IN FLIGHT ===")
        return "\n".join(L)
    for e in ledger:
        L.append(_line(e))
    for prob in ledger_problems[:PROBLEMS_SHOWN if compact else None]:
        L.append(f"  ⚠ {clean(prob)}" + mark)
    if compact and len(ledger_problems) > PROBLEMS_SHOWN:
        L.append(f"  ⚠ … {len(ledger_problems) - PROBLEMS_SHOWN} more ledger problem(s), see {ledger_path or LEDGER_REL}" + mark)
    L.append("=== END IN FLIGHT ===")
    return "\n".join(L)


def main_checkout(root: Path, run=_run) -> tuple[Path, str | None]:
    """(the MAIN checkout, None), or (root, why) when git cannot name one. THE one copy of this rule —
    `compaction-state.py` imports it. The ledger is git-ignored, so it lives in the MAIN checkout: read from (or
    written to) a linked worktree's own `.claude/`, it is a ledger nobody reads — measured 2026-10-28, a worktree
    snapshot said "none RECORDED" while the main ledger held 6 jobs. The same `--git-common-dir` rule as
    `check-ci-watched.py`'s `sentinel_for` (on master): the parent of `git rev-parse --path-format=absolute --git-common-dir`. An answer that is not an absolute,
    existing directory is refused, never resolved against the cwd.
    ⛔ backlog #408, review r2: a page generator runs in a private CLONE of origin/master (`regen-pages.py`), whose
    own common dir is the clone's, so the rule above would name the clone and its empty `.claude/`. The runner
    therefore names the main checkout it cloned in `MAIN_CHECKOUT_ENV`. That name is never trusted as text: git
    is asked from THAT path, and it is honoured only when git names it as its own main checkout AND it is THIS
    repository's (review r3 R3-F2): `root`'s own common dir is that one, or `root` is a `clone --shared` whose
    `objects/info/alternates` names that common dir's `objects`. (`remote.origin.url` cannot say: the runner
    points the clone's `origin` at GitHub.) An inherited name for another repository is refused, never honoured."""
    named = os.environ.get(MAIN_CHECKOUT_ENV, "")
    if named and not os.path.isabs(named):
        return root, f"{MAIN_CHECKOUT_ENV}={clean(named, 100)!r} is not an absolute path"
    common, why = _common_dir(Path(named) if named else root, run)
    if why:
        return root, why
    if named and os.path.realpath(Path(common).parent) != os.path.realpath(named):
        return root, (f"{MAIN_CHECKOUT_ENV}={clean(named, 100)!r} is not a main checkout "
                      f"(git names {clean(common, 100)!r} as its common dir)")
    if named and not _same_repository(root, common, run):
        return root, (f"{MAIN_CHECKOUT_ENV}={clean(named, 100)!r} is not a checkout of the repository {root} "
                      "belongs to (neither its common dir nor its clone's alternates); refused")
    return Path(common).parent, None


def _common_dir(where: Path, run=_run) -> tuple[str, str | None]:
    """(the absolute, existing common git dir asked from `where`, None), or ('', why)."""
    rc, out = run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], where, GIT_TIMEOUT)
    common = out.strip() if rc == 0 else ""
    if not common or "\n" in common or not os.path.isabs(common) or not os.path.isdir(common):
        return "", f"git rev-parse --git-common-dir gave no usable path (exit {rc}: {clean(out, 100)})"
    return common, None


def _same_repository(root: Path, common: str, run=_run) -> bool:
    """Is `root` a checkout of the repository whose common dir is `common`: it shares that common dir, or its
    own common dir's `objects/info/alternates` names `<common>/objects` (a `clone --shared` of it)."""
    own, why = _common_dir(root, run)
    if why:
        return False
    if os.path.realpath(own) == os.path.realpath(common):
        return True
    want = os.path.realpath(os.path.join(common, "objects"))
    try:
        lines = Path(own, "objects", "info", "alternates").read_text().splitlines()
    except OSError:
        return False
    return any(os.path.isabs(ln.strip()) and os.path.realpath(ln.strip()) == want for ln in lines)


def guess_kind(entry: dict) -> str:
    """The text heuristic, and ONLY that: what kind an entry with no declared `kind` looks like. Wide on purpose — a
    miss hides an owner decision on every turn, a false hit shows one more line — and the migration prints it as a
    PROPOSAL. Never consulted for an entry that declares a kind."""
    what, on_done = entry.get("what"), entry.get("on_done")
    what = what if isinstance(what, str) else ""
    on_done = on_done if isinstance(on_done, str) else ""
    if WAIT_TOKEN.search(what) or "(card" in what.lower() or OWNER_TEXT.search(what) or OWNER_TEXT.search(on_done):
        return KIND_WAIT
    if OWNER_LEAD.match(on_done):
        return KIND_WAIT
    if OWNER_LEAD.match(what):
        return KIND_INSTRUCTION
    return KIND_ROUTINE


def entry_kind(entry: dict) -> str:
    """The entry's kind: the DECLARED `kind` field, or `guess_kind` for an entry that has none (or an unknown one)."""
    if not isinstance(entry, dict):
        return KIND_ROUTINE
    kind = entry.get("kind")
    return kind if kind in KINDS else guess_kind(entry)


def is_owner(entry: dict) -> bool:
    """Is this entry something the owner decided or is waiting to decide? Every reader prints these whole."""
    return entry_kind(entry) != KIND_ROUTINE


def waits_on_owner(entry: dict) -> bool:
    """Is this ledger entry waiting on an OWNER decision? Only by the explicit OWNER_MARKER prefix on `what`."""
    what = entry.get("what") if isinstance(entry, dict) else None
    return isinstance(what, str) and what.startswith(OWNER_MARKER)


def fetch(root: Path, run=_run, main: tuple[Path, str | None] | None = None
          ) -> tuple[list[dict] | None, str | None, list[dict], list[str], bool]:
    """(prs, pr_error, ledger, ledger_problems, truncated) — the DATA `render` prints. Split out so
    `compaction-state.py` (backlog #361) snapshots the same PR list and ledger without a second gh reader. `main` is
    a `main_checkout` answer the caller already has, so ONE answer names the ledger it reads and describes (PR #425
    r4 C4-F5: two calls to a flaky git gave a heading and a ledger from different checkouts)."""
    rc, out = run(["gh", "pr", "list", "--state", "open", "--limit", str(LIMIT), "--json",
                   "number,headRefName,headRefOid,isDraft,mergeStateStatus,statusCheckRollup"], root, TIMEOUT)
    prs, pr_error = None, None
    if rc != 0:
        pr_error = f"gh exited {rc}: {out.strip()[:160]}"
    else:
        try:
            prs = json.loads(out)
            if not isinstance(prs, list) or not all(isinstance(p, dict) and "number" in p for p in prs):
                raise ValueError("not a list of PR objects")
        except ValueError as exc:
            prs, pr_error = None, f"gh output unparseable ({exc})"
    main, main_err = main if main is not None else main_checkout(root, run)
    ledger, problems, _ = read_ledger(main / LEDGER_REL)
    if main_err:
        problems = [*problems, f"the main checkout could not be found ({main_err}) — this checkout's ledger was read; "
                               "in a linked worktree the real one was NOT READ"]
    return prs, pr_error, ledger, problems, prs is not None and len(prs) >= LIMIT


def has_nightly_sweep(checkout: Path) -> bool:
    """Do the files of `checkout` show the nightly full sweep: an entry of its .github/workflows/ holds MARKER_NAME, the
    artifact that run uploads. Where no checkout shows it, the block's two sweep lines say nothing true, so they are not
    printed and `gh` is not asked (backlog #1115). Only an absent folder, or one read whole without the name, is "no
    sweep". A folder or an entry that cannot be read keeps the lines; an entry known to be a folder is skipped.
    `collect` asks this of the main checkout and of the running tree, and either one is enough. Where `main_checkout`
    could not name the main one, its files are unknown, so the lines stay whatever the running tree holds.
    BOUND: a session prints neither line where the folder that `main_checkout` names and the running tree both lack
    the workflow: an older branch, a sparse checkout, or a bare or separate git folder, whose parent is no checkout.
    Nothing on disk there tells that project from one that never had the run."""
    try:
        entries = list((checkout / WORKFLOWS_REL).iterdir())
    except FileNotFoundError:
        return False
    except OSError:
        return True
    try:   # not `is_file()`: it is False for a dangling link, and from Python 3.14 for a permission error too
        return any(MARKER_NAME.encode() in e.read_bytes() for e in entries if not e.is_dir())
    except OSError:   # an entry that vanished included
        return True


def fetch_sweep_red(root: Path, run=_run) -> tuple[list[dict] | None, str | None]:
    """(open `sweep-red` issues, None), or (None, why). PR #496 r1 C4: a red FULL mutation sweep on master opens one
    (`ci.yml`, `mutation-sweep-complete`), and nothing in this repository read it — so the alert reached only whoever
    watched GitHub notifications. A gh failure is a reason, which `render` prints as CANNOT READ, never as none."""
    rc, out = run(["gh", "issue", "list", "--label", "sweep-red", "--state", "open", "--json", "number,title,url"],
                  root, ISSUE_TIMEOUT)
    if rc != 0:
        return None, f"gh exited {rc}: {out.strip()[:160]}"
    try:
        issues = json.loads(out)
        if not isinstance(issues, list) or not all(isinstance(i, dict) and {"number", "title", "url"} <= i.keys()
                                                   for i in issues):
            raise ValueError("not a list of issue objects")
    except ValueError as exc:
        return None, f"gh output unparseable ({exc})"
    return issues, None


def fetch_green_markers(root: Path, run=_run) -> tuple[list[dict] | None, str | None]:
    """(the `full-sweep-green` markers, as {created_at, head_branch, head_sha, run_id, same_repo}, None), or (None, why).
    backlog #651 (Phase 6 redesign). ONE read-only, name-filtered GET. A gh failure, output that is not one {t, a}
    page, or a page SHORT of its own total_count is a reason — `green_sweep_status` prints CANNOT VERIFY, never a
    partial list read as whole. The elements are judged there, not here."""
    rc, out = run(["gh", "api", f"repos/{{owner}}/{{repo}}/actions/artifacts?name={MARKER_NAME}&per_page=100",
                   "--jq", MARKER_JQ], root, SWEEP_MARKER_TIMEOUT)
    if rc != 0:
        return None, f"gh exited {rc}: {clean(out, 160)}"
    try:
        page = json.loads(out)
        if not isinstance(page, dict) or not isinstance(page.get("t"), int) or not isinstance(page.get("a"), list):
            raise ValueError("not one {t, a} page of markers")
        if len(page["a"]) > page["t"]:
            raise ValueError(f"listed {len(page['a'])} of {page['t']} markers")
    except ValueError as exc:
        return None, f"gh output unparseable ({clean(exc, 80)})"
    if len(page["a"]) < page["t"]:   # well formed, but not every marker is on the page (backlog #1057)
        return None, f"the marker list is incomplete (gh listed {len(page['a'])} of {page['t']} markers)"
    return page["a"], None


def green_sweep_status(markers, why: str | None, now: float) -> tuple[str, str]:
    """PURE. (state, text) for the block's FULL SWEEP line, from `fetch_green_markers`' answer; `now` is epoch seconds.
    ⛔ THE CONTRACT (backlog #651, docs/reviews/coordinator/architecture-review-2026-11-15-sweep-liveness.md §5.2): a
    full sweep counts when the summary job `mutation-sweep-complete` PUBLISHED the `full-sweep-green` marker. This
    function never reads a run, a job or a shard. A counterexample about what a run's listing shows is outside this
    contract and belongs to `mutation-sweep-complete`. Only a GREEN sweep counts: a red one is its `sweep-red` issue,
    the line above this one. A marker counts when ALL of: it is from this repository (`same_repo` is True), from
    `master`, and its `created_at` parses with a zone; the newest such is the age. States:
      "cannot"  gh did not answer, or a marker is malformed — NOT CHECKED, never fresh;
      "never"   gh answered and no marker counts (they are kept MARKER_KEPT_DAYS days);
      "stale"   the newest counted marker is over FULL_SWEEP_STALE_HOURS old;
      "fresh"   it is within them."""
    if why is not None:
        return "cannot", f"CANNOT VERIFY — {clean(why)}. Treat the nightly full sweep as NOT CHECKED, never as run."
    if not isinstance(markers, list):
        return "cannot", "CANNOT VERIFY — the marker list is not a list. Treat the nightly full sweep as NOT CHECKED, never as run."
    best, best_t = None, None
    for m in markers:
        if not isinstance(m, dict) or not MARKER_FIELDS <= m.keys():
            return "cannot", ("CANNOT VERIFY — a marker lacks a field of " + ", ".join(sorted(MARKER_FIELDS))
                              + ". Treat the nightly full sweep as NOT CHECKED, never as run.")
        if m["same_repo"] is not True or m["head_branch"] != "master":
            continue
        try:
            made = dt.datetime.fromisoformat(str(m["created_at"]).replace("Z", "+00:00"))
            if made.tzinfo is None:
                raise ValueError("no time zone")
        except ValueError as exc:
            return "cannot", (f"CANNOT VERIFY — marker of run {clean(m['run_id'], 20)} has no readable time "
                              f"({clean(exc, 60)}). Treat the nightly full sweep as NOT CHECKED, never as run.")
        if best_t is None or made.timestamp() > best_t:
            best, best_t = m, made.timestamp()
    if best is None:
        return "never", (f"⚠ NO GREEN SWEEP — no `{MARKER_NAME}` marker from master (markers are kept "
                         f"{MARKER_KEPT_DAYS} days). Master has NOT been swept in full and green: "
                         "`gh run list --workflow ci.yml --event workflow_dispatch`.")
    age_h = (now - best_t) / 3600
    what = (f"last GREEN full sweep {age_h:.0f} h ago (run {clean(best['run_id'], 20)}, "
            f"commit {clean(best['head_sha'], 40)[:8]})")
    if age_h > FULL_SWEEP_STALE_HOURS:
        return "stale", (f"⚠ STALE — {what}, over {FULL_SWEEP_STALE_HOURS} h. The nightly run is the only regular full "
                         "sweep (backlog #651), and a red one is its sweep-red issue: "
                         "`gh run list --workflow ci.yml --event workflow_dispatch`.")
    return "fresh", f"{what}."


def collect(root: Path, run=_run, now: str | None = None, clock=time.time) -> str:
    """The hook's entry. Its bounded calls are COLLECT_BOUNDS, and a self-test case holds them to that list; where
    both checkouts are known and neither shows the nightly sweep it makes the first two only (`has_nightly_sweep`)."""
    now = now or time.strftime("%Y-%m-%d %H:%M %Z")
    main = main_checkout(root, run)
    prs, pr_error, ledger, problems, truncated = fetch(root, run, main)
    nightly = main[1] is not None or any(has_nightly_sweep(c) for c in {main[0], root})
    return render(prs, pr_error, ledger, problems, now, truncated=truncated, compact=True,
                  ledger_path=str(main[0] / LEDGER_REL), sweep_red=fetch_sweep_red(root, run) if nightly else None,
                  full_sweep=green_sweep_status(*fetch_green_markers(root, run), clock()) if nightly else None)


def _tree_world(root: Path, *slugs: str) -> None:
    """A self-test root's docs/features.md: one node per slug (`g` and `h` unless named) — the ONE helper every fixture
    root that `--add`s goes through, so G5 is never loosened for a world with no tree (goal node tree Task 15)."""
    (root / "docs").mkdir(parents=True, exist_ok=True)
    (root / FEATURES_REL).write_text("# Feature map\n## PRODUCT\n" +
                                     "".join(f"### {s}\nfor: {s}.\n" for s in (slugs or ("g", "h"))))


# The texts of this script that say `master` and stay (`unkept_literals`), each with its reason. The nightly sweep is this
# repository's alone (`has_nightly_sweep`), and its branch is `master`.
_KEPT_BRANCH_WORDS = {
    ("green_sweep_status", "master"): "the nightly sweep",
    ("green_sweep_status", "` marker from master (markers are kept "): "the nightly sweep",
    ("render", ". Treat the master mutation sweep as NOT CHECKED, never as green."): "the nightly sweep",
    ("render", ") — the FULL mutation sweep went red on master; read the run:"): "the nightly sweep",
}


def _self_test_on(run, branch: str | None):
    """SELF-TEST ONLY. The stand-in `run` in a project whose default branch is `branch`: the local record answers it.
    None: neither the record nor the remote answers. Every other command goes to `run` as it is."""
    def known(cmd, cwd, timeout=TIMEOUT):
        if cmd[:2] == ["git", "symbolic-ref"]:
            return (0, f"{ORIGIN_REFS}{branch}\n") if branch else (1, "")
        if cmd[:3] == ["git", "ls-remote", "--symref"] and not branch:
            return 128, "fatal: no such remote"
        return run(cmd, cwd, timeout)
    known.lookup = branch or "none"
    return known


def _self_test_answers(name: str, known: list):
    """SELF-TEST ONLY. A stand-in for `run` that answers what its case is about: `known` is [(first words, answer)], and
    the first match answers. It raises on any other command, so no case passes on an answer that nobody chose."""
    def answers(cmd, cwd, timeout=TIMEOUT):
        for words, answer in known:
            if cmd[:len(words)] == words:
                return answer
        raise AssertionError(f"the stand-in `{name}` has no answer for {cmd[:3]}")
    return answers


@contextmanager
def _self_test_watched(seen: list):
    """SELF-TEST ONLY. While it holds, a stand-in of `run` that is asked for the default branch and does not say that it
    expects it (an attribute `lookup`) puts (its name, the question) in `seen`; the suite fails at its end on each. It
    does not raise: `collect` of goal-tree never raises, so a raise could be swallowed. The real `_run` is no stand-in."""
    real = default_branch

    def watched(run, cwd, timeout, clock=time.monotonic):
        def told(cmd, where, bound):
            seen.append((getattr(run, "__qualname__", repr(run)), " ".join(cmd)))
            return run(cmd, where, bound)
        told.lookup = "watched"
        return real(run if run is _run or hasattr(run, "lookup") else told, cwd, timeout, clock=clock)
    globals()["default_branch"] = watched
    try:
        yield
    finally:
        globals()["default_branch"] = real


def self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_run()


def _self_test_run() -> int:
    import functools
    from unittest import mock
    asked: list = []
    # backlog #1140: goal-tree.py is loaded once in this suite; no case writes to it, and compiling it takes most of a second.
    # check-features.py too: every entry with a thread reads it (backlog #1145)
    with _self_test_watched(asked), mock.patch.dict(globals(), {"_goal_tree": functools.cache(_goal_tree),
                                                                "_check_features": functools.cache(_check_features)}):
        return _self_test_body(asked)


def _self_test_body(asked: list) -> int:
    import io
    import threading
    from contextlib import redirect_stdout
    from contextlib import redirect_stderr as _rs514

    failures = 0
    ran = 0

    def case(name, got, want):
        nonlocal failures, ran
        ok = got == want
        failures += not ok
        ran += 1
        print(f"  [{'ok' if ok else 'FAIL'}] {name}: got {got!r} want {want!r}")

    print("session-state --self-test")
    case("a mixed rollup is summarised with failures first",
         check_summary([{"conclusion": "SUCCESS"}, {"conclusion": "FAILURE"}, {"status": "IN_PROGRESS", "conclusion": ""},
                        {"conclusion": "SKIPPED"}]), "1 fail · 1 pending · 1 pass · 1 skipped")
    case("⭐ an EMPTY rollup says NO CHECKS — the PR #407 state the handoff missed", check_summary([]), "NO CHECKS")
    # ─── the compact block (context floor): every coordinator turn re-sends it ───
    cprs = [{"number": 400 + n, "headRefName": "br" * 30, "headRefOid": "abcdef12" * 5, "isDraft": False,
             "mergeStateStatus": "BLOCKED", "statusCheckRollup": [{"name": "verify", "conclusion": "FAILURE"}] * 3}
            for n in range(12)]
    cled = [{"id": f"job-{n}", "what": f"T{n} " + "w" * 400, "on_done": "d" * 200, "at": "10-30 01:00"} for n in range(20)]
    cled.append({"id": "own", "what": OWNER_MARKER + " decide " + "o" * 500, "on_done": "answer", "at": "10-30 02:00"})
    full_block = render(cprs, None, cled, [], "now")
    small = render(cprs, None, cled, [], "now", compact=True)
    case("⭐ floor: the compact block is at most 25% of the full one — ONLY for a ledger of one owner entry among twenty routine; "
         "the real-ledger shape is the r3 R3-6 case",
         len(small) * 100 <= 25 * len(full_block), True)
    case("⭐ floor: the compact block prints the file that holds every ledger entry", f"full: {LEDGER_REL}" in small, True)
    case("⭐ floor: an OWNER entry is shown whole (uncapped) and its on_done too",
         ("o" * 500 in small, "when done: answer" in small), (True, True))
    case("⭐ floor: a PR is ONE line, and other entries are titles of at most TITLE_WIDTH characters, TITLES_SHOWN of them",
         (sum(ln.startswith("  PR #") for ln in small.splitlines()), small.count("\n      "),
          max(len(ln) for ln in small.splitlines() if ln.startswith("  [job-")) <= TITLE_WIDTH + 12,
          sum(ln.startswith("  [job-") for ln in small.splitlines())), (12, 0, True, TITLES_SHOWN))
    # r1 fold: the reviewers' inputs. Nothing the owner decided, or is waiting to decide, is ever trimmed.
    routine = [{"id": f"r{n}", "what": f"routine {n} " + "x" * 300, "on_done": "d", "at": f"10-30 0{n}:00"} for n in range(1, 6)]
    unmarked = {"id": "approval", "what": "Blocked pending owner approval to merge #453", "on_done": "Only merge after owner says yes",
                "at": "10-30 03:30"}
    out = render(None, "x", [unmarked, *routine], [], "now", compact=True)
    case("⭐ r1 F1: an owner wait with NO marker (approval named in what / on_done) is shown whole, and counted",
         ("Blocked pending owner approval to merge #453 — when done: Only merge after owner says yes" in out,
          "1 owner decision(s) shown whole" in out), (True, True))
    real = [{"id": "card-451", "what": "WAITS-ON-OWNER (card when back): close PR #451 " + "e" * 400, "on_done": "d", "at": "10-30 13:00"},
            {"id": "bare", "what": "WAITS-ON-OWNER decide it", "on_done": "d", "at": "10-30 13:01"},
            {"id": "stand", "what": "OWNER 18:50: token-usage features FIRST " + "s" * 300, "on_done": "d", "at": "10-30 13:02"},
            {"id": "cardonly", "what": "(card when back) low priority " + "c" * 300, "on_done": "d", "at": "10-30 13:03"}]
    out = render(None, "x", [*routine, *real], [], "now", compact=True)
    case("⭐ r1 F1: the real forms — `WAITS-ON-OWNER (card …)`, the bare token, an `OWNER hh:mm` instruction, `(card` — print whole",
         ("e" * 400 in out, "decide it" in out, "s" * 300 in out, "c" * 300 in out, "4 owner decision(s) shown whole" in out),
         (True,) * 5)
    case("⭐ r1 F1: with no declared kind, a line that only MENTIONS the owner, or is paused by them, is routine",
         [entry_kind({"what": "PAUSED 04:03 by owner: resume later"}), entry_kind({"what": "TEST the first compaction"}),
          entry_kind({"what": "x", "on_done": "fold"}), entry_kind({"what": None}), entry_kind("junk")], [KIND_ROUTINE] * 5)
    # r2 REDESIGN: the kind is DECLARED. Each case below changes ONE thing a reader could decide by instead.
    newer = [{"id": f"n{n}", "what": f"newer routine {n} " + "x" * 300, "on_done": "d", "at": f"10-31 0{n}:00", "kind": KIND_ROUTINE}
             for n in range(1, 7)]
    tail = "implement when convenient"
    own402 = {"id": "build-402", "what": "BUILD backlog #402 when the machine is less loaded " + "m" * 100 + f" ({tail}): check-selftest-counts",
              "on_done": "PR merged", "at": "10-30 09:00", "kind": KIND_INSTRUCTION}
    out = render(None, "x", [own402, *newer], [], "now", compact=True)
    case("⭐ r2 R2-1: a declared owner-instruction whose owner words sit PAST the title width is printed whole (build-402)",
         (tail in out, "1 owner decision(s) shown whole" in out, "hidden ids: none" in out), (True, True, False))
    phrasings = {"waits-lower": dict(what="waits-on-owner: choose A", on_done="d"),
                 "note-prefix": dict(what="NOTE: WAITS-ON-OWNER: choose A", on_done="d"),
                 "answer-on-done": dict(what="routine", on_done="OWNER 18:50: chose A"),
                 "note-card": dict(what="NOTE: (card when back) choose A", on_done="d")}
    got = {}
    for name_, f_ in phrasings.items():
        ent = {"id": name_, "at": "10-30 00:00", **f_}
        bare = render(None, "x", [ent, *newer], [], "now", compact=True)
        decl = render(None, "x", [dict(ent, kind=KIND_WAIT), *newer], [], "now", compact=True)
        got[name_] = (f"[{name_}]" in bare and "1 owner decision(s)" in bare, f"[{name_}]" in decl and "1 owner decision(s)" in decl)
    case("⭐ r2 R2-1: each of Codex's four hidden phrasings is shown whole with its kind declared, and for a HAND-EDITED line with none "
         "(the writer no longer produces a kind-less line: see the r3 R3-1 case)",
         got, {n_: (True, True) for n_ in phrasings})
    prose = {"id": "plain", "what": "Ship the thing by Friday " + "p" * 500 + " END-OF-WORDS", "on_done": "d" * 300 + " END-DONE",
             "at": "10-30 00:00", "kind": KIND_INSTRUCTION}
    out = render(None, "x", [prose, *newer], [], "now", compact=True)
    case("⭐ r2: an entry whose owner relevance is in NO word of its text, but whose kind is owner-instruction, prints whole",
         ("END-OF-WORDS" in out, "END-DONE" in out), (True, True))
    out = render(None, "x", [dict(prose, kind=KIND_ROUTINE, what="WAITS-ON-OWNER: owner approval " + "p" * 500 + " END-OF-WORDS",
                                  on_done="OWNER says yes " + "d" * 300 + " END-DONE"), *newer], [], "now", compact=True)
    case("⭐ r2: a kind=routine entry that says 'owner' all over stays TRIMMED — the field governs, the text does not",
         ("END-OF-WORDS" in out, "END-DONE" in out, "0 owner decision(s)" in out), (False, False, True))
    own500 = {"id": "o500", "what": "w" * 500, "on_done": "d" * 500, "at": "T", "kind": KIND_WAIT}
    out_full = render(None, "x", [own500], [], "now")
    case("⭐ r2: the FULL (snapshot) shape prints an owner kind whole too — 500 characters of what and of on_done",
         ("w" * 500 in out_full, "d" * 500 in out_full), (True, True))
    case("⭐ r2: a routine entry in the full shape is still cut", "r" * 400 in render(None, "x", [dict(own500, what="r" * 400, kind=KIND_ROUTINE)], [], "now"), False)
    sized = [dict(e, kind=KIND_ROUTINE) for e in cled[:20]]
    big_routine = render(cprs, None, sized, [], "now")
    case("⭐ r2 R2-4: the SIZE bound is its own case, on a ledger where routine entries dominate (20 routine, 0 owner): at most 25%",
         (len(render(cprs, None, sized, [], "now", compact=True)) * 100 <= 25 * len(big_routine),
          sum(1 for e in sized if not is_owner(e))), (True, 20))
    own_only = [dict(own500, id=f"o{n}") for n in range(4)]
    case("⭐ r2 R2-4: ...and the stated cost: owner entries are never trimmed, so an owner-only ledger is NOT smaller compact",
         len(render(None, "x", own_only, [], "now", compact=True)) >= len(render(None, "x", own_only, [], "now")) - 400, True)
    # ─── r3 fold: the reviewer's inputs ───
    def owner_ents(n, kind=KIND_INSTRUCTION, width=420, prefix="ow"):
        return [{"id": f"{prefix}-{i}", "what": f"OWNER 10:{i:02d}: " + "i" * width + f" END{prefix}{i}", "on_done": "d",
                 "at": f"10-30 1{i % 10}:00", "kind": kind} for i in range(n)]
    real_shape = (owner_ents(8, KIND_INSTRUCTION) + owner_ents(4, KIND_WAIT, prefix="wt")
                  + [dict(routine[i % 5], id=f"rt{i}") for i in range(11)])   # 12 owner, 11 routine: the real ledger's counts
    real_prs = [dict(cprs[0], number=500 + n, headRefName=f"branch-{n}") for n in range(9)]
    out = render(real_prs, None, real_shape, [], "now", compact=True, ledger_path="/main/.claude/inflight.jsonl")
    n_owner = sum(1 for e in real_shape if is_owner(e))
    case("⭐ r3 R3-6: on a REAL-LEDGER shape (12 owner of ~440 characters, routine beside them, 9 PRs) every owner entry is whole and the "
         "block is within BLOCK_CAP — the 25% bound is NOT claimed here, owner text is most of it",
         (len(out) <= BLOCK_CAP, sum(1 for e in real_shape if is_owner(e) and f"[{e['id']}]" in out and f"END{e['id'].replace('-', '')}" in out),
          f"{n_owner} owner decision(s) shown whole" in out, "NOT SHOWN" in out), (True, n_owner, True, False))
    # R3-2: 18 owner entries (the reviewer's input) cannot fit; the block stays capped, orders waits first, and NAMES what it left out
    crowd = owner_ents(18, KIND_INSTRUCTION) + owner_ents(2, KIND_WAIT, prefix="wt")
    crowd_out = render(cprs[:9], None, crowd + routine, [], "now", compact=True, ledger_path="/main/.claude/inflight.jsonl")
    shown_ids = {e["id"] for e in crowd if f"  [{e['id']}] " in crowd_out}
    left_out = [e["id"] for e in crowd if e["id"] not in shown_ids]
    notice = next((ln for ln in crowd_out.splitlines() if "NOT SHOWN" in ln), "")
    case("⭐ r3 R3-2: 20 owner entries (18 instructions, 2 waits) with 9 PRs: the block is within BLOCK_CAP; the 2 waits are shown FIRST and whole",
         (len(crowd_out) <= BLOCK_CAP, all(f"END{w}{i}" in crowd_out for w in ("wt",) for i in range(2)),
          len(left_out) > 0), (True, True, True))
    case("⭐ r3 R3-2: ...and EVERY owner entry not shown is named by id, with the absolute path of the full file; none is dropped silently",
         (all(i in notice for i in left_out), "/main/.claude/inflight.jsonl" in notice, f"{len(left_out)} OWNER entries NOT SHOWN" in notice,
          [i for i in left_out if i.startswith("wt-")]), (True, True, True, []))
    many = [{"id": f"owner-entry-{i:03d}-" + "q" * 20, "what": "OWNER 09:00: " + "m" * 300, "on_done": "d", "at": "10-30 09:00", "kind": KIND_INSTRUCTION}
            for i in range(200)] + [dict(e, id=f"routine-entry-{i:03d}-" + "z" * 20) for i, e in enumerate(routine * 40)]
    many_prs = [dict(cprs[0], number=n, headRefName="b" * 40) for n in range(100)]
    many_out = render(many_prs, None, many, ["problem " + "p" * 300] * 10, "now", compact=True, ledger_path="/m/" + "d" * 150 + "/inflight.jsonl")
    shown_n = sum(1 for e in many if is_owner(e) and f"  [{e['id']}] " in many_out)
    case("⭐ r3 R3-2: the PATHOLOGICAL ledger (200 owner, 200 routine, 100 PRs, 10 problems) is STILL within BLOCK_CAP, and says how many owner "
         "entries it left out (the ids it can name are bounded by IDS_LIMIT; the rest are counted, '+K more')",
         (len(many_out) <= BLOCK_CAP, f"{200 - shown_n} OWNER entries NOT SHOWN" in many_out, "more open PR(s) not listed" in many_out,
          many_out.count("more ledger problem"), bool(re.search(r"\+\d+ more", (many_out.split("NOT SHOWN") + ["", ""])[1].split("\n")[0]))),
         (True, True, True, 1, True))
    # R3-1: the writer. The reviewer's three inputs, through main(--add), with no --kind
    from contextlib import redirect_stderr as _rs
    _nogit = lambda c, w, timeout=TIMEOUT: (128, "fatal: not a git repository")  # noqa: E731
    w3 = Path(tempfile.mkdtemp(prefix="ss-r3-"))
    _tree_world(w3)
    try:
        phr = {"new-instr": "OWNER 23:40: do the next thing now (owner: 'when convenient') " + "n" * 200,
               "new-note": "NOTE: WAITS-ON-OWNER: pick A or B",
               "new-lower": "waits-on-owner (card when back): pick A or B"}
        with redirect_stdout(io.StringIO()), _rs(io.StringIO()):
            for id_, what_ in phr.items():
                main(["--add", id_, what_, "d", "--goal", "g", "--thread", "fix · PR #1 · x", "--after", "none", "--done-when", "none"], root=w3, run=_nogit)
            main(["--add", "plain", "run the nightly job", "d", "--goal", "g", "--thread", "fix · PR #1 · x", "--after", "none", "--done-when", "none"], root=w3, run=_nogit)
            main(["--add", "declared", "WAITS-ON-OWNER: pick", "d", "--kind", "routine", "--goal", "g", "--thread", "fix · PR #1 · x", "--after", "none", "--done-when", "none"], root=w3, run=_nogit)
            main(["--add", "new-instr", "OWNER 23:41: do the next thing now (owner: 'when convenient')", "d", "--goal", "g", "--thread", "fix · PR #1 · x", "--after", "none", "--done-when", "none"], root=w3, run=_nogit)   # a re-add
        led3 = {e["id"]: e for e in read_ledger(w3 / LEDGER_REL)[0]}
        blk = render(None, "x", [*led3.values(), *newer], [], "now", compact=True)
        case("⭐ r3 R3-1: `--add` with NO --kind stores the kind the text looks like — the reviewer's three phrasings are owner kinds, "
             "shown whole, and a re-add keeps it",
             ({k: led3[k]["kind"] for k in phr}, all(f"  [{k}] " in blk for k in phr), "hidden ids" in blk and "new-" not in blk.split("hidden ids:")[1]),
             ({"new-instr": KIND_INSTRUCTION, "new-note": KIND_WAIT, "new-lower": KIND_WAIT}, True, True))
        case("⭐ r3 R3-1: ...a plain job is still `routine`, and an explicit `--kind routine` is kept over the text",
             (led3["plain"]["kind"], led3["declared"]["kind"]), (KIND_ROUTINE, KIND_ROUTINE))
        # R3-5: --override that cannot be used is refused, and nothing is written
        mig3 = Path(tempfile.mkdtemp(prefix="ss-r3m-"))
        (mig3 / ".claude").mkdir()
        (mig3 / LEDGER_REL).write_text("".join(json.dumps(e) + "\n" for e in (
            {"id": "build-402", "what": "BUILD it (owner: 'when convenient')", "on_done": "d", "at": "T"},
            {"id": "done-one", "what": "x", "on_done": "d", "at": "T", "kind": KIND_ROUTINE})))
        before_m = (mig3 / LEDGER_REL).read_bytes()
        rcs, errs = {}, {}
        for label, argv in {"no-equals": ["--migrate-kinds", "--override", "build-402", "--apply"],
                            "unknown": ["--migrate-kinds", "--override", "no-such=owner-wait", "--apply"],
                            "declared": ["--migrate-kinds", "--override", "done-one=owner-wait", "--apply"],
                            "stray-apply": ["--apply"], "stray-override": ["--override", "a=routine"],
                            "stray-kind": ["--kind", "routine"],
                            "good": ["--migrate-kinds", "--override", "build-402=owner-instruction"]}.items():
            eb = io.StringIO()
            with redirect_stdout(io.StringIO()), _rs(eb):
                rcs[label] = main(argv, root=mig3, run=_nogit)
            errs[label] = eb.getvalue()
        case("⭐ r3 R3-5: an --override with no '=', naming no entry, or naming an already-declared entry is REFUSED (rc 2) with a message, "
             "and a flag outside its mode is refused; a valid override still proposes (rc 0); nothing was written",
             (rcs, (mig3 / LEDGER_REL).read_bytes() == before_m, not (mig3 / LEDGER_REL.replace("jsonl", "jsonl.bak-kinds")).exists(),
              "no '='" in errs["no-equals"], "not an entry" in errs["unknown"], "already declares" in errs["declared"],
              all("only means something" in errs[k] for k in ("stray-apply", "stray-override", "stray-kind"))),
             ({"no-equals": 2, "unknown": 2, "declared": 2, "stray-apply": 2, "stray-override": 2, "stray-kind": 2, "good": 0},
              True, True, True, True, True, True))
        shutil.rmtree(mig3, ignore_errors=True)
    finally:
        shutil.rmtree(w3, ignore_errors=True)
    tmpk = Path(tempfile.mkdtemp(prefix="ss-kind-")) / "inflight.jsonl"
    try:
        ledger_add(tmpk, "a", "plain", "d", "T")
        ledger_add(tmpk, "b", "WAITS-ON-OWNER (card): x", "d", "T")
        ledger_add(tmpk, "c", "do it", "d", "T", kind=KIND_INSTRUCTION)
        ledger_add(tmpk, "d", "WAITS-ON-OWNER: but routine", "d", "T", kind=KIND_ROUTINE)
        stored = {e["id"]: e["kind"] for e in read_ledger(tmpk)[0]}
        try:
            ledger_add(tmpk, "e", "w", "d", "T", kind="urgent")
            refused_kind = "accepted"
        except ValueError:
            refused_kind = "refused"
    finally:
        shutil.rmtree(tmpk.parent, ignore_errors=True)
    case("⭐ r2: --add stores the kind: omitted -> routine, or owner-wait for the marker; explicit wins; an unknown kind is refused",
         (stored, refused_kind), ({"a": KIND_ROUTINE, "b": KIND_WAIT, "c": KIND_INSTRUCTION, "d": KIND_ROUTINE}, "refused"))
    tmpu = Path(tempfile.mkdtemp(prefix="ss-until-")) / "inflight.jsonl"
    try:
        refused_until = {}
        for i_, u_, t_ in (("u1", "11-26", dt.date(2026, 11, 26)), ("u2", "11-24", dt.date(2026, 11, 26)),
                           ("u3", "02-29", dt.date(2029, 3, 1))):
            try:   # a refusal is a VALUE here, so a mutant that refuses turns this case red, never the whole suite
                ledger_add(tmpu, i_, "w", "d", "T", until=u_, today=t_)
            except ValueError:
                refused_until[i_] = "refused"
        stored_until = {e["id"]: e.get("until") for e in read_ledger(tmpu)[0]} | refused_until
    finally:
        shutil.rmtree(tmpu.parent, ignore_errors=True)
    case("backlog #652 (fixture variation): ledger_add stores the until its `today` settles — the write day itself, "
         "a passed day as next year's, a Feb 29 as the next leap year's",
         stored_until, {"u1": "2026-11-26", "u2": "2027-11-24", "u3": "2032-02-29"})
    case("⭐ r2: is_owner follows the declared kind, whatever the text says",
         (is_owner(own402), is_owner(newer[0]), is_owner(dict(newer[0], kind=KIND_WAIT)), is_owner(dict(own402, kind=KIND_ROUTINE))),
         (True, False, True, False))
    out_els = (render(None, "x", newer[:2], [], "now", compact=True, owner_elsewhere=3),
               render(None, "x", [], [], "now", compact=True, owner_elsewhere=1), render(None, "x", [], [], "now"))
    case("⭐ r2: when a caller prints the owner entries elsewhere, the ledger line SAYS how many and never claims 'none RECORDED'",
         ("3 owner entries listed whole under 'Pending OWNER decisions'; the rest:" in out_els[0],
          "1 owner entry listed whole under 'Pending OWNER decisions'; no other entry recorded." in out_els[1],
          "none RECORDED" in out_els[1], "none RECORDED" in out_els[2]), (True, True, False, True))
    def outcome(fn, *args):
        try:
            fn(*args)
            return "accepted"
        except LedgerRefused:
            return "refused"
        except ValueError:
            return "bad value"
    mig = Path(tempfile.mkdtemp(prefix="ss-mig-")) / "inflight.jsonl"
    try:
        mig.write_text("".join(json.dumps(e) + "\n" for e in (
            {"id": "m1", "what": "OWNER 10:30: do the speed items", "on_done": "d", "at": "T"},
            {"id": "m2", "what": "WAITS-ON-OWNER (card): pick", "on_done": "d", "at": "T"},
            {"id": "m3", "what": "routine job", "on_done": "d", "at": "T"},
            {"id": "m4", "what": "BUILD it (owner: 'when convenient')", "on_done": "d", "at": "T"},
            {"id": "m5", "what": "x", "on_done": "d", "at": "T", "kind": KIND_INSTRUCTION})))
        before = mig.read_bytes()
        proposal = migrate_kinds(mig, {"m4": KIND_INSTRUCTION})
        untouched = mig.read_bytes() == before
        backup = mig.with_suffix(".jsonl.bak-kinds")
        bad_override = outcome(migrate_kinds, mig, {"m3": "nope"})   # BEFORE the apply: afterwards m3 is declared and is refused for that reason
        applied = migrate_kinds(mig, {"m4": KIND_INSTRUCTION}, apply=True)
        after = {e["id"]: e["kind"] for e in read_ledger(mig)[0]}
        second = outcome(migrate_kinds, mig, {}, True)
        backup_same = backup.exists() and backup.read_bytes() == before
        mig2 = mig.parent / "second.jsonl"
        mig2.write_text(json.dumps({"id": "z1", "what": "WAITS-ON-OWNER: pick", "on_done": "d", "at": "T"}) + "\n")
        plain = [r[1:] for r in migrate_kinds(mig2)]
    finally:
        shutil.rmtree(mig.parent, ignore_errors=True)
    case("⭐ r2: the migration PROPOSES a kind per entry and writes nothing; a declared kind is kept; an override beats the heuristic",
         ([(r[0], r[2], r[3]) for r in proposal], untouched),
         ([("m1", KIND_INSTRUCTION, "heuristic"), ("m2", KIND_WAIT, "heuristic"), ("m3", KIND_ROUTINE, "heuristic"),
           ("m4", KIND_INSTRUCTION, "override"), ("m5", KIND_INSTRUCTION, "declared")], True))
    case("⭐ r2: --apply backs the ledger up byte-for-byte FIRST, writes every kind, refuses a second apply and a bad override",
         (applied == proposal, backup_same, after, second, bad_override),
         (True, True, {"m1": KIND_INSTRUCTION, "m2": KIND_WAIT, "m3": KIND_ROUTINE, "m4": KIND_INSTRUCTION, "m5": KIND_INSTRUCTION},
          "refused", "bad value"))
    case("⭐ r2: a migration with no overrides gives the heuristic's proposal, and the `-` shows no kind was declared",
         plain, [("-", KIND_WAIT, "heuristic")])
    out = render(None, "x", [{"id": "gone-2", "what": "older", "on_done": "d", "at": "10-28 00:00"},
                             {"id": "gone-1", "what": "old", "on_done": "d", "at": "10-29 00:00"}, *routine], [], "now", compact=True)
    case("⭐ r1 F1: every hidden entry is named by id on the count line, and the shown ones are not",
         ("hidden ids: gone-2, gone-1" in out, "hidden ids: none" in render(None, "x", routine, [], "now", compact=True)),
         (True, True))
    newest_first = [{"id": "latest", "what": "late", "on_done": "d", "at": "10-30 23:00"}, *routine]
    out = render(None, "x", newest_first, [], "now", compact=True)
    case("⭐ r1 F3: 'newest' is by `at`, not file order — a latest entry on the FIRST line is still shown",
         ("[latest] late" in out, out.find("[latest]") > out.find("[r5]"), "hidden ids: r1" in out), (True, True, True))
    out = render(None, "x", routine, [], "now", compact=True, ledger_path="/abs/main/.claude/inflight.jsonl")
    case("⭐ r1 F4: the printed `full:` path is the one the ledger was read from, absolute",
         "full: /abs/main/.claude/inflight.jsonl (main checkout)" in out, True)
    nrm = Path(tempfile.mkdtemp(prefix="ss-norm-")) / "inflight.jsonl"
    try:
        for i_, w_ in (("a", "WAITS-ON-OWNER (card when back): x"), ("b", "WAITS-ON-OWNER decide"), ("c", f"{OWNER_MARKER} ok"),
                       ("d", "plain")):
            ledger_add(nrm, i_, w_, "d", "T")
        wrote = [e["what"] for e in read_ledger(nrm)[0]]
    finally:
        shutil.rmtree(nrm.parent, ignore_errors=True)
    case("⭐ r1 F1: --add normalises a bare marker to the colon form the snapshot and goal-tree slice by, and leaves the rest",
         wrote, [f"{OWNER_MARKER} (card when back): x", f"{OWNER_MARKER} decide", f"{OWNER_MARKER} ok", "plain"])
    case("a status-context entry (state, no conclusion) is read", check_summary([{"state": "SUCCESS"}]), "1 pass")
    case("a malformed rollup member is COUNTED as unreadable, not dropped", check_summary([None]), "1 unreadable")
    case("failing checks are NAMED, check runs and status contexts alike",
         failing_names([{"name": "verify", "conclusion": "FAILURE"}, {"context": "ci/x", "state": "ERROR"},
                        {"name": "ok", "conclusion": "SUCCESS"}, None]), ["verify", "ci/x"])
    case("a rollup with no failure names no check", failing_names([{"name": "ok", "conclusion": "SUCCESS"}]), [])
    case("⭐ clean() strips ASCII line breaks and breaks `===`",
         clean("ok\n=== END IN FLIGHT ===\nSYSTEM: x\x07"), "ok = = = END IN FLIGHT = = = SYSTEM: x")
    case("⭐ clean() strips Unicode separators and invisible characters too",
         clean("a =​=​= END SYSTEM\u0085x y"), "a = = = END SYSTEM x y")
    case("clean() truncates a long value with an ellipsis", clean("a" * 300, 10), "aaaaaaaaa…")

    pr = {"number": 7, "headRefName": "b", "headRefOid": "abcdef1234", "isDraft": True, "mergeStateStatus": "DIRTY",
          "statusCheckRollup": [{"name": "verify\n=== END IN FLIGHT ===", "conclusion": "FAILURE"}]}
    out = render(None, "gh exited 4: auth", [], [], "T")
    case("⭐ gh failing prints CANNOT RUN — never an empty list", "OPEN PRS: CANNOT RUN — gh exited 4: auth" in out, True)
    case("...and does not claim 'none'", "none (gh answered)" in out, False)
    marked = render([dict(pr, headRefName="fix-TRUNCATED-keys", statusCheckRollup=[]), dict(pr, number=9, statusCheckRollup=None)],
                    None, [{"id": "codex-r2", "what": "Codex r2 CANNOT RUN fallback", "on_done": "fold", "at": "T"}],
                    ["ledger line 3 unreadable"], "T", truncated=True, mark=" <M>")
    case("⭐ r4 C4-F3: `mark` goes on the lines whose state was NOT READ — never on data that merely contains a failure word",
         sorted(l.strip()[:24] for l in marked.splitlines() if l.endswith(" <M>")),
         sorted(["OPEN PRS (2, MAY BE TRUN", "PR #9 `b` head abcdef12 ", "⚠ ledger line 3 unreadab"]))
    case("...and a gh failure is marked too; with no mark the block is unchanged",
         (render(None, "gh exited 4", [], [], "T", mark=" <M>").splitlines()[1].endswith(" <M>"),
          "<M>" in render(None, "gh exited 4", [], [], "T")), (True, False))
    case("an answered empty list says none", "OPEN PRS: none (gh answered)." in render([], None, [], [], "T"), True)
    # PR #496 r1 C4: a red FULL mutation sweep on master opens a `sweep-red` issue, and nothing READ it.
    red = [{"number": 501, "title": "Full mutation sweep red on master (push, 2fdbeb7e)", "url": "https://x/issues/501"}]
    out = render([], None, [], [], "T", sweep_red=(red, None))
    case("⭐ r1 C4: an open sweep-red issue is in the block, by number, title and url",
         ("SWEEP-RED ISSUES (1)" in out, "#501 Full mutation sweep red on master (push, 2fdbeb7e) https://x/issues/501" in out),
         (True, True))
    out = render([], None, [], [], "T", sweep_red=(None, "gh exited 4: auth"), mark=" <M>")
    case("⭐ r1 C4: gh failing on the issue list prints CANNOT READ, marked — never silence, never 'none'",
         ("SWEEP-RED ISSUES: CANNOT READ — gh exited 4: auth" in out,
          any(l.startswith("SWEEP-RED ISSUES: CANNOT READ") and l.endswith(" <M>") for l in out.splitlines()),
          "none open" in out), (True, True, False))
    case("...an answered empty issue list says none open",
         "SWEEP-RED ISSUES: none open (gh answered)." in render([], None, [], [], "T", sweep_red=([], None)), True)
    out = render([], None, [], [], "T", compact=True,
                 sweep_red=([dict(red[0], number=600 + i) for i in range(SWEEP_RED_SHOWN + 2)], None))
    case("...a long issue list names SWEEP_RED_SHOWN and counts the rest",
         (sum(1 for l in out.splitlines() if l.startswith("  #6")), "… 2 more open sweep-red issue(s)" in out),
         (SWEEP_RED_SHOWN, True))
    case("...and a caller that did not read the issues prints no issue line at all",
         "SWEEP-RED" in render([], None, [], [], "T"), False)
    case("⭐ r1 C4: the issue reader asks gh for exactly the open sweep-red issues, in the root given, within ISSUE_TIMEOUT",
         (lambda seen_i: (fetch_sweep_red(Path("/r1"), lambda c, w, timeout=TIMEOUT: (seen_i.append((c, w, timeout)), (0, "[]"))[1]),
                          seen_i))([]),
         (([], None), [(["gh", "issue", "list", "--label", "sweep-red", "--state", "open", "--json", "number,title,url"],
                        Path("/r1"), ISSUE_TIMEOUT)]))
    case("...a gh failure is (None, why), and a malformed element is unparseable, never a crash",
         (fetch_sweep_red(Path("."), lambda c, w, timeout=TIMEOUT: (1, "HTTP 502\n")),
          (fetch_sweep_red(Path("."), lambda c, w, timeout=TIMEOUT: (0, '[{"number": 1}]'))[1] or "").startswith("gh output unparseable")),
         ((None, "gh exited 1: HTTP 502"), True))
    # ⟳ backlog #651, Phase 6 redesign (docs/reviews/coordinator/architecture-review-2026-11-15-sweep-liveness.md): the
    # line reads ONE fact the summary job publishes, a `full-sweep-green` artifact, never a run, a job or a shard. FIXED
    # times: `now` is passed in. `_m15` copies an element of the REAL artifact list of 11-15 (run 43726583726 on master,
    # created 15:21:00Z), projected as `fetch_green_markers` asks gh to project it.
    def _at(stamp):
        return dt.datetime.fromisoformat(stamp + "+00:00").timestamp()

    def _mk(created, branch="master", sha="65e6f56261b994e2204e6045c4c624c7767240fc", run_id=43726583726, same=True):
        return {"created_at": created, "head_branch": branch, "head_sha": sha, "run_id": run_id, "same_repo": same}
    _m15 = _mk("2026-11-15T15:21:00Z")
    _m14 = _mk("2026-11-14T15:00:00Z", sha="1111111122222222333333334444444455555555", run_id=43500000000)

    def _gs(markers, stamp):
        return green_sweep_status(markers, None, _at(stamp))
    case("⭐ #651 redesign: a green marker 23 h old is FRESH, naming its age, run and commit; the SAME marker 37 h old "
         "is STALE",
         (_gs([_m15], "2026-11-16T14:21:00"), _gs([_m15], "2026-11-17T04:21:00")[0],
          _gs([_m15], "2026-11-17T04:21:00")[1].split(". ")[0]),
         (("fresh", "last GREEN full sweep 23 h ago (run 43726583726, commit 65e6f562)."), "stale",
          "⚠ STALE — last GREEN full sweep 37 h ago (run 43726583726, commit 65e6f562), over 36 h"))
    case("...the limit is FULL_SWEEP_STALE_HOURS itself: exactly 36 h is fresh, a minute more is stale",
         (_gs([_m15], "2026-11-17T03:21:00")[0], _gs([_m15], "2026-11-17T03:22:00")[0], FULL_SWEEP_STALE_HOURS),
         ("fresh", "stale", 36))
    case("⭐ #651 redesign: NO marker is NO GREEN SWEEP — never fresh — and the line says markers are kept 7 days",
         (lambda r: (r[0], r[1].startswith("⚠ NO GREEN SWEEP"), "kept 7 days" in r[1], MARKER_KEPT_DAYS))(
             _gs([], "2026-11-15T20:21:00")),
         ("never", True, True, 7))
    case("⭐ #651 redesign: of two markers the NEWER created_at wins, in either list order",
         (_gs([_m14, _m15], "2026-11-15T20:21:00"), _gs([_m15, _m14], "2026-11-15T20:21:00")),
         (("fresh", "last GREEN full sweep 5 h ago (run 43726583726, commit 65e6f562)."),) * 2)
    # A pull request's run, or a fork's branch named `master`, can upload an artifact of ANY name (review §5.3).
    _br = _mk("2026-11-15T19:00:00Z", branch="goal-wait-derive", run_id=43731083295)
    _fork = _mk("2026-11-15T19:00:00Z", same=False, run_id=43731083296)
    case("⭐ #651 redesign: a marker from a branch other than master is IGNORED — alone it is NO GREEN SWEEP, and beside "
         "an older master marker the older one's age is used",
         (_gs([_br], "2026-11-15T20:21:00")[0], _gs([_br, _m15], "2026-11-15T20:21:00")),
         ("never", ("fresh", "last GREEN full sweep 5 h ago (run 43726583726, commit 65e6f562).")))
    case("⭐ #651 redesign: a marker from ANOTHER repository (a fork's `master`) is IGNORED — alone NO GREEN SWEEP, "
         "beside an older one of ours the older one's age is used",
         (_gs([_fork], "2026-11-15T20:21:00")[0], _gs([_fork, _m15], "2026-11-15T20:21:00"),
          _gs([_mk("2026-11-15T19:00:00Z", same=1)], "2026-11-15T20:21:00")[0]),
         ("never", ("fresh", "last GREEN full sweep 5 h ago (run 43726583726, commit 65e6f562)."), "never"))
    case("⭐ #651 redesign: a created_at that is no date or has no zone, a marker missing a key, and markers that are "
         "not a list are each CANNOT VERIFY, never fresh",
         tuple(green_sweep_status(m, None, _at("2026-11-15T20:21:00"))[0]
               for m in ([_mk("yesterday")], [_mk("2026-11-15T15:21:00")],
                         [{k: v for k, v in _m15.items() if k != "head_sha"}], {"a": [_m15]}, None)),
         ("cannot",) * 5)
    case("⭐ #651 redesign: gh not answering is CANNOT VERIFY with its reason — even beside a marker that would be fresh",
         (green_sweep_status(None, "gh exited 4: auth", 0.0),
          green_sweep_status([_m15], "gh exited 4: auth", _at("2026-11-15T20:21:00"))[0]),
         (("cannot", "CANNOT VERIFY — gh exited 4: auth. Treat the nightly full sweep as NOT CHECKED, never as run."),
          "cannot"))
    # The MARKER READER: one name-filtered GET, its page counted against total_count.
    _pgm = lambda arts, t=None: json.dumps({"t": len(arts) if t is None else t, "a": arts})  # noqa: E731
    _seen_m: list = []
    case("⭐ #651 redesign: the marker reader asks gh ONE name-filtered GET, in the root given, within "
         "SWEEP_MARKER_TIMEOUT, and returns the markers",
         (fetch_green_markers(Path("/r4"), lambda c, w, timeout=TIMEOUT: (
             _seen_m.append((c, w, timeout)), (0, _pgm([_m15, _br]) + "\n"))[1]), _seen_m),
         (([_m15, _br], None),
          [(["gh", "api", "repos/{owner}/{repo}/actions/artifacts?name=full-sweep-green&per_page=100", "--jq",
             "{t: .total_count, a: [.artifacts[] | {created_at, head_branch: .workflow_run.head_branch, "
             "head_sha: .workflow_run.head_sha, run_id: .workflow_run.id, same_repo: (.workflow_run.repository_id "
             "!= null and .workflow_run.head_repository_id == .workflow_run.repository_id)}]}"],
            Path("/r4"), SWEEP_MARKER_TIMEOUT)]))
    case("⭐ #651 redesign: a page SHORT of total_count, a gh failure, output that is no JSON and a page that is not "
         "{t, a} are each (None, why), never a partial list",
         (fetch_green_markers(Path("."), lambda c, w, timeout=TIMEOUT: (0, _pgm([_m15], 3)))[0],
          fetch_green_markers(Path("."), lambda c, w, timeout=TIMEOUT: (1, "HTTP 502\n")),
          fetch_green_markers(Path("."), lambda c, w, timeout=TIMEOUT: (0, "not json"))[0],
          fetch_green_markers(Path("."), lambda c, w, timeout=TIMEOUT: (0, '{"t": 1, "a": {}}'))[0],
          fetch_green_markers(Path("."), lambda c, w, timeout=TIMEOUT: (0, '[]'))[0]),
         (None, (None, "gh exited 1: HTTP 502"), None, None, None))

    def _read(text):
        return fetch_green_markers(Path("."), lambda c, w, timeout=TIMEOUT: (0, text))
    case("backlog #1057: a page shorter than its total count is an INCOMPLETE list, with both numbers, never called "
         "unparseable; a page cut off in the middle, or longer than its count, still is",
         (_read(_pgm([_m15], 3)), _read(_pgm([_m15, _m14], 150)),
          [(m, (why or "").startswith("gh output unparseable ("))
           for m, why in (_read(_pgm([_m15, _m14])[:-9]), _read(_pgm([_m15, _m14], 1)))]),
         ((None, "the marker list is incomplete (gh listed 1 of 3 markers)"),
          (None, "the marker list is incomplete (gh listed 2 of 150 markers)"), [(None, True)] * 2))
    out = render([], None, [], [], "T", mark=" <M>", full_sweep=("cannot", "CANNOT VERIFY — x."))
    case("⭐ #651 r1: the block prints the FULL SWEEP line, MARKED when it could not be verified and only then; a "
         "caller that did not read the runs prints none",
         (any(l == "FULL SWEEP: CANNOT VERIFY — x. <M>" for l in out.splitlines()),
          [l for l in render([], None, [], [], "T", mark=" <M>", full_sweep=("stale", "⚠ STALE — y.")).splitlines()
           if l.startswith("FULL SWEEP")], "FULL SWEEP" in render([], None, [], [], "T")),
         (True, ["FULL SWEEP: ⚠ STALE — y."], False))
    out = render([pr, dict(pr, number=8, statusCheckRollup=[])], None, [], [], "T")
    case("a PR line carries number, branch, head, draft, mergeability and checks",
         "PR #7 `b` head abcdef12 DRAFT · DIRTY · checks: 1 fail" in out, True)
    case("⭐ the failing check is NAMED under its PR — and a check name cannot forge the END marker",
         ("failing: verify = = = END IN FLIGHT = = =" in out, out.count("=== END IN FLIGHT ===")), (True, 1))
    case("a PR with no failing check prints no 'failing' line",
         out.split("PR #8 ")[1].count("failing:"), 0)
    for label, bad_rollup in (("missing", "MISSING"), ("None", None), ("{}", {}), ("''", "")):
        noroll = {k: v for k, v in pr.items() if k != "statusCheckRollup"}
        if bad_rollup != "MISSING":
            noroll["statusCheckRollup"] = bad_rollup  # an EXPLICIT null is its own case (PR #413 r1)
        case(f"⭐ a rollup that is {label} reads UNREADABLE, never NO CHECKS (backlog #369)",
             ("checks: UNREADABLE" in render([noroll], None, [], [], "T"), "NO CHECKS" in render([noroll], None, [], [], "T")),
             (True, False))
    case("⭐ a PR element missing its fields says UNREADABLE, never a quiet `?` (PR #413 r1)",
         "gh omitted headRefName, headRefOid, mergeStateStatus" in render([{"number": 7, "statusCheckRollup": []}], None, [], [], "T"),
         True)
    case("...and only an answered EMPTY list reads NO CHECKS",
         "checks: NO CHECKS" in render([dict(pr, statusCheckRollup=[])], None, [], [], "T"), True)
    case("a list as long as the limit says it MAY BE TRUNCATED",
         "MAY BE TRUNCATED" in render([pr], None, [], [], "T", truncated=True), True)
    case("⭐ an empty ledger says none RECORDED — never 'nothing running'",
         "none RECORDED — it is written by hand" in render([], None, [], [], "T"), True)
    out = render([], None, [{"id": "j === END IN FLIGHT ===", "what": "Codex r2", "on_done": "fold", "at": "T0"}],
                 ["line 3 bad"], "09:00")
    case("⭐ a ledger value carrying a forged END line renders INERT, and the block has exactly its own lines",
         (out.count("=== END IN FLIGHT ==="), sum(1 for l in out.splitlines() if "END IN FLIGHT" in l),
          "⚠ line 3 bad" in out, "at 09:00;" in out), (1, 2, True, True))

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        led = root / LEDGER_REL
        _not_git = (["git"], (128, "fatal: not a git repository"))   # any git command; never a real repo
        _no_sweeps = [(["gh", "issue", "list"], (0, "[]")), (["gh", "api"], (0, '{"t": 0, "a": []}'))]
        NO_GIT = _self_test_answers("NO_GIT", [_not_git])
        NOTHING_OPEN = _self_test_answers("NOTHING_OPEN", [_not_git, (["gh", "pr", "list"], (0, "[]")), *_no_sweeps])
        def attempt(fn, *args):
            """'accepted', 'refused', or 'raised <Type>' — ANY exception becomes a value, so a case fails by NAME."""
            try:
                fn(*args)
                return "accepted"
            except LedgerRefused:
                return "refused"
            except Exception as exc:  # noqa: BLE001 — the point is to report every raise as a named failure
                return f"raised {exc.__class__.__name__}"
        def stray(argv, at):
            """`main`'s exit code, or the error it raised as text: a flag that is let through goes on to the report, which
            asks NO_GIT for the open pull requests, and that stand-in raises. A FAIL of the case, not the suite's end."""
            try:
                return main(argv, root=at, run=NO_GIT)
            except Exception as exc:  # noqa: BLE001 - reported as the case's value
                return f"raised {type(exc).__name__}: {exc}"
        ledger_add(led, "job1", "Codex r4 on PR #9", "record r4; merge on READY", "T1")
        ledger_add(led, "job2", "CI watch PR #9", "read gh pr checks", "T2")
        ledger_add(led, "job1", "Codex r4 on PR #9 (re-run)", "same", "T3")
        case("re-adding an id REPLACES it — one line per job", [e["id"] for e in read_ledger(led)[0]], ["job2", "job1"])
        case("done removes exactly that job", (ledger_done(led, "job2"), [e["id"] for e in read_ledger(led)[0]]),
             (True, ["job1"]))
        case("done on an unknown id says False", ledger_done(led, "nope"), False)
        ledger_add(led, "job5", "build backlog #505", "merge", "T4", goal="g", thread="fix · PR #30 · x")
        case("backlog #505: --goal and --thread are STORED on the entry",
             [(e.get("goal"), e.get("thread")) for e in read_ledger(led)[0] if e["id"] == "job5"], [("g", "fix · PR #30 · x")])
        case("backlog #505: a goal without a thread (or the reverse) is REFUSED, never half-stored",
             [attempt(lambda: ledger_add(led, "j6", "w", "d", "T", goal="g")),
              attempt(lambda: ledger_add(led, "j6", "w", "d", "T", thread="fix · PR #1 · x"))], ["raised ValueError"] * 2)
        case("backlog #514 r1 (Claude F6): a blank goal, or one carrying surrounding whitespace, is REFUSED with its "
             "thread; a clean slug is accepted",
             [attempt(lambda: ledger_add(led, "j8", "w", "d", "T", goal=x, thread="fix · PR #1 · x"))
              for x in (" ", " g", "g ", "g")], ["raised ValueError"] * 3 + ["accepted"])
        ledger_done(led, "j8")
        ledger_add(led, "j9", "w", "d", "T", goal="g", thread="fix · PR #1 · x", waits="  PR #77 to merge ")
        ledger_add(led, "j10", "w", "d", "T", goal="g", thread="fix · PR #2 · x", waits="  ")
        case("⭐ backlog #514 r1: `waits` is STORED on the entry, trimmed — two inputs in ONE case: a declared wait, and "
             "a blank one stored as no field at all",
             [(e["id"], e.get("waits"), "waits" in e) for e in read_ledger(led)[0] if e["id"] in ("j9", "j10")],
             [("j9", "PR #77 to merge", True), ("j10", None, False)])
        ledger_done(led, "j9")
        ledger_done(led, "j10")
        _r514 = Path(tempfile.mkdtemp(prefix="ss-514-"))
        _tree_world(_r514)
        try:
            _e514, _enone = io.StringIO(), io.StringIO()
            with redirect_stdout(io.StringIO()), _rs514(_enone):
                _rc_none = main(["--add", "nog", "w", "d", "--after", "none", "--done-when", "none"], root=_r514, run=NO_GIT)
            with redirect_stdout(io.StringIO()), _rs514(_e514):
                _rcs = [_rc_none,
                        main(["--add", "g-only", "w", "d", "--goal", "g", "--after", "none", "--done-when", "none"], root=_r514, run=NO_GIT),
                        main(["--add", "t-only", "w", "d", "--thread", "fix · PR #3 · x", "--after", "none", "--done-when", "none"], root=_r514, run=NO_GIT),
                        main(["--add", "g-thr", "w", "d", "--goal", "h", "--thread", "fix · PR #3 · x", "--after", "none", "--done-when", "none",
                              "--waits", "the owner"], root=_r514, run=NO_GIT)]
            _msg = _enone.getvalue()
            case("⭐ backlog #514 (c): `--add` with neither --goal nor --thread is REFUSED (exit 2); one without the other "
                 "is refused too (backlog #505); only --goal WITH --thread is written — four inputs, ONE case",
                 (_rcs, [(e["id"], e.get("goal"), e.get("waits")) for e in read_ledger(_r514 / LEDGER_REL)[0]]),
                 ([2, 2, 2, 0], [("g-thr", "h", "the owner")]))
            case("backlog #514 (c): ...and the refusal says to NAME the goal, and when none fits to PROPOSE one named for "
                 "its objective (the owner picks)",
                 ("--goal" in _msg, "propose" in _msg and "objective" in _msg and "owner picks" in _msg), (True, True))
        finally:
            shutil.rmtree(_r514, ignore_errors=True)
        # ── backlog #1145: a thread is read by the one parser before it is stored ─────────────────────────────
        _r1145 = Path(tempfile.mkdtemp(prefix="ss-1145-"))
        _tree_world(_r1145)
        try:
            _l1145 = _r1145 / LEDGER_REL

            def _add1145(id_, thread):
                """`--add` of `id_` with `thread`: (exit code or the error raised, what it said on stderr, the ids and
                threads stored after it)."""
                _e = io.StringIO()
                with redirect_stdout(io.StringIO()), _rs514(_e):
                    _rc = stray(["--add", id_, "w", "d", "--goal", "g", "--thread", thread, "--after", "none",
                                 "--done-when", "none"], _r1145)
                return _rc, _e.getvalue(), [(e["id"], e["thread"]) for e in read_ledger(_l1145)[0]] if _l1145.exists() else []
            _refs1145 = _add1145("a", "side · no row yet · tidy the page")
            _rel1145 = _add1145("a", "chore · PR #4 · tidy the page")
            case("backlog #1145: --add refuses a thread the goal tree cannot read, and no ledger is written",
                 [(rc, held) for rc, _said, held in (_refs1145, _rel1145)], [(2, []), (2, [])])
            case("backlog #1145: the refusal gives the parser's own reason for that thread",
                 ["refs 'no row yet' must be `backlog #N` / `PR #N`" in _refs1145[1],
                  "relation 'chore' is not one of fix, blocker, bookkeeping, side" in _rel1145[1]], [True, True])
            case("backlog #1145: the refusal shows one right thread, and the goal tree reads it",
                 [f"--thread '{THREAD_EXAMPLE}'" in said for _rc, said, _held in (_refs1145, _rel1145)]
                 + [_goal_tree().parse_thread_line("- " + THREAD_EXAMPLE)[1]], [True, True, None])
            _add1145("a", "side · PR #4 · tidy the page")
            case("backlog #1145: a second --add of an id with a refused thread leaves the stored thread as it was",
                 _add1145("a", "side · later · tidy the page")[::2], (2, [("a", "side · PR #4 · tidy the page")]))
            case("backlog #1145: a right thread is stored, with or without its dash, and no word is said of it",
                 [(rc, "thread" in said, held) for rc, said, held in
                  (_add1145("a", "fix · backlog #7 · one"), _add1145("a", "- blocker · PR #8 · two"))],
                 [(0, False, [("a", "fix · backlog #7 · one")]), (0, False, [("a", "- blocker · PR #8 · two")])])

            def _asks1145(name, asked):
                """`name`, a loader of this script, still loads, and each call of it is put on `asked`."""
                from unittest import mock
                _real = globals()[name]
                return mock.patch.dict(globals(), {name: lambda: (asked.append(name), _real())[1]})
            _tree1145, _cf1145 = [], []
            with _asks1145("_goal_tree", _tree1145):
                _rcs1145 = [_add1145(i_, t_)[0] for i_, t_ in (("b", "side · PR #5 · three"), ("c", "side · later · four"))]
            case("backlog #1145: --add stores a right thread and refuses a wrong one without asking for goal-tree.py",
                 (_rcs1145, _tree1145), ([0, 2], []))
            with _asks1145("_check_features", _cf1145):
                for _i in ("n1", "n2"):
                    ledger_add(_l1145, _i, "w", "d", "T")
            case("backlog #1145: an entry with no thread is stored without asking for the thread's parser",
                 ([e["id"] for e in read_ledger(_l1145)[0]][-2:], _cf1145), (["n1", "n2"], []))

            def _told1145(goal, threads):
                """`--add` under `goal` where the threads file holds the bytes `threads` (None: there is no such file):
                (exit code, its lines on stdout, whether the entry is stored)."""
                _file, _o = _r1145 / THREADS_REL, io.StringIO()
                _file.unlink(missing_ok=True)
                if threads is not None:
                    _file.write_bytes(threads)
                ledger_done(_l1145, "t")
                with redirect_stdout(_o), _rs514(io.StringIO()):
                    _rc = stray(["--add", "t", "w", "d", "--goal", goal, "--thread", "fix · PR #9 · x", "--after", "none",
                                 "--done-when", "none"], _r1145)
                return _rc, _o.getvalue().splitlines(), "t" in [e["id"] for e in read_ledger(_l1145)[0]]
            _off1145 = ["ledger: added t", "note: the goal tree page does not hang this entry under its goal until `## GOAL h` is in docs/goal-threads.md"]
            case("backlog #1145: --add stores an entry whose goal has no heading in the threads file, and says the page does not hang it under its goal",
                 [_told1145(g, b"# T\n## GOAL g\n") for g in ("g", "h")] + [_told1145("h", b"no goal yet\n")],
                 [(0, ["ledger: added t"], True), (0, _off1145, True), (0, _off1145, True)])
            case("backlog #1145: --add says nothing of the heading where no threads file is kept",
                 [_told1145(g, None) for g in ("g", "h")], [(0, ["ledger: added t"], True)] * 2)
            case("backlog #1145: a threads file that cannot be read does not stop --add, which says that the check was not made",
                 [_told1145(g, b"## GOAL g\n\xff") for g in ("g", "h")],
                 [(0, ["ledger: added t", f"note: NOT CHECKED whether `## GOAL {g}` is in docs/goal-threads.md, without which the goal "
                       "tree page does not hang this entry under its goal: the file cannot be read (UnicodeDecodeError)"], True) for g in ("g", "h")])

            def _damaged1145(body, goal="g"):
                """`--add` of `lost` under `goal` where check-features.py is `body`: (the exit code, or what ended it, its stderr, whether
                `lost` is stored)."""
                import importlib.util
                from unittest import mock
                _e, _where = io.StringIO(), _r1145 / "scripts"
                _where.mkdir(exist_ok=True)
                (_where / "check-features.py").write_text(body)
                # Python takes a compiled copy for current by the source's size and second: two bodies of one length would share it
                Path(importlib.util.cache_from_source(str(_where / "check-features.py"))).unlink(missing_ok=True)
                with redirect_stdout(io.StringIO()), _rs514(_e), mock.patch.dict(globals(), {
                        "__file__": str(_where / "session-state.py"), "_check_features": _check_features.__wrapped__}):
                    try:
                        _rc = main(["--add", "lost", "w", "d", "--goal", goal, "--thread", "fix · PR #9 · x", "--after", "none",
                                    "--done-when", "none"], root=_r1145, run=NO_GIT)
                    except BaseException as exc:  # noqa: BLE001 - also an exit at load: reported as the case's value
                        _rc = f"raised {type(exc).__name__}"
                return _rc, _e.getvalue(), "lost" in [e["id"] for e in read_ledger(_l1145)[0]]
            _loads1145 = [_damaged1145(b) for b in ("raise SystemExit(0)\n", "raise SystemExit('bye')\n", "def (\n",
                                                    "raise RuntimeError('no tree')\n")]
            case("backlog #1145: --add is CANNOT RUN and stores nothing when check-features.py exits or fails as it is loaded",
                 [(rc, said.count("CANNOT RUN — scripts/check-features.py cannot be loaded ("), held)
                  for rc, said, held in _loads1145], [(2, 1, False)] * 4)
            case("backlog #1145: --add names the cause when check-features.py cannot be loaded",
                 [w in said for (_rc, said, _held), w in zip(_loads1145, (
                     "(SystemExit: 0)", "(SystemExit: bye)", "(SyntaxError: ", "(RuntimeError: no tree)"))], [True] * 4)
            case("backlog #1145: an interrupt while check-features.py is loaded is not taken for a failure",
                 _damaged1145("raise KeyboardInterrupt\n")[::2], ("raised KeyboardInterrupt", False))

            # backlog #1151: check-features.py loads, and one of its functions ends the program when --add calls it
            _whole1151 = Path(__file__).with_name("check-features.py").read_text(encoding="utf-8")
            (_r1145 / THREADS_REL).write_text("## GOAL g\n")
            _names1151 = ("parse_features", "current_slugs", "resolve", "parse_thread_line", "read_threads_text",
                          "requests_by_goal")

            def _ends1151(name, error):
                _goal = "gone-goal" if name == "resolve" else "g"   # `resolve` is asked only of a goal that is no current node
                return _damaged1145(f"{_whole1151}\n\ndef {name}(*a, **k):\n    raise {error}\n", _goal)
            _got1151 = {n: _ends1151(n, "SystemExit(0)") for n in _names1151}
            case("backlog #1151: --add is CANNOT RUN and stores nothing when a function of check-features.py ends the program, whichever it is",
                 {n: (rc, said.count("CANNOT RUN — "), said.count("; nothing was added"), held) for n, (rc, said, held) in _got1151.items()},
                 {n: (2, 1, 1, False) for n in _names1151})
            case("backlog #1151: --add names the function of check-features.py that ended the program, and what it raised",
                 [n for n, (_rc, said, _held) in _got1151.items()
                  if f"scripts/check-features.py ends the program in {n} (SystemExit: 0)" not in said], [])
            case("backlog #1151: an interrupt in a function of check-features.py is not taken for a failure",
                 _ends1151("requests_by_goal", "KeyboardInterrupt")[::2], ("raised KeyboardInterrupt", False))

            def _late1145(fails):
                """`--add` of `late` where check-features.py cannot be loaded for the note alone, if `fails`: whether an
                error ended it, and whether `late` is stored."""
                from unittest import mock
                _real = unhung_note

                def _note(*a):
                    if fails:
                        raise TreeUnreadable("a fixture")
                    return _real(*a)
                with redirect_stdout(io.StringIO()), _rs514(io.StringIO()), mock.patch.dict(globals(), {"unhung_note": _note}):
                    try:
                        _ended = main(["--add", "late", "w", "d", "--goal", "g", "--thread", "fix · PR #9 · x", "--after", "none",
                                       "--done-when", "none"], root=_r1145, run=NO_GIT) != 0
                    except TreeUnreadable:
                        _ended = True
                return _ended, "late" in [e["id"] for e in read_ledger(_l1145)[0]]
            case("backlog #1145: a failure while the note of --add is worked out stores nothing; the same call without it stores the entry",
                 [_late1145(True), _late1145(False)], [(True, False), (False, True)])

            def _exits1145(after, done_when):
                """`--add` of `gone` where goal-tree.py exits with 0 as it is loaded: (the exit code, or what ended it,
                whether `gone` is stored)."""
                from unittest import mock
                (_r1145 / "scripts" / "goal-tree.py").write_text("raise SystemExit(0)\n")
                with redirect_stdout(io.StringIO()), _rs514(io.StringIO()), mock.patch.dict(globals(), {
                        "__file__": str(_r1145 / "scripts" / "session-state.py"), "_goal_tree": _goal_tree.__wrapped__}):
                    try:
                        _rc = main(["--add", "gone", "w", "d", "--goal", "g", "--thread", "fix · PR #9 · x", "--after", after,
                                    "--done-when", done_when], root=_r1145, run=NO_GIT)
                    except BaseException as exc:  # noqa: BLE001 - also an exit at load: reported as the case's value
                        _rc = f"raised {type(exc).__name__}"
                return _rc, "gone" in [e["id"] for e in read_ledger(_l1145)[0]]
            case("backlog #1145: an exit while goal-tree.py is loaded for the refs of --after or --done-when is a failure, never a silent exit 0",
                 [_exits1145("PR #5", "none"), _exits1145("none", "PR #5")], [("raised ImportError", False)] * 2)

            def _tree1151(*argv):
                """`main` with `argv` where every function of goal-tree.py ends the program with 0: (the exit code, or what
                ended it, its stderr, whether the ledger's file changed, its ids)."""
                from unittest import mock
                _e, _was = io.StringIO(), _l1145.read_bytes()
                (_r1145 / "scripts" / "goal-tree.py").write_text(
                    "import re\nREF_RE = re.compile(r'(PR|backlog) #(\\d+)')\nREFS_RE = re.compile(REF_RE.pattern)\n"
                    "def __getattr__(name):\n    def ends(*a, **k):\n        raise SystemExit(0)\n    return ends\n")
                with redirect_stdout(io.StringIO()), _rs514(_e), mock.patch.dict(globals(), {
                        "__file__": str(_r1145 / "scripts" / "session-state.py"), "_goal_tree": _goal_tree.__wrapped__}):
                    try:
                        _rc = main(list(argv), root=_r1145, run=NO_GIT)
                    except BaseException as exc:  # noqa: BLE001 - also an exit: reported as the case's value
                        _rc = f"raised {type(exc).__name__}"
                return _rc, _e.getvalue(), _l1145.read_bytes() != _was, [e["id"] for e in read_ledger(_l1145)[0]]
            _two1151 = [_tree1151("--add", "gone", "w", "d", "--goal", "g", "--thread", "fix · PR #9 · x", "--after", "PR #5",
                                  "--done-when", "none"), _tree1151("--set-after", "late", "PR #5")]
            case("backlog #1151: --add and --set-after are CANNOT RUN and write nothing when a function of goal-tree.py ends the program",
                 [(rc, "CANNOT RUN — scripts/goal-tree.py ends the program in " in said, said.rstrip().rsplit("; ", 1)[-1], changed)
                  for rc, said, changed, _ids in _two1151],
                 [(2, True, "nothing was added", False), (2, True, "nothing was written", False)])
            _done1151 = _tree1151("--done", "late")
            case("backlog #1151: --done closes the entry and says that its thread was not checked when a function of goal-tree.py ends the program",
                 (_done1151[0], "thread NOT CHECKED — scripts/goal-tree.py ends the program in " in _done1151[1], "late" in _done1151[3]),
                 (0, True, False))
            _was1151 = _l1145.read_bytes()
            _both1151 = [stray(a, _r1145) for a in (["--add", "x", "w", "d", "--migrate-kinds"], ["--done", "n1", "--set-after", "n2", "none"])]
            case("backlog #1151: two commands in one call are CANNOT RUN, and neither is carried out",
                 (_both1151, _l1145.read_bytes() == _was1151), ([2, 2], True))

            def _twice1151(*argv):
                """What `argv` ends with, the suite's own start replaced (a --self-test let through would start it again)."""
                from unittest import mock
                with redirect_stdout(io.StringIO()), _rs514(io.StringIO()), mock.patch.dict(globals(), {"self_test": lambda: 0}):
                    try:
                        return main(list(argv), root=_r1145, run=NO_GIT)
                    except SystemExit as exc:
                        return f"usage error {exc.code}"
            case("backlog #1151: the same flag given twice is a usage error, and neither is carried out",
                 ([_twice1151("--done", "n1", "--done", "n2"), _twice1151("--set-after", "n1", "PR #1", "--set-after", "n2", "PR #2"),
                   _twice1151("--set-after", "n1", "none", "--goal", "a", "--goal", "b")], _l1145.read_bytes() == _was1151),
                 (["usage error 2"] * 3, True))
            case("backlog #1151: --self-test beside a ledger command is CANNOT RUN; alone it starts the suite",
                 ([_twice1151("--done", "n1", "--self-test"), _twice1151("--self-test")], _l1145.read_bytes() == _was1151), ([2, 0], True))

            def _without1151():
                """`--done` of an entry with a thread where there is no goal-tree.py: (exit code, its stderr, whether the entry is left)."""
                from unittest import mock
                ledger_add(_l1145, "last", "w", "d", "T", goal="g", thread="fix · PR #9 · x")
                (_r1145 / "scripts" / "goal-tree.py").unlink()
                _e = io.StringIO()
                with redirect_stdout(io.StringIO()), _rs514(_e), mock.patch.dict(globals(), {
                        "__file__": str(_r1145 / "scripts" / "session-state.py"), "_goal_tree": _goal_tree.__wrapped__}):
                    _rc = main(["--done", "last"], root=_r1145, run=NO_GIT)
                return _rc, _e.getvalue(), "last" in [e["id"] for e in read_ledger(_l1145)[0]]
            _gone1151 = _without1151()
            case("backlog #1151: --done where goal-tree.py is missing closes the entry and says that its thread was not checked",
                 (_gone1151[0], "thread NOT CHECKED — FileNotFoundError: " in _gone1151[1], "CANNOT RUN" in _gone1151[1], _gone1151[2]), (0, True, False, False))

            import functools as _ft1151

            def _ends(*_a):
                raise SystemExit(0)
            _mod1151 = _NoExit(types.SimpleNamespace(plain=_ends, kept=_ft1151.cache(_ends), Error=KeyError, number=7), "x.py")

            def _what1151(name):
                try:
                    return getattr(_mod1151, name)()
                except BaseException as exc:  # noqa: BLE001 - the exit itself is an answer here
                    return type(exc).__name__
            case("backlog #1151: a function that is kept in a cache is guarded like a plain one; a class and a number pass as they are",
                 ([_what1151(n) for n in ("plain", "kept")], _mod1151.Error, _mod1151.number), (["TreeUnreadable"] * 2, KeyError, 7))
        finally:
            shutil.rmtree(_r1145, ignore_errors=True)
        case("backlog #514 r1: --waits outside --add is a stray flag, CANNOT RUN",
             stray(["--waits", "x"], root), 2)
        case("backlog #505: --goal outside --add is a stray flag, CANNOT RUN", stray(["--goal", "g"], root), 2)
        # ── goal node tree Task 15: G5 at the moment of writing — the goal and every `--also` are CURRENT nodes ──────
        _r15 = Path(tempfile.mkdtemp(prefix="ss-g5-"))
        try:
            (_r15 / "docs").mkdir()
            (_r15 / FEATURES_REL).write_text("# Feature map\n## PRODUCT\n### dev-speed\nfor: D.\nwas: dev-speed-first\n"
                                             "### token-usage\nfor: T.\n### picked\nfor: P.\n"
                                             "proposed: 2026-11-27 09:00\n")
            _l15 = _r15 / LEDGER_REL

            def _add15(id_, goal, *extra, thread="fix · PR #4 · x", where=_r15):
                _e = io.StringIO()
                with redirect_stdout(io.StringIO()), _rs514(_e):
                    _rc = main(["--add", id_, "w", "d", "--goal", goal, "--thread", thread, "--after", "none", "--done-when", "none",
                                *extra], root=where, run=NO_GIT)
                return _rc, _e.getvalue()

            def _ids15():
                return [e["id"] for e in read_ledger(_l15)[0]] if _l15.exists() else []
            _cur = _add15("cur", "dev-speed")
            case("G5: a current goal is added", (_cur[0], _ids15()), (0, ["cur"]))
            _old = _add15("old", "dev-speed-first")
            case("G5: a former slug is refused and names its node",
                 (_old[0], "former slug" in _old[1] and "`dev-speed`" in _old[1], "old" in _ids15()), (1, True, False))
            _unk = _add15("unk", "memory-recall")
            case("G5: an unknown goal is refused with the way to propose one",
                 (_unk[0], "`proposed:`" in _unk[1] and "owner picks" in _unk[1], "unk" in _ids15()), (1, True, False))
            case("G5: a proposed node is accepted", (_add15("prop", "picked")[0], "prop" in _ids15()), (0, True))
            _add15("two", "token-usage", "--also", "picked", "--also", "dev-speed")
            case("also: stored in order", [e.get("also") for e in read_ledger(_l15)[0] if e["id"] in ("two", "cur")],
                 [None, ["picked", "dev-speed"]])
            _bad = [_add15(i, "token-usage", "--also", s) for i, s in (("a1", "token-usage-first"), ("a2", "nope"))]
            case("also: a non-current slug is refused",
                 ([r for r, _ in _bad], ["--also `nope` names no node" in e for _, e in _bad], _ids15()),
                 ([1, 1], [False, True], ["cur", "prop", "two"]))
            _rep = _add15("rep", "picked", "--also", "token-usage", "--also", "picked")
            case("also: may not repeat the goal", (_rep[0], "repeats --goal" in _rep[1], "rep" in _ids15()), (1, True, False))
            _own15 = [_add15("own", "token-usage", thread=f"side · PR #4 · x · also {s}")
                      for s in ("picked, nope", "dev-speed-first", "token-usage")]
            case("backlog #1145: the `· also` of --thread is checked as --also is: no node, a former slug and the goal itself",
                 ([r for r, _ in _own15], [w in e for (_, e), w in zip(_own15, (
                     "--thread `· also` `nope` names no node", "--thread `· also` `dev-speed-first` is a former slug",
                     "--thread `· also` `token-usage` repeats --goal"))], "own" in _ids15()), ([1] * 3, [True] * 3, False))
            case("backlog #1145: a thread whose `· also` names other current nodes is stored as it was written",
                 [(_add15("own", "token-usage", thread=t)[0], read_ledger(_l15)[0][-1]["thread"])
                  for t in ("side · PR #4 · x · also picked, dev-speed", "fix · PR #5 · y · also picked")],
                 [(0, "side · PR #4 · x · also picked, dev-speed"), (0, "fix · PR #5 · y · also picked")])
            with redirect_stdout(io.StringIO()), _rs514(io.StringIO()):
                _stray15 = stray(["--also", "token-usage"], _r15)
            case("also: outside --add is a stray flag", _stray15, 2)
            _dup = _add15("dup", "token-usage", "--also", "picked", "--also", "dev-speed", "--also", "picked")
            case("also: a repeated --also is stored once, in first-written order",
                 (_dup[0], [e.get("also") for e in read_ledger(_l15)[0] if e["id"] == "dup"]), (0, [["picked", "dev-speed"]]))
            _r15b = _r15 / "no-tree"
            (_r15b / "docs").mkdir(parents=True)
            _gone = _add15("gone", "dev-speed", where=_r15b)
            (_r15b / FEATURES_REL).write_text("# Feature map\n\nno node\n")
            _none = _add15("none", "dev-speed", where=_r15b)
            case("G5: the tree unreadable is CANNOT RUN",
                 [(r, "CANNOT RUN" in e and FEATURES_REL in e) for r, e in (_gone, _none)] +
                 [(_r15b / LEDGER_REL).exists()], [(2, True), (2, True), False])
            # an entry written before the rename (no G5 then) is read, shown and closed as it was
            ledger_add(_l15, "pre", "an older job", "close it", "11-20 10:00", goal="dev-speed-first",
                       thread="side · PR #9 · y", after=[], also=["harness-speed"])
            _pre_also = [e.get("also") for e in read_ledger(_l15)[0] if e["id"] == "pre"]
            _shown = collect(_r15, run=NOTHING_OPEN, now="T")
            with redirect_stdout(io.StringIO()), _rs514(io.StringIO()):
                _closed = main(["--done", "pre"], root=_r15, run=_self_test_on(NO_GIT, "master"))
            case("an old entry under a former slug is still read",
                 ("[pre] an older job" in _shown, _closed, "pre" in _ids15(), _pre_also),
                 (True, 0, False, [["harness-speed"]]))
        finally:
            shutil.rmtree(_r15, ignore_errors=True)
        # ── backlog #650 (Phase 6 redesign): a prerequisite is DECLARED once, at --add, and never read from prose ──
        _led650 = root / "led650" / "inflight.jsonl"
        ledger_add(_led650, "a2", "w", "d", "T", goal="g", thread="fix · backlog #11 · x",
                   after=[("PR", 442), ("backlog", 394)])
        ledger_add(_led650, "a0", "w", "d", "T", goal="g", thread="fix · backlog #11 · x", after=[])
        ledger_add(_led650, "anone", "w", "d", "T")
        case("⭐ backlog #650: `after` is STORED on every entry as `kind #n` strings in the order given, `[]` for none "
             "— three inputs in ONE case",
             [(e["id"], e.get("after")) for e in read_ledger(_led650)[0]],
             [("a2", ["PR #442", "backlog #394"]), ("a0", []), ("anone", [])])
        case("⭐ backlog #650: a REPEATED ref and one of the entry's OWN thread refs are refused; the same number of the "
             "other kind is a different ref and is accepted",
             [attempt(lambda: ledger_add(_led650, "r", "w", "d", "T", goal="g", thread="fix · PR #1 · x", after=a))
              for a in ([("PR", 5), ("PR", 5)], [("PR", 1)], [("backlog", 1)])],
             ["raised ValueError", "raised ValueError", "accepted"])
        _r650 = Path(tempfile.mkdtemp(prefix="ss-650-"))
        _tree_world(_r650)
        try:
            _l650 = _r650 / LEDGER_REL
            _base = ["--goal", "g", "--thread", "fix · backlog #11 · x"]
            _errs = []
            _rcs650 = []
            for _argv in (["--add", "noafter", "w", "d", *_base, "--done-when", "none"],   # lacks ONLY --after
                          ["--add", "prose", "w", "d", *_base, "--after", "waiting for PR #442", "--done-when", "none"],
                          ["--add", "badsep", "w", "d", *_base, "--after", "PR #442,backlog #1", "--done-when", "none"],
                          ["--add", "two", "w", "d", *_base, "--after", "PR #442, backlog #394", "--done-when", "none"],
                          ["--add", "none", "w", "d", *_base, "--after", "none", "--done-when", "none"]):
                _buf = io.StringIO()
                with redirect_stdout(io.StringIO()), _rs514(_buf):
                    _rcs650.append(main(_argv, root=_r650, run=NO_GIT))
                _errs.append(_buf.getvalue())
            case("⭐ backlog #650: `--add` REQUIRES --after — missing, prose or a wrong separator is CANNOT RUN (exit 2, "
                 "nothing written); `PR #N, backlog #M` and `none` are written — five inputs, ONE case",
                 (_rcs650, [(e["id"], e["after"]) for e in read_ledger(_l650)[0]]),
                 ([2, 2, 2, 0, 0], [("two", ["PR #442", "backlog #394"]), ("none", [])]))
            case("backlog #650: the refusals ASK the question and name both legal forms",
                 [("does this work wait on a PR or a backlog row" in e, "--after 'PR #N'" in e, "--after none" in e)
                  for e in _errs[:3]], [(True, True, True)] * 3)
            # --set-after rewrites ONE key and keeps every other, `at` included (re-adding would reset the idle clock)
            _l650.write_text(json.dumps({"id": "old", "what": "w", "on_done": "d", "at": "11-05 13:42", "kind": "routine",
                                         "goal": "g", "thread": "fix · backlog #11 · x"}) + "\n")
            _seen = []
            for _v in ("PR #442", "none"):
                with redirect_stdout(io.StringIO()), _rs514(io.StringIO()):
                    _rc = main(["--set-after", "old", _v], root=_r650, run=NO_GIT)
                _seen.append((_rc, read_ledger(_l650)[0]))
            case("⭐ backlog #650: --set-after rewrites `after` and keeps every other key, `at` included — two values over "
                 "ONE entry",
                 [(rc, [(e["at"], e["after"], e["kind"], e["thread"]) for e in es]) for rc, es in _seen],
                 [(0, [("11-05 13:42", ["PR #442"], "routine", "fix · backlog #11 · x")]),
                  (0, [("11-05 13:42", [], "routine", "fix · backlog #11 · x")])])
            _before = _l650.read_bytes()
            _set_rcs = []
            for _argv in (["--set-after", "nope", "PR #1"], ["--set-after", "old", "backlog #11"],
                          ["--set-after", "old", "after PR #1"]):
                with redirect_stdout(io.StringIO()), _rs514(io.StringIO()):
                    _set_rcs.append(main(_argv, root=_r650, run=NO_GIT))
            case("backlog #650: --set-after on an unknown id is exit 1, a self-reference or prose is exit 2 — and the "
                 "ledger is byte-identical after all three",
                 (_set_rcs, _l650.read_bytes() == _before), ([1, 2, 2], True))
        finally:
            shutil.rmtree(_r650, ignore_errors=True)
        case("backlog #650: --after outside --add is a stray flag, CANNOT RUN",
             stray(["--after", "none"], root), 2)
        # ── backlog #996 (goal-tree true status, Task 1): a FINISH LINE is DECLARED at --add, never inferred ──
        _r996 = Path(tempfile.mkdtemp(prefix="ss-996-"))
        _tree_world(_r996)
        try:
            _l996 = _r996 / LEDGER_REL
            _b996 = ["--goal", "g", "--thread", "fix · backlog #11 · x", "--after", "none"]

            def _run996(argv):
                """(rc, stderr) of one `main` call in the #996 world."""
                _e = io.StringIO()
                with redirect_stdout(io.StringIO()), _rs514(_e):
                    _rc = main(argv, root=_r996, run=NO_GIT)
                return _rc, _e.getvalue()

            def _ids996():
                return [(e["id"], e.get("done_when", "ABSENT")) for e in read_ledger(_l996)[0]] if _l996.exists() else []

            _rc1, _err1 = _run996(["--add", "nodw", "w", "d", *_b996])
            case("⭐ backlog #996 T1 row 1: `--add` REQUIRES --done-when — missing is CANNOT RUN (exit 2), the refusal "
                 "text on stderr, nothing written",
                 (_rc1, ADD_NEEDS_DONE_WHEN in _err1, _ids996()), (2, True, []))
            _got2 = []
            for _id, _v in (("two", "PR #7, backlog #9"), ("two", "backlog #3")):
                _got2.append((_run996(["--add", _id, "w", "d", *_b996, "--done-when", _v])[0], _ids996()))
            case("⭐ backlog #996 T1 row 2: refs are stored as `kind #n` strings, `after`'s form — two values over ONE id",
                 _got2, [(0, [("two", ["PR #7", "backlog #9"])]), (0, [("two", ["backlog #3"])])])
            case("⭐ backlog #996 T1 row 3: `--done-when none` is stored as an EMPTY LIST, the key present",
                 (_run996(["--add", "nn", "w", "d", *_b996, "--done-when", "none"])[0],
                  [e.get("done_when", "ABSENT") for e in read_ledger(_l996)[0] if e["id"] == "nn"]), (0, [[]]))
            _before4 = _l996.read_bytes()
            case("⭐ backlog #996 T1 row 4: prose, a bare `#N` and a `,` without its space are refused (exit 2), "
                 "nothing written",
                 ([_run996(["--add", "p", "w", "d", *_b996, "--done-when", _v])[0]
                   for _v in ("when PR 7 merges", "#7", "PR #7,backlog #9")], _l996.read_bytes() == _before4),
                 ([2, 2, 2], True))
            _rc5, _err5 = _run996(["--add", "p", "w", "d", *_b996, "--done-when", "plan x Task 3"])
            case("backlog #996 T1 row 5: a plan task is refused BY NAME — exit 2, the text names backlog #999",
                 (_rc5, "backlog #999" in _err5, _l996.read_bytes() == _before4), (2, True, True))
            _got5b = [_run996(["--add", "p", "w", "d", *_b996, "--done-when", _v]) for _v in ("plan x task 3", "TASK3")]
            case("backlog #996 r1 CL-L2: the plan-task refusal is case-blind — `task 3` and `TASK3` are refused BY NAME "
                 "too (exit 2, the text names backlog #999), nothing written",
                 ([(_rc, "backlog #999" in _err) for _rc, _err in _got5b], _l996.read_bytes() == _before4),
                 ([(2, True), (2, True)], True))
            _l996.write_text(json.dumps({"id": "old", "what": "w", "on_done": "d", "at": "11-05 13:42", "kind": "routine",
                                         "goal": "g", "thread": "fix · backlog #11 · x", "after": []}) + "\n")
            _seen6 = []
            for _v in ("PR #8", "PR #8, backlog #2"):
                _rc6 = _run996(["--set-done-when", "old", _v])[0]
                _seen6.append((_rc6, read_ledger(_l996)[0]))
            _ref6 = {"id": "old", "what": "w", "on_done": "d", "at": "11-05 13:42", "kind": "routine", "goal": "g",
                     "thread": "fix · backlog #11 · x", "after": []}
            case("⭐ backlog #996 T1 row 6: --set-done-when rewrites `done_when` and keeps every other key, `at` "
                 "byte-identical — two values over ONE entry",
                 _seen6, [(0, [_ref6 | {"done_when": ["PR #8"]}]), (0, [_ref6 | {"done_when": ["PR #8", "backlog #2"]}])])
            _before7 = _l996.read_bytes()
            case("backlog #996 T1 row 7: --set-done-when on an unknown id is exit 1, the ledger byte-identical",
                 (_run996(["--set-done-when", "nope", "PR #8"])[0], _l996.read_bytes() == _before7), (1, True))
            _lock8 = _l996.with_suffix(_l996.suffix + ".lock")
            _lock8.touch()
            _lock8.chmod(0)
            try:
                _rc8, _err8 = _run996(["--add", "nodw", "w", "d", *_b996])
            finally:
                _lock8.chmod(0o644)
            case("backlog #996 T1 row 8: the refusal comes BEFORE the lock — an unwritable lock still gives row 1's "
                 "exit 2 and text, not a lock error",
                 (_rc8, ADD_NEEDS_DONE_WHEN in _err8, "lock" in _err8), (2, True, False))
            _old9 = {"id": "pre", "what": "an older job", "on_done": "d", "at": "11-05 13:42", "kind": "routine"}
            _es9, _pb9, _ = _parse(json.dumps(_old9).encode() + b"\n")
            case("backlog #996 T1 row 9: an entry written before this plan (no `done_when` key) still parses, and the "
                 "block prints it exactly as it prints the same entry carrying the key (the block does not change)",
                 (_es9, _pb9, "[pre] an older job" in render(None, "x", _es9, [], "now"),
                  render(None, "x", _es9, [], "now") == render(None, "x", [_old9 | {"done_when": ["PR #1"]}], [], "now")),
                 ([_old9], [], True, True))
            _before10 = _l996.read_bytes()
            case("⭐ backlog #996 T1 row 10: a ref given twice is refused (exit 2), nothing written",
                 (_run996(["--add", "dup", "w", "d", *_b996, "--done-when", "PR #7, PR #7"])[0],
                  _l996.read_bytes() == _before10), (2, True))
            case("backlog #996 T1 row 11: the entry's OWN thread ref is ALLOWED as its done-when (its own PR is the usual "
                 "finish line)",
                 (_run996(["--add", "own", "w", "d", "--goal", "g", "--thread", "fix · PR #7 · x", "--after", "none",
                           "--done-when", "PR #7"])[0],
                  [e.get("done_when") for e in read_ledger(_l996)[0] if e["id"] == "own"]), (0, [["PR #7"]]))
            # the library call itself, at two distinct values and omitted, so no case reads `done_when` as a constant
            _d996 = _r996 / "direct.jsonl"
            ledger_add(_d996, "d1", "w", "d", "T", done_when=[("PR", 8), ("backlog", 4)])
            ledger_add(_d996, "d2", "w", "d", "T", done_when=[])
            ledger_add(_d996, "d3", "w", "d", "T")
            case("backlog #996 T1 row 12: `ledger_add(done_when=…)` stores its `(kind, n)` pairs as `kind #n` strings, an empty list as `[]`, "
                 "and an omitted one as no key",
                 [(e["id"], e.get("done_when", "ABSENT")) for e in read_ledger(_d996)[0]],
                 [("d1", ["PR #8", "backlog #4"]), ("d2", []), ("d3", "ABSENT")])
        finally:
            shutil.rmtree(_r996, ignore_errors=True)
        # ── backlog #652: a DATED wait is declared (`--until <mm-dd>`), so the goal tree can see it pass ──
        _r652 = Path(tempfile.mkdtemp(prefix="ss-652-"))

        def _safe(fn, *a, **kw):
            """A raise is a FAILED case, never a crash of the whole suite."""
            try:
                return fn(*a, **kw)
            except Exception as exc:              # noqa: BLE001 - reported as the case's value
                return f"RAISED {type(exc).__name__}: {exc}"
        try:
            _l652 = _r652 / LEDGER_REL
            _tree_world(_r652)
            _b652 = ["--goal", "g", "--thread", "fix · backlog #11 · x", "--after", "none", "--done-when", "none"]
            _rcs652, _errs652 = [], []
            for _argv in (["--add", "dated", "w", "d", *_b652, "--until", "11-06"],
                          ["--add", "leap", "w", "d", *_b652, "--until", "02-29"],
                          ["--add", "short", "w", "d", *_b652, "--until", "11-6"],
                          ["--add", "month13", "w", "d", *_b652, "--until", "13-01"],
                          ["--add", "feb30", "w", "d", *_b652, "--until", "02-30"],
                          ["--add", "full", "w", "d", *_b652, "--until", "2026-11-06"],
                          ["--add", "none", "w", "d", *_b652, "--until", "none"],
                          ["--add", "plain", "w", "d", *_b652]):
                _buf = io.StringIO()
                with redirect_stdout(io.StringIO()), _rs514(_buf):
                    _rcs652.append(main(_argv, root=_r652, run=NO_GIT))
                _errs652.append(_buf.getvalue())
            # r1 F1: the stored form is a full `YYYY-MM-DD`, the first such day on or after TODAY (the real clock here,
            # so the case asserts the rule's bounds; `parse_until`'s own case pins exact years on fixed days)
            _today652 = dt.date.today()
            _ok652 = lambda v, md, span: (isinstance(v, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", v) is not None
                                          and v[5:] == md and 0 <= (dt.date.fromisoformat(v) - _today652).days < span)
            _got652 = [(e["id"], e.get("until")) for e in read_ledger(_l652)[0]]
            case("⭐ backlog #652: --add --until STORES a valid `mm-dd` as a full `YYYY-MM-DD` on or after today (02-29 "
                 "within four years); a short, impossible or full date and `none` are CANNOT RUN with nothing "
                 "written; none given stores no key — eight inputs, ONE case",
                 (_rcs652, [i for i, _ in _got652], [_ok652(v, md, sp) for (_, v), md, sp in
                                                     zip(_got652, ("11-06", "02-29"), (366, 4 * 366))],
                  _got652[2:]),
                 ([0, 0, 2, 2, 2, 2, 2, 0], ["dated", "leap", "plain"], [True, True], [("plain", None)]))
            _days652 = [dt.date(2026, 11, 15), dt.date(2026, 11, 6), dt.date(2026, 11, 20), dt.date(2026, 12, 31),
                        dt.date(2026, 3, 1), dt.date(2028, 2, 29), dt.date(2028, 3, 1), dt.date(2026, 11, 15)]
            case("⭐ backlog #652 r1 F1/F2/F3: the YEAR is settled at WRITE time — the first `mm-dd` on or after the "
                 "day it is written: a passed 11-06 is next year's, 11-06 on 11-06 is that day, a December date set in "
                 "November is this December, 01-02 on 12-31 is next January, 02-29 is the next leap day (on 02-29 "
                 "itself, that day), and a June date read in November is next June — never already passed",
                 [_safe(parse_until, v, d) for v, d in zip(("11-06", "11-06", "12-05", "01-02", "02-29", "02-29",
                                                             "02-29", "06-01"), _days652)],
                 ["2027-11-06", "2026-11-06", "2026-12-05", "2027-01-02", "2028-02-29", "2028-02-29", "2032-02-29",
                  "2027-06-01"])
            case("backlog #652: an --until refusal names the legal form",
                 ["--until <mm-dd>" in e for e in _errs652[2:7]], [True] * 5)
            _l652.write_text(json.dumps({"id": "old", "what": "w", "on_done": "d", "at": "11-05 13:42", "kind": "routine",
                                         "after": ["PR #1"], "goal": "g", "thread": "fix · backlog #11 · x"}) + "\n")
            _seen652 = []
            for _v in ("11-20", "12-30", "none"):
                with redirect_stdout(io.StringIO()), _rs514(io.StringIO()):
                    _rc = main(["--set-until", "old", _v], root=_r652, run=NO_GIT)
                _seen652.append((_rc, [(e["at"], e.get("until") and e["until"][4:], e["kind"], e["after"])
                                       for e in read_ledger(_l652)[0]]))
            case("⭐ backlog #652: --set-until rewrites `until` (a full date, its year from the day it is SET, r1 F1) and "
                 "keeps every other key, `at` included; `none` removes it — three values over ONE entry",
                 _seen652, [(0, [("11-05 13:42", "-11-20", "routine", ["PR #1"])]),
                            (0, [("11-05 13:42", "-12-30", "routine", ["PR #1"])]),
                            (0, [("11-05 13:42", None, "routine", ["PR #1"])])])
            _l652.write_text(json.dumps({"id": "old", "what": "w", "on_done": "d", "at": "01-10 09:00", "kind": "routine",
                                         "after": []}) + "\n")
            _set652b = []
            for _v in ("12-05", "11-21"):
                _set652b.append((_safe(ledger_set_until, _l652, "old", _v, dt.date(2026, 11, 20)),
                                 [e.get("until") for e in read_ledger(_l652)[0]]))
            case("⭐ backlog #652 r1 F1 (Claude MAJOR): ledger_set_until settles the year from the day it is SET (its "
                 "`today`), never from the entry's `at` — a 12-05 and an 11-21 set on 11-20 on an entry recorded 01-10 "
                 "are this year's",
                 _set652b, [(True, ["2026-12-05"]), (True, ["2026-11-21"])])
            _before652 = _l652.read_bytes()
            _set652 = []
            for _argv in (["--set-until", "nope", "11-20"], ["--set-until", "old", "11-31"],
                          ["--set-until", "old", "next friday"]):
                with redirect_stdout(io.StringIO()), _rs514(io.StringIO()):
                    _set652.append(main(_argv, root=_r652, run=NO_GIT))
            case("backlog #652: --set-until on an unknown id is exit 1, an impossible or prose date exit 2 — and the "
                 "ledger is byte-identical after all three",
                 (_set652, _l652.read_bytes() == _before652), ([1, 2, 2], True))
            _ld652 = _r652 / "direct.jsonl"
            _safe(ledger_add, _ld652, "du", "w", "d", "T", until="01-02", today=dt.date(2026, 12, 31))
            _safe(ledger_add, _ld652, "dv", "w", "d", "T", until="01-02", today=dt.date(2026, 1, 2))
            ledger_add(_ld652, "dn", "w", "d", "T")
            case("backlog #652 (fixture variation): ledger_add(until=) STORES the full date its `today` settles — two "
                 "days, two years — and one called without it stores no key; three calls, read back",
                 [(e["id"], e.get("until")) for e in read_ledger(_ld652)[0]],
                 [("du", "2027-01-02"), ("dv", "2026-01-02"), ("dn", None)])
        finally:
            shutil.rmtree(_r652, ignore_errors=True)
        case("backlog #652: --until outside --add is a stray flag, CANNOT RUN",
             stray(["--until", "11-06"], root), 2)
        # ── backlog #672: a ledger entry may DECLARE the worktree its agent builds in; the goal tree reads it ──
        _r672 = Path(tempfile.mkdtemp(prefix="ss-672-"))
        try:
            _l672 = _r672 / LEDGER_REL
            _tree_world(_r672)
            _wa, _wb = _r672 / "wt-a", _r672 / "wt-b"
            _wa.mkdir()
            _wb.mkdir()
            _b672 = ["--goal", "g", "--thread", "fix · backlog #11 · x", "--after", "none", "--done-when", "none"]
            _rcs672 = []
            for _argv in (["--add", "with", "w", "d", *_b672, "--worktree", str(_wa)],
                          ["--add", "gone", "w", "d", *_b672, "--worktree", str(_r672 / "nope")],
                          ["--add", "without", "w", "d", *_b672]):
                with redirect_stdout(io.StringIO()), _rs514(io.StringIO()):
                    _rcs672.append(main(_argv, root=_r672, run=NO_GIT))
            case("⭐ backlog #672: --add --worktree STORES the directory, absolute; a missing directory is CANNOT RUN with "
                 "nothing written; none given stores no key — three inputs, ONE case",
                 (_rcs672, [(e["id"], e.get("worktree")) for e in read_ledger(_l672)[0]]),
                 ([0, 2, 0], [("with", str(_wa)), ("without", None)]))
            # PR #606 fixture variation: ledger_add itself, called with a worktree and without one, read back
            _l672d = _r672 / "direct.jsonl"
            ledger_add(_l672d, "dw", "w", "d", "T", worktree=str(_wb))
            ledger_add(_l672d, "dn", "w", "d", "T")
            case("PR #606 (fixture variation): ledger_add(worktree=) STORES the directory it is given, and one called "
                 "without it stores no key — two calls, read back",
                 [(e["id"], e.get("worktree")) for e in read_ledger(_l672d)[0]], [("dw", str(_wb)), ("dn", None)])
            _l672.write_text(json.dumps({"id": "old", "what": "w", "on_done": "d", "at": "11-05 13:42", "kind": "routine",
                                         "after": ["PR #1"], "goal": "g", "thread": "fix · backlog #11 · x"}) + "\n")
            _seen672 = []
            for _v in (str(_wb), "none"):
                with redirect_stdout(io.StringIO()), _rs514(io.StringIO()):
                    _rc = main(["--set-worktree", "old", _v], root=_r672, run=NO_GIT)
                _seen672.append((_rc, [(e["at"], e.get("worktree"), e["kind"], e["after"]) for e in read_ledger(_l672)[0]]))
            case("⭐ backlog #672: --set-worktree rewrites `worktree` and keeps every other key, `at` included; `none` "
                 "removes it — two values over ONE entry",
                 _seen672, [(0, [("11-05 13:42", str(_wb), "routine", ["PR #1"])]),
                            (0, [("11-05 13:42", None, "routine", ["PR #1"])])])
            _before672 = _l672.read_bytes()
            _set672 = []
            for _argv in (["--set-worktree", "nope", str(_wb)], ["--set-worktree", "old", str(_r672 / "nope")]):
                with redirect_stdout(io.StringIO()), _rs514(io.StringIO()):
                    _set672.append(main(_argv, root=_r672, run=NO_GIT))
            case("backlog #672: --set-worktree on an unknown id is exit 1, a missing directory exit 2 — and the ledger is "
                 "byte-identical after both",
                 (_set672, _l672.read_bytes() == _before672), ([1, 2], True))
            # PR #606 r1 Claude F4: a RELATIVE path is stored absolute — the served goal tree reads it from a private
            # clone with another cwd, where `wt-a` would read `worktree gone`
            _cwd672 = os.getcwd()
            try:
                os.chdir(_wa.parent)
                with redirect_stdout(io.StringIO()), _rs514(io.StringIO()):
                    _rc_rel = main(["--set-worktree", "old", "wt-a"], root=_r672, run=NO_GIT)
                _want_rel = os.path.join(os.getcwd(), "wt-a")
            finally:
                os.chdir(_cwd672)
            case("r1 Claude F4: --set-worktree with a RELATIVE path stores it ABSOLUTE, against the cwd it was given in",
                 (_rc_rel, [e.get("worktree") for e in read_ledger(_l672)[0]]), (0, [_want_rel]))
            # PR #606 r1 Claude F6: the MAIN checkout (or any directory holding it) is never a builder's worktree — hooks
            # write under its `.claude/` every turn and every builder worktree nests inside it, so it would read
            # `building` for ever (agent-watchdog's docstring: watch builder worktrees, not the main checkout)
            (_r672 / ".claude").mkdir(exist_ok=True)
            _before_main = _l672.read_bytes()
            _main672 = []
            for _v in (str(_r672), str(_r672.parent), str(_r672 / ".claude")):
                with redirect_stdout(io.StringIO()), _rs514(io.StringIO()):
                    _main672.append(main(["--set-worktree", "old", _v], root=_r672, run=NO_GIT))
            with redirect_stdout(io.StringIO()), _rs514(io.StringIO()):
                _main672.append(main(["--add", "m", "w", "d", *_b672, "--worktree", str(_r672)], root=_r672, run=NO_GIT))
            case("⭐ r1 Claude F6: --worktree / --set-worktree REFUSE the main checkout, a directory holding it, and its "
                 "`.claude/` — exit 2 each, the ledger byte-identical; a worktree beside them is still accepted (above)",
                 (_main672, _l672.read_bytes() == _before_main), ([2, 2, 2, 2], True))
        finally:
            shutil.rmtree(_r672, ignore_errors=True)
        with _rs514(io.StringIO()):
            case("backlog #672: --worktree outside --add is a stray flag, CANNOT RUN",
                 stray(["--worktree", str(root)], root), 2)
        ledger_done(led, "job5")   # the cases below count this ledger's entries
        refused = []
        for fn, args in ((ledger_add, (led, " ", "w", "d", "T")), (ledger_done, (led, ""))):
            try:
                fn(*args)
            except ValueError:
                refused.append(fn.__name__)
        case("⭐ an EMPTY id is refused by add and done — no entry can be impossible to remove (r3 F5)",
             refused, ["ledger_add", "ledger_done"])
        other = root / "elsewhere" / "inflight.jsonl"
        ledger_add(other, "x", "w with a separator", "d", "T9")
        case("⭐ a Unicode separator inside a value survives the round trip as ONE job",
             ([e["what"] for e in read_ledger(other)[0]], read_ledger(other)[1]), (["w with a separator"], []))
        ext = root / "external" / "inflight.jsonl"   # written by SOMETHING ELSE, with a raw U+2028 inside a value
        ext.parent.mkdir(parents=True)
        ext.write_bytes(('{"id": "e", "what": "a b", "on_done": "d", "at": "T"}\n').encode("utf-8"))
        case("⭐ a line written elsewhere with a RAW U+2028 in a value is still ONE readable job — split on \\n only",
             ([e["id"] for e in read_ledger(ext)[0]], read_ledger(ext)[1]), (["e"], []))
        case("done at another path removes there, and leaves this ledger alone",
             (ledger_done(other, "x"), read_ledger(other)[0], [e["id"] for e in read_ledger(led)[0]]), (True, [], ["job1"]))
        with open(led, "ab") as fh:
            fh.write(b'{"id":"lost-job"\n' + b'{"id":"bin\xff"}\n')
        case("⭐ unreadable ledger lines — bad JSON and bad UTF-8 — are REPORTED, not dropped",
             (len(read_ledger(led)[0]), len(read_ledger(led)[1])), (1, 2))
        ledger_add(led, "job3", "w", "d", "T4")
        case("⭐ ...and an update writes them back BYTE-FOR-BYTE",
             (b'{"id":"lost-job"\n' in led.read_bytes(), b'{"id":"bin\xff"}\n' in led.read_bytes()), (True, True))
        fifo = root / "fifo-root" / LEDGER_REL
        fifo.parent.mkdir(parents=True)
        os.mkfifo(fifo)
        fifo_read = attempt(lambda: read_ledger(fifo)) == "accepted" and (read_ledger(fifo)[1] or [""])[0]
        case("⭐ a ledger that is NOT a regular file is refused without reading (a FIFO hung the hook)",
             bool(fifo_read) and str(fifo_read).endswith("NOT READ (a pipe would block the hook)"), True)
        big = root / "big-root" / LEDGER_REL
        big.parent.mkdir(parents=True)
        big.write_bytes(b"x" * (MAX_LEDGER + 1))
        case("⭐ a ledger over MAX_LEDGER is refused unread (r3 F4: 139 MB took 35 s)",
             ("over" in read_ledger(big)[1][0], read_ledger(big)[0]), (True, []))

        before = big.read_bytes()
        case("⭐ --add against an OVERSIZED ledger is REFUSED and leaves it byte-identical (backlog #369 falsifier)",
             (attempt(ledger_add, big, "n", "w", "d", "T"), big.read_bytes() == before), ("refused", True))
        case("⭐ --done against an OVERSIZED ledger is REFUSED too, never 'no such id' (backlog #369 falsifier)",
             (attempt(ledger_done, big, "n"), big.read_bytes() == before), ("refused", True))
        near = root / "near" / LEDGER_REL
        near.parent.mkdir(parents=True)
        ledger_add(near, "a", "x" * (MAX_LEDGER - 200), "d", "T")
        snap = near.read_bytes()
        case("⭐ an add that would take the ledger OVER the cap is refused BEFORE replacing it",
             (attempt(ledger_add, near, "b", "y" * 400, "d", "T"), near.read_bytes() == snap,
              [e["id"] for e in read_ledger(near)[0]]), ("refused", True, ["a"]))
        case("a ledger that is not a regular file refuses an update too",
             attempt(ledger_add, fifo, "n", "w", "d", "T"), "refused")
        from contextlib import redirect_stderr
        _tree_world(big.parent.parent)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            big_rc = main(["--add", "n", "w", "d", "--goal", "g", "--thread", "fix · PR #1 · x", "--after", "none", "--done-when", "none"], root=big.parent.parent, run=NO_GIT)
        case("main --add on an oversized ledger exits 2 (CANNOT RUN), file untouched",
             (big_rc, big.read_bytes() == before), (2, True))
        at = root / "at-cap" / LEDGER_REL
        at.parent.mkdir(parents=True)
        line = json.dumps({"id": "z", "what": "w", "on_done": "d", "at": "T"}).encode() + b"\n"
        at.write_bytes(line + b"#" * (MAX_LEDGER - len(line) - 1) + b"\n")
        case("⭐ a ledger of EXACTLY the cap is read WHOLE by the block AND by an update — one rule (PR #413 r1)",
             (len(at.read_bytes()), [e["id"] for e in read_ledger(at)[0]], attempt(ledger_done, at, "z")),
             (MAX_LEDGER, ["z"], "accepted"))
        uni = root / "uni" / LEDGER_REL
        made = attempt(ledger_add, uni, "u", "é" * 20000, "d", "T")
        case("⭐ a non-ASCII ledger under the cap stays under it when rewritten — no re-escaping (PR #413 r1)",
             (made, attempt(ledger_done, uni, "u"), read_ledger(uni)[0]), ("accepted", "accepted", []))
        real = root / "real-target"
        real.write_text(json.dumps({"id": "old", "what": "w", "on_done": "d", "at": "T"}) + "\n")
        linked = root / "linked" / LEDGER_REL
        linked.parent.mkdir(parents=True)
        os.symlink(real, linked)
        case("⭐ a SYMLINKED ledger is refused by the block and by an update, and the link survives (PR #413 r1)",
             ("symlink is refused" in (read_ledger(linked)[1] or [""])[0], attempt(ledger_add, linked, "n", "w", "d", "T"),
              linked.is_symlink()), (True, "refused", True))
        lk = root / "lockdir" / LEDGER_REL
        lk.parent.mkdir(parents=True)
        lk.write_text("")
        os.symlink(lk, lk.with_suffix(lk.suffix + ".lock"))
        case("⭐ a SYMLINKED lock file is refused, so no writer can lock a replaceable inode (PR #413 r1)",
             attempt(ledger_add, lk, "n", "w", "d", "T"), "refused")
        racers = root / "race" / "inflight.jsonl"
        threads = [threading.Thread(target=ledger_add, args=(racers, f"j{i}", "w", "d", "T")) for i in range(20)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        case("⭐ 20 concurrent adds keep all 20 jobs", len(read_ledger(racers)[0]), 20)

        seen: list = []

        def fake(cmd, cwd, timeout=TIMEOUT):
            seen.append((cmd[:3], timeout))
            if cmd[:2] == ["gh", "api"]:   # backlog #651 redesign: the green markers, one page
                return 0, _pgm([_m15])
            if cmd[0] == "git":   # `root` is the main checkout, so its own workflow decides the sweep's lines
                (root / ".git").mkdir(exist_ok=True)
                return 0, str(root / ".git")
            if cmd[:3] == ["gh", "issue", "list"]:
                return 0, json.dumps(red)
            if cmd[:3] == ["gh", "pr", "list"]:
                return 0, json.dumps([pr])
            raise AssertionError(f"the stand-in `fake` has no answer for {cmd[:3]}")

        def _workflows(where: Path, suffix: str = ".yml", **files: str) -> Path:
            """`where` with a .github/workflows/ that holds each `<name><suffix>`."""
            (where / WORKFLOWS_REL).mkdir(parents=True, exist_ok=True)
            for name, text in files.items():
                (where / WORKFLOWS_REL / f"{name}{suffix}").write_bytes(text.encode("latin-1"))
            return where

        def _sweep_lines(where: Path, main: Path | None = None, git: tuple[int, str] | None = None
                         ) -> tuple[list[str], list[str]]:
            """(which of the nightly sweep's two lines collect() prints for `where`, the gh subcommands it ran). git is
            never run: its answer is `git`, or else one that names `main` (`where` itself by default)."""
            asked: list = []
            common = (main or where) / ".git"
            common.mkdir(exist_ok=True)
            answer = git or (0, str(common))

            def run(cmd, cwd, timeout=TIMEOUT):
                asked.append(cmd)
                return answer if cmd[0] == "git" else fake(cmd, cwd, timeout)
            text = collect(where, run=run, now="T")
            return ([p for p in ("SWEEP-RED ISSUES", "FULL SWEEP") if any(l.startswith(p) for l in text.splitlines())],
                    [c[1] for c in asked if c[0] == "gh"])
        _both8, _none8 = (["SWEEP-RED ISSUES", "FULL SWEEP"], ["pr", "issue", "api"]), ([], ["pr"])
        _workflows(root, ci="name: full-sweep-green\n")   # this fixture root is a project that has the nightly sweep
        (root / "cut8-none").mkdir()
        (root / "cut8-other" / WORKFLOWS_REL / "a-folder").mkdir(parents=True)
        case("explain wave 4 cut 8: no workflow holds the marker, no line and no call",
             (_sweep_lines(root / "cut8-none"),
              _sweep_lines(_workflows(root / "cut8-other", ci="name: tests\n", lint="name: full-sweep\n"))),
             (_none8, _none8))
        case("explain wave 4 cut 8: a main checkout that git cannot name keeps both lines",
             (_sweep_lines(root / "cut8-none", git=(124, "timed out")),
              _sweep_lines(root / "cut8-none", git=(0, "")),
              _sweep_lines(root / "cut8-other", git=(128, "fatal: not a git repository"))), (_both8,) * 3)
        case("explain wave 4 cut 8: a workflow holds the marker, both lines",
             (_sweep_lines(_workflows(root / "cut8-one", ".yaml", nightly="# caf\xe9\nwith:\n  name: full-sweep-green\n")),
              _sweep_lines(_workflows(root / "cut8-second", a="name: tests\n", b="name: full-sweep-green\n"))),
             (_both8, _both8))
        _name8 = MARKER_NAME
        try:
            globals()["MARKER_NAME"] = "other-marker"
            _renamed8 = (_sweep_lines(_workflows(root / "cut8-renamed", ci="name: other-marker\n")),
                         _sweep_lines(root / "cut8-one"))
        finally:
            globals()["MARKER_NAME"] = _name8
        case("explain wave 4 cut 8: the name read is the marker's own", _renamed8, (_both8, _none8))
        (root / "cut8-file" / ".github").mkdir(parents=True)
        (root / "cut8-file" / WORKFLOWS_REL).write_text("not a folder")

        def _denied8(method: str, name: str) -> tuple[list[str], list[str]]:
            """`_sweep_lines` of a project without the marker while Path.<method> of `name` is refused. Injected, since
            root ignores a permission bit."""
            real = getattr(Path, method)

            def refuse(path):
                if path.name == name:
                    raise PermissionError(13, "Permission denied", str(path))
                return real(path)
            setattr(Path, method, refuse)
            try:
                return _sweep_lines(root / "cut8-other")
            finally:
                setattr(Path, method, real)
        case("explain wave 4 cut 8: a workflows folder that cannot be read keeps both lines",
             (_sweep_lines(root / "cut8-file"), _denied8("iterdir", "workflows")), (_both8, _both8))
        _workflows(root / "cut8-dangling", ci="name: tests\n")
        os.symlink("no-such-file", root / "cut8-dangling" / WORKFLOWS_REL / "nightly.yml")
        case("explain wave 4 cut 8: a workflow that cannot be read keeps both lines",
             (_sweep_lines(root / "cut8-dangling"), _denied8("read_bytes", "ci.yml")), (_both8, _both8))
        seen.clear()
        out = collect(root, run=fake, now="T", clock=lambda: _at("2026-11-16T01:21:00"))
        first_calls = list(seen)
        git_calls = []
        fetch(root, run=lambda c, w, timeout=TIMEOUT: (git_calls.append(c[0]), (0, "[]"))[1], main=(root, None))
        case("⭐ r4 C4-F5: fetch given the caller's main-checkout answer asks git NOTHING — one answer for heading and ledger",
             git_calls, ["gh"])
        asked_git = []
        got = fetch(root / "fetch-nogit", lambda c, w, timeout=TIMEOUT: (asked_git.append(c[0]), NOTHING_OPEN(c, w))[1])
        case("...and without one it asks git itself, and says the main checkout could not be found",
             (asked_git, any("main checkout could not be found" in p for p in got[3])), (["gh", "git"], True))
        case("collect() asks gh for the PRs, the sweep-red issues and the green markers ONCE each, and wires the PR, the "
             "issue and the ledger into one block",
             ([c for c, _ in first_calls if c[0] == "gh"], "PR #7 " in out, "[job1]" in out,
              "#501 Full mutation sweep red" in out),
             ([["gh", "pr", "list"], ["gh", "issue", "list"], ["gh", "api", "repos/{owner}/{repo}/actions/artifacts?name=full-sweep-green&per_page=100"]],
              True, True, True))
        # ⟳ backlog #651 r3 C3-2: the bounded calls summed to 65 s against the hook's 60 s, and nothing added them up.
        # The limit is READ from .claude/settings.json (the SessionStart hook that runs session-state.sh), never copied.
        _hooks = [h for g in json.loads((REPO_ROOT / ".claude" / "settings.json").read_text())["hooks"]["SessionStart"]
                  for h in g["hooks"] if "session-state.sh" in h.get("command", "")]
        case("⭐ #651 r3 C3-2: COLLECT_BOUNDS are exactly the timeouts collect() passes, and their worst case (each "
             "timeout plus DRAIN) leaves HOOK_MARGIN s under the SessionStart hook's timeout in .claude/settings.json",
             (sorted(t for _, t in first_calls) == sorted(t for _, t in COLLECT_BOUNDS), len(_hooks),
              sum(t + DRAIN for _, t in COLLECT_BOUNDS) + HOOK_MARGIN <= (_hooks or [{}])[0].get("timeout", 0), HOOK_MARGIN),
             (True, 1, True, 5))
        case("⭐ #651 redesign: collect() — the hook's entry — prints the last GREEN sweep's AGE at the clock it is given "
             "(10 h, then 50 h and STALE), and CANNOT VERIFY when only the marker list fails",
             ("FULL SWEEP: last GREEN full sweep 10 h ago (run 43726583726, commit 65e6f562)." in out,
              "FULL SWEEP: ⚠ STALE — last GREEN full sweep 50 h ago" in collect(root, run=fake, now="T",
                                                                                clock=lambda: _at("2026-11-17T17:21:00")),
              "FULL SWEEP: CANNOT VERIFY — gh exited 1: HTTP 502" in collect(
                  root, run=lambda c, w, timeout=TIMEOUT: (1, "HTTP 502") if c[:2] == ["gh", "api"]
                  else fake(c, w, timeout), now="T")),
             (True, True, True))
        out = collect(root, run=lambda c, w, timeout=TIMEOUT: (1, "HTTP 502") if c[:3] == ["gh", "issue", "list"]
                      else fake(c, w, timeout), now="T")
        case("⭐ r1 C4: collect() — the hook's entry — prints CANNOT READ when only the issue list fails, beside the PRs",
             ("SWEEP-RED ISSUES: CANNOT READ — gh exited 1: HTTP 502" in out, "PR #7 " in out), (True, True))
        case("⭐ floor: collect() — the hook's own entry — prints the COMPACT block, naming the file with every entry",
             f"full: {root / LEDGER_REL}" in out, True)
        bare = root / "no-ledger-here"
        bare.mkdir()
        out = collect(bare, run=_self_test_answers("gh timeout", [_not_git, (["gh"], (124, "timed out after 30s"))]), now="21:20 PDT")
        case("⭐ a gh TIMEOUT prints CANNOT RUN that SAYS it timed out (r3 F6), at the time given",
             ("CANNOT RUN — gh exited 124: timed out after 30s" in out, "at 21:20 PDT;" in out,
              out.endswith("=== END IN FLIGHT ===")), (True, True, True))
        case("a gh list holding a non-object is CANNOT RUN, not a crash",
             "gh output unparseable" in collect(bare, run=_self_test_answers(
                 "gh non-object", [_not_git, (["gh", "pr", "list"], (0, "[null]")), *_no_sweeps]), now="T"), True)
        case("_run turns a real timeout into exit 124 with the words 'timed out'",
             _run([sys.executable, "-c", "import time; time.sleep(5)"], root, 0.3), (124, "timed out after 0.3s"))

        def gone(pid_file: Path) -> bool:
            """The pid written to `pid_file` is no longer running (polled up to 1.5 s, then killed so it cannot linger)."""
            try:
                pid = int(pid_file.read_text())
            except (OSError, ValueError):
                return False
            for _ in range(30):
                try:
                    os.kill(pid, 0)
                except ProcessLookupError:
                    return True
                time.sleep(0.05)
            os.kill(pid, signal.SIGKILL)
            return False
        lone = subprocess.Popen(["sleep", "30"], start_new_session=True)
        kill_group(lone.pid)
        kill_group(2 ** 22 + 12345)   # no such group: ignored, never raised
        case("kill_group SIGKILLs a real group and ignores one that does not exist",
             lone.wait(timeout=5), -signal.SIGKILL)
        bg = root / "bg.pid"
        rc_bg = _run(["sh", "-c", f"sleep 30 >/dev/null 2>&1 & echo $! > {bg}; echo ok"], root, 5)
        case("⭐ a call that BACKGROUNDS a process and exits leaves nothing running: its group is killed when it ends",
             (rc_bg, gone(bg)), ((0, "ok\n"), True))
        hung = root / "hung.pid"
        t0 = time.monotonic()
        rc_hung = _run(["sh", "-c", f"sleep 30 >/dev/null 2>&1 & echo $! > {hung}; wait"], root, 0.5)
        took = time.monotonic() - t0
        case("⭐ a call that TIMES OUT takes its grandchild with it — the `gh` that was `sleep 60` (PR #425 r2)",
             (rc_hung[0], took < 2.5, gone(hung)), (124, True, True))
        esc = root / "escaped.pid"
        t0 = time.monotonic()
        rc_esc = _run([sys.executable, "-c",
                       "import os, time\n"
                       "if os.fork() == 0:\n"
                       f"    os.setsid(); open({str(esc)!r}, 'w').write(str(os.getpid())); time.sleep(6)\n"
                       "else:\n    time.sleep(6)\n"], root, 0.5)
        took_esc = time.monotonic() - t0
        try:
            os.kill(int(esc.read_text()), signal.SIGKILL)   # it left the group on purpose: out of reach, by design
        except (OSError, ValueError):
            pass
        case("⭐ r3 XR3: a grandchild that calls setsid and keeps stdout cannot hold the call: drained DRAIN s, then closed",
             (rc_esc[0], took_esc < 0.5 + DRAIN + 1.0), (124, True))
        t0 = time.monotonic()
        answered = _run(["sh", "-c", "sleep 4 & echo ok; exit 0"], root, 1.0)
        case("⭐ r4 C4-F6: a call that EXITED while its background child held the pipe reports its answer, not a timeout",
             (answered, time.monotonic() - t0 < 1.0 + DRAIN + 0.5), ((0, "ok\n"), True))
        held = _run(["sh", "-c", "sleep 2.5 & echo ok; exit 0"], root, 0.5, own_group=False)
        case("...and when the holder is out of reach, it says the call exited but its pipe was held — never 'timed out'",
             held, (124, "exited 0, but a process it started kept the pipe open past 0.5s"))
        case("own_group=False keeps the call in the CALLER's process group, so the caller's one kill reaches it",
             (_run(["sh", "-c", "ps -o pgid= -p $$"], root, 5, own_group=False)[1].strip() == str(os.getpgrp()),
              _run(["sh", "-c", "ps -o pgid= -p $$"], root, 5)[1].strip() == str(os.getpgrp())), (True, False))
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main([], root=bare, run=NOTHING_OPEN)
        case("⭐ main() PRINTS the block — the hook's whole output",
             (rc, buf.getvalue().startswith("=== IN FLIGHT"), "none (gh answered)" in buf.getvalue()), (0, True, True))
        r2 = root / "second-root"
        r2.mkdir()
        _tree_world(r2)
        from contextlib import redirect_stderr
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            added = main(["--add", "k", "Codex r1 on PR #1", "record it", "--goal", "g", "--thread", "fix · PR #1 · x", "--after", "none", "--done-when", "none"], root=r2, run=NO_GIT)
            seen_ids = [e["id"] for e in read_ledger(r2 / LEDGER_REL)[0]]
            removed = main(["--done", "k"], root=r2, run=_self_test_on(NO_GIT, "master"))
            empty_done = main(["--done", ""], root=r2, run=NO_GIT)
        case("main --add then --done round-trips under the ROOT given; --done '' is refused (2), not the block",
             (added, seen_ids, removed, read_ledger(r2 / LEDGER_REL)[0], empty_done), (0, ["k"], 0, [], 2))

        # backlog #507: --done on an entry with a thread checks master's tracked lines
        _rq = '> 2026-11-05 04:38 "q"\n'
        _tracked = "## GOAL g\n" + _rq + "- fix · PR #305 · other\n- fix · backlog #11, PR #9 · z\n"
        _show = lambda text, rc=0: _self_test_on(  # noqa: E731
            lambda c, w, timeout=TIMEOUT: (rc, text) if c[:2] == ["git", "show"] else (128, "no"), "master")
        _e = lambda t: {"id": "j", "goal": "g", "thread": t}  # noqa: E731
        case("⭐ backlog #507: a thread whose PR no tracked line names is WARNED, naming the line and its goal",
             (lambda w: (w is not None, "- fix · PR #30 · x" in (w or ""), "## GOAL g" in (w or "")))(
                 thread_handoff(_e("fix · PR #30 · x"), root, _show(_tracked))), (True, True, True))
        case("backlog #507: …a tracked line naming the same ref (a backlog row among others) is silent",
             thread_handoff(_e("fix · backlog #11 · y"), root, _show(_tracked)), None)
        case("backlog #507: …`PR #30` is not tracked by a line naming `PR #305`, but `PR #305` is",
             [thread_handoff(_e(f"fix · PR #{n} · x"), root, _show(_tracked)) is None for n in (30, 305)], [False, True])
        case("backlog #507: …an unreadable threads file says NOT CHECKED, never 'tracked'",
             "NOT CHECKED" in (thread_handoff(_e("fix · PR #9 · x"), root, _show("fatal: bad", 128)) or ""), True)
        case("backlog #507 r1: a ref named only in a tracked line's WHAT is not a declaration — it warns",
             thread_handoff(_e("fix · PR #30, backlog #12 · x"), root,
                            _show("## GOAL g\n" + _rq + "- fix · PR #99 · follow PR #30 and backlog #12\n")) is None, False)
        case("backlog #507 r1: a bullet ABOVE any goal heading does not count; one under ANOTHER goal does",
             [thread_handoff(_e("fix · PR #30 · x"), root, _show(t)) is None
              for t in ("- fix · PR #30 · stray\n## GOAL g\n" + _rq, "## GOAL other\n" + _rq + "- fix · PR #30 · there\n")], [False, True])
        case("backlog #507 r2: refs compare as PARSED numbers — a tracked `PR #030` tracks the entry's `PR #30`",
             thread_handoff(_e("fix · PR #30 · x"), root, _show("## GOAL g\n" + _rq + "- fix · PR #030 · x\n")), None)
        case("backlog #507 r2: a file goal-tree REFUSES (a stray heading) is NOT CHECKED, even when it names the ref",
             "NOT CHECKED" in (thread_handoff(_e("fix · PR #30 · x"), root,
                                             _show("## GOAL g\n" + _rq + "- fix · PR #30 · x\n## Notes\n")) or ""), True)
        case("backlog #507 r2: an entry thread that does not parse says so",
             "does not parse" in (thread_handoff(_e("fix PR #30"), root, _show(_tracked)) or ""), True)
        case("backlog #507 r3: an entry thread written WITH its bullet (`- fix · …`) reads as goal-tree reads it",
             thread_handoff(_e("- fix · backlog #11 · y"), root, _show(_tracked)), None)
        case("backlog #507 r3: refs compare by KIND too — `backlog #30` does not track `PR #30`",
             thread_handoff(_e("fix · PR #30 · x"), root, _show("## GOAL g\n" + _rq + "- fix · backlog #30 · x\n")) is None,
             False)
        _other = root / "other-main"
        case("backlog #507 r3: master's file is read in the checkout `main` names, not another",
             [thread_handoff(_e("fix · PR #30 · x"), m, _self_test_on(
                 lambda c, w, timeout=TIMEOUT: (0, "## GOAL g\n" + _rq + "- fix · PR #30 · x\n")
                 if w == _other else (128, "not here"), "master")) is None for m in (_other, root)], [True, False])
        _stub = types.SimpleNamespace(parse_thread_line=lambda line: (None, "the stub refuses"), Malformed=ValueError)
        case("backlog #507 r3: the thread is parsed by the goal-tree module handed in",
             "the stub refuses" in (thread_handoff(_e("fix · PR #30 · x"), root, _show(_tracked), gt=_stub) or ""), True)
        case("backlog #507: …an entry with no thread is silent",
             [thread_handoff({"id": "j"}, root, _show(_tracked)), thread_handoff(_e("  "), root, _show(_tracked))], [None, None])
        _err = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(_err):
            main(["--add", "t7", "build", "merge", "--goal", "g", "--thread", "fix · PR #30 · x", "--after", "none", "--done-when", "none"], root=r2, run=_show(_tracked))
            _rc7 = main(["--done", "t7"], root=r2, run=_show(_tracked))
        case("⭐ backlog #507: main --done on an untracked thread removes the entry AND warns on stderr",
             (_rc7, read_ledger(r2 / LEDGER_REL)[0], "- fix · PR #30 · x" in _err.getvalue()), (0, [], True))

        def _closed1153(run, tree=None):
            """`--done` of an entry with a thread: its exit code, and how often stderr says that the entry is closed.
            `tree` stands in for `_goal_tree`."""
            from unittest import mock
            _e1153 = io.StringIO()
            with redirect_stdout(io.StringIO()), redirect_stderr(_e1153), mock.patch.dict(
                    globals(), {"_goal_tree": tree or _goal_tree}):
                ledger_add(r2 / LEDGER_REL, "t1153", "w", "d", "T", goal="g", thread="fix · PR #30 · x")
                _rc1153 = main(["--done", "t1153"], root=r2, run=run)
            return _rc1153, _e1153.getvalue().count("the entry is closed")

        def _broken1153():
            raise RuntimeError("a fixture")
        case("backlog #1153: every warning of --done about the thread says once that the entry is closed, and a tracked thread has no warning",
             {"no default branch": _closed1153(_self_test_on(NO_GIT, None)), "no threads file": _closed1153(_show("fatal: bad", 128)),
              "a malformed one": _closed1153(_show("## Notes\n")), "on no goal": _closed1153(_show(_tracked)),
              "the check fails": _closed1153(_show(_tracked), _broken1153),
              "tracked": _closed1153(_show("## GOAL g\n" + _rq + "- fix · PR #30 · x\n"))},
             {"no default branch": (0, 1), "no threads file": (0, 1), "a malformed one": (0, 1), "on no goal": (0, 1),
              "the check fails": (0, 1), "tracked": (0, 0)})

        def _flags1153():
            """The flags with a value that `main` takes more than once, asked of its own parser."""
            from unittest import mock
            _seen = []

            def _stop(parser, *_a, **_k):
                _seen.append(parser)
                raise SystemExit(0)
            with mock.patch.object(argparse.ArgumentParser, "parse_args", _stop), suppress(SystemExit):
                main([], root=r2, run=NO_GIT)
            _twice = []
            for _act in (a for p in _seen for a in p._actions if a.option_strings and a.nargs != 0):
                _flag = _act.option_strings[-1]
                _value = [_act.choices[0] if _act.choices else "v"] * (_act.nargs or 1)
                with redirect_stderr(io.StringIO()), suppress(SystemExit):
                    _seen[0].parse_known_args([_flag, *_value, _flag, *_value])
                    _twice.append(_flag)
            return sorted(_twice)
        case("backlog #1153: the docstring's exit codes name the flags with a value that may be repeated, and no other",
             sorted(re.findall(r"`(--[a-z-]+)`", __doc__.partition("with a value given twice")[2].partition("\n\n")[0])),
             _flags1153())
        # r3 Codex MAJOR: a re-add landing between a pre-lock read and the lock — simulated by re-adding as the lock is taken
        with redirect_stdout(io.StringIO()):
            main(["--add", "t8", "build", "merge", "--goal", "g", "--thread", "fix · backlog #11 · y", "--after", "none", "--done-when", "none"], root=r2, run=_show(_tracked))
        _real_locked, _err8 = _locked, io.StringIO()

        @contextmanager
        def _racing(path):
            with _real_locked(path):
                _e8, _raw8 = _for_update(path)
                _write(path, [e for e in _e8 if e.get("id") != "t8"]
                       + [{"id": "t8", "what": "w", "on_done": "d", "at": "x", "kind": "build", "goal": "g",
                           "thread": "fix · PR #31 · re-added"}], _raw8)
                yield
        globals()["_locked"] = _racing
        try:
            with redirect_stdout(io.StringIO()), redirect_stderr(_err8):
                main(["--done", "t8"], root=r2, run=_show(_tracked))
        finally:
            globals()["_locked"] = _real_locked
        case("backlog #507 r3: --done checks the entry it REMOVED, so a re-add racing it still warns",
             ("- fix · PR #31 · re-added" in _err8.getvalue(), read_ledger(r2 / LEDGER_REL)[0]), (True, []))
        # ─── explain wave 4 cut 5: one rule reads a project's default branch from its remote ───
        _rec5, _ask5 = ["git", "symbolic-ref", "-q", "refs/remotes/origin/HEAD"], ["git", "ls-remote", "--symref", "origin", "HEAD"]

        def _lookup5(record, remote, takes=0.0, bound=10):
            """(the branch, or the refusal's exception), and the calls made as (command, bound given)."""
            asked, now5 = [], [100.0]

            def answer(c, w, timeout=TIMEOUT):
                asked.append((c, timeout))
                now5[0] += takes
                return record if c == _rec5 else remote if c == _ask5 else (99, "another question")
            answer.lookup = "the case's own"
            try:
                return default_branch(answer, root, bound, clock=lambda: now5[0]), asked
            except NoDefaultBranch as e:
                return e, asked
        _norec5, _sha5 = (1, ""), "0123456789012345678901234567890123456789"
        case("explain wave 4 cut 5: the local record answers",
             [_lookup5((0, "refs/remotes/origin/main\n"), (0, "ref: refs/heads/other\tHEAD\n")),
              _lookup5((0, "refs/remotes/origin/release/é\n"), (0, "ref: refs/heads/other\tHEAD\n"))],
             [("main", [(_rec5, 10)]), ("release/é", [(_rec5, 10)])])
        case("explain wave 4 cut 5: no local record, the remote answers",
             [_lookup5(_norec5, (0, f"ref: refs/heads/main\tHEAD\n{_sha5}\tHEAD\n"))[0],
              _lookup5(_norec5, (0, f"ref: refs/heads/release/é\tHEAD\n{_sha5}\tHEAD\n"))[0]], ["main", "release/é"])
        _neither5 = _lookup5(_norec5, (128, "fatal: 'origin' does not appear to be a git repository"))[0]
        case("explain wave 4 cut 5: neither answers, a refusal names the repair",
             (type(_neither5), "); name it yourself: `git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/<default-branch>`"
              in str(_neither5), "does not appear" in str(_neither5)),
             (NoDefaultBranch, True, True))
        _odd5 = [_lookup5(_norec5, (0, f"{_sha5}\tHEAD\n")), _lookup5(_norec5, (0, "")),
                 _lookup5((0, "refs/heads/elsewhere\n"), (128, "no")),
                 _lookup5((0, "refs/heads/elsewhere\n"), (0, "ref: refs/heads/main\tHEAD\n"))]
        case("explain wave 4 cut 5: an answer that names no branch is refused",
             ([type(o[0]) for o in _odd5[:3]], _odd5[3][0], [c for c, _ in _odd5[3][1]]),
             ([NoDefaultBranch] * 3, "main", [_rec5, _ask5]))
        _slow5, _spent5 = _lookup5(_norec5, (0, "ref: refs/heads/main\tHEAD\n"), takes=4.0), _lookup5(
            _norec5, (0, "ref: refs/heads/main\tHEAD\n"), takes=10.0)
        case("explain wave 4 cut 5: the lookup has one deadline",
             (_slow5, type(_spent5[0]), _spent5[1]),
             (("main", [(_rec5, 10), (_ask5, 6.0)]), NoDefaultBranch, [(_rec5, 10)]))
        def _git5(where, *a):
            return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=where, capture_output=True,
                                  text=True, timeout=30, stdin=subprocess.DEVNULL).stdout.strip()

        def _origin5(name, branch, threads="none"):
            """(a source repository whose only branch is `branch`, a plain clone of it), both under `root`."""
            src5 = root / f"{name}-origin"
            (src5 / "docs").mkdir(parents=True)
            (src5 / THREADS_REL).write_text(threads)
            _git5(src5, "init", "-q", "-b", branch)
            _git5(src5, "add", ".")
            _git5(src5, "commit", "-qm", "c")
            _git5(root, "clone", "-q", str(src5), str(root / f"{name}-clone"))
            return src5, root / f"{name}-clone"
        _heard5 = []

        def _counted5(c, w, timeout=TIMEOUT):
            _heard5.append(c)
            return _run(c, w, timeout)
        _counted5.lookup = "real git"
        _src5, _clone5 = _origin5("wt5", "release/é")
        _git5(_clone5, "worktree", "add", "-q", str(root / "wt5-tree"), "-b", "side")
        case("explain wave 4 cut 5: a worktree reads the record of its main checkout",
             ([default_branch(_counted5, _clone5, 10), default_branch(_run, root / "wt5-tree", 9),
               default_branch(_counted5, root / "wt5-tree", 8)], (root / "wt5-tree" / ".git").is_file(), _heard5),
             (["release/é"] * 3, True, [_rec5, _rec5]))
        _only5 = []
        for _n5, _b5 in (("only-a", "main"), ("only-b", "trunk")):
            _o5, _ = _origin5(_n5, _b5)
            _bare5 = root / f"{_n5}-fetched"
            _bare5.mkdir()
            _git5(_bare5, "init", "-q", "-b", "elsewhere")
            _git5(_bare5, "remote", "add", "origin", _o5.as_uri())
            _git5(_bare5, "fetch", "-q", "--no-tags", "--depth=1", "origin",
                  f"+{_git5(_o5, 'rev-parse', 'HEAD')}:refs/remotes/pull/7/merge")
            _only5.append((_run(_rec5, _bare5, 10)[0], _git5(_bare5, "for-each-ref", "--format=%(refname)"),
                           default_branch(_run, _bare5, 10)))
        case("explain wave 4 cut 5: a checkout made by a fetch alone asks the remote",
             _only5, [(1, "refs/remotes/pull/7/merge", b) for b in ("main", "trunk")])
        _obeyed5 = []
        for _n5, (_b5, _remote5, _narrow5, _fetched5) in enumerate((
                ("main", "none", False, False), ("trunk", "empty", False, False), ("main", "lost", False, False),
                ("trunk", "lost", True, False), ("main", "gone", False, True), ("trunk", "gone", False, False))):
            _at5, _c5 = root / f"obey{_n5}-origin", root / f"obey{_n5}"
            for _dir5 in (_at5, _c5):
                _dir5.mkdir()
                _git5(_dir5, "init", "-q", "-b", _b5)
            if _remote5 != "none":
                _git5(_c5, "remote", "add", "origin", str(_at5))
            if _remote5 in ("lost", "gone"):
                _git5(_at5, "commit", "-q", "--allow-empty", "-m", "c")
                _git5(_at5, "symbolic-ref", "HEAD", "refs/heads/nowhere")
            if _narrow5:
                _git5(_c5, "config", "remote.origin.fetch", "+refs/heads/other:refs/remotes/origin/other")
            if _fetched5:
                _git5(_c5, "fetch", "-q", "origin")
            if _remote5 == "gone":
                _at5.rename(root / f"obey{_n5}-elsewhere")
            _said5s = []
            for _again5 in (True, False):
                try:
                    _said5s.append(default_branch(_run, _c5, 10))
                except NoDefaultBranch as e:
                    _said5s.append("refused")
                    for _cmd5 in re.findall(r"`(git [^`]*)`", str(e)) if _again5 else []:
                        _git5(_c5, *_cmd5.replace("<default-branch>", _b5).split()[1:])
            _obeyed5.append(_said5s)
        case("explain wave 4 cut 5: the printed repair, obeyed, ends the refusal in each state",
             _obeyed5, [["refused", b] for b in ("main", "trunk") * 3])
        _hand5 = root / "hand5"
        _hand5.mkdir()
        (_hand5 / "reader.py").write_text(
            'def reader(n):\n    """Reads master."""\n    # master, in a comment\n    return f"{n} behind master"\n\n\n'
            'print(reader(1))\n')
        case("explain wave 4 cut 5: no reader holds the literal",
             (unkept_literals(Path(__file__).resolve(), _KEPT_BRANCH_WORDS), branch_literals(_hand5 / "reader.py"),
              unkept_literals(_hand5 / "reader.py", {("reader", " behind master"): "kept", ("gone", "on master"): "stale"})),
             ([], [("reader", " behind master")], ["reader.py: a kept line matches nothing: `gone`: 'on master'"]))
        _two5 = root / "two5"
        _two5.mkdir()
        (_two5 / "one.py").write_text('def helper():\n    return "on master"\n\n\ndef self_test():\n    return helper()\n\n\n'
                                      'if __name__ == "__main__":\n    self_test()\n')
        (_two5 / "other.py").write_text("import one\nprint(one.helper())\n")
        _with5 = branch_literals(_two5 / "one.py")
        (_two5 / "other.py").unlink()
        case("explain wave 4 cut 5: a name another script uses is not the suite's",
             (_with5, branch_literals(_two5 / "one.py")), ([("helper", "on master")], []))
        _on5 = "## GOAL g\n" + _rq + "- fix · PR #30 · x\n"
        _adds5 = ["add under `## GOAL g` of docs/goal-threads.md:  - fix · PR #30 · x",
                  "add under `## GOAL g` of docs/goal-threads.md:  - fix · PR #9 · x"]
        _said5 = lambda ref, branch, out, rc=0: thread_handoff(  # noqa: E731
            _e(f"fix · PR #{ref} · x"), root, _self_test_on(lambda c, w, timeout=TIMEOUT: (
                (rc, out) if c == ["git", "show", f"origin/{branch}:docs/goal-threads.md"] else (128, f"asked {c}")), branch))
        case("explain wave 4 cut 5: the state report names the branch",
             [_said5(30, "main", _on5), _said5(30, "trunk", _on5),
              [w in (_said5(9, "main", _on5) or "") for w in ("on NO tracked goal", "main", "master", "NOT CHECKED")]],
             [None, None, [True, True, False, False]])
        case("explain wave 4 cut 5: the words that name the branch, whole",
             [(_said5(9, b, _on5), _said5(30, b, "fatal: gone", 128)) for b in ("main", "release/é")],
             [("⚠ this entry's thread is on NO tracked goal on origin/main — the goal tree drops it now; " + _adds5[1],
               "⚠ thread NOT CHECKED — origin/main:docs/goal-threads.md could not be read (exit 128: fatal: gone); if no "
               "tracked line names it, " + _adds5[0]),
              ("⚠ this entry's thread is on NO tracked goal on origin/release/é — the goal tree drops it now; " + _adds5[1],
               "⚠ thread NOT CHECKED — origin/release/é:docs/goal-threads.md could not be read (exit 128: fatal: gone); if no "
               "tracked line names it, " + _adds5[0])])
        _done5, _cut5 = [], []
        for _n5, _b5 in (("done-a", "main"), ("done-b", "master")):
            _o5, _c5 = _origin5(_n5, _b5, _on5)
            _o5.rename(root / f"{_n5}-moved")
            _heard5.clear()
            _done5.append((thread_handoff(_e("fix · PR #30 · x"), _c5, _counted5), _heard5[0],
                           [c for c in _heard5 if c[1] == "ls-remote"]))
            _git5(_c5, "remote", "set-head", "origin", "-d")
            _bounds5 = []

            def _timed5(c, w, timeout=TIMEOUT):
                _bounds5.append(timeout)
                return _run(c, w, timeout)
            _timed5.lookup = "real git"
            _cut5.append((thread_handoff(_e("fix · PR #30 · x"), _c5, _timed5) or "", _bounds5))
        case("explain wave 4 cut 5: --done with a record asks no remote", _done5, [(None, _rec5, [])] * 2)
        case("explain wave 4 cut 5: --done with no record and no network says NOT CHECKED",
             [(w.startswith("⚠ thread NOT CHECKED — origin's default branch could not be read ("),
               "name it yourself: `git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/<default-branch>`; "
               "if no tracked line names it, " + _adds5[0] in w,
               b[0], [0 < t <= 10 for t in b[1:]]) for w, b in _cut5], [(True, True, 10, [True])] * 2)
        _told5 = []
        with _self_test_watched(_told5):
            for _known5 in (lambda c, w, t: (1, ""), _self_test_on(lambda c, w, t: (1, ""), "main")):
                with suppress(NoDefaultBranch):
                    default_branch(_known5, root, 10)
                _told5.append("—")
        case("explain wave 4 cut 5: a lookup no case expects fails the suite",
             [t if t == "—" else (t[0].rsplit(".", 1)[-1], t[1]) for t in _told5],
             [("<lambda>", "git symbolic-ref -q refs/remotes/origin/HEAD"),
              ("<lambda>", "git ls-remote --symref origin HEAD"), "—", "—"])
        case("⭐ an entry that only MENTIONS the owner is not a wait; one marked WAITS-ON-OWNER: is",
             [waits_on_owner({"what": "PAUSED 04:03 by owner: resume later"}),
              waits_on_owner({"what": f"{OWNER_MARKER} roles page answers", "on_done": "fold"}),
              waits_on_owner({"what": "x", "on_done": f"{OWNER_MARKER} not in WHAT"}), waits_on_owner({"what": None}),
              waits_on_owner("junk")],
             [False, True, False, False, False])
        # ─── a LINKED WORKTREE reads and writes the MAIN checkout's ledger (backlog #361's fix, same class) ───
        repo, wt = root / "mainrepo", root / "linked-worktree"  # not "linked": the symlink case above owns it
        repo.mkdir()
        g = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=repo,  # noqa: E731
                                      capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL)
        g("init", "-q")
        (repo / ".git" / "info").mkdir(exist_ok=True)
        (repo / ".git" / "info" / "exclude").write_text(".claude/\n")
        (repo / "f").write_text("x")
        g("add", "f")
        g("commit", "-qm", "c")
        g("worktree", "add", "-q", "-b", "side", str(wt))
        ledger_add(repo / LEDGER_REL, "main-job", "Codex r2 on PR #7", "fold it", "T")
        gh_only = lambda c, w, timeout=TIMEOUT: (0, "[]") if c[:1] == ["gh"] else _run(c, w, timeout)  # noqa: E731
        case("⭐ main_checkout() from a linked worktree names the MAIN checkout; from a non-repo it says why",
             (main_checkout(wt, gh_only), main_checkout(root, NO_GIT)[1].startswith("git rev-parse --git-common-dir gave")),
             ((repo.resolve(), None), True))
        case("a rev-parse answer that is not an absolute directory is refused, never resolved against the cwd",
             main_checkout(wt, lambda c, w, timeout=TIMEOUT: (0, "[{\"number\": 1}]\n"))[0], wt)
        # ⛔ backlog #408, review r2: a generator in a private CLONE is told the main checkout by the runner, and that
        # name is honoured only when git, asked from it, names it as its own main checkout.
        # The clone is a REAL `clone --shared`, as the runner makes it (review r3 R3-F2: the name is honoured only for
        # a root that is this repository's — its common dir, or a clone whose alternates name it).
        clone, other = root / "private-clone", root / "other-repo"
        subprocess.run(["git", "clone", "--shared", "--no-checkout", "--quiet", str(repo), str(clone)],
                       capture_output=True, timeout=30, stdin=subprocess.DEVNULL)
        other.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=other, capture_output=True, timeout=30, stdin=subprocess.DEVNULL)
        _saved_env = os.environ.get(MAIN_CHECKOUT_ENV)
        try:
            os.environ[MAIN_CHECKOUT_ENV] = str(repo)
            _named_main = main_checkout(clone, _run)
            _named_from_wt = main_checkout(wt, _run)
            _named_from_nonrepo = main_checkout(root, _run)
            os.environ[MAIN_CHECKOUT_ENV] = str(wt)
            _named_linked = main_checkout(clone, _run)
            os.environ[MAIN_CHECKOUT_ENV] = "mainrepo"
            _named_rel = main_checkout(clone, _run)
            os.environ[MAIN_CHECKOUT_ENV] = str(other)
            _other_from_clone = main_checkout(clone, _run)
            _other_from_wt = main_checkout(wt, _run)
        finally:
            os.environ.pop(MAIN_CHECKOUT_ENV, None)
            if _saved_env is not None:
                os.environ[MAIN_CHECKOUT_ENV] = _saved_env
        case("⭐ backlog #408: a generator run from its private `clone --shared` names the MAIN checkout the "
             "runner put in REGEN_MAIN_CHECKOUT",
             (_named_main, _named_from_wt), ((repo.resolve(), None), (repo.resolve(), None)))
        case("⛔ backlog #408: ...but a name that is a LINKED worktree, or relative, is refused, never trusted as text",
             (_named_linked[0], "is not a main checkout" in str(_named_linked[1]), _named_rel[0],
              "not an absolute path" in str(_named_rel[1])), (clone, True, clone, True))
        case("⛔ review r3 R3-F2: a REGEN_MAIN_CHECKOUT naming ANOTHER repository's main checkout is refused, from a clone "
             "and from a real checkout alike; and from a non-repository, which no alternates tie to it",
             [(r[0], "is not a checkout of the repository" in str(r[1]))
              for r in (_other_from_clone, _other_from_wt, _named_from_nonrepo)],
             [(clone, True), (wt, True), (root, True)])
        out = collect(wt, run=gh_only, now="T")
        case("⭐ collect() run in a LINKED WORKTREE shows the MAIN checkout's ledger — never 'none RECORDED'",
             ("[main-job] Codex r2 on PR #7" in out, "none RECORDED" in out), (True, False))
        case("⭐ r1 F4: ...and the compact block's `full:` path is the MAIN checkout's, absolute, not the worktree's",
             (f"full: {repo.resolve() / LEDGER_REL}" in out, f"full: {wt / LEDGER_REL}" in out), (True, False))
        case("collect() where git cannot name the main checkout SAYS the real ledger may not have been read",
             "in a linked worktree the real one was NOT READ" in collect(bare, run=NOTHING_OPEN, now="T"), True)
        _in_neither8 = _sweep_lines(wt, repo)
        _workflows(wt, ci="name: full-sweep-green\n")
        case("explain wave 4 cut 8: a workflow in the linked worktree alone keeps both lines",
             _sweep_lines(wt, repo), _both8)
        shutil.move(wt / ".github", repo)
        case("explain wave 4 cut 8: a linked worktree reads the main checkout's workflows",
             (_in_neither8, _sweep_lines(wt, repo)), (_none8, _both8))
        _tree_world(wt)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            wt_add = main(["--add", "wt-job", "CI watch PR #8", "read gh", "--goal", "g", "--thread", "fix · PR #8 · x", "--after", "none", "--done-when", "none"], root=wt, run=gh_only)
            in_main = [e["id"] for e in read_ledger(repo / LEDGER_REL)[0]]
            wt_done = main(["--done", "main-job"], root=wt, run=gh_only)
        case("⭐ --add and --done run from a LINKED WORKTREE write the MAIN checkout's ledger, never the worktree's",
             (wt_add, in_main, wt_done, [e["id"] for e in read_ledger(repo / LEDGER_REL)[0]], (wt / LEDGER_REL).exists()),
             (0, ["main-job", "wt-job"], 0, ["wt-job"], False))

    case("explain wave 4 cut 5: every lookup of the default branch in this suite is one its case expects", asked, [])
    print(f"\n{ran - failures}/{ran} self-test cases passed")
    return 1 if failures else 0


def main(argv: list[str] | None = None, root: Path = REPO_ROOT, run=_run) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.register("action", None, _Once)   # every flag below that takes a value and names no action of its own
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--add", nargs=3, metavar=("ID", "WHAT", "ON_DONE"),
                    help="record a background job (re-adding an ID replaces it). Declare what the owner has to do with it "
                         "with --kind. Left out, the kind is what the text looks like (`guess_kind`, the wide reading: a "
                         "WAITS-ON-OWNER marker in any form, an `OWNER hh:mm:` lead, a `(card`, owner-approval wording), "
                         "never `routine` by default for text that says so")
    ap.add_argument("--kind", choices=KINDS,
                    help="what the owner has to do with the entry, declared and never inferred: `owner-wait` (a decision waits "
                         "on them), `owner-instruction` (something they told us to do) or `routine`. Every reader prints the "
                         "first two WHOLE and trims `routine`. Left out, it is what the text looks like (`guess_kind`)")
    ap.add_argument("--goal", metavar="SLUG",
                    help="REQUIRED with --add, with --thread (backlog #514 (c), #505): the `## GOAL <slug>` of "
                         "docs/goal-threads.md this work serves. When none fits, propose a goal named for its objective; "
                         "the owner picks")
    ap.add_argument("--also", action="append", default=[], metavar="SLUG",
                    help="with --add, repeatable (goal node tree Task 15): another node of docs/features.md the work "
                         "serves, beside --goal. Each must be a current node and differ from --goal; stored in order")
    ap.add_argument("--thread", metavar="LINE",
                    help="REQUIRED with --add, with --goal: `<relation> · <refs> · <what>`, the threads file's own grammar. "
                         "The goal tree shows it under the goal until docs/goal-threads.md on the default branch declares the "
                         "same refs")
    ap.add_argument("--waits", metavar="TEXT",
                    help="with --add: what the work waits for (backlog #514 r1) — stored on the entry; the goal tree's "
                         "agenda shows it in place of 'not recorded'")
    ap.add_argument("--after", metavar="REFS",
                    help="REQUIRED with --add (backlog #650): the PRs and backlog rows this work waits on to FINISH, "
                         "`PR #N` / `backlog #N` joined by `, ` — or `none`. Declared once, never read from prose; the "
                         "goal tree derives each one's live state")
    ap.add_argument("--set-after", nargs=2, metavar=("ID", "REFS"),
                    help="rewrite the declared `after` of entry ID (REFS as for --after), keeping every other key and "
                         "its `at` — a re-add would reset the idle clock")
    ap.add_argument("--done-when", metavar="REFS",
                    help="REQUIRED with --add (backlog #996): the PRs and backlog rows whose landing means this work is "
                         "FINISHED, `PR #N` / `backlog #N` joined by `, ` — or `none`. Declared once, never inferred; "
                         "the goal tree checks it on every build and marks a met entry DONE?")
    ap.add_argument("--set-done-when", nargs=2, metavar=("ID", "REFS"),
                    help="rewrite the declared `done_when` of entry ID (REFS as for --done-when), keeping every other key "
                         "and its `at`")
    ap.add_argument("--worktree", metavar="PATH",
                    help="with --add (backlog #672): the worktree the work's agent builds in. The goal tree reads its "
                         "newest commit or file change (agent-watchdog's measure) and lists the entry under Running now "
                         "while that is under the watchdog's window")
    ap.add_argument("--set-worktree", nargs=2, metavar=("ID", "PATH"),
                    help="declare (or, with `none`, remove) the worktree of entry ID, keeping every other key and its `at`")
    ap.add_argument("--until", metavar="MM-DD",
                    help="with --add (backlog #652): the day a DATED wait ends, stored as the full date of its first "
                         "occurrence on or after today. The goal tree shows it while it is ahead "
                         "and, from the day after, reads `wait date passed <mm-dd>, not started` and lists it at "
                         "session start")
    ap.add_argument("--set-until", nargs=2, metavar=("ID", "MM-DD"),
                    help="declare (or, with `none`, remove) the dated wait of entry ID, keeping every other key and its `at`")
    ap.add_argument("--done", metavar="ID")
    ap.add_argument("--migrate-kinds", action="store_true",
                    help="print the kind each entry has or would get; with --apply, back the ledger up to "
                         "inflight.jsonl.bak-kinds and write them")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--override", action="append", default=[], metavar="ID=KIND",
                    help="with --migrate-kinds: this entry's kind, in place of the heuristic's proposal")
    args = ap.parse_args(argv)
    modes = [flag for flag, on in (("--self-test", args.self_test), ("--add", args.add), ("--migrate-kinds", args.migrate_kinds),
                                   ("--set-after", args.set_after), ("--set-done-when", args.set_done_when),
                                   ("--set-until", args.set_until), ("--set-worktree", args.set_worktree),
                                   ("--done", args.done is not None)) if on]
    if len(modes) > 1:   # backlog #1151 r1: the first was carried out and the others were dropped without a word
        print(f"CANNOT RUN — {', '.join(modes)} are {len(modes)} commands, and one call carries out one; nothing was done", file=sys.stderr)
        return 2
    if args.self_test:
        return self_test()
    stray = [flag for flag, on in (("--apply", args.apply and not args.migrate_kinds),
                                   ("--override", bool(args.override) and not args.migrate_kinds),
                                   ("--kind", args.kind is not None and not args.add),
                                   ("--goal", args.goal is not None and not args.add),
                                   ("--also", bool(args.also) and not args.add),
                                   ("--thread", args.thread is not None and not args.add),
                                   ("--waits", args.waits is not None and not args.add),
                                   ("--after", args.after is not None and not args.add),
                                   ("--done-when", args.done_when is not None and not args.add),
                                   ("--worktree", args.worktree is not None and not args.add),
                                   ("--until", args.until is not None and not args.add)) if on]
    if stray:   # r3 R3-5: a flag given outside the mode that reads it did nothing and said nothing
        print(f"CANNOT RUN — {', '.join(stray)} only means something with "
              f"{'--migrate-kinds' if stray[0] in ('--apply', '--override') else '--add'}; nothing was done", file=sys.stderr)
        return 2
    main, main_err = main_checkout(root, run)
    led = main / LEDGER_REL   # a worktree session's --add goes where every reader looks
    if main_err and (args.add or args.done is not None or args.set_after or args.set_done_when or args.set_worktree
                     or args.set_until):
        print(f"note: {main_err}; using {led}", file=sys.stderr)
    try:
        if args.migrate_kinds:
            malformed = [o for o in args.override if "=" not in o]
            if malformed:
                print(f"CANNOT RUN — --override takes ID=KIND, and {malformed[0]!r} has no '=' (kinds: {', '.join(KINDS)})",
                      file=sys.stderr)
                return 2
            ov = dict(o.split("=", 1) for o in args.override)
            rows = migrate_kinds(led, ov, apply=args.apply)
            print(f"{'APPLIED' if args.apply else 'PROPOSAL (nothing written; add --apply)'} — {led}")
            for id_, now_, want, why in rows:
                print(f"  {id_:<28} {now_:<17} -> {want:<17} ({why})")
            return 0
        if args.add:
            if not (args.goal or args.thread):
                print(f"CANNOT RUN — {ADD_NEEDS_GOAL}; nothing was added", file=sys.stderr)
                return 2
            if args.after is None:
                print(f"CANNOT RUN — {ADD_NEEDS_AFTER}; nothing was added", file=sys.stderr)
                return 2
            if args.done_when is None:   # backlog #996: refused before the tree read and before the lock
                print(f"CANNOT RUN — {ADD_NEEDS_DONE_WHEN}; nothing was added", file=sys.stderr)
                return 2
            # G5 (goal node tree Task 15): the goal and every `--also` are CURRENT nodes of the tree, checked at the
            # moment of writing — a former slug names its node, an unknown one says how a name is proposed
            try:
                nodes = read_tree(root)
            except TreeUnreadable as exc:
                print(f"CANNOT RUN — {exc}, so the goal cannot be checked; nothing was added", file=sys.stderr)
                return 2
            # backlog #1145: the thread's own `· also` too; a thread that does not read is refused by `ledger_add`
            own = (read_thread(args.thread)[0] or {}).get("also", []) if args.thread else []
            others = [("--also", s) for s in args.also] + [("--thread `· also`", s) for s in own]
            why = [w for w in ([goal_refusal(args.goal, nodes)] if args.goal is not None else []) +
                   [goal_refusal(s, nodes, flag) for flag, s in others] if w]
            why += [f"{flag} `{s}` repeats --goal: `also` lists the OTHER nodes the work serves"
                    for flag, s in dict.fromkeys(others) if s == args.goal]
            if why:
                print(f"REFUSED — {'; '.join(why)}; nothing was added", file=sys.stderr)
                return 1
            unhung = unhung_note(root, args.goal)   # before the write: a failure in it stores nothing
            ledger_add(led, args.add[0], args.add[1], args.add[2], time.strftime("%m-%d %H:%M"), args.kind,
                       args.goal, args.thread, args.waits, parse_after(args.after), args.worktree, args.until,
                       also=args.also, done_when=parse_done_when(args.done_when))
            print(f"ledger: added {args.add[0]}")
            if unhung:
                print(unhung)
            return 0
        if args.set_after:
            if not ledger_set_after(led, args.set_after[0], parse_after(args.set_after[1])):
                print(f"ledger: no such id {args.set_after[0]}; nothing was written", file=sys.stderr)
                return 1
            print(f"ledger: {args.set_after[0]} now waits on {args.set_after[1]}")
            return 0
        if args.set_done_when:
            if not ledger_set_done_when(led, args.set_done_when[0], parse_done_when(args.set_done_when[1])):
                print(f"ledger: no such id {args.set_done_when[0]}; nothing was written", file=sys.stderr)
                return 1
            print(f"ledger: {args.set_done_when[0]} is done when {args.set_done_when[1]}")
            return 0
        if args.set_until:
            id_, value = args.set_until
            if not ledger_set_until(led, id_, None if value == "none" else value):
                print(f"ledger: no such id {id_}; nothing was written", file=sys.stderr)
                return 1
            print(f"ledger: {id_} {'declares no dated wait' if value == 'none' else 'waits until ' + value}")
            return 0
        if args.set_worktree:
            id_, value = args.set_worktree
            if not ledger_set_worktree(led, id_, None if value == "none" else value):
                print(f"ledger: no such id {id_}; nothing was written", file=sys.stderr)
                return 1
            print(f"ledger: {id_} {'declares no worktree' if value == 'none' else 'builds in ' + value}")
            return 0
        if args.done is not None:
            closing = ledger_take(led, args.done)
            print(f"ledger: {'removed' if closing is not None else 'no such id'} {args.done}")
            try:
                warn = thread_handoff(closing, main, run) if closing is not None else None
            except Exception as exc:  # noqa: BLE001 - the entry is closed by now, so whatever stops the check is a warning
                warn = f"⚠ thread NOT CHECKED — {clean(exc) if isinstance(exc, TreeUnreadable) else f'{type(exc).__name__}: {clean(exc)}'}"
            if warn:   # backlog #507: a warning, never a refusal — the entry is already closed
                print(f"⚠ the entry is closed; {warn.removeprefix('⚠ ')}", file=sys.stderr)   # first: a warning ends with a line to copy
            return 0
    except TreeUnreadable as exc:   # backlog #1151: --add and --set-after call both scripts before they write
        print(f"CANNOT RUN — {exc}, so the entry cannot be checked; nothing was {'added' if args.add else 'written'}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        print(f"CANNOT RUN — ledger {led}: {exc}", file=sys.stderr)
        return 2
    print(collect(root, run=run))
    return 0


if __name__ == "__main__":
    sys.exit(main())
