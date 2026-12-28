<!-- codex-review: model=gpt-6.1-terra effort=high -->

Reviewed head: 54b931cd8e8d9056da69da04d49a131563496caa

### Findings

None.

Both self-test suites passed in a copy outside the repository: 127/127 features cases and 354/354 backlog cases. Restoring the old template heading failed the new trunk case and restored the one removed link. Applying the new mutation failed its named backlog case, leaving 353/354 passing.

Targeted builds placed `~/y.html` under the staged home both with and without the Ask tray. Relative paths worked; empty and nonexistent-user paths retained their pre-fix behavior. A known `~otheruser` expanded in `--print-out`, and the features generator’s `--fragment-only` expanded `~`.

The mutation manifest counts match their pins, and the new sweep-growth row records one mutation.

NOT RUN: a whole mutation sweep or a whole wave of `check-explain-waves.py`, as requested. The separate self-test-count checker was interrupted; the two suites were run directly and their results matched the docstring counts.

VERDICT: CONVERGED
