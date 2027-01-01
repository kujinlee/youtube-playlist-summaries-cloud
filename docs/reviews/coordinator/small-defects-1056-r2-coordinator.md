# Plan gate marker: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: small-defects-1056
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX2-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: which plan a malformed record is about
    disposition: fixed
    summary: "A malformed record that names a symbolic link to the checked plan passes, because the link is listed on origin/master as a plan of its own."
  - id: CX2-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the checklist's sentence on the marker
    disposition: fixed
    summary: "A marker that names no plan keeps blocking too, and the sentence does not say so."
```

REVIEW GAP: claude — alternation

Codex on ecd1a88ee: NOT CONVERGED, one Blocker and one Minor. Of 1,909 generated lines none is refused that origin/master passes. All 13 new or changed mutations die through the case they name. The one flagged id, 63894ade3bc9, is CX2-1.

**CX2-1 stays a Blocker although no plan in this repository is a link:** a gate passes what origin/master refuses. The fix is to let only a plan that git lists as a regular file excuse a line. Round 1's ruling said "another plan that origin/master has", and a link to the checked plan is not another plan. The fix agent named this place in its report.

**Thrashing or prose floor?** Neither. The branch had this hole before round 1's fix too, in another form, and the rule stays the same.
