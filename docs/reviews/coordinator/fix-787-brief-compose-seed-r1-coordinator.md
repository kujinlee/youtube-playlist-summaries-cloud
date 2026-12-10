# Round 1 — `fix-787-brief-compose-seed` — coordinator — both halves; NOT CONVERGED, no BLOCKER, the suite can still abort

```yaml
round: 1
fixes_nontrivial: true
subject: fix-787-brief-compose-seed
halves:
  claude: ran
  codex: ran
findings:
  - {id: F1, severity: Medium, aim: deliverable, fix_induced: false, component: brief-compose-suite, disposition: fixed}
  - {id: X1-M1, severity: Medium, aim: deliverable, fix_induced: false, component: brief-compose-suite, disposition: fixed}
  - {id: X1-L1, severity: Low, aim: deliverable, fix_induced: false, component: brief-compose-bound, disposition: fixed}
  - {id: F2, severity: Low, aim: instrument, fix_induced: false, component: brief-compose-suite, disposition: fixed}
  - {id: F3, severity: Low, aim: instrument, fix_induced: false, component: brief-compose-suite, disposition: fixed}
  - {id: F4, severity: Low, aim: deliverable, fix_induced: false, component: brief-compose-bound, disposition: fixed}
  - {id: F5, severity: Low, aim: instrument, fix_induced: false, component: brief-compose-suite, disposition: fixed}
```

**Q0:** a local change to one program's self-test reporting, its choice of sample page and one documented bound (backlog
#787 and #783). Instrument: the self-test, its mutations, and runs in scratch projects with the seed files missing.

**Subject:** `b57490b9`. Reviews: `docs/reviews/claude/fix-787-brief-compose-seed-r1-claude.md` and
`docs/reviews/codex/fix-787-brief-compose-seed-r1-codex.md`, both NOT CONVERGED.

**`disposition: fixed` records what the fold is briefed to do; it is true once that fold lands.**

- **F1 and X1-M1** are one defect, found by both halves. With the seed fragment or the seed page missing, the seed case
  goes red with its reason and a later case then aborts the suite. The exit code is still 1, so nothing is falsely green.
- **X1-L1 and F4** are one sentence. The refusal of a linked `docs` holds only when the served root is the project's own
  `docs/explainers` and the composer runs from the project's top directory. Both descriptions are corrected; the code is not
  changed.
- **F2, F3, F5** are three behaviours no case can fail on: the path a reason takes to the printed line, the folding of a
  reason of several lines, and the dated-name rule.

**Next:** round 2, one half (Codex), on the fold.
