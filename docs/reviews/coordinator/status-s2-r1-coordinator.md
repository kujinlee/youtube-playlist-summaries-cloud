# Round 1 — `status-s2` (backlog #471 slice S2) — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: status-s2
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-H1, severity: High, aim: deliverable, fix_induced: false, component: migration-verify, disposition: fixed}
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: namespace-exemption, disposition: fixed}
  - {id: R1-CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: owner-list, disposition: declined}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: namespace-exemption, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: namespace-exemption, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: backlog-page, disposition: declined}
  - {id: R1-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: backlog-page, disposition: fixed}
  - {id: R1-CL-I1, severity: Info, aim: deliverable, fix_induced: false, component: migration-check, disposition: declined}
  - {id: R1-CL-I2, severity: Info, aim: deliverable, fix_induced: false, component: migration-check, disposition: declined}
  - {id: R1-CL-I3, severity: Info, aim: deliverable, fix_induced: false, component: owner-list, disposition: declined}
```

Codex: NOT CONVERGED (1 High, 1 Medium, 1 Low). Claude: CONVERGED (4 Low, 3 Info). Both reviewed `3bcdac63b`.
R1-CX-M1 and R1-CL-L2 are one defect (the status-word exemption reaches files other than `docs/backlog.md`) and
are folded once. Self-tests: `backlog_status.py` 63 → 64, `check-reference-namespace.py` 70 → 75,
`gen-backlog-page.py` 283 → 284. Mutation pins: 62 → 66, 38 → 43, 106 → 107.

**Folded (one agent), one line per finding — fixed, filed or accepted, and the case that pins it:**

- **R1-CX-H1** — fixed: `verify` computes the owed set from the base rows with the migration's own classifier
  (`reasons(row, legacy_needs_owner)`), independent of the record, and reports every row in the symmetric difference
  with `pending` — "pending, and the migration gives it no reason" or "given a reason by the migration, and is not
  pending". Codex's reproduction (a clean row restored to its base line with its pin added to `pending` and the counts
  adjusted) is case 3.32's "smuggled" variant; the reverse (a reasoned row given a word and dropped from `pending`) is
  its "worded" variant. Pinned by `the first record's pending set is exactly the rows the migration gives a reason`;
  mutations: the comparison set emptied, each one-direction difference, and `owed` computed from `classify` instead
  of `reasons`. Real file: `--verify --base origin/master` 0 problems.
- **R1-CX-M1 / R1-CL-L2** — fixed: the exemption applies only when `path == STATUS_PATH` (`docs/backlog.md`).
  Codex's reproduction is the new case `a status-word edit in a dev-process table is judged` (`open #17` → `done #17`,
  1 violation); its twin in `docs/backlog.md` is exempt. Stated bound in the docstring: table context is not read —
  measured, 922 of 922 numbered lines of `docs/backlog.md` are parsed rows. Mutations: the path gate dropped;
  `STATUS_PATH` naming another file.
- **R1-CL-L1** — fixed: `status_only` accepts a line equal to ANY rebuild, the unanswered one (`answered=False`) or
  an answered one (`answered=True`, item part absent, any severity glyph, or `none`), each still through
  `migrate_line`. Pinned by `an answer on a word-led row is exempt`, `an item answer is exempt`, and
  `an item answer with an extra space is judged` (the rebuild is exact, not a loose match). Mutations: the answered
  tries removed; the item answers cut to `None`; a `ValueError` that ends the search.
- **R1-CL-L4** — fixed (small, per Decision 1): `SHOWN_CLOSED` and `STATE_SHOWN_JS` became `shown_closed()` and
  `state_shown_js()`, which read `_BS.CLOSED` at call time. Pinned by `the state filter reads the closed set at call
  time` (rebinds `_BS.CLOSED`, restored in `finally`); mutation: the closed set frozen to a literal.
- **R1-CX-L1** — filed as a stated bound, in a row written to land AFTER this PR (below): the Phase 6 review
  (`architecture-review-2026-12-15-backlog-status-owner-list.md`) chose to count HEAD's blob but does not name this
  consequence, and its stop condition (clause 4) files it. Closes with plan Task 7.
- **R1-CL-I1** — filed as a stated bound, in a row written to land AFTER this PR (below): a deleted migration record passes a non-PR `--check`; the PR
  clause (`--check --base`) catches it, and master is reached only through a PR.
- **R1-CL-L3** — accepted, Decision 7 (the done rows' severity is no longer shown). No action.
- **R1-CL-I2** — accepted: deleting a pending row is allowed by design; the reviewer states it for the record.
- **R1-CL-I3** — accepted: confirms the verify (iii) bound and the Phase 6 stop-condition clauses 1 and 2. No action.

**Why the two filed rows are not in this PR:** `backlog_status --verify --base origin/master` refuses a creating PR
that adds a row ("the creating PR adds and deletes no row"; measured with both rows appended: 3 problems, the two
rows and the `open` count). The rows are written and held for a follow-up PR once S2 merges, where a new row carries
its status word and needs no migration.

**Red before the fix, shown:** with each case written and the code unchanged — case 3.32 returned
`([], False, False)` (want `([], True, True)`); `check-reference-namespace` ran 72/75 (the dev-process case 0, want
1; both answer cases 1, want 0); `gen-backlog-page` ran 283/284 (the call-time case red).

**Mutations:** `check-reference-namespace.py` scoped `--only` sweep 43/43 killed and attributed. `backlog_status.py`
`--only` is over the 10-minute local budget (10.9 min, refused), so the 4 new entries ran by hand on a `stage_tree`
copy: each killed by case 3.32, control and re-control green. `gen-backlog-page.py` likewise by hand: the new entry
and the two re-bound entries each killed by their named case. The full sweeps run in CI.

**Round 2: Codex** (one half, alternation). Per `docs/review-method.md` → *Round topology*, rounds 2+ are scoped to
the delta and sent to the half that did NOT author the fix; this fold was written by a Claude agent.
`REVIEW GAP: claude — alternation`.
