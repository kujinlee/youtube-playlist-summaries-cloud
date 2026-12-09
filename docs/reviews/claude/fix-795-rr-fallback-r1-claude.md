Reviewed head: 8af46a537930ed45b2d1e7c99914797d948547ba

# fix-795-rr-fallback — review round 1, Claude half

- **Subject:** backlog #795: a cost table that loads but is under the 95% coverage floor is still cut by, not sent to round-robin.
- **Branch / head:** `fix-795-rr-fallback` at `8af46a53`, base `2734ac8d` (`git diff 2734ac8d..8af46a53`).
- **Mandate:** try to REFUTE the fix. Scratch: `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/r795cl/`.

## What I tried, and what held

1. **Partition invariant, all three outcomes** (`degenerate.py`). Over 400 random manifests (1–8 targets, 1–30
   entries each) × 7 tables × N ∈ {1, 2, 3, 7, 38, 66}, through `sweep_costs_for` → `sweep_shard` for every index:
   tables were empty-targets, one row, stale rows only (no target in the pool), all-zero costs, NaN defaults,
   huge defaults with a zero row, and no file. **0 violations**: every mutation in exactly one shard, no empty
   shard while there are ≥ N entries. Outcomes reached: `fits`, `under`, `none` as expected (empty / NaN /
   missing → `none`; stale-only → `under`). A stale-only table under the floor (0 priced) gives a shard set
   IDENTICAL to round-robin (the deal over an all-empty cut visits shards 1..N in order) — so the degenerate
   case degrades to exactly the old fallback.
2. **The under-floor warning.** Same sweep: `"UNDER THE COVERAGE FLOOR" in partition_line(...)` iff
   `(costs, why)` with both set — 0 mismatches. `main` prints the stderr WARNING and the `::warning` only in the
   new `elif _cwhy:` arm, which is reached only when `_costs` is not None and `_cwhy` is set. Not printed when
   `shard is None` (no partition) — correct.
