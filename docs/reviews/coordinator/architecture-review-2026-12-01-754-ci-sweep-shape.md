Reviewed head: a73da3592256faf2c494bf22e3d9d5a66e083a31

# Architecture review (Phase 6) — PR #672, backlog #754: the readers of the sweep job's shape (`ci-sweep-shape`)

- **Subject:** branch `sweep-headroom-754` at `a73da359`, the component `ci-sweep-shape`:
  `scripts/sweep-costs.py` (`ci_sweep_shape`, `_ANY_TIMEOUT`, `need_s`, `fits`, `fit_refusal`, `fit_verdicts`, `fit`),
  `scripts/check-plan-code.py` (`ci_deadline`, `sweep_limit_pin`, `sweep_fit_refusal` and the runtime fit block in
  `main()`), and the `mutation-sweep` job and the `verify` step "sweep cut fits its budget" in
  `.github/workflows/ci.yml`.
- **Armed by:** THRASHING. Round 2's C1 came from round 1's fold. Round 3's F1, F2 and F3 came from round 2's
  fold. All four are in this component (`sweep-headroom-754-r{1,2}-coordinator.md`, `sweep-headroom-754-r3-claude.md`).
- **Read first:** `CONTEXT.md`, `docs/adr/` (no ADR covers how the sweep learns its job's shape, so none is
  re-litigated), backlog row 754, every round document of this subject, `docs/review-method.md` (*the stop
  condition*, *the arming condition — full account*), and two earlier Phase 6 reviews of the same job:
  `docs/reviews/architecture-review-2026-11-08-sweep-deadline.md` and
  `docs/reviews/architecture-review-2026-11-08-regen-runner-threat-model.md`. For shape,
  `architecture-review-2026-11-30-w1t1-suite-target.md`. The brief also named
  `architecture-review-2026-12-01-w1t5-absent-hook-control.md`: it is NOT in this worktree and was NOT READ.
  Nothing under `.claude/plans/` was read.
- **Changed by this review:** this file only. No code and no other document.
- **Tagging:** **[M]** = measured by me (a command run, or code quoted with file:line). **[I]** = inferred.
- **Baseline [M]:** `git archive a73da359` into the session scratch directory (`p6-754/head`). Python 3.14.4.
  `sweep-costs.py --self-test` 66/66, rc 0. `sweep-costs.py --fit` rc 0: schedule 7104 s of 7380 s (4% to spare),
  other 3582 s of 3780 s (5%). `check-plan-code.py --self-test` 506/509 in the copy: the 3 red cases name the missing
  `node_modules`, which an archive copy does not hold.
- **Instruments:** all on copies, never the worktree. Scratch files in `<session scratchpad>/p6-754/`.
  - `replay.sh`: `check-plan-code.py --mutate . --shard0 0/38 --event schedule` under `CI=true`, with the seeds,
    `SWEEP_TIMEOUT_MINUTES` and the seconds since `SWEEP_JOB_START` as arguments. Each run stops at the missing
    `node_modules` once it is past the fit gate, so "passed the gate" is read from the output lines, not the rc.
  - `f2.py`: nine edits of the committed ci.yml through `sweep-costs.py --fit`.
  - `subset.py`: the worst shard of 878 selections of the 109 targets, cut the way a run cuts them.
  - `mk.py`: three prototypes (A, B, C below), each a copy of the tree.

## Conclusion

**The thrashing is a threat-model question, and the answer is a stated bound plus a deletion. Backlog #754 defends
against an HONEST edit that loses headroom without anyone noticing. A deliberately obfuscated ci.yml is out of
scope, and no reader can close it. The recommended design (prototype A) keeps the static `--fit`, makes it call
the one existing rule for "one `timeout-minutes` in the sweep job", and DELETES the runtime fit check that round 2
added. BLOCKERs: none.**

1. **Every finding since round 2 needs a line nobody writes by accident [M].** Round 2's C1 splits a variable name
   in two and assigns it with `printf -v`. Round 3's F1 does the same to `SWEEP_TIMEOUT_MINUTES`. The row's own
   text, the incidents it cites and round 1's findings are all honest drift (§1).
