# Explain plugin wave 3, page spec: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: spec-explain-wave-3-page
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "P6 lists the repository words it looks for, so a sentence about this repository that holds none of them would pass"
  - id: CX-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "P8 stages two composer failures and cut K promises the page is safe under any failure"
  - id: CX-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: owner-tables
    disposition: fixed
    summary: "Q5a option A says backlog links lead to a page, which P5 (a) makes false on the first build"
```

REVIEW GAP: claude — alternation (rounds 2 and later run one half; this round is Codex's)

52 of 59 fact rows ran and all 52 reproduced; the review names the seven it did not run and why. All three findings are
accepted. None is in text the round 2 fold wrote, so round 3 has no fix-caused finding and the DEFER written in the
round 2 ruling does not fire. The route stays a fold.

Both High findings have one shape: a promise about every case, with observations of a few. The answer is an observation
that covers the whole set, or a promise cut down to the set observed. Adding one more example would leave the shape.

What the fold must do:

- **CX-1.** P6 gains an observation over all the text the page shows by itself: the visible text common to the two
  worlds of (f), once each world's own input text is set aside, equals a text the instrument holds. A person reads that
  text once, at acceptance, and the record says so. A new sentence then fails the item until somebody has read it.
- **CX-2.** P8 names the kinds of failure as a closed list by what the generator can see: the composer does not end with
  0; it ends with 0 and writes no file; it ends with 0 and what it wrote holds no tray. Each has a run. Cut K and Q3 say
  the same list, and the rule in cut K is about the result (a page with a tray is replaced only by a page with a tray).
- **CX-3.** Q5a says both builds.
