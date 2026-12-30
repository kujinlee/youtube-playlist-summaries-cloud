Reviewed head: 40b89c743f34679d9b908b7b5f742f6b8e5a38d3

Explain wave 4, Task 1, review round 1, Claude half. Diff `024d25dbc..40b89c743`. No code was changed.

## Findings

### CL-1 (MINOR): the case that lists every group of cases does not know the new group, and runs it for real

- **Where:** `scripts/check-explain-waves.py`, `groups_run` inside `_harness_cases`; case `backlog #1107: the four parts hold every group of cases, each once`.
- **Claim refuted:** claims I and J: that the new part is held by the suite's structure as the other groups are.
- **What is true:** this change adds the group `_self_test_wave4` to `_suite_parts()["wave3"]`, but not to the two hand-written lists of that case (`names` and the expected value). The case says it holds "every group of cases"; it holds eight of nine.
- **Evidence** (the module executed in memory, with the real file's text and one edit, only `_harness_cases` run):

  | Text | This case | Calls of the real `_self_test_wave4` inside it |
  |---|---|---|
  | as committed | green | 1 |
  | the wave 4 group dropped from `_suite_parts` | **green** | 0 |
  | the wave 3 group dropped | red | 0 |

  The middle row should be red. The first row shows a side effect: `groups_run` replaces each group it knows by a stub, so the unlisted group runs for real inside the `tray` part, reading `ci.yml` and the map. Its case results are thrown away there.
- **Why not MAJOR:** the drop is still caught elsewhere. By reading, `_self_test_whole` compares the number of cases with the docstring's count, so 435 against 437 is `CANNOT RUN`, exit 2; `check-selftest-counts.py` compares the same number.
- **Fix:** add `"_self_test_wave4"` to `names` and to the expected list, in sorted order (after `_self_test_wave3`). No count moves.

### CL-2 (MINOR): the task's spend-log lines are absent

- **Where:** `docs/marketplace/spend-log.md`, not in the diff.
- **Claim refuted:** claim J: that the listed choices are the only departures from the plan.
- **What is true:** the plan's Global Constraints say each task appends its measured agent minutes to a new section `Wave 4 (goal tree)`, and the File map says "the spend log, every task". `grep "Wave 4" docs/marketplace/spend-log.md` finds nothing. Task 1's own `Files` list omits the file, so the plan is not consistent with itself here.
- **Fix:** add the section with Task 1's lines before the merge, when the review minutes are known.

## Held

- **A.** The closure command prints `0 gaps`, exit 0. The 24 ids are wave 3's 14 in order, then the ten in alphabetical order. Each of the 24 was dropped in turn from a scratch map: all 24 runs exit 1. 23 print a gap that names the dropped file; without `skill-explain-topic` the run is `REFUSED`. So none is unneeded by the closure's own rule, and none can go missing silently. The `unresolved:` lines for the ten were listed and the literal sibling names read by `grep`: every sibling named in `goal-tree.py`, `session-state.py`, `gen-work-lines.py`, `agent-watchdog.py`, `backlog_status.py`, `gen-status-ask-page.py`, `check-goal-status.py` and `check-reference-namespace.py` that the search showed is in the subset. `suite-stop` belongs to package `ci-layer` and is `shared_with` comprehensibility, which the loader allows.
  - Bound: the closure sees loads and runs, not data files or names in text. `regen-pages.py` is named in `goal-tree.py` and is outside the subset; the plan knows this and gives it to later cuts.
- **B.** The step runs the plan's command, after W3-1, with no `if` or `continue-on-error` of its own. A gap exits 1, `REFUSED:` exits 1 and an unknown subset exits 2, all three run.
- **C.** Both cases go red for what they name. The step's text is typed in the case, not read from `W4_1`. The subset case reads the real map first and writes only a copy: with the map pointed at a copy that lacks `goal-tree`, holds one more component, or has no subset, it is red each time.
- **D.** `subset_differs` is the old expression with `WAVE3_COMPONENTS` as a parameter: same order, same words. `w3_closure_rule` is its only caller outside the suite. Wave 3's `w3-closure forgets a component` mutation, applied in memory, still turns its named case red (and now the wave 4 subset case too). `check-plan-code.py --anchors .` passes: 126 manifests, 11,376 entries.
- **E.** No file outside the script holds the old title or its opening. The only other hit for `pins W3-1` is prose in the wave 3 page plan's file table.
- **F.** The anchor is present once. Applied in memory, exactly one of the 96 cases of part `wave3` is red, the one it names.
- **G.** `check-selftest-counts.py --only check-explain-waves.py` passes with 437; the list holds 387 entries and the pin says 387; `check-sweep-growth.py` says 27.0 s against an allowance of 27 s. No other current file states the old counts. The CI comment ("the goal tree, and the nine") is exact; the script's comment ("the ten the goal tree reaches") counts the goal tree among them, harmlessly.
- **H.** `WAVE4_BASE` is `origin/master` and the merge base at review time. No list under `scripts/` at that commit holds `explain wave 4 cut`. "Never moved" agrees with the plan's "no task writes it again". If `master` is merged in again before this task merges, the plan's step asks for the later commit; the older one still holds no cut and still serves Task 13.
- **I.** `--part wave3` passes 96 of 96, and the whole suite passes. With no `ci.yml` the new group raises, so it cannot pass vacuously; `_self_test_wave3`, which runs before it, already reads `ci.yml` the same way, so this change adds no new failure there. The instrument is in no package of the map, only its mutation list is.
- **J.** The shared helper, the comparison with wave 3's list, W4-1 in the key case, and no wave 4 in `WAVES` (Task 3's work) are sound. `check-fixture-variation.py` passes with its list unchanged. `check-shipping-sets.py --map` prints `0 gaps`.

## Not checked

- CI itself, the mutation sweep, and `check-shipping-sets.py --self-test` (not run, as briefed).
- The whole `check-selftest-counts.py`: started by mistake over all suites, stopped by its pid after about 4 minutes; only the instrument's suite was then verified.
- That the drop of the wave 4 group makes a whole `--self-test` exit 2 (CL-1): read in the code, not run.
- Unresolved loads were read as single lines, not each traced.
- `sweep-costs.py --fit` was not run.

VERDICT: CONVERGED
