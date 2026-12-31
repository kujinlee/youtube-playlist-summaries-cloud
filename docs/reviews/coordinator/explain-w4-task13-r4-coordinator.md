# Explain wave 4 Task 13: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: explain-w4-task13
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX4-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: how a suite's recorded output is read
    disposition: declined
    summary: "A recorded output with an earlier tally above the last one is accepted."
  - id: CX4-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: how a suite's recorded output is read
    disposition: declined
    summary: "A suite ended by a signal or by its time limit is NOT RUN, not NOT MET."
```

REVIEW GAP: claude — alternation

Codex on c7c96bfab: NOT CONVERGED, two Majors, no Blocker. Both compare the code with a sentence of the review prompt, which the coordinator wrote; neither sentence is a promise of the code or of the plan.

**CX4-1, declined.** The rule's own words are that the last line of a suite is its tally and no more. An earlier tally hides nothing: a failed line, a skipped line, a lost case and a bad exit code are each refused wherever they stand (Codex's own probe, under Held). What gets through is output in which every case that is named passed. The bound: a second complete tally above the last one is not looked at.

**CX4-2, declined.** The prompt said NOT MET where the code says NOT RUN. The gate exits 2 and names the suite and the signal or the limit, so nothing passes. The house rule wants just this: what could not be observed is said to be NOT RUN. To turn it into NOT MET would claim an answer about cases that nobody saw.

**Held:** each of the nine real suites is accepted; the arithmetic of the step's cap; the 22 changed mutation entries name cases that exist, each anchor found once; no flagged place loosens a gate.

**Not checked by Codex:** the mutations were not run (CI runs them), and the true time of the wave 4 step in CI, whose cap is 25 minutes, is still to be read there.
