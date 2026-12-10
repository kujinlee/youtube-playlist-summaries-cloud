# Round 4 — `goal-tree-needs-lows` — coordinator — Codex half; NOT CONVERGED, one MEDIUM filed, the round cap ends the loop

```yaml
round: 4
fixes_nontrivial: false
subject: goal-tree-needs-lows
halves:
  claude: gap
  codex: ran
findings:
  - {id: X4-M1, severity: Medium, aim: deliverable, fix_induced: false, component: goal-tree, disposition: filed}
```

REVIEW GAP: claude — alternation (round 3 ran the Claude half).

**Subject:** `8af3980d`. Review: `docs/reviews/codex/goal-tree-needs-lows-r4-codex.md`.

- **X4-M1** (filed as backlog #916, and the owner is notified). If the specs directory is replaced by a dangling link after
  `unlisted()` lists it and before `living_documents()` reads it, NEEDS YOU says nothing waits. Codex ran it on this head
  and on the base `f80fc68e`, and both do it.
  **Why it is not folded, though the reviewer marked it a BLOCKER:** `docs/review-method.md` §0 Q4c has three tests. It
  passes the first two (a concrete sequence, and it was run). It fails the third: the proposed fix makes the document
  reader report its own listing failures, and that reader is `living_documents` in `scripts/check-goal-status.py`, which
  this branch does not change. The rule for that case is to file it and notify the owner. A second listing after the read,
  inside `goal-tree.py`, would narrow the window and not close it.

**Thrashing:** no. The finding is on the base too. Rounds 3 and 4 both concern directories read as empty, and neither
finding was caused by a fold.

**Stop:** round 4 folded nothing, so no round 5 is owed. The code reviewed here is the code that lands, before master is
merged in.
