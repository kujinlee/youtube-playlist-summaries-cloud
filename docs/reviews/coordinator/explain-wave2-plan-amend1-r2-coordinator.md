# Round 2 — `explain-wave2-plan-amend1` — coordinator — Codex only; NOT CONVERGED (one MEDIUM); FIXED

Codex reviewed `b6a51b404` (the round-1 fold) in `docs/reviews/codex/explain-wave2-plan-amend1-r2-codex.md`: one
MEDIUM, otherwise CONVERGED. The Claude half is a gap by alternation.

REVIEW GAP: claude — alternation (round 2 runs ONE half; round 3, if any, is Claude's).

```yaml
round: 2
fixes_nontrivial: true
subject: explain-wave2-plan-amend1
halves:
  codex: ran
  claude: gap
findings:
  - {id: R2-CX-M1, severity: Medium, aim: instrument, fix_induced: true, component: task-order-gate, disposition: fixed}
```

`fix_induced: true`: the rule Codex names (`_FILE_NAME`) was added by the round-1 fold of R1-CX-M2 = R1-CL-L6. It is
the first fix-induced finding in `task-order-gate` (round 1's two were not), so this is not the thrashing shape.

## The finding

| Id | Sev | Verified at | Disposition |
|---|---|---|---|
| R2-CX-M1 | MEDIUM | **Reproduced.** Codex's plan (Task 1 consumes `` `service_api.json` ``, Task 2 produces `` `service_api` ``) run through three copies of `scripts/check-plan-task-order.py`: origin/master reports `FORWARD REFERENCE: Task 1 consumes 'service_api', produced only by Task 2`; `b6a51b404` prints `✅ no forward references`. The round-1 skip took every span shaped like a file name, and a file-shaped span is also a valid dotted symbol, so the gate was LOOSER than origin/master | **Fixed** in `scripts/check-plan-task-order.py`, see below |

## The fix

**The suggested rule would bring back the false positive it was meant to remove.** "Check a file-shaped span when its
stem is produced by some task" does not separate the two cases: in
`2026-12-12-explainer-subject-backlinks.md`, Task 2b's Produces DOES yield `page_markup` (through
`` `page_markup.subject(content)` ``), which is exactly the false positive the skip was added for.

**What separates them is whether the file exists.** The skip now applies only when the span's name is a file the
repository tracks: `identifiers_in(line, known_files)` and `parse_plan(text, known_files)`, where `check()` passes
`repo_file_names()`, the basename of every path `git ls-files` prints. It fails closed (CANNOT RUN, rc 2) if
`git ls-files` errors or lists nothing. With `known_files` empty, the default, the function behaves as origin/master
did. `page_markup.py` is a tracked file, so it is still skipped. `service_api.json` is not, so it reads as
`service_api`, as before the skip existed.
Bound, stated in the code: a span whose name IS a tracked file, but which the plan meant as a symbol, is still skipped.

- New case *a file-shaped span no tracked file is named after is still a symbol: its forward reference is reported*:
  Codex's plan verbatim. In a copy with the clause reverted to b6a51b404's (`if _FILE_NAME.fullmatch(span):`) it
  FAILS (24/25); after the fix 25/25. The round-1 case now passes its tracked-file set explicitly.
- Real plan, requirement (b): the subject-backlinks plan reports no forward reference with `repo_file_names()`, and
  reports `Task 1 consumes 'page_markup', produced only by Task 2b` without it. The skip still bites where it was meant to.
- Mutations: the round-1 entry re-anchored onto the new line; a new entry (*the file-name skip takes EVERY
  file-shaped span again*) → the new case. `check-plan-task-order.py` 11 → 12 in `expected_mutations.py`, with a ⟳ note.
- `check-plan-progress.py` has no file-name rule (round 1 changed only its `_TASK_RE`). Nothing to fix there.

**Corpus comparison, all 111 plans in `docs/superpowers/plans/`,** each run separately through origin/master's,
`b6a51b404`'s and the fixed `check-plan-task-order.py` from this worktree (so all three see the same repository
exports):

| Version | Forward references | Plans with one | rc 0 / 1 / 2 |
|---|---|---|---|
| origin/master | 3 | 2 | 43 / 2 / 66 |
| `b6a51b404` | 3 | 2 | 43 / 2 / 66 |
| fixed | 3 | 2 | 43 / 2 / 66 |

The three sets are identical: none that origin/master reports is lost, and none is added. The three are
`2026-06-30-deep-dive-removal.md` (Task 2 → Task 5, `Video` and `deepDive`) and
`2026-07-09-stage-1f-a-authorized-doc-serving.md` (Task 3 → Task 4, `putStaged`). The rc 2s are plans with no
Interfaces block, the same in all three. So the corpus never exercised the loosening Codex found. Only the new case does.

**Verdict: NOT CONVERGED** — the round's one finding (MEDIUM) is fixed and verified, but the fix is non-trivial.
`check-review-decision.py --subject explain-wave2-plan-amend1` answers **ROUND_OWED**: round 3 is owed, and by
alternation it is Claude's half (bug hunt 3, still under the round cap).
