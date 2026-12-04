<!-- codex-review: model=gpt-6.1-terra -->

**BLOCKER — A shell comment can hide a literal CI start from the gate.** The trigger’s lexical scan does not recognize comments, and its fallback pairs ANSI-C quotes without respecting them. At [plan lines 299–316](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-811/docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md:299), this constructed input makes the extracted `has_trigger` return `False`:

```bash
# $'
g$'\x68' pr create --fill
```

Bash treats the first line as a comment and decodes the second command word to `gh`. With a local stand-in `gh`, Bash executed it successfully with arguments `pr create --fill`. The plan’s early return at [line 133](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-811/docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md:133) would therefore skip the gate even at the limit. This is a literal quoted spelling, within P20, and the approved spec requires `gh pr create` to be “counted and refused at the limit” ([spec line 479](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-811/docs/superpowers/specs/2026-12-03-concurrency-control-design.md:479)).

**Fix:** Make the trigger’s lexical scan recognize shell comments and reset their state at newline, while preserving conservative handling of ambiguous syntax. Add this exact multiline command as a `has_trigger` case and an at-limit hook denial case; verify that disabling comment handling makes those cases fail.

| Local check | rc | Result |
|---|---:|---|
| Both extracted Python fences | 0 | Executed |
| Both JSON fences; YAML fence | 0 | Parsed |
| Bash fence | 0 | Syntax check |
| Five commands in the Bash fence | 0 each | Documentation checks passed |
| Extracted trigger probes | 0 | Existing sampled spellings behaved as specified; constructed comment case returned `False` |
| Bash reproduction with local stand-in `gh` | 0 | Executed `gh pr create --fill` |
| `git status --short` | 0 | No workspace changes reported |

**NOT RUN:** GitHub calls and live S1b probe; hook-channel measurements; implementation and mutation tests for the proposed gate, which has not been built. No files were edited.

VERDICT: NOT CONVERGED
