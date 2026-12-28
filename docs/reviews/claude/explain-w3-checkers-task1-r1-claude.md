Reviewed head: 6c48beddef0731d09f75edc11b7d7c1d06591706

# Explain wave 3 checkers, Task 1 — round 1, Claude half

Subject: `git diff e2c204e3a..6c48bedde`. All code references are to `scripts/check-explain-waves.py`.
"Accepted" below means: the real rule function, loaded from this head, returned `True` for the observation named.

## Findings

### CL-1 — BLOCKER — `w3_suite_world_rule` (4227): exit 4 is accepted without its count, and the tally is never read

**Claim refuted:** A, for the three `…-suite-world` targets.
C3 (c) says "the instrument's rule for exit 4 is that of waves 1 and 2 [F50]". That rule is `suites_fresh_rule` (1762):
the `<k> cases NOT RUN` line must be there and must equal the number of names. C3 (b) says all that ran passed.

**True instead.** The new rule reads neither the count line nor the tally. Accepted, each from an otherwise good output:
- exit 4 with no `<k> cases NOT RUN` line;
- exit 4 with one name and `9 cases NOT RUN`;
- the tally `36/37 self-test cases passed`, and no tally at all;
- a failure printed as `  ✗ case 5: got 1 want 2`, and a traceback that is indented (only column 0 is read).

So one suite output can be refused by waves 1 and 2 and read MET here. The plan's Task 1 lists `NR_COUNT` and
`PASS_LINE_RE` under "Consumes"; the new rules use neither.

**Fix.** On exit 4 require exactly one `NR_COUNT` line equal to the number of names (share the check with
`suites_fresh_rule`). Require a tally `n/n`, read from the line that has it, with the meaning Tasks 3 to 5 will give `n`
when cases are NOT RUN; settle that meaning in the plan first. Add each output above to the S8 case.

### CL-2 — MAJOR — `suite_seen` (4205): the world's own audit log counts as a file the suite left, so no suite-world target can ever be met

**Claim refuted:** B, "the files the world gains".
`suite_seen` lists `world.root` before the world's first process. That process makes `hook/audit.jsonl`: `mkt_isolate`'s
`sitecustomize` opens it at every Python start (`mkt_isolate.py:82`), and `build_world` does not create it.

**Evidence.** I put a correct stand-in for `check-anchors.py` in a real `wave3_world` tree and ran it through the real
`suite_seen` and rule, with a list that fits it:

| Stand-in | First run in the world | Second run, same world |
|---|---|---|
| exit 4, one NOT RUN name, right count | NOT MET, `a file more: world/hook/audit.jsonl` | MET |
| exit 0, empty list | NOT MET, `a file more: world/hook/audit.jsonl` | MET |

The real fetch makes a fresh world each time, so all three targets hit it. The same path is the whole before/after
difference in all three real runs at this head. The suite is green because its cases use stand-in worlds. Spec F80
lists the tree only, so it does not show this file.

**Fix.** Set aside exactly `world/hook/audit.jsonl` (`mkt_isolate.AUDIT_LOG`), not the whole `hook` folder. Add a case
over a real `wave3_world` with a conforming suite, expecting MET.

### CL-3 — BLOCKER — `w3_suite_world_rule` (4227), `w3_suite_here_rule` (4254): a case printed twice hides a lost case

**Claim refuted:** A, "a case that runs twice".
Both rules compare names as sets but count printed lines as a list.

**Evidence.** For `check-anchors.py` (base 38 cases), one name printed twice, the two lists holding 37 distinct names and
`written` 38: accepted in the world and here, with the text `38 cases, … each on one list`. So a case is gone, C4 (a)
"no fewer cases" is broken, and both targets read MET. It needs lists written from the shorter set, which is what a
change that loses a case would write.

**Fix.** Refuse a repeated name in the printed cases and in the lists, naming it, and count distinct names in the
comparison with the base. The three suites print or pass 127, 132 and 38 cases today; the page suite's 127 names are all
distinct, so nothing right is refused there. The other two print no names yet.

### CL-4 — BLOCKER — `w3_goal_tree_step_rule` (4285): MET with a CI step that never runs or cannot fail

**Claim refuted:** A, for C4 (c) "A new CI step runs one command".
The rule asks only `pin_red`, which finds the `run:` text. A step with `if: false`, and one with
`continue-on-error: true`, were each accepted. `step_excused` (4688) exists for this and the self-test applies it to W3-1 and W3-2,
but not to W3-3. The plan's Task 2 adds only the `pin_red` case for W3-3 and never mentions `step_excused`, so nothing
later closes it.

**Fix.** In the rule: `said += [f"its step is excused by `{k}`" for k in step_excused(obs["workflow"], W3_3)]`, and two
more observations in S6.

### CL-5 — MAJOR — `w3_situations_rule` (4168), `w3_goal_tree_step_rule` (4285), `w3_no_goal_tree_rule` (4030): a crash passes as the checker's own answer

**Claim refuted:** A, "words found in the wrong place of the output (a path, a traceback)".
An uncaught Python error exits 1, and its traceback often holds the word looked for. Accepted:
- rows 2 and 3 as `KeyError: 'onboarding'` and `KeyError: 'billing'` tracebacks, exit 1;
- the three gone-file states of the step as raw `FileNotFoundError` tracebacks, exit 1, whose path names the file. This
  is what a `--goal-tree` with no refusal of its own would do;
