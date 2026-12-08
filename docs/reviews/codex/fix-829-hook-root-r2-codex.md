<!-- codex-review: model=gpt-6.1-terra -->

- **HIGH — A registered path can forge a whole registry field.** [run-hook.sh](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-829-hook-root/.claude/hooks/run-hook.sh:145) translates NUL separators to `\001`, but `\001` is also valid inside a path. I registered a worktree whose path contained `\001worktree /absolute/path/to/rogue\001suffix`. With cwd in the unregistered `rogue` repository, the launcher ran **rogue’s hook**, although Git’s output contained no whole `worktree /absolute/path/to/rogue` field. This also defeats the impostor rule.

- **HIGH — Hooks master ran can be skipped.** At [run-hook.sh](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-829-hook-root/.claude/hooks/run-hook.sh:131), an unset or relative `CLAUDE_PROJECT_DIR` causes NOT RUN even when the walked checkout has a hook. In a concrete checkout with a gate exiting 2, both unset and `.` returned 1 without running it; master runs the gate. More generally, routing a foreign checkout to a project copy that is absent or permits an action can also skip a gate master ran. Thus the unconditional never-skip contract conflicts with the specified foreign-checkout routing and needs reconciliation.

- **MEDIUM — An exported project still calls Git for usage hooks.** With an absolute project directory containing no `.git`, a `usage-pace-*` invocation reaches the unconditional `git_clean ... rev-parse` at [run-hook.sh](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-829-hook-root/.claude/hooks/run-hook.sh:180), rather than running the exported project’s copy without calling Git. This conflicts with clause 4 as written.

The registered-but-broken worktree deviation is consistent with the never-skip goal: its own copy runs. The alarm test emitted a matching partial registry record before Git was killed; `pipefail` selected the fallback, which ran the walked hook with a warning. A normal worktree added through macOS’s `/var` spelling was listed under `/private/var` and matched the physical cwd in my test.

The archived-copy self-test passed **226/226**. I independently applied n2, n3, n4, n4b, n4c, n4d, n4e and n7 in an outside-repository fixture; all their named killing cases went red. I did not independently refute every requested path and registry variant, including suffix, locked and prunable records.

## Loosening answers
LOOSENING-CHECK aaf31c45917d: not a loosening
LOOSENING-CHECK 41f5df146e3d: not a loosening
VERDICT: NOT CONVERGED
