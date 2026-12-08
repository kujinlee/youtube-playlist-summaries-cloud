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

**The merge gate's flagged lines (coordinator, verified by hand at 12-07 22:55).** `check-merge-ready` flags nine
lines of `goal-tree.py` (`_self_test_cases`'s own counters and the summary/return) as rewritten near a failure path.
They moved, not loosened: every case now reports through `suite_stop.State.record`, the shared reporter
`ci-capacity.py` and `check-plan-code.py` already use on master. A failed case is still printed `[FAIL]` and still
fails the run (`fixture_git.suite_rc`; measured on a copy with one case forced red: `734/735`, rc 1), and a body that
raises is now counted as a FAILED case (`suite body ended early`), where master's would have crashed — stricter.

## Loosening answers
LOOSENING-CHECK 82f5825eba24: not a loosening
LOOSENING-CHECK f8831db405e3: not a loosening
LOOSENING-CHECK f2f342611f37: not a loosening
LOOSENING-CHECK c5c865e09236: not a loosening
LOOSENING-CHECK 1bb11b791fba: not a loosening
LOOSENING-CHECK 6a89dc894a54: not a loosening
LOOSENING-CHECK 10a57f3abe28: not a loosening
LOOSENING-CHECK c53894591593: not a loosening
LOOSENING-CHECK 57baf0378b50: not a loosening
