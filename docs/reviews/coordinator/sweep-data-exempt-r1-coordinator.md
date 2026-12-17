# Round 1 — `sweep-data-exempt` (backlog #978) — coordinator — NOT CONVERGED (both halves); ACCRETE

```yaml
round: 1
fixes_nontrivial: true
subject: sweep-data-exempt
halves:
  codex: ran
  claude: ran
findings:
  - {id: CM1, severity: Medium, aim: deliverable, fix_induced: false, component: stale-fallback, disposition: fixed}
  - {id: XM1, severity: Medium, aim: deliverable, fix_induced: false, component: holder-pin, disposition: filed}
  - {id: CL1, severity: Low, aim: deliverable, fix_induced: false, component: holder-pin, disposition: filed}
  - {id: XL1, severity: Low, aim: deliverable, fix_induced: false, component: log, disposition: fixed}
  - {id: XL2, severity: Low, aim: deliverable, fix_induced: false, component: log, disposition: fixed}
  - {id: CL2, severity: Low, aim: deliverable, fix_induced: false, component: prose, disposition: fixed}
  - {id: CL3, severity: Low, aim: deliverable, fix_induced: false, component: prose, disposition: fixed}
```

Both halves on `a1b455af7`. Claude: `docs/reviews/claude/sweep-data-exempt-r1-claude.md` (1 Medium, 4 Low). Codex:
`docs/reviews/codex/sweep-data-exempt-r1-codex.md` (1 Medium, 2 Low). CL4 (Claude) is XL2 (Codex): one row.

**Held (both halves measured):** the same 5 targets open the live `docs/backlog.md`; 4 change result when it is
swapped for a dummy; self-test 675/675; every anchor resolves.

## Dispositions

- **CM1 — fixed.** A STALE declaration under a sample key sampled 20% that could omit all 5 declared readers (0 of 5
  with one key), against the code's own "more, never fewer" promise; the "fails safe" case passed only because it ran
  unkeyed. Fix: when the declaration is stale, the declared readers are UNIONED into whatever the ordinary rules
  select; a keyed case asserts it.
- **XM1 + CL1 — filed, not fixed here.** The holder pin (19 targets that QUOTE the file name) cannot see a target
  that already quotes it START opening it. The bound: such a reader's mutants still run in the nightly FULL sweep, so
  a mutant escaping its case is caught within a night; what is lost is PR-time selection of that reader for
  backlog-only PRs, until a re-measure. The real fix is a committed re-measure (the file-open audit the builder ran by
  hand) run on the nightly schedule, failing when the measured readers differ from `DATA_PATHS` — a CI-workflow
  change sized beyond this PR. Filed as a backlog row; the bound is written beside `DATA_PATHS`.
- **XL1 — fixed.** A `stale:` line is kept on every return path, including the full ones.
- **XL2 — fixed.** A sampled run names every path that caused sampling, with its reason.
- **CL2 — fixed.** `scripts/batch-ci.py`'s docstring: a backlog edit reaches the declared readers, not 64 targets.
- **CL3 — fixed.** The rule-3 comment no longer says the other rules force FULL.

## Also filed (found by the coordinator, not a review)

A PR adding one dated explainer page selects 74 of 118 manifests, because many targets name `docs/explainers/`.
Same class as backlog #978 in a different directory. Filed as a backlog row.
