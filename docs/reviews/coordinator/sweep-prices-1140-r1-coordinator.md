# Mutation sweep prices (backlog #1140, backlog #1153): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: false
subject: sweep-prices-1140
halves:
  claude: ran
  codex: ran
findings:
  - id: CL1-1
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the price table's row in docs/backlog.md
    disposition: fixed
    summary: "No text said that the table rests on one run, against the advice of sweep-costs.py to pool two or three."
  - id: CL1-2
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the price table's row in docs/backlog.md
    disposition: fixed
    summary: "The row said its own failure condition was not met, where 1.45 over 1.44 met it (also CX1-1)."
  - id: CL1-3
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the price table's row in docs/backlog.md
    disposition: fixed
    summary: "The row set 9.9 s of a pull request's sweep beside 20.3 s of a nightly without the reason for the difference."
  - id: CL1-4
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the price table's row in docs/backlog.md
    disposition: fixed
    summary: "The open row #1160 quoted prices that this change replaced."
  - id: CL1-5
    severity: Minor
    aim: instrument
    fix_induced: false
    component: scripts/sweep-costs.json
    disposition: declined
    summary: "The slowest shard of transcript_browser.py ran at 1.69 times its new price."
  - id: CX1-1
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the price table's row in docs/backlog.md
    disposition: fixed
    summary: "The same sentence as CL1-2."
  - id: CX1-2
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the price table's row in docs/backlog.md
    disposition: fixed
    summary: "The row said the whole table was measured, where one hand-timed row was kept."
  - id: CX1-3
    severity: Minor
    aim: instrument
    fix_induced: false
    component: case P31 of transcript_browser.py
    disposition: declined
    summary: "P31 also refuses a duration of zero, which its name does not say."
```

Both halves on 2fc0df4da: CONVERGED, no Blocker, no Major, five Minors from Claude and three from Codex.

**Fixed, all in `docs/backlog.md`:** CL1-1 to CL1-4, CX1-1 and CX1-2. No script, manifest or price changed.

**CL1-5 declined.** The reviewer asks for no fix. A price is a mean; the slowest shard computed for the new cut is 1,928 s of the 4,200 s a shard has.

**CX1-3 declined.** The refusal of zero keeps the case from passing on a clock that never moved. Codex reached it only by setting `PASS_DRAIN` to 0, a change the case should refuse, and its message shows the time it got.

**Not checked by either half:** a real sweep cut by the new table. Backlog #1140 stays open for that.

**The bet is won:** no Blocker and no Major; no shard is predicted to run out of its time; P31 was seen red by both halves.
