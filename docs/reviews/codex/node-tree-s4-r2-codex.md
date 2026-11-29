<!-- codex-review: model=gpt-6.1-terra -->

- **MAJOR — [goal-tree.py:295](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/node-tree-s4/scripts/goal-tree.py:295):** Historical `also` slugs are not resolved through `was:`. If a logged thread is shared with `old` and that node is renamed to `current` with `was: old`, the latest historical snapshot renders a `NODE · old` section while listing `current` as QUIET. It also emits `id="goal-old"` twice: once on the obsolete section and once as the current node’s former-slug anchor. I reproduced both IDs and the incorrect QUIET line. CI does not build `/goal-tree`, so its page-link check misses this.

- **MAJOR — [goal-tree.py:1325](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/node-tree-s4/scripts/goal-tree.py:1325):** The history merge can cause the change index to discard a thread. Two formerly separate goals may each validly contain `fix · PR #1`; after both resolve to one slug, the dictionary keyed by `(slug, thread key)` retains only the latter. In a reproduced pair of snapshots where the first record’s detail changed and the second did not, the unmerged comparison reported the change, while the merged comparison reported “no change a reader would see.”

All five self-tests passed, as did `check-page-links.py --build --ci`; that check did not build `/goal-tree`. In an isolated copy, each of the seven new mutations made its named case fail. The tested `/features` primary counts and the parent’s distinct-ref totals were consistent with the fold’s counting rule.

## Loosening answers
LOOSENING-CHECK 4e58eab0fc86: finding: the updated pin accepts two import edges that the master pin rejected
LOOSENING-CHECK 92d99e54199f: finding: a tree with nodes but no documents or ADRs can now render where master refused it
LOOSENING-CHECK edc1d78c950b: finding: a tree with nodes but no documents or ADRs can now render where master refused it
LOOSENING-CHECK 8ec70d291e46: finding: a tree with nodes but no documents or ADRs can now render where master refused it
LOOSENING-CHECK a84d7cc3b8ed: not a loosening
LOOSENING-CHECK afa8b12d12a4: not a loosening
LOOSENING-CHECK ba3076449757: not a loosening
LOOSENING-CHECK a0847fe752bf: not a loosening
LOOSENING-CHECK e66cda33ce27: not a loosening
LOOSENING-CHECK c7737160aeaf: not a loosening
LOOSENING-CHECK 31cb7d51a2d5: not a loosening
LOOSENING-CHECK a7969d4229fc: not a loosening
VERDICT: NOT CONVERGED
