<!-- codex-review: model=gpt-6.1-terra -->

**Medium — the new repository-variation case does not test every repository read** ([brief-compose.py:883](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w1-s6/scripts/brief-compose.py:883), [brief-compose.py:4330](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w1-s6/scripts/brief-compose.py:4330)). In an archive copy, I changed only `seed_is_current`’s shipped-seed lookup to read from `REPO` instead of its `repo` argument. The new case still passed and the suite returned 0, with 280/280 passing: the bare repository makes `seed_now(_bare)` return `None`, so `seed_is_current(_bare)` is false even when its seed lookup reads the wrong repository. A repository with a tray-bearing page but no shipped seed could consequently be judged current if its composed page matches the source repository’s seed.

The requested `seed_now` mutation *is* caught: changing its page and fragment reads to `REPO` made the new case fail, with 279/280 passing and rc 1. Thus the case refutes that particular mutation, but does not establish that both functions read every relevant part of `repo`.

The merge-gate comparison against `origin/master` found:

- **Server count, 417 → 416:** Two real archive-record cases moved under their original names to [regen-pages.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w1-s6/scripts/regen-pages.py:895), whose self-test remains in CI. The server suite adds one fixture round-trip case covering both archive URLs, for a net decrease of one. The original real-record checks are therefore retained in the CI suite, though they no longer run as part of the server self-test itself.
- **Composer failure paths:** The missing-directory and missing-tray checks still refuse those conditions for the selected root, and the suite return-code rewrite still returns nonzero for failed cases. Root selection itself changes: with `EXPLAINER_SERVE_ROOT` set, a valid configured root can now succeed where master would have refused because `~/explainers` was absent.
- **Wave-1 runner failure path:** The subprocess invocation adds the optional root to the child environment; existing callers that omit it retain the previous behavior. The timeout and return-code handling remain intact.
- **CI gate:** The new `--require` list is a strict superset of master’s: it retains all 16 existing IDs and adds `server-suite-wave1-only` and `page-root-per-project`.

| Reproduction, run in archive copy | rc | Result |
|---|---:|---|
| `python3 scripts/brief-compose.py --self-test` | 0 | 280/280 passed |
| `python3 scripts/check-fixture-variation.py` | 0 | Fixture variation OK |
| `python3 scripts/check-selftest-counts.py --only brief-compose.py` | 0 | Pinned count verified |
| Self-test with `seed_now` repository reads replaced by `REPO` | 1 | New case failed; 279/280 passed |
| Self-test with `seed_is_current` seed lookup replaced by `REPO` | 0 | New case passed; 280/280 passed |

**NOT RUN:** Full CI, the complete self-test-count suite, and the merge-ready command. The supplied gate reasons and flagged lines were reviewed locally; GitHub was not accessed.

## Loosening answers
LOOSENING-CHECK c76702d752af: not a loosening
LOOSENING-CHECK 8cb64ffbba26: not a loosening
LOOSENING-CHECK 73108bb82138: finding: a valid EXPLAINER_SERVE_ROOT can be used when master would refuse because ~/explainers is absent
LOOSENING-CHECK c0780dddd472: not a loosening
LOOSENING-CHECK 124c116071c4: not a loosening
LOOSENING-CHECK 11fab1c26817: not a loosening
LOOSENING-CHECK d407d9a673bd: not a loosening
LOOSENING-CHECK 21505a691689: not a loosening
LOOSENING-CHECK cf4993dc4744: not a loosening
LOOSENING-CHECK bfeeb295989b: not a loosening
VERDICT: NOT CONVERGED
