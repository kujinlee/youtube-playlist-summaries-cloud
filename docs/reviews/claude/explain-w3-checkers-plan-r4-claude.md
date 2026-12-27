Reviewed head: 7c6f0572d5ff34e2e41115c407debd5ddff396ce

# Explain wave 3 checkers plan, round 4, Claude half

Four findings, all MINOR. Three come from round 3's restructure (what is said about merging), one is an older
wrong number. The method gives the right shared values for all five pairs in both orders.

## Findings

### CL-1 (MINOR): step 2 of the method contradicts the table's last row, and "Register again" can write a second growth line

- **Section:** Slice map, *What can be built at the same time*, step 2, step 3 and the table's last row.
- **Claim:** "in each place of the table, takes `master`'s value whole and drops its own side of the conflict".
- **What is true:** the table's last row is `scripts/sweep-growth.jsonl` and the spend log, "append-only: both
  branches' lines are kept". Both instructions cannot be followed. Read by step 2, the task's own lines go:
  - the growth line comes back, because Register names it;
  - the spend-log line does not come back. No Register step names it (the File map gives it to "every task"), and the
    row names no check for it.
  Read by the last row, the own growth line is kept, and Register then adds it again. I ran
  `check-sweep-growth.py` with one growth line duplicated: exit 0, "allowance 120 s from 2 row(s)". The allowance is
  doubled and nothing is red. Dropping a line of `master` is red (exit 1).
- **Fix:** step 2: "in each place of the table except the append-only one, …". Step 3: "the growth line is not
  written twice: if the branch already has one, its seconds are corrected".
- **Caused by an earlier correction:** yes, round 3's restructure.

### CL-2 (MINOR): the row for the instrument's list in `check-fixture-variation.py` names a check that is not red

- **Section:** the table of shared places, row 6; also Global Constraints, *Counts move with cases* ("a new function
  or parameter moves the list").
- **Claim:** a wrong merge of that list is red by "that script".
- **What is true:** in a scratch copy I removed one real key, `closure_fetch.comp`, from the instrument's tuple. The
  plain run stayed at exit 0 ("fixture variation OK — 3782 parameter(s) examined …") and `--self-test` stayed 87/87.
  In `main`, only `pinned - keys` is a finding (a pinned key the source no longer has). A key the source has and the
  list lacks is never reported. The tree shows it: the instrument has 186 examined keys and 50 are pinned;
  `check-features.py` 24 and 5; `check-anchors.py` 13 and 5; `gen-features-page.py` 50 and 7.
  So the likely merge mistake, a dropped or forgotten entry, is silent, and a builder is not told so. No verdict
  about a project depends on it; what is lost is the later warning when that key stops being examined.
- **Fix:** the row should read: "that script, only for a key the source no longer has. ⚠ A dropped or missing key is
  red nowhere: compare with `analyse()`'s key set by hand". Say in the constraint that nothing asks for the new key.
- **Caused by an earlier correction:** the row, yes (round 3). The sentence in the constraint is older.

### CL-3 (MINOR): rows 1 and 2 name cases that can stay green when a task's own ids are lost; the check that is red is not run locally

- **Section:** the table, rows 1 and 2; method step 4.
- **Claim:** the wrong merge is red by the case of pin W3-2, the case that counts the targets, and the case "the set
  must equal the ids not required".
- **What is true:** I made step 2 without redoing the id part of Register, for the ten ordered pairs.
  - The pin W3-2 comparison was green in all ten: the ids are gone from `WAVE3_REQUIRED` and `ci.yml` alike.
  - The set comparison was green in five orders (3 then 2, 4 then 3, 3 then 4, 4 then 5, 5 then 4) and red in the
    other five, where git had silently kept this branch's deletion from `W3_NOT_YET_REQUIRED`.
  - In the green five, what remains red is the ratchet in the real `--wave 3 --run --require …` step: a target that is
    MET and not required exits 1 with "add it to --require". *Before every push* leaves that step out, so step 4 is
    green locally and CI is red. Nothing wrong reaches `master`.
  Skipping the whole of Register is also caught by the counts.
- **Fix:** add to rows 1 and 2: "if the ids are missing from all three places alike, only CI's W3-2 step is red (the
  ratchet)".
