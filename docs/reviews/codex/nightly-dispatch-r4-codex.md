<!-- codex-review: model=gpt-6.1-terra -->

Reviewed head: 92336ae66b6247ce456ab33c0fc5c76043acf64a

**R4-CX-L1 — Low — mismatched GET record can skip a re-run.** [scripts/sweep-gate.py:318](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/nightly-dispatch/scripts/sweep-gate.py:318). For re-run ID `100`, attempt `2`, suppose the window omits it and the GET returns a valid record for ID `101`. The response passes `fetch_run` validation, but `decide` cannot find ID `100` and falls back to the current clock. I reproduced a run created for sweep night December 17 being skipped on December 22, a non-sweep night. Reversing the parities can assign a re-run to a current sweep night and permit an extra sweep. A record with the requested ID but a different event or branch is also accepted as the source of its timestamp. Validate identity and expected event/branch before using the record. **fix_induced: Yes.**

**R4-CX-L2 — Low — missing or empty attempt silently uses the clock.** [scripts/sweep-gate.py:348](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/nightly-dispatch/scripts/sweep-gate.py:348). For the same old re-run, an empty or missing `GITHUB_RUN_ATTEMPT` makes no GET; the December 17 sweep-night run is skipped on December 22. Values `0` and `x` instead trigger the GET and use the original night. These malformed or absent values are outside the normal GitHub-provided environment, but they do not follow the stated failed-read policy. **fix_induced: Yes.**

With a matching GET record and attempt `2`, L1’s normal case is closed: the December 17 re-run runs even when the December 22 clock would skip it. Invalid ISO timestamps and timestamps without a zone both cause RUN. A hanging `gh` call is bounded by the 30-second subprocess timeout and causes RUN. A non-master ref stands down before the GET; a non-nightly event bypasses the gate decision.

The 78-hour threshold matches the documented **estimates**: the stated worst backstop-only gap is 73 hours, and the dispatch-to-backstop transition is approximately 75.05 hours. It is not a hard bound on sweep completion; the documented duration ceilings exceed the estimates. The corrected comment accurately says a dead dispatch alone need not produce STALE.

Validation: sweep-gate self-test passed 77/77; session-state passed 188/188; the anchor check passed for 119 manifests and 9,421 entries. The shipping-set self-test was still running when this review ended, so its result is unverified. No manifests were mutated, and no GitHub action was taken.

## Loosening answers
LOOSENING-CHECK 270a30153afe: finding: accepts the new gate-output max-parallel shape that master refused
LOOSENING-CHECK cdbe096dd63f: finding: accepts the new gate-output max-parallel shape that master refused
LOOSENING-CHECK 8aff44e8da09: finding: accepts the new gate-output max-parallel shape that master refused
LOOSENING-CHECK e505ac682d2c: finding: accepts the new gate-output max-parallel shape that master refused
LOOSENING-CHECK d8715c9af54e: finding: a 50-hour-old green marker is fresh where master reported STALE
LOOSENING-CHECK 632a9e8e0c22: finding: a 50-hour-old green marker is fresh where master reported STALE
LOOSENING-CHECK fb91cf72129e: finding: a 50-hour-old green marker is fresh where master reported STALE
LOOSENING-CHECK 72a405281c55: not a loosening
LOOSENING-CHECK 615c8a38d051: not a loosening
LOOSENING-CHECK 8a66b4f2187c: finding: accepts the new two-event timeout shape that master refused
LOOSENING-CHECK 2e8e8b95223f: finding: accepts the new two-event timeout shape that master refused
LOOSENING-CHECK 0d84a8d9ea5c: finding: accepts the new two-event SEEDS branch that master refused
VERDICT: CONVERGED
