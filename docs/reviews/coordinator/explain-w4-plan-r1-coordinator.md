# Plan of explain wave 4, the goal tree in a new project: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w4-plan
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: instrument tasks
    disposition: fixed
    summary: "The clone of P8 has an empty page root, so our archive link is dropped and the target can never be met."
  - id: CL-2
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: default branch
    disposition: fixed
    summary: "The private clone of the page runner takes origin/HEAD from whatever branch the main checkout is on."
  - id: CL-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: instrument tasks
    disposition: fixed
    summary: "The clone of P8 tests the local master, or nothing in CI, and not the commit under test."
  - id: CL-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: default branch
    disposition: fixed
    summary: "The plan says the existing fixtures of goal-tree.py stay as they are; most of the suite needs them to answer a new question."
  - id: CL-5
    severity: Major
    aim: deliverable
    fix_induced: false
    component: default branch
    disposition: fixed
    summary: "The refusal of cut 5 removes the words that row R5 of the spec requires."
  - id: CL-6
    severity: Major
    aim: deliverable
    fix_induced: false
    component: instrument tasks
    disposition: fixed
    summary: "The base commit for counting mutations is taken after cut 1 has merged."
  - id: CL-7
    severity: Major
    aim: deliverable
    fix_induced: false
    component: instrument tasks
    disposition: fixed
    summary: "Two of the three scripts cut 1 edits have no case with the prefix that the count reads."
  - id: CL-8
    severity: Major
    aim: deliverable
    fix_induced: false
    component: slice map and prices
    disposition: fixed
    summary: "Task 12 requires a target that needs Task 10, and does not wait for it."
  - id: CL-9
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: record file
    disposition: fixed
    summary: "The record file has no row under pending and 92 under decided; the case and its reason read the wrong map."
  - id: CL-10
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: record file
    disposition: fixed
    summary: "An existing mutation of backlog_vocab.py is exactly the new behaviour of cut 3."
  - id: CL-11
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: plain command
    disposition: fixed
    summary: "Three behaviours of the plain command are not settled."
  - id: CL-12
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: slice map and prices
    disposition: fixed
    summary: "All 18 workflow lines are in ci.yml."
  - id: CL-13
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: slice map and prices
    disposition: fixed
    summary: "The tasks add up to 40 mutation entries, not 44."
  - id: CL-14
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: slice map and prices
    disposition: fixed
    summary: "The status line says four points; there are five."
  - id: CX-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: instrument tasks
    disposition: fixed
    summary: "The same as CL-6."
  - id: CX-2
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: instrument tasks
    disposition: fixed
    summary: "The same as CL-1."
  - id: CX-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: plain command
    disposition: fixed
    summary: "The exceptions of today's guard on the served page are not named: the runner, and an explicit output path that is the served page."
  - id: CX-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: default branch
    disposition: fixed
    summary: "The branch lookup does not say what happens offline, with a stale record, in a worktree and in CI."
  - id: CX-5
    severity: Major
    aim: deliverable
    fix_induced: false
    component: instrument tasks
    disposition: fixed
    summary: "The targets of P4 do not require the page to be newer than the start."
  - id: CX-6
    severity: Major
    aim: deliverable
    fix_induced: false
    component: instrument tasks
    disposition: fixed
    summary: "The target of P1 (a) does not compare the whole list of components."
  - id: CX-7
    severity: Major
    aim: deliverable
    fix_induced: false
    component: slice map and prices
    disposition: fixed
    summary: "Task 10 keeps the owner's quoted words that the spec drops."
  - id: CX-8
    severity: Major
    aim: deliverable
    fix_induced: false
    component: instrument tasks
    disposition: fixed
    summary: "No target observes that CI's mutation sweep and growth check passed."
  - id: CX-9
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: slice map and prices
    disposition: fixed
    summary: "The same as CL-13."
  - id: CX-10
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: slice map and prices
    disposition: fixed
    summary: "The same as CL-12."
  - id: CX-11
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: record file
    disposition: fixed
    summary: "Where cut 3 is made is the plan's choice, not the owner's; two boundary cases are missing."
```

Both halves read `bf8301f47` and both say NOT CONVERGED. They agree on five points. The coordinator checked by hand and found true: CL-1 (the owner's page root is a link to `docs/explainers`),
CL-2 (`clone_tree` sets origin/master and origin's address, never origin/HEAD), CL-6, CL-8, CL-9 (0 pending, 92 decided), CL-10, CL-12, CX-3 (the guard reads `REGEN_MAIN_CHECKOUT` and
compares the resolved output path) and CX-7. The others are accepted on the reviewers' runs and are checked again by the folder. No finding is refuted.

Rulings where a finding leaves a choice:

- **CL-1, CX-2.** The clone's builder makes `<scratch home>/explainers` a link to the clone's own `docs/explainers`, as it is here. A case without the link is NOT MET. Task 7 gets a case for this too, so that cut 4 cannot merge with the defect.
- **CL-3.** A bare clone with `refs/heads/master` and HEAD set to the commit under test, then a clone of that. Uncommitted files are not tested, and the instrument says which commit it read.
- **CL-2, CX-4.** `clone_tree` sets origin/HEAD to origin/master; `regen-pages.py` with its list and suite joins Task 8. The rule stays: the local record, then the remote's answer. With no record and no
  network the fetch fails today as well, so nothing that works now is lost; say so. A stale record: the fetch of a branch that is gone fails and names `git remote set-head origin -a`; a record that
  names an older branch which still exists is a bound, written in the docstring. Say what a worktree and CI's checkout answer, by running both shapes locally.
- **CL-5.** The failure travels as `errors["merged"]`, `collect` does not raise, and the page from the earlier snapshot is still written. With no remote `origin`, today's words stay.
- **CL-6, CX-1.** The base is the commit before Task 2 merges, written as a literal by Task 1. If the comparison of the backlog page needs another base, it has its own name.
- **CX-3, CL-11.** The runner's exemption and the guard on an explicit output path stay as they are. A malformed registration file is a refusal with words, never a traceback and never "no runner". The page root is
  asked only by a mode that writes or prints the page. The registration file is tracked, so a worktree holds it and refuses as the main checkout does.
- **CX-8.** The instrument cannot see a CI run that has not ended. The acceptance record of Task 14 names each pull request's run and its conclusion for both checks, and the acceptance refuses a record without
  them. Look first at how wave 3's acceptance did it and do the same. The two pins of P1 (c) are suite cases that CI runs; the coverage table says so.
- **CX-11, and point 1 of the plan.** The root edit stays, as the plan's own choice. An empty or an unreadable record file behaves as today.

The hours are argued again for every task that grew, above all Task 8, and the totals follow. The fold goes to a fresh Fable subagent. The next round is one half.
