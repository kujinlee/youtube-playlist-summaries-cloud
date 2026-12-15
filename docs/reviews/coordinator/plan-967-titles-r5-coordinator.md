# Round 5 — `plan-967-titles` (backlog #967 plan) — coordinator

```yaml
round: 5
fixes_nontrivial: true
subject: plan-967-titles
halves:
  claude: ran
  codex: gap
findings:
  - {id: R5-CL-H1, severity: High, aim: deliverable, fix_induced: false, component: titles-plan-bound, disposition: fixed}
  - {id: R5-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: titles-plan-bound, disposition: fixed}
  - {id: R5-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: titles-plan-bound, disposition: fixed}
```

REVIEW GAP: codex — alternation (round 4 was Codex).

Claude: VERDICT CONVERGED, no BLOCKER; the round-4 fold reads every report correctly in every order tried, on
macOS and Linux (`os.waitid` with `WNOWAIT` works on both). The owner chose to keep the redesign
(`docs/asks/2026-12-15-transcript-titles-retreat.md`, answered 10:14), so the Phase 6 retreat is settled and is
not re-asked for this finding.

**R5-CL-H1 is folded despite the round cap**, because it blocks the BUILD, not the wording: on Linux `killpg` on a
group whose only member is an exited, unreaped leader keeps succeeding, so `end_pass` spends its whole 5 s
`KILL_DRAIN` on every pass — the suite measured 359 s on Linux against 30 s on macOS, and the mutation sweep's
CI shards would blow their budgets. Results stay correct. It came from the Phase 6 redesign, not the round-4
fold (`fix_induced: false`). Fix: "the group is empty" means no LIVE member — stop repeating the kill once the
leader has exited and the group has no member that is not a zombie (Linux: read the group's members' states;
macOS: unchanged, ESRCH/EPERM). R5-CL-L1 (cite the Linux measurement) and R5-CL-L2 (a P13 child that exits
nonzero inside the grace) are folded with it.
