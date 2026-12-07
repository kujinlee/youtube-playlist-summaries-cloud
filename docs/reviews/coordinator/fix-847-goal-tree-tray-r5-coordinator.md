# Round 5 — `fix-847-goal-tree-tray` — coordinator — CONVERGED; one LOW filed as backlog #860

REVIEW GAP: codex — alternation; one reviewer per round in rounds 2+, the owner's 2026-10-28 answer to backlog #339.

```yaml
round: 5
fixes_nontrivial: false
subject: fix-847-goal-tree-tray
halves:
  claude: ran
  codex: "GAP: alternation, one reviewer per round in rounds 2+ (backlog #339)"
findings:
  - {id: R5-L1, severity: LOW, aim: instrument, fix_induced: true, component: fixture-variation, disposition: filed}
```

Subject `050d4d19..c3fde365`: the 10 goal-tree mutation `expect` values renamed to full case names (569499f0) and the
memo in `dead_exemptions` (c3fde365) that brings the "judged over every file" mutant from 661 s to ~80 s, under the
harness's 600 s per-suite ceiling (CI shard 5 had reported CANNOT RUN). Half:
`docs/reviews/claude/fix-847-goal-tree-tray-r5-claude.md` — none of claims C1–C4 refuted; 860/860 anchors bound once;
all 10 renamed mutations red on exactly their named case; self-tests 67/67, 696/696, 281/281.

- **R5-L1** (LOW, past the round cap → filed as backlog #860): the memo is correct only while `analyse` reads `exempt`
  by one key shape, and no test pins that.

The reviewer wrote `Head: c3fde365` and `Verdict: CONVERGED` in its own format; the coordinator prepended the
`Reviewed head:` line and appended the `VERDICT:` line that `scripts/record-review-verdict.py` reads — same head, same verdict.
