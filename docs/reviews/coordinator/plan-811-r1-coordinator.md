# Round 1 — `plan-811` — coordinator — reservations end only by their own run, the hook fails closed, the probe needs positive evidence; 25 fixed

```yaml
round: 1
fixes_nontrivial: true
subject: plan-811
halves:
  codex: ran
  claude: ran
findings:
  - {id: X1, severity: Blocking, aim: deliverable, fix_induced: false, component: reservation, disposition: fixed}
  - {id: X2, severity: High, aim: deliverable, fix_induced: false, component: reservation, disposition: fixed}
  - {id: X3, severity: High, aim: deliverable, fix_induced: false, component: s1b_probe, disposition: fixed}
  - {id: X4, severity: High, aim: deliverable, fix_induced: false, component: hook_channel, disposition: fixed}
  - {id: X5, severity: High, aim: deliverable, fix_induced: false, component: gh_query, disposition: fixed}
  - {id: X6, severity: Medium, aim: deliverable, fix_induced: false, component: mutations, disposition: fixed}
  - {id: X7, severity: Medium, aim: deliverable, fix_induced: false, component: override, disposition: fixed}
  - {id: H1, severity: High, aim: deliverable, fix_induced: false, component: classifier, disposition: fixed}
  - {id: H2, severity: High, aim: deliverable, fix_induced: false, component: classifier, disposition: fixed}
  - {id: H3, severity: High, aim: deliverable, fix_induced: false, component: classifier, disposition: fixed}
  - {id: H4, severity: High, aim: deliverable, fix_induced: false, component: override, disposition: fixed}
  - {id: H5, severity: High, aim: deliverable, fix_induced: false, component: s1b_probe, disposition: fixed}
  - {id: M1, severity: Medium, aim: deliverable, fix_induced: false, component: fail_closed, disposition: fixed}
  - {id: M2, severity: Medium, aim: deliverable, fix_induced: false, component: reservation, disposition: fixed}
  - {id: M3, severity: Medium, aim: deliverable, fix_induced: false, component: hook_channel, disposition: fixed}
  - {id: M4, severity: Medium, aim: deliverable, fix_induced: false, component: rollout, disposition: fixed}
  - {id: M5, severity: Medium, aim: deliverable, fix_induced: false, component: mutations, disposition: fixed}
  - {id: M6, severity: Medium, aim: deliverable, fix_induced: false, component: mutations, disposition: fixed}
  - {id: M7, severity: Medium, aim: deliverable, fix_induced: false, component: mutations, disposition: fixed}
  - {id: L1, severity: Low, aim: deliverable, fix_induced: false, component: classifier, disposition: fixed}
  - {id: L2, severity: Low, aim: deliverable, fix_induced: false, component: gh_query, disposition: fixed}
  - {id: L3, severity: Low, aim: deliverable, fix_induced: false, component: reservation, disposition: fixed}
  - {id: L4, severity: Low, aim: deliverable, fix_induced: false, component: classifier, disposition: fixed}
  - {id: L5, severity: Low, aim: deliverable, fix_induced: false, component: stalled_line, disposition: fixed}
  - {id: L6, severity: Low, aim: deliverable, fix_induced: false, component: classifier, disposition: fixed}
```

Both halves reviewed `ad37f135`. Reviews: `docs/reviews/codex/plan-811-r1-codex.md` (1 BLOCKER, 4 High, 2 Medium),
`docs/reviews/claude/plan-811-r1-claude.md` (5 High, 7 Medium, 6 Low). Both NOT CONVERGED. Fold `b28e88f6` (Opus); 25 fixed, 0 declined, 0 need the owner.

**The BLOCKER (X1):** a `land` reservation with no branch could be ended by any later heavy run, freeing its slot before `land`'s own
refresh started. **Fold:** a reservation ends only when its OWN run is identified (run id, or sha + branch, or branch + unseen + time),
by explicit release, or by expiry; `land` binds its reservation after the refresh starts its run. A same-branch second admission is refused
while the first is unresolved (X2).

**The halves were largely disjoint:** Codex found reservation-lifetime and data-completeness defects (X1, X2, X5); Claude found commands
the classifier misses (H1 `gh pr update-branch`, H3 a CI-starting command on a later line) and the override locked out by a gate that cannot run (H4 = X7).
Both found the S1b probe could pass on no observation (X3, H5): it now needs positive evidence, and missing data is INCONCLUSIVE.

**Not measured (recorded from documentation):** that a web re-run gets a new `startedAt` (Task 10 (c)); a contradicting value makes the probe INCONCLUSIVE.
