# Round 2 — `build-811-t2` — coordinator

```yaml
round: 2
fixes_nontrivial: true
subject: build-811-t2
halves:
  claude: gap
  codex: ran
findings:
  - {id: R2-CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: status-mode, disposition: fixed}
```

REVIEW GAP: claude — alternation (round 1 ran both halves; round 2 is Codex's turn).

**Subject:** the round-1 fold `3193d835`. Codex rebuilt all eight round-1 mutations (per-call deadline, heavy count
from the light list, the list/field-type/`createdAt` checks, `RecursionError`, the recent-only run, `--state
closed`): each is now killed. Nested JSON → exit 2; a valid `[]` → 0; a usage error → 1. R1-CL-L3's duplicate
comment does not exist (confirmed). The sweep-growth row is arithmetically consistent (21 × 11.454 s ≈ 241 s).
A constructed mutation of a new fold line (drop `ValueError` from the JSON tuple) was killed. VERDICT: NOT
CONVERGED, no BLOCKER, no High.

**R2-CX-L1 (not fix-induced — it predates the fold):** `main` catches only `CannotRun`, so an unexpected exception
in `--status` exits 1 with a traceback. The plan's Global Constraints (line 63) say a crash is CANNOT RUN; the
round-1 fold's narrow answer to R1-CL-L1 therefore departed from the plan. Fix: catch unexpected exceptions at the
`--status` boundary, print the CANNOT RUN / NOT RUN lines, return 2; a case with an injected `RuntimeError`.

**Bet (decision log):** no High and no fix-induced finding — WON.

**Disposition:** folded by one fresh agent; round 3 = Claude only (alternation).
