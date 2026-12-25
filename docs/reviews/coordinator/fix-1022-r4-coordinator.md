# Round 4 — `fix-1022` — coordinator — ✅ CONVERGED at the round cap (Codex half); R4-1 FILED as backlog #1025

REVIEW GAP: claude — alternation

```yaml
round: 4
fixes_nontrivial: false
subject: fix-1022
halves:
  codex: ran
  claude: skipped
findings:
  - {id: R4-1, severity: Major, aim: deliverable, fix_induced: true, component: safe-word-set, disposition: filed}
```

Codex half on head `0cd247ed4` (`docs/reviews/codex/fix-1022-r4-codex.md`). The capped hunt (review-method §0 Q4c):
findings below BLOCKER are FILED, not fixed.

**Held:** no BLOCKER. No probe found a command that master counts, the branch reads as data, and that starts CI.
Self-test 1075/1075; anchors.

**R4-1 — filed as backlog #1025.** A placeholder read whose `...` sits OUTSIDE the braces (a `compare/main...HEAD`
endpoint) is counted by the branch, allowed by master: the round 3 rule looks for an unquoted `,` or `..` anywhere
in a brace word. A false refusal, fail-closed, biting only while a heavy CI run is in flight; the fix (match the
separator inside a matching brace pair, nesting counted) is written into the row.

**Thrashing — Phase 6 ARMED.** Rounds 3 and 4 are both fix-induced and both in `safe-word-set`;
`check-review-decision.py --subject fix-1022` reports `ARCHITECTURE_REVIEW — thrashing`. Both findings are false
refusals of a fail-closed rule, but that is my reason, not the gate's definition, so the architecture review runs
(`docs/reviews/architecture-review-2026-12-23-fix-1022-safe-word-set.md`): can a redesign remove the class (a brace
model that matches bash), and does this branch land before it?
