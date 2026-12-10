# Round 2 — `comp-suite-s3-types` — coordinator — NOT CONVERGED (one HIGH caused by the r1 fold: symlinked serve root)

REVIEW GAP: codex — alternation (rounds 2+ run one half; round 1 ran both).

```yaml
round: 2
fixes_nontrivial: true
subject: comp-suite-s3-types
halves:
  claude: ran
  codex: "GAP: alternation"
findings:
  - {id: CL2-H1, severity: High, aim: deliverable, fix_induced: true, component: approval-endpoint, disposition: fixed}
  - {id: CL2-M2, severity: Medium, aim: deliverable, fix_induced: true, component: approval-reader, disposition: fixed}
  - {id: CL2-L3, severity: Low, aim: deliverable, fix_induced: true, component: approval-reader, disposition: fixed}
  - {id: CL2-L4, severity: Low, aim: deliverable, fix_induced: true, component: approval-endpoint, disposition: fixed}
  - {id: CL2-L5, severity: Low, aim: deliverable, fix_induced: true, component: send-gate, disposition: fixed}
  - {id: CL2-L6, severity: Low, aim: deliverable, fix_induced: false, component: approval-endpoint, disposition: filed}
```

Claude (Opus) on head `78d88404`: all six self-tests pass (check-goal-status 60, goal-tree 765, brief-compose 303,
explainer-serve 511, page_markup 232, ask_answerer 135); pins equal manifests; 8 new mutations re-proved on a scratch copy.
r1's X-H1, X-H2, X-H3, CL-M2, CL-L3, CL-L4, CL-L5 verified fixed.

- **CL2-H1** the default serve root `~/explainers` is a symlink to `docs/explainers`; `walk_repo` matches the unresolved
  path, finds no repository, and `/_approval` answers `unread` for every walkthrough — the seven approved pages take
  answers again. Reproduced via `do_GET`. Case 9.12b asserts the broken behaviour. Fold: derive the repository from the
  serve setup (or resolve the root), plus a positive case with a symlinked root.
- **CL2-M2** the `RETRACTED` rule fires on bare `was` ("was APPROVED by the owner" reads open). No current doc affected
  (8 approved, 0 differences). Fold: narrow it.
- **CL2-L3** the writer rule (`process-checklists.md:330`) and the `approval()` docstring omit the new refusals; an
  unbalanced quote/backtick blocks a real approval; `isn't`, `not (yet)`, `NOT —`, `un-APPROVED`, strikethrough still
  read as approval. Fold: document; fix the unbalanced-delimiter case and the cheap negations.
- **CL2-L4** `?source=local` pages get master's verdict (`/_approval` called without the query). Fold: pass it through.
- **CL2-L5** several 10 s git timeouts under `/_approval` could trip the 15 s "stale server" message on a live server.
  Fold: one total deadline below 15 s.
- **CL2-L6** `master_reader` assumes the project is the repository top; its non-regular-file branch is untested; the
  sweep-growth row under-charges (187 s recorded, 190.8 s measured). Fold corrects the row; the nested-project case is
  FILED for the next docs batch.

r3 is Codex (alternation).
