# Round 2 — `explainer-serve-speed` — coordinator

```yaml
round: 2
fixes_nontrivial: true
subject: explainer-serve-speed
halves:
  claude: skipped
  codex: ran
findings:
  - {id: R2-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: shard-merge, disposition: fix}
```

REVIEW GAP: claude — alternation (round topology: rounds 2+ run one half; Claude reviews round 3).

**R2-CX-B1:** the round-1 fold checked each shard's case COUNT against its assignment, not WHICH cases it ran. A
scratch `_shard_of` that gave shard 0 `cases[1]` instead of `cases[0]` (so `cases[1]` ran twice and `cases[0]`
never) kept every count equal and reported `469/469 passed`, rc 0. Not fix-induced: round 1 (CX-B1) already
asked for validation against each shard's ASSIGNED CASE SET, and the fold implemented counts only. Fix: each
shard reports the identities (index and name) of the cases it executed; the parent checks that each shard's set
equals its expected assignment and that the union is the registered suite with no duplicate, else CANNOT RUN
rc 2. Regression case: the equal-count omission-and-duplication shape.

Everything else from round 1 held (forged and cancelling counts, signal-killed shard, combined, empty and
out-of-range flags; the 6 mutations each killed exactly once; check-plan-code 605/605; price 80 s; growth 510 s
covered).
