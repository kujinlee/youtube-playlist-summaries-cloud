Reviewed head: 0248a0ff37cc7c5bb26c2ad47fc491911e1e1f68

# Explain wave 3 checkers plan, round 1, Claude half

Plan: `docs/superpowers/plans/2026-12-26-explain-plugin-wave-3-checkers.md`. The base commit still to be named, and
the facts run once more at it (Gate G0), are known and are not findings.

## Findings

### CL-1 — BLOCKER (C, order) — Task 2 Step 4: "Cut L joins `WAVE3_CUTS` with `check-features.py`"

**What the plan says.** Task 2 adds cut L to `WAVE3_CUTS`. Task 4 Step 2 is the first step that makes the
`check-features.py` suite print a line for a passed case.

**What is true.** `w3_mutations_rule` (`scripts/check-explain-waves.py`) wants each cut's mutation to name a case that
is in `obs["ok"][script]`, the names read by `W3_OK_LINE` (`^  ok     (.+)$`). The suite of `check-features.py` prints
no such line: run here, 132 of 132, exit 0, 0 lines beginning `  ok `. I called the real rule with cut L added for
this script:

- its case in the `ok` set: met;
- with the output the suite gives today: not met, `cut L, check-features.py: not printed as passed: explain wave 3 cut L: …`.

`w3-mutations-grew` is already in `WAVE3_REQUIRED`, so Task 2's pull request is red in step W3-2 and cannot merge.
Task 4 follows Task 2, so the order cannot heal itself.

**Change.** Move "print `  ok     <name>` for each passed case", with case N-F1, from Task 4 to Task 2. (Joining cut L
to `WAVE3_CUTS` only in Task 4 also works, but then nothing holds cut L's mutations until Task 4.)

### CL-2 — MAJOR (D, C) — *What every new mutation entry updates*, last row; Tasks 2 and 3

**What the plan says.** When a cut adds its first entry, "`fetch_w3_mutations` reads the script (today it reads
`(*WAVE3_BASE_COUNTS, W3_INSTRUMENT)`, which holds neither checker)".

**What is true.** That is half of the change. The `ok` names come from `wave3_suites`, which runs only the six scripts
of `WAVE3_BASE_COUNTS`. For any other script the fetch takes `suites.get(rel, (0, ""))`, an empty output, so `ok` is
empty and the rule of CL-1 is red even when the suite prints its names. Task 3 (`check-anchors.py`) meets this whatever
is done for CL-1. The near fix, adding the two checkers to `WAVE3_BASE_COUNTS`, is wrong: `w3-suites-fresh` would then
judge them too, against the page's base, and Review Focus 5 says the page's targets keep their own base and rule.
The rule's self-test world also has to change: its `scripts` tuple is `(*WAVE3_BASE_COUNTS, W3_INSTRUMENT)`.

**Change.** Give this to one task (Task 1, since Tasks 2 and 3 may be built at the same time): `fetch_w3_mutations`
also runs the self-tests of the scripts a cut names that are outside `WAVE3_BASE_COUNTS`, sharing the cached run with
the `…-suite-here` targets; `WAVE3_BASE_COUNTS` is not grown; the fixtures of the rule's cases gain the two scripts.

### CL-3 — MINOR (C, D) — Task 1: "nine targets joined to `WAVE3_TARGETS`, none required yet"

An existing case refuses exactly that state: "explain wave 3: WAVES holds wave 3, its subset and eighteen targets, every
one of them required…" compares `set(WAVE3_REQUIRED) ^ {t.id for t in WAVES[3].targets}` with the empty set, and the
count with 18. It goes red in Task 1 and would stay red until Task 5. The plan does not name it, and Task 6's A8 is
the first case to speak of the whole list. A builder has to weaken it with no instruction.
**Change.** Task 1 says what the case becomes: 27 targets, and the ids not yet required written as a literal set,
which Tasks 2 to 5 shrink and Task 6 empties (A8). If the case is renamed, any mutation entry naming it moves too.

### CL-4 — MINOR (B) — Task 2 Step 1: "L1, L5 (as exit 0 or 2), L7 and L8 fail today"

