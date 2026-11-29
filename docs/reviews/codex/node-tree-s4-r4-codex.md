<!-- codex-review: model=gpt-6.1-terra -->

No blocker found. The three flagged goals-page lines permit the already-approved Task 19 behavior: a nonempty tree with no document or ADR now renders bare nodes. An empty tree still fails.

Both retired link kinds, `goal` and `feature`, now raise `ValueError` through `key_link`’s unknown-kind path. The missing-file checks remain, and the goal-tree page and print paths retain their existing failure checks.

Self-tests passed for `gen-goals-page` (94/94), `gen-features-page` (66/66), `goal-tree` (656/656), `page_markup` (207/207), and `check-page-links` (108/108). The shipping-set self-test was interrupted before completion; its pin change was previously adjudicated. No tracked files were changed.

Filed-class findings (not folded): none new. The previously filed history-merge findings remain under backlog #760.

## Loosening answers
LOOSENING-CHECK 4e58eab0fc86: not a loosening
LOOSENING-CHECK 92d99e54199f: finding: a nonempty tree with no anchored documents or ADRs now renders bare nodes
LOOSENING-CHECK edc1d78c950b: finding: a nonempty tree with no anchored documents or ADRs now renders instead of exiting
LOOSENING-CHECK 8ec70d291e46: finding: a nonempty tree with no anchored documents or ADRs now renders instead of exiting
LOOSENING-CHECK a84d7cc3b8ed: not a loosening
LOOSENING-CHECK afa8b12d12a4: not a loosening
LOOSENING-CHECK ba3076449757: not a loosening
LOOSENING-CHECK a0847fe752bf: not a loosening
LOOSENING-CHECK e66cda33ce27: not a loosening
LOOSENING-CHECK c7737160aeaf: not a loosening
LOOSENING-CHECK 31cb7d51a2d5: not a loosening
LOOSENING-CHECK a7969d4229fc: not a loosening
VERDICT: CONVERGED
