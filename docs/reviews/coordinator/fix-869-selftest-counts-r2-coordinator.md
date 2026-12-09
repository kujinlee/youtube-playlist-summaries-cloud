# Round 2 — `fix-869-selftest-counts` — coordinator — Claude half; NOT CONVERGED (a misfiled by-name exception passes every case)

```yaml
round: 2
fixes_nontrivial: true
subject: fix-869-selftest-counts
halves:
  claude: ran
  codex: gap
findings:
  - id: R2-CL-M1
    severity: MEDIUM
    disposition: fix
  - id: R2-CL-L1
    severity: LOW
    disposition: fix
  - id: R2-CL-L2
    severity: LOW
    disposition: fix
  - id: R2-CL-L3
    severity: LOW
    disposition: accept
```

REVIEW GAP: codex — alternation. The Codex half takes round 3.

The subject is `1d16eb81`, and the review is `docs/reviews/claude/fix-869-selftest-counts-r2-claude.md`. The reviewer
judged the deviation round 1 flagged, 16 by-name exceptions in `NODE_BINARY_ONLY`, to be the right call. It tried four
narrower markers over the 102 pinned suites, and none separates the 5 real node suites from the 16. The dependency is
one hop away from a suite's own text (`check-paid-caller-arrival.py` reaches TypeScript only through
`ts-comment-spans.mjs`). It also confirmed that a NEW node suite still goes red.

## Decisions — these bind the fold

- **R2-CL-M1 (MEDIUM): fix the wording; file the mechanism.**
  - The STATED BOUND (`:627-635`) and the failure list (`:63`) must say what goes unchecked. A real node suite
    wrongly placed in `NODE_BINARY_ONLY` passes every case. The marker check only proves that each marked suite sits
    in ONE of the two lists. It cannot say which one.
  - The damage is loud, not silent: without `node_modules`, such a suite reads red. The bound must say that too.
  - An automatic check that re-runs the 16 without `node_modules` would cost about 2 minutes per run. It is FILED as a
    backlog row at landing, not folded here. The coordinator files it.
- **R2-CL-L1 (LOW).** Add a fixture for the check that each `NODE_BINARY_ONLY` name still carries the marker (`:1276`):
  a listed name whose source no longer has the marker must go red. A mutation replacing that check with `[]` must die.
- **R2-CL-L2 (LOW).**
  - Pin `.is_file()` against `.exists()` with a fixture: a `package.json` that is a directory counts as missing. The
    `.exists()` mutation must die.
  - The bound must say two things: an empty `package.json` counts as present, and jsdom's own dependencies are not
    probed.
- **R2-CL-L3 (LOW): accepted, and the bound is stated.** The drift case reads the pinned suites from the live tree, so
  a pinned suite that gains a `node_modules` mention turns this self-test red. That is exactly the drift the case
  exists to catch: a suite that may now need the packages must be classified. State in the bound that only CI shows
  this, because the local `--changed` gate does not run this self-test for an unrelated script's change.
