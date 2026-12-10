<!-- codex-review: model=gpt-6.1-terra -->

**X1-H1 — Concurrent branch replacement can be deleted.** Severity: HIGH. BLOCKER: yes. Caused by this branch: yes. [scripts/batch-ci.py:1058](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-836-batch-ci-lows/scripts/batch-ci.py:1058)

In a fixture, a failed push was followed by the new cleanup deleting the named branch after another session had replaced its ref. A separate Git fixture confirmed that `git branch -D` deletes a replacement pointing to a **different commit**. The earlier existence check does not establish ownership at cleanup time. The commit can become unreachable. At `f80fc68e`, this failed-push path kept the local branch.

Fix: delete the ref conditionally only if it still points to the exact tip created by this run, using an atomic compare-and-delete operation. Handle a checked-out branch separately.

**X1-L1 — A reported push failure can delete the local branch after the remote accepted it.** Severity: LOW. BLOCKER: no. Caused by this branch: yes. [scripts/batch-ci.py:1058](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-836-batch-ci-lows/scripts/batch-ci.py:1058)

In a fixture, the push updated the bare remote, then the runner returned a simulated transport failure. `plan` deleted the local branch even though the remote branch existed. At `f80fc68e`, this path kept the local branch. The remote still contains the commit, so this fixture did not show data loss.

Fix: treat a failed push as an unknown remote outcome; check the remote ref before deleting the local branch, and retain it if the outcome cannot be determined.

The checked-out-worktree fixture also showed that `git branch -D` fails and the cleanup silently leaves the branch behind. This is a cleanup limitation rather than a demonstrated loss.

The review did not independently run every new mutation or every requested renewal interleaving. A synthetic rc-1 gate failure containing the substring `no live reservation has the id` was accepted by `_give_up`; I did not establish that the current real gate can produce that competing failure. The sweep-cost entry describes its measurements and their disagreement, but I did not reproduce those timings.

## Commands run

- `git status --short`, `git diff --stat`, and `git diff` for the requested commits: inspected the changes; tracked files remained unchanged.
- `sed` and `rg` on the script, backlog rows, gate, mutation manifest, and cost records: inspected the relevant contracts and changes.
- `python3 scripts/batch-ci.py --self-test`: **219/219 passed**.
- `/tmp/batch_review_fixture.py`: fixture push accepted remotely but reported failed; local branch deleted. Replacement ref deleted. Checked-out branch retained. Synthetic matching gate failure accepted as gone. The fixture and its temporary repositories were removed.
- Temporary Git ref-race fixture: a distinct replacement commit was deleted by `git branch -D`; temporary repository removed.
- `ps` and `pgrep`: confirmed the self-test was still running while awaiting its result.

## Loosening answers
LOOSENING-CHECK 22d947f6da22: not a loosening
LOOSENING-CHECK 8ee005f28c22: not a loosening
LOOSENING-CHECK 0d8806ba0e02: not a loosening
LOOSENING-CHECK a3d1e5e238db: not a loosening
LOOSENING-CHECK c6d573a11276: not a loosening
LOOSENING-CHECK 0948cebf4c08: not a loosening
VERDICT: NOT CONVERGED
