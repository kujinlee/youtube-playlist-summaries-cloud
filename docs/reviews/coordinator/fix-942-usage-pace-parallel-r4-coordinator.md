# Round 4 — `fix-942-usage-pace-parallel` — coordinator — Codex re-check of the r3 comment; CX4-L1 corrects which bounds remain

```yaml
round: 4
fixes_nontrivial: false
subject: fix-942-usage-pace-parallel
halves:
  claude: gap
  codex: ran
findings:
  - {id: CX4-L1, severity: Low, aim: deliverable, fix_induced: true, component: held-open-bound, disposition: fixed}
```

REVIEW GAP: claude — alternation (rounds 2+ run one half).

**Subject:** `72298ac04` (the r3 fold: one comment paragraph and one backlog sentence). A RE-CHECK of that change,
off the round cap. Review: `docs/reviews/codex/fix-942-usage-pace-parallel-r4-codex.md`.

Confirmed by Codex: the r3 diff is comment and prose only; an isolated copy whose hook sleeps 1.5 s before reading
stdin passed all 447 cases, both held-open cases included; the unmodified self-test passed 447/447.

- **CX4-L1 (Low, caused by r3's comment) → FIXED (text only).** The comment said the 30 s timeout was the only
  other bound on a hook's run; the held-open helper's own `p.wait(timeout=10)` kills the group at 10 s. The comment
  and backlog row 942 now name both bounds: the held-open run's 10 s kill and the closed-stdin run's 30 s timeout.

Loosening answers: the flagged lines Codex marked "finding" are the two r2 declines — the 75.1% spawn-hook band case
(CX2-L1, answered in r1) and the unbounded start-up (CX2-M1, its cost stated after r3 CL3-L1). No new loosening.

No further round: the fold is two comment lines and one backlog sentence, no executable line. The pull-request body
names it under `NO-REVIEW:`, and the merge check's HOLD on it is verified line by line before merging.
