# Architecture review (Phase 6) — who decides that a suite "ended early" (backlog #977, branch `fix-977-setup-raise`)

Convened 2026-12-17 by round 3 of `fix-977-setup-raise`
(`docs/reviews/coordinator/fix-977-setup-raise-r3-coordinator.md`): rounds 2 and 3 each carry a finding caused by
the fold before it, in the component `ended-early-reporter`. Subject: `isolated()`, `_reports_a_raise`, `_DEPTH`,
`ended_early`, `_Unbuilt` and `setup` in `scripts/fixture_git.py` at `f0b62c99d`, and the other reporter,
`suite_stop._collect` (`scripts/suite_stop.py:170-188`). Nothing was implemented here: this document names the
change, and a fold makes it. No ADR is reopened. Of the 17 files in `docs/adr/`, only ADR-0014 (a guard's `main()`
is driven by its self-test) touches suites, and it does not decide who reports an early end; `CONTEXT.md` has no
term for it.

`python3 scripts/check-review-decision.py` at this head, run for this review:

```
ARCHITECTURE_REVIEW — thrashing: 'ended-early-reporter' carried fix-induced findings in r2 and r3
  scope-rank: NO LEAD — 2 components tied at 3 appearance(s) — first place is the tie-break, not evidence
              tied: ended-early-reporter, setup-stand-in
              ranking: ended-early-reporter > setup-stand-in
```

The ranker reports a tie, so both components are examined below.

## Verdict

**`ended-early-reporter`: thrashing, in one narrow part of it. `setup-stand-in`: a prose floor.**

The reporter makes two guesses at run time, and every fix-induced finding after round 1 that is not about message
formatting came from one of them:

1. **"Am I the suite's top level?"** It answers with a process-wide counter (`_DEPTH`, `fixture_git.py:117`,
   stored in `sys.__dict__`).
2. **"Is this exception a real failure?"** It answers with a list of exempt exception types
   (`fixture_git.py:129`).

Both guesses exist because `isolated()` has two kinds of caller that share one name: the dispatch of a suite, and a
block inside a case. A redesign that separates the two by NAME removes both guesses. It is small (2 files plus the
mutation manifest), it deletes more than it adds, and a prototype of it was run for this review (below).

## Question 1 — thrashing or prose floor, finding by finding

Source: the three coordinator documents and the halves they link.

| Round, id | Finding | Caused by | Which part | Reading |
|---|---|---|---|---|
| r1 XH1 | `except Exception` let `sys.exit(0)` end a suite silently with rc 0 | the original design | exception set | a real defect, the row's own FAILS IF |
| r1 XM2 | an exception whose `__str__` raises replaced the report | the original design | formatting | real, small |
| r1 XM3 | a multi-line message forged a second `[FAIL]` name | the original design | formatting | real, small |
| r1 CL1, CL3 | the location names a wrapper; two reporters | the original design | filed as backlog #991 and #992 | not fix-induced |
| r2 XH1 | the r1 format guard caught `Exception` only, so a `__str__` raising `SystemExit(0)` exited 0 | r1's fix of XM2 | formatting | **an incomplete fix**: r1 widened one catch to `BaseException` and wrote the new catch beside it narrow. Closed in r2; r3 probed it again (a `KeyboardInterrupt` inside `__str__`) and found nothing |
| r2 XL3 | a generator closed by its caller got a false `[FAIL]` | r1's fix of XH1 (the widening to `BaseException` made `GeneratorExit` reportable) | exception set, guess 2 | **thrash**: the fix created it |
| r3 CL2 | a plain body raising `GeneratorExit` is unreported (rc 1) | r2's fix of XL3 (the exemption) | exception set, guess 2 | **thrash**: the fix created it. The reviewer's proposed cure is a third distinction (is the entering frame a generator?) |
| r3 CL3 | a generator suspended inside `isolated()` holds the depth up, so the real outermost block reports nothing (rc 1) | the original counter, brought into scope by r2's generator case | top level, guess 1 | recorded `fix_induced: false`; same root. The reviewer's proposed cures are thread-local state, a context variable, or frame inspection |

So the chain is `Exception` → `BaseException` → `GeneratorExit` falsely reported → `GeneratorExit` exempt →
`GeneratorExit` falsely silent. Each step is the previous step's fix. That is the thrashing shape. Two things
qualify it:

- **Severity fell every round**: HIGH (rc 0), HIGH (rc 0), then LOW and LOW with rc 1 and no live suite affected.
  The r3 half probed five exit paths and found none that exits 0
  (`docs/reviews/claude/fix-977-setup-raise-r3-claude.md`, question 1).
