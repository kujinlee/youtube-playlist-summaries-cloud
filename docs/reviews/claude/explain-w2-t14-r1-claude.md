Reviewed head: 3de83676e4346fac0b8e4345ae337e38719f5b99

# explain-w2-t14 — review round 1, Claude half

Scope: `git diff fa54a7f0e HEAD` at head 3de83676e (verified with `git log --oneline -3`: 3de83676e, 39cd1fe33, fa54a7f0e).
Worlds were built under `/Users/kujinlee/.claude-tmp/claude-501/s/642214957085/scratchpad/t14r1/` from `git archive HEAD`. No tracked file was edited.

## Checked

1. **`python3 scripts/check-regen-backlog-hook.py --self-test`** (worktree): `5/5 self-test cases passed`, rc=0.
2. **Absent-hook world** (archive copy, `.claude/` removed): every one of the five lines is `[FAIL]`, and each names `.claude/hooks/regen-backlog-page.sh`. Case 1's got is `('.claude/hooks/regen-backlog-page.sh', False, False, [], [...4 names], (1, 2))`, and the four awk cases' got is `('CANNOT RUN: .claude/hooks/regen-backlog-page.sh is absent ...', False)`. Tally `0/5`, rc=1. The two negative cases no longer pass. The plan's FAILS IF is not met: no case passes and the exit is 1.
3. **Missing-awk-line world** (hook copied with `grep -vF 'echo "$OUT" | awk'`, 250 → 249 lines): output is `CANNOT RUN: ... is present but holds no line starting ... No case judged.`, rc=2. My first attempt used `grep -v` (BRE), which did not remove the line, so that world read 5/5. Only the fixed-string world is valid.
4. **Third states:**
   - Hook path is a directory: `0/5`, rc=1 (treated as absent).
   - Hook is mode 000: rc=2 CANNOT RUN.
   - Hook is an empty file: rc=2 CANNOT RUN.
   - The awk program has a syntax error (`'/^⚠/ {p=1; print; next'`): 3/5, rc=1. The two negative cases PASS (see L1).
   - The bare line `echo "$OUT" | awk` with no program: `IndexError` traceback, rc=1 (see L2).
   - None of these is a suite-level pass.
5. **Fidelity, case by case** (the removed block in the `gen-backlog-page.py` diff against `PREDICATES` and `CASES`):
   - The names are byte-identical.
   - The predicates are identical: `count("⚠") == 2`; `"UNREAD: remedy"` and `"missing token: --paper"`; `"110 rows"` and `"7391"` absent; `"belongs to NOTHING"` absent.
   - `SAMPLE_OUT` is byte-identical to the old `_SAMPLE_OUT`.
   - The awk extraction is the same: `lstrip().startswith('echo "$OUT" | awk')`, then `split("awk ", 1)[1].strip().strip("'")`.
   - Case 1 was `_HOOK.is_file()`. It is now that plus the absent and no-awk controls, so it is stronger.
   - The awk cases gained per-case wrong-program controls, also stronger. Nothing was weakened or dropped.
6. **`awk_program` returning None.** It has two callers:
   - `_run_awk` turns None into a `CANNOT RUN:` string, and `_judge` returns that string rather than the predicate, so the got tuple is `(str, ...)`, which is never `(True, False)`.
   - `_self_test_body` returns 2 before any case runs.
   - No path lets None reach a predicate. Not fail-open.
