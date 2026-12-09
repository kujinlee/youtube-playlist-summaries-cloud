# Round 1 — `fix-829-hook-root` — coordinator — both halves; NOT CONVERGED

```yaml
round: 1
fixes_nontrivial: true
subject: fix-829-hook-root
halves:
  claude: ran
  codex: ran
findings:
  - id: R1-CX-H1
    severity: HIGH
    disposition: fix
  - id: R1-CX-H2
    severity: HIGH
    disposition: fix
  - id: R1-CL-M1
    severity: MEDIUM
    disposition: fix
  - id: R1-CX-M1
    severity: MEDIUM
    disposition: fix
  - id: R1-CL-L1
    severity: LOW
    disposition: fix
  - id: R1-CL-L2
    severity: LOW
    disposition: fix
```

Subject `3cad163a`. Halves: `docs/reviews/codex/fix-829-hook-root-r1-codex.md`, `docs/reviews/claude/fix-829-hook-root-r1-claude.md`.
Claude half: self-test 209/209, FAILS-IF red on origin/master and green on HEAD, ci-capacity routing unchanged, git calls
sanitized and bounded (5 s), all 51 manifest anchors bind.

- **R1-CX-H1**: a failed/timed-out git lookup on the walked checkout returns NOT RUN (exit 1) BEFORE a project worktree's
  own hook runs — a gate (plan gate, exit 2) that master ran is skipped; usage-pace hooks too. Fix: a git failure keeps
  master's behaviour for that checkout (warn on stderr), never NOT RUN for a would-be project worktree.
- **R1-CX-H2**: a failed lookup of the PROJECT's common dir becomes an empty `want` and silently runs the main checkout's
  hook in a worktree — the fallback the 10-26 hook-launch review rejected. Fix: an unreadable project lookup must not
  pick a different checkout's copy; same rule as H1.
- **R1-CL-M1**: git's toplevel/common-dir answer also accepts any directory whose `.git` merely points at the project's
  repository (gitdir file, commondir, `.git` symlink, gitdir naming worktrees/W). Fix: also require the root to appear in
  `git -C "$proj" worktree list --porcelain -z` (tested by the half on a patched copy: six shapes → main's copy, 110 worlds green).
- **R1-CX-M1 = R1-CL-L2**: #829's row says "never the cwd's"; project worktrees still run their own copy. Disposition:
  the landing edit of row 829 states the narrowed rule (never ANOTHER repository's hook; project worktrees keep their own
  copy per the 10-26 review) and cross-references #867, which stays open.
- **R1-CL-L1**: an empty stray `.git` file inside the project makes every hook NOT RUN (gates fail open); not a regression.
  Fix: NOT RUN only for a registered (pruned) worktree; otherwise the project's copy; pin it with a case.

The fold must reconcile H1/H2 with M1: when git cannot answer, fall back to the behaviour on origin/master for that
checkout (with a stderr warning), never to skipping a gate.
