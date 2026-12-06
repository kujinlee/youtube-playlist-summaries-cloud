# Round 3 — `build-811-t7` — coordinator

```yaml
round: 3
fixes_nontrivial: true
subject: build-811-t7
halves:
  claude: ran
  codex: skipped
findings:
  - {id: R3-CL-M1, severity: MEDIUM, aim: deliverable, fix_induced: false, component: plan-release, disposition: fix}
  - {id: R3-CL-L1, severity: LOW, aim: deliverable, fix_induced: false, component: plan-release, disposition: fix}
  - {id: R3-CL-L2, severity: LOW, aim: deliverable, fix_induced: false, component: plan-release, disposition: file}
```

REVIEW GAP: codex — alternation (round topology: rounds 2+ run one half; Codex ran round 2).

NOT CONVERGED, no BLOCKER. Scoped to `18e8c0c4..c25fbaa1` (both folds). What held: a duplicated id, two distinct
ids and `a,b,a` each release once per distinct id, and land never releases twice; the REAL gate's state file is
exact after an admit, an override admit, CANNOT RUN, a refusal and two usage errors; all 13 in-scope mutations
(#106, #113, #115, #118, #120–#128) fail their named case once; pin 129; 7,834 anchors each occur once; the
`rid possibly unbound` warning at batch-ci.py:1048 is unreachable (a non-CannotRun error from the ask propagates
out of plan before that line).

**Not thrashing.** R2-CX-B1 came from round 1's fix; none of round 3's findings came from round 2's fix (the
dedupe). R3-CL-M1 is a test gap the round-1 fold left (no case asserts a successful push releases nothing), so
two consecutive fix-induced rounds in one component did not occur and Phase 6 is not armed.

- **R3-CL-M1 (MEDIUM, fix)**: a release injected after a successful `plan --push` survives 210/210. Fix: the
  successful-push case asserts no `--release` and no `--bind`; one mutation naming it; pin 130.
- **R3-CL-L1 (LOW, fix)**: plan releases only on `except CannotRun`; a KeyboardInterrupt/OSError during the push
  holds the reservation to its 600 s expiry (errs toward refusal). Fix: release in a `finally` guarded by a
  `pushed` flag, as `land` does; a case raising a non-CannotRun error from the push.
- **R3-CL-L2 (LOW, pre-existing, FILED as backlog #837)**: a failed batch push leaves the local `batch/` branch.

Also filed: backlog #838 — the explainer-serve control-run flake that reddened PR #705's shard 55.

Next: one fresh fold agent (M1, L1); round 4 with ONE half (Codex — alternation); from round 4 only BLOCKERs are
fixed.
