<!-- codex-review: model=gpt-6.1-terra -->

- **High — Marker updates race with subsequent rebuilds:** [scripts/regen-pages.py:667](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-493-regen-hook-failure/scripts/regen-pages.py:667). The tree lock is released before `mark_pages` runs. For example, run A successfully rebuilds a page and releases the lock; run B then acquires it, fails, and writes its failure marker; finally A removes that marker. The latest rebuild failed, but the page has no failure banner. The reverse ordering can leave a failure marker after a successful rebuild.

- **High — Refresh timeout can leave no persistent failure signal:** [scripts/explainer-serve.py:3798](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-493-regen-hook-failure/scripts/explainer-serve.py:3798). If a Refresh request reaches its deadline while the runner is still executing, the server stops the runner before it reaches `mark_pages`. The response reports the timeout to that click, but no marker is created; a later visitor can see the old page without the FAILED banner.

- **Medium — Custom served roots do not share marker state with ordinary hooks:** [scripts/regen-pages.py:586](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-493-regen-hook-failure/scripts/regen-pages.py:586). Start the server with `EXPLAINER_SERVE_ROOT` set to `docs/explainers`, then trigger a failing edit hook without that environment variable. The hook writes its marker under `~/explainers`, while `/_stale` reads `docs/explainers`. Conversely, a Refresh subprocess inherits the custom root, but the generators’ default outputs are under `~/explainers`, so a successful run can remove a marker beside a page it did not rebuild.

- **Medium — An unreadable marker is treated as no failure:** [scripts/explainer-serve.py:528](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-493-regen-hook-failure/scripts/explainer-serve.py:528). If `stat()` on an existing failure marker raises, such as from an I/O error, `rebuild_failed` returns false. When source mtimes otherwise look fresh, `/_stale` answers `fresh` despite the unknown failure state.

The `/_stale` reader search found the injected page script, which handles `failed`. The requested self-tests returned:

- `scripts/regen-pages.py --self-test`: rc 0; `139/139 self-test cases passed`.
- `scripts/check-regen-features-hook.py --self-test`: rc 0; `4/4 self-test cases passed`.
- `scripts/explainer-serve.py --self-test`: interrupted while still running; rc 130, no final summary.

I inspected the mutation and shipping-set changes but did not run the mutation sweep or the requested hook-line reversion, so their claimed kills and pin are not independently verified.

## Loosening answers
LOOSENING-CHECK b612865e5e10: not a loosening
LOOSENING-CHECK 6266ba45c21b: not a loosening
LOOSENING-CHECK fab636a8c999: not a loosening
LOOSENING-CHECK 804ac608a38a: not a loosening
LOOSENING-CHECK aacc6f6962fa: not a loosening
LOOSENING-CHECK 26038bd95689: not a loosening
LOOSENING-CHECK b37c099c02a1: not a loosening
LOOSENING-CHECK dbc1b436cf09: not a loosening
LOOSENING-CHECK 576cb0948f56: not a loosening
LOOSENING-CHECK c3e63e7d151b: not a loosening
VERDICT: NOT CONVERGED
