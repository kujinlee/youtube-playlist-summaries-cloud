# The early compaction warning and the one snapshot place: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: compact-warn
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: take_mark
    disposition: fixed
    summary: "A second mark left between the read and the unlink of the first is lost."
  - id: CL-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: .claude/hooks/run-hook.sh
    disposition: fixed
    summary: "A worktree made before this change has the registration but not the hook: an error at every call, no warning, and its capture goes to the old place."
  - id: CX-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: new_receipt
    disposition: fixed
    summary: "A kill between the new receipt and the move hides the good capture."
  - id: CL-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: new_receipt
    disposition: fixed
    summary: "Two orders in which a failure text overwrites a good capture."
  - id: CX-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: .claude/hooks/compaction-warn.sh
    disposition: fixed
    summary: "The shell filter looks only at the first glob result."
  - id: CX-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: main
    disposition: fixed
    summary: "An unexpected failure under --warn is printed to stdout (also CL-4)."
  - id: CX-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: .claude/hooks/compaction-warn.sh
    disposition: fixed
    summary: "The mark of an agent that ended slows every call for up to 30 minutes (also CL-6)."
  - id: CL-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: render_print
    disposition: fixed
    summary: "A later capture that was whole is said to have FAILED."
  - id: CL-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: take_mark
    disposition: fixed
    summary: "Four clauses have no case and no mutation."
  - id: CL-7
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: CLAUDE.md
    disposition: fixed
    summary: "The sentence on the earlier capture leaves out its 30 minute limit."
```

Both halves read `fe9c1a649`: NOT CONVERGED. All findings are accepted. A fresh agent folds them.

**CL-1: the compaction hooks run from the project folder.** The registration and the launcher already come from
`$CLAUDE_PROJECT_DIR`. The four compaction hooks take their file from there too, so the two can never disagree, and no git call is
needed to find it. The review proposed the main checkout by git lookup; this is the same place in this repository, and cheaper at
a hook that runs after every tool call. Where the variable is unset or not absolute, the launcher keeps what it does today.

**CX-1: no mark is removed that was not read.** Each mark gets a name of its own, or the reader claims it atomically first.

**CX-2 and CL-2 are one rule:** a whole capture is moved aside before anything that is not whole can take its place, in one function
called by every writer. The order must leave the good capture findable after a kill at any step.

**CX-5 and CL-6:** the shell may skip Python only where it can PROVE the mark is another agent's, which it can when the ids in the
mark's name do not occur anywhere in the payload. Where that is not provable, Python decides as now. The 30 minutes are stated.

**The two loosening answers of the Codex half.** `5d21e41be14b`: accepted, an earlier whole capture shown under its own time is what
backlog #1105 asks for. `973de92271a9`: not accepted as it stands. The deadline test must again have a hanging `gh` with a
descendant, or the fold names the case that has it.
