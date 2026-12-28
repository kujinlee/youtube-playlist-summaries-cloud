# Explain wave 3 checkers, Task 5: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w3-checkers-task5
halves:
  claude: ran
  codex: ran
findings:
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: real-tree cases
    disposition: fixed
    summary: "No case renders this repository's own page any more, so a fault that only real row text sets off passes the suite."
  - id: CX-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: page suite mutations
    disposition: fixed
    summary: "A mutation says the ADR case builds no ADR folder, while its edit leaves the folder there and empty."
```

Both halves read `c8cd3d62b` and converged, with one Minor each. Both are fixed.

**CL-1.** The plan ordered the case on headings and index counts converted to a fixture, and gave nothing back for the real tree. The reviewer showed the loss with one fault, rows with a label over 150 characters not written: red before the change, green after it. The case "over the REAL tree, every index line's count is the card's own open-row count, by severity" now also renders the real page and reads each card back. No name, list or count changes. No mutation is added: the reviewer calls one optional, and the fault that shows the loss is an artificial one.

**CX-1.** The entry is renamed for what its edit does: the ADR case's ADR files are written outside the ADR folder.

**Loosening answers (Codex).** Three name the pass where a project keeps neither goal-tree file. That is Task 2's change, which this branch is stacked on, and spec C1 asks for it.

FOLD: coordinator — both findings name their exact fix, one line of the suite and one entry's name; nothing else is touched. Round 2 goes to Codex.
