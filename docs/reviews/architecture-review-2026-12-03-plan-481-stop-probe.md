# Architecture review (Phase 6) — the mutation early-stop plan's `stop_probe` component (backlog #481)

Convened 2026-12-03 because `scripts/check-review-decision.py` reports THRASHING on the component `stop_probe`
of the subject `plan-481`: a fix-induced finding in round 3 (F-C) and again in round 4 (X2). Subject:
`docs/superpowers/plans/2026-12-03-mutation-early-stop.md` at `29254442` (the plan text is round 3's fold,
`b7f24756`). Nothing is built. The ADRs are not reopened; ADR-0014 is used as evidence below.

## Verdict — CHANGE THE PLAN: the stop travels as an ARGUMENT, not as environment variables

1. **It is thrashing, in one mechanism.** Three rounds each moved the MOMENT at which `suite_stop` reads its
   configuration from the environment, and each move produced the next finding.
2. **A redesign removes the class.** The harness appends one argument, `--suite-stop <JSON>`, to an opted-in
   suite's command line. The guard's dispatch hands that text to its entry, and the entry hands it to
   `suite_stop.run(..., stop=<text>)`. The module reads neither `os.environ` nor `sys.argv` and keeps no
   configuration at module level. There is then no read moment to get wrong.
3. **Two of the three cited findings become impossible, not tested-against** (r3 F-C, r4 X2). The third
   (r2 X2, the nonce token) is a different class and stays as designed: see *What the redesign does not
   remove*.
4. **The cost is small and was measured on three of the six guards:** one parameter on the entry, one line
   in the dispatch. Both static checkers accept the shape.
5. **The plan is edited in this commit:** the Architecture bullet, D2 (items 3 and 9 and the closing
   paragraph), D5, D7's name list, the Global Constraints rc line, the file map, Task 1 (cases 1–5, 11–14, 22,
   28, a new case 30, three mutation rows), Task 2 (cases 2–4, 11, 14, 22, one mutation row) and the first
   step of Tasks 3–8. No other section changes.
6. **One review half is owed on the changed text** before the plan merges (the REDESIGN bet, below).

## The class

> Stop configuration travels by AMBIENT PROCESS STATE. It is set by one party, read by another at some
> moment, and between the two it is inherited, replaced or cached by code that knows nothing about it.

| Round | Finding | What the ambient channel did | The fix, and what it moved |
|---|---|---|---|
| r1 (design) | the variables are popped | a child the suite starts would INHERIT them | pop after reading; `child_env` pops too |
| r3 F-C | inside `fixture_git.isolated()` the variables read as `None` | `isolated()` REPLACES `os.environ` with an allow-list; `run` executes inside it | read at IMPORT time, before the block |
| r4 X2 | import-time reading is process-wide | Python CACHES the module: a second adopted guard imported in the same process shares the first one's configuration; a reload reads nothing | filed as backlog #808 item 2: "state it, forbid reload" |

Each fix is correct for its instance. Each one chooses a new moment for the read, and each moment has its own
neighbour that changes the environment: the child (inherit), the isolation block (replace), the import system
(cache). A fourth patch would be a lifecycle rule ("first import owns the configuration"), which is a
convention the code cannot enforce on an importer.

**ADR-0014 already names this shape.** `check-main-drivable.py` classifies a reader of `os.environ` or
`sys.argv` as a reader of "the ambient world" (its `LIVE` class), and the ADR's decision is that a guard takes
its world as a parameter. The plan's module read its world from the environment at import. The redesign below
is ADR-0014 applied to `suite_stop`.

## The candidates

| | A. explicit argument (ADOPTED) | B. a file the harness writes | C. keep the environment, add a lifecycle test |
|---|---|---|---|
| How the stop reaches `run` | `--suite-stop <JSON>` in the child's argv → the guard's dispatch → `_self_test(stop)` → `run(..., stop=stop)` | the harness writes a JSON file; the module opens it | as planned: three variables, read and popped at import |
| r3 F-C (isolation hides it) | IMPOSSIBLE: `isolated()` swaps `os.environ`; a value passed into the block is untouched | depends on how the PATH travels: by argument it is A plus a file; by variable it is C; by a fixed place in the staged tree it is ambient again | tested-against (Task 1 case 28) |
| r4 X2 (process-wide, cached) | IMPOSSIBLE: no module-level configuration exists; each `run` call has its own | possible again if the module reads the file at import; otherwise as A | stays; documented as a prohibition |
| inheritance by a child | IMPOSSIBLE: a child has its own argv. No pop anywhere | a fixed path is visible to every child and to a nested harness that stages the tree (INFERRED, not measured) | tested-against (two pops, two cases, two mutations) |
| r2 X2 (the output is authentic) | unchanged: the nonce is still needed and rides in the same JSON | unchanged | unchanged |
| new moving parts | one flag, one helper `stop_arg`, one parameter on six entries | a file's write, read, removal and staleness after a crash | none |
| cost on the six guards | one dispatch line and one parameter each | none or as A | the module-level import rule, as planned |

**B is rejected.** A file needs a path, and the path must itself travel by argument, by variable or by
convention. It therefore relocates the question and adds a file's lifecycle. The plan's own O1 rejected a file
for the same reason ("a file is a second channel and #405 died on a second channel").

**C is rejected.** It keeps the class and adds a test for the two instances found so far. The next instance is
whichever neighbour of the environment the next adopter brings. Two are visible already: a guard that
re-reads `os.environ` in a default argument, and the per-prompt hook `check-usage-pace.py`, whose production
runs would read and pop three variables at every import.

## Evidence

