Reviewed head: 1f0071abc2bb71e84bbb5875116eea07404de832

Subject: `git diff c0e302e7e HEAD -- scripts .github`, Task 3 of the wave 3 checkers plan. Round 3, the Claude half, alone. Everything was run in a scratch copy, with HOME set inside it, unless a line says otherwise.

## Findings

### CL3-1 (MINOR): five mutations of the wave 3 rules turn more than the case they name red

- **Where:** `scripts/mutations/check-explain-waves.json`, entries 290, 291, 296, 314 and 316 (counted from 0). All five name the case "a suite in the world is MET on exit 4 ...", which the round 1 fold changed.
- **Claim refuted (A):** each entry whose `expect` names a changed case turns exactly that case red.
- **What is true:** the named case goes red in all five, for the reason the entry's name gives. Other cases go red too:

  | Entry | What it removes | Red cases | The others |
  |---|---|---|---|
  | 290 | a NOT RUN case off its list is named | 2 | the `<k> cases NOT RUN` case |
  | 291 | a name is matched whole, not cut at its dash | 6 | last line, `<k> cases NOT RUN`, failure lines, printed twice, the real world |
  | 296 | a file left behind is named | 2 | the real world |
  | 314 | a `[FAIL]` line is a failure | 2 | the "suite here is NOT MET" case |
  | 316 | a traceback is named | 3 | failure lines, the "suite here is NOT MET" case |

- **Effect:** none on a suite's result, and the sweep still counts each as killed by the case it names. The entry alone does not show that the named case is the only guard.
- **Fix:** none needed in the code. Either accept it (several cases share one reader, `_suite_read`), or give `expect` the list of cases.
- **Caused by an earlier fix:** no. The manifest is byte-identical at c0e302e7e. There 290, 291, 314 and 316 also turn the same extra cases red; for 296 that comparison is not possible, because its extra case was already red in my partial copy of that commit.

## Held

**A. The mutations.**
- `check-anchors.json`: the control passes 40/40. All 21 entries exit 1 with the named case red. For the 4 new ones (17 to 20) I read every red line: one case each, 39/40, and the value printed is the one the entry's name describes.
- `check-explain-waves.json`: 15 entries name a changed case: 290 to 296, 309, 310, 314, 316, 320, 323, 325, 337. The named case went red in all 15, and the value it got shows the removed check. Ten turn only that case red; the other five are CL3-1.
- How they ran: the control and 290 to 292 ran as the whole self-test (control 404/404). All 15 also ran against the 31 cases of `_w3_checker_cases` alone, with a clean control. The two ways agree on 290 to 292.

**B. NOT RUN outside this repository.**
- In a folder with only `scripts/*.py`: 39/39, one `NOT RUN` line with a true reason (no `docs/marketplace/components.json`), `1 cases NOT RUN`, exit 4. The case is not in the passed count.
- The same holds when that folder has its own `docs/backlog-page.json` of another shape.
- A trace of file opens shows `docs/backlog-page.json` opened here and not there. No other repository data file is opened in either run.
- Here, with the data file gone: `[FAIL]`, 39/40, exit 1. With the marker file gone: NOT RUN, exit 4, so the plain self-test step fails.
- Here, a case made NOT RUN: exit 4, and `w3-anchors-suite-here` is NOT MET.

**C. Real edits of check-anchors.py.** 21 edits, each judged by the two real fetches and rules. The unedited control reads MET on both; every edit turned at least one target NOT MET.
- Both NOT MET: a case that fails, is renamed, is dropped, is added, is added as NOT RUN, is added and fails, or is NOT RUN here; the data file's case dropped, renamed or run twice; the suite returning early or raising; a failure tallied as a pass.
- Only the world NOT MET, as it should be: a case dropped, NOT RUN, or added in the world only; the data file's case dropped there; the NOT RUN count not reported.
- Only here NOT MET, as it should be: a case dropped here only, including the data file's.
- `--wave 3 --run --only` with the two ids, unedited: 2 met, exit 0.

**D. The CI step.** W3-2 names 23 ids, each once, equal to `WAVE3_REQUIRED`; the 4 targets left out are exactly `W3_NOT_YET_REQUIRED`. Task 2's three and Task 3's two are there. `pin_red` is empty for W3-1, W3-2 and W3-3, and no `if` or `continue-on-error` excuses W3-2. By name, run, if and continue-on-error lines, the merge 837b09786 lost nothing from either parent; against its Task 2 parent only the W3-2 list grew.

**E. The numbers.** Pins 21 and 338 equal the manifests. Docstrings 40 and 404 equal the runs. The growth row covers 4 x 0.092 s = 0.368 s with 1 s; `check-sweep-growth.py --base c0e302e7e` says 0.4 s, covered. `check-plan-code.py --anchors .` passes.

## Not checked

- `check-selftest-counts.py` did not finish. It runs every suite and passed my time limit, so I stopped it. The two counts above come from the suites themselves.
- The whole `--wave 3 --run`, and the other 21 targets of W3-2: the brief forbids the run without `--only`.
- The other 323 entries of `check-explain-waves.json`: none names a changed case.
- Whether 293 to 296, 309, 310, 314, 316, 320, 323, 325 and 337 turn a case outside `_w3_checker_cases` red.
- The trace in B sees opens and folder listings, not a test that a file exists.
- Two commands passed the brief's limit and were moved to the background: the whole-suite mutation run (232 s of work, then finished) and `check-selftest-counts.py` (stopped by pid).

VERDICT: CONVERGED
