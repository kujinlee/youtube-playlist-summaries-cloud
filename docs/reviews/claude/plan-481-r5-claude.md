Reviewed head: a783205524f30041dee2df5a18f357c3216c2867

# plan-481 round 5 — Claude half (alternation, DELTA round under the round cap)

**Subject:** the Phase 6 redesign `80f75e31`. The stop now travels as `--suite-stop <JSON>` in the child's argv, through the guard's dispatch, to `_self_test(stop)`, then to `suite_stop.run(..., stop=)`. Also in scope: `a7832055`, which edits only backlog rows #481/#808. Reviewed against plan `docs/superpowers/plans/2026-12-03-mutation-early-stop.md` and `docs/reviews/architecture-review-2026-12-03-plan-481-stop-probe.md`.

**Method:** I made a scratch copy of `scripts/` outside the repository (`git archive`) and added a stub `scripts/suite_stop.py` with the specified `stop_arg`. Its `run` parses the JSON, prints `STUB suite_stop received` and returns `body(None)`. I then adopted the three guards the architecture review did not measure:

- `explainer-serve.py` and `check-plan-code.py`: argparse `--suite-stop`, dispatch `_self_test(a.suite_stop)`.
- `check-usage-pace.py`: a hand-parser branch, dispatch `self_test(args.suite_stop)`.

All three use the shape the plan specifies: module-level `import suite_stop`, an entry that runs `import fixture_git; with fixture_git.isolated(): return suite_stop.run(lambda st: _self_test_body(st), …, stop=stop)`, and `_self_test_body(st=None)`.

## Findings

Counts: Blocking 0, High 0, Medium 2, Low 4.

### M1 — Medium — a module-level `import suite_stop` breaks a guard loaded by path from an isolated (`-I`) child: check-usage-pace's own self-test goes red

- **Where:** plan D2 "adopted entry shape" (module-level `import suite_stop`) and Tasks 3–8 step 1, as applied to `scripts/check-usage-pace.py:2307`. That case runs `subprocess.run([sys.executable, "-I", "-c", child, os.path.abspath(__file__), …])`, and the child loads the guard with `spec_from_file_location`.
- **Evidence (scratch copy, measured):**
  - Unmodified tree: `check-usage-pace.py --self-test` passes 446/446.
  - Adopted copy: rc 1 with 1 FAIL. The failing case is "a CHILD whose cache read stalls 10 s EXITS within the 1 s deadline + 1.5 s (the process, r3 C2)". It got `((1, False), True)` and wanted `((2, True), True)`.
  - Direct reproduction: `python3 -I -c "<spec_from_file_location + exec_module>" <scratch>/scripts/check-usage-pace.py` fails with `ModuleNotFoundError: No module named 'suite_stop'`, rc 1. The same loader on the real tree gives rc 0.
  - Cause: `-I` drops the script directory from `sys.path`, and loading by path never adds it.
  - Other `-I` children in the six guards: `check-merge-ready.py:1688` runs `_DRIVER` with `-I -B -S`. `_DRIVER` imports only `json`/`sys` and does not load the guard, so it is not affected. `check-fixture-git-isolation.py:388` runs `-I -S` with the scripts directory passed explicitly.
  - Other by-path loaders of adopted guards, which run without `-I`, so `sys.path[0]` is `scripts/` when they run from there: `check-diff-coverage.py:81`, `sweep-red-alert.py:332`, `compaction-state.py:2202` (all three load check-plan-code) and `mkt_stage.py:563` (loads check-shipping-sets). Their callers launched from another cwd were NOT RUN.
- **Why not Blocking:** the failure is loud. Task 7's own self-test goes red, so it cannot produce a silent KILLED or SURVIVED and it does not make a gate unpassable; it is a build-time surprise. The plan does not mention it, so the implementer would meet it as an unexplained red.
- **fix_induced:** no. The module-level import dates from the r3 fold. Phase 6 kept it and re-justified it under rule 2 of check-fixture-git-isolation.
- **component:** adoption.
- **Fix:** add one bullet to Tasks 3–8 step 1: "audit every by-path loader of this guard (`grep -n spec_from_file_location scripts/` naming this file, plus any `-I` child). The import must resolve there." For check-usage-pace, make the case's child insert the guard's directory into `sys.path` before `exec_module`. That is a one-line test-harness change, which is better than moving the import into the entry, because rule 2 forbids that move. Name this case in Task 7.

