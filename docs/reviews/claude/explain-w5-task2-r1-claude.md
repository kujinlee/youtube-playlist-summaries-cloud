Reviewed head: f791ecd37322cf7589755c4c05ab939e19513f17

## Findings

### CL1-1 — MAJOR (claim C): when the second rename fails, the fragment is already of the new build, and the run does not say so
Place: `scripts/gen-goals-page.py`, `write_page` (the two `os.replace` calls), the FAILED line of `main`, and the suite case
"... a rename that fails is a failed build that changes nothing and leaves no folder".
Claim: the docstring says "a failed build writes and changes no file".
True instead: `os.replace` made to fail at its second call, run over this repository:
- no earlier pair: rc 1, `FAILED — <dir>/goals.html was not written: [Errno 28] ...`, and `goals.fragment.html` (188670 bytes) is left there alone;
- an earlier pair: rc 1, `... is kept as it was: ...`, `goals.html` is the old one and `goals.fragment.html` is the new one.

The same with a real cause, a page locked by `chflags uchg`: rc 1, `... is kept as it was: [Errno 1] Operation not permitted`,
the page's md5 unchanged, the fragment's changed.

Nothing in the output names the fragment. The same docstring contradicts itself in its next paragraph ("if the second
rename fails, the page is the old one and the next build repairs the pair"). The case fails rename number 1 only.
Reach: small (a locked page, or an I/O error between two renames). It is Major because the docstring and the name of the
case state the opposite of what happens, and the brief asks for exactly this.
Smallest fix: on a failed second rename put the earlier fragment back, or remove the new one where there was none; or say
in the FAILED line that the fragment is of the newer build, and correct the docstring. Add the case for rename number 2.

### CL1-2 — MAJOR (claim G): the three rules are MET on an observation with a field missing
Place: `scripts/check-explain-waves.py`, `_w5_build_faults`, `_w5_wrote_faults`, `w5_print_out_rule`, and `_wrote_faults`, which they use.
Claim: the plan's Review Focus 3: "each rule must be NOT MET on an observation with a field missing".
True instead: one key removed at a time from a good observation written by hand; still MET without:
- `w5-plain-builds`, `w5-smallest-data-file`: `home` (the clause "no new file under home"), `page` (the clause "in the page root"), `calls`, `before` (on a run that is to have no earlier page), `wrote` (not its clause);
- `w5-print-out`: `home` and `wrote` of the two `--print-out` runs (the clause "writes nothing"), `calls`, and `page`, `before`, `wrote` of the plain run.

No fetch of today leaves one of these out, so there is no wrong MET now; a later change of `w4_run` or `written_by_run` would open it.
Smallest fix: one helper that answers "not read: <key>" for a run without `home`, `wrote`, `calls`, `page` or `before`, used by the three rules, with one case.

### CL1-3 — MINOR (claims A, C): with no composer, or one that will not load, the plain command ends in a traceback
Place: `scripts/gen-goals-page.py`, `main`: only `SystemExit` is caught around `default_out()`.
Evidence: `scripts/brief-compose.py` removed, plain command: a traceback ending `FileNotFoundError: ... brief-compose.py`, rc 1.
A composer that raises: a traceback too. With the composer removed, the generator of 349715f32 said
`FAILED — brief-compose did not write ...`, rc 1, no traceback.
The case "a composer that will not load ... is a failed build and no traceback" passes `--out=~/g.html`, which skips that road.
The features page does the same, so the fault came with the model.
Smallest fix: catch `Exception` there too and print one FAILED line, and run that case without `--out` as well.

### CL1-4 — MINOR (claim D): the writing of the pair is copied, not called
Place: `scripts/gen-goals-page.py`, `_folder_locked`, `_compose`, `_seed_retry`, `write_page`.
They are close copies of the four in `scripts/gen-features-page.py` (lines 1406-1480), and goal-tree.py and gen-backlog-page.py
have their own. The rules themselves are not copied: `served_root`, `seed_retry` and `has_tray` are called from
`scripts/brief-compose.py`. The plan names the features page "as the model to follow", so the builder did what was
asked; CL1-3 is what the copying carried over.
Smallest fix: none in this task; one shared writer is its own piece of work.

## Held

- **A.** `check-explain-waves.py --wave 5 --run --only <id> --require <id>`, scratch HOME: `w5-plain-builds` MET (five start
  states, 4 nodes), `w5-smallest-data-file` MET, `w5-print-out` MET, each rc 0; the scratch HOME stayed empty.
- **B.** The scripts of 349715f32 and of the head over the same docs, variable unset, one scratch HOME, an earlier page there:
  the same file `<home>/explainers/goals.html`; page and fragment differ in the line with the build time only (equal md5 once
  that stamp is replaced). The old generator refused when no page was there; the new one builds it, as intended.
- **C.** No features.md, no goal-threads.md, both: the words of W1, rc 2, for the plain command, `--out` and `--fragment-only`.
  A page root that does not exist or is a file: `served_root`'s words, rc 1, also for `--print-out`; an existing one
  given as a relative path or with `~` builds in the right place. For the refusals, no file was made or changed in any of them. Except CL1-1 and CL1-3.
- **D.** See CL1-4: no second copy of the page-root or the first-page rule. The link rule is not touched in this task.
- **E.** Whole suites with a scratch HOME: gen-goals-page 136/136, explainer-serve 579/579, regen-pages 179/179, each with the
  variable unset and set; check-explain-waves 539/539 with it set. Every scratch home and page root was empty after each. By
  reading, `_run_in` of the goals suite sets HOME and removes the variable before each `main()`. Then the accident
  itself: the generator with the `return` of `--print-out` removed, and the runner's suite over it: 177/179, two named
  cases red, and a `goals.html` put beforehand in the scratch `<HOME>/explainers` was not changed. That suite gives its
  children a fixture home. The 24 mutations run below left their scratch HOME empty too.
- **F.** By reading, and by the 579 and 179 cases: each case that used `goals` as the page outside the page root now uses
  `zz-other`, which no generator owns, so it still separates the two folders. No script or hook left names the old fixed folder.
- **G.** By reading and by the suite's rows, each NOT MET row of the plan has its own observation. `rc`, `out`, `at`/`after`,
  `nodes`, `runs`, `data`, `bare`, and the cards and boxes of a build, are refused when missing. Except CL1-2. No check was
  found that passes what 349715f32 refused, but the absent data file, which the spec asks for.
- **H.** Run, each killed by the case it names: the 16 new mutations of gen-goals-page, the one of regen-pages, and the new one
  and the two re-bound ones of explainer-serve; 4 of the 24 of check-explain-waves
  (a run not made, a file under the home folder, the plain run's own page, one question box counted on any page).
  What the real `--print-out` case cannot see, its three neighbours being cut to a short text: whether a neighbour's real
  page (its links, its question box) changes the goals build, and that the box can be lifted from a real page
  instead of the seed. Only the three targets, which CI runs for real, see that.
- **I.** `check-plan-code.py --anchors .` ok; `check-sweep-growth.py` OK, covered by the allowance; entries equal pins (69, 337,
  104, 470); stated case counts equal the suites' (136, 579, 179, 539); the W5-2 list in ci.yml equals `WAVE5_REQUIRED`; the
  spend row is there and the five boxes are ticked.

## Not checked

- **E.** check-explain-waves' suite with the variable unset. Writes that go outside both HOME and the page root were not traced.
- **F.** `/goals` answering 200 from a server started by hand; only the suite's own servers were used.
- **G.** That a world that cannot be built is told as NOT RUN: read, not trialled.
- **H.** The other 20 new mutations of check-explain-waves. For those run, that the named case went red was checked, not
  each value it printed.
- **I.** The start and end time in the spend row, and the seconds of the growth row beyond that check's own answer.

VERDICT: NOT CONVERGED
