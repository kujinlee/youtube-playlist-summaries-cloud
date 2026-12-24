<!-- codex-review: model=gpt-6.1-terra -->

**CX-1 — MINOR — [scripts/ci-capacity.py:5775](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1028-quoted-tilde/scripts/ci-capacity.py:5775), positional-parameter case**

- **Input:** `echo 'gh pr create' "${#1}"`
- **What happens:** The current reader calls this data, but the new case named “a positional parameter is read as a named one is” does not test `${#1}`. A scratch mutation that rejects the `#` prefix specifically for positional parameters makes this input count as `unread` while that named case stays green.
- **What should happen:** The case should fail when the reader rejects `${#1}`, which the design now allows.
- **Evidence:** `/bin/bash` 3.2 returned `3` for `set -- abc; echo "${#1}"`. The unmodified reader returned `[]`; the mutated scratch copy returned a counting `unread`. Its full self-test did not report the named positional-parameter case as failed. The scratch suite had unrelated failures because the copy lacked repository fixtures.

## Held

The required repository suite ran with a temporary HOME and passed **1116/1116**.

Bash and reader probes agreed on the tested heredoc shapes: two bodies, `<<-` tabs, a partly quoted delimiter, missing terminator, nesting in substitutions and shell constructs, a pipe, function body, and wordless redirection. Tested arithmetic and parameter indirection shapes that ran the marker counted. The sampled ordinary commands matched `d45095a5d`, apart from stated bounds.

Five manifest mutations were applied to a scratch copy and each turned its named case red: first body only, nested body, each quote after a parameter operator, and positional parameters with operators.

## Not checked

This was not an exhaustive proof of all parameter alternatives, variable-assignment mechanisms, changed comments, override paths, or regressions against `d45095a5d`. I did not independently run Bash versions other than `/bin/bash` 3.2, so I did not verify the comments’ version-specific claims for the six evaluated names. The scratch-copy suite’s unrelated fixture failures limit conclusions about cases outside the named mutations.

VERDICT: NOT CONVERGED
