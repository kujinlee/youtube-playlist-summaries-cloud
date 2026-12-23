# Goal-tree true-status S2 Task 8: round 1 ruling and fold (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: goal-tree-true-status-s2-t8
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-1, severity: Medium, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "a fetch that succeeds while remote master is gone leaves a stale origin/master, and the count reads it"}
  - {id: CX-2, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "row 7 does not run in the regeneration-clone environment"}
  - {id: CL-1, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "after regen-pages a bare --print's advice to add --snapshot is wrong"}
  - {id: CL-2, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "--ff-only advice is refused on a linked worktree on a feature branch"}
  - {id: CL-3, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "the non-numeric count branch had no mutation"}
```

Reviewed head: dfe948d63b0ea1f93ccd5339ec4ea7059e0c3f4f (both halves). Folded at 1f23fdfd9 (code) and bfbaccc42
(sweep-growth row).

Codex: NOT CONVERGED, 1 MEDIUM, 1 LOW. Claude: CONVERGED, 3 LOW. All five folded; none filed.

| Finding | Ruling | What changed | Evidence |
|---|---|---|---|
| CX-1 MEDIUM — a fetch that succeeds while remote `master` is gone leaves a stale `origin/master`, and the count reads it (silent at 0) | FIX, TDD | 1f23fdfd9: new `MASTER_FETCH_REFSPEC = "+refs/heads/master:refs/remotes/origin/master"`, passed in the ONE fetch beside `ASK_FETCH_REFSPEC`. A missing explicit source fails the fetch (`fatal: couldn't find remote ref refs/heads/master`, rc 128, checked by hand in a scratch repo; with master present the two refspecs together exit 0). The failure goes through the existing `fetch_why` path, so the line is NOT READ naming the fetch. The merged section's `git log origin/master` reads after the same fetch, so it also stops reading a stale ref. | Case `⭐ backlog #1000 T8 r1 CX-1: remote master DELETED (another branch kept) …`: a real bare remote, with master deleted and branch `other` kept, and the clone level first so a stale read would be silent. RED before the fix: `got (None, [], False)`, i.e. silent. Green after. Mutation `backlog #1000 T8 r1 CX-1: the fetch does not name master …` is killed by that case (981/982). |
| CX-2 LOW — row 7 does not run in the regeneration-clone environment | FIX (fit in bounded effort) | 1f23fdfd9: row 7 gains a real regeneration clone: `git clone --shared` of the main checkout, `origin` re-pointed at the remote as regen-pages does, `REGEN_MAIN_CHECKOUT` set (restored in `finally`), then `main --snapshot --page --print --out`. | Case `⭐ backlog #1000 T8 row 7 (r1 CX-2): inside the regeneration clone …`: `--print` says `this checkout (regen) 1 merge behind`, and the written page holds neither `behind origin/master` nor `distance from origin/master`. It was green on arrival, which is expected for a coverage case. The existing `derive copies src["behind"]` mutation still covers P12. |
| CL-1 LOW — after `regen-pages`, a bare `--print` always says NOT READ, and its advice (add `--snapshot`) is wrong on that path | FIX (doc) | 1f23fdfd9: `.claude/commands/goal-tree.md` gets two sentences: that line is expected there, and its advice does not apply because the snapshot came from a fresh clone. | Doc only. `check-docs.py` OK. |
| CL-2 LOW — `git merge --ff-only origin/master` is refused on a linked worktree that sits on a feature branch | FIX | 1f23fdfd9: `behind_line` chooses the remedy by label. `main checkout` keeps `git merge --ff-only origin/master`. Any other checkout is told `a merge of origin/master in (\`git merge origin/master\`)`. | Case `⭐ backlog #1000 T8 r1 CL-2: …` checks the real worktree line (merge, no `--ff-only`) and the real main-checkout line (`--ff-only`). RED before the fix: `got (False, True, True)`. Mutation `… r1 CL-2: every checkout is told to fast-forward …` is killed (981/982). |
| CL-3 LOW — the non-numeric branch of the count had no mutation | FIX | 1f23fdfd9: mutation `backlog #1000 T8 r1 CL-3: a count that prints no number is read as 0`. | Killed by row 3 (981/982). |

## Re-bound mutations

The fetch line changed, so the three mutations anchored to it now carry the new text. Their intent is unchanged:
the #862 Phase 6 fetch capped by the ask budget, the #862 Phase 6 clock started before the fetch, and the T8 count
taken before the fetch. All three are still killed by their named cases on the archive copy (980/982, 980/982,
975/982).

## Gates (at bfbaccc42)

- `goal-tree.py --self-test`: 982/982 in the worktree, and 982/982 in a `git archive HEAD` copy with no `.git`
  (the control). Before the fold it was 979.
- Mutations: 964 → 967. All 6 touched mutations (3 new, 3 re-bound) are killed, each on its own archive copy
  beside the unmutated control.
- `check-plan-code.py --anchors .` OK (9816 entries). `check-selftest-counts.py --only goal-tree.py` OK.
  `check-ratchet-contract.py` OK. `check-fixture-variation.py` OK. `check-docs.py` OK.
- `check-sweep-growth.py --base origin/master` OK (growth 1,199.7 s against an allowance of 1201 s; this row adds 40 s).

## Thrashing

No round-1 finding came from an earlier fold: this is Task 8's first round. Round 2 (alternation) checks whether
the explicit refspec (CX-1) caused anything new in the fetch's other readers, namely the ask pass and the merged
section.
