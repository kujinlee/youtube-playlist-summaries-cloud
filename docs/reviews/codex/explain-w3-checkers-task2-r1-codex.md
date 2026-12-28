<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX-1 — BLOCKER — [scripts/check-features.py:659](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3c-t2/scripts/check-features.py:659), `main`**

Claims B and D say that a missing goal tree cannot pass the required run. The `--goal-tree` preflight and `goal_tree_kept()` are separate observations. If both files disappear after the preflight but before `goal_tree_kept()`, the latter returns false and the required run skips both goal-name reads.

In a scratch copy, I made both files disappear at that boundary and ran `main` with `--goal-tree`. It returned **0** and printed the “no goal tree is kept” success line. This repository’s current feature tree has no `done:` lines, so the unchanged `done_problems` call does not prevent that pass.

Fix: once `--goal-tree` has been requested, require the goal-tree reads regardless of the later presence test; a failed read must refuse the run. Add a test that removes both files between preflight and the reads.

**CX-2 — MAJOR — [scripts/check-features.py:1581](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3c-t2/scripts/check-features.py:1581), L8**

Claim H says an ordinary edit cannot make L8 red without a checker fault. Its removal pattern, `^done:.*\n`, misses a valid `done:` line at the end of `features.md` when the file has no final newline. The parser accepts that final line, but L8 leaves it in the copy, removes both goal-tree files, and expects exit 0; the checker correctly refuses because the request cannot be checked.

Evidence: the pattern requires a terminating newline, while the feature parser accepts the final field without one. A valid last-node `done:` entry, backed by a matching goal-thread request, is enough to trigger the false failure. Fix the copy operation to remove a final unterminated `done:` line too, and exercise that case.

## Held

- **A:** For stable paths, the implementation takes the specified branches: neither file skips the two name reads and adds the sentence; either present path retains both reads; one missing file is refused. With both present, the old failure and success formatting is preserved.
- **B:** Dangling links count as present; directories and unreadable files reach a read and are refused. An empty threads file is accepted without `done:`, as the situations table specifies; an empty answers file is refused as invalid JSON. A working `docs` symlink resolves normally. The time-of-check gap is CX-1; a file appearing after a plain run decides neither exists can likewise be omitted from that run’s checks.
- **C:** A well-formed `done:` still invokes the threads reader, including when neither goal-tree file exists. The other node checks remain outside the new `kept` guards.
- **D:** At preflight, `--goal-tree` names all paths for which `exists()` is false before reading the feature tree. A dangling link is therefore missing for the flag, while `lexists()` keeps it in the plain-run read path; that difference alone produces a refusal, not a pass. Unknown flags are silently accepted as plain runs. A misspelled flag would weaken that command, although the W3-3 pin expects the exact command.
- **E:** The new step is in `verify-2`, with no step-level condition or `continue-on-error`; the workflow’s pull-request trigger is limited to PRs targeting `master`. Stable deletion or movement of either file makes its command refuse. CX-1 qualifies the guarantee for concurrent removal.
- **F:** The success suffix is only added without a goal tree; the passed-case lines preserve the existing `[FAIL]` format. The tally computes the same success count and return status. I found no output consumer in the inspected paths that treats a new `ok` line as a failure or a summary.
- **G:** The three IDs were added to both the required list and the CI command, and cut L was registered. The changed `fetched_names` fixture now supplies both checker manifests and cached suite outputs. The targets remain subject to the pre-existing limitations of their Task 1 rules.
- **H:** The new cases cover their named stable-path examples. L8 has the false-failure condition in CX-2. Its copied feature and backlog text and live document/ADR lookups are explicit; the other new world cases use temporary documents.
- **I:** The manifest grows from 81 to 94 entries, including one cut-N entry and twelve cut-L entries; the moved anchor retains its former named expectations. The growth row’s 66 seconds is the rounded value of 13 × 5.055 seconds.
- **J:** The implementation follows the plan’s chosen `lexists` rule, shared sentence, early flag preflight, success-line format, and required-target registration. CX-1 is a consequence of the specified separate observations that the plan did not resolve.

## Not checked

- **A–D:** I did not exhaustively execute every filesystem permutation, permission mode, or timing interleaving. The race reproduction used a deterministic function hook in a scratch copy.
- **E:** I did not start a workflow or inspect a PR’s CI duration; consequently I cannot verify the plan’s instruction to derive the W3-2 timeout from that run.
- **F:** I inspected relevant readers but did not run every importing program, hook, or mutation harness.
- **G:** I did not run the full wave-3 target set or independently construct every wrong and right checker variant. Task 1’s existing target rules were not reviewed as a separate change.
- **H–I:** The checker self-test passed **143/143** in the scratch copy. I did not execute each mutation or independently remove each named behavior to establish every case’s sensitivity.
- **J:** I did not verify the spend-log or CI-measured timeout requirements against external records.

## Loosening answers
LOOSENING-CHECK d24c6b4aa1cc: not a loosening
LOOSENING-CHECK 20f1035d4c27: not a loosening
LOOSENING-CHECK 35bace0646a3: not a loosening
LOOSENING-CHECK 863a72fa4326: not a loosening
LOOSENING-CHECK 96de42ed1f4b: not a loosening
LOOSENING-CHECK f147366b062d: finding: a sound tree with neither goal-tree file can pass instead of being refused
LOOSENING-CHECK d1afff47f247: finding: a sound tree with neither goal-tree file can pass without reading the answers file
LOOSENING-CHECK 644986bc2d5a: not a loosening
LOOSENING-CHECK 8e19d84aedca: not a loosening
LOOSENING-CHECK ffb035de8d42: not a loosening
LOOSENING-CHECK b6c18952eba4: not a loosening
LOOSENING-CHECK 67adc62d1d92: not a loosening
LOOSENING-CHECK 4466cfa6e448: not a loosening
LOOSENING-CHECK ab0473a089cf: not a loosening
LOOSENING-CHECK c0c8a2255748: not a loosening
LOOSENING-CHECK d3115f672106: not a loosening

VERDICT: NOT CONVERGED
