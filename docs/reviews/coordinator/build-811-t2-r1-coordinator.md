# Round 1 — `build-811-t2` — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: build-811-t2
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CL-M1, severity: Medium, aim: tests, fix_induced: false, component: deadline-run, disposition: fixed}
  - {id: R1-CL-M2, severity: Medium, aim: tests, fix_induced: false, component: status-lines, disposition: fixed}
  - {id: R1-CL-M3, severity: Medium, aim: tests, fix_induced: false, component: gh-read-validation, disposition: fixed}
  - {id: R1-CL-M4, severity: Medium, aim: deliverable, fix_induced: false, component: gh-read-validation, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: status-mode, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: status-mode, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: comments, disposition: fixed}
  - {id: R1-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: status-lines, disposition: fixed}
  - {id: R1-CL-L5, severity: Low, aim: process, fix_induced: false, component: sweep-growth, disposition: fixed}
  - {id: R1-CX-M1, severity: Medium, aim: tests, fix_induced: false, component: gh-runs, disposition: fixed}
  - {id: R1-CX-M2, severity: Medium, aim: tests, fix_induced: false, component: gh-prs, disposition: fixed}
```

**Subject:** Task 2 (`c247e9c4`: `deadline_run`, `gh_light`, `status_lines`, `--status`, the fixture-variation
exemption, the manifest pin, the sweep-growth row) as it stood at the branch tip. Claude reviewed at `41faf595`
(its verdict is recorded there: the recorder refused `c247e9c4`, which was not that worktree's head); Codex at
`41faf595`. Both: no BLOCKER, no High, NOT CONVERGED.

**Agreement:** both halves measured the fail-closed paths through the `--status` seam — non-zero exit, malformed
JSON, a partial row, empty stdout, rate limit, missing `gh`, timeout — and each returned exit 2 with CANNOT RUN.
A valid `[]` returns 0 and a zero count, as the plan specifies. The deadline kills the process group (measured).

**The findings are mostly one class: load-bearing lines no case pins.** Claude: the shared deadline (M1), the heavy
count's source in row 6 (M2, an ambient pass — the fixture also puts the heavy run in the light list), the row /
field-type / `createdAt` checks (M3). Codex: the recent query's runs (M1, row 5's fixture puts run 7 in both
answers), the open-PR query's `--state open` (M2). Each survived a constructed mutation at 144/144.

**R1-CL-M4 (deliverable):** deeply nested JSON from `gh` raises `RecursionError`, so `--status` exits 1, not 2.
Fix: catch it where the JSON is parsed and raise `CannotRun`. **L1:** any other unexpected exception in `--status`
exits 1; the plan's contract is exit 2 for "could not read" — fix narrowly (M4) or broadly, the fold states which.
**L2:** a usage error exits 2, the CANNOT RUN code. **L3:** an orphaned duplicate "THE PRE-STEP" comment.
**L4:** `_MARK`/`_WORD` hold a literal U+E000 where the plan wrote `""` — make it an escape or explain it.
**L5:** `scripts/sweep-growth.jsonl` is honest at `c247e9c4` but short at the tip: the Task 1 folds added mutations
with no row, and `check-sweep-growth.py` is rc 1 (104 s over at `41faf595`). Append a row covering them.

**Deviations, recorded:** the Claude reviewer ran one `git fetch` despite the no-network rule (remote-tracking
refs only). The brief's mutation command named `--only ci-capacity.py`; the harness needs
`scripts/ci-capacity.py`. Codex's sweep was NOT RUN (`node_modules` absent in its worktree); Claude's ran with
the corrected path (28/28).

**Disposition:** all folded by one fresh agent on top of the Task 1 round-2 fold `bc3ac344`. Before round 2, the
subject's decision-log row is appended. Round 2 = ONE half (alternation).
