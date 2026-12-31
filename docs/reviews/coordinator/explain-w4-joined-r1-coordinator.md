# Explain wave 4, Tasks 3 to 11 joined: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w4-joined
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the lookup of the default branch
    disposition: declined
    summary: "A clone's record of an older default branch, which the remote still has, is believed and not marked as possibly old."
  - id: CL1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the goal-tree command file
    disposition: fixed
    summary: "The command file quotes a warning that names origin/master; a project on main prints origin/main (CX1-2 too)."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: two help texts
    disposition: fixed
    summary: "The help of --landed and of --thread says master's in every project."
  - id: CL1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the lookup of the default branch
    disposition: fixed
    summary: "With no remote named origin, the advice printed is a command that cannot work there."
```

Both halves on 8323b3632, both NOT CONVERGED, no Blocker.

**CX1-1, declined.** The run is right and the limit is a decision, not an oversight: the function's docstring states it as its BOUND, and the reviewed plan measured it. To know that the record is old, every reader would have to ask the remote. `--landed` and the state report at a session's start promise to work without that call, and the plan's cut 5 has cases that no remote is asked when the record answers. The readers name the branch that they read (`distance from origin/<name>`), so the reader can see which one it is. Where the old branch is gone from the remote, the refusal already prints the repair.

**CL1-1 and CX1-2, one finding.** The sentence now says `origin/<branch>`.

**CL1-2.** Both help texts say the default branch, and the two entries that kept the old words are gone from the lists.

**CL1-3.** The refusal says to add the remote `origin` if there is none, then the command. The case that pins the refusal reads the new words; its mutation is bound to the new line.

The fold is four lines of text and one refusal. Suites 220/220 and 1209/1209, anchors ok, three targets that read these texts MET.

**What no half of round 1 checked,** and round 2 is asked to: most consumers of another script's output (Codex checked none, Claude the command file and the wave rules), --landed on a project on `main`, and a wrong product for the 26 required targets that were not tried.

**Loosening.** Both halves: not one.
