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

**Thrashing or prose floor?** The rule arms, so an architecture review is owed before this lands: `suite-parts-cases` carried a
finding caused by the previous fix in round 2 (CX-4, the seconds of the growth row) and in round 3 (CL-3, the order of two items in
case 54). I think these are two unrelated slips under one label, but I chose the label, so that is for the review to say.
The first version of this paragraph said no round was owed and missed this; `check-review-decision.py` found it.
