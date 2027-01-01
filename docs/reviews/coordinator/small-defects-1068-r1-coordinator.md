# Delete hook: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: small-defects-1068
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the reader of a shell's text
    disposition: fixed
    summary: "A grep that gets `sh` as a pattern, through find or xargs, is refused as a shell."
  - id: CL1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the reader of a shell's text
    disposition: fixed
    summary: "The same as CX1-1, with `bash` or `-delete` as the pattern."
  - id: CX1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the reader of a shell's text
    disposition: fixed
    summary: "A deleting text run by csh or tcsh is not seen; the row says that a shell is refused."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the reader of a shell's text
    disposition: fixed
    summary: "The same as CX1-2 for fish and others, and no written bound names the shells that stay unread."
  - id: CL1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the words of the refusals
    disposition: fixed
    summary: "After `env -C`, `sudo -D` or CDPATH the refusal blames a `cd` that the command does not have."
  - id: CL1-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the written bounds of the delete hook
    disposition: fixed
    summary: "`env -C $(...)` without quotes and `sudo -i` still back up the wrong folder, and no bound says so."
  - id: CL1-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the written bounds of the delete hook
    disposition: fixed
    summary: "A `find` is not read past a substitution that holds a `case`."
```

Both halves on 7f66cd75e: Codex NOT CONVERGED, Claude CONVERGED. The 13 flagged ids are answered "not a loosening". Over 100,000 generated commands nothing that was refused or backed up before is allowed now.

**CX1-2, a Major by Codex, a Minor here:** origin/master lets it pass too, and no command of this project runs csh.

**CL1-1 and CL1-5 are fixed in the written bounds only.** Both forms passed before, and no person here writes them. A rule for each would add code to a reader that is already long.

**Thrashing or prose floor?** Neither: this is the first round.
