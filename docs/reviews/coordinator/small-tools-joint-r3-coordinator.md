# The small-tools branch (backlog #1143, #1144, #1145, #1058): round 3 ruling (coordinator)

REVIEW GAP: codex — alternation: round 2 was the Codex half alone, round 3 is the Claude half.

```yaml
round: 3
fixes_nontrivial: true
subject: small-tools-joint
halves:
  claude: ran
  codex: gap
findings:
  - id: CL3-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: the delete hook
    disposition: fixed
    summary: "A cd through a symbolic link and back lets a delete through that origin/master refuses."
  - id: CL3-2
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the note of --add
    disposition: fixed
    summary: "The note says that the page leaves the entry off; the page shows it among the entries under no goal."
  - id: CL3-3
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the rule on built names
    disposition: fixed
    summary: "A way after the first should count only when it accounts for the whole name."
  - id: CL3-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the figures
    disposition: fixed
    summary: "Row 1143 holds the figures of an earlier commit."
```

Claude on cb2f181b2: NOT CONVERGED. It answers what round 2 left open.

**CL3-1, fixed under this branch.** The code belongs to PR #835 and is fixed there (580047df0, its round 4). It comes here with the merge.

**CL3-2, fixed.** The page shows such an entry in its own group; only its place under its goal is missing. The note, the docstring, the case and the row say so now. Round 1 took the wrong premise from a review without a look at the page.

**CL3-3, fixed.** This was the open point on backlog #1143: the rule of round 1 let about 160 more wrong names through to the list than before. Now a later way to lay a built text over a name counts only for the whole name. By the reviewer's count 164 spelled names are listed (320 before) and 537 of 719 built ones refused (468 before), and no name that the suites print is refused. One new mutation, one re-bound.

**CL3-4, fixed** with the figures of cb2f181b2 under the new rule.

**Seen after the fixes:** check-plan-code 811 of 811, session-state 239 of 239, `--anchors` exit 0 with 11,906 entries.

**Thrashing or prose floor?** Prose floor in this branch: words, figures and one narrowing. The Blocker is older and not from a fold.
