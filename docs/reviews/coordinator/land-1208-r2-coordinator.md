# Round 2 — `land-1208` — coordinator — Claude half; NOT CONVERGED (the alarm case reads the argument, not the alarm)

```yaml
round: 2
fixes_nontrivial: true
subject: land-1208
halves:
  claude: ran
  codex: gap
findings:
  - {id: R2-CL-M1, severity: Medium, aim: instrument, fix_induced: true, component: alarm-check, disposition: fixed}
  - {id: R2-CL-L1, severity: Low, aim: instrument, fix_induced: true, component: row-19, disposition: fixed}
  - {id: R2-CL-L2, severity: Low, aim: instrument, fix_induced: false, component: row-19, disposition: filed}
  - {id: R2-CL-L3, severity: Low, aim: deliverable, fix_induced: true, component: run-hook-launcher, disposition: fixed}
  - {id: R2-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: hook-timeouts, disposition: filed}
```

Header note (aim and fix_induced added after the fact): R2-CL-L3 is marked `fix_induced: true` because the comment it
corrects, the 1 s bound's "a slow machine costs a warning, never a gate", was written by round 1's fold `3d96e3c9`; its
component, the launcher, is not one of the two components the thrashing answer below names.

REVIEW GAP: codex — alternation. The Codex half takes round 3.

The subject is `3d96e3c9`, and the review is `docs/reviews/claude/land-1208-r2-claude.md`. The reviewer confirmed:
- every hook with a stated worst case fits its timeout after the extra 1 s, except one that predates this branch (L4);
- a lookup cut off at 1 s never yields a wrong checkout for the project's own worktrees;
- all four of Codex's malformed launchers are refused, each naming its marker;
- 3 of its 5 mutations were killed.

## Thrashing — answered: not armed

R2-CL-M1 and R2-CL-L1 were caused by round 1's fold. That is the first such round for this subject; round 1 had no
earlier fold. If round 3's findings again come from round 2's fold in the same component, Phase 6 arms.

## Decisions — these bind the fold

- **R2-CL-M1 (MEDIUM): ALARM829 must observe the alarm perl ARMS, not the number passed to it.** Today `alarm 5`
  hard-coded on the perl line at `.claude/hooks/run-hook.sh:116` brings back R1-CX-H1, and both suites stay green.
  - **Decision:** run the real perl. Record each `alarm` it arms, for example by overriding `CORE::GLOBAL::alarm` through
    `PERL5OPT` (the launcher unsets only `GIT_*`), and assert on what was armed: 1 s for the registry lookup, 5 s for the
    others.
  - **Mutations:** both perl-line mutants die: `alarm 5` and `alarm 30` on the perl line. Add them to the manifest.
  - **Missing perl:** if perl is absent, the case is CANNOT RUN, never a pass.
- **R2-CL-L1 (LOW): row 19's cut must not stop at a nested `else`.** A `git_clean -C` after an unindented `else` inside
  the ci-capacity branch is reachable but not counted.
  - **Decision:** find the end of the branch structurally (match `if`/`fi`, counting nesting). If the structure cannot
    be read, fail and name the marker, as R1-CX-L1 does.
  - **Case and mutation:** add the reviewer's fixture as a case, and a mutation that brings back the first-`else` cut.
- **R2-CL-L2 (LOW): FILED, not fixed here.** Row 19 counts git calls but not their cost, and it recognises only two
  spellings, so `git_alarmed 30` plus one extra call keeps the count while the worst case reaches 91 s of 75 s. A row
  that sums each call's alarm seconds is a change to the check's model. It goes to the backlog at landing.
- **R2-CL-L3 (LOW): correct the comment at `.claude/hooks/run-hook.sh:110`.** Say that in a foreign checkout, a lookup
  cut off at 1 s falls back to master's behaviour, so backlog #829's protection is lost for that call.
- **R2-CL-L4 (LOW, existed before this branch): FILED.** `ensure-plan-leak-hook.sh` has a 30 s timeout, but
  `check-plan-leak.py` allows 60 s per git call. `compaction-boundary.sh` states no overall worst case.

**Loosening answers:** `b1d917b48070` and `a5a8bd115fd1` were found to be loosenings, and they are the lines that
R2-CL-M1 and R2-CL-L1 fix. Round 3 re-answers every flagged id against the fold.

## Fold deviation

- **R2-CL-M1, "Add them to the manifest":** the two perl-line mutants (`alarm 5` and `alarm 30`) mutate
  `.claude/hooks/run-hook.sh`, and a `scripts/mutations/*.json` entry can only mutate a `scripts/*.py` file. They went
  into `check-run-hook.py`'s own launcher `MUTANTS` list as **n4i** and **n4j**, where r1's n4f–n4h already are. Both
  SURVIVED the old PATH shim (239/241) and both die under the alarm recorder (242/242). The manifest instead gains two
  entries on the Python side: ALARM829 run without the recorder, and the recorder's own check disabled.
