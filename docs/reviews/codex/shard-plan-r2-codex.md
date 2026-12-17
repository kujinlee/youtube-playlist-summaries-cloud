<!-- codex-review: model=gpt-6.1-terra -->

Reviewed head: bd54b1726e1eed96a364f4b72bce0f9f91e2cec2

**R2-CX-m1 — Coverage bound is incorrect at exactly 5%.** [docs/backlog.md:962](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/shard-plan/docs/backlog.md:962) says that at or over 5% unpriced entries the plan uses today’s shard count. With 19 priced entries and one unpriced entry, `cost_coverage` returns `None` and `plan_total` returned **1 shard**, rather than 96, with a 100-second cap. The code accepts exactly 95% coverage; the stated fallback begins only *above* 5% unpriced. **fix_induced: Yes.**

**R2-CX-m2 — The plan misidentifies the limiting cap when the budget is lower than the target.** [scripts/sweep-costs.py:685](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/shard-plan/scripts/sweep-costs.py:685) labels the cap as the wall-clock target whenever a target is supplied. With `cap_s=2` and `target_s=100`, the observed explanation was `2 s cap (the wall-clock target; the job budget allows 2 s)`. The budget is actually the limiting cap. The count uses the correct minimum, but the diagnostic misstates why it was chosen. **fix_induced: Yes.**

The requested self-tests passed: `sweep-costs.py` **84/84** and `check-plan-code.py` **678/678**. The conflicting `--fit --plan` input now refuses; a backlog-only PR planned nine shards at 541 seconds against the 583-second target and 1,958-second budget cap. An empty diff planned one shard, and an unknown manifest fell back to 96.

The planner can still return the committed shard count when no candidate meets the budget, so a planned shard can exceed the modeled timeout in that fallback; the code explicitly preserves today’s count in that case. The submitted review did not reproduce the round-one hand-mutated cap implementation or the diff-failure scenario in a wired workflow; the latter remains a recorded requirement for the CI wiring.

## Loosening answers
LOOSENING-CHECK cd6648200217: not a loosening
LOOSENING-CHECK 47fbc8ccc1c0: not a loosening
LOOSENING-CHECK cb74572e15e3: not a loosening
LOOSENING-CHECK ae8bc1d446c1: not a loosening
LOOSENING-CHECK 9899289926f5: not a loosening
LOOSENING-CHECK 19bbb8ef25f6: not a loosening
VERDICT: NOT CONVERGED