- **The formatting findings are not part of it.** They converged in two rounds and belong to any reporter that
  prints a message.

**`setup-stand-in`** (r1 CM2, r2 XM2, r3 CL1). `_Unbuilt.__eq__` went from raising, to answering False, back to
raising. That is one oscillation between two reviewers who wanted opposite things, and the coordinator settled it
in r2 with a written reason (`fixture_git.py:181-185`: any answer a comparison gives can be the one a case wanted).
The r3 finding is a docstring that claimed too much. `is` and `isinstance` cannot be intercepted in Python, so no
redesign of a stand-in VALUE closes it, and the suite is red anyway because `setup: <name>` has already failed by
name. `setup()` has one caller file (`grep -ln "fixture_git.setup(" scripts/*.py` → `scripts/backlog_status.py`).
This is a prose floor: leave it.

## Question 2 — can a redesign remove the class?

### What is already true and not used

`check-fixture-git-isolation.py` already holds every dispatched suite entry to one closed shape. Its rule 2
(`check-fixture-git-isolation.py:39-44`, enforced by `_entry_block`, `:237-246`): every entry is a plain,
undecorated, synchronous module-level `def` whose body is exactly ONE `with fixture_git.isolated():` with one item
and NO arguments.

So "this block is the top level of a suite" is a static fact about the dispatch, checked on every PR. The reporter
re-derives the same fact at run time with a counter, because blocks inside cases call the same function.

Measured with an `ast` scan over `scripts/*.py`
(`/Users/kujinlee/.claude-tmp/claude-501/s/810838017353/scratchpad/fix-977/p6_scan.py` and
`/Users/kujinlee/.claude-tmp/claude-501/s/810838017353/scratchpad/fix-977/p6_scan2.py`):

```
with-isolated statements: 138
dispatch-shaped (top-level def, body is one `return`): 123 in 122 files
other: 15
yield lexically inside a with-isolated body: []
```

Of the 15 "other", two are dispatches with a longer body (`check-explainer-inventory.py:282`,
`check-publishability.py:1401`). That leaves **13 blocks that are not a suite's dispatch, in 2 files**: 12 in
`fixture_git.py`'s own suite (`:463` to `:795`) and 1 in `check-explain-wave1.py:1295` (`accept_main`). No file
outside `scripts/*.py` names `fixture_git.isolated` (`git grep -lE "fixture_git\.isolated|import isolated" --
'*.py' '*.sh' '*.yml' ':!scripts/*.py'` → no output), and nothing passes `isolated` as a value.

### Shape (a) — the suite RUNNER owns it, one reporter in `suite_stop` — rejected

| | |
|---|---|
| Removes | the counter, the generator interaction, and backlog #992's two reporters |
| Costs | all 123 dispatches change from a `with` block to a call, in 122 files. `check-fixture-git-isolation.py` rule 2 names the `with fixture_git.isolated():` statement as the ONLY accepted entry body, so that guard's closed shape must be redesigned too (it is itself the product of a Phase 6 review, `architecture-review-2026-10-27-fixture-guard.md`) |
| New risk | a load edge: `fixture_git.py` ships in the explain-wave-1 subset and `suite_stop.py` does not (`fixture_git.py:108-110`), and `suite_stop` imports `fixture_git` (`suite_stop.py:172`), so the owner cannot be `suite_stop` without widening what ships. A 122-file mechanical edit also moves mutation anchors in every manifest that binds near a dispatch |

Only 4 files use `suite_stop.run` today (`grep -lE "suite_stop\.run\(" scripts/*.py | wc -l` → 4). Making it the
route for all 122 is a migration, not a fix.

`suite_stop._collect` is still useful as evidence. It is a plain function that calls the body once, and it has
no counter and no exempt type (`suite_stop.py:181-188`). None of this branch's findings applies to it. The shape
works; the cost is in moving 122 suites onto it.

### Shape (b) — keep the context manager, find "outermost" by inspecting frames — rejected

