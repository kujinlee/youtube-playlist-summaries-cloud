# Round 1 — `fix-861-serve-flake` — coordinator — NOT CONVERGED (both halves); fold all four findings

```yaml
round: 1
fixes_nontrivial: true
subject: fix-861-serve-flake
halves:
  codex: ran
  claude: ran
findings:
  - {id: R1-1, severity: Medium, aim: deliverable, fix_induced: false, component: listener-verdict, disposition: fix}
  - {id: R1-2, severity: Low, aim: deliverable, fix_induced: false, component: selftest-waits, disposition: fix}
  - {id: R1-3, severity: Low, aim: tests, fix_induced: false, component: child-exited, disposition: fix}
  - {id: R1-4, severity: Low, aim: deliverable, fix_induced: false, component: sweep-cost, disposition: fix}
```

Both halves reviewed `6ec1d0ec`; both ran the self-test (473/473).

**R1-1 (both halves, Medium — the same finding, reproduced independently).** `listener_verdict` makes ONE `/__whoami`
probe with a 1.5 s timeout, and the Z1 case's second start (rc2) and `--status` (rc3) depend on it. Codex paused a
running server with `SIGSTOP` for 3 s, Claude for 1.8 s: in both, the second start returned rc 3 "NOT this server"
instead of rc 0 "already serving". So the enlarged start/stop ceilings do not close the flake the row names; a stall of
about the size the fix assumes CI produces still flips it. The builder had listed this as remaining risk. **Fix:** retry
the probe within a bounded total (a quick answer stays quick), with a case that stalls a real server past one probe's
timeout and asserts "already serving", and a mutation that restores the single probe.

**R1-2 (Claude, Low).** One fixed-count stop wait of the same shape remains, a 3 s `range(60)` poll in
`_replay_to_a_later_server`. **Fix:** move it onto `_wait_until`.

**R1-3 (Claude, Low).** No case covers `child_exited`'s ECHILD branch; changing it to return False still passes
473/473. **Fix:** a case that drives the ECHILD path, and a mutation it kills.

**R1-4 (Claude, Low).** The new mutant runs the suite in 83.5 s against 39.8 s (two 15 s ceilings reached under the
mutant), and the sweep-growth row does not show that cost. **Fix:** re-measure and correct the row, or shorten the
ceiling the mutant reaches if that keeps the case honest.

Next: one fresh fold agent for all four; round 2 is ONE half (alternation).
