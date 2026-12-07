# Round 3 — `fix-847-goal-tree-tray` — coordinator — THRASHING: Phase 6 convened

REVIEW GAP: codex — alternation; one reviewer per round in rounds 2+, the owner's 2026-10-28 answer to backlog #339.

```yaml
round: 3
fixes_nontrivial: true
subject: fix-847-goal-tree-tray
halves:
  claude: ran
  codex: "GAP: alternation, one reviewer per round in rounds 2+ (backlog #339)"
findings:
  - {id: R3-M1, severity: MEDIUM, aim: deliverable, fix_induced: true, component: goal-tree-page, disposition: fixed}
  - {id: R3-M2, severity: MEDIUM, aim: deliverable, fix_induced: true, component: goal-tree-page, disposition: fixed}
  - {id: R3-L1, severity: LOW, aim: deliverable, fix_induced: true, component: goal-tree-page, disposition: fixed}
  - {id: R3-L2, severity: LOW, aim: deliverable, fix_induced: true, component: goal-tree-page, disposition: declined}
  - {id: R3-L3, severity: LOW, aim: instrument, fix_induced: true, component: goal-tree-page, disposition: fixed}
```

Subject `d6f440d8..9c468c86` (the round-2 fold). Half: `docs/reviews/claude/fix-847-goal-tree-tray-r3-claude.md`.
No BLOCKER; both self-tests pass (696/696, 281/281).

**THRASHING is armed** (`docs/dev-process.md`, Phase 6): round 2's findings came from round 1's fold, and round 3's
come from round 2's fold, all in one component (`write_page` / `_replace_into` in `scripts/goal-tree.py`). The arming
condition is met, so no round-3 fold is dispatched; an architecture review of that component is convened and these
findings are its input.

- **R3-M1** (from the round-1 fold, R1-L3): a dangling or unreadable `*.html` in the served root makes `write_page`
  raise; no page is written, where before the fold brief-compose gave rc=1 and a tray-less page that said why. The
  in-process `find_source` catches only SystemExit.
- **R3-M2** (from round 2): "the compose gets only the remaining time" has no case; `timeout=COMPOSE_TIMEOUT` passes.
- **R3-L1** (from round 2): "none left means no compose" has no case; deleting `left <= 0` passes.
- **R3-L2** (from round 2): `_replace_into` raises on a symlink dangling into a missing or read-only directory, where
  before it replaced the link and wrote the page.
- **R3-L3** (from round 2): brief-compose's new deadline check has no mutation manifest row.

**Dispositions after the Phase 6 review** (`docs/reviews/architecture-review-2026-12-06-goal-tree-tray-compose.md`,
candidate (c), built): R3-M1, R3-M2, R3-L1 and R3-L3 are fixed by the redesign — the tray search returns to the
brief-compose child (`--exclude`), so a bad candidate is a tray-less page again and the `left` arithmetic and the
deadline clause they named are deleted. R3-L2 is declined by the Phase 6 review: a docstring in `_replace_into`
states the bound (the rename needs a writable directory; a failed write is fatal).

**The pattern the review is asked about:** each fold moved a responsibility (search, output path, write) out of
brief-compose's bounded, failure-handled subprocess into `write_page`, and each move dropped one property the
subprocess had given for free (a timeout, a fallback on any error, writing through a link).
