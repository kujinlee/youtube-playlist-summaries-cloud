<!-- codex-review: model=gpt-6.1-terra -->

- **HIGH — Shell fast path can silently skip a pending cancel.** `.claude/hooks/ci-capacity-post.sh:common` runs Git with ambient `GIT_*` variables, while `scripts/ci-capacity.py:child_env` removes them. In a temporary fixture with a pending file in the home repository and `GIT_DIR` pointing to a second repository, the wrapper returned 0 without starting Python or reporting the pending cancel. A failed `rev-parse` does fall through to Python; ordinary linked worktrees use Git’s common directory. The mismatch is caused by the environment, including when the project path itself is otherwise valid. **Command:** `CLAUDE_PROJECT_DIR="$t/home" GIT_DIR="$t/foreign/.git" bash .claude/hooks/ci-capacity-post.sh </dev/null` after creating both repositories and the home pending file under `/tmp`. **fix_induced: yes.**

- **MEDIUM — The stated 46-second bound omits the shell’s unbounded Git call.** `.claude/hooks/ci-capacity-post.sh:common` runs `git rev-parse` without a timeout before Python starts. A temporary `git` executable that slept three seconds delayed the wrapper by 3.70 seconds; it could exceed the 60-second hook timeout. Inside Python, the stated components are 2 seconds for stdin, up to 9 for three home Git calls, one shared 15-second deadline, and two 10-second lock waits: 46 seconds before process cleanup and other filesystem or scheduling overhead. `deadline_run` can additionally wait during child cleanup. Thus R2-L1 is **not fully fixed**. **Command:** ran the wrapper with a temporary `git` executable containing `sleep 3; exit 1` first on `PATH`. **fix_induced: yes.**

- **MEDIUM — The SHA filter leaves older runs of the same PR in flight.** `scripts/ci-capacity.py:_pending_records` retains only runs whose SHA equals the PR’s current head. If head B has replaced head A but A’s CI is still running, a push of C leaves A’s run out, although Task 11 says to cancel the runs in `Start.replaces`. The line reports that omission. Conversely, `scripts/ci-capacity.py:_pr_heads` identifies neither the run’s PR nor its head repository: a fork run with the same branch name and SHA as the sole listed PR can still pass the filter. R2-L3 is therefore **not fully fixed**. **Command:** `sed -n '1280,1315p;2893,2945p' scripts/ci-capacity.py`. **fix_induced: yes** for the older-run omission; the missing PR/repository identity is pre-existing.

- **LOW — A re-bound mutation no longer tests its stated mechanism.** `scripts/mutations/ci-capacity.json:t11-record-matched-by-command-text-and-cwd` now selects records by branch and remote; it never compares command text or working directory. Row 12 kills that changed behavior, but does not establish that matching by command text and cwd is rejected. The five R2-H1 anchors now each resolve exactly once, so the original anchor failure is fixed. **Command:** inspected the mutation and row 12 with `sed`, and counted each manifest anchor against its target with a Python script. **fix_induced: yes.**

The other R2 findings are fixed in the reviewed paths: M1 recognizes both trailer spellings; M2 adds the no-file fast path, subject to the findings above; L2 preserves the cancel outcome when the final lock fails; L4 adds cases for the four named branches; and L5 corrects the header. `_save_pending`’s empty-file deletion and concurrent writers execute under the same lock, so that deletion does not race a conforming writer. `python3 scripts/ci-capacity.py --self-test` exited **0**, with **772/772** cases passed.

## Loosening answers
LOOSENING-CHECK 366e733a0ae1: not a loosening
LOOSENING-CHECK 4c25fae2ce41: not a loosening
LOOSENING-CHECK 8f6e72a4fdeb: not a loosening
LOOSENING-CHECK 4fb97990b607: not a loosening
LOOSENING-CHECK 0a7b2b02f908: not a loosening
LOOSENING-CHECK e5af00d4d80e: not a loosening
LOOSENING-CHECK fd9ed2a2f79f: not a loosening
LOOSENING-CHECK d904e994e208: not a loosening
LOOSENING-CHECK 480ad2bbf9f6: not a loosening
VERDICT: NOT CONVERGED
