# Explain plugin wave 5, the goals page: round 1 ruling on the draft spec (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w5-spec
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: G6
    disposition: fixed
    summary: "The words 'leaves a page behind' can be met by deleting a page that was served before; the rule must be that an earlier page keeps its bytes."
  - id: CX1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: G1
    disposition: fixed
    summary: "The closure command asks for equality with the subset, so a right build fails it; T1 leaves out the 13 missing lines."
  - id: CX1-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: section 1
    disposition: fixed
    summary: "The comparison denies backlog rows that the goals card and the goal tree show, and states the status and milestone rows too simply."
  - id: CX1-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: cuts
    disposition: fixed
    summary: "A ninth cut: the build order and absent pages; links to pages that were never built, and older pages without links to the new one."
  - id: CX1-5
    severity: Major
    aim: deliverable
    fix_induced: false
    component: G2
    disposition: fixed
    summary: "An older page, or a page with no cards, passes the item."
  - id: CX1-6
    severity: Major
    aim: deliverable
    fix_induced: false
    component: G3
    disposition: fixed
    summary: "One goal with documents only: a build that drops a second goal's documents passes."
  - id: CX1-7
    severity: Major
    aim: deliverable
    fix_induced: false
    component: G4
    disposition: fixed
    summary: "The ADR number named in T9 passes the item."
  - id: CX1-8
    severity: Major
    aim: deliverable
    fix_induced: false
    component: G5
    disposition: fixed
    summary: "A link to the wrong card passes, because /goals answers 200."
  - id: CX1-9
    severity: Major
    aim: deliverable
    fix_induced: false
    component: G7 and G8
    disposition: fixed
    summary: "A suite that crashes with exit 2 passes G7; any difference the plan lists passes G8."
  - id: CX1-10
    severity: Major
    aim: deliverable
    fix_induced: false
    component: question 2
    disposition: fixed
    summary: "The recommendation cites a decision the owner did not take: wave 3 chose the library only."
  - id: CX1-11
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the hours
    disposition: fixed
    summary: "Twelve build runs are read as twelve tasks, and the work left out is named only among the risks."
  - id: CX1-12
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: words
    disposition: fixed
    summary: "Node, goal and thread are not used in the sense of CONTEXT.md."
  - id: CL1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: G1
    disposition: fixed
    summary: "As CX1-2."
  - id: CL1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: cut D
    disposition: fixed
    summary: "Moving the page leaves SERVED_ROOT_PAGES in explainer-serve.py behind; a failed rebuild would not show on the page."
  - id: CL1-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: G5
    disposition: fixed
    summary: "Pages built before the goals page hold no link to it until they are built again."
  - id: CL1-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: cuts
    disposition: fixed
    summary: "As CX1-4: the goals page links to a goal tree that does not exist."
  - id: CL1-5
    severity: Major
    aim: deliverable
    fix_induced: false
    component: section 1
    disposition: fixed
    summary: "As CX1-3, and the links to topic pages are missing from the table."
  - id: CL1-6
    severity: Major
    aim: deliverable
    fix_induced: false
    component: pull requests
    disposition: fixed
    summary: "A pull request merged with a merge commit is not seen, and the card says there is none."
  - id: CL1-7
    severity: Major
    aim: deliverable
    fix_induced: false
    component: G4
    disposition: fixed
    summary: "As CX1-7, and the item fails a right page that names the standard folders."
  - id: CL1-8
    severity: Major
    aim: deliverable
    fix_induced: false
    component: question 2
    disposition: fixed
    summary: "As CX1-10; neither check has an owner."
  - id: CL1-9
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the hours
    disposition: fixed
    summary: "The owner reads 11 to 14 hours without the work that the record leaves out."
  - id: CL1-10
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: G6
    disposition: fixed
    summary: "No row for a nearly right header, nor for a project with no commit."
  - id: CL1-11
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: G3
    disposition: fixed
    summary: "git log --follow can name a pull request that never touched the document."
  - id: CL1-12
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: cut E
    disposition: fixed
    summary: "The first-page failure has two forms."
  - id: CL1-13
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: words
    disposition: fixed
    summary: "State words that are not the page's."
  - id: CL1-14
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: G3, G7, cut G
    disposition: fixed
    summary: "Three done items are looser than they read."
```

Both halves on 731a46bef: NOT CONVERGED. They found the same seven defects without seeing each other.

**Checked by the coordinator.** `check-shipping-sets.py` returns 1 when anything is outside or missing. `SERVED_ROOT_PAGES` in `explainer-serve.py` holds three pages and not the goals page. `xview_html` in `gen-goals-page.py` never asks whether the other page exists. The wave 3 checkers spec is approved with answer A to its Q1, the library only. The rest rests on the reviewers' runs.

**CX1-1, lowered from Blocker to Major.** G6's heading says that no page is written, and nothing in the spec asks for an old page to be removed. But the FAILS IF line can be read so, and the rule of wave 4 is the right one: an earlier page keeps its bytes.

**CX1-10 and CL1-8** matter most for the owner: question 2 told them that an approved spec already takes care of both checks. It does not. The option must say so, and a row owns the work.

**CL1-6, the cheaper fix.** The card says what it counts instead of saying that there are none. Reading merge commits is a change of its own and gets a row.

**Left to the fold's author:** whether the corrected table still carries the recommendation of question 1. If it does not, the recommendation changes.

**Thrashing or prose floor?** Neither: this is the first round.
