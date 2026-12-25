# Explain plugin wave 3, checkers spec: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: spec-explain-wave-3-checkers
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "the Before line of C2 leaves out the sound tree with neither file and counts two situations red that no row ran"
  - id: CL-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "a suite that lists every case as NOT RUN meets all four observations of C3"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: facts
    disposition: fixed
    summary: "F7 pastes 89 anchor headers and the reviewed head prints 90, same finding as CX-4"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: owner-tables
    disposition: fixed
    summary: "Q2 option B is wrong for two empty files, same finding as CX-3 with a second input"
  - id: CL-5
    severity: Low
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "the rule that turns the rows of Q2 into runs does not fit three rows; the Codex half graded one of them High as CX-1"
  - id: CL-6
    severity: Low
    aim: deliverable
    fix_induced: false
    component: staging
    disposition: fixed
    summary: "cut L may be built beside the page while its red cases and its plan wait for the page"
  - id: CL-7
    severity: Low
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "C3 (d) is declared a case of an instrument that runs no mutations"
  - id: CL-8
    severity: Low
    aim: deliverable
    fix_induced: false
    component: cuts
    disposition: fixed
    summary: "the Files column does not name the file that pins the mutation counts"
  - id: CL-9
    severity: Low
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "Q5b option A promises that nothing is written outside the scratch folder and no item checks it"
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "C2 asks for a run in a fresh world of the situation that is about this repository"
  - id: CX-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "an answers file that is valid JSON of the wrong shape is refused today and no situation tests it"
  - id: CX-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: owner-tables
    disposition: fixed
    summary: "Q2 option B gives exit 1 for an empty threads file and the checker exits 2"
  - id: CX-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: facts
    disposition: fixed
    summary: "F7 pastes 89 headers and the reviewed head prints 90; the Codex half graded this High by the letter of its brief"
```

**Route: fold.** Both halves ran every fact row they could, and the present-behaviour facts held: one number moved, by
one, because the split commit itself added a document with an anchor. CX-4 is graded Low here for the reason the Claude
half gives: the exit codes the row is cited for did reproduce.

The findings lie almost all in the done items, which must be able to fail. What the fold must do:

- **C2.** One run for each situation, listed as its own numbered table with today's exit code, the expected exit code and
  the name the output must hold. The situation about this repository leaves C2; C4 (c) covers it. Add the refusals that
  exist today and that no situation tests, found by reading every refusal in `check-features.py` that concerns the two
  files, not only the one CX-2 names (CL-1, CL-5, CX-1, CX-2).
- **C3.** A lettered observation that bounds the list: the exact names that may be NOT RUN are written in the instrument,
  and named cases must run (CL-2). A lettered observation that the suite leaves no file behind (CL-9). The mutation
  observation is made by the existing CI sweep, and says so (CL-7).
- **F7.** The count is marked as one that moves with every anchored document, or the row pastes only what it is cited for.
- **Staging.** Cut L waits with the rest. It is 1.5 hours; an exception that needs its own plan costs more (CL-6).
- **Q2 option B** says what the two shipped files hold, and its cells follow from that (CL-4, CX-3). **CL-8** names the
  pin file.
