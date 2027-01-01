<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

For the flagged paths in F, I found no additional command that passes where `0049b1342` refused. Consequently, none of those paths lets an additional run-starting command through. The required per-ID answers are at the end of this review.

**CX2-1 — Major — [scripts/ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ci-capacity-948/scripts/ci-capacity.py:7881) — claim C.** `rung_at` does not ensure that its named step is reached on a slow machine. The hook’s 40-second alarm starts before `_hook_input`; it can expire before the patched `_parsed_starts` starts. I fed both versions `ALLOW_CI_OVER_CAPACITY=1 gh pr create`, delayed `_hook_input` by 41 seconds, and counted entries into `_parsed_starts`:

```text
$ python3 "$scratch/slow.py" "$scratch/project/scripts/old-ci.py"
old-ci.py reached_parse= False decision= deny
$ python3 "$scratch/slow.py" "$scratch/project/scripts/ci-capacity.py"
ci-capacity.py reached_parse= False decision= deny
```

The new case would fail its reached assertion for the timing of an earlier step, recreating the slow-machine failure that round 1 required the repair to remove. Arrange for the hook’s real alarm to be armed for this case only once the target step is reached, while retaining an independent watchdog for a step that is never reached.

**CX2-2 — Minor — [scripts/ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ci-capacity-948/scripts/ci-capacity.py:402) — claim C.** The forced-ring test does not leave a caller’s repeating timer as found. With a callable handler and an existing timer set to repeat every seven seconds, both versions restore the handler but discard the repeat interval:

```text
$ python3 "$scratch/trial.py" "$scratch/project/scripts/old-ci.py"
old-ci.py reached= True decision= deny interval_after= 0.0 handler_restored= True
$ python3 "$scratch/trial.py" "$scratch/project/scripts/ci-capacity.py"
ci-capacity.py reached= True decision= deny interval_after= 0.0 handler_restored= True
```

The trial fed `ALLOW_CI_OVER_CAPACITY=1 gh pr create` and forced the ring at `_parsed_starts`. Save and restore both components returned by `getitimer`, accounting for elapsed time.

**CX2-3 — Minor — [scripts/ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ci-capacity-948/scripts/ci-capacity.py:3799) — claim B.** The new refusal says a reservation left by the command “is named by the next refusal.” A subsequent failure can happen before the reservation is read. In this trial, an injected reservation step saved a record, rang the hook’s alarm, and the retry’s injected runner raised `CannotRun("GitHub unavailable")`:

```text
$ python3 "$scratch/retry.py" "$scratch/project/scripts/ci-capacity.py"
ci-capacity.py saved= [True] first= CI capacity: NOT RUN — no answer within the hook's time limit of 30 seconds; run the command again or split it: an override counts here only once every start was read with its own, and a reservation that this command left is named by the next refusal. Treat the count as unknown. Refused; prefix ALLOW_CI_OVER_CAPACITY=1 to proceed. next= CI capacity: NOT RUN — GitHub unavailable. Treat the count as unknown. Refused; prefix ALLOW_CI_OVER_CAPACITY=1 to proceed.
```

Say that a later capacity refusal **may** name the reservation, or otherwise qualify the condition under which it will.

**CX2-4 — Minor — [scripts/ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ci-capacity-948/scripts/ci-capacity.py:3742) — claim E.** The docstring says that, when starts cannot be listed after a parser crash, an override before *any* command admits the whole command. With `_parsed_starts` made to raise, the loose scan instead rejects an override attached to an unrelated, non-triggering command:

```text
$ python3 "$scratch/parsecrash.py" "$scratch/project/scripts/old-ci.py"
old-ci.py loose_override= False decision= deny
$ python3 "$scratch/parsecrash.py" "$scratch/project/scripts/ci-capacity.py"
ci-capacity.py loose_override= False decision= deny
```

The command text was `ALLOW_CI_OVER_CAPACITY=1 ls; gh pr create`. Describe the parsed-segment scan and the fallback pattern separately.

**CX2-5 — Minor — [scripts/ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ci-capacity-948/scripts/ci-capacity.py:3732) — claim E.** The docstring says the whole hook has the time limit, but `_alarm_bounded` runs unbounded off the main thread. With `seconds=.1` and `_hook_input` delayed by `.35` seconds:

```text
$ python3 "$scratch/thread.py" "$scratch/project/scripts/old-ci.py"
old-ci.py [(0.41, False)]
$ python3 "$scratch/thread.py" "$scratch/project/scripts/ci-capacity.py"
ci-capacity.py [(0.41, False)]
```

Each tuple is elapsed seconds and whether the output named the time limit. Qualify the docstring with the main-thread condition.

**CX2-6 — Minor — [scripts/ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/ci-capacity-948/scripts/ci-capacity.py:3727) — claim E.** “Every path ends in `_answer_of`” excludes the early returns for non-Bash tools and commands without a trigger. Instrumenting `_answer_of` while feeding command text produced:

```text
$ python3 "$scratch/mapping.py" "$scratch/project/scripts/ci-capacity.py"
ci-capacity.py Bash 'ls' answer_of_calls= 0 output= ''
ci-capacity.py Read 'gh pr create' answer_of_calls= 0 output= ''
```

Both results were the same on `4bc4233f7`. Limit the sentence to paths that produce a mapped decision.

## Held

**A.** The tested comparisons gave the same admit/refuse decision in both revisions. The changed timeout mapping uses the same `own` value for the decision; I did not establish this experimentally for every possible input and ring point.

**D.** The two new mutations and both re-bound mutations failed their named cases in scratch runs. The two new mutations also exited 5 under their named `--suite-stop` requests. The no-time-limit mutation produced the named timeout-case failure and exited 1 in the ordinary part run.

**F.** The flagged paths have the per-ID answers below. The executable rewrites preserve their prior refusal behavior or add the timeout refusal; the test and documentation rewrites do not admit shell commands.

## Not checked

**A and B.** I did not exhaustively test every possible ring point, command shape, or post-save override combination.

**C and E.** The claims are refuted above; the remaining timer configurations and docstring statements were not exhaustively proven.

**D.** I did not run the repository’s full mutation sweep. The four requested mutations were run individually.

**F.** I did not run an exhaustive comparison of all possible command texts against master. The answers reflect the flagged paths and their surrounding code, supplemented by the scratch trials.

## Loosening answers
LOOSENING-CHECK 535887668e55: not a loosening
LOOSENING-CHECK 42d78c42a698: not a loosening
LOOSENING-CHECK 46dbe2cc123c: not a loosening
LOOSENING-CHECK dc775836412c: not a loosening
LOOSENING-CHECK e3ee778b206b: not a loosening
LOOSENING-CHECK 0173ad5eb8cf: not a loosening
LOOSENING-CHECK ce3a3674db63: not a loosening
LOOSENING-CHECK 28c10c99c678: not a loosening
LOOSENING-CHECK 0b742401bb13: not a loosening
LOOSENING-CHECK 54e18fa63539: not a loosening
LOOSENING-CHECK e4b39f603c51: not a loosening
LOOSENING-CHECK 892d03cc82d0: not a loosening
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
