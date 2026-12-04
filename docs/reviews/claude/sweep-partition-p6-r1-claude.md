Reviewed head: d32344bb593dc6d6aa80918d66b44d44a134959e

Branch sweep-partition-p6, commits 9068420a d32344bb on origin/master.

# Claude review, round 1 — backlog #649 Phase 6: `cost_coverage`'s per-target clause deleted

Adversarial mandate: refute the five claims in the brief. All experiments ran on copies (`git archive HEAD` into a
mktemp dir) or by importing the worktree's module from a mktemp script; nothing in the tree was edited except this file.

## Findings

### M1 (Medium) — cut + deal CAN be slower than round-robin on an input only the deleted clause refused; the review's "never slower" is a sample result, not a property

`scripts/check-plan-code.py:1931-1934` (`sweep_partition`, the deal) and the claims at
`docs/reviews/coordinator/architecture-review-2026-12-02-sweep-partition.md` Conclusion §2 ("never slower than under
the round-robin the clause fell back to"), §Conclusion "observations that would make this wrong" (first bullet),
`cost_coverage`'s docstring (`scripts/check-plan-code.py:1768-1772`, "refusing bought nothing for the unpriced entries")
and backlog row 649's ANSWER.

**Breaking input (hand-checkable, table prices taken as the truth for priced rows):** N=38, entries sorted by file:
`scripts/p000.py` 3 entries (5 s a mutation, 60 s control + re-control), `scripts/p001.py` 100 entries (5 s, 20 s),
`scripts/p002.py` 2 entries (40 s, 20 s), and UNPRICED `scripts/zz.py` 4 entries (really 10 s, 60 s). 109 entries,
105 priced = 96.3%, so the floor approves; one share is ceil(109/38) = 3 and zz holds 4.

| | slowest real shard |
|---|---|
| origin/master `cost_coverage(costs, muts, 38)` | refuses: "scripts/zz.py holds 4 entries the table does not price, over one shard's share of 3…" → round-robin |
| round-robin (what master ran) | **100 s** |
| this branch: approved, cut + deal | **135 s** (shard 1: p000's run + one zz entry) |
| cut with zz priced (for scale) | 70 s |

**Cause [M, code].** The priced cut fills all 38 shards, so `first = sum(1 for run in runs if run) % total` is 0 and
the deal starts at shard 1, whatever the priced cut already put there. The cut puts the heaviest-fixed-cost run first
when that target sorts first, and the deal stacks an unpriced entry, plus that target's control + re-control, on top.
Round-robin's shards are uniform, so it does not have this failure. The deal bounds the COUNT of unpriced entries in a
shard (held: see the invariants below), never which shard gets them.

**How general [M].** Random worlds with one unpriced target over one share and under 5%, N in 22/24/30/38/50,
realistic fixed costs (20–200 s control + re-control, 5–40 s a mutation): worst ratio 1.35 (seed 1) and 1.54 (seed 2)
over about 2,800 clause-only inputs each. With f allowed near 0 the worst ratio is 1.99. **The same failure exists on
inputs the OLD rule approved** (worst ratio 1.36 over 3,756 approved inputs). So the defect was introduced by r2's deal,
not by this change. The deletion widens its reach, and it falsifies the review's evidence that the deletion is free.
**On the committed manifest it does not bite [M]:** all 110 single-row drops, cut + deal worst 1,783 s, never above
round-robin's 2,587 s, matching the review. That holds because at 7,170 entries one dealt entry is small against a
~1,670 s shard. The counterexamples are small pools, which is exactly a pull request's selection.

**Fix:**
1. Correct the three texts to say what was measured: "in N random worlds, never slower", with this input as the
   counterexample, plus the bound that does hold, the count bound ceil(u/N).
2. File a row: deal unpriced entries onto the shards in ascending order of their priced estimate, so the least-loaded
   shard goes first, instead of starting from `first`.

Whether the deletion stands is unchanged by this. The clause did not target this failure, and approved inputs suffer it
equally. But the reason the review gives for the deletion, "refusing bought nothing", is false as stated.

### L1 (Low) — the 4,985 s vs 3,780 s comparison is labelled "a nightly" but uses the one-seed (non-schedule) budget

Review Conclusion §4 ("would have cost a nightly its budget") and §2, and backlog row 795. I re-derived the figures
[M] through `sweep-costs.py`'s own `need_s` (SETUP_S 60, SLOWDOWN 1.44, TAIL_RUNS 2, SUITE_TIMEOUT_CEILING 600,
SWEEP_HEADROOM 120): one seed gives 60 + 2,587 × 1.44 + 1,200 = **4,984.8 s** against **3,780 s**. That is the
"other" event (65 min) in `--fit`'s output. The nightly is the `schedule` event, with 2 seeds and a 7,380 s budget;
there round-robin needs 60 + 2 × (2,587 × 1.44 + 1,200) = 9,910 s. The conclusion still holds, since that is also over
budget. Name the event, or quote both.

### L2 (Low) — row 795's "a floor refusal ends in the budget stop" is modelled on the full 7,170-entry pool, but the floor's own reach (per the same row) is a pull request's SELECTION

`docs/backlog.md` row 795. The row says the floor fires only on a pull request adding an unrowed target of 5% or more
of its pool, or over an old run's tree. A pull request partitions its selection (`sweep_plan` → `sweep_pool`), and a
round-robin of a small selection may well fit. The 2,587 s figure applies when the pool is about the whole manifest.
The FAILS IF is written conditionally ("while round-robin's modelled slowest shard is over the budget"), so it is
observable: model `shard_slice` over `sweep_pool` with `need_s`. Only the summary sentence overstates. Scope it to "a
pool near the full manifest".

### L3 (Low) — two texts still describe the per-target clause as a live condition

- `scripts/check-plan-code.py:6386-6387` (the r2 Codex-input case comment): "Coverage is exactly 95% **and each
  unpriced target (95) is within a share (100), so the table is used**." Since #649 the second condition plays no part
  in approval. The comment two lines up was annotated (⟳ #649), but this one was not.
- `scripts/sweep-costs.py:10-11` (module docstring): "refuses a table that no longer covers the **manifest**". Since
  r2 it judges the pool. That is pre-existing, but it is the same drift (r1 model text) that armed this review.

## Answers to the brief

1. **Is the deletion safe?** The sweep's invariants are safe [M]. Over 454 floor-approved random inputs (N 22–60, 1–3
   unpriced targets) there were 0 violations of each of these: every mutation in exactly one shard; no shard over
   ceil(U/N) unpriced; no shard over ceil(u_t/N) of any unpriced target; the priced entries form one contiguous cut in
   shard order (no block split out of order); no empty shard while len ≥ N. **Time is not safe:** M1 is an input where
   the deletion makes the slowest shard 35% slower than master's round-robin.
2. **Numbers [M], from the committed `scripts/sweep-costs.json` at d32344bb:** 7,170 entries, 110 targets, share 189.
   Full cut 1,673 s and round-robin 2,587 s both reproduce. The clause-only single drops are exactly the six named:
   1,693 / 1,707 / 1,669 / 1,716 / 1,694 / 1,672, so the 1,669–1,716 range reproduces. The two floor-refused drops
   are check-plan-code (375) and goal-tree (584). The worst over all single drops is 1,783 s, and none is slower than
   round-robin. 4,985 s vs 3,780 s reproduces as 4,984.8 s, but see L1 for its event label. `--fit` today: FITS, at
   1% to spare (schedule) and 3% (other). **All of these reproduced.**
3. **Callers.** `cost_coverage` is called at `check-plan-code.py:1796`, `:6323`, `:6336` and `:6398`, all with two
   arguments. No other script calls it (grep across `*.py`, `*.yml`, `*.md`, `*.json`, excluding review history).
   `sweep_costs_for(root, muts, total)` keeps its arity for `sweep-costs.py:295` (`shard_holding`) and `:617` (`fit`),
   both unchanged and both still valid. Stale text: L3.
4. **New cases fail when false [M]** (copies of HEAD, `--self-test`):
   - Hand flip A: the deal puts every unpriced entry on shard `first` (`shards[first % total]`). The case "⛔ #649: an
     unpriced target OVER one shard's share … DEALT" went red, along with the two r2 deal cases; 503/509.
   - Hand flip B: the refusal text reverts to "so its block would unbalance a shard". The case "⛔ #649: the coverage
     refusal's text is the CURRENT model" went red; 505/509.
   - Three further reds in both copies are ambient: `node_modules` is absent from a `git archive` copy (HARNESS_TREE
     cases). They were not caused by either flip.
5. **Row 795** — the FAILS IF is observable (L2). The claim needs its scope (L1, L2).

## rc table

| Command | rc | Result |
|---|---|---|
| `check-plan-code.py --self-test` (HEAD) | 0 | 509/509 |
| `sweep-costs.py --self-test` | 0 | 65/65 |
| `check-selftest-counts.py --only scripts/check-plan-code.py` | 0 | 1 of 99 pinned suites verified |
| `check-shipping-sets.py --map docs/marketplace/components.json` | 0 | 0 gaps |
| `sweep-costs.py --fit` | 0 | FITS both events (1% / 3% to spare) |
| hand flip A, copy | 1 | 503/509, the #649 deal case red |
| hand flip B, copy | 1 | 505/509, the #649 text case red |
| random-world experiments (mktemp scripts) | 0 | as reported above |

## NOT RUN

- The full `check-plan-code.py` mutation slice (375 × ~43 s), by design; CI runs it. The three new manifest entries
  were not applied as written. Hand flips A and B were applied instead.
- Nothing ran on a CI runner. Every seconds figure is the table's model, with priced rows taken as the truth. Timings
  of the self-tests were not measured.
- `check-sweep-growth.py` and the expected-mutations count were not run. Both are deferred to landing under the shared
  guards.

VERDICT: NOT CONVERGED
