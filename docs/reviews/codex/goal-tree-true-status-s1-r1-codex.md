<!-- codex-review: model=gpt-6.1-terra -->

## Checked

Reviewed head `c802912b5547b30808edaea9aabe23befadcd325` in a temporary archive copy.

1. **Writer:** Direct `ledger_add`, `ledger_set_done_when`, and parser probes showed that malformed and duplicate CLI declarations are refused and a missing ID returns false. An in-process `ledger_add` call without `done_when` still writes an undeclared entry, as the plan permits. The synthetic old-entry cases passed.
2. **Evaluator:** A direct `eval_done_when` probe with both Git and GitHub unavailable returned `unread`. The defined grammar covers PR and backlog references; the evaluator self-test cases passed.
3. **Output:** `goal-tree.py --snapshot --print --page --out …` succeeded in the temporary repository with a synthetic GitHub response. Extracting its three inline scripts and running `node --check` passed. A synthetic Running-now rendering exposed the missing verdict described below.
4. **Replay:** Removing the met verdict made replay row 1 fail. The replay adjacent-negative mutation also failed its named row. The replay uses constructed ledger and source data.
5. **Mutations and checks:** Applied all seven T2 evaluator mutations, plus T3, T5 and session-state mutations. Five T2 mutations reached their named failing cases; two aborted before those cases, as described below. `goal-tree.py --self-test` passed 900/900; `session-state.py --self-test` passed 196/196. `check-sweep-growth.py --base origin/master`, `check-plan-code.py --anchors .`, and `check-fixture-variation.py` passed.

`check-selftest-counts.py --jobs 4` completed with NOT CHECKED results for missing `node_modules` and a timed-out `batch-ci.py` suite; it also reported red results for `check-main-drivable.py` and `check-publishability.py`. A standalone retry of `batch-ci.py --self-test` did not finish before I stopped it at the local time bound, so its result remains unverified.

## Findings

- **MEDIUM — Running now can show a ledger ID without its verdict.** [scripts/goal-tree.py:3834](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/goal-tree-true-status-s1/scripts/goal-tree.py:3834) builds a stray checkout row from its declared IDs without carrying their done-when sentences. A synthetic active checkout declared by `ow`, whose entry is otherwise absent from Running now, rendered `declared by ow … its ledger entry ow …` with neither `DONE?` nor `NOT VERIFIED`. This leaves that ledger status claim without the annotation required by the review scope.

- **MEDIUM — Two evaluator mutations cannot be attributed to their named tests.** [scripts/mutations/goal-tree.json:10688](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/goal-tree-true-status-s1/scripts/mutations/goal-tree.json:10688) and [scripts/mutations/goal-tree.json:10714](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/goal-tree-true-status-s1/scripts/mutations/goal-tree.json:10714) change verdict mappings so that the evaluator’s verdict buckets lack a key. Applying either mutation in the archive copy produced `suite body ended early: KeyError` before its named T2 case ran. The mutation harness requires the named case to go red, so these entries do not establish the promised coverage.

## Loosening answers
LOOSENING-CHECK 7fc188f468fd: not a loosening
LOOSENING-CHECK b75fd4c857f7: not a loosening
LOOSENING-CHECK 0a1b3601e0e5: not a loosening
LOOSENING-CHECK 98f47503abc8: not a loosening
LOOSENING-CHECK b36b07db4e56: not a loosening
LOOSENING-CHECK 121eb052761b: not a loosening
LOOSENING-CHECK 4f9036196a5f: not a loosening
LOOSENING-CHECK dfebe5694d52: not a loosening

VERDICT: NOT CONVERGED
