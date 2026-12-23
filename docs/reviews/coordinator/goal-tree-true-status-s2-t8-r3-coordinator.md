# goal-tree-true-status-s2-t8 — round 3 coordinator ruling

```yaml
round: 3
subject: goal-tree-true-status-s2-t8
fixes_nontrivial: true
halves:
  codex: alternation
  claude: ran
findings:
  - id: CL-1
    severity: LOW
    aim: deliverable
    fix_induced: true
    component: goal-tree
    disposition: fixed
    summary: behind_master takes the count first; a shallow count of 0 is silent, only a positive one NOT READ (fix commit 09b1070a6)
  - id: CL-2
    severity: LOW
    aim: deliverable
    fix_induced: true
    component: goal-tree
    disposition: fixed
    summary: plan rows 2 and 6 corrected, row 9 added
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: true
    component: goal-tree
    disposition: declined
    summary: still NOT READ naming the timeout; no change
```

REVIEW GAP: codex — alternation

Reviewed head 3ec8a88a8 by the Claude half: **CONVERGED** (986/986 in the worktree and a no-.git copy; the four
round-2 mutations killed by their named cases; real-git probes of shallow, unshallowed, detached and dirty
checkouts matched the code).

- **CL-1 — FIXED in 09b1070a6.** A false NOT READ, never a false number, but `check-review-decision.py` does not
  count `filed` for a deliverable finding before the 4th bug hunt, and the fix is small and local. `behind_master`
  now takes the count first; in a shallow repository a count of 0 stays silent (shallow grafts only remove parent
  edges, so 0 is true) and only a positive count is NOT READ; a failed shallow probe is NOT READ at any count. A real
  depth-1 level clone case (red before, green after) beside the divergent one; a new mutation (the guard firing at 0
  too) killed by it. The row filed for it on this branch (backlog #1021) is removed.
- **CL-2 — FIXED** in `docs/superpowers/plans/2026-12-18-goal-tree-true-status.md`: row 6 states the ancestry rule,
  row 9 added for the shallow NOT READ (after the CL-1 fix: row 2 is level-silent in a shallow clone too, row 9 fires
  only on a positive count).
- **CL-3 (INFO, recorded as Low/declined) — no action.**

Thrashing: round 2's findings were not fold-induced, so rounds 2 and 3 are not two consecutive fold-induced rounds.
Task 8 is converged; next is the S2 PR gates.
