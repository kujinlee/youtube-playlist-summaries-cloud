# Round 4 — `explain-wave1-plan` — coordinator — CONVERGED after the BLOCKER fold; past the round cap

Subject: `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` at `71c23206`. Codex reviewed that head
(`docs/reviews/codex/explain-wave1-plan-r4-codex.md`: 1 BLOCKER, 1 MAJOR, 1 MINOR).

REVIEW GAP: claude — alternation

Round cap (review-method §0 Q4c): from round 4, only a BLOCKER is folded and everything else is FILED.

```yaml
round: 4
fixes_nontrivial: false
subject: explain-wave1-plan
halves:
  codex: ran
  claude: gap
findings:
  - {id: R1, severity: High, aim: deliverable, fix_induced: false, component: red-step, disposition: fixed}
  - {id: R2, severity: High, aim: deliverable, fix_induced: false, component: stop-under-bad-registration, disposition: fixed}
  - {id: R3, severity: Low, aim: deliverable, fix_induced: false, component: plan-format, disposition: filed}
```

## Findings

| Id | Sev | Finding | Verified at | Disposition |
|---|---|---|---|---|
| R1 | BLOCKER | Task 3 Step 1 says every case for behaviours 5–13 fails before implementation. Behaviours 5 (unknown key) and 6 (extra fields) already hold today, so the red step cannot be satisfied | `scripts/explainer-serve.py` `_regenerate`: `REGENERABLE.get(want) if isinstance(want, str)` → 400 naming the legal set | **Fixed.** Step 1 now excepts 5 and 6 as regression guards that must PASS now, each with a named mutation that turns it red |
| R2 | MAJOR, treated as BLOCKER | Target 10 and behaviour 11 exercise `--stop` only under a non-runner registration. The spec requires it to work under either bad registration, so a server that refuses to stop under an absent runner would pass | spec §5: bad registration = non-runner OR absent file; plan target 10 overwrote with 9(a) only | **Fixed.** This is a FAILS IF that a broken build passes, which the round-4 brief defines as a BLOCKER. Target 10 and behaviour 11 now run twice, once with 9(a) and once with 9(b) |
| R3 | MINOR | The tasks list implementation interfaces before the behaviours table, while the per-task checklist orders the table first | `docs/process-checklists.md` per-task checklist | **Filed: backlog #763** |

## What Codex did NOT do

Codex did not report re-running the Phase 6 review's measured premises: the forked child's reads appearing in the
driver's record, and the footer ids passing `review_identity`. Those rest on the Phase 6 agent's runs, recorded in
`architecture-review-2026-11-29-w1plan-acceptance-run.md`. The plan's own fenced premise blocks re-run them on
every edit.

## Stop condition

Met: both BLOCKER-class findings are fixed in place, with no new design. No round 5. The plan is CONVERGED, and
execution starts at slice S1.
