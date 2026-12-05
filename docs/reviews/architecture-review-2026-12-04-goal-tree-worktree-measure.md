# Architecture review (Phase 6) — `/goal-tree` Running now, the `worktree-measure` component (backlog #815, PR #700)

Convened 2026-12-04 on THRASHING. In the review subject `goal-tree-running-815`, the component
`worktree-measure` carried a finding caused by the previous round's own fix in round 2 (R2-CX-B1) and again in
round 3 (R3-CL-L2). Subject: `scripts/goal-tree.py` at `d615d823`, the functions `list_checkouts`
(`scripts/goal-tree.py:857-894`), `measure_worktrees` (`:778-830`), the join key `_wt_key` (`:1396-1400`) and
their one call site in `collect` (`:1991-2004`). No code is changed by this review and nothing is committed.
`CONTEXT.md` and the sixteen ADRs in `docs/adr/` were read: `CONTEXT.md` has no entry for worktrees or Running
now, no ADR decides this question, and none is reopened.

## Verdict — MERGE PR #700 AS IT STANDS; backlog #820 is rewritten from four patches into ONE redesign

1. **The thrashing is structural.** One design choice produced every fix-induced finding (see *The cause*).
2. **A redesign removes the class**, and it is small: one probe per checkout, each in its own thread, all under
   one deadline, with a join key that never depends on a filesystem call finishing (see *The redesign*).
3. **The redesign does not have to land before PR #700 merges.** Every defect left in the component is
   labelled on the page (NOT READ or CANNOT RUN), none can occur on this machine today, and the branch is
   strictly better than master, where undeclared work is invisible with no label at all.
4. **Backlog #820 must not be worked as its four listed fixes.** Fixes 1, 3 and 4 are three more patches on
   the same wrapper, which is the pattern that thrashed. They become one item, the redesign. Fix 2 is a
   different component and stays its own item.
5. **Nothing is NEEDS OWNER.** No goal, spec or ADR moves.

## The cause — the time bound wraps the PASS, and identity is read from inside it

The round-1 build had no time bound and computed every `realpath` eagerly. Three rounds then did this:

| Round | Fix | What it broke | Finding |
|---|---|---|---|
| 1 | a total budget for the walk, in a worker thread; identity by `realpath` | the realpaths ran BEFORE the worker started, outside the budget | R2-CX-B1, BLOCKER, fix-induced |
| 2 | the realpaths moved inside the worker; one deadline shared by the listing and the walk | a path the worker never reached has no `real`, so its two spellings stop joining | R3-CL-L1, Low, fix-induced |
| 2 | the same shared deadline | the git listing's own 30 s timeout is outside it and can spend it; the error then names path resolution | R3-CL-L2, Low, fix-induced |
| 2 | (unchanged) the loop under the budget is serial | one stalled checkout uses the whole budget | R3-CL-M1, Medium |

The coordinator's round files tag R3-CL-L1 as component `running-now-join`. Its cause is in `worktree-measure`
(`scripts/goal-tree.py:829-830`), so it is counted here.

**The one choice:** the bound is an outer wrapper around a serial, all-or-nothing loop, in two functions that
each resolve the same paths (`list_checkouts` at `:879`, `measure_worktrees` at `:803`). Two consequences
follow, and each round's fix traded one for the other.

- **A filesystem call is either inside the wrapper or it can hang the page.** Each round found one more call
  outside it (round 2: `realpath`; round 3: the git listing).
- **Whatever moves inside the wrapper becomes "may not have happened".** The join key `_wt_key` reads `real`
  (`:1400`), so moving `realpath` inside made the join depend on how far the loop got.

A fourth round of patches would repeat this. Backlog #820's fix 3 (join unresolved paths by the listing path)
and fix 4 (bound the listing by the remaining budget) each add one more special case to the wrapper.

**Evidence, reproduced at `d615d823`** (scratch harness
`/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/p6_815_proto.py`, four real directories, a
`resolve` that blocks 5 s on `hung`, a 0.3 s budget):

```
HEAD measure_worktrees 0.31s: {'a': 'changed', 'hung': 'unread', 'b': 'unread', 'c': 'unread'}
HEAD join keys of 'b' (relative) and its absolute spelling: b | /…/tmpz9b1emg1/b
HEAD list_checkouts: (None, "the checkouts git listed were not resolved within 0.3 s …") 0.30s
```

`b` and `c` were never looked at, the two spellings of `b` do not join, and the whole listing is CANNOT RUN.
`python3 scripts/goal-tree.py --self-test` at this head: 686 of 686 pass.

## What was measured on this machine

Script: `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/p6_815_measure.py`, run 2026-12-04
against the 44 checkouts `git worktree list` names besides the main one.

| Measurement | Result |
|---|---|
| Serial walk of all 44 (the shipped design) | 6.67 s, against a 20 s budget (`MEASURE_BUDGET_S`, `:775`) |
| Per checkout | median 0.128 s, slowest 0.320 s, about 6,570 entries each |
| One thread per checkout | 4.42 s |
| A pool of 8 threads | 4.15 s |
| Filesystems the 44 checkouts sit on (`df -P` per path) | one, the local disk `/dev/disk1s1` |
| Unreadable | 1 (`wt-b2`, its directory is missing) |

