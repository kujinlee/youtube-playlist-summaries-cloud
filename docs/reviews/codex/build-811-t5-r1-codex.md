<!-- codex-review: model=gpt-6.1-terra -->

1. **BLOCKER — the launcher executes a foreign repository’s hook.** [.claude/hooks/run-hook.sh](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t5-cx/.claude/hooks/run-hook.sh:114) chooses the main checkout belonging to the current directory and executes its hook before the Python trust check runs. In a scratch Git repository containing `.claude/hooks/ci-capacity.sh` that prints a marker, running the project’s launcher with `CLAUDE_PROJECT_DIR` set to this project produced `FOREIGN_HOOK_EXECUTED`, rc 0. The same routing applies to the failure hook. Resolve the trusted main checkout from the session project first, verify the current repository against it, and execute only the trusted checkout’s hook.

2. **BLOCKER — changing into this project from a foreign repository bypasses the gate.** [scripts/ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t5-cx/scripts/ci-capacity.py:2398) returns nothing when the *initial* cwd is foreign. With a scratch foreign repository as the input cwd and command `cd <this-project> && gh pr create --fill`, `--hook` printed zero bytes, even though the command starts this project’s CI. Account for the effective directory of each start before deciding that the whole command is foreign; an unresolved transition into the project must not silently bypass the gate.

3. **HIGH — the repository checked for trust can differ from the repository subsequently used.** [scripts/ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t5-cx/scripts/ci-capacity.py:2350) removes `GIT_DIR` for the trust probe, but `deadline_run` inherits it for later Git calls. With cwd in this worktree and `GIT_DIR` pointing to a scratch repository, `_in_home(cwd)` returned `True`, while `common_dir(cwd, deadline_run(cwd=cwd))` returned the scratch repository’s `.git`. Reservations and classification can consequently use a different repository from the one authorized by the check. Apply a consistent sanitized Git environment to the subsequent calls, and verify the repository identity used by those calls.

The lock-disabled scratch copy did **not** make the two requested race cases red: `t4b` reported 1/1 and `t4e` 2/2, both rc 0. This shows that this run did not establish that those cases detect a broken lock; it does not establish that the longer deadline introduced the weakness.

| Command | rc | Result |
|---|---:|---|
| `python3 scripts/ci-capacity.py --self-test` | 1 | 647/648; row 44’s generated Bash command timed out under concurrent load. A retry completed 648/648, rc 0. |
| `python3 scripts/check-run-hook.py --self-test` | 1 | 128/131; the one-line Git fixture did not produce its expected stderr, followed by two dependent failures. Retry interrupted, rc 130. |
| `python3 scripts/check-plan-code.py --self-test` | 1 | 602/605; required `node_modules` harness entries were absent. |
| `python3 scripts/sweep-costs.py --fit` | 0 | Schedule fits with 0% displayed spare. |

**NOT RUN:** Exhaustive individual mutation-kill verification; an independent three-copy timing to validate the 53-second price; the live Claude Code seam measurement; the unchanged default-branch push hook self-test; exhaustive macOS case-folding, ownership, and Git configuration attack variants. The lock-break experiment was run, but the two targeted cases remained green.

## Loosening answers
LOOSENING-CHECK 8afc375614ac: not a loosening
LOOSENING-CHECK 515f0ea0cbc4: not a loosening
LOOSENING-CHECK d7a71c59f293: not a loosening
LOOSENING-CHECK ea51189a6b45: not a loosening
LOOSENING-CHECK ea393a43bc7e: not a loosening
LOOSENING-CHECK dbb83d14a742: not a loosening
LOOSENING-CHECK da5adc394ce3: not a loosening
LOOSENING-CHECK 14004497619a: not a loosening
LOOSENING-CHECK 42d137f987cc: not a loosening
LOOSENING-CHECK 670d1a52a551: not a loosening
LOOSENING-CHECK 882b1cd1a561: not a loosening
LOOSENING-CHECK 25d42173d589: not a loosening
LOOSENING-CHECK 4d4eb3d840e6: not a loosening
LOOSENING-CHECK d4b90557e033: not a loosening
LOOSENING-CHECK df8fec0daae7: not a loosening
LOOSENING-CHECK f96d2df8722a: not a loosening
LOOSENING-CHECK 007ab7e68816: not a loosening
LOOSENING-CHECK c7f9e84f9272: not a loosening
LOOSENING-CHECK 810275758ee2: not a loosening
VERDICT: NOT CONVERGED
