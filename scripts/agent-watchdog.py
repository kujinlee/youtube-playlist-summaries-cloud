#!/usr/bin/env python3
"""Wake the orchestrator when a builder it spawned goes quiet (backlog #657).

    python3 scripts/agent-watchdog.py QUIET_MIN name=worktree[:transcript] [name=worktree[:transcript] ...]
    python3 scripts/agent-watchdog.py 30 --from-ledger    # backlog #848: the ledger's in-flight builders
    python3 scripts/agent-watchdog.py --self-test  # 118 cases

--from-ledger (backlog #848). Arming is ONE command with no hand-typed list: the watches are the in-flight
ledger's builders (`.claude/inflight.jsonl` of the MAIN checkout, read by `session-state.py`'s own reader),
each named by its ledger id. A builder is an entry that declares a `worktree` which EXISTS and has UNCOMMITTED
changes or a change in the last QUIET_MIN (30) minutes; a clean, quiet worktree is a finished builder and is
left out (`inflight_builders`, the one rule — `check-idle-stop.py` reads the SAME function to decide whether a
stop needs a watchdog, so the hook demands exactly the set this command watches). A worktree whose state cannot
be read, or is not reached within LEDGER_BUDGET_S, counts as in flight; a DIRTY one untouched for STALE_DIRTY_S
(24 h) is abandoned and left out. A ledger line that cannot be read, no builder at all, or a ledger id equal to a
given pair's name is CANNOT RUN. Pairs and --from-ledger combine. ⟳ r1: the ledger is RE-READ at every poll, so a
builder declared after arming is watched from the next poll; a ledger that becomes unreadable mid-run ends the
watch CANNOT RUN (exit 2).

THE HEARTBEAT (backlog #848 r1). Every poll REWRITES `<git common dir>/agent-watchdog/<pid>.json` (temp + rename):
{pid, quiet_min, watches: [realpath of each worktree], updated_at}. The Stop hook counts a builder watched only
through `fresh_watches` — a heartbeat updated within BEAT_FRESH_S (3 polls), of a live pid, with a window of at
most QUIET_MIN, naming that worktree's realpath exactly. The file is removed on exit; a crash leaves one that goes
stale. A heartbeat that cannot be written is said once on stderr; the watchdog still watches.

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
  Bound: a path that contains a colon cannot be given (the first colon after `=` ends the worktree path).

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

import hashlib
import json
import math
import os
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
    running when it passes is CANNOT RUN (backlog #848 r1 H4: the Stop hook's pass is bounded INSIDE one walk)."""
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
        if deadline is not None and clock() >= deadline:
            raise CannotRun(f"the walk of {w.worktree} passed its time budget")
        dirs[:] = [d for d in dirs if d not in EXCLUDED_DIRS]
        for path in [root] + [os.path.join(root, f) for f in files]:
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
# The whole ledger pass, from the Stop hook's FIRST line: main-checkout discovery, every `git status`, every walk.
# The hook's own timeout is 10 s (.claude/settings.json); a check-idle-stop case sums this pass's worst case
# (this + session-state's DRAIN for the one call in flight at the deadline) and the `gh` call's against it.
LEDGER_BUDGET_S = 4.0
# backlog #848 r1 M2: a DIRTY worktree whose newest change is this old is an abandoned builder, not one in flight —
# a builder that has written nothing for a day is not one a 30-minute watchdog is protecting. 24 h, not less: a
# builder held by a long CI wait or the five-hour usage block (backlog #657 measured 5 h) is still in flight.
STALE_DIRTY_S = 24 * 3600


