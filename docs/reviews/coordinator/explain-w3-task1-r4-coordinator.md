# Explain wave 3 Task 1: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: explain-w3-task1
halves:
  codex: ran
  claude: REVIEW GAP: claude — alternation, round 4 is Codex's
findings:
  - id: CX-1
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: filed
    summary: "a wrote line naming the wanted path, a space and more words is read as the wanted path"
```

REVIEW GAP: claude — alternation

**CX-1, filed as backlog #1083, ruled MINOR.** The input is real: `wrote /t/features.html backup  (3 nodes)` reads as the wanted path. It
needs a build that writes the right page at the right place (the same rule checks the file itself) and then prints another name. No task of
the plan leads there. It is not fix-induced: the pattern of round 2 cut the same line at its first space and gave the same answer.

This is the fourth bug hunt, so a finding below BLOCKER is filed (review-method, section 0, Q4c). Codex examined all 18 required and
standing targets for D and found no other counterexample.

**The bet of round 3 is lost in its letter:** `wrote_path` accepts a line naming another page. The redesign is kept: what is left is one
ambiguity in a printed format, not a fault of the last fold. `kept_line` held.

**Thrashing or prose floor?** Neither: one finding, old, about an input no build of this plan prints.
