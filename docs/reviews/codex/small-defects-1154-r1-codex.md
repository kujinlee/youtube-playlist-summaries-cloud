<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — MAJOR: `_commit` no longer accepts a linked worktree.** At [scripts/check-explain-waves.py:205](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1152/scripts/check-explain-waves.py:205), the new code assumes `.git` is a directory. A linked worktree has a `.git` file. In a scratch repository, after `git worktree add -q --detach <worktree>`, calling `_commit(worktree)` produced:

```text
NotADirectoryError: [Errno 20] Not a directory: '<scratch>/worktree/.git/config'
```

The parent helper’s three commands—`git init -q`, `git add -A`, and `git commit -qm tree --allow-empty`—then succeeded in that same worktree, exit 0. I found no current caller passing a linked worktree, so this does not reproduce the CI race; it does refute the helper’s stated behavior for that input. Smallest fix: resolve Git’s actual configuration path, for example with `git rev-parse --git-common-dir`, before writing the settings.

**CX1-2 — MAJOR: the new case can fail when the built trees are correctly quiet.** The third assertion at [scripts/check-explain-waves.py:12698](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1152/scripts/check-explain-waves.py:12698) requires an unrelated repository to start a command whose trace contains `maintenance run`. I ran the case’s `maintenance_started()` function first with local Git and then with a scratch `git` wrapper executing `/usr/bin/git -c maintenance.auto=false "$@"`:

```text
ordinary git: ((True, False), (True, False), (True, True))
git with maintenance.auto=false supplied to every command: ((True, False), (True, False), (True, False))
```

The two observations of the built tree agree; only the control changes, and the case rejects the second result. Git 2.27 is another incompatibility: its [commit implementation](https://raw.githubusercontent.com/git/git/v2.27.0/builtin/commit.c) calls `run_auto_gc`, rather than `run_auto_maintenance`, so the literal `maintenance run` control is not portable to that version. I did not run Git 2.27. Smallest fix: make the control conditional on the Git behavior being tested, or avoid requiring an unrelated repository to launch that particular command.

## Held

- **A:** On Git 2.49, the new case observed no maintenance launch for either built-tree commit. Git 2.56’s [maintenance preparation](https://raw.githubusercontent.com/git/git/v2.56.0/run-command.c) checks `maintenance.auto`; its fetch and merge paths use that mechanism. Explicit `git gc` and externally configured fsmonitor are separate operations.
- **B:** `suite_seen` receives a tree built through `_commit`. The separate, pre-existing fixture initializations at lines 7835 and 8869 do launch maintenance; a scratch reproduction of their init/add/commit sequence printed `other init/add/commit launches maintenance: True`. They are not the tree listed by `suite_seen`, but their maintenance can outlive fixture cleanup.
- **C:** Two `_commit` calls on an ordinary repository yielded `maintenance.auto` values `false` and `false`, and `git status --porcelain` was empty. The linked-worktree exception is CX1-1.
- **D:** `_files_now` excludes `.git`; the relevant file-list comparisons do not compare the newly written config’s contents. The ordinary repository remained clean.
- **E:** The local Git 2.49 trace distinguishes both mutations; the control’s portability limitation is CX1-2.
- **F:** The shared constant is byte-for-byte the previous `wave4_clone` value.
- **G:** `/usr/local/bin/python3 scripts/check-explain-waves.py --self-test` returned `522/522 self-test cases passed`, exit 0. Each new mutation, applied in a scratch copy, returned exit 1 with only its named case failing: `521/522`. The manifest contains 437 entries, matching the pin. The backlog’s account of the observed lock race is consistent with the change.

## Not checked

- **A:** I did not run Git 2.56 or independently exercise every fetch, merge, fsmonitor, or explicit-gc configuration.
- **B:** I did not prove the lifetime of every detached maintenance process; the separate fixture commits were traced launching one.
- **C:** I did not find a current `_commit` caller using a linked worktree; CX1-1 is a direct helper trial.
- **D:** I did not exhaustively execute every checker path against a built tree.
- **E:** I did not run the suite on Git 2.27.
- **F:** I did not separately run a production wave-4 clone.
- **G:** I did not run CI’s mutation sweep or start a workflow.

## Loosening answers
LOOSENING-CHECK 9b94b56218ba: not a loosening
LOOSENING-CHECK dca0a54f2ef5: not a loosening
LOOSENING-CHECK 4cfcb83265e5: not a loosening
LOOSENING-CHECK 803d567fca3c: not a loosening
LOOSENING-CHECK b36a1f0a1355: not a loosening
LOOSENING-CHECK e5ecf4e76db5: not a loosening
LOOSENING-CHECK eede1648282d: not a loosening
LOOSENING-CHECK 398b0b471546: not a loosening
LOOSENING-CHECK 42bf7238ec44: not a loosening
LOOSENING-CHECK ac8f2fd732db: not a loosening
LOOSENING-CHECK 38f18a1ca658: not a loosening
LOOSENING-CHECK a8c57e4037ec: not a loosening
LOOSENING-CHECK 5d0b8067a3b0: not a loosening
LOOSENING-CHECK e8ded4f0afe2: not a loosening
LOOSENING-CHECK aa174ebfd141: not a loosening
LOOSENING-CHECK f147366b062d: not a loosening
LOOSENING-CHECK 9fa50bc4c0f4: not a loosening
LOOSENING-CHECK 5a626b4f26a2: not a loosening
LOOSENING-CHECK d319fb1371c8: not a loosening
LOOSENING-CHECK 97e88d3aecb0: not a loosening
LOOSENING-CHECK 90dff0d38df7: not a loosening
LOOSENING-CHECK e4b4084cbf17: not a loosening
LOOSENING-CHECK ce250dbea0a4: not a loosening
LOOSENING-CHECK 76be1df6416f: not a loosening
LOOSENING-CHECK 2576240752c7: not a loosening
LOOSENING-CHECK 5af7fe68d334: not a loosening
LOOSENING-CHECK 4ed918f278c8: not a loosening
LOOSENING-CHECK 72971964cc68: not a loosening
LOOSENING-CHECK a526bae962be: not a loosening
LOOSENING-CHECK 130a81534a83: not a loosening
LOOSENING-CHECK 172e61c2d356: not a loosening
LOOSENING-CHECK d09c57408835: not a loosening
LOOSENING-CHECK 85ea836f693e: not a loosening
LOOSENING-CHECK 02e2b0e25f77: not a loosening
LOOSENING-CHECK b23c130806ca: not a loosening
LOOSENING-CHECK a948ddf68e3f: not a loosening
LOOSENING-CHECK 87a9bdbf8201: not a loosening
LOOSENING-CHECK e1de25cc33d8: not a loosening
LOOSENING-CHECK df718fc310c1: not a loosening
LOOSENING-CHECK 81c5ecd32323: not a loosening
VERDICT: NOT CONVERGED
