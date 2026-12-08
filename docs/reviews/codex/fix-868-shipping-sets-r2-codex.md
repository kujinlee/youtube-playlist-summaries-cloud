<!-- codex-review: model=gpt-6.1-terra -->

**MEDIUM — [scripts/check-shipping-sets.py:299](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-868-shipping-sets/scripts/check-shipping-sets.py:299): Symlinks can produce false edge diagnoses.** `edges_at` writes a symlink’s blob as a regular file, so it reads the link target’s name as Python instead of following the link. In a committed fixture where `b.py -> real.py`, `real.py` imports `c`, and the working tree is unchanged, the live reader includes `b.py -> c.py` but the base reader omits it. `branch_edges` consequently reports that edge as gained. This violates the binding requirement to report the actual edge-set difference.

1. **Base layout.** `python3 /tmp/review868_fixture.py` produced:

   ```text
   symlink live: [('a.py', 'b.py'), ('b.py', 'c.py'), ('real.py', 'c.py')]
   symlink base: [('a.py', 'b.py'), ('real.py', 'c.py')]
   diagnosis: {'gained': ['b.py -> c.py'], 'lost': []}
   ```

   `rg -n 'edge_pairs\(|def exec_edges|sys\.path|__file__' scripts/check-shipping-sets.py` confirms the pinned set calls `exec_edges` only for tracked `.py` sources. Although `exec_edges` can parse `.sh` and `.md` when called elsewhere, their contents are not parsed for this pin; other files serve as existence targets. Executable bits are not consulted. The reader statically analyzes path forms rather than executing sources or changing `sys.path`; symlink resolution nevertheless affects file reads and existence checks.

2. **Temporary directory and paths.** The same fixture forced `exec_edges` to raise and printed `temp removed after exception: True`. The `TemporaryDirectory` context also covers normal completion. Git tree entries from a valid tree cannot contain absolute paths or `..` path components; `ls-tree -r` lists a submodule as a gitlink rather than traversing it, and this implementation materializes it as an empty file. I found no escape through those valid tree entries. Submodules are consequently not reconstructed as directories, which can also affect existence checks.

3. **Git failures.** The fixture printed `bad revision: NOT RUN: git merge-base HEAD no-such-ref exited 128: fatal: Not a valid object name no-such-ref`. Inspection of `branch_edges` and its Git helper found no Git failure path that returns `[]` or the stale-on-base diagnosis.

4. **Cost on a green pin.** `rg -n 'pin_verdict\(|branch_edges\(|edges_at\(' scripts/check-shipping-sets.py` shows `pin_verdict` returns before calling `branch_edges` when the pin matches. The self-test independently invokes `branch_edges` on small temporary fixture repositories, including deliberately red pin cases; it does not reconstruct the real merge-base tree for a green live pin. CI runs that self-test.

5. **Tests and mutations.** `python3 scripts/check-shipping-sets.py --self-test` completed with `222/222 self-test cases passed`.

   Two mutations were applied to scratch copies and run through their named cases:

   - `branch_edges never reports a lost edge`: the renamed-target case failed, receiving stale-on-base instead of the two lost edges.
   - `edges_at reads the working tree, not the merge base's blobs`: the removed-import case failed, receiving stale-on-base instead of `c.py -> b.py` as lost.

   The scratch runs were stopped after those named failures; the full unmodified suite completed.

## Loosening answers

`python3 scripts/check-merge-ready.py --flagged-block` produced no output, so the wrapper lists no flagged lines to answer.

VERDICT: NOT CONVERGED
