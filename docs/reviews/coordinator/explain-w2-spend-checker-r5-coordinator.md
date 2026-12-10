# Round 5 — `explain-w2-spend-checker` — coordinator — Claude half; the DST fold holds; CL5-M1 + CL5-L1 FIXED in the next fold

```yaml
round: 5
fixes_nontrivial: true
subject: explain-w2-spend-checker
halves:
  claude: ran
  codex: gap
findings:
  - {id: CL5-M1, severity: Medium, aim: deliverable, fix_induced: true, component: typed-times, disposition: fixed}
  - {id: CL5-L1, severity: Low, aim: deliverable, fix_induced: true, component: typed-times, disposition: fixed}
```

REVIEW GAP: codex — alternation (round 4 was the Codex half).

The subject is `git diff c9fc0721..ebda46cd`, the X4-H1 fold. The review is `docs/reviews/claude/explain-w2-spend-checker-r5-claude.md`, on head `ebda46cd`. Its results:
- **Self-test:** 36/36, under eight machine zones.
- **Mutation slice:** 38/38 killed.
- **Transitions probed:** US 2026/2027, London, Lord_Howe (30 min) and Apia. No miscount, no wrong accept and no wrong refusal.
- **Year placement:** it composes with the refusal.
- **`place()` in UTC:** it hides no behaviour change.
- **Wave-1 dry run:** byte-identical.

**The round cap (§0 Q4c):** neither finding is a BLOCKER, so both are FILED for the next docs batch.
- **CL5-M1:** the machine-zone (`tz=None`) branch, the one real use takes, has no case that pins the refusal. The fix is a subprocess case with `TZ=America/Los_Angeles`, or one injectable resolver. The behaviour is correct today, verified by hand.
- **CL5-L1:** a year-1 typed time is refused with Python's own text rather than a named field. Before the fold this was an uncaught crash.

These are not thrashing: round 4's X4-H1 was not fix-induced, so this is the first fix-induced round in `typed-times` since the Phase 6 redesign.

## ⟳ Superseded the same hour — FIXED, not filed

`check-review-decision.py` counts `filed` as OPEN, since a deferral is not an answer about this branch. So filing both left convergence unreachable from the record. Both fixes are small and the review states them, so they are FIXED in the next fold:
- CL5-M1: a machine-zone case run as a subprocess under `TZ=America/Los_Angeles`.
- CL5-L1: the year-range refusal names the field.

Round 6 is the Codex half and reviews only that fold.