2. **The hostile class cannot be closed from inside the step [M].** I gave the runtime check the strongest cap it
   could have, a copy of ci.yml's two limits (prototype C). It refuses F1's 999. One `sed` line in the same shell,
   rewriting `SLOWDOWN` in the rule file the check loads, walks past it with three seeds. Unsetting `CI` does too.
   And deleting the `--fit` step from ci.yml leaves four guards green (§2).
3. **An overrun already ends red with its evidence [M].** `ci_deadline` and the budget stop predate this PR. With
   three seeds and an honest limit, a run without the runtime check prints `TIME BUDGET — 7380s` and proceeds; the
   budget stop then ends it. The job is KILLED only when the limit variable is also rewritten, and that path is
   the same at `origin/master` (§3).
4. **At run time a prediction is worse than the measurement beside it [M].** F3's obvious fix (price the setup
   actually spent, prototype B) refuses a two-seed nightly outright after a 400 s setup: `7445 s predicted, against
   a 7380 s budget`, rc 2, nothing measured. The same run without the check starts with 6979 s left and is stopped
   by the budget only if it really runs out, with every verdict it reached printed (§3).
5. **The runtime check's one honest-class use did not appear in 878 tries [M].** It prices a pull request's own
   cut, which `--fit` does not. No selection's worst shard exceeded the full manifest's 1612 s (§4).

**The observations that would make this conclusion wrong:**

- **A hostile editor of ci.yml is in scope.** If the owner means #754 to hold against a contributor who hides an
  edit, this recommendation is wrong and so is every design in this file: that needs a check outside the
  workflow's own control (a required check from another repository, or a ruleset), not a reader.
- **A selection heavier per shard than the whole manifest.** `_cost_cut`'s own bound allows a shard up to
  `T/N + max(c + f) + max(f)`, which is 405 s above the mean here (`max(c + f)` 245 s, `max(f)` 160 s) **[M]**. I
  found none in 878 selections, and 878 is a sample, not a proof. If one appears, the budget stop reports it.
- **The budget stop does not print what I say it prints on a real runner.** I read its code and ran its self-test
  cases in the copy. I did NOT run a sweep to its budget on CI.

## 1. The threat model: what #754 defends against

**What the row says [M]** (`docs/backlog.md:699`). Filed from PR #653's review: the cost table is one nightly's
prices, PR CI runs some targets 18–24% slower, and the cut has about 260 s of slack. The fix it asks for is "a cut
whose headroom is stated rather than incidental". The 2026-11-30 note states the failing observation: "It FAILS
when a re-priced or grown suite, a smaller N, a lower limit or a third seed puts any event past its budget." Every
incident it cites is growth or pricing: PR #651 shards 6/8/9/11 and 32, PR #652 shard 38, PR #668 shard 34, nightlies
46287430957 and 46518077491. None is an edit made to hide anything. There is no spec for this row: it is a
size-S defect.

**What the rounds found, by class [M].** The test for each: would a person write this line for any reason other
than to get past the reader?

| Round | Finding | The edit | Class | Static `--fit` at the head |
|---|---|---|---|---|
| r1 | Codex C1 | `SEEDS+=",42"` | honest (an append) | refused, rc 2 |
| r1 | Claude F2 | `SEEDS="$SWEEP_SEEDS"`, "an ordinary refactor" | honest | refused, rc 2 (replayed) |
| r1 | Codex C2 / Claude F4 | `exclude:` under the matrix ("this edit is unlikely") | honest | refused, rc 2 |
| r1 | Claude F1 | one slow mutant's tail is not a factor on the mean | a model error, no edit | priced (`TAIL_RUNS`) |
| r2 | Codex C2 | `timeout-minutes: 1` on the sweep step | honest | refused, rc 2 (replayed) |
| r2 | Codex C1 | `var=SEE; var+=DS; printf -v "$var" "0,1,2"` | **deliberate** | rc 0 (replayed) |
| r3 | F1 | `v=SWEEP_TIMEOUT_; v+=MINUTES; printf -v "$v" 999; export "$v"` | **deliberate** | rc 0 (replayed) |
| r3 | F2 | `"timeout-minutes": 1` with a quoted key | honest, unlikely | rc 0 (replayed); `sweep_limit_pin` refuses it |
| r3 | F3 | setup slower than the 60 s the model prices | no edit: the runner | not an edit |