- **Caused by an earlier correction:** yes, round 3's restructure.

### CL-4 (MINOR): "past the harness's own 600 s refusal with this plan's entries" is not what the harness computes

- **Section:** Global Constraints, *Mutations run locally only where they are short*.
- **Claim:** `check-features.py`'s sweep is "541 s today and past the harness's own 600 s refusal with this plan's
  entries".
- **What is true:** `sweep_estimate` in `check-plan-code.py` is control time × (entries + 1), and
  `LOCAL_SWEEP_BUDGET` is 600. Today: 6.6 × 82 = 541 s. With the plan's five or six entries: about 574 to 581 s,
  below 600. It passes 600 only if the new cases slow the suite. The rule for the builder (CI's shards are the
  evidence) is still sensible.
- **Fix:** "541 s today and close to the harness's 600 s refusal with this plan's entries".
- **Caused by an earlier correction:** not by round 3's restructure; I did not trace which round wrote it.

## Remarks, no change required

- The row for `expected_mutations.py` holds, but by the mode `check-plan-code.py --self-test` (two cases red with 286
  written as 285). `--anchors .` stays at exit 0 with the wrong count. *Before every push* runs the self-test.
- Replacing `lexists` by `exists` in cut L is killed by case L6 alone, and no planned entry holds it.
- `W3_SUITE_LISTS` is best written one entry a line. On one line, "both sides are kept" gives two assignments, and
  the second wins.

## R1. The restructure

I made a throwaway repository from cut-down copies of the real places (instrument, `ci.yml`,
`expected_mutations.py`, `sweep-growth.jsonl`) and merged all five pairs in both orders, each once with equal and once
with unequal changes of the counts: 20 merges.

| Pair, both orders | Required (of the nine) | Not yet | Cut L | Cut N |
|---|---|---|---|---|
| 2 + 3 | 5 | 4 | `check-features` | `check-anchors` |
| 2 + 5 | 5 | 4 | `check-features` | `gen-features-page` |
| 3 + 5 | 4 | 5 | not yet | `check-anchors`, `gen-features-page` |
| 4 + 3 (after 2) | 7 | 2 | `check-features` | `check-features`, `check-anchors` |
| 4 + 5 (after 2) | 7 | 2 | `check-features` | `check-features`, `gen-features-page` |

After steps 1 to 3, in all 20: `WAVE3_REQUIRED` equals W3-2's line and holds both tasks' ids; the not-yet set is its
complement; both suite lists and both growth lines are there; and the docstring count and the pin equal the merged
suite's and list's length. For 2 + 3 with equal changes git leaves 373 and 286 and the right numbers are 374 and 287.

**Where git merges silently.**
- The docstring count and the pin, whenever both branches wrote the same number. The merged number is one short.
  Register derives both again, so the method is right there. With unequal changes git reports a conflict, and
  `master`'s value is still short until Register is redone.
- A deletion from `W3_NOT_YET_REQUIRED` outside a reported hunk, and in some pairs an added `W3_SUITE_LISTS` entry.
- Always reported as conflicts: W3-2's line, `WAVE3_REQUIRED`, `WAVE3_CUTS` and `sweep-growth.jsonl`.

In orders 3 then 2 and 5 then 2, `master`'s side of the W3-2 hunk also took away the neighbouring W3-3 step in my
stand-in. Task 2's Register adds it again, so the result was right.

**The table.**

| Row | Is the named check red? |
|---|---|
| `WAVE3_REQUIRED` and W3-2's line; not-yet set | when they disagree, yes; not when all agree on the loss (CL-3) |
| `WAVE3_CUTS` | as the plan says, including its warning (read) |
| docstring count | yes (read in `verdict`, not run) |
| mutation counts | yes, by `--self-test` (run) |
| fixture-variation list | no for a dropped key (CL-2, run) |
| `timeout-minutes` | nothing is red, as the plan says |
| growth line, spend log | a lost line of `master`: yes. A doubled line: no. The spend log: no check named (CL-1) |

## R2. The faulting run with no goal tree

