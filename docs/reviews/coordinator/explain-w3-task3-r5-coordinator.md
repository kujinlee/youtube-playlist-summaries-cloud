# Explain wave 3 Task 3: round 5 ruling (coordinator)

```yaml
round: 5
fixes_nontrivial: false
subject: explain-w3-task3
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX-1
    severity: MINOR
    aim: deliverable
    fix_induced: true
    component: check-explain-waves.py
    disposition: filed
    summary: "one mutation that names several cuts counts for each of them"
  - id: CX-2
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: filed
    summary: "the kept-page target accepts any reason, so two of the three composer checks can go unseen by it"
  - id: CX-3
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: declined
    summary: "text after the passing prefix is exempt from the refused words in the wave 1 suite rule"
```

REVIEW GAP: claude — alternation

**The three findings were reported as blockers; none is one.** A blocker is a CI step that must fail, a false MET on a real tree, or a page lost. Codex ran every
target CI requires, one at a time: 18 of wave 1, 13 of wave 2 and 15 of wave 3 all read MET. This is past the fourth bug hunt, so what is not a blocker is filed.

**CX-1, filed as backlog #1088.** Shown on made-up input. No entry in any mutation list names the cases of two cuts (checked over all the lists), and the target
is not required.

**CX-2, filed as backlog #1088.** With either check removed the old page is still kept, which is the behaviour the target is named for. The generator's own
suite compares the reasons.

**CX-3, declined.** Round 4 of Task 2's review named and accepted this bound. The server suite prints that prefix in three places, each for a case that passed, and
has no skip report of that form. The exit code, the tally and the declared count still catch a case that failed or never ran.

**Thrashing or prose floor?** Neither: CX-1 is the only finding a fix of this review caused, round 4 had none, and no two rounds in a row found such faults in one place.

**The loop is closed at fcd9925ae.** No code changed after that commit. The loosening answers name what the approved plan asks for (the absolute copy command, a page
without its tray when there is none to keep) and the bound of CX-3. Not run: the older mutations, each whole wave, the full gates before a push.

**After the round: a local gate went red.** `check-fixture-variation.py` found that round 4's case passed the stand-in composer one tree and one exit code
only, so nothing checked the exit code. The gate names the fix.

FOLD: coordinator — one test case, no change to what any target decides: it now runs two stand-ins and compares their exit codes. Round 6 goes to Codex.
