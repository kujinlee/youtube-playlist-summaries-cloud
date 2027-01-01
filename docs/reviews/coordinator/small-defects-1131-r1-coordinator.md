# Small defects 1131, 1132, 1135: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: small-defects-1131
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: whose page the home folder holds
    disposition: fixed
    summary: "Two projects that build their first page at the same moment both write it, and one page is lost without a word."
  - id: CX1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: whose page the home folder holds
    disposition: fixed
    summary: "A page composed again from its saved fragment loses the line that names its project."
  - id: CX1-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: a slash command read back
    disposition: fixed
    summary: "A command name typed by hand in its tags, with no message element, loses the tags."
  - id: CX1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: whose page the home folder holds
    disposition: fixed
    summary: "The page holds the absolute path of the checkout."
  - id: CL1-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: whose page the home folder holds
    disposition: fixed
    summary: "The same race as CX1-1."
```

Codex on 2a1002da2: NOT CONVERGED. Claude: CONVERGED, with one Minor that is Codex's first finding.

**CX1-1, CX1-2, CX1-4, CL1-1, fixed by one change of design** (239257139, 8c146bfd7, a622255a9). The page no longer names its project. A small file beside it, `goal-tree.project`, holds the main checkout's path. Every build of the home folder's page takes a lock on that file before the first thing it logs or writes, asks again whose page it is, and writes the file just before the page. A page composed again from its fragment keeps its owner, and the page can be passed on without a path in it.

**CX1-3, fixed** (b36679053). The message element is required: all 34 records of real transcripts that begin with one of these tags have it.

**Seen on the way, not of this change:** under a load of up to 188, the case of backlog #862 with an ask budget of 0.3 s, which allows 0.9 s, was the one red. It is a test that races the clock, the class of backlog #906.
