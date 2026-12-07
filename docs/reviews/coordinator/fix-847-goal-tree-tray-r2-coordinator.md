# Round 2 — `fix-847-goal-tree-tray` — coordinator

REVIEW GAP: claude — alternation; one reviewer per round in rounds 2+, the owner's 2026-10-28 answer to backlog #339.

```yaml
round: 2
fixes_nontrivial: true
subject: fix-847-goal-tree-tray
halves:
  codex: ran
  claude: "GAP: alternation, one reviewer per round in rounds 2+ (backlog #339)"
findings:
  - {id: R2-M1, severity: MEDIUM, aim: deliverable, fix_induced: true, component: goal-tree-page, disposition: fixed}
  - {id: R2-L1, severity: LOW, aim: deliverable, fix_induced: true, component: goal-tree-page, disposition: fixed}
```

Subject `f2ab512a..23ed1ba6` (the round-1 fold). Half: `docs/reviews/codex/fix-847-goal-tree-tray-r2-codex.md`.
No BLOCKER. Codex confirms every round-1 fix is present and cased; the served page is excluded from the tray search even
when it is the only candidate; marker text inside the timeline stays inside the cut.

- **R2-M1** (fix-induced: the fold moved the tray search out of the bounded composer): `write_page` calls
  `find_source` before the `COMPOSE_TIMEOUT` subprocess, so the search has no deadline and can eat the Refresh's 60 s
  before the visible tray-less fallback. Fix: one deadline over search + compose; an overrun takes the fallback path.
- **R2-L1** (fix-induced: `_replace_into`): `os.replace` on a symlinked served path replaces the link itself (probe:
  `link remains= False served= NEW target= OLD`); before, `write_text` followed it. Fix: resolve the path and replace
  the target, keeping the link.

The `check-fixture-variation.py` change is a loosening (six `page_fragment` exemptions); Codex judges the stated reason
true for the two reference calls. Accepted: `write_page`'s own call sites carry the variation and forward unchanged.
The merge check may HOLD on it; that HOLD is verified line by line, not waived. Codex's note that page and sidecar
renames can interleave between concurrent Refreshes is not a finding (no defect shown); left as stated.
