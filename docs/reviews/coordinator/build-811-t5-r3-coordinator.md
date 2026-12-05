# Round 3 — `build-811-t5` — coordinator

```yaml
round: 3
fixes_nontrivial: true
subject: build-811-t5
halves:
  claude: ran
  codex: skipped
findings:
  - {id: R3-CL-F1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: repo-trust, disposition: fix}
  - {id: R3-CL-F2, severity: BLOCKER, aim: deliverable, fix_induced: true, component: repo-trust, disposition: fix}
  - {id: R3-CL-F3, severity: BLOCKER, aim: deliverable, fix_induced: true, component: repo-trust, disposition: fix}
  - {id: R3-CL-F4, severity: BLOCKER, aim: deliverable, fix_induced: false, component: repo-trust, disposition: fix}
  - {id: R3-CL-F5, severity: MEDIUM, aim: deliverable, fix_induced: true, component: repo-trust, disposition: fix}
  - {id: R3-CL-F6, severity: MEDIUM, aim: deliverable, fix_induced: true, component: repo-trust, disposition: fix}
```

REVIEW GAP: codex — alternation (round topology: rounds 2+ run one half; Codex ran round 2).

NOT CONVERGED. Round 2's four fixes hold in the forms they were written for; four new BLOCKERs, one class:
destination inputs git or gh honour that the gate does not model, each defaulting to SILENT. git 2.49 was
measured pushing to home's remote in every case (no network).

- **R3-CL-F1**: `GIT_DIR` (prefix, `env`, `export` in an earlier segment) from a foreign or non-repository cwd — `git push` and `gh pr create` un-gated. The round-2 fold's own NOT RUN.
- **R3-CL-F2** (fix-induced, from R2-CX-B3's remote read): `branch.<b>.pushRemote` / `remote.pushDefault` holding a URL, and the legacy `.git/remotes/<name>`, `.git/branches/<name>` files — un-gated.
- **R3-CL-F3** (fix-induced, from R2-CX-B3's URL normalisation): a token URL, `ssh://git@ssh.github.com:443/…`, and an `~/.ssh/config` Host alias read as "no repository" — un-gated. The alias is undecidable from config.
- **R3-CL-F4**: `export GH_REPO=…; gh pr create` (and `&&`) from a foreign cwd — un-gated (R2-CX-B2's fix covers prefix and inherited only).
- **R3-CL-F5** (fix-induced): deny-as-unknown fires on ordinary pushes in unrelated repositories below capacity (`pushurl=no_push`, `git push -u "$R" feat`).
- **R3-CL-F6** (fix-induced, design): an unknown destination is denied outright; gating it with home's capacity would refuse only at the limit.

**THRASHING — Phase 6 armed.** Rounds 2 and 3 both carry fix-induced findings in `repo-trust`. The reviewer's
design answer: the class is not closed and cannot be by enumeration — each round models one more destination
input and every unmodelled one defaults to silent. Proposed inversion: silent ONLY when an allowlist proves the
destination is elsewhere; everything else is gated with home's capacity (an unmodelled input becomes a deny at
the limit, never a silent bypass, and never a deny below it). Phase 6 decides the design before any fold.
