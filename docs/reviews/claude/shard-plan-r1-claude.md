# shard-plan — round 1 — Claude half

Reviewed range: `073c40b33..e66d9ae48` (branch `shard-plan`, backlog #983). The code is unchanged at `5d382f6c3`, which
adds only the Codex half's files.

Method: I read the whole diff and row 983. I ran `sweep-costs.py --self-test` (77/77),
`check-plan-code.py --self-test` (678/678, 3 min 3 s) and `check-plan-code.py --anchors .` (every anchor resolves
once: 118 manifests, 9,348 entries). I ran `--plan` against the real tree for several events and changed lists. I
applied one mutation to a `git archive HEAD` copy in scratch and ran its self-test. No `--mutate` sweep was run,
because 88 mutations at about 12 s each is over the 10-minute local limit. Every result below marked EXECUTED was run.

What holds (EXECUTED or traced):
- **The plan can only mis-size the matrix. It cannot lose or duplicate a mutation.** Each shard still runs
  `sweep_selection`, `sweep_pool` and `sweep_partition(pool, strategy.job-total, costs)` itself
  (`check-plan-code.py` `mutate_delivered`), so the shards agree among themselves at any N. `sweep_plan`'s `total`
  is not read, so the plan and a shard price the same pool from the same table. If the plan and a shard
  disagree, the only effect is the size of N. The worst case is a timeout: a loud red, never a lost entry.
- **The extraction keeps the old behaviour.** The body of `sweep_selection` is the deleted block, line for line.
  `scope` now calls `sweep_sources(mroot)` a second time, which is deterministic over the same tree. The #651
  `--sample-key` mutation was re-anchored, and the 678-case suite is green.
- **All nine new mutations die**, traced against their named cases. Examples: `if False:` gives a full run 1 to
  12 shards where 96 and 12 are expected. `range(n)` reds the IDENTITY case. Dropping `changed` turns the
  `{"shard": [1]}` empty-diff case into 96.
- **CANNOT RUN goes to stderr with rc 2 and an empty stdout** (EXECUTED: the no-`ci.yml` case). An unreadable
  `--changed` file or an unknown event gives FULL, which means 96 shards (EXECUTED). Both fail toward more.

---

## R1-CL-M1 — Major — the cap derivation inside `plan()` is unpinned: a mutant that more than doubles a PR's cap survives 77/77

**Where:** `scripts/sweep-costs.py:665-666` (`arm = ...`; `cap = shard_cap_s(shape["limit"][arm] * 60 -
cpc.SWEEP_HEADROOM, shape["seeds"][arm], ceiling)`).

**Why nothing catches it:** every `plan_total` case passes an explicit `cap`. The only cases that run `plan()` end
to end are full events (which return `full_n` before the cap is read), an empty diff (which returns 1 before the cap
is read) and a missing `ci.yml`. So no case reads the cap that `plan()` computes, and no mutation targets that line.

**Failing input (EXECUTED in a scratch `git archive` copy):** I replaced the line with
`cap = shard_cap_s(shape["limit"]["schedule"] * 60 + cpc.SWEEP_HEADROOM, 1, ceiling)`. That uses the wrong arm,
the wrong sign on the headroom and the wrong seeds.
- `python3 scripts/sweep-costs.py --self-test` → **`77/77 passed`**.
- `--plan --event pull_request --changed <docs/backlog.md> --sample-key abc` →
  `planned: 391 mutation(s) in 1 shard(s), the worst priced at 4475 s against a 4833 s cap`.
  The correct cap is 1,958 s, which plans 3 shards. One shard priced at 4,475 s needs
  60 + 4475 × 1.44 + 2 × 600 ≈ 7,700 s on a 70-minute (4,080 s) job. That shard is certain to time out on the most
  common PR shape: by the #978 ledger, 27 of the last 30 merges touch `docs/backlog.md`.

**Fix:** add a case that runs `plan()` over the real tree, or a fixture `ci.yml`, with a NON-EMPTY narrow
selection. It should assert that the cap in the PLAN line equals `shard_cap_s(other-arm budget, other-arm seeds,
ceiling)` and that N is the fewest fit at that cap. Then add mutations for the arm choice, the sign on the headroom
and the seeds index.

## R1-CL-M2 — Major — the stated bound "a PR that adds a manifest … still plans today's N" is false: a new target under 5% of the pool is planned by the defaults' guess

**Where:** row 983 in `docs/backlog.md` ("**Bound:** a PR that adds a manifest is unpriced until the table is rebuilt,
so it still plans today's N"). The behaviour comes from `scripts/sweep-costs.py:632` (`if costs is None or why:`),
together with `cost_coverage` (`check-plan-code.py:1991`). `cost_coverage` sets `why` only when fewer than 19/20 of
the pool's ENTRIES are priced.

**Failing input (EXECUTED):** I used the self-test's 20 priced targets of 10 entries each, plus a NEW target
`scripts/new.py` of 10 entries with no table row. That is 10 of 210 entries, 4.8% unpriced.
`cost_coverage` → `None`. `plan_total(..., cap 1403)` → `(2, 'planned: 210 mutation(s) in 2 shard(s), the worst
priced at 1270 s …')`. So the result is N = 2, priced partly at the defaults' p90, and not today's 96.

**Why it matters:** today a slow new suite is dealt over 96 shards, at most ceil(u / 96) entries in any one shard.
Under the plan, the same entries are dealt over 2 or 3 shards that are already packed to the cap. If the new
suite's real cost per mutation is above the default, those shards overrun. That is the same mechanism that turned
the 12-13 and 12-14 nightlies red, when suites had grown slower than the table. It is loud, but it is a regression
on exactly the PRs that add manifests.

**Fix:** pick one of these. (a) Make the bound true: plan `full_n`, or at least size without counting the defaults,
whenever ANY selected target is unpriced, not only below the floor. (b) Correct the bound's text in row 983 and in
the `plan_total` docstring, and add a case at about 4% unpriced that pins whichever behaviour is chosen.

## R1-CL-M3 — Major (design; a decision, not a bug) — "fewest N under the job's budget" pushes each PR's longest shard up to the job timeout, so most PRs get slower end to end

**Where:** `plan_total` and `min_shards(..., 1, full_n)` (`scripts/sweep-costs.py:614-640`). The objective is the
FEWEST N whose worst shard is at most `shard_cap_s(...)`, and that cap is the whole 70-minute budget less the
setup, the 2 × 600 s hung-mutant tail and the headroom.

**Evidence (EXECUTED):**
- A backlog-only PR (5 manifests, 391 mutations) plans **3 shards, worst priced at 1,528 s**. Estimated wall
  time: 60 + 1528 × 1.44 ≈ 2,260 s, about **38 min for the longest shard alone**. That is before checkout and
  `npm ci`, and before any tail time.
- The branch's own diff (harness, sampled, 8,074 mutations) plans **87 shards, worst 1,955 s against a 1,958 s
  cap**. A `gen-backlog-page.py` change plans **45 shards, worst 1,955 s**. In both, every shard is packed to
  within 0.2% of the timeout.

**Comparison (INFERRED from the model's own constants and the explainer's formula, not measured):** the CI shards
explainer, section 4, puts end-to-end time at about total shard-minutes ÷ 20, but never shorter than the
longest shard. Today the same 391 mutations over 96 shards have a longest shard of a few minutes. Their
end-to-end time is bounded by the queue, about 96 × 3–4 min ÷ 20 ≈ 15–20 min, which matches `ci.yml`'s
"~20-minute sweep" comment. Under the plan, the floor is the 38-minute shard. The explainer's stated motivation is to
"cut a PR run's end-to-end time" by removing empty shards. Minimising N works against that whenever the selection
is small.

There is a second cost. With the plan, every planned shard sits at about 0–2% headroom on the `--fit` model, the
same 3–4% margin the nightly runs at. Today PR shards have large slack, so any table staleness (M2, and the
nightly reds) now lands on PRs.

**What would resolve it:** either the owner confirms that slot count, not latency, is the objective, or the
objective changes. Two possible changes: the fewest N whose worst shard is at most a TARGET well under the cap
(for example the full run's worst at 96, about 1,850 s priced, or a fixed latency target), or
`N = min(full_n, ceil(pool_estimate / target))`. **Raise this with the coordinator or owner before the ci.yml half
(backlog #981) wires it in.**

## R1-CL-m1 — Minor — the safety rule "a failed diff runs the whole manifest" stops being safe once N is planned from a different diff

**Where:** `.github/workflows/ci.yml:1770-1775` (each shard runs its own `git diff … > $CHANGED`, and on failure
deletes the list, which selects FULL). Row 983's to-do (1) says the plan job "writes the changed list", but it does
not say that the shards READ that same list.

**Failing input (by trace):** the plan job's diff succeeds and plans N = 3. One shard's diff fails (for example a
fetch-depth or transient error), so that shard selects the WHOLE manifest, 9,348 mutations. It cuts them into 3 and
takes about 54,000 s priced. That is a certain timeout. Today the same failure falls back to the full manifest at
96 shards, which fits. The result is loud (red), not a false green. But it turns the designed "fail toward more"
fallback into a guaranteed red.

**Fix (for backlog #981):** pass the plan job's changed list, and its sample key, to the shards as an artifact or
output, so the plan and the shards cannot select differently. Or have a shard refuse loudly when its own selection
is FULL but `job-total` is smaller than the committed N. Record the rule in row 983's to-do list now.

## R1-CL-m2 — Minor — `min_shards` scans upward linearly: about 33 s of CPU for an 87-shard plan

**Where:** `scripts/sweep-costs.py:600-602`. **EXECUTED:** `--plan` on this branch's own diff (8,074 mutations)
took 1 m 05 s wall, 33 s user. That is within the explainer's "plan job (~1 min)", but it scales with N × pool
size. `worst(n)` is not guaranteed monotone, so a bisection would change the result. I am noting it only so the
plan job's `timeout-minutes` is set with this measured figure in mind. No change is needed in this branch.

---

**Counts:** Blocking 0 · Major 3 (M1 surviving mutant; M2 false bound; M3 design decision) · Minor 2.
**Suites:** `sweep-costs.py --self-test` 77/77 · `check-plan-code.py --self-test` 678/678 · `--anchors .` clean
(118 manifests, 9,348 entries) · one hand-applied mutant (M1) SURVIVED 77/77.

VERDICT: NOT CONVERGED
