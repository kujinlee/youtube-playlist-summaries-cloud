<!-- codex-review: model=gpt-6.1-terra -->

### CX-1 — MAJOR: argument parsing can emit runner commands

**File and symbol:** [scripts/check-selftest-counts.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1033-report-gaps/scripts/check-selftest-counts.py:1085), `main`

**Input:**

```bash
python3 scripts/check-selftest-counts.py --bogus $'x\n::error::injected\n##[error]injected'
```

**What happens:** The command exits 2, but `argparse` prints the unrecognized argument verbatim. Its output contains both `::error::injected` and `##[error]injected` at the start of lines. The module docstring explicitly excludes `argparse` output from its report handling, but the requested claim covers arguments and refusal paths too.

**What should happen:** Argument errors should remain refusals without allowing argument text to become runner commands.

**Evidence:** Ran the input above with a temporary HOME and observed both command lines in captured stderr. This is MAJOR under the requested severity rule: the demonstrated source is an argument, not suite text.

## Held

- The required suites ran with a temporary HOME: `check-selftest-counts` **129/129**, `check-inventory` **391/391**, and `check-stalled-work` **376/376**, all exit 0.
- On a scratch copy, the mutation added by the last fix exited 1 and named the new print-site case as failing: **128/129**. It failed because the added `print` increased the recorded sites in `main`.

## Not checked

- I did not run all 27 partial `neutral` replacements, every branch-added mutation, or the full set of print-site forms. The green suites alone do not establish those claims.
- I did not independently exercise every documented inventory exit code and closed-stream combination, every evidence cut and count, or every changed behavioral statement.
- I did not observe GitHub’s runner or review the changes brought in by the later merge.

## Loosening answers
LOOSENING-CHECK d350ba689717: not a loosening
LOOSENING-CHECK 0201eaf3ab97: not a loosening
LOOSENING-CHECK 4a1f942984b0: not a loosening
LOOSENING-CHECK fbe75e869409: not a loosening
LOOSENING-CHECK 08f08bcc90fb: not a loosening
LOOSENING-CHECK 7a04cf604535: not a loosening
LOOSENING-CHECK cca3d065b937: not a loosening
LOOSENING-CHECK 1cd608941af8: not a loosening
LOOSENING-CHECK f295d2ca5c07: not a loosening
LOOSENING-CHECK d44f727b0c51: not a loosening
LOOSENING-CHECK e764398bf8bb: not a loosening
LOOSENING-CHECK 098e8e733e5e: not a loosening
LOOSENING-CHECK e5f632575a29: not a loosening
LOOSENING-CHECK 57865488763f: not a loosening
LOOSENING-CHECK 4f1c22f4bb12: not a loosening
LOOSENING-CHECK 21b5fcde0784: not a loosening
LOOSENING-CHECK d048bba635db: not a loosening
LOOSENING-CHECK d62cbf799a38: not a loosening
LOOSENING-CHECK 4fc60112da79: not a loosening
LOOSENING-CHECK 26e5c83c94f1: not a loosening
LOOSENING-CHECK a57f45f49f44: not a loosening
LOOSENING-CHECK 254b2bf20065: not a loosening
LOOSENING-CHECK b532243be638: not a loosening
VERDICT: NOT CONVERGED
