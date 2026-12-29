# The explain wave checker's self-test in four parts: round 6 ruling, on the merge (coordinator)

```yaml
round: 6
fixes_nontrivial: false
subject: waves-speed
halves:
  claude: alternation
  codex: ran
findings: []
```

REVIEW GAP: claude — alternation

Codex alone read `2c52a22aa`: CONVERGED, no findings. The round is about the MERGE, not another hunt in the change itself: after
round 5 master and the Task 7 record were merged in, `expected_mutations.py` and `sweep-growth.jsonl` were joined from both
sides, and the growth row of this branch went from 2137 to 1952 s, because master's small-join row already pays the rest.

The 27 flagged lines are answered one by one, each `not a loosening`: they are lines of the old single run that moved into the
part runner.

The review was short, about a minute, and ran no self-test. The self-test and the mutations at this head are for this pull
request's CI.
