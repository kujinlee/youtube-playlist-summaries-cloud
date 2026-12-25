# Checker lows (backlog #945, #995 and their group): round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: build-checker-lows-1224
halves:
  claude: ran
  codex: "GAP: alternation"
findings:
  - id: CL-1
    severity: Low
    aim: deliverable
    fix_induced: true
    component: pin-comments
    disposition: fixed
    summary: "the comment on the backlog_status pin says the third mutation counts leading zeros as digits; it now strips them"
  - id: CL-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: pin-comments
    disposition: fixed
    summary: "the comment on the check-unlinked-keys pin says the reader hides an equals sign; the mutation hides the fragments"
```

REVIEW GAP: codex — alternation

The Claude half converged at `681e46fa1`: seven suites green, every new or changed mutation red by the case it names.

FOLD: coordinator — both findings name their own fix, and each fix is one comment beside a pin. No code, no pinned number
and no anchor changes, so the fold is trivial and no further round is owed. `check-transcript-references.py` carries a
comment of the same kind; it was read against its mutation and is right.

**Not checked by this half:** the coarse file clock on Linux (simulated on macOS), `--verify` from the command line on a
record with landed rows (its function was called directly), and the full mutation sweep.
