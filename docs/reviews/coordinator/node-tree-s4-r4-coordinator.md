# Round 4 — `node-tree-s4` — coordinator — CONVERGED (Codex, final round); merge HELD for the owner

The Codex half reviewed the PR head `6d81cc75`: the final tree, after the Phase 6 record and the decision-log row. It answered the twelve lines that `check-merge-ready.py --flagged-block` prints. The Claude half sat out because rounds alternate.

REVIEW GAP: claude — alternation

Round cap: this is round 4, so only a BLOCKER would be folded. Codex found none, and reported no new filed-class findings. The history-merge findings stay in backlog #760.

What Codex ran: all five self-tests green (gen-goals-page 94, gen-features-page 66, goal-tree 656, page_markup 207, check-page-links 108). The check-shipping-sets self-test was interrupted; its pin 366→368 was settled in round 1.

Loosening answers: 9 of 12 are `not a loosening`. Three are findings, all on one change, `scripts/gen-goals-page.py:469–472`:
- **L1 (Low; planned behaviour).** On master, `collect` refused a tree in which no node had a document or an ADR: "nothing to render". Plan Task 19 gives EVERY node a card; `goal_nodes` returns `list(nodes)`, and `is_bare` makes a node with no document, ADR, request, `done:` or `was:` one line. So a non-empty tree with no anchored node now renders bare cards, and only an empty tree is refused.
  - The coordinator checked this by hand against the diff and `goal_nodes` (`gen-goals-page.py:446`) and agrees: it is a true narrowing of the refusal, and it is what Task 19 asks for.
  - The owner's rule of 11-28 (the `s4-overnight-decisions` ledger entry) allows a merge only if every flagged line comes back `not a loosening`. This one did not, so **the merge is left to the owner**. Disposition `declined` means it was not folded: the behaviour is the plan's, and a fold would revert Task 19.

The retired `goal` / `feature` link kinds (`page_markup.py:202–204`) now raise `ValueError` through `key_link`'s unknown-kind path. They are refused, not passed through silently.

```yaml
round: 4
fixes_nontrivial: false
subject: node-tree-s4
halves:
  codex: ran
  claude: gap-alternation
findings:
  - {id: L1, severity: Low, aim: deliverable, fix_induced: false, component: gen-goals-page, disposition: declined}
```

Review: `docs/reviews/codex/node-tree-s4-r4-codex.md`.
