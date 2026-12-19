# Architecture review (Phase 6) — where a met ledger entry stops being read as work in flight (backlog #996, backlog #1000; branch `plan-996-1000`)

Convened 2026-12-18 by round 3 of `plan-996-1000`
(`docs/reviews/coordinator/plan-996-1000-r3-coordinator.md`): rounds 2 and 3 each carry a finding caused by the
fold before it, in the component `derive-seam`. Subject: the plan
`docs/superpowers/plans/2026-12-18-goal-tree-true-status.md` at `f37b00c0f`, and the code it plans to change —
`collect`, `derive`, `derive_thread`, `derive_agenda`, `_checkout_facts` and `agenda_digest` in
`scripts/goal-tree.py` at the same commit. Nothing in `scripts/` was edited: this document names the change, and
the plan fold in the same commit writes it into the plan's tasks. No ADR is reopened. Of the 16 decisions in
`docs/adr/`, three touch this script: ADR-0010 (the goals view is rebuilt from its sources), ADR-0014 (a guard's
`main` is driven by its self-test) and ADR-0016 (names live in one node tree). The redesign keeps all three, and
leans on ADR-0014 for its end-to-end case. `CONTEXT.md` has no term for a met entry.

`python3 scripts/check-review-decision.py` at this head, run for this review once round 3 was recorded:

```
ARCHITECTURE_REVIEW — thrashing: 'derive-seam' carried fix-induced findings in r2 and r3
  branch=plan-996-1000  subject=plan-996-1000  scope=one-round  rounds=3  bug_hunts=3  undecidable=0  tree_reviewed=True
  scope-rank: NO LEAD — 3 components tied at 2 appearance(s) — first place is the tie-break, not evidence
              tied: derive-seam, evaluator, unread-audit
              ranking: derive-seam > evaluator > unread-audit
```

The ranker reports a three-way tie, so all three components are read below.

## Verdict

**`derive-seam`: thrashing, and a redesign removes it. `unread-audit`: a prose floor. `evaluator`: stable.**

Every plan round so far placed the decision "this entry's finish line is met, so it is not flying" INSIDE
`derive`, and then taught readers of the ledger about it one at a time. Three folds, three missed readers:

| Round | Finding | The reader that was not taught |
|---|---|---|
| 2 | R2-CX-1 (High, caused by the round-1 fold) | a live thread's `entries`: `blockers`, waits, owed keys, running worktree |
| 3 | F1 (High, caused by the round-2 fold) | `agenda_digest`'s stray-checkout loop, through the worktree a `looks_done` item no longer carried |
| 3 | F2 (High, present since round 1) | `derive_agenda`, which is handed `src` OUTSIDE `derive` and never saw a verdict at all |

F2 is the telling one. It was not caused by a fold; it was invisible to two rounds because the seam was in the
wrong function. `main` calls `derive` and `derive_agenda` side by side on one `src`
(`goal-tree.py:5494`–`5503`), and hands `record_agenda` a `src` before `derive` has run (`:5482`). Any decision
made inside `derive` is a decision one of three readers of `src` makes alone.

A redesign that moves the decision to the one place every `src` comes from removes the class. It was prototyped
against the real, unedited module for this review (below), and it is small: one function called once, four
readers that ask for every entry by name, and five readers that are not edited at all.

## Question 1 — thrashing or prose floor, finding by finding

| Finding | Component | Caused by the previous fold? | Reading |
|---|---|---|---|
| R2-CX-1 | `derive-seam` | yes (round 1) | **thrash**: a per-reader filter missed a reader |
| R2-CX-5 | `derive-seam` | yes (round 1) | a carried field (`since`) missing at some item builders — the same shape, one level down: a per-site addition missed a site |
| R2-CX-6 | `derive-seam` | no | a placement the plan had not enumerated (parked under a goal) |
| F1 | `derive-seam` | yes (round 2) | **thrash**: the split that fixed R2-CX-1 dropped a field another reader keyed on |
| F2 | `derive-seam` | no | **the class itself**, unseen because the seam was inside one of three readers |
| L1, L2 | `derive-seam` | no | L1 is a second copy of an id rule (raw against cleaned); L2 is an unstated consequence |
| R2-CX-2 | `unread-audit` | yes (round 1) | an identity case that a later task would break |
| F3 | `unread-audit` | yes (round 2) | **prose floor**: a `print` scope with no function named to print it |
| R2-CX-3, R2-CX-4 | `evaluator` | no | semantics of damaged data; wording of a blocked finish line. Both closed by a measured reference block |
| L3 | `evaluator` | no | cosmetic; declined |

`unread-audit` meets the letter of the arming condition (a fold-caused finding in two consecutive rounds) and not
its substance. R2-CX-2 and F3 are both about ONE sentence — how a `--print`-only fact is audited — and F3 is
closed by naming one function, `behind_line(src)`, outside the snapshot. No structure is wrong; nothing is
filtered per consumer. If round 4 finds a THIRD finding there caused by this fold, that reading was wrong and the
print-only row should leave `UNREAD_AUDIT` for its own two-line case.

