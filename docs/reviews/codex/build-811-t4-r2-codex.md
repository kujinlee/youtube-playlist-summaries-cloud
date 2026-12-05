<!-- codex-review: model=gpt-6.1-terra -->

- **BLOCKER — stale classification admits a start at capacity** ([scripts/ci-capacity.py:2133](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t4-r2-cx/scripts/ci-capacity.py:2133); fix-induced by `bf7990e3`). With an injected classifier, the pre-lock snapshot classified `git push origin feat` as non-counting because it had no PR. At the locked snapshot, a live `pr-create` reservation for `other` occupied the only slot, and a fresh classification of `feat` as a PR update counted. The hook returned `('ADMIT', [], [])`; calling the locked decision with the fresh classification returned `REFUSE`, naming the reservation and limit 1. The `needed` shortcut skips both fresh GitHub reads when no held `pr-create` names `feat`. Always refresh the facts needed to determine whether a potentially counting push counts under the lock; do not use the old classification and reservation branch intersection to skip that decision.

- **Medium — a crashed part leaves its lock holder running** ([scripts/ci-capacity.py:2341](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t4-r2-cx/scripts/ci-capacity.py:2341); fix-induced by the parallel split). In a scratch copy, inserting `os._exit(7)` immediately after row 17’s holder acquired its lock produced `[FAIL] part t4a finished: exit 7, 1 case(s) relayed, tally None: it crashed, and its cases past the last one relayed are NOT RUN` and `595/596 self-test cases passed`, rc 1. After the parent exited, `ps` showed the holder orphaned under PID 1, still sleeping with the lock open. Cleanup skips `killpg` once the part leader has exited. Kill every started part’s process group during cleanup even if its leader has exited, handling a missing group safely.

- **Low — workflow guidance still describes the old shard count as current** ([.github/workflows/ci.yml:1333](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t4-r2-cx/.github/workflows/ci.yml:1333); fix-induced by `22f4cb19`). The matrix contains 43 shards, but the concurrency explanation still says “38 uncapped shards” and calculates from 38. Update the current operational explanation and arithmetic for 43; preserve clearly identified historical measurements.

The round-1 reproductions gave these results; paths below are abbreviated:

| Input | rc | Observed output |
|---|---:|---|
| Regular file at `.git/concurrency` | 2 | `CANNOT RUN — the lock … cannot be opened` |
| Same, with `ALLOW_CI_OVER_CAPACITY=1` | 0 | The same NOT RUN message, followed by `admitted … no reservation was written` |
| Reservation `at: NaN` | 2 | `corrupt (a record of the wrong shape)`; names `--repair` |
| Reservation `at: Infinity` | 2 | `corrupt (a record of the wrong shape)`; names `--repair` |
| JSON nested 200,000 levels | 2 | `corrupt (nested too deeply)`; names `--repair` |
| `--ask rerun --run-id ²` | 1 | Usage message |
| Two corrupt files repaired at timestamp 12345 | 0, 0 | Archives `corrupt-12345` and `corrupt-12345-1` retained `first` and `second` respectively |
| Scratch mutation moves writes after lock release | 1 | Red: `both writes … while the lock is held: got [False, False], want [True, True]`; 600/601 |

The other scratch mutations were red: removing the lock returned rc 1, 597/601; making it shared returned rc 1, 599/601. The 2-second row-17 deadline is assigned in its test child; the production constant remains 15 seconds. The matrix, resource table, fit calculation and row-9 pins use 43 shards and 44 heavy jobs.

| Required command | rc |
|---|---:|
| `python3 scripts/ci-capacity.py --self-test` | 0 — 601/601 |
| `python3 scripts/check-plan-code.py --self-test` | 0 — 605/605 |
| `python3 scripts/sweep-costs.py --fit` | 0 — both budgets fit |

**NOT RUN**

- Full mutation sweep or an independent end-to-end early-stop routing audit.
- Exhaustive command-mode exception testing, process-kill timing cases, or Linux/CI testing.
- An actual GitHub transition between the two snapshots; the stale-read reproduction injected the classifications and locked reservation.

## Loosening answers
LOOSENING-CHECK dbb83d14a742: not a loosening
LOOSENING-CHECK da5adc394ce3: not a loosening
LOOSENING-CHECK 14004497619a: not a loosening
LOOSENING-CHECK d932c4a8d3af: not a loosening
LOOSENING-CHECK 42d137f987cc: not a loosening
LOOSENING-CHECK 670d1a52a551: not a loosening
LOOSENING-CHECK 882b1cd1a561: not a loosening
LOOSENING-CHECK 25d42173d589: not a loosening
LOOSENING-CHECK 4d4eb3d840e6: not a loosening
LOOSENING-CHECK d4b90557e033: not a loosening
LOOSENING-CHECK df8fec0daae7: not a loosening
LOOSENING-CHECK f96d2df8722a: not a loosening
LOOSENING-CHECK 007ab7e68816: not a loosening
LOOSENING-CHECK c7f9e84f9272: not a loosening
LOOSENING-CHECK 810275758ee2: not a loosening
VERDICT: NOT CONVERGED
