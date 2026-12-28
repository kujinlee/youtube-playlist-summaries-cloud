# Self-test cases that depend on timing (backlog #1082, #1095): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: timing-cases-1082
halves:
  claude: ran
  codex: ran
findings:
  - id: CL-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: shared deadline case
    disposition: fixed
    summary: "The new deadline case tries no time left under 2 s, so a runner that gives every call at least one second passes; the old case caught it."
  - id: CL-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: shared deadline case
    disposition: fixed
    summary: "The case name says no call starts after the deadline, but the fake child records no starts."
  - id: CL-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: grandchild case
    disposition: fixed
    summary: "The grandchild case goes red on a correct gate if sh needs over 1 s to write its pid file."
  - id: CX-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: shared deadline case
    disposition: fixed
    summary: "Same as CL-1."
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: time limit of a suite
    disposition: fixed
    summary: "A suite given three times its time limit passes all 129 cases, and the new mutation is named for the product although it edits the helper."
  - id: CX-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: time limit of a suite
    disposition: fixed
    summary: "The first half of the real-signals case does not wait until its suite is running, so it can pass on a suite killed while Python starts."
  - id: CX-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: grandchild case
    disposition: fixed
    summary: "Same as CL-3."
  - id: CX-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: time limit of a suite
    disposition: declined
    summary: "The patches of the clock and of Popen are visible to the whole process while they are active."
```

Both halves read `c223865a2`, and both found the same Blocker on their own.

**CL-1 and CX-1, to be fixed.** The Claude half ran the changed runner on `origin/master`, where the old case goes red, and on this head, where all 1126 cases pass. The harm in the gate would be at most one second per call, but a fault that was caught is caught no more. A call with half a second left is added. Codex also asks for a real child that expires on a later call. That is declined: the seconds handed to the child are what the runner decides, and the first call's real expiry shows that a child is stopped at the seconds it is given.

**CL-2, to be fixed.** The fake child counts its starts.

**CX-2, to be fixed.** It is older than this change: no case ever looked at the size of the limit. It belongs here because the new helper sees the limit that is handed over, so the case costs one comparison. The new mutation gets a name that says it edits the self-test's helper.

**CX-3, to be fixed.** Also older. The helper exists now, so the first suite uses it too.

**CL-3 and CX-4: Minor, to be fixed.** Codex calls it Major because a mutation names the case. None does: the case name is in no manifest. The Claude half measured at most 0.103 s over 200 starts, so the margin is wide. It is fixed all the same, since it is the fault these two rows are about.

**CX-5, declined.** Codex found no other caller that could see the patches, and says so. The suites run their cases one after another, and the one worker thread involved is the code under test.
