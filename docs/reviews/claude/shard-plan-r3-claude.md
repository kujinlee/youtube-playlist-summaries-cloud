Reviewed head: 29534cbb8eed231dda67664188f30acaeea50f7b

# Round 3 — `shard-plan` (backlog #983) — Claude half (adversarial)

Gates at this head: `python3 scripts/sweep-costs.py --self-test` → `85/85 passed`;
`python3 scripts/check-plan-code.py --anchors .` → `every mutation anchor resolves exactly once — 118 manifests,
9362 entries`. Mutants were run on a detached worktree of this head (outside the repository), never on this tree.

## Findings

### R3-CL-m1 — Minor — `--plan` silently drops `--run`, `--keep`, `--predict` and `--out`
- **Where:** `scripts/sweep-costs.py:1473-1485` (`main`): `if a.plan: … return plan(...)` runs before any check on
  `a.run`, `a.keep`, `a.predict` or `a.out`. The r1 fold refused `--fit --plan` ("two modes, one output — never one
  silently dropped"), but it did not refuse the rest of the same class.
- **Failing input:** `python3 scripts/sweep-costs.py --plan --event pull_request --changed <bl.txt> --run L /nonexistent
  /nonexistent --keep scripts/x.py --predict 3`
- **Observed:** it prints `{"shard": [1, 2, 3, 4, 5, 6, 7, 8, 9]}` with rc 0. The `--run` rebuild, with its two
  nonexistent paths, is never attempted, and nothing on stderr mentions it.
- **Fix:** refuse `--plan` together with any of `--run`, `--keep`, `--predict` or a non-default `--out` (rc 2, naming
  the flags), as `--fit --plan` is refused. Add one case with a mutation.
- **fix_induced: no.** The defect has existed since the build. The r1 fold fixed one member of the class and did not
  search for the others.

### R3-CL-i1 — Info — the `plan_prices` case cannot fail for its "defaults" clause
- **Where:** `scripts/sweep-costs.py` self-test, the case `⭐ #983 r1 (M2): plan_prices is the DEAREST row … the defaults
  10 / 20 s where no row is dearer`. Its second input is `_cw`, whose every row (10 s, 10 + 10 s) EQUALS the defaults
  (10 / 20 s), so removing the defaults from the `max` does not change the result.
- **Observed:** mutant `mutation=max([r[2] for r in rows])` (the defaults dropped from `plan_prices`): `85/85 passed`.
- **Impact:** low. In a table that `--run` builds, the defaults are the p90 over the rows and can never exceed the
  dearest row. The only path where the term matters, an empty `targets`, cannot be reached, because `plan_total` returns
  on `why` before it calls `plan_prices`. Either give the case a table whose defaults exceed every row, or drop the
  clause from the case's name.
- **fix_induced: yes** (introduced by the r1 fold, M2).

### R3-CL-i2 — Info — the worst-shard figure in the PLAN reason is not pinned
- **Where:** `scripts/sweep-costs.py:689`. The reported `worst` is priced by `est`.
- **Observed:** mutant `shard_estimate(p, costs)` on that line: `85/85 passed`. The backlog-only real-tree case has no
  unpriced target, so `est` and `costs` agree there. Only the diagnostic is affected; the planned N is unchanged.
- **fix_induced: yes** (r1 M2 introduced `est`).

### R3-CL-i3 — Info — row 983's "this branch's own diff (8,194)" does not reproduce
- **Where:** `docs/backlog.md:962`.
- **Observed:** `git diff --name-only -z origin/master...HEAD` → `--plan --event pull_request --sample-key 29534cbb`
  printed `sampled: … 24 of 118 manifest(s) sampled … 93 selected` and then `capped: no N up to 96 keeps 8154
  mutation(s) under the 583 s cap`. The count depends on the sample key and on the diff, neither of which the row
  names. The conclusion (today's 96) still holds. Name the key, or say "about 8,000".
- **fix_induced: no.**

## Hunts that found nothing (evidence)

**(a) Overrun against ci.yml's timeout.** The committed expression is `timeout-minutes: &sweep-limit ${{
github.event_name == 'schedule' && 135 || 70 }}`. `ci_sweep_shape` read `{'shards': 96, 'limit': {'schedule': 135,
'other': 70}, 'seeds': {'schedule': 2, 'other': 1}}`. `budget_cap_s(pull_request)` = ((70·60 − 120 − 60)/1 − 2·600)/1.44
= 1958.33, and `target_cap_s(15, 1)` = 583.33. For the backlog-only PR, the plan is 9 shards with the worst at 541 s,
so need_s = 60 + 541·1.44 + 1200 = 2039 s against a 4080 s budget. A planned N below today's is always under
min(cap, target) by construction, because `min_shards` prices the same `sweep_partition(…, costs)` cut that a shard
makes. The schedule always plans the full N, because its selection is None. The only arm that falls back is "no N fits",
which returns today's N and so changes nothing. A mutant that cuts by `est` instead of `costs` is killed by the M2 case.

**(b) Under-plan inputs, all measured with `--plan` on the real tree.** Every one of these planned today's 96 at rc 0:
a newline-delimited (garbled) list, a missing `--changed` file, a deleted manifest
(`scripts/mutations/does-not-exist.json` → "a manifest with no target this tree loads"), an unknown event
(`workflow_dispatch`, `pull-request`), and a push. A list that is empty or holds only NULs planned 1 shard
(the no-op), and that is correct. A deleted shared module (`scripts/gone.py`) was sampled and capped at 96.
Rows in `costs.json` for files that no longer exist only raise `plan_prices`, which over-plans, never under-plans.
At the 5% boundary, the backlog pool (391 entries) plus u unpriced entries planned 15/21/22/23/24 shards for u =
1/5/10/19/20, with the worst shard at 573 s or less. At u = 21 (over 5%) it planned 96. The same pool plus 20 distinct
one-entry unpriced targets planned 24. The row's "5–19 → 21–23" holds, and u = 20 (exactly at the floor) plans 24.

**(c) Stated bounds against the code.** Both hold. The backlog-only plan is 9 shards with the worst at 541 s.
Under the budget alone it is 3 shards with the worst at 1,528 s (`plan_total` called without a target). The claim that
the search may start at floor(pool / cap) holds, since each shard pays its targets' fixed costs, so the shard sum is at
least the pool's estimate. Mutants `start + 1` and `start by costs` are equivalent, so the answer is unchanged.

**(d) Fail-open.** None found. stdout is written only on the last line of `plan`. Every `Refused` and every IO error is
rc 2 with an empty stdout. An uncaught exception is a traceback with rc 1 and an empty stdout. That is not fail-open,
because the consuming job gets no matrix.

**(e) Tests.** Seven hand mutants were run besides the two above. The cut-by-`est` mutant was killed by the M2 case.
Five survivors are equivalent: `start + 1`, start priced by `costs`, `<` in place of `<=` in the label, the redundant
`if cap > 0 else None` on `n` (removing it is harmless, since `min_shards` returns None at any cap ≤ 0), and `stop` in
place of `min(stop, len(muts))`. The two real gaps are i1 and i2 above.

**(f) The r2 label, `cap_s <= target_s`.** It is right. At equality both caps bind, and "the job budget" is a true
statement. With target_s = 0, cap = 0, `n` is None, and the result is today's N with the label "the wall-clock target;
the job budget allows 1958 s", which is correct because the target binds. A negative target or a negative budget
labels whichever of the two is lower.

VERDICT: NOT CONVERGED
