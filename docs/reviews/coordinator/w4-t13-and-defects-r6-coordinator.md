# The joined tree with the guard defects: round 6 ruling (coordinator)

```yaml
round: 6
fixes_nontrivial: false
subject: w4-t13-and-defects
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX6-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the override of the CI-capacity hook
    disposition: declined
    summary: "An override that `env --` sets back to 0 still counts."
  - id: CX6-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the override of the CI-capacity hook
    disposition: declined
    summary: "In text that cannot be read, an override beside a variable whose name contains its name is refused, and so is one given again behind env."
  - id: CX6-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the date mutations of the state report
    disposition: fixed
    summary: "The mutation `the year never rolls forward` also named the case that reads today's date, so it survives in January and February of a leap year."
```

REVIEW GAP: claude — alternation

Codex on 423759765: NOT CONVERGED by its own severities. This round is also round 2 of small-defects-1139, whose branch is joined here.

**CX6-1, a Blocker by Codex, a Minor here, declined.** A Blocker is a start that passes now and was refused before. `_override` at origin/master, at 1d64b83fa and here admits `ALLOW_CI_OVER_CAPACITY=1 env -- ALLOW_CI_OVER_CAPACITY=0 gh pr create` in all three; the form without `--`, which master admits too, is refused here. Nobody takes back an override that they gave in the same command.

**CX6-2, a Major by Codex, a Minor here, declined.** Both forms are refused, never let through, and only where the command or the hook's JSON cannot be read. The refusal tells what to write. No such variable name exists in this project.

**CX6-3, fixed.** The mutation now names only the case on fixed days, as its neighbour does since 7711501be.

**Found by the coordinator, fixed.** A trial of the date mutations showed one that ended the suite early instead of failing its case: since backlog #1140 the stand-in NO_GIT raises when it is asked for pull requests, and a stray flag that is let through goes on to ask for them. The six cases on stray flags now report the raise as their value, so the case fails by its name.

**Thrashing or prose floor?** Neither. Round 5's findings came from the composer cases; none of this round's does. CX6-1 and CX6-3 are older than the branch. The stand-in's raise comes from the repair of backlog #1140, like round 5's Blocker, but in the other suite; CI's sweep measures every mutation of both suites and is the check that closes that question.
