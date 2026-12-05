# Round 5 — `build-811-t5` — coordinator

```yaml
round: 5
fixes_nontrivial: true
subject: build-811-t5
halves:
  claude: ran
  codex: skipped
findings:
  - {id: R5-CL-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: repo-trust, disposition: fix}
  - {id: R5-CL-L1, severity: LOW, aim: deliverable, fix_induced: true, component: repo-trust, disposition: file}
```

REVIEW GAP: codex — alternation (round topology: rounds 2+ run one half; Codex ran round 4).

NOT CONVERGED. Past the round cap (`review-method.md` §0 Q4c): the BLOCKER is fixed, the LOW is filed. Scoped to the
round-4 fold (3897bae6); it held against nested bare repositories, a foreign `.git` file or worktree inside home,
`GIT_DIR`/`GIT_WORK_TREE`/`--git-dir`, `GIT_CEILING_DIRECTORIES`, `safe.bareRepository`, symlinks both ways and a
cwd inside home's `.git`. All 6 new or renamed mutations killed by their named case; pins 298, 54 shards, price 89 s.

- **R5-CL-B1 (BLOCKER, fix)**: `Home.of` takes its roots from whatever is NOW at each path `git worktree list` names
  (`scripts/ci-capacity.py:2507-2517`), and `Home.holds` accepts a boundary whose identity is a root (`:2519-2535`).
  A linked worktree deleted by hand (record left, `prunable`) whose path is later re-used by an unrelated clone is
  therefore home: the hook runs `git -C <path> config --get-all remote.origin.push` there (reads a foreign
  repository's config) and `gh pr create` writes its reservation into the foreign `.git/concurrency/`. Not
  fix-induced by round 4 (the roots date from the Phase 6 fold), so it does not arm thrashing. **Fix:** a listed path
  is a root only when its `.git` is a `gitdir:` file pointing into home's `.git/worktrees/<id>` AND that record's
  `gitdir` back-pointer names the path (the main checkout: its `.git` directory is home's common dir); records git
  marks `prunable` are dropped. No git runs in the candidate path. A new row with the stale-path world (refused at
  the limit, nothing written to the foreign `.git`, no argv naming it) and a control (a live linked worktree stays
  home), one mutation per check.
- **R5-CL-L1 (LOW, file)**: an invalid `.git` directory is a boundary to the hook but not to git, so a push beneath it
  is unread and reserves nothing below the limit (safe direction). Filed as backlog #830.

Next: one fresh Opus fold; then Codex (alternation) reviews that fold's diff.
