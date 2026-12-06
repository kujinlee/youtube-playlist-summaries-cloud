# Round 5 — `build-811-t7` — coordinator

```yaml
round: 5
fixes_nontrivial: false
subject: build-811-t7
halves:
  claude: ran
  codex: skipped
findings:
  - {id: R5-CL-N1, severity: NIT, aim: deliverable, fix_induced: false, component: batch-ask, disposition: dropped}
```

REVIEW GAP: codex — alternation (round topology: rounds 2+ run one half; Codex ran round 4).

CONVERGED. Scoped, final-tree round: `8a448da6..1175af59` — round-4 records, the row-8 test change 60709c2c (CI's
mutation sweep found "rc 2 taken as an admit" surviving, because round 1's no-id rule made row 8's old input go
CANNOT RUN with or without the mutant), and a reworded backlog row. What held: with the mutant applied row 8 is the
ONLY red case (211/211 without it; the same mutant against the old fixture passes 211/211, the control); rc 2 treated
as rc 1, or the rc check deleted, also turns row 8 red; mutations 115 and 120–127 (all touching `_ask`'s rc handling)
each fail their named case; 7,838 anchors each occur once; pin 132.

- **R5-CL-N1 (NIT, dropped)**: row 8 does not assert the id-shaped line is never released. Nothing releases on a
  CANNOT RUN ask today and row 8 already asserts nothing leaves the machine; the assertion would test an absence with
  no producer. Round 5: only BLOCKERs are fixed.

Phase 6 not armed: no two consecutive rounds carry findings induced by the previous round's fix in one component.
Next: CI, then merge on READY.
