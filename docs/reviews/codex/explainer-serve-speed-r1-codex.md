<!-- codex-review: model=gpt-6.1-terra -->

**Three findings prevent convergence.** The shard merge can return success while retaining a failed case, and the new command-line dispatch permits an incomplete `--self-test` to return success. The dispatch also breaks a case in `check-plan-code.py`’s self-test.

1. **BLOCKER — forged shard counts can mask a failed case.** In [explainer-serve.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-822-cx/scripts/explainer-serve.py:5361), `merge_shards` checks that counts are integers, but does not require `0 <= passed <= ran`. A direct probe supplied two summaries with `total=2, ran=1`: the first had `passed=0`, rc 1 and a `[FAIL]` line; the second had `passed=2`, rc 0. The observed result retained `[FAIL] real case` but returned `passed=2, ran=2, problem=None, rc=0`.

   A related probe supplied a green shard reporting two cases and a zero-case shard reporting rc 2, both with `total=2`. The merge returned `problem=None, rc=0`. Equal combined counts also cannot distinguish a duplicated case from an omitted case.

   **Fix:** Reject impossible per-shard counts and zero or unexpected shard allocations with CANNOT RUN, and never allow a failing shard rc to be canceled by another shard’s counts. Validate each shard’s expected allocation and case identities, and add cases that turn red when those checks are removed.

2. **BLOCKER — `--self-test` can return success after one case.** At [explainer-serve.py:8655](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-822-cx/scripts/explainer-serve.py:8655), the public self-test flag and internal shard flag share a dispatch. Running `python3 scripts/explainer-serve.py --self-test --suite-shard 1/100000` returned rc 0 and `SHARD-SUMMARY {"total": 465, "ran": 1, "passed": 1, "not_run": 0}`. Master refused the additional flag.

   **Fix:** Reject the combination or give `--self-test` precedence and run the full suite. Keep shard invocation on a separate internal dispatch.

3. **HIGH — dispatch rewrite breaks the harness self-test.** The same `if a.self_test or a.suite_shard` rewrite is no longer recognized by `check-plan-code.py`’s exit-path analysis. `python3 scripts/check-plan-code.py --self-test` returned rc 1, **601/605 passed**, including the failure `the four adopters' REAL dispatch ... opts in`: `explainer-serve.py` is reported as reaching `self_test` as an attribute. Three other failures reported missing `node_modules` dependencies in this checkout.

   **Fix:** Restore a plain `if a.self_test: return _self_test()` branch and handle the internal shard flag separately; rerun the harness self-test with its dependencies available.

The nine new registered cases explain the increase from 456 to 465. Directly invoking each of the four named cases against its corresponding scratch-copy mutation returned false. A full run of the partition mutation also returned rc 1 and printed its named failure, although it additionally reported incomplete counts. That does not establish all four mutations’ results through the full mutation harness.

The price calculation is arithmetically consistent with the stated local measurement: `ceil(56 × 1.44) = 81`; `--fit` passed. The three concurrent runs all passed, but other suites were active on the machine, so their timing does not independently validate the 56-second measurement.

| Command or probe | rc | Result |
|---|---:|---|
| `python3 scripts/explainer-serve.py --self-test` | 0 | 465/465 passed |
| Three concurrent `explainer-serve.py --self-test` runs | 0, 0, 0 | Each 465/465; approximately 96 s under additional load |
| `python3 scripts/sweep-costs.py --fit` | 0 | FITS |
| `python3 scripts/check-plan-code.py --self-test` | 1 | 601/605; dispatch failure plus three missing-dependency failures |
| Scratch partition mutant, full self-test | 1 | Named case failed; 468 cases reported against 465 registered |
| `--self-test --suite-shard 1/100000` | 0 | One of 465 cases reported run |

**NOT RUN:** The other three mutations through the complete mutation harness; a harness timeout and orphan experiment; and an independent audit proving every fixture, port, file and server process is isolated. The existing Phase 6 findings about hung shards and process lifecycle were not repeated here.

## Loosening answers
LOOSENING-CHECK 8989d3b46cb5: not a loosening
LOOSENING-CHECK 7c90ffb7b886: finding: --self-test with --suite-shard now accepts and runs a partial suite that master refused
LOOSENING-CHECK 2c8b24d25759: finding: --self-test with --suite-shard can return success after only one case where master refused the extra argument
VERDICT: NOT CONVERGED
