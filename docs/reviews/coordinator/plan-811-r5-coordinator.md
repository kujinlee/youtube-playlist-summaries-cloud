# Round 5 — `plan-811` — coordinator — THRASHING in gh_query and a finding every round in the classifier; second Phase 6 redesigned both; 4 fixed

```yaml
round: 5
fixes_nontrivial: true
subject: plan-811
halves:
  codex: skipped
  claude: ran
findings:
  - {id: R5-1, severity: Blocking, aim: deliverable, fix_induced: false, component: classifier, disposition: fixed}
  - {id: R5-2, severity: Medium, aim: deliverable, fix_induced: true, component: gh_query, disposition: fixed}
  - {id: R5-3, severity: Medium, aim: deliverable, fix_induced: true, component: gh_query, disposition: fixed}
  - {id: R5-4, severity: Low, aim: deliverable, fix_induced: true, component: gh_query, disposition: fixed}
```

REVIEW GAP: codex — alternation (round 5 is the Claude half).

Claude reviewed `750f5c75`: `docs/reviews/claude/plan-811-r5-claude.md`, 1 BLOCKER, 2 Medium, 1 Low, NOT CONVERGED. The round-5 bet (no BLOCKER) LOST on R5-1.

**THRASHING in `gh_query`:** r4 B1 (from r3 C5) and r5 R5-2/3/4 (from B1's fix). **`classifier`:** not fix-induced, but a finding in all five rounds
(10 in total), each a new surface form a positive parser missed. One Phase 6 review covered both (Fable): `docs/reviews/architecture-review-2026-12-04-plan-811-gh-query-classifier.md`,
commit `94b2f405`. Both verdicts REDESIGN. `gh_query`: the five `--status` answers are the only completeness source, the recent-100 answer only adds
runs (its truncation rule deleted), queries run concurrently. `classifier`: INVERTED (planner decision P18, owner may revisit) — text that spells a
start counts unless a closed proof list shows it starts nothing; the `env`/`timeout`/`nice` option grammar is removed.

R5-1, R5-2 and R5-4 are removed by the redesigns; R5-3 is fixed and held by cases (Task 2 row 16, Task 8 row 9), not impossible by structure.
**P18's cost, measured** on a prototype over one owner's recent commands (counts only): 23 of 3,311 trigger-bearing commands would be counted
falsely; the prototype agreed with all 168 test commands. It bounds nothing about another user's habits.

**Not measured:** real `gh` under six simultaneous calls; GitHub throttling; that `--status` matches a re-run's current status.
