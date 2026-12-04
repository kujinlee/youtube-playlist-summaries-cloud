<!-- codex-review: model=gpt-6.1-terra -->

**No valid-YAML filter miss found in the probes.** The redesign has one contract departure and one uncovered mutation.

- **Low — rule 6 unread reports are missing from the dispatch scan.** [scripts/ci-capacity.py:619](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t1-r4-cx/scripts/ci-capacity.py:619)

  For `on:\n  pull_request:\n    - types: [opened]\n`, `pull_request_types` returns `['unread: - types: [opened]']`, while `dispatch_triggers` returns `[]`. The redesign requires both scans to return the same unread entries; rule 6 is applied only in `pull_request_types`. This input is a YAML sequence under the event, not a demonstrated missed dispatch trigger.

  **Fix-induced:** yes. **Fix:** perform rule 6 validation in the shared reader and return its unread entries to both scans.

- **Low — a load-bearing event comparison has an uncovered surviving mutation.** [scripts/ci-capacity.py:613](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t1-r4-cx/scripts/ci-capacity.py:613)

  Replacing `name != "pull_request"` with `(name or "").lower() != "pull_request"` in memory survives the self-test, rc 0. With that mutation, `on:\n  PULL_REQUEST:\n    types: [opened]\n` returns `['types: [opened]']`; the original returns `[]`. No manifest entry covers this mutation.

  **Fix-induced:** yes. **Fix:** add a case asserting that event names are matched exactly, and a corresponding mutation.

Ruby’s YAML parser independently confirmed the filters in the anchor/alias, multiline flow, quoted `on`, `true` key, CRLF, BOM, comment, indentation, and block-sequence probes. Each produced either a filter or an unread report. The tab-indented probe produced unread reports; `pull_request_target` correctly produced no pull-request filter report.

All three real workflows read without unread entries. Their pull-request scans return `[]`; dispatch returns `[]` for `ci.yml` and `['workflow_dispatch:']` for each of `schema-gates.yml` and `strace-measure.yml`. Simulating an empty workflow glob made the self-test return rc 1.

| Command | rc | Result |
|---|---:|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 | 193/193 passed |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/ci-capacity.py` | 0 | 54/54 manifest mutations killed |

**NOT RUN:** GitHub or network checks; exhaustive YAML enumeration; full mutation gate. PyYAML was unavailable, so Ruby’s YAML parser was used as the independent oracle.

VERDICT: NOT CONVERGED
