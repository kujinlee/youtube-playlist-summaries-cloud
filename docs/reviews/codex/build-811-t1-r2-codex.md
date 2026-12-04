<!-- codex-review: model=gpt-6.1-terra -->

**Findings**

1. **Medium — a sibling trigger’s filter is reported as a pull-request filter** — [scripts/ci-capacity.py:561](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t1-r2-cx/scripts/ci-capacity.py:561). The fold searches for the word `types` anywhere after the `pull_request` key on the line, including in a sibling trigger. For the valid input `on: {pull_request: {}, issues: {types: [opened]}}`, `pull_request_types` returns `['{pull_request: {}, issues: {types: [opened]}}']` even though the pull-request trigger has no filter. This makes the workflow check reject a valid configuration. **Fix-induced: yes.** Restrict the search to the pull-request value, respecting flow-map boundaries and quoted strings, and add this sibling-trigger case.

2. **Low — an untested table-validation guard has a surviving mutation** — [scripts/ci-capacity.py:149](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t1-r2-cx/scripts/ci-capacity.py:149). Removing `not row["what"]` from the new validation in memory leaves the suite green: **144/144, rc 0**. The mutant accepts a row whose `what` is empty. No manifest entry covers this guard. **Fix-induced: yes.** Add a case asserting that an empty `what` raises `CannotRun`, and cover the guard with a mutation.

The principal round-one reproductions now fail closed: schema `"nonsense"`, an unknown key, limit `1.5`, and `not_limited` values `null`, `[1]`, and `[]` each raised `CannotRun`. Shard lists `[]`, `[1,,2]`, and `[1, 2, ]` also raised `CannotRun`. The original inline and quoted pull-request trigger examples are now reported. The fold adds cases for the other round-one test gaps, including duplicate shards, injected real-workflow triggers, missing keys, both exactly-one checks, and missing `verify`; the surviving mutation above identifies an additional gap.

The mutation pin contains 28 entries, matching the manifest’s 28 entries. Its kill and attribution claims could not be verified in this worktree. The self-test-count registration does verify the declared count, although its comment says it was pinned “in the commit that creates it”; the registration was actually added in the later `ddea6b83` commit.

| Check | rc | Result |
|---|---:|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 | 144/144 passed |
| Requested `--mutate . --only ci-capacity.py` | 1 | NOT MEASURED: basename matches no manifest target |
| Mutation run with `--only scripts/ci-capacity.py` | 1 | NOT MEASURED: `node_modules/typescript` and `node_modules/markdown-it` missing |
| In-memory empty-`what` guard mutation | 0 | Survived; 144/144 passed |
| `check-selftest-counts.py --only ci-capacity.py` | 0 | Registered suite and declared count verified |

**NOT RUN:** A measured manifest mutation sweep, because the required dependencies are absent; the full self-test-count population audit, which was interrupted after the scoped check passed; GitHub, network, and Task 2 review.

VERDICT: NOT CONVERGED
