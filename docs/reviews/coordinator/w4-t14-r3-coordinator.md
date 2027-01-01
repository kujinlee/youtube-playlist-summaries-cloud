# Wave 4 acceptance record: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: w4-t14
halves:
  claude: ran
  codex: gap
findings:
  - id: CL3-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the words of the result
    disposition: fixed
    summary: "Row 1115 calls the conventions page the full list, and that page does not say that a build needs Git 2.47 or later."
```

REVIEW GAP: codex — alternation

Claude on 64b023fb6: NOT CONVERGED over CL3-1 alone. The record's 38 lines equal CI's log, and the hours, the sleep and R1 to R13 agree in every document.

**CL3-1 is true, and it is worth more than a sentence.** `goal-tree.py` runs `git refs verify` in each build, a command that git has from 2.47. Ubuntu 24.04 has Python 3.12 and git 2.43, so a project there follows the page and gets none. The row now names the version and claims no full list. The line for the conventions page and the row for the program, backlog #1144, are in the pull request of the seven small tool branches, which lands first. Wave 4 stays done: its spec lists the inputs, and CI reported each target MET.

**Thrashing or prose floor?** Prose in the record; the one defect of the program is older than this change and has its own row. This was the third round, the last before the cap: no fourth.
