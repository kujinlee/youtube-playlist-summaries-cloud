# Round 4 — `build-811-t5` — coordinator

```yaml
round: 4
fixes_nontrivial: true
subject: build-811-t5
halves:
  claude: skipped
  codex: ran
findings:
  - {id: R4-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: true, component: repo-trust, disposition: fix}
  - {id: R4-CX-L1, severity: LOW, aim: deliverable, fix_induced: false, component: run-hook, disposition: fix}
```

REVIEW GAP: claude — alternation (round topology: rounds 2+ run one half; Claude ran round 3).

NOT CONVERGED. Round 4 is the round cap (`review-method.md` §0 Q4c): only a BLOCKER is fixed before merge.
Codex reviewed head `03067437` (the Phase 6 fold) and confirmed: 662/662, 187/187, `--fit` rc 0, and 12 hand-applied
mutations each killed by its named case, including "the override check is always true" now naming row 12. Every
round-3 hole is refused at the limit in row 39's worlds.

- **R4-CX-B1 (BLOCKER, fix)**: `Home.holds` (`scripts/ci-capacity.py:2511`) walks up looking for a `.git` entry. A
  BARE repository has none, so a bare repository nested inside a home worktree (`home/foreign.git`) is attributed to
  home: `holds("home/foreign.git")` is True while git treats that directory as its own repository. The hook then runs
  `git -C home/foreign.git config --get-all remote.origin.push` and `branch.feat.merge`: it reads a foreign
  repository's configuration, which the severity definition makes a BLOCKER. Fix-induced: the Phase 6 fold made
  `holds` the only positive test, so its incomplete copy of git's repository discovery is now load-bearing. This is
  the positive half's predicate admitting too much, not the destination class the Phase 6 stop condition closed (that
  class is unchanged: nothing reads a destination to return no start).
  **Fix:** at each ancestor, before accepting it as part of an enclosing worktree, stop at any directory that is
  itself a git directory (git's own test: a `HEAD` file plus `objects/` and `refs/`), and at a `.git` FILE as well as
  a directory; a boundary that is not one of home's roots is not home. No git may run to decide this (it would run
  with the foreign repository as its repository). Cases: a bare repository nested in home (at the limit: refused, as
  unread; below it: admitted, nothing written, and no git or gh argv naming it, traced by a runner), and a control
  that home's own linked worktree is still home.
- **R4-CX-L1 (LOW, answer)**: the loosening checks on `.claude/hooks/run-hook.sh:66-69` were answered "finding: a
  ci-capacity hook can start with an unreadable cwd when CLAUDE_PROJECT_DIR is valid". By design the `ci-capacity*`
  route never reads the cwd (r1 fold CX-B1). The fold must establish what the HOOK then does with an unreadable cwd:
  if a start from it is counted (unread or home) the line is not a loosening and the answer is recorded as such with
  the case that shows it; if it is admitted silently at the limit, that is a BLOCKER and is fixed.

Next: one fresh Opus fold; then the delta is reviewed by ONE half (Claude, alternation) scoped to the fold's diff.
