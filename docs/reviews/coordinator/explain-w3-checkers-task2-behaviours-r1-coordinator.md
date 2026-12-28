# Explain wave 3 checkers, Task 2: ruling on the behaviours review (coordinator)

```yaml
round: 1
fixes_nontrivial: false
subject: explain-w3-checkers-task2-behaviours
halves:
  codex: ran
  claude: gap
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: task 2 cases
    disposition: declined
    summary: "No case holds that both name checks still run and refuse when the files are kept."
  - id: CX-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: task 2 cases
    disposition: fixed
    summary: "A dangling link at the answers path could be read as no goal tree and pass every listed case."
  - id: CX-3
    severity: High
    aim: deliverable
    fix_induced: false
    component: task 2 cases
    disposition: declined
    summary: "No case compares the count on the summary line with the tree."
  - id: CX-4
    severity: High
    aim: deliverable
    fix_induced: false
    component: task 2 cases
    disposition: declined
    summary: "No case holds the other faults and refusals with and without the goal tree."
  - id: CX-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: task 2 cases
    disposition: fixed
    summary: "L9 says as today of lines that today's script prints only when both files are sound."
```

REVIEW GAP: claude — the plan's footer asks one Codex review of the behaviour list; the code itself gets both halves in round 1

**CX-1 and CX-4, declined as already held.** The states they list are rows of the situations table in `check-explain-waves.py`: 11 to 18 and 20 (both files kept, each reader and each unreadable or empty file), 2 to 7, 27, 29, 31 and 33 (the faults with neither file), 21 to 26, 28, 30, 32 and 34 (the same with both), 35 to 44 (the refusals, with and without). `w3-checker-situations` runs all 46, and Task 2 itself makes it required, so the wrong scripts described cannot be merged. An empty answers file is not a row; the same refusal, `is not JSON`, is row 13.

**CX-3, declined as already held.** `w3_no_goal_tree_rule` compares the count with the tree on two runs, the second with one node more, and Task 2 makes that target required.

**CX-2, fixed.** No row of the table has a dangling link. L6 now has the link at each path in turn.

**CX-5, fixed.** The sentence said the wrong thing of today's script; what L9 wants is unchanged.

The reviewed list is the plan's, before any code. The plan is corrected in the commit that carries this ruling, and the task is built from the corrected list.
