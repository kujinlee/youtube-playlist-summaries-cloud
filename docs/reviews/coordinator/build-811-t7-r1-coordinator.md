# Round 1 — `build-811-t7` — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: build-811-t7
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-M1, severity: MEDIUM, aim: deliverable, fix_induced: false, component: reservation-id, disposition: fix}
  - {id: R1-CL-M1, severity: MEDIUM, aim: deliverable, fix_induced: false, component: reservation-id, disposition: fix}
  - {id: R1-CL-M2, severity: MEDIUM, aim: deliverable, fix_induced: false, component: reservation-id, disposition: fix}
  - {id: R1-CL-L1, severity: LOW, aim: deliverable, fix_induced: false, component: stop-line, disposition: fix}
  - {id: R1-CL-L2, severity: LOW, aim: deliverable, fix_induced: false, component: stop-line, disposition: fix}
  - {id: R1-CL-L3, severity: LOW, aim: deliverable, fix_induced: false, component: reservation-id, disposition: file}
  - {id: R1-CL-L4, severity: LOW, aim: deliverable, fix_induced: false, component: reservation-id, disposition: fix}
  - {id: R1-CL-L5, severity: LOW, aim: deliverable, fix_induced: false, component: shipping-sets, disposition: fix}
```

NOT CONVERGED. Subject: the Task 7 build (`4b827f93..e2dd5a2d`). Both halves probed with injected runners and the
real gate in scratch clones. What held: the ask precedes the batch push and the first merge; a refusal or CANNOT RUN
leaves nothing pushed or merged; every exit of `land` without a refresh push releases exactly once, and a refresh push
binds the right head and sha; the gate path is root-built; the override reaches the child; `parse_args` is a pure move
(84,000 random argv agree); all 14 new mutations and the moved `--run-id` one fail their named cases; anchors resolve
once; the edge pin's one new edge is batch-ci → ci-capacity; 155 s and 62 shards check out.

- **R1-CX-M1 (MEDIUM, fix)** = R1-CL-M2: `_ask` accepts rc 0 with no parsable id and proceeds silently, so `land`
  skips both release and bind. No case drives `land` against the real gate's output (renaming the gate's id line kept
  batch-ci 201/201). Fix: an rc-0 admit with no id is legitimate ONLY when the override's "no reservation was written"
  line is present; otherwise STOP (CANNOT RUN, rc 2) after releasing nothing. A case through the real ci-capacity output
  format (or its printing function) that fails if the id line changes.
- **R1-CL-L4 (LOW, fix)**: two id lines → the last is silently taken. Fix: more than one id = CANNOT RUN.
- **R1-CL-M1 (MEDIUM, fix)**: `plan` discards the id; a failed batch push leaves a 600 s reservation that refuses every
  heavy start, the retry included (reproduced with the real gate). Fix: keep the id, release it when the push fails,
  re-raise/return the push's failure. A case.
- **R1-CL-L1 (LOW, fix)**: a gate usage error (rc 1 with `usage:`) reads as a capacity refusal. Fix: report it as
  CANNOT RUN.
- **R1-CL-L2 (LOW, fix)**: the STOP line doubles "CI capacity:" and the full stop. Fix the text; a case on the exact line.
- **R1-CL-L3 (LOW, file)**: a landing's reservation (600 s) can expire during the per-member merge-ready checks (each
  up to 600 s). A limit the plan accepted; filed as backlog #836.
- **R1-CL-L5 (LOW, fix)**: `scripts/check-shipping-sets.py` `tracked_py =[` lost a space.

Next: one fresh fold agent; then round 2 with ONE half (Codex — alternation).
