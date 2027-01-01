# Wave 4 acceptance: the record

The record of wave-4 plan Task 14 (`docs/superpowers/plans/2026-12-29-explain-plugin-wave-4.md`). Wave 4 has no
acceptance command of its own: CI's step W4-2 judges its targets, and this page copies what that step printed. The
output below was pasted by a script from the log of CI's job, never typed.

**The result: CI reported all 37 required targets MET.** None was NOT MET and none was NOT RUN.

| | |
|---|---|
| Command | `python3 scripts/check-explain-waves.py --wave 4 --run --require <the 37 targets>`, the step `explain wave-4 targets that must hold (W4-2)` of `.github/workflows/ci.yml` |
| CI run | **53080945393**, attempt 1, on PR #834 (Task 13); job `verify-2`, 164370460736 |
| Ran against | commit `65b9d16358d64b7a3119adaf694b9ca9be9de1a6`, the last commit of PR #834. CI checked out its merge with master, `843ef748b03fa9c68c0a041f1659bce467b479e3`. Both have the tree of `71b7b327429779b96d236ea022a7ec2010c08737`, the commit on master: `c6b9b64125868c1e67ac73b6353101545b109718` |
| Started | 2027-01-01 03:29:01 UTC (2026-12-31 19:29:01 PST), from the step's log |
| Ended | 2027-01-01 03:34:58 UTC (2026-12-31 19:34:58 PST), from the step's log |
| Verdict | **`37 met, 0 not met, 0 not run`**, and the step's conclusion is `success` |
| Ran with | Python 3.12.16, on CI's Ubuntu machine |
| Read by | the agent that built this record, a model and not a person. The owner has not read this run |

**How to read it.** Each line names one target and says what was seen. The last line is the verdict. In the targets
`w4-missing-input-R1` to `w4-missing-input-R13`, each R is one row of the table of inputs in the wave's spec: an input that
is missing, or one that is there and is wrong or cannot be read.

**What this run does not show:**

- **That a person finds the page clear.** No person and no real browser opened it in this run.
- **That the page of the clone shows the newest commit.** The page does not say its commit, so `w4-clone-runner` and
  `w4-clone-command` do not test that, nor a file that is not committed. Their own lines say so.
- **That the four rules of the command file say the right thing.** `w4-command-text` counts them and does not read them.
- **macOS.** The step ran on Ubuntu only.

## The pull requests and their CI runs (P8 (d))

One line for each pull request of Tasks 1 to 13 that added a mutation entry. The mutation sweep and the step
`sweep growth ratchet` (`scripts/check-sweep-growth.py`) are jobs of the same CI run, so one run id stands for both.

| Pull request | Tasks | Commit both ran on | Mutation sweep: run and conclusion | Growth step: run, job and conclusion |
|---|---|---|---|---|
| PR #828 | 1 | `0f959bf63362c39df2515f3a94f83f35d121e1bf` | 52738340240: `success`, 132 shards | 52738340240, job 163224994464: `success` |
| PR #830 | 2 | `1bf7b4ca0e26cc7f2fcdbfbc2e5965019d54a9cf` | 52884120285: `success`, 144 shards | 52884120285, job 163719818822: `success` |
| PR #832 | 3 to 12 | `992ce817a8e659c4a4f84aa560a08d50a02790d9` | 52979849463, attempt 2: `success`, 144 shards | 52979849463, attempt 2, job 164179382621: `success` |
| PR #834 | 13 | `65b9d16358d64b7a3119adaf694b9ca9be9de1a6` | 53080945393: `success`, 144 shards | 53080945393, job 164370460736: `success` |

Each commit is the last one of its pull request, and its tree is the tree that was merged (`git diff` between the two
is empty). Nothing is NOT FOUND.

**Red runs before the green ones:**

- **PR #830:** run 52856363077, on the earlier commit `aabce22cab5eec0fb9e15a81263bcf49e531d8fa`, failed in sweep shard 81.
- **PR #832:** attempt 1 of run 52979849463 failed, on the same commit: shards 129 and 136, and the step
  `Declared self-test counts match the suites` in job `verify-1`. Attempt 2 passed with no change to the code.

**What else these pull requests carried:**

- PR #826 carried the approved spec and the plan. It added no mutation entry, so it has no line above.
- PR #830 also repaired backlog #1089.
- PR #834 also carried twenty-one small repairs of the tools, and the CI-capacity hook (backlog #948) of PR #833.
  PR #833 was closed and replaced by PR #834.

## The mutation lists

No list is shorter at Task 13's merge than at the wave's base, `024d25dbc` (`WAVE4_BASE`).

| Mutation list of | At the base | At `71b7b3274` |
|---|---|---|
| `scripts/goal-tree.py` | 1171 | 1245 |
| `scripts/explainer-serve.py` | 328 | 332 |
| `scripts/regen-pages.py` | 93 | 99 |
| `scripts/backlog_vocab.py` | 8 | 11 |
| `scripts/backlog_status.py` | 119 | 120 |
| `scripts/session-state.py` | 187 | 204 |
| `scripts/gen-backlog-page.py` | 158 | 159 |
| `scripts/brief-compose.py` | 221 | 222 |
| `scripts/gen-features-page.py` | 140 | 148 |
| `scripts/check-explain-waves.py` | 386 | 426 |