The r3 half offered this for CL3, and a generator-frame test for CL2. Each replaces one run-time guess with a
subtler one (frames seen through `contextlib`, async generators, a coroutine's `close`). That is one more step of
the chain in Question 1.

### Shape (c) — `sys.excepthook` — rejected

An uncaught exception reaching the interpreter is by definition one no case caught, so a hook needs no counter and
no exemption. But `SystemExit` never reaches `sys.excepthook`, and `sys.exit(0)` between two cases is the HIGH of
round 1. It would need a second mechanism (an `atexit` hook, where `suite_stop` already calls `os._exit`,
`suite_stop.py:220-225`). Two process-wide mechanisms for one.

### Shape (d) — the dispatch owns the report, by NAME — recommended

`isolated()` is the dispatch block and ALWAYS reports. The environment half, which already exists as the private
`_environment(**extra)` (`fixture_git.py:223`), becomes the public name for a block inside a case or inside a
command that is not a suite. The 13 non-dispatch blocks move to it.

| | |
|---|---|
| Removes | `_DEPTH` and its `sys.__dict__` storage (guess 1); the `GeneratorExit` exemption (guess 2); both r3 stated bounds (`fixture_git.py:118-121`); r3 CL2 and CL3 as behaviours, not as bounds |
| Costs | 13 call sites in 2 files; 5 of the 50 entries in `scripts/mutations/fixture_git.json` name `_DEPTH` or `GeneratorExit` and are rewritten or dropped; the two cases about nesting and generator closure are rewritten. The 123 dispatches and `check-fixture-git-isolation.py` do not change |
| New risk | a FUTURE block inside a case that calls `isolated()` instead of the environment name, and raises through it on purpose, prints a stray `[FAIL]` line. That is a false failure, seen at once by whoever wrote the case. Today's failure in the same position is a missing report. The direction of the error flips from silent to loud |
| Does not remove | the formatting guards (any reporter needs them); the `KeyboardInterrupt` exemption (a decision, stable since r1); the `SystemExit(0)` → `SystemExit(1)` rule; backlog #991 and #992 |

**It was prototyped for this review**, on a copy of `scripts/` under
`/Users/kujinlee/.claude-tmp/claude-501/s/810838017353/scratchpad/fix-977/p6proto/` (the worktree was not
edited). `_reports_a_raise` lost the counter and the `GeneratorExit` exemption; `_environment` was renamed
`environment`.

| Probe | Branch head `f0b62c99d` | Prototype |
|---|---|---|
| r3 CL2: a plain body raises `GeneratorExit` between cases | `ok one`, no `[FAIL]`, rc 1 | `[FAIL] the suite ended early: … got RAISED GeneratorExit: real failure in setup at probe_cl2.py:7 in _self_test_body`, rc 1 |
| r3 CL3: a generator suspended inside the block, then the suite's setup raises `KeyError` | `ok one`, no `[FAIL]`, rc 1 | `[FAIL] the suite ended early: … got RAISED KeyError: 'missing' at probe_cl3.py:11 in _self_test_body`, rc 1 |
| r2 XL3: a generator in the environment block, closed by its caller | (exempt) `closed`, rc 0 | `closed`, no `[FAIL]`, rc 0 |
| `fixture_git.py --self-test`, its 12 nested blocks NOT yet moved | 81/81 | 79/81, with 4 stray ended-early lines from the nested blocks at `:487` and `:575`. This is the migration's size in that suite: the blocks that raise through on purpose, and the two cases that assert the old rule |

### A live effect of the current design that no round reported

`check-explain-wave1.py:1295` calls `isolated(HOME=…)` from `accept_main`, which is a command (`--acceptance`),
not a suite. Run as a command it is the outermost block, so on this branch a raise inside it is labelled as a
suite's. Probe (synthetic, same shape, against the branch head):

```
  [FAIL] the suite ended early: a raise outside any case: got RAISED RuntimeError: the acceptance run broke
rc=1
```

The rc is right and the wording is wrong. Shape (d) fixes it by moving that one site to the environment name.

## Question 3 — recommendation: **B**, the redesign named "the dispatch owns the report", on this branch

Why B and not C (merge, file the redesign): the change is small and mostly deletion, the branch is the only place
the counter and the exemption exist (they are not on master), and merging first would ship two stated bounds and a
mislabelled command that the next branch then removes. Why not A: A keeps a process-wide counter on `sys` whose
known failure is silence.

Tasks, in order:

1. **`scripts/fixture_git.py`, the mechanism.** Publish the environment half under a public name (`environment`
   in the prototype). `_reports_a_raise` reports every `BaseException` except `KeyboardInterrupt`, with no depth
   test. Delete `_DEPTH`, the `GeneratorExit` exemption and the r3 bounds comment. The `isolated()` docstring
   states the dependency in one sentence: the block is a suite's top level because
   `check-fixture-git-isolation.py` rule 2 makes it the whole body of a dispatched entry; a block anywhere else
   uses the environment name.
2. **`scripts/fixture_git.py`, its own suite.** Move the 12 nested blocks to the environment name. Rewrite the
   nested case (the environment block prints nothing and propagates) and the closed-generator case (same block).
   Add three cases, each from a probe above: a plain body raising `GeneratorExit` IS reported; a generator
   suspended in an environment block does not silence the dispatch; an `isolated()` nested inside a case DOES
   print (the loud misuse, asserted so it cannot drift back to silent). Update the declared count.
3. **`scripts/check-explain-wave1.py:1295`.** Move `accept_main` to the environment name, keeping `HOME=`. No
   manifest in `scripts/mutations/` anchors on `isolated(HOME` (`grep -ln "isolated(HOME" scripts/mutations/*.json`
   → no output); run the all-manifest anchor resolve anyway.
4. **`scripts/mutations/fixture_git.json`.** Of the 5 entries naming `_DEPTH` or `GeneratorExit`: drop "the depth
   is per module object" and "GeneratorExit is not exempt"; re-anchor the other three; add one per new case. Update
   the pin in `expected_mutations.py` and the line in `sweep-growth.jsonl`.
5. **`docs/backlog.md`.** Row #977 says "a nested block stays silent (the depth is per process, not per module
   object)": replace with the new rule. Row #992: add the difference this review found (item 3 under Question 4).
