# Round 3 — `plan-481` — coordinator — no Blocking; the adopted entry shape fails check-main-drivable; r4 owed (under the cap)

```yaml
round: 3
fixes_nontrivial: true
subject: plan-481
halves:
  codex: skipped
  claude: ran
findings:
  - {id: F-A, severity: High, aim: deliverable, fix_induced: false, component: adoption, disposition: fixed}
  - {id: F-B, severity: Medium, aim: deliverable, fix_induced: false, component: adoption, disposition: fixed}
  - {id: F-C, severity: High, aim: deliverable, fix_induced: true, component: stop_probe, disposition: fixed}
  - {id: F-D, severity: Low, aim: deliverable, fix_induced: false, component: routing, disposition: fixed}
  - {id: F-E, severity: Low, aim: deliverable, fix_induced: false, component: adoption, disposition: fixed}
  - {id: F-F, severity: Low, aim: deliverable, fix_induced: false, component: adoption, disposition: fixed}
```

REVIEW GAP: codex — alternation (round 3 is the Claude half).

Claude reviewed `6feb5e26` (plan unchanged since `85928fdc`): `docs/reviews/claude/plan-481-r3-claude.md`
(0 Blocking, 2 High, 1 Medium, 3 Low), NOT CONVERGED. The round-2 bet (no Blocking in the threat model, the exit
hook, the nonce token or the D7 routing) HELD.

**F-A / F-B (measured on a scratch copy):** the adopted entry `suite_stop.run(_self_test_body, …)` fails
`check-main-drivable` (rc 1) because the body is passed, never called, and `check-fixture-git-isolation` passes it while
no longer protecting the body. `lambda st: _self_test_body(st)` passed both on the same copy. **F-C:**
`PLAN_CODE_STOP_*` are not passed into `fixture_git.isolated()`; the module must read and pop them at import.
F-C is fix-induced (the nonce variable was round 2's) in `stop_probe`, not in `kill_rule`, which is the component the
round-2 document watched, so no thrashing: Phase 6 does not arm.

**Round 4 is owed:** round 3's fixes are non-trivial (check-review-decision: ROUND_OWED). Round 4 is Codex only and
runs under the round cap: a Blocking finding is fixed; anything lower is filed to the backlog.
