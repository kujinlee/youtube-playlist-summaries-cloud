# Explain wave 3, features page: plan round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w3-page-plan
halves:
  codex: ran
  claude: gap
findings:
  - id: CX-1
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: instrument
    disposition: fixed
    summary: "no target checks that the subset is exactly the fourteen components"
  - id: CX-2
    severity: MAJOR
    aim: deliverable
    fix_induced: true
    component: build-sequence
    disposition: fixed
    summary: "the private folder is made inside an output folder that may not exist yet"
  - id: CX-3
    severity: MAJOR
    aim: deliverable
    fix_induced: true
    component: ci-step
    disposition: fixed
    summary: "the CI step's time limit adds one child's bound to an estimate, which does not bound the step"
  - id: CX-4
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: instrument
    disposition: fixed
    summary: "the suites target reads case counts and not the exit status"
  - id: CX-5
    severity: MAJOR
    aim: deliverable
    fix_induced: true
    component: instrument
    disposition: fixed
    summary: "the mutations target accepts a case that is old or does not exist"
```

REVIEW GAP: claude — alternation

NOT CONVERGED: five MAJOR findings, no BLOCKER. All five are right and each names its fix.

**What the fold does.** The instrument holds the 14 component ids and compares them (CX-1). The output's folder is made in one stated
place, after the page has rendered and before the private folder, for all three ways an output is chosen, with a new case K16 (CX-2).
The CI step's limit comes from measured runs of the whole step, with what happens when it does not fit (CX-3). The six suites run once;
their exit status counts (CX-4), and a mutation's case must be one that run printed, under a prefix the base commit does not hold (CX-5).

**Found while folding.** The plan called the CI job `verify`. That job now only joins `verify-1` and `verify-2`, so the pins go to
`verify-2`, and a job of its own must join `needs` of `verify`.

**Thrashing?** No. Three findings come from round 1's fold, in three components (build sequence, CI step, instrument), one each. No
component had a fix-induced finding in round 1, which had no fold before it. If round 3 finds a fold-caused fault in one of the three,
the architecture review is due.

The review did not re-verify all of round 1's 22 findings and says so. Round 3's prompt asks for exactly those it left open.

FOLD: coordinator — every finding names its fix, the scope is what they name, a plan has no mutation anchors, and round 3 is Codex's.
