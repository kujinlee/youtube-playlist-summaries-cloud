<!-- codex-review: model=gpt-6.1-terra -->

**HIGH — Interrupted shard cleanup deletes the claims the sweep needs.** [scripts/explainer-serve.py:1950](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-863-serve-teardown/scripts/explainer-serve.py:1950) removes the entire claims directory in `finally`, even if `end_server` raises before ending a server. The orchestrator then has nothing to sweep. A controlled probe started its own `sleep` process, wrote its claim through `suite_servers`, and injected `KeyboardInterrupt` into `end_server`:

```text
claims after interrupted cleanup: [] sweep: [] child alive: True
```

The probe killed and waited for its child afterward. Separately, [line 5904](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-863-serve-teardown/scripts/explainer-serve.py:5904) calls `end_shards` before entering the sweep’s `try`; an exception there skips the sweep entirely.

**HIGH — An interruption during the fallback reap leaves an unclaimed child alive.** [scripts/explainer-serve.py:1879](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-863-serve-teardown/scripts/explainer-serve.py:1879) calls `reap_child` in `finally`, but that function can itself be interrupted. A controlled `python3` probe started its own child that ignored SIGTERM, forced `process_stamp` to return empty, and injected `KeyboardInterrupt` during the reap’s sleep:

```text
interrupt during reap: child alive = True claim exists = False
```

The probe killed and waited for its child afterward. There is also an uncovered interval between `os.fork()` and entry to `claim_child` at [line 3568](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-863-serve-teardown/scripts/explainer-serve.py:3568); an exception delivered there reaches neither the claim nor its `finally`.

**MEDIUM — The re-anchored row 235 does not reach its named assertion.** [scripts/mutations/explainer-serve.json](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-863-serve-teardown/scripts/mutations/explainer-serve.json) writes an empty stamp under the mutant. `read_claim` raises on that malformed claim before the named case can check its expected refusal, reap, and lack of listener. The isolated mutant run exited 1 with:

```text
[FAIL] #863 P6 I2 a claimed start whose ps cannot stamp its child fails rc 1: reaped, untracked, not listening: got RuntimeError: 'backlog #863: the claim ...' want no exception
self-test: 494/496 passed
```

The mutant is detected, but this result does not establish the behavior claimed by the case name.

Commands and results:

- `python3 scripts/explainer-serve.py --self-test`: exit 0, `496/496 passed`.
- Applied zero-indexed mutation rows 235, 243, 250, 251, and 252 individually to archived copies outside the worktree and ran each copy’s `--self-test`. All exited 1. Rows 243, 250, and 252 failed their named assertions; row 251’s named case timed out waiting for the live process the mutant failed to end. Row 235’s limitation is described above.
- Traced `claim_env`, thread-local claim assignment, `end_shards`, `sweep_claims`, `observe`, and the wait paths. Claims passed through `claim_env` use the calling start’s path; a mismatched stamp is observed as gone. B7’s unreaped-child premise is not universal: `after_fork` can reap a failed claimed start before the registry is checked, and the in-process test at line 8932 reaps a tracked child before the final registry check. The observation-to-signal race remains explicitly bounded by B7.
- Compared the flagged lines with the merge base and checked their replacement assertions. `git status --short` produced no output.

## Loosening answers
LOOSENING-CHECK 6d0eae42ae48: not a loosening
LOOSENING-CHECK 4f14a5ac3450: not a loosening
VERDICT: NOT CONVERGED
