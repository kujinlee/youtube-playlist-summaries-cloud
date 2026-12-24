# Architecture review (Phase 6): the self-tests of the split-`verify` readers (backlog #1026; branch `fix-1026-verify-halves`)

## Verdict

**CHANGE THE SHAPE OF THE CASES in `compaction-state.py`, and delete one duplicated clause there. No redesign.**
`gates-for-pr.py` is kept as it is: its cases already have the right shape. The thrashing has a cause in the design,
and it is small: `ci_runs_real_time` answers with the FIRST reason it finds, and 34 of its 42 refused inputs are
asserted only as "refused". Whenever a fold adds or moves a clause, an older case can go on passing for a different
reason. One clause is also a second statement of a rule the same function states twice more, and that is where
round 3's CL-1 sits.

Read at HEAD `a0dd2556e` (round 3 ruling). Nothing in the worktree was edited except this file. Every run was on a
scratch copy, with a temporary HOME, and a green control first (145 of 145 in real time, 143 of 143 under the marker;
`gates-for-pr.py` 100 of 100).

`python3 scripts/check-review-decision.py --subject fix-1026` (exit 1):

```
ARCHITECTURE_REVIEW — thrashing: 'self-tests' carried fix-induced findings in r2 and r3
  scope-rank: NO LEAD — 2 components tied at 3 appearance(s)   tied: self-tests, yaml-reader
```

| Question | Answer |
|---|---|
| 1. A cause in the design? | **Yes, in the cases of one reader**, plus one duplicated clause. Not in `gates-for-pr.py`. |
| 1b. Does having two readers cause it? | **For CL-1, yes** (Finding 2). For CL-2 and round 2's CX-3, no. |
| 2. Can a redesign remove the class for less code? | **A change of case shape can.** Full delegation also can, but it changes behaviour (Finding 4). |
| 3. Do the round 3 rulings stand? | CL-2 to CL-5 stand. **CL-1 is changed**: remove the clause, not only assert its sentence. |

## Finding 1: the two readers differ in what a case can see

| | `gates-for-pr.py` `split_problems` | `compaction-state.py` `ci_runs_real_time` |
|---|---|---|
| What it returns | a list of EVERY problem | the FIRST problem, one string |
| How its cases assert a refusal | by the sentence: 55 `names(...)` calls, 6 `opened(...)`, exact lists | 34 of 42 refused inputs only as `is None` / `is not None`; 8 by a sentence |
| Refusals asserted only as "refused" | **0** | **34** |

Each of the 42 refused inputs was replayed with the clause that refused it switched off (a probe that numbers the 8
`return <sentence>` sites of `_self_test_step` and `ci_runs_real_time`).

| Of the 34 asserted only as "refused" | Count |
|---|---|
| Accepted, or a crash, once their clause is off: the case does prove its clause | 28 |
| Still refused, by ANOTHER clause: the case cannot tell which one answered | **5** |
| Still refused only because of how the probe switches a clause off (bare `needs: a, b`) | 1 |

The 5 are: the aggregate's `if: false`, `if: success()` and `continue-on-error: true` (case *"the aggregate's own
`if:` is allowed ONLY as `always()`"*), and a half's `if: false` and `continue-on-error: true` (case *"refused when
that half may not run or not fail"*: since backlog #1026 the half allow-list answers first, the job-key clause second).
CL-1 is the first two of the five. Round 2's CX-3 was the same class in the other reader, and it is closed there by
the form `opened(...)` now has: its own sentence plus a control.

Manifest entries whose edit lies inside the readers, each applied alone and the suite run:

| Manifest | Entries run | Killed by the named case | Survive |
|---|---|---|---|
| `compaction-state.json` (`_block` to the end of `ci_runs_real_time`) | 18 | 16 | **2**: CL-1 and CL-2, as round 3 said |
| `gates-for-pr.json` (`verify_halves` to the end of `split_problems`) | 34 | 34 | 0 |

## Finding 2: CL-1 is a rule stated three times, and the loop is the copy that can go

"The aggregate's `if:` must be `always()`" is stated in `split_problems`, in the loop of `ci_runs_real_time`
(`if k and k != ("if", "always()")`), and since round 2 in the line after that loop. The comment four lines below says
the aggregate's allow-list is "gates-for-pr's, never a second copy here". The loop is a second copy.

Measured, with the loop's five lines deleted on a scratch copy:

