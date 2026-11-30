# Round 1 — `explain-w1-task2` — coordinator — NOT CONVERGED (Codex); folded

Subject: plan Task 2 of `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` (backlog #762). The serve-copy
mechanism moves into `scripts/explainer-serve.py`, and `scripts/regen-pages.py` binds the moved names. The reviewed
head is `5cf0451a` (draft PR #666, branch `explain-w1-s2-serve-copy`). The fold sits on top of `48ceb650`.

The two halves:
- Codex: `docs/reviews/codex/explain-w1-task2-r1-codex.md`. 1 MAJOR. NOT CONVERGED.
- Claude: `docs/reviews/claude/explain-w1-task2-r1-claude.md`. 2 MINOR, 3 NIT. CONVERGED.

Codex's MAJOR and Claude's MINOR 2 are ONE defect, the eager server load. It is recorded once, as `CM1`, at the
higher severity.

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w1-task2
halves:
  codex: ran
  claude: ran
findings:
  - {id: CM1, severity: High, aim: deliverable, fix_induced: false, component: runner-server-load, disposition: fixed}
  - {id: m1, severity: Medium, aim: instrument, fix_induced: false, component: runner-suite-arming, disposition: fixed}
  - {id: n3, severity: Low, aim: instrument, fix_induced: false, component: suite-owns-behaviour-4, disposition: fixed}
  - {id: n4, severity: Low, aim: deliverable, fix_induced: false, component: moved-cases, disposition: declined}
  - {id: n5, severity: Low, aim: deliverable, fix_induced: false, component: runner-server-load, disposition: fixed}
```

**CM1 — Codex MAJOR, the same defect as Claude MINOR 2. Fixed.**

The runner loaded the server at import, before argument parsing, the signal handlers and `main()`'s guard. On master
a copy with no server ran `--help` with rc 0. On this branch it failed with rc 1 and a traceback.

The fix:
- The 30 moved names are bound by `_bind_server()`, called in `main()` after `parse_args`.
- A failed load (any `Exception` or `SystemExit`) prints the runner's existing CANNOT RUN line, which carries the
  server's own error. The exit code follows the existing convention: 2 under `--all` or `--page`, and 0 under
  `--hook`.
- Every default argument that named a moved name now resolves at call time.

Three cases were written first. Each went red on `48ceb650` for the reason its name claims:
- `--help` and an argument error never load the server;
- a missing or raising server is a named CANNOT RUN;
- the CANNOT RUN line carries the server's own error.

Two mutations guard the fix: the load moved before `parse_args`, and the guard re-raising.

**m1 — Claude MINOR 1, the runner's arming line had no mutation. Fixed.** The line is
`_server()._COPY_IN_SUITE = True`. A mutation in `scripts/mutations/regen-pages.json` now sets it to `False`, and the
"#627 r2 (Codex M2)" writer-refusal case kills it.

**n3 — Claude NIT 3, behaviour 4(a)'s "outside" leg was refused for the wrong reason. Fixed.** The leg swapped
`tempfile.tempdir` to a directory not named `fixture-tmp-*`. So it was refused for that name, not because it lay
outside the suite.

The fix:
- The leg keeps the suite's own temp dir.
- It places its checkout in a sibling directory, `explainer-762-outside-*`, which really is outside that dir.
- A new mutation drops `_suite_owns`'s containment clause.

The control proves the old leg's weakness. Run on `48ceb650`, the same mutant left behaviour 4 green and was not
killed (359/360, killed by an unrelated case). On the fold, behaviour 4 kills it.

**n4 — Claude NIT 4, cases copied rather than moved. Declined.** This is a documented departure, by the
coordinator's disposition.

**n5 — Claude NIT 5, `regenerable()` loaded a second server instance. Fixed, as a side effect of CM1.** The
coordinator declined this finding, but the lazy loader removes its cause naturally. `regenerable()` now reads
`_server().REGENERABLE`, so a process loads the server once.
