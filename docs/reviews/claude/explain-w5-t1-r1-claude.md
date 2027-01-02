Reviewed head: dcbd94b3d4dd0921796f39a80c5489528692a014

Subject: `git diff 07b2b9b94..HEAD`, Task 1 of `docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md`.

## Findings

**CL1-1 · MINOR · spec, Status line, §3 and the intro of §9 (claim G): four sentences are no longer true.** The builder named two places; §3 is a third, and the Status line holds two.

| Place | It says | It must read |
|---|---|---|
| §9, intro | "Round 4 was the last review round, so its findings are written here and not patched into the text above. Each is part of this spec: where it differs from §1 or §3, this section holds." | "Round 4 was the last review round. Its six findings were first written here only; Task 1 of the plan then wrote each into the text, at the place the last column names. The column `What the text says` quotes the text as it was before that." (keep "None changes what the owner decides in §7.") |
| Status line | "its six findings stand in §9, and the plan applies them first" | "its six findings stand in §9, and Task 1 of the plan has written them into §1 and §3" |
| Status line | "Nothing is implemented." | "Task 1 of the plan is implemented." (or leave the progress to the plan's ticks and delete the sentence) |
| §3, line 86 | "The targets do not exist yet; the plan names them." | "The plan names the targets; each exists once its task is built." `--wave 5 --run --require w5-closure` prints `MET: w5-closure` today |

The plan's step said "Change no other sentence", so the builder was right to leave them; the fold should change them.

**CL1-2 · MINOR · `scripts/check-explain-waves.py`, `w4_copy` (claim D): a copy of a wave 5 project calls itself wave 4.** `Project` gained the field `wave`, and `w4_copy` still ends `return Project(world, new / "tree", project.gh_log)`, so the field falls back to 4. Trial: a project of `wave5_world`, copied, then a child that prints nothing:

```
wave of a wave-5 project: 5 of its copy: 4
copy's error: `-c pass` printed nothing (rc 0) in the wave-4 world
```

Nothing of Task 1 copies a wave 5 project, so no answer is wrong today; a later task that does gets a NOT RUN naming the wrong wave. Fix: `Project(world, new / "tree", project.gh_log, wave=project.wave)` and one clause in the case that holds the wave's name.

**CL1-3 · MINOR · `docs/backlog.md`, row 1150 (claim H): the list of the targets that read such a page is not complete.** The row says "The three real targets that read such a page (`w2-page-under-project-root`, `w4-missing-input-R1`, `w4-main-page`)". `_page_age_faults` is also read by `w4-missing-input-R2` to `R13` (`w4_row_rule` calls `w4_page_faults`), by `w4-command-followed` (`w4_followed_rule`) and by the two clone targets (`_w4_clone_page`). Fix: "Three of the real targets that read such a page (...) were run and are still MET." I ran `w4-command-followed` and `w4-clone-runner` too: both MET.

**CL1-4 · MINOR · `docs/marketplace/spend-log.md`, the row "Task 1 build" (claim H): the end time is later than the commit that wrote it.** `git show 8ca85befb --format=%cd` gives 15:30:23; the End it writes is 2027-01-01 15:32 (it replaced 15:35, written by 133ac898f at 15:16). Both were typed ahead. Fix: the time of the agent's last record.

**CL1-5 · MINOR · `.github/workflows/ci.yml`, step W5-2: its comment gives a reason that is not true yet.** It says the step "Needs the full history (fetch-depth: 0 above) for WAVE5_BASE, 715073fac". `grep -n WAVE5_BASE scripts/*.py` finds the definition and no reader, and `w5-closure`, the one target the step runs, reads no commit. Fix: "Will need the full history for WAVE5_BASE once `w5-here-unchanged` is in the list", or add the line with that target.

**CL1-6 · MINOR · `written_by_run` (claim B): an old page outside the folder, or reached through a symlinked folder, has no "before", so one dated ahead is taken as this run's.** The files are listed with `os.walk`, which does not follow a symlinked folder. Trial, with a run that only prints its line over a page dated one day ahead:

```
dated ahead, folder is a symlink, not written -> TAKEN AS WRITTEN
dated ahead, outside the folder, not written -> TAKEN AS WRITTEN
```

No check passes this way today: `fetch_under_root` builds its own project, the page root there is a real folder, and a page outside the root is NOT MET already. It matters for Task 2, whose `w5-print-out` looks at a page under the home folder, which is not under the project. Fix: say in the docstring that `before` is known only for a file that the walk of `folder` reaches, and have Task 2 pass a folder that holds both the home and the project.

## Held

- **A.** `w5-closure` is MET for the plan's 25 and `0 gaps`: the real command gives `0 gaps`, rc 0, and the target prints `rc 0 — 0 gaps; 25 components, the plan's list`. NOT MET in trials for one id listed twice, rc 1, no rc, and `0 gaps` that is not the last line; the suite has the 24, the 26 and the 25 with another member.
- **B.** For the page root of `fetch_under_root`: a page written just before the run is refused; 60 rewrites of a page with the same bytes were all taken (macOS). On Linux the time of a file comes from the clock tick (4 to 10 ms) and the wait after the start time is 20 ms, so a page written at once is later than the start, and an old page of the same tick is not. This Linux part is reasoned, not run. A file system that keeps whole seconds gives a false red, never a false pass.
- **C.** `under_root_rule` only gained a condition, and item 2 of the acceptance likewise, so neither can pass what was refused. Run alone, each rc 0 and MET: `w2-page-under-project-root`, `w4-missing-input-R1`, `w4-main-page`, `w4-command-followed`, `w4-clone-runner`.
- **D.** The six worlds were built and looked at: the data file is there only for `min`, and `git status` lists it as not committed; the page root is absent, empty, or holds the three pages and their fragments; the home folder holds no file. A page root that cannot be filled raises NotRun, a word it does not know ValueError. `wave4_world` with its default gives the same calls as before (read in the diff).
- **E.** Suite: `534/534 self-test cases passed`. All 13 mutations (8 new, 5 re-bound), run in private clones: `selected 13, measured 13, not ok 0`, each with the case it names red. Every row of the plan's case table for Task 1 has its case.
- **E, `if made else []`.** Without it the verdict of a run with no page is the same, NOT MET, but its text says the fault twice: "..., and no file is at it, the generator: no page". Two cases go red for it (532/534): "r1 CX-3: w2-page-under-project-root — a page named inside the root with NO file ..." and "r1 CL-1 / CX-3: item 2 is NOT MET when the page lands under the root ...". So the clause is held by cases; a mutation that removes it can be added and would be killed by the first, but it is not needed.
- **F.** The suite compares each `run:` line with the whole typed command; its cases remove each step, and change the subset, the wave and the target, and ask for the pin's own message. `continue-on-error` and `if` on either step are refused by the case of the pins W3-1 to W5-2.
- **G.** A word diff of the spec shows changes in the six places §9 names and in its new column, no others; each agrees with the plan.
- **H.** 437 to 445 entries equals the pin; `check-sweep-growth.py`: growth 5,398.3 s, allowance 5,399 s, OK; the schedule still fits (1% to spare on the smaller budget); `--anchors .` holds; `gen-backlog-page.py --self-test` 358/358; `check-features.py` ok. WAVE5_BASE is the merge base with `origin/master`. Row 1159 is true: each of the three generators has the address with 7391 typed in.

## Not checked

- **B.** Linux itself, and a file system with times of whole seconds (only imitated with `os.utime`).
- **C.** The whole runs of waves 2, 3 and 4, and the targets of wave 4 not named above.
- **F.** I did not take the two steps out of `ci.yml` by hand; the suite's own cases do it on the text.
- **H.** The spend log's token figures; the time the new CI step takes.

VERDICT: CONVERGED
