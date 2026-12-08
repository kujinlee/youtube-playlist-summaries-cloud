# Round 3 — `land-1208` — coordinator — Codex half; NOT CONVERGED — THRASHING, Phase 6 armed

```yaml
round: 3
fixes_nontrivial: true
subject: land-1208
halves:
  claude: gap
  codex: ran
findings:
  - {id: R3-CX-M1, severity: Medium, aim: instrument, fix_induced: true, component: alarm-check, disposition: fixed}
  - {id: R3-CX-L1, severity: Low, aim: instrument, fix_induced: true, component: row-19, disposition: fixed}
```

REVIEW GAP: claude — alternation. The Codex half took round 3.

The subject is `96863d8f`, and the review is `docs/reviews/codex/land-1208-r3-codex.md`. Codex confirmed:
- `check-run-hook --self-test` 242/242 and ci-capacity t11 40/40, full 824/824;
- the master merge kept every row from both parents (decision log 451 + 447 → 452, sweep growth 126 + 127 → 128),
  every manifest entry anchors, and no pin drifts;
- a missing perl is CANNOT RUN; `alarm 5` and `alarm 30` on the perl line are killed;
- a one-line `if`, a comment, a string, `finish` and `case`/`esac` do not fool the depth matcher.

## The findings

- **R3-CX-M1 (MEDIUM):** the recorder overrides `CORE::GLOBAL::alarm`, so a perl line that calls
  `alarm shift; CORE::alarm(30); …` records 1 s and 5 s while every git call is really armed with 30 s. ALARM829 passes.
- **R3-CX-L1 (LOW):** a here-document holding the words `else` and `fi` ends row 19's scan early, so a reachable
  `git_clean` after it is not counted and row 19 stays green.
- **Loosening answers:** four ids are answered as findings. `b1d917b48070`, `a5a8bd115fd1` and `8121e685925e` are
  row 19's text reads: the same class as R3-CX-L1 and R2-CL-L2. `c07b04ed90c7`: an exported project (no `.git`) now
  runs its usage-pace hook where master printed NOT RUN; this is the r2 R2-CX-M1 decision, a stricter path, and it
  must be re-answered by the next review half, since only a half's answer counts.

## Thrashing — answered: ARMED

Two components, each with two consecutive fix-induced rounds:
- **The alarm check (ALARM829, `scripts/check-run-hook.py`):** R2-CL-M1 (it read the argument) was caused by round
  1's fold; R3-CX-M1 (the recorder can be bypassed) is caused by round 2's fold, the recorder itself.
- **Row 19 (`scripts/ci-capacity.py`):** R2-CL-L1 (the first `else` cut) was caused by round 1's fold; R3-CX-L1 (a
  here-document fools the depth matcher) is caused by round 2's fold, the matcher itself.

Each fold made a TEXT reading of the launcher (the perl argument, then the perl call, then shell structure) one step
closer to what the launcher DOES, and each review found the next way the text and the behaviour differ.

## The question for Phase 6

**Can a redesign remove the class?** The hypothesis to refute: assert what the launcher DOES, not what its text says.
- ALARM829: put a fake `git` on PATH that sleeps far past every bound, run the real launcher, and measure how long
  each call lives before the alarm kills it (about 1 s for the registry lookup, about 5 s for the others). Any perl
  spelling, `CORE::alarm` included, is then judged by its effect.
- Row 19: run the ci-capacity route with a counting fake `git` that also sleeps, and measure the route's worst-case
  wall time and call count directly, instead of scanning shell structure. This would also answer R2-CL-L2 (calls are
  counted, not their cost).

The Phase 6 review must measure the cost per run (a sleeping fake must not make the suite slow; for example a
`sleep` longer than the alarm, killed at about 1 s or 5 s), timing noise on CI, and what each design cannot see.
