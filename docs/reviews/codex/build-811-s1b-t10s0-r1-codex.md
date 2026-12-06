<!-- codex-review: model=gpt-6.1-terra -->

**HIGH — An incomplete probe can read `HELD` and cause a false PASS.** In [scripts/ci-capacity.py:2964](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-s1b-t10s0-r1cx/scripts/ci-capacity.py:2964), `overlap_report` treats the last views as final without checking either run’s `status`. A run can still be `in_progress` after its currently listed jobs have completed, while later jobs have yet to appear. With a prior NOJOB sample and non-overlapping timestamps for the listed jobs, the reader prints `HELD`. The spec requires a poll that ended before both runs completed to be inconclusive.

Reproduction: `python3 scripts/ci-capacity.py --overlap-verdict /tmp/review-811-probes/timeout.jsonl` returned `HELD` with rc 0, although LATE’s final status is `in_progress`.

| Probe log | Expected | Observed |
|---|---|---|
| `timeout.jsonl`: LATE still in progress, listed jobs completed | INCONCLUSIVE | **HELD** |
| `mixed.jsonl`: NOJOB and QUEUED in-window samples | INCONCLUSIVE | INCONCLUSIVE |
| `timestamp.jsonl`: NOJOB sample but LATE starts one second before EARLY ends | OVERLAPPED | OVERLAPPED |
| `final_window.jsonl`: completed final views after one NOJOB sample | HELD | HELD |

Each probe was run with `python3 scripts/ci-capacity.py --overlap-verdict /tmp/review-811-probes/<name>.jsonl`. The full `python3 scripts/ci-capacity.py --self-test` passed 716/716 with rc 0; `--self-test --part t12` passed 240/240 with rc 0. The row 12 lookup test compares against a literal table.

## Loosening answers
LOOSENING-CHECK 6cc8c26470f0: not a loosening
VERDICT: NOT CONVERGED
