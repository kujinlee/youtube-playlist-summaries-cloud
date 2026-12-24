# Round 3 — `fix-1016-t15-residuals` — coordinator — NOT CONVERGED (Claude); folded

REVIEW GAP: codex — alternation

Subject: backlog #1016, the three residuals of the explain-w2-t15 Phase 6 redesign, in `scripts/check-explain-waves.py`.
Claude (`docs/reviews/claude/fix-1016-t15-residuals-r3-claude.md`) reviewed head `092bc5ef2` and reported NOT
CONVERGED with 1 MEDIUM and 2 LOW. Codex did not run this round, because rounds 2 and later alternate. Fold commit: `fcb404c70`.

```yaml
round: 3
fixes_nontrivial: true
subject: fix-1016-t15-residuals
halves:
  codex: alternation
  claude: ran
findings:
  - id: CL-1
    severity: Medium
    aim: deliverable
    fix_induced: false
    component: check-explain-waves
    disposition: fixed
    summary: accept_main's seam now catches inside the outermost isolated(), so a SystemExit()/SystemExit(0) keeps its teardown note and its own code (fcb404c70)
  - id: CL-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: check-explain-waves
    disposition: fixed
    summary: the same restructure; at the CLI no raise reaches the reporter, so no stray "[FAIL] the suite ended early" line (fcb404c70)
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: check-explain-waves
    disposition: fixed
    summary: a second Ctrl-C during the teardown's --stop is recorded as in flight; end_claimed runs in a finally and the interrupt carries the leftover as a note (fcb404c70)
```

**Is this round thrashing?** No. None of the three findings came from the round-2 fold. The reviewer's reasons:
- CL-1 is a path the r2 fold did not cover. The rewrite that drops the note is `fixture_git._reports_a_raise`, which is
  at the base `f7d1e2f70`.
- CL-2 is at the base: the arch-review seam plus #977's reporter.
- CL-3 is at the base: the same `finally`.

Round 2 was fix-induced and round 3 is not, so the "two consecutive" condition is not met.

**The round cap.** This is round 3, so the cap does not apply yet: a `filed` disposition does not answer a deliverable
finding before round 4. All three findings are fixed.

## Rulings

### CL-1 (MEDIUM) + CL-2 (LOW) — the seam's `try` sat outside the outermost `isolated()` — FIXED

`accept_main` now calls `wave.accept` inside its own `try`, and that `try` sits inside the
`with fixture_git.isolated(...)` block. The handler returns from inside the block, so nothing reaches
`_reports_a_raise`. At the CLI that reporter is at depth 1. Before this fix it did two things there:
- printed `  [FAIL] the suite ended early …`;
- rewrote `SystemExit()` and `SystemExit(0)` to a note-less `SystemExit(1)`.

An outer `try` is kept for a raise from `isolated()`'s own setup or teardown. That raise still gives one CANNOT RUN
line and rc 2. Both handlers share one `cannot_run` helper. While the seam was reopened, the notes join was changed to
`map(str, …)` (the reviewer's free hardening against a non-str note). `fixture_git.py` is unchanged.

**Test first.** The new case "backlog #1016 r3 CL-1 / CL-2: run as the CLI runs it …" sets `fixture_git._DEPTH` to 0
for the call and restores it in `finally`. It covers `SystemExit()` with the note, `SystemExit(0)` with the note, and
`ValueError("boom")`.
- **Before the fix, red (295/297).** Each run printed the `[FAIL] the suite ended early` line. Both SystemExits printed
  `CANNOT RUN: SystemExit: 1`, and the note was gone.
- **After the fix, green (297/297).** The output is exactly `CANNOT RUN: SystemExit; the teardown: port 12345 still answers`,
  `CANNOT RUN: SystemExit: 0; the teardown: …` and `CANNOT RUN: ValueError: boom`, each with rc 2.

### CL-3 (LOW) — a second Ctrl-C during the teardown's `--stop` skipped `end_claimed` — FIXED

`served()`'s teardown now runs the `--stop` in a `try`. Any `BaseException` raised there is recorded as `unwinding` and
re-raised. `end_claimed` and the note/CannotRun decision run in that `try`'s `finally`. So:
- a Ctrl-C during the `--stop` still ends the claimed server;
- the Ctrl-C still propagates;
- when something is left, the Ctrl-C carries it as `the teardown: …`, and the seam prints that note.

**Test first.** The new case "backlog #1016 r3 CL-3: …" uses the existing `launch` seam to raise
`KeyboardInterrupt("second")` for the `--stop`, while a listener that no claim names holds the port. It runs three
block outcomes: a normal return, the block's own Ctrl-C, and an ordinary raise.
- **Before the fix, red.** All three gave `('KeyboardInterrupt', 'second', False)`: no note, because `end_claimed` never ran.
- **After the fix, green.** All three gave `('KeyboardInterrupt', 'second', True)`.

## Verification (at `fcb404c70`)

| Check | Result |
|---|---|
| `--self-test`, worktree (temp HOME) | 297/297, rc 0 |
| `--self-test`, `git archive HEAD` copy, no `.git` (the unmutated control) | 297/297, rc 0 |
| new mutation "backlog #1016 r3 CL-1: the seam's try sits outside the outermost isolated() again", own archive copy | KILLED, 296/297; the only red case is its named case |
| new mutation "backlog #1016 r3 CL-3: a Ctrl-C during the teardown's --stop is not recorded as in flight", own archive copy | KILLED, 296/297; the only red case is its named case |
| re-anchored "backlog #1016 CX-2: the outer seam catches only Exception" (now mutates both handlers), own archive copy | KILLED: its named case is `[FAIL]`. The suite then ended rc 130, because a later case's KeyboardInterrupt escaped the mutated seam |
| re-anchored "backlog #1016 r2 CX-1: the outer seam drops the exception's notes" (follows the `str()` join), own archive copy | KILLED, 295/297. Red cases: its named case, and the new r3 CL-1 / CL-2 case (which also reads the notes) |
| `check-plan-code.py --anchors .` | every anchor resolves exactly once |
| `check-selftest-counts.py --only check-explain-waves.py` | verified (docstring 295 -> 297) |
| `check-ratchet-contract.py`, `check-docs.py` | OK |

Counts: self-test 295 -> 297. Mutations 241 -> 243 (`expected_mutations.py` bumped, and it equals the manifest's 243 entries).
