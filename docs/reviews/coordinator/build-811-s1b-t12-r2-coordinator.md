# backlog #811 S1b Task 12 round 2 — coordinator

Subject: a64aa1f1..a6e01609 (the round-1 fold). One half, Codex: `docs/reviews/codex/build-811-s1b-t12-r2-codex.md`,
**NOT CONVERGED**.

REVIEW GAP: claude — alternation (round 2 runs one half; both halves ran in round 1).

## Decisions

| # | Finding | Sev | Fix-induced | Fix to make |
|---|---|---|---|---|
| H1 | R2-1: `ci_group_mode()` accepts the group expression when it AGREES with `is_heavy` on a finite grid, so an extra disjunct (`startsWith(github.ref, 'refs/heads/batchx/z')`) or a duplicated condition returns `shared` with no drift, while `group_of()` puts a run in `ci-heavy` that `is_heavy()` calls light | MEDIUM | yes | **Decided:** `shared` only when the group's condition is STRUCTURALLY the modeled one — parse it into its disjuncts and require exactly the modeled set (the same-repository pull_request arm, the `batch/` branch arm), each exactly once, nothing else; anything else is CannotRun. Keep the grid as a second, behavioural check. Regression cases: the extra `batchx/z` disjunct, a duplicated arm, and reordered operands (accepted only if the parsed set is identical — a case pins that) |

Everything else Codex probed held: expression precedence and null on non-PR events, the fork key cannot equal `ci-heavy`,
the cancelled-run line per PR, NOT RUN on a read failure, wording, allow-list key; self-tests 814/290/464 green; 4 fold
mutation rows red on their cases.

**Thrashing watch:** H1 is the FIRST fix-induced round for this subject. If round 3's findings are again caused by round
2's fold in `ci-capacity.py`'s scan, Phase 6 arms (an architecture review, not a round 4).

Round 3: ONE half (Claude, alternation), on the fold.