MEASURED 2026-12-03 on a scratch copy of `scripts/` at `29254442` (local Mac, Python 3.14), with a 14-line stub
`suite_stop.py` whose `run(body, summary, tail=None, stop=None)` parses `stop` and prints what it received.
Three guards were adopted in the shape below: `check-shipping-sets.py` (dispatch `argv == ["--self-test"]`),
`check-merge-ready.py` (dispatch on the `__main__` line, from `sys.argv`) and `check-main-drivable.py`
(argparse).

```python
def _self_test(stop=None) -> int:
    import fixture_git
    with fixture_git.isolated():
        return suite_stop.run(lambda st: _self_test_body(st), "<summary>", stop=stop)
```

| Command | Result |
|---|---|
| `check-fixture-git-isolation.py`, unmodified tree | rc 0, 116 scripts |
| `check-main-drivable.py`, unmodified tree | rc 0, 43 drive `main()` |
| `check-fixture-git-isolation.py`, three guards adopted | rc 0, 116 scripts, 123 files imported |
| `check-main-drivable.py`, three guards adopted | rc 0, 43 drive `main()`, the same route counts |
| the same, plus an unisolated second reference to `_self_test_body` in check-shipping-sets | rc 1, `REFUSED … also reached here, OUTSIDE fixture_git.isolated()` (rule 3 still sees the body) |
| `PLAN_CODE_STOP_AT='["c2"]' check-main-drivable.py --self-test --suite-stop '{"at": ["c2"], "nonce": "n1"}'` | 462/462 passed; inside the block the stub received `{"at": ["c2"], "nonce": "n1"}` and saw no `PLAN_CODE*` name in `os.environ` |
| `check-merge-ready.py --self-test --suite-stop '{…}'` | the stub received the same object inside the block |
| in one process: `run(stop=A)`, `importlib.reload(suite_stop)`, `run(stop=B)`, `run()` | received A, then B, then nothing |

- NOT MEASURED: the other three guards (explainer-serve and check-plan-code use argparse; check-usage-pace
  has a hand parser). Each adoption task's first step runs both checkers on the real file, as planned.
- NOT MEASURED: the real `suite_stop`. Nothing is built. The stub proves the transport and the checkers'
  answer, not the stop.
- READ, not run: `run_suite_parts` in `check-plan-code.py` is the one producer of a suite child and builds its
  argv as `[sys.executable, name, "--self-test"]`, so one place appends the flag.
- MEASURED by AST over the six guards: the only code that reads `sys.argv` is each guard's dispatch (and one
  usage message in explainer-serve). No suite case forwards its own argv to a child.

## What the redesign does not remove

- **r2 X2 is not a transport finding.** "rc 5 and a summary do not prove the module stopped" is about whether
  the child's OUTPUT is authentic. The nonce token answers it and stays. It was grouped under `stop_probe`
  because the nonce was added as a third variable; that grouping is why F-C was fix-induced.
- **The nonce is now readable by the suite body** (it is in the process's argv). Under the environment design
  it was popped before any body code ran. Within the plan's threat model (authored manifest edits, not
  adversarial programs) nothing changes: an edit that forges the token must spell `suite_stop` and is routed
  FULL by D7's name rule, which now also names `suite-stop`. Stated in D2 as a bound.
- **A dispatch that drops or refuses the flag.** A guard whose dispatch ignores `--suite-stop` runs full, and
  the stop probe (F1) and F2 go red. An argparse guard that does not declare it exits 2. Both are loud.
- **A case that calls `main()` with no argv** re-reads the process's `sys.argv`, which now holds the flag as
  well as `--self-test`. Tasks 3–8 list such calls in their audit step.
- **The exit hook is still process state** (one `atexit` hook, and a second `run` in a process arms rc 2).
  That is the kill rule's mechanism, not configuration, and it was not a finding of this component.

## What was decided in this plan and not written down

1. **The transport was inherited, never chosen.** Backlog #481's row says "under an env var naming the
   expected cases". The plan implemented that phrase. No section weighed the channel, and the Open decisions
   list has no entry for it. D2 now states the choice and its reason.
2. **`suite_stop` is the one guard-side module exempt from ADR-0014 by silence.** It has no `main` world, so
   no checker asks how it learns its configuration. The redesign makes the question moot.
3. **Every adopted guard imports `suite_stop` at module level, in production runs too.** Rule 2 of
   `check-fixture-git-isolation.py` requires it. For `check-usage-pace.py`, a hook that runs on every prompt
   and uses a hand parser to avoid about 33 ms of `argparse` import, the import cost of `suite_stop` is a
   production cost nobody measured. Out of scope here; proposed as a backlog row.
4. **One suite run per process** is a rule of the exit hook, written in D2 item 9, and is what makes an
   in-process caller of an adopted `_self_test` end its caller's process. Written, but only as a consequence.

## The REDESIGN bet, and the stop condition

- **The bet:** the next review half on the changed text finds no fix-induced finding in `stop_probe`.
- **It FAILS if** that half finds a way for the stop argument to be lost, shared or leaked between the
  harness's `run_suite_parts` and `suite_stop.run`.
- **If it fails, the next route is not a fifth patch.** The transport is then not the cause, and the question
  goes back to the plan's O8 (whether to build early stop at all), which is the owner's.

## Out of scope

- The kill rule, the exit hook, the routing check and the three stated full-versus-stopped differences.
- Backlog #808 items 1 and 3. Item 2 (the import-time read) is made moot by this change.
- The saving estimates and the sweep prices.

## Proposed backlog rows (not filed here)

- Amend backlog #808: item 2 is removed by the argument transport.
- Amend backlog #481's row: the sound shape's "under an env var" is replaced by "under an explicit argument".
- New: measure what `import suite_stop` adds to `check-usage-pace.py`'s per-prompt run before Task 7 adopts it.
