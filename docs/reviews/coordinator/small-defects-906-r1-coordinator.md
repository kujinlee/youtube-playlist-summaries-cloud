# Backlogs #906 and #1136: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: small-defects-906
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: what a case that no longer races the clock still sees
    disposition: fixed
    summary: "The poke case of backlog #627 sees only a wait by thread.join; a planted wait of 2 s passes."
  - id: CX1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: what a case that no longer races the clock still sees
    disposition: fixed
    summary: "A stop signal that was sent and is not yet obeyed is not seen."
  - id: CX1-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the guard against a clock in the suite
    disposition: fixed
    summary: "The guard takes a restoration of another name, a tuple target and a second sleep under an exempt name."
  - id: CX1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the refusals about the docs folder
    disposition: fixed
    summary: "In a docs folder without write permission the refusal prints a copy command that fails."
  - id: CL1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: what a case that no longer races the clock still sees
    disposition: fixed
    summary: "Six converted cases no longer check how long a bound is; six planted defects pass."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the growth row
    disposition: fixed
    summary: "The row holds fewer seconds than the gate asks."
  - id: CL1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the snapshot line of regen-pages.py
    disposition: fixed
    summary: "A page that failed does not repeat its snapshot line."
  - id: CL1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what a case that no longer races the clock still sees
    disposition: fixed
    summary: "The replay case of backlog #748 waits on the port and fails when the end is slow."
  - id: CL1-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the refusals about the docs folder
    disposition: fixed
    summary: "The same as CX1-4, and an unreadable docs folder is called a missing file."
```

Codex and Claude on 4f9a582f2: both NOT CONVERGED. Nothing was found wrong in production code but the two refusals and the lost line.

**CX1-1, CX1-2, CL1-1: one loss, three ways.** A case that stopped measuring time also stopped seeing how long a wait is. The repair records what the production code asks for (the timeout of a wait, the target of a signal) and compares that. Each of the six plants of CL1-1 and the wait of CX1-1 was green before the repair and is red after it, by the case named. A wait of a kind nobody records is caught by a ceiling of 1 s against a planted 2 s, and the case says so.

**CX1-3.** The guard is a net for the common mistakes. Its docstring lists the spellings it does not see.

**CX1-4 and CL1-5, fixed** in gen-features-page.py, with no copy command. goal-tree.py takes the same words from the same function.

**Added by the coordinator, 6e0de4d45:** under Python 3.12, which CI runs, goal-tree.py ended in a traceback for an unreadable docs folder and the suite of gen-features-page.py in an error, because Path.is_file raises there before 3.14. Both use os.path.isfile; both suites are green on 3.12 and 3.14.

**CL1-2, CL1-3 and CL1-4, fixed.**

**Merged in:** the repair of explain wave 4's CI run (85386b85a), and the two new case names of backlog #1136 in wave 3's list, which that run would have refused.