def inflight_builders(entries, now: float, quiet_s: float, isdir, dirty, newest, clock=time.monotonic,
                      deadline: "float | None" = None) -> "list[tuple[str, str, str]]":
    """PURE (backlog #848). The ledger entries whose agent is still BUILDING, as (id, worktree, why): an entry
    that declares a worktree (`session-state.py --add --worktree`) which EXISTS (`isdir`), and either has
    UNCOMMITTED changes (`dirty`) and a newest change (`newest`, ns since the epoch) less than STALE_DIRTY_S
    (24 h) before `now` (wall seconds), or a newest change less than `quiet_s` before `now`. A worktree that is
    clean AND quiet is a finished builder (or a stale entry) and is left out; one that is gone is left out; a dirty
    one untouched for 24 h is abandoned and left out (r1 M2: it blocked every first stop for ever). ⛔ What cannot
    be read is IN FLIGHT, never finished: a `dirty`/`newest` that raises gives `NOT READ`, and every entry reached
    at or after `deadline` (on `clock`) gives `NOT MEASURED` — so an unread worktree can only make the Stop hook
    demand a watcher, never excuse one.
    ⚠ The 12-06 builder that idled 5 h 26 min was quiet with uncommitted edits: the `dirty` clause is what sees it."""
    found = []
    for e in entries or []:
        if not isinstance(e, dict):
            continue
        id_, wt = e.get("id"), e.get("worktree")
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
                    run=None) -> "tuple[list[tuple[str, str, str]], str, str | None]":
    """The FETCH (backlog #848): (the in-flight builders of the MAIN checkout's ledger, that checkout, a problem
    or None). The ledger and its main-checkout rule are `session-state.py`'s own (`main_checkout`, `read_ledger`,
    `LEDGER_REL`). A relative declared worktree is read against the main checkout. A problem — no main checkout,
    a ledger line that cannot be read — is returned, never dropped: an unread line may be an unwatched builder.
    ⛔ ONE DEADLINE for the whole pass (r1 H4), on `clock`; None starts one of LEDGER_BUDGET_S now. Main-checkout
    discovery gets only the time left (`run`, session-state's `_run` by default, is never given more than the
    remaining time less its DRAIN, and is not called at all once it is spent); each `git status` gets at most the
    time left; each walk checks the deadline between directories. Past it: discovery is a problem, and every
    builder left is NOT MEASURED or NOT READ, so an overrun can only BLOCK a stop (once), never allow one."""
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
        lambda wt: newest_change_ns(wt, deadline, clock), clock, deadline)
    unread = ([f"{len(raw)} unreadable line(s) in {ledger}, the first {raw[0][:60]!r}"] if raw else [])
    problem = "; ".join(problems + unread)
    return found, str(main), problem[:300] or None


# ── backlog #848 r1: the HEARTBEAT — what a running watchdog watches, written by it, read by the Stop hook ─────────
# r1 H1-H3/M1/L1: the hook used to read coverage from the TEXT of a background shell's command, which can be forged
# (a `printf`), matches by prefix (`build-x-r2` covered `build-x`), is cut at 1000 characters, and says nothing about
# what a `--from-ledger` watchdog read later. Now each running watchdog REWRITES `<git common dir>/agent-watchdog/
# <pid>.json` at every poll, {pid, quiet_min, watches: [realpath of each worktree], updated_at}, and the hook reads
# that. A watchdog removes its file on exit; a crash leaves one that goes STALE and whose pid is dead.
BEAT_DIRNAME = "agent-watchdog"
# A heartbeat is FRESH for three polls: one missed rewrite (a slow walk, a slow ledger read) is tolerated, a
# watchdog stopped or wedged for three minutes is not counted.
BEAT_FRESH_S = 3 * POLL_S
BEAT_MAX_BYTES = 1 << 16
BEAT_MAX_FILES = 256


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


def pid_alive(pid: int) -> bool:
    """Is `pid` a live process of THIS user? Signal 0 checks without signalling; EPERM (another user's process) is
    not a watchdog this user started, so it is not alive for this purpose."""
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def fresh_watches(directory: str, now: float, alive=pid_alive) -> "set[str]":
    """The Stop hook's READ (backlog #848 r1): the realpaths watched by every heartbeat in `directory` that is
    COVER — named `<pid>.json` with that same `pid` inside, `updated_at` within BEAT_FRESH_S of `now`, its pid
    `alive`, and a window of at most QUIET_MIN minutes (r1 M1: `agent-watchdog.py 1440` wakes no one for a day).
    Anything else — a stale or future stamp, a dead pid, a longer window, a file that will not parse — covers
    nothing. A directory that is missing or unlistable is no cover at all, never an error: it can only block."""
    try:
        names = sorted(os.listdir(directory))[:BEAT_MAX_FILES]
    except OSError:
        return set()
    out: "set[str]" = set()
    for n in names:
        stem, dot, ext = n.partition(".")
        if not (stem.isdigit() and dot and ext == "json"):
            continue
        try:
            with open(os.path.join(directory, n), "rb") as fh:
                doc = json.loads(fh.read(BEAT_MAX_BYTES).decode("utf-8"))
        except Exception:  # noqa: BLE001 - an unreadable heartbeat covers nothing; it can only make a stop block
            continue
        if not isinstance(doc, dict):
            continue
        pid, q, at, ws = doc.get("pid"), doc.get("quiet_min"), doc.get("updated_at"), doc.get("watches")
        if not (type(pid) is int and pid == int(stem) and isinstance(q, (int, float)) and isinstance(at, (int, float))
                and isinstance(ws, list)):
            continue
        if not (math.isfinite(q) and 0 < q <= QUIET_MIN and math.isfinite(at) and abs(now - at) <= BEAT_FRESH_S):
            continue
        if not alive(pid):
            continue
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
    rest = [shlex.quote(w.spec()) for w in watches if w.name in active]
    if rest:
        lines.append(f"  This watchdog has EXITED. To keep watching the active ones: "
                     f"python3 scripts/agent-watchdog.py {quiet_s / 60:g} {' '.join(rest)}")
    return "\n".join(lines)


