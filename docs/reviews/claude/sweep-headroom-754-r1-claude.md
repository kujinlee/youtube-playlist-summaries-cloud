Reviewed head: 4e45063ac7cd0cfc4edd3264be6337b39dc9ac67

# sweep-headroom-754 — round 1 — Claude half

Reviewed: PR #672, branch `sweep-headroom-754`, HEAD `4e45063a`, the change `git diff origin/master...HEAD`.

Method: read the whole diff (ci.yml, `scripts/sweep-costs.py`, the manifest, the pin, the growth row, the backlog
row). All experiments ran in `git archive` copies under the session scratchpad (`r754/head`, `r754/hA|hB|hC|hF`,
`r754/ctl`), never in the worktree. EXECUTED:

| Command | rc |
|---|---|
| `python3 scripts/sweep-costs.py --self-test` (worktree) | 0 (54/54) |
| `python3 scripts/sweep-costs.py --fit` (worktree) | 0 (7,062 mutations, worst 1,611 s; 17% / 20% spare) |
| `check-plan-code.py --mutate . --only scripts/sweep-costs.py` (archive copy, node_modules linked) | 0 (57/57 killed, 57 attributed to the case named) |
| `--fit` over four hand-edited ci.yml copies (A-C, F below) | 0, 0, 0, 0 |
| `sweep_limit_pin` over the same copies | A `[]`, B `[]`, C and F caught |
| `--fit` with the F2 fix, on variant A / on the committed ci.yml; its self-test | 2 / 0 / 0 (54/54) |

Read-only `gh`: run lists and job timings of nightlies 46518077491 and 46287430957, and the log of job
142199018990 (46518077491 shard 5).

---

## F1 — Medium — the model `--fit` checks (a uniform 1.44 slowdown on mean prices) does not describe the overrun it cites; one tail mutant can exceed the PR/push spare by itself

