# Goal-tree true-status S2 Task 8: round 2 ruling and fold (coordinator)

Reviewed head: eb54cb13792fedb4d07a3bf24ea16f9b42bfbbc2 (Codex). Folded at 25033b781 (code, cases, mutations).

REVIEW GAP: claude — alternation

Codex (`docs/reviews/codex/goal-tree-true-status-s2-t8-r2-codex.md`): NOT CONVERGED, 1 MEDIUM, 1 LOW. Both folded;
none filed. Codex states "Cause: round-1 fold — no" for both, so neither is fix-caused.

```yaml
round: 2
fixes_nontrivial: true
subject: goal-tree-true-status-s2-t8
halves:
  codex: ran
  claude: alternation
findings:
  - {id: CX-1, severity: Medium, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "in a shallow clone the boundary hides the shared ancestry, so the behind count is inflated and printed as a measured number"}
  - {id: CX-2, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "a main checkout on a diverged branch is told `git merge --ff-only origin/master`, which git refuses"}
```

## Rulings

| Finding | Ruling | What changed | Evidence |
|---|---|---|---|
| CX-1 MEDIUM: a shallow clone inflates the behind count (`goal-tree.py:986`) | FIX, TDD | 25033b781: `behind_master` runs `BEHIND_SHALLOW` (`git rev-parse --is-shallow-repository`) after the fetch check and before the count. `true` returns NOT READ: `shallow history: the count cannot be trusted …` (it names `git fetch --unshallow`). A probe that exits non-zero or answers anything other than `true`/`false` also returns NOT READ, naming the probe and its exit. In neither case is a count printed. Both fake run worlds (`_t8_fake_world`, `_mark_worlds`) answer the probe `false`. | Case `⭐ backlog #1000 T8 r2 CX-1: a depth-1 clone of a feature branch diverged from master …`: a real `git clone --depth 1 -b feat file://<remote>`, where `feat` branched from master and master then gained one commit. RED before the fix: `got (None, False, True)`, so the line printed a number. Green after. Case `… r2 CX-1: a shallow repository, or a shallow probe that fails …` (fake run, count `2`): RED before (`([False], [False], True)`), green after. Mutations `… r2 CX-1: the shallow guard is dropped …` and `… r2 CX-1: a shallow probe that fails is read as full history …` are killed by those two cases (984/986 and 985/986). |
| CX-2 LOW: a main checkout on a diverged branch is told to `--ff-only` (`:1022`) | FIX, TDD | 25033b781: new `behind_ff(root, run, n, deadline)`, called in `collect` after the label and stored as `src["behind_ff"]`. When the count is positive it runs `BEHIND_ANCESTOR` (`git merge-base --is-ancestor HEAD origin/master`). Exit 0 gives True, exit 1 gives False, any other exit gives None. `behind_line` advises `git merge --ff-only origin/master` only when the value is True. Otherwise it advises `a merge of origin/master in (\`git merge origin/master\`)`, with no fast-forward claim. This replaces r1 CL-2's choice by label. The key does not end in `_error`, so the seal does not count it as an unread mark. `derive` does not copy it, so P12 holds. | Case `⭐ backlog #1000 T8 r2 CX-2: the MAIN checkout on a branch diverged from origin/master …`: a real main checkout on branch `mfeat` with its own commit. The fixture checks that `git merge --ff-only origin/master` is refused there. RED before: `got (None, True, [False])`. Green after. Case `… r2 CX-2: the ancestry probe picks the remedy …` (fake run, exits 0 / 1 / 128): RED before, when all three advised `--ff-only`. Green after. Mutation `… r2 CX-2: the remedy is chosen from the checkout's label …` is killed by the real case (984/986). Mutation `… r2 CX-2: an ancestry probe that fails … claims a fast-forward` is killed by the fake case (985/986). |

## Re-pointed: r1 CL-2

r1 CL-2's case still expects the same thing: the linked worktree gets `git merge origin/master` with no `--ff-only`,
and the main checkout 3 behind gets `--ff-only`. Its fixture changed: the worktree branch `wtb` now has its own
commit before it is read. Under the ancestry rule, a worktree that is a plain ancestor would correctly be told to
fast-forward, so the case needs a DIVERGED worktree to keep testing what its name says. Row 5's
`this checkout (wt) 1 merge behind` is unchanged, because the extra commit does not change the first-parent count.
r1 CL-2's mutation (`else` branch → `--ff-only`) kept its anchor and is still killed by that case (983/986).

## Gates (at 25033b781)

- `goal-tree.py --self-test`: 986/986 in the worktree, and 986/986 in a `git archive HEAD` copy with no `.git`
  (the control). Before the fold it was 982.
- Mutations: 967 → 971. The 4 new ones and the re-pointed r1 CL-2 one are each killed on their own archive copy,
  beside the unmutated control.
- `check-plan-code.py --anchors .` OK (9820 entries). `check-selftest-counts.py --only goal-tree.py` OK (the
  docstring now says 986). `check-ratchet-contract.py` OK. `check-docs.py` OK. `check-fixture-variation.py` OK.
  `check-fixture-git-isolation.py` OK.

## Thrashing

Neither finding came from the round-1 fold. Codex says so for both, and the shallow-count and fast-forward advice
both predate it. Task 8 has had no fix-caused round, so Phase 6 is not armed. Round 3 (the Claude half, by
alternation) should check whether the two new probes changed anything in the fetch's other readers or in the
fake-run worlds.
