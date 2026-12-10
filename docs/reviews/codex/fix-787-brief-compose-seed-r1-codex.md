<!-- codex-review: model=gpt-6.1-terra -->

**X1-M1 — Missing seed fragment still stops the self-test early**

- **BLOCKER:** no. **Caused by this branch:** no; `f80fc68e` also aborts on a missing fragment.
- **Location:** [scripts/brief-compose.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-787-brief-compose-seed/scripts/brief-compose.py:4714)
- **Failing input and result:** In an external scratch project marked as the source repository, I supplied a dated tray-bearing page and the shipped seed but omitted `scripts/fixtures/seed-page.fragment.html`. The seed-current case correctly failed with the missing path and `--reship-seed` on one line. The subsequent extractor case then raised `FileNotFoundError`: the run reported `the suite runs to completion without raising` as failed and stopped at **291/294**, before the remaining cases.
- **Fix:** Handle `OSError` as well as `SystemExit` in the later extractor and reship probes, report their cases red, and continue. Exercise the actual suite with the fragment missing, not only `seed_is_current` in isolation.

**X1-L1 — The documented root guard omits its configuration condition**

- **BLOCKER:** no. **Caused by this branch:** yes; the branch adds the unconditional description. `f80fc68e` has the same runtime behavior.
- **Location:** [.agents/skills/shared/explainer-delivery.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-787-brief-compose-seed/.agents/skills/shared/explainer-delivery.md:93), [scripts/brief-compose.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-787-brief-compose-seed/scripts/brief-compose.py:113)
- **Failing input and result:** In a scratch project whose `docs` was a symlink, `served_root({})` returned `~/explainers` without refusing. With `EXPLAINER_SERVE_ROOT` explicitly set to that project’s `docs/explainers`, it refused the symlink. The new text says the composer refuses a project whose `docs` or `docs/explainers` is a link or file without stating that this check applies when the configured root is the project’s own `docs/explainers`.
- **Fix:** Qualify both descriptions with the configured-root condition, while retaining the stated concurrent-change limitation.

**Commands run**

- `git diff f80fc68e..b57490b9...`, backlog and consumer searches, and targeted source reads: inspected the change, rows 783 and 787, and the flagged paths.
- `python3 scripts/brief-compose.py --self-test`: **310/310 passed**.
- External temporary-project self-tests: the consumer-project run reported **305/305 passed**, exit 4 for cases not run; the source-marked missing-fragment run reproduced X1-M1. Scratch directories were deleted.
- Imported `_report_line` and `check-plan-code.parse_fail_names` and passed a multiline detail containing a fake `[FAIL]`: the parser returned only the real case name. I found no output-consumer break in the paths inspected.
- Called `served_root` in a temporary project with a symlinked `docs`, with the root unset and explicitly set: reproduced X1-L1.
- `git status --short`: clean. The named behavior mutations were inspected but were **not independently run**, so their detection is not established by this review.

## Loosening answers
LOOSENING-CHECK 69cbec3b63d0: not a loosening
LOOSENING-CHECK c121c404dc1d: not a loosening
LOOSENING-CHECK ca2995261953: not a loosening
VERDICT: NOT CONVERGED
