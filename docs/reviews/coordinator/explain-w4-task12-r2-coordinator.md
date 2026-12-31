# Explain wave 4, Task 12 (the conventions page): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w4-task12
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the conventions page
    disposition: fixed
    summary: "The page sends its reader to a skill file that a new project does not receive, to learn how to answer a question."
  - id: CX2-2
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the conventions page
    disposition: fixed
    summary: "A question with a right name and no choices does not stop the build, and the page says that it does."
  - id: CX2-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the rule of the conventions page
    disposition: fixed
    summary: "The rule passes an unquoted star as a word, where a shell expands it and the pasted example fails."
  - id: CX2-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the conventions page
    disposition: fixed
    summary: "A tracked question keeps the folder too, so .gitkeep is needed only while there are none."
```

REVIEW GAP: claude — alternation

Codex on d17dc7125: NOT CONVERGED, no Blocker.

**CX2-3, fixed by running the example, not by one more refusal.** Rounds 1 and 2 found the same cause twice: the rule took the example apart and ran its own reading of it. It now pastes the whole block into a shell in the scratch project, and the first command that fails ends it. The code that split the example into words is gone, and round 1's refusal with it. Two mutations of that code and round 1's one retired with it; one came, on a command that fails before the last. One case runs six blocks: a comment, a line continuation, a `*`, a failing last command, a failing first command, an open quote.

**CX2-1 and CX2-2 come from sentences that round 1's fold added.** The page now shows the answer's form itself, and has two rows for a question file: one that stops the build, one that does not.

**CX2-4, fixed by the words.**

**Is this thrashing?** One round so far has findings caused by the fold before it, in the page. A second one in round 3 would be, and would send the page to an architecture review.

**The two lines Codex calls a loosening** (efd402e621ef, 3f8bc8969376) belong to PR #831 and are answered in its round 6 ruling: both false.
