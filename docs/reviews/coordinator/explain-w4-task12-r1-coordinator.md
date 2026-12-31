# Explain wave 4, Task 12 (the conventions page): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w4-task12
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the rule of the conventions page
    disposition: fixed
    summary: "The rule runs the one command of the first example, so a block with another command that fails is accepted."
  - id: CX1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the conventions page
    disposition: fixed
    summary: "The page says that each answer has four texts, and asked is optional."
  - id: CX1-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the conventions page
    disposition: fixed
    summary: "The page says that without .gitkeep the asks folder is missing in every clone, and any tracked file keeps it."
  - id: CL1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the conventions page
    disposition: fixed
    summary: "Two projects of one computer replace each other's page when no page folder is named, and the page does not say so."
  - id: CL1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the conventions page
    disposition: fixed
    summary: "No Python version is named, and the one that comes with macOS ends in a traceback."
  - id: CL1-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the conventions page
    disposition: fixed
    summary: "The page asks for one file for each question and gives neither its name nor its form."
  - id: CL1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the conventions page
    disposition: fixed
    summary: "The page does not say that origin must be on GitHub."
  - id: CL1-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the conventions page
    disposition: fixed
    summary: "The warning that --done prints in the example, and the thread that stays in the earlier trees, are not told."
  - id: CL1-6
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the rule of the conventions page
    disposition: fixed
    summary: "The same as CX1-1, found by the other reader."
```

Both halves on 7ba0249e8: NOT CONVERGED, no Blocker. All findings folded in one commit.

**The rule.** The first example is now refused when its block holds another command; a comment line is allowed. One case, one mutation.

**The page** got a part "Before the first run" (the Python version and the page folder), the form of a question with an example, a row for a question file in the wrong form, GitHub in the row of `origin`, and what `--done` warns about.

**The version in CL1-2 was a guess, and wrong.** The reader proposed "3.10 or later". Run here under 3.10.6: `w4-plain-builds` NOT MET and `w4-served` NOT RUN, with a SyntaxError in page_chrome.py line 760 (syntax of 3.12). Under 3.12.9: four of four targets MET. The page says 3.12.

**The words about a changed default branch** follow the architecture review of 12-31: the reader writes the record itself.

**The overwritten page of CL1-1** is a known row, backlog #1131; the page now tells its reader how to avoid it, and the row stays open for the script.
