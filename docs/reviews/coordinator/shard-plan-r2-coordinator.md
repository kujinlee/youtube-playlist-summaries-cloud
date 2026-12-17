# Round 2 — `shard-plan` (backlog #983) — coordinator — NOT CONVERGED (Codex half); ACCRETE

```yaml
round: 2
fixes_nontrivial: false
subject: shard-plan
halves:
  codex: ran
  claude: gap
findings:
  - {id: R2-CX-m1, severity: Minor, aim: deliverable, fix_induced: true, component: plan-prices, disposition: fixed}
  - {id: R2-CX-m2, severity: Minor, aim: deliverable, fix_induced: true, component: plan-cap, disposition: fixed}
```

REVIEW GAP: claude — alternation (round 2 runs ONE half; the Claude half ran in round 1).

Codex on `bd54b1726` (the r1 fold `414571f09` plus the round-2 bet row): `docs/reviews/codex/shard-plan-r2-codex.md`,
two Minors, both caused by the r1 fold. Both were re-derived before folding. The coordinator folded them directly, since
both are one-line corrections with an obvious fix.

**R2-CX-m1 — fixed (prose).** Row 983 said the dearest-row pricing applies "under the coverage floor (fewer than 5%)",
and that "at or over the floor" the plan is today's N. `cost_coverage` (`check-plan-code.py`) accepts a pool with AT
MOST 5% of its entries unpriced, so exactly 5% (19 priced, 1 unpriced) is priced and planned, not sent to today's N.
The row now says "at most 5% … unpriced; `cost_coverage` accepts exactly 5%" and "Over 5% unpriced the plan is today's
N". The code was right; the prose was wrong.

**R2-CX-m2 — fixed (diagnostic).** `plan_total` labelled the cap "the wall-clock target" whenever a target was passed,
even when the budget was the lower of the two and so the cap that bound. The count was already right (it uses
`min(cap_s, target_s)`). The label now says "the job budget" when `cap_s <= target_s`. There is a new case (`#983 r2
(m2)…`) at budget 250 s / target 1,000 s and the swap, plus a mutation that restores the old condition. Control: with
the old condition the case goes red (run on a detached copy, rc 1, the named case FAILs).

Also corrected: `sweep-costs.py`'s declared self-test count (`# 77 cases`) had drifted before this round and is now 85,
measured.

**The round-2 bet LOST.** Its failure observation was "any r2 finding whose cause is this fold's own change", and both
findings were caused by the r1 fold.

**Q5 (thrashing): NO.** Thrashing needs fix-induced findings in TWO consecutive rounds within one component. Round 1
reviewed the build itself, so it had no fold to induce anything: this is the first round with any fix-induced finding.
Severity also fell from three Majors to two Minors, one prose and one label. Phase 6 does not arm.

**Next:** round 3 (Claude half, by alternation) re-checks this fold before the PR. The round cap allows it, since
round 3 is the last bug hunt.
