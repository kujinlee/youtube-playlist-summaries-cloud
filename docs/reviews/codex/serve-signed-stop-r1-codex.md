<!-- codex-review: model=gpt-6.1-terra -->

**VERDICT: NOT CONVERGED.** The signed protocol addresses the original token disclosure and stop-path signalling risks, but shutdown can fail after accepting a request, self-test cleanup retains PID-reuse hazards, and the self-test exceeded the mutation harness’s control timeout on this host.

- **High — Self-test cleanup can SIGKILL a reused PID.** [scripts/explainer-serve.py:3341](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/serve-signed-stop/scripts/explainer-serve.py:3341) saves a PID, runs `--stop`, then signals that PID if it is alive. The server may have exited and the PID may have been reused before that check. The record-write-failure cleanup has the same problem at [line 7560](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/serve-signed-stop/scripts/explainer-serve.py:7560): `after_fork` has already reaped its child before reporting the PID. These paths no longer select a PID through `lsof`, but neither saved PID remains an unreaped child whose identity is protected against reuse. This is an interleaving finding, not an end-to-end reproduction.

- **High — The mutation control exceeded its deadline.** The isolated `--self-test` passed 427/427 in **133.81 seconds**. The initial control and re-control retain a fixed **120-second** limit at [scripts/check-plan-code.py:114](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/serve-signed-stop/scripts/check-plan-code.py:114); the longer adaptive limit applies to mutants only. This measurement shows a control timeout on this host and establishes a CI risk, not that every CI runner will time out.

- **Medium — An accepted stop can leave the server running.** [scripts/explainer-serve.py:3077](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/serve-signed-stop/scripts/explainer-serve.py:3077) spends the nonce, then writes the acknowledgement before starting the shutdown thread. A disconnected client or other `_send` exception skips thread creation: the server remains up and the request cannot be replayed. A fresh `--stop` can retry. Repeated valid requests whose responses fail can also grow the nonce set without a bound; producing those requests requires the token.

- **Medium — Acknowledged shutdown can leave records behind.** [scripts/explainer-serve.py:1703](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/serve-signed-stop/scripts/explainer-serve.py:1703) suppresses record-removal errors, while [line 3163](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/serve-signed-stop/scripts/explainer-serve.py:3163) proceeds to close and exit. For example, a permission failure can leave one or both records after the socket closes. The stop client eventually returns 1 if it still sees the original identity.

The protocol review found that stop and whoami MACs have distinct purposes and bind nonce, PID, port and root. A valid stop nonce is spent under a lock; a restarted server receives a fresh token. Invalid nonce shapes, missing fields, bad JSON and oversized bodies are rejected; ASCII MACs reach `compare_digest`, including unequal lengths, while malformed types and non-ASCII values are rejected earlier. The nonce store is **not bounded**, as described above. I found no token disclosure in the reviewed response, logging, argv or environment paths; record creation uses a 0600 temporary file before replacement.

`--stop` reaches `os.kill(pid, 0)` through `pid_alive`, but I found no signal-sending call on that path. `reap_child` is called from the failed `start` path. A refused stop can remove stale records if the recorded PID dies during the request; it does not remove a record merely because a live PID refused.

| Stop result | Code path and message |
|---|---|
| 0 | No live recorded PID: reports `not running`, possibly with the port holder. |
| 0 | Verified acknowledgement followed by port release and identity change/removal: reports `stopped pid`. |
| 1 | Verified acknowledgement but port or original identity remains after the wait: reports `FAIL` and the log path. |
| 2 | Invalid `EXPLAINER_SERVE_PORT`, before `stop()` runs. |
| 3 | Request refused or no usable identity for a live recorded PID: reports `NOT STOPPED`; a changed identity gets the restart message. |

The delivery document’s exit-1 description matches the explicit stop return. Its exit-3 description describes a refused listener, though a live recorded PID with no usable token also returns 3 even if the port is free.

| Check | Result |
|---|---|
| Isolated `explainer-serve.py --self-test` | rc 0; 427/427; 133.81 s |
| `check-selftest-counts --only scripts/explainer-serve.py` | rc 0 |
| `check-explainer-delivery.py` | rc 0 |
| `check-shipping-sets --map docs/marketplace/components.json` | rc 0; 0 gaps, run read-only against the worktree because the archive has no Git metadata |
| `git diff --check origin/master..HEAD` | rc 0 |

The executable checks used a fresh archive and private `HOME`, `EXPLAINER_SERVE_ROOT` and `EXPLAINER_SERVE_COPY`; the shipping map was the read-only exception noted above. The owner’s specified ports were not targeted.

**NOT RUN:** full mutation sweep, by design; individual mutation executions were also not repeated, so their named-case bindings are assessed from the manifest and tests rather than independently demonstrated. The shutdown and PID-reuse interleavings above were not reproduced end to end.

## Loosening answers
LOOSENING-CHECK b041700092b4: not a loosening
LOOSENING-CHECK a2d6d142c7fd: not a loosening
LOOSENING-CHECK 0fd8b2ba3e06: not a loosening
LOOSENING-CHECK 4b138df8b8a6: not a loosening
LOOSENING-CHECK cd2e62bb7fab: not a loosening
LOOSENING-CHECK 1fa8feb292f4: not a loosening
LOOSENING-CHECK 915ffa24bdd6: not a loosening
LOOSENING-CHECK 3774473e6b04: not a loosening
LOOSENING-CHECK 9c7432d2b870: not a loosening
LOOSENING-CHECK 9db7b4901d91: not a loosening
LOOSENING-CHECK 4cf9a1ecc900: not a loosening
LOOSENING-CHECK fd159e5e7770: not a loosening
LOOSENING-CHECK 155dc6472a84: not a loosening
LOOSENING-CHECK e9fbec684d09: not a loosening
LOOSENING-CHECK 2b5cfc3f4f5b: not a loosening
LOOSENING-CHECK cdb7ea565fa5: not a loosening
LOOSENING-CHECK b74c014636cf: not a loosening
LOOSENING-CHECK b52a6a2b70b9: not a loosening
LOOSENING-CHECK 7f3e1be79549: not a loosening
LOOSENING-CHECK 2f09b59ba232: not a loosening
LOOSENING-CHECK 836cf22d7f3a: not a loosening
VERDICT: NOT CONVERGED
