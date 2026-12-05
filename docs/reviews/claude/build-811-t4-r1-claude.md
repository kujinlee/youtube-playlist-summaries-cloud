Reviewed head: c8665879e6837a3bc37da209363f27ed3a1f5f77

# Backlog #811 S1 Task 4 (the reservation, under one lock), round 1, Claude half

Subject: `git diff ce26c326 c8665879` (scripts/ci-capacity.py, scripts/mutations/ci-capacity.json,
expected_mutations.py, sweep-growth.jsonl). Read against the plan's Global Constraints, Review Focus, Decided by the
planner (P6, P12, P13, P14, P16, P19), Interfaces and Task 4.

Every hand-break below ran on a copy made with `git archive c8665879` under the session scratchpad, outside the
repository; every probe used a fixture clone and the self-test's own fake `gh` there.

## Findings

### B1 (BLOCKER): an exception other than CannotRun escapes `--ask` as a traceback with rc 1, and the override cannot pass it

`scripts/ci-capacity.py:2126` (`_command` catches `CannotRun` only); the raisers are `:1900` (`d.mkdir`), `:1902`
(`os.open` of the lock), `:1961` (`_save`), `:1934` (`json.loads`: RecursionError is not a ValueError), `:1958`
(`_res_ok` accepts a non-finite `at`, which `_age` at `:2000` then cannot `int()`), `:2079` (`str.isdigit` accepts
`²`, which `int()` refuses).

Evidence (the real CLI, fake `gh` showing nothing, a fixture clone):

| Input | Observed |
|---|---|
| `<common>/concurrency` is a regular file, `ALLOW_CI_OVER_CAPACITY=1`, `--ask pr-create --branch a` | `FileExistsError` traceback, rc 1 |
| the same without the override | `FileExistsError` traceback, rc 1 |
| `<common>/concurrency/lock` is a directory, override set | `IsADirectoryError` traceback, rc 1 |
| the file holds one record with `"at": NaN`, then `--ask pr-create --branch b` (a refusal is due) | `ValueError: cannot convert float NaN to integer`, rc 1 |
| the same with `"at": Infinity` | `OverflowError`, rc 1 |
| the file is `[` x 200000 then `]` x 200000 | `RecursionError`, rc 1 (not read as corrupt, `--repair` not named) |
| `--ask rerun --run-id ²` | `ValueError: invalid literal for int()`, rc 1 |

Why this is the brief's BLOCKER class and not merely untidy: the plan's Global Constraints say "a crash ... is CANNOT
RUN", P12 says the override passes a CANNOT RUN "(the file or the lock may be the broken thing)", and Task 2's own
round-2 fold made a crash in `--status` CANNOT RUN (`main`, `except Exception`). Here a broken lock or directory, the
exact case P12 names, gives rc 1 under the override, so the coordinator is locked out, and rc 1 reads as "refused"
to `batch-ci.py` (P8 reads the rc only), never as NOT RUN. It fails closed for a counted start, so nothing is
admitted wrongly; the defect is the exit class and the override.

Fix: in `_command`, add `except Exception as exc` after the `CannotRun` clause that takes the same path (override and
`--ask`: print the NOT RUN line, rc 0, no write; otherwise rc 2), mirroring `main`'s `--status`. In `_locked`, wrap
the `mkdir` and `os.open` `OSError` into `CannotRun` naming the lock file. In `_load`, catch `RecursionError` as
corrupt, and make `_res_ok` require `math.isfinite(float(d["at"]))`. Read `--run-id` with
`re.fullmatch(r"[0-9]+", ...)`. Cases: the `concurrency` path a regular file with and without the override (rc 0 with
NOT RUN, and rc 2), and `"at": NaN` as corrupt; a mutation narrowing the new catch back to `CannotRun`.

### M1 (Medium): no case can see a write made after the lock is released; row 3 is blind to it

`scripts/ci-capacity.py:1969-1979` (`with_reservation`), case at `:3755-3775` (row 3).

The brief's race "a lock released before the write is durable". Hand-break m2: `body` returns `(result, new, path)`,
and `_save` runs after `_locked` returns (after the flock is released). Result: **576/576 green**. The defect is
real: the same break plus `time.sleep(0.3)` between the release and the write (m2b) turns row 3 red, 1 of 20 pairs
correct. Row 3 widens only the window between the read and the decision (the fake `gh` sleeps under the lock); the
window between the release and the write is a few milliseconds against a 50 ms retry poll, so the race-only defect
passes. The current code is correct (the write is inside `body`); the gap is that no case pins it.

