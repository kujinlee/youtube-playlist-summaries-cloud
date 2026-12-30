# Explain wave 4, Task 1: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w4-task1
halves:
  claude: ran
  codex: ran
findings:
  - id: CX-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: closure step
    disposition: refuted
    summary: "The closure step passes when ten components are absent from both the subset and the map's own records."
  - id: CX-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: closure step
    disposition: refuted
    summary: "The comment of the CI step says nine components beyond wave 3 where the list has ten."
  - id: CX-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: WAVE4_BASE
    disposition: fixed
    summary: "The comment says never moved, while the plan sets the commit after the last merge of master."
  - id: CX-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: suite parts
    disposition: fixed
    summary: "The case that checks that the parts hold every group does not name the new group."
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: suite parts
    disposition: fixed
    summary: "The same as CX-4, found by the other half."
  - id: CL-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: spend log
    disposition: fixed
    summary: "The spend log has no section for wave 4."
```

Both halves read `40b89c743`. Claude: CONVERGED, two Minors. Codex: NOT CONVERGED, one Blocker and three Minors. No finding above Minor stands.

**CX-1, the Blocker, is refuted.** What it measured is true: the closure walks from the subset's own files, so a map without the goal tree and its nine has no gap. The closure was never the check of membership. That is the case `explain wave 4 P1: the subset holds wave 3 and the ten`, whose 24 ids are written out in the script, and CI runs that suite in the same job. The reviewer's map was built again and the suite run on it: that case was red and named the ten. Codex says so itself ("the separate self-test subset case catches this particular change"). Waves 1 to 3 divide the two questions the same way, and the plan asks for no more.

**CX-2 is refuted.** The comment reads "the goal tree, and the nine it reaches beyond wave 3": one and nine are the ten.

**CX-3.** The comment now says what the plan says: the last master merged here before this task landed, fixed from that landing on. The value stays right.

**CX-4 and CL-1.** `_self_test_wave4` is in both lists of the case. With the group dropped from the parts, the case is red; before the fix it stayed green. No count and no mutation changes: the entry that takes a group out of the parts still names this case.

**CL-2.** The section `Wave 4 (goal tree)` is there with this task's three runs; its checker answers 0 refusals.

FOLD: coordinator — each finding names its fix: one name in two lists, one comment, one section of a log that the plan gives to the coordinator. Suite 437/437 after it. Round 2 goes to Codex.
