<!-- codex-review: model=gpt-6.1-terra -->

**HIGH — A completed-then-requeued LATE job can produce a false PASS.** In [scripts/ci-capacity.py:_in_window](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-s1b-t10s0-r2cx/scripts/ci-capacity.py:2878), a sample is discarded whenever EARLY has no job currently `in_progress`. If EARLY is between jobs while LATE is running, and LATE subsequently requeues and its final `startedAt` is rewritten, neither the sample nor the final timestamps retain evidence of that start. `/tmp/review811-probes/requeued.jsonl` has an earlier NOJOB sample, then EARLY queued and LATE `in_progress`, followed by final timestamps placing LATE after EARLY; it prints **HELD**. The evidence is insufficient for a PASS. **Pre-existing**: the fold did not change `_in_window`.

**MEDIUM — A skipped sample job is treated as a running job.** [scripts/ci-capacity.py:_sample_shape](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-s1b-t10s0-r2cx/scripts/ci-capacity.py:2865) treats every `completed` job as runner-started, including `conclusion: skipped`. The skipped-only LATE sample in `/tmp/review811-probes/skipped.jsonl` prints **OVERLAPPED**, although the job never ran and the final non-skipped timestamps do not overlap. **Fix-induced**: the fold changed sample classification to status without excluding skipped jobs.

**MEDIUM — Malformed job objects are accepted as waiting evidence.** [scripts/ci-capacity.py:overlap_report](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-s1b-t10s0-r2cx/scripts/ci-capacity.py:2971) validates that jobs are objects but not that they contain a valid status. `/tmp/review811-probes/malformed.jsonl` contains `jobs: [{}]` on line 2; it returns rc 0 and **INCONCLUSIVE**, rather than rc 2 naming that line. Unknown status strings are also classified as QUEUED, which can produce STARVED without evidence of a known waiting status. **Fix-induced** for the new status-based classification; acceptance of the malformed object was pre-existing.

**LOW — Two fold tests pass on the old code for ambient reasons.** [scripts/ci-capacity.py:_task10_cases](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-s1b-t10s0-r2cx/scripts/ci-capacity.py:7128) describes the EARLY waiting-window case as status-based, but `_in_window` already used job status before the fold. The non-final zero-time case at line 7145 also passes old code because it already derives timestamps from final views. These cases protect existing behavior but do not demonstrate the claimed change. **Fix-induced test coverage issue.**

The final-line calculation does exclude skipped jobs from both `E_end` and `L_start`; a final run with only skipped jobs is INCONCLUSIVE. The sampled real-shaped waiting jobs are accepted, and a view missing `jobs` returns rc 2 with its line number.

| Probe | Command | Result |
|---|---|---|
| Requeued LATE | `python3 scripts/ci-capacity.py --overlap-verdict /tmp/review811-probes/requeued.jsonl` | HELD, rc 0; false PASS |
| Skipped sample | Same command with `skipped.jsonl` | OVERLAPPED, rc 0 |
| Missing job status | Same command with `malformed.jsonl` | INCONCLUSIVE, rc 0 |
| Unknown job status | Same command with `unknown.jsonl` | INCONCLUSIVE, rc 0 |
| Only skipped final jobs | Same command with `zero.jsonl` | INCONCLUSIVE, rc 0 |
| Missing jobs list | Same command with `badview.jsonl` | CANNOT RUN naming line 2, rc 2 |

`python3 scripts/ci-capacity.py --self-test` passed **730/730**, rc 0. The Task 10 part passed **254/254**, rc 0.

## Loosening answers
LOOSENING-CHECK 6cc8c26470f0: not a loosening
VERDICT: NOT CONVERGED
