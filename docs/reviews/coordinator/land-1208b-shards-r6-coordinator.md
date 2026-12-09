# land-1208b-shards — round 6, coordinator

REVIEW GAP: claude — alternation. Claude took round 5. The Codex half reviewed:
- ff03d0ce (the isolation-shape fix, also round 5's scope);
- fad6e0b9: goal-tree.py re-priced in sweep-costs.json from PR #725 CI shard 65's timing, and 68 -> 69 shards;
- 4033d1a9: the sweep-growth row.

Verdict: CONVERGED, Findings: none (docs/reviews/codex/land-1208b-shards-r6-codex.md). Codex ran, all green: `--fit`, the sweep-costs self-test (66/66), the ci-capacity self-test (899/899), check-sweep-growth, the check-review-recorded self-test (365/365) and check-fixture-git-isolation.

## Why the re-price (PR #725 CI run 3, 48326542691)

One job was red: shard 65 ran out of its time budget, with 136 mutations not reached.
- Goal-tree mutations took 3864 s of it: 665 at 5.81 s each, against the table's 2.0 s.
- The cause is on master: backlog #862 (da063978) made the suite 26.6 s locally, on master and on this branch alike.
- Master's nightly run 48156560736 overran the same way in shard 63, with 696 not reached.

So the re-price also clears that nightly cause.

## Loosening answers: 27 `not a loosening`, 1 finding, verified by the coordinator

The finding is `aaf31c45917d`, `.claude/hooks/run-hook.sh:93`. Codex: "in a foreign checkout the project hook can allow a command that the foreign checkout's hook refused."

Verified line by line: this is backlog #829's intended change, not an accident. The launcher's header states the contract: "a FOREIGN (unregistered) checkout runs the PROJECT's copy by design — that is backlog #829's purpose, and it can run a different gate than master ran there". L4 records the edge cases (`.remember/.git`, a vendored clone). The project's hooks are the authority for this project's sessions. A foreign repository's own hook was never a gate this project owns: before backlog #829, under `.remember/` every hook was NOT RUN, the push gate included.

PR #724's rounds answered the same line the same way, so `check-merge-ready` keeps it on HOLD. Under the house rule, a HOLD on the plan's own intended change is verified, then merged (docs/dev-process.md, Human-in-the-Loop).

The round cap (docs/review-method.md §0 Q4c) applies, and there is no BLOCKER, so the subject stops here.
