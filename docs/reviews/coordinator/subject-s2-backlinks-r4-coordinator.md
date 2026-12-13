# Round 4 — `subject-s2-backlinks` (backlog #475 slice S2) — coordinator

```yaml
round: 4
fixes_nontrivial: true
subject: subject-s2-backlinks
halves:
  claude: gap
  codex: ran
findings:
  - {id: R4-CX-H1, severity: High, aim: deliverable, fix_induced: true, component: page-markup-title, disposition: fixed}
  - {id: R4-CX-L1, severity: Low, aim: deliverable, fix_induced: true, component: page-markup-subject-pages, disposition: fixed}
```

REVIEW GAP: claude — alternation (round 3 was Claude; round 4 is Codex's turn).

Codex: NOT CONVERGED. Self-tests passed under python3 and python3.12.

- **R4-CX-H1 (High):** `_TITLE_FRAME`'s `[^<>]*` attribute class lets an unterminated quote end early:
  `<meta x='><title>T</title>` gives `T`, where an HTML5 parser (jsdom) builds no title. That is the first
  falsifier in the architecture review's *Stop condition* (2): a non-empty title that is not the browser's.
- **R4-CX-L1 (Low):** the refusal note says "its link shows the file name" even when `key_link` refuses the
  name and no link is drawn.

**Disposition — the pre-committed retreat, not a fix to the pattern.** *Stop condition* (4) of
`docs/reviews/architecture-review-2026-12-12-page-title.md` says that if a wrong title is ever shown, `page_title`
returns `""` always, every back-link shows its file name, and no third reader is written. A quote-aware
attribute class would be a fourth version of the same reader; the rule was written so that this choice
is not made again under pressure. The retreat removes the title reader, so R4-CX-H1 has nothing left to
apply to. The refusal note goes with it, which answers R4-CX-L1. A link shows its file name, which is
already the fallback the plan specifies. Round 5 (Claude, by alternation) reviews the retreat; per
*Stop condition* (5), the thrashing is over when that round's findings do not come from this change.
