<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — Major — [check-selftest-counts.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/timing-cases-1082/scripts/check-selftest-counts.py:1854), real-signals case.** Claim C says the case shows that a running suite died on SIGTERM. In a temporary copy, I made `dies.py` ignore SIGTERM before writing its ready marker. The real-signals case still passed, and the self-test reported 130/130: the later SIGKILL can produce the same verdict. The ready marker does establish that this fixture ran; it does not establish which signal ended it. Round 1’s fix added readiness but did not establish the claimed signal outcome. Record the child’s termination status or another observation that distinguishes SIGTERM from SIGKILL, and assert it.

**CX2-2 — Major — [ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/timing-cases-1082/scripts/ci-capacity.py:4644), `_task2_cases`.** Claim D says the grandchild is cleaned up on every path, including a failing case. Cleanup occurs after two calls to `case`, but the suite’s stop mechanism can raise from either call. In a copy, I disabled the group kill and changed the timeout error text so the first case failed; a callback simulating the stop on that failure found the grandchild still alive. I killed that test process by PID. The missing early-stop cleanup predates the round 1 fix; increasing the sleep from 30 to 300 seconds extends the leak. Put PID discovery and cleanup in a `finally` that runs before reporting either case, including exceptions and stop requests.

**CX2-3 — Minor — [ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/timing-cases-1082/scripts/ci-capacity.py:4658), grandchild-death case.** Claim E says no existing case lost what it showed. The wait grew from 3 to 60 seconds, so a grandchild still running after 3 seconds but gone after 4 is now accepted. A small simulated-clock run of the two loops judged that process alive at 3.05 seconds and gone at 4.05 seconds. Round 1 caused this weakening. Distinguish a still-running process from a killed process awaiting reaping, or otherwise retain a bounded check on when it stopped running.

## Held

- **A:** In a focused run of the changed case, the control passed and mutations giving at least one second, using a deadline per call, starting a child after expiry, and omitting the timeout each failed. A 0.25-second floor passed: the smallest positive remainder tried is 0.5 seconds. The old real case also does not necessarily catch that smaller floor, so this observation alone does not establish the requested Blocker.
- **B:** A copy that tripled the timeout at the real `proc.communicate` call failed the named case, 129/130. The recorded dictionary contained the tripled values. Its exact expected dictionary also makes an empty recording fail.
- **C:** The ready marker prevents a never-started `dies.py` from satisfying the case. The signal distinction fails as described in CX2-1.
- **D:** The readiness wait removes the original one-second startup race within its 60-second bound. The real runner still uses a real timeout and group kill. Cleanup on early stop fails as described in CX2-2.
- **E:** The enlarged reaping window changes the earlier assertion as described in CX2-3.
- **F:** The manifest lengths are 492 and 117. The growth row’s arithmetic is 2 × 115 + 2 × 12.2 = 254.4 seconds, rounded to 255.
- **G:** The diff changes only the status cell in each of the two backlog rows; both retain `PR #NNN` as a placeholder. Their descriptions of the added readiness and limit checks match the implementation, subject to the limitations above.

## Not checked

- **A:** I did not exhaust all possible wrong runners or measure the old case against every sub-0.5-second floor.
- **B:** I did not run every possible changed limit or separately remove the recording statement; the exact dictionary comparison determines the latter result.
- **C:** I did not test every possible signal-handling fault.
- **D:** I did not test every exception or delayed-start path.
- **E:** I did not inject a product fault that makes the escaped helper disappear before cleanup. Suppressing `ProcessLookupError` can hide that disappearance from the cleanup line; the verdict assertions do not independently prove the helper remained alive until cleanup.
- **F:** I did not run every new or renamed manifest mutation through the mutation runner, or audit every case name.
- **G:** I did not establish that the backlog’s “every run” claim holds under every scheduler condition.

## Loosening answers
LOOSENING-CHECK 951d9bfadf94: not a loosening
LOOSENING-CHECK 4c1a7d85f56d: not a loosening
LOOSENING-CHECK be51b8542c39: not a loosening
LOOSENING-CHECK a30f25179c08: finding: a grandchild still running after three seconds can pass if it exits before sixty seconds
LOOSENING-CHECK 5e3840888ef7: finding: a grandchild still running after three seconds can pass if it exits before sixty seconds
VERDICT: NOT CONVERGED
