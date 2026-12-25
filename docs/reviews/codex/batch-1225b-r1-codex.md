<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — BLOCKER — [check-rm-backup.py, `in_scratch`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/tooling-batch-1225b/scripts/check-rm-backup.py:848) — claim E.** The legacy-layout test accepts *any* project directory under the hook’s temporary root if the next two components are the current session ID and `scratchpad`. It does not establish that the project directory belongs to the current session. In a temporary directory, I gave `plan()` command text naming existing files in both `actual-project/<session>/scratchpad` and `other-project/<session>/scratchpad`, using a valid session ID. Both returned an empty backup plan. Thus a file in the second directory can be deleted without protection even when the first is the session’s actual scratch folder. No delete was run. Fix by deriving and validating the session’s exact legacy scratch root from trusted session information; if that root cannot be established, do not exempt it.

**CX-2 — MAJOR — [check-shipping-sets.py, pinned edge set](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/tooling-batch-1225b/scripts/check-shipping-sets.py:3705) — claims B and D.** The joined tree pins 483 edges and hash `6e77eff7b7188864`, but the edge reader over the tracked Python files returned **485** and `57abc78048316dc7`. The two additional edges are `check-selftest-counts.py -> start-full-sweep.py` and `start-full-sweep.py -> fixture_git.py`, introduced by the nightly-dispatch part after the split-runner part established its pin. The shipping-set self-test therefore fails on the joined tree. Re-measure and update the count, hash, and edge history for the combined graph.

## Held

- **A:** No general conclusion; the parent-by-parent comparison was not completed.
- **B:** The manifest mutation counts matched `EXPECTED_MUTATIONS` in the local count comparison. The edge pin did not hold; see CX-2.
- **C:** The replacement runner contains cases for crashed and clean leaders leaving descendants, permission errors, and already-reaped leaders. This inspection alone does not establish that every `ci-capacity.py` case runs in a part or that every red case reaches the parent.
- **D:** The joined dependency graph includes the two cross-part additions in CX-2.
- **E:** The exact legacy project root is not established; see CX-1.
- **F:** No general conclusion; the instruction cross-check was not completed.

## Not checked

- **A:** I did not complete the required comparison of the merged files against both parents for `.github/workflows/ci.yml`, `scripts/ci-capacity.py`, `scripts/brief-compose.py`, `scripts/check-plan-code.py`, `scripts/check-selftest-counts.py`, `scripts/check-shipping-sets.py`, `scripts/check-merge-ready.py`, `scripts/sweep-costs.json`, `scripts/sweep-growth.jsonl`, the manifests under `scripts/mutations/`, or `docs/marketplace/*.json`.
- **B:** I did not finish the self-test docstring counts, the separate pins in `check-plan-code.py`, or verification of every sweep-cost entry. I stopped the broad self-test-count run before it completed.
- **C:** I did not run or enumerate the complete split suite.
- **D:** I did not exhaustively trace all imports, return shapes, event names, paths, environment variables, and CI steps.
- **E:** I did not exhaustively test symlinks, `..`, other sessions, sibling prefixes, or unresolved variables.
- **F:** I did not finish comparing all edited instructions with one another and their named scripts.