Fix: a case that asserts the write happens while the lock is held: wrap `_save` for the case so that it opens the lock
file on a NEW descriptor and asserts `flock(LOCK_EX | LOCK_NB)` raises `EWOULDBLOCK` (flock on a second open file
description conflicts even in the same process), then calls the real `_save`. Add a mutation moving `_save` out of
`body`, named to that case.

### M2 (Medium): "an `unread` or `pr-ready` start writes no reservation" (P19, P6) has no witness

`scripts/ci-capacity.py:1883` (`_NO_RESERVATION`), used at `:2033`.

Hand-break m8: `_NO_RESERVATION = ("pr-ready",)` (an `unread` start now writes a null-branch reservation that lives
600 seconds). Result: **576/576 green**. Task 4's rules state the P19 behaviour (admitted below the limit, nothing
written, not a provisional reservation for a later sibling), and nothing in the suite checks it, nor `pr-ready`'s.
It errs closed (an extra reservation), but P19 was chosen precisely because a reservation per `unread` command
throttles ordinary work (38.8% of trigger-bearing commands, P18).

Fix: a hook-path case, below the limit, with an `unread` command (for example `sudo gh pr create`) and with
`gh pr ready`: `ADMIT`, the reservation file byte-identical; and `unread` followed by a counted sibling at limit 1 is
admitted (the `unread` start is not provisional). A mutation dropping each of the two kinds.

### M3 (Medium): row 17 measures the wait and never asserts it

`scripts/ci-capacity.py:3741` (`got17["s"]` is set), `:4072` (the case compares only `(rc, lock named)`).

The plan's row 17 says rc 2 "within `LOCK_DEADLINE_S + 2` seconds". The builder widened the subprocess timeout to
`LOCK_DEADLINE_S + 20` (a sound margin for a loaded machine) and dropped the time assertion altogether. Is the bound
still red with the lock removed? Yes: hand-break m1 (the `flock` call removed) is red on rows 3 and 17
(`got (0, False)`), and dropping `LOCK_NB` hits the 35-second timeout (`"timeout"`, red). But hand-break m7
(`end = time.monotonic() + LOCK_DEADLINE_S + 18`, a 33-second lock wait) is **576/576 green**, and P14's budget (a
15-second lock wait inside the 40-second invocation, below the hook's 60-second timeout) rests on that number.

