# Round 1 — `goal-tree-true-status-s1` — coordinator — NOT CONVERGED (Claude), NOT CONVERGED (Codex); folded

Subject: goal tree true status S1, backlog #996 (plan `docs/superpowers/plans/2026-12-18-goal-tree-true-status.md`
Tasks 1-5): the ledger's done-when writer, the evaluator, the DONE?/NOT VERIFIED verdict beside every ledger id, and the
replay acceptance. Both halves reviewed head `c802912b5`. Claude (`docs/reviews/claude/goal-tree-true-status-s1-r1-claude.md`)
reported NOT CONVERGED with 1 HIGH, 1 MEDIUM and 3 LOW. Codex (`docs/reviews/codex/goal-tree-true-status-s1-r1-codex.md`)
reported NOT CONVERGED with 2 MEDIUM, one of them the same defect as Claude's HIGH.

```yaml
round: 1
fixes_nontrivial: true
subject: goal-tree-true-status-s1
halves:
  codex: ran
  claude: ran
findings:
  - {id: CL-H1, severity: High, aim: instrument, fix_induced: false, component: goal-tree, disposition: fixed, summary: "two Task 2 mutations (unread to DW_OPEN, abandoned to DW_MET) crashed the suite with KeyError before their named case ran; the verdict buckets are now keyed from the four verdict constants"}
  - {id: CX-M2, severity: Medium, aim: instrument, fix_induced: false, component: goal-tree, disposition: fixed, summary: "the same defect as CL-H1, Codex's half"}
  - {id: CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "a Running-now stray-checkout row named its declaring ledger id with no done-when sentence"}
  - {id: CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "a PR merged into a branch other than master read as a met done-when; it now reads open, its evidence saying not on master's log"}
  - {id: CL-L1, severity: Low, aim: instrument, fix_induced: false, component: goal-tree, disposition: fixed, summary: "the replay's nothing-was-closed check patched ledger_done, which the replay never reaches; it now patches ledger_take, the one function that removes an entry"}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: session-state, disposition: fixed, summary: "the plan-task refusal pattern was case-sensitive; it is now case-blind"}
  - {id: CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree, disposition: declined, summary: "PR #0 and PR #007 are accepted by the shared after/done-when grammar; they evaluate unread, which prints NOT READ, and the fix belongs to the shared grammar"}
```

## Rulings

Every code fix was written test-first, and each new case was seen red on the head's code (`7cc9c09f1`, the review
commit over `c802912b5`) before the fix. Every case builds its own world; the owner's `.claude/inflight.jsonl` and the
served pages were not written.

