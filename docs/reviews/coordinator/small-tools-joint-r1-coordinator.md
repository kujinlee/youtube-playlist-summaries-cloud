# The small-tools branch (backlog #1144, #1145, #1058): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: small-tools-joint
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: what --add stores
    disposition: fixed
    summary: "An entry under a goal without a heading in the threads file is stored without a word, and the page leaves it off."
  - id: CX1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the thread grammar
    disposition: fixed
    summary: "A reference number of more than 4,300 digits ends the check in a traceback that names no line."
  - id: CX1-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: what --add stores
    disposition: fixed
    summary: "When check-features.py exits with 0 at load, --add stores nothing, says nothing and returns 0."
  - id: CL1-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the words
    disposition: fixed
    summary: "The module docstring of check-features.py does not say that every line of the threads file is read, or that a file without a goal passes."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the words
    disposition: fixed
    summary: "The docstring of refs_problem leaves out three harms that an old git names and git refs verify passes."
  - id: CL1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the thread grammar
    disposition: declined
    summary: "A PRIORITY line inside a goal is reported twice, with two reasons."
```

Both halves on d6bc52cc9: Codex NOT CONVERGED, Claude CONVERGED. `scripts/check-plan-code.py` and backlog #1143 were not the subject: they have a round of their own.

**CX1-1, fixed by saying it, not by a refusal.** The goal is a node of the tree, so the entry is right, and its heading in `docs/goal-threads.md` often lands with the work itself: a refusal would stop work from being registered before it starts. `--add` stores the entry and says at once that the page leaves it off until the heading is there. The page goes on reporting it.

**CX1-3, fixed.** The round of backlog #1145 had accepted this because no script here exits at load. A command that stores nothing and returns 0 is the wrong answer whatever the cause, and the same few lines also turn the traceback that the Claude half saw on a syntax error into CANNOT RUN with exit 2.

**CX1-2, fixed.** Nobody will write such a number, but the promise is that every bad line is named, and keeping it costs one line.

**CL1-3, declined.** The reviewer asks for no fix: the line is refused, and both reasons name its number.

**Flagged lines.** Codex answers six with a finding. They belong to the seven branches under this one (PR #835): the port that is released while a connection attempt times out, and the damaged record that names another plan. Both were ruled there. The Claude half names one on this branch: with git older than 2.47 a page is now built where none was, which is what backlog #1144 asks for.

**Thrashing or prose floor?** Neither: this is the first round.
