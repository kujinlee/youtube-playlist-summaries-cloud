Reviewed head: 32b313adbfacd091a4d102c2ce3fa3dc1c9f1c8d

# PR #665 (issue #662 sweep cost-table refresh) — Claude adversarial review, round 2

Base origin/master cf5b6eef (PR #664), which is also the fork point after the merge dcb311b8. Subject: what this
branch does on top of master to `scripts/sweep-costs.json`, `scripts/sweep-growth.jsonl` and `docs/backlog.md`.
Scratch outside the repository; no file in the repository edited except this one.

## What I tried to refute, and what held

1. **The merge resolution of `scripts/sweep-costs.json` — HELD.** Loaded as JSON at four commits: the merge base of
   7604d33b and origin/master (0c059222), origin/master, 7604d33b and HEAD.
   - Master changed exactly ONE target row against the merge base: `scripts/check-explain-wave1.py`, plus its
     `sources` string. Nothing else of master's moved.
   - HEAD's target keys equal 7604d33b's keys plus `scripts/check-explain-wave1.py` (109 = 108 + 1). Every other row,
     `schema` and `defaults` (`{mutation: 11.868, fixed: 24.278}`) are identical to 7604d33b. The
     `check-explain-wave1.py` row is identical to master's (33/33/33 s, `samples: 1`, `mutations: 10`).
   - `sources`: HEAD carries the new nightly label, the two hand rows from 7604d33b and master's
     `check-explain-wave1.py` string, character for character. That is four entries, none lost or doubled. Two
     differences are cosmetic: the string now comes AFTER the `check-sweep-growth.py` one, and its em dash is
     written as `—` (the writer's `json.dumps` default). No reader depends on either: `sources` is checked only
     for being a non-empty list of strings, and otherwise only printed.
   - Targets stay sorted, and the file parses and ends in a newline.
2. **Coverage, prediction and growth — HELD.**
   - Called `sweep-costs.py`'s own `predict(table, 38)` and `check-plan-code`'s `cost_coverage` on the committed
     HEAD table over the current manifest. Results: 6,986 entries, no load problems, coverage `None` (the table
     fits), slowest shard 1,425 s, fastest 1,393 s, mean 1,416 s per seed. Master's table gives 1,385 s slowest.
     `sweep-costs.py --predict 38` alone exits CANNOT RUN without `--run`, so I called the function directly.
   - `check-sweep-growth.py` rc 0. Growth is 2,786.8 s against an allowance of 2,787 s from this branch's 2 rows:
     "OK — covered by the allowance".
   - Both added `sweep-growth.jsonl` rows have exactly the four keys, an integer `seconds` and a real reason. The
     file ends in a newline.
   - **The 9 s row's reason is true.** `scripts/mutations/check-shipping-sets.json` holds 220 entries at the merge
     base and at 7604d33b, and 224 at cf5b6eef and HEAD; PR #664 is the only commit in that range that touches it.
     PR #664's own ledger row (`sweep-growth.jsonl:9`) priced those 4 at 60.9 s, which is 15.2 s each. The
     refreshed row is 17.458 s, and 4 × (17.458 − 15.224) = 8.94, which rounds to 9. The ledger also adds up:
     2,778 + 8.94 ≈ 2,786.8.
3. **Backlog #766 — the diagnosis HELD, the FAILS IF only partly (m1 below).**
   - Each number in the row traces to the round-1 coordinator doc or to the Claude r1 review it rests on: 38.6 and
     39.8 s per mutation over two seeds, r = 0.81, about 3,115 s against 3,480 s, about 1.12× headroom. "The
     target's mean of about 35 s" is 2 × 17.458. "Mutation 86 of 87" comes from the PR body. I did not re-read
     that shard's log.
   - The doc guards all pass:
     - `check-features.py` rc 0: 29 areas, all claimed, so `(tooling/speed)` is claimed.
     - `check-docs.py` rc 0.
     - `check-reference-namespace.py --base origin/master` rc 0.
     - `gen-backlog-page.py --self-test` 253/253.
     - `check-backlog-closure.py` rc 0. Its 10 warnings concern other rows that were already stale (for example
       #599).

## Findings

### BLOCKER

None.

### MAJOR

None.

### MINOR

**m1 — #766's FAILS IF cannot be observed as written, and for one of the row's two remedies it cannot be observed
at all.** (`docs/backlog.md:711`, the FAILS IF clause.)

Evidence:
- `sweep-costs.py --predict N` does not run on its own: without `--run` it exits CANNOT RUN (observed).
- With `--run`, it predicts the table it has just BUILT, without the hand-kept rows (Claude r1 §3).
- It prints seconds per SEED and leaves out startup (`scripts/sweep-costs.py`, the `predict` print). The clause's
  threshold is "3,000 s per two seeds".
- "Priced per mutation" names a capability that exists only if the first remedy, per-mutation pricing, is built.
  If the second remedy is chosen (cap one target's share of a shard), nothing produces the number the clause
  measures, so it can never fail.

The threshold itself is sound. Priced per mutation today, shard 20 comes to about 3,010 s of mutations plus about
72 s of controls, which is over 3,000. So the clause would be red now, as it should be before the fix.

Fix: state the observation so it holds whichever remedy is chosen. For example: "FAILS IF the slowest shard of
`sweep_partition(current manifest, 38, committed table)` costs more than 3,000 s over two seeds, with each mutation
priced at its own two-seed gap in the newest green nightly's shard logs (the target mean where a mutation is
unmatched), plus control and re-control." Alternatively, name the script that computes it, and add that script to
the row's Files column.

### NIT

**n1 — #766 is marked 🟢, while the evidence it cites makes it the likeliest cause of the next red nightly.**
(`docs/backlog.md:711`.) Round 1 found that shard 20 "remains the likeliest red with this PR merged" at about 1.12×
headroom, and a red nightly opens a `sweep-red` issue that has to be bisected by hand. Fix: consider 🟡 or 🟠, or say
in the row why 🟢 is right (for example, that a red nightly costs one re-run).

**n2 — the merge rewrote one `sources` string without changing it.** (`scripts/sweep-costs.json:6`.) The string was
moved and its em dash escaped, so the diff shows master's `check-explain-wave1.py` line as removed and re-added
although its text did not change. This is harmless, since no reader uses order or encoding. Fix: none needed. If
it is touched again, keep master's position and its literal `—`.

VERDICT: CONVERGED