I prototyped cut L in a copy of `check-features.py`.
- Every fault is still printed, the exit code is 1, and the sentence is there once, as the last `note — ` line.
- It is absent with a file at either path, and on every refusal.
- All 46 rows I ran (the 44 and the plan's two) come out as asked, rows 2 to 6, 10, 19, 27, 29, 31 and 33 among them.
- L1 to L10 hold on the prototype. On today's script L1, L7, L8 and L9 fail, as planned.

| Mutation applied | Cases that go red |
|---|---|
| either file missing counts as "no goal tree" | L3, L6; rows 8 and 9 |
| the flag is ignored | L7 |
| the skip is dropped | L1, L8, L9, L10 |
| the faulting run is silent | L9 only |
| the faulting run always says the sentence | L10 only |

No planned case fails to go red under its mutation.

## C. The walk

| Task | Required targets of this plan on its pull request | Why green |
|---|---|---|
| 1 | none new; the page plan's 18 | the nine new ones are red and unrequired, which the step only prints. `w3-mutations-grew` is met by the instrument's twelve entries |
| 2 | three | cut L is in, W3-3 is in `ci.yml`. The cut's new entries are read as met because N-F1's printed line is in the same task |
| 3 | two more, for `check-anchors.py` | its printed line comes before it is registered |
| 4 | two more, for `check-features.py` | the printed line is there since Task 2; the list and `suite_rc` come here |
| 5 | two more, for `gen-features-page.py` | same; `w3-suites-fresh` and `w3-home-page-unchanged` stay required and are not weakened |
| 6 | none; all 27 are already required | case A8 now holds each cut's scripts |
| 7 | none; documents only | nothing in the step changes |

No task needs a name that a later one makes. This walk is read from the code and the plan, not run in CI.

## Held

- **R1, R2:** as above, less CL-1 to CL-3.
- **A.** Each observation of C1 to C4 and each owner answer (Q1 A, Q2 A, Q5b A) has a task, a target or acceptance
  case, and a named case. I found none without.
- **B.** Counts 132, 38 and 126, all names distinct. Mutation lists 81, 17, 129 and 285. Six case names of
  `check-features.py` and four of `check-anchors.py` hold the three words. Every `expect` of the three lists is a whole
  printed name. The costs are as stated. Red today on the shipped template: rows 1 to 6, 27, 29, 31 and 33, and the
  plan's row 45; the others are green.
- **C.** The order holds.
- **D.** The steps are buildable. With W3-3 added to `ci.yml`, `pre-ci-gates.py --self-test`,
  `check-ratchet-contract.py` and `check-python-pin.py` stay green, so no further registration is owed.
- **E.** With exactly one goal-tree file, or an unreadable one, the prototype never exits 0; with none it says what
  was not checked. `--goal-tree` exits 2 and names one or both missing files. `fixture_git.suite_rc` returns 1 on any
  failure before it looks at skips, so a real failure cannot exit 4.
- **F.** With both files present, the prototype's output and exit code here are byte for byte today's; its suite stays
  132/132 and the existing anchors resolve.
- **G.** 1.5 + 2.2 + 0.7 + 2.2 + 1.4 + 0.6 + 0.4 = 9.0; × 2.11 = 19.0. The floor is 142.3 s, and Task 2's five
  entries cost 25.3 s.

## Not checked

- **R1:** the stand-ins' layout decides which hunks git joins; the real merges may group them differently.
  `check-selftest-counts.py` was read, not run on a wrong count.
- **A, C:** the nine new targets do not exist yet; I did not prototype Task 1 or cut N.
- **B:** most facts of the spec's section 3 were not run again (Gate G0 does that). I did not derive again which cases
  read a real file (the plan's 15, 7 and 1).
- **C, G:** CI's own durations and the new cap.
- **D:** `check-guard-coverage.py` cannot run in my scratch copy, so its verdict on the change is unknown.
- **E:** the NOT-RUN lists were judged from the plan's text only, since the lists are not written yet.
- **F:** `check-anchors.py` and `gen-features-page.py` after cut N were not prototyped.
- As the brief asks, no mutation sweep and no `--wave N --run` was run.

VERDICT: CONVERGED
