# Round 3 — `fix-869-selftest-counts` — coordinator — Codex half; NOT CONVERGED (one LOW: the bound's "never a false pass")

```yaml
round: 3
fixes_nontrivial: false
subject: fix-869-selftest-counts
halves:
  claude: gap
  codex: ran
findings:
  - id: R3-CX-L1
    severity: LOW
    disposition: fix
```

REVIEW GAP: claude — alternation. The Claude half takes round 4.

The subject is `9e2bb9b9`, and the review is `docs/reviews/codex/fix-869-selftest-counts-r3-codex.md`. Codex:
- found no new defect in the round 2 fold; the live drift case still calls `node_drift`;
- mapped every outcome to its exit code (agree 0, red 1, packages missing 2, timeout 2, nothing in scope 0, all
  skipped 2), and confirmed CI runs the step bare, so rc 1 and rc 2 both fail it;
- killed both round 2 mutations by hand (75/76 each);
- answered all six flagged lines `not a loosening`.

## Decision

- **R3-CX-L1 (LOW): fix the wording, by the coordinator.** The bound claimed a misfiled `NODE_BINARY_ONLY` entry is
  "never a false pass". Codex built a suite that needs jsdom only under an env var: misfiled, it printed its declared
  count with rc 0. The bound now says a suite that reaches node on every run reads red, and one that reaches it only
  on some path can read green; the filed re-check shares that limit. Comment-only: no code, case or mutation changes;
  76/76.
