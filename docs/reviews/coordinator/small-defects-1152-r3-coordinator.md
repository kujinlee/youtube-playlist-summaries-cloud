# Three small defects (backlog #1152, backlog #1151, backlog #1053): round 3 ruling (coordinator)

REVIEW GAP: codex — alternation: round 3 is the Claude half alone.

```yaml
round: 3
fixes_nontrivial: true
subject: small-defects-1152
halves:
  claude: ran
  codex: gap
findings:
  - id: CL3-1
    severity: Major
    aim: instrument
    fix_induced: false
    component: the ledger commands of session-state.py
    disposition: fixed
    summary: "One ledger command given twice in one call carries out the last and drops the first without a word, with exit 0."
  - id: CL3-2
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the ledger commands of session-state.py
    disposition: fixed
    summary: "--done where goal-tree.py is missing closes the entry and then says CANNOT RUN."
  - id: CL3-3
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the ledger commands of session-state.py
    disposition: fixed
    summary: "--done beside --self-test runs the suite and does not say that the entry was not closed."
```

Claude on 9eb6f84f6: NOT CONVERGED, one Major, two Minors. **Ruled: all three fixed.**

**The bet of round 3 is lost:** a ledger command still ended with 0 and did not do what was asked. Round 1 refused two different commands; one command twice never reaches that test, because argparse keeps the last.

**The fix is on the parser, not one test more in the list.** Every flag that takes one value may now be given once; the two that are lists (`--also`, `--override`) are as they were. The suite's own helper gave `--thread` twice and relied on the last one winning: it now gives it once.

The route on the log is therefore `redesign`: the rule holds for every flag by the way the parser is built, and no list of pairs has to name it. If round 4 finds a Blocker in it, the next route is a split.

**Checked.** The suite is 249/249 on Python 3.14 and 3.12. The twelve mutations named for backlog #1151, three of them new, are all red through the case they name.

**After `--done` has closed the entry, whatever stops the check of its thread is a warning** with exit 0, no longer only an exit of the parser. This is a wider handler on purpose: nothing is left to refuse by then.

**Flagged lines.** 75 of 78 answered "not a loosening". `63894ade3bc9`, `7e2a18af52ac` and `c103a75293a5` are intended changes of the branches below this one, ruled there (backlog #1056, backlog #1112).

**Thrashing or prose floor?** Neither: none of the three was made by round 2's fix, which was one sentence. All three are older than the branch.