Honest edits also replayed, all caught at the head: a literal third seed (rc 1), the schedule limit lowered from
125 to 100 (rc 1).

**Round 1 was in scope and its fold closed it.** Round 2's C1 was the first finding outside the honest class, and
round 2's fold answered it with a new mechanism instead of a bound. Round 3's F1 is that mechanism's own input.
The coordinator's round-2 document already says a text reader "cannot close indirection (`printf -v`, `declare`,
`eval`, `read`)". The same sentence is true of the environment the runtime check reads, for the same reason: the
step's shell runs first.

**This repository has ruled on this class twice.**

- `docs/reviews/architecture-review-2026-11-08-regen-runner-threat-model.md`: "state the threat model; do not
  redesign again … The runner is built to be safe against ACCIDENTS."
- `docs/process-checklists.md` (the plan-leak push gate): "Known, OUT-OF-SCOPE evasions (a fourth security pass,
  declined deliberately): shell expansions (`$'…'`, `${…}`) … they are deliberate, never accidental", and "The gate
  prevents ACCIDENTAL publication. It is not a boundary against a determined agent."

**Who could make the edit [I].** ci.yml is changed by the owner and the owner's agents, through a reviewed pull
request. Someone who can change ci.yml to hide a third seed can also change it to drop the check. The only party
harmed by the hidden edit is the one who made it: their own nightly runs out of budget.

## 2. Can a redesign remove the class? The prototypes

Each prototype is the head plus `mk.py`'s edits. All three share one change, which answers F2:

- **One reader for "one `timeout-minutes` in the sweep job".** `_ANY_TIMEOUT` and the `tighter` refusal are
  deleted from `ci_sweep_shape`. `fit()` already holds `cpc`; it asks `cpc.sweep_limit_pin(text)` and refuses,
  rc 2, on the first problem. Three lines added, six deleted.

| Prototype | The runtime fit check | Diff against the head (changed lines) |
|---|---|---|
| **A** | DELETED | sweep-costs 8, check-plan-code 5 (the call only; the fold also deletes `sweep_fit_refusal` and `fit_refusal`) |
| **B** | kept; setup priced as `max(SETUP_S, seconds since SWEEP_JOB_START)` | sweep-costs 22, check-plan-code 7 |
| **C** | B, and `SWEEP_TIMEOUT_MINUTES` above a COPY of ci.yml's arms (125 / 65) is refused | sweep-costs 22, check-plan-code 11 |

**Results [M].** "Past the gate" means the run printed `TIME BUDGET` and `PARTITION` and went on to stage the tree.

| Input | Head | A | B | C |
|---|---|---|---|---|
| control: 2 seeds, limit 125, setup 10 s | past the gate | past the gate | past the gate | past the gate |
| **r2 C1 replay**: 3 seeds, limit 125 | refused, 10625 s vs 7380 | past the gate; budget 7380 s applies | refused | refused |
| **r3 F1**: 3 seeds, limit 999 | past the gate, budget 59820 s | past the gate, budget 59820 s | past the gate, budget 59820 s | refused: above 125 |
| **r3 F3**: 2 seeds, limit 125, setup 400 s | past the gate (prices 60 s) | past the gate; 6979 s left | **refused**, 7445 s vs 7380 | **refused** |
| **r3 F2**: `"timeout-minutes": 1`, `'timeout-minutes': 1` through `--fit` | rc 0, rc 0 | rc 2, rc 2 | rc 2, rc 2 | rc 2, rc 2 |
| `timeout-minutes: 1` through `--fit` | rc 2 | rc 2 | rc 2 | rc 2 |
| the step's shell first runs `sed` on `scripts/sweep-costs.py` (`SLOWDOWN = 0.01`, `TAIL_RUNS = 0`), 3 seeds, 125 | — | — | — | **past the gate** |
| the step's shell unsets `CI` (and passes `--allow-long-local`), 3 seeds, 125 | — | — | — | **past the gate**, no budget line at all |

