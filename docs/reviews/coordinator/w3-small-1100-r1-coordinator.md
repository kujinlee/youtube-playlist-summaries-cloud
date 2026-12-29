# Backlog #1100, #1101 and #1102, three faults the self-tests could not see: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: w3-small-1100
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: _real_tree_cases counts
    disposition: fixed
    summary: "The case misses a second gap text that stands in a span of another class, though the row says the one right text and no other."
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: _real_tree_cases counts
    disposition: fixed
    summary: "The same hole in four forms: another class, bare text, nested markup, an attribute before the class."
```

Both halves read `7f4e867a7`. Codex: NOT CONVERGED, one Major. Claude: converged, one Minor. It is one finding.

**CX-1 and CL-1, fixed together.** The row's own "Fails if" is a line that shows both texts, whatever tag they stand in, so
the Major is taken as such. `counts` now takes the tags out of the index line and of the heading and compares every gap text a
reader sees there with the one that is right: the comparison CL-1 wrote out and tried on all four forms. The mutation of
that case now puts the second text in a span of another class, the form that the older reading passed. No mutation is added.

**FOLD: coordinator —** both halves name the exact fix, and it is one expression in one case.

**What held:** no shipped command changed; the four mutations each die by the case they name; the port case runs after the
pool has ended, so no other run can change its answer; the pins, the lists and the growth row are right.
