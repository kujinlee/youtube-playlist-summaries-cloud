<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MAJOR — [ci-capacity.py:866](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/planning-shards-1071/scripts/ci-capacity.py:866), `sweep_ceiling` — claim B**

An ordinary inline comment on the `matrix:` line makes the capacity reader refuse a matrix that still contains only the planned shard list. In an in-memory copy of the committed workflow, changing `matrix:` to `matrix: # planned shards` produced `CannotRun: ... does not read the plan job's shard list`. The previous capacity check accepted that edit because the shard line was unchanged. `sweep-costs.py` also refused it.

A later capacity run would therefore stop on a harmless workflow edit. Recognize an inline YAML comment on the matrix key while still checking its contents.

**CX-2 — MAJOR — [ci-capacity.py:852](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/planning-shards-1071/scripts/ci-capacity.py:852) and [sweep-costs.py:455](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/planning-shards-1071/scripts/sweep-costs.py:455), `PLAN_ARG` — claim A**

The literal pins the *next option to `--plan-out`* as well as checking the ceiling argument. I moved the existing `--changed "$RUNNER_TEMP/changed.txt"` option between `--plan-shards "$SHARD_CEILING"` and `--plan-out` in an in-memory copy. Both readers refused it, although the ceiling remains the complete argument to `--plan-shards` and the command has the same options.

Recognize the end of the ceiling argument independently of which valid option follows it. Add a case with an intervening option.

## Held

- **A:** Both readers accepted the committed workflow and refused a `0` suffix on the quoted ceiling in local probes. Their `PLAN_ARG` literals agree; CX-2 is a shared false refusal.
- **B:** Both readers refused a second `os` dimension in the tested matrix. CX-1 gives a harmless edit the new capacity check refuses.
- **C:** The mutation anchor occurs once. Executing the named case’s five inputs against the original and an in-memory mutation gave `[True, True, True, True, True]` and `[False, False, False, False, False]`, respectively, against the case’s all-true expectation. The mutation still removes the matrix refusal its name describes.
- **D:** On a pull request the aggregate uses `always()`, refuses a non-successful sweep and an unusable count, and validates records against the planned total and each shard index. A failed or skipped plan leaves the dependent sweep skipped; a skipped or failed shard cannot satisfy the aggregate’s success check. The record check also rejects a count inconsistent with the records. I found no code path in these checks that makes an unrun selected mutation green.
- **E:** The prose changed in the round 2 fold describes the intended command and matrix constraints; I found no separate prose finding beyond the false refusals above.

## Not checked

- **A:** I did not exhaust shell spellings or option arrangements.
- **B:** I did not exhaust YAML spellings or repeated-key behavior.
- **C:** I executed the named case’s inputs against the mutation, not the full mutation harness.
- **D:** No workflow was started. GitHub’s handling of malformed matrices and failed-jobs-only re-runs was not exercised live; the conclusion above is from the workflow and record-reader code.
- **E:** I did not independently verify historical timing measurements.

## Loosening answers
LOOSENING-CHECK cd6648200217: not a loosening
LOOSENING-CHECK 481d0d6c42ca: finding: the dynamic plan-output matrix is accepted where master required a literal shard list
LOOSENING-CHECK 70e0788a062e: not a loosening
LOOSENING-CHECK f8319fbd5651: not a loosening
LOOSENING-CHECK ef0d5a88abe7: not a loosening
LOOSENING-CHECK a07741e6b959: finding: the dynamic plan-output matrix is accepted where master required a literal shard list
LOOSENING-CHECK be588beceb05: finding: the dynamic plan-output matrix is accepted without parsing a literal list as master did
LOOSENING-CHECK 78de793b88d3: finding: the dynamic plan-output matrix is accepted without a literal 1..N list
LOOSENING-CHECK 82ddff470088: finding: the dynamic plan-output matrix is accepted without a literal 1..N list
LOOSENING-CHECK 3eacd15bca27: not a loosening
LOOSENING-CHECK 81b4bc66df0c: finding: the shard count is returned from the ceiling for a dynamic matrix that master refused
LOOSENING-CHECK 79eaec35f36e: not a loosening
LOOSENING-CHECK 66bdf7838c35: not a loosening
LOOSENING-CHECK 6b41578892aa: not a loosening
LOOSENING-CHECK 66757dc2c851: not a loosening
LOOSENING-CHECK f6e92d7a6cd4: not a loosening
LOOSENING-CHECK 30944278c7f5: not a loosening
VERDICT: NOT CONVERGED
