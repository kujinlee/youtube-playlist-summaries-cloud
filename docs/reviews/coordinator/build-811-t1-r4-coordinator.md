# Round 4 — `build-811-t1` — coordinator

```yaml
round: 4
fixes_nontrivial: false
subject: build-811-t1
halves:
  claude: gap
  codex: ran
findings:
  - {id: R4-CX-L1, severity: Low, aim: deliverable, fix_induced: true, component: trigger-scan, disposition: filed}
  - {id: R4-CX-L2, severity: Low, aim: tests, fix_induced: true, component: trigger-scan, disposition: filed}
```

REVIEW GAP: claude — alternation (round 3 was Claude's; round 4 is Codex's).

**Subject:** the Phase 6 REDESIGN fold `4ce5e15b`, the closed-line reader `_on_events`. **No MISS was found.** Codex
probed anchors and aliases, multi-line flow, quoted `on`, a `true` key, CRLF, a BOM, comments, indentation, block
sequences and tabs, and checked each filter with an independent YAML parser (Ruby's). Every input gave a filter or an
unread report. The three real workflows read clean, and an empty glob makes the self-test fail. Self-test 193/193;
mutations 54/54 killed. VERDICT: NOT CONVERGED, 2 Low, no BLOCKER.

- **R4-CX-L1:** rule 6 (an event whose value is a sequence) is applied in `pull_request_types` only, so for
  `pull_request:` followed by `- types: [opened]`, `dispatch_triggers` returns `[]` and no unread entry. This is not
  a missed pull-request filter. Fix: apply rule 6 in the shared reader.
- **R4-CX-L2:** a case-insensitive event match survives the self-test. Fix: a case that pins exact matching, and a mutation.

**Round cap:** round 4, no BLOCKER, so both are FILED, in backlog #818. **Bet (decision log):** no BLOCKER and no
miss. **WON.**

**Not a second Phase 6.** Both are fix-induced in `trigger-scan`, and round 3's were too, but this round is not
another step of the old pattern. Round 3's findings came from a parser that kept growing. These two are one rule
applied in only one of the two scans, and one case left unpinned. Neither widens the reader, and Phase 6 has just
run on this component.

**Disposition:** Task 1 is done to the round cap. The two findings are filed.
