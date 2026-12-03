# Round 2 — `selftest-stream-802` — coordinator — the interrupt handler waits on worker locks and races the process lifecycle

REVIEW GAP: claude — alternation (round 1 ran both halves; round 2 runs Codex only).

```yaml
round: 2
fixes_nontrivial: true
subject: selftest-stream-802
halves:
  codex: ran
  claude: gap
findings:
  - {id: XH1, severity: High, aim: deliverable, fix_induced: true, component: interrupt_handler, disposition: fixed}
  - {id: XH2, severity: High, aim: deliverable, fix_induced: true, component: interrupt_handler, disposition: fixed}
  - {id: XH3, severity: High, aim: deliverable, fix_induced: true, component: interrupt_handler, disposition: fixed}
  - {id: XL1, severity: Low, aim: instrument, fix_induced: false, component: self-test, disposition: filed}
```

Codex reviewed `182dd986` (the r1 fold `a5f85bba` plus its landing). Review: `docs/reviews/codex/selftest-stream-802-r2-codex.md`.
**Held:** CPython runs the handler on the main thread, including while it waits on the pool, and `--jobs 1` takes the same
path. XM1's membership check and its write share the finish lock. The final report and the exit code of an uninterrupted
run are unchanged, and no consumer reads rc 2 as anything but a failure. Two hand-applied mutations each failed only their
named case (73/74). All 5 requested gates rc 0.

- **XH1** (High): the handler takes `_STREAM_LOCK` (~line 607) before naming suites. A worker thread holding it mid-write
  blocks the handler, so the runner can kill the collector before anything is named; a signal landing inside a buffered
  stream operation can also raise a reentrant-I/O error.
- **XH2** (High): a suite's process starts a new session (~line 485) before it is added to `_LIVE`. A signal in that gap
  names the suite but leaves its group alive.
- **XH3** (High): `communicate()` reaps the leader (~line 491) before it leaves `_LIVE` (~line 495), so the handler's
  `killpg` (~line 616) can hit a reused group id.
- **XL1** (Low): the remaining timing-bounded cases (the real 0.5 s timeout, the 1 s CM1 wait, the signal test's polling).
  Filed with the row's bounds rather than chased: each bound is far above normal scheduling delay.

**Fold direction:** the handler must neither wait on a lock that a worker can hold nor re-enter buffered I/O. Write with
`os.write(2, …)` from a snapshot, and make registration and reaping one transition that the handler sees atomically, or
signal through `Popen` objects that know their own returncode. A small race the design cannot close may stay, if it is
stated as a bound in row 802 and named by a case.

Thrashing check (review-method): this is the first round whose findings come from the previous fold, in the component
`interrupt_handler`. If round 3 finds a fix-induced High there too, Phase 6 arms. Round 3 is the last round before the cap.
