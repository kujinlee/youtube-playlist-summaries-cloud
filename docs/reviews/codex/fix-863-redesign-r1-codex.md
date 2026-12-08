<!-- codex-review: model=gpt-6.1-terra -->

**HIGH — A killed shard leaves its servers running.** [scripts/explainer-serve.py:5902](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-863-serve-teardown/scripts/explainer-serve.py:5902) kills a shard after the grace period, but the parent no longer has the ledger needed to find that shard’s servers. A missing summary makes the suite incomplete, but does not clean up the servers. A controlled reproduction called `end_shards` on a shard that ignored SIGINT and had started a separate session leader:

```text
shard returncode: -9 its session leader still alive: 51246
```

The reproduction terminated its own session leader afterward.

**HIGH — A signal can reach a reused process group.** [scripts/explainer-serve.py:1790](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-863-serve-teardown/scripts/explainer-serve.py:1790) observes the PID and then separately calls `killpg`. The server can exit and its numeric PID and group ID can be reused between those operations. A mocked interleaving of `end_group` produced:

```text
observe: server alive
killpg: group id reused by another process
```

This demonstrates the unprotected interval; it is not a reproduction of an actual PID reuse event.

**HIGH — An interruption after fork can leave an unclaimed child.** [scripts/explainer-serve.py:3529](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-863-serve-teardown/scripts/explainer-serve.py:3529) forks before stamping and writing the claim. A `KeyboardInterrupt` during `process_stamp` bypasses both `reap_child` and the claim, so `suite_servers` has no identity to clean up. A mocked fork and interrupted stamp produced:

```text
interrupted after fork; reap_child calls: []
```

Commands and results:

- `python3 scripts/explainer-serve.py --self-test`: exit 0, `493/493 passed`.
- Three mutation rows applied in copies under `/tmp` and run with `--self-test`: each exited 1 and failed its named expected case. The runs reported `491/493`, `489/493`, and `490/493` passed respectively; each also had additional failing cases.
- Compared removed or renamed mutation rows against current source: 18 names changed or disappeared; one old edit anchor remained, corresponding to a renamed and re-anchored row. This anchor check does not establish that every retired subject is absent.
- `pgrep -f explainer-serve | wc -l`: 80 before the self-test, 103 immediately after it while other activity was running, and 76 after the mutation runs. Concurrent activity prevents attributing the differences to this review.
- `git diff --quiet`: exit 0. Final `git status --short` showed two untracked Claude review artifacts created concurrently by another process. I did not create or modify them, so the requested clean status was not achieved.

## Loosening answers
LOOSENING-CHECK 6d0eae42ae48: not a loosening
LOOSENING-CHECK 4f14a5ac3450: not a loosening
VERDICT: NOT CONVERGED