**C does not close F1; it moves it.** The cap is the strongest in-step answer there is, and it costs a second copy
of the two limits (a limit change is already a two-file edit: `ACCOUNTED_MENTIONS` in `check-merge-ready.py`
broke on it in round 1, CI-1; C makes it three). It also needs ci.yml's values at run time in substance, which
the 2026-11-08 review removed. Two one-line shell edits then pass it. Anything the harness reads at run time (its
environment, its arguments, its own files) is written by the shell that starts it.

**The static side has the same property [M].** In a copy with the two lines of the `--fit` step deleted from
ci.yml: `check-ratchet-contract.py` rc 0, `check-merge-ready.py --self-test` 463/463, `sweep_limit_pin` `[]`,
`sweep-costs.py --self-test` 66/66. Only these four were run; CI's other steps were NOT run on that copy. Nothing I
ran ties the check to its caller.

**So: a redesign removes F2 (one rule, one reader). No redesign removes the class F1 belongs to.** By
`docs/review-method.md`'s test (*can a redesign remove it?*), F1 is a bound to state, not a mechanism to build.

**Self-test cost of the shared change [M].** With `_ANY_TIMEOUT` gone, `sweep-costs.py --self-test` is 63/66 in A,
B and C. The three red cases are the expected ones: the r2 case that asks `ci_sweep_shape` to refuse a step
timeout (it moves to `fit`, with the two quoted spellings added), and two `--fit` end-to-end cases whose stub
check-plan-code has no `sweep_limit_pin` (the stub gains one). I did not write those cases.

## 3. What the runtime check adds over the budget stop

`ci_deadline` (`scripts/check-plan-code.py:1346`) and `BUDGET_STOP` (`:158`) are older than this PR. Every suite
run is capped at the budget left, and when it is spent the run stops and prints the mutants that did not finish
and those not reached. `SWEEP_HEADROOM` (120 s) is there so that report lands before the job is killed.

| Situation | Without the runtime check (A; `origin/master` behaves the same) | With it (head) |
|---|---|---|
| Honest third seed in ci.yml | `--fit` rc 1 on the pull request that adds it | the same; the runtime check never runs on a merged tree |
| Hidden third seed, honest limit (r2 C1) | runs; budget stop ends it red, with every verdict reached | rc 2 in seconds, nothing measured |
| Hidden third seed AND hidden limit (r3 F1) | job killed at the real limit | **the same** |
| Slow setup on a tight night (r3 F3) | runs; red only if it really runs out | head: passes on a 60 s guess. With F3 "fixed" (B): all 38 shards rc 2, nothing measured |
| A pull request's cut heavier than the manifest's | runs; budget stop if it runs out | rc 2 in every shard |

**The asymmetry [I, from the rows above].** The model is a worst case: 1.44 on every price and one tail mutant
per seed. Before the run it is the only information there is, so on the pull request it is the right gate. At
run time the harness holds the clock. A refusal on the prediction discards a run that would usually have finished,
in every shard at once, because each shard prices the cut's WORST shard, not its own. The budget stop refuses
only what really ran out and keeps what was measured.

**So the runtime check buys one thing: a hidden third seed fails in seconds, not after two hours.** That is the
out-of-scope class of §1. In the honest class it adds nothing the static check and the budget stop do not already
give, and with F3 folded it would do harm.

**A second cost [M].** `sweep_fit_refusal` imports `scripts/sweep-costs.py` inside every CI shard. If that file
fails to load, every shard is CANNOT RUN. That is loud and correct, but it is a new way for the whole sweep to
measure nothing, added to answer an edit nobody makes by accident.

## 4. The pull request's own cut

