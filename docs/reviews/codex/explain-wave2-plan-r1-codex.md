<!-- codex-review: model=gpt-6.1-terra -->

## Findings

- **R1-CX-H1 — [Plan:425](docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md:425): Task 6 requires a closure verdict before the subset exists.** Task 6 must report `w2-closure` as NOT MET for its named gap, with no CANNOT RUN, but Task 7 is the first task that declares `explain-wave-2`. The shipping checker returns CANNOT RUN for an unknown subset, so a fresh agent cannot obtain the required twelve verdicts at Task 6’s head. **Fix:** declare the subset in Task 6, preserving the expected gap, and leave its closure fix to Task 7.

- **R1-CX-H2 — [Plan:665](docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md:665): Task 13 passes the wrong type to `suite_rc`.** `not_run_names()` returns a tuple, while `suite_rc` expects an integer and evaluates `not_run > 0`. Following the specified return expression raises `TypeError`, including when the suite has no skipped cases. **Fix:** pass the count returned by `report_not_run()`, or `len(not_run_names())`, and retain the named output.

- **R1-CX-H3 — [Plan:751](docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md:751): Task 15 asks to run the driver before creating it.** The first step requires a CI-shaped run of `scripts/explain-tray-drive.mjs`, but that file is created and implemented by the same task after this step. A fresh subagent cannot perform the prescribed check. **Fix:** first create the minimal driver or a named disposable probe, run it in CI’s environment, then use the result to choose the specified implementation or downgrade.

- **R1-CX-M1 — [Plan:595](docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md:595): The missing-directory case contradicts the consumed function.** `served_root` expressly permits a missing `<cwd>/docs/explainers` directory so the first composition can create it. Behavior 4 requires every missing directory to be refused, so it will fail for the project’s normal first-run root even when the generator follows `served_root` exactly. **Fix:** distinguish the permitted project root from other missing directories and test both.

- **R1-CX-M2 — [Plan:704](docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md:704): The hook-absent expectations conflict.** Behavior 2 requires all five cases to FAIL when the hook is absent, while behavior 4 requires an unreadable hook or missing awk program to produce rc 2 CANNOT RUN. An absent hook is unreadable, so the prescribed suite has no single defined outcome for that input. **Fix:** specify whether an absent hook produces five named failures or a suite-level CANNOT RUN, and make the red control and FAILS IF use the same contract.

- **R1-CX-M3 — [Plan:40](docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md:40): The required red-first rule conflicts with existing passing behaviors.** The global footer says *each* new case must first fail for its stated reason, but tasks include regression cases for behavior already present—for example Task 3’s `verdict_record` without timestamps already omits both keys. There is no pre-change observation that makes that case red. **Fix:** require red-first for changed or newly introduced behavior; identify existing-behavior regression cases separately and verify those with a relevant mutation.

VERDICT: NOT CONVERGED
