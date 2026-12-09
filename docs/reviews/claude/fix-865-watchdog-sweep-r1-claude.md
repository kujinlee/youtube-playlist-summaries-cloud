Reviewed head: f9dec22b3f28c0fb78aa90cef93a8860a3803552

# fix-865-watchdog-sweep — round 1, Claude half

Subject: backlog #865, `git diff origin/master...HEAD` (merge base = origin/master = 7a77d353). Every experiment
ran on `git archive` copies under the session scratchpad (`review-865-cl/`), never in the worktree, never in the
live heartbeat directory.

## What was verified (no finding)

- (d) `python3 scripts/agent-watchdog.py --self-test` → `155/155 self-test cases passed`, rc 0, 3.0 s.
  `python3 scripts/check-idle-stop.py --self-test` → `113/113 self-test cases passed`, rc 0.
- (d) All 8 new mutations in `scripts/mutations/agent-watchdog.json`, applied by hand (each anchor found exactly
  once) on separate copies: every one turns the suite red, and every case named in its `expect` list is among the
  `[FAIL]` lines (8/8, 9/9 expected cases).
- (c) The FAILS-IF case is red on origin/master's code: master's `agent-watchdog.py` with only the new FAILS-IF
  block transplanted in → `147/148`, the failing case reports `got (4, 1, [set()], 600)` — the live watchdog's
  heartbeat is invisible to the hook read (`set()`), 600 leftover files. It builds the world the brief asks for:
  four real children holding the locks, SIGKILLed and reaped before the watchdog runs, and a scandir that lists the
  live watchdog's entries last.
- (a) Traced and found sound: a lock taken between the sweeper's open and flock (refused → left; case s3); pid
  reuse after an exiting watchdog unlinked its lock (`samestat` against `lstat`; case s4, and lstat failing on an
  unlinked lock → continue); a new watchdog's `hold_beat` landing while the sweeper holds the dead inode (its flock
  is refused → `heartbeat NOT WRITTEN` once, retaken next poll — a block, never a false pass); a watchdog that holds
  its lock but has not yet written (refused → left); two sweepers on one dead pair (the loser's later lock fails
  `samestat`); the temp file (only removed under the held lock, so no live writer). Clock skew: a backward jump makes
  a dead stamp "far future" → swept, which the hook rejects too; a live one is protected by its lock.
- (b) The 30 s margin vs. how the hook measures freshness: the hook reads `now` before its ledger pass (≤ 4 s), the
  sweeper reads `wall_now` once at sweep start; for a NOT-young pair a false credit needs the hook's `now` to fall
  inside `[at - 5, at + 180]` while the sweeper's `wall_now` is outside `[at - 35, at + 210]`, i.e. a sweep (or a
  hook lead) longer than ~26 s. Sound for the pairs the sweeper REMOVES. The pairs it LEAVES are not — R1-CL-H1.

## Findings

### R1-CL-H1 — HIGH — the sweeper EXCLUSIVE-locks a YOUNG dead pair before it decides to leave it, and in that instant the Stop hook credits the dead watchdog (a false stop-through this change introduces)

`scripts/agent-watchdog.py` `sweep_beats`: the order is `flock(fd, LOCK_EX | LOCK_NB)` → `samestat` →
`if _beat_young(_read_beat(...)): continue` → `finally: os.close(fd)`. The youth test runs only AFTER the
exclusive lock is taken. The hook's probe (`beat_held`) takes a non-blocking SHARED lock and reads EWOULDBLOCK as
"held"; the sweeper's exclusive lock produces exactly that. So for every dead pair whose heartbeat IS still fresh,
the sweeper holds the very lock state the hook treats as "alive" for the duration of the open-lock-stat-read, and a
hook probing in that instant reads a fresh heartbeat beside a held lock and counts its worktrees as watched.

The docstring's justification ("a fresh dead heartbeat read in that instant would be credited as a watcher. A
heartbeat the hook would reject anyway cannot be. A just-crashed pair is therefore left") protects only the
REMOVAL decision; the young pair has already been locked by the time it is "left". Before this change no process
ever took an exclusive lock on a dead pair's inode except a `hold_beat` under the same pid, which deletes the json
first — so this window is new.

