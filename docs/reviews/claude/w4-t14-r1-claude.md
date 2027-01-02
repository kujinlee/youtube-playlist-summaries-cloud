Reviewed head: c87b50aaa166c127755621e9de46fa9fc58d0d52

Subject: `git diff origin/master...HEAD` (merge-base `71b7b3274`), explain wave 4 Task 14, four documents.

## Findings

### CL1-1 · MAJOR · `docs/backlog.md` row 1115, the **Result** sentence and the status cell

**Claim.** "In a new project that has only the shipped files, one command builds the `/goal-tree` page", and the row is `done`.

**What is true.** With only the shipped files, the command builds no page. I copied every file of the 24 components of
`explain-wave-4` (28 files; the one folder entry, `.agents/skills/explain-topic/`, was not copied) into a new git
repository on `main`, with a scratch HOME and a stand-in `gh`, and ran the plain command:

```text
$ python3 scripts/goal-tree.py
rc 2
CANNOT RUN — docs/goal-threads.md does not exist, so there is no tree to draw. ... start from the shipped template ...
page built: []
```

The project must also have `docs/features.md`, `docs/backlog.md`, `docs/asks/`, a remote `origin` and a logged-in `gh`:
`scripts/goal-tree-conventions.md`, *What must be there* ("Without any one of these, the command stops with exit code 2").
The run this change records says the same: `w4-missing-input-R1` to `-R6` are each `rc 2 twice`, no page where there was none.

The row's own failure condition is "one command in an empty folder with its own git history and only the shipped files
builds no `/goal-tree` page". Read as written, it is met, and the row is closed over it. The program is right and agrees
with the approved spec (§1 *The world*, §2's table). Only the row's words are wrong.

**Smallest fix.** In the Result: "In a new project that has the shipped files, the three templates copied into `docs/`, a
`docs/asks/` folder, a GitHub remote and a logged-in `gh`, one command builds the page; without one of them it stops and
says which (`scripts/goal-tree-conventions.md`)." Add that the approved spec's §1 replaced the "Fails if" of the filing.

### CL1-2 · MINOR · `docs/marketplace/wave-4-acceptance.md` *The hours*; `docs/marketplace/spend-log.md` *Read both as lower bounds*; the roadmap tick

**Claim.** The hours, and the ratios 1.69 and 2.17, are a lower bound. "Three runs include about 85 minutes in which the
Mac was asleep."

**What is true.** Each of the three runs spans the whole sleep, 09:33 to 10:58 on 2026-12-30, so the sum counts about
85 x 3 = 255 minutes (4.25 h) in which nothing ran. Their rows: Task 3 build 08:17 to 11:21, Task 6 r1 fold 09:24 to 11:14,
Task 11 r1 fold 09:12 to 11:02. The record's sentence reads as 85 minutes in all. Without the sleep the recorded runs are
about 1,697 minutes, 28.3 h, 1.47 times the plan. What was left out is not measured, so nothing shows that it is more than
the 255 minutes: "lower bound" is not established. The new summary in the spend log and the roadmap line do not name the
opposite error at all (the spend log's older note, line 554, does).

**Smallest fix.** In the record: "about 85 minutes each, about 255 in all". In all three places, say that the figure leaves
runs out and also counts that sleep, in place of "a lower bound".

## Held

- **A.** Opened two runs in full, 53080945393 (PR #834) and 52979849463 (PR #832), and two in part, 52738340240 and
  52884120285. For 53080945393: attempt 1, head `65b9d163…`, job `verify-2` 164370460736, step W4-2 `success` from 03:29:01Z
  to 03:34:58Z, Python 3.12.16. The 37 MET lines and the last line of the job's log are identical to the record's block, and
  the 37 required names are the 37 MET names. The merge commit `843ef748b` has the parents `e3186da90` and `65b9d163`; its
  tree, the head's and master's `71b7b3274` are all `c6b9b641…`. The tree tested is the tree merged.
- **B.** Master since `024d25dbc` holds PR #828 to #832 and #834. All of them changed a mutation manifest; #829 and #831 are
  the compaction and session tools (backlog #1119, #1120, #1128 to #1130), not wave 4. The four lines are complete. Each
  commit is its pull request's last, with the tree of its squash commit. Shards, all `success`: 132, 144, 144, 144. The growth
  step is `success` in each of the four named jobs. Attempt 2 of 52979849463 is `success` on `992ce817…`. The red runs, their shards and the failed
  step are as stated. PR #833 is closed, with "Replaced by PR #834". PR #826 added no mutation entry.
- **C.** All 20 list lengths are right at both commits, and no manifest of the base is shorter at `71b7b3274`. 86 runs
  (12 builds, 11 folds, 63 reviews), 1,951.9 minutes, 32.5 h, 1.69, 2.17, and the priced ranges follow by recomputation.
  Apart from CL1-2, what is not recorded is said to be so.
- **D.** r6 10:20:03Z to 10:25:05Z, r7 13:13:56Z to 13:23:05Z, r8 13:58:41Z to 14:05:34Z are the lines' local times.
  Each verdict has `gate_ran: true`. `check-spend-log.py` with the quoted arguments: 86 lines, 0 refusals, rc 0. The wave 4
  Codex verdicts with no line are those of `w4-t13-and-defects`, which the log declares.
- **E.** The roadmap tick's pull requests, tasks and verdict hold (its "lower bound" is CL1-2). Every open item of P1 to P10
  in the spec has a target or a named check. The five rows that are part of backlog #1115 (1125, 1131, 1135, 1136, 1137)
  are all `done`. The row's status holds against the spec; its words do not (CL1-1).
- **F.** The change touches four documents and no script, list or pin. `check-sweep-growth.py --base origin/master`: growth
  0.0 s. The wave 4 spec's status still says "Nothing is implemented" and the plan's "Nothing is built": untrue since
  PR #828, so not made untrue here, and the specs and plans of waves 2 and 3 were left the same way.
- **Gates, each rc 0:** `check-docs.py`, `check-anchors.py`, `check-backlog-closure.py`, `check-plan-file-tags.py`,
  `check-features.py`, `gen-backlog-page.py --self-test` (356/356).
- **Last claim, by place.** No line of `scripts/` is changed, so there is no failure path to answer for.

## Not checked

- **A.** No target was run again; the record is compared with CI's log only. The full logs of the other three runs were not read.
- **B.** The sweep jobs' logs were not read, only their conclusions.
- **C.** The minutes of each transcript were taken from the checker's reading, not read by hand. The sleep is taken from
  the spend log's own note, not from `pmset`.
- **D.** Whether r6 to r8 were whole reviews; only their verdict files were compared.
- **E.** The code of Tasks 1 to 13 was not reviewed again.
- **F.** The documents were searched by name (wave 4, goal tree) in `docs/marketplace/`, `docs/features.md`,
  `docs/goal-threads.md`, `docs/roadmap-to-launch.md`, the specs and the plans; the explainer pages were not.

VERDICT: NOT CONVERGED
