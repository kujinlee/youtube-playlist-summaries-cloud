# Round 1 — `sweep-headroom-754` — coordinator — the seed and matrix readers closed, the tail priced, limits raised

Subject: backlog #754 (stated headroom in the mutation sweep's shard cut), PR #672, branch `sweep-headroom-754`.
Reviewed head 4e45063a.

- Codex: `docs/reviews/codex/sweep-headroom-754-r1-codex.md`. 2 High (C1, C2). NOT CONVERGED.
- Claude: `docs/reviews/claude/sweep-headroom-754-r1-claude.md`. 2 Medium, 3 Low, 1 Nit (F1–F5, N1). NOT CONVERGED.
- Coordinator: 1 High (CI-1), found from the PR's red CI, missed by both halves.

C1 and F2 are one defect, as are C2 and F4: the seed count and the shard count were read from the text without checking
that the text was the whole story. One fix answers each pair.

```yaml
round: 1
fixes_nontrivial: true
subject: sweep-headroom-754
halves:
  codex: ran
  claude: ran
findings:
  - {id: C1, severity: High, aim: deliverable, fix_induced: false, component: ci-sweep-shape, disposition: fixed}
  - {id: C2, severity: High, aim: deliverable, fix_induced: false, component: ci-sweep-shape, disposition: fixed}
  - {id: F1, severity: Medium, aim: deliverable, fix_induced: false, component: fit-model, disposition: fixed}
  - {id: F2, severity: Medium, aim: deliverable, fix_induced: false, component: ci-sweep-shape, disposition: fixed}
  - {id: F3, severity: Low, aim: instrument, fix_induced: false, component: fit-model, disposition: fixed}
  - {id: F4, severity: Low, aim: deliverable, fix_induced: false, component: ci-sweep-shape, disposition: fixed}
  - {id: F5, severity: Low, aim: instrument, fix_induced: false, component: keep-rows, disposition: fixed}
  - {id: N1, severity: Nit, aim: instrument, fix_induced: false, component: keep-rows, disposition: fixed}
  - {id: CI-1, severity: High, aim: deliverable, fix_induced: false, component: merge-ready-allow-list, disposition: fixed}
```

**C1 = F2 (High): the seed count was not the seeds CI runs.** A `SEEDS+=",42"` after the schedule line (C1), or a
`SEEDS="$SWEEP_SEEDS"` (F2), left `--fit` at rc 0 with the count wrong. Fix (`ci_sweep_shape`): the schedule's seeds
must be exactly one plain `SEEDS="…"` whose every element is a literal integer or ONE `$(( … ))`; exactly one
`SEEDS=""` reset, before it; the job's command passes them on exactly once, as `${SEEDS:+--seeds "$SEEDS"}`, after it;
and any OTHER line that names `SEEDS` or `--seeds` (an append, an export, a read, a literal `--seeds`) is refused,
rc 2. Replayed against the real ci.yml in a `git archive` copy: both reviewers' variants rc 0 at HEAD, rc 2 after; the
committed ci.yml rc 0 at both.

**C2 = F4 (High): N was the list's length, not `strategy.job-total`.** An `exclude:` under the matrix (C2: shards
19–38; F4: shard 38) left `--fit` pricing 38 shards. Fix: the job must have ONE `matrix:` whose body is the
`shard: [...]` line alone; an include, an exclude or a second dimension is refused, rc 2. Same replay: rc 0 at HEAD,
rc 2 after.

