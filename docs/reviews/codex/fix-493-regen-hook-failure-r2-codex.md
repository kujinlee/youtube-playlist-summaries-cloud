<!-- codex-review: model=gpt-6.1-terra -->

- **High — An older unlocked attempt can hide a newer generator failure.** [explainer-serve.py:552](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-493-regen-hook-failure/scripts/explainer-serve.py:552). Run A starts and waits for the tree lock. Run B rebuilds `goals.html`, then a later run fails and writes a current failure marker. If A then gives up and writes its backdated marker, it overwrites the newer marker. The page is newer than A’s start, so `rebuild_failed` returns false even though the latest generator failed. A temporary-directory reproduction returned `True` after the later failure and `False` after A’s marker was written.

- **Medium — A page timestamp can hide a real failure without a rebuild.** [explainer-serve.py:570](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-493-regen-hook-failure/scripts/explainer-serve.py:570). Start a Refresh, touch or re-copy its old output page while it is running, then let the Refresh time out before rebuilding it. The timeout marker is dated to the click, so the newer page timestamp makes the reader ignore it. The old content remains, but subsequent visitors receive no FAILED banner.

- **Medium — A custom served root can still serve a stale page without the failure banner.** [explainer-serve.py:3723](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-493-regen-hook-failure/scripts/explainer-serve.py:3723). With `EXPLAINER_SERVE_ROOT` set to a directory containing a copy of `goals.html`, a failing goals rebuild writes the marker beside `~/explainers/goals.html`. The `/_stale` request for the served copy reads beside that copy instead and misses the marker. The fold correctly aligns the marker with the generator’s output, but it does not signal the failure on this served page.

The generator defaults match `generated_page`; Refresh treats a nonzero runner exit, including 75, as failure, and the edit hooks translate 75 to exit 2 with the could-not-check message. The mutation manifests contain the pinned 80 and 298 entries; I did not independently run the mutation sweep or establish that every new case kills its mutation. The self-test’s lexical path guard is not an airtight symlink containment check.

Requested tests:

- `regen-pages.py --self-test`: rc 0; `148/148 self-test cases passed`
- `check-regen-features-hook.py --self-test`: rc 0; `4/4 self-test cases passed`
- `explainer-serve.py --self-test`: rc 0; `self-test: 538/538 passed`

## Loosening answers
LOOSENING-CHECK b612865e5e10: not a loosening
LOOSENING-CHECK 6266ba45c21b: not a loosening
LOOSENING-CHECK fab636a8c999: not a loosening
LOOSENING-CHECK 804ac608a38a: not a loosening
LOOSENING-CHECK aacc6f6962fa: not a loosening
LOOSENING-CHECK c96435a9a2e6: not a loosening
LOOSENING-CHECK a22b1194e010: not a loosening
LOOSENING-CHECK f0315d0f3d59: not a loosening
LOOSENING-CHECK 8694915b2e22: not a loosening
LOOSENING-CHECK b359d205d2c2: not a loosening
LOOSENING-CHECK 873cc566d41a: not a loosening
LOOSENING-CHECK 2663e97d8d43: not a loosening
LOOSENING-CHECK 57f11ef800e7: not a loosening
LOOSENING-CHECK 26038bd95689: not a loosening
LOOSENING-CHECK b37c099c02a1: not a loosening
LOOSENING-CHECK dbc1b436cf09: not a loosening
LOOSENING-CHECK 576cb0948f56: not a loosening
LOOSENING-CHECK c3e63e7d151b: not a loosening
VERDICT: NOT CONVERGED
