# Explain wave 4 joined: round 7 ruling (coordinator)

```yaml
round: 7
fixes_nontrivial: false
subject: explain-w4-joined
halves:
  codex: ran
  claude: alternation
findings: []
```

REVIEW GAP: claude — alternation

Codex on a2b312573, the repair of the first CI run of PR #832: CONVERGED, no finding.

**What it did not run, run here:** fourteen suites inside the mutation harness's own copy of the tree, started by the harness's own functions. All are green, check-shipping-sets.py (237/237), check-explain-waves.py (500/500), goal-tree.py (1210/1210) and check-plan-code.py (788/788) among them. Four needed more than the 120 s a control may take, on a Mac under load; in CI they have run inside it.

**Its answer to question E, "a loosening", read by the coordinator: not one.** The predicate `unstageable_cites` accepts one path more, .claude/commands/goal-tree.md, because the harness now copies that file. The predicate says which paths the harness can copy, and the identity case fails when the two lists differ.
