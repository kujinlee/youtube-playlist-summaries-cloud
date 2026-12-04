# Round 3 — `build-811-t1` — coordinator

```yaml
round: 3
fixes_nontrivial: true
subject: build-811-t1
halves:
  claude: ran
  codex: gap
findings:
  - {id: R3-CL-L1, severity: Low, aim: deliverable, fix_induced: true, component: trigger-scan, disposition: phase-6}
  - {id: R3-CL-L2, severity: Low, aim: deliverable, fix_induced: true, component: trigger-scan, disposition: phase-6}
  - {id: R3-CL-L3, severity: Low, aim: deliverable, fix_induced: true, component: trigger-scan, disposition: phase-6}
  - {id: R3-CL-L4, severity: Low, aim: tests, fix_induced: true, component: trigger-scan, disposition: phase-6}
```

REVIEW GAP: codex — alternation (round 2 was Codex's; round 3 is Claude's).

**Subject:** the round-2 fold `bc3ac344` (the trigger scan reads only the `pull_request` value via `_flow_value`;
the empty-`what` case). VERDICT: NOT CONVERGED, no BLOCKER, no High. Self-test 148/148, mutation slice 31/31
killed, pin 31 = manifest 31.

**All four are caused by the round-2 fix, all in trigger-scan.** `_flow_value` ends the value at a depth-0 comma
or closing bracket and skips quoted strings, which is a partial YAML flow parser:
- **L1, L2:** two valid-YAML inputs whose `types` filter round 1's version reported and `_flow_value` misses — an
  escaped quote inside a double-quoted string (`"a\"}}, x"`), and an apostrophe inside a plain scalar
  (`[x'y, [z'], q]`). The reviewer confirmed both filters with an independent YAML parser.
- **L3:** mismatched brackets give a silent `[]` (no filter) rather than a stated safe answer.
- **L4:** two mutations of new lines survive 148/148 (a quote that never closes; single quotes not treated as quotes).

**THRASHING — Phase 6 is ARMED.** Round 2 carried a trigger-scan finding caused by round 1's fix (R2-CX-M1: the
scan read a sibling trigger's filter); round 3 carries four caused by round 2's fix. Two consecutive rounds, one
component. Each fix was right about its input and each widened the parser. The question for the review is
*can a redesign remove it?* — the scan's job (plan Task 1 rows 11–12) is a DRIFT detector, so a missed filter is
the unsafe direction and an extra report the safe one; the reviewer proposes inverting the direction (anything
the scan does not model is reported). Round cap: this is round 3; from round 4 findings are filed unless a
BLOCKER.

**Disposition:** Phase 6 architecture review of `trigger-scan` → `docs/reviews/architecture-review-2026-12-04-build-811-trigger-scan.md`;
its verdict decides the fold. The four findings are not folded piecemeal.
