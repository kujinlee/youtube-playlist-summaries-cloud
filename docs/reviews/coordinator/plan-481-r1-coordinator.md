# Round 1 — `plan-481` — coordinator — early stop's kill redefined so no later case can change it; 16 fixed, 3 in part

```yaml
round: 1
fixes_nontrivial: true
subject: plan-481
halves:
  codex: ran
  claude: ran
findings:
  - {id: X1, severity: Blocking, aim: deliverable, fix_induced: false, component: kill_rule, disposition: fixed}
  - {id: X2, severity: Blocking, aim: deliverable, fix_induced: false, component: stop_probe, disposition: fixed}
  - {id: X3, severity: High, aim: deliverable, fix_induced: false, component: kill_rule, disposition: fixed}
  - {id: X4, severity: High, aim: deliverable, fix_induced: false, component: stop_probe, disposition: fixed}
  - {id: X5, severity: High, aim: deliverable, fix_induced: false, component: kill_rule, disposition: fixed}
  - {id: X6, severity: Medium, aim: deliverable, fix_induced: false, component: kill_rule, disposition: fixed}
  - {id: X7, severity: Medium, aim: deliverable, fix_induced: false, component: measurement, disposition: fixed}
  - {id: X8, severity: Medium, aim: deliverable, fix_induced: false, component: mutations, disposition: fixed}
  - {id: X9, severity: Medium, aim: deliverable, fix_induced: false, component: sweep_cost, disposition: fixed}
  - {id: H1, severity: High, aim: deliverable, fix_induced: false, component: kill_rule, disposition: fixed}
  - {id: M1, severity: Medium, aim: deliverable, fix_induced: false, component: kill_rule, disposition: fixed}
  - {id: M2, severity: Medium, aim: deliverable, fix_induced: false, component: stop_probe, disposition: fixed}
  - {id: M3, severity: Medium, aim: deliverable, fix_induced: false, component: stop_probe, disposition: fixed}
  - {id: M4, severity: Medium, aim: deliverable, fix_induced: false, component: adoption, disposition: fixed}
  - {id: M5, severity: Medium, aim: deliverable, fix_induced: false, component: sweep_cost, disposition: fixed}
  - {id: L1, severity: Low, aim: deliverable, fix_induced: false, component: stop_probe, disposition: fixed}
  - {id: L2, severity: Low, aim: deliverable, fix_induced: false, component: kill_rule, disposition: fixed}
  - {id: L3, severity: Low, aim: deliverable, fix_induced: false, component: measurement, disposition: fixed}
  - {id: L4, severity: Low, aim: deliverable, fix_induced: false, component: adoption, disposition: fixed}
```

Both halves reviewed `b6c54c50`. Reviews: `docs/reviews/codex/plan-481-r1-codex.md` (2 BLOCKER, 3 High, 4 Medium),
`docs/reviews/claude/plan-481-r1-claude.md` (1 High, 5 Medium, 4 Low). Both NOT CONVERGED. Fold `a12985ab` (Fable).

**The central finding, found by both halves independently (X1 = H1):** a case after the named one could change the
full run's verdict, so a stopped run could report KILLED where the full run reports SURVIVED. **Fold:** the kill
now reads nothing a later case can change: the module owns the counts, the `[FAIL]` line and the exit rule, a guard's
tail may only ADD red, and a red probe refuses a guard whose exit can turn green after a recorded failure. **Measured:**
57 real mutants of the six guards run in full, the stopped verdict emulated from their ordered output: 57 of 57 agree
(0 in 57 bounds disagreement below about 5%; not "every entry").

**Fixed in part (H1, M3, L2), each half stated as a bound in the plan:** an uncatchable exit (`os._exit(0)`, a signal)
and a raw print the module cannot see. **O8 (build it at all?)** decided by the coordinator: build. The owner is AFK,
the decision is reversible and nothing is built, and the nightly full sweep reports the true verdict within about 38 h.
The alternative lever (the `docs/backlog.md` selection rule that made 10 of 12 recent PR runs full sweeps) is filed as
backlog #807 and does not compete.

**New cost for round 2 to attack:** the red probe adds one full suite run per opted-in guard per shard (about 850 s per
sweep for explainer-serve alone, estimated; O7 offers the cheaper first-shard placement).
