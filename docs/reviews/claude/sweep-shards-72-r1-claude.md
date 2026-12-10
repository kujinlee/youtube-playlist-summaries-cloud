Reviewed head: 1e93b48080d3d1d4ccc15a3517cef84330f68ddd
CODEX GAP: Codex returned a silent no-op on every model; this Claude review is the adversarial fallback.

# sweep-shards-72, round 1: adversarial review (Claude, standing in for Codex)

Subject: `git diff origin/master...HEAD` (one commit, 4 files). The mutation sweep goes from 69 to 80 shards
(`.github/workflows/ci.yml`), `heavy_jobs_per_heavy_run` goes from 70 to 81 (`scripts/ci-capacity.json`), and the row-9
self-test cases in `scripts/ci-capacity.py` plus one mutation expect in `scripts/mutations/ci-capacity.json` change to match.

Mandate: try to show that this is wrong or incomplete. I could not find a defect. Only LOW observations follow.

## What I ran (worktree at the reviewed head unless noted)

| Check | Result |
|---|---|
| `python3 scripts/sweep-costs.py --fit` | FITS. 80 shards, worst shard 1660 s. Schedule 7241 s of 7980 s (9% spare). Other events 3650 s of 4080 s (11% spare) |
| `--fit` on a scratch copy with the list cut to 69 | 7958 s of 7980 s, 0% spare. This matches the commit's claim |
| `--fit` on a scratch copy with the list cut to 79 | 7377 s, 8% spare. This matches "79 left 552-591 s" once the commit's assumed +1000 s of growth is added |
| `python3 scripts/ci-capacity.py --self-test` | 899/899, rc 0 (66 s) |
| All-manifest anchor resolve: `check-plan-code.anchor_problems` over every `scripts/mutations/*.json` (113 manifests, 8226 entries) | 0 problems. (`--anchors` is not a flag of `check-plan-code.py`, so I called the harness's own function) |
| `python3 scripts/check-ratchet-contract.py` | OK, rc 0 |
| `python3 scripts/check-docs.py` | Documentation integrity OK, rc 0 |
| `python3 scripts/check-selftest-counts.py --only ci-capacity.py` | verified, rc 0 |
| `python3 scripts/check-sweep-growth.py` | growth 0.0 s, OK. The change adds no mutations and no price |
| The changed-expect mutation, "the 64 check reads the table's own value on both sides", applied on a scratch `git archive` copy outside the repository | The self-test went red, 897/899. FAIL `row 9: a shard added to ci.yml's list is drift on the 81` (the expect, an exact match) and FAIL `row 9: a table whose 81 became 82 ...`. It dies by its named case |

## Every place that encodes the count

- `ci.yml` shard list: 80 entries (1..80). CI derives N from `strategy.job-total` (ci.yml:1679 `SHARD_TOTAL`), so no
  hand-written denominator exists that could go stale.
- `ci-capacity.json` 81 = verify + 80. `ci_job_names` is still exactly `verify, mutation-sweep, mutation-sweep-complete`,
  so no other heavy job was missed. The table's only consumer is `table_drift` (ci-capacity.py:881), an exact-equality
  drift check, and the self-test's live drift case passes against the real ci.yml.
- `sweep-costs.py` reads the list from ci.yml (it printed "80 shards"). It has no copy of its own.
- The schedule cap (`max-parallel` 12) is unchanged. The table's `the nightly sweep: jobs_at_once` and its drift case
  still agree (self-test green). `runner_slots` 20 is unchanged and correct.
- `check-merge-ready.py` pins the `&sweep-limit` line (unchanged) and the max-parallel line (unchanged). It does not pin
  the shard list.
- A grep for `69`/`70` near shard, heavy, sweep, job, slot, wave or matrix across scripts, workflows, hooks and docs
  (excluding docs/reviews) found only historical prose (backlog.md:876 "moved the sweep to 69 shards", which is a
  dated record), the unrelated `&sweep-limit` 70-minute PR timeout, and fixtures. No live stale copy.

## Timeouts and wall clock

- Per-job `timeout-minutes` (135 schedule, 70 otherwise) is unchanged. Each shard gets shorter, and both fits gain
  headroom.
- Queued time is not charged to a job's timeout, so the extra wave cannot time out a shard.
- Nightly wall clock with the 12-wide cap, approximated as waves x worst shard:
  - At 69 shards: 6 waves x 1909 s = 11,454 s of priced work.
  - At 80 shards: 7 waves x 1660 s = 11,620 s (+1.4%), plus one extra wave of fixed per-job setup (checkout, `npm ci`).
  - Real-time factor (2 seeds, slowdown): about 6.5 h either way, so +3-5 min. The commit's "about the same" holds.
  - Nothing in the repository bounds the run's total wall time tightly. The nearest is `session-state.py`'s 36 h
    no-green-sweep flag.
- PR CI: `max-parallel` 256 means a full PR sweep puts 81 jobs on 20 slots, which is 4 shard waves at both 69 and 80.
  No regression.

## Is this a loosening of a gate?

No, for three reasons:
1. Every mutation still runs under both seeds on the schedule. The cut is a pure partition by `job-total`, and
   `anchor_problems` shows all 8226 entries bound.
2. No budget, timeout, cap, drift rule or expect was weakened. The drift check stays exact-equality, and the changed
   expect still kills its mutation (shown above).
3. The change raises the `--fit` margin from 0% to 9%, which makes the budget gate harder to trip, not easier to pass
   dishonestly. `--fit` still goes red on growth exactly as before.

The only cost is 11 more heavy jobs per heavy run, accounted for in the table.

## Findings

**LOW-1: `ci-durations.py` has a 100-job single page, and this change brings CI runs closer to it.**
- Where: scripts/ci-durations.py:617 (`.../jobs?filter=latest&per_page=100`, then `page_is_whole` raises `CannotRun`
  on a truncated page).
- A ci.yml run now has 82 jobs (verify + 80 + mutation-sweep-complete), against 71 before.
- Failure scenario: two more bumps of this size (past 98 shards) and every PR's duration capture becomes CANNOT RUN
  until it paginates.
- It fails loudly, not silently, so it is not a defect today. It is a ceiling worth knowing before the next bump.

**LOW-2: the seventh wave is only two-thirds full.**
- Where: .github/workflows/ci.yml:1366 and :1592.
- 80 / 12 = 6.67, so the last nightly wave runs 8 of 12 slots.
- Any N from 81 to 84 costs the same 7 waves and buys more per-shard headroom. 84 would be the efficient point for
  the schedule, at a price of 3 more PR-CI jobs.
- Failure scenario: none. This is an observation about choosing N, not a defect. The commit's choice of the smallest
  N meeting its stated ~600 s target is internally consistent and measured.

**LOW-3 (pre-existing, not introduced here): a stale mutation name.**
- Where: scripts/mutations/ci-capacity.json:67, `"the 64 check reads the table's own value on both sides"`.
- It still says 64 after the 66, 68, 69 and now 80 bumps.
- Failure scenario: a reader matching this name to the current count is misled. It is only a label (the expect string
  carries the binding), so leave it unless the name is touched for another reason, because renaming changes the
  mutation's identity in recorded results.

**LOW-4 (unverified attribution, prose only): one figure in the new comment.**
- Where: ci.yml:1589, "the first in-flight branch (+312 s of mutations) was reported not to (7994 s)".
- I could not reproduce 7994 s from this tree, because that branch's manifests are not here.
- It is worded as "reported", which is honest. No action is needed beyond keeping it worded that way.

No BLOCKER, HIGH or MEDIUM finding.

VERDICT: CONVERGED
