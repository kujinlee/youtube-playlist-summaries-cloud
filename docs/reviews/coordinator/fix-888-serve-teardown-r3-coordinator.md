# Round 3 — `fix-888-serve-teardown` — coordinator — CONVERGED (two LOW test-flake risks; Phase 6 convened on the test seam)

REVIEW GAP: codex — alternation (rounds 2+ run one half; round 2 ran Codex).

```yaml
round: 3
fixes_nontrivial: false
subject: fix-888-serve-teardown
halves:
  claude: ran
  codex: "GAP: alternation"
findings:
  - {id: CL-L1, severity: Low, aim: deliverable, fix_induced: true, component: real-sigint-cases, disposition: fixed}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: true, component: real-sigint-cases, disposition: fixed}
```

Claude (Opus) reviewed head `b49c0164` (the r2 fold): no BLOCKER, HIGH or MEDIUM; no defect in production code. The
self-test passed 507/507 twice; counts, ratchet, fixture-variation and sweep-growth (747 s of 747 s) passed. Four
mutations re-proved on scratch copies outside the repo (X-L2, P6-1, an added `end_shards`-ignores-grace probe, #863 r3),
each red only by its named case and for its named reason. Every deferred teardown step is bounded; `reap_child`'s
restored cleanup checks with a non-blocking `waitpid` before signalling, so a reaped pid is never signalled.

- **CL-L1** `explainer-serve.py:9222`: the new X-L2 case waits a fixed 0.3 s for its shell child to start ignoring
  SIGTERM. On a slow runner the child can die by the SIGTERM first, and the case reads `('returned', 'reaped')` — a
  false red, the wall-clock class X-M1 removed. Fix: start the child with `_popen_ready` and wait for its "up" line.
  To the Phase 6 review (below).
- **CL-L2** `explainer-serve.py:9231` (watchdog `:6090`): the X-L2 case swaps the module-wide `time` for one whose
  `sleep` raises; the shard watchdog thread reads the same `time` every 0.5 s and could die in the ~1 ms window.
  Master's `_SleepInterrupted` case has the same exposure; this adds a second instance. Fix: inject the sleep, or
  raise only on the main thread. To the Phase 6 review (below).

Both findings are in the test suite, were introduced by the r2 fold (fix_induced), and sit in the component where
r2's X-M1 was itself fix-induced. `check-review-decision.py` answers **ARCHITECTURE_REVIEW — thrashing:
'real-sigint-cases' carried fix-induced findings in r2 and r3**. The test (review-method, *Can a redesign remove it?*):
**yes** — all three findings (X-M1, CL-L1, CL-L2) come from one shape, cases that drive real processes against the
wall clock and patch the module-global `time`; a seam that injects the sleep/clock and a readiness handshake would
dissolve the class rather than patch one instance. So CL-L1/CL-L2 are NOT folded as patches: a Phase 6 design review
of the `real-sigint-cases` test seam is CONVENED, and its outcome decides the fix. The production teardown is not in
question (no production finding since r2).

## Correction from the Phase 6 review (appended 2026-12-09; the dispositions above are unchanged)

The Phase 6 review (`docs/reviews/architecture-review-2026-12-09-fix-888-sigint-seam.md`, *One correction to the
convening record*) corrects CL-L2's "adds a second instance": this branch deleted master's `_SleepInterrupted`, and the
r2 fold added `_SleepRaises`, so at `b49c0164` the branch had one module-global `time` swap and one `os` swap
(`_OsReapsThenRaises`) — the same exposure as master's, not a larger one. It did not change the verdict. The redesign
that review proposed (`reap_child(pid, *, kill=os.kill, waitpid=os.waitpid, sleep=time.sleep)`, its cases driven on a
model child, the probes waiting on the observed deferral) removed both swaps from the component; the same class
outside the component is filed as backlog #906 (filed on its branch as #900; renumbered at the land-1209 merge, where master had taken #900).

⟳ 2026-12-09 18:20: CL-L1 and CL-L2 dispositions `filed` → `fixed` — the Phase 6 redesign (`51eca1f7`) removed both (no fixed sleep, no module-global swap in the component); r4 (Codex) found nothing.
