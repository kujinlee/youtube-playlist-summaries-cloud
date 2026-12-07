# Round 6 — `fix-848-stop-needs-agent-watch` — coordinator — the one extra half the owner approved; stopped

REVIEW GAP: claude — alternation; one reviewer per round in rounds 2+, the owner's 2026-10-28 answer to backlog #339.

```yaml
round: 6
fixes_nontrivial: false
subject: fix-848-stop-needs-agent-watch
halves:
  claude: "GAP: alternation, one reviewer per round in rounds 2+ (backlog #339)"
  codex: ran
findings:
  - {id: R6-1, severity: LOW, aim: deliverable, fix_induced: true, component: watch-heartbeat, disposition: rejected}
  - {id: R6-2, severity: LOW, aim: deliverable, fix_induced: true, component: watch-heartbeat, disposition: rejected}
  - {id: R6-3, severity: LOW, aim: deliverable, fix_induced: true, component: watch-heartbeat, disposition: filed}
```

Subject `e668baa7..23a29afb` (the round-5 fold: lock probed before the heartbeat is read). Half:
`docs/reviews/codex/fix-848-stop-needs-agent-watch-r6-codex.md`. The reviewer ran both self-tests (147/147, 113/113),
applied the six touched mutation rows (each red on its named case; pin 135 = rows), ran a real watchdog (covered after
its first poll, no cover after SIGKILL: F4 held) and confirmed the root SKIP prints and counts.

R5-BLOCKER1 is closed: the reviewer reports the predecessor-file interleaving no longer credits a dead watchdog.

## Why R6-1 and R6-2 are not BLOCKERs — traced, not measured

The reviewer labelled both BLOCKER. Both are the reader's ANSWER being true at the moment `P` of the lock probe
(`scripts/agent-watchdog.py`, `fresh_watches`: `alive = held(directory, stem)` then `between(...)` then `_read_beat`):

- **R6-1** — the holder dies between `P` and the read. At `P` the lock was held, and by the ordering argument every
  `<pid>.json` present after `P` was written under that holder's lock (or a later holder's), so the fresh heartbeat
  read is the live holder's. "Covered" was TRUE at `P`. It is the same answer the reader gives when the watchdog dies
  one instant AFTER `fresh_watches` returns, which no reader of a liveness signal can exclude.
- **R6-2** — a watchdog starts between `P` and the read. At `P` no watchdog held the lock: "not covered" was TRUE at
  `P`. The consequence is one refused stop; the next stop attempt sees the new watchdog.

R5-BLOCKER1 was different in kind: it paired a lock held at one moment with a file that, at that moment, no longer
existed — an answer true at NO moment. That is the class the fold closed.

**The stated bound:** `fresh_watches` answers as of its lock probe. A watchdog that dies or starts after the probe is
seen by the NEXT hook pass, never this one. Disposition: rejected as findings, recorded here as the bound.

## R6-3 — filed

The ordering comment says the entry "was already skipped" when the probe saw the lock not held; the code reads the
file first and rejects the entry after the read. Comment wording only, no behaviour: FILED as a backlog row (round cap,
from r4 only a BLOCKER is fixed).

## Outcome

Stopped at round 6, as the owner's 07:13 answer to `docs/asks/2026-12-07-848-heartbeat-race.md` set: the race fix,
one more half, then merge. No fold. The decision-log row is closed (`outcome: stopped`, `rounds_at_termination: 6`).
