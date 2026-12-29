# The Ask answerer's clean copy: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: ask-scope-redesign
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: without_copy
    disposition: fixed
    summary: "The copy's path is taken out of the raw output before its JSON is parsed, so output that is not JSON can become an accepted result, and a killed run can count too few tokens."
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: true
    component: without_copy
    disposition: fixed
    summary: "A path written with JSON escapes is not taken out. Its second part, a claude binary inside the copy that cannot start, is declined."
  - id: CX-3
    severity: Major
    aim: deliverable
    fix_induced: true
    component: without_copy
    disposition: fixed
    summary: "The boundary is read from undecoded text, so an escaped character after the path is missed. Its second part, a longer name that goes on with a tilde or a colon, is declined and the sentence made exact."
  - id: CX-4
    severity: Major
    aim: deliverable
    fix_induced: true
    component: self-test
    disposition: fixed
    summary: "The FIFO case can stay green without the flag, because the writer notes its arrival after the open."
  - id: CX-5
    severity: Major
    aim: deliverable
    fix_induced: true
    component: self-test
    disposition: fixed
    summary: "The K8 case stays green when both names that differ in letter case are lost."
```

REVIEW GAP: claude — alternation

Codex read `e797369ae`: NOT CONVERGED, no Blocker. The coordinator traced each finding in the code and repeated none of its runs.
After the fold and before this round the coordinator ran the real CLI twice more on made-up files: five forbidden reads refused, one answer written into a page.

**One root for CX-1, CX-2 and half of CX-3.** Round 1 asked for the path to go out before a reason is cut. The fold put that before the parse as well.
The right place is between the two: `parse_result` decodes the output as it came, takes the path out of the decoded text, then cuts.
The function that takes it out is handed to `parse_result`, so it stays pure and there is still one place.

**The three loosening answers that are findings** (6e53692c3a47, a519da72b41b, 74fb99d99ff1) are CX-1 and end with that change.

**Declined parts, with the reason.**
- A `claude` binary inside the copy: the binary is found before the copy exists, and the copy's name has a random part.
- A longer name that goes on with `~` or `:`: a colon after a folder's name is ordinary punctuation, and no file of that name exists beside a copy with a random name. The docstring says which characters go on a name.

**The bet of the decision log is lost in its second half again:** it allowed one Major; there are five. Its first half held.

Thrashing or prose floor? All five come from the fold of round 1, whose own findings did not come from a fold. That is one such round, not two in a row.
The path's removal is the only part of the code concerned, and moving it removes the cause and does not add a rule.
