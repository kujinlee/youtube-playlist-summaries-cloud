Reviewed head: b49c0164b8e93b76fd9671612f7a9c668dfc6284

# Round 3 — `fix-888-serve-teardown` — Claude half (adversarial)

Scope: `git diff origin/master...HEAD`, with weight on the r2 fold `b49c0164` (X-M1 timing ceilings become
properties; X-L2 `reap_child`'s own exception cleanup restored; the X-L2 case and the restored #863 r3 case and
mutation). Mandate: refute that the branch is correct.

## What was run (all at the head above)

| Check | Result |
|---|---|
| `python3 scripts/explainer-serve.py --self-test`, run 1 | `self-test: 507/507 passed`, rc 0, 59 s |
| same, run 2 | `self-test: 507/507 passed`, rc 0 |
| `check-selftest-counts.py --only explainer-serve.py` | verified (1 of 102 pinned suites, by running it) |
| `check-ratchet-contract.py` | `ratchet contract OK` |
| `check-fixture-variation.py scripts/explainer-serve.py` | `fixture variation OK` |
| `check-sweep-growth.py --base origin/master` | growth 747.0 s, allowance 747 s: OK |

Mutations, each applied to a `git archive HEAD` copy in the session scratchpad (outside the repo), full self-test run:

| Mutation | Result | Failing case and its `got` |
|---|---|---|
| manifest `#888 r2 (X-L2)` (cleanup arm reduced to `raise`) | 506/507, killed | X-L2 case: `('raised', 'alive')` — exactly the claimed defect: propagated with the child alive |
| manifest `#863 P6-1` (`send_signal` -> `pass`) | 506/507, killed | P6-1 case: `(False, True, True, True, False)` — no unwind mark, and the stuck stand-ins were never SIGINTed |
| ad hoc: `end_shards` ignores `grace` (`deadline = now + 1.0`) | 506/507, killed | P6-1 case: `(True, True, True, True, False)` — only the new grace-read element goes red, so X-M1's property replacement still guards the grace |
| manifest `#863 r3 (restored ...)` (`unreaped = True`) | 506/507, killed | #863 r3 case: `('interrupted', [SIGKILL], True)` — a SIGKILL after the reap, the claimed defect |

Each died by its named case, only that case, and for the reason its name claims.

## Refutation attempts that did NOT produce a finding

- **Unbounded Ctrl-C hang under a deferral.** Every deferred section was traced: `fork_claimed` (fork, `process_stamp`
  = `ps` with `timeout=5`, `write_claim`, or `reap_child`: 2 s SIGTERM poll then SIGKILL + wait); `after_fork`'s tail
  (`reap_child`, `forget_own` = plain file I/O, no lock); `suite_servers`' `start` tail (`read_claim`); its block exit
  and the suite sweep (`end_claims` -> `end_server`: `observe` <= one 5 s `ps`, the signed stop's 2 s port wait,
  `SUITE_STOP_WAIT` 5 s, `end_group` 2 x `await_gone(3 s)`); `end_run`'s `end_shards` (grace, then SIGKILL + wait).
  Every step is bounded; the sections are bounded by a per-claim sum. Only a SIGKILLed process stuck in the kernel
  could hold a `wait()`, which no userspace code can bound. Note (not a finding): the BOUNDS block does not state
  that a second Ctrl-C is held silently for the whole per-claim sum during a sweep; with the handful of claims a
  shard leaves, that is seconds.
- **`reap_child`'s restored cleanup signalling a reaped (reusable) pid.** The `except BaseException` arm asks
  `waitpid(pid, WNOHANG)` first: ECHILD or a non-zero pid means reaped, and nothing is sent. A signal between that
  answer (0) and `os.kill` leaves the child unreaped (at worst a zombie), so its pid is still held: safe. An exception
  inside the arm's own `kill`/`waitpid(0)` leaves a killed zombie, not a signal to a stranger. Both callers pass
  their own unreaped fork child (`after_fork` skips the reap when `child_exited` already reaped). Proven by the
  restored #863 r3 case and its mutation above.
- **`interrupts_deferred` nesting and re-delivery.** Nested deferrals chain: the inner restores the outer recorder
  and calls it, the outer re-delivers once. A fork child clears its inherited recorder list. `SIG_IGN` drops the
  interrupt, as it should.
- **X-M1 replacements flaking.** The `_StuckShard` stand-ins make the grace read deterministic (`0 <= t <= 0.1`,
  `1 < t <= 30`); the real pair keeps a `>= 1.0` floor that the wait guarantees and a 10 s ceiling; the real-SIGINT
  probe's 20 s ceiling sits below the stuck shard's 30 s sleep, so it still catches a wait-until-exit regression
  while leaving 19.5 s of slack over the 0.5 s grace.

## Findings

### LOW-1 — the X-L2 case waits 0.3 s for the shell's `trap`, not for a readiness signal (`scripts/explainer-serve.py:9222`)

`_reap_raises_mid_wait` starts `sh -c 'trap "" TERM; exec sleep 30'` and sleeps 0.3 s "to let the shell install its
ignore". On a descheduled runner the shell may not have run `trap` yet; then the reap's SIGTERM kills it. If that
death completes before `reap_child`'s first `waitpid(WNOHANG)`, `reap_child` returns normally and the case reports
`('returned', 'reaped')` — a false red. (When it does not complete in time, the case still passes, but then the
child never ignored SIGTERM, so the pass no longer exercises the "ignores SIGTERM" world its comment describes.) Both
need a slow shell start AND a sub-microsecond death, so it is rare; it is the same wall-clock class X-M1 removed
elsewhere. Fix: the file already has `_popen_ready` (line 8364): start the child as
`trap "" TERM; echo up; exec sleep 30` (or the Python `signal.SIG_IGN` + `print('up', flush=True)` form the P6-1
case uses) and wait for `up`.

### LOW-2 — the X-L2 case replaces the module-global `time` while the shard watchdog thread reads it (`scripts/explainer-serve.py:9231`, watchdog at `:6090`)

`globals()["time"] = _SleepRaises()` is process-wide. `_shard_watchdog`'s thread resolves `time.sleep` from the same
module globals on every 0.5 s poll (`:6090`). If its poll falls inside the swap window (from the swap through
`reap_child`'s SIGKILL and blocking wait, about a millisecond), the watchdog's `time.sleep` raises `RuntimeError`
and the thread dies; the shard then runs on with no watchdog, so a suite killed later leaves that shard orphaned
(the R1-CL-M1 protection silently gone for the rest of the run). Probability per run is small (window / 0.5 s), and
the class is pre-existing — master's `_SleepInterrupted` swap does the same — but the fold adds a second instance.
Fix: scope the fake to the call, e.g. give `reap_child` a sleep parameter defaulting to `time.sleep`, or have the
fake's `sleep` raise only on the main thread and delegate otherwise.

No BLOCKER, HIGH or MEDIUM. No defect introduced by the r2 fold in production code: `reap_child` is byte-identical
in behaviour to master's (only the docstring differs), and the callers' deferrals are unchanged.

VERDICT: CONVERGED
