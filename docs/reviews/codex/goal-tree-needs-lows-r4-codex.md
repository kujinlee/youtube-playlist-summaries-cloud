<!-- codex-review: model=gpt-6.1-terra -->

### X4-M1 — A directory changed after the listing check can still produce an all-clear

**Severity:** MEDIUM. **BLOCKER:** yes. **Caused by this branch:** no; commit `f80fc68e` behaves the same.

**Location:** [scripts/goal-tree.py:2191](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/goal-tree-needs-lows/scripts/goal-tree.py:2191)

I ran a fixture containing a needs-you spec. After `unlisted()` successfully listed `specs`, the fixture renamed that directory and replaced it with a dangling symlink before `living_documents()` read it. The collector returned no documents error and printed:

> NEEDS YOU — nothing waits on you (ask files, the in-flight ledger, the backlog and the specs' and plans' Status lines were all read)

The baseline also returned no items and no problem when the same change occurred immediately before its document read.

**Fix:** Make the listing and document traversal one failure-aware operation. For example, have the document reader perform the directory enumeration it uses and report enumeration failures, rather than relying on a separate preliminary listing.

The self-test passed **777/777**. The three requested mutations each made their named case fail; the worktree mutation required copying the suite’s hook fixture into the scratch tree. The backlog closures and the flagged fixture change were read in context. The exercised late-problem cases passed in the self-test, but this review did not independently run every requested late-read and fresh-clone combination.

### Commands run

- `git status --short`, commit diffs, and prior-review and source reads: inspected the changes; the worktree was clean.
- `python3 scripts/goal-tree.py --self-test`: exit 0, **777/777**.
- Scratch mutation runner: the plans-listing and dangling-ledger mutations each failed their named case. The initial scratch suite also ended early because it lacked hook fixtures.
- Scratch mutation runner with hook fixtures: the other-worktree asks-listing mutation failed its named case.
- Scratch fixture probes: confirmed the reported directory race and baseline behavior; checked dangling links, a link loop, a file in place of a directory, missing and relative paths, and an unreadable parent.
- Scratch cleanup and `git status --short`: scratch copy deleted; tracked worktree clean. An initial shell cleanup command was rejected, so cleanup used Python instead.

## Loosening answers
LOOSENING-CHECK 899175edf2d9: not a loosening
VERDICT: NOT CONVERGED