## Loosening answers
LOOSENING-CHECK 5116ece1dff0: not a loosening
LOOSENING-CHECK 6363c1e719ff: not a loosening
LOOSENING-CHECK de5af615efcd: not a loosening
LOOSENING-CHECK 16b94d45396a: finding: the new numbered scratch path can be exempt where master refused or backed it up
LOOSENING-CHECK 8c6a53ca575f: finding: a literal mktemp template in the new numbered scratch path can be exempt where master treated it as unknown
LOOSENING-CHECK ad149546ec01: finding: a plain find in the new numbered scratch path can pass where master refused it
LOOSENING-CHECK b46847a18f5a: finding: a plain find in the new numbered scratch path can pass where master refused it
LOOSENING-CHECK 356030be08ec: finding: a plain find in the new numbered scratch path can pass where master refused it
LOOSENING-CHECK 46b25a215b7f: finding: a plain find in the new numbered scratch path can pass where master refused it
LOOSENING-CHECK 775ea60e354d: finding: a plain find in the new numbered scratch path can pass where master refused it
LOOSENING-CHECK b0e5abc75c9a: finding: a plain find in the new numbered scratch path can pass where master refused it
LOOSENING-CHECK fbe4485ad529: finding: a plain find in the new numbered scratch path can pass where master refused it
LOOSENING-CHECK 997444eb5e3e: not a loosening
LOOSENING-CHECK cdbe096dd63f: finding: the reader accepts a workflow_dispatch max-parallel expression that master refused
LOOSENING-CHECK 8aff44e8da09: finding: the reader accepts a workflow_dispatch max-parallel expression that master refused
LOOSENING-CHECK e505ac682d2c: finding: the reader accepts a workflow_dispatch max-parallel expression that master refused
LOOSENING-CHECK dc6ddb21252e: not a loosening
LOOSENING-CHECK 5df73c162d23: not a loosening
LOOSENING-CHECK 7b27c74df403: not a loosening
LOOSENING-CHECK 592f9b841230: not a loosening
LOOSENING-CHECK a224489da769: not a loosening
LOOSENING-CHECK 164f04d19d4e: not a loosening
LOOSENING-CHECK 8425e4289f15: not a loosening
LOOSENING-CHECK e056f506200d: not a loosening
LOOSENING-CHECK cad08e654ccb: not a loosening
LOOSENING-CHECK 54543be67923: finding: the ci-capacity self-test no longer directly tests cleanup of a crashed leader's sleeping grandchild
LOOSENING-CHECK 57fed6a5bc4b: finding: the ci-capacity self-test no longer directly tests cleanup of a crashed leader's sleeping grandchild
LOOSENING-CHECK 4fa18f2dbaba: finding: the ci-capacity self-test no longer directly tests cleanup of a crashed leader's sleeping grandchild
LOOSENING-CHECK f8558af162d1: finding: the ci-capacity self-test no longer directly tests cleanup of a crashed leader's sleeping grandchild
LOOSENING-CHECK ebb7ac27d11d: finding: the ci-capacity self-test no longer directly tests cleanup of a crashed leader's sleeping grandchild
LOOSENING-CHECK 24a3f1908601: finding: the ci-capacity self-test no longer directly tests cleanup of a crashed leader's sleeping grandchild
LOOSENING-CHECK 810ec1aa1ab2: finding: the ci-capacity self-test no longer directly tests cleanup of a crashed leader's sleeping grandchild
LOOSENING-CHECK c74ae5366472: finding: the ci-capacity self-test no longer directly tests cleanup of a crashed leader's sleeping grandchild
LOOSENING-CHECK aeee4917625c: finding: the ci-capacity self-test no longer directly tests cleanup of a crashed leader's sleeping grandchild
LOOSENING-CHECK 230fe8bbfd19: finding: the ci-capacity self-test no longer directly tests cleanup of a crashed leader's sleeping grandchild
LOOSENING-CHECK 80e6342e82c1: finding: the ci-capacity self-test no longer directly tests cleanup of a crashed leader's sleeping grandchild
LOOSENING-CHECK 85373b9d1d01: finding: the ci-capacity self-test no longer directly tests cleanup of a crashed leader's sleeping grandchild
LOOSENING-CHECK f3c7b33135f9: finding: the ci-capacity self-test no longer directly tests a process group already gone
LOOSENING-CHECK 4f68235b0b36: finding: the ci-capacity self-test no longer directly tests a process group already gone
LOOSENING-CHECK 144700c267b3: finding: the ci-capacity self-test no longer directly tests a process group already gone
LOOSENING-CHECK 591c59ccd880: finding: the ci-capacity self-test no longer directly tests a process group already gone
LOOSENING-CHECK d6125fd1c3c0: finding: the ci-capacity self-test no longer directly tests a process group already gone
LOOSENING-CHECK c514030f7773: finding: the ci-capacity self-test no longer directly tests cleanup of a crashed leader's sleeping grandchild or a process group already gone
LOOSENING-CHECK 50a8487aee10: finding: the ci-capacity self-test no longer directly tests cleanup of a crashed leader's sleeping grandchild or a process group already gone
LOOSENING-CHECK ba4d5b316b76: finding: the ci-capacity self-test no longer directly tests cleanup of a crashed leader's sleeping grandchild or a process group already gone
LOOSENING-CHECK fc3970b5484d: finding: the ci-capacity self-test no longer directly tests cleanup when a leader was already reaped
LOOSENING-CHECK 185d542d8ca4: finding: the ci-capacity self-test no longer directly tests cleanup when a leader was already reaped
LOOSENING-CHECK bae3036a3233: finding: the ci-capacity self-test no longer directly tests cleanup when a leader was already reaped
LOOSENING-CHECK cf62be72a2e3: finding: the ci-capacity self-test no longer directly tests cleanup when signalling raises PermissionError
LOOSENING-CHECK ae34913015b6: finding: the ci-capacity self-test no longer directly tests cleanup when signalling raises PermissionError
LOOSENING-CHECK 3da01f59a89b: finding: the ci-capacity self-test no longer directly tests cleanup when signalling raises PermissionError
LOOSENING-CHECK b072a96653ef: finding: the ci-capacity self-test no longer directly tests cleanup when signalling raises PermissionError
LOOSENING-CHECK 5accedc007a1: finding: the ci-capacity self-test no longer directly tests cleanup when signalling raises PermissionError
LOOSENING-CHECK b0e3a92ede7c: finding: the ci-capacity self-test no longer directly tests cleanup when signalling raises PermissionError
LOOSENING-CHECK 256915843077: finding: the ci-capacity self-test no longer directly tests cleanup when signalling raises PermissionError
LOOSENING-CHECK cb6194b25dde: finding: the light-run case no longer checks a scheduled CI run
LOOSENING-CHECK d18811e2ebab: finding: the overlap case no longer rejects an added real-time delay that its model clock does not advance
LOOSENING-CHECK a97b94f9424c: finding: the overlap case no longer rejects an added real-time delay that its model clock does not advance
LOOSENING-CHECK b6a5e5fa6b70: finding: the overlap case no longer rejects an added real-time delay that its model clock does not advance
LOOSENING-CHECK d753ec8a11de: finding: the overlap case no longer rejects an added real-time delay that its model clock does not advance
LOOSENING-CHECK fe9b138f8790: finding: the overlap case no longer rejects an added real-time delay that its model clock does not advance
LOOSENING-CHECK 1b477853972b: finding: the overlap case no longer rejects an added real-time delay that its model clock does not advance
LOOSENING-CHECK 0a0b5f014d42: finding: the escaped-descendant case no longer rejects an added real-time delay outside the recorded waits
LOOSENING-CHECK 54328c8c1ec5: not a loosening
LOOSENING-CHECK b6e291fe7751: finding: audit logs containing a list event are accepted where master refused them
LOOSENING-CHECK 72a405281c55: not a loosening
LOOSENING-CHECK 615c8a38d051: not a loosening
LOOSENING-CHECK 0d84a8d9ea5c: finding: the workflow-shape reader accepts the workflow_dispatch seed condition that master refused
VERDICT: NOT CONVERGED
