# Explain wave 4, Task 11: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w4-task11
halves:
  claude: ran
  codex: ran
findings:
  - id: CX-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: nightly sweep signal
    disposition: fixed
    summary: "A main checkout without the workflow hides both lines from a worktree that has it."
  - id: CX-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: nightly sweep signal
    disposition: fixed
    summary: "A workflow that vanishes while it is read, or a dangling link, counts as no sweep."
  - id: CX-3
    severity: High
    aim: deliverable
    fix_induced: false
    component: cases of cut 8
    disposition: fixed
    summary: "A permission error read as no sweep passes every case."
  - id: CX-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: nightly sweep signal
    disposition: fixed
    summary: "The comment of COLLECT_BOUNDS says every call to collect makes exactly the listed calls."
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: nightly sweep signal
    disposition: fixed
    summary: "On Python 3.14 a workflow that cannot be examined is skipped as no file, and both lines go."
  - id: CL-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: nightly sweep signal
    disposition: fixed
    summary: "The same as CX-1, seen with a main checkout on an older branch, sparse and bare."
  - id: CL-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: cases of cut 8
    disposition: fixed
    summary: "Three wrong readings pass every case: a file error swallowed, a permission error, only yml read."
```

Both halves read `d670adb79`, and both say NOT CONVERGED. They found the same two holes, each on its own.

**CX-1 and CL-2, fixed, at Codex's rating.** The plan named the main checkout, and the code followed it. A session in a worktree that has the workflow then says nothing of a red sweep when the main checkout stands on an older branch, is sparse or is bare. 273 of 601 local branches are older than the marker. The nightly run is there when the main checkout OR the running tree holds the workflow. This is the rule of Task 2's page guard, for the same reason. A project with neither still prints nothing, so the specification holds.

**The bound that stays, said in the docstring:** a session in a main checkout whose own files lack the workflow prints neither line. Nothing on disk there tells that project from one that never had the run.

**CX-2 and CL-1, fixed.** `is_file()` answers False for what it could not examine. Only what is known to be a folder is skipped; everything else is read, and an entry that cannot be read keeps both lines. Only a folder that is absent means no sweep.

**CX-3 and CL-3, fixed** by cases that inject the errors, since a permission bit does not stop root.

**CX-4, fixed in words.**

**Loosening.** Claude's half calls it a loosening of a report line, no gate; the fold closes the states it names, but for the bound above. Codex's answers on the goal tree page are about Task 2's code, which this branch carries, and were ruled there: the approved specification, Q1 B.

The rule changes in two places and its cases with it, so a fresh agent writes the fixes. Round 2 goes to Codex.