L5 holds today. I ran today's checker in a world from the shipped template with neither goal-tree file, one area
claimed twice and a well-formed `done:` line: exit 2, one line, `CANNOT RUN — …/docs/goal-threads.md cannot be read
(FileNotFoundError)…`, and the fault not printed. The plan says the same itself (*The three points*, point 3: "today
and with the prototype"). A builder told to see L5 fail first will look for a failure that is not there.
**Change.** Put L5 with L2, L3, L4 and L6, the bounds that hold today, and drop "(as exit 0 or 2)".

### CL-5 — MINOR (D) — Task 5 Step 4 and Tasks 2 and 4: `--mutate --only <script>`

For `gen-features-page.py` the command is refused locally. `check-plan-code.py` (`LOCAL_SWEEP_BUDGET = 600`,
`local_budget_refusal`) refuses when one suite run times (entries + 1) is over 600 s. That is about 12 to 14 s times
131, 1,570 to 1,850 s. For `check-features.py` it is about 6.6 s times 86, near 570 s: allowed, and over twice the page
plan's "No single command over about 270 s". So the step that shows the converted and split cases still kill their entries
cannot be run as written. It matters most for "the page's backlog band lists exactly the rows match_rows places, for
every node", which Task 5 splits: the entry "collect matches the raw cell again instead of calling match_rows" names it.
**Change.** Say that CI's shards on the draft pull request are the observation for these two scripts. Say which half of
the split case keeps the old name, and that the entry must die by that half.

### CL-6 — MINOR (D) — Task 1, target `w3-goal-tree-step`

`Consumes` lists `planted` and `here_tree`, but `planted` can only rewrite or create a file (its edit is text to
text), so it cannot make the three states with a file removed. "Four copies of this repository's `docs`" is also not
enough by itself: `W3_3` is `python3 scripts/check-features.py --goal-tree`, so the script and its imports must be in
the copy. `here_tree` is one cached copy shared by other targets, so a file removed there and not put back harms them.
**Change.** Say it: copies of `here_tree`'s `docs` beside its `scripts`, with the files removed in the copy only; or a
small helper that removes and restores, with a case that the shared tree is whole again after a raise.

### CL-7 — MINOR (D) — File map; Files of Tasks 1 and 6

The map gives `scripts/check-fixture-variation.py` and the docstring counts to Tasks 2 to 5, for "the three scripts".
Tasks 1 and 6 add functions and cases to the instrument, which is under both pins: `check-fixture-variation.py` holds a
per-function list for `check-explain-waves.py`, and the instrument's docstring count (`# 372 cases`) is read by
`check-selftest-counts.py`. Both are steps of CI. *Counts move with cases* also names only three scripts.
**Change.** Tasks 1 to 6 for both, with the instrument named as the fourth script.

### CL-8 — MINOR (D) — Task 1, Interfaces: `need_base` "exists"

It does, but it is tied to the page's base: `need_base` names `WAVE3_BASE` in its message, its default
`wave3_base_present` tests that commit, and `at_base` in `fetch_w3_mutations` reads it. Used as it is for the
`…-suite-here` targets, it would pass while `WAVE3_CHECKERS_BASE` is missing from the history.
**Change.** `need_base` takes the commit as an argument; one case with one base present and the other not.

### CL-9 — MINOR (B) — Task 2 Step 3: "Re-bind the two entries … whose anchor lines the cut touches"

Only one needs it. The entry "G9: main reads the threads file raw…" edits the call `done_problems(nodes, lambda:
read_threads(GOAL_THREADS))`, which the plan says is unchanged. I applied every edit of the list to a prototype of
cut L in memory: each anchor is found once and each result parses. The one true change is "G2: main does not read the
threads file's names", whose anchor holds the line's indentation; whether it breaks depends on how the `if` is written.
**Change.** Name the G2 entry only.

## Held

- **A. Coverage.** Each lettered observation of C1 to C4 has a row in the plan's table, with a task and a target or a
  named person's reading. All nine targets are required by the end of Task 5, and A8 holds that in Task 6. The
  must-run names are fixed by S9: a printed name must be on one of the two lists, so an empty must-run list is red.
- **B. Facts.** Suites here: `check-features` 132, `check-anchors` 38, `gen-features-page` 126, all exit 0. Mutation
  lists 81, 17, 129, 285, equal to their pins; every `expect` of the first three is a printed case name. Seconds
  5.055, 0.092, 12.0, 30.0. Every function listed as consumed exists. In a world, today's `check-features` suite ends
  with `StopIteration`, `gen-features-page` with `KeyError: '0010'`, and `check-anchors` gives 37 of 38. Of the
  situations I ran, red today: 1, 2, 5, 31; green today: 8, 9, 10, 16, 18, 19, 35; as the plan says.
- **C. Order.** `check-plan-task-order.py` finds no forward reference. Apart from CL-1 to CL-3, each target is
  required by the task that first makes it pass, and none of the nine is met before it. `verify-2` has full history.
- **D. Buildable.** Each task names a failing case first and its mutation work; the real-file case names I looked up
  in Tasks 3 to 5 are in their scripts.
- **E. No silent pass.** With a prototype of cut L: the eleven situations above are met; a dangling link at either
  path, an unreadable threads file alone, and both files with the answers file unreadable all exit 2. The summary
  line says what was not checked. `fixture_git.suite_rc` returns 1 when fewer passed than ran, so a real failure never
  exits 4. The cap of one in ten is held by S9 and S10.
- **F. Existing behaviour.** With both files here, cut L as described leaves the two calls and the summary line as
  they are. I found no reader of `check-anchors`' old `✓` line in `scripts/` or the hooks. Converted cases keep names.
- **G. Price.** 1.5 + 2.0 + 0.7 + 2.4 + 1.4 + 0.6 + 0.4 = 9.0; the splits of 4.5 and 1.0 add up; no task is unpriced.
  Floor 120 + 5.1 + 17.2 = 142 s; 14 entries at 30 s = 420 s. CL-2 may add suite runs to `T` unless they are cached.

## Not checked

- **A.** Nothing left out, beyond reading the table against the spec.
- **B.** The other 35 situations by a run of mine; the counts of real-file sites (15, 1 and 7) and the reading of
  each such case; "122 of 126"; most rows of the spec's §3; the source of the ratio 2.11.
- **C.** Merging against the page build's last task, which is not built. No CI run, and no timing (`T`, the 65 s).
- **D.** `--anchors .` and every `--mutate`; which half of the split case in Task 5 kills its entry.
- **E.** The cut N worlds after conversion: there is no code yet. `--goal-tree` was read, not built.
- **F.** The features page before and after Task 5; other gates that read the text of these three scripts.
- **G.** Whether the hours argued per task are right; only their sums.
- By the brief, `check-explain-waves.py --wave 3 --run` was not run, nor `--acceptance`.

VERDICT: NOT CONVERGED
