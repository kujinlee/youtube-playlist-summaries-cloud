# Explain wave 4 Task 5 (cut 2), the question box on a first page: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w4-task5
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the cases of cut 2
    disposition: fixed
    summary: "The time-limit case also passes when the second run gets a constant a little under the full limit."
```

REVIEW GAP: claude — alternation

Codex on cb3aebfb4 (the code of ca41d1c73). No product defect: the finding is about a case that round 1 repaired.

**CX2-1, fixed.** The case now drives a clock of its own through two builds: the first run takes 7 s in one and more than the whole limit in the other. The four limits are compared exactly: the full limit, the limit less 7, the full limit, 0. Tried by hand: with the second limit replaced by the constant COMPOSE_TIMEOUT - 7, which fits the first build, this case alone goes red (1164 of 1165). The unchanged suite passes, 1165 of 1165.

**Is this thrashing?** One finding came from the repair of round 1, in a test case. Round 1 had none, so the rule of two consecutive rounds is not met.

**Loosening.** The five flagged lines of goal-tree.py belong to Task 2: the approved specification's question 1, answer B, ruled in explain-w4-task2. The others are not a loosening.