### M2 — Medium — D7's by-place routing does not cover the flag's carrier (dispatch, parse, declaration)

- **Where:** plan D7, the "by place" list (entry, `suite_stop.run` callers, tail, the `__main__` block, statements that call the entry), and D2 "How the stop reaches run".
- **Evidence:**
  - The stop now passes through code that D7 does not route: `main()`'s argparse declaration of `--suite-stop` (explainer-serve, check-plan-code, check-main-drivable) and check-usage-pace's hand `parse_args` (`scripts/check-usage-pace.py:1088–1113`).
  - D7 says explicitly that `main()` and `parse_args` are NOT on the exit path. Only the single statement that calls the entry is routed.
  - A manifest mutation on the declaration, or on the branch that copies the value, can drop the stop. The child then runs in full, returns the full rc, and the harness classifies it under F2 as NOT CHECKED, which is red.
  - So the outcome is loud, never a false KILLED. That is why this is not Blocking under the brief's definition.
  - Scan: I found no current manifest entry whose mutation removes or blanks the flag. Entries at check-usage-pace `parse_args` lines 1101 and 1108 are not triggered by a valid `--suite-stop` value. check-plan-code's mode-refusal entries run before the self-test return but do not depend on the mode.
- **fix_induced:** yes. The environment design had no carrier code in the guard.
- **component:** routing.
- **Fix:** either (a) add "the statements that declare, parse or forward `--suite-stop`" to D7's by-place list, so such mutants route to the full run, or (b) state in D7 that a mutant on the carrier lands in F2 NOT CHECKED by design, and add a Task 2 case that drops the flag in a fixture guard and asserts NOT CHECKED, never KILLED. (b) is cheaper and keeps D7 small.

### L1 — Low — D2's dispatch bullet names only argparse and `"--self-test" in argv`; check-usage-pace has a third shape

- **Where:** plan D2 dispatch bullet, and Task 7 step 1.
- **Evidence:**
  - check-usage-pace's hand parser raises "unknown argument", rc 2, for any flag it does not list (`scripts/check-usage-pace.py:1088–1113`).
  - Its generic `args[a[2:]]` would store the value under `suite-stop`, which `args.suite_stop` cannot reach.
  - Its entry is named `self_test`, not `_self_test`.
  - In the scratch copy, an explicit branch plus a default key worked: the stub printed the received value.
  - Shape census across the six guards: argparse ×3, `argv == ["--self-test"]` ×1 (check-shipping-sets:1490), `"--self-test" in sys.argv` ×1 (check-merge-ready:4931), hand parser ×1.
  - Loud either way: an undeclared flag exits 2, which is F1.
- **fix_induced:** yes.
- **component:** adoption.
- **Fix:** add the hand-parser form to D2's bullet: an explicit `--suite-stop` branch that reads the next token, plus a default `None` key. Note the entry name `self_test` in Task 7.

### L2 — Low — argv is now a fourth difference between the modes; Post-Plan Gate (a) still says "differ ONLY in the three rows"

- **Where:** Post-Plan Gate (a) and Round 1's three rows, against D2 bound (ii).
- **Evidence:** the early-stop child receives `--suite-stop <JSON>`; the full child does not. D2 bound (ii) states this, but the gate item that enumerates the differences was not updated. An AST scan of the six guards found no case that calls `main()` with no argv and no reader of `sys.argv` outside the dispatches (check-shipping-sets:1489, explainer-serve:1724 `sys.argv[0]`). The difference is therefore inert today.
- **fix_induced:** yes.
- **component:** stop_probe.
- **Fix:** change gate (a) to "the three rows plus the child's argv (D2 bound ii)".

### L3 — Low — a mutant can read and forge the stop through sys.argv without spelling a STOP_NAME

- **Where:** D7 STOP_NAMES and the threat model.
- **Evidence:**
  - The JSON sits in `sys.argv` of the process the mutant runs in.
  - Code such as `len(sys.argv) > 2`, or rewriting `sys.argv[-1]` before dispatch, reads or forges it without any listed name.
  - STOP_NAMES does include `suite-stop`, which matches the flag spelling.
  - `stop=` is not a name, but it sits in the entry and the `suite_stop.run` call, both routed by place.
  - This is inside the stated non-coverage ("edits written to tell the two modes apart"), with the nightly full sweep as backstop. The environment design had the same exposure through `os.environ`.
