# Explain wave 3 checkers, Task 1: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w3-checkers-task1
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: suite rules
    disposition: fixed
    summary: "The rule for a suite here accepts a failed case and a wrong total when the exit code is 0 (Claude CL-6 is the same, graded Minor)."
  - id: CX-2
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: suite rules
    disposition: fixed
    summary: "The rule for a suite in the world accepts exit 4 without the count line, a NOT RUN line without a reason, and any total (Claude CL-1 is the same)."
  - id: CX-3
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: suite rules
    disposition: fixed
    summary: "A case printed twice hides a lost case in both suite rules (Claude CL-3 is the same)."
  - id: CX-4
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: situations and step rules
    disposition: fixed
    summary: "A word found in a traceback or a path passes as the checker's own report (Claude CL-5 is the same, graded Major)."
  - id: CX-5
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: situations and step rules
    disposition: fixed
    summary: "A crash that names the missing file passes as the goal-tree step's refusal (part of Claude CL-5)."
  - id: CL-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: suite rules
    disposition: fixed
    summary: "The world's own audit log counts as a file the suite left, so no suite-world target could ever be met."
  - id: CL-4
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: situations and step rules
    disposition: fixed
    summary: "The goal-tree step reads met with a CI step that never runs or cannot fail."
  - id: CL-7
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: suite rules
    disposition: fixed
    summary: "No case goes red when the written count of the rule for a suite here is not read."
  - id: CL-8
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: mutation manifest
    disposition: fixed
    summary: "Several lettered observations have no mutation, which the plan's Step 4 asks for."
```

Both halves read 6c48beddef0731d09f75edc11b7d7c1d06591706 and agree on the main fault: the new rules believe an exit code over the output beside it. Where they grade one fault differently, the stricter grade stands.

Every finding is to be fixed in this branch by a fresh builder; round 2 goes to Codex. "fixed" above is the decision; round 2 checks that it is true.

One meaning the plan left open is settled here, from what `scripts/fixture_git.py` says of exit 4 ("every case that ran passed; N cases NOT RUN"): the total a suite prints counts the cases that RAN. A suite with 39 cases run and 1 NOT RUN prints `1 cases NOT RUN` and `39/39 self-test cases passed`. Tasks 3 to 5 build to that.

Behaviours review: the plan's footer asks for one for this task, before the build. It was not run then. Claim H of both round 1 prompts asked for it instead; Claude's list of seven behaviours that S1 to S16 do not name is in its review, and each one is a finding above.

**Corrected 12-27, after round 2:** the nine findings above were recorded with `fix_induced: true`. That was a slip of the coordinator: round 1 read the first build, so no earlier round had a fix that could cause them. They now say `false`, as the round 1 rulings of the five page tasks do. Round 2 keeps its own answer (CX2-1 was caused by the round 1 fold). Read with the wrong value, `check-review-decision.py` answered ARCHITECTURE_REVIEW, since its rule wants two consecutive rounds of findings caused by a fix.
