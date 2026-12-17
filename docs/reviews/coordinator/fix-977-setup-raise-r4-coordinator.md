# Round 4 — `fix-977-setup-raise` — coordinator — NOT CONVERGED (Codex) on redesign B; the Phase 6 retreat taken

Half: [`codex/fix-977-setup-raise-r4-codex.md`](../codex/fix-977-setup-raise-r4-codex.md) (NOT CONVERGED, 1 MEDIUM), at `d37c4b6b3`.
REVIEW GAP: claude — alternation (round 3 was the Claude half).

```yaml
round: 4
fixes_nontrivial: false
subject: fix-977-setup-raise
halves:
  codex: ran
findings:
  - {id: CX1, severity: Medium, aim: deliverable, fix_induced: true, component: ended-early-reporter, disposition: filed}
```

| Id | Finding | Disposition |
|---|---|---|
| CX1 | B relies on `check-fixture-git-isolation.py` rule 2 to make "the dispatch block is the top of a suite" static, but rule 2 proves an entry's SHAPE, not that it is entered once: a suite body that calls its own entry again (`globals()["_self_test"]()`) passes the guard (`(0, [])`) and prints two ended-early lines for one raise (rc 1) | **Filed as backlog #993**, with B. This is the 4th bug hunt (round cap: filed unless BLOCKER), and it is a fold-caused MEDIUM in `ended-early-reporter`, which is retreat trigger 3 of the Phase 6 review. The review's proposed fix (a static re-entry refusal) needs no run-time state, so trigger 1 did not fire; trigger 3 alone decides |

**The retreat, as pre-agreed in `architecture-review-2026-12-17-ended-early-reporter.md`:** the five B commits
(`aec6b8cdd`, `3998d3de7`, `d77f439ab`, `422ae0693`, `37cb5ea12`) are reverted in one commit, so `scripts/`, the mutation
manifest and `docs/backlog.md` row #977 equal `f0b62c99d` — the tree round 3 (Claude) found CONVERGED, with its 3 LOWs
documented as stated bounds. `git diff f0b62c99d -- scripts/` is empty after the revert. Redesign B, the reverted commits
as its starting point, and CX1 are backlog #993.

Other r4 results, recorded: SystemExit(0)/(1), GeneratorExit, KeyboardInterrupt and a raising `__str__` each behaved as
B intended; `fixture_git.py --self-test` 84/84 and the isolation guard 141/141 at `d37c4b6b3`; each of B's 3 new mutations
went red by itself. None of that carries to the merged tree, which has none of B.

Thrashing answer (dev-process Phase 6): the Phase 6 review ran (`9ccb277ac`), found thrashing, and chose B with a retreat;
B tripped the retreat, so the redesign is deferred rather than patched a third time on this branch.
