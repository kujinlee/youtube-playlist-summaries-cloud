<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MAJOR — [check-plan-code.py, `pool_digest` and shard setup](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/planning-shards-1071/scripts/check-plan-code.py:2535) — Claim B.** The digest binds the selected mutation entries, but not the cost table or partitioning code. A shard checks the digest before independently loading its costs. In a local run over the same six-entry pool, changing only the costs changed the two-shard partition from `[[0,1,2],[3,4,5]]` to `[[0,1],[2,3,4,5]]`; the digest remained `6-598a980825e71f5c`. If shard 1 used the second table and shard 2 used the first, mutation `2` would be in neither slice, and the pool digest would accept both. The checkout normally pins the jobs to the workflow’s commit, so I have not established that this difference is reachable in an ordinary run. The claimed refusal nevertheless does not exist. Bind the partition inputs, including the cost table and relevant code or commit identity, into the plan and verify them in every shard; alternatively validate the union of recorded slices.

**CX-2 — MAJOR — [sweep-costs.py, `ci_sweep_shape`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/planning-shards-1071/scripts/sweep-costs.py:503) and [ci-capacity.py, `sweep_ceiling`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/planning-shards-1071/scripts/ci-capacity.py:851) — Claim D.** Both readers trust the ceiling declaration without establishing that the plan command uses it. I substituted `--plan-shards 1` for `--plan-shards "$SHARD_CEILING"` in an in-memory copy of the current workflow: `ci_sweep_shape` returned the same 120-shard shape for both. A later workflow change of that form would make `--fit` price 120 shards while the full sweep starts one. The capacity reader has the same missing link and can misstate the maximum. Validate the plan command and its output wiring, or derive the shape from a checked contract that binds the ceiling to the emitted list.

**CX-3 — MINOR — [sweep-costs.py, `fit` docstring](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/planning-shards-1071/scripts/sweep-costs.py:600) — Claim G.** The docstring still says a PR cuts its selection into the same N as the full manifest. The planner now selects a potentially smaller N. Update the bound to describe the independently planned PR count.

## Held

- **A:** Static inspection supports failure on a non-successful matrix result and, for PRs, comparison of record totals with the planned count. The empty selection is planned as one shard. These observations do not establish the full claim.
- **B:** For identical pool, costs, code and shard count, the partition implementation assigns each entry to one shard. CX-1 refutes the stronger digest claim.
- **C:** The plan and sweep conditions match in the workflow; the aggregate uses `always()` and reads both dependencies. The full-sweep seed expression supplies two seeds. No real Actions run was started.
- **D:** The red-alert reader now compares the records’ own total with `PLANNED`; its record format still permits the old 120-shard shape. CX-2 identifies an unbound count in two readers.
- **E:** The planner explicitly bounds nonempty selections by the ceiling and pool size, handles the empty pool separately, and searches upward against the stated 600-second or ceiling-shard target. I did not establish an arithmetic counterexample.
- **F:** No conclusion that all new mutations and cases are effective.
- **G:** The planner and workflow describe the 600-second target; CX-3 identifies stale prose elsewhere.

## Not checked

- **A:** Actual GitHub behavior for malformed or empty matrices, cancellation, skipped matrix children, failed-jobs-only reruns, and a moving PR head requires a real run or authoritative platform evidence. I did not verify those cases.
- **B:** I did not exercise a complete CI run with differing checkouts or cost tables; CX-1 is a local partition counterexample.
- **C:** I did not validate the complete workflow with GitHub Actions, including YAML alias support, expression evaluation, permissions, concurrency, and job limits. Matrix expansion and rerun behavior in particular require a real run.
- **D:** I did not exhaustively execute every reader against N = 1, 17, 60, and 120 or historical run artifacts.
- **E:** I did not exhaustively generate cost tables, missing-row combinations, or measure worst-case planner runtime.
- **F:** I did not run the mutation harness, independently remove each named behavior, or verify all seven exemptions.
- **G:** I did not establish that every historical comment and document is free of the earlier rule.

## Loosening answers
LOOSENING-CHECK cd6648200217: not a loosening
LOOSENING-CHECK 481d0d6c42ca: finding: a dynamic shard list with an unverified relationship to the declared ceiling is accepted where the fixed-list reader refused it
LOOSENING-CHECK a07741e6b959: finding: a dynamic shard list whose actual contents are not validated is accepted where the fixed-list reader refused it
LOOSENING-CHECK be588beceb05: finding: a dynamic shard list whose actual elements are not parsed is accepted where the fixed-list reader refused it
LOOSENING-CHECK 78de793b88d3: finding: a dynamic shard list that may not be 1 through N is accepted where the fixed-list reader refused it
LOOSENING-CHECK 82ddff470088: finding: a dynamic shard list that may be empty or noncontiguous is accepted where the fixed-list reader refused it
LOOSENING-CHECK 3eacd15bca27: not a loosening
LOOSENING-CHECK 81b4bc66df0c: finding: an unverified ceiling is returned as the shard count even when the plan command uses a different count
LOOSENING-CHECK 79eaec35f36e: not a loosening
LOOSENING-CHECK 66bdf7838c35: not a loosening
LOOSENING-CHECK 6b41578892aa: not a loosening
LOOSENING-CHECK 66757dc2c851: not a loosening
LOOSENING-CHECK f6e92d7a6cd4: not a loosening
LOOSENING-CHECK 30944278c7f5: not a loosening

VERDICT: NOT CONVERGED
