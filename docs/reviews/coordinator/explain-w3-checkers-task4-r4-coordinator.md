# Explain wave 3 checkers, Task 4: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: explain-w3-checkers-task4
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL4-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: real-tree cases
    disposition: declined
    summary: "A feature tree with trunks only and no deeper node passes both commands and turns the slugless-trunk case red."
```

REVIEW GAP: codex — alternation

Claude alone read head `96f3a30fb`: converged, one Minor. It tried 65 kinds of edit and 180 random combinations, made a
reader fault for each of the six real-tree cases and saw each go red, and turned both suite targets red in seven ways.

**CL4-1, declined, and written down as the second accepted exception.** It takes deleting every deeper node of this
repository's own feature tree. A tree with no such node gives the case nothing to read, and a case that passes over
nothing is what the `> 0` is there to refuse. The first exception is the `## Items` table gone (round 1, CX-2).

**An older gap the review names, not a finding here.** Taking out `branch = []` at a `## ` heading in `parse_features`
leaves the suite green, on the base commit too. It is filed as a backlog row in the pull request that carries this task.

**Thrashing or prose floor?** Neither: no fold caused the finding, and rounds 3 and 4 folded nothing.
