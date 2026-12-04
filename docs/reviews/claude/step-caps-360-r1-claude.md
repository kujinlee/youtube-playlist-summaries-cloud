Reviewed head: 0d930ce6fd276a6b91fc2f03a08ce41ea8b0de2e

# step-caps-360 — adversarial review, round 1 (Claude half)

Backlog #360. Range `origin/master..HEAD` (one commit, 0d930ce6): `.github/workflows/ci.yml` +16, eight `verify` steps
get a step-level `timeout-minutes`. Nothing in the worktree was edited except this file and its verdict. GitHub was
read only (`gh api .../actions/runs`, `.../runs/<id>/jobs`).

## Findings

### M1 (Medium) — two caps pre-empt the script's own per-suite timeout, so a hung SUITE is no longer named

`.github/workflows/ci.yml:816-817` (`Declared self-test counts match the suites`, cap 10 min) and `:972-973`
(`explain wave-1 targets hold`, cap 5 min).

- `scripts/check-selftest-counts.py:469` `run_self_test(..., timeout: float = 600, ...)`: each suite gets 600 s, and
  on expiry `check_one` (`:583-585`) returns `("cannot", f"{name}: --self-test did not finish. NOT CHECKED.")` — the
  suite BY NAME. That verdict is printed only at the end of the run (`:748-755`). The step cap is 600 s from step
  start, and no suite starts before the step does, so the cap fires before ANY suite's own 600 s timeout plus its
  2 s kill grace can elapse. The inner timeout branch is now unreachable in CI; a hung suite prints
  "The action has timed out" against the step and nothing about which of the ~90 suites hung.
- `scripts/check-explain-wave1.py:497` `fetch_suite` → `run_child(tree, argv, timeout=240)`, which raises
  `NotRun(... did not finish within 240 s)` (`:216`), naming the argv. The step normally takes 89-112 s. One hung
  suite = 240 s + the rest of the run (~100 s) ≈ 340 s, over the 300 s cap, so again the step is killed before
  the script can say which target hung.
- Before this change both inner timeouts fit under the job limit (selftest-counts starts at ≤ 398 s into the job,
  so a single hang would be reported at ≈ 398 + 292 + 600 ≈ 1,290 s < 1,800 s). So for this failure mode the change
  trades a precise message (suite name) for a coarser one (step name).
- Not a regression against row 360's FAILS IF (which asks only that the STEP be named), and the step still fails
  faster. But the rule `max(2x, max + 3 min)` was applied without reading the step's own internal bounds.
  Fix, either: set the cap to ≥ inner timeout + normal duration (selftest-counts ≥ 600 + 292 → 15 min; wave-1 ≥
  240 + 112 → 6 min), or lower the inner timeouts below the cap minus the normal duration. State which bound owns
  the step in the basis comment.

### M2 (Medium) — the row's FALSIFIER is argued, not run; the row must not be closed as verified

Backlog row 360's FALSIFIER: "injecting a `sleep 3600` into `npm ci` fails THAT step by name inside its cap, not the
job at 30 min." The commit says "Falsifier NOT RUN live". GitHub's documented semantics (step-level
`timeout-minutes` is valid on `uses:` and `run:` steps; the step fails with an "action has timed out" error and
later steps without `if: always()` are skipped) make the outcome very likely, but per the house rule a check that did
not run is NOT RUN, not a pass. Cheap to run: a throwaway draft PR whose `Install dependencies` is
`sleep 3600; npm ci`, read the step conclusion and annotation, close it. Until then the row's status should say
BUILT, falsifier NOT RUN — not ✅ CLOSED.

### L1 (Low) — a step timeout changes how `batch-ci.py` classifies a hang (inference, unverified)

