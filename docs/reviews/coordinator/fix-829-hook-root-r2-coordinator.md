# Round 2 — `fix-829-hook-root` — coordinator — Codex half; NOT CONVERGED

```yaml
round: 2
fixes_nontrivial: true
subject: fix-829-hook-root
halves:
  claude: gap
  codex: ran
findings:
  - id: R2-CX-H1
    severity: HIGH
    disposition: fix
  - id: R2-CX-H2
    severity: HIGH
    disposition: fix
  - id: R2-CX-M1
    severity: MEDIUM
    disposition: fix
```

REVIEW GAP: claude — alternation

Subject `46bb1ba6`. Half: `docs/reviews/codex/fix-829-hook-root-r2-codex.md`. Codex: self-test 226/226 on an archive
copy; mutants n2, n3, n4, n4b, n4c, n4d, n4e, n7 each red on their named cases; the alarm's partial listing went to the
fallback under pipefail; macOS `/var` vs `/private/var` matched. Both flagged counter lines answered `not a loosening`.
The round-1 deviation (a registered worktree with a broken `.git` runs its own copy, as master does) is accepted.

- **R2-CX-H1**: translating NUL to `\001` lets a registered path that contains `\001worktree /x\001` forge a whole
  `worktree /x` field, so an unregistered checkout runs its own hook. Fix: compare NUL-delimited fields exactly
  (`while IFS= read -r -d '' f`), never translate to a byte a path may contain. Case: Codex's forged path; control
  red on 46bb1ba6.
- **R2-CX-H2**: an unset or relative `CLAUDE_PROJECT_DIR` gives NOT RUN where master runs the walked checkout's gate.
  Fix: no usable project directory ⇒ master's behaviour (the walked checkout's own copy), one stderr warning. Cases:
  unset and `.`, each with a gate exiting 2; control red on 46bb1ba6. Codex's general point — routing a FOREIGN
  (unregistered) checkout to the project's copy can run a different gate than master — is the purpose of backlog #829,
  not a defect: the contract is restated as "never NOT RUN where master runs a hook; a foreign checkout runs the
  project's copy by design". Put that sentence in the launcher's header comment.
- **R2-CX-M1**: a `usage-pace-*` hook with an absolute project directory that has no `.git` still calls
  `git rev-parse` (line ~180). Fix: the no-`.git` short-circuit covers the usage path too; case asserts git is never
  invoked (a PATH shim that records calls).
