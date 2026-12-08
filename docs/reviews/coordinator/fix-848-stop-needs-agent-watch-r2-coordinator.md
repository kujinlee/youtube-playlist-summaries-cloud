# Round 2 — `fix-848-stop-needs-agent-watch` — coordinator

REVIEW GAP: claude — alternation; one reviewer per round in rounds 2+, the owner's 2026-10-28 answer to backlog #339.

```yaml
round: 2
fixes_nontrivial: true
subject: fix-848-stop-needs-agent-watch
halves:
  codex: ran
  claude: "GAP: alternation, one reviewer per round in rounds 2+ (backlog #339)"
findings:
  - {id: R2-H1, severity: HIGH, aim: deliverable, fix_induced: true, component: watch-heartbeat, disposition: fixed}
  - {id: R2-H2, severity: HIGH, aim: deliverable, fix_induced: true, component: watch-heartbeat, disposition: fixed}
  - {id: R2-M1, severity: MEDIUM, aim: deliverable, fix_induced: false, component: watch-heartbeat, disposition: fixed}
  - {id: R2-M2, severity: MEDIUM, aim: deliverable, fix_induced: true, component: watch-heartbeat, disposition: fixed}
  - {id: R2-L1, severity: LOW, aim: instrument, fix_induced: true, component: watch-heartbeat, disposition: fixed}
```

Subject `0b1039d2..248ee926` (the round-1 fold). Half: `docs/reviews/codex/fix-848-stop-needs-agent-watch-r2-codex.md`.
Self-tests 108/108 and 118/118. All twenty loosening checks: not a loosening.

- **R2-H1**: `fresh_watches` accepts any live pid (pid reuse after a crash proves nothing) and beats up to 180 s in the future.
- **R2-H2**: heartbeat reads open any file named for a pid, outside the deadline (a FIFO blocks); `listdir` + sort precede the 256 cap; the worktree walk checks the deadline only between directories.
- **R2-M1**: a ledger builder with no `worktree` is silently skipped, so no coverage is demanded for it.
- **R2-M2**: `--from-ledger` adds only new ids; a changed worktree for an existing id is never picked up.
- **R2-L1**: the main-path fixture beats with the test runner's own pid, so it proves liveness, not a watchdog.

Thrashing is not armed: round 1's findings came from the build. Round 3 (the last fix round) reviews this fold.
