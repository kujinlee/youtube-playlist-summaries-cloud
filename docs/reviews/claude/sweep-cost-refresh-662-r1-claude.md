Reviewed head: 5f206c9512378ebf59ffb82cefa27a235709276d

# PR #665 (issue #662 sweep cost-table refresh) — Claude adversarial review, round 1

Base origin/master 0c059222 (also the fork point). Scratch: a detached tree at 1dc84be1 and the 38 shard logs of
nightly run 46168422652, plus shards 18-21 of the red nightly 46287430957, all fetched with read-only `gh api`.

## What I tried to refute, and what held

1. **Table = `sweep-costs.py` output apart from the two hand-kept rows — HELD, exactly.**
   `sweep-costs.py --run 46168422652@1dc84be1 <tree@1dc84be1> <logs> --out <scratch>` exits 0 ("38 shards, 6832
   mutations attributed", 107 targets, defaults `{mutation: 11.868, fixed: 24.278}`). Diffed against
   `scripts/sweep-costs.json`: `schema` and `defaults` identical; all 105 shared target rows identical; the only
   differences are the two hand-kept rows and their two `sources` strings.
2. **The hand-kept rows — HELD.** Both are byte-for-byte the rows on origin/master. `bbf866f5` (#651, the
   `explainer-serve` self-test growth) and `80def99b` (#656, `check-sweep-growth.py`) are both descendants of
   1dc84be1, so the green run did predate them; the regenerated 9.027 s/mutation for `explainer-serve.py` is the
   pre-#651 suite. `parse_sweep_costs` (`scripts/check-plan-code.py:1701-1717`) only requires `sources` to be a
   non-empty list of strings; `sources` is otherwise only printed (`:1945`). The defaults are the P90 over the 107
   measured targets, not over the hand rows, matching what the tool writes.
3. **Coverage and `--predict 38` — HELD.** Over the current 6,964-entry manifest, `cost_coverage(..., 38)` returns
   None for the branch table. `sweep_partition` + `shard_estimate` give slowest 1,415 s, fastest 1,292 s, mean
   1,399 s per seed (master's table: 1,369 s slowest). Note `sweep-costs.py --predict` predicts the table it just
   BUILT (without the hand rows: 1,235 s slowest), so the PR's 1,415 s must have come from the committed table;
   it does.
4. **Ledger row — HELD.** Four keys, valid date, non-placeholder reason. `check-sweep-growth.py --base
   origin/master` rc 0: growth 2,777.8 s, allowance 2,778 s. The `+497 s` for check-shipping-sets reproduces:
   220 × (17.458 − 15.224) + (18.357 + 17.642 − 15.493 − 15.261) = 496.7.
5. **"Shard 20's timeout was mostly runner variance" — REFUTED.** See M1.

## Findings

### MAJOR

**M1 — the PR body's diagnosis of shard 20 is wrong: the slowness is in WHICH check-shipping-sets mutations
shard 20 held, not in its runner; the new cut still under-prices the same block, so its real headroom is ~1.1×,
not 1.23×.** (PR #665 body, *What it does NOT fix*; and `scripts/sweep-growth.jsonl:9`, "so shard 20's cut no
longer under-prices check-shipping-sets".)

Evidence, from the progress-line gaps (two-seed seconds per mutation, matched by mutation label across runs):

| Mutations | Red run 46287430957 | Green run 46168422652 (same mutations, other runners) |
|---|---|---|
| held by red shard 19 (87) | 24.6 | 33.2 (green shards 22-23) |
| held by red shard 20 (82 matched) | 39.8 | 38.6 (green shards 23-25; green shard 24's 72 of them: 39.1) |

- Red shard 20's mutations cost the SAME in the green run (38.6 vs 39.8, 1.03×). The 1.6× is between shards 19's
  and 20's mutation SETS; red shard 19's runner was the fast one (0.74× of green), not 20's the slow one.
- Per-mutation gaps correlate at r = 0.81 between the two runs over the 169 matched mutations — the cost is a
  property of the mutant (how far into the suite it runs before a case fails), and it varies within the target.
- The table prices a target by its MEAN (17.458 s/seed). The new partition (branch table, current manifest) puts
  79 check-shipping-sets mutations on shard 20 — essentially the same expensive tail. Their green-run cost sums to
  ~2,936 s for 77 matched (mean 38.1 two-seed, i.e. ~19.05 s/seed, +9% over the row), ~3,010 s for 79, plus
  control + re-control (~72 s) and ~31 s startup ≈ **3,115 s against the 3,480 s budget: ~1.12× headroom on the
  GREEN run's own runners**, versus the PR's "2,830 s plus startup … 1.23×". Shards 19 and 21 (also 1,415 s
  predicted) would cost ~2,557 s and ~2,890 s — the prediction is flat, the reality is not.

Why it matters: the follow-up the PR promises ("more shards, a longer timeout, or fewer seeds") is framed as
runner headroom. The defect the evidence points to is intra-target cost heterogeneity, which a per-target mean
cannot express however often the table is refreshed; and shard 20 remains the likeliest red with this PR merged.

Fix: (a) correct the PR body's *What it does NOT fix* section to the measured cause and the ~1.12× headroom (and
the ledger row's "no longer under-prices" to "prices it at the mean; the tail block is still ~9% under");
(b) file the follow-up as intra-target heterogeneity — e.g. price per mutation (the logs already attribute each
mutant's gap) or cap a single expensive target's share of a shard — alongside the headroom options. The table
change itself is correct and need not change.

### MINOR

None.

### NIT

**N1 — the two hand-kept rows carry stale `mutations` counts.** `scripts/sweep-costs.json`, rows
`scripts/explainer-serve.py` (`mutations: 127`; manifest now 146) and `scripts/check-sweep-growth.py`
(`mutations: 40`; manifest 44, and its own `sources` string says "44 mutations"). No reader uses the field
(`parse_sweep_costs` reads only control / recontrol / mutation), and it is pre-existing on master, so harmless;
fix by setting them to the manifest counts, or leave and note it in the body.

VERDICT: NOT CONVERGED
