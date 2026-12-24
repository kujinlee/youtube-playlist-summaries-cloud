Reviewed head: 092bc5ef22537379a9f3771fe4f4224da4770ee6

# Backlog #1016 (Task 15 residuals) — round 3, Claude half

Scope: `git diff f7d1e2f70 HEAD -- scripts/check-explain-waves.py scripts/mutations/check-explain-waves.json`, with the
r2 fold (`30b0b8e00`, the notes join in `accept_main`) examined most closely. The mandate was to refute that the branch is correct.

## Runs (every one with HOME set to a temp dir)

| Run | Result |
|---|---|
| `--self-test`, worktree | `295/295 self-test cases passed`, rc 0 |
| `--self-test`, `git archive HEAD` copy, no `.git` (checked: `ls -a` shows no `.git`) | `295/295 self-test cases passed`, rc 0 (this run is the control for the mutants below) |
| mutant "backlog #1016 r2 CX-1: the outer seam drops the exception's notes" (archive copy) | 294/295, rc 1. Red: the r2 CX-1 case |
| mutant "backlog #1016 r1 CL-1: the teardown's CannotRun replaces a Ctrl-C in flight" (archive copy) | 294/295, rc 1. Red: the r1 CL-1 case |
| mutant "backlog #1016 r1 CL-3: the teardown's leftover is NOT RUN" (archive copy) | 293/295, rc 1. Red: the r1 CL-1 case and the r1 CL-2 / step 6 / CX-3 case |
| Probe: `accept_main` called at the CLI's nesting depth (outside any self-test `isolated()`), with an acceptance that judges one item and then raises (script: `probe2.py` in the scratchpad) | See CL-1 and CL-2 |
| Leftover processes or listeners after all runs | none (`ps` shows nothing under the scratch dir) |

## Findings

### CL-1 — MEDIUM — the teardown note is still lost when it rides a `SystemExit()` or `SystemExit(0)`; the line reads `SystemExit: 1`

`scripts/check-explain-waves.py:1490-1494` together with `scripts/fixture_git.py:134-135`.

`accept_main` runs the acceptance inside `fixture_git.isolated(...)`. At the CLI that block is the **outermost**
`isolated()`, so `_reports_a_raise` is at depth 1. For a `SystemExit` whose code is `None` or `0`, it runs
`raise SystemExit(1) from exc`. The new exception has no `__notes__`, so the r2 join has nothing to join. Probe
output, at CLI depth, with the note `served()` attaches:

```
SystemExit_ rc 2
   |   [FAIL] the suite ended early: a raise outside any case: got RAISED SystemExit:
   | ITEM 1 x: NOT MET
   | CANNOT RUN: SystemExit: 1
SystemExit_0 rc 2
   |   [FAIL] the suite ended early: a raise outside any case: got RAISED SystemExit: 0
   | ITEM 1 x: NOT MET
   | CANNOT RUN: SystemExit: 1
SystemExit_3 rc 2
   | ...
   | CANNOT RUN: SystemExit: 3; the teardown: port 12345 still answers
```

`served()`'s docstring (around line 363) and the r1 CL-1 case both say a SystemExit in flight carries the leftover
as a note. The r2 CX-1 case title says "the listener left behind is never lost", but for `sys.exit()` and
`sys.exit(0)` it is lost, and the printed exit code (1) is not the one that was raised. rc is still 2, so the run
does not go green. It is not a BLOCKER because there is no false green.

The self-test cannot see this. Every `accept_main` case runs nested inside the suite's own `isolated()`
(depth > 1), where `_reports_a_raise` neither prints nor rewrites. The CX-1 case also builds a `KeyboardInterrupt`,
which `_reports_a_raise` exempts. This is the same composition gap as `unit-coverage-does-not-compose`: `served()`
is tested to attach the note, the seam is tested to print a hand-made note, and the depth-1 path between them is
never driven.

**Fix (local):** move the seam's `try` inside the `with fixture_git.isolated(...)` block, so the seam catches the
raise before `_reports_a_raise` sees it. Keep an outer `try` for a raise out of `isolated()`'s own setup. Add a case
that runs `accept_main` with `fixture_git._DEPTH` at 0 (or in a subprocess) and raises `SystemExit()` carrying the
note. Expect `CANNOT RUN: SystemExit; the teardown: ...` with no `[FAIL]` line.

**Cause: round-2 fold — no.** The r2 fold did not create this path. Before it, the note was lost for every class.
After it, the note is printed for KeyboardInterrupt, SystemExit(non-zero) and Exception, but not for
SystemExit(None/0). The rewrite that drops the note is `fixture_git.py:134-135`, which is at the base (`f7d1e2f70`
already contains `_reports_a_raise`). This is an incomplete fix of CX-1 (itself r1-fold-induced), not a new defect
introduced by the r2 change. I flag the judgement for the coordinator: a strict reader could call it "the r2 fix's
own gap". It does not come from a line the r2 fold added behaving wrongly. It comes from a path the fold did not
cover.