def main(argv: "list[str] | None" = None, clock=time.monotonic, sleep=time.sleep, wall=time.time,
         ledger=None, beats: "str | None" = None, pid: "int | None" = None) -> int:
    """`clock` measures ELAPSED time and must be monotonic; `wall` only dates the report and the heartbeat. `ledger`
    (injectable) is `ledger_builders`' answer, asked under `--from-ledger` at arming AND at EVERY poll (r1 H2: a
    builder declared after arming is watched from the next poll, and named in the heartbeat). `beats` is the
    heartbeat directory (default: `beat_dir` of the main checkout); `pid` names the heartbeat (default: this
    process). A heartbeat that cannot be written is said on stderr once — the watchdog still watches, but the Stop
    hook will not count it."""
    argv = sys.argv[1:] if argv is None else argv
    from_ledger = FROM_LEDGER in argv
    ask = ledger or (lambda: ledger_builders(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), wall()))
    main_dir = None

    def from_the_ledger():
        nonlocal main_dir
        found, main_dir, problem = ask()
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
        print(f"⛔ agent-watchdog CANNOT RUN: {exc}. Nothing is being watched.\n{USAGE}", file=sys.stderr)
        return 2
    pid = os.getpid() if pid is None else pid
    beat_path = None
    beat_said = False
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
                names = {w.name for w in watches}
                for id_, wt, _why in found:
                    if id_ in pair_names:
                        broken[f"{FROM_LEDGER} {id_}"] = "a ledger entry declared after arming repeats a pair's name"
                    elif id_ not in names:
                        watches.append(Watch(id_, wt))
                        names.add(id_)
            polls += 1
            try:
                d = beats if beats is not None else beat_dir(main_dir or _default_main())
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
    ok = fail = 0

    def case(name, got, want):
        nonlocal ok, fail
        if got == want:
            ok += 1
        else:
            fail += 1
            print(f"[FAIL] {name}: got {got!r}, want {want!r}")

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

    def ib(entries, dirty=(), ages=None, gone=(), unread=(), **kw):
        ages = ages or {}

        def d(wt):
            if wt in unread:
                raise CannotRun(f"{wt} unreadable")
            return wt in dirty

        def n(wt):
            return int((NOW848 - ages.get(wt, 7200)) * 1e9)
        return refused(lambda: inflight_builders(entries, NOW848, Q848, lambda wt: wt not in gone, d, n, **kw))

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
    case("⭐ #848 fresh_watches: a fresh heartbeat of a live pid covers its realpaths; at exactly BEAT_FRESH_S it "
         "still does; one second past it, or as far in the FUTURE, it does not",
         [fresh_watches(hb, t) for t in (5000.0, 5000.0 + BEAT_FRESH_S, 5000.0 + BEAT_FRESH_S + 1,
                                         5000.0 - BEAT_FRESH_S - 1)],
         [{os.path.realpath(g848)}, {os.path.realpath(g848)}, set(), set()])
    case("⭐ #848 fresh_watches: a heartbeat whose pid is NOT alive covers nothing",
         fresh_watches(hb, 5000.0, alive=lambda _p: False), set())
    dead848 = _sp.Popen(["true"])
    dead848.wait()
    case("#848 pid_alive: this process is alive; a reaped child is not",
         (pid_alive(me), pid_alive(dead848.pid)), (True, False))

    def beat_cover(**over):
        d = tempfile.mkdtemp(prefix="wd848-b-")
        Path(d, f"{me}.json").write_text(json.dumps({"pid": me, "quiet_min": 30, "updated_at": 5000.0,
                                                    "watches": ["/w/x"], **over}))
        return fresh_watches(d, 5000.0)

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

    w = World()
    wa, _ = w.wt("wa")
    w.on(5, lambda: w.stamp(os.path.join(wa, "src", "a.py")))
    snaps: list = []
    w.every.append(lambda: snaps.append(sorted(os.listdir(w.beats))))
    rc, minutes, out, err = w.run("10", f"build-x={wa}")
    mid = snaps[0] if snaps else None
    case("⭐ #848 main writes ITS heartbeat (<pid>.json) while it watches, and removes it when it exits",
         (rc, mid, os.listdir(w.beats)), (1, ["4242.json"], []))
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

    print(f"\n{ok}/{ok + fail} self-test cases passed")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(_self_test() if "--self-test" in sys.argv else main())
