# Round 3 — `goal-tree-running-815` — coordinator

REVIEW GAP: codex — alternation

```yaml
round: 3
fixes_nontrivial: false
subject: goal-tree-running-815
halves:
  claude: ran
  codex: gap
findings:
  - {id: R3-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: worktree-measure, disposition: filed}
  - {id: R3-CL-M2, severity: Medium, aim: deliverable, fix_induced: false, component: worktree-list, disposition: filed}
  - {id: R3-CL-L1, severity: Low, aim: deliverable, fix_induced: true, component: running-now-join, disposition: filed}
  - {id: R3-CL-L2, severity: Low, aim: deliverable, fix_induced: true, component: worktree-measure, disposition: filed}
```

**Subject:** the round-2 fold, `git diff 3d1c951e 5211a88f`. Claude only: **CONVERGED, no BLOCKER.** Every lost
checkout the reviewer could construct read NOT READ or CANNOT RUN, and the page always returned within its budget;
four hand reverts each went red. The four non-blocking findings are FILED as backlog #820 rather than folded: the
branch has converged, the next round would be r4 (the cap), and none hides work on this machine with no signal.

- **R3-CL-M1 (Medium):** one stalled checkout starves the rest of the shared budget — they read NOT READ (shown, not
  hidden). Fix idea: per-checkout measurement in parallel, or a per-checkout slice of the budget.
- **R3-CL-M2 (Medium):** a non-UTF-8 checkout path decodes as "gone" and is dropped. macOS refuses such paths; Linux
  only. Fix idea: read the `-z` listing as bytes and decode with `surrogateescape`.
- **R3-CL-L1 (Low, fix-induced):** a checkout the budget never reached has no realpath, so it can show twice (both
  NOT READ, one wrongly UNDECLARED).
- **R3-CL-L2 (Low, partly fix-induced):** the git listing's 30 s timeout can exceed the 20 s shared budget, and the
  CANNOT RUN then names path resolution instead of git.
