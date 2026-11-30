Reviewed head: 5cf0451a2300d50ca52d313554bc5d87d3182a02

# Explain wave 1 Task 2 (PR #666): code review round 1, Claude half

Subject: `git diff origin/master..HEAD` on `explain-w1-s2-serve-copy`, head 5cf0451a, base cf5b6eef.
Read: plan Task 2 (with its Global Constraints and FAILS IF), spec section 8 Q1-A1, and the PR body's stated departures.

## What I ran (all from the worktree, at head 5cf0451a)

| Check | Result |
|---|---|
| `python3 scripts/regen-pages.py --self-test` | rc 0, `123/123 self-test cases passed`, 23.5 s |
| `python3 scripts/explainer-serve.py --self-test` | rc 0, `self-test: 360/360 passed`, 89 s |
| `python3 scripts/check-explain-wave1.py --run` | rc 0; `get-root` MET (GET / 200, seed page listed); `closure-brief-compose` and `refresh-everything-present` MET; 10 NOT MET and 2 NOT RUN, none of them required |
| `python3 scripts/check-sweep-growth.py` | rc 0, growth 736.8 s against the 737 s row |
| All-manifest anchor resolve (every `scripts/mutations/*.json` entry, `src.count(anchor) == 1`) | 6986 entries, 0 unresolved |
| `python3 scripts/check-fixture-variation.py` | `fixture variation OK` |
| `check-shipping-sets.py --map` / `--closure` | 0 gaps / 0 gaps |
| Moved text against its source (AST, each of the 16 definitions and 15 constants, after `ROOT`->`REPO` and `_IN_SUITE`->`_COPY_IN_SUITE`) | identical, except `_inside_suite_tmp`'s docstring, which the plan allows |
| Top-level name collisions in `explainer-serve.py` | none (no name is defined twice) |
| Manifest move: the 17 entries removed from `regen-pages.json` against the 17 appended to `explainer-serve.json` | same names; edits identical after the flag rename; 15 of 17 `expect`s identical, 2 renamed to new server case names that exist; the 57 kept runner entries are byte-identical to master's; no duplicate names in either manifest |
| Mutants run by hand, each on an rsync COPY of the tree with no `.git` | (1) the re-bound server entry `globals()["_COPY_IN_SUITE"] = False`: 5 cases red, including its `expect`. (2) R3-F3 unbounded drain: its `expect` case red. (3) the lock never taken: its `expect` case red. (4) the runner's new line `_server()._COPY_IN_SUITE = True` replaced by `pass`: 5 runner cases red (see MINOR 1) |

On the review's specific questions:

1. **Behaviour preserved.** Every moved name is bound eagerly, so `except CannotRun` in the runner catches the
   server's class. `_HELD_FDS` is the same list object, so `launch`'s `pass_fds` still sees the held lock. The lock
   path is the same `LOCK_REL`, and so are the git argv and the message strings (AST-identical). `REPO` in the server
   is `SCRIPTS.parent`, the same directory as the runner's `ROOT`. Loading the server at import has no side effects
   on disk. It reads environment variables, does `sys.path.insert` and imports `ask_answerer`, `page_chrome` and
   `page_markup`, in 0.145 s. A failed load is a separate matter (MINOR 2).
2. **Flag leakage.** The flags are set only inside each suite's body, on the module of that process. A real run is a
   separate process, and so is any subprocess a case starts, and each loads a fresh module with both flags `False`.
   I found no path from a suite into a real run, or from a real run into a suite.
3. **Mutations.** All anchors resolve. No entry was dropped or duplicated, and the pins match: 146 -> 163 and
   74 -> 57. The server's `_suite_owns` entry needed a longer anchor, because its last line now also appears in
   `_inside_suite_tmp`. It was lengthened correctly, and the new anchor is unique.
