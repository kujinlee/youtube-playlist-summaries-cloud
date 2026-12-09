<!-- codex-review: model=gpt-6.1-terra -->

**HIGH — [.claude/hooks/run-hook.sh:165](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/land-1208/.claude/hooks/run-hook.sh:165): the new registry lookup breaks the Stop hook’s stated time bound.** In a linked worktree, a slow `git worktree list` can consume its five-second alarm before `check-idle-stop.sh` starts. The hook then has its own stated worst case of eight seconds, exceeding its 10-second registration timeout. A slow registry lookup followed by a slow ledger and `gh` pass is the affected fixture; I did not reproduce an actual timeout.

Evidence: `rg -n 'Worst case|LEDGER_BUDGET_S|GH_TIMEOUT_S' scripts/check-idle-stop.py scripts/agent-watchdog.py` returned the hook’s `4 s + 1 s DRAIN + ... 3 s = 8 s` bound and `LEDGER_BUDGET_S = 4.0`. The registration in `.claude/settings.json` sets `check-idle-stop.sh` to 10 seconds. The launcher adds up to five seconds before that budget starts. The watchdog sweep and hook use the heartbeat files through the existing lock protocol; I found no additional shared-file or environment conflict.

**LOW — [scripts/ci-capacity.py:8423](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/land-1208/scripts/ci-capacity.py:8423): a missing marker does not necessarily produce an over-count and a red row.** In a scratch-copy fixture, renaming the `case` marker and removing the unreachable `git_clean` call made the fallback count three sites, so the count alone remained green. The command that evaluated the row’s marker and count logic printed `marker missing and else call removed ... count: 3`.

The row 19 reachability cut otherwise matches the current launcher: shell prefix removal makes the routing `else` unreachable for every `ci-capacity*` name, and all three `git_clean -C` sites after the shared `case` are counted and reachable. In scratch copies, adding a reachable site made T11 fail with `sites19 = 4` (`37/38`); placing that added site in the routing `else` kept it green (`38/38`). Moving one of the existing counted sites into the `else` made the row red at two sites, because it asserts exactly three.

The requested verification produced:

- `python3 scripts/ci-capacity.py --self-test`: **775/775**.
- `python3 scripts/agent-watchdog.py --self-test`: **168/168**.
- `python3 scripts/check-run-hook.py --self-test`: **235/235**.
- `python3 scripts/check-fixture-variation.py`: **3032 parameters** across 119 files; 98 known-unvaried and 105 exempt; passed.
- `python3 scripts/check-selftest-counts.py --only scripts/agent-watchdog.py`: **1 of 102** pinned suites verified; passed.

A manifest-count and anchor check printed **153 entries** and **one match per new anchor**, consistent with the pin. Applying each mutation in a scratch copy produced **167/168**, with the named `pid_alive` and `sweep_rng` case respectively failing.

`git log --oneline origin/master..HEAD` listed the landing commits `30185e79`, `e6be7381`, and `41041b17`, followed by the backlog records and four merges: `296fe236`, `6ee7bbab`, `8dc579d6`, and `249fad96`. The `git show --cc` output showed decision-log conflict resolutions.

## Loosening answers
LOOSENING-CHECK aaf31c45917d: finding: an exported project’s usage hook can run when no checkout contains the cwd, where master refused after git could not identify a checkout
LOOSENING-CHECK c07b04ed90c7: finding: an exported project’s usage hook can run without git identifying its main checkout, where master returned NOT RUN
LOOSENING-CHECK 41f5df146e3d: not a loosening
LOOSENING-CHECK a5a8bd115fd1: finding: an additional git_clean call in the routing else arm passes row 19 where master counted it and failed the row
VERDICT: NOT CONVERGED
