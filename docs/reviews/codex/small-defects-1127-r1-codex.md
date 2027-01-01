<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — Major — [scripts/compaction-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1127/scripts/compaction-state.py:702)**

Claim A says the four-second bound covers reading the log. A single large subject can exceed it: the deadline is checked only after a complete record has been matched and processed, and the subject is subsequently cleaned without a size bound.

In the scratch copy, I substituted an immediately answering Git runner returning one 120 MB record and called `handoff_line` with its normal four-second bound:

```text
log_bytes 120000053 bound_seconds 4 elapsed_seconds 5.51 reported_merge True
```

The runner returned the record immediately; the measured time was in the handoff processing. The smallest fix is to bound work within a record and avoid cleaning an unbounded subject after the deadline. Add a case with one oversized record, not only many small records.

**CX1-2 — Major — [scripts/agent-watchdog.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1127/scripts/agent-watchdog.py:826)**

Claim B says the suggested command watches the readable, observable builders. A worktree path containing `:` is observable when the suggestion is made, but the suggested command parses the suffix as a transcript path instead.

I initialized a scratch repository at `project/w:tree` and supplied it as a readable ledger builder alongside an unreadable line. The command printed by `main` and its own parser’s result were:

```text
exit: 2
To watch the builders it could read until that is put right: python3 scripts/agent-watchdog.py 30 builder=/tmp/review-cx1.xAUx4B/project/w:tree
parsed watch: Watch(name='builder', worktree='/tmp/review-cx1.xAUx4B/project/w', transcript='tree')
observable: False
```

Shell quoting cannot disambiguate the colon because the program splits it after the shell has parsed the argument. The smallest fix is an unambiguous argument representation for worktree and transcript paths, with a round-trip test through the printed command.

## Held

- **A:** The joined scratch suite detected a hand mutation forcing `part = False`: the shallow-history and late-reading cases failed. That does not cover CX1-1.
- **B:** A path containing spaces and quotes round-tripped through the printed command and parser in the scratch copy. CX1-2 refutes the broader claim.
- **E:** Moving `asks_deadline` to the top of `collect` in the scratch copy made both targeted cases fail. The unchanged copy passed both: the slow-fetch case reported `([60], None, False, 20)`, versus `([60], None, True, 0)` for the mutant; the two-slow-`gh` case also changed from PASS to FAIL.
- **F:** The mutation-run variant of the joined compaction suite passed **242/242** cases, with its two real-time cases skipped. The checked manifest lengths matched their pins: compaction 208, watchdog 161, goal tree 1213, stalled work 303, and compaction boundary 91.
- **G:** The #1126 and #1133 Result claims do not hold without the limitations shown in CX1-1 and CX1-2.

## Not checked

- **A:** I did not independently run every requested history shape or every slow-Git delivery pattern.
- **B:** I did not establish that every other readable builder is represented correctly under every ledger fault.
- **C:** I did not complete the requested pasted-command matrix.
- **D:** I did not establish that every stand-in is constrained or that every former assertion remains.
- **E:** I did not establish that no other read of the moved clock can let either case pass for another reason.
- **F:** I did not establish that every line, case, mutation, row, and log entry survived the join exactly once, or run the two skipped real-time cases.
- **G:** I did not verify every sentence of the other three Result rows.
- **H:** I did not complete the gate review against master. The unanswered flagged IDs remain on HOLD; I cannot classify them as “not a loosening” without that review.

The scratch directory was removed. The worktree’s `git status --short` was empty afterward.

## Loosening answers
LOOSENING-CHECK 0d64286ecb18: not a loosening
LOOSENING-CHECK 0b4ac06911d5: not a loosening
LOOSENING-CHECK 62abfec5391e: not a loosening
LOOSENING-CHECK 0189b5001933: not a loosening
VERDICT: NOT CONVERGED
