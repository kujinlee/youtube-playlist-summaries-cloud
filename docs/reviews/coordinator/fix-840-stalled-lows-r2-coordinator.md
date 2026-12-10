# Round 2 — `fix-840-stalled-lows` — coordinator — Codex half; two MEDIUMs, one rule replaces the list of disagreements

```yaml
round: 2
fixes_nontrivial: true
subject: fix-840-stalled-lows
halves:
  claude: gap
  codex: ran
findings:
  - {id: X2-M1, severity: Medium, aim: deliverable, fix_induced: false, component: capacity-advice, disposition: fixed}
  - {id: X2-M2, severity: Medium, aim: deliverable, fix_induced: false, component: capacity-advice, disposition: fixed}
```

REVIEW GAP: claude — alternation (round 2 runs one half; round 3 is Claude's).

**Subject:** the code at `45f04099`. Review: `docs/reviews/codex/fix-840-stalled-lows-r2-codex.md` (NOT CONVERGED, no BLOCKER).

**`disposition: fixed` records what the fold is briefed to do; it is true once that fold lands.**

- **X2-M1.** Both reads hold a run in flight with different status words, so the line can cancel the one that is running.
- **X2-M2.** Only the status read holds a run, and the line can keep it although it has ended.
- Commit `f80fc68e` gives the same advice in both, so neither is caused by the round-1 fold. They are the two states that
  round 1's rule, decided here by the coordinator, left out.
- **Decided:** the rule stops listing kinds of disagreement. When there is a recent answer, every counted run must be in both
  reads with the same status word; any that is not is in doubt, and then no run is named for cancelling. The count is
  unchanged. With no recent answer (failed, late or empty) there is nothing to compare, and the advice stays as it is.
- **The cost, accepted:** a run older than the recent answer's newest 100, or one in a status word the five queries do not ask
  for, stays in doubt on every run of the check. The line then names the run to look at, and a person decides.
- **Not removed by any rule here:** a run that ends after both reads.

**Thrashing or not?** No: no finding was caused by the previous fold.

**Next:** one fold, then round 3 (Claude).
