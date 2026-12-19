# Round 2 — `plan-996-1000` — coordinator — ❌ NOT CONVERGED (Codex, one half); folded

REVIEW GAP: claude — alternation; one reviewer per round in rounds 2+, the owner's 2026-10-28 answer to backlog #339. The coordinator side wrote the round-1 fold, so round 2 went to Codex. Not a failure to run.

```yaml
round: 2
fixes_nontrivial: true
subject: plan-996-1000
halves:
  codex: ran
  claude: "GAP: alternation, one reviewer per round in rounds 2+ (backlog #339)"
findings:
  - {id: R2-CX-1, severity: High, aim: deliverable, fix_induced: true, component: derive-seam, disposition: fixed}
  - {id: R2-CX-2, severity: High, aim: deliverable, fix_induced: true, component: unread-audit, disposition: fixed}
  - {id: R2-CX-3, severity: Medium, aim: deliverable, fix_induced: false, component: evaluator, disposition: fixed}
  - {id: R2-CX-4, severity: Medium, aim: deliverable, fix_induced: false, component: evaluator, disposition: fixed}
  - {id: R2-CX-5, severity: Medium, aim: deliverable, fix_induced: true, component: derive-seam, disposition: fixed}
  - {id: R2-CX-6, severity: Medium, aim: deliverable, fix_induced: false, component: derive-seam, disposition: fixed}
```

Plan `docs/superpowers/plans/2026-12-18-goal-tree-true-status.md` at `206662d1d` (the round-1 fold). Codex
(`docs/reviews/codex/plan-996-1000-r2-codex.md`, numbered 1–6 there; `R2-CX-N` here): 2 High, 4 Medium. NOT
CONVERGED. Each finding was checked against `scripts/goal-tree.py` before it was ruled on, and its cause was
checked against the round-1 fold's diff (`git show 206662d1d`): a finding is fold-caused only if the text it
attacks was ADDED by that fold.

## Rulings — 6 findings, 6 ACCEPTED, 0 rejected