7. **`python3 scripts/gen-backlog-page.py --self-test`**: `342/342 passed`, rc=0. `grep regen-backlog-page.sh scripts/gen-backlog-page.py` finds nothing (the docstrings now say "the backlog regen hook").
8. **`python3 scripts/check-explain-waves.py --self-test`**: `246/246 self-test cases passed`, rc=0. The new W-6 pin case is red when the step's command is only in a comment. In `ci.yml`, the step `check-regen-backlog-hook self-test` runs exactly `python3 scripts/check-regen-backlog-hook.py --self-test`, next to the features-hook step. The plan's W-6 row (line 172) carries no `--require`, so none is expected.
9. **`python3 scripts/check-plan-code.py --anchors .`**: `every mutation anchor resolves exactly once — 122 manifests, 9694 entries`, rc=0.
10. **`python3 scripts/check-plan-code.py --mutate . --only scripts/check-regen-backlog-hook.py`**: `9 mutation(s), 9 killed, 9 attributed ... 0 survivor(s)`. The `expected_mutations.py` pin is 9, which matches. `gen-backlog-page.json` has 148 entries, 0 naming the hook (JSON walk). The plan's "85 entries" is stale; the sweep-growth row's 148 is right.
11. **`python3 scripts/check-shipping-sets.py --self-test`**: `241/241`, rc=0, so the edge pin `(461, "91ab84674ac4d4af")` matches the real edge set. `--map docs/marketplace/components.json`: `0 gaps`. `components.json` and `shipping-sets.json`: `hook-regen-backlog-page` now holds the hook and the suite, `expected_count` 2. The manifest was added to the mutation-manifests set (122 → 123), and the suite was added to the CI-run scripts list.
12. **`check-selftest-counts.py --only check-regen-backlog-hook.py check-explain-waves.py gen-backlog-page.py`**: 3 of 109 pinned suites verified by running them. **`check-fixture-variation.py scripts/check-regen-backlog-hook.py`**: OK, 3 parameters examined.
13. **The two `check-plan-code` comments.** The `HARNESS_TREE` comment now names both hook suites, which is true: the backlog suite reads the awk and the features suite executes its hook. The rise comment near `_self_test_body` says neither generator names a hook any more, which is true of `gen-backlog-page.py` (item 7) and, per wave 1 Task 5, of `gen-features-page`. It cites `check-regen-backlog-hook.awk_program`, which exists.
14. **`python3 scripts/check-sweep-growth.py --base origin/master`**: growth 496.4 s, allowance 497 s from 3 rows, OK, rc=0. **`--base fa54a7f0e`** (this task alone): growth **126.4 s**, allowance **126 s**, output `REFUSED — ... 1 s past its allowance. +126.4 s scripts/check-regen-backlog-hook.py`. See M1.

## Findings

**M1 — MEDIUM — `scripts/sweep-growth.jsonl:325`, the Task 14 row, is 0.4 s short of what `check-sweep-growth` computes for this suite. VERIFIED.**
- The row says `"seconds": 126`, but the guard charges this task 126.4 s. Against the task's own base `fa54a7f0e`, the guard prints REFUSED, rc≠0.
- It passes against `origin/master` today only because Task 13's two rows (246 + 125) carry about 0.6 s of rounding slack.
- The branch is stacked on Task 13. Once Task 13 lands on master, `origin/master` includes its rows and costs, and this branch's PR CI step `check-sweep-growth --base origin/master` reads 126.4 > 126 and goes red.
- Fix: write the row as `127`. The guard's own suggested row is for the 1 s shortfall; a single 127 row is cleaner.

**L1 — LOW — `scripts/check-regen-backlog-hook.py:125`, `_run_awk` ignores awk's exit status and stderr. VERIFIED.**
- With a hook whose awk program is malformed (`'/^⚠/ {p=1; print; next'`), awk prints nothing to stdout. The two negative cases ("drops the ordinary output lines" and "an indented line after ordinary prose ... is dropped") then PASS over empty output: 3/5, rc=1.
- The suite as a whole stays red, because cases 2 and 3 fail. But the two negative lines read `ok` over a program that never ran. This is the vacuous-pass shape Task 14 removed for the absent hook, still present for a broken one, and the red lines show `(False, False)` with no hint that awk errored.
- This is inherited unchanged from the old `_hook_awk`, so it is not a regression.
- Fix: when `returncode != 0`, return `CANNOT RUN: awk exited <rc>: <stderr>`, so `_judge` short-circuits as it does for the absent hook.

**L2 — LOW — `scripts/check-regen-backlog-hook.py:110`: an awk line with no program after `awk ` crashes the suite. VERIFIED.**
- With the hook line reduced to `echo "$OUT" | awk`, `ln.split("awk ", 1)[1]` raises `IndexError`. The traceback ends the run with rc=1 and no case is judged.
- It is not a pass, but it is neither the rc 2 CANNOT RUN of behaviour 4 nor a named `[FAIL]`. The docstring of `awk_program` says it returns None "when no line starts that way". It does start that way and still raises.
- The same `split("awk ", 1)` misses a tab (`awk\t'...'`) the same way.
- Fix: `parts = ln.split("awk", 1)[1].strip()`, and return None when it is empty.

**L3 — LOW — `scripts/check-regen-backlog-hook.py:104-107,147`: the reason is misreported for an unreadable hook. VERIFIED.**
- A mode-000 hook makes `awk_program` return None.
- The refusal then says the hook "holds no line starting `echo "$OUT" | awk`", which is false: the line is there, and the file could not be read.
- rc 2 is correct.
- Fix: carry the `OSError` text into the CANNOT RUN sentence.

No BLOCKER or HIGH. The fidelity, absent-hook, missing-awk, registration, edge-pin, mutation and count claims all held when re-run.

VERDICT: NOT CONVERGED
