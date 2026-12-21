<!-- codex-review: model=gpt-6.1-terra -->

## Checked

Reviewed HEAD `b1adb708e7158029d322646a3d0ece4612c49e85`. The worktree remained clean. The runs used a throwaway clone, local bare upstream, and temporary HOME.

1. **End to end:** `bash /tmp/review-t11.BY1kzE/e2e.sh` drove the real hook and runner for relative and absolute `docs/explainers` roots. For each spelling, the good build wrote the page, the next unrelated call returned 0 without rebuilding, the broken upstream build returned 2 and wrote both page-side markers, the next unrelated call returned 0, and a later successful build removed both markers.
2. **Creation boundaries:** `python3 /tmp/review-t11.BY1kzE/probes.py` found no directory created for a typo, outside root, non-backlog generator, or non-project cwd. `gen-backlog-page.py --print-out` returned 2 for the typo and missing outside root. The unset-variable suite case passed. `make_own_root` calls `served_root` itself.
3. **Downstream effects:** `git status --short --untracked-files=all` showed both page-side failure markers as untracked. A server-function probe returned `None` from `resolve_page` for a marker without a page; `rebuild_failed` returned true. The generator warned when it could not lift an Ask tray.
4. **Fallback:** `python3 /tmp/review-t11.BY1kzE/fallback.py`, `appears.py`, `recovery.py`, and `pathcollision.py` exercised disagreement, directory appearance, recovery, path identity, and fallback write failure. Both marker-write failures were reported on stderr. The probes reproduced the two fallback findings below.
5. **Mutations:** `python3 /tmp/review-t11.BY1kzE/mutations.py` applied the four new manifest mutations in separate `git archive` copies and independently removed each of the three hook behaviors. Each run exited 1 at **165/166**, with its named case red.
6. **Counts and pins:** `check-selftest-counts.py --jobs 4` returned 0: all 108 declared script counts verified. `check-sweep-growth.py --base origin/master` returned 0: 691.2 seconds growth against 692 seconds allowance. `check-shipping-sets.py --self-test` passed 241/241.

`regen-pages.py --self-test` passed 167/167; `gen-backlog-page.py --self-test` passed 325/325; `brief-compose.py --self-test` passed 343/343 after restoring fixtures removed during the isolated end-to-end setup. `check-plan-code.py --anchors .` returned 0: 121 manifests and 9,669 entries.

## Findings

- **MEDIUM — fallback can indefinitely suppress recovery after the directory appears.** [.claude/hooks/regen-backlog-page.sh:150](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w2-t11/.claude/hooks/regen-backlog-page.sh:150)  
  With an absolute project root, an offline publish before the directory exists records the fallback. If publishing becomes available and the directory subsequently appears, the matching fallback still short-circuits unrelated calls even though the page is missing. `recovery.py` measured one offline publisher call, then two silent unrelated calls after recovery with no further publisher call; a named backlog edit finally retried. Thus the missing page can remain unrepaired indefinitely without a named source edit.

- **MEDIUM — fallback key can match a different relative root.** [.claude/hooks/regen-backlog-page.sh:120](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w2-t11/.claude/hooks/regen-backlog-page.sh:120)  
  The fallback stores the printed relative path rather than its cwd-resolved identity. If a marker cannot be written in an existing `docs/explainers`, a later hook call from a subdirectory with its own `docs/explainers` produces the same key. `pathcollision.py` reproduced the second, distinct missing page being skipped with rc 0 and no publisher call.

- **LOW — page-side failure markers create untracked-file noise.** [.gitignore:176](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w2-t11/.gitignore:176)  
  A failed build under the project root leaves `backlog-table.html.failed-for` and `backlog-table.html.regen-failed` unignored, although the generated page and fallback marker are ignored. The end-to-end failure showed both as untracked in `git status`; they persist until recovery.

