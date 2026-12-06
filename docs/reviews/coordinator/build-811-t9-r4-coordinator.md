# Round 4 — `build-811-t9` — coordinator

```yaml
round: 4
fixes_nontrivial: true
subject: build-811-t9
halves:
  claude: skipped
  codex: ran
findings:
  - {id: R4-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: capacity-docs, disposition: fix}
  - {id: R4-CX-B2, severity: BLOCKER, aim: deliverable, fix_induced: true, component: capacity-docs, disposition: fix}
  - {id: R4-CX-B3, severity: BLOCKER, aim: deliverable, fix_induced: true, component: capacity-docs, disposition: fix}
```

REVIEW GAP: claude — alternation

Subject `297ab6f2..00efd6e7` (the round-3 fold of the `ci-capacity` row in `docs/process-checklists.md`). Past the round
cap (§0 Q4c): only BLOCKERs are fixed, and all three are BLOCKERs (a sentence that contradicts the code).

- **R4-CX-B1** (pre-existing): the replacement-push sentence omits `decide`'s second condition — no live reservation.
- **R4-CX-B2** (from the r3 fold): "a failed compound command's reservations stay the full 600 s" — `fail_hook` counts
  COUNTED starts, so a compound command with one counted part is released; and reservations also end by their own run
  or `--release`.
- **R4-CX-B3** (from the r3 fold): the `_ask` sentence overstates exclusivity (one id is accepted even beside the
  no-reservation line; repeated no-reservation lines are accepted).

**Round cap question — thrashing or prose floor? PROSE FLOOR.** Evidence per finding: every finding in r3 and r4 is
the same shape — a prose sentence restating a decision function's conditions, missing one (B1, r3 B1–B3) or
overstating one the previous fold added (B2, B3). The code did not move; only the restatement did. Two of the three
here came from the r3 fold, in the same component as r3's own findings, so another precise rewrite would produce the
next round's findings. The redesign that removes the class: **the row stops restating conditions.** It keeps what a
reader ACTS on (what is gated, the limit, the override, CANNOT RUN denies, the bound, `--status`), and for every
exception it NAMES the deciding symbol (`decide`, `_claimed`, `_push_start`, `fail_hook`, `_ask`, the classifier)
without paraphrasing its conditions — "the script is the truth; these lines are pointers" (`docs/dev-process.md`).
That fix deletes all three sentences rather than patching them.

Round 5 (Claude, alternation) checks the shortened row: a sentence that still states a condition the code contradicts
is a BLOCKER; anything else is filed.
