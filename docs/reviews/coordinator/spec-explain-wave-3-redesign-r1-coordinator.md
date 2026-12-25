# Explain plugin wave 3 spec, redesigned form: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: spec-explain-wave-3-redesign
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: owner-tables
    disposition: fixed
    summary: "Q2 says the page reports tree problems itself; it reports only the parser's, and says nothing of a doubly claimed area, a bad state or a missing for line"
  - id: CL-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: owner-tables
    disposition: fixed
    summary: "no table has the row for a backlog area no node claims, where the generator refuses and writes no page"
  - id: CL-3
    severity: High
    aim: deliverable
    fix_induced: false
    component: cuts
    disposition: fixed
    summary: "the new template must be declared in the component map and item 1 (c) needs a CI step; no cut names either"
  - id: CL-4
    severity: High
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "the text says eight done items were run; parts of items 2, 3, 5 and 6 were not run and carry no mark"
  - id: CL-5
    severity: High
    aim: deliverable
    fix_induced: false
    component: owner-tables
    disposition: fixed
    summary: "this repository's page is not rebuilt on every edit: the hook fires for its source files only and builds from master"
  - id: CL-6
    severity: Low
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "item 9 passes while the page still says the checker enforces the tree, which nothing does in a new project"
  - id: CL-7
    severity: Low
    aim: deliverable
    fix_induced: false
    component: owner-tables
    disposition: fixed
    summary: "Q2-A omits its exception for a node with a done line, and F22 tests a malformed one"
  - id: CL-8
    severity: Low
    aim: deliverable
    fix_induced: false
    component: citations
    disposition: fixed
    summary: "five present-tense sentences cite no row and three cite a row that shows less"
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: owner-tables
    disposition: fixed
    summary: "Q2-A and done item 7 (f) contradict each other on a node with a done line and no goal tree"
  - id: CX-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: owner-tables
    disposition: fixed
    summary: "Q2 says a project that keeps both files gets exit 0; an unknown node gives 1 and invalid JSON gives 2"
  - id: CX-3
    severity: High
    aim: deliverable
    fix_induced: false
    component: citations
    disposition: fixed
    summary: "four sentences are wider than the row they cite"
  - id: CX-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: owner-tables
    disposition: fixed
    summary: "Q4-A promises that every link leads to its page; item 5 does not check ids on the goals and goal-tree pages"
```

**Route: SPLIT.** The redesign's bet, written before this round, was that no untrue sentence about present behaviour
stands outside the facts table, and that one would escalate to a split. CL-1, CL-4 and CL-5 are such sentences. The bet
lost, and the route is not argued with.

What held is the facts table: the Claude half ran all 49 runnable rows and all 49 gave their pasted output. The Codex
half ran 37 of the 49 and says it did not run in full; the 12 rows it left out are among the 49 the Claude half ran.
Every untrue sentence is in the prose around the table.

How it is split:

| Subject | Holds | Hours in this document |
|---|---|---|
| `spec-explain-wave-3-page` (ships first) | the page builds and its Ask tray works in another project: cuts J, K and M | 12.5 |
| `spec-explain-wave-3-checkers` | the checkers answer in another project: cuts L and N, and questions Q1 and Q2 | 5.0 |

CX-1, CX-2, CL-1 and CL-7 are about the goal tree and the checker, so they go with the second subject. The rest goes
with the page, except the parts of CL-4 and CL-8 that name items or sentences of cuts L and N.

Two rules for the rewriting, beyond answering each finding:

- A sentence about present behaviour is in the facts table or it is deleted. It is not moved, reworded or cited.
- An owner's table has a row for each situation, and each cell is an outcome observed by a row, or says NOT RUN.

Question Q6 (how much of the wave ships) is not asked any more: the split answers it in the reversible direction, and the
owner approves each half on its own.

REDESIGNED → spec-explain-wave-3-page
REDESIGNED → spec-explain-wave-3-checkers
