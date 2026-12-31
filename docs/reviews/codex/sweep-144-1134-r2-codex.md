<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — Minor.** [scripts/goal-tree.py:6759](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t2/scripts/goal-tree.py:6759). **Claim D: a loosening.** The branch lets a direct page build write the home `goal-tree.html` when neither the current tree nor its main checkout registers a page runner. Master refused that path regardless of registration. `git diff master..HEAD` shows the added `runner_tree` condition, and the branch’s no-runner self-test expects the build to succeed. Round 1 records this as an approved specification decision. To retain master’s refusal, the smallest fix is to refuse the home served path regardless of runner registration; that would reverse the approved behavior.

## Held

- **A:** `2257054ab` changes only `273` to `155` in the row. The JSON parses. The shared parser discards the count and prices the row at 25 seconds for each of control, re-control and mutation; the other two readers use that model. The file is **not byte-for-byte in the form currently written by the generator**: a `json.dumps(..., indent=1, sort_keys=False)` comparison fails on both this tree and the repair’s parent. That formatting discrepancy predates the repair.
- **B:** All three requested commands exited 0. `--fit` printed 7754 of 8280 seconds and 3907 of 4080 seconds, with 6% and 4% spare, matching the current CI comment. Capacity passed 1126/1126 cases.
- **C:** The plan and fit read `SHARD_CEILING = 144`; the matrix consumes the plan’s list. Capacity’s 146 is 144 shards plus two verify halves, and its self-test passed.
- **D:** A loosening at the goal-tree refusal described in CX2-1. The regen-pages flagged lines are documentation changes.

## Not checked

- **A:** The underlying CI job timing was not independently retrieved; the recorded count’s effect on the readers was checked.
- **B:** No actual CI workflow or mutation sweep was started.
- **C:** No GitHub matrix was started; agreement was checked from the local readers and tests.
- **D:** The flagged goal-tree path was examined against local `master`; the full branch was not exhaustively audited for unrelated loosening.

## Loosening answers
LOOSENING-CHECK 10e4d3fc6018: finding: a direct build of the home served page proceeds when neither tree registers a runner
LOOSENING-CHECK 2ee3a62ea535: finding: a direct build of the home served page proceeds when neither tree registers a runner
LOOSENING-CHECK ba6e3033008f: finding: a direct build of the home served page proceeds when neither tree registers a runner
LOOSENING-CHECK e625d61f4336: finding: a direct build of the home served page proceeds when neither tree registers a runner
LOOSENING-CHECK 10f1d57f7a89: finding: a direct build of the home served page proceeds when neither tree registers a runner
LOOSENING-CHECK 0a3436a58749: not a loosening
LOOSENING-CHECK cdf05f5af45b: not a loosening
VERDICT: CONVERGED