| Ruling | Findings | What was done, and what was MEASURED |
|---|---|---|
| R1 | CL-H1 = CX-M2 (two T2 mutations crash the suite before their named case) | **FIXED.** `eval_done_when` built its buckets from the keys of `_DW_OF`'s values, so a mutation that remapped `unread` or `abandoned` removed a bucket and the next append raised `KeyError`. The buckets are now `{v: [] for v in (DW_UNREAD, DW_DEAD, DW_OPEN, DW_MET)}`, so every verdict has a bucket whatever the map says. **Red first:** on the head's code, a cut-manifest copy holding only those two entries (see *Mutations*) reported each one as caught by something other than its named case, the suite ending early on `KeyError`. **After:** each entry is attributed to its named case (quoted under *Mutations*). The note in `expected_mutations.py` that said the Task 2 entries were attributed is CORRECTED there. |
| R2 | CX-M1 (a Running-now stray-checkout row shows a ledger id with no sentence) | **FIXED.** `_checkout_facts` now keeps each declaring entry's facts (`declared_items`: id, since, done-when verdict), and the stray row passes them through `_notes`, the same writer every other ledger row uses. **Red first:** the new `_cases_815` case got `(False, False, False, True)` against `want (True, True, False, True)` on the head's code; after, it passes. **Class search** (every place a ledger id is printed): thread detail lines (the same line carries the entry's sentence through the thread's entries), placed, parked_loose and inflight_loose rows (already call `done_note`), ledger problem lines (`<id>: goal …`, a problem, not a status), the changes timeline and the owed-idle lines (by design, plan Task 4's table). One site was NOT changed: the NOT READ checkout line `[declared by <ids>]` in `agenda_digest`, which states a checkout that could not be read, not an entry's status; recorded as a bound. |
| R3 | CL-M1 (a PR merged into another branch reads met) | **FIXED, using only what `_pr_state` already knows.** `_pr_state` already wrote the detail `merged — not on master's log` when GitHub says MERGED and master's log does not name the PR; that suffix is now one constant, `NOT_ON_MASTER`. `_blocker` sets `off_master` on a merged reference whose detail ends with it, and `eval_done_when` files such a reference under DW_OPEN with the evidence `PR #N merged — not on master's log`. `--after` is unchanged (it still reads such a PR done, as before; its own semantics were not this finding). **Red first:** new T2 row 17 got `(('met', 'PR #470 done'), 'met')` against `want (('open', "PR #470 merged — not on master's log"), 'met')`; after, it passes. The same case drives the SAME PR with master's log naming it and requires DW_MET, so the fix cannot pass by never reading met. |
| R4 | CL-L1 (the replay's nothing-was-closed check is vacuous) | **FIXED by pointing it at `ledger_take`,** not deleted. `ledger_take` is the one function that removes an entry; `--done` and `ledger_done` both reach it, so a patch there sees every close path, which the old patch on `ledger_done` did not. The case text names `ledger_take`. |
| R5 | CL-L2 (`_PLAN_TASK_RE` case-sensitive) | **FIXED** (`re.I`). **Red first:** the new session-state case got `([(2, False), (2, False)], True)` against `want ([(2, True), (2, True)], True)` for `task 3` and `TASK3`; after, both are refused by name, exit 2, nothing written. |
| R6 | CL-L3 (`PR #0`, `PR #007` accepted) | **DECLINED.** The done-when parser is `parse_after`, the grammar `--after` also uses; a one-line fix in done-when alone would give the two flags two grammars, which the plan chose `parse_after` to avoid. And it is not silent: `PR #0` names no PR, `_pr_state` cannot read it, and the entry prints `done-when NOT READ`. A fix belongs to the shared grammar, for both flags at once. |

## Codex's LOOSENING-CHECK lines

Codex answered all 8 flagged ids with **not a loosening**, and this round agrees with each one:

`7fc188f468fd` `b75fd4c857f7` `0a1b3601e0e5` `98f47503abc8` `b36b07db4e56` `121eb052761b` `4f9036196a5f` `dfebe5694d52`

This fold loosens no gate. CL-M1 makes a done-when HARDER to read as met (a merged-elsewhere PR is now open); CL-L2
refuses more inputs; CX-M1 adds a sentence to a row; CL-H1 changes no verdict on unmutated code (the four buckets are
the four values `_DW_OF` maps to today); CL-L1 widens what the replay case watches. No exit path changes from non-zero
to zero.

## Mutations

| Manifest | Count | Run (`check-plan-code.py --mutate . --only <script>` in a git-archive copy whose manifest is cut to the entries named) |
|---|---|---|
| goal-tree, head code (red first) | 2 | the two CL-H1 entries alone on `7cc9c09f1`: `FAILED — … 2 mutation(s), 2 killed, 0 attributed to the case each names`, each `matched 0 red case(s) — it was caught by something else: ['suite body ended early: KeyError']` |
| goal-tree, fixed tree | 872 → 874 | 11 entries: the 7 Task 2 evaluator entries (unread to DW_OPEN, final loop tries DW_OPEN first, abandoned to DW_MET, loop returns at first met, fates read as met, the `_declared_blockers` call replaced, the DW_NONE guard), the 2 new r1 entries (CX-M1 stray row drops `_notes`; CL-M1 `_blocker` drops `off_master`), and the 2 re-anchored entries (backlog #650 merged-prerequisite, R1-CL-B1 declaring entry). `OK — … 11 mutation(s), 11 killed, 11 attributed to the case each names, 0 survivor(s)` |
| session-state | 186 → 187 | 1 new entry (CL-L2 pattern case-sensitive again): `OK — … 1 mutation(s), 1 killed, 1 attributed to the case each names, 0 survivor(s)` |

`expected_mutations.py` now matches (goal-tree 872 → 874, session-state 186 → 187), and
`check-plan-code.py --anchors .` resolves every anchor exactly once (121 manifests, 9701 entries). The full sweep was
not run. `sweep-costs.py --fit` still FITS (schedule 3%, other 1% spare), and `check-sweep-growth.py --base origin/master`
refused the committed fold (growth 569.6 s, 37 s past the branch's 533 s row), so ONE row for the fold's own 3
mutations (37 s: goal-tree +25.8 s, session-state +11.3 s) was appended to `scripts/sweep-growth.jsonl`.

## Route and bet

**ACCRETE.** These changes are a bucket initialiser, one constant and one flag carried from `_pr_state` to the
evaluator, one field kept on a checkout and passed to the existing note writer, a replay patch moved to the right
function, one regex flag, three new cases (one edited), and three new mutations (two re-anchored). None came from an earlier fold. This subject's decision-log
row, carrying the bet for round 2, was appended to `docs/reviews/decision-scheme/decision-log.jsonl` before round 2.

**Bound (not fixed here):** the NOT READ checkout line `[declared by <ids>]` names ledger ids without their sentence
(R2's class search); it describes a checkout that could not be read. Whether every such id carries its sentence elsewhere on
the page was NOT VERIFIED.
