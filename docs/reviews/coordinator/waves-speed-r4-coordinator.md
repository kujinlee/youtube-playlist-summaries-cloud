# The explain wave checker's self-test in four parts: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: waves-speed
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX4-1
    severity: High
    aim: deliverable
    fix_induced: true
    component: let_go_late (a self-test case)
    disposition: filed
    summary: "A stall of 0.4 s before the first look at the port lets the one-look mutation live."
  - id: CX4-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: _still_answers
    disposition: filed
    summary: "A try that starts before the deadline and times out after it reports a port that was let go of in between."
```

REVIEW GAP: claude — alternation

Codex alone read `65bf3f934`: NOT CONVERGED, one Major and one Minor. This is the fourth bug hunt, so by the round cap
(`docs/review-method.md` section 0, Q4c) a finding is FILED unless it is a BLOCKER. Neither is one.

**CX4-1, right in principle.** Caused by the coordinator's commit `c8e4c1627`. The window is 0.4 s between the start of a timer and
the first look at the port. Round 3 measured 8 ms at most in 40 tries at a load of 150, and the mutation went red in both runs made
of it. If it ever happens the sweep says SURVIVED for one mutation: a false red, never a false green.

**CX4-2, right.** Caused by the round 3 fix, which made a time-out count as held. It needs a listener that hangs, with a full queue,
and lets go in the last half second of the five. The teardown then says a port is held that is free: again a false report, never a
silent one.

Both go into one backlog row when master is merged in, with the fixes Codex gives.
