# Round 6 — `selftest-stream-802` — coordinator — the remaining nesting window does the whole cleanup itself; declined

REVIEW GAP: claude — alternation (round 5 ran Claude; round 6 runs Codex only).

```yaml
round: 6
fixes_nontrivial: false
subject: selftest-stream-802
halves:
  codex: ran
  claude: gap
findings:
  - {id: XB1, severity: Low, aim: deliverable, fix_induced: false, component: interrupt_handler, disposition: declined}
```

Codex reviewed `138f2be2` (round 5's fold). Review: `docs/reviews/codex/selftest-stream-802-r6-codex.md`. VERDICT:
NOT CONVERGED. **Held:** a suite launched after the handler begins either is killed with SIGKILL (unaffected by an
inherited SIG_IGN) or cannot launch once the handler holds the lock; the new case is deterministic and restores
`_on_interrupt` and both handlers on every path; the new mutation fails its case (80/81); all 53 anchors match once.

- **XB1** (Codex: BLOCKER; recorded Low, **declined**, not fix-induced): a second signal can still run between bytecodes
  BEFORE the two `SIG_IGN` calls. The review's own analysis shows the property's OUTCOME holds in that window: the
  outer handler has not yet entered `_on_interrupt` or touched stderr's mode, so the INNER handler does the whole
  cleanup (kill, bounded write, restore, exit 2) and the outer never resumes. Round 5's leak needs the nesting INSIDE
  the bounded write, which the ignore now prevents. What is false is my round-6 prompt's wording ("does not nest a
  second handler" at any point), which a Python-level handler cannot guarantee: there is always a bytecode before its
  first statement. Same shape as round 4's XB1: the property overstated, the code not wrong.

`fixes_nontrivial: false`: nothing changed. **Thrashing:** no fix this round, so no fix-induced finding follows it.
Nothing fixed past the cap, so no further round is owed; the subject's review loop ends at round 6.
