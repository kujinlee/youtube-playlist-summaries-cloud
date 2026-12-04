<!-- codex-review: model=gpt-6.1-terra -->

**BLOCKER — ANSI-C quoting can hide a literal `gh` command from the gate.** The trigger implementation at [plan line 284](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-811/docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md:284) treats `\c@` as a NUL but retains the following characters in its reading. Bash truncates that ANSI-C quoted string at the NUL.

I ran this outer command with a stub `gh` and the plan’s extracted `has_trigger`:

```bash
g$'\c@junk'h pr create
```

Bash 3.2 ran `gh pr create` and exited 0. The extracted function returned `False`: its readings were `gc@junkh pr create` and `g\0junkh pr create`. Consequently, the specified early return at [plan line 951](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-811/docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md:951) prints nothing before querying capacity, including when the limit is reached.

This is a literal Bash-quoted command spelling within P20’s scope. The approved spec says `gh pr create` is “counted and refused at the limit” ([spec line 483](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-811/docs/superpowers/specs/2026-12-03-concurrency-control-design.md:483)) and fails the gate if such an outer command starts a run at the limit without a refusal ([spec line 620](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-811/docs/superpowers/specs/2026-12-03-concurrency-control-design.md:620)).

**Fix:** Make the trigger conservatively account for Bash’s NUL truncation in ANSI-C quotes. Add this exact command and equivalent octal/hex NUL spellings to the classifier and at-limit hook cases. Extend the differential generator to place NUL-producing escapes followed by nonempty text inside quoted fragments, between letters of the command word. Verify that removing the fix makes those cases fail.

| Check | rc / result |
|---|---|
| Stubbed Bash command | 0; stub observed `gh pr create` |
| Extracted `has_trigger` | `False` for the command above |
| Both fenced Python blocks | 0 |
| Both fenced JSON blocks | 0; parsed |
| `check-docs.py`, `check-anchors.py`, `check-plan-file-tags.py` | 0 each |
| `check-reference-namespace.py --base origin/master` | 0 |
| `check-doc-citations.py --base origin/master` | 0; reports it checks staged changes |
| Fenced YAML | Not run: PyYAML unavailable |

**NOT RUN:** Live hook and GitHub concurrency probes; the implementation and its proposed self-tests do not yet exist. The row 44 fuzz generators are specified in prose rather than supplied as fenced executable code. No network or GitHub calls were made, and no files were edited.

VERDICT: NOT CONVERGED
