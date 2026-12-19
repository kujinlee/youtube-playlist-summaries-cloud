# Round 3 — `explain-wave2-plan-amend1` — coordinator — Claude only; NOT CONVERGED (one MEDIUM, two LOW); THRASHING fired, the task-order file-name skip RETREATED

Claude reviewed `56384e445` (the round-2 fold) in `docs/reviews/claude/explain-wave2-plan-amend1-r3-claude.md`: one
MEDIUM (M1), two LOW (L1, L2). NOT CONVERGED. The Codex half is a gap by alternation.

REVIEW GAP: codex — alternation (round 3 runs ONE half; round 2 was Codex's).

```yaml
round: 3
fixes_nontrivial: true
subject: explain-wave2-plan-amend1
halves:
  codex: gap
  claude: ran
findings:
  - {id: R3-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: vocab-move, disposition: fixed}
  - {id: R3-CL-L1, severity: Low, aim: instrument, fix_induced: true, component: task-order-gate, disposition: fixed}
  - {id: R3-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: plan-note, disposition: fixed}
```

`fix_induced`, stated honestly:

- **R3-CL-M1 — false.** No earlier fold wrote the miscount. It is a sibling of R1-CX-M3, which fixed the same
  miscount in Task 5c only. Round 1 MISSED it; round 1's fix did not CAUSE it.
- **R3-CL-L1 — true.** The Produces-side false forward reference exists only because round 2's fix (the skip taken for
  a tracked file's name) kept the skip on both sides. That skip was itself round 1's fix of R1-CX-M2 = R1-CL-L6.
- **R3-CL-L2 — false.** The amendment note was stale because round 2 did not touch the plan. Nothing a fold wrote
  caused it.

## Thrashing fired, and the retreat removes the component

R2-CX-M1 (round 2) and R3-CL-L1 (round 3) are **two consecutive rounds whose findings came from the previous round's
own fix, in one component** (`task-order-gate`). That is the arming condition in `docs/dev-process.md` (Phase 6)
and `docs/review-method.md` → *The arming condition — full account*.

**The retreat removes the thrashing component instead of patching it a third time.** The bare-file-name skip
(`_FILE_NAME`, `repo_file_names()`, the `known_files` parameter of `identifiers_in` and `parse_plan`) is deleted from
`scripts/check-plan-task-order.py`, with its two self-test cases and its two mutations.

- **What it served.** One false positive: `2026-12-12-explainer-subject-backlinks.md`, a done plan. Its Task 1 writes
  "(all in `page_markup.py`)", and its Task 2b produces `page_markup`. That plan is not read by CI.
  `.github/workflows/ci.yml:778` runs `python3 scripts/check-plan-task-order.py` with no arguments, which reads only
  `DEFAULT_PLANS` (`2026-08-24-corrections-in-cloud-slice-a.md`).
- **What it cost.** Round 2 found it loosened the gate: a dotted symbol hid a forward reference that origin/master
  reports. Round 3 found that the narrowed version made a new false forward reference on the Produces side.
- **What stays.** Round 1's lettered-task change (`_TASK_HEAD`, `task_key`, `task_label`, its two cases and its
  mutation) stays, and so does `scripts/check-plan-progress.py`'s lettered-task change. After the retreat,
  `git diff origin/master -- scripts/check-plan-task-order.py` is only the lettered-task change.
- **The cost of the retreat, stated.** The subject-backlinks plan now reports `Task 1 consumes 'page_markup',
  produced only by Task 2b`, exit 1, when run explicitly. Before lettered headings were parsed, its Task 2b was folded
  into Task 2, so the reference read as Task 1 → Task 2 and was never reported. It is a known false positive in a
  done plan, and no gate reads that plan.
- Counts: self-test 25 → 23. `expected_mutations.py` for `check-plan-task-order.py` 12 → 10, with a ⟳ note.
  The `sweep-growth.jsonl` line for this branch is restated to the one remaining new mutation.

## The findings

| Id | Sev | Verified at | Disposition |
|---|---|---|---|
| R3-CL-M1 | MEDIUM | **Checked against the plan and the suites.** Task 5b's *Mutations* line puts *the reader imports the old module again* → behaviour 8 in `gen-backlog-page.json` and `check-docs.json`. A mutation dies only on its own script's suite, so behaviour 8 needs one text case in each reader's suite. The count lines at `d7f7e3f05` are `# 284 cases` (`gen-backlog-page.py:5`) and `# 21 cases` (`check-docs.py:32`) | **Fixed** (coordinator's edit, checked here): Task 5b behaviour 11 now reads generator 284 → 285 and `check-docs.py` 21 → 22 for behaviour 8's text case. Task 5c behaviour 4 now reads 285 → 286 |
| R3-CL-L1 | LOW | Reproduced by the reviewer in a scratch copy: a Task 1 that produces `page_markup.py` (skipped) leaves Task 2's consume of `page_markup` with only a later producer | **Resolved by retreat**: the skip is gone, so neither side is skipped. `disposition: fixed` is recorded because the defect no longer exists on this branch, and it is fixed by removal, not a patch |
| R3-CL-L2 | LOW | The note at the plan's head said "round 2 owed" after round 2 ran | **Fixed**: the amendment note now says round 2 (Codex) and round 3 (Claude) were reviewed and folded, citing both coordinator docs |

## Corpus comparison after the retreat

The comparison covers all 111 plans in `docs/superpowers/plans/`. Each plan was run separately through origin/master's
`check-plan-task-order.py` and through this branch's, in this worktree, so both see the same repository exports.
| Version | Forward references | Plans with one | rc 0 / 1 / 2 |
|---|---|---|---|
| origin/master | 3 | 2 | 43 / 2 / 66 |
| after the retreat | 4 | 3 | 42 / 3 / 66 |

The one difference is `2026-12-12-explainer-subject-backlinks.md`: `Task 1 consumes 'page_markup', produced only by
Task 2b` (rc 0 → 1). Its cause is the lettered heading, as stated above. The other forward references are identical
in both runs (`2026-06-30-deep-dive-removal.md`, `2026-07-09-stage-1f-a-authorized-doc-serving.md`), and so are the
rc 2s (plans with no Interfaces block). The CI invocation (no arguments, the slice A plan) prints ✅ with rc 0. An
explicit run on `2026-12-09-explain-plugin-wave-2.md` prints `18 tasks produce, 18 consume — ✅ no forward
references` with rc 0.

`check-review-decision.py --subject explain-wave2-plan-amend1` answers **ARCHITECTURE_REVIEW** (rc 1): *thrashing:
'task-order-gate' carried fix-induced findings in r2 and r3*. This retreat is the answer to it. The component's
mechanism that drew the findings no longer exists. The lettered-task parse is untouched by both fix-induced findings.

**Verdict: NOT CONVERGED.** The round's three findings are all dispositioned. The task-order fix is non-trivial,
because it deletes a mechanism.
