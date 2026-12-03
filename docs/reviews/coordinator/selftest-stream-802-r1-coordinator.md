# Round 1 — `selftest-stream-802` — coordinator — a timer cannot name a suite that is killed before the timer fires

```yaml
round: 1
fixes_nontrivial: true
subject: selftest-stream-802
halves:
  codex: ran
  claude: ran
findings:
  - {id: XH1, severity: High, aim: deliverable, fix_induced: false, component: run_suites, disposition: fixed}
  - {id: XM1, severity: Medium, aim: deliverable, fix_induced: false, component: run_suites, disposition: fixed}
  - {id: CM1, severity: Medium, aim: deliverable, fix_induced: false, component: run_suites, disposition: fixed}
  - {id: XL1, severity: Low, aim: deliverable, fix_induced: false, component: self-test, disposition: fixed}
  - {id: CL1, severity: Low, aim: deliverable, fix_induced: false, component: self-test, disposition: fixed}
  - {id: CL2, severity: Low, aim: deliverable, fix_induced: false, component: kill_group, disposition: fixed}
```

Both halves agree on what held. The 3 new cases fail on master's collector (64/67). Output goes to stderr and is flushed.
`report()` and the exit code are unchanged. Nothing in `scripts/` or `.github/` parses these lines.

- **XH1** (Codex, High): the 120 s slow notice cannot name a hung suite that starts within the last 120 s before the cap.
  The row's FAILS-IF still holds for such a suite. **Fix direction:** on SIGTERM/SIGINT (a step timeout or cancel), print
  every suite still running, flushed, and then exit non-zero. Keep the 120 s notice. State the remaining bound in row 802:
  a SIGKILL with no earlier signal leaves only the lines already printed.
- **XM1** (Codex, Medium): the timer is cancelled but not joined, so a callback already running can write after the report.
  Fix: join it, or check a done flag under the stream lock.
- **CM1** (Claude, Medium): no case pins that the notice is timed from the suite's START. A variant that times from submit
  passes 67/67. Fix: a case with jobs=1 and two suites, the first blocking past `slow`; assert the second is never named
  while it waits. Add a mutation that moves the timer start out of `timed`.
- **XL1 / CL1** (Low): the hang case (0.5 s kill, 15 s wait) and the not-cancelled mutation (which needs the timer to fire
  inside 0.6 s) depend on timing. Make them event-driven, or widen the margins and say what remains.
- **CL2** (Low, pre-existing, confirmed by both halves on macOS): `kill_group`'s SIGKILL on a zombie-only group raises
  EPERM, so a timeout reads "crashed (PermissionError)". The fix is small and sits in the function this branch changes, so
  it is folded here: catch PermissionError on the SIGKILL leg, and reap.

Premise note (Claude): this branch's ci.yml has no 15-min step cap, because that cap arrives with PR #689. The fix must not
depend on which PR lands first.
