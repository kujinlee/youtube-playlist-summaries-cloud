# land-1208b-shards — round 4, coordinator

REVIEW GAP: claude — alternation. Claude took round 3, so the Codex half reviews the post-r3 delta 9243fa77..66498ee9. That delta holds the fixes for the reds of PR #725's CI runs 48296292616 and 48300100996:
- 1dea3b96: two ci-capacity fixture paths /home/u → /tmp/u, after the sweep's HOME_ESCAPES preflight refused all 68 shards;
- 42d4b641: shard 12, retiring an equivalent check-plan-code mutation, pin 417 → 416;
- 6b8d1882: shard 13, check-review-recorded's suite now reports a crash as `[FAIL]`, plus the R1-CL-M1 case;
- 66498ee9: shard 65, goal-tree's #851 case reads a missing fragment as red.

Verdict: CONVERGED, Findings: none (docs/reviews/codex/land-1208b-shards-r4-codex.md). All 28 LOOSENING-CHECK ids were answered "not a loosening".

Coordinator check of the one deletion, since a single CONVERGED is not proof: `sweep_costs_for` (scripts/check-plan-code.py:1922-1925) returns `load_sweep_costs(root)`'s `costs` unchanged whatever `muts` is, and `muts` reaches only `why` through `cost_coverage`. So `sweep_plan(root, muts, select, n)[0]` cannot depend on `select`, and the retired mutation is equivalent. What `select` still decides is `why`, which feeds main's PARTITION line (the mutation "backlog #588 r2: main judges the table against the whole manifest") and the pool (`sweep_pool`, which has its own entry).

FILED for the next docs batch, not folded:
- **R4-CO-L1 (LOW).** Suites that print their cases only at the end lose every red when the body crashes. check-review-recorded now catches that (6b8d1882); goal-tree and the other end-printing suites do not. Three of this PR's four sweep reds had this shape.
- **R4-CO-L2 (LOW).** A converged fix branch never runs the CI-only checks (HOME_ESCAPES preflight, the sweep). Integration found six reds that no branch's own rounds saw.

This is round 4, which is past the cap (docs/review-method.md §0 Q4c). It converged with no BLOCKER, so the subject stops here.
