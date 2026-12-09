# Round 2 — `fix-845-readonly-refused` — coordinator — Codex only (alternation); NOT CONVERGED (wording)

```yaml
round: 2
fixes_nontrivial: false
subject: fix-845-readonly-refused
component: ci-capacity
fix_induced: true
halves:
  codex: ran
  claude: gap
findings:
  - id: R2-CX-B1
    severity: LOW
    disposition: fix
  - id: R2-CX-L1
    severity: LOW
    disposition: fix
```

REVIEW GAP: claude — alternation (round 2 is the Codex half; round 3 is the Claude half).

Subject `bc6c9f36`. Review: `docs/reviews/codex/fix-845-readonly-refused-r2-codex.md` (NOT CONVERGED: 1 BLOCKER, 1 LOW).

- **R2-CX-B1 — Codex graded it BLOCKER; the coordinator regrades it LOW and changes only the wording.** Codex points out that `git status` runs a `core.fsmonitor` helper set in the repository's configuration, and that `_git_read` admits `git status; gh pr view 7`. The coordinator checked this at 19:50 by calling `has_trigger` from `scripts/ci-capacity.py` at the head: `git status`, `git status --short`, `git diff` and `make test` all return False, so `classify` returns `[]` for each of them before it parses anything, and it does the same at base `2734ac8d`.
  - **Not a loosening.** At base, a plain `git status` already runs any configured fsmonitor or diff driver, and so do `make` and `npm test`. A program planted in configuration or on PATH by an EARLIER command is out of reach of a gate that reads one command's text, before and after this branch. Pairing the read with a `gh` proof gives the command no capability it lacked.
  - **What does need fixing.** The `_git_read` comment says these forms "write nothing outside `.git` and run nothing". That holds only when the repository's configuration runs no program. The comment must state that bound, and so must the backlog #845 row.
- **R2-CX-L1 (LOW).** The backlog #845 row says the DATA proof excludes only an "expanding heredoc body". It also refuses a quoted body that contains a trigger. This fails safe; correct the wording.

The round 1 BLOCKER (R1-CX-B1 / R1-CL-M1) was confirmed fixed by Codex, along with R1-CX-M1 and R1-CL-L1. The gates Codex re-ran all pass: 895/895, 253/253, 405 anchors each matching exactly once, and three new mutations applied by hand each turned their named case red.

Round 3 is the Claude half. It reviews the wording fold and states the threat-model bound.
