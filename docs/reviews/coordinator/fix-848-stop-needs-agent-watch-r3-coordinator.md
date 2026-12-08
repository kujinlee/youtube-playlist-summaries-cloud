# Round 3 — `fix-848-stop-needs-agent-watch` — coordinator — THRASHING: Phase 6 convened

REVIEW GAP: codex — alternation; one reviewer per round in rounds 2+, the owner's 2026-10-28 answer to backlog #339.

```yaml
round: 3
fixes_nontrivial: true
subject: fix-848-stop-needs-agent-watch
halves:
  claude: ran
  codex: "GAP: alternation, one reviewer per round in rounds 2+ (backlog #339)"
findings:
  - {id: R3-M1, severity: MEDIUM, aim: deliverable, fix_induced: true, component: watch-heartbeat, disposition: phase6}
  - {id: R3-M2, severity: MEDIUM, aim: instrument, fix_induced: true, component: tests, disposition: phase6}
  - {id: R3-L1, severity: LOW, aim: instrument, fix_induced: true, component: tests, disposition: phase6}
  - {id: R3-L2, severity: LOW, aim: deliverable, fix_induced: false, component: hook-bounds, disposition: phase6}
```

Subject `790adb60..7006e50c` (the round-2 fold). Half: `docs/reviews/claude/fix-848-stop-needs-agent-watch-r3-claude.md`.
No BLOCKER; both self-tests pass (138/138, 113/113); the hook's worst case is 9 s under its 10 s timeout.

**THRASHING is armed** (`docs/dev-process.md`, Phase 6): round 2's findings were mostly caused by round 1's fold in
component watch-heartbeat, and round 3's R3-M1 is caused by round 2's fold in the same component. No round-3 fold is
dispatched; an architecture review of the heartbeat-identity design is convened, with these findings as its input.

- **R3-M1**: `_runs_watchdog` accepts any command line that names `agent-watchdog.py` — a real `tail -f …/agent-watchdog.py`
  passed the `ps` identity check, as do `vim`, `cat` and `less`. The pid-identity rule added in round 2 is itself a
  second, weaker copy of "is this a watchdog".
- **R3-M2**: two of 18 hand mutations survive — nothing tests the per-heartbeat deadline check or that `ps` is given only
  the time left.
- **R3-L1**: the self-test's stand-in watchdog child is not killed if the suite raises.
- **R3-L2** (pre-existing): one huge directory's listing is not bounded by the deadline; not measured.

**The question for the review:** round 1 trusted a file; round 2 added a pid check to make the file trustworthy; round 3
shows the pid check needs its own identity rule. Is a heartbeat file the right evidence of a watching watchdog at all, or
should the watchdog hold something a pretender cannot (a lock, a socket, a token it wrote at start)?
