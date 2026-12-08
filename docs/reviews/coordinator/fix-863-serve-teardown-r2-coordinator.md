# backlog #863 round 2 — coordinator

Subject: 9fb003c9..8fd9a861 (the round-1 fold). One half, Codex: `docs/reviews/codex/fix-863-serve-teardown-r2-codex.md`,
**NOT CONVERGED**.

REVIEW GAP: claude — alternation (round 2 runs one half; Claude's half ran in round 1).

## Decisions (every finding ACCEPTED; one fold, round 3 next)

| # | Finding | Sev | Fix-induced | Fix to make |
|---|---|---|---|---|
| G1 | R2-1: `started_server` infers ownership from a CHANGED record — a concurrent start between snapshot and read, or a record naming an unrelated session leader, is adopted and signalled; `stop_started` re-reads whatever record is present at cleanup | BLOCKER | yes | **Decided:** the identity comes from the SPAWN, never from the record. The start command's parent knows the child pid and `SERVE_TOKEN` the instant `os.fork()` returns (`start()`, before `after_fork`). When an environment variable names a claim file (one unique path per `start(...)` call in `suite_servers`, e.g. `EXPLAINER_SERVE_CLAIM`), the parent writes `pid token` to it right after the fork and before anything else. `suite_servers` tracks exactly that pid (stamped at once) and its signed stop uses the CAPTURED token, never a re-read. No record read, no port, no command line decides ownership. Remove `started_server`/`record_token` if nothing else uses them |
| G2 | R2-2: a launch that raises or returns before the child writes its record leaves the child untracked | HIGH | yes | Closed by G1: the claim is written by the parent before it returns, so it exists whenever a child exists. State the remaining bound (the parent dying between `fork` and the claim write) in the docstring |
| G3 | R2-3: a LATER `ps` failure makes `tracked_alive` say "gone", so `settle_leaks` passes with the process alive | HIGH | no | Three states: alive / gone-or-replaced / cannot check. "Cannot check" is a FAILURE in `settle_leaks` and is never signalled |
| G4 | R2-4: an undecodable ledger raises `UnicodeDecodeError` instead of failing by name, and the ledger is removed before good entries are settled | MEDIUM | yes | Read bytes, line by line; an undecodable line is malformed (a failure); the valid entries are still settled |

**Thrashing watch:** G1, G2 and G4 are caused by round 1's fold. This is the FIRST fix-induced round; if round 3's
findings are again caused by round 2's fold in this component, Phase 6 arms (an architecture review, not a round 4).

Round 3: ONE half (Claude, alternation), on the fold.
