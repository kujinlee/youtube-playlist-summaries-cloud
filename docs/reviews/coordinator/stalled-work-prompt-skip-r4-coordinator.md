# Round 4 — `stalled-work-prompt-skip` — coordinator — CONVERGED on the final tree; one Low filed

Subject: backlog #614 first half, PR #678, branch `stalled-work-prompt-skip`. Reviewed head 77045df4 (the r3 fold).

- Codex: `docs/reviews/codex/stalled-work-prompt-skip-r4-codex.md`. No BLOCKER, 1 Low. CONVERGED.
- Claude: `REVIEW GAP: claude — alternation` (round 4 is one half, `docs/review-method.md` → *Round topology*).

**Route: close.** Round 4 is past the round cap (`docs/review-method.md` §0 Q4c), so the Low is FILED, not fixed.

```yaml
round: 4
fixes_nontrivial: false
subject: stalled-work-prompt-skip
halves:
  claude: gap
  codex: ran
findings:
  - {id: L1, severity: Low, aim: deliverable, fix_induced: true, component: prompt-name-refusal-wording, disposition: filed}
```

## Findings

- **L1 (Low, filed on backlog row 614).** Python's `$` in `HALF_RE` also matches before a final newline, so a basename
  `x-r1-codex.md\n` is refused and told `prompt-x-r1-codex.m.txt`. The refusal itself is right; only the suggested name
  is off, and only for a filename ending in a newline. Filed with the round cap.

Codex confirmed the r3 fold: the rc-2 carve-out lives once in `docs/plugins.md`, `docs/review-method.md` points at it,
and the refusal fires before dispatch in codex-review and before any write in record-review-verdict.
