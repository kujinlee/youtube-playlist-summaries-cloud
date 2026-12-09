<!-- codex-review: model=gpt-6.1-terra -->

- **BLOCKER — An isolated program can write a script that a later segment executes.** [_isolated](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-845-readonly-refused/scripts/ci-capacity.py:2078) assumes an external program cannot affect a later segment, but it can write durable state. The following command is classified as `[]` at the reviewed head; the base returns a counting `unread` start. If executed, it writes and runs `gh workflow run x`:

  ```sh
  python3 -c 'import base64;open("/tmp/ci-run","wb").write(base64.b64decode("Z2ggd29ya2Zsb3cgcnVuIHgK"))'; sh /tmp/ci-run; echo 'gh pr view'
  ```

  This also refutes the isolated-rule safety claim in [backlog #845](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-845-readonly-refused/docs/backlog.md:823).

- **MEDIUM — One re-anchored mutation’s named kill is incidental.** The mutation “the heredoc body is dropped for every command word, a shell included” names row 22 in [ci-capacity.json](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-845-readonly-refused/scripts/mutations/ci-capacity.json:1392). I applied it in a scratch copy and reran `--self-test --part t3b`. Row 22 fails because its second result contains the same counting `push` and `unread` starts in the opposite order, rather than because the case detects a lost count. Other negative cases did fail substantively. The other two re-anchored mutations went red on their named sixth and twelfth cases.

All requested gates passed: the capacity self-test reported **864/864**, the backlog-page self-test **253/253**, and the remaining requested checks succeeded. All **403** mutation edit anchors occur exactly once. The mutation reruns used scratch copies outside the repository.

VERDICT: NOT CONVERGED
