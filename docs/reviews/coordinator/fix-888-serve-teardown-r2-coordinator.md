# Round 2 — `fix-888-serve-teardown` — coordinator — NOT CONVERGED (two timing ceilings; reap_child lost its cleanup)

REVIEW GAP: claude — alternation (rounds 2+ run one half; round 1 ran both).

```yaml
round: 2
fixes_nontrivial: true
subject: fix-888-serve-teardown
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - {id: X-M1, severity: Medium, aim: deliverable, fix_induced: true, component: real-sigint-cases, disposition: fixed}
  - {id: X-L2, severity: Low, aim: deliverable, fix_induced: true, component: reap-child, disposition: fixed}
```

Codex (gpt-6.1-terra) reviewed head `14e59c5c` (fold `81a1356c`); the self-test passed 505/505 and sweep-growth passed.

- **X-M1, `explainer-serve.py:9116`, `:9427`.** The short-grace case asserts under 1 s and the real-SIGINT shard probe under
  3 s, as wall-clock ceilings. A descheduled CI runner can exceed them after a correct kill and reap, a false red — the
  same class as backlog #861's Z1 flake. Fix: assert the PROPERTY (the shard is dead and reaped, the interrupt arrived)
  and keep any bound loose enough to mean "did not wait the full unbounded time" (e.g. well under the probe's own
  timeout), not a tight wall-clock.
- **X-L2, `explainer-serve.py:3727`.** The fold removed `reap_child`'s own exception cleanup, relying on the callers'
  deferral. An exception that is not the deferred SIGINT (another handler, an explicit raise) during the SIGTERM wait now
  escapes before the SIGKILL and wait, leaving the child alive, where master killed and reaped it first. The loosening
  check flagged 13 hunks with the same finding. Fix: restore the try/finally (SIGKILL + wait on any exception) inside
  `reap_child`, keeping the deferral at the callers; a case that raises a non-SIGINT exception mid-wait.

Round 3 is the Claude half (alternation). The decision-log bet (no BLOCKER, no HIGH) held.