### CL-2 — LOW — at the CLI every non-Ctrl-C raise prints an extra `  [FAIL] the suite ended early …` line before the judged items

`scripts/check-explain-waves.py:1490` (`fixture_git.isolated` is the outermost block) with `scripts/fixture_git.py:131-133`.

The same probe shows the cause. For `ValueError("boom")` at CLI depth the output is:

```
  [FAIL] the suite ended early: a raise outside any case: got RAISED ValueError: boom
ITEM 1 x: NOT MET
CANNOT RUN: ValueError: boom; the teardown: port 12345 still answers
```

`accept_main`'s docstring promises "one `CANNOT RUN: <class>: <message>` line" after the judged items. The
self-test asserts that contract only at depth > 1, where the line is not printed. The extra line names a
"suite", which is not what an acceptance run is, and it is the self-test harness's `[FAIL]` marker. rc is still 2.

**Fix:** the same restructuring as CL-1 removes it. The seam then catches inside the block, and nothing reaches
`_reports_a_raise`.

**Cause: round-2 fold — no.** It exists at the base: the seam (arch review §3.2) plus #977's reporter, both before
this branch. The branch's CX-2 cases assert the contract and cannot see the depth-1 behaviour. Filing is reasonable.

### CL-3 — LOW (filed-grade; not on the branch) — a second Ctrl-C during the teardown's `--stop` skips `end_claimed`

`scripts/check-explain-waves.py:378-382`. `contextlib.suppress(OSError, subprocess.SubprocessError)` does not cover
`KeyboardInterrupt`. A second Ctrl-C during the up-to-30 s `--stop` run leaves the `finally` before
`end_claimed`. The claimed daemon is then never ended, and no note names it. The run still ends rc 2
(`CANNOT RUN: KeyboardInterrupt`). This is unchanged from the base (`f7d1e2f70` has the same `finally`).
**Cause: round-2 fold — no.** It is reasoned from the code, not run.

## Attacks refuted (ran or read, no finding)

- **Newline or control character in a note.** A note `"a\nb\x1b[31m"` printed `CANNOT RUN: KeyboardInterrupt; a\nb\x1b[31m`
  (escaped) on one line, rc 2. `_printable` is applied after the join, so the one-line contract holds.
- **Non-str note.** With `e.__notes__ = ["ok", 42]` the join raises `TypeError` inside the handler, and it escapes
  `accept_main` as a traceback (probe: `ESCAPED TypeError sequence item 2`). This is introduced by the r2 join, but
  no code path produces it. `add_note` refuses non-str, the only writer in the repo is `served()`'s `add_note`, and
  nothing in the acceptance's call chain assigns `__notes__`. With `__notes__ = "xyz"` (a str) the result is
  `x; y; z`, which is harmless. I record both as theoretical and not as findings. A `str(n)` in the join would close
  them for free if the fold is reopened for CL-1 anyway.
- **Duplicate text from an ordinary exception's notes.** An ordinary exception in `served()`'s block is replaced
  by `CannotRun` (no notes; the original exception is only `__context__`). Nothing else in the file calls `add_note`.
  No duplication is reachable.
- **KeyboardInterrupt swallowed.** `attempt()` catches only `NotRun`/`OSError`. The only other `except BaseException`
  blocks are `served()` (re-raises), the seam (rc 2), and two test-only sites. `_reports_a_raise` re-raises
  KeyboardInterrupt. Nothing swallows it.
- **`Path.read_text` patch scope.** It compares real paths, is installed only around `acc(name)`, and is restored in
  `finally`. The self-tests stayed green in both trees, so nothing leaked.
- **Leftover listeners.** The `raised_over_leftover` case closes its socket in `finally`. No processes or
  listeners remained after six suite runs.
- **CANNOT RUN reported as NOT RUN or MET.** The three mutants that demote CANNOT RUN all go red by the cases they
  name (table above).
- **Uncaught exception in `__str__`.** It escapes the seam (`str(e)`), but that is unchanged from the base and
  not in scope.

## Verdict

The branch's r1 and r2 folds do what their cases claim inside the self-test's nesting. The suites pass at 295/295 in
both the worktree and the no-`.git` archive, and every spot-killed mutant dies by its named case. Run at the real
CLI nesting depth, the outer seam still loses the teardown note for `SystemExit()`/`SystemExit(0)` and misreports
the code as 1 (CL-1, MEDIUM). It also prints a stray `[FAIL] the suite ended early` line for every non-Ctrl-C raise
(CL-2, LOW). Both come from one local cause: the seam's `try` sits outside the outermost `fixture_git.isolated()`. Neither
is caused by the round-2 fold, so this round does not arm Phase 6. No finding meets the BLOCKER bar: there is no
false green, rc is 2 throughout. Under the round cap, CL-1 to CL-3 are FILE-grade unless the coordinator folds CL-1
and CL-2 together, which is one small restructuring plus one depth-0 case.

VERDICT: NOT CONVERGED
