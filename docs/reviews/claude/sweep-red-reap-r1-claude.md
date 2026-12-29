Reviewed head: f337097772508e2dfbf5c38c7d26df58af44e375

Branch sweep-red-reap, base f50b8e55d. Claude half, round 1.

## What was run

| Command | Result |
|---|---|
| `suite_parts.py --self-test` (macOS) | rc 0, 54/54 |
| `check-plan-code.py --anchors .` | rc 0, 126 manifests, 11281 entries, each anchor resolves once |
| `sweep-costs.py --fit` | rc 0, worst shard 1955 s; schedule 8090 of 8280 s, other 4075 of 4080 s |
| `check-sweep-growth.py --base origin/master` | rc 0, growth 12,628.0 s, allowance 12628 s; prediction 236,483.4 -> 235,919.4 s |
| `sweep-costs.py --fit` on a copy of origin/master | rc 0, the same worst shard, 1955 s, and the same margins |

Variants of `suite_parts.py`, built on a copy from the manifest's own two edits:

| Variant | Linux container (python:3.13, `--init`) | macOS |
|---|---|---|
| unchanged | 54/54, 16 s | 54/54 |
| only `END_S = 0.2` | 54/54, 15 s | 54/54, 12 s |
| both edits (the mutation) | cases 32, 33, 54 red, 18 s | the same three red, 12 s |
| no reaping, `END_S = 1.0` | the same three red, 58 s | not run |
| no reaping, `END_S = 5.0` (the old mutation) | not run; see Held, point 1 | the same three red, 12 s |
| both edits, 1 CPU and 8 busy loops | the same three red, 77 s | not run |

The changed entry was also run alone through the harness's own `run_mutations` in the Linux container, under hash seeds 0 and 942034200: `caught: True`, `attributed: True`, no report line.

The prices were recomputed from the shard logs with my own script (gap between progress lines, divided by the number of seeds).

## Findings

### CL-1 (MINOR) The mutation counts and some control figures in the two new price notes are not those of the logs

File: `scripts/sweep-costs.json`, the `sources` notes of `check-explain-waves.py` (line 9) and `check-plan-code.py` (line 20).

What happens: the notes say how many mutations the named shards ran. The logs hold more.

| Run and target | The note | The logs, shards that swept only this script |
|---|---|---|
| 52481641739, check-plan-code | 499 in 10 shards; mean 52.1, median 52.5; control 51.8, re-control 52.0 | 530 (10 x 53); mean 52.0, median 52.6; control mean 52.4 / median 53.3, re-control mean 52.9 / median 53.3; shard means 42.5 to 60.2 |
| 52481641739, check-explain-waves | mean 25.8 over 358 | mean 25.8 over 360 (12 x 30) |
| 52453800481, check-explain-waves | 336 in 13 shards; median 27.0, mean 26.8; controls 27.0, re-controls 26.0 | 338 (13 x 26); median 26.9, mean 26.8; controls median 27.5, re-controls median 26.4 |

Evidence: each of those shards' verdict lines gives its own count, for example `53 mutation(s), 53 killed ... shard 30 of 132`. 31 of 530 mutations are missing from the first figure. I did not find the cause; a parser that skips some progress lines would do it.

Why it is only Minor: the means move by 0.1 s at most, so both prices, 57 s and 27 s, stand.

Exact fix: in the check-plan-code note write "ran 530 of its mutations in 10 shards of their own at mean 52.0 s a seed, median 52.6 s, control 52.4 s, re-control 52.9 s (means), shard means 42.5 to 60.2 s". In the check-explain-waves note write "ran 338 of its mutations at median 26.9 s, mean 26.8 s, controls 27.5 s, re-controls 26.4 s (medians)" and "over 360".

## Held

1. **The cause.** Without the reaping the run took 18 s at `END_S = 0.2` and 58 s at 1.0, so about 50 waits of the full time. That predicts about 258 s at 5.0, over the 241.8 s limit: slow, not hung. In the nightly's log both seeds ran into the limit (484 s for the entry). The missing reaping makes the red, not the shorter wait: the shorter wait alone is 54/54 on both systems. Case 32 reads `returncode`, which stays None when nothing reaps, whatever the wait is, so load cannot turn it green; it stayed red on 1 CPU with 8 busy loops.
2. **The place of the fix.** The unchanged code reaps before its last loop, so a zombie leader does not hold it up; the unchanged suite takes 16 to 17 s on Linux, with and without an init process. I found no defect of `_end` that the change hides.
3. **Other slow entries.** The slowest others in the nightly, a seed: "records are read only once the part has exited" 92.0 s, "a part's stdout is its record pipe" 65.1 s, "a part does not watch for its starter" 62.0 s, "the end of a part is taken from its pipe" 51.9 s. The limit was 241.8 s, and it grows with the control's time. None is near it.
4. **Attribution.** The rule asks that the named case be red exactly once by its exact name; other red cases are allowed. Two edits do not change that. Confirmed by the `run_mutations` run above.
5. **The shards.** Under the new table a shard holds at most 70 check-explain-waves mutations. At the slowest shard mean seen (32.7 s) that is about 2350 s a seed: about 2410 of 4080 s for one seed, 4770 of 8280 s for two. For check-plan-code it is 32 mutations at 60.2 s, about 2050 s a seed. No such shard is likely to run out. The 5 s margin of the one-seed fit is the same on master, so this change did not make it.
6. **The growth row.** 572 mutations, a control and a re-control, 574 x 22 = 12628 s. For check-explain-waves 388 x 34 = 13192 s; the difference is the 564 s it states.
7. **The older figures.** The medians of 61 and 52 s (shards 31 and 34) and shard 11's 70 and 99 s agree with the round 4 review of PR #817, `docs/reviews/claude/explain-w3-checkers-join45-r4-claude.md`.

## Not checked

- PR #817's own shard logs. The CI capacity hook refused the call that would have fetched them, so its medians were compared only with the earlier review. The "Fails if" of row 1108, which asks for the median over a whole sweep of the script, was therefore not tested beyond shards 31 and 34.
- The old mutation at `END_S = 5.0` run to its end on Linux; the 258 s is an extrapolation from two points.
- The mutation on a real GitHub runner, and the whole manifest.
- That the pull request will have the number 823, as row 1108 says.

VERDICT: CONVERGED
