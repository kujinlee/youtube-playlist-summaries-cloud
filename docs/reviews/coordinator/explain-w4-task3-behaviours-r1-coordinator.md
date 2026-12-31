# Explain wave 4, Task 3: ruling on the behaviours review (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w4-task3-behaviours
halves:
  codex: ran
  claude: gap
findings:
  - id: CX-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: task 3 order
    disposition: declined
    summary: "The tree under review lacks the subset and the constant of Task 1."
  - id: CX-2
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: task 3 cases
    disposition: fixed
    summary: "Five cases of the instrument's suite hold the known waves as 1, 2, 3 and go red when wave 4 joins."
  - id: CX-3
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: task 3 targets
    disposition: fixed
    summary: "The two backlog pages differ by their build stamps, so the comparison could not pass."
  - id: CX-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 3 targets
    disposition: fixed
    summary: "The sweep-lines target passes when the state report prints nothing."
  - id: CX-5
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 3 targets
    disposition: fixed
    summary: "Page and link targets pass over an empty page, an old page or a fragment that leads nowhere."
  - id: CX-6
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 3 targets
    disposition: fixed
    summary: "The refusal and the plain build are accepted for the wrong reason."
  - id: CX-7
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 3 targets
    disposition: fixed
    summary: "The served target names neither the id nor the since request it asks."
  - id: CX-8
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 3 world
    disposition: fixed
    summary: "The stand-in gh, the origin's tracking ref and the shut-out configuration are not specified."
  - id: CX-9
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 3 cases
    disposition: fixed
    summary: "The five negatives of the subset target do not hold the equality of the 24 ids."
  - id: CX-10
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 3 cases
    disposition: fixed
    summary: "Pin W4-2 does not hold that its step may not be excused."
  - id: CX-11
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: task 3 targets
    disposition: fixed
    summary: "The fetch of the features comparison does not carry over to the backlog page as it is."
  - id: CX-12
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: plan counts
    disposition: declined
    summary: "The counts the plan calls today's are older than this tree."
```

REVIEW GAP: claude — the plan's footer asks one Codex review of the list of behaviours; the code itself gets both halves in round 1

**CX-1, declined: my mistake, not the plan's.** The review's prompt said the tree holds Tasks 1 and 2. It holds Task 2 only; Task 1 is `PR #828`, not merged when the review ran. The slice map already puts Task 3 after both, and the build starts from a `master` that holds both. The reviewer built the 24 components by hand, so the rest of its answers stand.

**CX-2, fixed.** Confirmed: the text `the waves are 1, 2, 3` stands in those five cases of `scripts/check-explain-waves.py`.

**CX-3 and CX-11, fixed.** Confirmed: `gen-backlog-page.py` writes the minute of the build in two places. The row says what is set aside, and that a page without rows is no page. The relative age is a third use of the clock, which the review did not name.

**CX-4, CX-5, CX-6, CX-7, fixed** in the rows of the table. The common defect is a rule that is satisfied by nothing at all, so one case gives EVERY target an empty observation. A link that begins with a scheme is listed and not asked: the instrument reaches no network.

**CX-8, fixed in part.** The answers of `gh`, the tracking ref and the shut-out git configuration are written down. The environment needs no new rule: `build_world` makes it from nothing, and `wave4_world` is built on it. The thread's syntax is held by the template of Task 9 and, until then, by the lines the plan's probe ran.

**CX-9 and CX-10, fixed** by cases.

**CX-12, declined.** The table says which day its counts are from, and each task writes the pin it reads. The footer's checks compare the exact counts.

The loosening the answers name is Task 2's own change, ruled there; this review changes no code.

The estimate of new entries rises from 6 to 8. The reviewed list is the plan's, before any code; it is corrected in the commit that carries this ruling.
