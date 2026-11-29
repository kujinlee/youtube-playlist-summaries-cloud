# Round 3 — `node-tree-s4` — coordinator — CONVERGED (Claude); THRASHING armed → Phase 6 before any further fold

The Claude half reviewed the round-2 fold (`bc0249d8`, `ce466fc5`) at HEAD `b95a882f`. The Codex half sat out because rounds alternate.

REVIEW GAP: codex — alternation

Findings (the Claude half; none BLOCKER or MAJOR):
- **G1 (Low; NIT; fix-induced by D2).** `goal-tree.py:1432`: `changes()` compares `copies` by list position. Two cases print a change line that says nothing:
  - When a key gains a second copy between snapshots, the line reads `open → open`, where it used to read `added`.
  - Reordering the two former goals prints a false `d2 | d1` change.
- **G2 (Low; MINOR; fix-induced by D2, a coverage gap).** Two clauses in `_merge_threads` have no case that can fail: the base-copy choice (`:380`) and the `also` union (`:384`). Each was mutated by hand and the suite still passed 656/656.
- **G3 (Low; NIT; not fix-induced).** For a `needs[].ref` whose source is the tree, the slug is not read through `was:`. A node renamed while still proposed reads as cleared plus new in history. The page's NEEDS section comes from the live run, not the log.

**Thrashing: ARMED.** The rule (`docs/review-method.md` → *The arming condition*): two consecutive rounds carry findings caused by the previous round's own fix, in one component.
- Round 2's D2 came from round 1's F2 merge.
- Round 3's G1 and G2 came from round 2's D2 merge.
- All three are in `goal-tree.py`'s history merge (`resolve_snapshot` / `_merge_threads` / `changes`).

Their low severity does not disarm it: the condition names fix-induced findings, not their weight. So **no round-4 fold patches G1 or G2.** A Phase 6 architecture review of the history merge runs first, asking whether a redesign removes the class.

Reviewer's measured bound: the real 426-snapshot log read through the current tree gives **zero** merged threads and four one-to-one renames. So every merge scenario in rounds 2 and 3 is hand-built, and no live page is affected today.

```yaml
round: 3
fixes_nontrivial: false
subject: node-tree-s4
halves:
  codex: gap-alternation
  claude: ran
findings:
  - {id: G1, severity: Low, aim: deliverable, fix_induced: true, component: goal-tree, disposition: filed}
  - {id: G2, severity: Low, aim: deliverable, fix_induced: true, component: goal-tree, disposition: filed}
  - {id: G3, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree, disposition: filed}
```

**Phase 6 outcome** (`docs/reviews/coordinator/architecture-review-2026-11-29-s4-history-merge.md`): a redesign removes the class. Thread copies are not merged; `changes()` pairs copies by `(slug, key, n)`. Spec §2.3 already says a thread line "is never merged to dedupe a ref". Nothing has to change before the merge: the path does not run on the real log (re-measured 426 of 426), and the findings are Low. **G1, G2 and G3 are filed as backlog #760,** whose *Do* is the redesign. Do not patch `copies`.

Review: `docs/reviews/claude/node-tree-s4-r3-claude.md`.
