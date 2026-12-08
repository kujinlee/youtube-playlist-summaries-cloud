# Round 4 — `fix-862-speed` — coordinator — Claude half; CONVERGED

REVIEW GAP: codex — alternation

```yaml
round: 4
fixes_nontrivial: false
subject: fix-862-speed
halves:
  claude: ran
  codex: gap
findings:
  - id: R4-CL-L1
    severity: LOW
    disposition: accepted
```

Subject `2ddb07ed`: PR #718's two CI reds. Half: `docs/reviews/claude/fix-862-speed-r4-claude.md`.

**Why a fourth round.** The fix changed `goal-tree.py` after round 3, so no recorded verdict had seen the final
tree. The round cap applies (from round 4 only a BLOCKER is fixed in this PR).

The half re-measured all four claims on a copy outside the worktree: both `R2-CX-B2` rows run the suite to the end
with the row's `expect` red (690/735, 718/735); a mutant that stops `main` writing any page runs to the end
(727/735); the two rows that name the guarded cases still fail exactly that case (734/735 each); the closure pin is
tight both ways (removing the import on a copy reads `missing (suite-stop)`). Clean: 735/735; 134/134.

**R4-CL-L1, LOW, accepted (a hypothesis, outside this diff):** seven more self-test reads of pages written by direct
`write_page` calls (`goal-tree.py` lines 5004, 7116, 8704, 8713, 8734, 8752, 8766) would end the suite early under a
mutant that made `write_page` skip the write. No manifest row produces that mutant; the half found none. If one is
added, its expect would fail the same way shard 63 did, loudly, in that PR's sweep.
