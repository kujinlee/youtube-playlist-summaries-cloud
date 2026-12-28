# Backlog #1100, #1101 and #1102, three faults the self-tests could not see: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: false
subject: w3-small-1100
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: _real_tree_cases counts
    disposition: declined
    summary: "A second gap text whose dash is written as a numeric character reference is not seen by the case."
```

Codex alone read `b75782ab2`: NOT CONVERGED, one Major.

REVIEW GAP: claude — alternation

**CX2-1, declined.** The observation is right: `&#8212;` in the source is a dash to a reader and is not one to the case. But no path
of the page writes it. Both gap texts come from one place each, `NO_AREA` and `gap_label`, and pass through `esc`, which
leaves a dash alone; the script holds no character reference for one. To meet this, somebody would have to write a second copy
of the sentence by hand, in another spelling. Such a copy could as well use other words, which no comparison with the
page's two texts can see, so decoding would close one spelling of an open list. Backlog #1100 asks for both texts
"together", the two that the page has, and those the case now sees under any tag. The hole is older than the round 1 fix.

**What Codex left open, run by the coordinator** on a staged copy at `b75782ab2`: every mutation of this manifest whose edit
or expected case touches the gap text, ten in all, dies by the case it names; the control run is 132 of 132.

Nothing is folded.
