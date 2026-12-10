# Round 1 — `explain-w2-spend-checker` — coordinator — NOT CONVERGED (four HIGH: refusals the checker skips, two unregistered guards)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w2-spend-checker
halves:
  codex: ran
  claude: ran
findings:
  - {id: X-H1, severity: High, aim: deliverable, fix_induced: false, component: run-table-parse, disposition: fixed}
  - {id: X-H2, severity: High, aim: deliverable, fix_induced: false, component: legacy-match, disposition: fixed}
  - {id: X-M3, severity: Medium, aim: deliverable, fix_induced: false, component: typed-times, disposition: fixed}
  - {id: X-M4, severity: Medium, aim: deliverable, fix_induced: false, component: transcript-span, disposition: fixed}
  - {id: CL-H1, severity: High, aim: deliverable, fix_induced: false, component: typed-times, disposition: fixed}
  - {id: CL-H2, severity: High, aim: deliverable, fix_induced: false, component: run-table-parse, disposition: fixed}
  - {id: CL-H3, severity: High, aim: deliverable, fix_induced: false, component: guard-registration, disposition: fixed}
  - {id: CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: dry-run-note, disposition: fixed}
  - {id: CL-M2, severity: Medium, aim: deliverable, fix_induced: false, component: legacy-match, disposition: fixed}
  - {id: CL-M3, severity: Medium, aim: deliverable, fix_induced: false, component: legacy-match, disposition: fixed}
  - {id: CL-M4, severity: Medium, aim: deliverable, fix_induced: false, component: dry-run-note, disposition: fixed}
  - {id: CL-M5, severity: Medium, aim: deliverable, fix_induced: false, component: unlisted-listing, disposition: fixed}
  - {id: CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: typed-times, disposition: fixed}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: dry-run-note, disposition: fixed}
  - {id: CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: unlisted-listing, disposition: fixed}
  - {id: CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: transcript-span, disposition: fixed}
  - {id: CL-L5, severity: Low, aim: deliverable, fix_induced: false, component: plan-decisions, disposition: fixed}
```

Both halves on head `c36a0a1b`. Both ran the self-test 17/17; Claude re-ran all 8 mutations on a scratch copy (each red
by its named case) and reproduced the dry run byte for byte. Codex agreed the wave-1 totals are honest.

Duplicates: X-H1 = CL-H2 (a run row with the wrong cell count is skipped, rc 0). X-H2 = CL-M3 (two legacy prefixes
resolving to one transcript both graded measured). X-M3 and CL-H1/CL-L1 are the typed-time parser (a blank silences
the other cell; an End before its Start becomes a year-long run via the year-roll branch, which no case reaches; one
bad time refused twice).

- **CL-H3** CI-red as built: `check-main-drivable.py` (D2, `main()` not driven by a suite call) and
  `check-fixture-variation.py --self-test` (`check-spend-log.py` discovered, not pinned in `EXAMINED_KEYS`).
- **X-M4** a transcript whose last timestamp precedes its first grades measured with negative minutes.
- **CL-M1** the dry-run note calls `areview-673-r4-62151` absent; it is `agent-areview-673-r4-6215cc1610905491` (a Source
  typo in the log). **CL-M4** the 127-min coordinator figure is not judged; 22 of 222 tool calls fall after wave 1's last
  End (111 min within the window). **CL-L2** the note blames truncation; the real cause is transcript seconds vs typed minutes.
- **CL-M2** prefix matching outside `--legacy-columns` has no case. **CL-M5** the unlisted listing prints 0 when there is
  no window. **CL-L3** case 14's text-message clause is untested. **CL-L4** a malformed transcript timestamp tracebacks
  with rc 1; `02-29` read in a non-leap year is refused. **CL-L5** `--no-descriptions` departs from the spec; record it
  in the plan's decisions.

Landing order (Claude's question): Task 3 (`explain-w2-pt`) is red on the shipping-sets pin by itself; this branch moves
it 400→403. They land together, Task 4 carrying the pin.

Round 2 is Codex (alternation).
