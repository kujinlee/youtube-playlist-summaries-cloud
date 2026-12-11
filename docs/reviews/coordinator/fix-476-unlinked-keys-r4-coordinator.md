# Round 4 — `fix-476-unlinked-keys` — coordinator — Claude re-check of the Phase 6 redesign: no BLOCKER; findings FILED under the round cap

```yaml
round: 4
fixes_nontrivial: false
subject: fix-476-unlinked-keys
halves:
  claude: ran
  codex: gap
findings: [R4-H1, R4-M1, R4-L1, R4-L2, R4-L3]
```

REVIEW GAP: codex — alternation (round 4 is the Claude half).

**Subject:** `d45a45ab5`, after the Phase 6 redesign (`docs/reviews/architecture-review-2026-12-11-unlinked-keys-block-rule.md`,
commits `33095fffe`, `9152ec198`). Review: `docs/reviews/claude/fix-476-unlinked-keys-r4-claude.md`.

**The redesign holds its claim.** No tag placement the reviewer tried hid a key; self-test 44/44, full run rc 0 with 1125 keys in
44 fragments, mutation slice 24/24 killed, and all 1125 reports matched one-for-one against an independent extractor (line numbers
agree, no duplicates). No finding is a "tag on the wrong side", so the Phase 6 stop condition is not tripped and the thrashing ends here.

**Round cap (review-method §0 Q4c): from the 4th bug hunt findings are FILED unless a BLOCKER. None is a BLOCKER.**

- **R4-H1 (High, inherited, not caused by any fold) → FILED as backlog #943.** The shared `BARE` pattern in
  `check-reference-namespace.py` rejects a `#` after `/`, so the second key of `#201/#202` is never reported (3 real keys). It lives in
  the shared pattern, which the Markdown check also uses, and the `/` is there to skip URL paths, so the fix belongs in its own change.
- **R4-M1, R4-L1, R4-L2, R4-L3 → FILED together as backlog #944.** None occurs in a real fragment.

**Thrashing check:** no round-4 finding was caused by the Phase 6 fold. Round 4 closes the review of this subject.
