<!-- codex-review: model=gpt-6.1-terra -->

- **High — keys split across HTML text nodes are missed.** [check-unlinked-keys.py:124](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-476-unlinked-keys/scripts/check-unlinked-keys.py:124) matches each text node separately. `<p>backlog <b>#</b>123</p>` renders `backlog #123` but produces no finding. The same applies to `<p>#<b>123</b></p>`.

- **High — keys with five or more digits are missed.** [check-unlinked-keys.py:124](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-476-unlinked-keys/scripts/check-unlinked-keys.py:124) imports the namespace check’s `BARE` pattern, which limits numbers to four digits. `<p>backlog #12345</p>` produces no finding, although the backlog’s FAILS IF specifies `#N` without that limit.

- **Medium — text in an earlier element can suppress an unrelated key.** [check-unlinked-keys.py:127](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-476-unlinked-keys/scripts/check-unlinked-keys.py:127) carries visible text across element boundaries without a separator. `<p>task</p><p>#42</p>` produces no finding: `task` is treated as the key’s qualifier even though it is in a separate paragraph. The imported qualifier list can also grow and silently suppress more keys.

- **Medium — a code span split by an element is reported.** [check-unlinked-keys.py:125](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-476-unlinked-keys/scripts/check-unlinked-keys.py:125) checks backticks only within the current text node. ``<p>`<b>#123</b>`</p>`` reports `#123` despite its surrounding backticks.

Requested runs, all from the worktree:

- `python3 scripts/check-unlinked-keys.py` — rc **0**; last line: `unlinked keys: 1120 in 44 of 44 hand-written fragment(s) — report only, never a failure (backlog #476)`
- `python3 scripts/check-unlinked-keys.py --self-test` — rc **0**; last line: `26/26 passed`
- `python3 scripts/check-plan-code.py --mutate . --only scripts/check-unlinked-keys.py` — rc **0**; last line: `OK — delivered scripts mutated: 1 file(s), 15 mutation(s), 15 killed, 15 attributed to the case each names, 0 survivor(s) — measured over ONLY scripts/check-unlinked-keys.py — a DIAGNOSTIC slice, not the gate`

A manual in-memory mutation removing `<a>` from `SKIP` made the self-test return 1, with 22/26 passing. The mutation runner attributed all 15 manifest cases to their named tests. The fragment glob matches the repository’s documented hand-authored fragment convention; the manifest count and shipping-set and pin increments are consistent with the changes inspected. The sweep-growth figure is documented as a rounded estimate, not a measured CI runtime.

VERDICT: NOT CONVERGED
