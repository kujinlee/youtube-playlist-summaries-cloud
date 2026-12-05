<!-- codex-review: model=gpt-6.1-terra -->

- **BLOCKER — path resolution can hang before the measurement deadline.** [scripts/goal-tree.py:794](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-815-r2-cx/scripts/goal-tree.py:794), also lines 856–860. `realpath` runs synchronously before the bounded worker starts, and the listing code resolves paths synchronously too. With `realpath` instrumented to take 0.3 seconds, `measure_worktrees([{"worktree": "/tmp"}], budget_s=0.01)` took 0.30 seconds. A filesystem lookup that never returns can therefore hang the page. **Fix:** include path resolution and listing identity checks in a deadline-enforced operation, returning NOT READ or CANNOT RUN when it expires. **Fix-induced:** yes; the fold added these synchronous realpath calls.

- **BLOCKER — a checkout with a newline in its path disappears.** [scripts/goal-tree.py:829](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-815-r2-cx/scripts/goal-tree.py:829). A real Git worktree at `…/active\ncheckout` appeared in porcelain output as a two-line path. The parser returned `…/active`; measurement returned `{"gone": True}`; `_checkout_facts` returned `{}` with no error, although the actual checkout had just been created. **Fix:** request `git worktree list --porcelain -z` and parse its NUL-delimited records. **Fix-induced:** no; the line-based parser predates the fold.

- **Medium — two listed items can count one checkout twice.** [scripts/goal-tree.py:2438](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-815-r2-cx/scripts/goal-tree.py:2438). With two placed entries, `one` and `two`, both carrying `/tmp/same` changed five minutes ago, the digest produced two running items and the recap said `2 running`; the checkout produced no separate stray item. **Fix:** define the count’s unit explicitly and, if it is checkouts, deduplicate running checkout identities across items. **Fix-induced:** no; separate ledger items were already promoted independently.

The three hand reverts were exercised in temporary copies against `_cases_815`. Restoring prunable-record filtering failed the prunable cases; suppressing every declared checkout failed the merged-thread and owner-wait cases; replacing the timed join with an unbounded join failed the budget case. Each run returned rc 1 because the relevant assertions failed.

| Command | rc |
|---|---:|
| `python3 scripts/goal-tree.py --self-test` | 0 |
| `python3 scripts/check-selftest-counts.py --only scripts/goal-tree.py` | 0 |
| `python3 scripts/check-fixture-variation.py` | 0 |

**NOT RUN:** Full `--mutate` sweep, as requested; network and GitHub calls.

VERDICT: NOT CONVERGED
