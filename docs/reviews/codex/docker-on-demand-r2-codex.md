<!-- codex-review: model=gpt-6.1-terra -->

## Findings

**R2-1 — HIGH — Unverified ownership can stop a hand-started stack**  
[scripts/with-db.py:203](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/docker-on-demand/scripts/with-db.py:203), [line 226](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/docker-on-demand/scripts/with-db.py:226). **Caused by the round-1 fold: yes.**

If `supabase start` succeeds but the subsequent Docker inspection fails transiently, the marker retains a null identity. While the wrapped command runs, manually stop that stack and start a new one. On release, the wrapper sees a running database and accepts the marker because its PID matches its own, stopping the new hand-started stack. This also contradicts the log saying an unreadable instance will not be stopped automatically.

**Proposed fix:** Never authorize a stop solely from the marker PID after startup has returned. Require a verified instance identity, and handle interrupted startup with a separate ownership protocol that cannot claim a replacement instance.

**R2-2 — HIGH — Time-zone differences can prune a live user**  
[scripts/with-db.py:128](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/docker-on-demand/scripts/with-db.py:128), [line 146](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/docker-on-demand/scripts/with-db.py:146). **Caused by the round-1 fold: yes.**

Start wrapper A with `TZ=UTC` and wrapper B with `TZ=America/Los_Angeles`. When B releases, its `ps` formats A’s same process start time in B’s time zone; the strings differ, so B prunes A’s live PID and can stop the stack under A. I confirmed the two `TZ` values produce different `ps -o lstart=` strings for the same live PID. Locale can create the same class of mismatch.

**Proposed fix:** Use a stable process birth identifier, or force a fixed locale and time zone for every `ps` invocation and test concurrent wrappers with different environments.

**R2-3 — MEDIUM — An interrupted start can permanently lose ownership**  
[scripts/with-db.py:198](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/docker-on-demand/scripts/with-db.py:198), [line 226](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/docker-on-demand/scripts/with-db.py:226). **Caused by the round-1 fold: yes.**

If the wrapper dies after its pre-start marker is written and the database starts but before its identity is recorded, a later wrapper sees the stack up. At its release, the null-identity marker belongs to a different PID, so it is deleted and the stack is left running. A second wrapper can produce the same result without SIGKILL if it acquires the lock between the interrupted starter releasing it and that starter reacquiring it for cleanup.

**Proposed fix:** Make startup and recovery preserve a verifiable instance identity across starter death and competing arrivals. Do not discard the only ownership record without an explicit recovery path; add tests for both interleavings.

**R2-4 — MEDIUM — Inspection failure is treated as proof the stack is down**  
[scripts/with-db.py:114](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/docker-on-demand/scripts/with-db.py:114), [line 223](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/docker-on-demand/scripts/with-db.py:223). **Caused by the round-1 fold: yes.**

After a successful owned start, make `docker inspect` time out or fail during release. `stack_identity` returns `None` for both an inspection error and a stopped container; release deletes the marker and leaves the running stack up. Later `--stop-if-idle` cannot recover it. A valid TOML single-quoted `project_id` similarly cannot be parsed by `project_id`, so inspection targets the wrong container name.

**Proposed fix:** Parse TOML as TOML, distinguish “confirmed stopped or absent” from “inspection failed,” and retain the ownership marker on an indeterminate result for a later retry.

**R2-5 — MEDIUM — Forwarding only to the immediate child can orphan its descendants**  
[scripts/with-db.py:243](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/docker-on-demand/scripts/with-db.py:243). **Caused by the round-1 fold: yes.**

Run a command such as `sh -c 'sleep 30 & wait'` through the wrapper and send SIGTERM to the wrapper alone. It forwards SIGTERM only to the shell. The shell can exit while `sleep` remains alive; the wrapper then releases the stack even though a descendant remains. A signal arriving after `Popen` but before the forwarding handlers are installed can likewise exit through cleanup without waiting for the child.

**Proposed fix:** Establish signal handling atomically around child creation, manage a dedicated process group, forward termination to that group, and wait for the intended command tree to finish before release.

The requested self-test passed **18/18**. The mutation slice reported **17/17 killed and attributed to their named cases**; those checks do not cover the failure paths above. No real Docker, Supabase, or npm test command was run.
