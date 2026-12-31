#!/usr/bin/env python3
"""Wake the orchestrator when a builder it spawned goes quiet (backlog #657).

    python3 scripts/agent-watchdog.py QUIET_MIN name=worktree[:transcript] [name=worktree[:transcript] ...]
    python3 scripts/agent-watchdog.py 30 --from-ledger    # backlog #848: the ledger's in-flight builders
    python3 scripts/agent-watchdog.py --self-test  # 176 cases

--from-ledger (backlog #848). Arming is ONE command with no hand-typed list: the watches are the in-flight
ledger's builders (`.claude/inflight.jsonl` of the MAIN checkout, read by `session-state.py`'s own reader),
each named by its ledger id. A builder is an entry that declares a `worktree` which EXISTS and has UNCOMMITTED
changes or a change in the last QUIET_MIN (30) minutes; a clean, quiet worktree is a finished builder and is
left out (`inflight_builders`, the one rule — `check-idle-stop.py` reads the SAME function to decide whether a
stop needs a watchdog, so the hook demands exactly the set this command watches). A worktree whose state cannot
be read, or is not reached within LEDGER_BUDGET_S, counts as in flight; a DIRTY one untouched for STALE_DIRTY_S
(24 h) is abandoned and left out. A ledger line that cannot be read, no builder at all, or a ledger id equal to a
given pair's name is CANNOT RUN. Pairs and --from-ledger combine. ⟳ r1: the ledger is RE-READ at every poll, so a
builder declared after arming is watched from the next poll, and (r2 M2) an entry whose declared worktree CHANGES is
watched at its new path only, its quiet window restarted; a ledger that becomes unreadable mid-run ends the watch
CANNOT RUN (exit 2).

THE HEARTBEAT (backlog #848 r1, Phase 6). Every poll REWRITES `<git common dir>/agent-watchdog/<pid>.json` (temp +
rename): {pid, quiet_min, watches: [realpath of each worktree], updated_at}; for its whole life the watchdog HOLDS an
exclusive flock on `<pid>.lock` beside it (`hold_beat`). The rule: a builder is watched when a heartbeat that is
fresh names its worktree, AND the lock file beside that heartbeat is held. The lock answers "alive"; updated_at
answers "polling"; watches answers "watching what". No fact about a process is read from text. Through
`fresh_watches`: a REGULAR file stamped at most BEAT_FRESH_S (3 polls) before the hook's `now` and at most BEAT_SKEW_S
(5 s) after it, with a window of at most QUIET_MIN, naming that worktree's realpath exactly, whose `<pid>.lock` a
non-blocking SHARED probe finds held (`beat_held`), and whose pid is ALIVE (`_pid_alive`, backlog #865 r2 H1: the
probe cannot tell the owner's lock from a sweeper's on a dead pair). The kernel drops the lock when the holder dies, however it dies,
so a crash leaves a heartbeat that covers nothing at once. The read is bounded (r2 H2): a capped scandir,
non-blocking opens of regular files only, the hook's one deadline. Both files are removed on exit; a watchdog
killed by SIGKILL cannot, so (backlog #865) EVERY POLL a watchdog first sweeps the pairs whose lock it can TAKE and
whose heartbeat no hook could still accept (`sweep_beats`, at most BEAT_SWEEP_MAX entries, from a random start in
each poll's listing). In the watchdog, not the
Stop hook: the hook stays a read-only probe inside its deadline, and a heartbeat only matters while some watchdog
lives — and that one sweeps. At every poll, not only at start: a long-lived watchdog would otherwise let crashes
pile up for its whole life. Bound: a pair is swept ~4 polls after its crash, so a live heartbeat can still be
hidden by ~128 watchdogs crashing within those minutes. A heartbeat that
cannot be written, or a lock that cannot be taken (no heartbeat is then written), is said once on stderr; the
watchdog still watches, and takes the lock again at the next poll.
Bounds: the threat is accident, not an adversary — a process of this user that deliberately holds a `<pid>.lock`
and writes a matching heartbeat is counted as a watchdog; a holder that is alive but no longer polling covers until
its heartbeat is BEAT_FRESH_S old.

WHY THIS EXISTS. The owner, 2026-11-15: "It seems that orchestrator need to actively check progress of
subagents periodically." An orchestrator that only waits for a builder's report learns nothing from a builder
that has stalled, and asking the builder costs model tokens on both sides. This script is started as a
BACKGROUND Bash job when a builder is spawned. It polls every 60 s, spends no model tokens while it polls, and
EXITS when a builder has shown no activity for QUIET_MIN minutes. A background job that exits wakes the session
that started it, and what this prints is what the orchestrator reads on waking.

WHAT COUNTS AS ACTIVITY, for one builder: ANY CHANGE, between two polls, in the FINGERPRINT of what it observes.
The fingerprint is a hash over the name, modification time (ns) and size of
  * every file and directory in its worktree, not descending into `.git`, `node_modules` or `.next`; a symlink
    is read by `lstat`, never followed, so a looping or dangling one is an entry and not an error;
  * `HEAD`, `index` and `logs/HEAD` in the worktree's git directory (a linked worktree's `.git` is a FILE that
    names it; a main checkout's `.git` is the directory itself), so a commit or a `git add` counts;
  * the transcript, when one is given after a colon (a regular file; a builder subagent's lives at
    `~/.claude/projects/<project-slug>/<session-id>/subagents/agent-<name>-<hash>.jsonl`, known only after the
    spawn returns, so find it with `ls -t` there).
A write, a delete, a rename, a file appearing, a time moving in EITHER direction and a size change each alter it
(r2: the r1 design compared only the NEWEST time, so every write below a retained maximum, a file stamped in the
future for one, and every deletion went unseen). No modification time is ever compared with a clock. The window
restarts at the poll that saw the fingerprint change (the first poll, at arming, starts it) and is measured on
`time.monotonic`, so a step of the wall clock neither shortens nor extends it, and a worktree that was already
quiet when the watchdog started gets a full window.

OPEN QUESTION (a) OF THE ROW — a long foreground call that writes nothing. Two answers, both in the code:
  1. Such a call is BOUNDED. `scripts/check-agent-long-call.py` denies a subagent's foreground Bash call whose
     effective timeout is over 270 s, so one silent call cannot last longer than that. QUIET_MIN must therefore
     be MORE than 270 s (`LONGEST_SILENT_CALL_S`, checked against that script's own constant by a case); a
     shorter window is refused as CANNOT RUN, because it would report a builder that is inside one legal call.
     The floor is NECESSARY, not sufficient: silence also includes the model's own generation between calls (a
     long thinking turn, one large write) and waits that are not foreground Bash (a Monitor, a background job
     the builder waits on). A window just over 270 s can report a working builder; use 30, as the checklist does.
  2. A builder that READS for a long stretch (many short calls, no write) may change nothing it meant to change
     in its worktree (hooks may still write under `.claude/`, see BOUNDS). Its transcript does change on every
     turn. Give it as `name=worktree:transcript` and reading counts as progress.
     Without a transcript the watchdog sees files and git only, and its report says which signals it read.
  Bound: a path that contains a colon cannot be given (the first colon after `=` ends the worktree path), nor a name
  with `=`. A command printed here leaves such a builder out and names it NOT WATCHED; --from-ledger watches it.

OPEN QUESTION (b) — several builders. One watchdog takes any number of `name=...` pairs and judges each one
separately at every poll. It exits at the first poll where ANY builder is quiet, reports EVERY quiet one, lists
the ones still active with their age, and prints the command that re-arms the watchdog for those.

EXIT CODES. Watching never exits 0.
    1  at least one builder is quiet: look at it
    2  CANNOT RUN: bad arguments, a worktree that is missing, a git directory, `.git` file, worktree entry or
       transcript that cannot be read (any OSError but a file that vanished mid-walk), a `.git` that is neither a
       directory nor a regular file (decided on the OPENED descriptor, opened non-blocking, so a FIFO swapped in
       after any check cannot block the poll), and any OSError or ValueError raised while observing one builder
       (a `gitdir:` pointer holding a NUL). Treat the builder it names as NOT WATCHED; the other builders are
       still judged in the same poll. Never skipped in silence: it is checked at arming and at every poll, and a
       builder that is quiet in the same poll is still reported.

WHAT WOULD MAKE THIS FAIL (the row's falsifier): a builder worktree shows no activity for QUIET_MIN minutes
and this process is still running, or it exits without naming that builder.

BOUNDS. It observes names, modification times and sizes, never the agent or a file's content: a builder that
writes one file a minute in a loop looks active, and a rewrite that leaves a file's name, time (to the
filesystem's resolution) and size all the same is not seen. A change made and exactly undone between two polls
is not seen either. ANYTHING writing in the worktree counts, not only the builder: this repo's hooks write under
`.claude/` on every turn, a self-test writes `__pycache__`, and a review round run in a builder's worktree keeps
it active. They are not excluded, since a hook firing on the builder's own turns IS its activity. It does not
know that a builder FINISHED; a finished builder goes quiet and is reported, unless something else (a review)
then works in its worktree. An orchestrator's own `git status` there can rewrite `index` and so
restart the window once. A symlink to a DIRECTORY is not an entry (the walk lists it among directories and
does not descend): its creation or retargeting is seen only through its parent directory's time. A worktree nested inside a watched directory counts as that directory's
activity, so watch builder worktrees, not the main checkout that holds them. The wake depends on the caller
starting this as a background job; started in the foreground it blocks the caller.

NO-CALLER: the orchestrator starts this by hand as a background job each time it spawns a builder (`docs/process-checklists.md`, *Agent lifetime*); CI has no builder to watch. ⟳ backlog #848 (2026-12-06): the convention lapsed — a builder idled 5 h 26 min unwatched — so the Stop hook (`check-idle-stop.py`) now REFUSES a stop while a background agent is live and an in-flight builder has no live watchdog, and calls `ledger_builders` here to decide it.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import math
import os
import random
import shlex
import stat
import sys
import time
from dataclasses import dataclass
from typing import NamedTuple

POLL_S = 60
# One silent foreground call of a subagent cannot outlast this (`check-agent-long-call.LIMIT_S`). DEFINED here,
# not imported, so a lone copy of this file still runs; a self-test case reads the sibling and refuses a drift.
LONGEST_SILENT_CALL_S = 270
# The window the checklist arms this watchdog with (`docs/process-checklists.md`, *Agent lifetime*:
# `agent-watchdog.py 30 ...`). The goal tree reads it (backlog #672), so the page's `building` / `quiet` turn at the
# same minute the watchdog would wake the orchestrator. A self-test case reads the checklist and refuses a drift.
QUIET_MIN = 30
EXCLUDED_DIRS = (".git", "node_modules", ".next")
GIT_REQUIRED = "HEAD"
GIT_OPTIONAL = ("index", "logs/HEAD")
GITFILE_MAX = 1 << 16  # a `.git` pointer file is one short line; never read more of whatever sits there
FROM_LEDGER = "--from-ledger"
USAGE = "usage: agent-watchdog.py QUIET_MIN name=worktree[:transcript] [...] [--from-ledger]  |  --self-test"


class CannotRun(Exception):
    """The watchdog cannot observe what it was asked to watch."""


@dataclass(frozen=True)
class Watch:
    name: str
    worktree: str
    transcript: "str | None" = None

    def spec(self) -> str:
        return f"{self.name}={self.worktree}" + (f":{self.transcript}" if self.transcript else "")


def parse_args(argv: list[str], pairs_required: bool = True) -> "tuple[float, list[Watch]]":
    """-> (the quiet window in SECONDS, the watches). Anything it cannot read is CANNOT RUN, never a default.
    `pairs_required` is False only under `--from-ledger` (backlog #848), whose watches come from the ledger."""
    if len(argv) < (2 if pairs_required else 1):
        raise CannotRun("it needs QUIET_MIN and at least one name=worktree pair (or --from-ledger)")
    try:
        quiet_s = float(argv[0]) * 60
    except ValueError:
        raise CannotRun(f"QUIET_MIN {argv[0]!r} is not a number of minutes") from None
    if not math.isfinite(quiet_s):
        raise CannotRun(f"QUIET_MIN {argv[0]!r} is not a finite number of minutes")
    if quiet_s <= LONGEST_SILENT_CALL_S:
        raise CannotRun(f"QUIET_MIN {argv[0]} is {quiet_s:.0f} s, not more than the {LONGEST_SILENT_CALL_S} s one "
                        f"silent foreground call may legally last (backlog #455): it would report a working builder")
    watches: list[Watch] = []
    for pair in argv[1:]:
        name, eq, value = pair.partition("=")
        worktree, colon, transcript = value.partition(":")
        if not name or not worktree:
            raise CannotRun(f"{pair!r} is not name=worktree[:transcript]")
        if colon and not transcript:
            raise CannotRun(f"{pair!r} ends in a colon with no transcript path after it")
        if any(w.name == name for w in watches):
            raise CannotRun(f"the name {name!r} is given twice")
        watches.append(Watch(name, worktree, transcript if colon else None))
    return quiet_s, watches


def gitdir_of(worktree: str) -> str:
    """The directory that holds this worktree's HEAD and index."""
    dot = os.path.join(worktree, ".git")
    # Opened ONCE, non-blocking, and judged by the descriptor's own fstat. A path check before the open (r1) left a
    # window in which a regular file could become a FIFO, whose blocking open stalls every builder's poll (r2).
    try:
        fd = os.open(dot, os.O_RDONLY | os.O_NONBLOCK)
    except OSError as exc:
        raise CannotRun(f"{dot} cannot be opened ({exc}): {worktree} is not a git worktree") from None
    try:
        mode = os.fstat(fd).st_mode
        if stat.S_ISDIR(mode):
            return dot
        if not stat.S_ISREG(mode):
            raise CannotRun(f"{dot} is neither a directory nor a regular file: {worktree} is not a git worktree")
        text = os.read(fd, GITFILE_MAX).decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise CannotRun(f"{worktree} has no readable .git ({exc}): it is not a git worktree") from None
    finally:
        os.close(fd)
    if not text.startswith("gitdir:"):
        raise CannotRun(f"{dot} does not name a git directory (no `gitdir:` line)")
    return os.path.normpath(os.path.join(worktree, text[len("gitdir:"):].strip()))


def _walk_error(exc: OSError) -> None:
    """`os.walk`'s default is to skip a directory it cannot list, in silence. A directory that VANISHED between
    two steps of the walk is ordinary (a builder deletes things); any other failure is a part of the worktree
    that was not observed."""
    if isinstance(exc, FileNotFoundError):
        return None
    raise CannotRun(f"cannot list {exc.filename}: {exc.strerror}")


class Entry(NamedTuple):
    """One observed thing. Every field has a self-test witness that changes it ALONE (r3, Phase 6): a field no
    input can change is not evidence, so the r2 `kind` field, which no two entries could differ in alone, is gone."""
    name: str
    mtime_ns: int
    size: int


def _entry(name: str, st: os.stat_result) -> Entry:
    return Entry(name, st.st_mtime_ns, st.st_size)


def observe(w: Watch, deadline: "float | None" = None, clock=time.monotonic) -> "list[Entry]":
    """One Entry for everything that counts as this builder's activity. With a `deadline` (on `clock`), a walk still
    running when it passes is CANNOT RUN (backlog #848 r1 H4: the Stop hook's pass is bounded INSIDE one walk).
    Bound: the deadline is checked per entry, never inside ONE directory's listing — measured 354-363 ms for
    200,000 entries (warm cache, about 1.8 us each), so one such listing begun at the pass's end stays inside the
    BEAT_RESERVE_S that follows it; a larger directory can use up the heartbeats' time (backlog #864, #1128)."""
    if not os.path.isdir(w.worktree):
        raise CannotRun(f"the worktree {w.worktree} is missing")
    gd = gitdir_of(w.worktree)
    try:
        head = os.stat(os.path.join(gd, GIT_REQUIRED))
    except OSError as exc:
        raise CannotRun(f"the git directory {gd} is unreadable ({exc})") from None
    entries = [_entry(GIT_REQUIRED, head)]
    for f in GIT_OPTIONAL:
        try:
            entries.append(_entry(f, os.stat(os.path.join(gd, f))))
        except FileNotFoundError:
            continue
        except OSError as exc:
            raise CannotRun(f"the git file {os.path.join(gd, f)} is unreadable ({exc})") from None
    for root, dirs, files in os.walk(w.worktree, onerror=_walk_error):
        dirs[:] = [d for d in dirs if d not in EXCLUDED_DIRS]
        for path in [root] + [os.path.join(root, f) for f in files]:
            if deadline is not None and clock() >= deadline:   # r2 H2: per FILE — one directory may hold thousands
                raise CannotRun(f"the walk of {w.worktree} passed its time budget")
            try:
                entries.append(_entry(path, os.lstat(path)))
            except FileNotFoundError:
                continue
            except OSError as exc:
                raise CannotRun(f"cannot read {path} ({exc})") from None
    if w.transcript is not None:
        try:
            tst = os.stat(w.transcript)
        except OSError as exc:
            raise CannotRun(f"the transcript {w.transcript} is unreadable ({exc})") from None
        if not stat.S_ISREG(tst.st_mode):
            raise CannotRun(f"the transcript {w.transcript} is not a regular file")
        entries.append(_entry("", tst))
    return entries


def newest_change_ns(worktree: str, deadline: "float | None" = None, clock=time.monotonic) -> int:
    """backlog #672: the newest modification time (ns) of everything `observe` reads for this worktree, no transcript
    -- the watchdog's own measure read ONCE, by a page that renders once and has no earlier poll to compare with (the
    goal tree's *Running now*). It is CannotRun exactly when `observe` is: a missing worktree, an unreadable git
    directory. ⚠ Unlike `main`, its caller DOES compare this time with a clock, so a file stamped in the future reads
    as a change made now (a bound the page states); every other bound of the module docstring applies as it is."""
    return max(e.mtime_ns for e in observe(Watch("worktree", worktree), deadline, clock))


def fingerprint(entries: "list[Entry]") -> str:
    """One value for an observation, the same whatever order the walk listed it in. ANY difference between two
    polls' fingerprints is activity; nothing in it is ever compared with a clock."""
    return hashlib.sha256(repr(sorted(entries)).encode("utf-8", "backslashreplace")).hexdigest()


# ── backlog #848: the in-flight ledger's builders — ONE rule, read by `--from-ledger` AND by the Stop hook ──────────
GIT_STATUS_TIMEOUT_S = 2.0
# From the Stop hook's FIRST line: the ledger pass (main-checkout discovery, every `git status`, every walk) ends at
# 3.5 s, this less BEAT_RESERVE_S; the heartbeat read ends at 4 s, this. `--from-ledger` has no such deadline.
# The hook's own timeout is 10 s (.claude/settings.json); a check-idle-stop case sums the worst case
# (this + session-state's DRAIN for the one call in flight at the deadline) and the `gh` call's against it.
LEDGER_BUDGET_S = 4.0
# backlog #1128: the END of LEDGER_BUDGET_S that the Stop hook keeps for `fresh_watches`; its ledger pass must end this
# much earlier, so a slow pass cannot take the heartbeats' time. Measured 2026-12-30 at load 13: 4 heartbeats in at
# most 2 ms, a ledger pass over 7 worktrees in 1.7-2.0 s (a `git status` and a walk each, no single slow one).
BEAT_RESERVE_S = 0.5
# backlog #848 r1 M2: a DIRTY worktree whose newest change is this old is an abandoned builder, not one in flight —
# a builder that has written nothing for a day is not one a 30-minute watchdog is protecting. 24 h, not less: a
# builder held by a long CI wait or the five-hour usage block (backlog #657 measured 5 h) is still in flight.
STALE_DIRTY_S = 24 * 3600
NOT_WATCHABLE = ("NOT WATCHABLE: a live agent bears this ledger id, and the entry declares no worktree to watch — "
                 "declare it: python3 scripts/session-state.py --set-worktree ID PATH")


def inflight_builders(entries, now: float, quiet_s: float, isdir, dirty, newest, clock=time.monotonic,
                      deadline: "float | None" = None, agents=frozenset()) -> "list[tuple[str, str, str]]":
    """PURE (backlog #848). The ledger entries whose agent is still BUILDING, as (id, worktree, why): an entry
    that declares a worktree (`session-state.py --add --worktree`) which EXISTS (`isdir`), and either has
    UNCOMMITTED changes (`dirty`) and a newest change (`newest`, ns since the epoch) less than STALE_DIRTY_S
    (24 h) before `now` (wall seconds), or a newest change less than `quiet_s` before `now`. A worktree that is
    clean AND quiet is a finished builder (or a stale entry) and is left out; one that is gone is left out; a dirty
    one untouched for 24 h is abandoned and left out (r1 M2: it blocked every first stop for ever). ⛔ What cannot
    be read is IN FLIGHT, never finished: a `dirty`/`newest` that raises gives `NOT READ`, and every entry reached
    at or after `deadline` (on `clock`) gives `NOT MEASURED` — so an unread worktree can only make the Stop hook
    demand a watcher, never excuse one.
    r2 M1 — NOT WATCHABLE: an entry that declares NO worktree but whose id is in `agents` (the names of the agents
    the Stop payload lists LIVE) is returned as (id, "", NOT_WATCHABLE), needing no measurement — a builder nobody
    can watch, because a watchdog watches a worktree. It is never skipped in silence, and it is NOT counted merely
    uncovered: the hook BLOCKS once naming it and the repair (`session-state.py --set-worktree`). Only a live
    agent's name makes it a builder: 8 of the 17 real ledger entries on 2026-12-06 declare no worktree, and every
    one is an owner wait or a spec — blocking on those would refuse every stop. ⚠ BOUND: a subagent's payload id is
    random, so only a teammate (`name@team`) or an entry's `name` can match; `--from-ledger` passes no agents.
    ⚠ The 12-06 builder that idled 5 h 26 min was quiet with uncommitted edits: the `dirty` clause is what sees it."""
    found = []
    for e in entries or []:
        if not isinstance(e, dict):
            continue
        id_, wt = e.get("id"), e.get("worktree")
        if isinstance(id_, str) and id_ in agents and not (isinstance(wt, str) and wt):
            found.append((id_, "", NOT_WATCHABLE))
            continue
        if not (isinstance(id_, str) and id_ and isinstance(wt, str) and wt):
            continue
        if deadline is not None and clock() >= deadline:
            found.append((id_, wt, "NOT MEASURED within the ledger pass's time budget"))
            continue
        try:
            if not isdir(wt):
                continue
            is_dirty = dirty(wt)
            age = now - newest(wt) / 1e9
        except Exception as exc:  # noqa: BLE001 - NOT READ is in flight, named; never a crash, never "finished"
            found.append((id_, wt, f"NOT READ ({type(exc).__name__}: {str(exc)[:120]})"))
            continue
        if is_dirty:
            if age < STALE_DIRTY_S:
                found.append((id_, wt, "uncommitted changes"))
            continue
        if age < quiet_s:
            found.append((id_, wt, f"a file changed {max(age, 0) / 60:.0f} min ago"))
    return found


def git_dirty(worktree: str, timeout_s: float = GIT_STATUS_TIMEOUT_S) -> bool:
    """The FETCH for `inflight_builders`' `dirty`: does `git status` list anything (tracked or untracked, ignored
    files excluded)? `--no-optional-locks`, so asking never rewrites the index (which the watchdog's fingerprint
    reads). A git that fails, or does not answer within `timeout_s`, is CANNOT RUN — never "clean"."""
    import subprocess
    try:
        p = subprocess.run(["git", "--no-optional-locks", "-C", worktree, "status", "--porcelain",
                            "--untracked-files=normal"], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           timeout=timeout_s)
    except (OSError, subprocess.SubprocessError) as exc:
        raise CannotRun(f"git status in {worktree} could not run ({type(exc).__name__})") from None
    if p.returncode != 0:
        raise CannotRun(f"git status in {worktree} exited {p.returncode}: {p.stderr.strip()[:120]}")
    return bool(p.stdout.strip())


def _sibling(name: str):
    """A hyphenated sibling script, imported by path — loaded only by `ledger_builders` and `_default_main`, so a
    lone copy of this file still runs every other mode."""
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"{name}.py")
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def ledger_builders(root: str, now: float, deadline: "float | None" = None, clock=time.monotonic,
                    run=None, agents=frozenset()) -> "tuple[list[tuple[str, str, str]], str, str | None]":
    """The FETCH (backlog #848): (the in-flight builders of the MAIN checkout's ledger, that checkout, a problem
    or None). The ledger and its main-checkout rule are `session-state.py`'s own (`main_checkout`, `read_ledger`,
    `LEDGER_REL`). A relative declared worktree is read against the main checkout. A problem — no main checkout,
    a ledger line that cannot be read — is returned, never dropped: an unread line may be an unwatched builder.
    ⛔ ONE DEADLINE for the whole pass (r1 H4), on `clock`; None starts one of LEDGER_BUDGET_S now. Main-checkout
    discovery gets only the time left (`run`, session-state's `_run` by default, is never given more than the
    remaining time less its DRAIN, and is not called at all once it is spent); each `git status` gets at most the
    time left; each walk checks the deadline between directories. Past it: discovery is a problem, and every
    builder left is NOT MEASURED or NOT READ, so an overrun can only BLOCK a stop (once), never allow one. `agents`
    (r2 M1): the live agents' names, passed to `inflight_builders` — a worktree-less entry so named is NOT
    WATCHABLE."""
    from pathlib import Path
    ss = _sibling("session-state")
    deadline = clock() + LEDGER_BUDGET_S if deadline is None else deadline
    run = ss._run if run is None else run

    def bounded(cmd, cwd, timeout=ss.TIMEOUT):
        left = deadline - clock() - ss.DRAIN
        if left <= 0:
            return 124, "the ledger pass's time budget was spent before git could be asked"
        return run(cmd, cwd, min(timeout, left))

    main, why = ss.main_checkout(Path(root), run=bounded)
    if why:
        return [], str(main), f"the main checkout could not be named ({why})"
    ledger = Path(main) / ss.LEDGER_REL
    entries, problems, raw = ss.read_ledger(ledger)
    entries = [{**e, "worktree": os.path.join(str(main), e["worktree"])}
               if isinstance(e, dict) and isinstance(e.get("worktree"), str) and e["worktree"] else e
               for e in entries]
    found = inflight_builders(
        entries, now, QUIET_MIN * 60, os.path.isdir,
        lambda wt: git_dirty(wt, min(GIT_STATUS_TIMEOUT_S, max(deadline - clock(), 0.01))),
        lambda wt: newest_change_ns(wt, deadline, clock), clock, deadline, agents)
    unread = ([f"{len(raw)} unreadable line(s) in {ledger}, the first {raw[0][:60]!r}"] if raw else [])
    problem = "; ".join(problems + unread)
    return found, str(main), problem[:300] or None


