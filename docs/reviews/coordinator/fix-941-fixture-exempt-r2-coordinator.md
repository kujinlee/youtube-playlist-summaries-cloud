# Round 2 — `fix-941-fixture-exempt` — coordinator — Codex NOT CONVERGED on one Low; match-capture and except-as bindings added to the stated bound

```yaml
round: 2
fixes_nontrivial: false
subject: fix-941-fixture-exempt
halves:
  claude: gap
  codex: ran
findings:
  - {id: CX2-L1, severity: Low, aim: deliverable, fix_induced: false, component: write-scan, disposition: declined}
```

REVIEW GAP: claude — alternation (rounds 2+ run one half).

**Subject:** `e1f658d91`. Review: `docs/reviews/codex/fix-941-fixture-exempt-r2-codex.md`. Self-test 83/83 and the
plain gate passed under Codex; a scratch mutation that descends into def/class bodies turned its named case red.

- **CX2-L1 (Low) → DECLINED, bound stated.** A `match` capture pattern (`case EXEMPT:`) and an
  `except … as EXEMPT` handler both bind the name at module level and go unseen. Neither is a way a ratchet dict is
  maintained — a capture pattern replaces the dict with the match subject, and an except target is deleted at the
  handler's end — so they join the walrus and `globals()` in the stated bound rather than the scan. Both are now
  named in the code comment's "WHAT IS NOT SEEN" list and in backlog row 941's "Not seen" list (text only; self-test
  83/83, anchors resolve once after the edit).

Round 3 (Claude) is owed: r1's fold was non-trivial and needs two rounds after it; it reviews the tree with this
comment in place.
