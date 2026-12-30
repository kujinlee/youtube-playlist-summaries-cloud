# The compaction hook reads the model's real window: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: elastic-window-1118
halves:
  codex: alternation
  claude: ran
findings:
  - id: CL3-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: compaction boundary hook
    disposition: fixed
    summary: "A row with the model name synthetic is taken for a failed call, but nearly all of them are the normal end of a quiet turn."
  - id: CL3-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: compaction boundary hook
    disposition: fixed
    summary: "Two clauses of the new rule can be lost with no case red."
  - id: CL3-3
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: compaction boundary hook
    disposition: fixed
    summary: "Two docstring sentences still say the last assistant message."
```

REVIEW GAP: codex — alternation

The reviewer read `ba4ff6737`, ran the suite (122 of 122), and found no order of rows, in 165,480 runs, that holds a session past a known model's limit.

**CL3-1 holds, and the mistake is the coordinator's.** The addition to round 2's ruling called every `<synthetic>` row a failed call. That was inferred from the name and the zero usage; the fields that say it were not read.
Counted again on 12-29 16:26 over this project's transcripts: 94 of the 96 rows in the main thread have `isApiErrorMessage` false and `closesQuietTurn` true, 2 have it true; the 3 sidechain rows have it true.
A coordinator ends a turn quietly because an agent is running, so the rule gave up the hold in the state the hook exists for. It errs early: no session is held past a limit.

**CL3-2 and CL3-3 hold** by the reviewer's runs and by reading.

**Thrashing or prose floor?** Thrashing. Round 2's two findings came from round 1's fold (the switch note), and round 3's from round 2's (the row of a failed call), in one component and in one function. Each fold added a
condition to `scan` for one more kind of row. So no third patch is written before a short architecture review answers: can one classification of the rows, made in one place from what real transcripts hold,
remove the class? The findings above are closed by what that review decides, and they are cases it must pass.
