<!-- codex-review: model=gpt-6.1-terra -->

## Findings

**CX-1 — MAJOR — [scripts/check-selftest-counts.py:723](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1029-selftest-fail-lines/scripts/check-selftest-counts.py:723)**

Exact input: a red suite prints `[FAIL] fixture demonstration`, then `\x1b[31m[FAIL] actual failure\x1b[0m`, and exits 1. A NUL prefix on the second line has the same effect.

Master reports the suite as red and drops its output. The branch reports only the demonstration line: the ANSI- or NUL-prefixed actual failure is not recognized, and the earlier recognized line suppresses the tail. This leaves misleading evidence under the suite’s verdict.

Proposed fix: recognize markers after terminal control sequences and NULs, and retain a labelled tail when recognized lines might not account for the failure.

**CX-2 — MAJOR — [scripts/check-selftest-counts.py:543](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1029-selftest-fail-lines/scripts/check-selftest-counts.py:543)**

Exact input: a red suite writes `[FAIL] example\nprogress` to stdout, writes `[FAIL] actual stderr failure\n` to stderr, and exits 1.

Master reports the suite as red and drops both streams. The branch concatenates the streams without a separator, producing `progress[FAIL] actual stderr failure`. Because that is no longer a line-start marker and the example is recognized, the branch prints only `[FAIL] example`.

Proposed fix: process the streams as separate line sequences, including in the timeout path, before selecting evidence.

**CX-3 — MAJOR — [scripts/check-selftest-counts.py:1867](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1029-selftest-fail-lines/scripts/check-selftest-counts.py:1867)**

Exact input: in a temporary copy, change both `report()` loops to print only the first line of each verdict. This removes all new evidence from actual reports.

Master drops suite output. The modified branch also drops it, yet its self-test still passes **112/112**. The new evidence cases inspect `check_one()` results; they do not verify that `report()` emits the evidence. This affects the cases for ordinary red exits, timeout, surviving process group, signal, NOT RUN, markers, tail, and line limit.

Proposed fix: add an end-to-end case that runs a constructed red suite through `audit()` and `report()`, captures the printed report, and checks the suite name and evidence together.

**CX-4 — MINOR — [scripts/mutations/check-selftest-counts.json:1036](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1029-selftest-fail-lines/scripts/mutations/check-selftest-counts.json:1036)**

Exact input: apply each of the 16 new manifest edits individually in temporary copies and run the self-test. All 16 named expected cases went red, but seven edits made additional cases red:

- “a red suite’s output is dropped again”: 4 cases.
- “a timed-out suite shows nothing it printed”: 9.
- “a suite whose group may still be running shows nothing it printed”: 6.
- “no captured output is a silent nothing”: 13.
- “a marker in the middle of a line counts”: 2.
- “other markers’ lines are mixed in with the [FAIL] lines”: 2.
- “a suite that exits 0 has its output printed”: 2.

The other nine made exactly their one named case red. Master has none of these 16 new entries. Proposed fix: reconcile each entry’s attribution with all cases it actually makes red, or narrow the mutations and assertions if exactly one red case is required.

**CX-5 — MINOR — [scripts/check-selftest-counts.py:721](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1029-selftest-fail-lines/scripts/check-selftest-counts.py:721)**

Exact input: run a fault-injected copy of `fixture_git.py` with `PATH` containing `DEMO_SECRET_IN_PATH` and an unrelated environment variable `UNRELATED_SECRET=DEMO_SECRET_NOT_ALLOWLISTED`, forcing its environment-restoration comparison to fail. The resulting `[FAIL]` line contained the PATH marker in full; it did not contain the unrelated variable.

Master drops that line when the suite fails. The branch publishes it without a byte limit. The demonstrated exposure is conditional: `fixture_git.py` runs its suite inside `fixture_git.isolated()`, which retains its documented allowlist, including `PATH`, locale, user and interpreter variables, rather than arbitrary ambient variables. I found no explicit secret expression or step-level secret environment on the CI step that runs this check; that does not establish every possible runner environment or other suite’s output.

Proposed fix: redact sensitive environment values at their producer or before publishing evidence, and bound individual line length while preserving a clear truncation indication.

## Held

- `python3 scripts/check-selftest-counts.py --self-test` passed **112/112**; `python3 scripts/check-plan-code.py --anchors .` passed. The full mutation harness was not run.
- The exercised red, signal, timeout and NOT RUN verdicts retained their master classifications and exit-code behavior. No changed verdict or exit code was established.
- `check-plan-code.py`’s `parse_fail_names()` does parse an indented nested `[FAIL]` line as a case name. However, the current `check-selftest-counts.py --self-test` captures the relevant `report()` output, so I did not establish a live nested-attribution failure in that harness. `gates-for-pr.py` points to nested logs rather than forwarding their failure lines.
- The `LeftRunning` rewrite preserves the refusal to report a surviving process group as finished. The changed real-signal expectation adds evidence text while retaining the timeout verdict.

## Loosening answers
LOOSENING-CHECK e5f632575a29: not a loosening
LOOSENING-CHECK 26e5c83c94f1: not a loosening
VERDICT: NOT CONVERGED
