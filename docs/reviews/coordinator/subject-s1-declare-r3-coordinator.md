# Round 3 — `subject-s1-declare` — coordinator — ✅ CONVERGED (Claude)

REVIEW GAP: codex — alternation

The Claude half ran on `029f19bae` (the r2 fold) and CONVERGED: the fold closes R2-CX-M1 with no new defect.
It built every non-regular input (FIFO, socket, link to a FIFO, `/dev/null` link, a link to a directory, an `*.html`
directory, a loop, a dangling link, a mode-000 file) and each matched the r2 ruling; case 1.17 goes red in 5.4 s under its
mutation with no later case broken; every re-anchored mutation dies by its named case; `check-shipping-sets.py
--self-test` 241/241 (the run round 1 could not make). Two Lows, both FILED under the round cap rather than folded,
since a fold now would ship code no round reviewed. No thrashing: r2's finding was fix-induced, r3 has none.

```yaml
round: 3
fixes_nontrivial: false
subject: subject-s1-declare
halves:
  codex: gap
  claude: ran
findings:
  - {id: R3-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: page-markup-subject-reader, disposition: filed}
  - {id: R3-CL-L2, severity: Low, aim: instrument, fix_induced: false, component: page-markup-mutations, disposition: filed}
```

## Rulings

| Id | Ruling |
|---|---|
| R3-CL-L1 | FILED as backlog #950. The check-then-open window (a page swapped for a FIFO after `stat()`) is real but has no caller outside the self-test until S2; the S2 Task 3 builder takes in the `O_NONBLOCK` + `fstat` fix |
| R3-CL-L2 | FILED as backlog #951. Case 1.16 already goes red when the directory skip is removed (checked by hand); the missing piece is the manifest entry, taken in with #950 |
