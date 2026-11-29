Reviewed head: 2a5b489a8e69a031960079b619da94efbff9c9e7

# Round 3 — `stop-hook-warning-label` (backlog #756, #757) — Claude adversarial half

Scope: the round-2 fold `2a5b489a`, read against `git diff origin/master...HEAD`. The work was done in two
scratch copies outside the repository: `git archive HEAD` with its own git repository for mutations, and
`git archive origin/master` for the master comparison.

## What I tried to refute, and what held

- **Fail open to exit 0.** Nothing found. The hook's loop (`block-idle-stop.sh:291-305`) only sets `ANY_WARN` when
  rc is exactly 3 AND `has_visible` returns 0. A signal comes back as 128+n, Python's crash is 1, and argparse
  is 2, so each of those takes `NOT_WARN=1` and then `exit 1`. If `has_visible` itself crashes, it returns
  non-zero, which reads as "nothing visible": the failure path. An unterminated OSC in the regex eats the rest of
  the text, which also makes the outcome louder, not quieter. There is no timeout wrapper in the hook, so no
  timeout code could alias 3.
- **The ast scan against the five real observers' shapes.** `QUIET, WARN, CANNOT_RUN = 0, 3, 2` is paired
  element by element. `sys.exit(run_decide(raw))` and `raise SystemExit(main(...))` pass because they go through
  names. A `raise SystemExit(code)` with `code = 3` is caught, because the scan flags the binding. A 3 taken
  from a dict lookup, or one computed as `CANNOT_RUN + 1`, is invisible to the scan; the fold states that bound
  (a constant-name sum is arguably inside it). None of the five observers does either today.
- **Is the scan wired to the REAL observers?** Yes. `bounded_read.py:882-888` reads each file in
  `WARN_OBSERVERS`. CI runs it through `check-selftest-counts.py --jobs 4`, whose population includes
  `bounded_read.py`. I appended `def _diag_bail(): sys.exit(3)` to a copy of `check-ci-watched.py` and the
  case went red (79/80).
- **Do the new cases go red?** Each of the following was run in the scratch copy:
  - closing-table `covered |=` → `covered +=` (summing instead of union): exactly the "UNIONED, not summed" case
    went red;
  - `ids[tid] += 1` → `ids[tid] = 1` (set semantics): three Y2 cases went red;
  - the hook's `has_visible` test reverted to r1's `=~ [^[:space:]]`: both Y1b cases (ANSI-only and
    control-only) went red, each showing exit 0 with a WARNING `systemMessage`.
- **The MAX-per-id deviation.** It is sound under the property the code relies on: every logged line records the
  full counted multiset of the judged window, and for one session and turn that window only grows. So the
  largest count logged for an id equals the latest count, and any new act raises the count above it. I could not
  build a sequence where MAX suppresses an act that SUM or SET would have warned on.
  - The scenario the brief suggests (two warnings in one turn, each covering a different act with the same id)
    warns correctly: the second window counts `a1:2` against a logged `a1:1`.
  - The only suppression I could build needs a duplicate id AND an earlier act that drops out of the count, for
    example when its result later shows an error. Then a new act with the same id fits under the old count.
    Union, sum and set all suppress that case alike, so it is not specific to the deviation. Real transcripts do
    not reuse tool_use ids, so I am not filing it.
- **Loosening against master.** There is one intended loosening, and it is the goal of the branch: an observer's
  or progress check's rc 3 with visible output now exits 0 with `systemMessage`, where master exited 1. I found no
  other. CANNOT RUN, rc 1, unknown codes and a lost payload are still exit 1, and the block is still exit 2.

## Findings

### MINOR-1: the "3 is reserved" guard covers only the five observer files, not the code they import. The hook comment says otherwise.

`.claude/hooks/block-idle-stop.sh:241-247` says "A 3 can only come from the script's own code … ENFORCED … so a
diagnostic `sys.exit(3)` cannot be added silently". `bounded_read.WARN_OBSERVERS` (`scripts/bounded_read.py:351`)
scans only the five observer files. The observers also run code from other modules: `observer_log`,
`bounded_read`, `gen-work-lines.py` (which `check-banner-armed` loads with `exec_module`),
`check-reference-namespace.py`, `check-plan-code.py`, `coverage_verdict.py` and `begin-plan.py`, in all
transitive loads. A `SystemExit` raised inside any of them propagates out of the observer. `SystemExit` is not
an `Exception`, so the observers' `except Exception` handlers do not stop it.

**Measured:** I appended `def _diag_bail(): print("observer_log: cannot write the log"); sys.exit(3)` to a
copy of `scripts/observer_log.py`. The Y1a real-observers case stayed green and the suite reported 80/80. That
module is imported by three of the observers.

**Failure scenario:** someone later adds a diagnostic `sys.exit(3)` to `observer_log.record` for "log not
writable". That condition then shows up at the Stop hook as "WARNING (not a failure)" and exit 0, and the guard
stays green.

None of the imported modules does this today. I scanned all seven with `warn_code_leaks`. The only hit was
`bounded_read`'s own default argument `warn: int = 3`, which is not on any exit path. So no defect is live
today.

**Fix:** either scan the transitive imports too (exempting `warn_code_leaks`' parameter), or narrow the hook
comment to "the five observer files", with the imported modules named as a stated bound.

### MINOR-2: `ids <= covered` needs Python 3.10, and the branch makes the Stop-hook path depend on it

`scripts/check-closing-table.py`, in `repeat_of_logged_warning`, computes `return ids <= covered`. Ordering two
`Counter`s with `<=` arrived in Python 3.10. On 3.9 it raises `TypeError`, which `run_decide` does not catch, so
the script exits 1 with a traceback.

**Measured:**
- `/usr/bin/python3` (3.9.6, macOS system Python) runs the branch's `check-closing-table.py --self-test` with
  every `#757` repeat case failing `RAISED TypeError`.
- Master's version under the same interpreter fails only one unrelated case.
- `check-banner-armed` on master passes 244/244 on 3.9.

**Failure scenario:** the hook calls bare `python3`, so a Claude Code launched with a PATH where `python3`
resolves to `/usr/bin/python3` would hit this. Every closing-table WARN with a session, a turn and ids would then
become rc 1, which the hook reports as "failed" (exit 1). That is the label this slice exists to remove, and the
#757 dedupe would never run.

It fails loudly, not open, and the dev machine (3.14) and CI (3.12) are fine. The docstring does acknowledge
"Python 3.10+".

**Fix:** use `all(covered[k] >= n for k, n in ids.items())`. It is one line and works on any Python 3.

### NIT-1: the backlog rows #756 and #757 now state stale counts and semantics (`docs/backlog.md:701-702`)

- **#757** says "sixteen `#757` self-test cases and sixteen mutations". The source has 20 `#757` cases. The
  manifest has 72 mutations against master's 52, so 20 were added.
- **#757** also describes coverage as "an id that an earlier logged warning … covered". That is the set
  semantics r2 replaced. An id now covers only as many acts as it was logged, and counts combine by MAX across
  log lines.
- **#756** says "73 in all" `bounded_read` cases. The suite now has 80. It also still says "non-blank output",
  where the fold changed the rule to visible output (ANSI and control characters are stripped first).

A ticked row is the record of what shipped, so update all three numbers and the two semantics.

VERDICT: CONVERGED
