# Round 2 — `goal-tree-true-status-s2` — coordinator — NOT CONVERGED (Codex); folded

Subject: goal tree true status S2, backlog #1000 (plan `docs/superpowers/plans/2026-12-18-goal-tree-true-status.md`
Task 6). Round 2 is the Codex half alone (alternation). Codex (`docs/reviews/codex/goal-tree-true-status-s2-r2-codex.md`)
reviewed the round 1 fold and reported NOT CONVERGED with one MEDIUM, CX-1.

REVIEW GAP: claude — alternation (round 2 is the Codex half)

```yaml
round: 2
fixes_nontrivial: true
subject: goal-tree-true-status-s2
halves:
  codex: ran
  claude: alternation
findings:
  - {id: CX-1, severity: Medium, aim: deliverable, fix_induced: true, component: goal-tree, disposition: fixed, summary: "the `every step is done` hand-tick count (round 1's CL-1 fix) read only the stored `hand` stamp, so a snapshot logged before Task 6 printed the aggregate with no mark while its step read NOT VERIFIED"}
```

## Ruling

| Finding | Ruling | What changed | Case |
|---|---|---|---|
| CX-1 | **ACCEPTED** | Verified by reading the code: `free_step_mark` had a stored-shape fallback for a step with no `hand` stamp (round 1 CX-2), and the count in `agenda_lines` (round 1 CL-1) did not use it. That was a second, partial copy of the same rule. The fallback is now ONE predicate, `free_step_hand(st, ag_at)`, which returns the stored stamp, or one built from the stored shape, or None for a derived step. `free_step_mark` and the count both call it, and no second copy of the rule is left. | "⭐ backlog #1000 T6 r2 CX-1: an OLD snapshot (no stored hand stamp) whose done steps are one hand tick and one merged PR counts the hand tick, marked, in text and HTML; one whose done steps are all merged PRs carries no mark" |

**TDD.** The case was added first and seen red on `e4de6b142`'s code, in text and HTML:
`got [[[False], [False]], [[False], [False]]], want [[[True], [True]], [[False], [False]]]` (`920/921`). The adjacent
negative (an old snapshot whose only done steps are merged PRs) was already false and stays false. After the fix the
suite read `921/921`. The case builds its own world. It deep-copies the block's `world()` output and pops each step's
`hand`. No owner file was written.

**Fix-induced.** CX-1 was caused by round 1's fold. If a round 3 finding again comes from THIS fold's edits
(`free_step_hand`, the count line, the two re-bound mutations), that is thrashing, and it arms Phase 6.

## Mutations

| Manifest | Count | What |
|---|---|---|
| goal-tree | 899 → 900 | 1 added: `every step is done` counts only a STORED hand stamp (the round 1 shape), which reverts this fix. 2 re-bound, same intent: "r1 CX-2: an old snapshot's open / hand-ticked free step … renders without the mark". Their anchor lines moved into `free_step_hand`, and each mutant now returns None. None retired. |

Hand-kill run: a `git archive` copy of the fold commit `6e1d1c1b0`. Each mutation was applied alone, the self-test was
run, and the named case was looked for among the FAIL lines. Result: `KILLED 2 | r1 CX-2 open`,
`KILLED 2 | r1 CX-2 hand-ticked`, `KILLED 1 | r2 CX-1`. The original file was restored after each run.
`expected_mutations.py` pin: 900, with the change noted in its comment.

## Gates (last lines)

- `goal-tree.py --self-test`: `921/921 self-test cases passed`
- `check-plan-code.py --anchors .`: `anchors: every mutation anchor resolves exactly once — 121 manifests, 9749 entries read under .`
- `check-fixture-variation.py`: `fixture variation OK — 3553 parameter(s) examined across 127 file(s); 95 known-unvaried ratcheted, 131 exempt with a written reason`
- `check-selftest-counts.py`: the full run's only failure was this fold's own drift (`✗ goal-tree.py: [DRIFT] the docstring declares 920 cases; the suite ran 921`); the docstring now reads 921, and `--only scripts/goal-tree.py` gives `self-test counts: 1 of 108 pinned suite(s) verified by running them (scope: --only): goal-tree.py. The full run is CI's.`
- `check-sweep-growth.py --base origin/master` (run on the committed tree, after ONE 13 s row was appended to `scripts/sweep-growth.jsonl`): `OK — covered by the allowance.` (allowance 336 s from 3 rows; before the row it refused at 335.4 s, 13 s past)
- `check-plan-leak.py --base origin/master --head HEAD`: `plan-leak: plan strings 1991 · 8-word windows 11265 · added runs 153 · hits 0`

## Bet for round 3

Round 3 is the Claude half. **Bet:** it converges on the CX-1 fold. The stored-shape rule now lives in one predicate,
so there is no second copy left to drift.

**Failure observation:** a round 3 finding whose cause is this fold's edit fails the bet, and it is thrashing
(two consecutive fix-induced rounds in `goal-tree`), so Phase 6 arms. Examples: `free_step_hand` returns a stamp for a
step that is not free, the count disagrees with a step's mark for any stored shape, or a re-bound mutation no longer
pins its intent.
