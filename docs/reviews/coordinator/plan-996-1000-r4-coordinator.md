# Round 4 — `plan-996-1000` — coordinator — NOT CONVERGED (Codex, one half); the Phase 6 retreat FIRED; route `split`

Half: [`codex/plan-996-1000-r4-codex.md`](../codex/plan-996-1000-r4-codex.md) (NOT CONVERGED: 1 High, 1 Medium,
3 Info; "Retreat: fires (observation 1)"), at `aec97b089`.
REVIEW GAP: claude — alternation (round 3 was the Claude half); one reviewer per round in rounds 2+, the owner's
2026-10-28 answer to backlog #339. Not a failure to run.

```yaml
round: 4
fixes_nontrivial: true
subject: plan-996-1000
halves:
  codex: ran
  claude: "GAP: alternation, one reviewer per round in rounds 2+ (backlog #339)"
findings:
  - {id: R4-CX-1, severity: High, aim: deliverable, fix_induced: false, component: derive-seam, disposition: filed}
  - {id: R4-CX-2, severity: Medium, aim: deliverable, fix_induced: true, component: derive-seam, disposition: filed}
  - {id: R4-CX-I1, severity: Info, aim: deliverable, fix_induced: false, component: derive-seam, disposition: filed}
  - {id: R4-CX-I2, severity: Info, aim: deliverable, fix_induced: false, component: derive-seam, disposition: filed}
  - {id: R4-CX-I3, severity: Info, aim: deliverable, fix_induced: false, component: derive-seam, disposition: filed}
```

Plan `docs/superpowers/plans/2026-12-18-goal-tree-true-status.md` at `aec97b089` (the round-3 Phase 6 fold).
Nothing in `scripts/` was edited: this is a plan.

## Round cap — this is round 4

Round 4 is the fourth bug hunt: under the cap (`review-method.md` §0 Q4c) its findings are FILED unless one is a
BLOCKER. Neither finding is a BLOCKER. Both are filed, to backlog #1003, and neither is folded into the plan's
placement design. What changed in the plan is not a fold of a finding: it is the retreat that round 3 wrote down
before this round read the plan.

## The retreat fired — route `split`

Round 3's retreat (plan Task 3, and `docs/reviews/architecture-review-2026-12-18-goal-tree-derive-seam.md`,
*The retreat*) said the settle-once redesign FAILED if round 4 showed (1) a reader that still shows a met, unparked
entry as flying, waiting, owed or running; (2) a met entry lost at a site the reader table did not name; or (3) the
twin case could not be written as stated. Codex reports observation 1: R4-CX-1 below. The retreat is followed as
written, not reinterpreted after it fired:

- **No fourth patch to placement.** `settle_ledger`, `src["ledger_done"]`, `ledger_entries`, `_done_item` and both
  `looks_done` lists are removed from the plan. Task 3 is rewritten as "the verdict on every ledger item, in
  place": `_ledger_dw` on the existing builders, `mark_needs` in `derive`, a ` (DONE?)` word in the stored
  in-flight clause, and `done_note`'s `⏳ in flight · DONE? (<evidence>) · recorded <age> ago · close: …`.
