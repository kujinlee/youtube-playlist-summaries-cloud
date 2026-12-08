# Round 5 — `fix-863-redesign` — coordinator — Claude half (inline), past the cap; CONVERGED

REVIEW GAP: codex — alternation

```yaml
round: 5
fixes_nontrivial: false
subject: fix-863-redesign
halves:
  claude: ran
  codex: gap
findings: []
```

Subject `b270d8b1..d20580a0`. Half: `docs/reviews/claude/fix-863-redesign-r5-claude.md`.

**Why a fifth round.** PR #720's first CI run failed in all 66 sweep shards. The r2 fold (`b7485eb9`) had edited
the text that two older rows anchored on: `ended = True` after `suite_servers()`' end loop, and the claim moved into
`fork_claimed`. Both rows were refused as "anchor NOT FOUND". Commit `d20580a0` re-anchors them, and each is red on
its named case. The re-anchor is guarded code no round had seen, so `check-review-recorded` asked for this round.

**The process gap, stated.** Each fold ran its own new rows, never the all-manifest anchor resolve. Memory
`a-mutation-anchor-is-unbound-by-any-edit-nearby` already says to run that resolve after any edit to a manifested
script. It was not run here, and nothing mechanical runs it before CI does: CI was the first thing to notice. No new
row: the lesson is already recorded; this is a case of not applying it.
