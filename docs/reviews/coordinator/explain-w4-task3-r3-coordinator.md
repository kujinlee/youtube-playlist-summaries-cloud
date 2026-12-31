# Explain wave 4, Task 3: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: explain-w4-task3
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX3-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the backlog page compared
    disposition: declined
    summary: "The rule counts whole stamps, so two made-up pages with no footer stamp and a stamp in a row are called equal."
```

REVIEW GAP: claude — alternation

Codex read the coordinator fold at `bdc15edcc`: NOT CONVERGED, one Major. The fold itself held: all 86 zone names of 598 zones are found.

**CX3-1, declined.** Its three examples run as printed, and none of them is a pair of pages that this target can be given.

- The page `before` is always made by the generator at the fixed commit `3523d2c35`. That generator prints one Built stamp, in the footer. The third example needs a `before` page with no footer stamp.
- A row cannot hold a stamp: the generator escapes a row's text, so the bold tag arrives as `&lt;b&gt;`. I ran its `md` on such a text to see it.
- With a true `before` page, I ran what the finding fears for the other side. A page that lost its footer while a row holds a stamp: NOT MET, the pages differ. A page with a second, broken stamp: NOT MET. Both pages with a footer stamp and with row stamps that differ: NOT MET, two stamps each.
- The first example gives the rule two equal pages, and it answers that they are equal. That is what the target claims.
- What is left is a stamp with an impossible date in the page `after`: called equal. The date is the clock's, formatted by the generator, and the target sets the clock's words aside by design. No reader is told anything false.

A parser of the footer would be more code for pages that nothing makes.

**The bet of round 2 is kept.** It said that no finding would be above Minor and that no zone name would be missed.

**Loosening.** Not one: Codex answers all twenty lines so, and I agree.

No fold. Round 4 reads the tree after master, with Task 2 in it, is merged in. That is the final code: the pin and the time limit of the CI step change there.
