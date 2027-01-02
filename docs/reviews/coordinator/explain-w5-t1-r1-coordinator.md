# Explain wave 5 Task 1 (backlog #1147, backlog #1150): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w5-t1
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: instrument
    fix_induced: false
    component: the sweep growth row of Task 1
    disposition: fixed
    summary: "The row holds 155 s and the eight new mutations cost 216 s; the check passes only because rows of PR #837 have room, and would be red once that request is merged."
  - id: CX1-2
    severity: Minor
    aim: instrument
    fix_induced: false
    component: written_by_run of check-explain-waves.py
    disposition: fixed
    summary: "On a file system that keeps whole seconds a page written by the run can be called not written."
  - id: CX1-3
    severity: Minor
    aim: instrument
    fix_induced: false
    component: written_by_run of check-explain-waves.py
    disposition: fixed
    summary: "An old page behind a symlinked folder has no state before the run, so one dated ahead is taken for a new one."
  - id: CX1-4
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the wave 5 spec
    disposition: fixed
    summary: "The Status line and the intro of section 9 still say that the corrections are not in the text."
  - id: CL1-1
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the wave 5 spec
    disposition: fixed
    summary: "Four sentences of the spec are no longer true: two in the Status line, one in section 3, the intro of section 9."
  - id: CL1-2
    severity: Minor
    aim: instrument
    fix_induced: false
    component: w4_copy of check-explain-waves.py
    disposition: fixed
    summary: "A copy of a wave 5 project calls itself wave 4."
  - id: CL1-3
    severity: Minor
    aim: instrument
    fix_induced: false
    component: backlog row 1150
    disposition: fixed
    summary: "The row calls three targets the ones that read such a page; there are more."
  - id: CL1-4
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the spend log
    disposition: fixed
    summary: "The build's end time is later than the commit that wrote it."
  - id: CL1-5
    severity: Minor
    aim: instrument
    fix_induced: false
    component: ci.yml, step W5-2
    disposition: fixed
    summary: "The comment gives a reason for the full history that holds only from a later task on."
  - id: CL1-6
    severity: Minor
    aim: instrument
    fix_induced: false
    component: written_by_run of check-explain-waves.py
    disposition: fixed
    summary: "An old page outside the folder, or behind a symlinked folder, has no state before the run."
```

Codex on dcbd94b3d: NOT CONVERGED, two Majors, two Minors. Claude on the same head: CONVERGED, six Minors. CX1-3 and CL1-6 are one fault, as are CX1-4 and a part of CL1-1.

**CX1-1, a Major, agreed.** The allowance counts the rows that a branch adds over `origin/master`. Today that takes in the rows of PR #837, which have room to spare. Once that request is merged only this branch's own row is left, and it is 61 s short. The row becomes 216 s. The Claude half ran the same check and read its pass as the answer.

**CX1-2, filed by Codex as a Major, ruled a Minor.** The fault was shown with an imitated clock of whole seconds. The Mac (APFS) keeps nanoseconds, and Linux takes a file's time from a clock tick of 4 to 10 ms, which the wait of 20 ms is longer than; the Linux part is reasoned by the Claude half, not measured. Where it does happen the answer is a false NOT MET, never a false pass. The docstring states this bound; no code changes for it.

**CX1-3 and CL1-6.** No world of today has a symlinked page root, and a page outside the root is refused already. The docstring states the bound, and the plan's Task 2 says which folder to pass, because its `w5-print-out` looks at a page in the home folder.

**The four sentences of the spec.** The plan told the builder to change no other sentence, so leaving them was right. The coordinator allows these four now.

**The bet is held:** no Blocker and two Majors as filed, one as ruled.

**Flagged lines.** All 52 "not a loosening".

**Thrashing or prose floor?** Neither: this is the first round.
