<!-- codex-review: model=gpt-6.1-terra -->

CX-1 — **MINOR** — [gates-for-pr.py, `open_value_problems`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1026-verify-halves/scripts/gates-for-pr.py:227)

Input, inserted as a step in `verify-1`:

```yaml
      - run: echo hello
          "world
```

Ruby’s YAML parser reads this as a valid multiline plain scalar. The scanner instead treats the second line as an opening quoted scalar and reports `UNREADABLE`; `split_problems` consequently refuses the workflow. It should recognize that the line continues the preceding plain scalar. I ran both the standalone input through Ruby and the scanner and the step inserted into the real workflow through `split_problems`. A continuation beginning `[world` has the same problem.

CX-2 — **MINOR** — [gates-for-pr.py, `job_lines`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1026-verify-halves/scripts/gates-for-pr.py:284), [check-python-pin.py, `job_blocks`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1026-verify-halves/scripts/check-python-pin.py:643)

Input:

```yaml
other:
  a:
    x: 2
jobs:
  a:
    x: 1
```

`job_lines` finds `a` under `jobs`, but `job_blocks` starts its `a` block at the earlier `other.a` and returns text beginning `x: 2`. Both should select the job under `jobs`. I ran both functions on this input. I also tested a second top-level key after `jobs`, a repeated ID, tabs, trailing blanks, and comments; the block for the last job extends through the later top-level key, and repeated IDs are retained by `job_lines` but collapsed by `job_blocks`.

CX-3 — **MINOR** — [gates-for-pr.py, `--self-test` CL-1 case](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1026-verify-halves/scripts/gates-for-pr.py:1042)

The first two inputs named as testing a half with `continue-on-error` and `defaults` both start with `_last2`, which already contains an open quote. `opened()` checks only for *some* “never closes” diagnostic. Thus those assertions can remain green even if the appended `continue-on-error` or `defaults` text is removed: the pre-existing open quote supplies the expected diagnostic. Each named scenario should demonstrate that its own constructed edit is present and is the one being rejected. This follows from the inputs and predicate inspected in the running suite; I did not run a mutant to establish the extent of the gap.

## Held

- Both required suites ran in a temporary HOME: `gates-for-pr.py` **100/100** and `compaction-state.py` **145/145**.
- `open_value_problems` returned no problems for all three files under `.github/workflows/` and for the tested block headers `|`, `>-`, `|2`, and `|+`, a block scalar in a list item, quoted and bracketed `run:` text, an `if:` expression with quotes, an apostrophe in a comment, Windows paths, a regular expression, and a cron string. The multiline plain-scalar exception is CX-1.
- Python YAML was unavailable. Ruby YAML was available. For 42 generated one-line values, 39 parsed successfully; comparing each parsed value with its `drop_comment` result found no semantic disagreements in that set. This is not an exhaustive comparison of `closed_at` or `_quote_end`.
- The old and new `ci_runs_real_time` both returned `None` for the real workflow and for the tested added blank and comment near the self-test step. A missing `jobs:` returned a sentence in both versions.
- `allow_level` is called by `aggregate_problems`, `workflow_problems`, and `half_problems`, including nested aggregate calls. `workflow_problems` runs `open_value_problems`; the normal split paths in `split_problems` and `ci_runs_real_time` call it before relying on the aggregate and half checks. The helpers `aggregate_problems` and `half_problems` do not independently run the whole-text check.
- The declared suite counts match the runs above. The manifest count declarations changed to 64 gates mutations and 101 compaction mutations; I did not independently establish those mutation outcomes.

## Not checked

- I did not run each new or re-anchored mutation on a scratch copy, so cannot say whether each named case turns red for its stated reason.
- I did not compare every older `ci_runs_real_time` fixture against the prior revision, exhaustively generate one-line YAML values, or verify every behavioral sentence in the changed comments and messages.
- I did not establish the full good-faith fail-open claim. The job-boundary discrepancy in CX-2 is a concrete counterexample to the asserted shared-reader behavior, but I did not demonstrate that it makes a valid GitHub workflow’s required check unable to fail.
- The loosening answers below identify observed acceptance changes; they do not certify that every other possible input on each path was exhaustively compared.

## Loosening answers
LOOSENING-CHECK 5a36cb6b31cc: not a loosening
LOOSENING-CHECK 4ec62987b7ef: not a loosening
LOOSENING-CHECK dfc963c611f9: not a loosening
LOOSENING-CHECK 7afcd3505864: finding: a self-test step with `continue-on-error: false # safe` now passes where master refused the comment-bearing value
VERDICT: NOT CONVERGED
