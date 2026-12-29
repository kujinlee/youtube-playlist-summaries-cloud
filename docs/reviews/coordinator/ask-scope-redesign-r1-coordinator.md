# The Ask answerer's clean copy: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: ask-scope-redesign
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: texts
    disposition: fixed
    summary: "The stamp says uncommitted changes were not read, while the served page and the in-flight ledger are read as they are on disk. Same as CX-6."
  - id: CX-6
    severity: Major
    aim: deliverable
    fix_induced: false
    component: texts
    disposition: fixed
    summary: "Same as CL-1, and the prompt calls all of .claude refused where it is only absent from the copy."
  - id: CL-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: texts
    disposition: fixed
    summary: "The header and a docstring say no untracked file is in the copy; the ledger is one."
  - id: CL-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: without_copy
    disposition: fixed
    summary: "A failed reason is cut before the copy's path is taken out, so part of the path can stay."
  - id: CX-5
    severity: Major
    aim: deliverable
    fix_induced: false
    component: without_copy
    disposition: fixed
    summary: "A longer name that begins with the copy's path is changed too."
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: _write_inflight
    disposition: fixed
    summary: "A link at .claude itself is followed. Same as CL-6."
  - id: CL-6
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: _write_inflight
    disposition: fixed
    summary: "Same as CX-1."
  - id: CX-7
    severity: Major
    aim: deliverable
    fix_induced: false
    component: self-test
    disposition: fixed
    summary: "The case for a name that is not UTF-8 never looks at that file."
  - id: CL-7
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: self-test
    disposition: fixed
    summary: "A FIFO as the ledger and a tracked .Claude folder have no case. The other three lines stay without one, as the reviewer accepts."
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: clean_copy
    disposition: declined
    summary: "One blocked or very long disk operation is not cut short by the limit. Only the sentence about the limit is corrected. Same as CL-4 a."
  - id: CX-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: clean_copy
    disposition: declined
    summary: "A child of git that holds the pipe outlives the limit. Only the sentence is corrected. Same as CL-4 b."
  - id: CL-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: clean_copy
    disposition: declined
    summary: "Same as CX-2 and CX-3; the reviewer's own fix for the second is the sentence."
  - id: CX-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: remove_copies
    disposition: declined
    summary: "Removal goes by process id and name, so another folder of this user with such a name is removed. Only the sentence is corrected."
  - id: CL-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: remove_copies
    disposition: fixed
    summary: "A killed answerer's copy stays when its process id is in use again or TMPDIR changed: said in the docstring and the row."
  - id: CX-8
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: growth row
    disposition: fixed
    summary: "476 s is the price in the table, not the real growth: said in the row. Same as CL-8."
  - id: CL-8
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: growth row
    disposition: fixed
    summary: "Same as CX-8."
```

Both halves read `e455d90df`. NOT CONVERGED, no Blocker. Neither found a way to read a secret or an untracked file through the copy.
The coordinator read the code for each finding and repeated none of the runs. Before the round it ran the real CLI twice on made-up files:
the allowed files were read, five forbidden reads were tried and refused, and no copy was left.

**The bet of the decision log is lost in its second half.** It allowed two Majors; there are nine after joining the pairs. Its first half held.

**Declined, with the reason.**
- CX-2: a disk operation that hangs cannot be ended inside its own process. A worker process that is killed would add a mechanism to a design that was chosen
  for being small. The ledger is about 3 kB. A late copy already ends as a failure the reader sees.
- CX-3: `cat-file --batch` with lazy fetch off starts no child. Nobody but this user chooses the git on this path.
- CX-4: the name `ask-copy-<pid>-` is the answerer's own. A folder that carries this process's id was left by a dead process, so removing it is right.
  A foreign folder needs that exact name, in this user's own temporary folder.
In all three the text promised more than the code does, so the text is what changes.

Thrashing or prose floor? Neither: this is the first round of a new design, and no finding comes from an earlier fold of it.
