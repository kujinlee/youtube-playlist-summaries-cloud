# Round 3 — sweep-ratchet-755 — Claude half

Subject: branch `sweep-ratchet-755` at `85cfc986` (code as of the r1 fold `31c27861`), fork point `fe274cf0`
(= `origin/master`, fetched 2026-11-28). Reviewed: backlog row 755, r1 coordinator, r2 Codex + coordinator,
`git diff fe274cf0 HEAD -- scripts/ .github/ docs/backlog.md docs/dev-process.md`.

What I ran:

| check | result |
|---|---|
| `python3 scripts/check-sweep-growth.py --self-test` | 46/46, 13.1 s wall |
| `python3 scripts/check-sweep-growth.py` (real repo vs `origin/master`) | rc 0, growth 798.0 s, allowance 798 s |
| control in a scratch copy of `scripts/` | 46/46 |
| revert `min(pb, ph, dm)` → `min(pb, ph)` (credit cap) in the copy | 44/46 — "retiring cost passes", "renaming an expensive target…" go red |
| revert `fork = mb.stdout.strip()` → `fork = base` (merge base) | 45/46 — "a branch behind an advanced master…" goes red |
| revert `d * max(pb, ph)` → `d * ph` (additions at the higher price) | 43/46 — both price-cut probes and the `priced_delta` unit go red |
| the ratchet, run as-is, over a REAL past PR: HEAD `bbf866f5` (PR #651) vs its parent `921f2c43`, in a scratch clone | rc 1, **growth 1,075.2 s charged, while the predicted total rose 41,601.8 → 48,683.5 s = 7,081.7 s** |

## Job 1 — X5 adjudication: the answer does NOT stand as argued

The coordinator's answer rests on three claims: (a) mutations cannot move between targets, because they anchor to text
in the file; (b) the branch cannot lower a price; (c) what remains is a stale row on master, which the nightly refresh
owns. (b) is true. (a) and (c) are refuted below, and the refutation that matters most is a real PR on master.

### R3-1 — MAJOR — the price of a target is a property of its SUITE, and the branch edits the suite; a price RISE on existing mutations is charged nothing (`scripts/check-sweep-growth.py:187-198`, `:34-35`, case `:497-498`)

`priced_delta` charges only `Δn` and the fixed term of a target that appears or disappears. A target present on both
sides with `Δn = 0` contributes 0, whatever the two tables say ("a pure re-price with unchanged manifests passes",
`:497-498`, asserts `growth_ms == 0` for a 2 s → 9 s rise). And a target that grows charges only its NEW mutations at
the higher price; its existing mutations' price rise is free.

That is the shape of the growth that actually happened. **Measured, PR #651 (`bbf866f5`)** grew
`scripts/explainer-serve.py`'s self-test 301 → 343 cases (29 s → 80 s, per the `sources` line it added to
`scripts/sweep-costs.json`), raised its own row 8.4 → 55 s a mutation, and grew its manifest 127 → 146. Running this
branch's ratchet over that PR:

- predicted total, base manifests × base table → head manifests × head table: **+7,081.7 s**;
- ratchet growth: **1,075.2 s** (19 new mutations × 55 s, plus `check-idle-stop.py` +30.2 s);
- uncharged: 127 existing mutations × 46.6 s ≈ 5,918 s, plus ≈ 88 s of fixed rise — **about 85% of that PR's growth.**

So a branch, using only edits it makes itself (adding cases to its target's self-test), raised what master's own table
prices the target at — the branch even wrote the higher price into its own table — and the ratchet under-counted it
by ~6,000 s. Had #651 not hand-priced, the nightly would have raised the row a day later in a refresh PR (`#653` is
one), which is also exempt — so this growth is charged to **no one, ever**. That is the opposite of the owner's rule
in row 755 ("refuses a PR raising the total PREDICTED sweep seconds (`sweep-costs.json` × each manifest's mutation
count)"): #651 raised that total by 7,082 s.

