# Explain plugin wave 5, the plan: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w5-plan
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: Task 3
    disposition: fixed
    summary: "The header reader finds a header with no ADR part but not one with no backticks, so the R10 case cannot pass with the reader the plan names. Same as CL1-1."
  - id: CX1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: Task 1
    disposition: fixed
    summary: "The task requires an old-page observation to go NOT MET and also fails if any older target changes its answer."
  - id: CX1-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: G2
    disposition: fixed
    summary: "The targets omit the empty root with an earlier page, most predicates on the smallest-data run, and an extra card."
  - id: CX1-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: G1
    disposition: fixed
    summary: "A closed subset with extra or substituted members passes, because the 25 members are not compared exactly."
  - id: CX1-5
    severity: Major
    aim: deliverable
    fix_induced: false
    component: G4
    disposition: fixed
    summary: "The target refuses only the literal 716, not any other invented count. Same as CL1-3."
  - id: CX1-6
    severity: Major
    aim: deliverable
    fix_induced: false
    component: Task 3
    disposition: fixed
    summary: "thread_prs keeps the first document's commit for a shared pull request number, so the card can show the older date. Same as CL1-6, rated Minor there."
  - id: CX1-7
    severity: Major
    aim: deliverable
    fix_induced: false
    component: Task 1
    disposition: fixed
    summary: "The task orders edits to the spec that its own FAILS IF forbids. Same as CL1-10, rated Minor there."
  - id: CX1-8
    severity: Major
    aim: deliverable
    fix_induced: false
    component: old git
    disposition: fixed
    summary: "The spec says the plan runs git older than 2.47 before it builds; the plan leaves it to the owner."
  - id: CX1-9
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: hours
    disposition: fixed
    summary: "163 minutes is an all-in rate for a build task, not the average of twelve build runs."
  - id: CX1-10
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: sweep price
    disposition: fixed
    summary: "check-sweep-growth.py reads committed blobs, so the entries are committed before the allowance is added."
  - id: CL1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: Task 3
    disposition: fixed
    summary: "The header without backticks is not found, and the stop rule fires only if neither form is found. Same as CX1-1."
  - id: CL1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: Task 1
    disposition: fixed
    summary: "Putting written_by_run into w4_page_run turns a right wave 4 row NOT MET with either start state, and the named suite cases cannot see it."
  - id: CL1-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: G4
    disposition: fixed
    summary: "No target fails on a fixed file count other than 716. Same as CX1-5."
  - id: CL1-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: G8
    disposition: fixed
    summary: "No target runs the plain command with the page root variable unset and looks at the file it writes."
  - id: CL1-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: Task 2
    disposition: fixed
    summary: "The features page named as the model writes a bare page when the composer fails; the goals page must write nothing."
  - id: CL1-6
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: Task 3
    disposition: fixed
    summary: "A spec and plan pair can show a pull request's older commit. Same as CX1-6."
  - id: CL1-7
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: Task 2
    disposition: fixed
    summary: "An empty diff is impossible because one line holds the build time and the commit."
  - id: CL1-8
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: Task 1
    disposition: fixed
    summary: "wave5_world on wave4_world would hold wave 4's subset and a committed data file."
  - id: CL1-9
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: targets
    disposition: fixed
    summary: "Four targets lack NOT MET cases for clauses of their done items."
  - id: CL1-10
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: Task 1
    disposition: fixed
    summary: "Two ordered spec edits contradict the task's FAILS IF. Same as CX1-7."
```

Both halves say NOT CONVERGED. Every finding is accepted; none is a Blocker. "fixed" means that the fold which follows this ruling
makes the change. The bet ("no Blocker and at most three Majors") is lost: counted once each, there are ten Majors.

**What I read in the code myself.** `ANCHOR_CLAIM` in `scripts/check-anchors.py` requires backticks. `thread_prs` in
`scripts/gen-goals-page.py` merges with `setdefault`. `w4_page_run` is called a second time on a project built before. The rest
rests on the reviewers' runs.

**How each choice is settled**

- **CX1-1, CL1-1.** The one reader is widened in its owner, `scripts/check-anchors.py`. No second reader. The effect on the gate
  over this repository's documents is measured before the plan is written down. `scripts/check-goal-status.py` compares its copy
  with that pattern, and `W3_SUITE_LISTS` holds the suites' case names, so both join the task.
- **CX1-2, CL1-2.** `w4_page_run` stays as it is. `written_by_run` serves `fetch_under_root` and wave 5; only the judgement
  `_page_age_faults` is shared. The one older target whose answer may change is the one backlog #1150 asks for, and only on an
  old page taken for a new one.
- **CX1-6, CL1-6.** Major: the approved spec promises the newest commit.
- **CX1-7, CL1-10.** Major or Minor makes no difference to the fix: except the two ordered places.
- **CX1-8.** The fold runs the old git in a container. It is not a question for the owner.
- **CL1-5.** The done item decides: a failed compose writes nothing and exits other than 0.

**Thrashing or prose floor?** Neither: this is the first round. Most of the Majors are one class: a target that observes less than
its done item promises. The fold therefore goes through every clause of G1 to G8, not only the ones named here.