`scripts/batch-ci.py:779-786` (`classify`): a run whose jobs are only CANCELLED is NO VERDICT ("re-run it, never eject
on it"); a FAILED job is RED. A job-level `timeout-minutes` reports CANCELLED; a step-level timeout, as far as I know
from the runner, marks the step and job FAILED. So a transient network stall in `npm ci` / checkout, which before
read as NO VERDICT (re-run), now reads as RED and can eject a branch from a batch. Arguably more correct (a 4-min
`npm ci` is a defect worth seeing), but it is a behaviour change nobody stated. The M2 falsifier run would settle
the conclusion string in one go; if it is `failure`, say so in the row.

### L2 (Low) — the self-test-counts margin erodes with the repo, with no guard

Re-measured over 159 completed `verify` jobs (2026-11-27T18:50Z .. 2026-12-03T08:28Z, below): the step's daily max
went 252 (11-28) → 276 → 279 → 291 → 285 → 292 (12-03), about +8 s/day on the max, because the step re-runs every
suite in POPULATION. At that rate the 600 s cap has ~5 weeks of headroom, less if the pool contends (`--jobs 4` on a
4-vCPU runner). No guard reports the margin; the first signal will be a red `verify`. The commit says "a removed cap
reverts to the old 30-min job bound" — true, but a cap that becomes TOO TIGHT fails a passing run, which is the
riskier direction. Suggest: file a follow-up for a cheap margin check (e.g. `ci-durations.py` reporting step max vs
cap), or at least name the growth rate in the basis comment. `explain wave-1 targets hold` grows the same way (its
`--require` list grows per slice): median 89 s over the long window vs 100 s over the builder's 20.

### L3 (Low) — `mutation-sweep`'s checkout/setup/`npm ci` stay uncapped, and a guard forbids capping them

Out of row 360's scope (`verify`), but the brief asked about other jobs: `mutation-sweep` (`ci.yml:1207-`) runs
`actions/checkout`, `setup-node`, `setup-python`, `npm ci` with no step cap under a 65/125-min job limit, so a hung
`npm ci` there burns an hour per shard. `check-plan-code.sweep_limit_pin` (`scripts/check-plan-code.py:1424,1444-1446`)
requires the job to hold exactly ONE `timeout-minutes`, so a step cap there would red the self-test by design.
A real design conflict worth a backlog row (e.g. let the pin exempt steps before the sweep step), not a fix here.

### L4 (Low) — the basis comments' "max" figures are from a 27 h window and are already exceeded

Over the longer window: checkout 21 s (comment says 13), setup-node 23 s (9), `npm ci` 22 s (14), shipping-sets
self-test 159 s (153). Every cap is unchanged by the larger figure (e.g. 159: max(318, 339) = 339 s → 6 min), so no
cap is wrong, but the comments state a window-bound maximum as if it were the maximum. Either widen the window or keep
the dated window in the comment (it is there — "2026-12-02..03" — so this is minor).

### Informational

- No cap would have failed a run that passed: over 159 completed jobs the largest ratio of a step's max to its cap is
  0.49 (`Declared self-test counts`, 292/600).
- No `verify` run hit the 30-min job limit in the window: the 26 cancelled `verify` jobs ran at most 957 s, all
  concurrency cancellations.
- Cold-path sensitivity: `setup-node` uses `cache: npm`; the slowest `setup-node` (23 s) and `npm ci` (22 s) are the
  same PR run (46119747907, 11-28), consistent with a cache miss, still ~10x under the 4-min cap. `setup-python` 3.12
  came from the tool cache every time (≤ 1 s); a runner image without 3.12 would download (tens of seconds), still
  far under 4 min.
- Uncapped `verify` steps over 30 s remain (`check-run-hook self-test` 52 s, `check-page-links --build --ci` 43 s,
  `check-publishability` 34-36 s, `check-fixture-variation self-test` 33 s, `check-explain-wave1 self-test` 32 s). None
  does network; the row's FALSIFIER names network steps, and every network step in `verify` (checkout, setup-*,
  ffmpeg apt/cache, `npm ci`) is now capped. `Typecheck` (`npx tsc`) and `npm run check:confinement` resolve locally
  after `npm ci`.
- YAML: comments between `- uses:` and `timeout-minutes:` parse; `js-yaml` loads the file; `timeout-minutes` on a
  `uses:` step is valid.
- Guards that read `timeout-minutes` in ci.yml (`check-plan-code.sweep_limit_pin`, `sweep-costs --fit`,
  `check-merge-ready` table, `compaction-state`, `ci-durations`, `batch-ci`) are scoped to the sweep job or to job-level
  semantics; all self-tests below pass.

## Re-measurement (read-only `gh api`)

Last 250 completed `ci.yml` runs; 185 had a `verify` job record, 159 of them `success`/`failure` (PR 125, push 30,
schedule 4), 2026-11-27T18:50Z .. 2026-12-03T08:28Z. Step seconds:

| Step | n | median | max | cap (s) | max/cap |
|---|---|---|---|---|---|
| checkout | 159 | 10 | 21 | 240 | 0.09 |
| setup-node | 159 | 3 | 23 | 240 | 0.10 |
| setup-python | 159 | 0 | 1 | 240 | 0.00 |
| Install dependencies | 159 | 10 | 22 | 240 | 0.09 |
| Unit and component tests | 159 | 24 | 30 | 240 | 0.12 |
| Declared self-test counts | 135 | 207 | 292 | 600 | 0.49 |
| check-shipping-sets self-test | 119 | 112 | 159 | 360 | 0.44 |
| explain wave-1 targets hold | 68 | 89 | 112 | 300 | 0.37 |

Timings are GitHub-runner timings, not local, so not contaminated by local load. Three `jobs` fetches returned a
GitHub "Server Error" and are excluded.

## rc table

| Command | rc | Result |
|---|---|---|
| `node` + `js-yaml` load of ci.yml | 0 | parses |
| `check-python-pin.py` | 0 | |
| `check-python-pin.py --self-test` | 0 | |
| `check-ratchet-contract.py` | 0 | |
| `check-docs.py` | 0 | |
| `check-guard-coverage.py --self-test` | 0 | |
| `gates-for-pr.py --self-test` | 0 | |
| `sweep-costs.py --self-test` | 0 | |
| `sweep-costs.py --fit` | 0 | |
| `check-merge-ready.py --self-test` | 0 | |
| `ci-durations.py --self-test` | 0 | |
| `check-hook-commands.py` | 0 | |
| `check-plan-code.py --self-test` (includes `sweep_limit_pin`) | 0 | |

## NOT RUN

- The row's live FALSIFIER (a `sleep 3600` in `npm ci` on a real runner) — M2.
- The step-timeout job/step conclusion string (`failure` vs `cancelled`) — L1 rests on it.
- `check-plan-code.py --mutate`, the unit suite, integration/e2e (no code changed outside ci.yml).
- `check-sweep-growth.py` (no manifest or sweep change).

VERDICT: NOT CONVERGED
