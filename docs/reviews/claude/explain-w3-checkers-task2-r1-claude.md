Reviewed head: 273206dd777de7f3f4c3880f8b002f621f734445

Subject: explain-w3-checkers-task2, round 1, the Claude half. Change: `git diff aec079aa6..273206dd7`.
"World" below means a scratch folder outside the repository holding a copy of `scripts/*.py` and a small `docs/`
(one node, one backlog row). "Old" means `check-features.py` as it is at aec079aa6, run in the same world.

## Findings

No Blocker. No Major. Three Minors.

### CL-1 — MINOR — `scripts/check-features.py`, `main`: a misspelt `--goal-tree` is a plain run, and a plain run now passes with neither file

- **Claim:** D, "unknown or misspelt flags".
- **What is true:** the flag is read by `"--goal-tree" in sys.argv`, and no other argument is looked at. In a world with
  neither goal-tree file:
  - `--goal-tree`: rc 2, naming both files.
  - `--goaltree`: rc 0, the ordinary answer line.
  - `--goal-tree=1`: rc 0, the ordinary answer line.
  - In the repository, `--goal-tre`: rc 0.
- **Why it matters more than before:** the old script ignored unknown arguments too, but it refused when the files were
  missing. Now the person who asked for the strict run gets exit 0. The answer line does still say that no goal tree is kept.
- **Why only Minor:** CI is not weakened. The exact command in `ci.yml` is held by the case `pin W3-3` and by the target
  `w3-goal-tree-step`, so a misspelling there is red.
- **Fix:** refuse an argument that is neither `--self-test` nor `--goal-tree` with `CANNOT RUN — unknown argument …`,
  exit 2, with one case. First check what arguments the callers pass. Filing it is enough.

### CL-2 — MINOR — `.github/workflows/ci.yml`, the comment of step W3-2: "It holds every target of wave 3" is false

- **Claim:** E, the text around the wave-3 check is true.
- **What is true:** wave 3 has 27 targets and the list holds 21. The six in `W3_NOT_YET_REQUIRED` (three `…-suite-world`,
  three `…-suite-here`) are outside it. `check-explain-waves.py` says it correctly above `WAVE3_REQUIRED`: "every
  target of wave 3 but `W3_NOT_YET_REQUIRED`".
- **Scope:** the sentence has been false since Task 1, and this change does not edit it. It does edit the `run:` line of
  the same step. The new W3-3 step's own comment is true.
- **Fix:** add "but the ones in `W3_NOT_YET_REQUIRED`" to the comment.

### CL-3 — MINOR — `.github/workflows/ci.yml`, `timeout-minutes: 15` of W3-2: the plan's step "Read `T` … set the cap" is still owed

- **Claim:** J, a departure from the plan.
- **What is true:** Task 2's Register step tells the builder to read the step's duration `T` from this pull request's own
  CI run and set the cap to 1.25 x `T` + 240 s. The comment still says "No run is measured yet: 15 min is a start value",
  and this change adds three required targets to that step. The step cannot be done before the pull request has a run, so
  this is owed work, not a mistake in the code.
- **Fix:** after the first CI run, set the cap and replace the sentence, or record why it stays.

## Held

- **A.** Neither file, sound tree: rc 0, one line on stdout, empty stderr. The line ends "no goal tree is kept here
  (neither docs/goal-threads.md nor docs/goal-tree-answers.json exists), so its names were not checked". Both files: exit
  code, stdout and stderr equal to the old script's for one passing world and six faulting ones (unclaimed area, bad
  state, `done:` line, unknown goal name, duplicate node, answers not JSON). Only one of the two: rc 2 naming the
  missing one, equal to the old output, both ways round.
- **B.** Tried a dangling link, a link to itself, a folder, an unreadable file and an empty file, at each path, alone
  and beside a sound other file: 20 worlds, plain and with the flag. 19 give rc 2 both ways. The one pass is an empty
  threads file beside a sound answers file, which the spec's table allows and which is not reported as "no goal tree".
  None said "no goal tree", none gave a traceback. `docs` as a link to a folder behaves like a folder. By reading: a
  file that vanishes after the test reaches the reader, which refuses; a file that appears after the test is missed
  only by that one run.
