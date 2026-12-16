<!-- codex-review: model=gpt-6.1-terra -->

- **High — [scripts/goal-tree.py:3309](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-970-step-states/scripts/goal-tree.py:3309): Existing agendas keep mention-derived status sources.** An agenda recorded before this branch with “watch the sweep on PR #751” retains the stored PR ref and can still render ✅ when that PR is merged—the reported failure persists until someone re-records the agenda. Migrate or re-evaluate existing records under the declared-source rule, with an explicit treatment for ambiguous old entries.

- **High — [scripts/goal-tree.py:2417](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-970-step-states/scripts/goal-tree.py:2417): A branch name does not identify the PR’s actual head.** If a fork PR uses the same branch name as an origin branch, the latter’s backlog is attributed to the fork PR. A failed fetch, or a push between fetch and PR listing, can similarly leave a stale ref that is accepted as current. This can falsely say a row is filed in a PR or miss a row that is. Request the head repository and commit OID, verify the fetched ref against both, and mark mismatches unread.

- **Medium — [scripts/goal-tree.py:2418](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-970-step-states/scripts/goal-tree.py:2418): Branch reads have no shared deadline.** Up to 100 sequential `git show` calls each receive 30 seconds; a few stalled calls can exceed the Refresh process’s 60-second whole-run limit before it writes the page. Use a shared deadline or a bounded batch, and report branches left unread when the budget expires.

- **Medium — [scripts/goal-tree.py:1350](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-970-step-states/scripts/goal-tree.py:1350): A branch-filed row hides another row’s fate.** For a step declaring a superseded backlog row and a row filed on a branch, the `filed` arm bypasses the `fated` arm, so the supersession is omitted from the detail despite the documented precedence requiring every fate to be named. Compose the filed and fate details independently.

- **Medium — [scripts/goal-tree.py:11029](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-970-step-states/scripts/goal-tree.py:11029): The garbling acceptance criterion remains unresolved.** The new test checks a reconstructed set of inputs and a mutation that inserts the path directly; it does not reproduce the observed `backlog #docs/backlog.md` or identify its producer. It can pass while the original path remains defective. Recover and exercise the original rendering inputs or trace the producer, then fix it and add a regression at that seam.

- **Info — [scripts/goal-tree.py:10967](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-970-step-states/scripts/goal-tree.py:10967):** The requested offline self-test passed: **834/834** cases. The full mutation sweep was not run.

## Loosening answers
LOOSENING-CHECK 8cfa15f9b3ea: not a loosening

VERDICT: NOT CONVERGED
