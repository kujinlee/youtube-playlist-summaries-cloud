Reviewed head: 539d7638c4a0b3629ab6d75075beb69ecbb32425

# Round 3 — `explain-wave2-plan` — Claude half (alternation: Claude only)

Subject: `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md` at `539d7638` (round 2's fold,
`git diff 243f5735..539d7638`). Spec: `docs/superpowers/specs/2026-12-02-explain-plugin-wave-2-design.md` (approved).

## What was checked, and what it showed

| Claim / fix | How checked | Result |
|---|---|---|
| R2-CX-H1: both `## Wave 2` sections exist on this branch | `grep -c '^## Wave 2' docs/marketplace/spend-log.md` in the worktree; same on `git show origin/master:…` after `git fetch` (`origin/master` = `0196e969`) | 2 on the branch, 0 on master. The precondition can be met: it holds once this plan's PR merges, and Task 1 goes out only after that merge. It cannot be met before the merge, which is what it is for. See L1 for how the command is written |
| R2-CX-H1: the sections' shape | read the diff | both have the 7-column run table and a `Coordinating sessions:` line. The Row values (`prerequisite`, `component work`, `cuts E–I`) match the *Prices* table |
| Empty run tables break no current gate | `python3 scripts/check-docs.py` | `Documentation integrity OK`, rc 0. No script under `scripts/` or `.github/` reads `spend-log` today |
| R2-CX-M1: component ids | `check-shipping-sets.py --component-closure docs/marketplace/components.json regen-pages --expect x` | it runs and prints `regen-pages: 20 components, 14.75 h next-project, 74.75 h public`. `check-explain-wave1.py` → `TARGETS`: `closure-generator` measures `gen-features-page` and `closure-runner` measures `regen-pages`, as the fold says. See L2 for what the step leaves out |
| R2-CX-M2: case 6 as regression, and its mutation | `codex-review.py` → `main`: `emit` is defined, then the `overwrite_refusal` loop calls `emit(2, gate_ran=False, refused=True, …)`, then `resolve_candidates()` runs. `verdict_record` is documented PURE ("no clock") | Sound. Case 6 holds today, and the named mutation (a clock `started_at` captured when `emit` is defined) makes the refusal record carry a start, so the case turns red |
| R2-CX-M3: `<cwd>/other-pages` | read | correct; it is not the 4b exception |
| Suite counts 27 / 94 / 31 (Task 9) | ran each `--self-test` | `27/27`, `94/94`, `31/31`: reproduces |
| Manifest count 46 (Task 2) | `len(json.load(scripts/mutations/check-explain-wave1.json))` | 46: reproduces |
| Spec coverage | self-review map checked against spec §7–§8 | no spec requirement without a task. The gap is in how runs get logged (M1), not in coverage |

## Findings

### R3-CL-M1 — the plan never says which branch or PR commits the spend-log run lines — fix-caused: **no**

- **Where:** plan lines 71–80 (the global constraint "Every agent run is listed … when it is dispatched") and the
  file map at line 180, which gives `spend-log.md` to "this plan's PR" and to Task 16 only. The rule was in
  the plan from its first commit (`ac25f527`, line 61). No later round touched it.
- **Failure scenario:** P-a (Task 1) and P-c (Task 3) are dispatched at the same time. Each dispatch adds a line
  to the end of the same `## Wave 2 prerequisites` table. Suppose the lines travel in each slice's PR: the two
  PRs then add text at the same spot, git reports a conflict, and the second PR cannot merge until someone
  resolves it. The project's own memory says exactly this ("Parallel branches, ONE log"). Suppose instead the
  lines sit uncommitted in the coordinator's checkout: the times typed from `date` exist nowhere else. A
  `reconstructed` grade needs those times. If they are lost, the minutes that spec §8 Q10 is meant to measure
  are lost too. Task 16 finds out only at the end: the checker returns rc 2, or grades the runs without their
  times.
- **Fix:** name where the lines go. For example: "run lines are committed on one docs branch
  `explain-w2-spend-lines`, pushed after each dispatch and return, and landed via `batch-ci.py` before Task 16
  runs." Or: "each slice's PR carries only its own task's lines, and P-a and P-c put theirs in different rows."
  Then add to Task 16's FAILS IF: any dispatched run whose line is not on `origin/master`.

