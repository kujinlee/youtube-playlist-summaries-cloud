Reviewed head: c918de258aef4e414b459428ba0444086f904614

# fix-802-hung-suite-name — round 1, Claude half

Head `c918de258aef4e414b459428ba0444086f904614`, diff against `3a1aac50`. Subject: `check-selftest-counts.py`
names the suites in flight every 30 s, so a run killed by CI's step cap has already named the hung one (backlog row 802).

No High, no Medium, no BLOCKER. Three Low findings, all caused by this branch.

## Findings

### CL1-L1 — Low, BLOCKER no — the CI step's comment still describes the defect this branch fixes
`.github/workflows/ci.yml:837-839`. It says the script names a hung suite "only in the end-of-run report", and that when
the cap cuts off two hangs or a late one "only this step is named (backlog #802)". Both are false at this head: with the
real 30 s interval and a SIGTERM at 35 s, the base log was empty and the branch log held
`still running: z_hang.py (30 s)`. A person reading a capped step is told not to look for the line that answers them.
Caused by this branch: yes (the diff does not touch `ci.yml`).
Fix: say the last `still running:` line names what was running, and an earlier line aged to about 600 s names a timed-out suite.

### CL1-L2 — Low, BLOCKER no — the heartbeat thread is signalled but not joined, and not signalled on every exit
`scripts/check-selftest-counts.py`, `run_suites`: `done.set()` follows the `with` block, with no `try/finally` and no `join`.
- A beat that woke just before `done.set()` can print after the report. With a 0.00001 s interval, 1 of 60 and then 1 of
  80 runs ended on a heartbeat line instead of the summary. At 30 s this needs a millisecond coincidence.
- The same window, and the one before the first suite starts, prints a line naming nothing (`still running: `).
- A job that raises an `Exception` leaves no thread (measured: 0). A job that raises `SystemExit` escapes `run_suites` and
  leaves the thread beating (measured: 1 leaked, 4 lines in 0.5 s at 0.1 s). No caller does that today; `main` then exits anyway.

No verdict or exit code changed in any of those runs through `main`.
Caused by this branch: yes.
Fix: keep the thread in a variable, wrap the pool in `try`, and in `finally` do `done.set()` then `join()`. On a scratch
copy that passed 82/82, and 0 of 80 runs ended on a heartbeat. The "thread outlives its run" mutation anchors on
`done.set()` and must move with it. Optionally skip the print when nothing is in flight.

### CL1-L3 — Low, BLOCKER no — a green run whose stderr reader has gone now exits 120, not 0
`scripts/check-selftest-counts.py`, `beat`. With stderr a pipe whose read end is closed and stdout intact, a green fixture
run that beat at least once printed its normal summary and exited 120 (Python's failed flush at exit). The same run with no
beat exited 0, as every green run did before, since a green run wrote nothing to stderr. It is a false RED, never a false
green, and CI sends both streams to one log, so it is not reachable there.
Caused by this branch: yes.
Fix: accept it and add it to the stated bound, or write the line with `os.write(2, ...)` and ignore `OSError`, which leaves
nothing in the buffer to fail later (this second fix was not run).

## What I tried to refute and could not

- **The row's FAILS IF.** 24 suites, 16 at once, 3 hanging, one log: after SIGKILL and after SIGTERM the last line named
  exactly the three hung suites. After SIGINT the process keeps waiting on the pool (as before) and keeps beating.
- **Verdicts.** 60 of 60 runs at the extreme interval exited 0 with the summary present. A stderr pipe that was full and
  drained only after 6 s still gave exit 0 and the summary, with separate pipes and with one shared pipe.
  A stderr pipe that is full and NEVER read hangs the run; that takes about 64 KB of unread lines, against at most 30 short lines.
- **Consumers.** CI runs the script for its exit code. I found no hook or script that parses its normal output by a search
  of `.github`, `.claude/hooks`, `.githooks` and `scripts`. The mutation harness and this script's own pinned run read the
  self-test; a heartbeat line matches neither the `[FAIL] ` form nor the summary form, and `--only check-selftest-counts.py` agrees.
- **The `started` dict.** Each key has one writer and the reader copies first. 20,000 jobs over 32 workers against a
  zero-interval beat: no exception on Python 3.14.4 or 3.12.9. CI pins 3.12, which has no free-threaded build. By reasoning
  only, not run: a free-threaded build locks the dict for `dict(d)`, set and delete.
- **The new cases can fail.** All 8 new mutations went red through exactly the one case each names; the control was green.
- **Flakiness.** With 72 busy processes on 12 cores (load average 174), 5 of 5 self-test runs passed, in 20 to 22 s.
- **The stated bound.** True as written. A suite missed by it started under 30 s before the kill. A red (not hung) suite's
  verdict is still lost in a killed run; the row asks only about hangs.

## Not covered

- The full pool of 104 suites, a real GitHub Actions timeout, Linux, and a free-threaded Python.
- The 49 older mutations of this manifest.
- `check-shipping-sets.py --self-test`: NOT RUN to a verdict (stopped at my 60 s limit).

## Commands run

- `git diff 3a1aac50 HEAD`; row 802 of `docs/backlog.md`; `.github/workflows/ci.yml` around line 835
- `python3 scripts/check-selftest-counts.py --self-test` → 82/82, exit 0
- `python3 scripts/check-selftest-counts.py --only check-selftest-counts.py` → exit 0
- `check-fixture-variation.py`, `check-ratchet-contract.py`, `check-docs.py`, `check-sweep-growth.py --base 3a1aac50`
  (growth 35.2 s, allowance 36 s), `check-reference-namespace.py --base 3a1aac50` → all exit 0
- Scratch drivers calling the real `main` over small fixture worlds: kill by three signals; 60 and 80 runs at a tiny
  interval; closed, full and slowly drained stderr; base against branch at the real 30 s interval
- A scratch driver calling `run_suites` with jobs raising `RuntimeError` and `SystemExit`, and the 20,000-job stress. That
  driver itself aborted at interpreter exit on both Pythons, because the thread it had leaked with `SystemExit` was beating
  at a zero interval; I could not reproduce an abort through `main`.
- The 8 new mutations, and the self-test under load, on one scratch copy of `scripts/` with Python 3.12.9

VERDICT: CONVERGED
