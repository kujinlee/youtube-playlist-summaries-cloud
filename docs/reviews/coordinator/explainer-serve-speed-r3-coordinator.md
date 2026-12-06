# Round 3 — `explainer-serve-speed` — coordinator

```yaml
round: 3
fixes_nontrivial: false
subject: explainer-serve-speed
halves:
  claude: ran
  codex: skipped
findings:
  - {id: R3-CL-L1, severity: LOW, aim: deliverable, fix_induced: false, component: shard-merge, disposition: accept}
  - {id: R3-CL-L2, severity: LOW, aim: deliverable, fix_induced: false, component: shard-merge, disposition: accept}
```

REVIEW GAP: codex — alternation (round topology: rounds 2+ run one half; Codex ran round 2).

CONVERGED. No way found to get rc 0 while a registered case did not run exactly once or failed; the 4 new
mutations each turned only their named case red; pin 224; price 83 s and growth 998 s consistent.

- **R3-CL-L1** — accepted: the union check cannot fire while the per-shard check works, but it is a live
  backstop (with the per-shard check disabled, the round-2 swap is still rc 2 through it). Kept as is.
- **R3-CL-L2** — accepted: the parent takes the suite's `total` and names from the shards' reports, so shards
  that all agreed on a smaller suite would pass. No live instance: the only conditionally registered cases (the
  partition cases) run in the parent, and none of the 307 registrations sits under an `if`. The structural fix
  (the parent counts the registry itself) belongs to the shared parts module, backlog #823.
