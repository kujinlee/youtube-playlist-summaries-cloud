# Round 6 — `plan-967-titles` (backlog #967 plan) — coordinator

```yaml
round: 6
fixes_nontrivial: true
subject: plan-967-titles
halves:
  claude: gap
  codex: ran
findings:
  - {id: R6-CX-H1, severity: High, aim: deliverable, fix_induced: true, component: titles-plan-bound, disposition: fixed}
  - {id: R6-CX-L1, severity: Low, aim: deliverable, fix_induced: true, component: titles-plan-bound, disposition: fixed}
```

REVIEW GAP: claude — alternation (round 5 was Claude).

Codex re-checked the round-5 fold (`eb5f34c71`): NOT CONVERGED. Self-test 111/120 in its scratch (the 9 are jsdom
cases that could not load there, as on the fold's Linux run); counts and pin arithmetic correct.

**R6-CX-H1 (reasoned, not reproduced):** `_proc_stats` lists pids before reading their states, so a member that
forks after the listing and then dies before its stat is read lets `_group_has_live` answer "no live member"
while the new child lives, and `end_pass` stops killing. Fix, precisely specified: stop only on TWO consecutive
"no live member" answers with a `killpg` between them — a child forked before the second kill is in the group
when that kill lands, and is either killed by it or listed by the second scan. **R6-CX-L1:** the Linux paragraph
says the leader is always a zombie when killing starts; a pass still alive at the grace or the limit starts with
a live leader — reword.

**Thrashing check:** r5's finding was not fix-induced (it came from the Phase 6 redesign), so r5→r6 is not two
consecutive fix-induced rounds; the arming condition does not fire. **Round cap, pre-committed here:** this is
past the cap; H1 is folded because it is a correctness hole in the kill loop with a one-rule fix. **Any further
finding in `end_pass`/`_group_has_live` is FILED to the backlog, not folded, and the build proceeds** — the
fallback, if a filed one proves real in the build, is to drop the /proc early stop (slow on Linux, never wrong).
