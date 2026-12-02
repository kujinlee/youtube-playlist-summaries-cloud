# Explain wave 1 S7 — review round 2, coordinator fold

Round 2 ran the Codex half only (round topology: rounds 2+ alternate).
REVIEW GAP: claude — alternation; the Claude half runs in round 3.

Review: `docs/reviews/codex/explain-w1-s7-r2-codex.md` — NOT CONVERGED (2 Medium, 1 Low). Folded by the coordinator.

| Finding | Decision | Change | Evidence |
|---|---|---|---|
| Codex M1 — the r1 fold's `except (..., _css().CannotRun, ...)` loads the map reader while handling a refusal; with the reader missing that load raises `FileNotFoundError` and a refusal becomes a traceback, rc 1 | Fix. Introduced by the r1 fold | `scripts/check-explain-wave1.py` `acceptance`: the clause names `_CSS.CannotRun` only when the reader is already loaded (`*((_CSS.CannotRun,) if _CSS is not None else ())`). A refusal raised before the reader loads cannot have come from it | New case "a refusal with the map reader missing is still rc 2 CANNOT RUN, never a traceback". Control: restoring `_css().CannotRun` → 132/133, the case reports `RAISED FileNotFoundError` |
| Codex M2 — `--port 65536` or `-1` reaches `connect_ex` and raises `OverflowError`, rc 1 | Fix | `accept_main`: a port outside 1–65535 is CANNOT RUN rc 2, before any world is built | New case "a --port outside 1-65535 is rc 2 before any world is built" (65536 and -1; asserts no world directory). Control: guard disabled → 132/133, `RAISED OverflowError` |
| Codex L1 — backlog #788's FAILS IF fires whenever the owner's ruling is absent, though live `date` logging alone satisfies its Fix | Fix | Row 788: FAILS IF now reads "...written after the run ended, unless the wave-2 plan records an owner ruling that transcript timestamps satisfy spec §7" | `gen-backlog-page.py --self-test` 253/253 |

Not added: mutation-manifest entries for the two new clauses. Each is witnessed by its own case and by the hand controls above; the
sweep's manifest keeps the five r1 entries. Recorded here so round 3 can disagree.

| Gate | rc |
|---|---|
| `check-explain-wave1.py --self-test` | 0 (133/133) |
| `check-selftest-counts.py --only check-explain-wave1.py` | 0 |
| `check-fixture-variation.py` | 0 |
| `check-reference-namespace.py --base origin/master` | 0 |
| `check-sweep-growth.py --base origin/master` | 0 |
| `check-docs.py` | 0 |
| `gen-backlog-page.py --self-test` | 0 (253/253) |
| `check-features.py` | 0 |
| `check-plan-code.py --self-test` | 0 (508/508) |

NOT RUN: the full mutation sweep (PR CI runs it); a live `--acceptance` after this fold.
