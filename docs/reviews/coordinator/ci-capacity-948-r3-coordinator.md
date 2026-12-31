# CI capacity hook: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: ci-capacity-948
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL3-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: how long the hook reads a long command
    disposition: fixed
    summary: "A second slow path: a command of 85 kB with many write targets and directories holds the hook 70.5 s, past its 60 s."
  - id: CL3-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: how long the hook reads a long command
    disposition: fixed
    summary: "The docstring calls an unknown name the strict answer, which is not so for an operand of a read."
  - id: CL3-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the list of reads still refused
    disposition: fixed
    summary: "The list of what is still refused leaves out short names with a capital."
  - id: CL3-4
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the repository flag of a read
    disposition: fixed
    summary: "A repository value that itself begins with the long flag passes."
```

REVIEW GAP: codex — alternation

Claude on 93aef3257: CONVERGED, with four Minors, and no start that passes in 64,680 planted commands.

**CL3-1 is ruled a Major, not the Minor the reader gave it.** Its rating followed a rule of the brief that is about commands written with intent. A hook that outlives its timeout lets the command through, whoever wrote it, and round 1 called the same class a Blocker. Bounding one slow step at a time does not end: this was the second.

**CL3-1, fixed** in 72c29a293 for the whole class. All of `hook` runs under one limit of 50 seconds, below the 60 of the harness. What runs out of it is refused, whichever step was slow. The 85 kB command is refused at 50.4 s and one of 145 kB at 50.5 s. A child process that runs at that moment is killed with its group, and the lock is let go.

**CL3-2, CL3-3, CL3-4, fixed** in 40cfbe9d5. ad6620fae and ce6f2a41a re-bind one mutation and rename an inner function; neither changes an answer.

The coordinator read the diff of the script. The new limit can only turn an answer into a refusal, except where the override was read before the ring, which passes as it does after a parser crash.

What stays open, by the builder's own words: a ring while `_home_git` starts its child leaves one short local call; a ring after the reservation is saved leaves it until it expires; and the live harness at its 60 seconds was not tried.
