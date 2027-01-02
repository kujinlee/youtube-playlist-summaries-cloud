<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX2-1 · MINOR · [docs/backlog.md, row #1140](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/sweep-prices-1140/docs/backlog.md:1117) · Claim A.** The new sentence says a pull request’s sweep stops `goal-tree.py` at its first red case. It instead stops after **all cases named by the mutation** have failed; an unrelated red case does not trigger the stop. Some mutations are routed through the full suite.

Evidence:

```text
$ HOME=<scratch>/home PYTHONDONTWRITEBYTECODE=1 python3 <targeted suite_stop trial>
goal-tree mutations with multiple expected failures: 59
  [FAIL] unrelated red
after unrelated red : continues
  [FAIL] named A
after named A : continues
  [FAIL] named B
after named B : stops

$ HOME=<scratch>/home PYTHONDONTWRITEBYTECODE=1 python3 <stop_routing trial>
opt-in: (True, None)
full-run example: a gh failure overrides what master's own log already shows merged an edit brings in 'errors', an identifier the text it replaces does not hold (routed FULL by new name)
```

The runner’s `stop={"at": _wants, ...}` and `suite_stop.State.record` implement that rule. The distinction matters to the explanation of the timing comparison. Smallest fix: say that eligible pull-request mutation runs can stop once their **named cases** have failed, while seeded nightly runs run the full suite.

## Held

- **A.** The table identifies one nightly source and a separate hand-timed `session-skill-report.py` row; the pricing tool advises pooling two or three green nightlies. The nightly’s seeded runs do not use early stopping. I relied on round 1’s log reconstruction for the claim that the nightly did not contain the hand-timed target.
- **B.** The stated reasons for declining CL1-5 and CX1-3 hold within their bounds. `sweep-costs.py --fit` reports a worst predicted shard of 1,384 seconds, with 22% nightly and 20% other-event budget headroom. A zero counted duration would not establish that the clock moved; refusing it is a defensible additional condition, although the case name describes only the upper bound.
- **C.** In a scratch Git project, an unknown ID left both entries, repeated `--done` and multiple positional IDs were refused, and combining `--done` with another command or a stray flag was refused. An injected write failure returned 2 without claiming closure. Missing and exiting goal-tree files each produced one closure warning after removal; a tracked thread produced none. The session-state self-test passed 251/251. A goal-tree import that hung left the entry removed and produced no warning before the trial’s one-second timeout; that import behavior predates this diff.
- **D.** P31’s counted clock excludes scheduler delays. A targeted call counted 10.01 seconds at the production drain, and both normal completion and an injected exception restored the replaced objects. Its platform-dependent system calls are replaced during the measurement.
- **E.** The searches I ran found the changed P18 names updated in the mutation manifest and the current price caveat added to row #1160. Historical plans retain their historical wording.

## Not checked

- **A.** I did not rebuild the table or re-read the nightly logs, as requested.
- **B.** No sweep has run with the new cut in this review. The fit result is a prediction, not an observed shard duration; I did not independently reproduce round 1’s per-mutation shard simulation.
- **C.** I did not exhaust every possible thread or error string. The hanging-import trial was stopped after one second; it does not establish an eventual outcome.
- **D.** I did not run the full transcript-browser suite on both Linux and macOS, or independently execute every other case under a different suite drain value.
- **E.** The search was not an exhaustive execution of every document, test, hook and script.

The cleanup guard rejected deletion of the scratch folder, so it remains at `/tmp/cx2-review.7t8PZ6`.

## Loosening answers
LOOSENING-CHECK ee9c2466a161: not a loosening
VERDICT: CONVERGED
