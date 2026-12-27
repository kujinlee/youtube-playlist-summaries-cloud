# Explain wave 3 Task 3: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w3-task3
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "whether the old page has a tray is read once before the compose; a tray page that arrives during it is replaced by one without"
  - id: CX-2
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "the printed copy command fails from a subfolder"
  - id: CX-3
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "an old page that is not UTF-8 and shows no marker is taken as seen to have no tray"
  - id: CX-4
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "the output folder is made outside the guarded part, so a failure there is a traceback"
  - id: CX-5
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "the test boxes share bytecode checked by time and size only"
  - id: CX-6
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.json
    disposition: declined
    summary: "the composer-folder mutation makes two changes at once"
  - id: CL-1
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "--out=~/x.html writes into a folder named ~ and reports success"
  - id: CL-2
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "same subject as CX-1"
  - id: CL-3
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "same subject as CX-2; it also fails at the top when docs/ is missing"
  - id: CL-4
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: declined
    summary: "a page that is a symlink is replaced by a plain file"
  - id: CL-5
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: declined
    summary: "a killed run leaves its private folder, which an exact URL can reach"
  - id: CL-6
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "the words case checks 22 of 45 slugs under a name that claims all"
  - id: CL-7
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "two faults end in a traceback: the output folder is a file, and no --out with a faulty composer"
```

**CX-1 and CL-2.** The existing page is read again directly before a page without a tray is put in place, and that read and every rename of the
page happen under one lock on the page's folder. The compose itself stays outside the lock.

**CX-2 and CL-3.** The plan dictates the relative command, so the plan's text is what was wrong. Backlog #1077 gets the correction.

**CX-3 is accepted although a tray page written by the composer is always UTF-8.** The function's own rule is that only a page SEEN to have no tray
may be replaced, and a page that does not decode was not seen.

**CX-5 is lowered to MINOR.** Codex showed the mechanism with a file made for it; Claude's half read every case and found none that can meet it
(same size and same second). The fix is one argument, a cache checked by the source's hash, so it is made.

**CX-6 is declined.** Claude's half ran both edits: each alone passes the suite, because the root is made absolute before the composer runs, and the
two together turn the named case red. The mutation tests the behaviour in its name; neither half alone is a fault a user could meet.

**CL-4 is declined.** Replacing a file by a rename replaces a link; no tray is lost and the page is where it was asked for. A folder that is a link,
the setting in use, is unaffected. The function's note will say it.

**CL-5 is declined.** The name is random and unlisted, the server answers this machine only, and the folder holds a copy of the same page. Removing old folders
at the next build could remove a live run's. The function's note will say it.

**CL-7, second half, is declined within the finding:** with no `--out`, a composer that will not load leaves no page name to report, no page is touched, and
the backlog generator answers the same way. Only the folder half is fixed.

**The area refusal after the copy is not a finding.** Both halves say so: the approved spec records it (F51) and leaves it to the checkers.
