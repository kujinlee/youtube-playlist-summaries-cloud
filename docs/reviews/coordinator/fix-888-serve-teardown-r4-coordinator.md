# Round 4 — `fix-888-serve-teardown` — coordinator — CONVERGED (no findings after the Phase 6 seam redesign)

REVIEW GAP: claude — alternation (rounds 2+ run one half; round 3 ran Claude).

```yaml
round: 4
fixes_nontrivial: false
subject: fix-888-serve-teardown
halves:
  codex: ran
  claude: "GAP: alternation"
findings: []
```

Subject: the Phase 6 redesign, `git diff 9cb0500c..51eca1f7` — the design review
(`docs/reviews/architecture-review-2026-12-09-fix-888-sigint-seam.md`, `b3b765f4`) and its implementation (`51eca1f7`):
`reap_child` takes `kill`/`waitpid`/`sleep` as keyword parameters defaulting to the real calls; X-L2, #863 r3 and a new
2 s-sum case drive a model child with its own pid; the deferral probes wait on the observed deferral instead of a fixed
sleep; X-H2 asserts `returncode == -SIGKILL` instead of a wall-clock ceiling; P6-1 drops `took < 10`. The out-of-component
cases of the same shape are filed as backlog #906 (filed on its branch as #900; renumbered at the land-1209 merge, where master had taken #900). r3's CL-L1 and CL-L2 (filed to the Phase 6 review) are removed by it.

**Codex** (gpt-6.1-terra) on head `51eca1f7`: no findings, no BLOCKER. The full self-test ran 508/508 (verified in the
rollout: the sharded run printed `508/508 passed`); scratch-copy mutations of the reap, wrong-pid, wait-bound, grace and
deferral paths each went red. All 40 flagged loosening lines answered "not a loosening".

⚠ The fold's brief-violating one-off mutation `kill(pid + 1, SIGTERM)` reached real-process cases on a scratch copy and may
have signalled a process the suite did not start (recorded by the fold, `51eca1f7`'s report). The owner's server on 7391
answered 200 afterwards; no other effect is known.