# ── backlog #848 r1: the HEARTBEAT — what a running watchdog watches, written by it, read by the Stop hook ─────────
# r1 H1-H3/M1/L1: the hook used to read coverage from the TEXT of a background shell's command, which can be forged
# (a `printf`), matches by prefix (`build-x-r2` covered `build-x`), is cut at 1000 characters, and says nothing about
# what a `--from-ledger` watchdog read later. Now each running watchdog REWRITES `<git common dir>/agent-watchdog/
# <pid>.json` at every poll, {pid, quiet_min, watches: [realpath of each worktree], updated_at}, and the hook reads
# that. ⟳ Phase 6 (architecture review 2026-12-06): a builder is watched when a heartbeat that is fresh names its
# worktree, AND the lock file beside that heartbeat is held. The lock answers "alive"; updated_at answers "polling";
# watches answers "watching what". No fact about a process is read from text (the r2 `ps` command-line identity is
# gone). A watchdog removes both files on exit; a crash leaves a heartbeat whose lock nobody holds.
BEAT_DIRNAME = "agent-watchdog"
# A heartbeat is FRESH for three polls: one missed rewrite (a slow walk, a slow ledger read) is tolerated, a
# watchdog stopped or wedged for three minutes is not counted.
BEAT_FRESH_S = 3 * POLL_S
BEAT_MAX_BYTES = 1 << 16
BEAT_MAX_FILES = 256      # directory ENTRIES scanned (r2 H2), not heartbeats: the scan stops here, before any sort
# r2 H1: a heartbeat may be stamped AHEAD of the hook's `now` by at most this. Both stamps are this machine's own wall
# clock, so the only legitimate lead is the hook's: it reads `now` BEFORE its ledger pass, and a watchdog that
# rewrites during that pass (at most LEDGER_BUDGET_S, 4 s) stamps up to 4 s later. 5 s covers that and nothing more;
# a beat further ahead was written by a wrong clock or by hand, and refusing it can only block a stop once.
BEAT_SKEW_S = 5.0
# backlog #865: every poll, a watchdog SWEEPS the pairs crashed watchdogs left (`sweep_beats`). Each sweep EXAMINES at
# most this many directory entries (a cost bound: one poll's sweep is at most this many open/flock calls). r2 M1: the
# window starts at a RANDOM offset into each poll's listing (wrapping at its end), so every entry is examined with
# probability at least BEAT_SWEEP_MAX / (entries listed) at EVERY poll, whatever was created or removed ahead of it —
# entries that are always retained (live watchdogs, files that are no pair) cannot starve the pairs listed after them.
BEAT_SWEEP_MAX = 4 * BEAT_MAX_FILES
# A dead pair is swept only once its heartbeat is so far outside the freshness window that NO Stop-hook read near
# this moment could accept it (`sweep_beats` says why). 30 s is far above the hook's own lead (BEAT_SKEW_S) and a
# sweep's length; it delays the removal of a just-crashed pair by at most BEAT_FRESH_S + 30 s, i.e. ~4 polls.
BEAT_SWEEP_MARGIN_S = 30.0


def beat_dir(main: str) -> str:
    """The heartbeat directory of the repository whose MAIN checkout is `main`: inside its git common dir, so every
    linked worktree's watchdog and the hook name the same one, and nothing in it is tracked."""
    return os.path.join(gitdir_of(main), BEAT_DIRNAME)


def _default_main() -> str:
    """The main checkout of the repository this file sits in (session-state's rule), for a watchdog armed with
    pairs only. CannotRun when git cannot name it."""
    from pathlib import Path
    main, why = _sibling("session-state").main_checkout(Path(os.path.dirname(os.path.dirname(os.path.abspath(
        __file__)))))
    if why:
        raise CannotRun(f"the main checkout could not be named ({why})")
    return str(main)


def write_beat(directory: str, pid: int, quiet_s: float, watches: "list[Watch]", wall_now: float) -> str:
    """Atomically (temp + rename) write this watchdog's heartbeat; -> its path. OSError propagates."""
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, f"{pid}.json")
    tmp = os.path.join(directory, f".{pid}.json.tmp")
    body = {"pid": pid, "quiet_min": quiet_s / 60, "updated_at": wall_now,
            "watches": sorted({os.path.realpath(w.worktree) for w in watches})}
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(body, fh)
    os.replace(tmp, path)
    return path


