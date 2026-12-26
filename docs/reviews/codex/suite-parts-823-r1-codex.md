<!-- codex-review: model=gpt-6.1-terra effort=high -->

**The change is not ready to merge.** I reproduced a false green in the ci-capacity caller, a lost red case, and two process-cleanup leaks. All four required suites passed, but I did not complete the requested A–I review or verify every merge-gate flag; the unanswered flags remain on HOLD.

**CX-1 — BLOCKER — [suite_parts.py, `_Part.read` and `why`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/suite-parts-823/scripts/suite_parts.py:76)**  
Input: a part records 1,118 passing cases, sends a matching summary, writes `bad partial` without a newline to the record pipe, and exits 0. The actual `ci-capacity._self_test()` caller exits **0** and prints `1118/1118 self-test cases passed`. The unread trailing bytes remain in `buf` and are never checked. An incomplete protocol line should make the result unusable and the caller exit 2. Evidence: the `partial` scratch probe.

**CX-2 — BLOCKER — [suite_parts.py, `_message` and `_Part.why`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/suite-parts-823/scripts/suite_parts.py:102)**  
Input: a part records 1,118 passing cases, sends `finish(1118, 1118, -1)`, and exits 0. The actual ci-capacity caller exits **0**. A negative NOT RUN count is invalid, but it passes the type check and `suite_rc` treats it as zero. The runner should reject invalid counts and the caller should exit 2. Evidence: the `negative` scratch probe.

**CX-3 — MAJOR — [suite_parts.py, `_Part._take`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/suite-parts-823/scripts/suite_parts.py:90)**  
Input: a part sends 1,118 passing records and their summary, then sends `record("late red", False, "detail")`. The actual ci-capacity caller exits **2** without a `[FAIL] late red` line. The runner treats every record after a summary as malformed before relaying it. The protocol violation should still be reported, but the red case must reach the caller with its name and detail, and the settled rule requires exit 1. Evidence: the `late_red` scratch probe.

**CX-4 — MAJOR — [suite_parts.py, `_exited`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/suite-parts-823/scripts/suite_parts.py:205)**  
Input: the starter ignores SIGCHLD; a part starts a sleeping grandchild in its group, records one green case and exits. The runner reports an unusable result, but the grandchild remains alive after `run_parts` returns. `_exited` marks the leader reaped, causing `_end` to skip the group. The started group should be ended. Evidence: the `lifecycle.py` scratch probe; I killed the recorded grandchild PID afterward.

**CX-5 — MAJOR — [suite_parts.py, `_start`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/suite-parts-823/scripts/suite_parts.py:189)**  
Input: `_Part` raises immediately after `Popen` succeeds and before `started.append` completes. The exception propagates while the new child remains alive, because it never enters the cleanup list. The child should be cleaned up even when setup fails at that point. Evidence: the injected `_Part` exception in `more.py`; I killed and reaped the child’s own group afterward.

**CX-6 — MAJOR — [suite_parts.py, `_end`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/suite-parts-823/scripts/suite_parts.py:238)**  
Input: an unreaped process is passed to `_end`, with a fake `kill` and a fake process whose `wait` sets `returncode`. The last observed call is `(pid, 0, returncode=0)`: `_end` probes the group number *after* reaping its leader, when that number may have been reused. The ownership guarantee requires avoiding even that signal to a potentially reused group. Evidence: the fake-kill portion of `lifecycle.py`. This probe did **not** demonstrate a signal that kills another process.

**CX-7 — MAJOR — [suite_parts.py, `run_parts`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/suite-parts-823/scripts/suite_parts.py:160)**  
Input: `deadline_s=0.2`, a child sends a record and then sleeps, and the caller’s `record` callback sleeps two seconds. The call returned after approximately **2.15 seconds**. An indefinitely blocked callback can therefore prevent the deadline from being enforced. The stated deadline guarantee needs a bound that includes callback execution, or an explicit bound on the callback. Evidence: `more.py`.

**CX-8 — MAJOR — [suite_parts.py, `_exited`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/suite-parts-823/scripts/suite_parts.py:205)**  
Input: the ci-capacity caller runs where `os.waitid` is unavailable, as on the specified macOS/Python 3.12 combination. Simulating that by deleting `os.waitid` produced exit **1** and `[FAIL] suite body ended early: AttributeError`, rather than a clear CANNOT RUN result. `suite_stop` catches the exception, so this path did not print a traceback. It should identify the missing platform capability and return 2. Evidence: the `missing_waitid` scratch probe on macOS/Python 3.14.4. The component map excludes both ci-capacity and suite_parts as governance scripts; I did not complete a transitive shipping audit.

**CX-9 — MAJOR — [suite_parts.py, `_Part._take`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/suite-parts-823/scripts/suite_parts.py:100)**  
Input: a red record has detail `got bad\n  [FAIL] forged: got 1 want 2`. Passing it through `run_parts` to `suite_stop.State.record` prints two `[FAIL]` lines, although only one case was recorded. `check-plan-code.parse_fail_names` reads the forged line as a case. Record fields need safe rendering so part-supplied text cannot impersonate a parent failure. Evidence: the `relay.py` scratch probe and the parser at [check-plan-code.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/suite-parts-823/scripts/check-plan-code.py:4445).

## Held

With a temporary HOME, the required suites exited 0: `suite_parts.py` **38/38**, `ci-capacity.py` **1118/1118**, `check-selftest-counts.py` **129/129**, and `check-fixture-variation.py` **87/87**.

The actual ci-capacity caller exited 2 for a crash after a valid summary and for two summaries, and exited 1 for empty parts because the declared count drifted. Those observations do not establish the remaining protocol cases.

For exit 2, `check-plan-code.py` has `if rc == 2: return 2, ...` in its seed comparison; `check-selftest-counts.py` has `if rc != 0: return ("problem", ...)`; and `pre-ci-gates.py` passes the return code to `g.status_of(...)`. I did not finish checking all reader paths or the workflow’s handling.

## Not checked

This review did **not** complete claims A–I. In particular, I did not run the required two mutations per new case, establish the coverage of every retired case and mutation, test all pipe and grandchild variants, prove the hook timing, audit every changed statement, or verify Python 3.12’s OS-call availability from documentation. I also did not review most flagged master-to-branch changes in context; their missing answers intentionally leave the merge gate on HOLD.

## Loosening answers
LOOSENING-CHECK 7b27c74df403: finding: a red record after a summary is no longer relayed to the parent reporter
LOOSENING-CHECK cad08e654ccb: finding: with SIGCHLD ignored, a reaped leader can cause cleanup to skip its living grandchild
VERDICT: NOT CONVERGED
