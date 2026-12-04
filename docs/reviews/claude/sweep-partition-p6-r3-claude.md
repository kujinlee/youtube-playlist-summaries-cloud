Reviewed head: 09a1af613b10d4fb155b4853d89b5e4070ccd4ff

# sweep-partition-p6 — round 3, Claude half (Codex skipped by alternation)

**Subject:** commit `c390bb80` ("sweep_partition deals over the runs that exist, so the #588 force-split mutant is
attributed", backlog #649). HEAD `09a1af61` adds only a merge of `origin/master` (ledger rows), which is not the subject.
The diff: `order = sorted(range(len(runs)), …)` and `shards[order[j % len(order)]]` in place of `range(total)` /
`j % total` (`scripts/check-plan-code.py:1969`, `:1972`), plus two re-bound mutation anchors in
`scripts/mutations/check-plan-code.json` (the r2 order mutant and the #649 r1 deal-order mutant).

## Findings

None. Each refutation attempt below failed to find a defect.

### (1) Does dealing over `len(runs)` change any placement the old code got right? — No (measured)

`_cost_cut` returns exactly `total` runs on every path for `total >= 1`: `len(muts) <= total` pads with empty runs;
otherwise the bisection's `hi` starts at the whole estimate plus the largest reserve (one run) and only ever moves to a
cap whose greedy cut has `<= total` runs, and the force-split loop raises the count to exactly `total`. So
`len(runs) == total` and the change is behaviour-neutral on correct code.

Differential test, old (`c390bb80^` form) against new, on a `git archive HEAD` copy: **8,000 random inputs** (two seeds
of 4,000), `total` 1–12, 1–8 targets, entry counts drawn to hit 0, 1, `total−1`, `total`, `total+1` and up to 80;
pricing modes all-priced, none-priced (zero priced runs), mixed, and an all-zero-cost table (a run with no cost).
Result: `new != old` in **0**; partition violations (an entry missing or duplicated, shard count ≠ `total`, an empty
shard while entries ≥ `total`) in **0**; `len(runs) != total` in **0**.

`total = 0` (the one value where `_cost_cut` would return a run count different from `total`) is unreachable:
`parse_shard` refuses any shard of zero shards (`1 <= index <= total`).

### (2) Still a partition? — Yes

Covered by the same 8,000 inputs (0 violations) and by the self-test's partition cases (510/510).

### (3) Do the mutations go red on the case they name? — Yes, both applied by hand on a copy

| Mutant (applied to the archive copy) | Named case | Result |
|---|---|---|
| `while len(parts) < total:` → `while False:` (#588 force-split, the CI shard 13 subject) | "⭐ #588: fewer greedy runs than N are FORCE-SPLIT, so no shard is empty" | `[FAIL]` printed for it, **0 tracebacks**, 504/510 |
| `order = sorted(range(len(runs)), …)` → `list(range(len(runs)))` (r2 order, re-bound) | "⭐ r2: the deal starts at the first shard the priced cut left EMPTY …" | `[FAIL]` printed for it, 0 tracebacks, 505/510 |
| **Control:** the force-split mutant on the PRE-commit code | — | **IndexError traceback**, no case attributed |

The control reproduces the CI failure the commit describes, and the fix turns it into an attributed kill. (The three
`HARNESS_TREE` / `node_modules` failures in both runs are ambient: the archive copy has no `node_modules`; they are
present in every run of the copy.) All-manifest anchor resolve on HEAD: 7,236 edits, **0** unresolved.

### (4) Regresses an r1/r2 fix? — No

The r1 lightest-first order, the r1 reserve, and the r2 unpriced-deal bound are all pinned by self-test cases that pass
(510/510), and the differential test shows the function's output unchanged on every input sampled. `sweep-costs.py`
(which calls `sweep_partition` directly) passes its self-test.

## rc table

| Check | rc | Result |
|---|---:|---|
| `check-plan-code.py --self-test` (worktree) | 0 | 510/510 |
| `check-sweep-growth.py --base origin/master` | 0 | growth 61.4 s, allowance 62 s — OK |
| `sweep-costs.py --self-test` | 0 | 65/65 |
| `check-plan-code.py --mutate . --only scripts/check-plan-code.py` | 2 | REFUSED LOCALLY — 398.9 min predicted vs 10 min local budget |
| Force-split mutant, self-test on copy | 1 | named case `[FAIL]`, 0 tracebacks |
| r2 order mutant, self-test on copy | 1 | named case `[FAIL]`, 0 tracebacks |
| Control (force-split on pre-commit code) | 1 | IndexError traceback |
| Old/new differential, 8,000 inputs | 0 | 0 differences, 0 violations |
| All-manifest anchor resolve | 0 | 0 unresolved of 7,236 |

## NOT RUN

- **`check-plan-code.py --mutate . --only scripts/check-plan-code.py`** — refused by the local budget (377 mutations ×
  63 s ≈ 399 min). Treat as NOT RUN; the PR's CI shards run it. The two mutations the subject touches were applied by
  hand instead (above).
- CI shard 13 re-run — not available to this half.

VERDICT: CONVERGED
