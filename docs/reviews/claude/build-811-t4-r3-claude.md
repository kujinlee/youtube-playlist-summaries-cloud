Reviewed head: 5d92961072e03e83b6f07508fc8e8849ec2692cf

# backlog #811 S1 Task 4, round 3: Claude half (adversarial code review of the round-2 fold)

Subject: `git diff 22f4cb19 5d929610` (the round-2 fold), read against the whole task's `scripts/ci-capacity.py`.
Codex ran round 2. Claude is the only half this round (alternation).

## Summary

No BLOCKER, High or Medium. Three Lows, all in `_end_groups` and its coverage (parallel-parts). Two are
fix-induced but come from **test coverage and a theoretical race**. They are not a second fix-induced defect
on the hook path. The hook-path refutation attempts (Q1 and Q2) all failed: the fold holds there.

## Refutation attempts that did NOT find a defect

**Q1: can a pre-lock answer still decide a start under the lock?** No.
- `_reserve` (scripts/ci-capacity.py:2134) admits before the lock only when no start counts and no uncounted
  push names a branch. I listed every `Start` constructor that sets `counts=False`:
  - `_push_start`: the tag, default-branch, no-PR, unlisted-base and conflict cases. Each carries `dst`.
  - `_read_push`: a delete carries `dst`.
  - `_gh_start`: a dispatch, and a rerun of a run found in `before` and not heavy.
- Every uncounted push therefore has a non-None branch and takes the lock. Only dispatch and light rerun
  admit early.
- **Dispatch.** `.github/workflows/ci.yml` has no `workflow_dispatch` trigger, so GitHub refuses to dispatch
  `CI`. `is_heavy` needs `workflow == CI` and event `pull_request`, or event `push` to `batch/`. A dispatched
  run is event `workflow_dispatch`, so it is never heavy by the model.
- **Rerun.** `is_heavy` reads only workflow, event and branch, and none of the three changes for a given run
  id. A run id missing from `before` counts (`Start("rerun", None, None, True, …)`), so it goes under the lock.
- **Under the lock.** `starts_of` calls `gh_prs(run)` on the raw runner, not the memo (line 2140), and `read`
  is `gh_runs(run)`, so both reads are fresh.
- **State changes I constructed:**
  - A PR opened between the two reads: the R2-B1 first case.
  - A PR retargeted from an unlisted base to master: no pre-lock fetch was made, so the fetch counts as failed.
  - A PR retargeted from master to another listed base: the fetch for the new base is not in `facts`, so it
    counts.
  - A PR closed, or a reservation expired: fresh reads can only lower the count, which is correct.
  - A run started: read fresh.
- Every one of these REFUSEs when it should, or is decided from fresh reads. The only residue is git's
  pre-lock answer: a base that moves on GitHub between the reads is judged by the pre-lock `merge-tree`. That
  is by design (R1-CL-L4) and was not re-litigated.

**Q2: does every fresh read under the lock fail as CannotRun?**
- A failing PR read under the lock gives `("raised", "CannotRun")`. This is the new case, and it goes red under
  my M1 and M2 mutants (below).
- A failing runs read under the lock is row 10 (line 4121): rc 2, nothing written.
- Any other exception is CannotRun at `reserve_command` (fold B1 (b), line 4396).
- P12 is unchanged. `_cannot` (line 2175) still turns a CANNOT RUN into rc 0 under the override for `--ask`.
  The hook path raises CannotRun, and the hook wrapper that applies the override is Task 5 (plan row 18), out
  of scope here.
- No new rc appears: the fold adds no return path in `_command`.

**Q3: do the new cases fail for their stated reasons?** I edited a scratch copy (`git archive 5d929610`
outside the repository) by hand:

| Mutant (hand-made) | Part | Result |
|---|---|---|
| M1: restore the shortcut, `if not any(s.counts for s in first):` | t4d | RED, 5 cases: L5, and R2-B1 ×4. The control goes red because nothing is reserved, `[]` instead of `['push']` |
| M2: under the lock, classify with the pre-lock `prs` | t4d | RED, 5 cases: L5 "read under the lock", and R2-B1 ×4 |
| M3: `_end_groups` skips a leader whose `poll()` is not None | t4e | RED: R2-M1 got `(7, True, True, None)`, want `(7, True, False, None)` |
| M4: `_end_groups` catches only `ProcessLookupError` | t4e | **survives (2/2)**: finding L2 |
| M5: delete the `_end_groups(procs.values())` call | all | **survives (606/606)**: finding L3 |

The manifest's three new mutations bind to these cases. Their count is 237, and `ci-capacity.json` has 237
entries.

**Q4, early stop.** A stop fires from `st.record` only when a named case is relayed as failed. `_end_groups` then
runs in `finally` and records nothing. So a mutant is still recorded killed only after its named case failed.

