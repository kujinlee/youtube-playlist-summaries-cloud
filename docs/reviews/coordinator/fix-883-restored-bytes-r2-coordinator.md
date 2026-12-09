# Round 2 — `fix-883-restored-bytes` — coordinator — Codex; NOT CONVERGED (the HIGH is the stated bound and is accepted; the MEDIUM is fixed)

```yaml
round: 2
fixes_nontrivial: true
subject: fix-883-restored-bytes
component: check-review-recorded
fix_induced: true
halves:
  codex: ran
  claude: "GAP: alternation — Codex took round 2"
findings:
  - id: R2-CX-H1
    severity: HIGH
    disposition: accept
  - id: R2-CX-M1
    severity: MEDIUM
    disposition: fix
```

REVIEW GAP: claude — alternation

The subject is `4c8d0355`. The review is `docs/reviews/codex/fix-883-restored-bytes-r2-codex.md`. Every round-1 fix held: unknown master is CANNOT
RUN for every caller, the add-then-delete and rename-back fixtures pass, three hand-applied mutations went red on their named cases, all gates are
green, and all 24 flagged lines are `not a loosening`.

- **R2-CX-H1, accepted as the stated bound.** I traced Codex's repro (`/tmp/review883-repro.py`). The branch commits a file whose bytes are
  byte-identical to what master LATER commits independently, then moves off them, and the round reviews that step. The rule is content-addressed,
  so it holds that the round reviewed "master's bytes → HEAD's bytes". Codex itself says the stated bound (`round_held_master` docstring, SCOPE text)
  "describes this failure accurately". The alternative, a lineage test, cannot clear the case it exists for: a squash-merged parent has no lineage
  to the child's copy, which is the routine stacked-branch false refusal (R1-CL-H1, 3 of 287 real branches). A byte-identical independent
  arrival outside squash or cherry-pick is far rarer than that refusal. The trade is deliberate and reversible, and it is written down where an
  author reads it.
- **R2-CX-M1, fix.** `tail_verdict` (~:1171) says guarded code was committed after EVERY round whenever the closest tail holds an ordinary path,
  even if another round's only charge is a `MasterMoved` one. Word the summary from what each round's charges actually are, and add a case built
  from Codex's one-liner.

Round 3 is the Claude half.
