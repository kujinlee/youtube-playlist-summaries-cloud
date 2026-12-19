Reviewed head: 6e746d3302cae0dcafa3d359999304f87980a83b

# Plan 996/1000 (goal-tree true status), round 3: Claude half

Subject: `docs/superpowers/plans/2026-12-18-goal-tree-true-status.md` (backlog #996, backlog #1000), at the r2 fold
`6e746d330` (r2 base `206662d1d`). This is round 3, the last folding round under the round cap
(`docs/review-method.md` §0 Q4c).

REVIEW GAP: codex — alternation (round 3 is the Claude half's, per the round topology).

Method:
- I extracted the plan's two fenced `python` blocks and ran them from the worktree root against `scripts/goal-tree.py`
  (scratch `p996r3/ref.py`). They exit with rc 0, and the output is **byte-identical** to the plan's fenced `text`
  block (all 17 lines).
- I ran `_carried` and `agenda_digest` from the live module on a constructed `looks_done` snapshot (F1, below).
- Every claim about the r2 fold cites `git diff 206662d1d 6e746d330 -- <plan>`.

## Job 1 — does each r2 fold fix its finding?

| r2 finding | Fold | Verified? |
|---|---|---|
| R2-CX-1 (per-thread `looks_done`; every flying aggregation skips it) | seam bullets, plan:393-420; rows 9/9b, plan:452-453 | **Partly.** `flying(e, src)` covers `waits`/`owed`/`entries`/`blockers` (goal-tree.py:1376-1381), `flying_here` (:1310), NEEDS YOU and the snapshot counts. But the r2 bullet that keeps `agenda_digest`'s `listed` whole (plan:412-413) is a no-op: see **F1**. |
| R2-CX-2 (Task 7 Scope column vs Task 8 `behind_error`) | Scope column both/print; row 1 for a print row (plan:676) | Yes for the Scope column. The tuple src-error targets (goal-tree.py:2705, :2717) are classified. Row 1's print-scope driver is under-specified: **F3**. |
| R2-CX-3 (a falsy `done_when` → unread) | reference evaluator, plan:194-232 | **Yes.** Ran it; the 17 lines are identical. |
| R2-CX-4 (the "blocked … (as of this build)" wording) | P5 (plan:117), row 4 (plan:348), render table (plan:431) | **Yes.** All three agree, and none of them says `never`. |
| R2-CX-5 (`_ledger_since` / `item.get("since")` at every display site, `also` sub-items included) | site list in the seam | **Yes.** The `also` post-pass is named. The copy in consolidate (goal-tree.py:2326) carries only source/ref/href/text/multi, so the plan's explicit `since` carry is needed, and it is there. |
| R2-CX-6 (parked met entries in all three placements) | row 7 | **Yes.** It covers `placed` (goal-tree.py:1516-1522, which has no parked filter), `parked_loose` (:1535, :1541) and the thread's parked list. |

## Findings

### F1 — High — fold-caused (derive-seam): `looks_done` items carry no worktree, so the r2 `listed` bullet does nothing and a met entry's active checkout becomes a stray "listed nowhere" line

- **Where:**
  - plan:412-413 (added in r2: "`agenda_digest` adds the worktrees of both `looks_done` lists to `listed` (`_carried`)");
  - the `looks_done` item schema at plan:183, `{id, what, dw, since?, goal?}`, which has no `worktree`;
  - the seam at plan:401;
  - `_carried`, goal-tree.py:3685-3688, which reads only `e["worktree"]["path"]`;
  - the checkouts_active stray loop in `agenda_digest`, goal-tree.py:3561-3683.
- **Scenario (run against the live module):** a met entry `A` sits on a merged thread as `looks_done`, and its
  checkout `/w/a` is active and declared by `A`. `_carried` returns `set()` for an item of the planned shape. Adding
  `_ledger_worktree(e, src)` to the item gives `{'/w/a'}`. `agenda_digest` then emits the stray line
  `('a-branch', ['declared by A'], True, 'its ledger entry A is listed nowhere on this page (its thread has landed, or it waits on the owner)')`.
- **Effect:** this is exactly the defect the r2 bullet says it prevents. Before r2 the entry sat in `t["entries"]` with
  its worktree, so `listed |= _carried(t["entries"])` (goal-tree.py:3613) carried it. P14 moves it out of `entries`,
  and the planned item drops the worktree.
- **The test cannot catch it:**
  - The manifest row "agenda_digest does not add the looks_done worktrees to listed | row 9" (plan:469) cannot go red,
    because row 9's fixture has no worktree and no `checkouts_active`. Removing the `listed` line changes nothing row 9
    observes.
  - A second gap: once the worktree is carried, LOOKS DONE (Task 4) has no build-state rendering, so a checkout that
    is still building drops off Running-now.
- **Fold-caused:** `git diff 206662d1d 6e746d330` adds the plan:412-413 bullet and the plan:469 manifest row. The schema
  line plan:183 was left unchanged. The fold made a claim the schema cannot satisfy.
- **Fix:**
  1. Put `**_ledger_worktree(e, src)` in every `looks_done` item (schema plan:183; seam plan:401).
  2. Have LOOKS DONE show the build state (`_builds`) the way `entries` do.
  3. Give row 9 (or a row 9c) a `checkouts_active` fixture declared by the met entry, and assert that no
     `stray` line names it.
  4. Repoint the manifest row at that case.
- **Sibling search:** I searched every `_carried(`/`listed |=` site (goal-tree.py:3582-3625). `placed` and
  `inflight_loose` items keep their worktree through `_ledger_worktree`. Only the new `looks_done` shape lacks it.

### F2 — High — pre-existing (r1 seam, derive-seam): the agenda is derived from the src without `dw`, so an agenda step still reads a met entry as in flight

- **Where:** the seam rebinds `src = dict(src, dw=…)` inside `derive` only (plan:393-420; the local rebinding pattern
  is goal-tree.py:1486). Two other call sites get the src without `dw`:
  - `main` calls `live = derive(goals, src, now)` (goal-tree.py:5498) and then
    `live["agenda"] = derive_agenda(cur[-1] if cur else None, src, declared, now)` (:5503), passing the raw collected
    `src`;
  - `record_agenda` makes the same call at goal-tree.py:3467.
- **Path:** `derive_agenda` reaches `derive_thread(..., src, now, by_row=True)` (goal-tree.py:3402), whose
  `flying(e, src)` finds no `src["dw"]`.
- **Scenario:** a ledger entry whose `done_when` PR has merged, and an agenda step naming its row. The tree shows the
  entry under LOOKS DONE, while the agenda block on the same page shows the step "· in flight". That is backlog #996's
  Fails-if, on the agenda block.
- **Why pre-existing:** the r1 seam already placed `dw` inside `derive`, and r2 did not move it.
- **Fix:**
  1. Compute `dw` once in `main` / `record_agenda`, before both `derive` and `derive_agenda`, or make `flying`
     compute the verdict when it is absent.
  2. Add a case driving `derive_agenda` on a met entry, plus a mutation that drops `dw` from the agenda's src.
- **Sibling search:** I checked every caller of `derive_thread` and `derive`. The callers are `derive` and
  `derive_agenda` (twice); there are no others.

### F3 — Medium — fold-caused (r2 Task 7 row 1, unread-audit): row 1 must drive a print-scope row "with a src", but the plan never says where the behind line renders or whether `behind` is a snapshot key

- **Where:**
  - Task 7 row 1, plan:676 (added in r2);
  - Task 8, plan:689-717, where `behind_master` is print only;
  - the print path, goal-tree.py:5536-5541: `render_text(shown, …)` renders a SNAPSHOT, not a src.
- **Scenario:** an implementer following Task 8 puts `behind_error` in `src` only. `render_text` never sees the src,
  so Task 7 row 1 has no seam to drive for a print row. The implementer either adds a snapshot key, which makes it
  fingerprinted (that contradicts "print only"), or skips the row.
- **Fold-caused:** `git diff 206662d1d 6e746d330` adds the Scope column's `print` value and row 1's "with a src"
  wording.
- **Fix:** name the renderer, for example `behind_line(src) -> str|None`, called in `main` beside `render_text` under
  `a.print_`. State that it is not a snapshot key. Row 1 then drives `behind_line` on a src whose
  `errors["behind"]` is set.
- **Sibling search:** I checked the Scope column's other print rows, and Task 8 is the only one.

### Low / Info (pre-existing, not fold-caused)

- **L1 (Low):**
  - The NEEDS YOU post-pass matches `dw` by ledger id, but `needs_from_ledger` sets `ref = _SS.clean(id, 60)`
    (goal-tree.py:2255).
  - An id over 60 characters, or one carrying characters that `clean` rewrites, misses the match, so a met entry
    waiting on the owner would stay in NEEDS YOU.
  - Fix: key the post-pass on the raw id the item keeps, or clean both sides.
- **L2 (Info):** a `waits_on_owner` entry that names a thread and whose `done_when` is met appears in both
  `t["looks_done"]` and NEEDS YOU. That is defensible, since it asks for a close, but the plan should say so.
- **L3 (Info):** the leading space in `' state not read'` is cosmetic, and it is pinned by a literal in a case.

## Thrashing classification

**YES, in derive-seam.**
- r2 had fold-caused findings in derive-seam (CX-1, CX-5), per
  `docs/reviews/coordinator/plan-996-1000-r2-coordinator.md`.
- r3 has F1, which is fold-caused in derive-seam and comes from r2's CX-1 fold.
- That is two consecutive rounds whose findings came from the previous round's fix, in one component.

unread-audit also repeats: r2 had CX-2 and r3 has F3. F3 is Medium, a wording and seam gap rather than a behaviour
defect, so derive-seam is the clear case.

Phase 6 arms per `docs/dev-process.md`.

## Loosening answers

`python3 scripts/check-merge-ready.py --flagged-block` at this head printed nothing (rc 0). No flagged lines, so there
is nothing to answer.

VERDICT: NOT CONVERGED
