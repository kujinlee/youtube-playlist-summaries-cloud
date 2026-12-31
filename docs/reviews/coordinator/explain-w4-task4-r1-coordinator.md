# Explain wave 4 Task 4, the missing-input rows and the command and conventions targets: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w4-task4
halves:
  claude: ran
  codex: ran
findings:
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the comparison with the spec's table
    disposition: fixed
    summary: "A changed input cell, swapped page headings or changed words in the spec's table can pass the comparison (CL-2 too)."
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the control for a row's word
    disposition: fixed
    summary: "A row's word found in the scratch folder's path makes a right product fail."
  - id: CX-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the follower of the command file
    disposition: fixed
    summary: "A command that a refusal names may itself fail and the target is still MET (CL-4 too)."
  - id: CX-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the follower of the command file
    disposition: fixed
    summary: "A trailing shell comment is passed to the program as arguments (CL-3 too)."
  - id: CX-5
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the conventions rule
    disposition: fixed
    summary: "A thread with another relation or reference and the same last words passes for the example."
  - id: CX-6
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the conventions rule
    disposition: fixed
    summary: "The patterns refuse Markdown that the specification allows, and claim to know the rules' content."
  - id: CL-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the words a command file may not hold
    disposition: fixed
    summary: "A port written with a capital, in backticks or as a port number is not caught."
  - id: CL-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the follower of the command file
    disposition: fixed
    summary: "No case holds that the follower ends when the named command fails."
```

Both halves on d2c1f6706. No Blocker. The fixes are 874849452 and e0c41213c, written by a new subagent, all in scripts/check-explain-waves.py. The verdicts of all nineteen targets are what they were: eleven MET, eight NOT MET.

**CX-1 and CL-2, one finding.** The heading and every cell of the thirteen rows are literals in the case; the spec and the records are each compared with them.

**CX-2.** The scratch paths, as given and as resolved, are taken out of the output before a word is looked for, in the control and in the damaged run.

**CX-3 and CL-4, one finding.** The named command must be the next one run and must exit 0.

**CX-4 and CL-3, one finding.** Comments are dropped as a shell drops them, and an unquoted `*` or `~` is refused. The fix proposed in the findings (shlex with comments) was wrong: it also cuts a `#` inside a word. The characters `?`, `[` and `{` are passed as they are, and the docstring says so.

**CX-5.** Relation, references and the whole description are compared under the goal, in the form in which the goal tree prints them. The fields `also` and `waits on` are not on that line and are not compared.

**CX-6.** A table row without a space and `1)` pass. What the four rules say is not checked by the pattern, and the message says so.

**CL-1.** Every spelling named in the finding is refused; "report 3" and "supports 2" pass.

**CL-5.** Two cases.

**Loosening.** The wider Markdown of CX-6 accepts texts that these new, not yet merged targets refused; no gate on master is loosened.

**For the sweep.** Four new mutations; this branch's growth is 243 s.
