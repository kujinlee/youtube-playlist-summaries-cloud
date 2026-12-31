# Explain wave 4 Task 5 (cut 2), the question box on a first page: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w4-task5
halves:
  claude: ran
  codex: ran
findings:
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the composer loaded in this process
    disposition: declined
    summary: "Loading the composer in the parent process has no time limit."
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the composer loaded in this process
    disposition: declined
    summary: "A composer that fails to load after its own run succeeded stops the page."
  - id: CX-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the cases of cut 2
    disposition: fixed
    summary: "The case for a composer that will not load ends the suite in place of failing under its name (CL-4 too)."
  - id: CX-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the note on a missing seed page
    disposition: fixed
    summary: "With no seed page the reason tells the reader to use the file that is absent (CL-2 too)."
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the cases of cut 2
    disposition: fixed
    summary: "The time-limit case also passes when the second run gets a full limit of its own."
  - id: CL-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the docstring of write_page
    disposition: fixed
    summary: "The docstring says that a fresh clone has nothing to lift a box from."
```

Both halves on e37334660. No Blocker. The fixes are ca41d1c73, written by the coordinator, so round 2 is Codex's.

**CX-1, declined.** The composer is a file of this repository that defines functions and imports the standard library; loading it does no input or output that can wait. The process loaded it here before this change too (`_has_tray`, after every run that succeeds), and the other page generators do the same. The trial needed a delay put into the loader by hand. A child process for a file read would add more waiting than it could save. The second part, that the reason then says "did not finish", is true of the two runs together and the note names the second one.

**CX-2, declined.** In that state the child has just loaded and run the same file with the same interpreter, so a load that fails in the parent a moment later means that the file was changed in between. The code is older than this change. The next build repairs it, and the page that was there stays, since the page is written by a rename at the end.

**CX-3 and CL-4, one finding.** Fixed: the case records what the call raised and compares it. With the guard narrowed to `except Exception` the suite says 1164 of 1165 and names this case.

**CX-4 and CL-2, one finding.** Fixed in `brief-compose.seed_retry`, the one place that the page generators share: the note now ends with "put that file back, then build the page again".

**CL-1.** Fixed: the second limit must be shorter by the time that the first run took. With the limit started again after the first run, this case alone goes red.

**CL-3.** Fixed.

**Loosening.** Not a loosening, both halves agree.

**For the sweep.** The new cases add about 4 s to each run of the goal tree's suite; the growth log prices entries, not suites. The pull request of Task 2 raises the number of shards (backlog #1134), which leaves room for it.
