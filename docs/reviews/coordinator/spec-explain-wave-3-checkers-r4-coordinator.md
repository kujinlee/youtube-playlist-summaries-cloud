# Explain plugin wave 3, checkers spec: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: spec-explain-wave-3-checkers
halves:
  codex: "GAP: alternation"
  claude: ran
findings:
  - id: CL-1
    severity: Low
    aim: deliverable
    fix_induced: true
    component: done-items
    disposition: filed
    summary: "the heading of C2 says every place that reports, and no situation looks for the warnings about a row with no kind"
  - id: CL-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: filed
    summary: "nothing says who makes the shipped template tree pass check-features"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: citations
    disposition: filed
    summary: "the sentence about today's CI step has no fact row"
```

REVIEW GAP: codex — alternation (rounds 2 and later run one half; this round is Claude's)

Claude: CONVERGED. 42 of 42 fact rows ran and reproduced. Three MINORs, no BLOCKER. This is the fourth bug hunt, so the
round cap applies.

- CL-1, CL-2 and CL-3: filed as backlog #1047. Each is settled in the wave 3 plan without an owner decision, as the
  review says of the first two; the sentence of CL-3 is true (`.github/workflows/ci.yml:659`).

Thrashing or prose floor? Prose floor. One of the three is caused by round 3's fold, and it is a heading wider than its
list. Round 3 had no fix-caused finding, so the DEFER written in the round 2 ruling does not fire.
