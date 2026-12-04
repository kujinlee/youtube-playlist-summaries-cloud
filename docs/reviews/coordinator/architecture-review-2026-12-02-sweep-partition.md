Reviewed head: 585e7e7920ac (origin/master), plus this branch's own change

# Architecture review (Phase 6) — backlog #649: the mutation sweep's cost partition (`cost-partition`)

- **Subject:** `scripts/check-plan-code.py` — `cost_coverage`, `sweep_costs_for`, `sweep_plan`, `sweep_partition`,
  `partition_line` — and their two outside callers, `scripts/sweep-costs.py` (`shard_holding`, `fit`).
- **Armed by:** THRASHING, in PR #590 (backlog #588). Round 2's X2 was caused by round 1's fold; round 3's C3-L1
  was caused by round 2's fold; both in `cost-partition` (`sweep-affine-r{2,3}-coordinator.md`).
- **Read first:** backlog row 649 (whole), `sweep-affine-r{1,2,3}-coordinator.md`, the five functions above,
  `CONTEXT.md` and `docs/adr/` (neither mentions the sweep's partition, so no ADR is re-litigated),
  `docs/review-method.md` (*the arming condition — full account*, *the stop condition*). For shape,
  `architecture-review-2026-12-01-754-ci-sweep-shape.md`. Nothing under `.claude/plans/` was read.
- **Changed by this review:** `cost_coverage` (the per-target clause deleted, the remaining text rewritten), its
  cases and mutations, one `ci.yml` comment, backlog rows 649 and 795, this file.
- **Tagging:** **[M]** = measured by me (a command run, or code quoted). **[I]** = inferred.
- **Instruments [M]:** three scripts in the session scratchpad (`p6-649/exp.py`, `exp_floor.py`, `real.py`), each
  importing the worktree's `check-plan-code.py` and calling its functions; `mut.py` applies manifest entries to
  copies of the tree. Python 3.14. Baseline `check-plan-code.py --self-test` 508/508 before the change.

## Conclusion

**The per-target clause is not dead code — inputs exist that only it refuses — and on a measured sample refusing
them did not make the run faster, while on the real manifest refusing models the run over its budget. It is
deleted. The 95% floor is the only coverage rule; it counts ENTRIES priced at the defaults, and it is not a
balance rule. BLOCKERs: none.**

⟳ **Round 1 (both halves) refuted point 2 as first written, "never slower".** Two inputs exist where cut + deal is
slower than round-robin: Codex's (N=30) 103 s against 102 s, and Claude's (N=38) 135 s against 100 s. The cause
was the deal, which started at shard 1 whatever the cut had put there, and it hit inputs the old rule approved
too. The r1 fold changed the deal (§6); both inputs are now no slower than round-robin. The bound that holds is a
MEASURED one, stated in point 2.

1. **Inputs that only the per-target clause refuses exist, at N of 22 and above [M].** Over every list of up to
   400 entries with one unpriced target, at every N to 60: 59,332 inputs were refused by the per-target clause
   alone, 216,667 by the floor alone. The smallest N with one is 22; none exists at N ≤ 20, where a target over
   one share (`> len/N`) is already over 5%. At CI's N=38 the smallest is 60 entries with 3 unpriced (share 2).
2. **On a sample of those inputs, refusing did not make the run faster [M].** 300 random manifests in that region
   (3–40 priced targets, 1–3 unpriced with a real cost the table never saw, N in 24/30/38/50): the real slowest
   shard under cut + deal was not slower than under the round-robin the clause fell back to in any of the 300 —
   ratio 0.24 to 0.89, median 0.56. ⟳ r1: that is a sample bound, not a property; the two counterexamples above
   are outside it. After the r1 deal fix, over 6,000 harsher floor-approved inputs (1–6 priced targets, 20–200 s
   control + re-control, two seeds of 3,000), cut + deal was slower than round-robin in 53, worst ratio 1.39 —
   against 208, worst 1.40, under the old deal. ⚠ #649 r2 (Codex 2): the generator and seeds lived in a session scratchpad and are NOT in the tree, so these two figures cannot be re-run from this repo; read them as one observed sample. Codex's own 2,000-input sample, on a different distribution, found 27 slower, worst 1.395. The control group, 300 manifests the old rule APPROVED, gives the same picture: 0.31 to
   0.89, median 0.53. The clause does not separate a dangerous input from a safe one.
3. **Why: the deal already holds the bound the clause was written for [M].** In all 600 partitions no shard held
   more than `ceil(u_t / N)` entries of an unpriced target `t`, nor more than `ceil(U / N)` unpriced entries in
   all. That is round-robin's own exposure. The clause's text, "its block would unbalance a shard", describes
   the r1 partition, where an unpriced block was placed by its estimate. Since r2 there is no block.
4. **On the committed manifest the clause would have cost a nightly its budget [M].** 7,170 entries, 110 targets,
   N=38, one share 189. Drop one target's row, as a rename does: for 6 of the 110 (`check-main-drivable`,
   `check-merge-ready`, `check-publishability`, `check-shipping-sets`, `check-usage-pace`, `strace_reads`, each
   207–232 entries, 2.9–3.2%) only the per-target clause refused. The run it sent to round-robin models at
   2,587 s for the slowest shard; cut + deal models at 1,669–1,716 s. The full cut is 1,673 s. Over all 110
   single drops cut + deal's worst is 1,783 s, and it was slower than round-robin in none.
   Model against model, the table's prices taken as the truth — not a CI measurement.

