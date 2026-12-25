# Text column of composed pages (backlog #1069): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: page-column
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: column-decision
    disposition: fixed
    summary: "a page that gets no switcher container gets no column either"
  - id: CX-2
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: column-decision
    disposition: fixed
    summary: "a page with its own column in a form the selector does not read is judged as having none"
  - id: CX-3
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: column-decision
    disposition: fixed
    summary: "an unused wrap rule counts as the page's column"
  - id: CL-1
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: column-decision
    disposition: fixed
    summary: "same as CX-1, found on other pages"
  - id: CL-2
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: column-decision
    disposition: fixed
    summary: "a rule that does not hold the page's text counts as the page's column"
  - id: CL-3
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: column-decision
    disposition: fixed
    summary: "a real column the selector cannot read gets a second one round it"
  - id: CL-4
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: column-decision
    disposition: fixed
    summary: "an unused wrap with no padding leaves no margin on a phone"
  - id: CL-5
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: self-test
    disposition: fixed
    summary: "three parts of the new code have no case"
  - id: CL-6
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: backlog-row
    disposition: fixed
    summary: "the counts in row 1069 and its account of what stays open are not right"
  - id: CL-7
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: page-repair
    disposition: declined
    summary: "the repair of the six-rounds page nests two columns"
```

NOT CONVERGED: three MAJOR faults, each found by both reviewers in one form or another.

**The rule after the fold.** A fragment has its own column when at least half of its text sits inside an element that has a fixed width
and automatic side margins. Otherwise the composer puts its own column (`ex-column`) round the content. The decision reads the
fragment's elements, not only its stylesheet, so an unused rule no longer counts (CX-3, CL-2) and a column on any element does (CX-2, CL-3).
It is taken apart from the text-style switcher (CX-1, CL-1). The composer no longer borrows a fragment's unused `.wrap`, which answers CL-4.

**On the pages we have.** 49 fragments: the old and new rule agree on all but one, the CI sweep page, which now gets the composer's column
instead of its own unused `.wrap`. One page that already had a column (2026-09-08, plan-mode question) is put back as it was.

**CL-7 declined.** In that page the `.wrap` blocks hold only tables. Its prose sat directly in `.shell`, which had no column, so
the repair is right there; the tables go from 840 to 816 px wide.

FOLD: coordinator — every finding names its fix, the scope is what they name, the anchors are resolved again, and round 2 is Codex's.
