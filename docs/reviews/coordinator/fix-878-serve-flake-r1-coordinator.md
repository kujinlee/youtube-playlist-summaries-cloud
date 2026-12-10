# Round 1 — `fix-878-serve-flake` — coordinator — both halves; no BLOCKER, an older timing case now fails on a shorter pause

```yaml
round: 1
fixes_nontrivial: true
subject: fix-878-serve-flake
halves:
  claude: ran
  codex: ran
findings:
  - {id: CL1-M1, severity: Medium, aim: deliverable, fix_induced: false, component: patience-case, disposition: fixed}
  - {id: CL1-L1, severity: Low, aim: deliverable, fix_induced: false, component: suite-port, disposition: fixed}
  - {id: CL1-L2, severity: Low, aim: deliverable, fix_induced: false, component: suite-port, disposition: fixed}
  - {id: X1-L1, severity: Low, aim: deliverable, fix_induced: false, component: suite-port, disposition: fixed}
  - {id: X1-L2, severity: Low, aim: deliverable, fix_induced: false, component: suite-port, disposition: fixed}
```

**Q0:** a local change to the page server (backlog #914: a paused machine no longer makes `start` call our own server foreign)
and to its self-test's ports (backlog #878). Instrument: the self-test, its mutations, and frozen processes.

**Subject:** `69ed6691`. Reviews: `docs/reviews/claude/fix-878-serve-flake-r1-claude.md` (NOT CONVERGED) and
`docs/reviews/codex/fix-878-serve-flake-r1-codex.md` (CONVERGED).

**`disposition: fixed` records what the fold is briefed to do; it is true once that fold lands.**

- **CL1-M1.** The backlog #861 patience case measures clock time. The product fix lets overruns add up across tries, so a
  0.75 s pause now turns that case red, where the base stayed green. A branch against flakes must not add one.
- **CL1-L2 and X1-L2** are one defect: running out of file descriptors is reported as "no free port". X1-L2 adds that the
  held sockets pile up for the whole run.
- **X1-L1.** A forked server inherits the suite's reservations and keeps them if it outlives the suite.
- **CL1-L1.** The port-range case goes red on a machine whose ephemeral range covers 20000-29999. The reviewer computed this
  and did not run it.

**Loosening answers.** The Codex half answered "finding" to three flagged lines: after a pause, an answer past the original
deadline is accepted. That is the change backlog #914 asks for. The Claude half ran silent, dripping,
late-closing and forging listeners, and all were refused; the Codex half saw no foreign listener accepted.

**Not covered by either half:** Linux (Docker did not answer). CI is the first Linux run.

**Next:** round 2, one half (Codex), on the fold.
