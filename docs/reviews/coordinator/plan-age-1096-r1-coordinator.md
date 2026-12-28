# The stale plan (backlog #1096): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: plan-age-1096
halves:
  claude: ran
  codex: ran
findings:
  - id: CL1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: timeline
    disposition: fixed
    summary: "The timeline says agenda overtaken for a merge that a step names."
  - id: CL1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: merges_since
    disposition: fixed
    summary: "Only the first row of a list split by spaces, a slash or a range is read, so a named merge is called unnamed."
  - id: CL1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: plan rule text
    disposition: fixed
    summary: "The docstring does not say that a failed read is never logged, nor that a finished or expired plan is exempt."
  - id: CL1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: merges_since
    disposition: fixed
    summary: "A master commit with no final PR number is dropped and nothing says so."
  - id: CL1-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: plan clock
    disposition: fixed
    summary: "A clock change shifts the age by an hour and can hide a merge in the repeated hour."
  - id: CL1-6
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: merges_since
    disposition: fixed
    summary: "A repository younger than its plan gets a false NOT READ."
  - id: CL1-7
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: plan rule text
    disposition: fixed
    summary: "The row says the page judges the age at the reader's clock; it is the build's."
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: merges_since
    disposition: declined
    summary: "A step that names a PR in prose is said not to count; it does."
  - id: CX1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: merges_since
    disposition: fixed
    summary: "A merge-commit subject is not read as a pull request and nothing says so. Same fault as CL1-4."
  - id: CX1-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: merges_since
    disposition: declined
    summary: "A merge in the plan's own minute is not listed."
  - id: CX1-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: plan clock
    disposition: fixed
    summary: "The age is a difference of local clock readings. Same fault as CL1-5."
  - id: CX1-5
    severity: Major
    aim: deliverable
    fix_induced: false
    component: stale-plan note
    disposition: fixed
    summary: "The note finds its facts by searching a rendered line, so a thread's name can forge an age or cut the subject."
  - id: CX1-6
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: plan rule text
    disposition: fixed
    summary: "The backlog row still quotes the retired sentence in the present tense."
```

Both halves read `918d524bf`. Neither converged. Thirteen findings, eleven faults: two were found by both halves.

**CX1-1, declined: the probe read the wrong function.** Codex ran `step_refs`, which gives a step's STATUS source. The
digest reads the step's stored `refs`, which are every key the step mentions. I ran `parse_agenda` on the step
`work on PR #60`: it stores `[['PR', 60]]`. Claude found the same by running the digest. The fold adds a case that goes
from the plan's text to the STALE line, because no case held that path.

**CX1-3, declined.** A plan is stamped to the minute, and a plan is usually recorded just after a merge. To list a merge
of the same minute would call a new plan stale for the merge it was written after. The bound is written down.

**CL1-2, fixed for this reader only.** `_subject_names_row` also decides the states of rows, so it is not widened. The
separators are a comma, a space, a slash, `and` and `&`, and a range is expanded. A number behind a bracketed remark
(PR #675) stays unread, as a stated bound.

**CL1-4 and CX1-2, fixed by saying so.** Pull requests are squashed here, so no reader of merge-commit subjects is
built. A commit after the plan with no pull request number makes the list NOT READ, with the commit named.

**CL1-5 and CX1-4.** The age becomes the time that passed. The order of a merge and a plan inside the hour that the
clock repeats stays a stated bound: the stamps hold no zone, and it is one hour a year.

**CX1-5, fixed at its cause.** The stale facts become one structure in goal-tree.py, which the page, `--print`, the
note and the timeline (CL1-1) all read. Nothing searches a rendered line for a fact, and the note shapes every field.

**Loosening answers:** none names a loosening.
