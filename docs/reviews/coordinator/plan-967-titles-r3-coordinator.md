# Round 3 — `plan-967-titles` (backlog #967 plan) — coordinator

```yaml
round: 3
fixes_nontrivial: false
subject: plan-967-titles
halves:
  claude: ran
  codex: gap
findings:
  - {id: R3-CL-M1, severity: Medium, aim: deliverable, fix_induced: true, component: titles-plan-bound, disposition: phase6}
  - {id: R3-CL-L1, severity: Low, aim: deliverable, fix_induced: true, component: titles-plan-bound, disposition: phase6}
  - {id: R3-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: titles-cache, disposition: phase6}
  - {id: R3-CL-L3, severity: Low, aim: deliverable, fix_induced: true, component: titles-cache, disposition: phase6}
  - {id: R3-CL-L4, severity: Low, aim: deliverable, fix_induced: true, component: titles-cache, disposition: phase6}
  - {id: R3-CL-L5, severity: Low, aim: deliverable, fix_induced: true, component: titles-plan-bound, disposition: phase6}
```

REVIEW GAP: codex — alternation (round 3 runs one half; Claude reviewed `e0296534e`).

Claude: NOT CONVERGED (1 Medium, 5 Low).

**THRASHING — Phase 6 FIRES.** `titles-plan-bound` carried fix-caused findings in round 2 (R2-CX-1 pass limit
under a blocking save, R2-CX-3 launch/kill race — both caused by round 1's fixes) and again in round 3 (R3-CL-M1
cases 3.15/3.18 fail on correct code under load, R3-CL-L1, R3-CL-L5 — caused by round 2's fix). Two consecutive
rounds, one component: the arming condition in `docs/review-method.md` → *The arming condition — full account*.
This is not the prose floor: M1 is a test that fails on correct code, measured 6 of 6 runs with six suites at once.

No fold this round. A Phase 6 architecture review of the plan's title-pass concurrency (threads, pass lock, shut
flag, kill_live, bounded save, seen-stamp merge) asks *can a redesign remove the class?*; its answer decides how all
six findings are folded.
