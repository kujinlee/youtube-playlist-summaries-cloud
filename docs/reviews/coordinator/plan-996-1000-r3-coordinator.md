# Round 3 — `plan-996-1000` — coordinator — NOT CONVERGED (Claude, one half); THRASHING in `derive-seam`; Phase 6 ran and is folded

Half: [`claude/plan-996-1000-r3-claude.md`](../claude/plan-996-1000-r3-claude.md) (NOT CONVERGED: 2 High, 1 Medium, 1 Low, 2 Info), at `f37b00c0f`.
REVIEW GAP: codex — alternation (round 2 was the Codex half); one reviewer per round in rounds 2+, the owner's 2026-10-28 answer to backlog #339. Not a failure to run.

```yaml
round: 3
fixes_nontrivial: true
subject: plan-996-1000
halves:
  claude: ran
  codex: "GAP: alternation, one reviewer per round in rounds 2+ (backlog #339)"
findings:
  - {id: F1, severity: High, aim: deliverable, fix_induced: true, component: derive-seam, disposition: fixed}
  - {id: F2, severity: High, aim: deliverable, fix_induced: false, component: derive-seam, disposition: fixed}
  - {id: F3, severity: Medium, aim: deliverable, fix_induced: true, component: unread-audit, disposition: fixed}
  - {id: L1, severity: Low, aim: deliverable, fix_induced: false, component: derive-seam, disposition: fixed}
  - {id: L2, severity: Info, aim: deliverable, fix_induced: false, component: derive-seam, disposition: fixed}
  - {id: L3, severity: Info, aim: deliverable, fix_induced: false, component: evaluator, disposition: declined}
```

Plan `docs/superpowers/plans/2026-12-18-goal-tree-true-status.md` at `f37b00c0f` (the round-2 fold, `6e746d330`,
plus the round-3 half). Each finding was checked against `scripts/goal-tree.py` at that commit before it was ruled
on. Nothing in `scripts/` was edited: this is a plan.

## What happened in this round

F1 is the second consecutive finding caused by the previous fold in the component `derive-seam` (round 2:
R2-CX-1 and R2-CX-5, caused by the round-1 fold; round 3: F1, caused by the round-2 fold of R2-CX-1). That is the
arming condition. A Phase 6 architecture review ran before any fold:
[`architecture-review-2026-12-18-goal-tree-derive-seam.md`](../architecture-review-2026-12-18-goal-tree-derive-seam.md).
Its answer is that a redesign CAN remove the class, and this fold applies it: the ledger is partitioned once, as
the last statement of `collect`, and no reader downstream filters by verdict.

## Rulings — 6 findings: 5 fixed, 1 declined