- `w3-no-goal-tree` on exit 0 with a traceback and `[FAIL]` lines beside the summary line.

I grade it MAJOR, not BLOCKER: the exit code and the word, which are all C2 and C4 (c) spell out, are there.

**Fix.** Refuse any output with a `Traceback (most recent call last)` line, at any indent, in all three rules. For the
gone-file states also ask for a `CANNOT RUN` line and exit 2, which is what the plan's Task 2 (L7) promises.

### CL-6 — MINOR — `w3_suite_here_rule` (4254): exit 0 is believed over the output

Accepted on exit 0: a `[FAIL]` line with the tally `38/39`, and a `NOT RUN: zz — why` line. C3 (f) and C4 (a) speak of
the suite here running every case. The older `w3_suites_rule` does read the tally (`_passed`).
**Fix.** Ask for `_passed(out)` equal to the cases printed, no `[FAIL]` line and no `NOT RUN: ` line.

### CL-7 — MINOR — self-test, S9/S10: the `written` check of the "here" rule has no case

With `if len(printed) != own["written"]:` replaced by `if False:`, all 17 new cases still pass. This is the one check
that ties `written` to the output here. The 19 other conditions I severed each turned a case red.
**Fix.** Add to S10 an observation where only `written` is off by one. It comes with CL-3's cases.

### CL-8 — MINOR — `scripts/mutations/check-explain-waves.json`: several lettered observations have no mutation

The plan's Step 4 asks for one entry per lettered observation a rule holds. None exists for: the wanted words of C2, the
must-run names (C3 b), a `[FAIL]` or Traceback line, a listed name not printed, a file gone (C3 e), the step pin
(C4 c), or C1's `no goal tree` words. The cases do catch each today (see CL-7); the manifest does not keep them so.
**Fix.** Add them with the entries CL-1, CL-3 and CL-4 need, and raise the pin and the growth row to match.

## Behaviours C1 to C4 need that S1 to S16 do not name

1. Exit 4 carries a count line that equals its names (CL-1).
2. The suite's tally says every case that ran passed, in the world and here (CL-1, CL-6).
3. No case name is printed twice or listed twice (CL-3).
4. A conforming suite in a REAL world is MET; every S7 world is a stand-in (CL-2).
5. The goal-tree step is not excused (CL-4).
6. A refusal is the checker's own line, not a crash (CL-5).
7. `written` equals what is printed here (CL-7).

## Held

- **A, in part.** Refused as they should be: a NOT RUN line doubled with a must-run name missing, a NOT RUN name off its
  list, `14 nodes` for 4, two summary lines, a file more or gone.
- **B, for the cut-L targets.** I patched a staged `check-features.py` with a small version of the plan's Task 2.
  `w3-no-goal-tree` read MET, and `w3-checker-situations` read MET on all 46 rows. `w3-goal-tree-step` was red only for
  the CI step not yet written. Names holding ` — ` are read right (longest listed name). For suites, B fails on CL-2.
- **C.** Each row's recipe, exit code and words agree with the spec's table and the plan's two rows. In a real run
  exactly rows 1-6, 27, 29, 31, 33 and 45 were red; the other 35 were green, each by the last line its row is about.
- **D.** An edit that changes nothing, a lost file, a suite with no output and an absent base commit each end as NOT RUN
  naming it. A missing manifest is caught by the runner, which prints the file named in the exception.
- **E.** The two checkers are compared with `WAVE3_CHECKERS_BASE` and the rest with `WAVE3_BASE`; severing that turns two
  cases red. Each suite runs once a run. I found no weakening of the eighteen required targets in the diff. The one
  changed `expect` follows its case's new name.
- **F.** `14e28cef8` is an ancestor of `origin/master`. Its mutation lists hold 129, 81 and 17. The three scripts are
  unchanged since, and their suites run here print 127/127, 132/132 and 38/38.
- **G.** The step's fetch uses its own copy (severing it turns a case red). Situations each have their own copy. After
  six fetches the temporary folder held nothing new and the worktree was unchanged.
- **H.** The suite passes, 389/389. Of 20 conditions severed one at a time over the new cases, 19 went red; the other is
  CL-7.
- **I.** 285 + 18 = 303 entries, the pin is 303, and 18 x 30 s = 540 s. `check-plan-code.py --anchors .` and
  `check-fixture-variation.py` pass.
- **J.** `eb246b698` changes the section 3 account and F84's value (126 to 127), and the plan's base commit and counts.
  The 42 rows add up in both versions. No demand, choice, price or done item moved.

## Not checked

- **A/B:** the three suites as Tasks 3 to 6 will leave them. Only stand-ins were run in the world.
- **E:** `--wave 3 --run` whole, so the eighteen were judged by reading and by their cases, not by a full run.
- **I:** the new mutations were not run through the harness (forbidden here); I read them and severed the code myself.
  30 s an entry was taken as the house figure, not measured.
- **J:** the 41 rows said to have held were not all re-run; F84 and the counts were.
- `check-selftest-counts.py` was stopped after about 200 s with no result: treat it as NOT RUN.

VERDICT: NOT CONVERGED
