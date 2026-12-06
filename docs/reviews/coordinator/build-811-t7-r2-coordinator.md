# Round 2 — `build-811-t7` — coordinator

```yaml
round: 2
fixes_nontrivial: true
subject: build-811-t7
halves:
  claude: skipped
  codex: ran
findings:
  - {id: R2-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: true, component: reservation-id, disposition: fix}
```

REVIEW GAP: claude — alternation (round topology: rounds 2+ run one half; both halves ran round 1).

NOT CONVERGED. Scoped to the round-1 fold (`18e8c0c4..09de1a9a`). What held: rewording the real gate's
no-reservation line in a scratch clone turns the named override case red (208/209); the marker inside an advice line
is CannotRun, only on its own line is it an override admit; a 15-character id is CannotRun; plan releases once on a
failed push and never on success; a real refusal for a branch containing `usage:` stays a refusal; the STOP line has
one prefix and one full stop; land's STOP/exception paths release once and bind paths bind once; anchors resolve once,
pin 128, fit 7,670 s of 7,680 s at 62 shards.

- **R2-CX-B1 (BLOCKER, fix, fix-induced by the R1-CL-L4 fix)**: an rc-0 answer with the SAME id on two lines is
  rejected (correct) but released twice — the release loop walks occurrences, not distinct ids. Fix: release each
  distinct id once (order kept), still CANNOT RUN; a case with a duplicated id asserting exactly one release.

Codex NOT RUN: the 12 hand mutation kills (its scratch clone failed to build); round 3 (Claude) re-establishes them.

Next: one fresh fold agent; round 3 with ONE half (Claude — alternation).
