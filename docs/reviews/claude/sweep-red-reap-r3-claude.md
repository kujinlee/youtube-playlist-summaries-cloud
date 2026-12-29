Reviewed head: b54dd8b98d1033ba5433c3e237f73a36035549d4

Branch sweep-red-reap. Claude half, round 3.

## Findings

None.

## Held

1. **Scope of the fold.** Under `scripts/`, `09361eed8..b54dd8b98` changes two lines of `scripts/sweep-costs.json`, one figure in each: 27.0 to 26.9 and 52.5 to 52.6. No price, code or mutation changed.

2. **The figures.** Recomputed with my own script from the shard logs, fractions of a second kept, nightly gaps halved, only shards whose one control is the named script. In every shard my count equals the count its own verdict line states.

   | Run and script | Shards | Mutations | Mean | Median | Shard means |
   |---|---:|---:|---:|---:|---:|
   | 52481641739, check-plan-code | 10 | 530 | 52.009 s | 52.579 s | 42.505 to 60.229 s |
   | 52481641739, check-explain-waves | 12 | 360 | 25.761 s | not in the note | not in the note |
   | 52453800481, check-explain-waves | 13 | 338 | 26.800 s | 26.928 s | 21.618 to 32.273 s |

   Every figure the two notes state about these runs agrees after rounding: 530, 10, 52.0, 52.6, 42.5 to 60.2; 360, 25.8; 338, 13, 26.9, 26.8, 32.3. The slowest shard mean, 32.3 s, is under 27 x 1.44 = 38.9 s.

3. **Agreement of the records.** The table holds 57 and 27 s. The growth row: 572 mutations, a control and a re-control, 574 x 22 = 12628 s. For check-explain-waves 388 x 34 = 13192 s, and 13192 - 12628 = 564 s, as stated. Row 1108 gives 57 and 27 s, and its "52 s a seed" is the nightly mean of 52.0 s.

4. **The round 2 ruling.** Its statements hold. `means.py` matches the timestamp without its fraction. The same calculation without fractions gives the old medians, 27.0 and 52.5 s, so that is the cause; the shift is 0.07 and 0.08 s. Round 1's Claude half did give 26.9 and 52.6 s. Both old medians were already in the notes at `f33709777`.

5. **The gates**, run from the worktree, all rc 0:
   - `check-plan-code.py --anchors .`: 126 manifests, 11281 entries.
   - `sweep-costs.py --fit`: worst shard 1955 s; 8090 of 8280 s and 4075 of 4080 s.
   - `check-sweep-growth.py --base origin/master`: growth 12,628.0 s, allowance 12628 s; prediction 236,483.4 to 235,919.4 s.

## Not checked

- PR #817's own shard logs. Its medians of 61 and 52 s (shards 31 and 34), and shard 11's 70 and 99 s, were compared only with `docs/reviews/claude/explain-w3-checkers-join45-r4-claude.md`, where they agree.
- Row 1108's "Fails if" condition, the median over a whole pull request sweep of `check-plan-code.py`.
- The mutation fix in `scripts/mutations/suite_parts.json`: unchanged since round 1, not run again.
- That the pull request will have the number 823.

VERDICT: CONVERGED