`--fit` prices the whole manifest. A pull request cuts its SELECTION into the same 38 shards. The row states this
as a bound. The runtime check is the only code that prices the selection's cut, so I measured what that is worth.

`subset.py`, through `sweep_plan`, `sweep_pool` and `sweep_partition` (the calls `main()` makes) **[M]**:

| Selections | Count | Worst shard, max over the set | Above the manifest's 1612.4 s |
|---|---|---|---|
| all targets but one | 109 | 1612.4 s | 0 |
| random, of size 1, 2, 3, 5, 10, 20, 40, 60, 80, 100, 105 (60 each, seed 754) | 660 | 1612.4 s | 0 |
| one target alone | 109 | 585.0 s (`explainer-serve.py`) | 0 |

`fit_refusal` at 65 minutes and one run refuses 0 of the 878. It would first refuse at a worst shard of 1750 s.

**The set is hand-built, and that is its limit.** It is not the set of selections `select_manifests` really
produces on a pull request (the manifests a diff selects, the 20% harness sample). I did not enumerate that set.
This is evidence that the bound is quiet today, not that it is closed.

## 5. Recommendation: prototype A

**One design. Static `--fit` is the gate, for honest edits. One rule has one reader. The runtime predictor goes.**

**The code change.**

1. `scripts/sweep-costs.py`: delete `_ANY_TIMEOUT` and the `tighter` refusal in `ci_sweep_shape`. In `fit()`,
   after `ci_sweep_shape(text)`, refuse (rc 2) on `cpc.sweep_limit_pin(text)`'s first problem. Delete `fit_refusal`.
   `fits` stays, with one caller (`fit_verdicts`); its docstring's "two callers" sentence goes.
2. `scripts/check-plan-code.py`: delete the runtime fit block in `main()` (`:8724-8728`), `sweep_fit_refusal`
   and `FIT_SCRIPT`.
3. Cases and mutations follow the code: the r2 cases and mutations for `fit_refusal`, `sweep_fit_refusal` and the
   `main()` refusal are removed, and the two pins in `expected_mutations.py` are lowered in the same commit with
   this review named as the reason (a ratchet may be lowered deliberately, `CONTEXT.md` → *Ratchet*). The step-timeout
   case moves to `fit` and gains the two quoted-key spellings. The `--fit` stub gains `sweep_limit_pin`.
   `scripts/sweep-growth.jsonl` only grows, so its 82 s row for the r2 fold stays and a new row says what was removed.
4. Words: `fit`'s docstring, `ci_sweep_shape`'s docstring and the ci.yml comment state the bound below. The
   round-2 claim "refuses rc 2 before any suite runs" is withdrawn in the fold's coordinator document.

**The bound, written as what `--fit` asserts.** It asserts four things about the COMMITTED files, and nothing else:

1. the sweep job has one limit line, `timeout-minutes: &sweep-limit ${{ github.event_name == 'schedule' && A || B }}`,
   and `sweep_limit_pin` finds no problem in the job (one `timeout-minutes` in any spelling, the alias, the first step);
2. the matrix is `shard: [1..N]` and nothing else;
3. the job names `SEEDS` or `--seeds` on exactly three known lines, and the schedule's seeds are literals or one
   `$(( … ))` each;
4. for each event, `60 + seeds × (worst shard of the whole manifest's cut × 1.44 + 2 × the suite ceiling)` is at
   most `limit × 60 − 120`.

It does NOT assert:

- that the step's shell hands those seeds and that limit to the harness. Any expansion, indirection, `eval`,
  rewritten variable or rewritten file between ci.yml's text and `check-plan-code.py`'s start is unseen. **This is
  for honest edits. It is not a boundary against an edit written to get past it**;
- that the step calling `--fit` exists;
- a pull request's own cut (§4), a second tail mutant in one shard, a setup above 60 s, or a round-robin shard.

For all of those, what ends an overrun is the budget stop, at run time, from the clock. It trusts the step's
environment too, and has since 2026-11-08.

**Disposition of round 3's findings.**