**Claim (a) is refuted by the same mechanism.** A manifest's target is its FILENAME (`check-plan-code.load_manifests`,
"The FILENAME is the authority"), and the branch controls what code lives at that path. Codex's X5 does not need a stale
row: take a LIVE, accurately priced cheap target on master (e.g. `scripts/check-test-counts.py`, 0.045 s), move the
code and cases of an expensive target into it, and write the mutations under its manifest. Master's row for it is
accurate for master's suite and becomes wrong only through the branch's own edit. With today's table, retiring
`explainer-serve.py`'s 146 mutations (credit capped at the 11.656 s default) and adding 146 on the 0.045 s target nets
≈ −1,695 s, which covers ~1,695 s of unrelated growth in the same PR, and the next nightly prices the moved suite back
near 55 s. (c), "stale rows belong to the nightly refresh", does not apply: nothing was stale before the branch.

**Fix, smallest that closes the measured class:** for a target on both sides, also charge the head table's RISE on the
mutations it keeps — `min(nb, nh) × max(0, ph − pb)` plus `max(0, fh − fb)` — still never crediting a cut. A branch
that re-prices honestly (as #651 did) then pays for the growth it measured. To keep a nightly refresh PR from being
charged for measurement noise, either scope the rise charge to targets whose `scripts/<t>.py` blob the branch changed,
or let a refresh PR carry a ledger row (its reason: the measured drift of earlier merges). Either way, **state the
remaining bound in the docstring**: a branch that slows a suite WITHOUT re-pricing it is invisible to this check, and
the later refresh is not attributed to it. The suite re-price case `:497-498` must then flip (a rise is growth; a cut
is still 0), and a mutation should pin the rise term.

Why MAJOR and not BLOCKER: the ratchet is new, loosens nothing master enforces, and every PR it does catch it catches
correctly. But the brake's stated purpose is the sweep's growth, and on the one recent real PR I could replay, it saw
15% of it.

## Job 2 — the r1 fold's final tree

The fold holds up. Per-target asymmetric pricing, the defaults cap on credits, the merge base and every CANNOT RUN path
are each pinned: the three reverts above each turn exactly their own cases red, and the 40-entry manifest names a case
for every branch I checked (boundary `<=`, ms→s, the credit cap on both the per-mutation and fixed terms, each CANNOT
RUN reason, stdout vs stderr). The real run computes 798 s = 40 × max(11.656, 19) + max(24.192, 38), and the ledger row
says exactly that. The 19 s hand price (12.9 s local median × 1.44) is above the defaults it replaces and matches my
13.1 s local run, so it is not an under-price.

**Loosening check.** `check-merge-ready.py` 4 → 5 PR-only steps (accounting a new step, its self-test pins the real
workflow), `check-fixture-variation.py` new `EXAMINED_KEYS` pin, `check-plan-code.py` adds the script to a self-test
list, `check-shipping-sets.py` 363 → 365 edges with the two gained edges named, `expected_mutations.py` +40,
`sweep-costs.json` one new row above defaults: none loosens a gate master enforces.

### R3-2 — MINOR — the CI step's comment describes the pre-fold pricing (`.github/workflows/ci.yml:1112-1116`)

It says growth is "its manifests at the branch's cost table, minus the base's manifests at the SAME table, so a re-price
never trips it" — the r0 design that X1/C1 found exploitable and the fold replaced with per-target pricing under BOTH
tables. Someone reading the workflow to understand the gate is told the hole is the design. Fix: point at the script's
docstring ("per target, additions at the higher of both tables' prices, removals at the lowest and the defaults, from the
merge base") rather than restating it.

### R3-3 — NIT — the `records` union policy fuses byte-identical ledger rows (`scripts/batch-ci.py:337-342`, `:111`)

`resolve_hunk("records", …)` drops a line theirs added if ours added the identical line. Two batched PRs appending the
same row (same date, subject, seconds, reason — e.g. both named after one backlog id) land as ONE row, so the merged
ledger records half the growth both were approved for. The ratchet is PR-only, so nothing re-checks after the batch.
Unlikely in practice (subjects differ); worth a one-line bound next to the UNION_FILES entry, or rows made unique by
requiring the subject to be the branch name.

VERDICT: NOT CONVERGED
