# Explain wave 4, Task 6: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w4-task6
halves:
  claude: ran
  codex: ran
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: pending set with no record
    disposition: fixed
    summary: "A new project's row in an older form stops the page, and the refusal does not say how to repair the row."
  - id: CX-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: pending set with no record
    disposition: declined
    summary: "With no record the group check reads open rows with an old tick as open."
  - id: CX-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: pending set with no record
    disposition: declined
    summary: "A valid record that lost most of its decided rows passes the new case."
  - id: CX-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: words about the pending set
    disposition: fixed
    summary: "A case name, a mutation name, a comment and the inventory still state the old rule."
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: advice in the goal tree
    disposition: fixed
    summary: "For an answered row the goal tree advises a text that changes nothing where the row is not pending."
  - id: CL-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: pending set with no record
    disposition: fixed
    summary: "The same as CX-1, and the refusal speaks of pending rows to a project that has none."
  - id: CL-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: words about the pending set
    disposition: fixed
    summary: "The inventory's note on the module states the old rule."
  - id: CL-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: words about the pending set
    disposition: fixed
    summary: "The case name and the expect that repeats it must move together."
  - id: CL-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: pending set with no record
    disposition: fixed
    summary: "A dangling record reads as no record, and three wrong readings of a present one pass every case."
  - id: CL-6
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: words about the pending set
    disposition: fixed
    summary: "The inverted mutation's name says the opposite of its edit."
```

Both halves read `47b439059`. Claude: CONVERGED, six Minors. Codex: NOT CONVERGED, one Major, three Minors.

**CX-1 and CL-2: the rule stays, the refusal is fixed.** A project with no migration record is new to this backlog, and the template states the four words. Reading a row in a free form by the older rule is what hid the `needs-you` row, which this task exists to end. So a cell that begins with another word is refused, as a missing Status column always was. The refusal must tell the owner what to write, and it must not speak of pending rows, which such a project does not have. The comment that says a project without a record "never had" the older form says "is taken to have none".

**CX-2, declined; not a loosening of our gate.** In this repository the record is present and nothing is pending, so the group check reads each row by its word already. With no record it now does the same: a row whose word is `open` is open. The old answer called it closed for a tick in its text.

**CX-3, declined.** The case guards against the file being moved or emptied. The record is tracked, and a change to it is in the diff that a reviewer reads.

**CL-1, fixed in words only,** in the three places of `goal-tree.py` that hold the advice. It is wrong here too for each row that is not pending. One sentence is true for both kinds of row, so no condition is added.

**CL-5, fixed** by two more records in the case of the empty file, and by reading a dangling link as a file that is there.

**CX-4, CL-3, CL-4, CL-6, fixed.** The plan kept the mutation's place, not its name.

Codex called the change a loosening at `check-group-claims.py`, and Claude called it none; see CX-2.

The fixes touch four scripts, so a fresh agent writes them. Round 2 goes to Codex.
