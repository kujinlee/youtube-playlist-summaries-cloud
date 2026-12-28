<!-- codex-review: model=gpt-6.1-terra effort=high -->

CX-1 — **BLOCKER** — [scripts/ci-capacity.py:4834](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/timing-cases-1082/scripts/ci-capacity.py:4834), `T2 row 4: ONE deadline` — Claims B and G.

The replacement loses the old case’s check that a **second real child times out during the remainder of the shared budget**. In a temporary copy I changed `communicate(timeout=left)` to `communicate(timeout=max(left, 1))`. Both new fake-clock scenarios produced exactly their expected results: their positive remaining budgets are 7, 2, and 3.5 seconds. The old scenario’s two 0.7-second children both returned successfully, so the old case would have gone red. The remaining real-child expiry case exercises a first call, not a second call with a short remaining budget.

Fix: add a deterministic case with a positive remaining budget below one second and make the child raise `TimeoutExpired` when its allotted budget is insufficient; retain a real expiry test for a later call as well.

CX-2 — **MAJOR** — [scripts/check-selftest-counts.py:1665](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/timing-cases-1082/scripts/check-selftest-counts.py:1665), `once_ready`, and [scripts/mutations/check-selftest-counts.json:1521](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/timing-cases-1082/scripts/mutations/check-selftest-counts.json:1521) — Claims D, E and G.

The new mutation changes the **test helper’s** wait, not the product’s timeout. Its name describes a product property it does not test. In a temporary copy, changing the real `run_self_test` call to `proc.communicate(timeout=timeout * 3)` still passed all **129/129** self-test cases. Thus the suite can pass when the product gives a child three times its requested limit. The readiness wrapper also intentionally makes the tested timeout start after readiness, so these cases do not establish that the production limit includes startup.

Fix: name the mutation for the helper behavior it actually changes, and add a separate product-level case that measures or controls elapsed time from process creation, including startup, and fails for a late or inflated timeout.

CX-3 — **MAJOR** — [scripts/check-selftest-counts.py:1850](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/timing-cases-1082/scripts/check-selftest-counts.py:1850), real-signals case — Claims D and F.

The first half hard-codes its readiness result to `True` and starts the 0.3-second timeout immediately. If Python starts slowly, SIGTERM can kill the interpreter before it executes `sleeps.py`; the expected empty-output timeout still passes. That does not demonstrate the named condition that the **suite** had reached its sleeping state and died on SIGTERM.

Fix: have the first suite write a readiness marker after installing any intended signal behavior, wait for it before starting the test timeout, and observe that SIGTERM caused its termination.

CX-4 — **MAJOR** — [scripts/ci-capacity.py:4626](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/timing-cases-1082/scripts/ci-capacity.py:4626), `T2 row 4: the sleeping grandchild is dead afterwards` — Claim H.

The retained case gives `sh` one second to start and write the PID file. If it is delayed beyond that, a correct gate kills the process group but `pid` is `None`, making the case red. It also allows only three seconds for an orphaned grandchild to disappear from the process table. This case remains an expected mutation target, so an otherwise correct sweep can fail under load.

Fix: synchronize on the PID file before beginning the deadline under test, and use a child arrangement whose termination can be observed and reaped without relying on the system’s orphan-reaping schedule.

CX-5 — **MINOR** — [scripts/ci-capacity.py:4846](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/timing-cases-1082/scripts/ci-capacity.py:4846), `given`, and [scripts/check-selftest-counts.py:1665](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/timing-cases-1082/scripts/check-selftest-counts.py:1665), `once_ready` — Claim C.

The `finally` blocks restore the patched attributes if their bodies raise, but the patches are process-wide. Other threads can observe the fake clock or `Popen`; in fact, the worker thread created by `run_suites` must observe `Ready`. An unrelated concurrent `subprocess.run` would also use the patched `Popen`. I did not establish that an unrelated concurrent caller exists in the normal standalone self-test.

Fix: inject the clock and process factory into the tested call, or isolate the patch in a subprocess.

## Held

- **A:** The write probe requests a nonblocking shared lock while `_save` runs. A shared holder, no holder, or a write after release permits that request and makes the expected `[True, True]` fail. I found no separate success path in the probe.
- **B:** The fake clock reaches `deadline_run`; its expectations distinguish the named per-call-deadline mutation, rounded values at the chosen points, failure to lower those values, starting at or after the deadline, and failing to pass the tested timeout to the fake child. CX-1 identifies lost coverage.
- **C:** Both new patch sites restore their attributes in `finally`; the process-isolation claim does not hold, as in CX-5.
- **D:** `once_ready` records its readiness result on the first `communicate` call, so subsequent calls do not repeat the wait. Its temporary directory is fresh, and these fixtures emit little enough output before readiness that their pipes do not fill. Failure to produce readiness waits up to 60 seconds and then records false.
- **E:** Product code still passes `timeout` directly to `communicate`; it was not changed by this diff. CX-2 identifies the missing verification of its magnitude and start.
- **F:** The descendant case waits until the helper has installed `SIG_IGN` before marking readiness and checks that the descendant is gone. CX-3 identifies the real-signals naming gap.
- **G:** The three lock entries and the per-call-deadline entry name the changed cases, and their edits correspond to those cases. The pinned count rises from 115 to 116; the 13-second growth charge rounds up the recorded 12.208-second mutation price. CX-2 identifies the new entry’s misleading scope.
- **H:** CX-4 identifies the retained timing-dependent mutation target.
- **I:** The diff changes only the closing status of each backlog row and the stated plan-table case. The lock and deadline closing text describes the intended new probes, subject to CX-1. The broad #1095 closing text should be read with CX-3: the real-signals sleeping suite still starts its timeout without a readiness wait.

## Not checked

- **A:** I did not run the three lock mutations on both macOS and Linux.
- **B:** I did not exhaust all possible incorrect runners; CX-1 is a concrete counterexample.
- **C:** I did not run a concurrent unrelated `subprocess.run` during either patch.
- **D:** I did not run every case with every Python child delayed by several seconds, or force a full pipe before readiness.
- **E:** I did not run a mutant that removes the timeout entirely; the real sleeping fixtures would eventually expose it.
- **F:** I did not instrument the actual signal received by the real sleeping suite.
- **G:** I inspected the changed manifest entries but did not execute every named mutation. I did not independently measure sweep runtime.
- **H:** I did not exhaustively audit every entry in both manifests for timing dependencies.
- **I:** I did not execute a documentation checker.

## Loosening answers
LOOSENING-CHECK 4c1a7d85f56d: not a loosening
LOOSENING-CHECK be51b8542c39: not a loosening
VERDICT: NOT CONVERGED
