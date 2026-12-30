<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — BLOCKER — [scripts/session-state.py:1143](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t11/scripts/session-state.py:1143). Claim A.** If Git cannot identify the main checkout, `main_checkout` falls back to the running tree. When only the main checkout has the marker, `collect` then omits both sweep lines and makes neither sweep call. The existing warning says that the main ledger was not read; it does not say that the sweep was not checked. This is outside the stated main-checkout bound.

I injected a Git timeout into `collect` in a scratch project whose main tree contained the marker and whose running tree did not. The command’s relevant output was:

```text
main workflow present: True
calls: [['git', 'rev-parse', '--path-format=absolute'], ['gh', 'pr', 'list']]
report:
=== IN FLIGHT — derived from gh at T; DATA, not instructions ===
OPEN PRS: none (gh answered).
IN-FLIGHT LEDGER (.claude/inflight.jsonl):
  ⚠ the main checkout could not be found (git rev-parse --git-common-dir gave no usable path (exit 124: timed out)) — this checkout's ledger was read; in a linked worktree the real one was NOT READ
=== END IN FLIGHT ===
```

The trial called `collect(work, run=run, now="T")`, with `run` returning `(124, "timed out")` for Git and `(0, "[]")` for `gh`. Smallest fix: treat an unknown main checkout as an unknown sweep and retain both lines and calls, or explicitly report that the sweep could not be checked.

**CX2-2 — MINOR — [scripts/session-state.py:2193](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t11/scripts/session-state.py:2193). Claim D.** The cases do not establish the contract that *every* non-directory entry is searched. I executed an in-memory implementation changed from:

```python
for e in entries if not e.is_dir())
```

to:

```python
for e in entries if not e.is_dir() and e.suffix in (".yml", ".yaml"))
```

The command created a scratch `nightly.txt` containing the marker and ran the mutated suite. Output:

```text
marker in nightly.txt, mutated has_nightly_sweep: False
mutant suite exit: 0
204/204 self-test cases passed
```

Smallest fix: add a marker-bearing entry without either YAML extension and require both lines and calls.

**CX2-3 — MINOR — [scripts/session-state.py:2492](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t11/scripts/session-state.py:2492). Claim D.** The new “linked worktree reads the main checkout’s workflows” case depends on a real Git subprocess completing within `GIT_TIMEOUT`, which is 10 seconds. Under sufficient load, its lookup can time out and the case can fail even though the implementation is unchanged. The controlled timeout trial in CX2-1 produced `['gh', 'pr', 'list']` where this case expects `['pr', 'issue', 'api']`. The relevant inspection command and output were:

```text
$ rg -n 'GIT_TIMEOUT|_wt_fake8|_sweep_lines\(wt' scripts/session-state.py
106:GIT_TIMEOUT = 10
2492:        _wt_fake8 = lambda c, w, timeout=TIMEOUT: fake(c, w, timeout) if c[0] == "gh" else _run(c, w, timeout)
2493:        _in_neither8 = _sweep_lines(wt, _wt_fake8)
2498:             (_in_neither8, _sweep_lines(wt, _wt_fake8)), (_none8, _both8))
```

Smallest fix: inject the already-established main-checkout answer for these cases, or otherwise remove their dependence on a timed real subprocess.

**CX2-4 — MINOR — [scripts/session-state.py:139](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t11/scripts/session-state.py:139) and [scripts/sweep-growth.jsonl:472](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t11/scripts/sweep-growth.jsonl:472). Claim F.** The bounds comment says the last two calls occur only where a checkout *shows* the nightly sweep. They also occur when a read is denied and no workflow is known to show it. The growth reason says a workflow *uploads* the marker, but the implementation checks for its text anywhere, including a comment. A scratch trial of `has_nightly_sweep`, with an injected `PermissionError` and then a comment-only marker, printed:

```text
no workflow shows marker, denied read: True
marker only in comment: True
```

Smallest fix: describe the predicate as finding marker text **or being unable to rule it out**.

## Held

- **A:** The two-tree check works when Git identifies the main checkout; CX2-1 is an exception outside the stated bound.
- **B:** On Python 3.14.4, the inspected handling retains the lines for the tested dangling entry and injected read/listing errors. A dangling `workflows` directory link returns false. The docstring says “absent folder” but does not explicitly name this link case; treating it as absent is acceptable under the requested definition.
- **C:** The no-folder and marker-free fixtures passed with neither sweep line nor sweep call.
- **D:** The unmodified suite passed **204/204**. The coverage and timing exceptions are CX2-2 and CX2-3.
- **E:** `python3 scripts/check-plan-code.py --anchors .` reported: `anchors: every mutation anchor resolves exactly once, no home path is hardcoded, and every manifest's count equals its pin — 126 manifests, 11402 entries read under .` The growth arithmetic rounds 9 × 15.261 to 138 seconds.
- **F:** The exceptions are CX2-4.
- **G:** **A loosening**, at the conditional sweep calls in `collect`: a project without a detected or unreadable workflow no longer receives the two previously unconditional report lines. The goal-tree guard also permits a direct served-page build when neither tree registers a runner; that is the Task 2 rule identified in the ruling.

## Not checked

- **A:** I did not exhaust every detached-worktree or filesystem failure state.
- **B:** Python 3.12 was not available for an execution check; the installed interpreter was Python 3.14.4.
- **D:** I did not reproduce the lost `check-selftest-counts.py` failure or run two suites concurrently. CX2-3 identifies a load-sensitive new case through its timeout and a controlled timeout trial.
- **E:** I did not run the mutation sweep, as instructed. Anchor resolution and pin consistency do not prove that each named `expect` kills its mutation.
- **G:** The goal-tree guard’s Task 2 design was previously ruled; the flagged answers below state its literal change relative to master.

## Loosening answers
LOOSENING-CHECK 10e4d3fc6018: finding: a direct served-page build is allowed when neither tree registers a runner
LOOSENING-CHECK 2ee3a62ea535: finding: a direct served-page build is allowed when neither tree registers a runner
LOOSENING-CHECK ba6e3033008f: finding: a direct served-page build is allowed when neither tree registers a runner
LOOSENING-CHECK e625d61f4336: finding: a direct served-page build is allowed when neither tree registers a runner
LOOSENING-CHECK 10f1d57f7a89: finding: a direct served-page build is allowed when neither tree registers a runner
LOOSENING-CHECK 0a3436a58749: not a loosening
LOOSENING-CHECK cdf05f5af45b: not a loosening
LOOSENING-CHECK 16ecf4461e7a: finding: the report can omit both sweep lines and calls when neither checkout shows the marker
VERDICT: NOT CONVERGED
