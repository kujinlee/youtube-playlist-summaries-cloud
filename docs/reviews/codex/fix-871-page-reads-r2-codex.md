<!-- codex-review: model=gpt-6.1-terra -->

No BLOCKER, HIGH, MEDIUM, or LOW findings.

- **R1-CX-M1:** With `wp-a` missing and `wp-b` valid, the case gets `(None, True)` against `(False, True)` and fails.
- **R1-CX-M2 / R1-CL-L1:** With `wrap.seen` missing, the existence-and-content check returns `False` against `True`, so the case fails.
- **R1-CX-L1:** Row 871 now distinguishes the guards and describes how missing files make the affected cases fail.
- The other guarded reads were checked against their enclosing case expectations; none found allows a missing input to make its case pass.
- In separate Git archive copies outside the repository, the clean self-test passed **735/735**. With `write_page` returning `""` at the top of its body, the suite reached its end and passed **708/735**, exiting 1 as expected.

VERDICT: CONVERGED
