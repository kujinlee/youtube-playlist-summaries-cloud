Reviewed head: 610c0d7ac6f4494c50db964691f0d792d771f2a7

# handoff-age-1120, round 5 (Claude): the moved edge pin

Subject: `git diff b28070ac4..HEAD -- scripts` (the pin in `scripts/check-shipping-sets.py` and its comment).

## Findings

None.

## Held

- **A. The pin is right.** The checker's own `edge_pairs` over the 140 tracked `.py` files gives 493 edges, and `pin_verdict` hashes them to `f1d50274dba63b3d`. `branch_edges` against `origin/master` (`3523d2c35`, also the merge base) gives exactly three gained, `compaction-state.py` -> `check-plan-progress.py`, `goal-tree.py`, `prune-merged-worktrees.py`, and none lost. Without those three, the set hashes to the old pin (490, `8de2f7fbbb4bfd54`).
- **B. The comment is right.** In `scripts/compaction-state.py` the three names appear only inside the self-test: lines 3371 and 3388 (`goal-tree.py` and `prune-merged-worktrees.py`, written with `write_text("")`) and line 3407 (`check-plan-progress.py`, copied by `scratch_project`).
  - Outside the self-test, `_load` names only `gates-for-pr.py`, `session-state.py`, `check-compaction-boundary.py` and `check-ask-store.py`.
  - Two of those can load a named script themselves, on paths this file does not take. `check-compaction-boundary.py` loads `check-plan-progress.py` in `_plan_progress`, but the only function used from it is `session_checkout`, which does not call that. `session-state.py` loads `goal-tree.py` in `_goal_tree`; a walk of the names used from the seven functions called here does not reach it, with local names left out. (A first walk without that exclusion did reach it, only because `fetch` has a parameter called `main`, the name of the module's `main()`; `fetch` does not call that function.)
  - A real `--handoff-age` run, with an audit hook on `open`, opened none of the three.
  - The real `session-state.sh` runs `goal-tree.py` and `prune-merged-worktrees.py` itself. That is not new in this PR and is not an edge of `compaction-state.py`.
  - No shipping list needs a change: `components.json` already excludes `compaction-state.py` as governance. `--map`, the whole `--closure` and the subsets `explain-wave-1` to `explain-wave-4` each exit 0 with `0 gaps`.
- **C. No other list found behind.** Exit 0 from `check-selftest-counts.py --only scripts/compaction-state.py`, `check-ratchet-contract.py`, `check-fixture-variation.py`, `check-plan-code.py --anchors .` (126 manifests, 11422 entries) and `check-sweep-growth.py` (growth 301.0 s, allowance 301 s). The old hash remains only in an earlier review document, as history.
- **D. Not a loosening.** The comparison is unchanged and exact, on count and hash. Through `pin_verdict` with the new pin: each of the 493 single-edge removals is red, one added edge is red, and one swapped edge (count still 493) is red.

## Not checked

- The full self-test of `check-shipping-sets.py`: the coordinator runs it. The pinned case was exercised here through its own functions, not through the suite.
- Mutations were not run; only their anchors were read.
- The call walk in B is static and by name. Only `--handoff-age` was observed at run time, not `--snapshot`, `--print` or `--warn`.
- `--map` and the whole `--closure` were first cut off by my own 60 s limit; the results above are from the complete second runs.

VERDICT: CONVERGED
