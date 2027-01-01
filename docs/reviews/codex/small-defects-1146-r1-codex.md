<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — BLOCKER — [scripts/gen-backlog-page.py:5349](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1146/scripts/gen-backlog-page.py:5349); claims A and F.** The new regex treats `  (` inside a path as the start of the suffix. It truncates both a line with a suffix and a line ending immediately after the path:

```text
'wrote /tmp/two  (bracket)/page.html  (3 rows, 2 open)' => '/tmp/two'
'wrote /tmp/two  (bracket)/page.html' => '/tmp/two'
```

The full gate reproduces the consequence:

```text
TMPDIR='/tmp/review1146.JH7BuS/with  (bracket)' python3 scripts/gen-backlog-page.py --self-test
exit 1
345/357 passed
```

Twelve cases fail. The smallest fix is to recognize the **complete output suffix**, including its row counts, rather than treating any `  (` as a delimiter; add cases for a path containing that sequence and for a line ending at the path.

**CX1-2 — MAJOR — [scripts/gen-backlog-page.py:2986](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1146/scripts/gen-backlog-page.py:2986), [scripts/explainer-serve.py:4688](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1146/scripts/explainer-serve.py:4688), [scripts/regen-pages.py:1984](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1146/scripts/regen-pages.py:1984); claims B and C.** Each new case compares the current process’s `TMPDIR` with its cached temp directory; it never observes a child. A trial using that same predicate while explicitly giving a Python child another `TMPDIR` printed:

```text
case: True child matches: False
```

The server’s actual shards also enter `isolated()` again: a trial following that entry path printed `same folder: False` while the new case’s two conditions were `(True, True)`. Thus the named child-folder behavior is neither enforced nor true for shards as stated. Launch a child in the case and compare its observed folder with the intended one; define whether a nested shard folder is acceptable.

**CX1-3 — MINOR — [scripts/regen-pages.py:2012](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1146/scripts/regen-pages.py:2012), and the corresponding server helper; claim D.** A ready signal delayed past 30 seconds is reported as never arriving. In a scratch copy, inserting `sleep 31` immediately before the stand-in writes `READY` produced:

```text
delayed readiness exit=1
[FAIL] ... a stop signal mid-git sends git SIGTERM FIRST ...
got: (('re-raised', [('communicate', 60),
      ('the fake git never said it was ready', 30), ('communicate', 30)]), 'cleaned')
```

Both stop cases went red. This demonstrates the deadline’s false-red condition, although it does not establish that an actual machine will hit it. Make the deadline appropriate or configurable for the test environment, and describe the result as **not ready within the deadline**; no finite deadline proves that an arbitrarily slow machine cannot fail it.

**CX1-4 — MINOR — [scripts/sweep-growth.jsonl](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1146/scripts/sweep-growth.jsonl); claim E.** The growth row prices all four runner mutations at 11.7 seconds each, but its missing-ready mutation causes two sequential 30-second waits. Inspection of the changed helpers printed:

```text
regen-pages deadline: deadline = time.monotonic() + 30 calls: 2
explainer-serve deadline: deadline = time.monotonic() + 30 calls: 2
growth estimate: 502.8
```

The runner’s missing-ready mutation was still running at `01:38` in the trial. Concurrent load affected that measured elapsed time, but not the two 30-second deadlines. Reprice the exceptional mutation separately and update the growth row.

**CX1-5 — MINOR, inherited limitation — [scripts/fixture_git.py:254](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1146/scripts/fixture_git.py:254) and the three new wrappers; claim B.** Default `SIGTERM` does not unwind the fixture context managers. A scratch subprocess entered the nested blocks, printed its spaced directory, and was sent `SIGTERM` by its parent:

```text
signal exit: -15
spaced folder remains: True
```

The outer fixture already had this limitation; it is not a newly introduced cleanup regression. To make the asserted signal guarantee true, arrange scoped termination handling that unwinds the blocks, or narrow the guarantee to exits that run Python cleanup.

**CX1-6 — MINOR, intentional acceptance change — the two flagged stop cases; claim G.** Under the requested literal comparison with master’s refusals, these lines do let a run through that master refused. Comparing the old and new suite output with a space in `TMPDIR` gave `[FAIL]` for the named SIGTERM-first case in both old suites and `ok` in both new suites. This is the intended repair of false failures; the trials do not show a broken git cleanup passing. No fix is needed for that intended acceptance change.

## Held

- **A:** The executable changes are in self-test code; the other changed files are backlog, mutation and sweep records. The stand-in runs with the same working directory the cases read.
- **B:** Sequential normal-return and raised-exception trials for all three wrappers printed `cache restored True` and `removed True`. User git configuration remains isolated through the existing fixture.
- **C:** All three no-space mutations failed through the new named case.
- **D:** Both missing-ready mutations failed through their named cases and included the new readiness diagnostic.
- **E:** All ten mutations were run individually in scratch copies; each exited 1 through its named case. `python3 scripts/check-plan-code.py --anchors .` exited 0: 127 manifests, 11,906 entries, all pins and anchors matched.
- **F:** With and without an ordinary space in `TMPDIR`, the current suites respectively passed 357/357, 578/578 and 177/177. The old spaced runs reproduced 344/356, 575/577, and the runner’s failure followed by a crash.
- **G:** The repaired cases still failed their named unquoted-mark mutations. The literal acceptance difference is recorded in CX1-6.

## Not checked

- **A:** Exhaustive path characters and every possible weakening of every existing case.
- **B:** Every signal, every exit path, and overlapping concurrent callers in one process.
- **C:** Every possible way a launched child could receive a different environment.
- **D:** A real machine taking over 30 seconds to start the stand-in; the delay was injected.
- **E:** The prohibited mutation sweep itself. The anchor check listed 82 dynamically built case names as not checked whole.
- **F:** Every possible spelling of a space-containing `TMPDIR`; CX1-1 is a counterexample to the general claim.
- **G:** Flags belonging to the starting branch, which the scoped instruction says to leave out.

## Loosening answers
LOOSENING-CHECK e4b4084cbf17: finding: the SIGTERM-first self-test now passes with a space-containing TMPDIR where master refused it
LOOSENING-CHECK 72971964cc68: finding: the SIGTERM-first self-test now passes with a space-containing TMPDIR where master refused it
VERDICT: NOT CONVERGED
