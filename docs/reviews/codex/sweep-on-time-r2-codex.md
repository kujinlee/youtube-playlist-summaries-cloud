<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MINOR — [scripts/start-full-sweep.py, `due()`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/sweep-on-time-1070/scripts/start-full-sweep.py:55)**  
Claims C and H say an unreadable list cannot answer “nothing to do.” The code returns immediately on the first recent green or unfinished run, before reading later entries. For example, a recent completed-success row followed by a row with a missing `createdAt` returns “none is due”; reversing the rows raises `CannotRun`. This follows from the return inside the loop in the inspected code. Validate the entire relevant response before deciding whether a qualifying run suppresses a start, and add both orderings to the cases.

**CX-2 — MINOR — [scripts/check-plan-code.py, `DATA_PATHS` commentary](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/sweep-on-time-1070/scripts/check-plan-code.py:659)**  
Claim G says the changed prose describes the code. The changed comment says the file-open audit runs with the nightly sweep and fails when measured readers differ. A local search of `ci.yml` and the harness found no such audit invocation; the comment itself identifies that remeasurement as backlog #979. Describe the audit as proposed work, or wire it into the sweep and test it.

**CX-3 — MINOR — [scripts/sweep-costs.py, `ci_sweep_shape()`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/sweep-on-time-1070/scripts/sweep-costs.py:519)**  
For flagged line `0d84a8d9ea5c`, master’s failure path refused a seed assignment under a `workflow_dispatch` condition; this branch accepts it because that is now the full-sweep event. The inspected diff changes the recognized condition from `schedule` to `workflow_dispatch`. This is an intentional accommodation of the new workflow, but it is a loosening under the requested literal comparison. Keep the new condition if that migration is intended, and record the exception.

## Held

- **A:** The inspected conditions make an off-master dispatch run both aggregates red when the sweep is skipped. I did not establish every event, ref, dependency and concurrency interaction.
- **B:** The dispatch selects the longer timeout, two seeds and the full manifest path; the record and alert steps remain wired. I did not establish that every former scheduled behavior still runs. The file-open audit claim is addressed in CX-2.
- **C and H:** CX-1 refutes the unreadable-response claim. I did not find or establish an ordinary GitHub response that the new checks wrongly refuse.
- **D:** The marker producer was changed to master dispatch, and the capacity label now checks master. I did not completely verify all five readers or all historical and manual-run cases.
- **E:** The fallback declares `actions: write` and reports script failure through its job. I did not verify token dispatch behavior or repository-level permissions.
- **F and J:** I inspected the new cases and mutation definitions, but did not run each mutation through its named case.
- **G:** CX-2 identifies inaccurate changed prose. I did not verify every changed statement.
- **I:** The ruling accurately describes the stated CL-1 concurrency exception and CL-4 rerun distinction in the code inspected. I did not fully verify CX-4 and CL-5.

## Not checked

The flagged lines outside the three `sweep-costs.py` lines answered below were not individually adjudicated against master. Their answers are deliberately omitted, so the merge gate remains on HOLD. No network command or workflow dispatch was run, and no repository file was changed.

## Loosening answers
LOOSENING-CHECK 72a405281c55: not a loosening
LOOSENING-CHECK 615c8a38d051: not a loosening
LOOSENING-CHECK 0d84a8d9ea5c: finding: the seed assignment under a workflow_dispatch condition is accepted where master refused that condition
VERDICT: NOT CONVERGED
