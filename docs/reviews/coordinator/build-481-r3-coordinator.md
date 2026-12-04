# Round 3 — `build-481` — coordinator — ❌ NOT CONVERGED (Claude half); 2 Medium + 1 Low fold before round 4

```yaml
round: 3
fixes_nontrivial: true
subject: build-481
halves:
  codex: skipped
  claude: ran
findings:
  - {id: M1, severity: Medium, aim: deliverable, fix_induced: true, component: routing, disposition: fixed}
  - {id: M2, severity: Medium, aim: deliverable, fix_induced: false, component: routing, disposition: fixed}
  - {id: L1, severity: Low, aim: deliverable, fix_induced: false, component: routing, disposition: fixed}
```

REVIEW GAP: codex — alternation (round 3 is the Claude half).

Claude (`docs/reviews/claude/build-481-r3-claude.md`): round 1's M2 argv attack is CLOSED (routed full; stopped and full
both SURVIVED). Limit audit: 0 of 111 manifest targets opt in today; a pattern scan of 7,102 entries not routed by name
found no runtime-built exit name and no stop read.

- **M1 (fix-induced by round 1's L2 fix):** `_alias_problem` (check-plan-code.py ~:2802) refuses `a.self_test` /
  `args.self_test`, the shape argparse gives `--self-test`, and `import suite_stop as _ss_mod`, so 4 of the 6 planned
  adopters would be CANNOT RUN.
- **M2:** a case body reading the stop through the state object (`st.wants`) gives KILLED stopped vs SURVIVED full; the
  bounds at the routing code do not say so.
- **L1:** a module-level alias (`ARGS = sys.argv`) lets an edit read argv unrouted.

Round 4 (Codex, alternation) reviews the fold; from round 4 only a Blocking finding changes code.
