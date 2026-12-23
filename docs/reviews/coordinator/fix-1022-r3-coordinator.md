# Round 3 — `fix-1022` — coordinator — ⟳ NOT CONVERGED (Claude half); a brace with no `,` or `..` is safe

REVIEW GAP: codex — alternation

```yaml
round: 3
fixes_nontrivial: true
subject: fix-1022
halves:
  codex: skipped
  claude: ran
findings:
  - {id: C3-1, severity: Major, aim: deliverable, fix_induced: true, component: safe-word-set, disposition: fixed}
```

Claude half on head `8577cd473` (`docs/reviews/claude/fix-1022-r3-claude.md`).

**Held:** the forward claim. Every probe that writes to scratch and then runs, sources, chmods, copies, links or
tees the file in the same command counts on both master and the branch; `>>` = `>`; the execute bit through a
symlinked directory; `git commit -F` of a file the same command writes. Self-test 1066/1066; anchors; the r2
mutation hand-killed against a control.

**C3-1 — a new false refusal.** A `gh api` read whose path holds `{owner}/{repo}` placeholders: master `[]`, the
branch counts it (`_SAFE` marks every unquoted brace unsafe, so `_proof_a` rejects the word). Bash expands a brace
group only when it holds an unquoted `,` or `..`; `{owner}` is literal. It bites exactly while CI runs.
**Fix-induced** by round 1's safe-set change — a DIFFERENT component from round 2's (write-target-rule), so not
thrashing.

**Route (fail-closed, deliberately coarse):** a word with an unquoted brace is unsafe only if it also contains an
unquoted `,` or `..` anywhere (over-refuses `{a}.b,c` — acceptable; never under-refuses an expansion). Case: the
placeholder read is `[]`; controls: a comma brace carrying an option, and a `..` range, still count. One mutation.

**Next:** round 4 is the capped hunt (Codex half): findings FILED unless a BLOCKER.
