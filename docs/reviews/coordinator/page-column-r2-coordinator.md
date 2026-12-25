# Text column of composed pages (backlog #1069): round 2 ruling (coordinator)

```yaml
round: 2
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
    component: column-decision
    disposition: fixed
    summary: "a rule whose outer names match nothing still counts as the page's column"
  - id: CX-2
    severity: MAJOR
    aim: deliverable
    fix_induced: true
    component: column-decision
    disposition: fixed
    summary: "a later or stronger rule that removes the width is not seen"
  - id: CX-3
    severity: MINOR
    aim: deliverable
    fix_induced: true
    component: column-decision
    disposition: fixed
    summary: "text deeper inside a template counts as text on the page"
  - id: CX-4
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: page-repair
    disposition: declined
    summary: "the repaired CI sweep page also changes its words"
```

REVIEW GAP: claude — alternation

NOT CONVERGED: two MAJOR faults and one MINOR in the text scan that round 1's fold brought in.

**The rule after the fold.** The composer now weighs a fragment's rules as a browser does: the whole selector must match the element
and its ancestors, and for each property the winning rule decides (importance, the element's own style, ids, classes, tags, order).
What it cannot tell counts AGAINST a column: a rule in an `@` block, or with a pseudo-class, an attribute, `+` or `~`, can take a column
away and never give one. So a wrong answer now puts a second column round the first, a little narrower, and never leaves text at the
window's edge. Rules for paper or for a window of 900 px or less are left out.

**On the pages we have.** Old and new code give the same answer on all 138 page files under `docs/explainers/`: no page is recomposed.
42 mutations are bound to these cases; each goes red through the case it names.

**CX-4 declined.** The CI sweep page's words changed on purpose: the owner asked on that page, 12-25 09:55, which options are built, and
the status words and the new paragraph are the answer. The round 1 prompt's claim "only the container changed" was about the other pages.

**Thrashing?** No: this is the first round with findings caused by a fold. **Pre-committed:** if round 3 finds another fold-caused fault in
`column-decision`, no third reading of CSS is written; the architecture review decides whether a fragment must SAY it has its own column.

FOLD: coordinator — each finding names its fix, the scope is one function and its scan, anchors were re-resolved (125 manifests), and
round 3 is Codex's.
