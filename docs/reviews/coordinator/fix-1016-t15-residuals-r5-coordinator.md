# fix-1016-t15-residuals — round 5 coordinator (past the cap: the post-review fixture-variation fix)

```yaml
round: 5
fixes_nontrivial: false
subject: fix-1016-t15-residuals
halves:
  codex: ran
  claude: alternation
findings: []
```

Reviewed head: a9c19459a8e1a4201e8eea227ec243c59e2a6198 (089e7c201, the fixture-variation fix, plus the round-5 decision-log row).
Half run: Codex, `docs/reviews/codex/fix-1016-t15-residuals-r5-codex.md` — CONVERGED, no findings.

REVIEW GAP: claude — alternation (round 4 was also Codex; this round exists only to cover a post-cap, test-only commit that CI's check-fixture-variation forced).

## What the round checked

- 089e7c201 changes only the self-test part of `scripts/check-explain-waves.py` (and its case-count docstring) and the EXEMPT list of `scripts/check-fixture-variation.py`. No production code.
- Self-test 306/306 in a `git archive` copy with a temp HOME and no `.git`; `check-fixture-variation.py` rc 0.
- The `end_claimed.root` exemption holds: `end_server` receives `ask=None`, and neither path reads `root`.
- One parameter mutation run (start_owned ignoring `label`) turned the new case red.

## Bound

Codex did not run the function mutations it was asked for on `tray_drive.marker`, `serve_and_drive.root`,
`world_served.ps` and `accept_wave2.src`; it judged them by reading the assertions. Those four are therefore
NOT VERIFIED by mutation. They are test-sensitivity questions over self-test cases, not a false green in
the acceptance run, so under the cap they would be filed, not fixed.
