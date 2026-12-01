# Round 1 — `explain-w1-task3-behaviours` — coordinator — eight findings, all folded into the table

Subject: Task 3's Enumerated Behaviors table in `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` at
`fd7a8020`. Codex reviewed that head (`docs/reviews/codex/explain-w1-task3-behaviours-r1-codex.md`: 1 BLOCKER,
5 MAJOR, 2 MINOR).

REVIEW GAP: claude — the behaviours-table review is Codex-only (docs/process-checklists.md)

```yaml
round: 1
fixes_nontrivial: false
subject: explain-w1-task3-behaviours
halves:
  codex: ran
  claude: gap
findings:
  - {id: F1, severity: Blocking, aim: deliverable, fix_induced: false, component: regenerate-argv, disposition: fixed}
  - {id: F2, severity: High, aim: deliverable, fix_induced: false, component: regenerate-allow-list, disposition: fixed}
  - {id: F3, severity: High, aim: deliverable, fix_induced: false, component: trust-rule, disposition: fixed}
  - {id: F4, severity: High, aim: deliverable, fix_induced: false, component: trust-rule, disposition: fixed}
  - {id: F5, severity: High, aim: deliverable, fix_induced: false, component: registration-snapshot, disposition: fixed}
  - {id: F6, severity: High, aim: deliverable, fix_induced: false, component: server-suite, disposition: fixed}
  - {id: F7, severity: Medium, aim: deliverable, fix_induced: false, component: trust-rule, disposition: fixed}
  - {id: F8, severity: Medium, aim: deliverable, fix_induced: false, component: regenerate-allow-list, disposition: fixed}
```

## Findings

- **F1 — BLOCKER — row 6's setup could not be met before the change: FOLDED.** Row 6 now states both setups and
  the expected argv in each: before the change the server's own table and `SCRIPTS / REGEN_RUNNER` (`goals`);
  after, the 1a fixture registration and its `fixture-runner.py` (`alpha-page`). The assertion is one expression;
  only the setup lines change at Step 2. Red-turning mutation named in the row: the argv gains the body's other
  fields.
- **F2 — MAJOR — row 5's legal set was ambiguous across the change: FOLDED.** Row 5 states both setups: before,
  the four live keys; after, exactly the fixture's `alpha-page, beta-page`. Red-turning mutation named in the
  row: `page` passed through unchecked.
- **F3 — MAJOR — no refusal for a missing or non-literal `PAGE_SOURCES` / `REGEN_TIMEOUTS`: FOLDED.** Row 10
  gains four triggers, each its own case.
- **F4 — MAJOR — no successful registration: FOLDED.** New row 1a: a fixture runner with distinctive keys,
  sources and a timeout; the returned name and all three tables equal the fixture's literals.
- **F5 — MAJOR — a server started WITH a registration was not changed under: FOLDED.** Row 12 gains (b): the file
  is changed to name another runner, then corrupted; Refresh keeps the startup tables and runner, with no 500
  and no traceback.
- **F6 — MAJOR — readers of the deleted `REGEN_RUNNER` in the suite: FOLDED.** Task 3's Files line names
  `_copy_guard_cases` and the route and argv cases as re-pointed (to `PAGE_RUNNER`, the registered runner's
  path); new row 13a reads the suite's output for no `NameError`.
- **F7 — MINOR — `{"runner": 3}` and a directory named `x.py`: FOLDED.** Both join row 7's triggers.
- **F8 — MINOR — row 2's body was weaker than the interface: FOLDED.** Row 2 expects the full sentence.

## Stop condition

The folds add rows and setups, not design. No round 2 of this table.
