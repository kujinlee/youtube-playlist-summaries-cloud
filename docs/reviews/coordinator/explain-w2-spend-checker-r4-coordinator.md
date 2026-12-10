# Round 4 — `explain-w2-spend-checker` — coordinator — Codex half; NOT CONVERGED (a run across the DST fall-back hour is under-counted)

```yaml
round: 4
fixes_nontrivial: true
subject: explain-w2-spend-checker
halves:
  claude: gap
  codex: ran
findings:
  - {id: X4-H1, severity: High, aim: deliverable, fix_induced: false, component: typed-times, disposition: fixed}
```

REVIEW GAP: claude — alternation (round 3 was the Claude half; round 4 is Codex).

Subject `102066dd`, the Phase 6 redesign fold from round 3. The review is `docs/reviews/codex/explain-w2-spend-checker-r4-codex.md`. Codex ran:
- self-test 33/33;
- the dry run, byte-identical;
- `check-selftest-counts --only check-spend-log.py`, which passed;
- `check-plan-code --mutate . --only scripts/check-spend-log.py`: 35 mutations killed, each attributed to its named case.

It also probed New Year, the leap day and Start == now independently, and they placed as intended. It found no transcript echo, and the three round 3 LOWs hold.

## Decisions — these bind the fold

- **X4-H1 (HIGH, BLOCKER under §0 Q4c: wrong spend numbers reported as correct).** The span arithmetic subtracts naive local times. A run from the first `01:10` to the second `01:50` on the US fall-back day therefore reads 40 minutes when it lasted 100.
  - **Not fix-induced.** The naive subtraction predates the redesign; the redesign only decides the year.
  - **Decision:** consistent with the redesign, **never guess**. A typed Start or End whose local wall time is ambiguous (the fall-back fold: the zone's offset differs between `fold=0` and `fold=1`) or nonexistent (the spring-forward gap) makes the line REFUSED. The refusal names the fix (type the run's minutes another way, or split it at the change) and echoes no transcript text.
  - Any span whose two ends carry different UTC offsets is computed from aware instants, so the spring-forward hour is not over-counted either.
  - Cases for both transitions. The fall-back case uses Codex's own input (01:10 → 01:50 read at 02:30); a spring-forward case uses a wall time inside the gap. Both must go red against `102066dd`.
- The round cap: this is round 4, so only a BLOCKER is fixed. Round 5 is the Claude half and checks only this fold; anything it finds short of a BLOCKER is filed.
