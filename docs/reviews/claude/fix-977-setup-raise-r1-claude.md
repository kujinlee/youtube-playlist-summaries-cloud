Reviewed head: 52e3ca5e45829c050405fb8fb01cdd062f30eec6
# fix-977-setup-raise — round 1, Claude half

Subject: branch `fix-977-setup-raise` (backlog #977), `git diff origin/master...HEAD` = 170fa4912, 52e3ca5e4.
Reviewed at HEAD 52e3ca5e4. Synthetic inputs only.

## What was run

| Check | Result |
|---|---|
| `python3 scripts/fixture_git.py --self-test` | 73/73, rc 0 |
| `python3 scripts/backlog_status.py --self-test` | 71/71, rc 0 |
| `backlog_status` with `_load(<name>)` forced to raise on EVERY call (in-process wrapper, no file edit), for `gen-backlog-page`, `goal-tree`, `check-ask-store` | 71 cases ran each time (27/71, 38/71, 67/71 passed), no `ended early` line, rc 1 |
| AST pass over `_self_test_body` / `_self_test_cases_s2`: top-level statements with a call outside a lambda that are not `setup(...)` or `case(...)` | none left besides the 7 converted sites; eager `case` arguments are literal `want`s |
| `python3 scripts/check-plan-code.py --anchors` | rc 0, 118 manifests, 9,346 entries resolve |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/fixture_git.py` (stages its own copy) | the reviewer's own run never reported (agent stopped by the coordinator after 37 idle minutes). The builder's run at 52e3ca5e4 killed 39/39 and attributed 39/39 |
| Six synthetic fixture suites (one between-case statement each), run as children with `PYTHONPATH=scripts` | see findings |
| `backlog_status.py`'s 66 mutations | NOT RUN (local budget; the commit says the same; CI shard owns it) |

Claims checked against the code: fixture_git 69 -> 73 cases (4 new `case(` calls); backlog_status 64 -> 71
(7 `setup(` sites: 2 in S2, 5 in the body); `fixture_git.json` 32 -> 39 entries, pin 32 -> 39; the 7 new
entries' anchors resolve. All match.

## Findings

### M1 — MEDIUM — a `SystemExit` from setup still ends the suite silently, which is the row's FAILS IF verbatim
`scripts/fixture_git.py` `_reports_a_raise`: `except Exception as exc:`.

Input (synthetic, between case one and case two): `raise SystemExit(0)`. Output: `ok one`, nothing else,
**rc 0**. With `SystemExit(2)` it is rc 2, still no `[FAIL]` and no summary. The realistic shape is setup that
drives a script's `main([...])`, where argparse's `parser.error` raises `SystemExit(2)`, or a mutant that makes a
called `main` return through `sys.exit`. Backlog #977's FAILS IF — "a suite whose setup raises still exits with
fewer cases reported than it declares and no named failure for the setup" — holds for this input. The docstring
names the bound ("a deliberate end and is not reported"), but the row says the general half SHIPPED without
carving it out, and `suite_stop`'s `Stopped`/`Fatal` (the only deliberate `BaseException` ends) are caught inside
`suite_stop._collect` before they ever reach `isolated()`, so they do not need the exemption. Also: no case pins
the `Exception` boundary, so widening it to `BaseException` would most likely survive (not measured).
Fix: report a `SystemExit` whose code is not 0/None (or every `BaseException` but `KeyboardInterrupt`), and add a
case; or narrow the row's FAILS IF to `Exception` and say so.

### M2 — MEDIUM — `setup()`'s stand-in ends the suite when used in a `want` or returned as `got`
`scripts/fixture_git.py` `_Unbuilt` (`__getattr__`, `__eq__ = _refuse`) and `setup`'s docstring ("each later case
runs and the ones that need the fixture fail by name").

Inputs (synthetic, runner with `try` around `got()` only):
- `fx = setup("x", lambda: 1/0, case); case("want from fixture", lambda: 1, fx.value)` — `fx.value` is
  evaluated eagerly at the call site, outside any case.
- `case("returns fixture", lambda: fx, 1)` — the runner's `v == want` calls `_Unbuilt.__eq__` outside its `try`.

Both print `[FAIL] setup: x`, then `[FAIL] the suite ended early ... SetupFailed ... at fx.py:19`, and every later
case is lost. It is loud (the general half catches it), so not HIGH. `backlog_status.py` is clear (forced-raise
runs above: all 71 cases run), but `case(name, lambda: f(x), MOD.CONST)` is a common shape in this repo, and the
row's LEFT work converts thousands of sites with this helper. Fix: state the rule in `setup`'s docstring (use the
fixture only inside a `got` thunk) and/or make `__eq__` return `NotImplemented`-style False so a returned stand-in
is a failed case rather than a suite end; add a case for whichever is chosen.

### L1 — LOW — location points at the wrapper when the body is not named `_self_test*`
`ended_early`: frames are matched by `co_name.startswith(("_self_test", "self_test"))`. A body named `_run_body`
under a `_self_test` wrapper prints `at fx.py:5 in _self_test` — the `return _run_body()` line, not the raise.
Live population: 118 dispatch `_self_test_body`, 1 `_self_test_suite`, 1 `_self_test_guarded`, 2 `suite_stop.run`
(which catches first), and `check-ask-store.py`'s `_impure_self_test` -> `_impure_self_test_body`, which matches
neither prefix and so gets NO location (not a wrong one). No live suite is misled today. Fix: take the frame
directly below the `isolated()` caller's, or the innermost frame in the suite's own file.

### L2 — LOW — an exception whose `__str__` raises prints no `[FAIL]` line
`ended_early` -> `raised(exc)` calls `str(exc)` inside the `except` clause; if that raises, the new exception
replaces the print. Input: `class E(Exception): __str__ = lambda s: 1/0`, raised between cases -> `ok one` only,
rc 1. Contrived. Fix: guard the formatting (fall back to `type(exc).__name__`).

### L3 — LOW — two reporters for "the suite ended early", with different contracts
`suite_stop._collect` reports `[FAIL] suite body ended early: <Type>` as a COUNTED case and still prints the
summary; `fixture_git` reports `[FAIL] the suite ended early: a raise outside any case: ...` uncounted, no summary.
They never both fire (suite_stop catches first), so no double report — but it is the same concern under two
phrasings. Worth a line in one of the docstrings pointing at the other; `check-vocabulary-collisions.py` may care.

### Not findings (hunted, came back clean)
- Double report of an in-case raise: a runner with a `try` never lets it out; a runner without one lets it out
  and it is reported once, labelled "outside any case" but placed at the `case(...)` line. Strictly better than
  master's silence.
- Mutation-harness contract: the new line parses (`parse_fail_names`) to exactly `ENDED_EARLY` (the delimiter in
  the message is broken by `raised`); no manifest can name it by accident; `rerun_kill` still refuses a run with no
  summary; `suite_stop`'s F1b red probe is unaffected because `suite_stop` catches before `isolated()`.
- `check-selftest-counts.py`: a suite that ends early prints no summary -> CANNOT RUN, and rc != 0 -> FAIL. Not
  masked by the extra `[FAIL]` line (it counts the summary, not `[FAIL]` lines).
- Depth per process: nested blocks inside fixture_git's own suite go through two module objects; the
  `sys.__dict__` counter holds, and the per-module mutant is killed by the nested case.
- The 7 mutations' kill paths read correctly against the cases they name (MUTATION_NOTE).

Verdict basis: no BLOCKER/HIGH; 2 MEDIUM, 3 LOW.

VERDICT: CONVERGED
