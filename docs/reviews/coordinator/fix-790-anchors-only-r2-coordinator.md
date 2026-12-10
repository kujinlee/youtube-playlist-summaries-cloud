# Round 2 — `fix-790-anchors-only` — coordinator — Claude half CONVERGED on r1's six; three fix-induced LOWs FIXED in a fold

```yaml
round: 2
fixes_nontrivial: true
subject: fix-790-anchors-only
halves:
  claude: ran
  codex: gap
findings:
  - {id: CL2-L1, severity: Low, aim: deliverable, fix_induced: true, component: pre-push-hook, disposition: fixed}
  - {id: CL2-L2, severity: Low, aim: deliverable, fix_induced: true, component: pre-push-hook, disposition: fixed}
  - {id: CL2-L3, severity: Low, aim: deliverable, fix_induced: true, component: wiring-cases, disposition: fixed}
```

REVIEW GAP: codex — alternation (round 1 ran both halves).

**Subject:** `bfd28787`, the r1 fold. The review is `docs/reviews/claude/fix-790-anchors-only-r2-claude.md`, VERDICT: CONVERGED.
- **r1 findings:** all six are closed.
- **Self-test:** 627/627.
- **Real tree:** `--anchors` exits 0.
- **Mutations:** three of the new ones were applied on scratch copies; each killed only its named case.
- **Hook paths:** exercised by hand: a relative `GIT_DIR`, a bare clone and `GIT_WORK_TREE`.

All three findings were introduced by r1's fixes. We are at round 2, under the cap, so they are FIXED, not filed:
- **CL2-L1 (pre-push-hook, `.githooks/pre-push:35`):** a stale linked-worktree `gitdir` makes the hook read the wrong tree and pass. CI still checks the commit. Fix: accept the tree only if its `.git` points back to this git dir; otherwise use `pwd`.
- **CL2-L2 (pre-push-hook, `:35,39`):** a worktree made with `--relative-paths` is always refused, with a misleading message. The hook stays closed. Fix: resolve the relative path against `$gd`.
- **CL2-L3 (wiring-cases, `scripts/check-plan-code.py:2401,2408`):** the CI-step check looks for only two key names, so a quoted `"if"` or `continue-on-error`, `shell: true {0}`, or a job-level `defaults` still pass, against the docstring's "never a pass". Fix: allow only `name` and `run` on the step, and refuse any job-level `if`/`defaults`/`continue-on-error` on `verify`. Otherwise narrow the docstring.

`fixes_nontrivial: true`: round 3 (the Codex half) reviews the fold.
