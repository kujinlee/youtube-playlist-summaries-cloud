# land-1208b-shards — round 3, coordinator

REVIEW GAP: codex — alternation. Codex took round 2; the Claude half reviews the post-r2 delta d7cd28d8..5000cb65 (the shipping-sets edge pin 398 -> 400; the rest is review notes and a decision-log row).

Verdict: CONVERGED (docs/reviews/claude/land-1208b-shards-r3-claude.md). Round 3 is the last before the cap (docs/review-method.md §0 Q4c); both findings are FILED for the next docs batch, not folded, so the tree stays the one the round saw:

- **R3-CL-M1 (MEDIUM)** — the comment above the new pin (`scripts/check-shipping-sets.py`, the Phase 6 pinned case) and commit 5000cb65 say the self-edge `goal-tree.py -> goal-tree.py` comes from `regenerated_mark('goal-tree.py')`. It does not: `name_tables` reads the #851 self-test's expected tuple `("goal-tree.py", "goal-tree.py")` as a sibling-script table. The pinned numbers are right; the recorded cause points the wrong way for the next pin move. Fix: reword the comment.
- **R3-CL-L1 (LOW)** — that self-edge is a false positive of `name_tables` (a test's expected tuple is not an executed reference). Ten files now carry self-edges; a self-edge cannot change any closure. Tightening `name_tables` is its own backlog row.
