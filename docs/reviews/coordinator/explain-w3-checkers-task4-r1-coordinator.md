# Explain wave 3 checkers, Task 4: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w3-checkers-task4
halves:
  claude: ran
  codex: ran
findings:
  - id: CL-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: real-tree cases
    disposition: fixed
    summary: "The first legal done line in docs/features.md turns the suite red with a false message."
  - id: CL-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: real-tree cases
    disposition: fixed
    summary: "A legal line between slug and for in a trunk turns the slugless-trunk case red."
  - id: CL-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: real-tree cases
    disposition: fixed
    summary: "A case name says requests quote retired slugs and nothing checks that they do."
  - id: CL-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: drive world
    disposition: fixed
    summary: "A driven case that reads this repository's ADR folder turns no case red."
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: real-tree cases
    disposition: fixed
    summary: "Same fault as CL-1, found alone by the other half."
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: real-tree cases
    disposition: fixed
    summary: "An extra space before the number of backlog row 381 ends the decorated-row case in StopIteration."
  - id: CX-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: real-tree cases
    disposition: fixed
    summary: "Same fault as CL-3, found alone by the other half."
```

Both halves read `40b7ea813`. Neither converged: two Majors and two Minors from Claude, two Majors and one Minor from
Codex; five faults in all, since each half found the `done:` fault and the over-wide name by itself.

**The rule this fold follows.** A case that reads this repository's own files may turn red only when those files are
wrong. An edit the plain checker accepts must leave it green. The three Major faults break that rule. Claude reports
that the two it found turn older cases red on the base too: the split made them visible, it did not cause them.

**CL-1 and CX-1, fixed by removing the case.** "No node carries `done:`" is a fact of today and no rule of the tree.
The rule, that no `done:` line means the threads file is not read, keeps its fixture case. The plan's table asks for a
real half for each of the five split cases; this one is declined, because it has nothing lasting to say. CX-1's
conditional version is declined too: the plain checker already judges real `done:` lines.

**CL-2, fixed.** The trunk's whole block is removed, not two neighbouring lines, and a fixture trunk with a line
between them holds it.

**CX-2, fixed.** The place for the decorated row is found from the parsed `## Items` table, not from the spelling of
row 381. If there is no table, the failure says so and names the file.

**CL-3 and CX-3, fixed by a narrower name.** The checker's rule is that no name is refused. That a request quotes a
retired slug is history, and a case that demanded it would break the rule above.

**CL-4, fixed.** One driven tree leans on an ADR that exists only in the folder it builds, with a mutation that leaves
`ADR_DIR` out.

**The class.** The fold tries legal edits on every real-tree case that remains, not only on the ones named here.

**Loosening answers:** none names a loosening.
