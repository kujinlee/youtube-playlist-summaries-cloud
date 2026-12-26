# Explain wave 3, features page: plan round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w3-page-plan
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: links
    disposition: fixed
    summary: "the heading words goals and goal-tree vanish with their links"
  - id: CX-2
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: links
    disposition: fixed
    summary: "the page set is module state that a later caller inherits"
  - id: CX-3
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: build-order
    disposition: fixed
    summary: "the private file is not said to be on the destination filesystem"
  - id: CX-4
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: targets
    disposition: fixed
    summary: "the P6 target compares no names, titles or slugs between the two worlds"
  - id: CX-5
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: targets
    disposition: fixed
    summary: "J2 leaves out the paths written and the folders created"
  - id: CL-1
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: task-cut
    disposition: fixed
    summary: "Task 2 must require targets that only Task 3 makes pass"
  - id: CL-2
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: task-cut
    disposition: fixed
    summary: "Tasks 2 to 4 must edit the instrument and the plan says they do not"
  - id: CL-3
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: links
    disposition: fixed
    summary: "the same as CX-1, found by reading the row builder"
  - id: CL-4
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: targets
    disposition: fixed
    summary: "P7 (d) has no target"
  - id: CL-5
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: targets
    disposition: fixed
    summary: "the held words of P6 (g) have no check and no owner"
  - id: CL-6
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: build-order
    disposition: fixed
    summary: "the P6 edits to the page are in no step"
  - id: CL-7
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: seed-retry
    disposition: fixed
    summary: "one returned None cannot carry the three failure notes there are today"
  - id: CL-8
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: targets
    disposition: fixed
    summary: "K6 to K10 leave out the input that makes them fail"
  - id: CL-9
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: targets
    disposition: fixed
    summary: "M6 and the home-page target depend on whose home folder runs them"
  - id: CL-10
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: build-order
    disposition: fixed
    summary: "the private file has no stated place, nor the two replaces an order"
  - id: CL-11
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: task-cut
    disposition: fixed
    summary: "the fixture-variation pin file is never named"
  - id: CL-12
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: task-cut
    disposition: fixed
    summary: "Task 1 turns an existing wave case red without saying so"
  - id: CL-13
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: task-cut
    disposition: fixed
    summary: "a wave cannot be built with no acceptance function"
  - id: CL-14
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: task-cut
    disposition: fixed
    summary: "the CI step has no time limit"
  - id: CL-15
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: plan-text
    disposition: fixed
    summary: "a cited clause does not exist"
  - id: CL-16
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: targets
    disposition: fixed
    summary: "a missing backlog file gets no command to copy"
  - id: CL-17
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: plan-text
    disposition: fixed
    summary: "a comment beside the served pages becomes false"
```

Both halves ran and both say NOT CONVERGED. Two findings are one fault seen twice: CX-1 and CL-3, CX-3 and CL-10. All are accepted and all
are fixed in the plan's text; none changes the approved spec.

**The shape of it.** Eight of the fifteen above MINOR are of one kind: a case or a target that would pass without the thing the spec
asks for (CX-4, CX-5, CL-4, CL-5, CL-8, CL-9) or an order in which a required target cannot yet be met (CL-1, CL-2). The fold checks every
target and case against its spec clause, not only the ones named.
