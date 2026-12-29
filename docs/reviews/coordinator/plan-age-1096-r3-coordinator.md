# Backlog #1096, the stale plan warning: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: plan-age-1096
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX3-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: stale-plan note
    disposition: declined
    summary: "The new mutation turns a second case red too, since the stand-in goal-tree of that case has no plan_done."
```

REVIEW GAP: claude — alternation

Codex alone read the round 2 fold at `4e989f72a`: converged, one Minor finding. It also ran again the inputs of round 1
that round 2 had left.

**CX3-1, declined.** The fact is right; the rule it is held to was my prompt's, and it was too strict. The sweep asks that
each case an entry names goes red exactly once, and allows other cases to go red with it. The finished-plan case is
the one named, and it goes red for the fault itself (Codex saw the same). To teach the stand-in `plan_done` would add
code to a test for a method that the function under test does not call.

**Loosening answers:** none names a loosening.

**Thrashing or prose floor?** Prose floor. Rounds 2 and 3 each have a finding caused by the fold before, in the component
`stale-plan note`: a comment, a mutation's name, a missing case, and now a mutation's side effect. None is a fault of the
note itself, and nothing is folded here, so no further round follows from it.
