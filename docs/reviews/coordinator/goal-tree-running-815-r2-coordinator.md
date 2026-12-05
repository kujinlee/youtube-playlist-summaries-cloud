# Round 2 — `goal-tree-running-815` — coordinator

REVIEW GAP: claude — alternation

```yaml
round: 2
fixes_nontrivial: true
subject: goal-tree-running-815
halves:
  claude: gap
  codex: ran
findings:
  - {id: R2-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: true, component: worktree-measure, disposition: fixed}
  - {id: R2-CX-B2, severity: BLOCKER, aim: deliverable, fix_induced: false, component: worktree-list, disposition: fixed}
  - {id: R2-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: running-now-join, disposition: fixed}
```

**Subject:** the round-1 fold, `git diff bbbdac38 d8f6b428`. Codex only, NOT CONVERGED. Its three hand reverts
(prunable filter, suppress-all-declared, unbounded join) each went red, so the round-1 cases hold.

- **R2-CX-B1 (BLOCKER, fix-induced), `realpath` runs outside the deadline.** The fold's own realpath calls
  (goal-tree.py ~794, ~856–860) run synchronously before the bounded worker starts; with realpath slowed to 0.3 s,
  a 0.01 s budget took 0.30 s. A lookup that never returns hangs the page. **Decision:** every filesystem call on a
  checkout path — realpath, existence, the walk — runs inside the one deadline-bounded operation; on expiry that
  checkout is NOT READ (and a listing that cannot finish is CANNOT RUN). A case injects a never-returning realpath.
- **R2-CX-B2 (BLOCKER), a newline in a path.** The line-based porcelain parser splits `…/active\ncheckout`; the
  checkout reads as gone and vanishes with no error. **Decision:** `git worktree list --porcelain -z`, parse
  NUL-delimited records; a case with a real newline path. Pre-existing, but it is exactly #815's failure.
- **R2-CX-M1 (Medium), one checkout counted twice** when two listed items carry it (recap said `2 running`).
  **Decision:** the running count's unit is the checkout — count distinct realpaths; the items stay listed.
