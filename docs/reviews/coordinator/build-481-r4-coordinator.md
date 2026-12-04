# Round 4 — `build-481` — coordinator — ✅ CONVERGED (Codex half); 2 Lows filed into backlog #808

```yaml
round: 4
fixes_nontrivial: false
subject: build-481
halves:
  codex: ran
  claude: skipped
findings:
  - {id: L1, severity: Low, aim: deliverable, fix_induced: true, component: routing, disposition: filed}
  - {id: L2, severity: Low, aim: deliverable, fix_induced: true, component: routing, disposition: filed}
```

REVIEW GAP: claude — alternation (round 4 is the Codex half).

Subject: the round-3 fold `192b925c..90a333d3`. Codex (`docs/reviews/codex/build-481-r4-codex.md`): CONVERGED, no
Blocking. The four adopters' real dispatch sources pass the opt-in check and the new case reads those files directly;
the `os._exit` alias routes full and agrees with the full harness (SURVIVED/SURVIVED); all eight new mutations and the
re-anchored round-1 one reached their named failing cases. It confirms round 1's L2 never refused `q = os._exit`.

- **L1:** the module-alias allowance accepts `ss._collect(...)` calls, not only constant reads — filed (#808).
- **L2:** the docstring's "never judged stopped" overstates: `st.__dict__.values()` gave KILLED/SURVIVED, inside the
  same introspection limit as `vars(st)` — filed (#808).

Both are fix-induced in `routing`, as was round 3's M1 — **thrashing check:** rounds 3 and 4 both carry fix-induced
`routing` findings; see the decision below.

**Decision:** `check-review-decision` reports ARCHITECTURE_REVIEW (thrashing: `routing`, r3 and r4). Phase 6 runs on
the routing component (D7: `stop_routing`, `_alias_problem`, the routed-name sets) before the PR is opened; its
question is whether the name-spelling routing rule can be replaced by one that does not grow a new alias class per round.
