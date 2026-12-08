# backlog #863 round 3 — coordinator

Subject: c40547a6..79e51ccb (the round-2 fold). One half, Claude: `docs/reviews/claude/fix-863-serve-teardown-r3-claude.md`,
**NOT CONVERGED**.

REVIEW GAP: codex — alternation (round 3 runs one half; Codex ran round 2).

## Findings

| # | Finding | Sev | Fix-induced |
|---|---|---|---|
| R3-1 | `settle_leaks` classifies each tracked server with TWO separate `ps` reads; a failure of only the first leaves the server in neither "alive" nor "cannot check", and the last check passes with it running (round 2's G3 not fully closed) | HIGH | partly (G3's fold) |
| R3-2 | The case "a server whose signed stop is REFUSED still ends" can no longer fail: it forces the refusal by rewriting the record's token, but since G1 `stop_started` signs with the CAPTURED token, so the stop is accepted; mutation row 229 now survives (red at c40547a6). Verified by the coordinator by reading the case at `scripts/explainer-serve.py` ~8713-8731 | HIGH | **yes (G1's fold)** |
| R3-3 | The claimed pid is stamped after the whole launch returns, not at once as G1 says | LOW | no |
| R3-4 | `end_tracked`'s docstring says the server's group holds its runners; `run_in_group` puts each runner in its own session | LOW | no |

## Decision: Phase 6 ARMED — no round 4

Round 2 (G1, G2, G4) and round 3 (R3-2, and R3-1 in part) carry findings caused by the previous round's own fold, in ONE
component: `explainer-serve.py`'s suite-server teardown (`suite_servers` / claim / `stop_started` / `tracked_state` /
`settle_leaks` and its self-test cases). Two consecutive fix-induced rounds is the arming condition
(`docs/dev-process.md` → Phases, row 6). The next step is an architecture review of that component, written to
`docs/reviews/architecture-review-2026-12-07-863-serve-teardown.md`; its redesign (if any) is folded once and reviewed
again. R3-1..R3-4 are inputs to it, not a round-4 fold.