Fix: assert `got17["s"] <= LOCK_DEADLINE_S + 5` (or the plan's `+ 2` with the margin stated) beside the rc, keeping
the 35-second process timeout as the hang guard; a mutation that lengthens the loop's deadline.

### M4 (Medium): the self-test grew from 21.6 s to 38.1 s, and the sweep's price for it is 3.5 s per mutant

`scripts/sweep-growth.jsonl` (the new line charges 17 x 11.454 s = 195 s), `scripts/sweep-costs.json:587-593`
(`scripts/ci-capacity.py`: control, re-control and mutation each 3.5 s, `mutations: 66`).

Measured on this machine, one run each: `python3 scripts/ci-capacity.py --self-test` at ce26c326 `real 21.63`
(538 cases); at c8665879 `real 38.08` (576 cases). The table's own note says every mutant runs the whole suite. So
Task 4 adds about 16.5 s to each of the 212 mutants' runs, not only its 17, and the table already prices the suite at
3.5 s against a measured 21.6 s before this task. One sample per tree and a loaded machine, so the figures are
indicative; the direction is not in doubt. The coordinator owns both files.

Fix: re-price `scripts/ci-capacity.py` in `sweep-costs.json` from a measured run, and charge the growth line from
that. Optionally put the process-only rows (3, 17: 40 processes, a 15-second wait) behind their own manifest case
set so a mutant of a Task 1-3 line does not pay for them.

### L1 (Low): `--repair` on a HEALTHY file discards every live reservation

`scripts/ci-capacity.py:2113-2124`.

Evidence: `--ask pr-create --branch a` rc 0 (id printed); `--ask pr-create --branch b` rc 1 (refused, naming that
reservation); `--repair` rc 0 ("now holds no reservation; the old bytes are in ...corrupt-1796481057"); then
`--ask pr-create --branch b` rc 0. A command meant for a corrupt file turns a refusal into an admit when run on a
readable one.

Fix: `--repair` first tries `_load`; when the file loads, it refuses (rc 1, "the file is not corrupt") and changes
nothing.

### L2 (Low): two `--repair` runs in one second overwrite the kept bytes

`scripts/ci-capacity.py:2118`: the kept name is `corrupt-{int(now)}`, and `os.rename` replaces an existing target on
POSIX, so a second repair in the same second loses the first file's bytes, against P13's "a recovery path that loses
nothing". Not run; read from the code.

Fix: refuse when the target exists, or add a suffix (`-<pid>` or a counter) until the name is free.

### L3 (Low): a reservation whose `at` lies in the future never ends and reports "0s old"

`scripts/ci-capacity.py:1993-1997` (`_ended`), `:2000` (`_age`). Evidence: a record with `"at": 1e12` refuses every
ask, printed as `(pr-create, 0s old)`; `is_own_run` can never match (it needs `created >= at - 60`). A clock stepped
back after a write gives the same shape for the size of the step. It fails closed.

Fix: treat `at > now + CLOCK_SKEW_S` as ended (or as corrupt naming `--repair`), and print the real signed age.

### L4 (Low): the hook path runs `classify`, and so `git fetch`, a second time inside the lock

`scripts/ci-capacity.py:2057-2059`: `starts_of` re-runs `classify`, whose `_push_start` fetches `origin <base>`
under the flock. A slow fetch holds the lock, and a concurrent caller turns into CANNOT RUN after 15 s (a denial).
Fails closed; the cost is dev speed. Not measured.

Fix: take the local facts (fetch, merge-tree, the current branch) before the lock and re-derive only `replaces` and
`counts` from the fresh runs under it.

### L5 (Low): the pull-request list is read once, before the lock

`scripts/ci-capacity.py:2051`, reused under the lock at `:2058`. A `git push origin feat` while another session's
admitted `gh pr create` on `feat` has not yet created its pull request reads no pull request for `feat`, so the push
counts as nothing and is admitted before the lock is taken, with no regard to that live `pr-create` reservation on the
same branch. Re-reading under the lock would not close it (the pull request may still not exist); the reservation
would. Not run; read from the code.

Fix: a push to a branch that holds a live `pr-create` reservation counts (decided under the lock).

## The builder's deviations

- **Rows run in-process with an injected `gh`.** They use real git fixtures and real lock files, sequentially, so
  they test the decision logic, not concurrency. Only row 3 races, and only through `--ask`; the hook path shares
  `_outcome` and `with_reservation`, so the lock is the same code. A race-only defect can pass them: M1 is one,
  measured.
- **Row 17's `LOCK_DEADLINE_S + 20`.** Still red when the lock is removed (m1) or `LOCK_NB` is dropped (timeout);
  green when the deadline grows (m7). M3.
- **Row 22 uses two chained pushes.** Sound: `git push origin feat other` is ONE counting start with no branch
  (Task 3 row 26, `:3060`), so the plan's spelling could not test siblings.
- **Row 19's `--run-id`.** Sound and needed: without it `--ask rerun` has no run to match.
- **`heavy` renamed `flying` in `_refusal`, two anchors narrowed.** Every new manifest anchor resolves uniquely (the
  `check-plan-code.py` self-test passes and the hand-applied anchors below matched once each).

## Mutations and "X refuses" cases

- No new mutation in `scripts/mutations/ci-capacity.json` targets test code: all 17 edit production lines between
  `:1883` and `:2124`. None is equivalent among those checked by hand.
- Each "refuses" case was read for an input that is admitted without X: rows 2, 9 (the replace exception admits
  without the `s1` reservation), 11, 12, 14, 20, 21 and 22 each go from refuse to admit when their clause is broken;
  m5 (a REFUSE that writes `live + provisional`) is red on all three row-22 cases.

Hand-breaks (a copy outside the repository, the whole self-test each):

| Break | Result |
|---|---|
| m1: the `flock` call removed | RED, rows 3 (0 of 20) and 17 |
| m3: the file loaded before the lock, decided and written under it | RED, row 3 (0 of 20) |
| m5: a REFUSE writes `live + provisional` | RED, row 22 (3 cases) |
| m2: the write made after the lock is released | GREEN, 576/576 (M1) |
| m2b: m2 plus a 0.3 s sleep before the write | RED, row 3 (1 of 20) |
| m7: the lock deadline lengthened by 18 s | GREEN, 576/576 (M3) |
| m8: `unread` writes a reservation | GREEN, 576/576 (M2) |

## Commands

| Command | rc |
|---|---|
| `python3 scripts/ci-capacity.py --self-test` (this worktree, c8665879) | 0 (576/576, 38.1 s) |
| `python3 scripts/check-plan-code.py --self-test` | 0 (605/605) |
| the self-test at ce26c326 (timing only) | 0 (538/538, 21.6 s) |

## NOT RUN

- The full mutation sweep of `scripts/mutations/ci-capacity.json` (`check-plan-code.py --mutate`); only the seven
  hand-breaks above.
- L2, L4 and L5 were read from the code, not executed.
- Row 3 was not repeated beyond the suite's own 20 pairs per run; the timings in M4 are one sample each.
- Nothing on Linux or in CI.

VERDICT: NOT CONVERGED
