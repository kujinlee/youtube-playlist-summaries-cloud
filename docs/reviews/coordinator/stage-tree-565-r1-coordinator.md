# Round 1 — `stage-tree-565` — coordinator — ⟳ NOT CONVERGED (both halves); every finding fixed or narrowed in prose

```yaml
round: 1
fixes_nontrivial: true
subject: stage-tree-565
halves:
  codex: ran
  claude: ran
findings:
  - {id: XM1, severity: Medium, aim: deliverable, fix_induced: false, component: self-test-cases, disposition: fixed}
  - {id: XM2, severity: Medium, aim: deliverable, fix_induced: false, component: self-test-cases, disposition: fixed}
  - {id: CM1, severity: Medium, aim: deliverable, fix_induced: false, component: self-test-cases, disposition: fixed}
  - {id: XL1, severity: Low, aim: deliverable, fix_induced: false, component: self-test-cases, disposition: fixed}
  - {id: XL2, severity: Low, aim: deliverable, fix_induced: false, component: prose, disposition: fixed}
  - {id: CL1, severity: Low, aim: deliverable, fix_induced: false, component: prose, disposition: fixed}
  - {id: CL2, severity: Low, aim: deliverable, fix_induced: false, component: self-test-cases, disposition: fixed}
  - {id: CL3, severity: Low, aim: deliverable, fix_induced: false, component: prose, disposition: fixed}
```

Both halves reviewed `c555bf05`. **Held, by both:** `stage_tree` copies `docs/` with one `copytree` whose only per-name
rule is the `__pycache__` ignore, so a sample of `docs/reviews` stages the same way the whole tree does for every rule
the case asserts; the cost fell (Claude half measured the falsifier: master 3.80 s, the suite's 2nd largest case; head
0.92 s, not in the top 3).

**Fixed in `a9a4d6f3` (fold agent, on the coordinator's decisions):**
- **XM1 (Codex):** `unstageable_files` claimed more than it checks. The claim is narrowed to what is checked (a regular
  file once links are followed, opens, first byte reads) and the docstring names the residue: late read errors, a file
  too large to copy, metadata copy failure, destination-side failure. Links to regular files are still followed, not
  refused: `copytree` copies them, so refusing would be a new false red.
- **XM2 (Codex):** the precondition reported a FIFO named `__pycache__`, which `copytree` ignores — a false red. One
  constant, `STAGE_IGNORE`, now feeds both `stage_tree` and `sampled_root`; a case puts a regular file and a FIFO named
  `__pycache__` in left-out spots and expects both skipped. Hand-mutant: the old directory-only rule turns it red.
- **CM1 (Claude) + XL1 + CL2:** the "kept one present" case passed with nothing kept (`per_dir=0` survived). The case
  now counts staged regular files under `docs/reviews` against an INDEPENDENT `os.walk` derivation (min(2, files) per
  real directory) and compares two files' bytes with the source. New mutation `per_dir: int = 2` → `0`, hand-verified:
  rc 1, the named case `[FAIL]`s and `parse_fail_names` returns its name. Pin 373 → 374; case count 513 → 514.
- **XL2 + CL1 + CL3:** prose. The row's tick now carries the measured falsifier and both residues (the two shapes the
  old whole-tree case covered — late read/metadata failures — are met only by the sweep's whole-tree `stage_tree` on
  every `--mutate` run).

Gates after the fold: `check-plan-code.py --self-test` 514/514; `check-selftest-counts --only` rc 0; fixture-variation,
ratchet-contract, docs, shipping-sets (self-test + map), reference-namespace, features, `gen-backlog-page --self-test`
rc 0; all-manifest anchor resolve 0 problems (7,169 entries). Sweep growth: +16 s, ledger row appended.

**Round 2:** the Claude half only (`REVIEW GAP: codex — alternation`), on the fold.
