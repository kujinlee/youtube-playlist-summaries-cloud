# Explain wave 5 Task 2 (backlog #1147): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w5-task2
halves:
  claude: gap
  codex: ran
findings:
  - id: CX2-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: _compose of gen-goals-page.py
    disposition: declined
    summary: "Run from a subfolder, a page root that is the project's own docs/explainers behind a symlink is followed; master refused it."
  - id: CX2-2
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the home folder case of gen-goals-page.py
    disposition: fixed
    summary: "The case of backlog #1092 runs each command in a home folder of its own, so it no longer sees that the second keeps the first one's file."
  - id: CX2-3
    severity: Minor
    aim: instrument
    fix_induced: true
    component: the three goals rules of check-explain-waves.py
    disposition: declined
    summary: "A field that is present but None or empty is taken as read."
  - id: CX2-4
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: write_page of gen-goals-page.py
    disposition: fixed
    summary: "When the page's path is a folder, the FAILED line says that the fragment is newer than a page, and there is no page."
  - id: CX2-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: write_page of gen-goals-page.py
    disposition: declined
    summary: "An error that is not an OSError leaves write_page as a traceback."
```

REVIEW GAP: claude — alternation

Codex alone, on 03629d24b: NOT CONVERGED, with two findings it calls Blockers. As ruled: no Blocker, no Major, five Minors, two of them fixed.

**CX2-1, its Blocker, declined.** The observation is right, and it is a bound that the owner of the rule states. `served_root` in `scripts/brief-compose.py` says that a link is refused only when the composer runs from the project's top directory, and that "run from a subdirectory, or with another root, it is followed" (backlog #783). Task 2 has the goals generator ask that one owner, from the caller's folder, as `scripts/gen-features-page.py` does. No gate of this repository runs the generator from a subfolder with such a link. To run the composer from the project's folder instead would give a relative page root two meanings in one run.

**CX2-2, its Blocker, fixed as a Minor.** The case's name is about `~`, and nothing in the program removes the file. But the earlier case would have seen it, and the observation costs one line.

**CX2-3, declined.** `w5_page_run` cannot give these values: `home`, `wrote` and `calls` are lists it makes, and where `page` is None so is `after`, which is told as "no page". `before` is None for a start with no earlier page, and the rule compares it with the start state.

**CX2-4, fixed.** The line calls a fragment newer than a page only where a page is a file.

**CX2-5, declined.** It needs an error injected into the program. A fault of our own code should show its traceback, and the docstring promises words for a build that failed, not for a fault in the code.

**The bet is won as ruled** (no Blocker and no Major). Codex's own count is against it, so the next round is told of both and asked to refute the two rulings.

**Flagged lines.** The absent data file is what the spec asks for, as in round 1. The three lines of the `~` case are CX2-2. The line on the composer's folder is CX2-1.

**Thrashing or prose floor?** Neither. CX2-3 and CX2-4 are in lines that the first fold wrote, both Minor; round 1 was the first round, so no two rounds in a row are of that kind.
