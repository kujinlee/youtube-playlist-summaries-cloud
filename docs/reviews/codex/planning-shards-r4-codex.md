<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MAJOR — [sweep-costs.py:480](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/planning-shards-1071/scripts/sweep-costs.py:480), `ci_sweep_shape` and `fit` — claims B and E**

The record comparison does not establish that the matrix used the count and list the planner produced. An edit to [ci.yml:1327](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/planning-shards-1071/.github/workflows/ci.yml:1327) can replace the plan job’s exposed outputs with:

```yaml
count: 1
shards: '[1]'
```

The planner still calculates 120 for the full pool, but one shard starts. It partitions the entire pool as one shard, so a successful one-shard run can leave `mutation-sweep-complete` green. More practically, the full sweep can time out: `fit` still prices 120 shards and accepts this workflow.

I tested that edited workflow text with `ci_sweep_shape`; it returned the normal limits and seed counts. I also passed `check_records` one complete record with `total: 1` and planned count `"1"`; it returned no problems. These are local function results, not a GitHub run.

The removed plan-output mutation covered a real relationship: the replacement records check trusts the exposed count, so it cannot detect both outputs changing together. Restore a check that connects the matrix and aggregate to the planner’s actual outputs, or provide an independent runtime attestation of the planner’s count and list. Ensure `fit` prices the count the full sweep will actually start.

## Held

**A.** A repository search outside review documents found no remaining `sweep_ceiling`, `shard_ceiling`, `SWEEP_MATRIX`, `PLAN_ARG`, `PLAN_LIST`, or environment `SHARD_CEILING`. The Python constant and references to it remain as intended.

**B.** The record reader compares valid records’ totals with `PLANNED`, detects missing and duplicate records, and runs on pull requests and dispatched full sweeps. CX-1 shows the limit of that comparison: it trusts the exposed plan output.

**C.** With an empty sample key and a changed list containing `scripts/sweep-red-alert.py`, the workflow-form command succeeded and wrote a plan for 2,794 selected mutations. With the changed file missing, it succeeded and planned the full 10,891-mutation pool. Both wrote 120 shards; neither measured mutations.

**D.** On the committed workflow, code inspection found that a failed or cancelled plan causes the dependent sweep to be skipped; the aggregate rejects a non-success sweep result. It rejects an empty or malformed count, and record validation rejects missing, incomplete, duplicate, inconsistent, or malformed records. The matrix uses `fromJSON` for the list. I found no demonstrated route in the committed workflow to a green or skipped pull-request aggregate with a selected mutation unrun.

**E.** The seven removed mutation entries target deleted reader or argument-validation code. The revised growth rows describe the remaining entries, but CX-1 means deletion of the plan-output mutation also removed coverage of a still-relevant relationship.

## Not checked

**A.** Historical review documents were excluded from the name search; they necessarily discuss the deleted names.

**B.** I did not run GitHub Actions. CX-1’s green outcome is conditional on the one-shard sweep finishing successfully.

**C.** I did not run a measuring mutation command or a full shard.

**D.** GitHub’s actual matrix evaluation, cancellation behavior, and failed-jobs-only rerun artifact behavior were not exercised. In particular, the correctness of reusing and overwriting records across attempts remains dependent on GitHub Actions behavior.

**E.** I did not measure the wall-clock cost of the remaining mutation entries or rerun the mutation suites.

## Loosening answers
LOOSENING-CHECK cd6648200217: not a loosening
LOOSENING-CHECK 97454e0febc6: finding: a missing or malformed sweep matrix is counted using the supplied ceiling
LOOSENING-CHECK 481d0d6c42ca: finding: a missing or malformed sweep matrix is counted using the supplied ceiling
LOOSENING-CHECK 70e0788a062e: not a loosening
LOOSENING-CHECK f8319fbd5651: not a loosening
LOOSENING-CHECK ef0d5a88abe7: not a loosening
LOOSENING-CHECK a07741e6b959: finding: a dynamic list whose plan output is malformed is accepted by the static shape reader
LOOSENING-CHECK be588beceb05: finding: a dynamic list whose plan output is not 1 through N is accepted by the static shape reader
LOOSENING-CHECK 78de793b88d3: finding: a dynamic list whose plan output is not 1 through N is accepted by the static shape reader
LOOSENING-CHECK 82ddff470088: finding: a dynamic list whose plan output is not 1 through N is accepted by the static shape reader
LOOSENING-CHECK 3eacd15bca27: not a loosening
LOOSENING-CHECK 81b4bc66df0c: finding: the shape reader accepts an exposed one-shard plan while fit prices the ceiling
LOOSENING-CHECK c9eb10b09358: finding: fit prices the ceiling when the workflow exposes a different shard count
LOOSENING-CHECK af79ed8184c1: finding: fit prices the ceiling when the workflow exposes a different shard count
LOOSENING-CHECK 529928359168: finding: fit prices the ceiling when the workflow exposes a different shard count
LOOSENING-CHECK 79eaec35f36e: not a loosening
LOOSENING-CHECK 66bdf7838c35: not a loosening
LOOSENING-CHECK 6b41578892aa: not a loosening
LOOSENING-CHECK 66757dc2c851: not a loosening
LOOSENING-CHECK f6e92d7a6cd4: not a loosening
LOOSENING-CHECK 30944278c7f5: not a loosening
VERDICT: NOT CONVERGED
