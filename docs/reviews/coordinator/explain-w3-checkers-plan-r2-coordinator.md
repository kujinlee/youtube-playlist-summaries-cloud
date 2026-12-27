# Explain wave 3 checkers plan: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w3-checkers-plan
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: parallel tasks' shared values
    disposition: fixed
    summary: "the second task to merge is told to add its ids to the set of targets not yet required, which must lose them"
  - id: CX-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the checkers plan
    disposition: fixed
    summary: "the boundary says one output changes here, but the suites' own output changes too"
```

REVIEW GAP: claude — alternation

FOLD: coordinator — both findings name their fix, and each is a sentence of the plan: the merge instruction is written per value with an example, and the
boundary names the suites as the output that changes

**CX-1 comes from round 1's corrections,** which introduced the set. CX-2 was in the plan before them.

**Thrashing?** No. Round 1 was the first review, so only one round so far has a finding caused by a correction.

**Run after the corrections:** the six document checks and the anchors check. Not run: nothing of the plan is built.
