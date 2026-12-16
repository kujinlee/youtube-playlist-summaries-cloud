<!-- codex-review: model=gpt-6.1-terra -->

- **High — [scripts/goal-tree.py:3353](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-970-step-states/scripts/goal-tree.py:3353): Waits follow mentions instead of the declared status source.** For `backlog #12 · watch PR #20`, a waiting tree thread whose refs are only backlog #12 will not lend its wait to the step: the lookup uses the combined mention set `{backlog #12, PR #20}`. Conversely, a wait on a thread naming both keys can block the step even though PR #20 is only context. Look up waits using `source`, while retaining stored mentions for goal tags and the digest. Update the case and mutation at lines 11064–11070, which currently enforce the incorrect lookup. **Fold caused: yes.**

- **Medium — [scripts/goal-tree.py:2446](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-970-step-states/scripts/goal-tree.py:2446): A timed-out read is reported as an unfetched head.** With 3.9 seconds left, the integer cap gives `git show` only 3 seconds. If it times out, the PR is named, but the note asserts its head “is not fetched,” even if the object is local; a missing backlog file or another Git error produces the same assertion. Preserve and report the actual timeout or Git failure, and pass the remaining fractional time to the runner. Add a timeout case that checks the reason. **Fold caused: yes.**

- **Low — [scripts/goal-tree.py:1345](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-970-step-states/scripts/goal-tree.py:1345): A missing row still hides known fates and filed rows.** A step naming a superseded row, a branch-filed row, and a row absent everywhere shows only the absent row’s CANNOT RUN detail. The supersession and filing are lost, despite the stated rule that every fate is named. Compose those details with the CANNOT RUN reason while retaining its precedence. **Fold caused: no; the missing-row path already hid fates on master.**

The requested self-test passed: **841/841**. The full mutation sweep was not run.

## Loosening answers
LOOSENING-CHECK 8cfa15f9b3ea: not a loosening

VERDICT: NOT CONVERGED