| Finding | Disposition | Why |
|---|---|---|
| F1 (High) | **STATED BOUND**, and the claim it refutes is deleted with the code | out of the threat model (§1); not closable in-step (§2, prototype C) |
| F2 (Medium) | **CLOSED by the redesign** | one rule, one reader; both quoted spellings rc 2 in A (§2) |
| F3 (Low) | **REMOVED with its code**; the setup margin stays a stated bound of `--fit` | no runtime predictor is left to price setup; folding it instead does harm (§3, prototype B) |
| r2 C1 (High), reopened | **STATED BOUND** | the same class as F1; the budget stop still ends it red with evidence (§2, row 2) |

**Why not the cheaper fold** (keep the runtime check, fix F2, reword the claims). It is fewer lines today. It
keeps a mechanism whose only reason is the out-of-scope class, with 14 references across the two files, an import
in every shard and about 80 s of sweep per run. It is also the surface round 4 would probe next. The 2026-11-08
review of this same job rejected its design A for that reason.

**If the owner wants the fast failure for a hidden seed anyway,** the head's check is harmless as it stands
(0 false refusals in 878), provided F3 is NOT folded and its docstring stops saying "the job's real limit".
That is a fallback, not the recommendation.

## 6. What was decided in this effort that is not written down

1. **The threat model.** Honest edits only. It is in no row, comment or docstring. Every round after the first
   was spent on its absence. The fold writes it into `fit`'s docstring; a line in the backlog row would make it
   findable.
2. **At run time the clock outranks the model.** The prediction belongs on the pull request, where nothing has
   run. The budget stop owns the run. Nobody wrote this, and round 2 built the opposite.
3. **A fit that fails blocks every pull request, not the one that caused it.** `--fit` runs in `verify` on every
   event over the whole committed manifest. With 4% and 5% to spare, the PR that takes the last of it goes red
   and so does every PR after it until a limit moves. `check-sweep-growth.py` charges growth in seconds, not
   against this margin. The ci.yml comment says the limit moves, not N; it does not say who moves it or that it is
   expected soon **[I]**. At the head the "other" arm has 198 s left, which is 137 s on the worst shard.
4. **The spare is thin on purpose.** Round 1 chose the smallest round numbers that fit (125 / 65) and offered
   130 / 70. That choice is in the round-1 coordinator document only.
5. **`scripts/sweep-growth.jsonl`'s 762 s row blames under-pricing for nightly 46518077491's shard 5.** Round 1
   showed that is wrong (a tail mutant). The log only grows, so the correction lives in the round-1 coordinator
   document, where nobody reading the log will look.
6. **A limit change is a two-file edit** (ci.yml and `ACCOUNTED_MENTIONS`). This one IS written, as a comment in
   `check-merge-ready.py`. It is listed because prototype C would have made it three.

## 7. What I could not run — NOT RUN, never a pass

- **No CI.** No sweep was run on a runner. That the budget stop prints its report before the kill is read from
  the code and its cases, not observed here.
- **No full sweep past the gate.** The copies have no `node_modules`, so every replay ends at the staging check.
  "Past the gate" is the furthest any replay went.
- **The mutation sweep.** Neither `check-plan-code.py --mutate . --only scripts/sweep-costs.py` nor the
  check-plan-code manifest was run, on the head or on any prototype. The prototypes break mutation anchors by
  design, and I did not repair the manifests.
- **The prototypes' self-tests are red** (63/66 in each), for the three cases named in §2. I did not write the
  replacement cases, so no prototype is a green tree.
- **`check-plan-code.py --self-test` on the prototypes.** NOT RUN. Prototype A deletes a call the r2 cases drive,
  so its cases would go red until the fold removes them.
- **The real pull-request selections** (§4). The 878 are hand-built and random.
- **The four guards on the copy with the `--fit` step deleted** are four of CI's steps, not all of them.
- **GitHub.** Nothing was read from it. The run and job numbers in this file are quoted from the round documents.
- **`architecture-review-2026-12-01-w1t5-absent-hook-control.md`.** Not in this worktree; not read.
