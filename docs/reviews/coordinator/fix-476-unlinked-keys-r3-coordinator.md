# Round 3 — `fix-476-unlinked-keys` — coordinator — Codex NOT CONVERGED on a High the r2 fold caused; THRASHING, Phase 6 armed

```yaml
round: 3
fixes_nontrivial: true
subject: fix-476-unlinked-keys
halves:
  claude: gap
  codex: ran
findings: [R3-H1]
```

REVIEW GAP: claude — alternation (round 3 is the Codex half).

**Subject:** `61589ea75`. Review: `docs/reviews/codex/fix-476-unlinked-keys-r3-codex.md`.

- **R3-H1 (High, caused by the round-2 fold) → FIXED.** Round 2 made `tspan` end a block. A `tspan` styles part of
  ONE SVG label, so `<svg><text>backlog #<tspan>123</tspan></text></svg>` was split and the key went unreported.
  `tspan` is out of `BLOCK` again (`text` stays), with a case driving two inputs and a mutation that puts it back.
  Real tree unchanged: 1125.

**THRASHING — the Phase 6 arming condition holds.** Two consecutive rounds carry a finding caused by the previous
round's own fix, in one component (`scripts/check-unlinked-keys.py`, the `BLOCK` set): R2-M1 from the r1 fold (SVG
labels glued), R3-H1 from the r2 fold (`tspan` split). Both are one element put on the wrong side of a hand-kept
block/inline line. **Can a redesign remove it?** Probably: the line is a hand-copied piece of the HTML and SVG
content models, and each fold moved one tag. A Phase 6 review of this one component is convened before round 4,
scoped to that question: what boundary rule follows from what the reader sees, not from a list we extend per finding.
