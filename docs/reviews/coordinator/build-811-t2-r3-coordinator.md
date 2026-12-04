# Round 3 — `build-811-t2` — coordinator

```yaml
round: 3
fixes_nontrivial: false
subject: build-811-t2
halves:
  claude: ran
  codex: gap
findings:
  - {id: R3-CL-L1, severity: Low, aim: tests, fix_induced: true, component: status-mode, disposition: fixed}
  - {id: R3-CL-L2, severity: Low, aim: tests, fix_induced: true, component: status-mode, disposition: fixed}
```

REVIEW GAP: codex — alternation (round 2 was Codex's; round 3 is Claude's).

**Subject:** the round-2 fold `68a59bbe`, where a crash in `--status` is CANNOT RUN and exits 2. The code is correct.
A valid answer gives rc 0 and a crash gives rc 2 with the NOT RUN line. KeyboardInterrupt and SystemExit still
escape, and a usage error gives 1. Self-test 158/158. Mutation slice 41/41 killed, including the re-pointed
"--status returns 0 on CannotRun". VERDICT: NOT CONVERGED, 2 Low, no BLOCKER, no High.

**Both findings are test gaps the fold opened. Neither is a behaviour defect.**
- **R3-CL-L1:** deleting the `except CannotRun` branch survives, because the new catch-all also returns 2. Fix: the HTTP-502 case asserts its line does not say "crashed"; add a mutation that deletes the branch.
- **R3-CL-L2:** widening to `except BaseException` survives. Fix: add a case where an injected KeyboardInterrupt escapes; add a mutation that widens the catch.

Three cosmetic mutants also survive: the exception text, the 200-character cut and the whitespace collapse. They
are observations and are not folded.

**Bet (decision log):** no finding caused by the crash-boundary fix. **LOST**, on two Low test gaps.
**Not THRASHING:** round 2's only finding was not fix-induced, so this is the first round with a fix-induced
finding in `status-mode`, not the second consecutive one.

**Disposition:** a fresh agent folds both, tests only, no behaviour change. Round 4 is past the cap: unless a finding
is a BLOCKER, it is FILED (review-method §0 Q4c).
