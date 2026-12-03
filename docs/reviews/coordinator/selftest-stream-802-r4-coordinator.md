# Round 4 — `selftest-stream-802` — coordinator — the handler's write is bounded; one claimed BLOCKER is the stated bound

REVIEW GAP: claude — alternation (round 3 ran Claude; round 4 runs Codex only).

```yaml
round: 4
fixes_nontrivial: false
subject: selftest-stream-802
halves:
  codex: ran
  claude: gap
findings:
  - {id: XB1, severity: Low, aim: deliverable, fix_induced: false, component: interrupt_handler, disposition: declined}
  - {id: XB2, severity: High, aim: deliverable, fix_induced: false, component: interrupt_handler, disposition: fixed}
  - {id: XM1, severity: Medium, aim: instrument, fix_induced: true, component: self-test, disposition: fixed}
  - {id: XL1, severity: Low, aim: deliverable, fix_induced: true, component: run_self_test, disposition: fixed}
```

Codex reviewed `c8b3753a` (round 3's fix). Review: `docs/reviews/codex/selftest-stream-802-r4-codex.md`. VERDICT: NOT
CONVERGED. **Held:** the names are snapshotted before the kill; `kill_group` reads neither pipe after the close; a failed
drain never reaches `out + err`; the XH1 anchor matched once.

- **XB1** (Codex: BLOCKER; recorded Low, **declined**): a lock held past `HANDLER_WAIT` kills nothing. This is the
  **stated bound** written in round 2: it is in `_on_interrupt`'s docstring, the `r2 BOUND` case proves it, and the run
  prints "NO suite's process group was killed". My round-4 prompt overstated the property and left that bound out;
  the code was not wrong. Recorded Low because the review found nothing that was not already stated and tested.
- **XB2** (Codex: BLOCKER; recorded High, **fixed**): `_write_fd` could block forever on a full pipe, so the handler
  never exited 2. The groups were already dead by then (round 3), so it was a hang until CI's own kill, not a leak.
  **Fixed:** the fd is made non-blocking; each write waits for room with `select` until a deadline (`wait`), and what
  does not fit is dropped; the blocking mode is restored. Case `backlog #802 r4` fills a real pipe and requires the
  kill and the exit 2 within the bound. One mutation (no deadline), pin 51 -> 52.
- **XM1** (Medium, fix-induced): round 3's case joined for 2 s, so it was scheduling-dependent, and its cleanup could
  block. **Fixed:** the ORDER is now checked where it happens: a recording `_write_fd` stores the kills made before it
  ran. The full-pipe half joins for 10 s against a 0.2 s bound, drains non-blocking only on the red side, and closes
  both fds in a `finally`. The r3 CM1 mutation now dies through the recorded order.
- **XL1** (Low, fix-induced): a `close()` error replaced the exception in flight. **Fixed:** each pipe is closed in its
  own `try`.

`fixes_nontrivial: false`: a bounded loop around an existing `os.write`, a rewritten case, and two `try` blocks.
**Thrashing:** XB2 is a High but NOT fix-induced (the unbounded write predates round 3), and round 3 had no High, so two
consecutive rounds of fix-induced Highs did not happen. Phase 6 does not arm. Round 5 is a Claude delta of this fold.
