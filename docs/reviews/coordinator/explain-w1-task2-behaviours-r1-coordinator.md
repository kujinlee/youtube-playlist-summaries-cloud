# Round 1 — `explain-w1-task2-behaviours` — coordinator — three findings folded, one folded as a new row

Subject: Task 2's Enumerated Behaviors table in `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` at
`cf5b6eef`. Codex reviewed that head (`docs/reviews/codex/explain-w1-task2-behaviours-r1-codex.md`: 3 BLOCKER,
1 MAJOR).

REVIEW GAP: claude — the behaviours-table review is Codex-only (docs/process-checklists.md)

```yaml
round: 1
fixes_nontrivial: false
subject: explain-w1-task2-behaviours
halves:
  codex: ran
  claude: gap
findings:
  - {id: F1, severity: Blocking, aim: deliverable, fix_induced: false, component: regen-pages-manifest, disposition: fixed}
  - {id: F2, severity: Blocking, aim: deliverable, fix_induced: false, component: serve-copy-move, disposition: fixed}
  - {id: F3, severity: Blocking, aim: deliverable, fix_induced: false, component: selftest-counts, disposition: fixed}
  - {id: F4, severity: High, aim: deliverable, fix_induced: false, component: copy-guard, disposition: fixed}
```

## Findings

- **F1 — BLOCKER — 17 manifest entries bind the moved code, not 6: FOLDED.** Measured on the base: every
  `scripts/mutations/regen-pages.json` entry whose anchor lies in a moved definition — indices 10, 11, 19, 20, 42,
  55, 56, 57, 61, 62, 64, 65, 66, 69, 70, 71, 72 (`fetch_master`'s two refusals, `_env` twice, `tree_lock`'s
  flock, `lock_hint`, `_git`/`_stop_git`'s two signal paths, `move_serve_copy`'s checkout, `refresh_serve_copy`'s
  fetch and its two guards, the four writers' `_suite_may_write`, `serve_copy_path`). All 17 move to
  `explainer-serve.json`, each with a case of the server's suite that goes red (`_copy_mechanism_cases`). The
  anchors of 64 and 65 read `_COPY_IN_SUITE` after the move, so their edits are rewritten to match.
- **F2 — BLOCKER — `REMOTE`/`BRANCH` were missing from the moved names: FOLDED.** Both move to the server and are
  bound back into the runner (`REMOTE = _server().REMOTE`, `BRANCH = _server().BRANCH`), so `fetch_master` and
  the runner's `origin_url`, `clone_tree` and `serve_copy_line` read one value. The move script's enumeration
  STOPs on any name outside its expected set, which now includes them.
- **F3 — BLOCKER — "the summed count is the sum before plus 2" would delete the runner's composition cases:
  FOLDED.** The runner keeps every case (they reach the moved code through its bindings and also cover `fresh`,
  `serve_copy_line` and `launch`); the server gains its own copy of each mutation-named case. Counts: server
  343 → 360 (behaviours 2 and 4, plus 15 mutation cases), runner 123 → 123. The plan's FAILS IF line "the summed
  count is the sum before plus 2" is read as the spec supports it — no case lost — and reported as a plan/code
  disagreement.
- **F4 — MAJOR — behaviour 4 did not prove `refresh_serve_copy`'s own guards with the server flag off: FOLDED.**
  Behaviour 4 gains (c): with `_IN_SUITE = False` and `_COPY_IN_SUITE = True`, `refresh_serve_copy` of an
  outside repository raises CannotRun, a recording git sees no call, and no destination is made.

## Stop condition

The folds add rows and cases, not design. No round 2 of this table.
