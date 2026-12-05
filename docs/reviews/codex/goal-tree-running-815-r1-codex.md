<!-- codex-review: model=gpt-6.1-terra -->

- **BLOCKER — prunable worktrees are silently omitted.** [scripts/goal-tree.py:801](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-815-r1-cx/scripts/goal-tree.py:801)  
  **Evidence:** A porcelain listing containing a main checkout and `worktree /active` with `prunable gitdir file points to non-existent location` produced `list_checkouts(...) == ([], None)`. A prunable registration does not establish that the working directory is absent; files can still be edited there. The page can therefore say “nothing running” without CANNOT RUN.  
  **Fix:** Retain prunable records whose directories exist and measure them, reporting an unreadable checkout when measurement fails. Drop only paths established to be gone.

- **BLOCKER — one slow checkout can hang page generation.** [scripts/goal-tree.py:788](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-815-r1-cx/scripts/goal-tree.py:788)  
  **Evidence:** Injecting a measurement that sleeps for 10 seconds left `measure_worktrees` blocked after two seconds. The real measurement synchronously walks the filesystem with no deadline, so a stalled filesystem operation can block indefinitely. The 30-second timeout applies to `git worktree list`, not this walk.  
  **Fix:** Run each measurement in a cancellable subprocess with a bounded deadline and report a timed-out checkout as unreadable.

- **MEDIUM — equivalent paths do not join ledger entries.** [scripts/goal-tree.py:1333](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-815-r1-cx/scripts/goal-tree.py:1333)  
  **Evidence:** A ledger path `relative` and Git path `/tmp/job`, and separately `/var/tmp/job` versus `/private/var/tmp/job`, produced `checkouts_active` containing the checkout as undeclared. `normpath` neither anchors relative paths nor resolves symlinks.  
  **Fix:** Resolve ledger paths against their defined base and compare canonical filesystem identities, while retaining the original paths for display.

- **MEDIUM — filtering a bare record can discard a linked checkout.** [scripts/goal-tree.py:816](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-815-r1-cx/scripts/goal-tree.py:816)  
  **Evidence:** Given porcelain records for bare `/repo.git` followed by linked checkout `/active`, `list_checkouts(...)` returned `([], None)`: the parser removed the bare record, then `[1:]` removed the first real checkout. Depending on main-checkout discovery, a bare repository may fail earlier; the parser still mishandles this valid listing.  
  **Fix:** Identify and exclude the main record before filtering, and handle a bare main repository explicitly.

The three hand mutations were run independently against temporary copies. Including the main checkout was **red** (675/676); ignoring a failed worktree-list command was **red** (675/676); suppressing undeclared checkouts was **red** (673/676).

| Command | rc |
|---|---:|
| `python3 scripts/goal-tree.py --self-test` | 0 |
| `python3 scripts/check-selftest-counts.py --only scripts/goal-tree.py` | 0 |
| `python3 scripts/check-fixture-variation.py` | 0 |

**NOT RUN:** Full `--mutate` run, as requested. No network or GitHub calls were made.

VERDICT: NOT CONVERGED
