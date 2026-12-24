<!-- codex-review: model=gpt-6.1-terra -->

**CX2-1 — MAJOR — [scripts/pre-ci-gates.py, `plan`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-1024-pre-ci-gates/scripts/pre-ci-gates.py:315)**

- **Input:** In a `verify` half, immediately after the existing `The Python pin took effect` step, add a second step with that same name and `run: python3 scripts/check-fixture-variation.py`.
- **What happens:** The plan succeeds but contains only the first step under that name. The second command is silently absent, rather than run or listed as NOT RUN. `plan` deduplicates by setup-step name without checking that the repeated command is the setup command.
- **What should happen:** Account for the second step, or refuse the plan because the repeated setup name has a different command.
- **Round 1 fix caused it:** No; the name-only deduplication predates that fix.
- **Evidence run:** A scratch Python probe passed the modified workflow text to `plan`; it returned `error None` and one matching step, running only `check-python-pin.py`. The probe did not execute either workflow command.

## Held

- The built-in self-test ran under the scratch directory and passed **102/102**.
- The counts step’s parsed limit is **900 seconds**, inherited from its CI `timeout-minutes: 15`; narrowing preserves that limit. I did not establish by timing whether every possible narrowed selection completes within it.
- A scratch binary-file probe changed an already modified tracked file twice; the two status-plus-diff snapshots differed, so that probe did not demonstrate a missed worktree change.
- The repository remained unchanged.

## Not checked

- I did not complete the requested mutation-by-mutation red/green check against every round 1 finding and manifest case.
- I did not exhaustively test the `gh` exceptions, credentials, process cleanup and PID reuse, workflow-level settings, repeated replayed names, trailing step text, all NOT RUN reasons, or every docstring claim. The passing self-test does not establish those claims.
- I did not run the real selected CI steps or a network-reaching command.

## Loosening answers
LOOSENING-CHECK 1ddb13f4e4ed: not a loosening
LOOSENING-CHECK 63da75cab92d: not a loosening
LOOSENING-CHECK 31bce943df48: not a loosening
LOOSENING-CHECK d0abc6df6056: not a loosening
LOOSENING-CHECK e8b12fd1a06a: finding: an empty verify needs list counts zero verify runners where master counted one
LOOSENING-CHECK b2da10704274: not a loosening
LOOSENING-CHECK f0f3cb5ac552: finding: an empty verify needs list counts zero verify runners where master counted one
VERDICT: NOT CONVERGED
