# Round 2 — `fix-886-ask-mark` — coordinator — CONVERGED (one MEDIUM, pre-existing, filed)

REVIEW GAP: claude — alternation (rounds 2+ run one half; round 1 ran both).

```yaml
round: 2
fixes_nontrivial: false
subject: fix-886-ask-mark
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - {id: X-M1, severity: Medium, aim: deliverable, fix_induced: false, component: brief-compose-write-order, disposition: filed}
```

Codex (gpt-6.1-terra) reviewed head `d3e9b81e` (fold `00dee147`). Asked to refute the fold's refutation of round 1's X-H1,
it raised NO finding on the normal path: the trace stands (brief-compose rewrites `<page>.fragment.html` on every successful
compose). Round 1's X-H1 disposition is therefore corrected here: **refuted, no change** (the r1 doc recorded it as fixed
before the trace).

- **X-M1, `brief-compose.py:2036`.** The composer writes the page BEFORE its side fragment. If the side-fragment write
  fails (reproduced with a read-only `features.fragment.html`), the generator exits 1 but leaves the new page — Ask tray
  included — beside the stale unmarked fragment, so an Ask recomposes it. FILED, not folded: it predates this branch (the
  write order is brief-compose's, unchanged here), the failure is loud (rc 1), and the effect is one avoidable composer
  call, not a wrong page. Fix for the backlog row: write the side fragment first (or both atomically), and a case with a
  read-only side fragment.

The decision-log bet (no BLOCKER, no HIGH in round 2) held.
