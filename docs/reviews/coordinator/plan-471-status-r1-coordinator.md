# Round 1 — `plan-471-status` (backlog #471 plan, the backlog status facet) — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: plan-471-status
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: status-plan-owner-answer, disposition: fixed}
  - {id: R1-CX-2, severity: BLOCKER, aim: deliverable, fix_induced: false, component: status-plan-reader-order, disposition: fixed}
  - {id: R1-CX-3, severity: High, aim: deliverable, fix_induced: false, component: status-plan-count-pin, disposition: fixed}
  - {id: R1-CX-4, severity: High, aim: deliverable, fix_induced: false, component: status-plan-owner-answer, disposition: fixed}
  - {id: R1-CX-5, severity: High, aim: deliverable, fix_induced: false, component: status-plan-reader-order, disposition: fixed}
  - {id: R1-CX-6, severity: High, aim: deliverable, fix_induced: false, component: status-plan-reader-order, disposition: fixed}
  - {id: R1-CX-7, severity: High, aim: deliverable, fix_induced: false, component: status-plan-readers-agree, disposition: fixed}
  - {id: R1-CX-8, severity: High, aim: deliverable, fix_induced: false, component: status-plan-reader-order, disposition: fixed}
  - {id: R1-CX-9, severity: Medium, aim: deliverable, fix_induced: false, component: status-plan-mutations, disposition: fixed}
  - {id: R1-CX-10, severity: Medium, aim: deliverable, fix_induced: false, component: status-plan-mutations, disposition: fixed}
  - {id: R1-CX-11, severity: Medium, aim: deliverable, fix_induced: false, component: status-plan-mutations, disposition: fixed}
  - {id: R1-CX-12, severity: Medium, aim: deliverable, fix_induced: false, component: status-plan-readers-agree, disposition: fixed}
  - {id: R1-CX-13, severity: Medium, aim: deliverable, fix_induced: false, component: status-plan-convention-docs, disposition: fixed}
  - {id: R1-CX-14, severity: Medium, aim: deliverable, fix_induced: false, component: status-plan-vocabulary, disposition: fixed}
  - {id: R1-CX-15, severity: Low, aim: deliverable, fix_induced: false, component: status-plan-classifier, disposition: fixed}
  - {id: R1-CL-H1, severity: High, aim: deliverable, fix_induced: false, component: status-plan-owner-answer, disposition: fixed}
  - {id: R1-CL-H2, severity: High, aim: deliverable, fix_induced: false, component: status-plan-reader-order, disposition: fixed}
  - {id: R1-CL-H3, severity: High, aim: deliverable, fix_induced: false, component: status-plan-reader-order, disposition: fixed}
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: status-plan-reader-order, disposition: fixed}
  - {id: R1-CL-M2, severity: Medium, aim: deliverable, fix_induced: false, component: status-plan-count-pin, disposition: fixed}
  - {id: R1-CL-M3, severity: Medium, aim: deliverable, fix_induced: false, component: status-plan-mutations, disposition: fixed}
  - {id: R1-CL-M4, severity: Medium, aim: deliverable, fix_induced: false, component: status-plan-mutations, disposition: fixed}
  - {id: R1-CL-M5, severity: Medium, aim: deliverable, fix_induced: false, component: status-plan-vocabulary, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: status-plan-classifier, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: status-plan-owner-answer, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: status-plan-convention-docs, disposition: fixed}
  - {id: R1-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: status-plan-reader-order, disposition: fixed}
  - {id: R1-CL-L5, severity: Low, aim: deliverable, fix_induced: false, component: status-plan-mutations, disposition: fixed}
```

Codex: NOT CONVERGED (2 BLOCKER, 6 High, 6 Medium, 1 Low). Claude: NOT CONVERGED (3 High, 5 Medium, 5 Low).
Both halves independently reproduced the plan's counts at HEAD (910 rows, 825 settled, 85 on the owner list).

**Coordinator's rulings to the fold:** no "all proposed" (one explicit answer per listed row, list identity pinned);
needs-you candidates from `goal-tree.needs_owner` (CL-H1: all five drafted candidates were already answered);
the migration reads through its own legacy reader and the strict refusal turns on after the real-file migration;
every reader of the Item tick and the Status prose switches in the slice that changes its input; the count pin
must run after the classifier is deleted.

**Folded in 0bd6c5494 (one agent).** Re-measured at adbac7b58 (backlog.md and scripts/ byte-identical to
0e5ca1eb0): 910 rows, 820 clean (open 515, done 302, parked 3), 90 on the owner list (unmapped 56, contradicted 25,
done-word 2, needs-you 0, item-tick 7); 12 rows with no word. The count moved because CX-7 added the item-tick reason.

- CX-1/CX-3/CL-H2/CL-L4: legacy reader via git archive of the ask's commit; refusal in Task 6 after the Task 5 migration; all Item-tick and Status-prose readers switch in S2.
- CX-2/CL-L2: "all proposed" removed; `list-commit` + `list-rows` pinned in the ask, re-checked by `decide`.
- CX-4/CL-M1: goal-tree `row_fates`, `fate_text`, `FATE_RE`, `ACTION_SUFFIX`, `settled_in_prose` added and switched (cases 5.10, 5.12, 5.13).
- CX-5/CL-H3: components.json, shipping-sets.json, explain-wave1 TARGETS, fixture-variation pins, selftest counts, ci.yml.
- CX-6/CL-M2: the count pin reads a recorded `migrated_blob` (git hash-object); absent → CANNOT RUN.
- CX-7: new reason `item-tick-without-severity`; answer `; item <glyph|none>`.
- CX-8: `readers_agree` gets a projection and universe per reader; a missing row is reported, a refused file is CANNOT RUN.
- CX-9/CL-M3, CX-10/CL-M4, CL-L5, CL-M5/CX-14: cases re-shaped so each named mutation goes red (1.6 nested parens, 6.8 rebinds STATUSES, 5.9 parked row, 1.2 skips self-tests and catches dict/split/separate constants).
- CX-11: a runnable isolated-manifest invocation named (not run in the fold). CX-12: `state_shown` is Python; the emitted JS table is generated from it. CX-13/CL-L3: the ✅ grep broadened, hits listed. CX-15/CL-L1: `first_word` recognises `(was`/`(filed` before stripping; anchored.

**Fold's own call, for r2 to judge:** an owner may name an unlisted row with a distinct `- add backlog #N: <value>` line (rulings 1 and 2 reconciled); recorded as the plan's Open question 5.

Round 2: Codex (alternation); Claude half REVIEW GAP — alternation.
