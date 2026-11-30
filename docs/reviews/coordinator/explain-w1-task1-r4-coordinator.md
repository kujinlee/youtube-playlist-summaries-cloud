# Round 4 — `explain-w1-task1` — coordinator — CONVERGED (Claude fallback half); THRASHING armed

Subject: plan Task 1 of `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` (backlog #762), the round-3 fold
of `scripts/check-explain-wave1.py` and the edge pin in `scripts/check-shipping-sets.py`. The reviewed head is
`f2e550e7` on branch `explain-w1-s1-instruments` (draft PR #664). Round 4 is past the round cap (review-method §0 Q4c):
only a BLOCKER is fixed, and everything else is filed.

Round 4 alternates to Codex. The Codex run FAILED, and a Claude adversarial review replaced it (docs/plugins.md, the
fallback):
- Codex: `docs/reviews/codex/explain-w1-task1-r4-codex.md`. About 2 minutes after it started, it wrote two
  loosening-check lines and `VERDICT: CONVERGED`, with **no findings section** and no sign that it ran a check. A
  capture with no findings section is a failed run (docs/plugins.md, *The gate can FAIL OPEN*), so its CONVERGED is
  not counted. It stays filed as the record of the failed attempt.
- Claude, the fallback: `docs/reviews/claude/explain-w1-task1-r4-claude.md`. 0 BLOCKER, 0 MAJOR, 0 MINOR, 2 NIT.
  CONVERGED. The verdict is in `docs/reviews/verdicts/explain-w1-task1-r4-claude.verdict.json`, recorded in a detached
  worktree at `f2e550e7`, because the branch had already moved to `e686d5a2` (a decision-log row, no code).

REVIEW GAP: codex — the run produced no findings section (failed capture); a Claude adversarial review replaced it

```yaml
round: 4
fixes_nontrivial: false
subject: explain-w1-task1
halves:
  codex: gap
  claude: ran
findings:
  - {id: N1, severity: Nit, aim: instrument, fix_induced: false, component: wave1-run-loop, disposition: filed}
  - {id: N2, severity: Nit, aim: instrument, fix_induced: true, component: server-suite-target, disposition: phase6}
```

**Counts.** 2 findings, both NIT. 0 fixed, 0 refuted, 1 filed (N1 → backlog #764), and 1 handed to the Phase 6 review
(N2).

**THRASHING is armed.** Round 3's N2 and N3 came from round 2's fold, and round 4's N2 comes from round 3's fold. All
three are in one component, `server-suite-target`: `wave1_suite_rule` and its refusal list. That is two consecutive
rounds of fold-caused findings in one component, which is the arming condition (dev-process.md, Phases). The Phase 6
review is `docs/reviews/coordinator/architecture-review-2026-11-30-w1t1-suite-target.md`. PR #664 does not merge
before that review concludes.

## Findings

| Id | Sev | Finding | Disposition |
|---|---|---|---|
| N1 | NIT | `t.rule(obs)` runs outside the try in the `--run` loop. A rule that raises ends the whole run with a traceback instead of reporting that target NOT RUN. It fails loud, never as a pass | **Filed** as backlog #764 |
| N2 | NIT | `skip` is matched case-insensitively as a bare substring over stdout plus stderr, so a passing run that prints `skipping …` would read NOT MET, for the wrong reason. Today's real output (`self-test: 343/343 passed`) does not trigger it | **To the Phase 6 review.** This is the third fold-caused finding in this refusal list |

## Gates the fallback half ran at `f2e550e7`

`check-explain-wave1.py --self-test` 80/80; `--run` rc 1 (2 met, 11 not met, 2 not run; expected at Task 1);
`check-shipping-sets.py --self-test` 202/202; `check-plan-code.py --self-test` 506/506; `check-selftest-counts.py`
rc 0; `check-fixture-variation.py` rc 0; a mutation run on a copy, `--only scripts/check-explain-wave1.py`: 18 of 18
killed (a partial run, not the full gate). The coordinator independently re-ran the first four, with the same results.
