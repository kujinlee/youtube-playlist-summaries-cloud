<!-- codex-review: model=gpt-6.1-terra effort=high -->

Reviewed head: dd2a5f39a5cf5ea3d72cdff9761a958905de25bc

## Findings

None.

## Verification

- Searched the repository, including hidden files, for `120`, `122`, `132`, `134`, `SHARD_CEILING`, and shard, job, matrix, ceiling, wave, slot, artifact and retention references. I excluded Git internals and installed dependencies from the source search. I found no unchanged active dependency on 120 shards or 122 heavy jobs. Remaining relevant references include dated measurements and the completed historical backlog #1071 row. The required check is `mutation-sweep-complete`; shard artifacts use the job index and a seven-day retention period.
- `sweep-costs.py --fit` reproduced the schedule estimates **8090 → 7672 s** and other-event estimates **4075 → 3866 s**. The worst shard is **1955 → 1810 s**. Summing the partition estimates gives **231,326 → 233,575 machine-seconds**, an increase of 0.97%. The manifest contains 10,960 mutations in both versions.
- The matrix grows from 120 to 132, below 256. Nightly parallelism remains 12, so the full sweep grows from 10 to 11 waves. A 12-slot queue model using two seeds, 1.44 slowdown and 35 seconds overhead per shard produced **939.1 → 946.3 minutes**; this is a model, not measured CI time.
- Real pull-request selections planned as follows before → after: `docs/backlog.md` **30 → 30**, a keyed `docs/dev-process.md` plus `scripts/fixture_git.py` selection **75 → 75**, `scripts/ci-capacity.json` **117 → 129**, `scripts/ci-capacity.py` **119 → 132**, and `scripts/batch-ci.py` **120 → 131**. Thus the original brief’s claim that only plans already at the ceiling change is false, as round 1 found. The backlog’s “about a tenth” is a rough description, not a general bound: directly planning the real `ci-capacity.py` manifest alone gave **98 → 123**; I did not establish a changed-file selection that produces exactly that pool.
- Capacity calculation returned **122 → 134** heavy jobs. With the one-heavy-run limit, both versions admitted a counted start with none in flight and refused it with one in flight. The head’s capacity self-test part passed **311/311**. Applying its manifest’s table-drift fault made both the stale-table and renamed ceiling cases fail; restoring the old table value made four cases fail.
- The planner self-test passed **739/739** with copied dependencies. For the `_DS` fixture, `scripts/NOTES.md` selected the whole manifest with rule 7 active and exactly the six named targets with its shared threshold disabled. `docs/features.md` also selected the three `docs` quoters, supporting the corrected comment.
- The round 1 coordinator’s two substantive conclusions are supported by these checks. Its cited 939 → 946 minute nightly model is reproducible under the stated assumptions.
- **NOT RUN:** a mutation sweep, live CI timing, GitHub queries, or an exhaustive survey of all possible pull-request selections.

## Loosening answers
LOOSENING-CHECK 8615f10d0645: not a loosening
LOOSENING-CHECK aa4a6b87d120: not a loosening
LOOSENING-CHECK 81e6f1c1c230: not a loosening
VERDICT: CONVERGED
