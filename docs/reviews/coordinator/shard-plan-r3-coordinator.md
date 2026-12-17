# Round 3 — `shard-plan` (backlog #983) — coordinator — NOT CONVERGED (Claude half); all four FOLDED (last bug hunt)

```yaml
round: 3
fixes_nontrivial: false
subject: shard-plan
halves:
  codex: gap
  claude: ran
findings:
  - {id: R3-CL-m1, severity: Minor, aim: deliverable, fix_induced: false, component: plan-cli, disposition: fixed}
  - {id: R3-CL-i1, severity: Info, aim: deliverable, fix_induced: true, component: plan-prices, disposition: fixed}
  - {id: R3-CL-i2, severity: Info, aim: deliverable, fix_induced: true, component: plan-prices, disposition: fixed}
  - {id: R3-CL-i3, severity: Info, aim: deliverable, fix_induced: false, component: backlog-row, disposition: fixed}
```

REVIEW GAP: codex — alternation. The Codex half ran in round 2.

The Claude half reviewed the r2 fold. Its review is `docs/reviews/claude/shard-plan-r3-claude.md`. Round 3 is the last bug hunt (`review-method.md` §0 Q4c), so all four findings were folded, in `228df0157`:

- **R3-CL-m1:** `--plan` or `--fit` given beside `--run`, `--keep`, `--predict` or a non-default `--out` is now CANNOT RUN (rc 2). The message names the mode and every flag that would have been dropped.
  - Before the fix, those flags were dropped without a word and the run still reported rc 0.
  - The fix is new code, so a control was run: with the refusal stubbed out (`if False:`), the self-test reported 85/86 and the new case was red.
- **R3-CL-i1:** the `plan_prices` case gains a table whose defaults (50 / 70 s) are higher than every row. Before this, dropping the defaults from the dearest price passed the self-test; that mutant now goes red.
- **R3-CL-i2:** a new case pins the PLAN line's worst shard to the `plan_prices` price. It also asserts that this price differs from the committed table's price, so the case can fail. The reviewer's mutant (pricing the worst shard at `costs`) now goes red.
- **R3-CL-i3:** row 983 says "about 8,000" instead of the figure "8,194", which did not reproduce.

**Verification:**
- Self-test: 87/87.
- Three new mutations, plus one that the r2 fold added without raising the count. The `sweep-costs.py` pin goes from 101 to 105.
- `--mutate . --only scripts/sweep-costs.py`: 105 killed, 105 attributed to the case each names, 0 survivors.
- Every mutation anchor resolves.

**Q5 (thrashing): NO.** Thrashing means two consecutive rounds whose findings came from the previous round's own fix, in one component.
- R3-CL-i1 and R3-CL-i2 are fix-induced, but by the **round-1** fold (M2), not by the round-2 fold this round reviewed.
- No round-3 finding traces to the round-2 fold.
- Severity fell again: Majors in round 1, Minors in round 2, one Minor and three Infos in round 3.

Phase 6 does not arm.

**The round-3 bet** (failure observation: a round-3 finding caused by the round-2 fold) **WON**.

**Next:** a Codex re-check of `228df0157` before the PR, for the final-tree gate. A re-check does not count as a bug-hunt round, so from round 4 on, findings are filed unless they are a BLOCKER.
