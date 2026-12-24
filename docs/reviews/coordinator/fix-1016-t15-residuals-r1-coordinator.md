# Round 1 — `fix-1016-t15-residuals` — coordinator — NOT CONVERGED (Codex) / CONVERGED (Claude); folded

Subject: backlog #1016, the three residuals of the explain-w2-t15 Phase 6 redesign, in `scripts/check-explain-waves.py`.
Both halves reviewed head `b12c09fae`. Codex (`docs/reviews/codex/fix-1016-t15-residuals-r1-codex.md`) reported NOT
CONVERGED with 1 MEDIUM. Claude (`docs/reviews/claude/fix-1016-t15-residuals-r1-claude.md`) reported CONVERGED with
4 LOW. Codex's CX-1 and Claude's CL-2 are the same defect, so it is fixed once. Fold commit: `c4a9812a8`.

```yaml
round: 1
fixes_nontrivial: true
subject: fix-1016-t15-residuals
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-1, severity: Medium, aim: instrument, fix_induced: false, component: check-explain-waves, disposition: fixed}
  - {id: CL-1, severity: Low, aim: deliverable, fix_induced: false, component: check-explain-waves, disposition: fixed}
  - {id: CL-2, severity: Low, aim: instrument, fix_induced: false, component: check-explain-waves, disposition: fixed}
  - {id: CL-3, severity: Low, aim: instrument, fix_induced: false, component: check-explain-waves, disposition: fixed}
  - {id: CL-4, severity: Low, aim: deliverable, fix_induced: false, component: check-explain-waves, disposition: fixed}
```

**Is this round thrashing?** No. None of the five findings was caused by an earlier round's fix. CL-1's pattern
predates this branch, and the CX-1 fixture was there before this round.

## Rulings

### CX-1 (MEDIUM) = CL-2 (LOW) — the serve OSError fixture depended on `chmod 0` — FIXED

`serve_oserror` now patches `Path.read_text` so that it raises `PermissionError` for the world's `questions.md` alone
(compared by realpath). The original is restored in a `finally`. The OSError is raised at the read that
`serve_and_drive` makes, so the case no longer depends on file permissions, and root's read fails too. The r2 CX-4
case and the step 8 case keep their assertions that items 7 and 3 report the failure.
**Red when the handling is removed:** the existing manifest entry "w2 Task 15 r2 CX-4: an OSError serving the page
escapes as a traceback" (`need(attempt(…))`) was re-run on a `git archive` copy over the new fixture. KILLED: 289/294,
and its named case is red.

### CL-1 (LOW) — a Ctrl-C was replaced by the teardown's CannotRun — FIXED

`served()` records the exception unwinding its block (`except BaseException: unwinding = e; raise`). If the teardown
leaves something behind while a BaseException outside Exception is unwinding (KeyboardInterrupt, SystemExit), the
leftover is attached with `add_note` and the original propagates. It is never replaced. An ordinary exception is still
replaced by `CannotRun("the teardown: …")`, so rc 2 / CANNOT RUN is unchanged. `accept_wave2` gains no try/except.
**Test first:** the new case "backlog #1016 r1 CL-1: …" drives KeyboardInterrupt, SystemExit and RuntimeError in one
case, while a listener that no claim names holds the port. With the fix reverted (the mutation "backlog #1016 r1
CL-1: the teardown's CannotRun replaces a Ctrl-C in flight") the case is red, 293/294. With the fix it is green.

### CL-3 (LOW) — four CANNOT RUN sites had no manifest entry — FIXED

Four entries were added. Each was killed on its own archive copy by the cases it names:

| Entry | Result | Red cases |
|---|---|---|
| the teardown's leftover is NOT RUN | 292/294 | step 6, CL-1 |
| a server that could not claim its child is NOT RUN | 292/294 | step 4 |
| item() prints every carried failure as NOT RUN | 292/294 | step 4, step 6 |
| the acceptance's last line never names CANNOT RUN | 292/294 | step 4, step 6 |

### CL-4 (LOW) — three unrelated `CannotRun` classes — FIXED (comment, no rename)

The module-level `CannotRun` now has a one-line comment saying it is neither `css.CannotRun` (the shipping-set map's)
nor `iso.CannotRun` (the world's).

## Verification (at `c4a9812a8`)

| Check | Result |
|---|---|
| `--self-test`, worktree (temp HOME) | 294/294 |
| `--self-test`, `git archive` copy with no `.git` (the unmutated control) | 294/294, rc 0 |
| 6 mutations (5 new, plus the re-run r2 CX-4 serve entry), each on its own archive copy | 6/6 KILLED by their named cases |
| `check-plan-code.py --anchors .` | every anchor resolves exactly once |
| `check-selftest-counts.py --only check-explain-waves.py` | verified (docstring 293 -> 294) |
| `check-ratchet-contract.py`, `check-docs.py` | OK |

Counts: self-test 293 -> 294; mutations 235 -> 240 (`expected_mutations.py` bumped).