- **S2 (backlog #1000) ships whole**, with Task 9 and the owner decisions that still apply.
- **Backlog #996's reclassification is its own plan: backlog #1003**, filed this round.
- ⛔ **Backlog #996's *Fails if* line is NOT met by this plan.** The plan says so in its status, its spec bullets,
  Task 5 (retitled), the Gates and the Bounds; S1's pull request must say so and must not tick backlog #996 done.

The decision log records the route `split` on the Phase 6 unit (the `redesign` rung is spent; a route is never
retried on a unit).

## Rulings — 5 findings, all filed

| Finding | Severity | Cause | Ruling | Where it went |
|---|---|---|---|---|
| R4-CX-1 | High | pre-existing (decision P7, kept deliberately since round 2) | **Accept; retreat observation 1.** A met, unparked `WAITS-ON-OWNER:` entry stays in NEEDS YOU, which is "waiting". The design kept it there on purpose (P7), so this is a conflict between the retreat's observation and an owner-visible decision, not a coding slip. It is an owner decision: does a met NEEDS YOU entry LEAVE NEEDS YOU, or STAY as a confirm-to-close item? Under the annotation that now ships, it stays and reads `DONE?` — P7 is the general rule and the question is filed | backlog #1003 (b); plan P7 |
| R4-CX-2 | Medium | **fold-caused** (the round-3 settle-once fold) | **Accept.** A partition into live and done lists discards file order: `[A,B,M,P]` settles to live `[B,P]`, done `[A,M]`; a reversed verdict on A brings it back as `[B,P,A]`. Moot for this plan (nothing is partitioned); the repair — keep each entry's ledger index and restore by it — is filed with the design | backlog #1003 (c) |
| R4-CX-I1 | Info | pre-existing | **Recorded.** Reader census: the direct readers of `src["ledger"]` were complete; the downstream consumers of the snapshot were not named — the fingerprint and log, `changes`, `agenda_digest`, the renderers, and `check-stalled-work.py:803` (reads the newest snapshot's stale-agenda info). Codex found no additional consumer that classifies an entry as flying. Under the annotation, Task 3 row 9 (the twin) covers them structurally: a met world equals its unmet twin once the `dw` keys and the ` (DONE?)` words are removed | backlog #1003 (a) — the census is input to the reclassification plan |
| R4-CX-I2 | Info | pre-existing | **Recorded.** The `_checkout_facts` repair (read both lists) was specified, and its exactly-once behaviour existed only as a planned test. Moot for this plan: with no partition, `_checkout_facts` is not edited and a building checkout is still declared by its entry | backlog #1003 (a) |
| R4-CX-I3 | Info | pre-existing | **Recorded.** Codex ran all three `python` blocks: 17 evaluator lines and 7 seam lines matched. The twin comparison was against the unedited module, so it is no evidence that observation 3 holds for real code. The seam block is removed from the plan (preserved at `aec97b089` and in the architecture review); the two evaluator blocks remain | backlog #1003 (a); plan, the reference-block note |

## Code blocks

The two `python` blocks left in the plan (the reference evaluator) were extracted from the plan file and run in
order from the worktree root against the real, unedited `scripts/goal-tree.py` at `aec97b089`, 2026-12-18 17:39:
rc 0, 17 lines, byte-identical to the plan's one `text` block. The third block (the reference seam) was removed
with the placement design.

NOT verified: anything about the annotation through the real `derive`, `derive_agenda` or `main`. No line of
`goal-tree.py` was changed; `_ledger_dw`, `mark_needs`, `done_note` and the ` (DONE?)` clause word exist only as
plan text. Task 3 rows 9 and 13 are the cases that will prove the real path.

## Classification and the arming condition

- Fold-caused: R4-CX-2 (`derive-seam`, by the round-3 fold).
- Pre-existing: R4-CX-1, R4-CX-I1, R4-CX-I2, R4-CX-I3.

`derive-seam` carries a fold-caused finding for the third consecutive round. Phase 6 already ran (round 3) and
its retreat is what this round applies: no second architecture review is convened for the same component — the
retreat moves the component's open question (where a met entry goes) out of this plan entirely.

The round-3 decision-log bet ("r4 finds none of the three retreat observations") **LOST** on observation 1.

## Owner-visible forks

- **Moot, because nothing moves:** the half of P6 that said a met entry "stops counting as in flight"
  (withdrawn to backlog #1003); P14 (the placement rule, withdrawn); round 3's owner-visible item 1 (a building
  checkout under LOOKS DONE) and the LOOKS DONE section itself.
- **New, filed, not decided here:** R4-CX-1's question (does a met NEEDS YOU entry leave NEEDS YOU?), in backlog
  #1003.
- **Still apply, unchanged:** P1, P3, P5, P11, Task 9 (the day-one re-declare) and the one-time fingerprint change
  on the day S1 merges (the `since` key on parked and NEEDS YOU ledger items).
- **What the owner will see that round 3 did not say:** a met entry still sits where in-flight work sits, and its
  line reads `⏳ in flight · DONE? (…)`.

## Next

The plan converges by the cap, not by a clean round: round 5 would be a fifth bug hunt whose findings are filed.
The plan is ready for its Post-Plan Gate with backlog #996's *Fails if* stated as NOT met; backlog #1003 waits on
the owner's answer to R4-CX-1 before its own plan starts.
