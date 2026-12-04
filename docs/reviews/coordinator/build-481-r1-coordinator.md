# Round 1 — `build-481` — coordinator — ❌ NOT CONVERGED (both halves); all findings fold into round 2

```yaml
round: 1
fixes_nontrivial: true
subject: build-481
halves:
  codex: ran
  claude: ran
findings:
  - {id: H1, severity: High, aim: deliverable, fix_induced: false, component: routing, disposition: fixed}
  - {id: H2, severity: High, aim: deliverable, fix_induced: false, component: ci-wiring, disposition: fixed}
  - {id: H3, severity: High, aim: deliverable, fix_induced: false, component: ci-wiring, disposition: fixed}
  - {id: M1, severity: Medium, aim: deliverable, fix_induced: false, component: routing, disposition: fixed}
  - {id: M2, severity: Medium, aim: deliverable, fix_induced: false, component: routing, disposition: fixed}
  - {id: XM1, severity: Medium, aim: deliverable, fix_induced: false, component: kill_rule, disposition: fixed}
  - {id: L1, severity: Low, aim: deliverable, fix_induced: false, component: kill_rule, disposition: fixed}
  - {id: L2, severity: Low, aim: deliverable, fix_induced: false, component: routing, disposition: fixed}
  - {id: L3, severity: Low, aim: deliverable, fix_induced: false, component: kill_rule, disposition: fixed}
```

Claude: `docs/reviews/claude/build-481-r1-claude.md` (NOT CONVERGED; 0 Blocking, 3 High, 2 Medium, 3 Low; every
manifest row applied by hand died on its named case). Codex: `docs/reviews/codex/build-481-r1-codex.md` (NOT
CONVERGED; one Medium, XM1: case 15's clean fixture already holds the duplicate, so no mutant INTRODUCES it; Codex
marked its own review incomplete — the soundness mutants and per-row runs are covered by the Claude half).

- **H1:** `STOP_NAMES` misses the `os.exec*` family and a bare `kill`; a toy guard gave KILLED stopped vs SURVIVED full.
  High, not Blocking, only because no guard opts in yet.
- **H2/H3:** CI is red at `ee62faef`: `check-selftest-counts` does not list `suite_stop.py`; `check-inventory` has no row
  for the new `suite-stop` component.
- **M1:** routing by place reads the first occurrence in the clean source, not where a later edit of a multi-edit entry
  applies. **M2:** a mutant reading `sys.argv` gives a false KILLED; the docstring's claim that F5 covers it is wrong.
- **L1–L3:** case 15 no longer tests what the plan names; `exit_path_lines` misses aliased calls; F3 fires only when
  nothing records after the swallow.

Dispositions say `fixed` for the fold that round 2 reviews; a finding the fold cannot fix is re-marked there.