The first nine are the scripts the wave's cuts edit. The tenth is the program that judges the targets. Some of the new
entries come from the other repairs in the same pull requests, and the table does not separate them.

## The hours

From the wave's section of `docs/marketplace/spend-log.md`: 86 agent runs, 1,951.9 minutes, **32.5 hours**.

| | Argued | Priced (× 1.67 to × 2.11) | Spent, as a ratio of the argued hours |
|---|---|---|---|
| The spec | 15.0 h | 25 to 32 h | 2.17 |
| The plan | 19.20 h | 32 to 41 h | **1.69** |

**The hours are the sum of recorded run times, not of all work.** Not recorded, and not estimated here:

- **Task 14**, this record: no line.
- **Task 10:** no line of its own. It was built together with Task 9, and its minutes are in Task 9's.
- **The eight joint review rounds of PR #834** (`w4-t13-and-defects-r1` to `-r8`) and their folds: no line. They
  read Task 13 together with the other repairs.
- **The coordinating session's own work**, folds included.

In the other direction, three runs each include about 85 minutes in which the Mac was asleep, about 255 in all. Without
them the sum is 28.3 hours, 1.47 times the plan's. The spend log names the runs.

## The whole output of the step

```text
MET: w4-closure — rc 0 — 0 gaps
MET: w4-subset-holds — 24 components, the plan's list, and an owner for each of the three files
MET: w4-plain-builds — rc 0, docs/explainers/goal-tree.html written, nothing under the home folder
MET: w4-print-out — rc 0, the page's path alone, no file written
MET: w4-here-refuses — rc 2: run `python3 scripts/regen-pages.py --page goal-tree` in this tree; nothing written
MET: w4-page-nodes-threads — 4 nodes, and the thread under goal-welcome-screen
MET: w4-page-waiting — four builds: the row and the ask are each listed where they are, and nowhere else
MET: w4-page-words — none of the four words is on the page
MET: w4-page-links — 10 links, none dead
MET: w4-served — the page and its request are answered; the request without its header gets 403
MET: w4-qbox-first-page — the project's first page has a question box
MET: w4-features-links — four links to the goal tree, one to each node of the project
MET: w4-no-sweep-lines — both sweep lines here, neither in the world
MET: w4-backlog-page-unchanged — the backlog page equals the one of 3523d2c35
MET: w4-missing-input-R1 — rc 2 twice, with the row's words; the page: none where there was none, none after a snapshot
MET: w4-missing-input-R2 — rc 2 twice, with the row's words; the page: none where there was none, none after a snapshot
MET: w4-missing-input-R3 — rc 2 twice, with the row's words; the page: none where there was none, earlier after a snapshot
MET: w4-missing-input-R4 — rc 2 twice, with the row's words; the page: none where there was none, earlier after a snapshot
MET: w4-missing-input-R5 — rc 2 twice, with the row's words; the page: none where there was none, earlier after a snapshot
MET: w4-missing-input-R6 — rc 2 twice, with the row's words; the page: none where there was none, earlier after a snapshot
MET: w4-missing-input-R7 — rc 0 twice, with the row's words; the page: new where there was none, new after a snapshot
MET: w4-missing-input-R8 — rc 0 twice, with the row's words; the page: new where there was none, new after a snapshot
MET: w4-missing-input-R9 — rc 0 twice, with the row's words; the page: new where there was none, new after a snapshot
MET: w4-missing-input-R10 — rc 1 twice, with the row's words; the page: none where there was none, none after a snapshot
MET: w4-missing-input-R11 — rc 1 twice, with the row's words; the page: none where there was none, none after a snapshot
MET: w4-missing-input-R12 — rc 2 twice, with the row's words; the page: none where there was none, earlier after a snapshot
MET: w4-missing-input-R13 — rc 0 twice, with the row's words; the page: new where there was none, new after a snapshot
MET: w4-main-page — rc 0, and a page with the thread that does not say `master`
MET: w4-main-state-report — the thread that is not on `main` is warned of, and the one that is there is not
MET: w4-command-shipped — .claude/commands/goal-tree.md is shipped by goal-tree, and its package lists it
MET: w4-command-text — 2 scripts, each of the subset; no port in a form this looks for, no row; it says `goal-tree.py --print`, `CANNOT RUN`, `session-state.py --add`, and has four numbered rules, whose content is not read here
MET: w4-command-followed — 2 commands, the thread printed, the page built
MET: w4-conventions — a line for each of 13 inputs, and both examples run
MET: w4-suites-here — 9 suites, 3178 cases, none fewer than at 024d25dbc
MET: w4-clone-runner — the command the plain one names built the page, with 45 goals, what waits on the owner, the archive link and the refresh line (the clone's origin holds 843ef748b03fa9c68c0a041f1659bce467b479e3; the page does not say its commit, so that is not tested, nor is a file not committed)
MET: w4-clone-command — 3 commands, the tree printed, the page built, one command file (the clone's origin holds 843ef748b03fa9c68c0a041f1659bce467b479e3; the page does not say its commit, so that is not tested, nor is a file not committed)
MET: w4-mutations-grew — each cut added a mutation to each script it edits; every pin agrees
37 met, 0 not met, 0 not run
```
