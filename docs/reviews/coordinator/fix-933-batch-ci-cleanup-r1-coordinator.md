# Round 1 — `fix-933-batch-ci-cleanup` — coordinator — both halves NOT CONVERGED: two mutation-binding Highs to fold

```yaml
round: 1
fixes_nontrivial: true
subject: fix-933-batch-ci-cleanup
halves:
  claude: ran
  codex: ran
findings:
  - {id: CL1-F1, severity: High, aim: deliverable, fix_induced: false, component: batch-ci-mutations, disposition: fixed}
  - {id: CL1-F2, severity: High, aim: deliverable, fix_induced: false, component: batch-ci, disposition: fixed}
  - {id: CL1-F3, severity: Low, aim: deliverable, fix_induced: false, component: batch-ci, disposition: fixed}
  - {id: CL1-F4, severity: Low, aim: deliverable, fix_induced: false, component: batch-ci, disposition: declined}
```

**Subject:** `e06a3baf3`. Reviews: `docs/reviews/claude/fix-933-batch-ci-cleanup-r1-claude.md`, `docs/reviews/codex/fix-933-batch-ci-cleanup-r1-codex.md`.
Codex's Medium is CL1-F1 (the same SyntaxError mutation) and its Low is CL1-F4.

- **CL1-F1** — the "T7 fold" mutation's anchor matches only the start of a longer line, so the mutant does not parse. Fold: anchor the whole line; verify the mutant parses and goes red via the case it names.
- **CL1-F2** — `_drop_worktree` now catches every error itself, so `raise failed` in `_worktree` is dead and its mutation survives. Fold: let the caller see a failure (return it, or re-raise where the first failure must stand) so the path is live, and its mutation dies.
- **CL1-F3** — three test-fake blocks pasted twice; delete the dead copies.
- **CL1-F4 — DECLINED, intended:** a clean-up that raises after a SUCCESSFUL plan now warns and still pushes. Backlog #933 (3) asked that a clean-up error never replace the run's outcome; master was never rc 2 there (it ended in a traceback), and a leftover temp folder does not change what is sent.

**Next:** fold F1–F3, then round 2 (Codex, alternation).
