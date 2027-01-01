# Delete hook: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: small-defects-1068
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL3-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the exemption for programs that never run their arguments
    disposition: declined
    summary: "A leading `~` with HOME set to `-exec`, a function named `xargs` or `find`, or another `cat` first on PATH still gets a shell past the hook."
  - id: CL3-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the exemption for programs that never run their arguments
    disposition: declined
    summary: "A search whose quoted pattern holds `*`, `?`, `[` or `$` beside a shell's name and an `rm` is refused; origin/master passes it."
```

REVIEW GAP: codex — alternation

Claude on 401e039bf: CONVERGED, two Minors. All 14 flagged ids are "not a loosening". Over 58,000 generated commands nothing that origin/master refuses or backs up is let through. All 66 mutations of this row die.

**CL3-1 is a Minor.** The brief gave two rules that both fit, and the reviewer asked for a ruling. Each form first redefines what a name means (HOME, a function, PATH). The hook guards against a slip, not against a person who works round it, and origin/master allows all four.

**CL3-2, no change.** The lexer drops quotes, so a quoted `*` cannot be told from one that the shell expands. Refusing is the safe side, and such a search can be written with the pattern in a file.

**Accepted earlier and named here:** `parallel -I cat xargs cat sh -c 'rm x'` stays allowed, as on origin/master. The program before `xargs` replaces the name.

**The bet before this round** (no Blocker, no Major) is won.

**Thrashing or prose floor?** Neither: nothing is to be fixed.
