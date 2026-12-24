Reviewed head: 36da72921db6e0d2f4950142bd3500f7cdab8f51

Round 3, Claude half, backlog #999 slice C. Scope: the round 2 fold (`966c4e4f2..36da72921`), with the slice
(`7bdadbe85..36da72921`) as context. The self-tests ran; see Held.

## Findings

### CL3-1 — NIT — the stated date bound is true only of a date written year first

- **Where:** `scripts/goal-tree.py:2883` ("A date written with its year names nothing and ends the list"), its twin at
  `docs/superpowers/plans/2026-12-22-status-followups-997-999.md:838`, and the `tasks_named` docstring ("a date is
  neither").
- **Input:** `tasks_named("Explain wave 2 Tasks 1 and 12/23/2026", "explain wave 2")`.
- **What happens:** `['1', '12', '23', '2026']`. Likewise `Tasks 1, 23.12.2026` gives 1 and 23, and `Tasks 1, 20261223`
  gives 1 and 20261223. `TASK_DATE` matches only `YYYY-M-D` and `YYYY/M/D`.
- **What should happen:** the sentence should state the form that is handled. The code need not change: of 1,992
  `origin/master` subjects none holds such a date in a task list.
- **Caused by the round 2 fold:** the sentence yes, the behaviour no. `966c4e4f2` returns the same four ids for this
  input and does not contain the sentence.
- **Proposed fix:** "A date written year first (`2026-12-23`, `2026/12/23`) names nothing and ends the list; any other
  date is read as numbers", in both places, and "a year-first date" in the docstring.

### CL3-2 — NIT — the reason beside the backlog holder pin names the wrong file as the quoter

- **Where:** `scripts/check-plan-code.py:663-664`: "check-plan-progress.py now loads backfill-work-lines.py, which
  quotes the path".
- **Input:** a search for `backlog.md` in `scripts/backfill-work-lines.py`.
- **What happens:** 0 matches, quoted or not. It is a holder only through its own import closure: `_import_names` gives
  it `check-docs.py`, which does quote the path. The other two links of the sentence are right, and so are the pin and
  its count: with `backfill-work-lines.py` emptied, `check-plan-progress.py` and `check-compaction-boundary.py` stop
  holding.
- **What should happen:** the reason should name the file that quotes the path. Someone re-measuring the pin from this
  sentence looks for a literal that is not there.
- **Caused by the round 2 fold:** no. The same words are in `966c4e4f2`; the slice added them.
- **Proposed fix:** "now loads backfill-work-lines.py, whose import closure reaches check-docs.py, which quotes the path".

Neither finding changes an answer that any surface prints.

## Held

**Suites** (worktree, temporary HOME and TMPDIR), all rc 0: goal-tree 1066/1066, check-plan-progress 73/73,
gen-work-lines 58/58, check-plan-task-order 23/23, begin-plan 153/153, backfill-work-lines 269/269,
check-compaction-boundary 107/107. `check-plan-code.py --anchors .`: every anchor resolves exactly once.

**(a) Every surface says the same thing.** In a constructed repository with its own bare origin (`gh` stood in through
`main(run=)`), five plans were read through `--landed`, `check-plan-progress.py --status`, the printed plans block and
the page: counted (1 of 2), NOT DECLARED, NOT READ through a longer phrase in `archive/q.md`, `tasks-from:` (0 of 3),
and a phrase no subject carries. The task wording was identical on all four. After two more merged subjects and two
edited plans, a second snapshot gave these timeline lines, each matching the block: `counted 1 → 2 of 2`,
`slice 0 → 2 of 3`, `undecl NOT DECLARED → 1 of 1`, and, for a NOT READ whose reason changed,
`overlap NOT READ, but which tasks, or why, changed`. `--status` adds its own suffix, and "treat this line as NOT RUN"
when the answer is NOT READ.

**(b) The pins.**
- Shipping edges, by the script's own `edges_at`: 461 at `7bdadbe85`, 465 at HEAD. Gained: exactly the four edges the
  comment lists. Lost: none.
- Holders: the three added are real holders. The reason is CL3-2. An `open` audit hook on the three suites saw 0 opens
  of any `backlog.md`; the control, check-features, saw 37.
- `backfill-work-lines.py` exclusion: true. Of the scripts that reach it by an executable edge, all are themselves
  excluded except `batch-ci.py` and `check-selftest-counts.py`, which no component contains. No hook, command or skill
  names it.

**(c) `check-plan-task-order.py`.** Return code and full output compared with `7bdadbe85` on 251 plans (committed and
private): 0 differences.

**The fold's claims.**
- Old and new `tasks_named` over 1,992 `origin/master` subjects: 112 name a task, 0 read differently.
- Each of the 11 mutations the fold added or re-bound, applied by hand: the named case goes red for all 11, with the
  control green (49 cases, the two functions holding this slice's cases). Ten turn only that case red; the dropped
  id letter turns nine others red too.
- Recursion: a longer phrase in a subdirectory, through a symlinked file, or under a plan directory that is itself a
  symlink is found. A symlinked subdirectory and an unreadable one are skipped, as the bound states; a symlink loop
  ends. A dangling `.md` link and a directory named `x.md` give NOT READ, which is loud. A README quoting a marker inline
  or in a fence declares nothing; one with a bare marker line declares it, as any plan would. The plan itself, also when
  reached twice, is no overlap. On the real trees recursion reaches no extra file today, and the read takes 0.10-0.28 s.

## Not checked

- No `--mutate` run. The kill check ran only the two case functions of this slice, not all 1066 cases per mutation.
- `check-plan-code.py` and `check-shipping-sets.py` self-tests: not run, red here for want of node_modules. Their pins
  were checked by calling their functions.
- "Child processes included" in the holder comment: my audit hook logged one process per suite, so it does not show
  whether a child that drops the environment opens the file.
- The rendered page was read as text, not looked at in a browser. Live `gh` was not used.
- The sweep-growth figure (791 s) was not re-derived.

VERDICT: CONVERGED