4. **The departures.** The harness runs a mutant against the suite of the file the mutant edits ("a manifest entry
   runs its own script's suite"). So every entry anchored in moved code had to move, and there are 17 of them,
   not 6. The plan's count was an undercount, and the "+2" clause of its FAILS IF could not hold once the cases
   were copied rather than moved. In spirit the FAILS IF holds: the moved text is unchanged (verified above), both
   suites are green, behaviour 6's bound is in place, and `get-root` is in CI's `--require`. The spec (Q1-A1)
   leaves the count open ("mutation anchors move in two manifests"). `REMOTE`/`BRANCH` have to move: the moved
   `fetch_master` and `move_serve_copy` read them. The plan's enumeration missed them because it counted one tuple
   assignment as nothing.
5. **Suites and gates.** All were run; see the table.

## Findings

**MINOR 1: the runner's new arming line has no mutation entry.** At `scripts/regen-pages.py:641`,
`_server()._COPY_IN_SUITE = True` is new code that carries the runner suite's safety guarantee: the moved writers
refuse paths outside the suite. Nothing in `scripts/mutations/regen-pages.json` mutates it. The server's equivalent
line is pinned (the re-bound "the suite does not arm..." entry). Evidence: I replaced the line with `pass` on a copy,
and the runner suite went 117/122 with 5 `[FAIL]`s, among them "⭐ #627 r2 (Codex M2): EVERY writer refuses a
destination outside the suite's temp dir, and none is made". So an entry would be killed, but none is registered.
Fix: add a `regen-pages.json` entry that edits that line to `_server()._COPY_IN_SUITE = False`, expecting the
EVERY-writer case. Bump the pin to 58 and add a `sweep-growth.jsonl` row (about 12 s at the runner's row).

**MINOR 2: an eager load widens the runner's failure surface, and the change is not stated anywhere.** At
`scripts/regen-pages.py:136-180`, the binding block calls `_server()` at module import. Before this change, the
runner loaded the server only inside `regenerable()`. Now the runner cannot start if `explainer-serve.py`, or any of
its three imports (`ask_answerer`, `page_chrome`, `page_markup`), fails at import. That covers the on-merge hook,
`--all` and `--page`. It dies with a bare traceback before any `CannotRun` handling, so the stated "every caller
SAYS so" contract does not cover it. This is plan-sanctioned (the plan chose eager binding), so it is not a defect in
the move. But it is a new coupling, and neither the runner's docstring nor the PR body says so. Fix: one line in the
runner's module docstring (and the PR body) naming the dependency. Optionally, wrap the first `_server()` load so
that a failure prints a named `CANNOT RUN: explainer-serve.py did not load (<exc>)` and exits with the runner's
CANNOT RUN code.

**NIT 3: behaviour 4(a)'s "outside" leg does not use a checkout outside the suite's directory.** In
`scripts/explainer-serve.py`, `_flags_independent` (about lines 3025-3045), the checkout `t/co` is always inside the
real `fixture-tmp-*` dir. The no-fetcher leg comes from pointing `tempfile.tempdir` at `t`, whose basename is not
`fixture-tmp-*`, so `_suite_owns` refuses on the basename clause. The containment clause is never reached. The plan's
trigger is "serve_state over a checkout outside the suite's directory". The case still proves the property it is
named for: with the copy flag off, the fetcher guard still refuses. But it witnesses a different clause from the one
described. Fix: keep `tempfile.tempdir = real_td` and use a checkout made outside `real_td` (for example
`os.path.dirname(real_td)/...`), which is what leg (b) already does for `_suite_may_write`.

**NIT 4: cases were copied, not moved, and two copies were renamed.** The plan says the named cases "move to the
server's suite under the same names". Instead the runner keeps its originals, and the server gains 17 copies. Two
`expect`s point at new server case names ("R3-F2 ... is dropped by _env ...", and "move_serve_copy MOVES the serve
copy ..."). This is a documented departure, and keeping the runner's cases does test the bound names. The cost is
two copies of the same assertions to maintain, and only the server's copies are mutation-witnessed now. Fix: none
required. Optionally, say in the PR body which of the runner's cases are now exercise-only for the moved code.

**NIT 5: `regenerable()` still loads a SECOND, separate instance of the server.** At `scripts/regen-pages.py:352-357`
it runs `spec_from_file_location("_explainer_serve", ...)` next to `_server()`'s `_explainer_serve_mechanism`. That
puts two `CannotRun` classes, two `_HELD_FDS` lists and two `_COPY_IN_SUITE` flags in one process. It is harmless
today, because `regenerable()` reads only `REGENERABLE`, and Task 3 moves the table. Fix: `return
dict(_server().REGENERABLE)`, or leave it for Task 3.

VERDICT: CONVERGED