- **C.** A `done:` line with neither file: rc 2 naming `goal-threads.md`; `done_problems` stays outside the new
  condition. Only the threads-name and answers-key checks are skipped. The other checks still fail a tree with no
  goal tree.
- **D.** The flag is read first: with a tree that has no node and no goal-tree files, the refusal is about the goal-tree
  files. It names every missing file on one line, rc 2. The two existence tests differ on dangling links (missing for
  the flag, kept for `goal_tree_kept`), but both roads refuse. Whatever `exists` sees, `lexists` sees, so the
  difference cannot turn into a pass. Exception on misspellings: CL-1.
- **E.** The step is in job `verify-2`, which has no `if`, path filter or `continue-on-error`; the aggregate `verify`
  needs both halves. By reading, deleting or moving either file is red: it already stops W3-2, a step before W3-3, so the
  job fails there and W3-3 does not get to run. That is red, not hidden. Exception on the text: CL-2.
- **F.** With both files kept the output is unchanged, so readers of the plain run see what they saw. The new `ok` lines are
  not read as failures: the mutation harness takes only lines that start `[FAIL] `. `gates-for-pr.py --self-test`
  108/108, `pre-ci-gates.py --self-test` 114/114, `check-main-drivable.py` and `check-fixture-variation.py` OK.
- **G.** `--only w3-no-goal-tree,w3-checker-situations,w3-goal-tree-step,w3-checkers-here`: 4 met, 0 not met, 0 not run.
  Reading the rules: the step target checks the workflow pin, that the step is not excused, and four states by exit
  code and by the files named. The situations target drives its 46 rows. The three ids are in both `WAVE3_REQUIRED` and
  the `--require` line. The `fetched_names` fixture gained both checkers and still tests what its case names. The
  dynamic run of `w3-mutations-grew` is under *Not checked*; its facts (81 entries to 94, each new entry naming a printed
  case) I confirmed by hand.
- **H.** Suite here: rc 0, 143/143. N-F1 and L1 to L10 are each about behaviour the 13 mutations remove (see I). L8
  removes `done:` lines from its copy, so an ordinary finished goal in `docs/features.md` does not turn it red. One
  edge: the pattern needs a line end, so a `done:` line that is the file's last and has no newline would survive.
  The file has no `done:` line today.
- **I.** I applied each of the 13 new mutations and the re-anchored "G2: main does not read the threads file's names" by
  hand in a scratch copy. Each edit matches once, each gives rc 1, each turns red the case it names. L8 dies only
  together with L1; no mutation is held by L8 alone. `--anchors .`: every anchor resolves once. The pin is 94.
  13 x 5.055 s = 65.7 s, and `check-sweep-growth.py --base aec079aa6` accepts the 66 s row.
- **J.** Choices the plan did not settle, or departures, all acceptable:
  1. 13 mutations and 66 s, where the plan expected five and about 25 s. Each covers a different part of the change.
  2. `_report_case` moved to module level with a tally list, so that N-F1 can drive it.
  3. L8 reads the live specs, plans and ADR folders with the edited tree copy.
  4. L7 has a further input, a tree with no node, which proves the flag is read first.
  5. On a faulting run the "no goal tree" sentence is a `note — ` line on stderr after the faults.
  6. The situations target does not require that note; the plan says so. The suite's own cases hold it.

## Not checked

- **A, B, C, D:** the two race windows of B were read, not produced. No old/new comparison on Linux.
- **E:** no CI run was observed. I did not delete a goal-tree file and run W3-2 to its end; the claim rests on reading
  its fetch.
- **F:** `gen-features-page.py`, `gen-goals-page.py`, `goal-tree.py` and the regeneration hooks were not run end to end.
  `check-plan-code.py --self-test` was not run (no `node_modules` here). `check-selftest-counts.py` ran, but could not
  run three other scripts for the same reason.
- **G:** `--only w3-mutations-grew` did not finish in the 260 s I allowed, on a machine other agents were using; I
  stopped it. Treat it as NOT RUN. `check-explain-waves.py --self-test` (404 cases) was not run.
- **H:** each case was not severed on its own beyond the 14 mutations of I.
- **I:** the harness itself (`--mutate`) was not run, by rule. The 80 older entries were checked for their anchors only.
- **J:** nothing left out.

VERDICT: CONVERGED
