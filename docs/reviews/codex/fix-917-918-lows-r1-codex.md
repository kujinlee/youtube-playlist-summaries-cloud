<!-- codex-review: model=gpt-6.1-terra -->

**X1-L1 — LOW · BLOCKER no · Caused by this branch: no**  
[scripts/check-selftest-counts.py:558](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-917-918-lows/scripts/check-selftest-counts.py:558)

A successful group SIGKILL does not necessarily mean every member was signalable on Linux. I injected successful group-signal answers that delivered signals only to the leader, then used a real signal-0 probe against the group. `kill_group` returned `True` while the helper was still alive, so the timeout diagnostic omitted “may still be running.” The suite still fails with exit 2. Revision `45dbe0ff` also omitted the warning for this situation.

Fix: do not infer that every group member died solely from a successful group signal. Use a conservative diagnostic when surviving members cannot be distinguished from zombies.

**X1-L2 — LOW · BLOCKER yes · Caused by this branch: yes**  
[scripts/check-selftest-counts.py:1665](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-917-918-lows/scripts/check-selftest-counts.py:1665)

I inserted a two-second delay before `escapes.py` starts its helper, simulating a slow start. Its one-second timeout killed the suite before it spawned the helper, yet the new case passed and the self-test reported `97/97`. The case therefore gives a false green for the claimed exited-leader, pipe-holding-helper scenario. This case did not exist at `45dbe0ff`.

Fix: use a bounded readiness handshake that proves the helper has started and the leader has exited before testing the timeout; treat failure to establish that state as a failed or NOT RUN case.

**Commands run**

- `git diff --stat …` and `git diff …` — reviewed the two-commit changes and mutation manifests.
- `python3 scripts/check-selftest-counts.py --self-test` — 97/97 passed.
- `python3 scripts/brief-compose.py --self-test` in the scratch copy without `components.json` — 311 passed and 4 NOT RUN, totaling 315.
- Scratch process probes — SIGTERM-ignoring, stopped, and escaped pipe-holding processes returned within the configured bound. The injected partial-signal probe returned `True` with a live helper.
- Scratch composer probes — empty folder, directory named as a page, unreadable page, both seed and page undecodable, and `--reship-seed` refusal produced named refusals; the refused reship wrote no output.
- Scratch mutation runner — all 14 new mutations made their named cases red. The changed existing timeout mutation also made its named case red.
- Delayed-helper self-test — the claimed real-process case passed despite the helper never starting.
- `man 2 kill` — inspected local process-group permission behavior. Linux-specific behavior was assessed by reading and injection; this host is macOS.
- Scratch cleanup and `git status --short` — scratch deleted; working tree clean. One initial cleanup command was rejected, and cleanup succeeded using Python. An initial attempt to restore the scratch file with Git failed because the scratch copy had no `.git`; copying the source file succeeded.

## Loosening answers
LOOSENING-CHECK 69b1456f8b74: not a loosening
LOOSENING-CHECK 2d3b5fd83e12: not a loosening
LOOSENING-CHECK 69f548ea3797: not a loosening
LOOSENING-CHECK 70c62b6bd5ed: not a loosening
LOOSENING-CHECK b221af20679c: not a loosening
LOOSENING-CHECK b4150cf4ea2d: not a loosening
LOOSENING-CHECK 2cc4712ec19a: not a loosening
LOOSENING-CHECK 3f4645ce7df5: not a loosening
LOOSENING-CHECK 6414dce13074: not a loosening
VERDICT: CONVERGED
