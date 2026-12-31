# Explain wave 4 Tasks 9 and 10, the threads template and the command file: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w4-task9
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL3-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the refusal in a page runner's clone
    disposition: fixed
    summary: "The printed copy command names the runner's private clone, where a copy repairs nothing."
  - id: CL3-2
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the failure marker of regen-pages.py
    disposition: fixed
    summary: "The marker keeps the last 200 characters, so the two-line refusal lost its reason."
  - id: CL3-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the goal-tree command file
    disposition: fixed
    summary: "Some endings with exit 1 say nothing of CANNOT RUN, and an old tree was then shown as fresh."
  - id: CL3-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the goal-tree command file
    disposition: fixed
    summary: "A missing features file refuses the second command too."
  - id: CL3-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the refusal for a missing threads file
    disposition: fixed
    summary: "A folder at the threads file's path was called missing."
```

REVIEW GAP: codex — alternation

Claude on 048abcf1a: NOT CONVERGED, and the bet written before the round is lost: CL3-3 is an ending that led a reader to call an old tree fresh. The answer is a redesign, not a further sentence. Commits 8c61d53ea and d31ccf73e.

**One rule for freshness (CL3-3, CL3-4).** The command file no longer lists endings. The tree is fresh only if the last build printed one of the two "goal tree: snapshot" lines; without that line it is not, whatever the exit code or the words were. A new ending of the build cannot make the sentence false.

**A copy command only where a copy repairs it (CL3-1, CL3-2, CL3-5).** One helper answers whether a copy helps. In the runner's clone the refusal says what to merge, on one line that the marker keeps whole. A folder or a broken link is called what it is. The same helper serves the features and backlog files. A threads file that cannot be read ends in one line and exit 2, no longer in a traceback.

**Seen by the coordinator.** The whole diff was read. The five new cases were red on the old code and the two new mutations are killed by the cases they name, by the fold's report.

**Left as it is.** In the runner's clone the goals page, another script, names all its files in one refusal without saying which is absent. That is older than this subject.

**Is this thrashing?** Round 2's finding of a repair was in the mutations of the copy command; round 3's is in the runner's marker. They are different components, so no.

**Loosening.** None in this subject.
