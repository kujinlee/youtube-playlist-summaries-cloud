# Round 2 — `build-811-t1` — coordinator

```yaml
round: 2
fixes_nontrivial: true
subject: build-811-t1
halves:
  claude: gap
  codex: ran
findings:
  - {id: R2-CX-M1, severity: Medium, aim: deliverable, fix_induced: true, component: trigger-scan, disposition: fixed}
  - {id: R2-CX-L1, severity: Low, aim: tests, fix_induced: true, component: table-validation, disposition: fixed}
```

REVIEW GAP: claude — alternation (round 1 ran both halves; round 2 is Codex's turn).

**Subject:** the round-1 fold `775053d1`, plus `ddea6b83` and the `expected_mutations.py` pin. Codex reproduced
every round-1 input and each now fails closed (schema `"nonsense"`, unknown key, limit `1.5`, `not_limited`
`null`/`[1]`/`[]`, shards `[]`/`[1,,2]`/`[1, 2, ]`); the inline and quoted trigger examples are now seen.
VERDICT: NOT CONVERGED, no BLOCKER, no High.

**R2-CX-M1 (fix-induced, trigger-scan):** the flow-map fix searches for `types` anywhere after the `pull_request`
key on the line, so a SIBLING trigger's filter (`on: {pull_request: {}, issues: {types: [opened]}}`) is reported
as a pull-request filter and a valid workflow is rejected. Fix: scope the search to the pull-request value,
respecting flow-map brackets and quoted strings; add the sibling-trigger case.

**R2-CX-L1 (fix-induced, table-validation):** removing `not row["what"]` leaves 144/144 green. Fix: a case that an
empty `what` raises `CannotRun`, and a manifest entry covering the guard.

**Also noted (not a finding):** the self-test-count registration comment says it was pinned "in the commit that
creates it", but it arrived in the later `ddea6b83` — reword. Codex could not run the mutation sweep in its
worktree (`node_modules` absent); the fold agent ran it in the branch worktree (28 killed, 0 survivors).

**Thrashing watch:** this is the FIRST round with fix-induced findings (trigger-scan, table-validation). If round 3
carries a finding caused by this round's fix in either component, Phase 6 arms.

**Disposition:** both folded by one fresh agent; round 3 = Claude only (alternation).