| Finding | Severity | Cause | Ruling and evidence | Fixed where |
|---|---|---|---|---|
| R2-CX-1 | High | **fold-caused** | **Accept.** r1's P14 kept a met thread-named entry in `t["entries"]`. `derive_thread` builds `blockers` from every naming entry (goal-tree.py:1381), and `agenda_digest` on a live thread reads `_join_waits` over all entries (:3602), `_owed_keys` (:3611, which reads since/until/waits/blockers from every entry, :3699), `_builds` (:3612) and `_carried` (:3613). A met entry beside an open one would still supply waits, an owed reason or a worktree. Fix: `derive_thread` splits naming entries FIRST; a met unparked one goes to the thread's own `t["looks_done"]` and out of `entries`, `blockers` and every worktree read; `agenda_digest` adds both `looks_done` lists' worktrees to `listed` | P14; Interfaces (snapshot bullet); Task 3 seam, row 1, new row 9b (mixed thread), manifest; Task 4 site table |
| R2-CX-2 | High | **fold-caused** | **Accept.** r1 moved `behind` to Task 8 as `src["behind_error"]` and made Task 7 row 3 an identity walk over every `src["<x>_error"]` assignment in `collect` — so the moment Task 8 lands, row 3 goes red. Also verified: two of the existing src-error keys are TUPLE targets (`src["fates"], src["fates_error"] = None, None`, :2705; `src["branch_rows"], src["branch_rows_error"] = …`, :2717), which a walk over plain `Subscript` targets misses. Fix: a `Scope` column (`both` / `print`); Task 8 adds the `behind_error` row, scope `print`, in the same commit as the assignment; row 1 is scope-aware; row 3 walks tuple targets | Task 7 table, rows 1 and 3; Task 8 Files, Interfaces, Steps 2–3 |
| R2-CX-3 | Medium | pre-existing | **Accept.** The guard `entry.get("done_when") or []` was round 0's; r1 kept its semantics while claiming damaged data reads unread. `declared_prerequisites` (:635) returns `[]` only for an ABSENT key; any other non-list reaches `_blocker` as unread. Measured by the reference block: `None`, `False`, `0`, `""`, `{}` now each give `('unread', '<v> state not read')` | Interfaces (`DW_NONE` only for absent or `[]`); the reference block and its outputs; Task 2 new row 16 and its manifest row |
| R2-CX-4 | Medium | pre-existing | **Accept.** "Can never be met" was round 0's for a closed PR; r1 (R1-CL-10) widened it to fated rows. `_blocker`'s abandoned `why` is "closed unmerged" (:756) or the fate word (:764) — both current states, both reversible. `_finished` (:1044) already phrases it "prerequisite <ref> <why> — re-plan". Fix: `done-when blocked: <ref> <why> (as of this build)`; the plan carries no "never" | P5 (⚑, restated again); Review Focus 1; Task 2 row 4; Task 3 sentence; Bounds |
| R2-CX-5 | Medium | **fold-caused** | **Accept.** r1 (R1-CL-2) moved age to render time from `since`, but only `_ledger_owed` sets `since` (:779–780); `parked_loose`'s two appends (:1535, :1541), `needs_from_ledger` items (:2255) and `consolidate`'s `also` sub-items (:2326) carry none, and `idle_days` (:974) returns None for a None `since`. Fix: `_ledger_since(entry)` lifted out of `_ledger_owed`, used at those sites and in the NEEDS YOU post-pass; render reads `item.get("since")`. This changes the fingerprint ONCE (goal-tree.py:1579 hashes the snapshot minus `at`/`head`), stated as the one exception | Global Constraints; Interfaces; Task 3 seam, new row 10b, row 8, row 10; Bounds |
| R2-CX-6 | Medium | pre-existing | **Accept.** Round 0's row 7 already said "parked group". `derive`'s `placed` loop (:1516–1522) has no parked filter, so a parked entry under a declared goal is in `placed` with `parked: True`, and `agenda_digest` filters it at :3582. Fix: row 7 covers all three placements (`placed` with `parked: true`, `parked_loose`, a thread's `entries`) | Task 3 row 7; Task 4 row 1 |

Every fenced code block changed was re-extracted from the plan file and run from the worktree root against the
real `scripts/goal-tree.py` on 2026-12-18 16:54: rc 0, seventeen lines, byte-identical to the plan's text block.

## Classification and the arming condition

- Fold-caused: R2-CX-1 and R2-CX-5 (component `derive-seam`), R2-CX-2 (component `unread-audit`).
- Pre-existing: R2-CX-3, R2-CX-4 (component `evaluator`), R2-CX-6 (`derive-seam`).

**Thrashing: NO — not yet.** Round 1 had no fold-caused finding (every finding was round 1), so round 2 is the
FIRST round with fold-caused findings. ⚠ If round 3 carries a finding caused by THIS fold in `derive-seam` or
`unread-audit`, that is two consecutive rounds in one component: THRASHING, and Phase 6 arms.

The round-1 decision-log bet ("r2 finds no BLOCKER and no High caused by this fold") **LOST**: two Highs are
fold-caused. The next rung, `redesign`, is logged with this fold: the thread-level `looks_done` split moves met
entries out of every aggregating reader by structure rather than by a filter at each reader.

## Owner-visible forks (⚑)

1. **One fingerprint change on the day S1 merges.** Parked and NEEDS YOU items gain `since`; a real tree logs one
   new snapshot that a reader sees as `no change a reader would see`. Recommended: accept (the alternative leaves
   those items showing `age NOT READ` forever).
2. **P5 restated again.** A done-when naming a closed-unmerged PR or a fated row reads `done-when blocked: <ref>
   <why> (as of this build) · re-declare`, never "can never be met". Recommended: keep.
3. Unchanged from round 1: day one (Task 9 re-declares), P1, P3, P6, P11.

## Round cap

This is round 2 of the three bug hunts the round cap allows before filing (`review-method.md` §0 Q4c). Round 3
is the last that folds non-BLOCKER findings; from round 4, findings are FILED unless a BLOCKER.

## Next

Round 3 alternates to the **Claude half**; `REVIEW GAP: codex — alternation` will be recorded there.
