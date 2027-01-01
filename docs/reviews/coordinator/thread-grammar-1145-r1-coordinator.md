# A goal thread is read before it is stored (backlog #1145, first half): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: thread-grammar-1145
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: what --add accepts
    disposition: declined
    summary: "Two entries may claim the same refs; the page hangs the first and names the second as a problem."
  - id: CX1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: what --add accepts
    disposition: fixed
    summary: "An also field inside the thread names a node that does not exist, and the tree draws it."
  - id: CX1-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the thread grammar
    disposition: fixed
    summary: "A thread whose text is only spaces is read, and is empty on the page."
  - id: CX1-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: a parser that cannot be loaded
    disposition: fixed
    summary: "A SystemExit while the parser loads loses the entry, in silence with exit code 0."
  - id: CX1-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: a parser that cannot be loaded
    disposition: fixed
    summary: "The parser's script loads session-state.py again."
  - id: CL1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the words of the refusal
    disposition: fixed
    summary: "A refused thread in the ledger stops no build; only the tracked file does."
  - id: CL1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: a parser that cannot be loaded
    disposition: fixed
    summary: "The entry is kept only when --after and --done-when are none; docstring and row promise it always."
  - id: CL1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: a parser that cannot be loaded
    disposition: fixed
    summary: "The same as CX1-4."
  - id: CL1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what --add accepts
    disposition: fixed
    summary: "The same as CX1-2."
  - id: CL1-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the words of the refusal
    disposition: fixed
    summary: "The docstring's list of exit codes does not name the new refusal."
```

Both halves on 4d43f4ffe, both NOT CONVERGED. The refusal itself, the live threads, the cases and the eight mutations held in both.

**Where the fixes go.** The second half of the row was built at the same time on the branch `thread-grammar-b`, which contains this one. It moves the grammar into `check-features.py`, a small script that loads neither the page's script nor `session-state.py`. The fixes are made there, on the final shape.

**CX1-4, CX1-5, CL1-2 and CL1-3 have one cause:** `session-state.py` reads the grammar through the page's script. It will read it from `check-features.py`, which `--add` needs already for the names of the goals. What is left of the promise is said as it is.

**CX1-2 and CL1-4.** `--also` refuses a name that is no current node. The field inside the thread goes through the same check.

**CX1-3.** The rule belongs in the one parser, so that the tracked file obeys it too.

**CX1-1, declined.** Nothing is hidden: the page names the second entry and its reason, by the rule "the id that sorts first wins", which was chosen for this case. Which of two entries is the wrong one is not known when the second is written, and a refusal would lose the record of the work.

**CL1-1.** The sentence was mine, in the row and the brief. The body of the row says it right: the line stops the build once it is copied into the tracked file.

**Thrashing or prose floor?** Neither: this is the first round.
