# Round 4 — `explain-w1-task5` — coordinator — the Phase 6 redesign converges at the round cap

Subject: plan Task 5 of the explain-plugin wave-1 plan (the /features regen hook's cases move to
`scripts/check-regen-features-hook.py`, backlog #762), PR #671, branch `explain-w1-s4-hook-cases`.
Reviewed head 4d74c43d, which is the round-3 fold. That fold applied prototype C from
`docs/reviews/coordinator/architecture-review-2026-12-01-w1t5-absent-hook-control.md`.

- Codex: `docs/reviews/codex/explain-w1-task5-r4-codex.md`. No findings. CONVERGED.
- REVIEW GAP: claude — alternation

```yaml
round: 4
fixes_nontrivial: false
subject: explain-w1-task5
halves:
  codex: ran
  claude: gap
findings: []
```

**Round cap (review-method §0 Q4c).** This was round 4, so findings were to be filed unless BLOCKERS. There were
none. The brief named the redesign's measured floor of four survivors as known, so they were not re-reported. They
remain bounded:
- two are assertion self-edits, which every assertion admits;
- two are seen only by the CI target `hook-suite-without-hook` (its `0/4` tally and `rc == 1` clauses). One of
  those is backlog #777.

**What Codex verified:**
- No line of the suite reads nested output.
- The hook-deleted tree gives rc 1, `0/4`, and four named `[FAIL]` lines, each naming the path.
- All five hook-suite mutations are killed and attributed.
- The tally-clause mutant dies by its named case, 79/80.
- `hook-suite-without-hook` reads MET, and `hook_suite_rule` refuses a 2/4 tally.
- Sweep growth is covered.
- The areas of backlog rows #777–#779 are declared.

**Codex's stated limits:**
- `check-selftest-counts.py` did not finish inside the review.
- The full 19-entry wave-1 sweep was started but not completed.

Both run in CI on this PR (the diff selects the wave-1 manifest), so CI is their witness before the merge.

**Thrashing:** none this round. The round-3 fold induced no finding. Phase 6 was armed after round 3 and convened
(the architecture review above), and its redesign removed the class.

**Review complete:** rounds 1–4, both halves in round 1, alternating after. CONVERGED on the final tree 4d74c43d.
