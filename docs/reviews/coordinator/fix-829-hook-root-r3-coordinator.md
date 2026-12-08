# Round 3 — `fix-829-hook-root` — coordinator — Claude half; CONVERGED

```yaml
round: 3
fixes_nontrivial: false
subject: fix-829-hook-root
halves:
  claude: ran
  codex: gap
findings:
  - id: R3-CL-L1
    severity: LOW
    disposition: filed
  - id: R3-CL-L2
    severity: LOW
    disposition: filed
  - id: R3-CL-L3
    severity: LOW
    disposition: filed
```

REVIEW GAP: codex — alternation

Subject `0a1828ec`. Half: `docs/reviews/claude/fix-829-hook-root-r3-claude.md`. CONVERGED: none of the five contract
clauses refuted. Self-test 234/234; mutants n4c, n5, n6, n8, n9, n10 each red on every case they name (outside copy),
the unmutated copy green on all 129 worlds. The NUL reader cannot be forged into `rc=0` or `worktree $root` (every git
field starts with a keyword; a truncated listing runs into the marker; the comparison is a string `=`, tested with
newline, glob and backslash paths).

The three LOWs are FILED as one backlog row at landing, not folded, so the reviewed head stays the merged head:
L1 a registered-but-deleted worktree path reused by an unrelated repo still runs its own copy (as master — state it in
the header); L2 a git that exits 0 with an empty listing sends a registered worktree to main's copy (treat empty as
"could not answer"); L3 header wording — the exported-project clause excludes `ci-capacity*` hooks, and the warning
prints "(unset)" for an empty variable.
