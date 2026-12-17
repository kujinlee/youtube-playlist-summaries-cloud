# Round 4 — `sweep-explainer-980` (backlog #980) — coordinator — CONVERGED (Codex re-check past the round cap); findings FILED

```yaml
round: 4
fixes_nontrivial: false
subject: sweep-explainer-980
halves:
  codex: ran
  claude: gap
findings:
  - {id: R4-CX-H1, severity: High, aim: deliverable, fix_induced: false, component: holder-pin, disposition: filed}
  - {id: R4-CX-H2, severity: High, aim: deliverable, fix_induced: false, component: holder-pin, disposition: filed}
  - {id: R4-CX-M1, severity: Medium, aim: deliverable, fix_induced: true, component: naming-targets, disposition: filed}
```

REVIEW GAP: claude — alternation

Codex half on `d5bd013cd` (the r3 fold `95787c47e` plus the round-4 bet row): `docs/reviews/codex/sweep-explainer-980-r4-codex.md`,
VERDICT CONVERGED. It confirmed that r3's H1 (a reader behind an imported helper) and M1 (a page name in a comment) are closed,
and that a relative `from . import` is followed. The self-test passes 700/700 and the anchors resolve.

## Round cap (`review-method.md` §0 Q4c): every finding FILED, none a BLOCKER

All three are filed as **backlog #985**:
- **R4-CX-H1:** a computed name in `importlib.import_module` or `runpy.run_path` reads as resolved.
- **R4-CX-H2:** `exec` over a file's text and `subprocess` calls are not recognised as loads.
- **R4-CX-M1:** two of 129 pages select 59 of 118 manifests.

**Why not a BLOCKER:** the cost of H1 and H2 is that a manifest goes unrun on the PR. The scheduled full sweep runs every manifest and
opens a `sweep-red` issue on a red result, so the defect surfaces late but is never lost. M1 errs in the fail-safe direction: it
costs CI minutes on 2 pages and loses nothing. Neither is a correctness defect in what ships, nor a loosening. Before this branch,
every page edit selected 74 of 118 manifests.

## Q5: thrashing

**NO.** R4-CX-M1 is fix-induced in `naming-targets`. The previous fix-induced finding, R3-CX-L1, was in `backlog-row`, so this is
not two consecutive rounds in ONE component. H1 and H2 are not fix-induced: the static closure never covered these load
mechanisms, and r3's fold widened what it covers without causing them. Phase 6 does not arm.

## The round-4 bet

**LOST.** The failure observation was "a BLOCKER or High in r4, or any finding caused by this fold". H1 and H2 are rated High
(not fix-induced), and M1 is fix-induced.

**Next:** run the PR-only gates, open the PR, and merge on READY, landing before backlog #983 (both touch `check-plan-code.py`).
