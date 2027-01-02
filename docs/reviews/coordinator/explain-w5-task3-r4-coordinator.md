# Explain wave 5 Task 3 (backlog #1147): round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: explain-w5-task3
halves:
  claude: gap
  codex: ran
findings:
  - id: CX4-1
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the review documents
    disposition: declined
    summary: "The review of round 3 says that a page is written without git 'until Task 4'; the plan gives that exit to Task 5."
```

REVIEW GAP: claude — alternation

Codex alone, on the one pin moved after round 3 (67fdefcc1): CONVERGED, one Minor.

**Why there was a round 4.** `check-shipping-sets.py --self-test` was red on this branch: Task 2 made the instrument run the goals generator, which is one more edge than the pinned 497. The suite needs the installed Node packages; without them about 40 other cases fail as well, and nobody read this one among them. With them it passes 241 of 241.

**CX4-1, declined as an edit:** a reviewer's text stays as it was written. The correction stands here: the exit when git is missing (rows W3 and R9) is Task 5's.

**No other step of CI was found red for want of the Node packages.** The reviewer ran those that read them, among them the whole unit suite. Not settled: `check-selftest-counts.py --jobs 4` went red once under load on a time limit and a port; both suites passed alone. CI answers that one.

**The loosening answers** are those of round 2 and round 3: the approved behaviour of the spec (G1 to G3, R3, R13), and the exit without git, which Task 5 builds.

**The bet is won.** Thrashing or prose floor? Neither: no finding of rounds 3 and 4 came from a fix, and the defect of this round was there since Task 2.