| Finding | Severity | Cause | Ruling and evidence | Fixed where |
|---|---|---|---|---|
| F1 | High | **fold-caused** (the round-2 fold of R2-CX-1) | **Accept the defect; decline the suggested repair.** Reproduced: `agenda_digest`'s stray loop reads `checkouts_active` and labels a checkout whose declaring entry is in no listed item `listed nowhere on this page`. The reviewer's repair was to carry the worktree on the `looks_done` item so the checkout could be hidden under LOOKS DONE. That teaches one more consumer, which is the class. Ruling: a met entry's building checkout is NOT hidden. It stays one Running-now line, labelled `declared by <id>`, with a note that says the truth: `its ledger entry <id> looks done (done-when met) — this checkout is still active`. An owner about to close a `DONE?` entry needs exactly that line. `looks_done` carries no worktree, by design. The redesign's own new defect was found by prototype in the same place: with the met entry out of `src["ledger"]`, `_checkout_facts` printed `UNDECLARED` for it; it must read `ledger_entries(src)` | Plan Task 3 (the reader table, the `agenda_digest` bullet, row 14, two manifest rows); Interfaces (`_done_item`, the Snapshot bullet); Task 4's site table; Bounds |
| F2 | High | pre-existing (the round-1 seam) | **Accept.** Verified in `main`: `derive_agenda(…, src, declared, now)` is called beside `derive` with the same `src`, and `record_agenda` is handed `src` before `derive` runs at all. A verdict computed inside `derive` never reaches either. Reproduced on the real, unedited module by the plan's new reference block: an agenda step on a thread with a met entry A and an open entry B reads `in flight: first half; second half · waits on the owner's call, until 12-25 (ledger entry A)`. The reviewer offered two repairs (compute the verdicts before both calls; or have `derive_thread` compute when absent). Neither is taken: both keep a per-reader filter. With the ledger settled in `collect`, `derive_agenda` needs NO edit — the same block shows it giving the same answer as a world from which A was deleted | Plan Architecture; P14; Interfaces (`settle_ledger`, `ledger_entries`); the reference block and its seven output lines; Task 3 rows 11 (the twin) and 13 (end to end through `main`, snapshot and `--record-agenda`) |
| F3 | Medium | **fold-caused** (the round-2 fold of R2-CX-2) | **Accept, as the reviewer specified.** Round 2 gave `src["behind_error"]` a `print` scope and never named what prints it; `render_text` takes a snapshot, and P12 forbids the count in the snapshot. Fix: `behind_line(src)`, a pure function of three `src` keys, printed by `main` beside `render_text`; not a snapshot key; the `UNREAD_AUDIT` row names it as its seam. One thing the reviewer did not raise was found while writing it: `main` has no `src` on a bare `--print`, so that run now says `distance from origin/master NOT READ (this run read no source — add --snapshot)` instead of saying nothing | Plan Interfaces (S2 bullet); Task 7 (the Scope paragraph, row 1); Task 8 (Produces, the new paragraph, rows 1, 7, 8, three manifest rows); Bounds |
| L1 | Low | pre-existing | **Accept.** `needs_from_ledger` builds `ref` as `_SS.clean(id, 60)` (goal-tree.py:2255); round 2's post-pass matched the raw id. Fix: ONE helper, `_entry_ref`, that the writer and every matcher call. Added while fixing: two ids that clean to one ref with different verdicts give no `dw` (the line under-claims) | Plan Interfaces (`_entry_ref`, `mark_needs`); Task 3 row 4c and its manifest row |
| L2 | Info | pre-existing | **Accept: stated, behaviour unchanged.** A met entry that waits on the owner and names a thread is in that thread's `looks_done` and in NEEDS YOU, exactly as its unmet twin is in `entries` and NEEDS YOU today | Plan Task 3, the fourth bullet under "Then, reading `src.get("ledger_done")`" |
| L3 | Info | pre-existing | **Declined.** The leading space in `' state not read'` is `_blocker`'s output for an empty ref, which is already in logged snapshots; the plan's reference block prints it and a case pins it. Changing `_blocker` is outside this plan (Bounds: "`_blocker` is not changed") | — |

## Code blocks

Every fenced `python` block in the plan (three: the two reference-evaluator blocks, and the new reference seam)
was extracted from the plan file and run in order from the worktree root against the real, unedited
`scripts/goal-tree.py` at `f37b00c0f` on 2026-12-18 17:18: rc 0, 24 lines, byte-identical to the plan's two `text`
blocks (17 and 7 lines). The third block is not an illustration: it is the measurement the redesign rests on.

NOT verified: the design run through the real `collect` and `main`. The block calls a reference `settle_ledger`
on a hand-built `src`; no line of `goal-tree.py` was changed, so `collect`'s call of it, `mark_needs`,
`_checkout_facts` reading both lists, and `behind_line` exist only as plan text. Task 3 row 13 is the case that
will prove the real path.

## Classification and the arming condition

- Fold-caused: F1 (`derive-seam`), F3 (`unread-audit`).
- Pre-existing: F2, L1, L2 (`derive-seam`); L3 (`evaluator`).

**Thrashing: YES, in `derive-seam`.** Rounds 2 and 3 each carry a finding there that the previous round's fold
caused. `unread-audit` also repeats (R2-CX-2, then F3); the architecture review reads it as a prose floor, not a
second thrash: F3 is a sentence that named no function, and one function name closes it.

The round-2 decision-log bet ("r3 finds no BLOCKER and no finding caused by this fold in derive-seam or
unread-audit") **LOST** twice over. That row was the `redesign` rung of the round-1 unit, and a route is never
retried on a unit. The Phase 6 redesign is logged as its own unit, with `accrete` named as skipped and the reason
written out, as `fix-977-setup-raise` did (decision-log row 532).

## The retreat, pre-committed

Written in the plan (Task 3, *The retreat*) and in the architecture review before round 4 reads either. The
redesign has FAILED if round 4 shows (1) a reader that still shows a met, unparked entry as flying, waiting, owed
or running; or (2) a met entry lost from a place it must be, at a site the reader table does not name; or (3) the
twin case cannot be written as stated. Then no fourth patch: S1 ships the verdict as an ANNOTATION beside the
in-flight claim, with no placement; S2 (backlog #1000's NOT VERIFIED and NOT READ marks) ships whole; backlog
#996's reclassification goes to its own plan.

## Owner-visible forks

None changed by this round. P1, P3, P5, P6, P11, the day-one re-declare (Task 9) and the one fingerprint change
on the day S1 merges all stand as round 2 left them. Three things a reader will SEE that round 2's text did not
say, none of which reverses a decision:

1. A checkout still building under a `DONE?` entry shows in Running now with the words `looks done`, not under
   LOOKS DONE.
2. A bare `--print` (no `--snapshot`) prints one NOT READ line about its distance from master.
3. If the retreat fires, backlog #996's *Fails if* line is NOT met by what merges, and the pull request says so.

## Round cap

This was the third bug hunt. Round 4 is the fourth: its findings are FILED unless one is a BLOCKER
(`review-method.md` §0 Q4c) — and a retreat observation is acted on by the retreat, not by a fold.

## Next

Round 4 alternates to **Codex**; `REVIEW GAP: claude — alternation` will be recorded there.
