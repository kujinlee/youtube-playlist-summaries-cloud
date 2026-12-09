# land-1208 — round 8, coordinator

REVIEW GAP: codex — alternation. Codex took round 7; the Claude half reviews the post-r7 delta 1bcbd474..706bf878 (the three CI fixes to `scripts/check-run-hook.py` and one renamed expect in `scripts/mutations/check-stalled-work.json`).

Verdict: CONVERGED (docs/reviews/claude/land-1208-r8-claude.md). Round 8 is past the cap (docs/review-method.md §0 Q4c), so both findings are FILED, not folded:

- **R8-CL-M1 (MEDIUM)** — the `false`-as-perl self-test row (`check-run-hook.py`, the "PR #724: a short log…" row) cannot fail: the timer fake logs to its fixed `gitlog`, never to the `nolog` file the case passes, so an ignore-perl mutant of `short_log` survives 266/266. Fix: write the short log to `w.paths["gitlog"]` and pass that. Goes into the next docs batch as a backlog row.
- **R8-CL-L1 (LOW)** — `short_log` can report a harness that dropped log lines on all three runs, but passes the later `--version` probe, as RED (exit 1) instead of CANNOT RUN (exit 2). Still blocks (not fail-open); the docstring states the inference as fact. Next docs batch.