When it occurs: after a watchdog watching builder X is SIGKILLed, EVERY other live watchdog of the repository
(any session) re-locks X's pair at every poll for ~210 s (until the stamp is past `BEAT_FRESH_S + 30`), i.e. ~3–4
windows per live watchdog per crash. A Stop hook landing in one of those windows lets the stop through with X
unwatched — the exact failure #848's hook exists to prevent. The window is short (microseconds to milliseconds),
but it is deterministic in shape and recurs.

Concrete failing input (reproduced, `review-865-cl/young.py`, HEAD's module): a real child takes `<pid>.lock`
exclusively, writes `{"pid": p, "quiet_min": 30, "updated_at": time.time(), "watches": ["/w/X"]}`, is SIGKILLed and
reaped. Then:

```
hook alone, dead pair: set()                                     # correct: the dead lock is not held
sweep removed: 0 files left: ['27991.json', '27991.lock']        # correct: young pair left
hook DURING the sweeper's lock on the young dead pair: [{'/w/X'}]   # WRONG: the dead watchdog covers /w/X
```

(the last line runs `fresh_watches(d, time.time())` inside the injected `flock` seam, immediately after the real
`fcntl.flock(fd, LOCK_EX | LOCK_NB)` succeeds — the instant a concurrent Stop hook would probe.)

No self-test case observes this: case s5 checks only which files remain, never what the hook reads while the
sweeper holds a young pair's lock.

Fix direction: decide youth BEFORE locking — read `<pid>.json` without the lock and skip a young one untouched; only
a not-young pair is locked, then (under the lock, after `samestat`) re-read and re-check youth before unlinking. The
residual (a watchdog under that pid writes a fresh beat and dies between the pre-read and the lock) is far narrower
and should be stated as a bound, not denied. Add a case that runs the hook read inside the `flock` seam on a young
dead pair and expects `set()`; a mutation that moves the youth test back after the lock should be killed by it.
Also correct the docstring sentence that claims the margin makes the hook unable to credit the sweeper's lock.

### R1-CL-L1 — LOW — one dead heartbeat with an over-large integer stamp crashes every live watchdog of the repository ("nothing raises" is false)

`scripts/agent-watchdog.py` `_beat_young`: `isinstance(at, (int, float)) and math.isfinite(at)` — `math.isfinite`
on an int too large for a float raises `OverflowError`. `sweep_beats` does not catch it, and `main` catches only
`(CannotRun, OSError)` around the sweep, so it escapes the poll loop.

Concrete failing input (reproduced, `review-865-cl/big.py`): a heartbeat directory holding `7001.lock` (unheld) and
`7001.json` = `{"pid":7001,"quiet_min":30,"updated_at":1000…0 (401 digits),"watches":[]}`.
Observed: `sweep_beats(d, 1, time.time())` → `OverflowError int too large to convert to float`; `main(["10",
"x=<dir>"], beats=d, pid=4242, …)` → raises the same `OverflowError` on its first poll. Every watchdog sweeping
that directory dies at its next poll. On master no watchdog read another's heartbeat, and the hook probes the lock
before reading, so a dead pair's stamp was never parsed — the crash is new. Accident-only trigger (a hand-written
or corrupted file), and the failure direction is a blocked stop, hence LOW; but it contradicts the docstring's
"nothing raises", and the blast radius is all watchdogs at once. Fix: treat `OverflowError` (or any exception) from
the youth test as "not young" (or as "leave it"), and add the case.

## Summary of mandate items

- (a) REFUTATION FAILED — no path found by which the sweep removes a live watchdog's files.
- (b) REFUTED — R1-CL-H1: the sweeper's own momentary exclusive lock on a young dead pair makes the hook count it
  live. The margin argument holds only for the pairs that are removed.
- (c) Holds — the FAILS-IF case builds the world and is red on origin/master's code.
- (d) Holds — 155/155 and 113/113; 8/8 mutations killed by their named cases.

VERDICT: NOT CONVERGED
