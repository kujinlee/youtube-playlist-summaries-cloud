# Round 2 — `legacy-explainer-inventory` (backlog #814) — coordinator

```yaml
round: 2
fixes_nontrivial: false
subject: legacy-explainer-inventory
halves:
  claude: gap
  codex: ran
findings:
  - {id: R2-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: inventory-stamp, disposition: declined}
  - {id: R2-CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: inventory-population, disposition: declined}
```

REVIEW GAP: claude — alternation (both halves ran round 1).

Codex: CONVERGED, with 1 Medium and 1 Low, neither caused by the fold. It confirmed:
- inventory 0 problems; self-test 43/43; page_markup 323/323; sweep fit 7941/7980 s;
- 38/38 mutations killed in a temporary copy, each by the case it names, including all 7 new ones;
- the empty guards refuse every empty case it tried;
- R6 reads descendant pages without adding them to the population;
- an SVG `<title>` first is still idempotent;
- an unclosed comment makes `--stamp` refuse.

**The round-2 bet held:** no BLOCKER and no High.

**Declined:**
- **R2-CX-M1**: `--stamp` prepares every stamp before writing, but writes one file at a time. A write error on a
  later file (Codex made one page read-only) leaves the earlier pages stamped. Declined because `--stamp` is
  idempotent: a page already stamped is skipped, so fixing the cause and re-running completes the set. Nothing is
  corrupted or lost, and the check reports any page still unstamped. A transaction with rollback would be more code
  than the hazard warrants for a tool run once by hand. It predates the fold (the fold fixed the preparation-failure
  path, round 1 CL-L3).
- **R2-CX-L1**: the population differs from the spec's `git ls-tree` pipeline on two names: an upper-case `.HTML`
  suffix, and a tracked symlink. Declined because no such file exists under `docs/explainers/`. The check's readers
  are the shared ones in `check-page-types.py`, so moving to the spec's byte rules would split them from every other
  reader of the same directory.