- the suite is 143 of 143;
- 13 aggregate texts (one `if:`, two in either order, a quoted or `${{ }}` form, an upper-case `IF:`, a comment after
  it, `continue-on-error:` true and false, none) are accepted or refused exactly as at HEAD: 2 accepted, 11 refused;
- the round 2 entry (*"an aggregate with no `if: always()` is accepted"*) is killed by its named case, which reads
  `[True, True, True, False, True]`; the entry for the aggregate's allow-list is killed by its own.

So the loop refuses nothing that the next line or `aggregate_problems` does not. Asserting its sentence, as ruled,
would kill the mutation (measured: the case then reads `carries no if: always()` where it expects `if: false`), but
it keeps two clauses for one rule and makes a case depend on their order. Removing the loop is five lines fewer, one
manifest entry fewer, and nothing left to unbind.

## Finding 3: CL-2 is not this class, and no case shape would have caught it

The round 1 fold hands `_self_test_step` one job's lines, so the mutation that reads past `steps_end` can no longer
reach another job. The case's sentence is the same before and after. Only running the entry shows it, and the sweep
does that on every PR that touches the manifest. The ruling (a case for a list under a LATER key of the same job)
is right. What would have caught it earlier is running the reader's own entries after a fold that changes what a
reader is given: 18 entries, about 9 s each here.

## Finding 4: full delegation was tried and is not owed by this change

The split branch (16 lines) was replaced by three that return `gates.split_problems(ci_text)[0]`. 8 cases went red;
6 after the fixture was given `timeout-minutes:`. The 6 are real changes: a one-half aggregate and a job with no
timeout become refusals, and 5 manifest entries lose their anchor. That is a change of what `ci_runs_real_time`
accepts, at the round cap. It is the coordinator's call to file; it is outside backlog #1026.

## What the fold should do

1. **CL-1, changed.** Delete the loop over `own_keys(REQUIRED_JOB)` in the split branch (five lines). Retire the
   manifest entry *"#1021: any `if:` on the aggregate passes..."* and lower its count in `expected_mutations.py`.
   Keep the round 2 entry. Reword the docstring's "allowed nothing else" to say the allow-list is what refuses it.
2. **Shape, new.** In `compaction-state.py`'s self-test, one helper next to `wf()`: `why(text)` returns None when
   accepted, else the first of a fixed tuple of clause keys found in the answer (`"is not a step directly under"`,
   `"the required check"`, `"carries no `if: always()`"`, `"allow-list"`, `"no `run:"`, `"may not run or not fail"`,
   `"is named in the workflow"`), else the answer itself. Replace `ci_runs_real_time(x) is None` and `is not None`
   with `why(x)` in the 13 cases that use them, and write the key as the expected value. Cases are edited, none added.
   After step 1 the aggregate's three refusals read `carries no if`, `carries no if`, `allow-list`; a half's
   `if:` and `continue-on-error:` read `allow-list`. Done when no refused input of this reader is compared to None.
3. **CL-2, unchanged.** Add the later-key input to the *"job OTHER than the required one"* case (expected key
   `"no `run:"`), and point the entry's name and `expect` at what it now proves.
4. **CL-4, unchanged.** One sentence in the docstring's bound: a key is seen only when written plainly, `key:`.
5. **CL-5, unchanged.** `drop_comment` before a step line is compared, in both readers, with a case for each form.
6. **After each reader edit**, apply that reader's manifest entries on a scratch copy (`--only`, or by hand) before
   the round is declared built. Step 1 moves anchors: run `check-plan-code.py --anchors .`.
7. **CL-3, last.** Recompute the growth row after steps 1 to 5; step 1 removes an entry, so the shortfall changes.

## Bounds

- The probe switches off one `return` at a time. It cannot see a clause inside `gates-for-pr.py` that shadows
  another one there; that reader returns every problem, and its cases name theirs.
- "13 texts" is a hand-picked list, not a fuzz run. Round 3's fuzz (31,086 edits) was not repeated without the loop.
- The `why(...)` helper was run on one case only (the aggregate's), with and without the CL-1 edit. The other 12
  cases were not converted here; the expected keys above come from the probe's record of which clause answered.
- CL-2's new case, CL-4 and CL-5 were not built or run here.
- `check-plan-code.py --mutate` was not run, as instructed. Entries were applied by text replacement on a copy, under
  the marker, so the two real-time cases were not in those runs. GitHub's runner was not observed.
