<!-- codex-review: model=gpt-6.1-terra -->

### CX-1 — MINOR — the new mutation for an unsafe `>&` target survives

[scripts/mutations/ci-capacity.json](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1028-quoted-tilde/scripts/mutations/ci-capacity.json) — mutation `b1028 r1 an unsafe >& target makes only its own segment unknown`

The mutation replaces `self.bad = True` with `self.seg.targets[-1] = None`, but its named expected case stays green. On a copy of the script, the `t3b` self-test exited 0 and reported the expected case as passing. Thus the mutation’s `expect` does not identify a case that detects this change.

The relevant input in that case includes:

```sh
echo 'git push'; 1>&'$(git push origin HEAD)'
```

Bash expands the quoted `>&` target again. With `echo marker >&2` substituted for the trigger, Bash printed `marker` before reporting an ambiguous redirect. The unmutated reader counts the input; the mutated reader also satisfies the named case. This is a test-coverage finding, not a demonstrated reader bypass. The mutation itself is new, so the same mutation result was not measured on origin/master or `d0270c5f7`.

### CX-2 — MINOR — harmless expansions are newly refused

[scripts/ci-capacity.py:1315](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1028-quoted-tilde/scripts/ci-capacity.py:1315) — `_Lexer._dollar`

Exact input:

```sh
echo 'git push origin HEAD' "$[1]"
```

Bash evaluates the arithmetic expression to `1` and echoes the arguments. The reader returns `[('unread', True)]`; both origin/master and `d0270c5f7` return `[]`. I ran Bash on the same arithmetic shape with the trigger argument omitted, and compared all three reader versions on the exact input.

The same conservative refusal occurs for a harmless quoted parameter default such as `echo 'git push origin HEAD' "${X:-'hello'}"`.

### CX-3 — MINOR — an escaped heredoc substitution is newly refused

[scripts/ci-capacity.py:2366](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1028-quoted-tilde/scripts/ci-capacity.py:2366) — `_rule_holds`

Exact input:

```sh
echo 'git push origin HEAD'; cat <<EOF
\$(sh)
EOF
```

Bash treats the escaped dollar sign as literal heredoc text. The reader returns `[('unread', True)]`; origin/master and `d0270c5f7` return `[]`. I checked the Bash shape with `\$(echo marker)`: it printed `$(echo marker)` without running the substitution. The new `_RUNS` search sees `$(` despite the escape.

## Held

- The full self-test ran and passed **1096/1096**.
- Four of the first five new mutations tested on copies went red in their named cases. The remaining mutation is CX-1.
- The checked ordinary commands `cmd 2>&1 | tail`, `git commit -F`, `gh pr view`, and a quoted heredoc written to a scratch file were not newly refused relative to `d0270c5f7`.

## Not checked

- The requested operator-by-operator matrix, descriptor and commandless-segment matrix, and complete heredoc matrix were not completed. No claim of exhaustive shell coverage is supported by this review.
- The remaining mutations and whether every new case passes for its stated reason were not checked.
- Bash versions other than the local `/bin/bash` were not checked.

VERDICT: NOT CONVERGED
