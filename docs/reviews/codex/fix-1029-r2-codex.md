<!-- codex-review: model=gpt-6.1-terra -->

## Findings

**CX2-1 — MAJOR — [scripts/check-selftest-counts.py:738](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1029-selftest-fail-lines/scripts/check-selftest-counts.py:738)**

Exact suite output, followed by exit 1:

```text
[FAIL] case alpha
  ok: database actually corrupt
progress 0
...
progress 19
```

Running the command against this suite printed the `[FAIL]` marker and the last 15 progress lines, but omitted `ok: database actually corrupt`. The passing-case regex treats `ok:` as the start of a passing case, ending detail collection. The cause directly beneath the marker should appear in the report. The round 1 fold introduced this particular exclusion while fixing passing-case boundaries. Restrict passing-case detection to the actual passing-line formats, and cover this input through the printed report.

**CX2-2 — MAJOR — [scripts/check-selftest-counts.py:811](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1029-selftest-fail-lines/scripts/check-selftest-counts.py:811)**

Exact suite output, with a declared count of 81 and exit 0:

```text
[FAIL] actual case
  cause: lost data
80/80 passed
```

The command exited 1 for count drift but printed only the drift verdict; neither the marked line nor its cause appeared. A wrong-count ending should include the suite’s evidence and labelled stream tails. This omission remains after the round 1 fold; it also contradicts the stated coverage of wrong-count endings. Attach `evidence(out, err)` to count-drift and unreadable-count verdicts, and test the command’s printed output for both.

**CX2-3 — MAJOR — [scripts/check-selftest-counts.py:807](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1029-selftest-fail-lines/scripts/check-selftest-counts.py:807)**

Exact input from a suite declaring 81 cases and exiting 0:

```python
sys.stdout.write("80/80 passed")
sys.stderr.write("81/81 passed\n")
```

The branch accepted the suite and exited 0. Master refused it because the joined text contained no readable summary line. The branch now treats the stderr summary as the last count, masking the conflicting stdout count. This is broader than the stated exception for a count followed by a warning, and can falsely verify the declared count. The round 1 fold caused it. Parse streams separately and refuse conflicting summaries instead of choosing one by stream order.

**CX2-4 — MINOR — [scripts/check-selftest-counts.py:800](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1029-selftest-fail-lines/scripts/check-selftest-counts.py:800)**

Exact input:

```python
sys.stdout.write("1")
sys.stderr.write("2 cases NOT RUN\n")
sys.exit(4)
```

Master’s verdict says `12 cases NOT RUN`; the branch says `2 cases NOT RUN`. Both exit 2. The branch’s value reflects the separate stderr stream, but the claim that verdict text changes only for the stated count-parser exception is false. The round 1 fold caused the difference. Either document this additional deliberate correction or preserve the former wording if exact compatibility is required.

## Held

- CX-4’s round 1 disposition holds: `check-plan-code.py` requires each named `expect` case to resolve exactly once, and permits additional red cases.
- The self-test passed **125/125**; the anchor check passed with **9,879 entries**. The full mutation run was not performed.
- The review did not establish a hang, memory, invalid-UTF-8, or grandchild-pipe finding.

## Loosening answers
LOOSENING-CHECK e5f632575a29: not a loosening
LOOSENING-CHECK 57865488763f: finding: conflicting stdout and stderr count lines can now verify a suite that master refused
LOOSENING-CHECK 4fc60112da79: not a loosening
LOOSENING-CHECK 26e5c83c94f1: not a loosening
LOOSENING-CHECK a57f45f49f44: not a loosening
LOOSENING-CHECK 254b2bf20065: not a loosening
LOOSENING-CHECK 203159bdf6e4: not a loosening
VERDICT: NOT CONVERGED
