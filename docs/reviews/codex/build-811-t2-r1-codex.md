<!-- codex-review: model=gpt-6.1-terra -->

**Finding — Medium: the tests do not prove that the recent query adds runs.** In [ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t2-r1-cx/scripts/ci-capacity.py:997), the row 5 fixture puts run 7 in both the recent and `in_progress` answers. Both row 5 assertions therefore pass even if `gh_runs` discards the recent answer entirely. I changed `return _union(inflight, recent)` to `return _union(inflight, [])` in memory: the suite still passed **144/144, rc 0**. Add a recent-only in-flight run to the fixture and a manifest mutation that discards the recent result.

**Finding — Medium: the open-PR query’s state is untested.** At [ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t2-r1-cx/scripts/ci-capacity.py:474), changing `--state open` to `--state closed` in memory left the suite at **144/144, rc 0**. That would return closed PRs instead of the open PRs needed by later classification. Assert the PR query’s state in the argv test and add a mutation for it.

| Check | rc | Result |
|---|---:|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 | 144/144 passed |
| Requested mutation sweep | 1 | **NOT RUN**: `node_modules/typescript` and `node_modules/markdown-it` are missing; harness produced no verdict |
| `python3 scripts/check-fixture-variation.py --self-test` | 0 | 67/67 passed |
| In-memory recent-result mutation | 0 | Survived |
| In-memory PR-state mutation | 0 | Survived |

Through the injected `--status` seam, non-zero exit, malformed JSON, a partial row, empty stdout, a rate-limit error, and missing `gh` each returned **2** with `CANNOT RUN` and `NOT RUN`. A valid `[]` returned **0** and a zero count, as the plan specifies. A timed-out child returned **2** in 0.12 seconds with a 0.1-second deadline. The existing self-test also passed its process-group grandchild termination check; the runner allows up to two additional one-second cleanup waits after the deadline.

The two fixture exemptions are scoped to `ci-capacity.py` and correspond to parameters no Task 2 mode reads. The growth row describes the 19 mutations present in the Task 2 commit; the later Task 1 fold adds entries, so that count no longer describes the branch tip.

**NOT RUN:** the requested manifest sweep and its per-entry attribution, because dependencies are missing.

VERDICT: NOT CONVERGED
