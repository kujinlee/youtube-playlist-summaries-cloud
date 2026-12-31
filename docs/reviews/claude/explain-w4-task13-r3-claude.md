Reviewed head: 974499be6c194e93e08579f3125663430af6d736

## Findings

### CL3-1 (Minor, claims C and E): the plan's own table of cuts is still the incomplete one
Place: `docs/superpowers/plans/2026-12-29-explain-plugin-wave-4.md:1157-1159`.
Claim: nothing that round 1 refuted is still promised in the plan.
What is true: `git diff 99e838209..HEAD --stat -- docs/superpowers` prints nothing: no repair touched the plan. It still says
"`WAVE4_CUTS`, written whole here" with cut 2 without `brief-compose.py`, cut 3 without `gen-backlog-page.py` and
`goal-tree.py`, cut 4 without `gen-features-page.py` and `regen-pages.py`, and cut 6 without `gen-features-page.py`. Round 1
refuted that list; the script has the full one. Only the words are wrong: no gate reads them.
Smallest fix: one line under Task 13 of the plan: `WAVE4_CUTS` in the script replaces this list.


## Held

Every run below was in a scratch clone at 974499be6 with a scratch HOME, not in this worktree.

- **A.** Unbroken, the real targets (`--wave 4 --run --only w4-clone-runner,w4-clone-command`) are both MET, with 45 goals. Four breaks, each
  committed in the clone, are NOT MET in both targets (rc 1), for the reason that fits the break:
  the part on what waits on the owner left out ("the page lacks the part on what waits on the owner"); the refusing command writes the page
  ("the page: the command that refused wrote it"); the named runner exits 0 and writes nothing ("the page: no page"); the ids of
  `shared-dig-deeper` (`####`) and `feature-map` (`#####`) dropped ("the page lacks 2 of 45 goals: goal-shared-dig-deeper, goal-feature-map").
  A right page with nothing waiting keeps a line with words in it ("Needs you — nothing"), so it is not NOT MET (read in the renderer, and that
  markup put through the rule's expression). `check-features.py` allows only plain slugs, so no goal id needs escaping (read).
- **B.** All nine real suites pass alone, and the rule on their recorded output is MET (3147 cases). For each of the nine: the tally cut, half
  the output, one case lost, n-1 of n, a failed line, a skipped line, a NOT RUN line, text around or after the tally, and rc 1, 2 or none are
  NOT MET. A line `CANNOT RUN — ... NOT RUN` at column 0 above a full, correct tally with rc 0 stays MET: that is by design, and the count of
  cases still catches a lost one. `wave1_suite_rule` with its defaults against the one at 7ed1d7942: 0 differences in 60000 random inputs
  (369 of them MET). That is a sample, not every input.
- **C.** Each product script that a cut's commit edited in `git log 024d25dbc..HEAD` is in `WAVE4_CUTS` under that cut. The nine base counts are
  the counts the suites' docstrings state at 024d25dbc. `w4-mutations-grew` is MET.
- **D.** All 19 new or changed mutations were applied one at a time: the case each names went red, with a value that fits its name. The 14 of
  `check-explain-waves.py` were run against their group of cases, the 5 product ones against their whole suite. The renamed cases keep what they
  check (diff read); the goal-tree one now checks two words. All 136 names of gen-features-page.py in `W3_SUITE_LISTS` are printed by it.
  `check-plan-code.py --anchors .` is clean (126 manifests, 11550 entries).
- **E.** Apart from CL3-1: the bounds in the docstrings and in the MET line agree with the code; P8 of the spec promises nothing that round 1
  refuted; the arithmetic of the ci.yml comment is right.
- **F.** In a `--depth 1` clone both targets are NOT RUN, and with `--require` the command exits 2.
- **G.** `failure_path_flags` gives 25 lines for this diff, 24 in `scripts/check-explain-waves.py` and 1 in `scripts/regen-pages.py`. Each is
  "not a loosening":
  - `wave1_suite_rule` (3 lines): same answers with the defaults (B).
  - `_w4_git` (6 lines): two functions of one name became one. The later one already replaced the earlier at 7ed1d7942, and both raise NotRun.
  - the cases of `w4-suites-here` and its docstring (12 lines): nine suites are now asked for, which is stricter.
  - the clone cases (3 lines): widened.
  - regen-pages (1 line): a case renamed, its body unchanged.
  - `.github/workflows/ci.yml`: the time limit goes from 23 to 25 minutes and the `--require` list is unchanged: not a loosening.

## Not checked

- B: the nine suites at 024d25dbc were not run; the base counts were compared with the docstrings there.
- D: CI's own sweep was not run (`--mutate` is not allowed here); the 14 instrument mutations were not run against the whole 517-case self-test.
- D: the names of `check-anchors.py` and `check-features.py` in `W3_SUITE_LISTS` were not compared; this diff does not concern them.
- E: whether 25 minutes is enough on CI's machine.

VERDICT: CONVERGED
