# Explain wave 3 checkers, Task 2: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w3-checkers-task2
halves:
  claude: ran
  codex: ran
findings:
  - id: CX-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: goal-tree flag
    disposition: fixed
    summary: "If both goal-tree files vanish between the flag's test and the later one, the strict run passes without reading either."
  - id: CX-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: case on a copy of this tree
    disposition: fixed
    summary: "L8 removes done lines only where a line end follows, so one that ends the file without a newline would turn it red."
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: goal-tree flag
    disposition: fixed
    summary: "A misspelt --goal-tree is a plain run, and a plain run now passes with neither file."
  - id: CL-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: wave 3 CI step
    disposition: fixed
    summary: "The comment of step W3-2 says that the step holds every target of wave 3, and it holds 21 of 27."
  - id: CL-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: wave 3 CI step
    disposition: declined
    summary: "The cap of step W3-2 is still a start value, though the plan has this task set it from a measured run."
```

Both halves read `273206dd7`. The Claude half found no Blocker and no Major; Codex reports one of each. The severities below are mine.

**CX-1: Minor, to be fixed.** The logic is as Codex says, and it showed it with a hook that removes the files at that moment. In the CI job nothing else runs that could remove both files within those milliseconds, so no missing goal tree passes there. The fix is one clause: a run that was given `--goal-tree` always reads both files, whatever the later test says. That is also what the flag means.

**CX-2: Minor, to be fixed.** Codex calls it Major. It needs a `done:` line that is the last of `docs/features.md` and has no newline after it. The file has no `done:` line today, and the Claude half saw the same edge and left it as a note. The pattern gets an optional line end.

**CL-1: Minor, to be fixed.** Before this change a misspelt flag still ended in a refusal where the files were missing. Now it ends in a pass, so the change made it matter. An argument that the script does not know is refused with exit 2. The three calls in `ci.yml` pass nothing else; the fold checks the other callers first.

**CL-2: Minor, to be fixed.** One clause in a comment.

**CL-3, declined as a change to this branch now.** It is right that it is owed. The run of Task 1's pull request gives the first measured time, and the cap is set from it before this branch is pushed. If that run gives no usable time, the cap stays and the comment says so.

**Loosening answers of Codex.** Two of its lines name the pass where a project keeps neither goal-tree file. That is the change that the approved spec asks for (C1), and the strict step in CI is what keeps it out of this repository.

Not run in this round: `w3-mutations-grew` by a reviewer (the builder reports it met), the other 75 mutations of the checker and the 338 of `check-explain-waves.py` (CI's sweep).
