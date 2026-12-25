# Backlog #823 slice 1 and #824 (one runner for a suite split into parts): round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: suite-parts-823
halves:
  codex: gap
  claude: ran
findings:
  - id: CL-1
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-cleanup
    disposition: fixed
    summary: "an interrupt inside the cleanup leaves parts running and no stated bound says so"
  - id: CL-2
    severity: MINOR
    aim: deliverable
    fix_induced: true
    component: suite-parts-cleanup
    disposition: fixed
    summary: "the bound on lost statuses leaves out two inputs"
  - id: CL-3
    severity: MINOR
    aim: deliverable
    fix_induced: true
    component: suite-parts-cases
    disposition: fixed
    summary: "case 54 stays green when the kernel is asked about the first part only"
  - id: CL-4
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-protocol
    disposition: declined
    summary: "a part's whole output is read to show its last 20,000 characters"
```

REVIEW GAP: codex — alternation

FOLD: coordinator — the three fixes change no product line.

The Claude half converged: no false green, no signal to a process that is not ours, nothing above MINOR. It ran both suites,
sixteen altered summaries through ci-capacity's own self-test, and eleven combinations of problem, red and NOT RUN.

1. **CL-1, CL-2.** Wording in the module's stated bounds. The behaviour is the one round 2 accepted; the text now names an interrupt
   inside the cleanup, SIGCHLD ignored after the cleanup asked, and a part reaped after its status was read.
2. **CL-3.** Case 54 lists the reaped part last. With a `break` after the first question the case is now red, tried by hand.

**Declined.** CL-4: the parts are this repository's own suites, not a stranger's program. A part that prints
without end uses up memory and the run then dies with an error, which no reader takes for green.

**Thrashing or prose floor?** Prose floor. Round 2's fold caused CL-2's first half and CL-3, one sentence and one test, in
`suite-parts-cleanup` and `suite-parts-cases`; none is in `suite-parts-callers`, where round 1's fold caused three. No product line changes, so no
further round is owed.
