# Explain wave 4 Task 7 (cut 4), the page names and links only what the project has: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w4-task7
halves:
  claude: ran
  codex: ran
findings:
  - id: CX-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: which pages count as present
    disposition: fixed
    summary: "A build that runs while the page runner rebuilds another page drops the link to it from this repository's page."
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the cases of cut 4
    disposition: fixed
    summary: "The case named our page is the same compares two pages of the new code (CL-2 too)."
  - id: CX-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the cases of cut 4
    disposition: fixed
    summary: "The goals case holds one link where the plan asks for four, and fails on features links as well."
  - id: CX-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the sentences that name another page
    disposition: fixed
    summary: "With no features page the open rows line still sends the reader to /features."
  - id: CX-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the docstring of goal-tree.py
    disposition: fixed
    summary: "The docstring says that the archive is linked, without the condition."
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: which pages count as present
    disposition: fixed
    summary: "Two spellings of a served page are not known as the page's home, so all its links stay."
  - id: CL-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: which pages count as present
    disposition: fixed
    summary: "Where several pages are built together the line about a dropped link is not shown."
  - id: CL-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the sentences that name another page
    disposition: fixed
    summary: "The answer about changes since a time names Refresh where there is no runner."
```

Codex NOT CONVERGED, Claude CONVERGED, both on 5223a021b. The fixes are f8d8b1177 and 82f2537f6, written by a new subagent.

**CX-1 and CL-3, one cause.** Where a runner is registered, a page that this runner builds counts as present: the pages are built at the same time and its file will be there. The list of those pages is the runner's own, read through `register_pages` of explainer-serve.py. Pages that no runner builds (here the archive) are judged by the file, as is everything in a project without a runner. The report of a build of several pages now repeats the line about a link left out.

**CX-2, CX-3 and CL-2.** The plan's four are one goals link for each node, so the fixture has four nodes. The case about our page holds literals for the order and the shared thread. A stored rendering from before the change was not wanted: it would go stale with each wording.

**CX-4, CL-4, CX-5, CL-1.** Fixed as proposed.

**Seen by the subagent and left:** (a) the guard in `main` still compares a named file by its resolved path, so an odd spelling of the home folder passes it: that is cut 1's guard; round 2 is asked to judge it; (b) gen-features-page.py has the same build-order gap for its own links, which is older than this change; (c) with EXPLAINER_SERVE_ROOT elsewhere a page of the runner may count as present and not be served; round 2 is asked to judge it.

**Loosening.** Not a loosening, both halves agree.

**For the sweep.** Three new mutations; this branch's growth is 104 s.
