# Round 1 — `sweep-partition-p6` — coordinator — ⟳ NOT CONVERGED (both halves); ACCRETE

```yaml
round: 1
fixes_nontrivial: true
subject: sweep-partition-p6
halves:
  codex: ran
  claude: ran
findings:
  - {id: CM1, severity: Medium, aim: deliverable, fix_induced: false, component: deal-placement, disposition: fixed}
  - {id: XM1, severity: Medium, aim: deliverable, fix_induced: false, component: review-claims, disposition: fixed}
  - {id: XM2, severity: Medium, aim: deliverable, fix_induced: false, component: coverage-floor, disposition: fixed}
  - {id: XL1, severity: Low, aim: deliverable, fix_induced: false, component: review-claims, disposition: fixed}
  - {id: CL1, severity: Low, aim: deliverable, fix_induced: false, component: review-claims, disposition: fixed}
  - {id: CL2, severity: Low, aim: deliverable, fix_induced: false, component: backlog-795, disposition: fixed}
  - {id: CL3, severity: Low, aim: deliverable, fix_induced: false, component: stale-text, disposition: fixed}
```

Codex: `docs/reviews/codex/sweep-partition-p6-r1-codex.md`. Claude: `docs/reviews/claude/sweep-partition-p6-r1-claude.md`.

**CM1 and XM1: "cut + deal is never slower than round-robin" is false. Both halves built a counterexample.**

| Half | Input | Cut + deal, slowest shard | Round-robin, slowest shard |
|---|---|---|---|
| Codex | N=30 | 103 s | 102 s |
| Claude | N=38 | 135 s | 100 s |

Claude's half found the cause, `check-plan-code.py:1931-1934`: the deal of unpriced entries starts at shard 1, where the priced
cut already put its heaviest run. That failure also hits inputs the deleted clause approved, so it has existed since PR #590
round 2. The deletion widened it; it did not cause it. It does not occur on the real manifest.

**Disposition, CM1:** fix the deal itself. Unpriced entries go first to the shards whose priced load is lightest, still at
most ceil(u/N) per shard. The fix must make every counterexample above no worse than round-robin, and a case must pin it.

**Disposition, XM1:** restate the review's conclusion as a measured bound, never "never".

**XM2: the 95% floor counts entries, not estimated cost.** The docstring and the review both say "at most 5% of the cost is
a guess", which is false. Fix: reword both to say what is counted. Do not change the rule.

**XL1, CL1, CL2 and CL3: wording.**
- XL1: the budget overrun is modelled, so say so.
- CL1: 4,985 s against 3,780 s is the one-seed budget; also state the nightly's 9,910 s against 7,380 s.
- CL2: backlog #795's model uses the full manifest, but the floor fires only on a PR's selection.
- CL3: two texts still describe the per-target clause as live, at `check-plan-code.py:6386-6387` and `sweep-costs.py:10-11`.

**Held, according to both halves:**
- Every stated figure reproduces from the committed table.
- The invariants hold on 454 random inputs.
- Every caller of `cost_coverage` is updated.
- Both new cases go red when their fix is flipped.

**Route: ACCRETE.** CM1 is a local change to the deal order. No finding was caused by an earlier fold on this branch.