**Where:** `scripts/sweep-costs.py:409-418` (SLOWDOWN's justification), `.github/workflows/ci.yml:1263-1272`
(the comment), `scripts/sweep-growth.jsonl` last row ("under-priced by the first table, which is what packed the
shards that ran out (… nightly 46518077491 shards 1, 5, 10, 11, 34 …)").

**Observation.** I re-cut nightly 46518077491 at its own commit `c9be0fe0` with its own table (the cut CI ran), then
priced each shard's contents with this branch's NEW table and divided `(job seconds − 60) / 2 seeds` by it:

- Shard 5 (failed, out of budget): old-table estimate 1,457 s, NEW-table estimate **1,259 s — lower**, yet it ran
  out at 3,487 s, a censored ratio ≥ 1.36 against the new table.
- Its log (job 142199018990) shows why: mutations run ~62 s each (two seeds), except `[2/367]` (check-fixture-variation,
  "deadness is judged over every file…"), **21:38:32 → 21:52:00, 808 s**. One mutant spent 23% of the budget. The
  shard stopped with 6 of 367 mutations left.

So for shard 5 the PR's causal claim (under-pricing packed it) is refuted by the new table itself, and the cause is
a per-mutant tail that no uniform factor models. The harness bounds that tail at `SUITE_TIMEOUT_CEILING = 600` s per
seed (`check-plan-code.py:131`), plus one survivor re-run (`rerun_fresh`). The spare `--fit` reports for PR/push is
2,880 − 2,379 = **501 s, less than one 600 s ceiling hit**; on the schedule it is 1,182 s against up to 1,200 s for
one hang under two seeds. A shard that holds one hanging mutant overruns while `--fit` says "17% to spare".

**Control.** Red at HEAD: the shard-5 numbers above (new-table price lower than old, overrun anyway, 808 s gap in the
log). Green with the defect absent: a model whose need is `SETUP_S + seeds × (worst × SLOWDOWN + SUITE_TIMEOUT_CEILING)`
(or whose stated spare is at least one ceiling hit per seed) would put the 50-minute arm at 2,979 s > 2,880 s and red,
which names the margin honestly. What to do is the author's call. At minimum, correct the comment and the growth
row's attribution for shard 5, and state the tail as a BOUND of `--fit`.

## F2 — Medium — the seed count reads any `SEEDS="…"` element as one seed, so a variable seed list passes as ONE seed

**Where:** `scripts/sweep-costs.py:461` (`n_seeds = len(re.sub(r"\$\(\(.*?\)\)", "X", …).split(","))`).

**Scenario (EXECUTED, copy `r754/hA`).** Move the nightly's seeds into an env var, an ordinary refactor:
`SWEEP_SEEDS: "0,1,2"` in the step's env, and `SEEDS="$SWEEP_SEEDS"` under the schedule branch. CI then runs THREE
seeds on the schedule: `60 + 3 × 1,611 × 1.44 = 7,020 s` against 5,880, so it times out. `--fit` reads
`$SWEEP_SEEDS` as one seed and prints `FITS — schedule: … 1 seed(s) … 60% to spare`, **rc 0**. `sweep_limit_pin`
also returns `[]` for this file. The same happens for `SEEDS="${{ vars.SEEDS }}"` or `"$(cat seeds)"`. The reader
also never checks the argument the harness actually receives (`${SEEDS:+--seeds "$SEEDS"}`): a literal `--seeds`
added to the command is invisible to it.

**Control.** I patched the copy to refuse any element that is neither `[0-9]+` nor one `$(( … ))`. On variant A,
`--fit` gives rc 2, `CANNOT RUN … a seed that is neither a literal nor one $(( ))`. On the committed ci.yml, `ctl/`
gives rc 0 (unchanged), and `--self-test` passes 54/54. Also pin the command's `${SEEDS:+--seeds "$SEEDS"}` as the
only `--seeds` in the job.

## F3 — Low — pooling only GREEN nightlies leaves out the slow ones; today SLOWDOWN covers it, but the rule biases prices down

**Where:** the `--run` guidance at `scripts/sweep-costs.py:22-26` / `:28-30` ("Pool the last two or three green
nightlies"). Nightlies fail exactly when shards run slow, so the two newest runs (46287430957 and 46518077491, both
red) are excluded. Measured against the NEW table, their complete shards ran at up to **1.294×** (46287430957
shard 34) and 1.166× (46518077491 shard 14). That is under 1.44, so nothing is red today. But "green only" is a
filter correlated with the quantity being measured. Suggest reading the completed shards of a red nightly too, or
saying in the docstring why not.

## F4 — Low — `N` is read from `shard: [...]`, but CI cuts by `strategy.job-total`

**Where:** `ci_sweep_shape`, `scripts/sweep-costs.py:452-455`; ci.yml `SHARD_TOTAL: ${{ strategy.job-total }}`.
Variant B (EXECUTED): adding `exclude: - shard: 38` makes CI cut into 37 heavier shards while `--fit` prices 38,
rc 0, and `sweep_limit_pin` gives `[]`. This edit is unlikely, but it is a second spelling of N that neither guard
reads. Refusing any `include:`/`exclude:` key in the job's matrix would close it.

## F5 — Low — `--keep` repeated for one target writes a table that the next `--keep` refuses, and it keeps a row for a target that no longer exists

**Where:** `keep_rows`, `scripts/sweep-costs.py:381-405`. EXECUTED: `keep_rows(new, old, ["scripts/h.py",
"scripts/h.py"])` appends the `hand-timed:` note twice. The next rebuild's `--keep scripts/h.py` is then REFUSED
("2 … notes, not one"), so the tool traps its own output. A kept target that is absent from the manifest is
carried silently (`scripts/gone.py` kept). Fix: dedupe `keep`, and refuse (or warn about) a kept target that has no
manifest entry.

## N1 — Nit

`scripts/sweep-costs.py:539`: `FIXTURE =HERE / …` lost its space in the diff.

---

Checked and NOT a finding:

- The inequality matches `ci_deadline`: both count the budget from `SWEEP_JOB_START`, and both use `limit × 60 − SWEEP_HEADROOM`.
- Seeds run sequentially (`seed_runs` is a list comprehension), so multiplying by `seeds` is right.
- The table is per seed (`seed_count` divides).
- `--fit` cuts with `cpc.sweep_partition` over the same `sweep_costs_for` the run uses, so the cut is the one CI runs, for the whole manifest.
- A step-level `timeout-minutes` (C) and a literal `SWEEP_TIMEOUT_MINUTES` (F) are caught by `sweep_limit_pin`.
- A renamed job, a non-`A || B` limit, a multi-line shard list, a SEEDS line outside the schedule branch and two SEEDS lines are all refused (rc 2).
- The raised limits are justified by the stated arithmetic. 42 / 81 min would be the bare need; 50 / 100 leave the stated 17% / 20%. F1 argues that this margin is thinner than it looks.
- The `keep_rows` second-table case does read the parameter.
- C3: no comment names 43662666915 / 43625371110 as today's price source. Remaining mentions are history, a fixture, or the LABEL example.
- 1.44 against the new table is conservative for gen-backlog-page (22.2 s priced now, versus the 19.5 s it was measured against).

VERDICT: NOT CONVERGED
