# Round 2 — `fix-865-watchdog-sweep` — coordinator — Codex half (alternation); NOT CONVERGED

```yaml
round: 2
fixes_nontrivial: true
subject: fix-865-watchdog-sweep
halves:
  claude: gap
  codex: ran
findings:
  - id: R2-CX-H1
    severity: HIGH
    disposition: fix
  - id: R2-CX-M1
    severity: MEDIUM
    disposition: fix
  - id: R2-CX-L1
    severity: LOW
    disposition: fix
```

REVIEW GAP: claude — alternation (rounds 2+ run ONE half; round 3 is the Claude half).

Subject `9b799060`. Half: `docs/reviews/codex/fix-865-watchdog-sweep-r2-codex.md`.

- **R2-CX-H1**: the pre-read narrows but does not close round 1's BLOCKER: a watchdog that writes a fresh heartbeat and is
  killed between the sweeper's unlocked pre-read and its lock is credited by `fresh_watches` while the sweeper holds the
  lock (reproduced). The lock probe alone cannot tell the owner's lock from the sweeper's. Fix (coordinator's direction):
  `fresh_watches` additionally requires the heartbeat's own pid to be alive (`os.kill(pid, 0)`; ESRCH → not cover, EPERM
  → alive), so a sweeper-held lock on a dead pid never covers. Same file (`fresh_watches` lives in agent-watchdog.py).
- **R2-CX-M1**: an offset cursor into a fresh listing does not bound progress under concurrent creates/removes. Fix: a
  start chosen so every entry has a fixed per-poll chance (e.g. a random start offset modulo the listing size), or another
  rule whose bound holds under churn; state the bound.
- **R2-CX-L1**: oversized integer stamps make dead pairs unsweepable forever and can rebuild #865. Note also that
  `fresh_watches`' own `math.isfinite(at)` raises on such a stamp (the hook would crash). Fix: one conversion helper used by
  both the reader and the sweeper; an unconvertible stamp is NOT fresh (never covers) and NOT young (sweepable), which is
  safe once H1's pid check holds.
