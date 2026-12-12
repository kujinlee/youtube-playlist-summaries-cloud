<!-- codex-review: model=gpt-6.1-terra -->

- **Medium — refresh coverage still assumes the current member is last.** Both successful refreshes are of the final member: PR 2 in the original batch and PR 15 in the new `[14, 15]` batch. At [batch-ci.py:1346](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-940-batch-ci-refresh/scripts/batch-ci.py:1346), a change that passes the last member’s record and view to `_refresh` would therefore agree with both fixtures, while targeting the wrong PR when an earlier member becomes DIRTY in a batch of three or more. A case refreshing a non-final member would distinguish those values.

The assertions distinguish PR 2 from PR 15 for the renewal message, bound branch, pushed SHA, and first parent. Static inspection indicates `renew(14)` and `bind("pr15", c)` would fail the respective PR 15 and PR 2 checks. The two listed mutants’ claimed individual failure cases were not rerun, so their exclusivity is unverified. The fixture builds PRs 14 and 15 from the then-current master and asserts its membership; I found no evidence that an earlier fixture’s residual state supplies the asserted values.

The manifest has 172 entries, and `check-sweep-growth.py` passed with 18.4 seconds of growth covered by the 19-second row. The full batch-ci self-test was not run, so the 244-case count was not independently verified. `check-fixture-variation.py` was interrupted before completion; its result is unverified. The rewritten exemption describes the two runtime values exercised, though the positional gap above remains.

## Loosening answers
LOOSENING-CHECK 0dbc3b7f1928: not a loosening
VERDICT: NOT CONVERGED
