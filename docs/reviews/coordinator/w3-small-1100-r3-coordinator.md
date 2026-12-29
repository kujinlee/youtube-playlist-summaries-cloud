# Backlog #1100, #1101 and #1102, three faults the self-tests could not see: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: w3-small-1100
halves:
  codex: alternation
  claude: ran
findings:
  - id: CL3-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: _real_tree_cases counts
    disposition: declined
    summary: "A second gaps span in another spelling or other words was red under the older span reading and is green now."
  - id: CL3-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: _real_tree_cases counts
    disposition: declined
    summary: "A trunk heading that itself holds words such as 3 gaps turns the case red on a right page."
```

Claude alone read `dd248e117`: converged, two Minors.

REVIEW GAP: codex — alternation

**CL3-1, declined.** True, and caused by the round 1 fix. The case answers backlog #1100: the page's two texts shown together. It
sees both in any markup. What it lost is a third text, or one of the two respelled by hand, inside a `gaps` span. No code
writes one, and a comparison with the two known texts cannot stand for all others.

**CL3-2, declined.** It needs a trunk heading that says "N gaps" itself; it is loud, and the red case names the node.

**A correction to round 2.** That ruling said the hole of CX2-1 is older than the round 1 fix. This holds for a span of another
class, which is what Codex tried; for the same text in a `gaps` span it does not: that is CL3-1. The reviewer found that the
decline stands on its other reasons.

Nothing is folded.
