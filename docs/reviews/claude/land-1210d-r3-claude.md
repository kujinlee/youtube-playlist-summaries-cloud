Reviewed head: dacebaf4a7ba7c29b6a9d203ca24245d4d27bcb6
Verdict: CONVERGED

# land-1210d review round 3, Claude half: a re-check of the r2 fold

Subject: `git diff 034374f115b17ecd3bc98c69f0853bade67b84d1 dacebaf4a7ba7c29b6a9d203ca24245d4d27bcb6 -- scripts`
(4 files). Mandate: try to refute the three claims of the fold.

## Findings

- **R3-L1 (Low)** `scripts/check-merge-ready.py:4942`. The end-to-end case "#680 r1 C3: an unreadable r3 beside
  a readable CLEAN r4 does not HOLD" now passes for a reason its name does not give. Since backlog #924,
  `hidden_rounds` hides the clean r4 (no induced finding, not a HUNT). That leaves one round, so the `len(rounds) < 2`
  clause answers before the readable-clean-round clause is reached. **Input:** apply the C3 mutation
  (`" and not thrashing([r, r]) for r in rounds):\n"` -> `" and False for r in rounds):\n"`) to a scratch copy. Line
  4942 stays green and only the pure case at 4952 goes red. Rebinding the mutation's `expect` to the pure case is
  therefore correct and needed. The cost: the clause has no end-to-end witness, and the name at 4942 now overstates
  what the case covers. A rename or a comment would fix it. Nothing breaks.

There are no Medium or High findings.

## Claim by claim

1. **Shipping-sets pin 418 -> 419: CONFIRMED.** `edges_at` was run over the whole tracked tree. Master's tip
   `2216f57f0` has 418 edges and HEAD has 419. The one gained edge is exactly
   `('scripts/check-decision-scheme.py', 'scripts/check-review-decision.py')`, and none were lost. `ebe5b89bf` and
   HEAD give the same set (419, no change). Self-test: 241/241.
2. **`batch-ci.py` `local_batches()` through `git for-each-ref`: CONFIRMED, and the case can still fail.**
   - `%(symref)` gives the full target refname, so a symbolic ref reads `ref: refs/heads/batch/aimed-at`, the same
     string the old file reader produced. X2-H2 passes in the real run.
   - **Can the "no command touched a local batch ref" case still fail?** I ran three variants, each in a scratch copy
     of `scripts/`:
     - (a) after every git command the fixture runs `update-ref refs/heads/batch/zz-injected HEAD`. Result: **RED**,
       `got [['git', 'fetch', '-q', 'origin']] want []` (232/233).
     - (b) after every command the fixture runs `git pack-refs --all`, which is the CI condition. Result: green,
       233/233.
     - (c) control: the old file reader plus `pack-refs`. Result: **RED** on three cases, including the "no command"
       case and X2-H2's `local_batches() == was`. This reproduces PR #735's CI red.
   - So the new reader sees a created or moved ref, ignores packing, and the old one did not.
   - Self-test in the worktree: 233/233.
3. **`check-merge-ready.py` C4 stub and C3 `expect`: CONFIRMED.** Each mutation was applied to a scratch copy of
   `scripts/`, alongside an unmutated scratch baseline. The baseline is 411/474: the scratch copy is not a git repo, so
   the `main()` cases fail there. Against that baseline:
   - The C3 ("a readable round with no fix-induced finding...") mutant adds exactly one failure: "#680 r1 C3 (pure): a
     readable clean round beside an unreadable one does not HOLD". That is its `expect`.
   - The C4 mutant adds exactly one failure: "#680 r1 C4: parse_round raising a TypeError (a broken rule) is CANNOT
     RUN, not a cannot-judge HOLD". That is its `expect`.
   - Self-test in the worktree: 474/474.

## What was run

- `python3 scripts/check-shipping-sets.py --self-test` -> 241/241, rc 0
- `python3 scripts/batch-ci.py --self-test` -> 233/233, rc 0
- `python3 scripts/check-merge-ready.py --self-test` -> 474/474, rc 0
- `edges_at(REPO, rev)` for rev in `034374f11`, `ebe5b89bf`, `2216f57f0`, `HEAD` (gain and loss as above)
- batch-ci scratch variants (a), (b) and (c) as above
- check-merge-ready scratch: baseline, C3 mutant and C4 mutant, failures diffed against the baseline

VERDICT: CONVERGED
