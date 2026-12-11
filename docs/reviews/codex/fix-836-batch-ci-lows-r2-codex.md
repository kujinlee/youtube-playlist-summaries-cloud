<!-- codex-review: model=gpt-6.1-terra -->

**X2-H1 — High · BLOCKER: yes · Caused by this branch: yes**  
[scripts/batch-ci.py:1041](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-836-batch-ci-lows/scripts/batch-ci.py:1041)

In the bare-remote fixture, another session advanced the batch ref immediately after the run’s merge commit and before `rev-parse HEAD`. A simulated push failure returned rc 2, but cleanup deleted the branch at the foreign commit and printed no kept-branch line. The instrumented suite still passed all 228 existing cases. `HEAD` follows the checked-out branch, so `made` can become the other session’s commit.

Fix: obtain and retain the object ID from commit creation without reading a concurrently movable ref, and add a regression at this precise boundary. On `f80fc68e`, the failed-push path kept the branch; its refused-admission cleanup could still delete a moved branch by name.

**X2-H2 — High · BLOCKER: yes · Caused by this branch: yes**  
[scripts/batch-ci.py:955](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-836-batch-ci-lows/scripts/batch-ci.py:955)

In a throwaway repository, `refs/heads/batch/alias` was a symbolic ref to `refs/heads/batch/symtarget`, which was checked out in another worktree. Calling `_drop_branch` on the alias deleted **the target branch**, with no warning. `for-each-ref` reported no checkout for the alias, and `update-ref -d` dereferenced it.

Fix: refuse symbolic batch refs and ensure deletion cannot dereference them, while retaining an atomic old-value comparison. On `f80fc68e`, `git branch -D batch/alias` deleted the alias and preserved its target.

**X2-M1 — Medium · BLOCKER: no · Caused by this branch: no**  
[scripts/batch-ci.py:1076](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-836-batch-ci-lows/scripts/batch-ci.py:1076)

In the fixture, moving the local batch ref immediately before push resulted in rc 0. The gate was asked about `6c385ec…`, while the bare remote received the foreign commit `543b9f1…`. The push resolves the branch name again after admission.

Fix: push the recorded immutable commit ID and ensure the advertised branch state agrees with it. `f80fc68e` also pushed by branch name and had this race.

**X2-M2 — Medium · BLOCKER: no · Caused by this branch: partly**  
[scripts/batch-ci.py:1082](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-836-batch-ci-lows/scripts/batch-ci.py:1082)

With a simulated failed push followed by `OSError("release crashed")` from the capacity release, the release exception replaced the push error. The batch branch remained, with no kept-branch line, because `_drop_branch` was never reached.

Fix: protect settlement and branch cleanup independently in nested `finally` blocks, and report settlement errors without replacing the original failure. `f80fc68e` likewise masked the push error when settlement raised; it did not yet attempt failed-push branch cleanup.

**X2-L1 — Low · BLOCKER: no · Caused by this branch: yes**  
[scripts/batch-ci.py:960](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-836-batch-ci-lows/scripts/batch-ci.py:960)

A checked-out worktree whose path contained a newline was retained, but the printed “kept” message spanned two physical lines. Escape or quote the path before printing. `f80fc68e` did not print this diagnostic.

**X2-L2 — Low · BLOCKER: no · Caused by this branch: yes**  
[scripts/batch-ci.py:963](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-836-batch-ci-lows/scripts/batch-ci.py:963)

Calling `_drop_branch` for nonexistent `batch/never-created` with a runner that raised `OSError("git missing")` printed `kept the local branch batch/never-created: git missing`. The lookup failure leaves existence unknown.

Fix: report that cleanup could not determine or remove the branch, rather than asserting it was kept. `f80fc68e` did not print this diagnostic.

## Commands run

- Read the round 1 coordinator review and both requested diffs; inspected the changed plan, cleanup, renewal, gate, and fixture paths.
- `python3 scripts/batch-ci.py --self-test` — **228/228 passed**.
- `python3.12 scripts/batch-ci.py --self-test` — **228/228 passed**.
- Ran an instrumented self-test fixture against its local bare remote and fake `gh` and gate — reproduced X2-H1, X2-M1, and X2-M2; the existing 228 cases remained green.
- Ran direct `_drop_branch` probes in a throwaway Git repository — reproduced X2-H2, X2-L1, and X2-L2. Space-containing and missing-directory worktrees were retained. Packed-ref deletion and a branch sharing a tag name behaved normally.
- Applied six of the 15 new mutations in the scratch copy and ran their self-tests — all six made their named case fail.
- Compared symbolic-ref deletion with `git branch -D` and inspected `f80fc68e` — results are recorded in the findings.
- Checked Git versions: 2.49.0 and Apple Git 2.50.1 were available; an older version was not tested. A commit-adding hook was not separately exercised.
- Removed the scratch directory and checked `git status --short` — clean.

## Loosening answers
LOOSENING-CHECK c41cbc175ad6: finding: cleanup can delete the target of a symbolic batch ref, including a checked-out branch, which the prior branch deletion preserved
LOOSENING-CHECK 22d947f6da22: not a loosening
LOOSENING-CHECK 8ee005f28c22: not a loosening
LOOSENING-CHECK 0d8806ba0e02: not a loosening
LOOSENING-CHECK a3d1e5e238db: not a loosening
LOOSENING-CHECK 0948cebf4c08: not a loosening
VERDICT: NOT CONVERGED
