# Backlogs #1127, #1126, #1133, #1137 and #1122: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: small-defects-1127
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: a printed command read back by the program it is for
    disposition: fixed
    summary: "A window of 4.5000001 minutes is printed as 4.5, which the parser refuses, so the text says that no builder is left."
  - id: CX2-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: a printed command read back by the program it is for
    disposition: declined
    summary: "With push.followTags=true the printed push also sends an annotated tag."
```

REVIEW GAP: claude — alternation

Codex on f79f38fde: NOT CONVERGED, two Major.

**CX2-1, fixed.** The window is printed with 15 digits. One case and one mutation are new; the mutation was applied by hand and fails the new case alone. The rounding is older than this branch: the report of an ended watchdog printed six digits since backlog #657, and the command was then refused when pasted. So the finding is not fix-induced. Nobody has run the watchdog with such a window.

**CX2-2, declined.** The row of backlog #1137 speaks of branches: the command must change no branch but the one it names, and it does not. A tag goes up only where the reader's own git setting asks for annotated tags with every push, for this push as for every other. Claude's half tried the same setting in round 1 and listed it under Held.

**Flagged places of a gate.** Codex answered eight, each not a loosening, and named the rest as unanswered. Claude's half read all of them in round 1: not a loosening at each place. Any that check-merge-ready.py still holds are read line by line before the merge.

**Not checked by Codex:** the histories of claim A, the mutations of claim E and the docstring of claim D. Round 3 goes to a Claude reader with those first.