`evaluator` has no fold-caused finding in any round. Reusing `_declared_blockers` → `_blocker`, the round-1
BLOCKER's fix, held through two rounds.

## Question 2 — can a redesign remove the class?

The class: **a verdict about a ledger entry is computed in one place and must be honoured by every reader of the
ledger, and the set of readers is open.** Every production read of `src["ledger"]` at `f37b00c0f`
(`grep -n 'src\["ledger"\]' scripts/goal-tree.py`, lines below 5560, where the self-test begins):

| # | Site | Code | What it feeds |
|---|---|---|---|
| 1 | `derive_thread`, `:1310` | `flying_here = any(not is_parked(e) for e in src["ledger"] if _ledger_refs(e) & _thread_refs(t))` | whether a ticked row's thread still reads as in flight |
| 2 | `derive_thread`, `:1372` | `naming = [e for e in src["ledger"] if _ledger_refs(e) & _thread_refs(t)]` | `entries` (`:1376`), `blockers` (`:1381`), `parked`, `flying`, the in-flight clause |
| 3 | `_checkout_facts`, `:1460` | `for e in src["ledger"]:` | `decl`: which entry ids declare each active checkout |
| 4 | `derive`, `:1486` | `src = dict(src, ledger=resolve_ledger(src["ledger"], src.get("nodes")))` | a goal written before a rename |
| 5 | `derive`, `:1487` | `goals, thread_problems = ledger_threads(goals, src["ledger"])` | threads the ledger declares |
| 6 | `derive`, `:1499` | `unnamed = [e for e in src["ledger"] if not (_ledger_refs(e) & pairs) and not _SS.waits_on_owner(e)]` | `placed`, `inflight_loose`, `parked_loose` |
| 7 | `derive`, `:1509` | `for e in sorted(src["ledger"], key=lambda e: str(e.get("id", ""))):` | problems with an entry's goal or refs |
| 8 | `derive`, `:1538` | `for e in src["ledger"]:` | a parked entry whose threads have all landed |
| 9 | `collect`, `:2593` | `src["worktrees"] = measure_worktrees(list(src["ledger"]) + [...` | every declared worktree's last change |
| 10 | `collect`, `:2668` | `needs += needs_from_ledger(src["ledger"])` | NEEDS YOU |
| 11 | `derive_agenda`, `:3402` | `d = derive_thread({"key": f"step {n}", "refs": source, ...` (reaches sites 1 and 2) | an agenda step's state and detail — from `main` (`:5503`) and from `record_agenda` (`:3467`) |

Downstream of those, the snapshot keys they build are read by `agenda_digest`, `owed_idle_lines`, `changes`, the
bucket rule and every renderer. `_blocker`, `_pr_state` and `declared_prerequisites` do NOT read the ledger, so
evaluating a finish line does not depend on where the ledger is partitioned.

Production has exactly two calls of `collect` (`:5482`, `:5494`), both in `main`, and no other source of a `src`.

### Option A (chosen) — settle the ledger once, at its source

The last statement of `collect` becomes `return settle_ledger(src)`. `settle_ledger` is pure and idempotent: it
moves every entry that is met and not parked out of `src["ledger"]` into `src["ledger_done"]`, and attaches `dw`
and `since` to NEEDS YOU's ledger items. Nothing downstream filters by verdict, and no verdict is cached: an item
builder that wants `dw` calls the pure evaluator.

| Site | Reaches it how | Edit |
|---|---|---|
| 1, 2, 6, 8, 11 | they subscript `src["ledger"]`, which no longer holds a met unparked entry | **none** |
| 9, 10 | they run in `collect` BEFORE the seam, on the whole ledger — every declared worktree is still measured, and a met entry that waits on the owner is still in NEEDS YOU (P7) | none |
| 4 | must resolve both lists | one line |
| 5 | must be given `ledger_entries(src)`: a met entry's ledger-declared thread still hangs, and the id-sorted claim on a shared ref does not flip when one claimant becomes met | one argument |
| 7 | must read `ledger_entries(src)`: a bad goal is a problem whatever the verdict | one expression |
| 3 | must read `ledger_entries(src)`: otherwise a met entry's building checkout reads `UNDECLARED` | one expression |
| new | `derive_thread` and `derive` build `looks_done` from `src.get("ledger_done")`; `agenda_digest`'s stray note says `looks done` for those ids; `changes` reads both `looks_done` lists | additions, each pinned by a case |

Cost: about 15 lines for `settle_ledger` and `ledger_entries`, four one-line reader edits, the `looks_done`
builders the plan already had, and the plan's Task 3 rewritten. It deletes round 2's `done_when_verdicts` map,
its post-pass in `derive`, and the per-thread split inside `derive_thread`.