### R3-CL-L1 — the dispatch gate reads the working tree, not `origin/master`, and it names Task 1 only — fix-caused: **yes** (R2-CX-H1's fold, component `prerequisites`)

- **Where:** plan lines 79–80. The text is: "refuses to dispatch Task 1 if `grep -c '^## Wave 2'
  docs/marketplace/spend-log.md` on `origin/master` prints anything but 2."
- **Failure scenario:** (a) The command as written reads the checked-out file. Run from this plan's own
  worktree before the merge, it prints **2**. I measured this at `539d7638`. So the gate passes before the PR
  has merged, which is the case it exists to stop. Run from the main checkout (`phase6-871`), it prints 0 for
  an unrelated reason. (b) The slice map (lines 166–168) dispatches P-c (Task 3) at the same time as P-a. The
  gate names Task 1 only, so Task 3 is not gated if it goes out first.
- **Fix:** write the command so it reads master and cannot be misread:
  `git fetch origin master && git show origin/master:docs/marketplace/spend-log.md | grep -c '^## Wave 2'`.
  Say "before dispatching any of Tasks 1–4".

### R3-CL-L2 — Task 9's re-measure step edits a file Task 9 does not own, and under-states what to update — fix-caused: **yes** (R2-CX-M1's fold, component `data-file-readers`)

- **Where:** plan lines 604–609 (Task 9, second step); Task 9's **Files** line (565); the file-map row at 182,
  which gives `check-explain-waves.py` to Tasks 5, 6 and 15 only.
- **Failure scenario:** a printed closure set moves, and the implementer follows the step.
  1. The step says to edit `TARGETS` in `scripts/check-explain-waves.py`. That file is not in Task 9's Files
     list or its file-map row. A task-scoped agent either does not make the edit or edits outside its stated
     scope.
  2. The step says "its `closure_rule` count". But `closure_rule` matches the whole summary line, for example
     `"regen-pages: 20 components, 14.75 h next-project"`, and that line includes the hours. Adding or
     removing a component changes the hours as well. If only the count is updated, the target stays NOT MET.
  3. A self-test case also pins `closure-runner`'s `--expect` list literally. It is named "closure-runner
     expects Task 3 Step 3's literal 20 minus hook-regen-features-page, plus suite-stop (backlog #862)", in
     `check-explain-wave1.py` → `self_test`. That case turns red when `_expect` changes, and the step does
     not mention it.

  Task 7's behaviour 6 has the same gap: Task 7 is not in the file-map row either. That part is not
  fix-caused.
- **Fix:** add `scripts/check-explain-waves.py` (+ manifest) to Task 9's Files and to the file-map row, as
  "7, 9 (only if a measured set moves)". Change "`closure_rule` count" to "the `closure_rule` summary line
  (count and hours) as the command prints it". Add "and the self-test case that pins `closure-runner`'s
  list".

## Thrashing check (Phase 6 arming)

Round 2's findings were all fix-caused. They fell in `prerequisites` (R2-CX-H1, R2-CX-M2), `data-file-readers`
(R2-CX-M1) and `page-root` (R2-CX-M3, refuted). This round has fix-caused findings in **`prerequisites`**
(R3-CL-L1, from R2-CX-H1's fold) and **`data-file-readers`** (R3-CL-L2, from R2-CX-M1's fold). **Read
literally, the arming condition is met for both components:** two rounds in a row, each with findings caused
by the previous round's fix, in the same component. Nothing in this round is fix-caused in `page-root`.
R3-CL-M1 is not fix-caused.

Evidence for the coordinator's *thrashing or prose floor?* answer:
- Both fix-caused findings are LOW, and each is a matter of wording precision. L1 is a command that does not
  say which tree it reads. L2 is a step that does not list all three places one value is pinned.
- Neither finding challenges how the fixes are built. The sections really are on the branch (2 lines,
  measured), and the component ids really are right (the command runs). The defect class has narrowed each
  round: r1 promised something it did not do, r2 named the wrong ids, r3 leaves out where a value is pinned.
- A redesign would not remove either finding. Each needs a sentence, not a restructure. So my reading is
  **prose floor rather than structural thrashing**. That call belongs to the coordinator, and the literal
  condition does fire.

## Counts

1 MEDIUM (not fix-caused), 2 LOW (both fix-caused). 0 BLOCKER, 0 HIGH.

VERDICT: NOT CONVERGED