def hold_beat(directory: str, pid: int) -> int:
    """Phase 6: take and keep the EXCLUSIVE flock on `<directory>/<pid>.lock` (created 0600, never through a link);
    -> the descriptor, which the caller holds for as long as it is a watchdog. The descriptor is NOT inheritable, so
    a child cannot outlive the watchdog holding its lock. A lock that cannot be taken closes the descriptor and
    raises OSError.
    R4-1 (reused pid): any `<pid>.json` already there is REMOVED FIRST — a dead predecessor under the same pid may
    have left a fresh one naming ITS worktrees, and the Stop hook pairs a held lock with whatever `<pid>.json` says.
    So a held lock is only ever beside a heartbeat its holder wrote, or none (no cover until the first write). Only
    a regular file or a symlink entry is unlinked (never followed; anything else is no heartbeat to the reader). A
    missing file is fine; any other failure raises OSError BEFORE the lock is opened, so it is never taken with the
    stale file in place."""
    os.makedirs(directory, exist_ok=True)
    stale = os.path.join(directory, f"{pid}.json")
    try:
        mode = os.lstat(stale).st_mode
        if stat.S_ISREG(mode) or stat.S_ISLNK(mode):
            os.unlink(stale)
    except FileNotFoundError:
        pass
    fd = os.open(os.path.join(directory, f"{pid}.lock"), os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    os.set_inheritable(fd, False)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        raise
    return fd


def _open_regular(path: str) -> "int | None":
    """r2 H2 / Phase 6: a read-only descriptor on `path` if it is a REGULAR file, else None. Opened non-blocking and
    without following a link, so a FIFO cannot hold the open and a symlink is not followed; never creates."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0))
    except OSError:
        return None
    try:
        if stat.S_ISREG(os.fstat(fd).st_mode):
            return fd
    except OSError:
        pass
    os.close(fd)
    return None


def beat_held(directory: str, pid: int, flock=fcntl.flock) -> bool:
    """Phase 6: is `<directory>/<pid>.lock` HELD — is the watchdog that wrote `<pid>.json` alive? A non-blocking
    SHARED probe: True only when it is refused with EWOULDBLOCK (someone holds it exclusively). A probe that ACQUIRES
    (nobody holds it, or only other shared readers — two Stop hooks at once never vouch for each other), any other
    OSError, a missing file, or anything but a regular file (a symlink, a directory, a FIFO) is NOT held. It never
    creates the file and always closes what it opened; the shared lock it may take lasts an instant.
    Bounds: a process of this user that deliberately holds the lock but watches nothing is counted (the threat is
    accident, not an adversary); a holder that is alive and no longer polling is bounded by BEAT_FRESH_S, which the
    heartbeat's updated_at answers, not this."""
    fd = _open_regular(os.path.join(directory, f"{pid}.lock"))
    if fd is None:
        return False
    try:
        flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except BlockingIOError:
        return True
    except OSError:
        return False
    finally:
        os.close(fd)
    return False


def _read_beat(directory: str, name: str) -> "object | None":
    """r2 H2: one heartbeat file's JSON, or None. Opened non-blocking and without following a link (a FIFO cannot
    hold the read, a symlink is not followed), then only a REGULAR file is read, at most BEAT_MAX_BYTES; a larger
    one is not a heartbeat."""
    fd = _open_regular(os.path.join(directory, name))
    if fd is None:
        return None
    try:
        data = b""
        while len(data) <= BEAT_MAX_BYTES:
            chunk = os.read(fd, BEAT_MAX_BYTES + 1 - len(data))
            if not chunk:
                break
            data += chunk
        if len(data) > BEAT_MAX_BYTES:
            return None
        return json.loads(data.decode("utf-8"))
    except Exception:  # noqa: BLE001 - an unreadable heartbeat covers nothing; it can only make a stop block
        return None
    finally:
        os.close(fd)


def _finite(x: "object") -> "float | None":
    """#865 r2 L1: THE conversion of a heartbeat number (`updated_at`, `quiet_min`) to a float, used by the Stop hook's
    read (`fresh_watches`) and the sweeper (`_beat_young`) alike: an int or float that converts to a FINITE float, else
    None — a string, a bool (backlog #874 L2: JSON `true` is not 1 minute, as a boolean pid is no pid), an integer
    too large for a float (OverflowError), NaN or an infinity. None is never fresh (it covers nothing) and never young
    (its pair is sweepable): what no reader can accept, no sweeper has to keep."""
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return None
    try:
        f = float(x)
    except (OverflowError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _beat_young(doc: "object", now: float) -> bool:
    """backlog #865: could a Stop-hook read near `now` still accept this heartbeat's stamp? True for a JSON object
    whose `updated_at` converts (`_finite`) and lies within the freshness window widened by BEAT_SWEEP_MARGIN_S on
    both sides; anything else (unreadable, not an object, no convertible stamp — r2 L1: a 401-digit integer included,
    which the hook's read rejects through the same `_finite` — long stale, far in the future) the hook rejects
    whatever it holds, so it is not young."""
    at = _finite(doc.get("updated_at")) if isinstance(doc, dict) else None
    return at is not None and -BEAT_SKEW_S - BEAT_SWEEP_MARGIN_S <= now - at <= BEAT_FRESH_S + BEAT_SWEEP_MARGIN_S


def _unlink_entry(path: str) -> int:
    """Remove `path` if it is a regular file or a symlink (never followed); anything else, or nothing, is left.
    -> 1 if it was removed, else 0."""
    try:
        if stat.S_ISREG(os.lstat(path).st_mode) or stat.S_ISLNK(os.lstat(path).st_mode):
            os.unlink(path)
            return 1
    except OSError:
        pass
    return 0


def sweep_beats(directory: str, own_pid: int, wall_now: float, flock=fcntl.flock, between=None,
                rng: "random.Random | None" = None) -> int:
    """backlog #865: remove the `<pid>.json` / `.<pid>.json.tmp` / `<pid>.lock` a CRASHED watchdog left; -> pairs
    removed. Without it a watchdog killed by SIGKILL leaves both files for ever, and past ~128 of them a live
    watchdog's heartbeat may fall outside the Stop hook's BEAT_MAX_FILES scan, so every stop blocks.
    r1 B1 — A YOUNG PAIR IS NEVER LOCKED: the Stop hook's SHARED probe reads the sweeper's exclusive lock as HELD,
    so a dead pair whose heartbeat a hook could still accept (`_beat_young`) would be credited as a watcher for as
    long as the sweeper held it. So `<pid>.json` is read WITHOUT the lock first, and a young one is skipped untouched.
    THE RULE — a pair is removed only by a process that HOLDS its lock: for each other `<pid>.lock` entry (not this
    watchdog's own pid) whose heartbeat is not young, the regular file is opened (never through a link, never created) and an EXCLUSIVE
    NON-BLOCKING flock taken on it. Refused (a live watchdog holds it, or a Stop hook is probing it) -> left. Taken ->
    its holder is dead (the kernel drops a dead holder's lock), and while the sweeper holds it no watchdog can write
    that `<pid>.json` (every write is made under the lock). Then, under the lock:
      * the PATH must still name the inode locked (`os.path.samestat`): an exiting watchdog unlinks its lock and a
        new one under the reused pid may create another — locking the orphaned inode proves nothing about the path;
      * the heartbeat must STILL not be young (re-read under the lock): a watchdog that rewrote it after the
        pre-read and then died is left, and the lock released at once. A just-crashed pair is left until a later poll.
        r2 H1: a watchdog that writes a fresh beat and dies BETWEEN the pre-read and the lock is held, young, while
        the sweeper re-checks it; the Stop hook's probe reads that lock as held, so `fresh_watches` also requires the
        heartbeat's own pid to be ALIVE (`_pid_alive`), and a dead watchdog's pair under the sweeper's lock covers
        nothing however fresh.
    Only then are the json, the temp file and the lock unlinked, in that order: the lock last, so every removal is
    made while the path still names the lock the sweeper holds and no watchdog under that pid can write. Nothing
    raises (a directory that cannot be listed sweeps nothing): it only tidies. A failure BEFORE the unlinks leaves the
    whole pair. A failed unlink leaves that one file, and the later unlinks still run (backlog #884): a heartbeat that
    could not be unlinked can stay after its lock is gone, and with no lock beside it no call sweeps it (see Bounds).
    A watchdog starting under a dead pid in the instant the sweeper holds that lock fails to take it, says
    `heartbeat NOT WRITTEN` once, and takes it at its next poll — a stop may block once, never pass falsely.
    Bounds: at most BEAT_SWEEP_MAX directory entries EXAMINED per call; a `<pid>.json` with NO `<pid>.lock` beside it
    is not swept. No watchdog leaves one (the lock is taken before the first write and unlinked after the json),
    except a sweep whose unlink of the json failed: the later unlinks still ran, so that heartbeat stays.
    r2 M1 — WHICH entries: the call lists every NAME (one directory read, no call per entry), draws a start uniformly
    from `rng` (default: the module's `random`; tests pass a seeded `random.Random`) AFTER the listing, and examines
    the BEAT_SWEEP_MAX names from there, wrapping at the end (the whole listing when it is no longer). THE BOUND: at
    every poll, each name in that poll's listing of N names is examined with probability min(1, BEAT_SWEEP_MAX / N),
    independently of earlier polls and of anything created or removed before the listing. It holds for the default
    `random`, and for a passed `rng` only if each poll's draw is uniform and independent of the earlier ones (backlog
    #884): one re-seeded alike at every poll examines the same names each time. Being EXAMINED is not
    being removed (backlog #874 L1). Over the k polls at which a crashed pair's heartbeat does not read as young (an
    unreadable one does not; from about BEAT_FRESH_S + BEAT_SWEEP_MARGIN_S, ~4 polls, after the crash) and no Stop
    hook is probing its lock, the probability that none examines it is at most the product of
    (1 - min(1, BEAT_SWEEP_MAX / N_i)) over them, and an examination at such a poll attempts the removal. The attempt
    can fail (for instance the lock cannot be opened or locked, the path no longer names the locked file, or an
    unlink fails: `_unlink_entry` swallows the error, so the returned count is of attempts that reached the unlinks,
    not of files gone), and the bound says nothing about a pair whose attempts fail. A cursor (r1) held no such
    bound: entries created or removed ahead of a target moved it past the cursor at every poll."""
    between = (lambda _d, _p: None) if between is None else between
    names: "list[str]" = []
    try:
        with os.scandir(directory) as it:
            for e in it:
                names.append(e.name)
    except OSError:
        return 0
    start = (random if rng is None else rng).randrange(len(names)) if names else 0
    pids: "list[int]" = []
    for k in range(min(len(names), BEAT_SWEEP_MAX)):
        stem, dot, ext = names[(start + k) % len(names)].partition(".")
        if ext == "lock" and dot and stem.isdigit() and stem.isascii() and int(stem) != own_pid:
            pids.append(int(stem))
    removed = 0
    for pid in pids:
        if _beat_young(_read_beat(directory, f"{pid}.json"), wall_now):
            continue   # r1 B1: decided BEFORE the lock — a young pair is never locked, so never reads as held
        lock_path = os.path.join(directory, f"{pid}.lock")
        fd = _open_regular(lock_path)
        if fd is None:
            continue
        try:
            between(directory, pid)
            try:
                flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                continue
            try:
                if not os.path.samestat(os.fstat(fd), os.lstat(lock_path)):
                    continue
            except OSError:
                continue
            if _beat_young(_read_beat(directory, f"{pid}.json"), wall_now):
                continue   # rewritten since the pre-read: released at once by the finally
            _unlink_entry(os.path.join(directory, f"{pid}.json"))
            _unlink_entry(os.path.join(directory, f".{pid}.json.tmp"))
            _unlink_entry(lock_path)
            removed += 1
        finally:
            os.close(fd)
    return removed


def _pid_alive(pid: int) -> bool:
    """#865 r2 H1: is process `pid` alive? `os.kill(pid, 0)` delivers nothing: it succeeds (alive), is refused with
    EPERM (alive — another user's process), or fails with ESRCH (dead). Anything else — a pid of 0 or less (which
    `kill` would read as a process GROUP), one too large for the call — is not alive.
    Bounds: an exited process its parent has not yet reaped (a zombie) is still alive to this probe; a dead
    watchdog's pid reused by an unrelated process in the instant the sweeper holds that lock is alive too."""
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except PermissionError:
        return True
    except (OSError, OverflowError, ValueError):
        return False
    return True


def fresh_watches(directory: str, now: float, deadline: "float | None" = None, clock=time.monotonic,
                  held=None, between=None, pid_alive=None) -> "set[str]":
    """The Stop hook's READ (backlog #848 r1, r2, Phase 6): the realpaths watched by every heartbeat in `directory`
    that is COVER — a REGULAR file named `<pid>.json` with that same `pid` inside, `updated_at` at most BEAT_FRESH_S
    before `now` and at most BEAT_SKEW_S after it (r2 H1), a window of at most QUIET_MIN minutes (r1 M1:
    `agent-watchdog.py 1440` wakes no one for a day), whose `<pid>.lock` `held` (default `beat_held`) finds HELD,
    and whose pid `pid_alive` (default `_pid_alive`) finds ALIVE — r2 H1 (backlog #865): the probe cannot tell the
    owner's lock from a SWEEPER's, which `sweep_beats` holds on a dead watchdog's pair while it re-checks it, so a
    held lock alone would credit a watchdog that died with a fresh heartbeat. Both numbers go through `_finite`
    (r2 L1): one that does not convert covers nothing and raises nothing. Anything else covers nothing. The lock is probed FIRST, by the pid in the file name, and the file read after
    (r5 R5-BLOCKER1; the ordering argument is at the probe). `between` (tests only) runs between the two reads.
    r2 H2 — the read cannot block and stays inside its deadline (on `clock`; the hook passes LEDGER_BUDGET_S, later than its ledger pass's):
    the directory is scanned with os.scandir and the scan stops after BEAT_MAX_FILES entries, BEFORE sorting;
    only regular files are opened (`_read_beat`); the deadline is checked before each heartbeat, whose lock probe
    never waits. A MISSING directory is no cover, never an error. One that is there and cannot be listed is CannotRun
    with the reason (backlog #1128). Bound: one FILE that cannot be opened or parsed covers nothing, silently. A
    deadline that passes before every heartbeat is read is CannotRun (backlog #1128): the empty set would say that
    nobody watches, which was not seen."""
    held = beat_held if held is None else held
    pid_alive = _pid_alive if pid_alive is None else pid_alive
    between = (lambda _d, _p: None) if between is None else between

    def spent() -> bool:
        return deadline is not None and clock() >= deadline

    names: "list[str]" = []
    try:
        with os.scandir(directory) as it:
            for k, e in enumerate(it, 1):
                stem, dot, ext = e.name.partition(".")
                if (stem.isascii() and stem.isdigit() and dot and ext == "json"
                        and e.is_file(follow_symlinks=False)):
                    names.append(e.name)
                if k >= BEAT_MAX_FILES:
                    break
    except FileNotFoundError:
        return set()
    except OSError as exc:   # the reason first: the hook cuts this text at 120 characters
        raise CannotRun(f"the heartbeat folder cannot be listed ({exc.strerror or exc}): {directory}") from None
    out: "set[str]" = set()
    for n in sorted(names):
        if spent():
            raise CannotRun(f"the hook's deadline passed before all {len(names)} heartbeat(s) were read")
        stem = int(n.partition(".")[0])
        # R5-BLOCKER1: the lock is probed BEFORE the heartbeat is read, by the pid in the file NAME. The ordering
        # argument: every write of `<pid>.json` is made by a process holding `<pid>.lock`, and `hold_beat` removes
        # any `<pid>.json` BEFORE it takes the lock. So if the probe finds the lock held at moment P, its holder's
        # `hold_beat` had already removed a dead predecessor's file before P, and the file read at R > P is that
        # holder's own (or a later holder's, written under its lock), or none. A `hold_beat` landing between P
        # and R cannot help: the probe saw the lock NOT held, so the entry is REJECTED — after the file is read
        # (backlog #866: the read below runs whatever the probe found; `alive` is tested only after it). Read the
        # other way round (file, then lock) a reused pid's `hold_beat` between the two pairs a held lock with a file
        # it has just deleted (round 5, reproduced). `between` is the seam that injects exactly that instant; the
        # file is read even when the lock is not held, so the seam runs between the two reads in either order.
        # THE BOUND (backlog #848 round 6, recorded there, not a defect): the answer is as of the probe P. A
        # watchdog that DIES after P can still be credited by this pass (the pid check below refuses it only if it
        # died, and was reaped, before that check); one that STARTS after P (its `hold_beat` between P and R) is
        # not credited by this pass. The NEXT hook pass probes afresh and so CAN see the change, but is not certain
        # to: it is CannotRun once its deadline is spent (`if spent()`), and it lists at
        # most BEAT_MAX_FILES entries, so a heartbeat past that cap is never probed.
        # #865 r2 H1 adds a THIRD read, the pid's liveness, AFTER the probe: a lock the probe found held at P whose
        # owner is dead was held at P by a SWEEPER (the kernel dropped the owner's lock at its death, so the sweeper
        # could only take it afterwards); the owner is then dead at every moment after P, and the check refuses it.
        # The argument above is untouched: the pid check only removes cover, never adds it.
        alive = held(directory, stem)
        between(directory, stem)
        doc = _read_beat(directory, n)
        if not (alive and isinstance(doc, dict)):
            continue
        pid, ws = doc.get("pid"), doc.get("watches")
        q, at = _finite(doc.get("quiet_min")), _finite(doc.get("updated_at"))
        if not (type(pid) is int and pid == stem and q is not None and at is not None and isinstance(ws, list)):
            continue
        if not (0 < q <= QUIET_MIN and -BEAT_SKEW_S <= now - at <= BEAT_FRESH_S):
            continue
        if not pid_alive(stem):
            continue   # r2 H1: a held lock on a dead pid is the sweeper's, never a watcher
        out.update(x for x in ws if isinstance(x, str))
    return out


def report(wall_now: float, quiet_s: float, quiet: dict, active: dict, broken: dict, watches: "list[Watch]") -> str:
    """What the orchestrator reads on waking: every quiet builder, every unwatchable one, the rest, the re-arm."""
    lines = [f"{time.strftime('%m-%d %H:%M', time.localtime(wall_now))} AGENT WATCHDOG (backlog #657): "
             f"{len(quiet)} quiet, {len(broken)} CANNOT RUN, {len(active)} active."]
    for w in watches:
        signals = "file, git or transcript" if w.transcript else "file or git"
        if w.name in quiet:
            lines.append(f"  QUIET  {w.name}: no {signals} activity for {quiet[w.name] / 60:.0f} min "
                         f"in {w.worktree}")
        elif w.name in broken:
            lines.append(f"  CANNOT RUN {w.name}: {broken[w.name]}. Treat it as NOT WATCHED.")
        else:
            lines.append(f"  active {w.name}: last activity {active[w.name] / 60:.0f} min ago")
    for key in sorted(set(broken) - {w.name for w in watches}):   # r1 H2: the ledger re-read, not one builder
        lines.append(f"  CANNOT RUN {key}: {broken[key]}. A builder declared since may be NOT WATCHED.")
    rest = [w for w in watches if w.name in active]
    if rest:
        lines.append("  This watchdog has EXITED. " + by_name(quiet_s, "To keep watching the active ones", rest))
    return "\n".join(lines)


def by_name(quiet_s: float, lead: str, rest: "list[Watch]", left: "tuple | list" = ()) -> str:
    """`lead` and the command that watches the builders in `rest` without the ledger, quoted for the shell. The command
    holds only the builders that `parse_args` reads back unchanged. Each other one, and each in `left` (with its
    reason), is named NOT WATCHED below it."""
    minutes, kept, out = f"{quiet_s / 60:.15g}", [], list(left)
    for w in rest:
        try:
            if parse_args([minutes, *(k.spec() for k in kept + [w])])[1] != kept + [w]:
                raise CannotRun("a colon in its path or `=` in its id would make the command name another builder")
        except CannotRun as exc:
            out.append((w, str(exc)))
        else:
            kept.append(w)
    return ((f"{lead}: python3 scripts/agent-watchdog.py {minutes} {' '.join(shlex.quote(w.spec()) for w in kept)}"
             if kept else "No builder is left for a by-name command.")
            + "".join(f"\n  NOT WATCHED {w.name} ({w.worktree or 'no worktree'}): {why}" for w, why in out))


def observable(w: Watch) -> bool:
    """Can this builder be watched now? One that cannot ends a by-name watch at its first poll."""
    try:
        observe(w)
    except (CannotRun, OSError, ValueError):
        return False
    return True


def _holds(fd: int, path: str) -> bool:
    """Phase 6: is the file at `path` still the one `fd` is open on (st_dev and st_ino, check-idle-stop's `_is_at`
    rule)? A lock file deleted or replaced since it was taken is not, and is taken again."""
    try:
        return os.path.samestat(os.fstat(fd), os.stat(path))
    except OSError:
        return False


def main(argv: "list[str] | None" = None, clock=time.monotonic, sleep=time.sleep, wall=time.time,
         ledger=None, beats: "str | None" = None, pid: "int | None" = None,
         sweep_rng: "random.Random | None" = None) -> int:
    """`clock` measures ELAPSED time and must be monotonic; `wall` only dates the report and the heartbeat. `ledger`
    (injectable) is `ledger_builders`' answer, asked under `--from-ledger` at arming AND at EVERY poll (r1 H2: a
    builder declared after arming is watched from the next poll, and named in the heartbeat). `beats` is the
    heartbeat directory (default: `beat_dir` of the main checkout); `pid` names the heartbeat (default: this
    process); `sweep_rng` draws each poll's sweep start (default: the module's `random`; tests seed it). A heartbeat that cannot be written is said on stderr once — the watchdog still watches, but the Stop
    hook will not count it."""
    argv = sys.argv[1:] if argv is None else argv
    from_ledger = FROM_LEDGER in argv
    ask = ledger or (lambda: ledger_builders(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), wall()))
    main_dir = None
    readable: list = []     # backlog #1133: the builders the ledger names, also when it has a problem
    quiet_s, watches = 0.0, []

    def from_the_ledger():
        nonlocal main_dir, readable
        found, main_dir, problem = ask()
        readable = [Watch(id_, wt) for id_, wt, _why in found]
        if problem:
            raise CannotRun(f"the in-flight ledger could not be read whole ({problem}): an unread line may be "
                            "a builder nobody watches")
        return found

    try:
        quiet_s, watches = parse_args([a for a in argv if a != FROM_LEDGER], pairs_required=not from_ledger)
        pair_names = {w.name for w in watches}
        if from_ledger:
            for id_, wt, _why in from_the_ledger():
                if id_ in pair_names:
                    raise CannotRun(f"the name {id_!r} is given twice (a pair and a ledger entry)")
                watches.append(Watch(id_, wt))
            if not watches:
                raise CannotRun("--from-ledger found no in-flight builder in the ledger (no declared worktree "
                                "that exists with uncommitted changes or a change in the last "
                                f"{QUIET_MIN} min); there is nothing to watch")
    except CannotRun as exc:
        # Given pairs first, and they win over a ledger entry for the same worktree.
        known = {(w.name, os.path.realpath(w.worktree)): w for w in watches + readable + watches}
        rest = [w for w in known.values() if observable(w)]
        left = [(w, "it cannot be observed now") for w in known.values() if w not in rest]
        lead = "To watch the builders it could read until that is put right"
        others = "\n" + by_name(quiet_s, lead, rest, left) if known else ""
        print(f"⛔ agent-watchdog CANNOT RUN: {exc}. Nothing is being watched.{others}\n{USAGE}", file=sys.stderr)
        return 2
    pid = os.getpid() if pid is None else pid
    beat_path = None
    beat_said = False
    lock_fd = None      # Phase 6: the descriptor holding <pid>.lock, for as long as this is a watchdog
    lock_path = None
    # name -> (the fingerprint last observed, the MONOTONIC clock when it last changed). The window restarts when
    # the fingerprint changes at all; no modification time is compared with any clock (r2).
    seen: dict = {}
    polls = 0
    try:
        while True:
            now = clock()
            quiet: dict = {}
            active: dict = {}
            broken: dict = {}
            if from_ledger and polls:
                try:
                    found = from_the_ledger()
                except CannotRun as exc:
                    broken[FROM_LEDGER] = str(exc)
                    found = []
                at = {w.name: k for k, w in enumerate(watches)}
                for id_, wt, _why in found:
                    if id_ in pair_names:
                        broken[f"{FROM_LEDGER} {id_}"] = "a ledger entry declared after arming repeats a pair's name"
                    elif id_ not in at:
                        at[id_] = len(watches)
                        watches.append(Watch(id_, wt))
                    elif watches[at[id_]].worktree != wt:   # r2 M2: the entry MOVED — watch the new path only;
                        watches[at[id_]] = Watch(id_, wt)    # its new fingerprint restarts the quiet window
            polls += 1
            try:
                d = beats if beats is not None else beat_dir(main_dir or _default_main())
                lock_path = os.path.join(d, f"{pid}.lock")
                sweep_beats(d, pid, wall(), rng=sweep_rng)   # backlog #865: every poll, before its own beat
                if lock_fd is None or not _holds(lock_fd, lock_path):
                    if lock_fd is not None:
                        os.close(lock_fd)
                        lock_fd = None
                    lock_fd = hold_beat(d, pid)
                beat_path = write_beat(d, pid, quiet_s, watches, wall())
            except (CannotRun, OSError) as exc:
                if not beat_said:
                    print(f"⚠ agent-watchdog: heartbeat NOT WRITTEN ({exc}). It still watches, but the Stop hook "
                          "(backlog #848) will not count it as a watcher.", file=sys.stderr)
                    beat_said = True
            for w in watches:
                try:
                    mark = fingerprint(observe(w))
                except CannotRun as exc:
                    broken[w.name] = str(exc)
                    continue
                except (OSError, ValueError) as exc:  # nothing observing ONE builder may end the poll for the rest
                    broken[w.name] = f"observing it raised {type(exc).__name__}: {exc}"
                    continue
                if w.name not in seen or seen[w.name][0] != mark:
                    seen[w.name] = (mark, now)
                idle = now - seen[w.name][1]
                if idle >= quiet_s:
                    quiet[w.name] = idle
                else:
                    active[w.name] = idle
            if quiet or broken:
                print(report(wall(), quiet_s, quiet, active, broken, watches))
                return 2 if broken else 1
            sleep(POLL_S)
    finally:
        if beat_path is not None:
            try:
                os.remove(beat_path)
            except OSError:
                pass
        if lock_fd is not None:
            try:
                if _holds(lock_fd, lock_path):
                    os.remove(lock_path)
            except OSError:
                pass
            os.close(lock_fd)


def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()` (backlog #382): the repo's rule for every suite, though this one
    runs no git. Every temp directory it makes lands in the block's own scratch and is removed with it."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    import contextlib
    import json
    import io
    import re
    import shutil
    import tempfile
    ok = fail = skipped = 0
    # #865 r2 H1: `fresh_watches` also requires the heartbeat's pid ALIVE. The cases before the #865 r2 section test
    # the OTHER rules with synthetic pids (4242, 4365, ...) that no process bears, so until then the default
    # liveness probe answers "alive" for every pid — each such case still goes red by its OWN rule, never because a
    # synthetic pid is dead. The #865 r2 section puts the real probe back and tests it with real processes.
    real_pid_alive = globals()["_pid_alive"]
    globals()["_pid_alive"] = lambda _p: True

    def case(name, got, want):
        nonlocal ok, fail
        if got == want:
            ok += 1
        else:
            fail += 1
            print(f"[FAIL] {name}: got {got!r}, want {want!r}")

    def skip(name, why):
        """A case that CANNOT run here: printed and counted as NOT RUN, never a pass and never silent."""
        nonlocal skipped
        skipped += 1
        print(f"[SKIP] {name}: NOT RUN ({why})")

    class World:
        """A temp directory of worktree-shaped dirs and two FAKE clocks. `sleep` advances both and runs what the
        case scheduled for that minute; nothing here waits. `t` is the wall clock (it stamps files and dates the
        report) and starts in 2096; `mono` is the elapsed-time clock and starts at 1000, so the two can never be
        mistaken for each other."""

        def __init__(self):
            self.root = tempfile.mkdtemp(prefix="watchdog-")
            self.t = self.t0 = 4_000_000_000.0
            self.mono = 1000.0
            self.sleeps: list = []
            self.at: dict = {}
            self.every: list = []
            self.clock_calls = 0
            self.beats = os.path.join(self.root, "beats")   # never the real repository's (backlog #848 r1)
            self.kw: dict = {}

        def stamp(self, path, when=None):
            when = self.t if when is None else when
            if not os.path.lexists(path):
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w") as fh:
                    fh.write("x")
            os.utime(path, (when, when))
            return path

        def wt(self, name, linked=True, relative=False):
            """A worktree `name` with one source file, and its git directory. Everything a day old."""
            w = os.path.join(self.root, name)
            gd = os.path.join(self.root, "gitdirs", name) if linked else os.path.join(w, ".git")
            old = self.t0 - 86400
            for f in ("HEAD", "index", "logs/HEAD"):
                self.stamp(os.path.join(gd, f), old)
            self.stamp(os.path.join(w, "src", "a.py"), old)
            if linked:
                pointer = os.path.relpath(gd, w) if relative else gd
                with open(os.path.join(w, ".git"), "w") as fh:
                    fh.write(f"gitdir: {pointer}\n")
            for d in (w, os.path.join(w, "src"), os.path.join(w, ".git")):
                os.utime(d, (old, old))
            return w, gd

        def clock(self):
            self.clock_calls += 1
            if self.clock_calls > 2000:
                raise RuntimeError("the clock was read 2000 times: the loop is not sleeping")
            return self.mono

        def sleep(self, s):
            self.sleeps.append(s)
            if len(self.sleeps) > 200:
                raise RuntimeError("slept 200 times and never exited")
            self.t += s
            self.mono += s
            for fn in self.at.pop(len(self.sleeps), []) + self.every:
                fn()

        def on(self, minute, fn):
            self.at.setdefault(minute, []).append(fn)

        def run(self, *argv):
            """-> (exit code, minutes polled, stdout, stderr); a raise is returned as the exit code."""
            out, err = io.StringIO(), io.StringIO()
            try:
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    rc = main(list(argv), clock=self.clock, sleep=self.sleep, wall=lambda: self.t,
                              beats=self.beats, pid=4242, **self.kw)
            except Exception as exc:  # noqa: BLE001 - the raise IS the observation
                rc = f"raised {type(exc).__name__}: {exc}"
            return rc, len(self.sleeps), out.getvalue(), err.getvalue()

    def refused(fn, *a):
        """-> the result, a `CANNOT RUN: ...` string, or `raised ...` for any OTHER exception (never a refusal)."""
        try:
            return fn(*a)
        except CannotRun as exc:
            return f"CANNOT RUN: {exc}"
        except Exception as exc:  # noqa: BLE001 - an escape IS the observation (r1 F3)
            return f"raised {type(exc).__name__}: {exc}"

    def is_refusal(v):
        return isinstance(v, str) and v.startswith("CANNOT RUN: ")

    # --- the arguments -------------------------------------------------------------------------------------
    case("arguments: QUIET_MIN is minutes, and name=worktree is one watch with no transcript",
         refused(parse_args, ["10", "a=/w/a"]), (600.0, [Watch("a", "/w/a", None)]))
    case("arguments: name=worktree:transcript carries the transcript",
         refused(parse_args, ["10", "a=/w/a:/t/a.jsonl"]), (600.0, [Watch("a", "/w/a", "/t/a.jsonl")]))
    case("arguments: several pairs are several watches, in order",
         refused(parse_args, ["30", "a=/w/a", "b=/w/b:/t/b"]),
         (1800.0, [Watch("a", "/w/a", None), Watch("b", "/w/b", "/t/b")]))
    case("arguments: no QUIET_MIN and no pair is CANNOT RUN", is_refusal(refused(parse_args, [])), True)
    case("arguments: a QUIET_MIN with no pair is CANNOT RUN", is_refusal(refused(parse_args, ["10"])), True)
    case("arguments: a QUIET_MIN that is not a number is CANNOT RUN",
         is_refusal(refused(parse_args, ["soon", "a=/w/a"])), True)
    case("arguments: a QUIET_MIN that is not finite is CANNOT RUN",
         [is_refusal(refused(parse_args, [q, "a=/w/a"])) for q in ("nan", "inf")], [True, True])
    case("arguments: a window of exactly 270 s is refused, one silent legal call would trip it",
         is_refusal(refused(parse_args, ["4.5", "a=/w/a"])), True)
    case("arguments: a window just over 270 s is accepted",
         refused(parse_args, ["4.6", "a=/w/a"]), (4.6 * 60, [Watch("a", "/w/a", None)]))
    case("arguments: a pair with no = is CANNOT RUN", is_refusal(refused(parse_args, ["10", "/w/a"])), True)
    case("arguments: an empty name is CANNOT RUN", is_refusal(refused(parse_args, ["10", "=/w/a"])), True)
    case("arguments: an empty worktree path is CANNOT RUN",
         [is_refusal(refused(parse_args, ["10", s])) for s in ("a=", "a=:/t/a")], [True, True])
    case("arguments: an empty transcript after the colon is CANNOT RUN",
         is_refusal(refused(parse_args, ["10", "a=/w/a:"])), True)
    case("arguments: the same name twice is CANNOT RUN",
         is_refusal(refused(parse_args, ["10", "a=/w/a", "a=/w/b"])), True)
    _here = os.path.dirname(os.path.abspath(__file__))
    try:
        with open(os.path.join(_here, "check-agent-long-call.py"), encoding="utf-8") as fh:
            _m = re.search(r"^LIMIT_S = (\d+)$", fh.read(), re.M)
        _limit = int(_m.group(1)) if _m else "no `LIMIT_S = <int>` line"
    except OSError as exc:
        _limit = f"unreadable: {exc}"
    case("the silent-call bound equals check-agent-long-call's LIMIT_S", LONGEST_SILENT_CALL_S, _limit)
    try:
        with open(os.path.join(_here, os.pardir, "docs", "process-checklists.md"), encoding="utf-8") as fh:
            _armed = sorted(set(re.findall(r"agent-watchdog\.py (\d+) ", fh.read())))
    except OSError as exc:
        _armed = f"unreadable: {exc}"
    case("backlog #672: QUIET_MIN is the window the checklist arms the watchdog with", _armed, [str(QUIET_MIN)])

    # --- backlog #672: the measure read ONCE, for a page that renders once (the goal tree) -------------------
    w = World()
    wn, gn = w.wt("n")
    _newest = []
    for file_at, head_at in ((w.t0 - 60, w.t0 - 600), (w.t0 - 900, w.t0 - 120)):
        w.stamp(os.path.join(wn, "src", "a.py"), file_at)
        w.stamp(os.path.join(gn, "HEAD"), head_at)
        _newest.append(refused(newest_change_ns, wn))
    case("⭐ backlog #672: newest_change_ns is the NEWEST time among everything `observe` reads -- a file newer than "
         "HEAD, then a commit (HEAD) newer than the file, in ONE case",
         _newest, [int(w.t0 - 60) * 10**9, int(w.t0 - 120) * 10**9])
    case("backlog #672: newest_change_ns of a missing worktree is CANNOT RUN, never a time",
         is_refusal(refused(newest_change_ns, os.path.join(w.root, "gone"))), True)

    # --- the git directory ---------------------------------------------------------------------------------
    w = World()
    wa, ga = w.wt("a")
    case("git directory: a linked worktree's .git FILE names it", refused(gitdir_of, wa), ga)
    wr, gr = w.wt("r", relative=True)
    case("git directory: a relative gitdir is resolved against the worktree", refused(gitdir_of, wr), gr)
    wm, gm = w.wt("m", linked=False)
    case("git directory: a .git DIRECTORY is the git directory", refused(gitdir_of, wm), gm)
    bare = os.path.join(w.root, "bare")
    os.makedirs(bare)
    case("git directory: a directory with no .git is CANNOT RUN", is_refusal(refused(gitdir_of, bare)), True)
    with open(os.path.join(bare, ".git"), "w") as fh:
        fh.write("not a pointer\n")
    case("git directory: a .git file that names no gitdir is CANNOT RUN", is_refusal(refused(gitdir_of, bare)), True)

    # --- what counts as activity (each case changes ONE thing between two observations) -------------------------
    def changed(act, setup=lambda w, wt, gd, tr: None, transcript=False, linked=True):
        """-> does the fingerprint differ after `act`? (or the refusal / the raise, as a string)"""
        w = World()
        wt, gd = w.wt("a", linked=linked)
        tr = w.stamp(os.path.join(w.root, "a.jsonl"), w.t0 - 86400)
        watch = Watch("a", wt, tr if transcript else None)
        setup(w, wt, gd, tr)
        before = refused(observe, watch)
        act(w, wt, gd, tr)
        after = refused(observe, watch)
        if isinstance(before, str) or isinstance(after, str):
            return before, after
        return fingerprint(after) != fingerprint(before)

    case("activity: with nothing touched two observations have the same fingerprint",
         changed(lambda w, wt, gd, tr: None), False)
    case("activity: an existing file deep in the worktree, rewritten, counts (no directory changes with it)",
         changed(lambda w, wt, gd, tr: w.stamp(os.path.join(wt, "lib", "x", "y.ts"), w.t0 + 5),
                 setup=lambda w, wt, gd, tr: w.stamp(os.path.join(wt, "lib", "x", "y.ts"), w.t0 - 86400)), True)
    case("activity: a NEW file deep in the worktree counts",
         changed(lambda w, wt, gd, tr: w.stamp(os.path.join(wt, "lib", "x", "z.ts"), w.t0 + 5)), True)
    case("activity: a directory's own time counts",
         changed(lambda w, wt, gd, tr: os.utime(os.path.join(wt, "src"), (w.t0 + 6, w.t0 + 6))), True)
    case("activity: the worktree root's own time counts",
         changed(lambda w, wt, gd, tr: os.utime(wt, (w.t0 + 7, w.t0 + 7))), True)
    case("activity: the git HEAD, index and logs/HEAD each count",
         [changed(lambda w, wt, gd, tr, f=f: w.stamp(os.path.join(gd, f), w.t0 + 8))
          for f in ("HEAD", "index", "logs/HEAD")], [True, True, True])
    case("activity: node_modules and .next, at any depth, do not count",
         [changed(lambda w, wt, gd, tr, d=d: w.stamp(os.path.join(wt, d, "f"), w.t0 + 9),
                  setup=lambda w, wt, gd, tr, d=d: w.stamp(os.path.join(wt, d, "f"), w.t0 - 86400))
          for d in ("node_modules", ".next", "lib/node_modules")], [False] * 3)
    case("activity: a .git directory's objects do not count, only its HEAD, index and logs/HEAD",
         changed(lambda w, wt, gd, tr: w.stamp(os.path.join(gd, "objects", "ab", "f"), w.t0 + 9),
                 setup=lambda w, wt, gd, tr: w.stamp(os.path.join(gd, "objects", "ab", "f"), w.t0 - 86400),
                 linked=False), False)
    case("activity: the transcript counts when given, and is not read when it is not",
         (changed(lambda w, wt, gd, tr: w.stamp(tr, w.t0 + 3), transcript=True),
          changed(lambda w, wt, gd, tr: w.stamp(tr, w.t0 + 3))), (True, False))
    case("activity: a missing index does not hide a fresh logs/HEAD (the loop goes on past it)",
         changed(lambda w, wt, gd, tr: w.stamp(os.path.join(gd, "logs", "HEAD"), w.t0 + 8),
                 setup=lambda w, wt, gd, tr: os.remove(os.path.join(gd, "index"))), True)
    case("activity: an index or logs/HEAD that goes missing is not an error, and is itself a change",
         changed(lambda w, wt, gd, tr: (os.remove(os.path.join(gd, "index")),
                                        shutil.rmtree(os.path.join(gd, "logs")))), True)
    _e1, _e2 = Entry("/w/a", 1, 2), Entry("/w/b", 3, 4)
    case("fingerprint: the same entries in another order are the same observation, and one fewer is not",
         (fingerprint([_e1, _e2]) == fingerprint([_e2, _e1]), fingerprint([_e1, _e2]) == fingerprint([_e1])),
         (True, False))

    # --- r3 (Phase 6): EVERY field of an entry has a witness that changes that field ALONE -------------------
    # The class case, not one case per field written as it occurs to someone (R3m1: the name had none). FIELDS is
    # an INDEPENDENT literal, never read from the code: a field added to `Entry` with no witness here is red.
    FIELDS = ("name", "mtime_ns", "size")

    def field_world():
        """A worktree holding, in EACH of `src` and `lib`, two files `p` and `q` of different (time, size)."""
        w = World()
        wt, _ = w.wt("a")
        for d, (n1, n2) in (("src", (1, 2)), ("lib", (2, 1))):
            for f, n in (("p", n1), ("q", n2)):
                p = os.path.join(wt, d, f)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w") as fh:
                    fh.write("x" * n)
                os.utime(p, ns=(n, n))
        return wt

    def times_put_back(paths, fn):
        sts = {p: os.lstat(p) for p in paths}
        fn()
        for p, st in sts.items():
            os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns))

    def only_name(wt):
        """In both directories `p` and `q` exchange names, directory times put back: the basenames, the
        directories and the (time, size) pairs are each the same set before and after; only which FULL path
        carries which (time, size) changes."""
        def swap():
            for d in ("src", "lib"):
                base = os.path.join(wt, d)
                os.rename(os.path.join(base, "p"), os.path.join(base, "t"))
                os.rename(os.path.join(base, "q"), os.path.join(base, "p"))
                os.rename(os.path.join(base, "t"), os.path.join(base, "q"))
        times_put_back([os.path.join(wt, "src"), os.path.join(wt, "lib")], swap)

    def only_time(wt):
        os.utime(os.path.join(wt, "src", "a.py"), ns=(1, 1))

    def only_size(wt):
        f = os.path.join(wt, "src", "a.py")

        def grow():
            with open(f, "a") as fh:
                fh.write("more")
        times_put_back([f], grow)

    def field_witnesses():
        declared = getattr(globals().get("Entry"), "_fields", None)
        got: dict = {"declared fields": declared}
        for field, act in (("name", only_name), ("mtime_ns", only_time), ("size", only_size),
                           ("identity", lambda wt: None)):
            if declared != FIELDS:
                got[field] = "no Entry whose fields are exactly the literal"
                continue
            watch = Watch("a", field_world())
            before = refused(observe, watch)
            act(watch.worktree)
            after = refused(observe, watch)
            if isinstance(before, str) or isinstance(after, str):
                got[field] = (before, after)
                continue
            i = FIELDS.index(field) if field in FIELDS else None

            def without(es):
                return sorted(tuple(v for j, v in enumerate(e) if j != i) for e in es)
            # CONTROL: the fixture changed this field and nothing else (equal with it projected out, different
            # with it in). PROPERTY: the fingerprint saw it. The identity row: nothing changed, nothing seen.
            control = without(before) == without(after) and (i is None or sorted(before) != sorted(after))
            got[field] = (control, fingerprint(before) != fingerprint(after))
        return got

    case("activity: every field of an entry, changed ALONE, changes the fingerprint, and nothing changed does not",
         field_witnesses(), {"declared fields": FIELDS, "name": (True, True), "mtime_ns": (True, True),
                             "size": (True, True), "identity": (True, False)})

    def links_observed():
        """R3m2: a looping and a dangling symlink inside the worktree are each observed (by `lstat`, never followed)
        and each an entry. A symlink to a DIRECTORY is not an entry: the walk lists it among directories and does
        not descend, so it is seen only through its parent's time (BOUNDS)."""
        w = World()
        wt, _ = w.wt("a")
        os.makedirs(os.path.join(w.root, "elsewhere"))
        src = os.path.join(wt, "src")
        os.symlink("loop", os.path.join(src, "loop"))
        os.symlink("nowhere", os.path.join(src, "dangling"))
        os.symlink(os.path.join(w.root, "elsewhere"), os.path.join(src, "dirlink"))
        got = refused(observe, Watch("a", wt))
        if isinstance(got, str):
            return got
        names = {getattr(e, "name", None) for e in got}
        return tuple(os.path.join(src, n) in names for n in ("loop", "dangling", "dirlink"))

    case("activity: a looping and a dangling symlink in the worktree are observed without CANNOT RUN and are each "
         "an entry; a symlink to a directory is not", links_observed(), (True, True, False))

    def newest_refusal(make):
        w = World()
        wt, gd = w.wt("a")
        return refused(observe, make(w, wt, gd))

    case("CANNOT RUN: a worktree that does not exist",
         is_refusal(newest_refusal(lambda w, wt, gd: Watch("a", wt + "-gone"))), True)
    case("CANNOT RUN: a git directory with no HEAD",
         is_refusal(newest_refusal(lambda w, wt, gd: (os.remove(os.path.join(gd, "HEAD")), Watch("a", wt))[1])),
         True)
    case("CANNOT RUN: a transcript that does not exist",
         is_refusal(newest_refusal(lambda w, wt, gd: Watch("a", wt, os.path.join(w.root, "none.jsonl")))), True)
    case("CANNOT RUN: a directory the walk cannot list, but one that vanished mid-walk is skipped",
         (is_refusal(refused(_walk_error, PermissionError(13, "denied", "/w/a/x"))),
          refused(_walk_error, FileNotFoundError(2, "gone", "/w/a/x"))), (True, None))

    def git_file_refusal(break_it):
        w = World()
        wt, gd = w.wt("a")
        break_it(gd)
        return is_refusal(refused(observe, Watch("a", wt)))

    def loop_index(gd):
        os.remove(os.path.join(gd, "index"))
        os.symlink("index", os.path.join(gd, "index"))

    def logs_a_file(gd):
        shutil.rmtree(os.path.join(gd, "logs"))
        with open(os.path.join(gd, "logs"), "w") as fh:
            fh.write("x")

    case("CANNOT RUN: an index that is a symlink loop, and a logs that is a FILE (any OSError, not only a missing "
         "file)", (git_file_refusal(loop_index), git_file_refusal(logs_a_file)), (True, True))

    def unreadable_dir(mode):
        """A worktree with a subdirectory of `mode`, read through the REAL walk; the mode is restored after."""
        if os.geteuid() == 0:
            return "CANNOT RUN this case: running as root, where chmod does not deny"
        w = World()
        wt, _ = w.wt("a")
        locked = os.path.join(wt, "locked")
        w.stamp(os.path.join(locked, "f"), w.t0 - 86400)
        os.chmod(locked, mode)
        try:
            return is_refusal(refused(observe, Watch("a", wt)))
        finally:
            os.chmod(locked, 0o755)

    case("CANNOT RUN: a directory the walk cannot LIST (mode 000), through observe() and the real walk",
         unreadable_dir(0o000), True)
    case("CANNOT RUN: a directory that lists but cannot be SEARCHED (mode r--), its child unreadable",
         unreadable_dir(0o444), True)
    w = World()
    wa, _ = w.wt("a")
    os.makedirs(os.path.join(w.root, "tdir"))
    case("CANNOT RUN: a transcript that is a DIRECTORY is not a transcript",
         is_refusal(refused(observe, Watch("a", wa, os.path.join(w.root, "tdir")))), True)

    def fifo_git():
        """A FIFO named `.git` with no writer: opening it to read would block forever. Run in a thread with a 5 s
        bound; on a timeout the case unblocks the reader itself, so a regression fails here and never hangs."""
        import threading
        w = World()
        b = os.path.join(w.root, "fifo")
        os.makedirs(b)
        os.mkfifo(os.path.join(b, ".git"))
        got: list = []
        t = threading.Thread(target=lambda: got.append(refused(gitdir_of, b)), daemon=True)
        t.start()
        t.join(5)
        if t.is_alive():
            fd = os.open(os.path.join(b, ".git"), os.O_WRONLY | os.O_NONBLOCK)
            os.close(fd)
            t.join(5)
            return "BLOCKED: gitdir_of opened a FIFO .git and waited for a writer"
        return is_refusal(got[0])

    case("CANNOT RUN: a .git that is a FIFO is refused without opening it (it would block)", fifo_git(), True)
    w = World()
    bad = os.path.join(w.root, "badutf")
    os.makedirs(bad)
    with open(os.path.join(bad, ".git"), "wb") as fh:
        fh.write(b"gitdir: \xff\xfe\n")
    case("CANNOT RUN: a .git file that is not UTF-8", is_refusal(refused(gitdir_of, bad)), True)

    # --- the watch loop, on the fake clock --------------------------------------------------------------------
    w = World()
    wa, ga = w.wt("a")
    w.stamp(os.path.join(wa, "src", "a.py"))          # written at the arming moment
    rc, minutes, out, err = w.run("10", f"a={wa}")
    case("a builder quiet for 10 minutes wakes the orchestrator at minute 10, exit 1, named QUIET",
         (rc, minutes, "QUIET  a:" in out), (1, 10, True))
    case("every wait between polls is 60 s", set(w.sleeps), {60})
    case("the report says how long and which signals it read",
         ("for 10 min" in out, "no file or git activity" in out, "transcript" in out), (True, True, False))

    w = World()
    wa, ga = w.wt("a")
    case("a worktree already quiet for a day gets a full window from arming", w.run("10", f"a={wa}")[:2], (1, 10))

    w = World()
    wa, ga = w.wt("a")
    w.stamp(os.path.join(wa, "src", "future.json"), w.t0 + 365 * 86400)
    case("a file stamped a YEAR in the future does not keep a builder active: woken at minute 10",
         w.run("10", f"a={wa}")[:2], (1, 10))

    w = World()
    wa, ga = w.wt("a")
    w.on(4, lambda: w.stamp(os.path.join(wa, "src", "b.py")))
    case("a file written at minute 4 restarts the window: woken at minute 14", w.run("10", f"a={wa}")[:2], (1, 14))

    w = World()
    wa, ga = w.wt("a")
    w.on(4, lambda: w.stamp(os.path.join(ga, "index")))
    case("git activity alone (the index, minute 4) restarts the window", w.run("10", f"a={wa}")[:2], (1, 14))

    w = World()
    wm, gm = w.wt("m", linked=False)
    w.on(4, lambda: w.stamp(os.path.join(gm, "logs", "HEAD")))
    case("a main-checkout-shaped worktree (.git directory) is watched the same way",
         w.run("10", f"m={wm}")[:2], (1, 14))

    def with_transcript(given):
        w = World()
        wa, ga = w.wt("a")
        tr = w.stamp(os.path.join(w.root, "a.jsonl"), w.t0 - 86400)
        w.on(4, lambda: w.stamp(tr))
        rc, minutes, out, _ = w.run("10", f"a={wa}:{tr}" if given else f"a={wa}")
        return rc, minutes, "no file, git or transcript activity" in out

    case("a builder that only READS: transcript activity at minute 4 restarts the window when it is given, "
         "and is invisible when it is not", (with_transcript(True), with_transcript(False)),
         ((1, 14, True), (1, 10, False)))

    def two(first_active, second_active):
        w = World()
        wa, _ = w.wt("a")
        wb, _ = w.wt("b")
        if first_active:
            w.every.append(lambda: w.stamp(os.path.join(wa, "src", "a.py")))
        if second_active:
            w.every.append(lambda: w.stamp(os.path.join(wb, "src", "a.py")))
        rc, minutes, out, _ = w.run("10", f"a={wa}", f"b={wb}")
        rearm = [l for l in out.split("\n") if "agent-watchdog.py" in l]
        return (rc, minutes, "QUIET  a:" in out, "QUIET  b:" in out, "active a:" in out, "active b:" in out,
                [(f"a={wa}" in l, f"b={wb}" in l) for l in rearm])

    case("two builders, the first quiet: it is reported, the second is listed active with its re-arm command",
         two(False, True), (1, 10, True, False, False, True, [(False, True)]))
    case("two builders, the SECOND quiet: it is reported, the first is listed active with its re-arm command",
         two(True, False), (1, 10, False, True, True, False, [(True, False)]))
    case("two builders quiet in the same poll are BOTH reported, and there is nothing to re-arm",
         two(False, False), (1, 10, True, True, False, False, []))

    w = World()
    wa, _ = w.wt("a")
    wb, _ = w.wt("b")
    w.every.append(lambda: w.stamp(os.path.join(wb, "src", "a.py")))
    tr = w.stamp(os.path.join(w.root, "b.jsonl"), w.t0 - 86400)
    rc, minutes, out, _ = w.run("10", f"a={wa}", f"b={wb}:{tr}")
    case("the re-arm command keeps the quiet window and the transcript, and the active builder's age is in minutes",
         (f"agent-watchdog.py 10 b={wb}:{tr}" in out, "active b: last activity 0 min ago" in out), (True, True))

    def rearm_round_trip(out):
        """R3m3: the printed re-arm command, split as a shell splits it, gives back the same watches, even for a
        path holding a space and a quote."""
        import shlex
        line = [l for l in out.split("\n") if "agent-watchdog.py" in l]
        if len(line) != 1:
            return f"{len(line)} re-arm lines"
        try:
            argv = shlex.split(line[0].split(": ", 1)[1])
        except ValueError as exc:
            return f"the shell cannot split it: {exc}"
        return argv[:2], refused(parse_args, argv[2:])

    _spaced = Watch("b", "/w/My Worktrees/b'657", "/t/t one.jsonl")
    _dollar = Watch("c", "/w/$HOME and `x`")
    case("the re-arm command is shell-quoted: split as a shell splits it, a path with a space gives the same watch",
         (rearm_round_trip(report(0, 1800, {"a": 1800}, {"b": 60}, {}, [Watch("a", "/tmp/x"), _spaced])),
          rearm_round_trip(report(86400, 600, {"a": 600}, {"b": 60, "c": 120}, {"d": "gone"},
                                  [_dollar, Watch("a", "/tmp/y"), _spaced, Watch("d", "/tmp/d")]))),
         ((["python3", "scripts/agent-watchdog.py"], (1800.0, [_spaced])),
          (["python3", "scripts/agent-watchdog.py"], (600.0, [_dollar, _spaced]))))

    w = World()
    wa, _ = w.wt("a")
    rc, minutes, out, err = w.run("10", f"a={wa}", f"gone={os.path.join(w.root, 'gone')}")
    case("a worktree missing at arming is CANNOT RUN at once: exit 2, no poll, the builder named",
         (rc, minutes, "CANNOT RUN gone:" in out, "NOT WATCHED" in out), (2, 0, True, True))

    w = World()
    wa, _ = w.wt("a")
    wb, _ = w.wt("b")
    w.every.append(lambda: w.stamp(os.path.join(wa, "src", "a.py")))
    w.on(3, lambda: shutil.rmtree(wb))
    rc, minutes, out, err = w.run("10", f"a={wa}", f"b={wb}")
    case("a worktree removed at minute 3 is CANNOT RUN at that poll, and the other is listed active",
         (rc, minutes, "CANNOT RUN b:" in out, "active a:" in out, "QUIET" in out), (2, 3, True, True, False))

    w = World()
    wa, _ = w.wt("a")
    wb, gb = w.wt("b")
    w.on(10, lambda: os.remove(os.path.join(gb, "HEAD")))
    rc, minutes, out, err = w.run("10", f"a={wa}", f"b={wb}")
    case("a quiet builder and an unreadable one in the same poll are BOTH reported, exit 2",
         (rc, minutes, "QUIET  a:" in out, "CANNOT RUN b:" in out), (2, 10, True, True))

    w = World()
    wa, _ = w.wt("a")
    wb, gb = w.wt("b")
    loop_index(gb)
    rc, minutes, out, err = w.run("10", f"a={wa}", f"b={wb}")
    case("a git file that raises a non-missing OSError is CANNOT RUN for THAT builder, and the other is still judged",
         (rc, minutes, "CANNOT RUN b:" in out, "active a:" in out), (2, 0, True, True))

    # --- r2: ANY change is activity, whatever the retained maximum; elapsed time is monotonic ------------------
    def below_a_future_stamp(change):
        """A file stamped a year ahead stays put; `change(w, wa)` then runs at the minutes it schedules. The r1
        design compared only the NEWEST time, so nothing below that stamp was ever seen."""
        w = World()
        wa, _ = w.wt("a")
        w.stamp(os.path.join(wa, "src", "future.json"), w.t0 + 365 * 86400)
        change(w, wa)
        return w.run("10", f"a={wa}")[:2]

    def writes_until_7(w, wa):
        for minute in range(1, 8):
            w.on(minute, lambda: w.stamp(os.path.join(wa, "src", "b.py")))

    case("ordinary writes BELOW a retained future stamp are activity: written each minute to 7, woken at minute 17",
         below_a_future_stamp(writes_until_7), (1, 17))

    def older_at_4(w, wa):
        w.on(4, lambda: w.stamp(os.path.join(wa, "src", "a.py"), w.t0 - 2 * 86400))

    case("a file whose time moves BACKWARDS at minute 4 is activity: woken at minute 14",
         below_a_future_stamp(older_at_4), (1, 14))

    def put_back(d, fn):
        """Run `fn`, then give directory `d` its old times back: the change must be seen in the entry itself."""
        st = os.stat(d)
        fn()
        os.utime(d, ns=(st.st_atime_ns, st.st_mtime_ns))

    def delete_at_4(w, wa):
        src = os.path.join(wa, "src")
        w.stamp(os.path.join(src, "gone.py"), w.t0 - 86400)
        os.utime(src, (w.t0 - 86400,) * 2)
        w.on(4, lambda: put_back(src, lambda: os.remove(os.path.join(src, "gone.py"))))

    case("a DELETION at minute 4 is activity even with its directory's time put back: woken at minute 14",
         below_a_future_stamp(delete_at_4), (1, 14))

    def grow_at_4(w, wa):
        f = os.path.join(wa, "src", "a.py")

        def grow():
            st = os.stat(f)
            with open(f, "a") as fh:
                fh.write("more")
            os.utime(f, ns=(st.st_atime_ns, st.st_mtime_ns))
        w.on(4, grow)

    case("a file that changes SIZE at minute 4 with its time put back is activity: woken at minute 14",
         below_a_future_stamp(grow_at_4), (1, 14))

    import inspect
    case("the DEFAULT clock is time.monotonic (a wall-clock step neither shortens nor extends the window), and the "
         "default sleep is time.sleep",
         (inspect.signature(main).parameters["clock"].default is time.monotonic,
          inspect.signature(main).parameters["sleep"].default is time.sleep), (True, True))

    def wall_step(seconds):
        w = World()
        wa, _ = w.wt("a")
        w.on(1, lambda: setattr(w, "t", w.t + seconds))
        rc, minutes, out, _ = w.run("10", f"a={wa}")
        return rc, minutes, "for 10 min" in out

    case("a wall clock that steps an HOUR forward or back at minute 1 changes nothing: woken at minute 10, "
         "10 min quiet", (wall_step(3600), wall_step(-3600)), ((1, 10, True), (1, 10, True)))
    w = World()
    wa, _ = w.wt("a")
    rc, minutes, out, _ = w.run("10", f"a={wa}")
    case("the report is DATED by the wall clock, not by the elapsed-time clock",
         out.split(" AGENT WATCHDOG")[0], time.strftime("%m-%d %H:%M", time.localtime(w.t0 + 600)))

    def walk_raises():
        """`os.walk` itself raises an OSError for builder b: a failure no rule in observe() anticipated."""
        w = World()
        wa, _ = w.wt("a")
        wb, _ = w.wt("b")
        real = os.walk

        def walk(top, **kw):
            if top == wb:
                raise PermissionError(13, "staged", top)
            return real(top, **kw)
        os.walk = walk
        try:
            rc, minutes, out, _ = w.run("10", f"b={wb}", f"a={wa}")
        finally:
            os.walk = real
        return rc, minutes, "CANNOT RUN b:" in out, "active a:" in out

    case("an OSError that no rule anticipated, raised while observing one builder, is CANNOT RUN for THAT builder "
         "and the one after it is still judged", walk_raises(), (2, 0, True, True))

    w = World()
    wa, _ = w.wt("a")
    wb, _ = w.wt("b")
    with open(os.path.join(wb, ".git"), "wb") as fh:
        fh.write(b"gitdir: bad\x00path\n")
    rc, minutes, out, err = w.run("10", f"b={wb}", f"a={wa}")
    case("a gitdir pointer with an embedded NUL (a ValueError, not an OSError) is CANNOT RUN for THAT builder, and "
         "the one after it is still judged", (rc, minutes, "CANNOT RUN b:" in out, "active a:" in out),
         (2, 0, True, True))

    def fifo_after_check():
        """The race of r2: `.git` was a regular file when a path check looked, and is a FIFO when it is opened.
        Staged by making every PATH check answer "regular file, not a directory"; only the opened descriptor's
        own fstat can then tell. Bounded like the case above."""
        import threading
        w = World()
        b = os.path.join(w.root, "race")
        os.makedirs(b)
        os.mkfifo(os.path.join(b, ".git"))
        real = os.path.isfile, os.path.isdir
        os.path.isfile, os.path.isdir = (lambda p: True), (lambda p: False)
        try:
            got: list = []
            t = threading.Thread(target=lambda: got.append(refused(gitdir_of, b)), daemon=True)
            t.start()
            t.join(5)
            if t.is_alive():
                os.close(os.open(os.path.join(b, ".git"), os.O_WRONLY | os.O_NONBLOCK))
                t.join(5)
                return "BLOCKED: gitdir_of trusted a path check and opened a FIFO .git"
            return is_refusal(got[0])
        finally:
            os.path.isfile, os.path.isdir = real

    case("CANNOT RUN: a .git that became a FIFO AFTER a path check is refused from the descriptor, not blocked on",
         fifo_after_check(), True)

    def fifo_with_a_pointer():
        """A FIFO `.git` that DOES deliver a valid `gitdir:` line (the case holds it open for writing): still
        refused, since what the descriptor is decides, never what it happens to deliver."""
        import threading
        w = World()
        _, ga = w.wt("a")
        b = os.path.join(w.root, "fed")
        os.makedirs(b)
        os.mkfifo(os.path.join(b, ".git"))
        fd = os.open(os.path.join(b, ".git"), os.O_RDWR | os.O_NONBLOCK)
        try:
            os.write(fd, f"gitdir: {ga}\n".encode())
            real = os.path.isfile, os.path.isdir
            os.path.isfile, os.path.isdir = (lambda p: True), (lambda p: False)
            try:
                got: list = []
                t = threading.Thread(target=lambda: got.append(refused(gitdir_of, b)), daemon=True)
                t.start()
                t.join(5)
                if t.is_alive():
                    os.close(fd)        # the last writer gone: the blocked read sees end-of-file and returns
                    fd = None
                    t.join(5)
                    return "BLOCKED: gitdir_of read a FIFO .git to its end"
                return got[0] if got[0] == ga else is_refusal(got[0])
            finally:
                os.path.isfile, os.path.isdir = real
        finally:
            if fd is not None:
                os.close(fd)

    case("CANNOT RUN: a FIFO .git that delivers a valid gitdir line is still refused", fifo_with_a_pointer(), True)

    w = World()
    rc, minutes, out, err = w.run("10")
    case("main: bad arguments are CANNOT RUN on stderr with the usage, exit 2, nothing polled",
         (rc, minutes, out, "CANNOT RUN" in err, "usage:" in err), (2, 0, "", True, True))

    def never(*_a):
        raise RuntimeError("a clock was read or a poll slept")

    with contextlib.redirect_stderr(io.StringIO()):
        try:
            rc = main(["10", "/w/a"], clock=never, sleep=never, wall=never)
        except RuntimeError as exc:
            rc = f"raised: {exc}"
    case("main: bad arguments are refused before either clock is read or anything sleeps", rc, 2)
    rc, minutes, out, err = World().run("4", "a=/w/a")
    case("main: a window under the silent-call bound never starts watching",
         (rc, minutes, "270" in err), (2, 0, True))

    # --- backlog #848: which ledger builders are IN FLIGHT, and --from-ledger -------------------------------------
    # The rule `inflight_builders` is shared with the Stop hook (check-idle-stop.py), so the hook demands a watcher
    # over exactly the set `--from-ledger` watches. Every world is built here; `dirty` and `newest` are fakes.
    NOW848 = 4_000_000_000.0
    Q848 = QUIET_MIN * 60

    def ib(entries, dirty=(), ages=None, gone=(), unread=(), agents=frozenset(), **kw):
        ages = ages or {}

        def d(wt):
            if wt in unread:
                raise CannotRun(f"{wt} unreadable")
            return wt in dirty

        def n(wt):
            return int((NOW848 - ages.get(wt, 7200)) * 1e9)
        return refused(lambda: inflight_builders(entries, NOW848, Q848, lambda wt: wt not in gone, d, n,
                                                 agents=agents, **kw))

    got = refused(lambda: inflight_builders([{"id": "x", "worktree": "/x"}, {"id": "y", "worktree": "/y"}], 1000.0,
                                            60.0, lambda wt: wt == "/x", lambda wt: False, lambda wt: int(990 * 1e9),
                                            clock=lambda: 0.0, deadline=1.0))
    case("#848 inflight_builders called directly: an existing clean worktree changed 10 s ago is in flight; one that "
         "does not exist is not",
         [b[:2] for b in got] if isinstance(got, list) else got, [("x", "/x")])
    E848 = [{"id": "dirty", "worktree": "/w/dirty"}, {"id": "fresh", "worktree": "/w/fresh"},
            {"id": "done", "worktree": "/w/done"}, {"id": "gone", "worktree": "/w/gone"}, {"id": "nowt"}]
    case("⭐ #848 in flight: a worktree with UNCOMMITTED changes, quiet for 2 h, is in flight (the 12-06 builder)",
         [b[0] for b in ib(E848[:1], dirty={"/w/dirty"})], ["dirty"])
    case("⭐ #848 identity: the SAME quiet worktree with NO uncommitted change is not in flight",
         ib(E848[:1]), [])
    case("⭐ #848 in flight: a clean worktree whose newest file changed 5 min ago is in flight; 2 h ago is not",
         [[b[0] for b in ib(E848[1:2], ages={"/w/fresh": a})] for a in (300, 7200)], [["fresh"], []])
    case("#848 the activity window is QUIET_MIN: one second inside it is in flight, exactly at it is not",
         [len(ib(E848[1:2], ages={"/w/fresh": a})) for a in (Q848 - 1, Q848)], [1, 0])
    case("#848 a declared worktree that is GONE is not in flight, even if the fake calls it dirty",
         ib(E848[3:4], dirty={"/w/gone"}, gone={"/w/gone"}), [])
    case("#848 an entry declaring NO worktree is not a builder; a non-dict entry is skipped, never a crash",
         ib([E848[4], "junk", {"worktree": "/w/dirty"}], dirty={"/w/dirty"}), [])
    got = ib([E848[4], {"id": "other"}, {"id": "wt-none", "worktree": ""}], agents=frozenset({"nowt", "wt-none"}))
    case("⭐ #848 r2 M1: a ledger entry with NO worktree whose id names a LIVE agent is NOT WATCHABLE — returned with "
         "an empty worktree and that reason, never skipped; one no live agent names is still not a builder",
         [(b[0], b[1], b[2].startswith("NOT WATCHABLE")) for b in got] if isinstance(got, list) else got,
         [("nowt", "", True), ("wt-none", "", True)])
    got = ib([{"id": "nowt"}], agents=frozenset({"nowt"}), clock=lambda: 10.0, deadline=5.0)
    case("#848 r2 M1: NOT WATCHABLE needs no measurement, so it is named even past the deadline",
         [b[2][:13] for b in got] if isinstance(got, list) else got, ["NOT WATCHABLE"])
    got = ib(E848[2:3], unread={"/w/done"})
    case("⭐ #848 a worktree whose state cannot be READ counts as IN FLIGHT and says NOT READ — never as finished",
         ([b[0] for b in got], "NOT READ" in (got[0][2] if got else "")), (["done"], True))
    got = ib(E848[:3], dirty={"/w/dirty"}, ages={"/w/fresh": 60}, clock=lambda: 10.0, deadline=5.0)
    case("⭐ #848 past the deadline, every remaining builder counts as IN FLIGHT, NOT MEASURED — never dropped",
         ([b[0] for b in got], all("NOT MEASURED" in b[2] for b in got)), (["dirty", "fresh", "done"], True))
    case("#848 each in-flight builder is (id, worktree, why), and the why says which evidence held",
         [(b[0], b[1], b[2].split()[0]) for b in ib(E848[:2], dirty={"/w/dirty"}, ages={"/w/fresh": 60})],
         [("dirty", "/w/dirty", "uncommitted"), ("fresh", "/w/fresh", "a")])

    # git_dirty: the FETCH, over a real repository
    g848 = tempfile.mkdtemp(prefix="wd848-")
    import subprocess as _sp
    _sp.run(["git", "init", "-q", g848], check=True)
    Path848 = os.path.join(g848, "a.txt")
    with open(Path848, "w") as fh:
        fh.write("a\n")
    _sp.run(["git", "-C", g848, "add", "a.txt"], check=True)
    _sp.run(["git", "-C", g848, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "a"],
            check=True)
    clean = refused(git_dirty, g848)
    with open(os.path.join(g848, "new.txt"), "w") as fh:
        fh.write("n\n")
    untracked = refused(git_dirty, g848)
    os.remove(os.path.join(g848, "new.txt"))
    with open(Path848, "w") as fh:
        fh.write("changed\n")
    modified = refused(git_dirty, g848)
    notgit = tempfile.mkdtemp(prefix="wd848-notgit-")
    case("⭐ #848 git_dirty: a clean checkout is False; an untracked file and a modified file are each True",
         [clean, untracked, modified], [False, True, True])
    case("#848 git_dirty: a directory that is not a git checkout is CANNOT RUN, never 'clean'",
         is_refusal(refused(git_dirty, notgit)), True)

    # ledger_builders: the FETCH end to end — a real main checkout, its real ledger, session-state's own reader
    m848 = tempfile.mkdtemp(prefix="wd848-main-")
    _sp.run(["git", "init", "-q", m848], check=True)
    os.makedirs(os.path.join(m848, ".claude"))
    led848 = os.path.join(m848, ".claude", "inflight.jsonl")
    with open(led848, "w") as fh:
        fh.write(json.dumps({"id": "b-dirty", "worktree": g848}) + "\n" +
                 json.dumps({"id": "b-gone", "worktree": os.path.join(m848, "no-such")}) + "\n" +
                 json.dumps({"id": "b-none", "what": "no worktree"}) + "\n")
    got = refused(ledger_builders, m848, time.time())
    case("⭐ #848 ledger_builders reads the MAIN checkout's real ledger: the dirty worktree is in flight, the gone "
         "one and the one with no worktree are not, and nothing is a problem",
         (got[0] and [b[0] for b in got[0]], got[2]) if isinstance(got, tuple) else got, (["b-dirty"], None))
    got = refused(lambda: ledger_builders(m848, time.time(), agents=frozenset({"b-none"})))
    case("⭐ #848 r2 M1 through ledger_builders: the live agents' names reach inflight_builders — the worktree-less "
         "entry a live agent bears is NOT WATCHABLE",
         [(b[0], b[2][:13]) for b in got[0]] if isinstance(got, tuple) else got,
         [("b-dirty", "uncommitted c"), ("b-none", "NOT WATCHABLE")])
    rel848 = os.path.join(m848, "wt", "rel")
    _sp.run(["git", "init", "-q", rel848], check=True)
    with open(os.path.join(rel848, "e.py"), "w") as fh:
        fh.write("e\n")
    with open(led848, "a") as fh:
        fh.write(json.dumps({"id": "b-rel", "worktree": os.path.join("wt", "rel")}) + "\n")
    got = refused(ledger_builders, m848, time.time())
    case("#848 a RELATIVE declared worktree is read against the main checkout, not the current directory",
         [b[:2] for b in got[0]] if isinstance(got, tuple) else got,
         [("b-dirty", g848), ("b-rel", os.path.join(os.path.realpath(m848), "wt", "rel"))])
    got = refused(lambda: ledger_builders(m848, time.time() + 10 * 86400))
    case("#848 r1 M2 through ledger_builders: read ten days later, the same dirty builders are abandoned — `now` is "
         "the wall clock each worktree's age is measured against",
         [b[0] for b in got[0]] if isinstance(got, tuple) else got, [])
    nogit848 = tempfile.mkdtemp(prefix="wd848-nogit-")
    got = refused(lambda: ledger_builders(nogit848, time.time()))
    case("#848 ledger_builders from a root git cannot name a main checkout of returns a PROBLEM, never builders",
         (got[0], bool(got[2]) and "main checkout" in got[2]) if isinstance(got, tuple) else got, ([], True))
    with open(led848, "a") as fh:
        fh.write("{not json\n")
    got = refused(ledger_builders, m848, time.time())
    case("⭐ #848 a ledger line that cannot be read is a PROBLEM, returned beside the builders, never dropped",
         (isinstance(got, tuple) and [b[0] for b in got[0]], isinstance(got, tuple) and "unreadable" in (got[2] or "")),
         (["b-dirty", "b-rel"], True))

    # main --from-ledger: the watches come from the ledger; nothing found or an unread ledger is CANNOT RUN
    w = World()
    wa, _ = w.wt("wa")
    w.on(5, lambda: w.stamp(os.path.join(wa, "src", "a.py")))
    rc848 = []
    out_err = io.StringIO()
    with contextlib.redirect_stdout(out_err), contextlib.redirect_stderr(out_err):
        rc848.append(main(["10", "--from-ledger"], clock=w.clock, sleep=w.sleep, wall=lambda: w.t,
                          ledger=lambda: ([("build-x", wa, "uncommitted changes")], w.root, None), beats=w.beats))
    case("⭐ #848 main --from-ledger watches the ledger's in-flight builders BY ID, and reports the quiet one",
         (rc848[0], "build-x" in out_err.getvalue(), len(w.sleeps)), (1, True, 15))
    for label, fn, want in (
            ("no in-flight builder", lambda: ([], "/m", None), "no in-flight builder"),
            ("an unread ledger", lambda: ([("b", wa, "x")], "/m", "line 3 is not JSON"), "line 3 is not JSON")):
        err848 = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err848):
            try:
                rc = main(["30", "--from-ledger"], clock=never, sleep=never, wall=lambda: NOW848, ledger=fn)
            except RuntimeError as exc:   # a mutant that runs on reaches `never`: the case fails, not the suite
                rc = f"raised {exc}"
        case(f"⭐ #848 main --from-ledger with {label} is CANNOT RUN (exit 2) naming why, before anything sleeps",
             (rc, "CANNOT RUN" in err848.getvalue(), want in err848.getvalue()), (2, True, True))

    def read_back(text):
        """(what the by-name command in `text` asks for, read by the script's own parser, or whether the text says that
        there is none; the names it calls NOT WATCHED)."""
        lines = [l for l in text.split("\n") if "python3 scripts/agent-watchdog.py" in l]
        if len(lines) > 1:
            return f"{len(lines)} commands"
        return (refused(parse_args, shlex.split(lines[0].split("python3 scripts/agent-watchdog.py", 1)[1])) if lines
                else "none is left" if "No builder is left for a by-name command." in text else "nothing said",
                sorted(re.findall(r"^  NOT WATCHED (.*?) \(", text, re.M)
                       + re.findall(r"^  CANNOT RUN (.*?): .*NOT WATCHED", text, re.M)))

    def told(argv, ledger):
        """`read_back` of what is printed for a ledger that cannot be read whole; the exit itself when it is not 2."""
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            try:
                rc = main(argv, clock=never, sleep=never, wall=lambda: NOW848, ledger=ledger)
            except RuntimeError as exc:
                rc = f"raised {exc}"
        return read_back(err.getvalue()) if rc == 2 else rc

    case("⭐ backlog #1133: a real ledger with one unreadable line, read with --from-ledger, ends with the command that "
         "watches the readable builders by name",
         told(["30", "--from-ledger"], lambda: ledger_builders(m848, time.time())),
         ((1800.0, [Watch("b-dirty", g848), Watch("b-rel", os.path.join(os.path.realpath(m848), "wt", "rel"))]), []))
    spaced = w.wt("w b")[0]
    talk = w.stamp(os.path.join(w.root, "pair-a.jsonl"))
    case("⭐ backlog #1133: that command keeps the window and each given pair as given, and names what it leaves out: a "
         "builder that cannot be observed, one with no worktree, a ledger entry with a given pair's name and another worktree",
         told(["10", f"pair-a={wa}:{talk}", "--from-ledger"],
              lambda: ([("gone", os.path.join(wa, "no-such"), "x"), ("blind", "", "NOT WATCHABLE"), ("pair-a", wa, "x"),
                        ("pair-a", spaced, "x"), ("build-b", spaced, "x")], "/m", "line 3 is not JSON")),
         ((600.0, [Watch("pair-a", wa, talk), Watch("build-b", spaced)]), ["blind", "gone", "pair-a"]))
    colon, junk_git = w.wt("w:tree")[0], w.wt("junk")[0]
    shutil.rmtree(os.path.join(junk_git, ".git"), ignore_errors=True)
    with open(os.path.join(junk_git, ".git"), "w") as fh:
        fh.write("junk\n")
    odd = [Watch("build-c", colon), Watch("a=b", spaced), Watch("junk", junk_git)]
    fault = lambda ws: told(["30", "--from-ledger"], lambda: ([(x.name, x.worktree, "x") for x in ws], "/m", "line 4 is not JSON"))
    case("⭐ backlog #1133: a worktree path with a colon, an id with `=` and a builder that cannot be observed are each NOT "
         "WATCHED beside a command that holds the good builder; with no good one the text says that none is left",
         ([fault([x, Watch("good", wa)]) for x in odd], fault(odd), fault([])),
         ([((1800.0, [Watch("good", wa)]), [x.name]) for x in odd], ("none is left", ["a=b", "build-c", "junk"]),
          ("nothing said", [])))
    ended = lambda active, broken, ws: read_back(report(0, 600, {"q": 600}, active, broken, [Watch("q", "/w/q"), *ws]))
    case("⭐ backlog #1133: the report of a watchdog that ends keeps the same rule for the builders still active",
         ([ended({x.name: 60, "good": 60}, {}, [x, Watch("good", wa)]) for x in odd[:2]],
          ended({"good": 60}, {"junk": "gone"}, [odd[2], Watch("good", wa)]),
          ended({x.name: 60 for x in odd[:2]}, {}, odd[:2]), ended({}, {}, [])),
         ([((600.0, [Watch("good", wa)]), [x.name]) for x in odd[:2]], ((600.0, [Watch("good", wa)]), ["junk"]),
          ("none is left", ["a=b", "build-c"]), ("nothing said", [])))
    tight = 4.5000001 * 60
    case("⭐ backlog #1133: a window just above the smallest one allowed is printed whole, never rounded down to one that "
         "is refused: on a ledger fault, and in the report of a watchdog that ends",
         [told(["4.5000001", "--from-ledger"], lambda: ([("good", wa, "x")], "/m", "line 5 is not JSON")),
          read_back(report(0, tight, {"q": tight}, {"good": 60}, {}, [Watch("q", "/w/q"), Watch("good", wa)]))],
         [((tight, [Watch("good", wa)]), [])] * 2)
    case("#848 without --from-ledger the ledger is never read: a pair alone still needs no ledger",
         refused(parse_args, ["30", "a=/w/a"]), (1800.0, [Watch("a", "/w/a", None)]))
    err848 = io.StringIO()
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err848):
        try:
            rc = main(["30", f"build-x={wa}", "--from-ledger"], clock=never, sleep=never, wall=lambda: NOW848,
                      ledger=lambda: ([("build-x", wa, "x")], "/m", None))
        except RuntimeError as exc:   # a mutant that runs on reaches `never`: the case fails, not the suite
            rc = f"raised {exc}"
    case("#848 --from-ledger with explicit pairs too: a ledger id that repeats a given name is CANNOT RUN",
         (rc, "twice" in err848.getvalue()), (2, True))

    from pathlib import Path
    # --- backlog #848 r1 M2: a dirty worktree untouched for STALE_DIRTY_S is abandoned, not in flight -------------
    case("⭐ #848 r1 M2: a DIRTY worktree whose newest change is 10 days old is NOT in flight (it blocked every first "
         "stop for ever); one second inside STALE_DIRTY_S still is; exactly at it is not",
         [len(ib(E848[:1], dirty={"/w/dirty"}, ages={"/w/dirty": a}))
          for a in (10 * 86400, STALE_DIRTY_S - 1, STALE_DIRTY_S)], [0, 1, 0])

    # --- backlog #848 r1 H4: ONE deadline through the whole ledger pass ------------------------------------------
    ss848 = _sibling("session-state")
    calls848: list = []

    def rec_run(cmd, cwd, timeout=ss848.TIMEOUT):
        calls848.append(timeout)
        return ss848._run(cmd, cwd, timeout)

    got = refused(lambda: ledger_builders(m848, time.time(), deadline=5.0, clock=lambda: 10.0, run=rec_run))
    case("⭐ #848 r1 H4: a ledger pass whose deadline has ALREADY passed asks git nothing, and says the budget was "
         "spent (a problem — so the hook blocks, never allows)",
         (calls848, isinstance(got, tuple) and got[0], isinstance(got, tuple) and "time budget" in (got[2] or "")),
         ([], [], True))
    calls848.clear()
    t848 = [0.0]

    def jump_run(cmd, cwd, timeout=ss848.TIMEOUT):
        calls848.append(timeout)
        r = ss848._run(cmd, cwd, timeout)
        t848[0] = 100.0           # discovery took the whole budget
        return r

    got = refused(lambda: ledger_builders(m848, time.time(), deadline=LEDGER_BUDGET_S, clock=lambda: t848[0],
                                          run=jump_run))
    case("⭐ #848 r1 H4: discovery is given only the time LEFT (never session-state's 21 s), and a budget it spends "
         "leaves every builder NOT MEASURED — counted in flight, not dropped, not walked",
         (bool(calls848) and max(calls848) <= LEDGER_BUDGET_S - ss848.DRAIN,
          isinstance(got, tuple) and [(b[0], b[2].split()[0]) for b in got[0]]),
         (True, [("b-dirty", "NOT"), ("b-gone", "NOT"), ("b-rel", "NOT")]))
    seen_t: list = []
    real_git_dirty = git_dirty
    try:
        globals()["git_dirty"] = lambda wt, timeout_s=GIT_STATUS_TIMEOUT_S: seen_t.append(timeout_s) or True
        refused(lambda: ledger_builders(m848, time.time(), deadline=1001.5, clock=lambda: 1000.0))
    finally:
        globals()["git_dirty"] = real_git_dirty
    case("#848 r1 H4: each `git status` is given at most the time left before the deadline",
         bool(seen_t) and max(seen_t) <= 1.5 < GIT_STATUS_TIMEOUT_S, True)
    case("⭐ #848 r1 H4: a walk checks the deadline INSIDE the walk: a walk begun past it is CANNOT RUN, never a "
         "number (newest_change_ns too)",
         [is_refusal(refused(observe, Watch("g", g848), 5.0, lambda: 10.0)),
          is_refusal(refused(newest_change_ns, g848, 5.0, lambda: 10.0)),
          is_refusal(refused(newest_change_ns, g848, 50.0, lambda: 10.0))], [True, True, False])

    # --- backlog #848 r1: the HEARTBEAT, written by main, read by the Stop hook through fresh_watches --------------
    hb = tempfile.mkdtemp(prefix="wd848-beats-")
    me = os.getpid()
    path = refused(write_beat, hb, me, 1800.0, [Watch("b", g848), Watch("c", g848 + "/")], 5000.0)
    body = json.loads(Path(path).read_text()) if isinstance(path, str) and os.path.exists(path) else path
    case("⭐ #848 write_beat writes <pid>.json atomically (no temp left) with pid, quiet_min, updated_at and the "
         "REALPATHS watched, once each",
         (body, sorted(os.listdir(hb))),
         ({"pid": me, "quiet_min": 30.0, "updated_at": 5000.0, "watches": [os.path.realpath(g848)]},
          [f"{me}.json"]))
    def yes(_d, _p):
        """A `held` that says every heartbeat's lock IS held: the unit cases below test the FILE rules; the lock
        rule has its own cases (K1-K11: a descriptor of this process, a real child, `main`)."""
        return True

    case("⭐ #848 fresh_watches: a fresh heartbeat of a watchdog pid covers its realpaths; at exactly BEAT_FRESH_S it "
         "still does; one second past it, or as far in the FUTURE, it does not",
         [refused(fresh_watches, hb, t, None, time.monotonic, yes)
          for t in (5000.0, 5000.0 + BEAT_FRESH_S, 5000.0 + BEAT_FRESH_S + 1, 5000.0 - BEAT_FRESH_S - 1)],
         [{os.path.realpath(g848)}, {os.path.realpath(g848)}, set(), set()])
    case("⭐ #848 r2 H1: a heartbeat stamped in the FUTURE covers only within BEAT_SKEW_S (the hook's `now` is read "
         "before its ledger pass, so a beat rewritten during that pass is up to LEDGER_BUDGET_S ahead): 120 s ahead "
         "and BEAT_SKEW_S + 1 ahead cover nothing; BEAT_SKEW_S ahead covers",
         [refused(fresh_watches, hb, 5000.0 - ahead, None, time.monotonic, yes)
          for ahead in (120.0, BEAT_SKEW_S + 1, BEAT_SKEW_S)],
         [set(), set(), {os.path.realpath(g848)}])
    case("#848 r2 H1: BEAT_SKEW_S is more than the ledger pass's whole budget and far less than BEAT_FRESH_S",
         LEDGER_BUDGET_S < BEAT_SKEW_S < BEAT_FRESH_S / 10, True)
    case("⭐ #848 fresh_watches: a heartbeat whose <pid>.lock `held` says is NOT held covers nothing",
         refused(fresh_watches, hb, 5000.0, None, time.monotonic, lambda _d, _p: False), set())

    # --- backlog #848 Phase 6: the LOCK — a watchdog holds <pid>.lock for its life; the hook probes it SHARED ------
    import errno
    import fcntl
    import threading
    k1 = tempfile.mkdtemp(prefix="wd848-k1-")
    fd = refused(hold_beat, k1, 4301)
    k1_got = [refused(beat_held, k1, 4301)]
    if isinstance(fd, int):
        os.close(fd)
    k1_got += [refused(beat_held, k1, 4301), refused(beat_held, k1, 4399)]
    case("⭐ #848 p6 beat_held: a lock HELD by hold_beat on another descriptor of this process is held; once that "
         "descriptor closes it is not; a missing lock file is not",
         (k1_got, os.path.exists(os.path.join(k1, "4399.lock"))), ([True, False, False], False))
    k2 = tempfile.mkdtemp(prefix="wd848-k2-")
    Path(k2, "4302.lock").write_text("")
    reader = os.open(os.path.join(k2, "4302.lock"), os.O_RDONLY)
    try:
        fcntl.flock(reader, fcntl.LOCK_SH | fcntl.LOCK_NB)
        k2_got = refused(beat_held, k2, 4302)
    finally:
        os.close(reader)
    case("⭐ #848 p6 beat_held: a lock another reader holds SHARED is not held — the probe is LOCK_SH, so two Stop "
         "hooks at once never vouch for each other", k2_got, False)
    k3 = tempfile.mkdtemp(prefix="wd848-k3-")
    k3_real = tempfile.mkdtemp(prefix="wd848-k3real-")
    k3_fds = []
    try:
        k3_fds.append(hold_beat(k3_real, 4303))
        os.symlink(os.path.join(k3_real, "4303.lock"), os.path.join(k3, "4303.lock"))
        os.makedirs(os.path.join(k3, "4304.lock"))
        k3_fds.append(os.open(os.path.join(k3, "4304.lock"), os.O_RDONLY))
        fcntl.flock(k3_fds[-1], fcntl.LOCK_EX | fcntl.LOCK_NB)
        os.mkfifo(os.path.join(k3, "4305.lock"))
        k3_got: list = []
        t = threading.Thread(target=lambda: k3_got.append([refused(beat_held, k3, p) for p in (4303, 4304, 4305)]),
                             daemon=True)
        t.start()
        t.join(3.0)
        k3_blocked = t.is_alive()
        if k3_blocked:   # free a probe stuck in open(): a writer arrives and leaves
            os.close(os.open(os.path.join(k3, "4305.lock"), os.O_WRONLY))
            t.join(3.0)
    finally:
        for f in k3_fds:
            os.close(f)
    case("⭐ #848 p6 beat_held: a SYMLINK to a held lock file, a DIRECTORY named <pid>.lock on which a lock is held, "
         "and a FIFO so named are not held, and none blocks",
         (k3_blocked, k3_got[0] if k3_got else None), (False, [False, False, False]))
    k4 = tempfile.mkdtemp(prefix="wd848-k4-")
    os.close(hold_beat(k4, 4306))

    def enolck(_fd, _op):
        raise OSError(errno.ENOLCK, os.strerror(errno.ENOLCK))

    case("#848 p6 beat_held: a probe whose flock fails with anything but EWOULDBLOCK (ENOLCK) is not held",
         beat_held(k4, 4306, flock=enolck), False)
    k5 = tempfile.mkdtemp(prefix="wd848-k5-")
    holder = _sp.Popen([sys.executable, "-c",
                        "import fcntl, os, sys, time\n"
                        "fd = os.open(os.path.join(sys.argv[1], f'{os.getpid()}.lock'), os.O_RDWR | os.O_CREAT, 0o600)\n"
                        "fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)\n"
                        "print('ready', flush=True)\n"
                        "time.sleep(120)\n", k5],
                       stdin=_sp.DEVNULL, stdout=_sp.PIPE, stderr=_sp.DEVNULL, text=True)
    try:
        ready = holder.stdout.readline().strip()
        Path(k5, f"{holder.pid}.json").write_text(json.dumps({"pid": holder.pid, "quiet_min": 30,
                                                              "updated_at": 5000.0, "watches": ["/w/k5"]}))
        alive = refused(fresh_watches, k5, 5000.0)
        holder.kill()
        holder.wait()
        killed = refused(fresh_watches, k5, 5000.0)
    finally:
        if holder.poll() is None:
            holder.kill()
            holder.wait()
        holder.stdout.close()
    case("⭐ #848 p6 probe: a REAL child process holding <pid>.lock covers; killed with SIGKILL it covers nothing at "
         "once, its fresh <pid>.json still on disk",
         (ready, alive, killed, os.path.exists(os.path.join(k5, f"{holder.pid}.json"))),
         ("ready", {"/w/k5"}, set(), True))
    k6 = tempfile.mkdtemp(prefix="wd848-k6-")
    Path(k6, "4362.lock").write_text("")
    k6_fds = []
    try:
        k6_fds = [hold_beat(k6, 4364), hold_beat(k6, 4365)]   # first: hold_beat removes a <pid>.json (R4-1)
        for p in (4361, 4362, 4363, 4365):
            Path(k6, f"{p}.json").write_text(json.dumps({"pid": p, "quiet_min": 30, "updated_at": 5000.0,
                                                         "watches": [f"/w/{p}"]}))
        k6_got = refused(fresh_watches, k6, 5000.0)
    finally:
        for f in k6_fds:
            os.close(f)
    case("⭐ #848 p6 fresh_watches: with the DEFAULT probe a fresh heartbeat covers only while its own <pid>.lock is "
         "held — no lock file, an unheld lock file, and a lock held under ANOTHER pid's name cover nothing",
         k6_got, {"/w/4365"})
    k7 = tempfile.mkdtemp(prefix="wd848-k7-")
    for p in (4371, 4372):
        Path(k7, f"{p}.json").write_text(json.dumps({"pid": p, "quiet_min": 30, "updated_at": 5000.0,
                                                     "watches": [f"/w/{p}"]}))
    k7_ticks = iter([0.0])
    k7_opened: list = []
    g_ = globals()
    real_rb = g_["_read_beat"]
    g_["_read_beat"] = lambda d, n: (k7_opened.append(n), real_rb(d, n))[1]
    try:
        k7_got = refused(lambda: fresh_watches(k7, 5000.0, 5.0, lambda: next(k7_ticks, 10.0), yes))
    finally:
        g_["_read_beat"] = real_rb
    case("⭐ #848 p6 fresh_watches: a deadline that passes after the FIRST of two fresh held heartbeats is CANNOT RUN "
         "(backlog #1128: never the empty set, which says nobody watches), and the second is never opened",
         (is_refusal(k7_got), k7_opened), (True, ["4371.json"]))
    k11 = tempfile.mkdtemp(prefix="wd848-k11-")
    fd = hold_beat(k11, 4311)
    inheritable = os.get_inheritable(fd)
    kid = _sp.Popen(["sleep", "60"], stdin=_sp.DEVNULL, stdout=_sp.DEVNULL, stderr=_sp.DEVNULL, close_fds=False)
    try:
        os.close(fd)
        after = refused(beat_held, k11, 4311)
    finally:
        kid.kill()
        kid.wait()
    case("#848 p6 hold_beat: the lock descriptor is not inheritable, so a child the watchdog starts cannot keep the "
         "lock after it dies", (inheritable, after), (False, False))

    # r2 H2: every heartbeat read is bounded — regular files only, opened non-blocking, the scan capped, one deadline
    fifo = tempfile.mkdtemp(prefix="wd848-fifo-")
    os.mkfifo(os.path.join(fifo, "4243.json"))
    real = os.path.join(tempfile.mkdtemp(prefix="wd848-real-"), "4244.json")
    Path(real).write_text(json.dumps({"pid": 4244, "quiet_min": 30, "updated_at": 5000.0, "watches": ["/w/link"]}))
    os.symlink(real, os.path.join(fifo, "4244.json"))
    os.makedirs(os.path.join(fifo, "4245.json"))
    import threading
    got_fifo: list = []
    t = threading.Thread(target=lambda: got_fifo.append(refused(fresh_watches, fifo, 5000.0, None, time.monotonic,
                                                               yes)), daemon=True)
    t0 = time.monotonic()
    t.start()
    t.join(3.0)
    blocked = t.is_alive()
    if blocked:   # free the reader the old code left in open(): a writer arrives, closes, the read sees EOF
        os.close(os.open(os.path.join(fifo, "4243.json"), os.O_WRONLY))
        t.join(3.0)
    case("⭐ #848 r2 H2 probe: a FIFO named <pid>.json does not hold the read (it returns within 3 s), and it, a "
         "SYMLINK to a valid heartbeat and a DIRECTORY so named cover nothing",
         (blocked, got_fifo[0] if got_fifo else None, time.monotonic() - t0 < 3.0), (False, set(), True))
    # _read_beat on its own: each layer must hold without the scan's filter in front of it
    got_rb: list = []
    t = threading.Thread(target=lambda: got_rb.append(_read_beat(fifo, "4243.json")), daemon=True)
    t0 = time.monotonic()
    t.start()
    t.join(3.0)
    blocked = t.is_alive()
    if blocked:
        os.close(os.open(os.path.join(fifo, "4243.json"), os.O_WRONLY))
        t.join(3.0)
    case("⭐ #848 r2 H2: _read_beat opens a FIFO NON-BLOCKING — called directly (no scan filter in front), a FIFO "
         "with no writer returns None within 3 s",
         (blocked, got_rb[0] if got_rb else "unset", time.monotonic() - t0 < 3.0), (False, None, True))
    fifo2 = tempfile.mkdtemp(prefix="wd848-fifo2-")
    fpath = os.path.join(fifo2, "4247.json")
    os.mkfifo(fpath)
    hold = os.open(fpath, os.O_RDONLY | os.O_NONBLOCK)
    try:
        wfd = os.open(fpath, os.O_WRONLY)
        os.write(wfd, json.dumps({"pid": 4247, "quiet_min": 30, "updated_at": 5000.0,
                                  "watches": ["/w/fifo"]}).encode())
        os.close(wfd)
        got_rb2: list = []
        t = threading.Thread(target=lambda: got_rb2.append(_read_beat(fifo2, "4247.json")), daemon=True)
        t.start()
        t.join(3.0)
        if t.is_alive():   # a blocking open waits for a writer: give it one, so the suite reports instead of hanging
            os.close(os.open(fpath, os.O_WRONLY | os.O_NONBLOCK))
            t.join(3.0)
        case("⭐ #848 r2 H2: _read_beat reads only a REGULAR file — a FIFO already holding a valid heartbeat, its "
             "writer gone (so a read would end at EOF, not block), is still not a heartbeat",
             got_rb2, [None])
    finally:
        os.close(hold)
    Path(fifo, "4248.json").write_text(json.dumps({"pid": 4248, "quiet_min": 30, "updated_at": 5000.0,
                                                   "watches": ["/w/reg"]}))
    opened: list = []
    g_ = globals()
    real_rb = g_["_read_beat"]
    g_["_read_beat"] = lambda d, n: (opened.append(n), real_rb(d, n))[1]
    try:
        scanned = refused(fresh_watches, fifo, 5000.0, None, time.monotonic, yes)
    finally:
        g_["_read_beat"] = real_rb
    case("⭐ #848 r2 H2: the SCAN admits only regular files — beside a FIFO, a symlink and a directory named "
         "<pid>.json, only the regular heartbeat is ever opened, and it covers",
         (opened, scanned), (["4248.json"], {"/w/reg"}))
    big = tempfile.mkdtemp(prefix="wd848-big-")
    Path(big, "4246.json").write_text(json.dumps({"pid": 4246, "quiet_min": 30, "updated_at": 5000.0,
                                                  "watches": ["/w/big"]}) + " " * BEAT_MAX_BYTES)
    case("#848 r2 H2: a heartbeat larger than BEAT_MAX_BYTES covers nothing — even one whose first BEAT_MAX_BYTES "
         "are valid JSON (trailing spaces)",
         refused(fresh_watches, big, 5000.0, None, time.monotonic, yes), set())
    many = tempfile.mkdtemp(prefix="wd848-many-")
    for k in range(BEAT_MAX_FILES + 60):
        Path(many, f"junk{k}").write_text("x")
    pulled = {"n": 0}
    real_scandir = os.scandir

    class _Counted:
        def __init__(self, it):
            self.it = it

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.it.close()

        def __iter__(self):
            for e in self.it:
                pulled["n"] += 1
                yield e

    os.scandir = lambda d: _Counted(real_scandir(d))
    try:
        refused(fresh_watches, many, 5000.0, None, time.monotonic, yes)
    finally:
        os.scandir = real_scandir
    case("⭐ #848 r2 H2: the heartbeat directory is SCANNED (os.scandir) and the scan stops at BEAT_MAX_FILES "
         "entries — it never lists a huge directory whole to sort it",
         0 < pulled["n"] <= BEAT_MAX_FILES, True)
    asked_after: list = []
    case("⭐ #848 r2 H2: a heartbeat read begun past its deadline is CANNOT RUN and probes no lock",
         (is_refusal(refused(lambda: fresh_watches(hb, 5000.0, 5.0, lambda: 10.0,
                                                   held=lambda _d, p: asked_after.append(p) or True))),
          asked_after), (True, []))
    flat = os.path.join(tempfile.mkdtemp(prefix="wd848-flat-"), "w")
    os.makedirs(os.path.join(flat, "one"))
    for k in range(40):
        Path(flat, "one", f"f{k}").write_text("x")
    _sp.run(["git", "init", "-q", flat], check=True)
    ticks = {"n": 0}

    def tick():
        ticks["n"] += 1
        return float(ticks["n"])

    case("⭐ #848 r2 H2: the walk checks the deadline INSIDE one large directory: 40 files in one directory, a "
         "deadline 8 clock reads away → CANNOT RUN (between directories alone it would finish)",
         is_refusal(refused(observe, Watch("flat", flat), 8.0, tick)), True)

    def beat_cover(now=5000.0, **over):
        d = tempfile.mkdtemp(prefix="wd848-b-")
        Path(d, f"{me}.json").write_text(json.dumps({"pid": me, "quiet_min": 30, "updated_at": 5000.0,
                                                    "watches": ["/w/x"], **over}))
        return fresh_watches(d, now, held=yes)

    case("#848 fresh_watches: freshness is measured against the `now` it is given — the same beat stamped 5000 "
         "covers at now = 5000 + BEAT_FRESH_S and not one second later",
         [beat_cover(now=5000.0 + BEAT_FRESH_S), beat_cover(now=5000.0 + BEAT_FRESH_S + 1)], [{"/w/x"}, set()])
    case("⭐ #848 r1 M1: a heartbeat of a watchdog whose window is longer than QUIET_MIN (the 1440-minute probe) "
         "covers nothing; QUIET_MIN itself does",
         [beat_cover(quiet_min=1440), beat_cover(quiet_min=QUIET_MIN), beat_cover(quiet_min=QUIET_MIN + 0.5)],
         [set(), {"/w/x"}, set()])
    case("#848 fresh_watches: a malformed heartbeat covers nothing — a LIVE pid not matching its file name, a string "
         "pid, no watches list, a 0 or NaN window, a non-number stamp",
         [beat_cover(pid=os.getppid()), beat_cover(pid=str(me)), beat_cover(watches="/w/x"), beat_cover(quiet_min=0),
          beat_cover(quiet_min=float("nan")), beat_cover(updated_at="now")], [set()] * 6)
    junk = tempfile.mkdtemp(prefix="wd848-j-")
    Path(junk, f"{me}.json").write_text("{not json")
    Path(junk, "notes.json").write_text(json.dumps({"pid": me, "quiet_min": 30, "updated_at": 5000.0,
                                                    "watches": ["/w/x"]}))
    case("#848 fresh_watches: a non-JSON heartbeat and a file not named <pid>.json cover nothing; a missing "
         "directory is no cover, never an error",
         (fresh_watches(junk, 5000.0), fresh_watches(os.path.join(junk, "none"), 5000.0)), (set(), set()))

    def unlistable(exc):
        def scandir(_d):
            raise exc
        os.scandir = scandir
        try:
            return refused(fresh_watches, junk, 5000.0)
        finally:
            os.scandir = real_scandir
    case("⭐ backlog #1128 fresh_watches: a heartbeat directory that is there and cannot be listed is CANNOT RUN with "
         "its reason, whatever the error; one that is gone is no cover",
         [(is_refusal(v), w in str(v)) for v, w in ((unlistable(PermissionError(13, "Permission denied")), "denied"),
                                                  (unlistable(OSError(5, "Input/output error")), "Input/output"))]
         + [unlistable(FileNotFoundError(2, "gone"))], [(True, True), (True, True), set()])

    # K8-K10: main holds <pid>.lock — seen through a spy on write_beat, which main calls by its global name
    real_wb = globals()["write_beat"]

    def spy_writes(w, log):
        def spy(directory, pid, *a):
            log.append((len(w.sleeps), beat_held(directory, pid),
                        sorted(os.listdir(directory)) if os.path.isdir(directory) else None))
            return real_wb(directory, pid, *a)
        return spy

    w = World()
    wa, _ = w.wt("wa")
    w.on(5, lambda: w.stamp(os.path.join(wa, "src", "a.py")))
    k8_log: list = []
    globals()["write_beat"] = spy_writes(w, k8_log)
    try:
        rc, minutes, out, err = w.run("10", f"build-x={wa}")
    finally:
        globals()["write_beat"] = real_wb
    case("⭐ #848 p6 main: the watchdog holds <pid>.lock before it writes <pid>.json, still holds it at the next poll, "
         "and removes both files when it exits",
         (rc, len(k8_log) > 1, all(h for _m, h, _f in k8_log), k8_log[0][2] if k8_log else None,
          sorted(os.listdir(w.beats)) if os.path.isdir(w.beats) else None),
         (1, True, True, ["4242.lock"], []))
    w = World()
    wa, _ = w.wt("wa")
    w.on(2, lambda: os.remove(os.path.join(w.beats, "4242.lock")))
    k9_log: list = []
    globals()["write_beat"] = spy_writes(w, k9_log)
    try:
        rc, minutes, out, err = w.run("10", f"build-x={wa}")
    finally:
        globals()["write_beat"] = real_wb
    case("⭐ #848 p6 main: a lock file deleted between two polls is created and held again at the next poll",
         (rc, [m for m, h, _f in k9_log if not h], len(k9_log) > 3), (1, [], True))
    w = World()
    wa, _ = w.wt("wa")
    os.makedirs(w.beats)
    blocker = os.open(os.path.join(w.beats, "4242.lock"), os.O_RDWR | os.O_CREAT, 0o600)
    fcntl.flock(blocker, fcntl.LOCK_SH | fcntl.LOCK_NB)
    freed = []

    def free():
        if not freed:
            freed.append(True)
            os.close(blocker)

    w.on(3, free)
    k10_log: list = []
    globals()["write_beat"] = spy_writes(w, k10_log)
    try:
        rc, minutes, out, err = w.run("10", f"build-x={wa}")
    finally:
        globals()["write_beat"] = real_wb
        free()
    case("#848 p6 main: a lock that cannot be taken writes NO heartbeat, is said ONCE on stderr, and is taken at the "
         "next poll once it is free",
         (rc, k10_log[0][0] if k10_log else None, all(h for _m, h, _f in k10_log), err.count("heartbeat NOT WRITTEN")),
         (1, 3, True, 1))

    # R4-1: a REUSED pid. A dead predecessor under the same pid left a FRESH <pid>.json naming its own worktree and an
    # unheld <pid>.lock; a new watchdog takes that lock. Its held lock must never be paired with the old `watches`.
    def reused_pid_world():
        w = World()
        wa, _ = w.wt("wa")
        os.makedirs(w.beats)
        Path(w.beats, "4242.json").write_text(json.dumps({"pid": 4242, "quiet_min": 30, "updated_at": w.t,
                                                         "watches": ["/w/dead-predecessor"]}))
        Path(w.beats, "4242.lock").write_text("")
        return w, wa

    w, wa = reused_pid_world()
    r41_seen: list = []

    def write_fails(directory, pid, *_a):
        r41_seen.append(fresh_watches(directory, w.t))
        raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))

    globals()["write_beat"] = write_fails
    try:
        rc, minutes, out, err = w.run("10", f"build-x={wa}")
    finally:
        globals()["write_beat"] = real_wb
    case("⭐ #848 R4-1 reused pid: a dead predecessor's fresh <pid>.json is never paired with the new watchdog's held "
         "lock — its heartbeat write failing at every poll, the old worktree is covered at no poll",
         (rc, len(r41_seen) > 1, [s for s in r41_seen if s], err.count("heartbeat NOT WRITTEN")), (1, True, [], 1))
    w, wa = reused_pid_world()
    r41_window: list = []

    def write_late(directory, pid, *a):
        r41_window.append(fresh_watches(directory, w.t))
        return real_wb(directory, pid, *a)

    globals()["write_beat"] = write_late
    try:
        rc, minutes, out, err = w.run("10", f"build-x={wa}")
    finally:
        globals()["write_beat"] = real_wb
    case("⭐ #848 R4-1 reused pid: in the window after the lock is taken and before the first heartbeat is written, "
         "a dead predecessor's fresh <pid>.json covers nothing",
         (rc, r41_window[:1]), (1, [set()]))
    k12_name = ("#848 R4-1 hold_beat: a stale <pid>.json that cannot be removed (EACCES) raises and leaves the lock "
                "untaken")
    if os.geteuid() == 0:   # R5-L2: chmod cannot deny root, so the unlink would succeed for an ambient reason
        skip(k12_name, "running as root, where chmod 0o500 does not deny the unlink")
    else:
        k12 = tempfile.mkdtemp(prefix="wd848-k12-")
        Path(k12, "4312.json").write_text(json.dumps({"pid": 4312, "quiet_min": 30, "updated_at": 5000.0,
                                                      "watches": ["/w/k12"]}))
        Path(k12, "4312.lock").write_text("")
        os.chmod(k12, 0o500)   # the stale heartbeat cannot be unlinked; the existing lock file can still be opened
        try:
            k12_raised = refused(hold_beat, k12, 4312)
            if isinstance(k12_raised, int):
                os.close(k12_raised)
                k12_raised = "took the lock"
            k12_held = refused(beat_held, k12, 4312)
        finally:
            os.chmod(k12, 0o700)
        case(k12_name,
             (str(k12_raised).startswith("raised PermissionError"), k12_held,
              os.path.exists(os.path.join(k12, "4312.json"))), (True, False, True))
    # R5-BLOCKER1: the READER's two pieces of evidence, read at different moments. A dead predecessor under pid 4313
    # left a fresh <pid>.json naming its own worktree and an unheld <pid>.lock; a new watchdog under the reused pid runs
    # the REAL hold_beat (removes the json, takes the lock) in the instant BETWEEN the reader's two reads — injected
    # through fresh_watches' `between` seam, not a sleep. Whichever order the reader reads in, it must credit nothing.
    k13 = tempfile.mkdtemp(prefix="wd848-k13-")
    Path(k13, "4313.json").write_text(json.dumps({"pid": 4313, "quiet_min": 30, "updated_at": 5000.0,
                                                  "watches": ["/w/dead-predecessor"]}))
    Path(k13, "4313.lock").write_text("")
    k13_fds: list = []

    def k13_new_watchdog(directory, pid):
        if not k13_fds:
            k13_fds.append(hold_beat(directory, pid))

    try:
        k13_got = fresh_watches(k13, 5000.0, between=k13_new_watchdog)
        k13_after = (len(k13_fds), os.path.exists(os.path.join(k13, "4313.json")), beat_held(k13, 4313))
    finally:
        for fd in k13_fds:
            os.close(fd)
    case("⭐ #848 R5 reused pid: a new watchdog that takes the lock BETWEEN the reader's two reads never has a dead "
         "predecessor's heartbeat credited to it",
         (k13_got, k13_after), (set(), (1, False, True)))
    k14 = tempfile.mkdtemp(prefix="wd848-k14-")
    Path(k14, "\u00b2.json").write_text(json.dumps({"pid": 2, "quiet_min": 30, "updated_at": 5000.0,
                                                     "watches": ["/w/k14"]}))
    case("#848 R5 fresh_watches: a heartbeat named by a non-ASCII digit (str.isdigit but not int) is no heartbeat, "
         "never a crash of the Stop hook's read",
         refused(fresh_watches, k14, 5000.0), set())
    w = World()
    wa, _ = w.wt("wa")
    beats_seen: list = []
    w.every.append(lambda: beats_seen.append(json.loads(Path(w.beats, "4242.json").read_text())))
    rc, minutes, out, err = w.run("10", f"build-x={wa}")
    case("#848 the heartbeat is REWRITTEN every poll: its updated_at is the wall clock of each poll, its window "
         "the watchdog's own",
         (len({b["updated_at"] for b in beats_seen}) == len(beats_seen) > 1, beats_seen[0]["quiet_min"]),
         (True, 10.0))

    # r1 H2: --from-ledger re-reads the ledger EVERY poll: a builder declared after arming is watched and named
    w = World()
    wa, _ = w.wt("wa")
    wb, _ = w.wt("wb")
    for m in range(1, 30, 1):
        w.on(m, (lambda: w.stamp(os.path.join(wa, "src", "a.py"))))
    answers = {"n": 0}

    def growing():
        answers["n"] += 1
        late = [("late-b", wb, "uncommitted changes")] if answers["n"] > 3 else []
        return [("early-a", wa, "uncommitted changes")] + late, w.root, None

    w.kw = {"ledger": growing}
    named848: list = []
    w.every.append(lambda: named848.append(json.loads(Path(w.beats, "4242.json").read_text())["watches"]))
    rc, minutes, out, err = w.run("10", "--from-ledger")
    case("⭐ #848 r1 H2 probe: a builder declared AFTER the watchdog armed is watched from the next poll — named in "
         "the heartbeat, and reported when it goes quiet",
         (rc, os.path.realpath(wb) in (named848[-1] if named848 else []), "late-b" in out, answers["n"] > 3),
         (1, True, True, True))
    # r2 M2: --from-ledger follows a CHANGED worktree for an id it already watches, and stops watching the old one
    w = World()
    wa, _ = w.wt("wa")
    wb, _ = w.wt("wb")
    answers = {"n": 0}

    def moves():
        answers["n"] += 1
        return [("build-m", wa if answers["n"] <= 2 else wb, "uncommitted changes")], w.root, None

    w.kw = {"ledger": moves}
    for m in range(1, 30):
        w.on(m, (lambda: w.stamp(os.path.join(wa, "src", "a.py"))))
    moved: list = []
    w.every.append(lambda: moved.append(json.loads(Path(w.beats, "4242.json").read_text())["watches"]))
    rc, minutes, out, err = w.run("10", "--from-ledger")
    case("⭐ #848 r2 M2 probe: a ledger entry whose worktree CHANGES after arming is watched at its NEW path from the "
         "next poll — the heartbeat names only the new realpath, and the quiet new path is reported (the old one, "
         "kept busy, is no longer watched)",
         (rc, moved[-1] if moved else None, wb in out, wa in out), (1, [os.path.realpath(wb)], True, False))
    w = World()
    wa, _ = w.wt("wa")
    answers = {"n": 0}

    def breaks():
        answers["n"] += 1
        return [("early-a", wa, "x")], w.root, ("line 2 is not JSON" if answers["n"] > 2 else None)

    w.kw = {"ledger": breaks}
    w.every.append(lambda: w.stamp(os.path.join(wa, "src", "a.py")))
    rc, minutes, out, err = w.run("10", "--from-ledger")
    case("⭐ #848 r1 H2: a ledger that becomes unreadable MID-RUN ends the watch CANNOT RUN (exit 2), saying a "
         "builder declared since may be NOT WATCHED",
         (rc, minutes, "line 2 is not JSON" in out, "NOT WATCHED" in out), (2, 2, True, True))
    w = World()
    wa, _ = w.wt("wa")
    Path(w.root, "afile").write_text("x")
    w.beats = os.path.join(w.root, "afile", "beats")
    rc, minutes, out, err = w.run("10", f"build-x={wa}")
    case("#848 a heartbeat that cannot be written is said ONCE on stderr; the watchdog still watches and reports",
         (rc, err.count("heartbeat NOT WRITTEN")), (1, 1))

    # --- backlog #865: crashed watchdogs' pairs are SWEPT, so they cannot hide a live heartbeat from the scan --------
    crash_src = ("import fcntl, json, os, sys, time\n"
                 "d, base, n, at = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])\n"
                 "keep = []\n"
                 "for p in range(base, base + n):\n"
                 "    fd = os.open(os.path.join(d, f'{p}.lock'), os.O_RDWR | os.O_CREAT, 0o600)\n"
                 "    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)\n"
                 "    keep.append(fd)\n"
                 "    with open(os.path.join(d, f'{p}.json'), 'w') as fh:\n"
                 "        json.dump({'pid': p, 'quiet_min': 30, 'updated_at': at, 'watches': ['/w/dead']}, fh)\n"
                 "print('ready', flush=True)\n"
                 "time.sleep(120)\n")

    def crash_watchdogs(d, base, n, at, per=75):
        """`n` leftover pairs in `d`, each written by a REAL child holding its `<pid>.lock`, every child then killed
        with SIGKILL. -> how many children said ready. `per` pairs a child (macOS's soft limit is 256 descriptors)."""
        os.makedirs(d, exist_ok=True)
        kids = [_sp.Popen([sys.executable, "-c", crash_src, d, str(b), str(min(per, base + n - b)), repr(at)],
                          stdin=_sp.DEVNULL, stdout=_sp.PIPE, stderr=_sp.DEVNULL, text=True)
                for b in range(base, base + n, per)]
        try:
            said = sum(k.stdout.readline().strip() == "ready" for k in kids)
        finally:
            for k in kids:
                k.kill()
                k.wait()
                k.stdout.close()
        return said

    def last_order(own):
        """The Stop hook's WORST directory order: os.scandir yields `own`'s entries after every other one."""
        real = os.scandir

        class _Last:
            def __init__(self, d):
                self.es = sorted(real(d), key=lambda e: e.name.startswith(f"{own}."))
                self.it = iter(self.es)

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def close(self):
                pass

            def __iter__(self):
                return self

            def __next__(self):   # Python 3.12's os.walk calls next() on the scandir result (PR #724 CI shard 1)
                return next(self.it)
        return real, _Last

    w = World()
    wa, _ = w.wt("wa")
    s865_ready = crash_watchdogs(w.beats, 500000, 300, w.t0 - 600)   # crashed ten minutes before this one starts
    s865_seen: list = []

    def s865_stop():
        real, last = last_order(4242)
        os.scandir = last
        try:
            s865_seen.append(refused(fresh_watches, w.beats, w.t))
        finally:
            os.scandir = real
    w.on(1, s865_stop)
    rc, minutes, out, err = w.run("10", f"build-x={wa}")
    case("⭐ #865 FAILS-IF: after 300 crashed watchdogs' pairs are left (4 SIGKILLed children holding 75 synthetic-pid "
         "pairs each, both files of every pair left), a LIVE watchdog's fresh heartbeat "
         "still lets a stop through — even when the directory lists its entries LAST — and the leftovers are gone",
         (s865_ready, rc, s865_seen, len(os.listdir(w.beats))), (4, 1, [{os.path.realpath(wa)}], 0))

    old_at = 4_000_000_000.0 - 3600   # an hour stale: only the LOCK can keep these files
    s2 = tempfile.mkdtemp(prefix="wd865-live-")
    live = _sp.Popen([sys.executable, "-c",
                      "import fcntl, os, sys, time\n"
                      "fd = os.open(os.path.join(sys.argv[1], f'{os.getpid()}.lock'), os.O_RDWR | os.O_CREAT, 0o600)\n"
                      "fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)\n"
                      "print('ready', flush=True)\n"
                      "time.sleep(120)\n", s2],
                     stdin=_sp.DEVNULL, stdout=_sp.PIPE, stderr=_sp.DEVNULL, text=True)
    try:
        s2_ready = live.stdout.readline().strip()
        Path(s2, f"{live.pid}.json").write_text(json.dumps({"pid": live.pid, "quiet_min": 30, "updated_at": old_at,
                                                            "watches": ["/w/live"]}))
        s2_alive = (refused(sweep_beats, s2, 1, 4_000_000_000.0), sorted(os.listdir(s2)))
        live.kill()
        live.wait()
        s2_dead = (refused(sweep_beats, s2, 1, 4_000_000_000.0), sorted(os.listdir(s2)))
    finally:
        if live.poll() is None:
            live.kill()
            live.wait()
        live.stdout.close()
    case("⭐ #865 sweep: a LIVE watchdog's <pid>.lock and <pid>.json are never removed, however stale its heartbeat; "
         "killed with SIGKILL, the same pair is (the control)",
         (s2_ready, s2_alive, s2_dead),
         ("ready", (0, sorted([f"{live.pid}.json", f"{live.pid}.lock"])), (1, [])))

    def pair(d, p, at=old_at, lock=True, beat=True):
        if lock:
            Path(d, f"{p}.lock").write_text("")
        if beat:
            Path(d, f"{p}.json").write_text(json.dumps({"pid": p, "quiet_min": 30, "updated_at": at,
                                                       "watches": [f"/w/{p}"]}))

    s3 = tempfile.mkdtemp(prefix="wd865-race-")
    pair(s3, 6001)
    s3_fds: list = []

    def s3_takes(d, p):
        s3_fds.append(os.open(os.path.join(d, f"{p}.lock"), os.O_RDWR))
        fcntl.flock(s3_fds[-1], fcntl.LOCK_EX | fcntl.LOCK_NB)

    try:
        s3_got = (refused(sweep_beats, s3, 1, 4_000_000_000.0, fcntl.flock, s3_takes), sorted(os.listdir(s3)))
    finally:
        for fd in s3_fds:
            os.close(fd)
    case("⭐ #865 sweep race: a lock TAKEN by another holder after the sweeper opened it and before it locks leaves "
         "both files", s3_got, (0, ["6001.json", "6001.lock"]))
    s4 = tempfile.mkdtemp(prefix="wd865-swap-")
    pair(s4, 6002)
    s4_fds: list = []

    def s4_new_watchdog(d, p):
        """The dead holder's lock was unlinked and a NEW watchdog under the reused pid made its own and wrote."""
        os.unlink(os.path.join(d, f"{p}.lock"))
        s4_fds.append(hold_beat(d, p))
        pair(d, p, lock=False)

    try:
        s4_got = (refused(sweep_beats, s4, 1, 4_000_000_000.0, fcntl.flock, s4_new_watchdog), sorted(os.listdir(s4)),
                  beat_held(s4, 6002))
    finally:
        for fd in s4_fds:
            os.close(fd)
    case("⭐ #865 sweep race: the sweeper TAKES the lock on an inode whose path a new watchdog under the reused pid has "
         "since replaced — the new watchdog's lock and heartbeat are left",
         s4_got, (0, ["6002.json", "6002.lock"], True))
    now865 = 4_000_000_000.0
    s5 = tempfile.mkdtemp(prefix="wd865-age-")
    pair(s5, 6010, at=now865 - BEAT_FRESH_S)                              # young: a hook could still accept it
    pair(s5, 6011, at=now865 + BEAT_SKEW_S)                               # young, ahead
    pair(s5, 6012, at=now865 - BEAT_FRESH_S - BEAT_SWEEP_MARGIN_S - 1)    # stale past the margin
    pair(s5, 6013, at=now865 + BEAT_SKEW_S + BEAT_SWEEP_MARGIN_S + 1)     # far in the future
    pair(s5, 6014, beat=False)                                            # a lock alone
    Path(s5, "6014.json.junk").write_text("")
    pair(s5, 6015, lock=False)                                            # a heartbeat alone
    pair(s5, 6016)                                                        # this sweeper's OWN pid
    Path(s5, ".6012.json.tmp").write_text("{")
    s5_n = refused(sweep_beats, s5, 6016, now865)
    case("⭐ #865 sweep: a dead pair whose heartbeat a hook could still accept is LEFT (the sweeper's own lock would read "
         "as held); stale or far-future ones, a lone lock and a dead temp file go; a lone heartbeat and the sweeper's "
         "own pid stay",
         (s5_n, sorted(os.listdir(s5))),
         (3, sorted(["6010.json", "6010.lock", "6011.json", "6011.lock", "6014.json.junk", "6015.json", "6016.json",
                     "6016.lock"])))
    s6 = tempfile.mkdtemp(prefix="wd865-link-")
    s6_real = tempfile.mkdtemp(prefix="wd865-linkreal-")
    pair(s6_real, 6020)
    os.symlink(os.path.join(s6_real, "6020.lock"), os.path.join(s6, "6020.lock"))
    pair(s6, 6020, lock=False)
    case("#865 sweep: a <pid>.lock that is a SYMLINK is never followed — it and its target are left",
         (refused(sweep_beats, s6, 1, now865), sorted(os.listdir(s6)), sorted(os.listdir(s6_real))),
         (0, ["6020.json", "6020.lock"], ["6020.json", "6020.lock"]))
    s7 = tempfile.mkdtemp(prefix="wd865-many-")
    for k in range(BEAT_SWEEP_MAX + 40):
        Path(s7, f"{700000 + k}.lock").write_text("")   # a lone lock no watchdog holds: each examined one is removed
    s7_flocks = {"n": 0}

    def s7_flock(fd, op):
        s7_flocks["n"] += 1
        fcntl.flock(fd, op)

    s7_n = refused(sweep_beats, s7, 1, now865, s7_flock)
    case("#865 sweep: one sweep EXAMINES at most BEAT_SWEEP_MAX directory entries (its cost bound) — of "
         "BEAT_SWEEP_MAX + 40 lone dead locks it locks and removes exactly BEAT_SWEEP_MAX, and 40 are left",
         (s7_n, s7_flocks["n"], len(os.listdir(s7))), (BEAT_SWEEP_MAX, BEAT_SWEEP_MAX, 40))
    case("#865 sweep: a heartbeat directory that does not exist sweeps nothing and raises nothing",
         refused(sweep_beats, os.path.join(s7, "missing"), 1, now865), 0)

    # --- #865 r1 B1: a YOUNG dead pair is never locked, so no Stop-hook read during a sweep counts it ------------
    b1 = tempfile.mkdtemp(prefix="wd865-young-")
    b1_ready = crash_watchdogs(b1, 6100, 1, time.time())   # a REAL child, SIGKILLed: its heartbeat is still fresh
    pair(b1, 6101)                                          # a dead pair far outside the window: this one IS locked
    b1_reads: list = []

    def b1_flock(fd, op):
        """The sweeper's flock, then the Stop hook's read in the instant the sweeper holds that lock."""
        fcntl.flock(fd, op)
        b1_reads.append(refused(fresh_watches, b1, time.time()))

    b1_before = refused(fresh_watches, b1, time.time())
    b1_n = refused(sweep_beats, b1, 1, time.time(), b1_flock)
    case("⭐ #865 r1 B1: while a sweep runs, a Stop-hook read never counts a just-crashed (YOUNG) watchdog's pair — the "
         "sweeper never locks it (a stale dead pair beside it is locked, read as nothing, and removed)",
         (b1_ready, b1_before, b1_n, b1_reads, sorted(os.listdir(b1))),
         (1, set(), 1, [set()], ["6100.json", "6100.lock"]))
    rk = tempfile.mkdtemp(prefix="wd865-recheck-")
    pair(rk, 6110)                                          # stale at the unlocked pre-read

    def rk_rewrites(d, p):
        """After the pre-read and before the lock, a watchdog under that pid wrote a fresh beat (and died)."""
        pair(d, p, at=now865, lock=False)

    case("#865 r1 B1: a heartbeat rewritten YOUNG after the unlocked pre-read is re-checked under the lock — the pair "
         "is left", (refused(sweep_beats, rk, 1, now865, fcntl.flock, rk_rewrites), sorted(os.listdir(rk))),
         (0, ["6110.json", "6110.lock"]))

    # --- #865 r2 M1: the sweep starts at a RANDOM offset each poll, so churn ahead of a pair cannot starve it -------
    import random as _random

    def churn_world(d, target):
        """BEAT_SWEEP_MAX + 100 retained files listed FIRST (`last_order`) and one crashed pair listed last."""
        for k in range(BEAT_SWEEP_MAX + 100):
            Path(d, f"keep{k}").write_text("x")
        pair(d, target)

    def churn_polls(d, target, rng, polls=8):
        """Sweep up to `polls` times; BETWEEN polls, 2 * BEAT_SWEEP_MAX new files are CREATED ahead of the pair and
        the BEAT_SWEEP_MAX oldest churn files REMOVED (net +BEAT_SWEEP_MAX: the pair's place in the listing moves
        back as fast as any cursor advances). -> the poll at which the pair was gone, or None."""
        real_sd, last_sd = last_order(target)
        made: list = []
        os.scandir = last_sd
        try:
            for poll in range(1, polls + 1):
                refused(sweep_beats, d, 1, now865, fcntl.flock, None, rng)
                if not os.path.lexists(os.path.join(d, f"{target}.lock")):
                    return poll
                for k in range(2 * BEAT_SWEEP_MAX):
                    made.append(Path(d, f"churn{poll}-{k}"))
                    made[-1].write_text("x")
                for old in made[:BEAT_SWEEP_MAX]:
                    old.unlink()
                del made[:BEAT_SWEEP_MAX]
        finally:
            os.scandir = real_sd
        return None

    class _Counted(_random.Random):
        """backlog #874 L4: a seeded rng that counts its draws, so the case can show the sweep drew from IT — the
        seed is what makes the case deterministic, and an unseeded draw would pass only with high probability."""
        draws = 0

        def randrange(self, *a, **k):
            self.draws += 1
            return super().randrange(*a, **k)

    m1 = tempfile.mkdtemp(prefix="wd865-churn-")
    churn_world(m1, 6120)
    m1_rng = _Counted(865)
    m1_poll = churn_polls(m1, 6120, m1_rng)
    case("⭐ #865 r2 M1: entries CREATED and REMOVED ahead of a crashed pair between polls (net +BEAT_SWEEP_MAX each "
         "time, more than BEAT_SWEEP_MAX retained files listed first) do not starve it — with a seeded start the pair "
         "is removed within 8 polls (each poll examines it with probability >= BEAT_SWEEP_MAX / entries), and every "
         "poll's start was drawn from that seeded rng (backlog #874 L4: one draw per poll)",
         (m1_poll is not None, m1_rng.draws == m1_poll), (True, True))
    w = World()
    wa, _ = w.wt("wa")
    os.makedirs(w.beats)
    for k in range(BEAT_SWEEP_MAX + 100):
        Path(w.beats, f"keep{k}").write_text("x")
    pair(w.beats, 6130)
    w.kw = {"sweep_rng": _random.Random(865)}
    real_sd, last_sd = last_order(6130)
    os.scandir = last_sd
    try:
        rc, minutes, out, err = w.run("10", f"build-x={wa}")
    finally:
        os.scandir = real_sd
    case("⭐ #865 r1 M1: a WATCHDOG's sweeps reach past retained entries listed first — a crashed pair listed last is "
         "removed during its run",
         (rc, os.path.lexists(os.path.join(w.beats, "6130.lock")), os.path.lexists(os.path.join(w.beats, "6130.json"))),
         (1, False, False))

    # --- #865 r2 L1: ONE stamp conversion (`_finite`) for the hook and the sweeper ----------------------------------
    huge = "1" + "0" * 400                                     # 401 digits: an int no float can hold
    l1 = tempfile.mkdtemp(prefix="wd865-huge-")
    Path(l1, "6140.json").write_text('{"pid": 6140, "quiet_min": 30, "updated_at": ' + huge + ', "watches": ["/w/a"]}')
    Path(l1, "6141.json").write_text('{"pid": 6141, "quiet_min": ' + huge + ', "updated_at": 4000000000.0, '
                                     '"watches": ["/w/b"]}')
    case("#865 r2 L1: the Stop hook's read raises nothing on a 401-digit updated_at or quiet_min — neither covers",
         refused(fresh_watches, l1, now865, None, time.monotonic, yes), set())
    l1b = tempfile.mkdtemp(prefix="wd865-huge128-")
    for p in range(6200, 6328):
        Path(l1b, f"{p}.lock").write_text("")
        Path(l1b, f"{p}.json").write_text('{"pid": ' + str(p) + ', "quiet_min": 30, "updated_at": ' + huge +
                                          ', "watches": ["/w/h"]}')
    case("⭐ #865 r2 L1: 128 dead pairs whose updated_at has 401 digits are SWEPT (a stamp no reader accepts is not "
         "young) — nothing raises, nothing is left",
         (refused(sweep_beats, l1b, 1, now865), os.listdir(l1b)), (128, []))
    case("#865 r2 L1: `_finite` converts a finite int or float, and nothing else — a string, a 401-digit int, NaN, "
         "an infinity, None and a bool (backlog #874 L2) are all None",
         refused(lambda: [_finite(x) for x in (5, 2.5, "5", int(huge), float("nan"), float("inf"), None, True,
                                               False)]),
         [5.0, 2.5, None, None, None, None, None, None, None])
    l2 = tempfile.mkdtemp(prefix="wd874-bool-")
    Path(l2, "6150.json").write_text('{"pid": 6150, "quiet_min": true, "updated_at": 4000000000.0, '
                                     '"watches": ["/w/bool"]}')
    Path(l2, "6151.json").write_text('{"pid": 6151, "quiet_min": 1, "updated_at": 4000000000.0, '
                                     '"watches": ["/w/int"]}')
    case("backlog #874 L2: a heartbeat whose quiet_min is the JSON boolean `true` covers NOTHING (master read it as "
         "1 minute and credited it, as it refuses a boolean pid); the same beat with quiet_min 1 covers",
         refused(fresh_watches, l2, now865, None, time.monotonic, yes), {"/w/int"})

    # --- #865 r2 H1: a held lock on a DEAD pid is the sweeper's — the hook requires the pid alive -------------------
    globals()["_pid_alive"] = real_pid_alive     # from here on, the REAL liveness probe
    reaped = _sp.Popen([sys.executable, "-c", "pass"], stdin=_sp.DEVNULL)
    reaped.wait()
    case("#865 r2 H1: `_pid_alive` — this process is alive; a child that exited and was reaped is not; pid 0, -1 "
         "(process GROUPS to `kill`) and a pid too large for the call are not",
         [_pid_alive(p) for p in (os.getpid(), reaped.pid, 0, -1, 10 ** 30)], [True, False, False, False, False])
    real_kill = os.kill

    def kill_raises(exc):
        def k(_pid, _sig):
            raise exc
        return k

    l3: list = []
    try:
        for exc in (PermissionError(1, "Operation not permitted"), ProcessLookupError(3, "No such process")):
            os.kill = kill_raises(exc)
            l3.append(_pid_alive(424242))
    finally:
        os.kill = real_kill
    case("backlog #874 L3: `_pid_alive` reads EPERM from kill(pid, 0) (another user's process) as ALIVE and ESRCH as "
         "dead — staged through a stand-in `os.kill`, since whether a real pid answers EPERM depends on the host",
         l3, [True, False])
    h1_src = ("import fcntl, json, os, sys, time\n"
              "d, stale = sys.argv[1], float(sys.argv[2])\n"
              "p = os.getpid()\n"
              "fd = os.open(os.path.join(d, f'{p}.lock'), os.O_RDWR | os.O_CREAT, 0o600)\n"
              "fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)\n"
              "def beat(at):\n"
              "    with open(os.path.join(d, f'{p}.json'), 'w') as fh:\n"
              "        json.dump({'pid': p, 'quiet_min': 30, 'updated_at': at, 'watches': ['/w/h1']}, fh)\n"
              "beat(stale)\n"
              "print('ready', flush=True)\n"
              "sys.stdin.readline()\n"
              "beat(time.time())\n"
              "print('wrote', flush=True)\n"
              "time.sleep(120)\n")
    h1 = tempfile.mkdtemp(prefix="wd865-h1-")
    h1_kid = _sp.Popen([sys.executable, "-c", h1_src, h1, repr(time.time() - 3600)], stdin=_sp.PIPE,
                       stdout=_sp.PIPE, stderr=_sp.DEVNULL, text=True)
    h1_log: list = []

    def h1_dies(_d, _p):
        """After the sweeper's unlocked pre-read (stale) and before its lock: the watchdog writes a FRESH beat and is
        SIGKILLed (and reaped), as in Codex's reproduction."""
        h1_kid.stdin.write("go\n")
        h1_kid.stdin.flush()
        h1_log.append(h1_kid.stdout.readline().strip())
        h1_kid.kill()
        h1_kid.wait()

    def h1_flock(fd, op):
        """The sweeper's flock, then the Stop hook's read in the instant the sweeper holds that lock."""
        fcntl.flock(fd, op)
        h1_log.append(refused(fresh_watches, h1, time.time()))

    try:
        h1_log.append(h1_kid.stdout.readline().strip())
        h1_n = refused(sweep_beats, h1, 1, time.time(), h1_flock, h1_dies)
    finally:
        if h1_kid.poll() is None:
            h1_kid.kill()
            h1_kid.wait()
        for f in (h1_kid.stdin, h1_kid.stdout):
            f.close()
    case("⭐ #865 r2 H1 FAILS-IF: a watchdog that writes a FRESH heartbeat and dies after the sweeper's pre-read and "
         "before its lock is NOT credited by a Stop-hook read made while the sweeper holds that lock (the probe reads "
         "the sweeper's lock as held; the dead pid refuses it) — and the young pair is left",
         (h1_log, h1_n, sorted(os.listdir(h1))),
         (["ready", "wrote", set()], 0, [f"{h1_kid.pid}.json", f"{h1_kid.pid}.lock"]))
    h1_live = tempfile.mkdtemp(prefix="wd865-h1live-")
    h1_fd = hold_beat(h1_live, os.getpid())
    try:
        write_beat(h1_live, os.getpid(), 1800.0, [Watch("x", h1_live)], time.time())
        h1_live_got = refused(fresh_watches, h1_live, time.time())
        h1_asked: list = []

        def h1_says_alive(p):
            h1_asked.append(p)
            return True
        h1_dead_got = fresh_watches(h1_live, time.time(), pid_alive=lambda _p: False)
        h1_spy_got = fresh_watches(h1_live, time.time(), pid_alive=h1_says_alive)
    finally:
        os.close(h1_fd)
    case("#865 r2 H1: the control — a LIVE pid holding its own lock with a fresh heartbeat still covers under the "
         "real liveness probe", h1_live_got, {os.path.realpath(h1_live)})
    case("#865 r2 H1: `fresh_watches(pid_alive=…)` is the probe used — the same held, fresh heartbeat covers nothing "
         "when the given probe says dead, and covers when it says alive, asked once with the file's pid",
         (h1_dead_got, h1_spy_got, h1_asked), (set(), {os.path.realpath(h1_live)}, [os.getpid()]))

    # --- 12-08 landing: `write_beat` at values of its own (the watchdog's beat above passes one set) ---------------
    wb_root = tempfile.mkdtemp(prefix="wd865-wb-")
    wb_b, wb_a = os.path.join(wb_root, "b"), os.path.join(wb_root, "a")
    os.makedirs(wb_a)
    os.makedirs(wb_b)
    os.symlink(wb_a, os.path.join(wb_root, "a-link"))
    wb_dir = os.path.join(wb_root, "not", "yet")
    wb_path = write_beat(wb_dir, 5151, 600.0, [Watch("b", wb_b), Watch("a", os.path.join(wb_root, "a-link")),
                                                Watch("a2", wb_a)], 1234.5)
    with open(wb_path, encoding="utf-8") as fh:
        wb_doc = json.load(fh)
    case("`write_beat` writes `<directory>/<pid>.json` (making the directory) holding that pid, quiet_s in minutes, "
         "wall_now, and the watches' realpaths sorted and de-duplicated; no temp file is left",
         (wb_path, wb_doc, sorted(os.listdir(wb_dir))),
         (os.path.join(wb_dir, "5151.json"),
          {"pid": 5151, "quiet_min": 10.0, "updated_at": 1234.5,
           "watches": sorted({os.path.realpath(wb_a), os.path.realpath(wb_b)})}, ["5151.json"]))

    # --- 12-08 landing: `main(sweep_rng=…)` is the rng every poll's sweep draws its start from ------------------
    w = World()
    wr, _ = w.wt("wr")
    rng_draws: list = []

    class SpyRng:
        def randrange(self, n):
            rng_draws.append(n)
            return 0
    rng_out, rng_err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(rng_out), contextlib.redirect_stderr(rng_err):
        rng_rc = main(["10", f"build-x={wr}"], clock=w.clock, sleep=w.sleep, wall=lambda: w.t, beats=w.beats,
                      pid=4242, sweep_rng=SpyRng())
    case("#865 r2 M1: `main(sweep_rng=…)` reaches the sweep — every poll after the first (the first finds no "
         "heartbeat directory) draws its start from the GIVEN rng, over that poll's 2 entries (own lock + beat)",
         (rng_rc, rng_draws), (1, [2] * (len(w.sleeps))))

    if skipped:
        print(f"\n⚠ {skipped} case(s) SKIPPED — NOT RUN (the [SKIP] lines above); not counted as passed")
    print(f"\n{ok}/{ok + fail} self-test cases passed")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(_self_test() if "--self-test" in sys.argv else main())
