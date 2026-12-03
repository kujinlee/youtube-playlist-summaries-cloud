# Round 2 — `fail-printers-798` — coordinator — CONVERGED; three Lows folded into backlog prose

REVIEW GAP: codex — alternation (round 1 ran both halves; round 2 runs Claude only).

```yaml
round: 2
fixes_nontrivial: false
subject: fail-printers-798
halves:
  codex: gap
  claude: ran
findings:
  - {id: CL1, severity: Low, aim: instrument, fix_induced: true, component: runner_attributes_raise, disposition: filed}
  - {id: CL2, severity: Low, aim: deliverable, fix_induced: false, component: backlog-row-798, disposition: fixed}
  - {id: CL3, severity: Low, aim: deliverable, fix_induced: false, component: backlog-row-803, disposition: fixed}
  - {id: CL4, severity: Low, aim: instrument, fix_induced: false, component: runner_attributes_raise, disposition: filed}
```

Claude reviewed `02b06afc` (the r1 fold `4bd52197` plus its landing). Review: `docs/reviews/claude/fail-printers-798-r2-claude.md`.
**Held:** in all 22 suites, the unmutated self-test is rc 0, and with the old f-string restored at the runner it is rc 1
with only that suite's backlog #798 case red (names read by the real `parse_fail_names`). A property run of 20,010 messages
through `fixture_git.raised` and the real parser gave 0 misattributions for lines printed with `!r`, as every runner prints
them. `runner_attributes_raise` returns False for a runner that prints nothing, swallows the raise or lets it out, so no
case passes for an ambient reason. A fresh search of the class found no runner outside the 22 except
`explainer-serve.py:7483`, which row 798 already names. All gates green.

- **CL1** (Low): `fixture_git.runner_attributes_raise` copies `parse_fail_names`' split rule by hand and no case compares
  them, so a later change to the rule leaves the 22 probes checking the old one. Filed into backlog #803, the row that will
  change the rule.
- **CL2** (Low): row 798's site line numbers have moved. The row now anchors each site to its suite's backlog #798 mutation.
- **CL3** (Low): row 803 named only helper returns; it now also names exception text put into `got` inline in `except`
  handlers, and its FAILS IF covers both.

- **CL4** (Low, from the reviewer's addendum, after the review file was committed): seven extra printers (`mkt_isolate`
  `fs_case`, `mkt_stage` `fs_case` and `live`, `check-explain-wave1` `_why`, `check-memory-link`, two in `recall-llm`) are
  fixed but no probe drives them; undoing four of them one at a time left each suite green. Recorded in row 798 as "fixed,
  no case proves it", and left to backlog #803's structural fix.

No code changed in this round, so there is no round 3. The bet row is closed: outcome stopped, rounds_at_termination 2.
