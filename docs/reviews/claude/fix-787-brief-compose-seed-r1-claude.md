Reviewed head: b57490b9a919697e1c33976446824f048be25407

# Review: fix-787-brief-compose-seed, round 1, Claude half

Head `b57490b9a919697e1c33976446824f048be25407`, against `f80fc68e`. Subject: backlog rows 787 and 783.
The Codex half was not read.

## Findings

### F1 — Medium. A missing seed fragment, or a missing seed page, still aborts the suite
- **BLOCKER:** no. The exit code stays 1, so nothing is falsely green. **Caused by this branch:** no for the abort
  (the base aborts too); the incomplete fix is this branch's.
- **Where:** `scripts/brief-compose.py:4717`, `:4721`, `:4727`.
- **Ran:** in a scratch clone, moved each file away and ran `--self-test`.

| Input | Head | Base `f80fc68e` |
|---|---|---|
| fragment missing | seed case red with `why:`, then `[FAIL] the suite runs to completion without raising`, 292/294 | abort, 285/286 |
| seed page missing | seed case red with `why:`, then the same abort, 290/294 | abort, 284/288 |
| fragment refused by the composer | 307/310, no abort | abort, 285/286 |

- **Why:** `seed_problem` catches `OSError`, but the cases after it do not. `:4717` catches only `SystemExit` around
  `seed_now(REPO)`; `:4727` the same around `main(["--reship-seed", ...])`; `:4721` reads `_seed` with no existence
  check. About 16 later cases never run. `seed_problem`'s docstring gives "it ended the self-test before the
  remaining cases" as the defect fixed for "a missing fragment", and that still happens.
- **Fix (prototyped and run):** catch `(SystemExit, OSError)` at `:4717` and `:4727`, and test `_seed.is_file()` before
  the read at `:4721`. Result: fragment missing 307/310, seed missing 306/310, no abort in either.

### F2 — Low. The route from a case's reason to the printed line is tested at no link
- **BLOCKER:** no. **Caused by this branch:** yes.
- **Where:** `scripts/brief-compose.py:4701`, `:2324`, `:2313`.
- **Ran:** three mutations, each 310/310, exit 0: the real seed case passes no reason; `case()` stores `""` for the
  detail; the suite printer calls `_report_line(n, ok)`. The new case calls `_report_line` and `seed_problem`
  directly, so it proves the two ends and not the join.
- **Judgement on the builder's disclosure:** it matters a little, and it is wider than disclosed (three links, not
  one). The `--reship-seed` hint is what row 783 F2 asks for, and it can vanish with everything green. It is a lost
  diagnostic, never a false green: the case itself stays red.
- **Fix:** move the print loop into a function taking `cases`, and drive it in one case with a list filled through
  `case()`. The argument at `:4701` then remains, and can be a stated bound.

### F3 — Low. Nothing tests that a multi-line reason is folded onto one line
- **BLOCKER:** no. **Caused by this branch:** yes.
- **Where:** `scripts/brief-compose.py:2280`, case at `:4685-4690`.
- **Ran:** replaced `{' '.join(detail.split())}` with `{detail}`: 310/310. Every reason in the fixtures is already one
  line, so the case named "on ONE line of its own" cannot fail for the fold. The fold is also what stops a reason
  holding a line that starts `[FAIL] ` from being read as a case name by `check-plan-code.parse_fail_names`.
- **Fix:** add `_report_line("n", False, "a\n[FAIL] b")` to the case, expecting two lines; add the mutation.

### F4 — Low. The stated bound omits that the link refusal applies only from the project's top directory
- **BLOCKER:** no. **Caused by this branch:** the behaviour no, the new unqualified sentence yes.
- **Where:** `served_root` docstring BOUND paragraph; `.agents/skills/shared/explainer-delivery.md` section 1, "It also
  refuses a project whose `docs` or `docs/explainers/` is a link or a file."
- **Ran:** `proj/docs` a link to `outside`, which holds `explainers/`, with `EXPLAINER_SERVE_ROOT=proj/docs/explainers`.
  From `proj`: refused, nothing written. From `proj/src`: exit 0, page and fragment written under `outside`.
- The contract does say to run from the top directory, so this needs a departure from it.
- **Fix:** add "when run from the project's top directory" to both texts. No code change.

### F5 — Low. The date pattern can be loosened to "starts with a digit" unnoticed
- **BLOCKER:** no. **Caused by this branch:** yes.
- **Where:** `scripts/brief-compose.py:868`.
- **Ran:** `DATED_NAME = re.compile(r"[0-9]")`: 310/310. The only undated fixture is `how-to-ask.html`. A name such as
  `9-ways.html` sorts above every date, which is the row's defect again.
- **Fix:** add a digit-led undated page to the `odd-name-repo` fixture.

## Claims tried and not refuted

- **The seed check reads the repository given.** The `REPO` lookup mutation goes red at the row 787 case; so do the
  fragment lookup and (my own) the newest-page lookup.
- **Only dated pages are picked; `find_source` is unchanged.** Row 783's own reproduction (the old page copied to
  `how-to-ask.html`) is 310/310. The only change in `find_source` is its message. Restricting it to dated names is red.
- **A refused seed** reddens the seed case with its cause and `--reship-seed` on one line, no abort; also with a dated
  newest page carrying an old tray.
- **No "create it" refusal.** A fresh project and a missing `~/explainers` both print only the `--source` remedy, and
  following it exits 0 and creates the directory.
- **The race half of the bound is true.** Swapping `docs` for a link after composing wrote outside, exit 0.
- **The `why:` line breaks no parser found.** `parse_fail_names` takes only lines starting `[FAIL] `. The acceptance run
  reads `NOT RUN:` lines. `wave1_suite_rule`, which refuses `[fail]` anywhere in the output, is applied to the server's
  suite, not this one (a new green case name here does contain `[FAIL]`).
- **Shipped to another project.** In a tree of the wave-1 subset's files: exit 4, 305/305, and exactly the NOT RUN
  cases `STEP2_NOT_RUN` expects.
- **Mutations.** All 8 new and both re-anchored entries were killed by every case they name. All 173 anchors match once.

## Not covered

- The other 163 manifest entries were not run (anchors only).
- `check-selftest-counts.py` was stopped unfinished and `check-fixture-variation.py` timed out at 45 s: treat both as
  NOT RUN. `check-shipping-sets.py` was called without arguments and printed usage: NOT RUN.
- The full acceptance run, `check-explain-wave1.py --run`, and Linux.

## Commands run

- `git diff f80fc68e HEAD`; rows 783 and 787 in `docs/backlog.md`
- `python3 scripts/brief-compose.py --self-test` in a scratch clone: 310/310, exit 0
- the same suite with the fragment missing, the seed missing, the fragment refused, the seed altered, an undated old
  page, a dated old page; the first three also on the base script; the first two on the prototype fix
- 10 manifest mutations and 10 of my own, with an unmutated control (310/310)
- an in-process driver of `main` for the race, the subdirectory, the fresh project, the missing home root and a typo
- `check-explain-wave1.wave1_tree` plus the suite and `--reship-seed` inside that tree
- `check-explainer-delivery.py` 0, `check-docs.py` 0, `check-sweep-growth.py` 0

VERDICT: NOT CONVERGED
