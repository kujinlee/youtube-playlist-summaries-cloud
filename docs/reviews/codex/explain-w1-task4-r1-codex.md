<!-- codex-review: model=gpt-6.1-terra -->

**Finding — Medium: the real source-map coverage gate was lost** ([explainer-serve.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w1-s3t4/scripts/explainer-serve.py:4886)). The three coverage cases now inspect the fixture’s `PAGE_SOURCES`, while the runner suite checks only the real page keys. For example, changing the real `goals` source to a nonexistent path leaves the runner suite green; the server suite also no longer examines that path. A missing page entry or an unjustified empty source list can likewise escape the former gate, leaving stale-page reporting incomplete. The runner’s comment still says the server suite checks the real map.

The smallest repair is to add coverage in `regen-pages.py`’s suite for its own `PAGE_SOURCES`: compare its keys with `REGENERABLE`, check each declared source against the repository using the existing file/directory rule, and assert that empty lists match the explicitly reasoned exemptions. Update the stale comment and applicable wiring. This extends Task 4’s stated file allowance, but preserves the plan’s intent that a cut loosen no existing gate and puts the check with the real table’s owner.

The other reported divergences are sound:

- `_as_script` restores `register_pages` and the other swapped globals in `finally`. Registration cases save and restore their tables; inspection and the absent-registration run found no case reading the real registration.
- Moving the #627 footer and 5.4 directory cases to fixture data preserves their server behavior checks and removes dependencies on the installed pages and sources.
- Removing the `work-lines` clause is covered by the runner’s exact four-key assertion, which excludes both retired keys.

Verification: the worktree server suite passed **417/417, rc 0** and the runner suite **128/128, rc 0**. In a scratch `wave1_tree`, the server suite returned rc 1 with only the two archive-file failures deferred to Task 9, satisfying Task 4’s interim FAILS IF. In a separate archived copy with the registration renamed away throughout, it passed **417/417, rc 0**. The count fell by exactly the one removed standalone real-table case. Both re-bound mutations returned rc 1, and `parse_fail_names` included their named expected cases. No worktree code was changed.

VERDICT: NOT CONVERGED
