# Round 3 — `fix-888-serve-teardown` — coordinator — CONVERGED (two LOW test-flake risks, filed)

REVIEW GAP: codex — alternation (rounds 2+ run one half; round 2 ran Codex).

```yaml
round: 3
fixes_nontrivial: false
subject: fix-888-serve-teardown
halves:
  claude: ran
  codex: "GAP: alternation"
findings:
  - {id: CL-L1, severity: Low, aim: deliverable, fix_induced: true, component: real-sigint-cases, disposition: filed}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: true, component: real-sigint-cases, disposition: filed}
```

Claude (Opus) reviewed head `b49c0164` (the r2 fold): no BLOCKER, HIGH or MEDIUM; no defect in production code. The
self-test passed 507/507 twice; counts, ratchet, fixture-variation and sweep-growth (747 s of 747 s) passed. Four
mutations re-proved on scratch copies outside the repo (X-L2, P6-1, an added `end_shards`-ignores-grace probe, #863 r3),
each red only by its named case and for its named reason. Every deferred teardown step is bounded; `reap_child`'s
restored cleanup checks with a non-blocking `waitpid` before signalling, so a reaped pid is never signalled.

- **CL-L1** `explainer-serve.py:9222`: the new X-L2 case waits a fixed 0.3 s for its shell child to start ignoring
  SIGTERM. On a slow runner the child can die by the SIGTERM first, and the case reads `('returned', 'reaped')` — a
  false red, the wall-clock class X-M1 removed. Fix: start the child with `_popen_ready` and wait for its "up" line.
  FILED (round cap: r3 is the last round that folds; a rare test flake is not a BLOCKER, and a fold would owe r4).
- **CL-L2** `explainer-serve.py:9231` (watchdog `:6090`): the X-L2 case swaps the module-wide `time` for one whose
  `sleep` raises; the shard watchdog thread reads the same `time` every 0.5 s and could die in the ~1 ms window.
  Master's `_SleepInterrupted` case has the same exposure; this adds a second instance. Fix: inject the sleep, or
  raise only on the main thread. FILED, with CL-L1, as one backlog row.

Both findings are in the test suite, were introduced by the r2 fold (fix_induced), and sit in one component; this is
the first round whose findings came from the previous round's fix in `real-sigint-cases` after r2's X-M1 was
itself fix-induced there. Thrashing check (two consecutive fix-induced rounds in one component): r2 X-M1
(real-sigint-cases, fix_induced) and r3 CL-L1/L2 (real-sigint-cases, fix_induced) — the arming shape is MET in form.
Answer: these are LOW test-only flake risks with named mechanical fixes, not a design that keeps moving; the
production teardown has been stable since r2. Filed rather than folded; a Phase 6 review is not convened for two
LOW test-harness timing nits — recorded here so the call is visible.
