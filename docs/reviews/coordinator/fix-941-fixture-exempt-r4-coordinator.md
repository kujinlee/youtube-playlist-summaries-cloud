# Round 4 — `fix-941-fixture-exempt` — coordinator — Codex re-check of the round-3 fold: CONVERGED, no findings

```yaml
round: 4
fixes_nontrivial: false
subject: fix-941-fixture-exempt
halves:
  claude: gap
  codex: ran
findings: []
```

REVIEW GAP: claude — alternation (rounds 2+ run one half).

**Subject:** `3f4890dce`, the head after the round-3 fold. Review: `docs/reviews/codex/fix-941-fixture-exempt-r4-codex.md`
(verdict CONVERGED, no findings). This is a RE-CHECK of the round-3 fold, which is off the round cap.

What Codex ran: the self-test (87/87), the plain run, and `check-plan-code.py --anchors .` (every anchor resolves exactly
once). On a scratch copy it deleted the `cases` walk, dropped `finalbody`, and deleted the sort; each went red, and it named
the case that killed each. It also called `_duplicate_ratchet_keys` with same-line writes in both orders, a `try` nested in
a `match`, and a write in a `try`'s `else`. All came back in source order with the right replace-or-extend wording. It
confirmed that the re-bound round-1 mutation still removes subscript-store detection, and that no existing assertion got weaker.

Nothing is folded after this round; the reviewed tree is the tree that ships.
