Reviewed head: 9d0c72527e990aabb0fbe9b7c12cded5a5ba3910

# selftest-stream-802 — round 1, Claude half

Subject: branch `selftest-stream-802` (backlog #802), `git diff origin/master...HEAD` at 9d0c7252
(77f204b4 build, 9d0c7252 pin/sweep-growth landing). Reviewed: `scripts/check-selftest-counts.py`,
`scripts/mutations/check-selftest-counts.json`, `scripts/mutations/expected_mutations.py`, `scripts/sweep-growth.jsonl`.

## Findings

### M1 (Medium) — the "timer starts at START, not submit" property is claimed and unwitnessed: a submit-time timer passes all 67 cases
`scripts/check-selftest-counts.py:584-593` (`timed`), docstring `:574-577`, cases `:1177-1187`.

The docstring and the build claims say the slow notice fires `slow` seconds after a suite STARTED. The code does
that (the timer is created inside `timed`, which runs on the worker thread). But no case distinguishes it from a
timer started at SUBMIT time: the only slow-notice cases use ONE suite with `jobs=1`, where submit and start
coincide.

EVIDENCE (run): I built a variant in a scratch tree (scratchpad `r802/varC.py`, worktree untouched) that starts every
suite's timer in the main thread before the pool runs and cancels it in `timed`'s `finally`. Result:
`67/67 self-test cases passed`.

Why it matters: with `--jobs 4` over ~99 pinned suites and a 167-197 s CI run, a submit-time timer would print
"still running after 120 s" for every suite still QUEUED at 120 s — dozens of false lines on every green CI run, and
a queued suite named as hanging before it has started. That is exactly the misreading this row exists to prevent,
in the other direction. A plausible refactor (hoisting the timer out of `timed`) would ship it green.

Fix: one case with `jobs=1` and two suites, the first blocking past `slow` (e.g. waits on an Event the test sets
after observing its own notice) — assert the SECOND suite is never named while queued. Pair it with a mutation that
hoists the timer start.

### L1 (Low) — the "cancelled" negative case is timing-bound; under load its mutation can survive
`scripts/check-selftest-counts.py:1183-1187`: `slow=0.3`, then `time.sleep(0.6)`. The green side is robust (I ran
the quick case 300 times at load avg ~5: 0 false lines). The mutation side ("timer not cancelled") is killed only
if the uncancelled timer fires inside the 0.6 s sleep; on a heavily loaded sweep runner a late timer thread yields a
spurious SURVIVOR, not a red. Cheap hardening: `timer.cancel()` is observable — wait on the stream's Event with a
bound well past `slow` (as the positive case does), or assert via a spy on `threading.Timer.cancel`.

### L2 (Low, pre-existing, confirmed; not this branch's defect) — macOS: a timed-out suite reads "crashed (PermissionError)", and is never reaped
`scripts/check-selftest-counts.py:494-507` (`kill_group`). CONFIRMED on this Mac: the 802 case's hung suite is
reported as `hung.py: the check itself crashed (PermissionError: [Errno 1] Operation not permitted). NOT CHECKED.`
Mechanism: SIGTERM kills the child, which stays a zombie (deliberately unreaped); Darwin's `killpg` on a group whose
only member is a zombie returns EPERM, which is not `ProcessLookupError`, so it propagates out of
`run_self_test`'s `except TimeoutExpired`. Consequences: the wrong label (still CANNOT RUN, so it fails closed), and
the trailing `proc.communicate` never runs, so the zombie and its pipes leak for the run's lifetime.
Linux (CI): NOT affected by reasoning, not measured — Linux `kill(2)` on a zombie group member succeeds (returns 0),
so the SIGKILL goes through and the reap runs; the label reads "did not finish". No Linux run was made.
Not in `docs/backlog.md` (grep for EPERM/zombie: 0 hits). Should be FILED; fix is `except (ProcessLookupError,
PermissionError)` on the SIGKILL leg only.

## Brief questions, answered

1. **Reaches the CI log before a kill?** Yes. `_stream_line` writes one whole line under a lock and calls
   `flush()` (`:562-566`); `main` passes `sys.stderr`, evaluated at call time (`:832`). Slow notice is tied to start
   (code) — see M1 for its missing witness. With `--jobs N` and N hangs: each hang's timer fires at start+120 s;
   a hang queued behind N 600 s timeouts starts at 600 s and is named at 720 s, inside a 15-min (900 s) cap. A
   suite the cap kills before it STARTS is not named — it never ran, which the FAILS IF does not cover.
   ⚠ Premise note: on this branch the `Declared self-test counts match the suites` step (`.github/workflows/ci.yml:805-806`)
   carries NO step-level `timeout-minutes`; the bound is the `verify` job's 30 min. The "15-min step cap" in the row
   is presumably PR #689's; not verifiable here.
2. **Report byte-identical?** `report()` and the outcome list are untouched; the new lines go only to the stream.
   Consumers: CI runs `main` (`ci.yml:806`) and `--self-test` (`:809`) as plain steps; no script parses the verify
   log for these lines (`sweep-costs.py`'s `VERDICT` regex requires "measured over shard"; `batch-ci.py` does not
   grep for them). The self-test itself writes NOTHING to real stderr (measured: empty), so `run_self_test`'s
   `out + err` merge and `printed_total` (LAST summary line) are unaffected when this script is in its own population.
3. **Threads:** `timer.cancel()` in `finally`; timers are daemon; no join needed. A timer firing in the same instant
   its suite finishes can still write its line (cancel after fire is a no-op), at worst one benign extra line
   before the report. No extra wall clock (measured: self-test 6.1 s).
4. **Red on master:** CONFIRMED by a variant that keeps HEAD's signatures but disables both stream uses (scratch tree):
   `64/67`, the three 802 cases red (`named on the stream WHILE…`, `…as a CANNOT RUN line…`, `…past slow seconds…`).
   Flake risk: green sides wait up to 15 s on an Event (robust); see L1 for the one timing-bound mutation kill.
5. **EPERM:** confirmed on macOS, Linux unaffected by reasoning — L2.

## Gates

| Gate | rc | Note |
|---|---|---|
| `check-selftest-counts.py --self-test` | 0 | 67/67, 6.1 s, empty stderr |
| `check-selftest-counts.py --only check-selftest-counts.py` | 0 | 1 of 99 verified |
| `check-plan-code.py --self-test` | 0 | 508/508 |
| `check-fixture-variation.py` | 0 | |
| `check-ratchet-contract.py` | 0 | |
| `check-docs.py` | 0 | |
| `check-sweep-growth.py` | 0 | covered by the 18 s allowance |
| all-manifest anchor resolve | 0 problems | 7172 mutations |
| master-collector variant (red-on-master) | 3 red | 64/67 |
| submit-time timer variant (M1) | 67/67 | survives — M1 |

NOT RUN: the 4 new mutations under the harness (`check-plan-code.py --mutate`); any Linux run (L2's Linux claim is
reasoned); a real CI step-cap kill.

VERDICT: NOT CONVERGED
