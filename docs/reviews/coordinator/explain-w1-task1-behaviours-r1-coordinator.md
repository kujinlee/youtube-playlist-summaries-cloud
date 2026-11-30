# Round 1 — `explain-w1-task1-behaviours` — coordinator — two findings folded, one rejected

Subject: Task 1's Enumerated Behaviors table in `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` at
`0c059222`. Codex reviewed that head (`docs/reviews/codex/explain-w1-task1-behaviours-r1-codex.md`: 3 MAJOR).

REVIEW GAP: claude — the behaviours-table review is Codex-only (docs/process-checklists.md)

```yaml
round: 1
fixes_nontrivial: false
subject: explain-w1-task1-behaviours
halves:
  codex: ran
  claude: gap
findings:
  - {id: F1, severity: High, aim: deliverable, fix_induced: false, component: refresh-everything-present, disposition: fixed}
  - {id: F2, severity: High, aim: deliverable, fix_induced: false, component: closure-runner, disposition: fixed}
  - {id: F3, severity: High, aim: deliverable, fix_induced: false, component: bad-registration-refuses-start, disposition: rejected}
```

## Findings

- **F1 — MAJOR — no target for Refresh state 3 ("everything present"): FOLDED.** Spec §5, *What each cut must keep
  true*, Refresh state 3: "the set of rebuildable pages and every response is what it is today". The plan had
  delegated it to "the server's own suite in this repository", but Task 4 behaviour 2 makes that suite read only a
  fixture registration, so after Task 4 no case observes that the server, under the REAL registration, still
  offers the four live keys. Folded as target 18 `refresh-everything-present` (G, required from S1): in a
  `tracked_tree` of this repository, `POST /regenerate` `{"page": "../x"}` answers 400 naming exactly
  `backlog-table, features, goal-tree, goals` (today's `REGENERABLE` in `scripts/explainer-serve.py`; the 400 is
  built in `_regenerate`). The "every response" half stays with the server's suite and Task 3's FAILS IF, which
  compares each key's response with master's: a real rebuild needs a remote the built tree does not have. Step 5
  and Step 7 now require it.
- **F2 — MAJOR — no target for the `regen-pages` closure, 20 / 14.75 h → 19 / 14.25 h: FOLDED.** Spec §5's table
  has the row; the plan measured it only by hand (Task 3 Step 3, Task 5 Step 5), against its own Architecture line
  "A third script holds every measured target as a named, re-runnable case". Folded as target 17 `closure-runner`
  (R, joins `--require` in S4): `regen-pages --expect` Task 3 Step 3's literal 20 minus
  `hook-regen-features-page`; today rc 1 with exactly one `outside:` line. Task 5 Steps 1 and 3 list it.
- **F3 — MAJOR — row 9 lacks malformed registrations, non-bare runner names, non-bare table values: REJECTED.**
  The requirement is real (spec §5, the trust rule) and the plan already carries every clause as a case of the
  server's suite, in the task that implements the rule: Task 3 behaviour 7 (not JSON; a list; an extra key;
  `"a/b.py"`; `"../x.py"` — Codex's own example; `"x.sh"`; empty), behaviour 9 (a marker `= 1`, a marker inside a
  function), behaviour 10 (a `REGENERABLE` value `"../x.py"`, a non-literal table, an empty table), with the
  Step 5 mutations "the bare-name check dropped" and "the 'exactly one key' check dropped". Row 9 is the spec's
  FAILS IF line, which names exactly two bad registrations ("a script that does not declare itself a runner, or a
  runner that is absent"). The Codex example "`../outside.py` could start successfully while both row 9 cases
  pass" is killed by Task 3 behaviour 7. Duplicating the clauses as end-to-end targets adds no observation the
  unit cases lack.

## Stop condition

Both folds add rows, not design. No round 2 of this table.
