Reviewed head: ff03d0cef211d6d377deeee8a84d4216366df640

# land-1208b-shards — round 5, Claude half

Scope: 66498ee9..ff03d0ce, scripts/check-review-recorded.py only (the commit also carries the r4 review docs and the decision-log row, not code).

Findings: none

## Answers to the questions

- **Behaviour identical.** Before: `cases` was bound before the `with`, and `try/except` sat inside `with fixture_git.isolated():`. After: `self_test` is `with fixture_git.isolated(): return _self_test_guarded()`, and `_self_test_guarded` binds `cases`, calls `_self_test_body(cases)` in the same `try`, and on `(Exception, SystemExit)` prints the traceback, appends the same tuple and returns `_report_cases(cases)`. The isolation still wraps the whole body AND the crash report, because the whole helper call happens inside the `with`. Binding `cases` inside the `with` instead of before it has no observable effect, since nothing outside reads it. The bound is the same as before: an exception raised by `isolated()`'s own setup or teardown is still not caught (as at 6b8d1882).
- **`_report_cases` gets the same list.** `_self_test_body` mutates the `cases` object it is passed (`cases = [] if cases is None else cases`), so the crash path reports the cases built so far, plus the crash line. The normal path still returns `_self_test_body`'s own `_report_cases(cases)` (line 3637).
- **Mutation anchors.** I checked all 145 edits in scripts/mutations/*.json whose file is scripts/check-review-recorded.py. Every `edits[i][0]` occurs exactly once at ff03d0ce and exactly once at 66498ee9, so the commit unbinds no anchor.
- **Count contract.** `parse_fail_names` (scripts/check-plan-code.py:3832) reads only lines that start with `[FAIL] `. The crash line is `  [FAIL] suite body ended early: ZeroDivisionError: got ...`, so it parses to the name `suite body ended early: ZeroDivisionError`. The summary line `N/M passed` is still printed by `_report_cases`, and `summary_total` reads it. On the normal path the tally is 365/365, so the check-selftest-counts pin holds. On the crash path the tally is the partial count, the same as at 6b8d1882; no change in this delta.

## Command outputs

`python3 scripts/check-review-recorded.py --self-test`
```
  ok     merge-delta r4 BLOCKER control: a round at the edited commit clears the same tree

365/365 passed
rc=0
```

`python3 scripts/check-fixture-git-isolation.py`
```
ok — 119 --self-test script(s) run inside fixture_git.isolated(), 0 exempt; 125 file(s) each imported once under the audit hook with no launch observed and no direct launcher call at module level, in 3.7s
rc=0
```

`python3 scripts/check-fixture-git-isolation.py --self-test`
```
141/141 self-test cases passed
rc=0
```

`python3 scripts/check-selftest-counts.py --only scripts/check-review-recorded.py`
```
self-test counts: 1 of 102 pinned suite(s) verified by running them (scope: --only): check-review-recorded.py. The full run is CI's.
rc=0
```

Injected-crash probe: a scratch copy with `1/0` inserted right after `cases = [] if cases is None else cases` in `_self_test_body`, run with `PYTHONPATH=scripts`:
```
rc=1
  [FAIL] suite body ended early: ZeroDivisionError: got "raised ZeroDivisionError('division by zero')" want 'no exception'

0/1 passed
(stderr ends: ZeroDivisionError: division by zero)
```

VERDICT: CONVERGED
