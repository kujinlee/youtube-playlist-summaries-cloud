<!-- codex-review: model=gpt-6.1-terra -->

**HIGH — Selection can drop a target whose verdict depends on a path stored in a runtime docstring.** [`_code_text`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-807-doc-selection/scripts/check-plan-code.py:774) blanks every syntactic docstring before the name and import-closure checks. In a reproducible fixture, `check-a.py` has `"""data-807.md"""` and reads `Path(__doc__)` at runtime from the `docs` directory. When `docs/data-807.md` changes, and `check-b.py` also names that file, selection returns only `check-b.py`. Changing the file can change `check-a.py`’s verdict, but the nonempty hit prevents the fallback from selecting it. This violates the stated never-drop contract. The fixture demonstrates the defect; I did not establish that this exact dependency exists in a current target.

Verification:

- The full self-test passed **612/612** under local Python 3.14.4 and CI’s pinned Python 3.12.
- Case (a), transplanted into an `origin/master` git-archive copy outside the repository, failed as expected. Each of the seven hand-applied mutations failed its named case when the extracted cases were run against scratch copies. The complete self-test was run for M1; the other six were checked using the extracted cases, not complete self-test runs.
- Replaying three recent backlog-touching commits through the selection entry point produced FULL for `da063978`, scoped selection for `c2acf8c5`, and FULL for `eef80f27`. This confirms those three outputs, but does not independently reproduce the aggregate 20-to-3 measurement.
- Invalid syntax probes returned the source unchanged. Tested non-ASCII, tab, CRLF, and comment examples preserved character lengths; these probes do not establish the full layout or import-closure claims for every input.

No repository files were intentionally modified.

VERDICT: NOT CONVERGED
