# Round 1 — `shard-plan` (backlog #983) — coordinator — NOT CONVERGED (both halves); ACCRETE

```yaml
round: 1
fixes_nontrivial: true
subject: shard-plan
halves:
  codex: ran
  claude: ran
findings:
  - {id: XM1, severity: Medium, aim: deliverable, fix_induced: false, component: cli-modes, disposition: fixed}
  - {id: CM1, severity: Major, aim: deliverable, fix_induced: false, component: plan-cap, disposition: fixed}
  - {id: CM2, severity: Major, aim: deliverable, fix_induced: false, component: plan-prices, disposition: fixed}
  - {id: CM3, severity: Major, aim: design, fix_induced: false, component: plan-cap, disposition: fixed}
  - {id: Cm1, severity: Minor, aim: deliverable, fix_induced: false, component: ci-wiring, disposition: filed}
  - {id: Cm2, severity: Minor, aim: deliverable, fix_induced: false, component: plan-search, disposition: fixed}
```

Both halves on `c0db19ac8` (the build). Codex: `docs/reviews/codex/shard-plan-r1-codex.md` (1 Medium). Claude:
`docs/reviews/claude/shard-plan-r1-claude.md` (R1-CL-M1..M3 Major, R1-CL-m1, m2 Minor). Every finding was re-derived
before folding; none was taken on the reviewer's word.

**XM1 (Codex) — fixed.** `--fit --plan` ran `--fit` alone, rc 0, no matrix (reproduced). Now CANNOT RUN, rc 2, both
flags named, stdout empty; case `⛔ #983 r1 (Codex Medium)…` and a mutation that removes the refusal.

**CM1 — fixed.** The PR cap's derivation in `plan()` is now `budget_cap_s` (arm, headroom, seeds), pinned by a case at
three events with hand-worked literals (1958.33 / 1875.00 / 1958.33) and an end-to-end case over the real tree whose
budget is read from `ci.yml` by an independent pattern. Six mutations: arm forced either way, headroom sign, seeds
index, `plan()` passing the schedule's arm, `plan()` dropping the headroom.

**CM2 — fixed, and the bound reworded.** Reproduced: the old row said a new manifest "still plans today's N"; a new
target under 5% of the pool was instead sized at the defaults' p90. Now `plan_prices` prices any unpriced target at the
table's DEAREST row (today ci-capacity.py, 115 s / 230 s). Measured on the real backlog-only pool plus 5, 10 and 19
unpriced entries: 21, 22, 23 shards, where the defaults would give 9, 10, 10. The bound left: a suite slower than the
dearest row overruns at run time, a loud `ci_deadline` stop, never a lost mutation (row 983 and `plan_total`).

**CM3 — fixed per the coordinator's ruling (reversible).** `TARGET_SHARD_MINUTES = 15`; the plan is the fewest N under
BOTH the budget and the target. **Deviation from the ruling's "near today's typical worst PR shard", stated:** the
11 most recent green PR runs (runs 49422686932..49970408395, `gh run view` reads) had a worst shard of 2,743-3,703 s
(median 51 min), above the budget's own tail-less wall (48 min), so a target there never binds and M3 would stand.
Their MEDIAN shard was 730-896 s (13 min); 15 min is that, rounded up. Measured `--plan`: backlog-only PR 3 → **9**
shards (worst 541 s priced, one wave of 20 slots); `gen-backlog-page` change (2,803 sampled) and this branch's diff
(8,194) stay at today's 96.

**Cm1 — filed** in row 983's to-do (4): the shards must read the plan job's changed list and sample key (or refuse when
FULL under a job-total below the committed N). It is the ci.yml half, not on this branch.

**Cm2 — fixed (cheap).** The search starts at floor(pool estimate / cap), a valid lower bound (the parts' estimates sum
to at least the pool's), so the answer is unchanged. Measured: this branch's diff 65 s → 10.6 s wall.
