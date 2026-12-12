# Round 1 — `fix-943-slash-keys` — coordinator — both halves NOT CONVERGED; folded into one shared key rule

```yaml
round: 1
fixes_nontrivial: true
subject: fix-943-slash-keys
halves:
  claude: ran
  codex: ran
findings: [CX1-M1, CX1-M2, CL1-M1, CL1-L1, CL1-L2, CL1-L3, CL1-L4, CL1-L5]
```

**Subject:** `fa679b456`. Reviews: `docs/reviews/codex/fix-943-slash-keys-r1-codex.md`, `docs/reviews/claude/fix-943-slash-keys-r1-claude.md`.
**Fold:** `535e7f5b6` (+ sweep-growth row `fc3f296a6`).

The three hand-written lookbehinds and the look-back window are replaced by ONE rule in `check-reference-namespace.py`,
read by all three readers through `keys(text)` / `list_head`: a `#N` straight after `/` is a key only when that `/`
directly follows a key, so a slash-joined list must start with a key.

- **CX1-M1 (Medium) → FIXED.** `https://example.com/#12/#13` and `docs/#12/#13/#14` give no key in all three readers.
- **CX1-M2 = CL1-L1 → FIXED.** The look-back window is gone; `v1#1234/#5`, `##1234/#5`, `x#1234/#5` report nothing.
- **CL1-M1 (Medium) → FIXED.** 4-digit cases in each reader; the survivors named belonged to removed code; the new code is pinned.
- **CL1-L2 → FIXED (deleted with `chain_head`).** **CL1-L3 → FIXED** (one lookup per key; a 3000-key case).
- **CL1-L4 → FIXED** (falls out of the rule). **CL1-L5 → BOUND** in the `list_head` docstring (`**#12**/#13`, `#12 / #13`).

Corpus: check-unlinked-keys 1128 (per-key diff vs. the r1 code empty); whole-tree reference measure 481, unchanged.
Round 2 alternates: Codex half; Claude half is the gap.