- **fix_induced:** no, because the exposure moved channels without growing.
- **component:** routing.
- **Fix:** none required. Optionally add `sys.argv` to the threat-model sentence as an example of the uncovered class.

### L4 — Low — stale "variable" wording survives, covered only by the reading rule

- **Where:** plan lines 109, 125, 332, 334, 338, 363, 364, 366, 515 (Task 1 case 25), 567, 580, 581, 590.
- **Evidence:**
  - These lines still say "the variable" or "the stop variable".
  - D2's reading rule maps them to the argument.
  - `PLAN_CODE_STOP` appears only where intended: case 11, the "no environment variable is read" assertion at Task 1 line 501 and Task 2 line 572.
  - Nothing contradicts the nonce token: it is a required member of the JSON, checked by `stop_arg`, and echoed in `suite_stop: exit <rc> <nonce>`. So REFUTE (4) is refuted apart from wording.
- **fix_induced:** yes.
- **component:** stop_probe.
- **Fix:** replace those occurrences with "the stop argument" in one mechanical pass when the plan is next edited. Not owed under the cap.

## REFUTE answers

1. **The three unmeasured guards accept the flag and pass both static checkers.** On the scratch copy after adoption:
   - check-fixture-git-isolation rc 0 (123 files imported); check-main-drivable rc 0.
   - The stub received the value in check-usage-pace, check-plan-code and explainer-serve.
   - Caveats: check-usage-pace's self-test fails one case (M1). check-plan-code's self-test died later on a missing `.github/workflows/ci.yml`, which is an artefact of the scratch copy, not of the flag. explainer-serve's full self-test had not finished (NOT RUN).
2. **A mutant can read and forge the stop.** This is inside the stated threat model (L3). STOP_NAMES covers `suite-stop`, and `stop=` is covered by place.
3. **Every harness/guard combination is loud or harmless, never a silent pass:**
   - flag passed, guard not adopted: argparse/hand parser → rc 2 → F1; a dispatch that ignores the flag → full run → F1/F2 NOT CHECKED.
   - flag omitted, guard adopted: the harness passes the flag only to opted-in guards, and an opted-in guard that receives none runs in full, which is correct and only loses the saving.
   - wired guard without the opt-in constant: no saving, no false result.
   - The one residual is M2: a mutant on the carrier is loud (NOT CHECKED), but D7 does not say so.
4. **No environment-variable description remains** apart from the intentional case 11, and nothing contradicts the nonce. Wording: L4.

## rc table

| Command (scratch copy unless noted) | rc | Note |
|---|---|---|
| check-fixture-git-isolation.py, unmodified | 0 | 116 scripts |
| check-main-drivable.py, unmodified | 0 | 43 drive main |
| check-fixture-git-isolation.py, 3 guards adopted | 0 | 123 files imported |
| check-main-drivable.py, 3 guards adopted | 0 | |
| check-usage-pace.py --self-test (real tree) | 0 | 446/446 |
| check-usage-pace.py --self-test --suite-stop '{…}' (adopted) | 1 | 1 FAIL, the `-I` child case (M1); stub received the value |
| `python3 -I` by-path load of adopted check-usage-pace | 1 | ModuleNotFoundError: suite_stop |
| `python3 -I` by-path load of real check-usage-pace | 0 | |
| check-plan-code.py --self-test --suite-stop '{…}' (adopted) | 1 | stub received the value; died on missing .github/workflows/ci.yml (scratch-copy artefact) |
| record-review-verdict.py --help | 0 | |

## NOT RUN

- explainer-serve.py `--self-test --suite-stop` to completion (still running at filing; the stub DID receive the value).
- check-plan-code.py full self-test under the flag with `.github/` present.
- by-path loaders (`check-diff-coverage.py:81`, `sweep-red-alert.py:332`, `compaction-state.py:2202`, `mkt_stage.py:563`) launched from a cwd other than `scripts/`.
- The three guards the architecture review measured were not re-measured.
- No real `suite_stop` module exists yet, so the STOPPED/PROBE paths (rc 5/6) were not exercised; only the argument's delivery was.
- No mutation sweep.

VERDICT: CONVERGED
