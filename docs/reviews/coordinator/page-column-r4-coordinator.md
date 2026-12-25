# Page column (backlog #1069): round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: page-column
halves:
  codex: ran
  claude: gap
findings:
  - id: CX-1
    severity: MAJOR
    aim: deliverable
    fix_induced: true
    component: page-column mark
    disposition: filed
    summary: "a class value whose separator is a no-break space is read as the mark, so the page gets no column (backlog #1080)"
  - id: CX-2
    severity: MAJOR
    aim: deliverable
    fix_induced: true
    component: page-column mark
    disposition: filed
    summary: "the fallback maximum of 860px narrows a marked element that sets only a wider `width` (backlog #1080)"
```

REVIEW GAP: claude — alternation

**Fourth bug hunt, no Blocking finding: both are filed as backlog #1080 and no code changes. The loop ends here, at the round cap.**

**Neither reaches a page we have.** Of the 42 marked fragments in `docs/explainers/`, none has a class value with a space outside ASCII, and none has a
rule that sets `width` on the marked element (scan of every `<style>` block against that element's tag, classes and id, 2026-12-25). The scan
does not read inline styles or descendant selectors. At worst, CX-1 leaves text across the window and CX-2 makes a page narrower than its author asked.

**Thrashing or not?** Both findings came from the round 3 change, and round 3's came from round 2's, so the arming condition is met by the letter. The
component is not the same one: rounds 2 and 3 were in the CSS reader, which Phase 6 had deleted; these two are in the mark that replaced it. No second
architecture review.
