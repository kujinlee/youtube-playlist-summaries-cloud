<!-- codex-review: model=gpt-6.1-terra -->

REVIEW GAP: claude — alternation (round 2 runs one half, `docs/review-method.md` → *Round topology*).

**Finding — Medium — [docs/review-method.md:1016](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/half-name-owner/docs/review-method.md:1016):** The command example still states “fix and re-run” for every rc 2. That conflicts with [docs/plugins.md:127](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/half-name-owner/docs/plugins.md:127) and the new message when a verdict cannot be written after a review was filed or captured. A reader following this copy can attempt another paid review even though one exists. The fallback paragraph in plugins.md also restates the rc 1/2/3 fallback rule at line 120, despite pointing to the rc line.

| rc | Meaning and action |
|---|---|
| 0 | Review written and filed. |
| 1 | No acceptable review; fall back. |
| 2 | Invocation or local write failure; do not fall back. Fix and re-run, **unless** the message says a review exists: keep it and record its verdict. |
| 3 | Review captured but not filed; do not fall back. File the capture or explicitly allow overwrite on a re-run. |

The direct rc 2 returns and `emit(2)` refusal are pre-dispatch. An unwritable verdict is the only rc 2 path that can follow dispatch; the new message identifies an existing review only when the underlying result is rc 0 or rc 3. The message function is called only on verdict-write failure.

The archived-copy slicing experiment failed the named newline case on both assertions: `[False, True]` versus `[True, False]`. The empty-hook change does not silently pass: indexing the empty list raises inside `check`, which records a failure and lets the suite continue. The new mutation targets the rc 0 branch and names the matching self-test case.

Requested self-tests passed: `codex-review.py` 240/240, `check-stalled-work.py` 254/254, and `check-review-rounds.py` 92/92.

**NOT RUN:** Mutation manifests, by design; CI runs them.

## Loosening answers
LOOSENING-CHECK 2c8644258118: not a loosening
LOOSENING-CHECK ab6f12ece353: not a loosening
LOOSENING-CHECK a7067786acfa: not a loosening
LOOSENING-CHECK 97ed96c9c11f: not a loosening
LOOSENING-CHECK 0d69fdb84fca: not a loosening
LOOSENING-CHECK 02309e82dc62: not a loosening
LOOSENING-CHECK 098e2385a197: not a loosening
LOOSENING-CHECK 57fd6c512e38: not a loosening
LOOSENING-CHECK 498bbada80ff: not a loosening
VERDICT: NOT CONVERGED
