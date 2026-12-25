# Backlog #998, the owner stop names its ask: round 3 ruling (coordinator)

Round 3 alternates, so only the Codex half ran, on head `3b6b481e6`: NOT CONVERGED on two MINOR findings.
It showed no fired stop without an open ask that exits 0.

REVIEW GAP: claude — alternation

```yaml
round: 3
fixes_nontrivial: true
subject: build-998
halves:
  codex: ran
  claude: gap
findings:
  - {id: CX3-1, severity: Minor, aim: deliverable, fix_induced: true, component: check-owner-stop, disposition: fixed, summary: "a declaration rebound by an import or a def is accepted, though the round 2 ruling says a name bound twice is refused"}
  - {id: CX3-2, severity: Minor, aim: deliverable, fix_induced: true, component: check-owner-stop, disposition: fixed, summary: "the last line quoted under a rc 2 does not say that earlier lines were dropped"}
```

REDESIGNED → build-998-redesign-r1

Both findings are `fixed` by REMOVAL, in `eab86647f`: that commit deletes `scripts/check-owner-stop.py`, which carried
them, and nothing in it was patched. The rule now lives in `scripts/check-inventory.py`.

| Finding | Why it cannot recur in the new shape |
|---|---|
| CX3-1, a declaration rebound by an import or a def is accepted | no declaration is read from source: the slug is a constant the gate itself uses |
| CX3-2, the quoted last line does not say earlier lines were dropped | no child process runs, so no output of one is quoted |

Thrashing: YES. Rounds 2 and 3 both carry fold-caused findings in `check-owner-stop`, which is the arming condition
whatever their severity. The round 2 bet ("nothing caused by the r2 fold") is lost. A design review is owed before any
further fold: `docs/reviews/architecture-review-2026-12-23-build-998-owner-stop.md`.

The review ruled REPLACE and the coordinator accepted it. **Next:** round 1 of the redesign, `build-998-redesign-r1`, a
design review with both halves.
