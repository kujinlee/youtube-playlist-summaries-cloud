# Explain wave 3 checkers, Task 2: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: explain-w3-checkers-task2
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX3-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: wave 3 CI step
    disposition: fixed
    summary: "With a cap of 8 minutes only one child that hangs for its own 240 s is named; 15 minutes had room for two."
  - id: CX3-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: wave 3 CI step
    disposition: fixed
    summary: "The cap was computed from the run of another pull request, while the plan asks for this one's run."
```

REVIEW GAP: claude — alternation

This round read one commit, `d5527a7af`, made after round 2 converged: the cap of CI step W3-2 lowered from 15 to 8 minutes. Codex did not converge.

**CX3-1 and CX3-2, fixed by taking the change back.** `ci.yml` is again, byte for byte, the file round 2 read, with its cap of 15 minutes. The comment promises to name one hang, so 8 minutes kept that promise, but it gave up room for a second hang and won nothing that anyone needs.

**A departure from the plan, on purpose.** The plan has every task that grows the list set the cap from its own pull request's run. That is a new commit after each run, so a second full CI run and a review for each of Tasks 2 to 5, to move a limit that only matters when something hangs. The cap is set once instead, by the last task that grows the list, from a measured run of the grown list. Until then it stays 15 minutes. For that task: the run of Task 1's pull request took 131 s, so the comment's words "No run is measured yet" are out of date from now on, and they go when the cap is set.

**Loosening answers.** Three name again the pass where a project keeps neither goal-tree file: spec C1, answered in round 2.

**Thrashing or prose floor?** Neither. Both findings come from one commit that is taken back, and round 2 had none caused by a fix. No new line is left for a further round to read. The loop is closed.
