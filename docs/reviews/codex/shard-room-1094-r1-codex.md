<!-- codex-review: model=gpt-6.1-terra effort=high -->

Reviewed head: 8cab979c39fe52e5123282cfe6164a017c40ede7

## Findings

None.

## Verification

- Searched the archived repository, including hidden files, for `120`, `122`, `132`, `134`, `SHARD_CEILING`, `heavy_jobs_per_heavy_run`, and `planned_shards`, and for shard/job references near the old counts. The remaining relevant 120-shard references describe historical measurements. I found no unchanged active dependency on 120 shards or 122 jobs.
- `sweep-costs.py --fit` reproduced **8,090 → 7,672 seconds** for the scheduled job and **4,075 → 3,866 seconds** for other events. These are per-job deadline estimates, not total workflow durations. The predicted worst shard changes from 1,955 to 1,810 seconds. Partition estimates total 231,326 → 233,575 machine-seconds, an increase of approximately **0.97%**.
- The matrix grows from 120 to 132, below its 256-job limit. At nightly parallelism 12, that is 10 → 11 waves. A simplified two-seed, 12-slot queue simulation estimated total elapsed time at 38,885 → 39,163 seconds; it excludes setup, slowdown and tail overhead.
- A 52-mutation selection planned **1 → 1** shard. A 1,189-mutation selection planned **110 → 130**, with its predicted slowest shard improving from **920 → 805 seconds**. The full pool planned **120 → 132**.
- Capacity arithmetic returned **122 → 134** jobs, with the nightly cap still 12. With a limit of one heavy run, an empty gate admitted a run and an existing heavy run caused the next to be refused in both versions.
- The capacity `t12` self-test passed **311/311**. In a copy-only trial, the manifest’s table-drift mutation caused both the stale-table and renamed ceiling cases to fail. The `_DS` fixture returned the whole manifest with rule 7 active and exactly the six named targets with its shared threshold disabled, supporting the corrected comment.
- The planner self-test in the archive passed **736/739**; the three failures were missing `node_modules` staging dependencies. A rerun after copying dependencies was interrupted before completion, so a complete passing run is **NOT RUN**. A full mutation sweep and live CI timing are **NOT RUN**.

## Loosening answers
LOOSENING-CHECK 8615f10d0645: not a loosening
LOOSENING-CHECK aa4a6b87d120: not a loosening
LOOSENING-CHECK 81e6f1c1c230: not a loosening
VERDICT: CONVERGED
