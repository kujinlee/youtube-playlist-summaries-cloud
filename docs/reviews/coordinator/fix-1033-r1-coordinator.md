# Backlog #1033, #1034 and #1035: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-1033
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: suite-evidence
    disposition: fixed
    summary: "the report counts characters after it normalises line ends, and says nothing of the change or of the added backslash (also CL-2)"
  - id: CX-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: suite-evidence
    disposition: fixed
    summary: "a suite's own file name is printed raw in the verdict line, so a name that spells a runner command reaches the CI log"
  - id: CX-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: suite-evidence
    disposition: fixed
    summary: "the final line end is dropped while the docstring says as printed"
  - id: CL-1
    severity: Low
    aim: deliverable
    fix_induced: false
    component: inventory-lines
    disposition: fixed
    summary: "the line above the fixed one still joins row ids with commas, so two different checkpoints read the same"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: self-tests
    disposition: fixed
    summary: "three behaviours can be broken with every case green: the count of different totals, interrupts passing through, the usage error's stream"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: inventory-lines
    disposition: fixed
    summary: "when the net's own print fails the exit is Python's 1, while the docstring says never"
```

Codex: NOT CONVERGED (2 MAJOR, 1 MINOR). Claude: CONVERGED (4 MINOR). Both ran all three suites green. Where the halves
differ on severity (CX-1 is CL-2) the higher one stands. Claude's CL-2 numbers are kept as they were written.

Rulings:

- CX-1, CL-2, CX-3: the count is of what the suite printed, taken before anything is changed. One short fixed sentence in
  the report itself says what the display changes: line ends are shown as line breaks, `##[` is shown with a backslash. The
  docstring says the same, and no longer says "as printed" of the whole. If the stream did not end with a line end nothing
  more is said.
- CX-2: every name taken from the tree goes through the same neutralising function as the suite's text, in the ONE place
  that builds the line. The fold looks for every other value this report prints that it did not write itself.
- CL-1: `_answer_moved` prints its ids in the same form as the fixed line, through one shared function. The fold greps
  the file for any other comma join of ids.
- CL-3: one case each, and a mutation each.
- CL-4: the docstring states the bound. No second net is added: a guard whose output cannot be written has nobody to tell.
