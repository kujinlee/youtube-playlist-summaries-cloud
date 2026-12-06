<!-- codex-review: model=gpt-6.1-terra -->

Reviewed head: 51dda8ba2a60471b25a31d106870e801e773bace

- **BLOCKER — [scripts/check-stalled-work.py:1017](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t8-r2/scripts/check-stalled-work.py:1017): the hook’s count can differ from the gate’s.** With an injected recent heavy run whose status is `new_status` and empty results for the five known-status queries, `heavy_in_flight(gh_runs(...))` returned **1**, while `heavy_in_flight(gh_in_flight(...))` returned **0**. The hook therefore can report no overload while the gate counts runs toward capacity. The module documents this bound, but it conflicts with the review’s count-agreement requirement. Use a count source that includes the gate’s recent-run coverage, within the deadline.

- **BLOCKER — [scripts/check-stalled-work.py:315](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t8-r2/scripts/check-stalled-work.py:315): cleanup can take the hook past its overall deadline.** With `--deadline 1`, a stub `gh` whose child escaped the process group and held the pipes caused `hook_output` to return after **1.52 seconds**. The direct child was killed, but the one-second drain wait extended beyond the overall deadline. Bound cleanup by the remaining overall budget and avoid waiting on inherited pipes past it.

- **LOW — [scripts/check-stalled-work.py:1037](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t8-r2/scripts/check-stalled-work.py:1037): the reported age is not necessarily the age of continuous overload.** At limit 1, suppose A and B overlap from t=10, A finishes as C starts at t=90, and the snapshot is at t=100. The current B and C creation times produce age **10**, although the limit has continuously been exceeded for **90**. Current in-flight creation times cannot establish that history. Track the transition or describe the value as an estimate based on currently running runs.

| Probe | Input → observed output |
|---|---|
| Unread count | The 272-case self-test passed its injected rc 1, malformed JSON, full-page and deadline checks, including the hook’s unread note. |
| Keep order | The self-test passed queued-older versus running-newer, 24 listing orders with tied times, and limit 2 with three runs. |
| Deadline | Escaped pipe-holding child, 1-second budget → hook returned in 1.52 seconds; see blocker. |
| Age | Runs B and C created at t=10 and t=90 after continuous overload began at t=10 → computed age 10 at t=100. |
| Hook cap | The self-test passed eight older DIRTY-NO-CI items plus OVER-CAPACITY. |
| Wiring | The self-test’s stub-`gh` case passed for `main --hook`, `main`, `run`, and `hook_output` with default `runs`. |
| Mutation anchors | 7,856 anchors inspected → each occurred exactly once; stalled-work mutation file contains 170 entries. |
| Shards and cost | Matrix contains 63 shards, capacity table and row-9 checks say 64 jobs, and the fit check passed. The changed growth-row arithmetic evaluates to 569 seconds. |

Requested commands:

| Command | Result |
|---|---|
| `python3 scripts/check-stalled-work.py --self-test` | 272/272 passed; individual rc was not captured. |
| `python3 scripts/ci-capacity.py --self-test` | 681/681 passed; individual rc was not captured. |
| `python3 scripts/check-selftest-counts.py --only scripts/check-stalled-work.py` | rc 0 |
| `python3 scripts/check-fixture-variation.py` | rc 0 |
| `python3 scripts/sweep-costs.py --fit` | rc 0 |

**NOT RUN:** Independent executions of the 11 new mutations and the 12 expanded-expectation mutations; their recorded kill attribution and whether each original case still kills its mutant remain unverified. Independent ordering probes for limit 3 and the full unread-note matrix beside stalled items were also not completed. The real `gh` was not invoked.

## Loosening answers
LOOSENING-CHECK c5557666c2f2: not a loosening
LOOSENING-CHECK 6d47c7733819: not a loosening
LOOSENING-CHECK 464d3ef6f359: not a loosening
LOOSENING-CHECK 2916f895e568: not a loosening
LOOSENING-CHECK d9c18d673c14: not a loosening
LOOSENING-CHECK b1e4d92136c9: not a loosening
LOOSENING-CHECK 2f36ce45b038: not a loosening
LOOSENING-CHECK 8f5bfa25a5a9: not a loosening
LOOSENING-CHECK b195285352f6: not a loosening
LOOSENING-CHECK 0aa2979b4ef2: not a loosening
LOOSENING-CHECK fbcc50f64ec7: not a loosening
LOOSENING-CHECK 3a0627564bc6: not a loosening
VERDICT: NOT CONVERGED