## Loosening answers
LOOSENING-CHECK ed3db0bc824f: not a loosening
LOOSENING-CHECK 3a5c92246fc9: not a loosening
LOOSENING-CHECK 04e94cfb295c: not a loosening
LOOSENING-CHECK c26322fe4cca: not a loosening
LOOSENING-CHECK 5715213ac100: not a loosening
LOOSENING-CHECK ba4cc6db6381: not a loosening
LOOSENING-CHECK 6df4cf4d41d6: not a loosening
LOOSENING-CHECK d3cf08eda2ef: not a loosening
LOOSENING-CHECK ed2197b34ac3: not a loosening
LOOSENING-CHECK 029f1cb20b95: not a loosening
LOOSENING-CHECK b794b648ab30: not a loosening
LOOSENING-CHECK c00fab252e3d: not a loosening
LOOSENING-CHECK 95f57d638914: not a loosening
LOOSENING-CHECK 6e3784e9f7da: not a loosening
LOOSENING-CHECK 029715cb7912: not a loosening
LOOSENING-CHECK 8651d3e0b47d: not a loosening
LOOSENING-CHECK 4d43d6ce2373: not a loosening
LOOSENING-CHECK 3c94523e2e60: not a loosening
LOOSENING-CHECK e60231dc4b5f: not a loosening
LOOSENING-CHECK 8632682e6fcc: not a loosening
LOOSENING-CHECK 352db7112988: not a loosening
LOOSENING-CHECK 0b831788de95: not a loosening
LOOSENING-CHECK 5d21ec0a80a1: not a loosening
LOOSENING-CHECK 32a708bcc6d8: not a loosening
LOOSENING-CHECK 611c928472e9: not a loosening
LOOSENING-CHECK 690467360d57: not a loosening
LOOSENING-CHECK 3ea5ffe2e258: not a loosening
LOOSENING-CHECK 8d8ed4130108: not a loosening
LOOSENING-CHECK 53ff4d812729: not a loosening
LOOSENING-CHECK 2b2db24fd3bd: not a loosening
LOOSENING-CHECK 2ebbadedd350: not a loosening
LOOSENING-CHECK 1e14aeb76b0d: not a loosening
LOOSENING-CHECK 00601de61451: not a loosening
LOOSENING-CHECK 5b44b0c6412d: not a loosening
LOOSENING-CHECK 4eebde43e199: not a loosening
LOOSENING-CHECK f2ec69452553: not a loosening
LOOSENING-CHECK dbc7d98a966a: not a loosening
LOOSENING-CHECK 6c09bcc0cbb0: not a loosening
LOOSENING-CHECK 91aa557fc1b6: not a loosening
LOOSENING-CHECK f1831576e421: not a loosening
LOOSENING-CHECK 90def6e58990: not a loosening
LOOSENING-CHECK 9ce3ad305472: not a loosening
LOOSENING-CHECK 386b38e7339c: not a loosening
LOOSENING-CHECK 184f829dfb68: not a loosening
LOOSENING-CHECK b829857d7833: not a loosening
LOOSENING-CHECK 6c924eba2c61: not a loosening
LOOSENING-CHECK 4e053f3e9039: not a loosening
LOOSENING-CHECK c5b5da3516fa: not a loosening
LOOSENING-CHECK 53763efe134c: not a loosening
LOOSENING-CHECK 201c4cf3d5ad: not a loosening
LOOSENING-CHECK 3b954ae862de: not a loosening
LOOSENING-CHECK 2299f01d0be2: not a loosening
LOOSENING-CHECK edc42864913f: not a loosening
LOOSENING-CHECK 18502b0cb46c: not a loosening
LOOSENING-CHECK 285dcb39a991: not a loosening
LOOSENING-CHECK bbd6b5997523: not a loosening
LOOSENING-CHECK 775350e6e9dd: not a loosening
LOOSENING-CHECK db90bfda0feb: not a loosening
LOOSENING-CHECK af36e0e9e679: not a loosening
LOOSENING-CHECK 3e70045dceef: not a loosening
LOOSENING-CHECK fa15df2a88a1: not a loosening
LOOSENING-CHECK 3912e39310c5: not a loosening
LOOSENING-CHECK d64f5b8ac91d: not a loosening
LOOSENING-CHECK cc58ecfff4a9: not a loosening
LOOSENING-CHECK bdb5ef1c16c8: not a loosening
LOOSENING-CHECK 5ef4a7079957: not a loosening
LOOSENING-CHECK f945b7a9b7fd: not a loosening
LOOSENING-CHECK 09a3680cb4be: not a loosening
LOOSENING-CHECK 6febe25aabe4: not a loosening
LOOSENING-CHECK 6f77197ba1ee: not a loosening
LOOSENING-CHECK b21181fae6a4: not a loosening
LOOSENING-CHECK d89dc989bdcb: not a loosening
LOOSENING-CHECK 9b2135f536f3: not a loosening
LOOSENING-CHECK 973daded425c: not a loosening
LOOSENING-CHECK 05b4bdd71cd3: not a loosening
LOOSENING-CHECK ecdb1d582daa: not a loosening

VERDICT: NOT CONVERGED
