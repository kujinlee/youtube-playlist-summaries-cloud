# Explain wave 1 S7 — review round 3, coordinator fold

Round 3 ran the Claude half only (round topology: rounds 2+ alternate).
REVIEW GAP: codex — alternation; Codex ran round 2.

Review: `docs/reviews/claude/explain-w1-s7-r3-claude.md` — NOT CONVERGED (1 High, 1 Medium, 1 Low). Folded by the coordinator.

| Finding | Decision | Change | Evidence |
|---|---|---|---|
| H1 — the r2 fold rewrote `acceptance`'s except clause, so two r1 mutation entries (`scripts/mutations/check-explain-wave1.json`, the CannotRun and OSError catches) no longer anchor: 2 of 7203 anchors resolve nowhere, and `--mutate . --only check-explain-wave1.py` refuses | Fix | Both entries re-pointed at the new clause text | All-manifest anchor resolve: 7205 anchors, 0 resolve other than exactly once. Each entry applied by hand: 132/133, its named case red |
| M1 — Task 12's FAILS IF ("the steering page's wave-1 cost is not graded `measured`") fires, and no document said so | Fix, prose only. Same cause as Task 7's `date` clause | Plan: a ⟳ 2026-12-02 note under Task 12's FAILS IF (clause unchanged). Roadmap ⚠ line, spend-log preamble and backlog #788 now name both clauses | `check-docs.py` 0; `gen-backlog-page.py --self-test` 253/253 |
| L1 — no mutation entry for either r2 clause | Fix (the r2 coordinator's deferral is withdrawn) | Two entries: the refusal handler loading the reader again; the port guard disabled. Pin 43 → 45 in `scripts/mutations/expected_mutations.py` | Each applied by hand: 132/133, its named case red |

## Thrashing

Rounds 2 and 3 each carried a finding caused by the previous round's own fix, in one component (`check-explain-wave1.py`
`acceptance`'s precondition boundary): r2 Codex M1 came from the r1 fold's `_css().CannotRun`; r3 H1 came from the r2
fold rewriting that clause. **That is the THRASHING arming condition (docs/dev-process.md, Phase 6), so an architecture
review of that component is owed and is run before the merge**:
`docs/reviews/coordinator/architecture-review-2026-12-02-s7-acceptance-boundary.md`.

| Gate | rc |
|---|---|
| `check-explain-wave1.py --self-test` | 0 (133/133) |
| `check-selftest-counts.py --changed` | 0 |
| `check-plan-code.py --self-test` | 0 (508/508) |
| `check-fixture-variation.py` | 0 |
| `check-reference-namespace.py --base origin/master` | 0 |
| `check-sweep-growth.py --base origin/master` | 0 |
| `check-docs.py` | 0 |
| `gen-backlog-page.py --self-test` | 0 (253/253) |
| `check-features.py` | 0 |
| `check-plan-leak.py --self-test` | 0 (119/119) |

NOT RUN: the sweep of check-explain-wave1.py's 45 mutations as a whole (PR CI runs it; the four touched entries were each run by hand).
