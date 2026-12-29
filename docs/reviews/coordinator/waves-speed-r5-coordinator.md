# The explain wave checker's self-test in four parts: round 5 ruling (coordinator)

```yaml
round: 5
fixes_nontrivial: false
subject: waves-speed
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL5-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: let_go_late (a self-test case)
    disposition: filed
    summary: "The case no longer fixes how long the teardown waits: with 0.05 s in place of 5 s it stays green."
  - id: CL5-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: _still_answers
    disposition: filed
    summary: "The docstring says a dying process on Linux; macOS does the same."
```

REVIEW GAP: codex — alternation

Claude alone read `550376f71`, the one test case the architecture review of 2026-12-28 changed: CONVERGED, two Minors. This is
the last round, and by the round cap (`docs/review-method.md` section 0, Q4c) a Minor is FILED.

**CL5-1, right, and caused by the review's own patch.** The old case fixed the length of the wait only because a clock was in it.
The shipped 5 s is right today. Its fix (the port let go at the fifth look) would be one more change to the same case, unread by
anyone. The review's stop condition, a fault in the thread or the `accept()`, is NOT met: both held under stalls on two systems.

**CL5-2, right.** One word of a docstring.

**Round 4's findings.** CX4-1 is FIXED by the patch: the case has no timer, and the one-look mutation is red under every stall
tried. CX4-2 stays filed, for the reason in section 5 of the review.

CL5-1, CL5-2 and CX4-2 go into one backlog row when master is merged in.