Two things follow. Threads buy **isolation, not speed** (1.5 times faster, no more). And the budget is reached
by **count**, not only by a stall: at 0.15 s per checkout, about 130 checkouts fill 20 s. That is three times
today's number, and stale checkouts are never removed by anything in this component.

## The candidates

### (b) A cheap signal instead of the file walk — REJECTED, it brings back the defect #815 fixes

Measured over the same 43 readable checkouts, the cheap signal being the newest of `HEAD`, `index` and
`logs/HEAD` in the checkout's git directory:

```
cheap signal older than full walk by >1 min: 27 of 43 ; >30 min: 27
building by full walk: 4; by cheap signal: 2; full-building that cheap calls quiet: ['goal-tree-running-815', 'transcript-page']
    goal-tree-running-815 full age 1.4 min, cheap age 122.3 min
    transcript-page       full age 4.0 min, cheap age 90.4 min
```

Two of the four checkouts changed in the last 30 minutes would read quiet. An agent that edits files and has
not yet staged or committed moves none of the three git files. That is active work shown as nothing running,
with no label: backlog #815's own failure. It would also be a second measure of activity beside the watchdog's
(`scripts/agent-watchdog.py:227`, `newest_change_ns`), where backlog #672 decided there is one.
- Removes: the walk's cost, and most of the need for a bound.
- Costs: correctness, as measured.
- Adds: a second activity rule that can disagree with the watchdog.

### (c) Measurement moved out of the page build into a cached probe — REJECTED

- Removes: the bound from the page build.
- Costs: the reading is no longer taken at the reader's clock. Running now judges each checkout against the
  time the page is built (`:2528-2537`); a cache adds an age of its own that every line must then state.
- Adds: a cache file with a writer, a freshness rule and a "cache missing or stale" state; a second process
  to start, watch and bound. The stalled filesystem is not removed, it moves into the probe.
The page already has an outer bound for the pressed rebuild: 60 s, with the process group killed
(`scripts/regen-pages.py:175`).

### (a) A per-checkout slice of the budget, still serial — REJECTED as the lesser form of (d)

- Removes: R3-CL-M1 (one stall no longer starves the rest).
- Costs: the slice must be chosen. 20 s over 44 checkouts is 0.45 s each, close to the slowest real walk
  (0.32 s), so a slow healthy checkout reads NOT READ; a larger slice lets several stalls add up past the
  budget.
- Adds: a new constant to tune. It leaves R3-CL-L1 and R3-CL-L2 in place.

### (d) RECOMMENDED — one probe per checkout, all started at once, one shared deadline, a total join key

Six rules. Each removes something named above.

1. **One function probes ONE path**: it resolves it, checks it exists and measures it, and writes one result
   into a slot that belongs to that path alone. No lock and no shared `done` map.
2. **Every probe runs in its own daemon thread, and all start before any is waited on.** The caller then
   waits for each until the one shared deadline. A probe not finished reads NOT READ. One stalled checkout
   costs only itself. (Removes R3-CL-M1.)
3. **The join key is TOTAL.** It is the `realpath` when the probe got one, else
   `normpath(join(main, path))`, a string operation that touches no filesystem. `_wt_key` reads that one
   field. No reading is ever without a key. (Removes R3-CL-L1 for a relative spelling.)
4. **Each path is resolved ONCE.** `list_checkouts` runs git and parses, and no longer resolves anything; its
   thread and its all-or-nothing `identify` (`:877-889`) are deleted. The main checkout is one more path in
   the same probe set. A record is the main one when its key equals the main checkout's key. If no record
   matches, the answer is CANNOT RUN, as today.
5. **The git listing is bounded by the same deadline and names itself**: its timeout is
   `min(30, remaining)`, and running out says *the listing used the whole budget*. (Removes R3-CL-L2.)
6. **Two spellings of one directory are probed twice and merged after**, by key. That costs one extra walk
   in a rare case and removes the "already measured" check from inside the worker (`:810-812`).

**Prototype, same harness, same stall:**

```
PROTO 0.30s: {'a': 'changed', 'hung': 'unread', 'b': 'changed', 'c': 'changed'}
PROTO join keys of 'b' and its absolute spelling equal: True
PROTO both spellings UNRESOLVED: {'b': 'unread', 'abs-b': 'unread'} keys equal: True
```

- **Removes:** the class. No call on a checkout path can be outside the bound, because the probe is the only
  place such calls are made; and no join can depend on progress, because the key is always there.
- **Costs:** a rewrite of about 120 lines in two functions and their call site; the mutations anchored there
  (30 were added across the two folds, per `scripts/sweep-growth.jsonl:68-69`) must be re-anchored; up to one
  leaked daemon thread per stalled checkout instead of two in all (the process is short-lived; round 3 already
  accepted this).
