# Round 2 — `plan-471-status` (backlog #471 plan) — coordinator

```yaml
round: 2
fixes_nontrivial: true
subject: plan-471-status
halves:
  claude: gap
  codex: ran
findings:
  - {id: R2-CX-1, severity: High, aim: deliverable, fix_induced: true, component: status-plan-legacy-reader, disposition: fixed}
  - {id: R2-CX-2, severity: High, aim: deliverable, fix_induced: true, component: status-plan-owner-answer, disposition: fixed}
  - {id: R2-CX-3, severity: High, aim: deliverable, fix_induced: true, component: status-plan-owner-answer, disposition: fixed}
  - {id: R2-CX-4, severity: High, aim: deliverable, fix_induced: true, component: status-plan-count-pin, disposition: fixed}
  - {id: R2-CX-5, severity: High, aim: deliverable, fix_induced: true, component: status-plan-legacy-reader, disposition: fixed}
  - {id: R2-CX-6, severity: Medium, aim: deliverable, fix_induced: true, component: status-plan-owner-answer, disposition: fixed}
  - {id: R2-CX-7, severity: Medium, aim: deliverable, fix_induced: false, component: status-plan-readers-agree, disposition: fixed}
  - {id: R2-CX-8, severity: Medium, aim: deliverable, fix_induced: true, component: status-plan-readers-agree, disposition: fixed}
```

## REVIEW GAP: claude — alternation

Codex: NOT CONVERGED (5 High, 3 Medium; 7 fix_induced). Counts reproduce at HEAD (910 / 820 / 90 / 12 no-word).
The round-2 bet (decision-log row written before this round) FAILED: a High caused by the r1 fold.

**Diagnosis:** every fix-induced High is machinery the r1 fold ADDED — the git-archive legacy reader, the post-merge
re-run, the `add` line, the `migrated_blob` pin. The r3 fold REMOVES that machinery rather than patching it:

- R2-CX-1/5 — no archived reader and no re-run. Task 5 migrates with the working-tree parser while it is still
  lenient (the refusal is Task 6, later in the same slice). If master moves before landing, merge master and run the
  STRICT parser over the merged file as a verify step: any row it refuses is a row filed since the ask, and goes to a
  revised ask, never a re-run.
- R2-CX-2 — the ask pins each listed row's content (a hash of its row text); `decide` refuses an answer whose row
  changed and names it for a revised ask. Cases for an edited and a closed listed row.
- R2-CX-3 — the `add` line is removed. Naming another row = a revised ask that lists it, so every row passes the
  same reasons and decisions. Open question 5 is closed by this.
- R2-CX-4 — the count pin is a ONE-TIME check of a one-time migration: it runs at the migration commit (CI sees it
  there) and is deleted with the classifier in Task 7, stated as a BOUND. No blob, no snapshot.
- R2-CX-6 — the `item` requirement follows a row's FULL reason list, shown on the row wherever it is grouped; a
  stacked-reasons case.
- R2-CX-7 — execute the emitted filter with `node` (CI has Node 22) in case 5.2; no node → CANNOT RUN.
- R2-CX-8 — case 7.1 drops, per subset reader, a row that reader is expected to show, and tests wrong inclusion separately.

Round 3: Claude (alternation); round 3 is the last before the cap (review-method §0 Q4c).
