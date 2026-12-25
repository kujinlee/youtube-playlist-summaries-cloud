# Page column (backlog #1069): round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: page-column
halves:
  codex: ran
  claude: gap
findings:
  - id: CX-1
    severity: MAJOR
    aim: deliverable
    fix_induced: true
    component: css-reader
    disposition: fixed
    summary: "a width given by a custom property that resolves to 100% was read as a column"
  - id: CX-2
    severity: MAJOR
    aim: deliverable
    fix_induced: true
    component: css-reader
    disposition: fixed
    summary: "a comma inside :not() split the selector, so a rule that removes the width was missed"
  - id: CX-3
    severity: MAJOR
    aim: deliverable
    fix_induced: true
    component: css-reader
    disposition: fixed
    summary: "`! important` with a space was not read as important"
  - id: CX-4
    severity: MAJOR
    aim: deliverable
    fix_induced: true
    component: css-reader
    disposition: fixed
    summary: "hidden text, and a paragraph the browser closes early, counted as text in the column"
  - id: CX-5
    severity: MAJOR
    aim: deliverable
    fix_induced: true
    component: css-reader
    disposition: fixed
    summary: "`@media not print` and nested rules that remove the width were not read"
  - id: CX-6
    severity: MINOR
    aim: deliverable
    fix_induced: true
    component: css-reader
    disposition: fixed
    summary: "the logical longhand of a margin was not read"
```

REVIEW GAP: claude — alternation

**Thrashing, so Phase 6 ran.** Rounds 2 and 3 both carried findings the previous fold had caused, in one component: the code that read a page's CSS to
decide whether it has a text column. The architecture review (`docs/reviews/coordinator/architecture-review-2026-12-25-page-column.md`) says THRASHING
and that no further fold of that code ends it: each round finds another CSS spelling. **No round 3 finding is folded into the reader. All six are
answered by deleting it.**

**What replaces it.** A page says so itself: `has_column` is true when an element of the fragment carries the class `ex-column`. No CSS is read. A page that
does not say so gets the composer's column round whatever it brings, which at worst makes it narrower. A one-line rule of zero weight in every page centres
a marked element whose own rule is missing.

**What was marked.** 42 of the 49 tracked fragments, and the five generator templates. Seven fragments are unmarked and take the composer's column: the
CI sweep page never had one; two had theirs on `body`, and that rule is removed; one has seven containers and no single one round its text; three
have a "to ask" box outside their container. The review asked for the last four to be marked as well. A mark there would have left text at the window's
edge, which its own test 4 forbids.

**Checked in a browser** (Chromium, 1440 px, JavaScript on, commit 64961636a): all 49 fragments composed afresh, and the pages already under
`docs/explainers/`. No page composed afresh has a paragraph wider than 1300 px. Three already-composed pages do (the "to ask" box named above); each is put right
the next time it is composed.

**Tests.** Self-test 352/352. The 38 mutations of the reader went with it; 8 remain or are new, and all 8 go red through the case they name.

**Filed:** backlog #1078 and #1079, the bounds the architecture review lists. **Round cap:** round 4 is the 4th bug hunt, so from it on a finding is filed unless it
is a BLOCKER.

FOLD: coordinator — the architecture review names the change and its tests line by line, anchors were resolved again, and round 4 is Codex's.
