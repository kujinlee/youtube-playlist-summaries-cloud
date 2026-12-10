# Round 1 — `fix-802-hung-suite-name` — coordinator — both halves; no BLOCKER, the heartbeat thread can outlive the run

```yaml
round: 1
fixes_nontrivial: true
subject: fix-802-hung-suite-name
halves:
  claude: ran
  codex: ran
findings:
  - {id: X1-M1, severity: Medium, aim: deliverable, fix_induced: false, component: suite-heartbeat, disposition: fixed}
  - {id: CL1-L2, severity: Low, aim: deliverable, fix_induced: false, component: suite-heartbeat, disposition: fixed}
  - {id: X1-L1, severity: Low, aim: deliverable, fix_induced: false, component: suite-heartbeat, disposition: fixed}
  - {id: CL1-L1, severity: Low, aim: deliverable, fix_induced: false, component: ci-comment, disposition: fixed}
  - {id: CL1-L3, severity: Low, aim: deliverable, fix_induced: false, component: suite-heartbeat, disposition: declined}
```

**Q0:** a local change to one CI program: while suites run, it prints which are still running (backlog #802). Instrument:
the self-test, its mutations, and runs killed by SIGTERM and SIGKILL with several suites hanging (run by the Claude half).

**Subject:** `c918de25`. Reviews: `docs/reviews/claude/fix-802-hung-suite-name-r1-claude.md` (CONVERGED) and
`docs/reviews/codex/fix-802-hung-suite-name-r1-codex.md` (NOT CONVERGED).

**`disposition: fixed` records what the fold is briefed to do; it is true once that fold lands.**

- **X1-M1 and CL1-L2** are one defect, graded differently. The heartbeat is stopped without a `finally` and is not joined, so
  a job that raises `SystemExit` leaks it and a late line can follow the report. No verdict or exit code changes.
- **X1-L1.** Two suites with one name give a `KeyError`. The command line's own names are unique.
- **CL1-L1.** The comment on the CI step says a capped run cannot name the suite. That is now false.
- **CL1-L3** (declined). If the reader of stderr has gone away, a green run that printed a heartbeat exits 120. It is a false
  red, CI sends both streams to one log so it cannot arise there, and it is stated as a bound beside the heartbeat.

**Next:** round 2, one half (Codex), on the fold.