- **New surface, stated so the next review starts from it:**
  - 44 threads at once. Measured: 4.42 s, no faster than a pool of 8. A pool is NOT a substitute: a pool of 8
    is starved by 8 stalled checkouts, which brings R3-CL-M1 back.
  - An unresolved SYMLINK spelling still does not join its target (only `realpath` knows). Both lines read
    NOT READ. This residue is the bound of rule 3 and should be written in the docstring.
  - If the main checkout's own `realpath` does not finish and git spells it differently from the caller, the
    main checkout is not recognised: the answer is CANNOT RUN, labelled.
  - The count ceiling (about 130 checkouts in 20 s) is NOT removed. It is a separate matter: the page could
    name how many checkouts it read and how long that took.

## Is each backlog #820 finding still right?

| #820 item | Still right? | Under the recommendation |
|---|---|---|
| (1) Medium, one stalled checkout uses the shared budget | Yes. The fix text offers two options; **"a slice of the budget" is the wrong one** (candidate (a)). | Removed by rule 2. |
| (2) Medium, a non-UTF-8 path reads gone and is dropped | Yes, and it is NOT part of this class (component `worktree-list`; cause is `scripts/session-state.py:203` decoding with `errors="replace"`). | Unchanged. Stays its own item. The cheaper of round 3's two fixes is the one to take: a listed, non-prunable checkout that reads gone is NOT READ, never dropped. |
| (3) Low, an unreached checkout shows twice | Yes. Its fix text ("join unresolved paths by their normalised listing path") is rule 3, and is right only as part of the redesign. | Removed by rule 3, except a symlink spelling. |
| (4) Low, the listing's 30 s timeout outlasts the budget | Yes. | Removed by rule 5. |

The row's **Fails if** line stays right as written and is the redesign's acceptance test.

## Why merging PR #700 now is safe

- **Every residual is labelled.** Round 3 (`docs/reviews/claude/goal-tree-running-815-r3-claude.md`)
  constructed no input where an active checkout vanished without NOT READ or CANNOT RUN on macOS, and none
  where the page outlasted its budget. This review reproduced its F1 and F3 and found nothing beyond them.
- **The trigger cannot occur here today.** All 44 checkouts are on one local disk; the pass takes 6.67 s of
  20 s.
- **Master is worse.** There, work with no ledger entry is absent from Running now with no warning, which is
  what the owner reported on 12-04 09:27.
- **Not checked by this review:** the page build end to end (it calls `gh`; this review made no network
  call), a truly hung mount, and Linux.

## Falsifiers

- **Of "the thrashing is structural, and (d) removes it":** after the redesign lands, a review round on it
  carries a fix-induced finding in `worktree-measure`; or backlog #820's own line — a stalled first checkout
  still makes a responsive second one read NOT READ.
- **Of "safe to merge now, redesign later":** on this machine, Running now prints *not measured within 20 s*
  for any checkout, or *the checkouts git listed were not resolved within*, before the redesign lands. Either
  means the budget is being reached in real use and the redesign is no longer deferrable.
- **Of "(b) is wrong":** re-run the measure script; it fails if no checkout that the full walk calls changed
  within 30 minutes is called quiet by the three git files.

## What was decided this slice that is not written down

- **Running now's unit of failure is the CHECKOUT, not the pass.** Rounds 1 to 3 each assumed it without
  saying it (NOT READ per checkout, the count per checkout). The shipped code bounds the pass. The redesign's
  docstring should state the unit.
- **The file walk IS the activity rule** (backlog #672: one measure, the watchdog's). Candidate (b) is the
  obvious "optimisation" and is measured wrong above; the docstring of `measure_worktrees` should say so and
  cite this review, or it will be proposed again.

## For the coordinator

1. Commit this file on PR #700's branch (`docs/reviews/architecture-review-2026-12-04-goal-tree-worktree-measure.md`).
   Its presence in the PR's range is what `check-merge-ready.py` reads for the armed Phase 6
   (`scripts/check-merge-ready.py:1811`, `ARCH_REVIEW`).
2. In the same commit, rewrite `docs/backlog.md` row 820: items (1), (3) and (4) become ONE item, *"redesign
   the measuring pass: one probe per checkout, all under one deadline, a total join key — rules 1 to 6 of this
   review"*, citing this file; strike "or give each a slice of the budget"; keep item (2) as a separate item
   with the fix *"a listed, non-prunable checkout that reads gone is NOT READ"*; keep the **Fails if** line.
   Then run `python3 scripts/gen-backlog-page.py --self-test`.
3. Add the redesign to `docs/roadmap-to-launch.md` wherever row 820 is tracked, in that commit.
4. Change no code on PR #700. Push, then run `python3 scripts/check-merge-ready.py --pr 700` from the PR's
   worktree and act on its answer: READY ⇒ squash with `--match-head-commit`; any other HOLD ⇒ read it, do
   not merge.
5. When row 820 is built: a NEW subject name and a draft PR at the start; the redesign's cases include the
   stalled-first-checkout case, the two-spellings-unresolved case and a slow listing; re-anchor the mutations
   in `scripts/mutations/goal-tree.json` that sit in `measure_worktrees` and `list_checkouts`.
6. Watch the second falsifier above: a *not measured within 20 s* line on the real page moves row 820 to the
   front.
