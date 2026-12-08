Reviewed head: 6329aec9ef0a0541781888ddfe6e74437c1b1dd2

# fix-721-lock-bound — round 1, Claude half

Subject: commit 6329aec9 (scripts/ci-capacity.py), worktree `.claude/worktrees/fix-721-lock-bound`.
Mandate: refute (a) the self-test under the mutant 'T4: LOCK_NB is dropped (an unbounded wait)' finishes well inside
246 s with T4 row 17 red by its exact name, and (b) nothing else regressed.

**Result: neither claim refuted.** No BLOCKER, HIGH or MEDIUM. Two LOW findings, both about `_alarm_bounded`
behaviour that existed identically in row 26's closure before this commit (moved, not introduced).

## Findings

### LOW-1 — an alarm that rings between fn() returning and the `finally`'s first `setitimer(0)` can escape `_alarm_bounded` with the handler still installed
`scripts/ci-capacity.py:3398-3406` (`_alarm_bounded`). If the timer expires after `fn()` returns but before
`signal.setitimer(signal.ITIMER_REAL, 0)` in the `finally` has run, two outcomes:
- ring inside the `try` body (during the `return True, fn()` tuple build): caught by `except _Unbounded`, the real
  result is discarded and `(False, None)` returned — a wrong "unbounded" verdict, red not green, so fail-safe;
- ring while the `except` clause or the first bytecodes of `finally` run: `_Unbounded` propagates out of the
  `finally`, the remaining restore lines (`signal.signal(SIGALRM, old)`, the outer-timer restore) do not run, so
  `ring` stays installed and an outer harness timer is lost.
Window is a few bytecodes against bounds of 10 s / 20 s on calls that return in ~0.3 s; not observed. The same code
was in row 26's `bounded` before the commit (diff shows a pure move). A fix, if wanted: disarm first with
`signal.setitimer(ITIMER_REAL, 0)` inside a `try` whose handler swallows `_Unbounded`, or block SIGALRM with
`signal.pthread_sigmask` around the teardown. Evidence: reading of the code; `git show 6329aec9` shows the lines
moved verbatim from the former `bounded`.

### LOW-2 — an outer timer shorter than `secs` is delayed, and its interval is dropped
`scripts/ci-capacity.py:3397,3405-3406`. `prev, _ = setitimer(...)` discards the outer timer's interval, and an outer
timer with `prev < secs` cannot ring during fn() (it is replaced), only at `max(prev - elapsed, 0.001)` afterwards.
So a harness bound tighter than 10/20 s is stretched to the inner bound. Pre-existing in row 26, documented by the
docstring only as "put back with its remaining time". No caller in the suite sets such a timer except row 26's
outer-timer case (1000 s, longer than `secs`), which passes. Note only.

## Refutation attempts that did NOT find anything

1. **Other in-process lock holders.** Every `flock` in the file:
   `grep -n "flock\|LOCK_EX\|LOCK_NB" scripts/ci-capacity.py` →
   - 2037 `_locked` (the mutated production line);
   - 5150 row 17's holder — a CHILD process; the asker is a child run with `timeout=D17 + 20` (5173-5176), and
     `cli` defaults `timeout=60` (5132-5137). Bounded.
   - 5628 `locked_now` probe — `LOCK_NB | LOCK_EX` (different token order, so not hit by the anchor), non-blocking;
     it probes while `_locked` holds the lock on another descriptor and returns True. Cannot hang.
   - 6215 row 26 (bounded, `_alarm_bounded` via `bounded`);
   - 8369 row 34 (bounded by this commit).
   No other `_locked` re-entry: `grep -n "_locked("` shows production callers at 2131, 2523, 3129, 3142, none nested
   inside another `_locked` body; rows 32/33 replace `_locked` with a raiser, row 19 wraps it with no lock held.
2. **Row 26 behaviour preserved.** Non-mutant run: 775/775, including "T5 row 26", "(control)" and "(outer timer)".
   Off the main thread: old code returned `kind(hk(cmd))`; new returns `(True, fn())` → `out` = `kind(hk(cmd))`. Same.
   On the mutant, row 26 and its control go red with `('unbounded wait', False)` as before.
3. **`safe` swallowing `_Unbounded`.** T11's `safe` (7709-7712) catches `Exception` only; `_Unbounded` is a
   `BaseException`, so it reaches `_alarm_bounded`'s `except`. `_locked`'s own `finally` closes its fd.
4. **Parts in threads.** `_self_test_parts` (3455-3496) starts each part as its own child PROCESS
   (`subprocess.Popen(... start_new_session=True)`); threads only pump stdout. Each part's cases run on its main
   thread, so the alarm is armed. Confirmed by the mutant run below (row 34 red, not hung).
5. **Mutation anchors.** Every `edits` anchor of every row whose `file` is `scripts/ci-capacity.py`, in all
   `scripts/mutations/*.json` (only `ci-capacity.json` has such rows): 371 anchors, 0 with count != 1.

## Commands run and results

- `git show 6329aec9` — read; the claimed measurements are 775/775 in 61 s; mutant exit 1 in 98.9 s; 371 anchors, 0 unbound.
- Non-mutant self-test, worktree HEAD, bounded 255 s by a Popen+killpg wrapper
  (`scratchpad/r721/run.py`): `rc 0 elapsed 69.9`; last line `775/775 self-test cases passed`; 0 `[FAIL]` lines.
- Mutant: `git archive HEAD | tar -x` into `scratchpad/r721/mut`, replaced the single occurrence of
  `fcntl.LOCK_EX | fcntl.LOCK_NB` with `fcntl.LOCK_EX` (asserted count == 1), same bounded wrapper:
  `rc 1 elapsed 97.4`; last line `771/775 self-test cases passed`. `[FAIL]` lines:
  - `T4 row 17: a lock held past the deadline is rc 2 naming the lock, after waiting at least LOCK_DEADLINE_S and at most LOCK_DEADLINE_S + 8 seconds: got ('timeout', False, False), want (2, True, True)` — exactly the row's `expect` name;
  - `T11 row 34: ... got (False, False), want (True, True)`;
  - `T5 row 26: ...`;
  - `T5 row 26 (control): ... got ('unbounded wait', False), want ('deny', True)`.
  97.4 s against the 246 s shard bound (about 2.5x margin), matching the commit's 98.9 s.
- Anchor resolve (Python, `str.count` of each `edits[i][0]` over the file): `anchors 371 bad 0`.

VERDICT: CONVERGED