3. **Consumers of `sweep_costs_for`'s return.** `sweep_plan` (pass-through), `mutate_delivered:2629` (`[0]`,
   same `sweep_plan` call as `main`, so the run and the PARTITION line agree), `main:10051`, `shard_refusal`
   (fed `_costs`, the same table the run cuts by), `sweep-costs.shard_holding:297` (`[0]` — the RUN TREE's own
   module, so an old tree keeps its old rule and a new tree's parser cuts as the new run did), `sweep-costs.fit:619`
   (refuses `why` too). `check-sweep-growth.py` uses `load_sweep_costs` directly and is unaffected. Nothing in
   `.github/workflows/ci.yml` parses the PARTITION text (comments only).
4. **Is cut + deal actually safer?** (`measure.py`, committed manifest at HEAD: 8,050 entries, 113 targets,
   N = 66; every partition priced by the FULL table as truth; `need` = `sweep-costs.need_s`.)

   | rows removed | under floor | cut + deal slowest | vs RR | need, 1 seed (budget 4,080) | need, 2 seeds (budget 7,980) |
   |---|---|---|---|---|---|
   | none — round-robin | — | 2,961 s | 1.00 | 5,524 | 10,989 |
   | largest target (701 entries) — the builder's | yes | 1,898 s | 0.64 | 3,993 | 7,926 |
   | the two COSTLIEST targets (637 entries) | yes | **2,150 s** | 0.73 | **4,356 — over** | **8,652 — over** |
   | half the targets (4,272 entries) | yes | 2,457 s | 0.83 | 4,798 — over | 9,537 — over |
   | all but the cheapest 10% (prices only cheap) | yes | 2,963 s | **1.0007** | 5,526 | 10,993 |
   | every target (stale table) | yes | 2,961 s | 1.00 | 5,524 | 10,989 |

   So: never materially worse than round-robin on these shapes, and much better whenever the table prices most
   of the cost. But the adversarial removal (the two costliest targets, chosen by real total cost, just over 5%
   of entries) misses BOTH budgets — see R1-CL-L1. A table pricing only cheap targets is 2 s SLOWER than
   round-robin (ratio 1.0007): negligible, but it is a counterexample to "never worse".
5. **Mutations, hand-applied on `git archive HEAD` copies outside the repo** (`apply.py` asserts each edit's
   anchor occurs exactly once):
   - `sweep-costs.json` "--fit prices a table under the coverage floor": 65/66, the ONLY red case is its named one. ✔
   - `check-plan-code.json` "a table under the floor sends the run to round-robin again": see the result line below.
   - `check-plan-code.json` "the PARTITION line says nothing of the floor": see below.
   - `check-plan-code.json` "main() prints no annotation for a table under the floor": see below.
6. **Gates at `8af46a53`:** `check-plan-code --self-test` 607/607 rc 0; `sweep-costs --self-test` 66/66;
   `check-sweep-growth --base 2734ac8d` OK (growth 46.2 s, allowance 47 s); `check-reference-namespace --base
   2734ac8d` OK; `check-docs` OK; `check-ratchet-contract` OK.

**Mutation results** (`check-plan-code --self-test` on each copy). Three cases are red in EVERY copy for an ambient
reason — the archive has no `node_modules` ("every HARNESS_TREE entry is present…", "a complete stage reports no
problems", "...and every entry actually arrives…"); excluding those:
- "sends the run to round-robin again": 6 red, the named case ("⛔ #795: the COMMITTED manifest with its largest
  target's row lost…") among them, with the #795 main() case, the `mutate_delivered` call-site case, the
  `sweep_costs_for` case, the `sweep_plan` case and the #649 text case. ✔ killed by its named case.
- "the PARTITION line says nothing of the floor": 2 red — the named #649 text case AND the #795 main() case
  (which also reads the PARTITION prefix). ✔ killed by its named case; not "only" its named case.
- "main() prints no annotation": 1 red, only its named case. ✔
- `sweep-costs` "--fit prices a table under the floor": 1 red, only its named case. ✔

## Findings

### R1-CL-L1 (LOW) — the under-floor PARTITION line asserts "round-robin no longer fits the budget" for every pool, and the cut it defends can itself miss both budgets

`scripts/check-plan-code.py:2126` prints, on EVERY under-floor partition, `— round-robin no longer fits the
budget at this size (backlog #795)`. Nothing computes that. The backlog row itself says the floor's real reach is
"a pull request that adds a target of 5% or more of its POOL without a row" — i.e. a pull request's SELECTION,
often a few dozen entries, where round-robin fits easily. There the line states a budget fact that is false.
Repro: `partition_line(costs, why, {"scripts/b.py","scripts/c.py"})` from the #649 case (190 entries, every
one dealt) prints that sentence; and with 0 targets priced the shard set is round-robin's exactly (item 1
above), so the line both claims a cut and says round-robin does not fit, for a shard that IS round-robin.
Separately, the measurement in item 4: an under-floor table missing the two costliest targets models at 4,356 s
(other, budget 4,080) and 8,652 s (schedule, budget 7,980) — the cut is not a guarantee either; the backlog row
says so honestly ("NOT guaranteed to fit"), the line does not need to promise it, and it does not. Fix: word the
clause by what is known ("round-robin is not used: at the full manifest it models over the budget", or drop it).
No behavioural defect.

### R1-CL-L2 (LOW) — two docstrings still state the floor as a guarantee about the RUN

- `scripts/sweep-costs.py:10-12`: "check-plan-code also refuses a table that no longer covers the POOL a run
  partitions … so the defaults only ever price at most 5% of its ENTRIES". After this fix the run is cut by an
  under-floor table, so the defaults can price any share of the entries the run partitions; only `--fit` refuses.
- `scripts/check-plan-code.py:1883-1885` (`cost_coverage`): "What the floor bounds is a COUNT: at most 5% of the
  ENTRIES are priced at the defaults (`shard_estimate` prices …, and `sweep-costs.py --fit` and
  `check-sweep-growth.py` read that estimate)". Lines 1876-1878 above it were updated; this paragraph now
  contradicts them for the run. (`check-sweep-growth.py` never calls `cost_coverage`, so that half of the
  sentence was already loose.)
Fix: say the floor gates `--fit`'s prediction and the loud line, not which entries the run prices.

### R1-CL-L3 (LOW) — the new committed-manifest case's premise is "the largest target is over 5% alone", not checked

`scripts/check-plan-code.py:7744-7745`: `_rbig` is the target with the most entries, and the first expected value
is `bool(_rf[1]) == True` (under the floor). Today `goal-tree.py` has 701 of 8,050 (8.7%). If the manifest grows
past ~14,000 entries without that target growing, or the target is split, removing one row no longer crosses the
floor and the case goes red with no defect present — loud, so not dangerous, but a reader of `got (False, …)`
must rediscover why. Drop targets by size until `cost_coverage` refuses (as `measure.py`'s
`costliest-until-under` does), or assert the premise as its own case. `_rn = 66` is likewise a copied number
(ci.yml's N); it only selects the N the slowest-shard comparison is made at, so drift is harmless.

## Not findings (checked)

- `_pool_wiring(event="push")` sets `GITHUB_ACTIONS` and the `finally` pops every `_gh` key (now including
  `GITHUB_ACTIONS`) before restoring — no env leak into later cases.
- The re-anchored #588 annotation mutation (`check-plan-code.json:4408`) is unique after the new `elif` arm
  (its anchor now includes the `ROUND-ROBIN FALLBACK` print line).
- `sweep-costs.py --fit` refusing an under-floor table leaves `verify` red exactly as before the fix (it raised
  `Refused` on `(None, why)` then).

Three LOWs, no BLOCKER/HIGH/MEDIUM: the behaviour holds under every refutation attempted (partition, warning
routing, consumers, mutations, gates); the findings are wording and one brittle premise.

VERDICT: CONVERGED
