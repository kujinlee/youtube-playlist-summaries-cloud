# Explain wave 4, Task 8: ruling on the behaviours review (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w4-task8-behaviours
halves:
  codex: ran
  claude: gap
findings:
  - id: CX-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: task 8 snapshot key
    disposition: fixed
    summary: "A rename of the branch between two snapshots reads as a merge."
  - id: CX-2
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: task 8 snapshot key
    disposition: fixed
    summary: "A branch that is not known is shown as master on a live page."
  - id: CX-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 8 snapshot key
    disposition: fixed
    summary: "story loses its cut before the ledger's words."
  - id: CX-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 8 failed lookup
    disposition: fixed
    summary: "The lookup's reason is handed on as a failed fetch."
  - id: CX-5
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 8 cases
    disposition: fixed
    summary: "A name that only another script uses counts as the suite's."
  - id: CX-6
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 8 cases
    disposition: fixed
    summary: "The list of stand-ins for git is not complete, and teaching all of them hides a lookup nobody asked for."
  - id: CX-7
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 8 lookup
    disposition: fixed
    summary: "The bound holds for each of two calls and not for the lookup."
  - id: CX-8
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 8 cases
    disposition: fixed
    summary: "No case for a branch with a slash, a HEAD that is a sha, an empty remote or a malformed record."
  - id: CX-9
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 8 failed lookup
    disposition: fixed
    summary: "The repair after a rename depends on the English text of git."
  - id: CX-10
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 8 lookup
    disposition: refuted
    summary: "backlog_status.py reads origin/master, but nothing that a new project runs reaches it."
  - id: CX-11
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: task 8 cases
    disposition: fixed
    summary: "Byte for byte is said of the git calls too, which do change."
  - id: CX-12
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 8 cases
    disposition: fixed
    summary: "The mutation entries name no edit and no killing case."
  - id: CX-13
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: task 8 cases
    disposition: declined
    summary: "The task could land as two pull requests."
```

REVIEW GAP: claude — the plan's footer asks one Codex review of the list of behaviours; the code itself gets both halves in round 1

The plan is corrected in `4b53845dd`, by a fresh agent under these rulings, which checked each finding against the code.

**CX-1, fixed.** Heads are compared within one branch only, and the change of branch has a line of its own.

**CX-2, fixed, narrower than the review asks.** No key means `master`, an empty value means not known, a name means that name. An old snapshot was logged only after the fetch of `master` had worked, so for it "no key" is a fact and needs no third state. A key written for `master` would change this repository's log and fingerprint.

**CX-3, CX-4, CX-5, fixed;** all three were known from backlog #1125, and are now in the section itself.

**CX-6, fixed** by a search that the plan names, and by a lookup nobody expects failing the suite at its end: `collect` never raises, so an exception could be swallowed.

**CX-7 and CX-8, fixed.**

**CX-9, fixed, and the repair itself was wrong** in the plan and in the review. After a rename `git remote set-head origin -a` alone exits 1; it works after `git fetch origin`. Whether the branch is gone is asked of the remote by exit code: 2 attaches the repair, 128, which is what being offline gives, does not.

**CX-10, refuted.** `LANDING_REF` has one reader, `landed_state`, which only `--migrate` calls. No hook, command file or shipped script runs that. In a project on `main` `--check` exits 0, and `--migrate` by hand says CANNOT RUN. The section says so in one line.

**CX-11 and CX-12, fixed.** The list now has 30 cases and 21 entries, 284 s. The plan's total is 57 entries and 1,027 s. Whether the sweep still fits with them is NOT RUN; it is the build's first step.

**CX-13, declined** as two pull requests, since each costs a CI run of hours. It is one, in two commits that are each green, in the review's order.

The loosening the answers name is Task 2's own change, ruled there; this review changes no code.
