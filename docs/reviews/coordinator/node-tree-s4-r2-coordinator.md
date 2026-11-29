# Round 2 — `node-tree-s4` — coordinator — NOT CONVERGED (Codex); one fold

Codex reviewed the round-1 fold (`5af67ac7`, `27770438`) at HEAD `50562134`. The Claude half sat out: rounds 2 and later alternate, and Codex found the round-1 MAJORs, so it checked their fixes.

REVIEW GAP: claude — alternation

What Codex checked:
- All five self-tests and `check-page-links.py --build --ci` were green.
- Each of the seven new mutations failed its named case in an isolated copy.
- The `/features` primary counts and parent totals agree with the C1 ruling.

Findings:
- **D1 (Medium; Codex MAJOR).** `goal-tree.py` `resolve_snapshot` maps only `goals[].slug` through `was:`. It does not map the slugs a thread is shared with.
  - The failure: a thread shared with `old`, whose node is now `current` with `was: old`, renders a stale `NODE · old` section and lists `current` as QUIET. The page also carries two `id="goal-old"`.
  - It predates round 1 (Task 20's history reading), so it is not fix-induced.
  - **Fix in the fold:** every slug a logged snapshot names is resolved.
- **D2 (Medium; Codex MAJOR).** `goal-tree.py` `changes()` indexes threads by `(slug, key)`. After the round-1 F2 merge, two former goals can each hold the same key, and the index keeps only the last copy, so a change to the first copy reads as `NO_READER_CHANGE`.
  - **Fix-induced** by F2.
  - The coordinator's ruling: same-key threads in one merged goal become one thread that carries both copies' compared content in log order. A change to either copy is then seen, and the section lists the key once (G7).
  - **Fix in the fold,** plus a search one level up for any other by-slug or by-key dict that drops a duplicate after the merge.

Thrashing check: round 1 had no fix-induced finding, and round 2 has one, D2 in goal-tree. That is not two consecutive rounds, so Phase 6 is not armed. If round 3 finds another fix-induced defect in goal-tree, it arms.

Loosening answers: the same hashes as round 1, with the same answers (`node-tree-s4-r1-coordinator.md`). The pin moves for the two named edges, and bare nodes render by the plan's Task 19.

```yaml
round: 2
fixes_nontrivial: true
subject: node-tree-s4
halves:
  codex: ran
  claude: gap-alternation
findings:
  - {id: D1, severity: Medium, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed}
  - {id: D2, severity: Medium, aim: deliverable, fix_induced: true, component: goal-tree, disposition: fixed}
```

Review: `docs/reviews/codex/node-tree-s4-r2-codex.md`.
