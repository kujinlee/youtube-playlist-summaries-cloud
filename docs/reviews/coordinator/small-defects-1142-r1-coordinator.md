# The explain wave checker reads a path with a space (backlog #1142): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: small-defects-1142
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: where the path ends
    disposition: fixed
    summary: "A path that holds two spaces and a bracket is cut there, so a page written elsewhere is taken for the one at the shorter path."
  - id: CL1-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what the suite guards
    disposition: fixed
    summary: "No case runs the fetch of the target that the row is about, and two sentences say that every run checks it."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the words
    disposition: fixed
    summary: "The row leaves out regen-pages.py, whose suite also fails under a temp folder with a space."
  - id: CL1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: where the path ends
    disposition: fixed
    summary: "With two spaces and a bracket in TMPDIR, a wave 3 target that was MET is now NOT MET."
```

Both halves on 11a5011f9: Codex NOT CONVERGED, Claude CONVERGED.

**CX1-1, a Major and not the Blocker it was filed as.** No page of this repository is lost and no gate here passes: it takes a generator that writes to `page.html  (elsewhere` while an old `page.html` is there, and none does. Backlog #1083, parked, is the same family: a line whose end cannot be told from the path. It is fixed here because the same change answers CL1-3, a thing that worked before.

**How.** The note is the LAST part in brackets and it ends the line. So the path runs to the last two spaces with an opening bracket, and only when the line ends with the closing one; else the whole rest of the line is the path. What stays open is a path that itself ends in such a part with no note behind it; the docstring says so.

**CL1-1** gets a case rather than a narrower sentence: the target is the reason for the row. **CL1-2**: the row names the script, and backlog #1146, which holds the other two suites, takes it up.

**Flagged lines.** Both halves: this branch loosens nothing.

**Thrashing or prose floor?** Neither: this is the first round.
