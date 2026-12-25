# Explain wave 3, features page: plan round 3 ruling (coordinator)

```yaml
round: 3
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
    component: seed-retry
    disposition: fixed
    summary: "the regression case for a composer that names no remedy cannot tell one call from two"
```

REVIEW GAP: claude — alternation

NOT CONVERGED: one MAJOR finding, on the plan's own text and not on a fold.

**The fold.** Case K4's stand-in now records each call, and the case wants exactly one. The mutation it is proven by adds a second.

**What the review held.** All 22 findings of round 1 and all five of round 2 are addressed in the plan's text, one line each, with the
plan line. No fault caused by round 2's fold. It says it did not run the plan's code, check every caller list, or prove that a new CI job
meets every aggregate gate. Round 4 is asked for the first two; the third matters only if the step outgrows `verify-2`.

**Thrashing or prose floor?** Neither: 22, then 5, then 1 finding, and none of this round's comes from a fold.
**Round cap:** round 4 is the 4th bug hunt, so from it on a finding is filed unless it is a BLOCKER.

FOLD: coordinator — the finding names its fix, the scope is one case, a plan has no mutation anchors, and round 4 is Codex's.
