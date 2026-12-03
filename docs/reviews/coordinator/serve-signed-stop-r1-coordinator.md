# Round 1 — `serve-signed-stop` — coordinator — ⟳ NOT CONVERGED (both halves); ACCRETE

```yaml
round: 1
fixes_nontrivial: true
subject: serve-signed-stop
halves:
  codex: ran
  claude: ran
findings:
  - {id: XH1, severity: High, aim: deliverable, fix_induced: false, component: selftest-cleanup, disposition: fixed}
  - {id: XH2, severity: High, aim: deliverable, fix_induced: false, component: selftest-duration, disposition: rejected}
  - {id: XM1, severity: Medium, aim: deliverable, fix_induced: false, component: stop-handshake, disposition: fixed}
  - {id: XM2, severity: Medium, aim: deliverable, fix_induced: false, component: record-removal, disposition: fixed}
  - {id: CM1, severity: Medium, aim: deliverable, fix_induced: false, component: selftest-cleanup, disposition: fixed}
  - {id: CL1, severity: Low, aim: deliverable, fix_induced: false, component: prose, disposition: fixed}
  - {id: CL2, severity: Low, aim: deliverable, fix_induced: false, component: prose, disposition: fixed}
  - {id: CL3, severity: Low, aim: deliverable, fix_induced: false, component: stop-handshake, disposition: fixed}
```

Codex: `docs/reviews/codex/serve-signed-stop-r1-codex.md`. Claude: `docs/reviews/claude/serve-signed-stop-r1-claude.md`.

**The halves agree on the main defect.** XH1 and CM1 are the same defect. The self-test's record-write-failure cleanup
saves a pid, runs `--stop`, then SIGKILLs that pid if it is still alive. Once the stop has worked, that pid can belong to
a different process. The cleanup must not signal a pid it cannot prove is ours.

**XH2 is rejected as a finding against this branch, and the reason is measured.** The Claude half timed both suites
under load average ~4.2. Master took 128 s for 416 cases; HEAD took 139 s for 427. Master already exceeds
`SUITE_TIMEOUT = 120` (`scripts/check-plan-code.py:114`) on this machine under load, so the branch adds about 11 s but
did not create the excess. CI prices the suite at 85 s per mutation. The shrinking headroom goes on backlog row 748 as a
note. This branch does not change the timeout.

**XM1 and CL3 are the same handshake.** The nonce is spent and the ack written before shutdown begins. An accepted stop
can therefore leave the server running, and a lost ack reads as "not ours". **XM2:** errors in removing the record are
suppressed (`:1703`, `:3163`), so an acknowledged shutdown can leave its record behind.

**Route: ACCRETE.** Each finding has a local fix, and none was caused by an earlier fold.
