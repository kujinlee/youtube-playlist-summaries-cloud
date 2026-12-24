Reviewed head: b9ac06b4cf4e56b03e5f460593e3f5a967f81a35

# Backlog #1036 (the one-pass task reader): round 3, Claude half

Method: the reader at `d91cb2971` and the reader at HEAD were loaded side by side from a scratch copy and run on the
same inputs. Mutations were applied on that copy only.

## Findings

### CL-1 (NIT) No case holds "the list goes on" after a refused range

- **Where:** `scripts/goal-tree.py:2909-2912` (docstring of `_ids_at`), and the note in
  `docs/superpowers/plans/2026-12-22-status-followups-997-999.md` ("so `Tasks 9-3, 5` names 5, as before").
- **Input:** `Tasks 9-3, 5` and `Tasks 1-30, 5`. Both name 5, as the text says. The code is right.
- **What happens:** adding `if not first < last: break`, or `if last > first + MAX_SPAN: break`, after the range line
  leaves all 34 cases of `_plan_landed_cases` green. The existing inputs put the refused range last (`Tasks 9-3`,
  `Tasks 2, 9-3`, `Tasks 1-30`), so neither case can see the list stop there. The other half of the rule (an unreadable
  high end ends the list) is pinned by `Tasks 2, 12-9B, 4`.
- **What should happen:** the sentence that separates the two kinds of refused range has a case for each kind.
- **Fix:** add `Tasks 9-3, 5` and `Tasks 1-30, 5`, each expecting `["5"]`, to the `second dash` case.
- **Reach:** a test gap on invented subjects. No subject on `origin/master` has a refused range.
- **Caused by the round 1 fold?** The behaviour is older. The fold wrote the sentence without a case for this half.

### CL-2 (NIT) The plan note's "two cases" leaves out a range of a number to itself

- **Where:** the same plan note ("descending or too wide"), and line 843 of that file ("descending or wider than 20").
- **Input:** `Tasks 3-3, 5` names 5. The range `3-3` is neither descending nor too wide, and names nothing.
- **What should happen:** say "not ascending", as the docstring of `_ids_at` already does. The code and its case
  (`Tasks 1-1-1`) are right.
- **Reach:** wording, on an invented subject.
- **Caused by the round 1 fold?** The "in two cases" sentence is the fold's. Line 843's wording is older.

## Held

1. **The unreadable high end.** `12-9B`, `1-3rd`, `3-2026-12-23`, `1-12026`, `5b-12026` and a full-width 5 name nothing
   and end the list; ids before them stay. Refused but readable ranges let the list go on. Marks, letters, digits and
   underscores after an id refuse it. Apart from CL-2, the docstrings, comments and note match the code.
2. **Old against new.** 1,992 subjects of `origin/master`, 112 naming an id: 0 differences. 8,404 distinct subjects over
   all refs, unmerged branches included, 677 naming an id: 0 differences. Each was asked with a phrase it carries.
   Of 1,289 distinct commit body lines containing `Task ` or `Tasks `, 1 differs: this branch's own description of the
   old defects. Of 42 subjects I invented in the house style, 5 differ, each where the old reader cut an id out of
   `3rd`, `5B`, `1st` or `5th`, or joined a second dash (`Tasks 1-3 - 12 cases` no longer names 12).
3. **Callers.** The one code caller is `plan_landed`. `check-plan-progress.py` reaches it through `goal-tree.py --landed`,
   and `begin-plan.py` only writes the markers. `--landed` over 251 plan files (`docs/superpowers/plans` and the private
   plans) prints the same bytes under both readers. No code still names a removed pattern.
4. **It never raises.** 300,000 random tails (full-width, Arabic and mathematical digits, superscripts, combining marks,
   a zero-width joiner, a lone surrogate, newlines) raised nothing, and every id was one to four ASCII digits and at most
   one letter. Six long inputs of 100,000 to 300,000 characters took at most 0.17 s each.
5. **Mutations.** All 34 entries this branch added or re-bound were applied one at a time to a copy and run against
   `_plan_landed_cases`, beside a green control: 34 of 34 have one `expect`, and it matches exactly one failing case.
   Of my own breaks, the seven aimed at the fold's clauses all went red: naming the low end, dropping the earlier ids,
   letting the list go on after an unreadable end, skipping the mark check at either end, five digits, and a dash
   before any word character. Three others survived: the two in CL-1, and dropping the final de-duplication, which the
   round 1 ruling declined ("repeats").
6. **Counts.** 1,075 cases pass of 1,075. 21,136 generated tails, and 20,720 before the fold. Mutations 1060, 1075,
   1084, with the added, retired and re-bound numbers as stated. 15 ranges on master, longest subject 207 characters.
   193 s and 117 s match 15 and 9 net entries at 12.9 s. `carries` is byte-identical at `d91cb2971` and HEAD, so the
   round 2 ruling's statement is true. `check-plan-code.py --anchors .` resolves every anchor, and the self-tests of
   `check-plan-progress.py` (73) and `begin-plan.py` (153) pass.

## Not checked

- The full `--mutate` sweep. The 34 entries ran against `_plan_landed_cases`, not the whole suite.
- The served goal-tree page in a browser.
- The CI-only gates, `check-sweep-growth.py` among them.

VERDICT: CONVERGED
