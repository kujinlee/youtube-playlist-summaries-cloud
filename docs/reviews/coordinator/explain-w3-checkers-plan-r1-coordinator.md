# Explain wave 3 checkers plan: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w3-checkers-plan
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: Blocking
    aim: deliverable
    fix_induced: false
    component: the instrument's mutation check
    disposition: fixed
    summary: "cut L is registered in Task 2 but check-features.py prints no passed-case lines until Task 4"
  - id: CX-1
    severity: Blocking
    aim: deliverable
    fix_induced: false
    component: the instrument's mutation check
    disposition: fixed
    summary: "the same, and wave3_suites runs neither checker, so their passed names are always empty"
  - id: CL-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the instrument's mutation check
    disposition: fixed
    summary: "fetch_w3_mutations cannot read a script outside WAVE3_BASE_COUNTS; Task 3 is red too"
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the checkers plan
    disposition: fixed
    summary: "the local mutation command of Task 5 is refused by the ten-minute guard"
  - id: CX-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the checkers plan
    disposition: fixed
    summary: "the acceptance steps would observe new worlds instead of the acceptance run's own"
  - id: CL-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the checkers plan
    disposition: fixed
    summary: "an existing case goes red in Task 1 and the plan does not say what it becomes"
  - id: CL-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the checkers plan
    disposition: fixed
    summary: "L5 holds today and is listed as failing"
  - id: CX-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the checkers plan
    disposition: fixed
    summary: "the same as CL-4"
  - id: CL-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the checkers plan
    disposition: fixed
    summary: "the same command as CX-2, and the split case's kept name is not stated"
  - id: CL-6
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the checkers plan
    disposition: fixed
    summary: "planted cannot remove files and a copy of docs alone lacks the script"
  - id: CL-7
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the checkers plan
    disposition: fixed
    summary: "Tasks 1 and 6 omit the instrument's case count and fixture-variation list"
  - id: CL-8
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the checkers plan
    disposition: fixed
    summary: "need_base is tied to the page's base commit"
  - id: CL-9
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the checkers plan
    disposition: fixed
    summary: "only the G2 entry can need re-binding"
  - id: CX-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: accept_world
    disposition: declined
    summary: "the injected port finder of the page build; ruled on in that build's rounds 1 and 6"
```

**The blocker was found by both halves independently and traced by the coordinator:** `wave3_suites` runs only the scripts of `WAVE3_BASE_COUNTS`,
and `fetch_w3_mutations` reads passed names from its output alone. No cut that names a checker could be met.

**CX-5 is declined.** It is about code of the page build, not of this plan. Only a caller's own injected finder reaches that path, and the page
build's own reviews ruled on it twice.

**The corrections were written by a fresh Opus agent**, which then read the plan as each task's builder and corrected twelve more faults of the same two
classes: a required target red before the work it needs, and a step whose named function cannot do what is asked. They are in the plan and round 2 reads them.

**Run after the corrections:** check-docs, check-anchors, check-reference-namespace, check-plan-task-order, check-plan-file-tags, check-doc-citations, all exit 0.
Not run: nothing of the plan is built, so none of its targets or cases could be.
