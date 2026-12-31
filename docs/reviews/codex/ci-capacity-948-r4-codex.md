<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX4-1 — MAJOR — [scripts/ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ci-capacity-948/scripts/ci-capacity.py:3750) — Claim B.** A ring after the preliminary override scan but before per-start attribution can admit a start that has no override. The preliminary `_override` result applies to any segment spelling a trigger; the timeout path uses that result before `_parsed_starts` has established which starts carry an override.

I fed this command text to scratch copies of `0049b1342` and HEAD, with a scratch HOME and a stub runner that reports the capacity read unavailable:

```text
ALLOW_CI_OVER_CAPACITY=1 gh pr view 7; gh pr create
```

The trial used HEAD’s `seconds=0.001` argument to place the ring during classification. It did not execute the command text. The command and output were:

```text
HOME="$d/home" PATH="$d/bin:$PATH" python3 "$d/probe2.py" "$d"

prior {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "CI capacity: NOT RUN — stub busy. Treat the count as unknown. Refused; prefix ALLOW_CI_OVER_CAPACITY=1 to proceed."}}
new {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": "CI capacity: NOT RUN — the command could not be read (no answer within the hook's time limit of 0.001 seconds). Treat the count as unknown. Admitted because ALLOW_CI_OVER_CAPACITY=1 was used; no reservation was written."}}
```

`probe2.py` passed the text in PreToolUse JSON to both `hook()` functions; its injected `run_of` raised `CannotRun("stub busy")`. A second trial inserted a 0.2-second delay in `_parsed_starts` and used a 0.05-second limit; it produced the same deny/admit difference for `ALLOW_CI_OVER_CAPACITY=1 gh pr create; gh pr ready 7`.

The `gh pr create` segment in the first command can start a heavy run, but its own override has not been read. The shortest repair is to refuse on a ring until per-start attribution has established that **every counting start** has its own override; add a compound-command ring test. The deterministic trials demonstrate the defect with shortened limits. They do not demonstrate this particular command reaching the production 50-second limit unaided.

## Held

- **A:** In the controlled ring trial, HEAD returned its timeout answer. This does not establish the under-200-kB bound generally.
- **B:** A ring without a previously read override refused in the existing code path by inspection; CX4-1 refutes the per-start override guarantee.
- **C:** No state-integrity conclusion from these trials.
- **D:** For the controlled compound input, `0049b1342` refused. The comparison does not establish ordinary-command equivalence or timing.
- **E:** A scratch trial of `_alarm_bounded` restored a previously set timer after normal work, a ring, and a work exception. The observed results were `(True, 1)`, `(False, None)`, and `ValueError`; in each case the remaining timer was between 2.7 and 3 seconds.
- **F:** In the scratch hook trial, HEAD denied `gh pr view 7 -R --repo=x` and passed `gh pr view 7 --repo=x` and `gh pr view 7 -R x`. The old copy passed all three.
- **G:** All eight new mutation replacements and all six re-bound replacements had uniquely matching anchors and parsed after replacement.

## Not checked

- **A:** Long calls in C, finalisers, filesystem stalls, stdin before `hook`, output after it, and worker-thread shutdown were not exhaustively exercised.
- **B:** Rings immediately around answer construction and reservation, including two rings, were not systematically injected.
- **C:** Lock release, child and grandchild cleanup, reservation atomicity, and the next ordinary command after each interruption were not systematically tested.
- **D:** `deadline_run` process-group cleanup from main and worker threads, `_RING.held` on every exit, and ordinary-command timing across `0be4755b6` and HEAD were not tested.
- **E:** Nested and periodic harness timers were not tested.
- **F:** The two corrected docstrings were read but not exhaustively checked against every input they describe.
- **G:** The eight cases were not individually made red, and the fourteen mutations were not run through their named cases. Parsing and anchor checks alone do not establish that CI’s sweep will accept them.

## Loosening answers
LOOSENING-CHECK 535887668e55: not a loosening
LOOSENING-CHECK 42d78c42a698: not a loosening
LOOSENING-CHECK 46dbe2cc123c: not a loosening
LOOSENING-CHECK dc775836412c: not a loosening
LOOSENING-CHECK e3ee778b206b: not a loosening
LOOSENING-CHECK 0173ad5eb8cf: not a loosening
LOOSENING-CHECK ce3a3674db63: finding: a ring can admit a compound command with an override on a different segment and an unoverridden heavy start
LOOSENING-CHECK 28c10c99c678: finding: a ring can admit a compound command with an override on a different segment and an unoverridden heavy start
LOOSENING-CHECK 54e18fa63539: finding: a ring can admit a compound command with an override on a different segment and an unoverridden heavy start
LOOSENING-CHECK e4b39f603c51: finding: a ring after input is read can admit a compound command with an override on a different segment and an unoverridden heavy start
LOOSENING-CHECK 892d03cc82d0: finding: a preliminary override on a different segment can admit an unoverridden heavy start if the alarm rings before per-start attribution
LOOSENING-CHECK 8bfa26a95b45: not a loosening
LOOSENING-CHECK 857a81ca3c3c: not a loosening
LOOSENING-CHECK 25f6a3b99e17: not a loosening
LOOSENING-CHECK 096ab173916c: not a loosening
LOOSENING-CHECK 20bca5527f13: not a loosening
LOOSENING-CHECK b1cfd10161e2: not a loosening
LOOSENING-CHECK 1502670b3b3b: not a loosening
LOOSENING-CHECK 398509008a10: not a loosening
LOOSENING-CHECK e0549f985c41: not a loosening
LOOSENING-CHECK 83725e2081e9: not a loosening
LOOSENING-CHECK a62bbd84ed3e: not a loosening
VERDICT: NOT CONVERGED
