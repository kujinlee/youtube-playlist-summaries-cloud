# Round 4 — `land-1208` — coordinator — Claude half (the cap round, after Phase 6); NOT CONVERGED (two findings let through what master refused)

```yaml
round: 4
fixes_nontrivial: true
subject: land-1208
component: launcher-checks
fix_induced: true
halves:
  claude: ran
  codex: gap
findings:
  - {id: R4-CL-M1, severity: Medium, aim: instrument, fix_induced: false, component: launcher-checks, disposition: filed}
  - {id: R4-CL-L1, severity: Blocking, aim: instrument, fix_induced: true, component: launcher-checks, disposition: fixed}
  - {id: R4-CL-L2, severity: Blocking, aim: instrument, fix_induced: true, component: launcher-checks, disposition: fixed}
  - {id: R4-CL-L3, severity: Low, aim: instrument, fix_induced: false, component: launcher-checks, disposition: filed}
```

Header note (per-finding aim and fix_induced added after the fact): the round-level `fix_induced: true` is about
R4-CL-L1 and R4-CL-L2, the two the prose below says come from the Phase 6 rebuild. R4-CL-M1 and R4-CL-L3 were blind on
master too, so each is `fix_induced: false`. All four sit in the launcher checks (a self-test that MEASURES
`run-hook.sh`), so each is `aim: instrument`.

REVIEW GAP: codex — alternation. Codex took round 3; the Claude half reviews the Phase 6 rebuild `39887303`.

The review is `docs/reviews/claude/land-1208-r4-claude.md`: 256/256, t11 38/38, a 4-copy load test with no false red and no
CANNOT RUN, four of eight new launcher mutants killed. Its loosening answers: `c07b04ed90c7` and eight others are
`not a loosening`; `b1d917b48070`, `a5a8bd115fd1` and `8121e685925e` are findings, so the merge HOLDs until they are fixed and
re-answered.

## Severity, re-read against the cap

The cap files a finding unless it is a BLOCKER, defined as a defect that makes the branch worse than master. The reviewer
marked R4-CL-L1 and R4-CL-L2 LOW, but each is a launcher master's row 19 REFUSED and the branch ACCEPTS — the same three
flagged lines the reviewer answered `finding:`. They are re-graded BLOCKER and fixed. R4-CL-M1 (`command -p git`) and
R4-CL-L3 (Linux rounds to nearest) were blind on master too, so they are filed.

`fix_induced: true` — both come from the Phase 6 rebuild's floor and its world coverage, in the launcher checks. That is a
second fix-induced round in this component after Phase 6; the fixes below are narrow (a bound and a world), and a THIRD
such round is not to be folded: it goes to the owner as a HOLD.

## Decisions — these bind the fold

- **R4-CL-L2 → exact reading.** A `git_clean` call must READ its full bound (5) and a `worktree list` call 1, with the
  existing up-to-3 re-runs when a reading comes in LOW (noise only lowers it); a reading above the bound is red at once.
  CLEAN_FLOOR goes. Row 19 charges each call the seconds it READ (the armed value), never the configured bound. Case: the
  reviewer's `clean2` mutant (alarm 2–4 s) is red in ALARM829 and row 19.
- **R4-CL-L1 → build the owner-success (submodule) layout as a row 19 world**, so its calls are counted and charged. Case:
  the reviewer's `owner4` mutant is red, as master's sites19=4 was.
- **R4-CL-M1 → file**, and correct the Phase 6 document's claim (line ~198): an ADDED call by absolute path or
  `command -p` is not seen; only a REPLACED one drops the count. State that bound in both checks' docstrings.
- **R4-CL-L3 → file**, with the bound stated (Linux rounds to nearest, so a sub-second over-arm can pass there).
- Each new case red on `39887303`; a mutation per decision, killed by its named case; manifest, pin and declared counts
  updated. Do not touch `scripts/sweep-growth.jsonl`.
