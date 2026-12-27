# Architecture review 2026-12-27: wave 3 checkers plan, tasks built side by side

Convened on thrashing in one passage of `docs/superpowers/plans/2026-12-26-explain-plugin-wave-3-checkers.md`,
*What can be built at the same time* (plan review rounds 2 and 3), branch `explain-w3-checkers` at `460a893bd`.
Documents only. Not committed.

## Conclusion

1. **The passage now names no id, no count and no cut** (option a). It gives a method: merge `master` in, take
   `master`'s value in each shared place, do your own task's **Register** step again on it. Each of Tasks 2 to 5 has
   one step with that heading, and it alone says which ids, which cut and which counts the task moves.
2. **The lead held, and it was not the whole cause.** The passage did say the tasks' steps a second time, in general
   words. But two of the steps were also untrue on a `master` where another task had landed, and the passage hid it.
3. **One merge mistake was red nowhere:** a script dropped from `WAVE3_CUTS`. Task 6's case A8 now holds the cuts.

## Why the passage kept going wrong, and whether a restructure removes it

The four tasks differ: Task 2 moves three ids and writes cut L; Tasks 3, 4 and 5 move two and write cut N. A general
sentence about "the second to merge" must either list each task (a copy of four steps) or round them to one shape.
It rounded. Round 1's fix said "adds its own ids" of a set that must lose them; round 2's fix said "its own two ids"
and "the cut" of a task that has three and another cut. Each fix was true of the task its author had in mind. A
passage with no id, count or cut in it has nothing to round, so this kind of finding has no place to land.

| Round | Finding | Under the restructure |
|---|---|---|
| r2 CX-1 | the second task is told to ADD its ids to `W3_NOT_YET_REQUIRED` | gone: the passage names no set operation; each **Register** step says "take the same ids out" |
| r3 CX-1 | "its own two ids" and "the cut" are wrong for Task 2 (three ids, cut L) | gone: the passage names no count and no cut; Task 2's step names its three ids and cut L |
| new | Tasks 4 and 5 said cut N "gains" their script, false when either merges before Task 3 (4 + 3, 3 + 5, 4 + 5) | each step now says: no cut N on `master`, add it; one there, add to it |
| new | the passage called `expected_mutations.py` append-only; it holds one exact count a list, and two branches that add to one list each write a number the merge makes wrong | named as a shared place; the step says the count is the merged list's length |
| new | W3-2's `timeout-minutes` is one line both tasks set, from a `T` read before the merge | named; `T` is read from a run of the merged tree |
| new | the docstring count was "the count its own suite then prints", with no word that it is neither branch's | named so, with the check that reads it |
| new | a merge that keeps one side of `WAVE3_CUTS` drops the other task's script; `w3-mutations-grew` then asks less and stays green | Task 6's case A8 holds cut L's script and cut N's three, written out |

## The pairs, each in both orders

Read against each task's **Register** step as now written; "first" is the task already on `master`.

| Pair | First, then second | Ids | Cut | Result |
|---|---|---|---|---|
| 2 + 3 | 2, 3 | 3 then 5 required; 6 then 4 not yet | L there; N added new | true |
| 2 + 3 | 3, 2 | 2 then 5; 7 then 4 | N there; L added new | true (r3 CX-1's case) |
| 2 + 5 | either | as 2 + 3 | as 2 + 3, with the page script | true |
| 3 + 5 | 3, 5 or 5, 3 | 2 then 4; 7 then 5 | N added new, then added to | true only with the new wording for Task 5 |
| 4 + 3 | 4, 3 or 3, 4 (Task 2 merged) | 5 then 7; 4 then 2 | N added new, then added to; L kept | true only with the new wording for Task 4 |
| 4 + 5 | either (Task 2 merged) | as 4 + 3 | as 4 + 3 | true only with the new wording for both |

`W3_SUITE_LISTS` is one entry a suite and no task writes another's. `sweep-growth.jsonl` and the spend log keep both
branches' lines. W3-2's line and `WAVE3_REQUIRED` are an ordered list: ids are added after what is there, in both.

## Options not taken

- **(b) Derive a value so nothing is merged.** `W3_NOT_YET_REQUIRED` could be the targets less `WAVE3_REQUIRED`. It
  removes one place of eight, and Task 1's case, which holds the set against the ids not required, would then
  compare a value with itself (round 1's CL-3 asked for the literal). The docstring count, the mutation counts and
  W3-2's line are read by checks that want them written. No hours move. Looser, and it leaves seven places.
- **(c) Build the tasks one after another.** No merge of two unmerged branches is left. The price table does not
  move: it counts agent run time. The wait does: Tasks 2, 3 and 5 are 4.3 argued hours, 9.1 at the plan's 2.11, in
  a row, against 4.6 for the longest of them side by side, so about 4.5 hours later. And it does not cure the
  "gains" defect, which is about order (Task 4 before Task 3), not about building at once.

## What would show this wrong

- **The next round carries a finding against the passage or a Register step that this restructure caused.** Then the
  cure is option (c) for the pair concerned, and the passage says so in one line.
- **A builder following a Register step on a merged `master` gets a red check the table does not name,** or a wrong
  value that no check reads. The second is the worse one: it means the table of shared places is incomplete, as it was
  for `WAVE3_CUTS`.
- **Four Register steps drift apart.** Their common lines (counts, `T`) are four copies. They differ only where the
  tasks differ; a fifth copy, in the passage, is what was removed.

## What was run, and what was not

Run: the plan, both Codex rounds and both rulings read; in the instrument, `WAVE3_REQUIRED` (an ordered tuple that
`W3_2` joins), `WAVE3_CUTS`, `_cut_groups` and `w3_mutations_rule` read, which is where "a dropped script asks less"
comes from; `expected_mutations.py` read (its `check-explain-waves.py` line records an earlier merge whose count was
neither branch's, 21 + 6 = 27); the W3-2 step and its cap in `ci.yml` read; the six pairs worked through by hand
against the steps' text; the seven document checks.

Not run: any merge of two branches (no task is built, so there is nothing to merge); whether git reports a conflict at
each shared place or merges it silently, which decides how often step 2 of the method is needed, not whether the
result is right; `check-selftest-counts.py`, `check-fixture-variation.py` and `check-sweep-growth.py` were not run to
see them go red on a wrong merge: that they would is read from what each compares. Codex was not asked.
