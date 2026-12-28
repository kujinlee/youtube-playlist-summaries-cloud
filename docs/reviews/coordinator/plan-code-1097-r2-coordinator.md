# check-plan-code small faults (backlog #1097, #1098, #1090): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: false
subject: plan-code-1097
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: batch-ci failure reading
    disposition: declined
    summary: "The filter for quoted lines can drop the second line of a mutation name that holds a line break, so one of two failures is not attributed."
```

REVIEW GAP: claude — alternation

Codex alone read the fold of round 1, `99a389ad1`.

**CX2-1, declined: the input does not occur.** The reviewer's run is right for a bare log. I ran its two-failure text through `failures` of origin/master and of this branch:

| Text | origin/master | this branch |
|---|---|---|
| bare lines | both failures | `other` only |
| a job log (job, step and time before each line) | `other` only | `other` only |

- The one caller outside the self-test reads `gh run view --log-failed`, which is the second row. There a name with a line break was already missed on origin/master, so the fold does not change what the tool answers.
- None of the 11017 entries in `scripts/mutations/` has a line break in its name.

The bound that stays: a mutation name that holds a line break is not read from a job log. It was so before this change.

**Not checked by the reviewer, and what covers it.** It did not run the mutations or both suites. The author ran 53 mutations, all killed; the local gates run the suites, and CI's sweep runs the rest of the mutations.

**The bet of round 1 held:** no Blocker, one finding, and not another manifest shape that ends in a traceback. Nothing is folded. `check-review-decision.py` still asks for a third round, because the fixes of round 1 were not trivial; Claude alone runs it, first on what this round left unchecked.
