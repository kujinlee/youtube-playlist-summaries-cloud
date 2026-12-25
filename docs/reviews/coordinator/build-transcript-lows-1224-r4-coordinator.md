# Transcript titles (backlog #973, #974, #975): round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: build-transcript-lows-1224
halves:
  claude: "GAP: alternation"
  codex: ran
findings:
  - id: CX-1
    severity: Low
    aim: deliverable
    fix_induced: true
    component: refresh-answers
    disposition: declined
    summary: "the carried cache note says every title is made again although some were not tried; stop condition 1 of the redesign is met; filed as backlog #1063"
  - id: CX-2
    severity: High
    aim: deliverable
    fix_induced: true
    component: title-cache
    disposition: declined
    summary: "a cache file that is there but may not be read is replaced by an empty one, now before the first call; master replaces it too, at the end of the pass; filed as backlog #1063"
  - id: CX-3
    severity: Low
    aim: deliverable
    fix_induced: true
    component: title-cache
    disposition: declined
    summary: "a pass with nothing due writes the cache twice, so it can fail on the second write; filed as backlog #1063"
  - id: CX-4
    severity: Low
    aim: deliverable
    fix_induced: true
    component: title-suite
    disposition: declined
    summary: "case 4.21 gives a child one real second and can go red on a busy runner although the product is right; filed as backlog #1063"
```

REVIEW GAP: claude — alternation

The Codex half (gpt-6.1-terra) ran the suite, 152 of 152, and its own probes.

**All four are filed as backlog #1063, and nothing is folded.** Two rules say so. This is the fourth bug hunt, the round
cap, and none of the four is a Blocking finding. And CX-1 shows stop condition 1 of the redesign
(`docs/reviews/architecture-review-2026-12-24-refresh-answers.md`), whose text is: the review stops folding and reports.

**CX-2 by reading the code:** `load_titles` answers an empty cache for a file it may not read, and `save_titles` replaces
the file. On master (b65564386) the same replacement happens in the `finally` at the end of the pass, so the loss is not
new. What the redesign changed is the moment: before the first call instead of after the last. What is lost is model-made
titles, which can be made again; no transcript is touched. It needs a cache file without read permission in a directory
that can be written. That is why it is not Blocking.

**CX-1 is a carried sentence.** The builder's report named the same edge. The words are older than the redesign; the
redesign put them into an account that promises facts only.

**The loosening answers** that say "finding" describe four intended changes, not faults: the cut-off passed as a duration
(backlog #975), a start-up longer than the slack (the written bound of `child_span`), the wait for the page lock after a
pass has run, and the 200 answer after a read exception (both backlog #974).

**Not checked by this half:** two breaks for every new case, and that each mutation goes red by the case it names (the
builder ran ten of them by hand; CI runs the manifest); every changed sentence; every path by which text reaches HTML.
