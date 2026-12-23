# Goal-tree true-status S2 Task 7: round 3 ruling (coordinator) — THRASHING ARMED

Reviewed head: 7be4654567a3c09703df0f85e3f2a7fdfec78145

REVIEW GAP: codex — alternation (round 3 is the Claude half)

Claude: NOT CONVERGED, 0 BLOCKER, 0 HIGH, 2 MEDIUM, 2 LOW. The bet (round 3 converges) FAILED.

## The arming condition fired

Two consecutive rounds carry findings caused by the previous round's own fix, in one component —
Task 7's row-3 identity walk (`UNREAD_AUDIT` vs `collect`'s AST, `goal-tree.py` ~7738-7870):

| Round | Fix-caused finding in the walk | Caused by |
|---|---|---|
| 2 (Codex) | CX-2: tuple alias `_e = (errors,)` and `del` targets pass | round 1's rewritten walk (claimed to refuse unresolved aliases) |
| 3 (Claude) | CL-2: subscript writes in `with … as errors["k"]` and comprehension `for errors["k"] in …` pass the read check (`:7844`); CL-3: a `match` capture rebinds `errors`/`src` (`:7858-7864`) | round 2's fold — lines it added |

## Can a redesign remove it?

| Finding | Redesign removes it? | Kind |
|---|---|---|
| r1 CL-1 → r2 CX-2 → r3 CL-2, CL-3: one more Python write shape the AST walk does not know | **Yes, probably.** Every round finds another syntactic form; enumerating Python's binding forms is open-ended. A check that observes WHAT `collect` writes (e.g. run collect with every source failed and compare the error keys it produced to `UNREAD_AUDIT`, or hand collect a recording mapping) does not care how the write is spelled. | **mechanism** — the redesign question |
| r3 CL-1: a landed/closed leaf with live follow-up folds into "older" without NOT READ | No — a missed branch of `bucket()`; the r2 class table checked state, not placement. | branch coverage; fix + exhaustiveness over `bucket()`'s placements |
| r3 CL-4: `expected_mutations.py` note says "none re-bound" | No. | editorial |

The next round is a **design review** of row 3 (Phase 6,
`docs/reviews/architecture-review-2026-12-22-gtts-unread-audit.md`), not another defect hunt. Round 4 would
also be the round cap. CL-1 and CL-4 are carried into whatever fold follows.
