# Round 3 — `fix-870-union-log` — coordinator — Claude half; CONVERGED (one pre-existing MEDIUM filed)

```yaml
round: 3
fixes_nontrivial: false
subject: fix-870-union-log
halves:
  claude: ran
  codex: gap
findings:
  - id: R3-CL-M1
    severity: MEDIUM
    disposition: file
  - id: R3-CL-L1
    severity: LOW
    disposition: accept
  - id: R3-CL-L2
    severity: LOW
    disposition: accept
```

REVIEW GAP: codex — alternation. The Claude half took round 3, and it converged.

The subject is `a0f1046b`, and the review is `docs/reviews/claude/fix-870-union-log-r3-claude.md`. The reviewer:
- ran the self-test (320/320);
- killed the two new mutations, the two re-anchored ones and three of its own;
- ran round 2's four handed-over probes end to end (shallow clone, stale `--base`, an added log, the byte comparison
  outside `APPEND_ONLY_LOGS`);
- tested 200,000 random cases against `check-sweep-growth.py`'s counting: no row passes this gate while the consumer
  charges it.

## Thrashing — answered: not thrashing

Round 2's findings came from round 1's fix. For this round's findings:
- **R3-CL-M1 is not caused by round 2's fix.** It happens for non-log files too, and it predates this branch.
- **The two LOWs are fail-closed outcomes the round 2 decision itself required.** Nothing in the fold needs undoing.

So the arming condition (two consecutive rounds whose findings came from the previous round's own fix, in one
component) is not met.

## Decisions

- **R3-CL-M1 (MEDIUM): FILED as a backlog row at landing, not fixed on this branch.** A branch can merge master and
  then restore a file to the exact bytes the round saw, and the gate passes (exit 0). That undoes master's change with
  no review. The reviewer showed it on a code file, and on the log as well. For the log, `check-sweep-growth.py:280`
  refuses it on its own; for a code file, nothing does. The docstring at `scripts/check-review-recorded.py:974`
  overstates what is checked, and the backlog row carries that too.
- **R3-CL-L1 (LOW): accepted as a limit.** When master and the branch each append a byte-identical row, the row is
  charged. This is the same input as round 2's blocker fixture, so failing closed is the only safe answer.
- **R3-CL-L2 (LOW): accepted as a limit.** When the round saw a log with no final newline, a later merge that appends
  is charged. The round 2 line-ending rule requires this.
