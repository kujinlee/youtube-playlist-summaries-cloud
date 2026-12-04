# Round 4 — `review-decision-661` — coordinator — after Phase 6: one BLOCKER (an unreadable file broke every subject), fixed

REVIEW GAP: claude — alternation (round 3 ran Claude; round 4 runs Codex only).

```yaml
round: 4
fixes_nontrivial: true
subject: review-decision-661
halves:
  codex: ran
  claude: gap
findings:
  - {id: XB1, severity: Blocking, aim: deliverable, fix_induced: true, component: read_round_files, disposition: fixed}
```

Codex reviewed `3d0e7b5b`: the Phase 6 redesign (`9c581d80`, `docs/reviews/coordinator/architecture-review-2026-12-03-review-round-ownership.md`)
plus its landing. Review: `docs/reviews/codex/review-decision-661-r4-codex.md`.
**Held:** no filename/header probe bypassed `round_owner`; `rounds_for` and `recorded_subjects` read only through
`round_index`, and the slice read uses the subject list it yields. Over the real tree, 239 subjects: 0 refusals and 0
differences in rounds or source files against `6dd83b27`. Two hand-applied mutations were each killed by their named case
(also by other cases, which the harness allows: it attributes, it does not require exclusivity). Gates rc 0.

- **XB1** (BLOCKER, fix-induced by Phase 6): `read_round_files` read every candidate file before ownership was decided, so
  one invalid-UTF-8 round file raised `UnicodeDecodeError` for EVERY subject, without naming the file. **Fixed in
  `eddc01fe`:** an unreadable file yields text None and `round_owner` refuses it for the subjects its NAME claims only.
  Two cases (an unrelated subject still reads its rounds; a claimed subject refuses naming the file), both red on
  `3d0e7b5b` (shown by hand, 196/198), and one mutation; the slice reads 62/62 killed.

**Loosening answers:** the two `finding:` lines are this branch's intended changes (the Major/Minor scale is backlog #661's
fix; a file whose header names another subject leaves the branch's glob by the backlog #656 design), not new loosenings.

**Round cap (review-method §0 Q4c):** this is round 4. Its one finding was a BLOCKER, so it was fixed rather than filed. The
fix is a scoped refusal proven by a red/green pair and a mutation, and it introduces no new ownership path, so no round 5
is convened. Thrashing: Phase 6 has run, and XB1 is in `read_round_files`, not the ownership function it redesigned.