**The observations that would make this conclusion wrong:**

- **A partition where cut + deal is slower than round-robin on the same input.** ⟳ r1: FOUND — see the note under
  the conclusion. It does not reverse the deletion: the same failure hits inputs the clause approved, and the
  clause did not target it. The bound stated now is the measured rate in point 2. A table whose PRICED rows are
  badly wrong is a different failure (backlog #754's subject), which no coverage rule sees.
- **An unpriced target whose entries are not contiguous in the manifest.** The per-target bound in point 3 needs a
  target's entries dealt to consecutive shards. `load_manifests` builds them contiguous; the aggregate bound
  `ceil(U / N)` holds either way.

## 1. The thrashing, and whether a redesign removes it

**What happened [M]** (the three coordinator documents). r1 added `cost_coverage` with two clauses, both defending
one model: an unpriced target is priced at the defaults and placed by that estimate. r2 found the per-target
clause was not the aggregate bound it stood in for, and changed the MODEL: unpriced entries are dealt. It kept
both clauses "as the floor on when a table is worth cutting by" and did not ask what each still protected. r2 also
moved the judged list from the manifest to the pool. r3 found both refusal texts still told the r1 story.

**The shape [I].** Each fold replaced a mechanism and kept the guard written for the old one. A guard that
outlives its mechanism has no behaviour to be wrong about, so the next round can only find its prose stale —
which is what r3 found. Rewording the two strings (the row's "first step") would have left a clause whose text
can only describe why it exists, never what it prevents.

**Can a redesign remove it? Yes, by deletion [M].** With the clause gone `cost_coverage` reads one thing, the
priced share of the list it is given, and no longer reads N. The text has one model to state. The case
"⛔ #649: the coverage refusal's text is the CURRENT model" writes the reason in full from the pool's own numbers
and then asks the run what it did, so a later change of model reds the text.

## 2. What the 95% floor is for

**It is not a balance rule either [M].** 300 worlds the floor refuses (unpriced share 5–60%): cut + deal was
slower than round-robin in none, ratio 0.32 to 0.93, median 0.63. On the real manifest the two single drops the
floor refuses (the two targets over 358 entries) model below round-robin too.

**What it bounds [M, code].** `shard_estimate` prices an unpriced entry at the table's defaults (`_item_cost`).
Two readers trust that estimate: `sweep-costs.py --fit` (`fit` calls `sweep_costs_for` and is CANNOT RUN when it
refuses) and `check-sweep-growth.py` (prices an unpriced target by `_item_cost`'s rule). The floor caps the share
of the ENTRIES priced by a guess at 5%. ⟳ r1 (Codex 2): it does NOT cap the share of the estimated COST that is a
guess — 95 entries at 1 s beside 5 defaulted at 1,000 s pass, and about 98% of that estimate is defaults. That is
now what `cost_coverage`'s docstring says.

**The floor's FALLBACK is the open question — filed, not changed (backlog #795).** A floor refusal sends the run
to round-robin. `partition_line`'s docstring calls that "the shape the sweep ran on for months" and says it costs
"balance (time), never coverage". At 7,170 entries that is no longer so **[M]**: round-robin's slowest shard
models at 2,587 s, and `--fit`'s own formula gives, for one seed (the non-schedule event), 60 + 2,587 × 1.44 +
1,200 = 4,985 s against the 3,780 s budget; for the nightly (the `schedule` event, two seeds),
60 + 2 × (2,587 × 1.44 + 1,200) = 9,910 s against 7,380 s. ⟳ r1 (Codex 3): both are MODELLED — the slowdown and
the tail allowance are `--fit`'s, and no CI run has shown it. By that model the budget stop would end such a
shard with mutations not reached — red and loud, but not "every mutation still measured". It applies to a pool
near the full manifest; a pull request's selection is smaller, and its round-robin may fit. Keeping the cut and annotating loudly would deliver the same signal. I did not change
it: it reverses a stated design choice, and its reach is small (§3, first item).

## 3. What was decided in this effort that is not written down

- **Both coverage rules are unreachable on a green tree [M].** The case "⛔ r1: the COMMITTED cost table loads and
  costs EVERY target this repository's manifests mutate" reds the suite when any target lacks a row; today 0 of
  110 lack one. So the floor fires only where that case is already red (a pull request that adds a target without
  a row, while its sweep shards run), or over an old run's tree in the log parser. Written now in backlog #795.
- **`total` stays in `sweep_costs_for` and `sweep_plan`, unread [M].** `sweep-costs.py:shard_holding` calls
  `sweep_costs_for(tree, muts, total)` on the RUN TREE's copy of the module, old trees and new, so the signature
  is a contract across trees. Written now in `sweep_costs_for`'s docstring. Cases assert the answer is the same
  at N=3 and N=38, and at N=76.
- **The floor is an estimate rule that counts entries, not cost.** Written now in `cost_coverage`'s docstring (§2).
- **Round-robin stopped being a safe fallback when the manifest outgrew its budget.** Nothing recorded that the
  fallback's premise had a size limit. Backlog #795.

## 4. What changed, and what proves it

- `cost_coverage(costs, muts)`: one rule, one text. `check-plan-code.py --self-test` 508 → 509: seven cases
  rewritten to the one-rule model, one per-target case replaced by "⛔ #649: an unpriced target OVER one shard's
  share … is cut by the table and DEALT", one case added for the text.
- Mutations 373 → 375: the per-target clause's one mutation retired; three added (the clause coming back, the
  floor counting targets for entries, the text reverting to "manifest entries"). **[M]** Each of the three, and
  the two pre-existing floor mutations whose cases changed, applied to a copy of the tree: all five went red via
  the case they name.

## 5. What I could not run — NOT RUN, never a pass

- The full mutation sweep of `check-plan-code.py` (375 mutations): past the local limit. CI runs it.
- Nothing here was measured on a CI runner. Every seconds figure is the table's model.
- Codex was not asked; this is a single-author review.

## 6. Round 1 fold — the deal's order (CM1, XM1, XM2, XL1, CL1–CL3)

- **The deal [M].** `sweep_partition` deals unpriced entries to the shards in ascending order of their PRICED
  estimate (ties by shard number), still at most ceil(u / N) a shard. Order alone fixed Claude's input; Codex's cut
  left no four shards with room (priced loads 1, 1, 2, 3 s, …), so `_cost_cut` now takes a `reserve`: every run
  keeps room for q dealt entries and the first u mod N runs for one more, a slot priced at the defaults. With no
  unpriced entry the reserve is empty and the cut is unchanged — the committed manifest's partition does not move.
- **Proof it is pinned [M].** The case "⛔ #649 r1: the deal goes LIGHTEST priced load first …" drives both inputs
  in one case: 102 s and 100 s, round-robin's own. Flipped by hand to the old start-at-shard-1 deal, it goes red
  (Claude's input, 135 s); with the reserve removed, it goes red too (Codex's, 103 s). Self-test 509 → 510;
  mutations 375 → 377, one per half of the fix; two older entries re-bound to the changed lines.
- **Measured bound [M].** Over 6,000 random floor-approved inputs every invariant held (every entry once, N
  non-empty shards, manifest order inside a shard, the priced entries one contiguous cut, ceil(U / N) and
  ceil(u_t / N)); cut + deal slower than round-robin in 53 (worst 1.39x), against 208 (1.40x) before.
