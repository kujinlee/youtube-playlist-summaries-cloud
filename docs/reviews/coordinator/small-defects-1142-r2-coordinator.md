# The explain wave checker reads a path with a space (backlog #1142): round 2 ruling (coordinator)

REVIEW GAP: claude — alternation: round 2 is the Codex half alone.

```yaml
round: 2
fixes_nontrivial: false
subject: small-defects-1142
halves:
  claude: gap
  codex: ran
findings:
  - id: CX2-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: a page of an earlier run
    disposition: filed
    summary: "An old page at the printed path is taken for the page of this run."
  - id: CX2-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the port after teardown
    disposition: declined
    summary: "A port released after the deadline passes, which master reported as held."
  - id: CX2-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the plan marker
    disposition: declined
    summary: "A recorded plan passes beside a malformed record that names another plan of the same file name."
  - id: CX2-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the words
    disposition: fixed
    summary: "The docstring and a row say every wrote line has a note; the fragment line has none."
```

Codex on 53fee5ca9: NOT CONVERGED, three findings filed as Blockers and one Minor. **Ruled: converged.** None of the three is a Blocker of this branch.

**CX2-1, lowered to Minor and filed as backlog #1150.** True, and older than this branch: `fetch_under_root` at origin/master also asks only `Path(page).is_file()`, so in a folder without a space the same trial is MET there. Master refused Codex's trial only because it cut the path at the space, which is the defect this branch repairs. The trial needs a component that ships a built page; `docs/marketplace/components.json` names no `.html` file.

**CX2-2 and CX2-3, declined: not of this branch.** Both are the behaviour of small-defects-joint, which this branch starts from, and both were accepted there as intended changes with their reasons (rulings of `small-defects-joint`, flagged ids 7e2a18af52ac, c103a75293a5, 63894ade3bc9). Codex says so itself of the second.

**CX2-4, fixed in the words.** The docstring and row 1083 now name the fragment line, which this reader is never given.

**The bet holds:** no Blocker and no Major stands.

**Thrashing or prose floor?** Neither: nothing came from round 1's fold.