**Q5, counts.**
- `ci_heavy_jobs(ci.yml)` = 44. The table says 44, "verify + 43 shards". `sweep-costs.py --fit` prints "43
  shards".
- The docstring says 606, and the self-test passes 606/606.
- 41 s is the stated three-copies contention price. Alone it measured 10.2 s real here, which is consistent
  with the hand-timed note.
- The growth row's 556 s is (237+2)×41 − (235+2)×39 = 9799 − 9243. Correct.

## Findings

### L1: Low · fix-induced · parallel-parts. `_end_groups` signals the pid of a leader that was already reaped
- **File:** scripts/ci-capacity.py:2327 and :2343/:2352.
- **Evidence:**
  - A part's leader is reaped in the loop (`rc, m = procs[part].wait()`). On a normal finish its group is then
    empty, and its pgid is a free pid.
  - `finally` → `_end_groups` then calls `os.killpg(pid, SIGKILL)` on every part. Before the fold, the
    `poll() is None` guard prevented this.
  - If the pid were reallocated to a new group leader in between, an unrelated group would be SIGKILLed. Other
    agents' self-tests start `start_new_session` children, so such leaders exist.
- **Probability:** practically nil. One whole self-test consumed 2,660 pids system-wide (measured: 17175 → 19835),
  and reuse needs a full wrap of the pid space inside the seconds between a part's reap and the `finally`.
- **Fix:**
  - In the EOF branch, call `os.killpg(proc.pid, SIGKILL)` (tolerating ESRCH and EPERM) BEFORE
    `procs[part].wait()`. An unreaped zombie holds its pid, so the pgid cannot be reused.
  - In `_end_groups`, skip every proc whose `returncode is not None`.
  - The R2-M1 property still holds: a crashed part's leftovers are killed at its EOF, or at `finally` while its
    leader is still unreaped.

### L2: Low · fix-induced · lock-cases. No case covers the `PermissionError` arm, and it is reachable
- **File:** scripts/ci-capacity.py:2353.
- **Evidence:**
  - Measured on this Mac: `Popen(['true'], start_new_session=True)`, then `killpg` before the reap, raises
    `PermissionError` errno 1. Darwin's answer for a group whose only member is a zombie is EPERM.
  - The fold made that state reachable. A stop or timeout reaches `finally` while a part has exited unreaped,
    and the old code never signalled such a leader.
  - Mutant M4 (catch only `ProcessLookupError`) passes t4e 2/2. A regression would raise out of `finally` and
    mask the stop's own exception.
  - The manifest's "a group already gone" mutant keeps `PermissionError` and drops `ProcessLookupError`, so it
    covers the other arm only.
- **Fix:** add a t4e case where `Popen(['true'], start_new_session=True)` has exited and is NOT reaped, then
  `safe(_end_groups, [p])` must be `None`. Add the matching manifest mutation.

### L3: Low · not fix-induced · parallel-parts. Deleting the `_end_groups` call in `_self_test_parts` survives
- **File:** scripts/ci-capacity.py:2343.
- **Evidence:** M5 gives 606/606 pass. The fold itself says this. It is a real gap, though harmless to verdicts:
  without the call, an early stop or a timeout leaves the remaining parts, and anything a crashed part
  started, running after the parent returns. The old inline loop was equally uncovered.
- **Fix:** let `_self_test_parts` take the part list and the child argv as parameters, defaulting to today's
  values. Add a case that runs it on one stub part, a child that starts a `sleep` in its group, relays one
  failing named case under a stop, and exits. Assert that the `sleep` is gone when the function returns. If
  that is too costly for round 3, FILE it.

## Not findings (noted)
- **Availability.** Every uncounted push now takes the lock, including a first push with no PR, a tag and a
  delete. The extra cost is one lock wait and a second runs+PRs read. A gh outage already gives CANNOT RUN
  before the lock, because `_reserve` reads both there, so availability does not get worse. Lock contention
  adds latency only up to `LOCK_DEADLINE_S`.

## Commands

| Command | rc | Note |
|---|---|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 | 606/606, 10.2 s real alone |
| `python3 scripts/check-plan-code.py --self-test` | 1 | 602/605. The 3 FAILs are all "node_modules/… is missing": the review worktree has no `node_modules`. This is ENVIRONMENTAL and not from this diff, so treat those 3 cases as NOT RUN here |
| `python3 scripts/sweep-costs.py --fit` | 0 | 43 shards. FITS: schedule 7590/7680 s (1% spare), other 3825/4080 s |

## NOT RUN
- The 3 `check-plan-code.py --self-test` cases that need `node_modules` in the tree.
- `--mutate` for the manifest. I did not run the harness sweep. My own five hand-made mutants are above.
- Linux CI behaviour of `killpg` (EPERM vs ESRCH) for zombie-only groups. Measured on Darwin only.
- The hook wrapper's rc and override behaviour (Task 5, not built).

VERDICT: CONVERGED
