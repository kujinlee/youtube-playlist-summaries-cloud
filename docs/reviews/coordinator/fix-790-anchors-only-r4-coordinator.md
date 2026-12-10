# Round 4 — `fix-790-anchors-only` — coordinator — Claude NOT CONVERGED: the CI reader misses a job body indented 2 deeper, and the hook accepts a nested directory as the tree

```yaml
round: 4
fixes_nontrivial: true
subject: fix-790-anchors-only
halves:
  claude: ran
  codex: gap
findings:
  - {id: CL4-B1, severity: High, aim: deliverable, fix_induced: false, component: wiring-cases, disposition: fixed}
  - {id: CL4-M1, severity: Medium, aim: deliverable, fix_induced: true, component: pre-push-hook, disposition: fixed}
  - {id: CL4-L1, severity: Low, aim: deliverable, fix_induced: true, component: pre-push-hook, disposition: declined}
  - {id: CL4-L2, severity: Low, aim: deliverable, fix_induced: false, component: wiring-cases, disposition: declined}
```

REVIEW GAP: codex — alternation (round 3 was the Codex half).

**Subject and evidence:**
- **Subject:** `e8168dd1`, the r3 fold (the redesign). The review is `docs/reviews/claude/fix-790-anchors-only-r4-claude.md`, VERDICT: NOT CONVERGED.
- **The r3 findings are closed.** All four (X3-H1, M1, M2, M3) are closed against the reviewer's own attacks.
- **The r3 fold's tests pass.** The self-test passed 649/649, and each of the 12 new mutations died by its named case.

**The round cap (§0 Q4c):** from r4, a finding gets fixed only if it is a BLOCKER. The BLOCKER test for this subject: a push or a CI run passes with an unbound anchor, or a valid push is refused.
- **CL4-B1 — BLOCKER, fixed.** A `verify` job body indented 2 deeper, with `if: false`, gives the reader `[]`. js-yaml reads it as `if: false`, so CI skips the job and stays green. The r2 reader had the same indent-4 assumption, so the r3 fold did not cause it. **Fix:** read the job body's key indent from its first line, and report UNREADABLE unless it is the indent the reader checks.
- **CL4-M1 — BLOCKER under the literal test, fixed.** Two pushes pass with an unbound committed anchor: `GIT_DIR=R/.git`, run from an untracked nested copy, and `--git-dir=R/.git --work-tree=R/copy`. The reviewer argued for MEDIUM: git itself names the nested copy as the tree, and CI backstops it. The BLOCKER test above is literal, so it is fixed, and the fix is one clause. **Fix:** additionally require that `--show-toplevel`, run in `top` with the GIT_* environment cleared, equals `top`.
- **CL4-L1 — declined.** A push run from inside `.git` is refused. That fails closed, with a clear message, and `cd ..` resolves it.
- **CL4-L2 — declined, stated as a bound.** An earlier step can set `BASH_ENV` through `$GITHUB_ENV`. The reader does not model what one step does to the next, and the bounds section of the architecture review is amended to say so.

**Thrashing check:** `pre-push-hook` carries a fix-induced finding again: CL4-M1's `GIT_DIR` half. The first question is whether a redesign can remove it.
- **No new mechanism is needed.** The rule "git names the tree, and we accept only a tree that git, asked fresh, names as itself" is already the redesign. CL4-M1 is a missing branch of that same rule. The hook checked that the git dir matches, but did not check that the top named itself.
- **So it is a branch-coverage defect, not a mechanism defect.** The fix completes the rule. An exhaustiveness pass is owed over the rule's two identity checks, and the r5 fold does it: each check gets a case where only that check fails.
