# Round 2 — `build-811-t5` — coordinator

```yaml
round: 2
fixes_nontrivial: true
subject: build-811-t5
halves:
  claude: skipped
  codex: ran
findings:
  - {id: R2-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: true, component: hook-launch, disposition: fix}
  - {id: R2-CX-B2, severity: BLOCKER, aim: deliverable, fix_induced: false, component: repo-trust, disposition: fix}
  - {id: R2-CX-B3, severity: BLOCKER, aim: deliverable, fix_induced: true, component: repo-trust, disposition: fix}
  - {id: R2-CX-B4, severity: BLOCKER, aim: deliverable, fix_induced: false, component: override, disposition: fix}
```

REVIEW GAP: claude — alternation (round topology: rounds 2+ run one half; Claude reviews round 3).

- **R2-CX-B1** (fix-induced, from r1 CX-B1's fix): `run-hook.sh` accepts a RELATIVE `CLAUDE_PROJECT_DIR` (`.`), resolving it against the cwd, so a foreign repository's `.claude/hooks/ci-capacity*.sh` ran. Fix: require an absolute path; anything else is the same one-line NOT RUN, exit 1.
- **R2-CX-B2**: `_gh_place` reads `-R` but not `GH_REPO` (inherited, or as a prefix assignment), so `GH_REPO=owner/repo gh pr create` from a foreign cwd starts home's CI un-gated. Fix: resolve the effective `GH_REPO` per start; an undeterminable target is denied as unknown.
- **R2-CX-B3** (fix-induced, from r1's per-start trust): `Home.holds` recognises only home's worktrees, so a DIFFERENT clone of the same remote (a push from it, or `git -C <clone>` from home) is un-gated. The gate guards the REMOTE, not the checkout. Fix: identify each start's destination URL WITHOUT executing the foreign repository's config — read its config as data (`git config --file <gitdir>/config --no-includes`, sanitized env, the hardened `-c` set) or a plain parse — normalise it and compare with home's remote. An explicit URL argument (`https://github.com/owner/repo.git`) counts too. A foreign config carrying `include`/`includeIf`/`url.*.insteadOf`/`url.*.pushInsteadOf`/`remote.*.pushurl` that could redirect the destination → deny as unknown destination (the override still applies). A matching destination is gated using HOME's state; no git runs with the foreign repo as its repository beyond that config read.
- **R2-CX-B4**: round 1's CL-L1 fix still returns ONE override Boolean for the whole command; `ALLOW_CI_OVER_CAPACITY=1 gh pr create && gh pr create` (and the reverse) admitted both. Fix: the override is a property of the start it prefixes; a refused start without its own assignment is denied.