**F1 (Medium): the overrun the PR cites is a per-mutant tail, not under-pricing.** Nightly 46518077491's shard 5 ran
out with an 808 s gap that the table's mean prices cannot produce. A single slow mutant can run to check-plan-code's
`SUITE_TIMEOUT_CEILING` (600 s), and `rerun_fresh` gives a survivor ONE re-run under the same limit (a timeout is
never re-run). So the need is now `SETUP_S + seeds × (worst × 1.44 + 2 × ceiling)`, with `TAIL_RUNS = 2` and the
ceiling read from check-plan-code itself (absent, 0 or a string → CANNOT RUN, rc 2: never priced at a guess). The N
and the minutes that would fit carry the same tail. Under this model the committed limits (60/40) failed: schedule
needed 7098 s (121 min), other 3579 s (62 min). **The limits are raised to the smallest round numbers that fit:
schedule 125 min, other 65 min.** `--fit` is rc 0 at 7098/7380 s (4% spare) and 3579/3780 s (5% spare). ⚠ The spare
is thin by construction (the smallest round number); 130/70 would leave 8%/14% (7680 and 4080 s budgets after the 120 s headroom) if the coordinator wants more. The
ci.yml comment is corrected (shard 5 is a tail, not under-pricing; the formula and the needed minutes are stated; two
slow mutants in one shard can still overrun, and the bound says so).
⚠ **The committed `scripts/sweep-growth.jsonl` row for this subject (2026-11-30, 762 s) attributes nightly
46518077491's shards — shard 5 among them — to under-pricing by the first table.** For shard 5 that is wrong (F1);
the row is not edited (the ratchet's log only grows), and this paragraph is its correction.

**F3 (Low): pooling only green nightlies biases prices down.** Decided: a docstring sentence, not a code change. A red
run cannot be pooled (it has no verdict line, so `parse_log` refuses it, and `run_identity` needs every shard), and
SLOWDOWN carries the bias today (the measured worst ratio is 1.294 against the stated 1.44). Written into the `--keep`
usage text so the next rebuild knows the bias exists and what absorbs it.

**F5 (Low): `--keep` with a duplicate or an absent target.** `keep_rows` now keeps each target once (`dict.fromkeys`),
so the table it writes can be kept from again, and refuses a kept target that no mutation in the current manifests
names, instead of carrying a stale row.

**N1 (Nit):** the missing space in `FIXTURE = HERE / …` is fixed.

**CI-1 (High, coordinator): the PR's own limit change broke check-merge-ready.** `ACCOUNTED_MENTIONS` in
`scripts/check-merge-ready.py` holds the sweep's limit line verbatim, still with 60/40. With the line changed in ci.yml,
`unaccounted_mentions` reported it, the self-test fell to 402/463 ("the real workflows are fully accounted for" and
every `main()` case at rc 2), and check-selftest-counts and the verify job went red; mutation-sweep shard 7 too.
Fix: the key is the line this fold leaves (`… && 125 || 65 }}`), count and reason kept, a ⟳ comment added; self-test
463/463. ⚠ **A limit change is a two-file edit:** `sweep-costs.py --fit` and this allow-list read the same ci.yml line,
and nothing ties them but the self-test that went red here. That red is the tie, so no guard is added in this PR.

**Red → green.** The new self-test (62 cases, was 54) run with HEAD's `ci_sweep_shape`, `fit_verdicts`, `fit` and
`keep_rows` swapped in (signatures widened only): 52/62, rc 1. The 10 red cases are the F5 duplicate and absent cases,
the F2 seed variants, the C1 other-line variants, the second reset, the command missing/duplicated, the F4 matrix
variants, the F1 fits boundaries, the `--fit` end-to-end numbers, and the ceiling CANNOT RUN. All 62 pass after.
**Mutations:** 17 added to `scripts/mutations/sweep-costs.json` and 3 re-bound to the rewritten lines (each anchor distinct: the harness refuses two entries that repeat one anchor); pin 57 → 74. `check-plan-code --mutate . --only scripts/sweep-costs.py`: 74/74 killed, each by the case it names. Its first full run found one survivor — `fit_verdicts` called with a copied 600 instead of the read ceiling — because the end-to-end case asserted only the "to fit" lines; the case now also asserts the fitting run's priced seconds at the stub's 400 s ceiling (2812 / 1436 s; a copied 600 gives 3612 / 1836), and the mutant dies. Sweep-growth: a new 3 s row (17 × 0.168 s); the earlier 762 s row is left as written.

Gates after the fold: sweep-costs self-test 62/62 rc 0; `--fit` rc 0 (above); check-merge-ready self-test 463/463 rc 0; check-plan-code `--mutate --only scripts/sweep-costs.py` rc 0 (74/74); check-fixture-variation, check-reference-namespace, check-docs, check-ratchet-contract, check-review-rounds rc 0; check-sweep-growth and check-selftest-counts run on the committed tree (rc in the commit's report).

Next: round 2, one half by alternation (Claude), the other `REVIEW GAP: codex — alternation`.
