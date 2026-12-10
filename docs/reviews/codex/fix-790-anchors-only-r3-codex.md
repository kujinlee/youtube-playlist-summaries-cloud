<!-- codex-review: model=gpt-6.1-terra -->

**X3-H1 — HIGH — BLOCKER: yes.** [.githooks/pre-push:49](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-790-anchors-only/.githooks/pre-push:49)

A backlink does not uniquely identify the worktree being pushed. I moved a linked worktree without repairing it, put a clean copy at its old path, and copied the moved tree’s `.git` file into that replacement. Both `.git` files then pointed to the same Git directory. With an unbound anchor in the moved tree, a real push from it returned **0** and reported reading the old path. Running `--anchors` on the moved tree returned **1**.

**Fix:** Prefer the actual hook working directory when it points back to the Git directory. If the invocation is outside the tree and multiple candidates cannot be distinguished reliably, refuse rather than trusting the recorded path.

**X3-M1 — MEDIUM — BLOCKER: yes.** [scripts/check-plan-code.py:2419](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-790-anchors-only/scripts/check-plan-code.py:2419)

The CI reader accepts a `verify` job that depends on a skipped job. Adding a job with `if: false` and `needs: skip_job` to `verify` made `anchors_ci_problems` return `[]`. GitHub Actions skips dependent jobs when their prerequisite is skipped, so the anchor step does not run and the skipped job does not fail the workflow.

**Fix:** Refuse `needs` on `verify`, or prove that every dependency runs and succeeds for every event the gate must cover.

**X3-M2 — MEDIUM — BLOCKER: yes.** [scripts/check-plan-code.py:2375](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-790-anchors-only/scripts/check-plan-code.py:2375)

Quoted YAML keys are compared as raw text rather than decoded. Adding `"\\u0069f": false` to the `verify` job made `anchors_ci_problems` return `[]`; a YAML parser decoded that key to `if`. The job condition can therefore skip the anchor step while the reader accepts the workflow.

**Fix:** Decode YAML keys before comparing them, or fail closed on escaped keys and other syntax the reader cannot interpret.

**X3-M3 — MEDIUM — BLOCKER: yes.** [.githooks/pre-push:58](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-790-anchors-only/.githooks/pre-push:58)

A correctly configured checkout using `git init --separate-git-dir <path>` is refused. In a scratch checkout with resolving anchors and a `.git` file pointing to its Git directory, a real push returned **1** with “cannot tell which working tree this push is from.” This limitation predates the fold, but remains within the requested hook review and also affects the equivalent submodule-style layout.

**Fix:** When the hook runs in a checkout whose `.git` file points back to the resolved Git directory, accept that checkout even when the Git directory has no `gitdir` file and is not named `.git`.

**Commands run**

- `python3 scripts/check-plan-code.py --self-test` — **636/636 passed**.
- `python3 scripts/check-plan-code.py --anchors` — **passed**, 113 manifests and 8,241 entries.
- `python3 scripts/check-sweep-growth.py` — **passed**; 230.1 seconds growth against a 231-second allowance.
- Eight individual mutations in scratch copies, each followed by `--self-test` — all eight failed their named cases. The two re-bound step-key mutations and the allow-list mutation also failed related cases.
- Scratch Git push tests — main checkout, relative-path worktree through a symlink, outside `--git-dir`, and moved worktree passed when their anchors resolved. The separate-git-directory push was refused; the duplicate-backlink wrong-tree push passed as described above.
- Scratch CI-reader fixtures — rejected the tested shell override, working-directory override, block command, `; true`, and continued `|| :`; accepted the skipped dependency and escaped `if` described above. No GitHub run was performed.
- `git status --short` — clean. No tracked files were modified.

VERDICT: NOT CONVERGED
