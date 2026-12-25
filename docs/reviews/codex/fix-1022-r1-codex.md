<!-- codex-review: model=gpt-6.1-terra -->

## Findings

**CX-1 — MAJOR — [scripts/ci-capacity.py:2228](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1022-capacity-word/scripts/ci-capacity.py:2228)**

A symlink lets a write reach a runnable hook while the classifier treats the target as data. Assume `/tmp/ci-review-link` is a symlink to a repository’s `.git/hooks` directory and its `pre-commit` file is executable. The exact input is:

```bash
cat > /tmp/ci-review-link/pre-commit <<'EOF'
git push
EOF
```

- **Master:** `classify(..., resolve=False)` returns an `unread` start with `counts=True`.
- **Branch:** returns `[]`.
- **Observed Bash word expansion:** `[/tmp/ci-review-link/pre-commit]`. Bash follows the symlink when opening the redirection, so the command replaces the executable hook’s contents.
- **Proposed fix:** Resolve existing path components, including symlinks, before deciding that a target is non-runnable; fail closed when the destination cannot be resolved reliably. Apply the same check to every possible working directory.

## Held

The branch’s self-test passed: **1024/1024**. The ordinary data example `git commit -m 'push'` returned `[]` on the branch and a counting `unread` start on master.

The mutation anchors check passed. The ten added mutation entries name existing cases whose assertions cover the corresponding changes. The growth file has exactly one added row in this branch.

VERDICT: NOT CONVERGED
