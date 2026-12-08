# fix-862-speed round 1 — coordinator

Subject: 52dac4a7 (PR #718's mutation-shard speed fix: goal-tree.py opts into the early stop; the slowest backlog #862
cases are faster). One half, Codex: `docs/reviews/codex/fix-862-speed-r1-codex.md`, **NOT CONVERGED**.

REVIEW GAP: claude — the weekly usage stop (85%, new agents refused at 84.6%) blocks a Claude reviewer agent; the
Claude half is owed after the owner's weekly reset.

## Findings

| # | Finding | Sev | Action |
|---|---|---|---|
| M1 | Case 721 can pass without reaching the delayed ref listing: if an earlier git call uses up the shortened 0.4 s budget, the reader exits before listing, and the assertions (no `cat-file`, the NOT READ line) still hold. Codex's control: the post-listing deadline guard removed plus a 0.45 s delay on `git refs verify` gave 735/735 | MEDIUM | FOLDED by the coordinator (a two-line test change): `late_listing` records that it was reached and the case asserts exactly one listing |

## Fold evidence

- `goal-tree.py --self-test`: 735/735 on the fold.
- Codex's masking mutant rebuilt on a throwaway worktree of the fold: 734/735, case 721 FAILS with
  `got (0, 0, True), want (1, 0, True)` — the case now refuses a pass that never reached the listing.

## Also checked by Codex and held

Early stop routes every comparison through `State.record`, so a named case must fail before a mutant is reported
stopped; the unmutated suite keeps its count and exit code; the fast-import fixture builds each branch as master plus
one distinct ask; row 331's anchor resolves to the sweep around the suite body. `suite_stop.py --self-test` 31/31.

## Next

Round 2 = the Claude half (alternation), after the weekly reset. Push when CI has a free slot, to measure whether the
goal-tree mutation shard now fits its 4080 s budget.
