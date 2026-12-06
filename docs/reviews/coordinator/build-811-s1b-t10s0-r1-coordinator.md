# Round 1 — `build-811-s1b-t10s0` — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: build-811-s1b-t10s0
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-H1, severity: HIGH, aim: deliverable, fix_induced: false, component: overlap-verdict, disposition: fix}
  - {id: R1-H2, severity: HIGH, aim: deliverable, fix_induced: false, component: overlap-verdict, disposition: fix}
  - {id: R1-M1, severity: MEDIUM, aim: deliverable, fix_induced: false, component: overlap-verdict, disposition: fix}
  - {id: R1-L1, severity: LOW, aim: deliverable, fix_induced: false, component: overlap-verdict, disposition: fix}
  - {id: R1-L2, severity: LOW, aim: deliverable, fix_induced: false, component: overlap-verdict, disposition: fix}
  - {id: R1-L3, severity: LOW, aim: deliverable, fix_induced: false, component: overlap-verdict, disposition: fix}
  - {id: R1-X1, severity: MEDIUM, aim: deliverable, fix_induced: false, component: capacity-hook, disposition: file}
```

Subject `be3caa77..df0aa39c` (Task 10 Step 0). Halves: `docs/reviews/claude/build-811-s1b-t10s0-r1-claude.md`,
`docs/reviews/codex/build-811-s1b-t10s0-r1-codex.md`.

- **R1-H1** (both halves; Codex H, Claude H1): a false PASS — `overlap_report` treats the last line as final without
  checking either run's `status`; a run still `in_progress` whose listed jobs are done reads HELD. Fix: guard 1 is
  INCONCLUSIVE unless both FINAL views are `completed` (plan text amended).
- **R1-H2** (Claude L3, RAISED to HIGH by the coordinator's measurement): the plan's QUEUED shape ("no job has a
  `startedAt`") never occurs on GitHub. MEASURED 2026-12-06 on run 47659165981 (PR #709's own CI): queued jobs carry
  `startedAt` ≈ the run's `createdAt`, rewritten at the real start (job 146112486877: 14:09:39 queued → 14:19:30
  in_progress). A runner-starved LATE would read RUNNING → OVERLAPPED → the probe FAILS for the wrong reason. Fix
  (plan text amended): a sample's shape is read from job `status`; timestamps only from final views; `skipped` jobs
  are left out of E_end/L_start (Claude L3's p5).
- **R1-M1** (Claude M1): a view of `{}` or without `jobs` reads NOJOB → HELD. Fix: CANNOT RUN naming the line.
- **R1-L1** (Claude L1): no case reads RUNNING from a sample — that branch's deletion survives. Fix: a case + a manifest entry.
- **R1-L2** (Claude L2): Step 4's "append the final view of each" disagrees with the reader. Fix: plan Step 4 now says the
  last line holds both final views.
- **R1-L3** (Claude L3, the skipped-job half): folded into R1-H2's fix.
- **R1-X1** (found by the Claude half and reproduced by the coordinator twice): the S1 hook refuses READ-ONLY commands at the
  limit — `gh run view … --jq` in a compound command, and a plain `grep` whose PATTERN contains the words `gh run view` —
  as an `unread start`. Not this subject (component `capacity-hook`, merged in PR #708): FILED as backlog #845.

The fold is one fresh Opus agent on `build-811-s1b-1`; round 2 is ONE half (alternation).
