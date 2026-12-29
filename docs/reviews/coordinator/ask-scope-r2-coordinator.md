# The Ask answerer and secret files: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: ask-scope
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL2-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: repo_facts
    disposition: fixed
    summary: "A tracked file replaced on disk by a folder: git lists nothing for it, so the folder's files are readable."
  - id: CL2-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: readable
    disposition: fixed
    summary: "A served folder spelled in another letter case gets its untracked pages refused; the docstring says case is ignored."
  - id: CL2-3
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: texts
    disposition: fixed
    summary: "Thousands of untracked entries exceed the limit of a command line; the bounds do not say so."
  - id: CL2-4
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: no_run
    disposition: fixed
    summary: "After a git timeout the reader is told to install git or to commit."
```

REVIEW GAP: codex — alternation

Claude alone read `b8ca13f13`, with five real runs. NOT CONVERGED: no Blocker, one Major. Every accepted finding of round 1 held on its own input.
The coordinator read the text for each finding and repeated none of the runs.

**CL2-1: folded as proposed.** Each index name that is a real folder on disk joins the untracked list, submodules included, one entry each.
The main checkout has no such name today. The case is built with real git, because the old one handed the rule a list that git does not print.

**CL2-2: the sentence is folded, not the comparison.** The refusal is the safe direction, and folding letter case would open a neighbour folder on a file
system that keeps cases apart.

**CL2-3: folded as a bound.** The main checkout has 18 such entries; the failure is visible on the page.

**CL2-4: folded** in the wording proposed.

**A redesign was weighed:** a run that reads a clean copy of the commit needs no list of untracked files, so this class could not arise. It costs a copy of about
9,300 files for each commit asked about, and an answer would name paths in the copy. One narrow input with a one-line fix and no exposure does not pay for that.
Settled now, before round 3: if that round finds one more way past the list, the copy replaces the list.

Thrashing or prose floor? Neither yet: round 1 had no finding caused by a fix, so this is the first round that has them.
