# Round 1 — `explain-w2-seam` — coordinator — both halves NOT CONVERGED: process ownership read from a log the subject can write, and driver fields still unvalidated

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w2-seam
halves:
  claude: ran
  codex: ran
findings:
  - {id: X1-H1, severity: High, aim: deliverable, fix_induced: false, component: acceptance-kill, disposition: fixed}
  - {id: X1-M1, severity: Medium, aim: deliverable, fix_induced: false, component: acceptance-driver-records, disposition: fixed}
  - {id: X1-M2, severity: Medium, aim: deliverable, fix_induced: false, component: acceptance-contract-read, disposition: fixed}
  - {id: CL1-M1, severity: Medium, aim: deliverable, fix_induced: false, component: acceptance-driver-records, disposition: fixed}
  - {id: CL1-M2, severity: Medium, aim: deliverable, fix_induced: false, component: acceptance-driver-records, disposition: fixed}
  - {id: CL1-M3, severity: Medium, aim: deliverable, fix_induced: false, component: acceptance-kill, disposition: fixed}
  - {id: CL1-M4, severity: Medium, aim: deliverable, fix_induced: false, component: acceptance-driver-records, disposition: fixed}
  - {id: CL1-L1, severity: Low, aim: deliverable, fix_induced: false, component: acceptance-preflight, disposition: fixed}
  - {id: CL1-L2, severity: Low, aim: deliverable, fix_induced: false, component: acceptance-contract-read, disposition: fixed}
  - {id: CL1-L3, severity: Low, aim: deliverable, fix_induced: false, component: acceptance-preflight, disposition: fixed}
  - {id: CL1-L4, severity: Low, aim: deliverable, fix_induced: false, component: acceptance-kill, disposition: fixed}
```

**Subject:** `d7562908`, the Task 2 build for backlog #789. Two reviews:
- `docs/reviews/codex/explain-w2-seam-r1-codex.md`
- `docs/reviews/claude/explain-w2-seam-r1-claude.md`

Both found real defects. Both halves agree on the core:
- the 9 plan cases pass;
- all 11 new mutations die by their named case.

**Where the two halves agree** (one fix each):
- **X1-H1 = CL1-M3, and CL1-L4 is the other side of it.** `_started_here` trusts the world's audit log to say which pid a run owns, but the code under test can write to that log. Codex had an unrelated `sleep` killed. The reverse fails too: a server that writes no audit event is left running.
  - **This is a mechanism defect, so the fix is a redesign, not a patch.** Ownership must come from something the harness creates and the subject cannot forge.
  - **The direction:** start the driver in its own process group or session, which the harness creates. Signal only pids whose process group is that group, or the group itself, at teardown. Clean up even when the driver fails before it reports a pid.
  - **The fold measures this before relying on it** (macOS `os.getpgid` / `killpg`). It also states the bound: a subject that calls `setsid` leaves the group.
- **X1-M1 = CL1-M1, with CL1-M2 and CL1-M4 in the same component.** Every field the acceptance code consumes from a driver record must be validated before use:
  - `tail` must be a string;
  - `rc` must be an int and not a bool, compared with `is 0` semantics;
  - `pages` must be relative, inside the page root, after `resolve()`;
  - a JSON nesting that raises `RecursionError` must be caught, both in the driver records and in the audit log.

  A malformed record is NOT MET, never a traceback.
- **X1-M2 = CL1-L2.** The contract is read twice, with two different decoders. Read it ONCE, strictly as UTF-8, independent of the locale. Pass that one text value to the edge extraction, and expose a text-taking entry point if `exec_edges` only takes a path.

**Claude-only:**
- **CL1-L1.** Bound the port before the world directory is built, so a corrected re-run is not refused as "not an empty directory". Restore the guard that the deleted case used to provide.
- **CL1-L3.** The stand-in module check must verify that each name is the right KIND (an exception class, or a callable), not just that it exists.

Every fix gets a case that is red before and green after, and every new rule gets a mutation that names its killing case. Round 2 alternates: Claude's half.