6. **One review round** on the fold. It is the 4th bug hunt, so the round cap applies: findings are filed unless a
   BLOCKER.

Not on this branch: a rule in `check-fixture-git-isolation.py` refusing `isolated()` outside an entry. The misuse
is loud without it; file it only if it happens.

**FAILS IF** (the gate for the redesign): after the fold, `grep -n "_DEPTH\|GeneratorExit" scripts/fixture_git.py`
finds a line outside the suite's own cases, or the CL2 or CL3 probe above prints no `[FAIL]` line.

**Retreat, agreed before the round runs.** Abandon B, reset the code to `f0b62c99d` (converged, bounds stated),
merge that, and file the redesign as a backlog row, if the review round of the fold shows ANY of:

- a finding whose fix needs run-time state or an exception-type exemption put back into `_reports_a_raise` (a
  counter, a flag, frame inspection, a second exempt type);
- a suite other than `fixture_git.py`'s own, or a command other than `accept_main`, that prints a stray
  ended-early line or changes its rc. The scan above says there are none; it is lexical, and it did not run the
  122 suites;
- a finding of MEDIUM or above in `ended-early-reporter` that the fold caused.

Any one of these means the name split did not remove the class, and a third patch round is the thing this review
was convened to stop.

## Question 4 — what did we decide in this work that is not written down?

1. **The reporter depends on a guard it never names.** "The dispatch block is the top of a suite" is enforced by
   `check-fixture-git-isolation.py` rule 2. Neither file says the other relies on it. Task 1 writes it.
2. **"The rc is non-zero" was used as the severity rule.** Rounds 2 and 3 graded a missing `[FAIL]` line with rc 1
   as LOW and a missing line with rc 0 as HIGH. Row #977's FAILS IF is about the named line, not the rc. The rule
   "rc is the invariant, the line is a diagnostic" decided three dispositions and is stated only as a clause in the
   r3 bounds comment (`fixture_git.py:121`).
3. **The two reporters disagree on `KeyboardInterrupt`, and nobody chose that.** `suite_stop._collect` catches
   `BaseException` and counts a Ctrl-C as the failed case `suite body ended early: KeyboardInterrupt`
   (`suite_stop.py:187-188`); `fixture_git` exempts it as "the person at the terminal" (`fixture_git.py:101`).
   Backlog #992 lists the wording and the counting, not this.
4. **`isolated()` gained a second meaning for callers that are not suites.** Before this branch it meant "an
   isolated environment". Now it also means "and I am a suite". `accept_main` was given that meaning by default.
5. **A process-wide value was stored on the `sys` module** (`sys.__dict__.setdefault(...)`, `fixture_git.py:117`)
   to survive a script being both `__main__` and an import. No rule here allows or forbids that; shape (d) deletes
   the one instance.
6. **What the ended-early line does for the mutation harness was not stated.** The line gives a mutant that ends a
   suite early a `[FAIL]` name, but the name is `the suite ended early…`, not the case the manifest entry names.
   Whether such a mutant now counts as killed-and-attributed, or killed-and-unattributed with a visible reason, is
   not said in row #977 or in `isolated()`'s docstring, and this review did not run it. `check-plan-code.py` and
   `check-selftest-counts.py` contain no reference to the phrase
   (`grep -n "ended early\|ENDED_EARLY" scripts/check-plan-code.py scripts/check-selftest-counts.py` → no output).

## What this review did not do

- It did not run the 122 suites against the prototype; the claim that only two files have non-dispatch blocks
  rests on the `ast` scan.
- It did not run any mutation, scoped or full.
- It did not edit code, commit, push or touch GitHub. The only file written in the worktree is this document.