The defect it can introduce is the mirror image of the one it removes: **a reader that needs EVERY entry and
subscripts `src["ledger"]` silently loses the met ones.** That direction is chosen on purpose. Losing a met entry
from a list UNDER-claims (a problem line or a checkout label is missing); the old direction OVER-claimed (work
that is finished reads as flying), which is backlog #996 itself. And the under-claim set is closed and small
(sites 3, 4, 5, 7), where the over-claim set was every reader anyone would ever add.

Measured, not argued. The plan's third reference block was run against the real module with NO edit to it:

```text
['B', 'P'] ['A', 'M']
settle twice: True
derive: True
derive_agenda: True | PR #21 open · NO CHECKS · in flight: second half
control, not settled: False | PR #21 open · NO CHECKS · in flight: first half; second half · waits on the owner's call, until 12-25 (ledger entry A)
agenda_digest: True
[None] [['A']]
```

A world with two met entries, settled, is indistinguishable by `derive`, `derive_agenda` and `agenda_digest` from
the same world with those entries deleted (lines 3, 4, 6). Line 5 is the control: unsettled, the agenda step
carries the met entry's work and its wait — F2, reproduced. Line 7 is the predicted new defect, observed
(`None`: `_checkout_facts` no longer finds the declaring entry) and its repair (`['A']` through `ledger_entries`).

### Option B (rejected) — an on-demand predicate, no cached map

Keep the entries in `src["ledger"]`; replace round 2's cached verdict map with a pure `flying(e, src)` that any
reader may call. This closes F2's ordering half: `derive_agenda` can no longer hold a `src` that lacks verdicts.
It does not close the class. Sites 1, 2, 6 and 11 must each be edited to call it, and so must every later
reader; a forgotten call over-claims in silence. It would have prevented F2 and neither R2-CX-1 nor F1. Cost is
similar to A; the failure direction is the wrong one.

### Option C (rejected) — treat a met entry as parked

`is_parked` already keeps an entry out of `flying`. But `entries` carries a parked entry's waits and worktree to
the agenda (`:1376`), the word "parked" on the page would be false, and P14 keeps a met PARKED entry where it is.
It reuses a mechanism by widening what its name means.

### What was not chosen for a reason other than merit

Making `derive` the only reader of `src` (so `derive_agenda` would read the snapshot, not the sources) would
also close F2, and is the larger structural fix. It changes `record_agenda`'s contract and the agenda log's
replay, which this plan does not own. Not proposed here; not filed, because Option A leaves no defect behind
that it would fix.

## The retreat — pre-committed before round 4

A redesign is a bet. This one has **FAILED** if round 4, or the build of Task 3, shows any ONE of:

1. a reader of `src["ledger"]`, or of a snapshot key built from it, that still shows a met, unparked entry as
   work in flight, waiting, owed or running — in any section, agenda steps included;
2. a met entry LOST from a place it must be — no `DONE?` line, no NEEDS YOU item, a building checkout hidden or
   called UNDECLARED — at a site the table above does not already name (sites 3, 4, 5, 7);
3. the twin case (plan Task 3 row 11) cannot be written as stated: the comparison needs a key removed that is
   not in its literal, or a reader needs its own filter to pass.

Observations 1 and 2 are the class reappearing in either direction; 3 is the design's central claim being false.

**Then no fourth patch is written.** The fallback is fixed now, so it cannot be negotiated later:

- S1 ships WITHOUT placement. `settle_ledger`, `ledger_done` and both `looks_done` lists leave the plan. A met
  entry stays where it is today and its line reads `⏳ in flight · DONE? (<evidence>) …` — the verdict as an
  annotation beside the claim.
- Everything else ships as written: the `done_when` field and its evaluator (Tasks 1, 2), the sentence at every
  site (Task 4), the day-one re-declare (Task 9), and all of S2 — backlog #1000's NOT VERIFIED and NOT READ marks,
  the unread audit and the behind-master line.
- Backlog #996's reclassification — a met entry leaving the in-flight counts — goes to its own plan and backlog
  row, and the pull request states that the row's *Fails if* line is NOT met by what merged.

On the decision ladder that is the `split` rung, which the row logged with this review names.

What would NOT trigger the retreat: a finding in `unread-audit` or `evaluator`; a wording finding; a case the
plan should add for a reader the table already names. Under the round cap those are filed.

## What this review did not verify

- The design was not run through the real `collect` or `main`. The prototype calls a reference `settle_ledger`
  on a hand-built `src`. That `collect` reaches its last statement on every path with `fates`, `closed_rows` and
  `branch_rows` already set was read (`return src` appears once, at `:2746`), not executed.
- `mark_needs`, `_entry_ref`, `behind_line` and the `looks_done` stray note are plan text only.
- The reader table is a `grep` for the subscript `src["ledger"]`. A function handed the list as an argument is
  found through its caller's row; a read spelled another way would be missed. Plan Task 3 row 12 turns the table
  into a case that fails by name, with that bound stated.
- No other consumer of the logged snapshot outside `scripts/goal-tree.py` was searched for readers of
  `entries` or `looks_done`.
