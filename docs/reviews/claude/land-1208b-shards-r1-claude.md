# land-1208b shards 66 -> 68 — round 1, Claude half

Subject: commit `69c7ccc0` (ci.yml shard list 66 -> 68; `scripts/ci-capacity.json` heavy_jobs_per_heavy_run 67 -> 69;
matching self-test cases in `scripts/ci-capacity.py`; one `expect` in `scripts/mutations/ci-capacity.json`).
Mandate: refute that the change is complete and safe.

## Summary verdict

**CONVERGED.** No BLOCKER, HIGH or MEDIUM. Every gate run is green, no other site encodes the live shard count or
heavy-job count, and the changed `expect` is an exact match for the renamed case under the harness's own equality rule.
Three LOW findings, none caused by this commit except L1, and none needs a change before merge.

## Findings

### L1 (LOW) — the fit at 68 has 0% headroom on the schedule
`python3 scripts/sweep-costs.py --fit` (this tree):
> `FITS — schedule: ... = 7952 s against a 7980 s budget (135 min less 120 s headroom), 0% to spare`

That leaves 28 s. The next ci-capacity.py mutation batch (priced at 115 s a run, x2 seeds, /68 shards) will put the
schedule over again. This is the established rule (the smallest N `--fit` names; see the ci.yml comment ladder at
`.github/workflows/ci.yml:1546-1583`), so it is not a defect in this commit. It is a forecast: the next fold that adds
mutations owes another bump. `check-sweep-growth.py` is similarly tight (growth 5,268.4 s against an allowance of 5,289 s).

### L2 (LOW, PRE-EXISTING) — the wave-arithmetic comment still reasons at 63 shards
`.github/workflows/ci.yml:1356`:
> `63 shards / 12 slots = 6 waves (ceil 5.25; ...`

At 68 it is 5.67, still 6 waves, so the conclusion still holds (the 7th wave starts at 73). The comment was already
stale at 66. No verdict depends on it.

### L3 (LOW, PRE-EXISTING) — a mutation NAME carries a stale number
`scripts/mutations/ci-capacity.json:68`: `"name": "the 64 check reads the table's own value on both sides"`.
The name is an identifier, not an `expect`, so nothing matches on it. The commit updated this entry's `expect` and left
the name alone. Renaming it would change the mutation's identity in records, so leaving it is defensible.

### Non-findings (refutation attempts that failed)
- **Other sites that encode 66/67.** I grepped `scripts/`, `.github/`, `docs/` (excluding `docs/reviews/`), the
  mutation manifests and `tests/` for 66/67 next to shard/heavy/sweep/matrix/jobs. The only hits are historical
  measurements, all correct as history: `scripts/check-plan-code.py:1913,2115,7749` ("N=66 (2734ac8d)") and
  explainer HTML and marketplace scan JSON ("67 of 89 manifests", job ids). The consumers of the shard list
  (`sweep-costs.py` `_SHARDS`, `check-plan-code.py` via `strategy.job-total`, `sweep-red-alert.py` from each record's
  own `total`) all DERIVE N and hard-code nothing. `strace-measure.yml:30`'s `shard: [1..6]` is a different matrix.
- **The `expect` string.** The harness rule is exact equality: `check-plan-code.py:3562`
  `unnamed = [(w, [f for f in fails if w == f]) for w in wants]`, where the matches must be exactly 1. The `expect`
  `"row 9: a shard added to ci.yml's list is drift on the 69"` (`mutations/ci-capacity.json:77`) is byte-identical to
  the case at `ci-capacity.py:3962`. The anchor of the mutation's edit (`ci-capacity.py:881`) did not change. Under
  the mutant, `table_drift` compares 69 with 69, so this case gets `[]` instead of
  `["heavy_jobs_per_heavy_run: table 69, workflow 70"]` and goes red. The "69 became 70" case also goes red, which
  is allowed (the rule constrains matches per expect, not the size of the red set). No other manifest anchor contains
  the changed self-test lines.
- **Q4: 69 heavy jobs against 20 runner slots.** `heavy_jobs_per_heavy_run` is read in ONE place, the drift row in
  `table_drift` (`ci-capacity.py:881`). No verdict compares it with `runner_slots`. `--status` and `decide` count
  RUNS against `heavy_runs_in_flight.limit` (1), not jobs. Waves are unchanged: PR 69/20 = 3.45 -> 4 (it was 3.35 at 67);
  schedule 68/12 = 5.67 -> 6 (it was 5.5 at 66). The only other reader of `ci-capacity.json` is
  `check-stalled-work.py`'s over-capacity check, which counts runs.
- **Self-test count.** 899/899 both before and after. The commit renames cases and adds none, so docstring
  case counts are unaffected.

## Commands run

| Command | rc | Tail |
|---|---|---|
| `python3 scripts/sweep-costs.py --fit` | 0 | `8227 mutations in 68 shards: worst shard 1907 s`; schedule FITS 7952/7980 s, 0% to spare; other FITS 4006/4080 s, 2% |
| `python3 scripts/ci-capacity.py --self-test` | 0 | `899/899 self-test cases passed`, 0 `[FAIL]` lines |
| `python3 scripts/check-docs.py` | 0 | `Documentation integrity OK` |
| `python3 scripts/check-sweep-growth.py --base origin/master` | 0 | growth 5,268.4 s, allowance 5289 s from 12 rows; `OK — covered by the allowance.` |
| `python3 scripts/sweep-costs.py --self-test` | 0 | `66/66 passed` |
| `python3 scripts/check-fixture-variation.py scripts/ci-capacity.py` | 0 | `fixture variation OK — 66 parameter(s) examined` |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/ci-capacity.py` | **NOT RUN** | `--only` takes a SCRIPT, not one mutation, so it would run all of ci-capacity.py's ~387 mutations at ~115 s each. That is out of scope for a local check. The single changed `expect` was verified by the exact-equality rule above, not by a run. |
