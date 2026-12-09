# Round 1 — `fix-865-watchdog-sweep` — coordinator — both halves; NOT CONVERGED

```yaml
round: 1
fixes_nontrivial: true
subject: fix-865-watchdog-sweep
halves:
  claude: ran
  codex: ran
findings:
  - id: R1-CX-B1
    severity: BLOCKER
    disposition: fix
  - id: R1-CL-H1
    severity: HIGH
    disposition: fix
  - id: R1-CX-M1
    severity: MEDIUM
    disposition: fix
  - id: R1-CL-L1
    severity: LOW
    disposition: fix
  - id: R1-CX-L1
    severity: LOW
    disposition: fix
```

Subject `f9dec22b`. Halves: `docs/reviews/codex/fix-865-watchdog-sweep-r1-codex.md`, `docs/reviews/claude/fix-865-watchdog-sweep-r1-claude.md`.

Both halves passed the self-tests (155/155, check-idle-stop 113/113), saw the FAILS-IF case red on origin/master, and saw
all 8 new mutations killed. Both found no path that removes a LIVE watchdog's files.

- **R1-CX-B1 = R1-CL-H1** (`sweep_beats`): the exclusive lock on a dead pair is taken BEFORE the youth check, so during
  that window the Stop hook's shared probe reads the dead pair as held and counts its fresh heartbeat — a false stop.
  Both halves reproduced it. Fix: check youth before locking; re-check under the lock; a case that reads the hook
  DURING the sweeper's lock on a young dead pair and expects it not counted.
- **R1-CX-M1**: the bounded scan restarts at the directory's head each poll, so 1024 retained entries starve later
  crashed pairs. Fix: make progress past retained entries (e.g. scan locks only, or rotate the start), with a case.
- **R1-CL-L1**: an integer `updated_at` too large for float raises OverflowError in `_beat_young` and crashes every live
  watchdog. Fix: treat an unconvertible timestamp as not-young-and-not-fresh without raising, with a case.
- **R1-CX-L1**: the 300-pair case uses 4 children with synthetic PIDs; its description must say so.
