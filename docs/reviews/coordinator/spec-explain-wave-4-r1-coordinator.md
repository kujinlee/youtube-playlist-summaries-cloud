# Explain plugin wave 4, the goal tree: spec, round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: spec-explain-wave-4
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: command
    disposition: fixed
    summary: "The shipped command file is our own live command; as cut it stops rebuilding our page."
  - id: CL-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: cuts
    disposition: fixed
    summary: "Moving the page root turns a case of regen-pages.py red, and no cut names that file."
  - id: CL-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: questions
    disposition: fixed
    summary: "Question 1 prices the runner at 14 components and 8.75 h; past this wave it is 4 and 3.0 h (also CX-6)."
  - id: CL-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: facts
    disposition: fixed
    summary: "F19 counts 30 and 7 lines; both reviewers count 89 and 18 (also CX-5)."
  - id: CL-5
    severity: Major
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "No done item observes the conventions page or cut 8."
  - id: CL-6
    severity: Major
    aim: deliverable
    fix_induced: false
    component: cuts
    disposition: fixed
    summary: "Mutation entries, the CI step of the wave and shipping-sets.json are neither named nor priced."
  - id: CL-7
    severity: Major
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "The world never sets the page root, so P2 b contradicts itself."
  - id: CL-8
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: facts
    disposition: fixed
    summary: "Three rows of the table of inputs are in no facts row (also part of CX-7)."
  - id: CL-9
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: facts
    disposition: fixed
    summary: "The 5.75 h is not in F1 but in the inventory."
  - id: CL-10
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "The since request answers 200 when it is refused too."
  - id: CL-11
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "P4 wants a refusal message of rows that build (also CX-1, Major there)."
  - id: CL-12
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "Git cannot track an empty asks folder (also CX-3, Major there)."
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "P6 passes over zero links and P7 over an empty command file."
  - id: CX-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: facts
    disposition: fixed
    summary: "F13 and F21 need a fresh snapshot; plain --print replays the last one."
  - id: CX-7
    severity: Major
    aim: deliverable
    fix_induced: false
    component: facts
    disposition: fixed
    summary: "Some sentences about today cite a row that does not show them."
  - id: CX-8
    severity: Major
    aim: deliverable
    fix_induced: false
    component: facts
    disposition: fixed
    summary: "The opening says every row was run with a stand-in; F3, F8 and F20 say otherwise."
```

Both halves read `0e91ee0dd`. NOT CONVERGED, both. They agree, each on its own, on six points: CL-3 with CX-6, CL-4 with CX-5, CL-11 with
CX-1, CL-12 with CX-3, CL-8 with part of CX-7. The coordinator read the text for every finding and re-ran none of the commands.

**CL-1: folded as proposed.** The shipped text runs the plain command and, when that is refused with the name of a command, runs the
one it names. P8 gains the observation that following the file here rebuilds the served page.

**CL-3: folded, and the question is put again on the right figures.** 3.0 h for the runner against 1.5 h for cut 1 is a much closer choice
than 8.75 against 1.5. So the fold first RUNS the runner once in a world, to say what option A would really give, and then says
which answer it recommends and why. The recommendation may change.

**CL-2, CL-6: folded.** The files and the work are named and priced, and the total and the range are added up again.

**CX-2: folded.** P6 states the order of building and the number of links; P7 runs what the file says and reads the tree.

**CX-4: folded** though the Claude half counted F13 and F21 as reproduced: a facts row states the command that gives its output.

**CX-8, "can never be answered": folded** as: in a project without that nightly run the lines say nothing true.

All findings are first-draft defects; none comes from a fix.
