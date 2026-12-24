Reviewed head: ec3b7e8d6e91dde8edbf704d9ef2b90cd9145df1

# build-999 (a plan's tasks named by merged subjects) — round 1 — Claude half

Range: `7bdadbe85..HEAD`, slice C, plan Tasks 7 to 10. Task 11 is the coordinator's and is not built yet. Every
experiment ran on a scratch clone or on constructed repositories in the session scratchpad; nothing in the worktree was
edited. Everything below was RUN unless it is marked READ. Line numbers are the branch's `scripts/goal-tree.py` unless
another file is named.

The fixture ("demo repo"): a committed plan with `<!-- lands-as: demo wave 7 -->` and Tasks 1, 2, 2b, 10; an
`origin/master` holding `Demo wave 7 Task 1: a (#11)`, `Demo wave 7 Task 10: d (#12)`, a revert of the latter (#13),
`other wave 7 Task 2 … (#14)` and `Demo wave 70 Task 2b … (#15)`. At full depth it answers `2 of 4 (not named: 2, 2b)`,
which is right.

## Findings

### CL-1 — MEDIUM — history that was not seen, and a phrase nothing carries, both print `0 of N` with exit 0

- **Where:** `read_merged_log` (:2997) and `landed_text` (:3014), reached from `collect` (:3437), `landed_report`
  (:3050) and `check-plan-progress.py` `landed_line`.
- **Input, a:** the demo repo cloned with `--depth 1`, `git rev-parse --is-shallow-repository` = `true`. The same plan,
  unchanged.
- **Observed, a:** `--landed` prints `tasks named in merged subjects 0 of 4 (not named: 1, 2, 2b, 10)`, rc 0. `collect`
  puts the same clause on the plan row, with no note. `check-plan-progress.py --status` prints
  `tasks: tasks named in merged subjects 0 of 4 (…)`, rc 0, without `NOT RUN`.
- **Input, b:** full history, the phrase mistyped as `demo wvae 7`.
- **Observed, b:** the same words, rc 0.
- **Expected:** `0 of 4` only when the log was read and says so. In (a) most of the log is hidden and in (b) nothing was
  matched; the reader sees a plan with no progress. This is what the row's own "Fails if" names (the wave-2 plan
  reading as 0 landed on a master that holds PR #731). The plan's bounds state the 500-subject depth, but not a shallow
  clone and not a phrase no subject carries. Task 11 Step 2 drops a phrase that names nothing on the day it is added;
  that does not cover `begin-plan.py --lands-as`, nor a plan whose merges later age out of the 500.
- **Fix:** (a) in `read_merged_log`, ask `BEHIND_SHALLOW` (:990) and return a why when the clone is shallow and holds
  fewer than `MERGED_DEPTH` commits. (b) have `plan_landed` record how many subjects carried the phrase; at zero,
  `landed_text` adds `— no merged subject read carries "demo wvae 7"`. A count of zero with that clause is then true
  both for a plan not begun and for a typing error. One case per input, through `--landed`.
- **Siblings, searched:** grep of `shallow` in `goal-tree.py`. The behind-count of slice S2 (:990-1018) refuses a
  shallow clone for this reason; the merged log is the read that does not.

### CL-2 — LOW — a list written with `, and` or `+` loses its tail without a word

- **Where:** `TASK_LIST` (:2880).
- **Input:** `Demo wave 7 Tasks 1, 2, and 3: x (#11)` and `Demo wave 7 Tasks 4+5: x (#12)`, plan ids 1 to 5.
- **Observed:** `3 of 5 (not named: 3, 5)`. `Tasks 3 to 5` names only 3, and `Tasks 1-3b` names 1 and 3b.
- **Expected:** all five, or a stated bound. The plan bounds only descending ranges and ranges wider than 20. The `+`
  form is real here: `fix(components): quality fixes from code review for Tasks 6+7` is on master, though outside
  the newest 500 and with no plan phrase. No subject on today's master that carries `explain wave 2` is affected.
- **Fix:** allow an optional `and` or `&` after a comma, and add `+` to the separators. State `to` as a bound.
- **Siblings, searched:** all 135 subjects of `origin/master` that say `Task N` were run through the matcher and the
  text after each match read. `Tasks 6+7` is the only list cut short.

### CL-3 — LOW — a `tasks-from:` file with no phrase reads NOT DECLARED, beside a note that says it declares one

- **Where:** `declared_landing` (:2918), the `if not phrase: return None, None, note` branch.
- **Input:** a private plan with `lands-as: own phrase` and `tasks-from:` a file that has `### Task 1:` and no
  `lands-as:`. A second file that itself only has a `tasks-from:` gives the same.
- **Observed:** `tasks landed NOT DECLARED`, rc 0, then `⚠ s.md: its own lands-as: is ignored, the phrase is the one
  docs/superpowers/plans/nophrase.md declares`. That file declares none.
- **Expected:** NOT READ, `docs/superpowers/plans/nophrase.md declares no lands-as: phrase`, rc 2. The function's own docstring calls
  a declaration that could not be followed a `why`. This plan did declare something.
- **Fix:** in that branch, return a why when `tasks_from` is set. The note can then stay as it is.
- **Siblings, searched:** all eight `tasks-from:` forms tried (see Held); only these two give the wrong state.

### CL-4 — LOW — a one-word phrase is refused by the tool and accepted from the file

- **Where:** `begin-plan.py:675` `landing_flag_error` refuses it; `gen-work-lines.py` `parse_plan` does not.
- **Input:** a plan with `<!-- lands-as: wave -->` and Tasks 1 and 2, on the demo repo.
- **Observed:** `tasks named in merged subjects 2 of 2`, with Task 2 credited to #14, another plan's merge.
- **Expected:** a why such as `the phrase "wave" is one word`. Task 11 types these lines into committed plans by hand,
  so the path that will be used is the one with no refusal.
- **Fix:** put the two-word test where the phrase is read (`declared_landing`) and let `begin-plan.py` share it.

### CL-5 — LOW — two refusals the comments state can be deleted with every case green

- **Where:** `read_merged_log` (:2997), `or not out.strip()`; `declared_landing`, `except (OSError, ValueError,
  RuntimeError)`.
- **Input:** each edit alone on a clone: drop the empty-log test; narrow the except to `OSError`.
- **Observed:** `--self-test` rc 0 both times. At HEAD both work: a `tasks-from:` file that is not UTF-8 gives NOT READ
  (UnicodeDecodeError), rc 2. With the second edit that error leaves the function: READ, `--landed` would end in a
  traceback, and in `collect` the enclosing handler would make the whole plans section NOT READ.
- **Expected:** one case each. The empty-log refusal is old code this change moved and described; its text says an empty
  log is never a zero.
- **Fix:** add `(0, "")` to the unread-log case and an undecodable file to the `tasks-from:` case, each with a mutation.

### CL-6 — LOW — a revert counts as naming the task, and the bounds do not say so

- **Input:** a log holding only `Revert "Demo wave 7 Task 1: x" (#13)`.
- **Observed:** `1 of 2 (not named: 2)`. With the original merge also present the task keeps the original's number.
- **Expected:** the sentence is literally true ("named"), and `origin/master` holds no subject that starts with
  `Revert` today, so this is a missing bound more than a wrong answer.
- **Fix:** skip subjects that start with `Revert "`, or add the line to the plan's Slice C bounds.

## Held

- **The row's acceptance.** `--landed` on the committed wave-2 plan over the real `origin/master` (122b38170): 14 of 18
  named, Tasks 3 and 4 by PR #731, not named 1, 2, 15, 16. The hand count beside it is 9/62.
- **Wrong matches refused:** another plan's phrase, `wave 70` for `wave 7`, Task 10 for Task 1, `5b` for `5`, `T5`,
  `Task #5`, lower-case `task 5`, and PR #778's hyphenated `wave-2`. The builder matches the phrase between word
  edges where the plan's block used a plain substring; that is stricter and better. It still finds `wave 2` in
  `wave 2.5`; no subject on master has such a form.
- **Known over-claim:** `Task 5, 3 fixes` names 3 and `Task 5 - 12 readers moved` names 5 to 12. No subject on
  master has either form, and a number that is not a task of the plan is shown as a stray.
- **Bad `tasks-from:` paths:** `/etc/hosts`, `../x.md`, a directory, a missing file and an undecodable file all give NOT
  READ with rc 2 and `CANNOT RUN`. A missing `origin/master` does too. A valid path reads both ids and phrase from the
  file it names.
- **Old plan files and snapshots:** a plan with neither line reads NOT DECLARED in `--landed` and `collect`. A
  snapshot without the fields renders, and gives `NOT DECLARED → 1 of 2` once in the timeline.
- **Headings inside code fences** would be read as tasks, but across the 112 plans in `docs/superpowers/plans/` the ids
  found with and without fenced blocks are the same sets. CRLF files and repeated headings read correctly.
- **Wording.** No output says "done" or "complete" of a derived count. The hand count carries NOT VERIFIED on the tree,
  the page, `--landed` and `--status`.
- **Cost.** With 499 merged rows, thirteen plans that all declare the wave-2 phrase took 0.33 s of CPU together. The
  merged log is the one `collect` already read. No plan declares a phrase today, so the page costs nothing more yet.
- **Mutations.** All 43 new entries, and the one existing goal-tree entry whose anchor moved, were applied one at a time
  on a clone: each anchor matched, each suite went red, and the named case was among the failures. Read side by side, no
  two make the same change. Pairs that share a case break different halves of it. The unmutated suites of all five
  scripts were green in the same run. The 333 s is 25 goal-tree entries at 12.9 s plus about 11 s; it is the cost of
  that suite, not of repeated entries.
- **Severed call sites.** Each of these went red: `land_plans` removed from `collect`, its notes dropped, its rows
  emptied; the timeline's `landed_change`; `--landed`'s log, its unread reason, its hand count, its exit code, its second
  path; `--status`'s default reader; the `tasks-from:` read in `gen-work-lines`. The two that did not are CL-5. A third
  survivor, the `.strip()` in `cmd_begin`, changes nothing a reader sees, because the plan reader strips too.
- **Anchors:** `check-plan-code.py --anchors .` resolves all 9913 entries once each.

## Why the flagged lines are not loosenings

- `e7afe24ee241`: the same line with `flush=True` added. No condition or exit code around it moved, and a missing plan
  still returns 2 above it.
- `48bac9ada42e`: the returned agenda gains `until`. `parse_agenda` now refuses an agenda without that line (run:
  `Malformed: no until: line`), so it is stricter than master.
- `45cea1cdaaf2`: a self-test fixture that gained the `until:` line the stricter parser requires. Its `except` branch
  still fails the case by name.

## Not run

- `scripts/check-selftest-counts.py` was started under a machine load of 100 to 300 and had not finished when this was
  written.
- The full `--mutate` sweep, the document guards, and CI.
- The page in a browser. Its plan row was judged from the suite's page case and its mutation.
- A live `goal-tree.py` build with GitHub: `collect` was driven with `gh` answering an error.

## Loosening answers
LOOSENING-CHECK e7afe24ee241: not a loosening
LOOSENING-CHECK 48bac9ada42e: not a loosening
LOOSENING-CHECK 45cea1cdaaf2: not a loosening

VERDICT: NOT CONVERGED
