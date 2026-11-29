# Round 1 — `node-tree-s4` — coordinator — NOT CONVERGED (Codex), CONVERGED (Claude); one fold

Both halves reviewed `git diff origin/master...87c8a5c4`, the S4 commits (plan Tasks 17–21). Both ran the five self-tests green. The Claude half also ran `check-page-links.py --build --ci` and the local `--build` (which includes `/goal-tree`), and both exited 0.

Findings:
- **C1 (Medium; Codex MAJOR; the Claude half's subtree NIT is the same defect).** `gen-features-page.py` `subtree_open` counts shared rows too. A row primary in branch A and shared into branch B adds one to B's parent, though spec §2.3 says a shared row "adds nothing to that node's counts".
  - The coordinator's ruling: a subtree total is the DISTINCT PRIMARY open rows under the node. **Fix in the fold.**
- **C2 (Medium; Codex MAJOR).** `/goal-tree` quiet nodes carry ids but no links to the other two views (Task 21 behavior 7). **Fix in the fold.**
- **C3 (Low; Codex MINOR).** The PRIORITY test's fixture has no HTML-sensitive characters, so dropping the escaping stays green.
  - **Fix in the fold** with `&`, `<` and `"` in the fixture.
  - Asserting the owner's sentence inside a test is **declined**: decision-5 keeps the owner's words out of fixtures. The live line is checked by the FAILS IF (print equals page).
- **F1 (Low; Claude MINOR).** `gen-goals-page.py` `is_bare` ignores `done:` and `was:`, so a bare card drops those lines. **Fix in the fold.**
- **F2 (Low; Claude MINOR).** `goal-tree.py` `resolve_snapshot` does not merge two logged goals that now map to one slug, so the page could carry two `id="goal-<slug>"`. CI does not build `/goal-tree`. **Fix in the fold.**
- **F3 (Low; Claude NIT).** A parent with no goal of its own is listed QUIET even when its descendants have threads. **Fix in the fold.**

**Loosening answers (Codex):**
- `4e58eab0fc86` is the shipping-set edge pin, moving 366 → 368 by design. The two new edges are named and were measured from `git archive`: `page_markup → page_chrome` (Task 17) and `check-page-links → check-features` (Task 21, one parser for the tree).
- `92d99e54199f`, `edc1d78c950b` and `8ec70d291e46` let a node with no documents or ADRs render. That is required by the approved plan: Task 19 renders every node, and a bare node is listed by name and purpose.
- The other eight checked hashes are "not a loosening".

```yaml
round: 1
fixes_nontrivial: true
subject: node-tree-s4
halves:
  codex: ran
  claude: ran
findings:
  - {id: C1, severity: Medium, aim: deliverable, fix_induced: false, component: gen-features-page, disposition: fixed}
  - {id: C2, severity: Medium, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed}
  - {id: C3, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed}
  - {id: F1, severity: Low, aim: deliverable, fix_induced: false, component: gen-goals-page, disposition: fixed}
  - {id: F2, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed}
  - {id: F3, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed}
```

Reviews: `docs/reviews/codex/node-tree-s4-r1-codex.md`, `docs/reviews/claude/node-tree-s4-r1-claude.md`.
