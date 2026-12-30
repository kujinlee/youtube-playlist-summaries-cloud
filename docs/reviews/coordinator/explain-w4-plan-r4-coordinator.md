# Explain wave 4 plan: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: explain-w4-plan
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX4-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: instrument tasks
    disposition: filed
    summary: "A replaced entry beside one unrelated addition passes the rule for new entries. Filed as backlog 1125."
  - id: CX4-2
    severity: Major
    aim: deliverable
    fix_induced: true
    component: default branch
    disposition: filed
    summary: "A function that only another script calls counts as the suite's, so the literal search does not see into it. Filed as backlog 1125."
  - id: CX4-3
    severity: Major
    aim: deliverable
    fix_induced: true
    component: default branch
    disposition: filed
    summary: "The new cut of story drops the cut at the ledger note, so the note would be read as part of the thread. Filed as backlog 1125."
  - id: CX4-4
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: default branch
    disposition: filed
    summary: "The reason of a failed lookup may travel as a failed fetch, and the page would then say that the branches were not refreshed. Filed as backlog 1125."
```

REVIEW GAP: claude — alternation

Codex read the plan at `81b167164` and answered NOT CONVERGED: no Blocker, three Majors, one Minor. The round cap applies: from the fourth bug hunt findings are filed unless one is a Blocker. They are backlog #1125, and the plan's status line sends the builders of Task 8 and Task 13 there. No task's text is changed.

**All four are true.** Checked in the code:

- CX4-1: ruled a Minor. The row of `w4-mutations-grew` asks length of the whole list and tells a new entry by its text. A list that grew by enough still meets P8 (d), which asks for the count. What passes wrongly is a cut whose own entry is a replaced one. CI's sweep still requires that entry's named case to go red.
- CX4-2: `waits_on_owner` in `scripts/session-state.py` is called there only by the suite, and by `scripts/goal-tree.py` at two places in production. It holds no `master` today, so the counts of 29 and 9 stand. The hole is for a later edit.
- CX4-3: `story` cuts today at ` (was in the ledger` before it takes the reference. The suite has a case on such a line that expects `backlog #11, PR #30.`; it should turn red for a builder who drops the cut (READ, not run).
- CX4-4: `ask_copies` writes `origin branches not refreshed` for any `fetch_why`. The plan gives another sentence for the failed lookup, but does not say that the reason must stay out of that argument.

**What the review did not do.** It ran 2 of the 30 measured rows, and says that its bulk reads were cut short, so it does not claim a reading of every line. Rounds 1 to 3 and the architecture review read the plan whole. This is a bound of round 4, not a gap in the gate: it ran the two scripts' literal count again (29 and 9) and checked the helpers' signatures.

**The bet of the decision log is lost in part.** It said no Blocker (held) and no finding naming a reader or parameter the plan missed (CX4-4 names one).

**Thrashing or prose floor?** All four come from the last fold, so the plan was still moving. But the kind has changed: earlier rounds found readers missing from a list, and these are details of three functions that are not written yet. A case in the suite settles each one when it is built. Another fold of the text would be the fifth in a row, each of which made new faults. The review ends here.
