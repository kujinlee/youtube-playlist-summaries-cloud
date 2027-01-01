# Backlogs #1123, #1124, #1076: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: small-defects-1123
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the plan the stalled-work check judges
    disposition: declined
    summary: "An agenda log that is replaced by a pipe between two reads of one call blocks the second read."
  - id: CX2-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the pipe case of the self-test
    disposition: fixed
    summary: "The case cancels a timer that its caller had set."
  - id: CO2-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: a mutation of the plan rule
    disposition: fixed
    summary: "The coordinator's own run: the mutation that reads the logged plan when it is the snapshot's own no longer dies."
```

REVIEW GAP: claude — alternation

Codex on 8db1e055a: NOT CONVERGED, one Major. No finding against the rule about the merges, nor against any of the 64 real plans.

**CX2-1, declined.** The state needs another process that deletes the log and puts a pipe at its path between two reads some milliseconds apart. The proof forces it from inside the call. Nothing in this repository makes a pipe there, and whoever can write in the main checkout's .claude folder can stop the hook in simpler ways. The docstring's sentence is about a path that is a pipe, and holds. The cost of the fix is a second reader of the agenda log beside goal-tree's own, which is the copy that drifts.

**CX2-2, fixed:** the case gives back the timer it found.

**CO2-1, found by the coordinator's mutation run on the same head.** Round 1's fold gave a newer plan the snapshot's merges, so reading the same plan from the log gave the same answer, and the mutation passed. What still differs is the steps: the snapshot knows which are done. One new case says so, and the mutation names it. All 13 mutations of backlog #1123 now die through their named case.

The fold changes no line of production code: one case, one timer, one mutation's name.
