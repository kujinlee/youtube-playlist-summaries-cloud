<!-- codex-review: model=gpt-6.1-terra -->

## Findings

1. **HIGH — A stale marker can cause a manually started stack to be stopped.** [scripts/with-db.py:124](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/docker-on-demand/scripts/with-db.py:124)  
   Start a wrapper-owned stack, kill the wrapper, then manually run `supabase stop` followed by `supabase start`. The `STARTED` marker survives, so the next wrapper exit or `--stop-if-idle` stops the manually started stack. Record and verify an identity for the particular stack instance before stopping it; a persistent marker alone cannot establish ownership.

2. **HIGH — Interruption during startup bypasses cleanup.** [scripts/with-db.py:134](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/docker-on-demand/scripts/with-db.py:134)  
   Press Ctrl-C while `supabase start` or Docker polling is running. `ensure_up` is outside the `try/finally`, so the wrapper leaves its PID file and does not stop any stack started during that operation. A kill after Supabase starts but before the marker is written also leaves an unowned stack running. Put registration and startup under cleanup protection, and design startup ownership so interruption cannot leave a successfully started stack untracked.

3. **MEDIUM — PID reuse can keep the stack running indefinitely.** [scripts/with-db.py:73](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/docker-on-demand/scripts/with-db.py:73)  
   Kill a wrapper and let an unrelated process acquire its PID before another wrapper exits. `kill(pid, 0)` treats that process as a live user, so the stale file prevents shutdown. Store and verify a process start identity alongside the PID, or use a lifetime-bound lock for each user.

4. **MEDIUM — Signal-terminated commands do not return their shell exit status.** [scripts/with-db.py:140](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/docker-on-demand/scripts/with-db.py:140)  
   If the child alone receives SIGINT, `subprocess.run` returns `-2`; passing that to `sys.exit` yields status 254, rather than the conventional 130. Map negative return codes to `128 + signal`, or propagate the signal after cleanup.

5. **LOW — The first self-test does not establish that the command ran.** [scripts/with-db.py:212](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/docker-on-demand/scripts/with-db.py:212)  
   The case named “command run” invokes `true` and checks only its return code and stack calls. A wrapper that skips the command and returns zero can satisfy that part of the case. Use a command that writes a sentinel and assert its contents.

The requested self-test passed **7/7**. The requested mutation run reported **6/6 mutations killed and attributed** to their named cases. I inspected Playwright’s `webServer` configuration and found no wrapper-specific incompatibility there. No real Docker, Supabase, or npm test command was run.
