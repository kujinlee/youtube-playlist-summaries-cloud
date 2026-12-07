<!-- codex-review: model=gpt-6.1-terra -->

Verdict: NOT CONVERGED

## Findings

### R1-1 — BLOCKER: The page renders private plan content

[scripts/goal-tree.py:2261](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-862-cx/scripts/goal-tree.py:2261) reads plans from every checkout, and [the tree renderer](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-862-cx/scripts/goal-tree.py:3301) includes their names and objectives. With a synthetic snapshot containing `PRIVATE-OBJECTIVE`, I ran `render_tree_html` and confirmed that string appeared in the page HTML. No real plan files were opened. This behavior predates the diff, but violates the requested privacy boundary.

**Fix:** Exclude ignored and private sources from public-page collection and rendering, including historical snapshots and timeline changes; add a synthetic canary test against the complete page.

### R1-2 — HIGH: An uncommitted open ask can disappear silently

[scripts/goal-tree.py:1879](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-862-cx/scripts/goal-tree.py:1879) skips a worktree file if its blob appeared anywhere in the scanned history. In a temporary Git repository, I answered an ask on master, then replaced the checkout file with its earlier open bytes. The reader returned `([], [])`: no ask and no problem. The file was uncommitted, but its bytes matched the historical open blob.

**Fix:** Determine whether each file differs from that worktree’s own HEAD or index, rather than comparing its blob against all historical blobs. Include the worktree copy in winner selection even when its bytes occurred elsewhere.

### R1-3 — HIGH: A later answer can lose to an older open commit

[scripts/goal-tree.py:1813](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-862-cx/scripts/goal-tree.py:1813) selects the greatest committer timestamp, even within one linear history. In a temporary repository, I committed an open ask, then committed its answer with an earlier committer timestamp to simulate clock skew. The reader showed the historical open copy as `on master`, with no error. Timestamps also mix commit times with worktree mtimes, which have independent clocks and different semantics.

**Fix:** Read each ref’s current tree, so an ancestor cannot override its descendant. Define and document a policy for divergent refs and uncommitted copies; report an unresolved conflict when their order cannot be established reliably.

### R1-4 — HIGH: Invalid UTF-8 can silently count as an answer

[scripts/goal-tree.py:1936](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-862-cx/scripts/goal-tree.py:1936) receives Git output decoded with replacement characters and re-encodes it before validation. I committed a branch ask containing invalid UTF-8 and an `## Answer` line. The reader returned `([], [])`, although the ask-store rules require invalid UTF-8 to produce NOT READ.

**Fix:** Read blob bytes without lossy decoding and pass the original bytes to the ask validator.

### R1-5 — HIGH: Ask discovery has no shared page deadline

[scripts/goal-tree.py:1805](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-862-cx/scripts/goal-tree.py:1805) gives individual Git calls 30 or 60 seconds; [each selected blob](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-862-cx/scripts/goal-tree.py:1936) can then take another 30 seconds. An injected runner with 20 distinct blobs recorded 20 separate `cat-file` calls with **600 seconds of cumulative timeout allowance**, plus 90 seconds for fixed calls. The page generator is limited to 60 seconds. Filesystem worktree reads also have no shared deadline.

**Fix:** Apply one deadline to the entire discovery pass, batch blob reads, bound worktree enumeration and reads, and return a named NOT READ result before the page deadline expires.

### R1-6 — MEDIUM: Deleted branch asks remain displayed

[scripts/goal-tree.py:1842](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-862-cx/scripts/goal-tree.py:1842) reads historical additions and modifications while filtering out deletions. In a temporary repository, I added an open ask on a branch and deleted it in the next commit. It existed on no ref, yet the reader returned it as open `on branch feature`, without a problem.

**Fix:** Enumerate files in each ref’s current tree, or account for deletions when reconstructing that tree. Apply the same current-tree rule to master and renames.

## Commands run

All commands completed with rc 0 unless noted. Temporary probes and mutation copies were outside the repository.

- `git status --short`; `git diff --stat 17267682..5d3420e2`; diff inspection, backlog row and skill reads — rc 0.
- `python3 scripts/goal-tree.py --self-test` — rc 0; **707/707 passed**.
- Mutation manifest and pin inspection — rc 0; **674 rows**, matching the pin, including **15** new mutations.
- AST comparison of mutation expectations to case names — rc 0; **15/15 exact full-name matches**.
- `/tmp/review862_mutations.py` — rc 0. Applied all 15 mutations independently to archived copies outside the repo; each mutated self-test returned **rc 1** and failed its named case.
- `/tmp/review862_probe.py`, `/tmp/review862_extra.py`, `/tmp/review862_deleted.py`, and `/tmp/review862_bound.py` — rc 0; results described above.
- Targeted `rg` and `sed` source inspections — rc 0, except one `rg` inspection command returned rc 1 because its final search had no match.
- Final `git status --short` — rc 0; no repository changes reported.

The new ask-discovery calls inspected use Git and do not invoke `gh` or fetch. The deadline finding means their runtime is nevertheless not bounded within the page budget.
