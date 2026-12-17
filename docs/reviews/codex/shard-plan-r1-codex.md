<!-- codex-review: model=gpt-6.1-terra -->

**Medium — `--fit` silently overrides `--plan`.** In [scripts/sweep-costs.py:1352](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/shard-plan/scripts/sweep-costs.py:1352), `python3 scripts/sweep-costs.py --fit --plan --event pull_request` exits 0 and prints `FITS` lines, but never runs the planner or prints a matrix. A caller can therefore see a successful command even though the requested plan was not produced. The conflicting modes should be refused.

Verification: `sweep-costs.py --self-test` passed 77/77; `check-plan-code.py --self-test` passed 678/678; and `--anchors .` resolved all 9,348 entries. A targeted mutation run on a copy was stopped after approximately three minutes, with 12 of 88 entries started, so it produced no coverage verdict.

## Loosening answers
LOOSENING-CHECK cd6648200217: not a loosening
LOOSENING-CHECK 47fbc8ccc1c0: not a loosening
LOOSENING-CHECK cb74572e15e3: not a loosening
LOOSENING-CHECK ae8bc1d446c1: not a loosening
LOOSENING-CHECK 9899289926f5: not a loosening
LOOSENING-CHECK 19bbb8ef25f6: not a loosening
VERDICT: NOT CONVERGED
