# Explain plugin wave 3 spec: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: spec-explain-wave-3
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: Blocking
    aim: deliverable
    fix_induced: false
    component: cuts
    disposition: fixed
    summary: "the first page of a new project does not build: exit 1, no page, because the generator never retries with the seed page"
  - id: CX-1
    severity: Blocking
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "item 10's byte equality ignores the commit, the dirty state and the other live inputs on the page (also CL-2)"
  - id: CX-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "items 3, 7 and 8 fail on less than they claim"
  - id: CX-3
    severity: High
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "item 8 passes a suite that reports every case NOT RUN"
  - id: CX-4
    severity: High
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "no item tests that nothing describes this repository and that no link is dead (also CL-7)"
  - id: CX-5
    severity: High
    aim: deliverable
    fix_induced: false
    component: cuts
    disposition: fixed
    summary: "cut M's links depend on build order and on later deletion (also CL-13)"
  - id: CX-6
    severity: High
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "item 7 tests neither the done: exception nor a malformed file"
  - id: CX-7
    severity: High
    aim: deliverable
    fix_induced: false
    component: cuts
    disposition: fixed
    summary: "cut J lacks wave 2's page-root cases"
  - id: CL-3
    severity: High
    aim: deliverable
    fix_induced: false
    component: cuts
    disposition: fixed
    summary: "one missing goal-tree file of the two passes as no goal tree"
  - id: CL-4
    severity: High
    aim: deliverable
    fix_induced: false
    component: cuts
    disposition: fixed
    summary: "cut L reverses an existing case while the spec says no behaviour changes here"
  - id: CL-5
    severity: High
    aim: deliverable
    fix_induced: false
    component: cuts
    disposition: fixed
    summary: "the backlog links are dead too when only the features page was built"
  - id: CL-6
    severity: High
    aim: deliverable
    fix_induced: false
    component: cuts
    disposition: fixed
    summary: "cut J has two readers the spec does not list: the server's root pages and a regen-pages case"
  - id: CL-7
    severity: High
    aim: deliverable
    fix_induced: false
    component: cuts
    disposition: fixed
    summary: "the page tells a new project that a hook rebuilds it, and explains this repository's own self-test"
  - id: CL-8
    severity: High
    aim: deliverable
    fix_induced: false
    component: owner-questions
    disposition: fixed
    summary: "two entries marked DECIDED go further than the recorded answers"
  - id: CL-9
    severity: High
    aim: deliverable
    fix_induced: false
    component: status
    disposition: fixed
    summary: "the figures rest on unmerged wave 2 work and the spec does not say so"
  - id: CL-10
    severity: High
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "each done item can be met by a wrong implementation"
  - id: CX-8
    severity: Low
    aim: deliverable
    fix_induced: false
    component: status
    disposition: fixed
    summary: "section 9 uses two exclusive options in one command"
  - id: CX-9
    severity: Low
    aim: deliverable
    fix_induced: false
    component: status
    disposition: fixed
    summary: "six dead links means two for each rendered node"
  - id: CL-11
    severity: Low
    aim: deliverable
    fix_induced: false
    component: status
    disposition: fixed
    summary: "the status line and section 6 state wave 2's rule differently"
  - id: CL-12
    severity: Low
    aim: deliverable
    fix_induced: false
    component: owner-questions
    disposition: fixed
    summary: "a smaller wave meets the stated goal and the owner is not shown it"
  - id: CL-14
    severity: Low
    aim: deliverable
    fix_induced: false
    component: status
    disposition: fixed
    summary: "words with two meanings: absent, page root, set, view, library only"
  - id: CL-15
    severity: Low
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "a browser is claimed where the driver uses jsdom"
```

Both halves: NOT CONVERGED. All findings accepted. Two of them (CL-1, CL-2 with CX-1) are BLOCKERs: the goal could not be
met, and a done item could never pass.

Rulings where there was a choice:

- CL-1: cut K gains the first page: the retry with the seed page is SHARED with `gen-backlog-page.py`, not copied. Item 2
  states that the page root is empty when the command runs.
- CX-1 and CL-2: item 10 runs both generators over one fixed input (same commit, documents, git history and page root, with
  the goals and goal-tree pages present), masks the whole provenance line, and names each intended text difference.
- CL-3 and CL-4: both files absent means no goal tree is kept. Exactly one absent stays CANNOT RUN and names the missing
  file. The existing case then keeps its expectation; the spec still says that cut L changes behaviour here.
- CL-5, CX-5 and CL-13: ONE rule for every link to another page, the backlog rows included: it is drawn as a link only when
  that page exists under the page root at build time, and as plain text otherwise. The bound is stated: a page added or
  deleted later is picked up by the next build. Item 5 builds twice, without and then with the other pages, and requires
  the links in the second build, so removing links cannot pass it.
- CL-6: the server file, the regen-pages case, `--print-out` and their suites enter cut J, with wave 2's Task 11 as the
  model, and the cut is priced again.
- CL-7: a line in cut K, as a named exception in section 3: the page claims no hook that is not installed, and the
  sentence on this repository's self-test goes.
- CL-8: the two marks become "recommended, by wave 2's reasoning" and go to the owner.
- CL-9: the status says the figures rest on wave 2's Task 15, and section 9 runs again on master after Task 16, before the
  plan.
- CL-10, CX-2, CX-3, CX-6: each done item asserts the exact exit code and message, and item 8 lists the exact cases that may
  be NOT RUN.
- CL-12: the owner sees the smaller wave and its hours beside the recommended one.
