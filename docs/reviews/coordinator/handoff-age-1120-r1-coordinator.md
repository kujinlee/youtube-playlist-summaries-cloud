# The handoff's age and the summary's text (backlog #1120, #1119): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: handoff-age-1120
halves:
  claude: ran
  codex: ran
findings:
  - id: CX-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: handoff line
    disposition: fixed
    summary: "The line says that no merge is newer although it read only part of the history: 300 commits, or a shallow clone."
  - id: CX-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: handoff line
    disposition: fixed
    summary: "The newest one is the first in the chain, not the one with the latest time."
  - id: CX-3
    severity: High
    aim: deliverable
    fix_induced: false
    component: handoff line
    disposition: fixed
    summary: "Finding the main checkout can take the whole bound twice, so the mode ran 7.5 s, not 4 s."
  - id: CX-4
    severity: High
    aim: deliverable
    fix_induced: false
    component: handoff line
    disposition: declined
    summary: "A commit in the file's own second is counted as newer, which git's whole seconds cannot show."
  - id: CX-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: handoff line
    disposition: fixed
    summary: "The case of the shared bound does not hold the two calls that find the main checkout."
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: summary text
    disposition: fixed
    summary: "A closed stdout now costs the whole capture, since the text is printed first."
  - id: CL-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: summary text
    disposition: fixed
    summary: "A snapshot stopped at the boundary hook's 15 s loses the text, and the row's check does not allow for it."
  - id: CL-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: summary text
    disposition: fixed
    summary: "The text asks the summary to state an absence it cannot know, and a subagent may take its brief for the owner's words."
  - id: CL-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: handoff line
    disposition: fixed
    summary: "The bounds do not name a commit made before the file was written and landed after it."
  - id: CL-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: handoff line
    disposition: fixed
    summary: "The bound leaves out up to 1 s in which the output of a killed call is read."
  - id: CL-6
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: handoff line
    disposition: fixed
    summary: "Four wrong edits together pass every case."
```

Both halves read `36052ff6e`. Claude: CONVERGED, six Minors. Codex: NOT CONVERGED, one Blocker, three Majors, one Minor.

**CX-1, fixed.** Codex showed it in a scratch repository: a newer commit under 300 with older times, and a clone cut off at its tip. Neither shape has been seen here (the Claude half found no inversion in the last 600 commits), but the row's own rule is that the line never says "no merge" about what it did not read. The line now says how many commits it read whenever it found none newer, and "or more" whenever the reading may be cut short.

**CX-2, fixed.** The one with the latest time is named; of two with the same time, the first in the chain.

**CX-3 and CX-5, fixed.** `find_main` makes two git calls only where `REGEN_MAIN_CHECKOUT` is set, which no session start has. The bound is stated for all calls, so it holds for all: the search for the checkout and the log share it, and the case drives both forms. **CL-5** states the extra second.

**CX-4, declined.** The docstring says it ("a commit in the file's own second counts as newer") and a case holds it. The choice is the safe one: the reader looks once more, and a true merge is not hidden.

**CL-1, fixed.** The capture is worth more than the text: a print that fails is passed over.

**CL-2, fixed in the row, not in the code.** `check-compaction-boundary.py` merged today and is not touched for a case that the snapshot's own 13.5 s bound makes rare. The check of five compactions counts only those whose snapshot was written.

**CL-3, fixed.** The text says "shows none", not "there is none", and tells a subagent whose words its brief holds.

**CL-4, fixed** in both lists of bounds. **CL-6:** three of the four edits get a case; the flush stays without one.

The fixes go to a fresh agent, since they change code in several places. Round 2 goes to Codex.
