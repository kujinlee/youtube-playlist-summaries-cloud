<!-- codex-review: model=gpt-6.1-terra -->

Reviewed head: b4fac44a154f2006a96911afd032d14e44a48527

**BLOCKER — a listed worktree can redirect Git to a foreign repository through `commondir`.** In [scripts/ci-capacity.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t5-r6/scripts/ci-capacity.py:2553), `_home_roots` checks the `.git` pointer and record back-pointer but does not check the record’s `commondir`.

I created a linked worktree of home, left both pointers intact, and changed its record’s `commondir` to the foreign repository’s `.git`. `Home.of(home)` included the worktree and `holds(worktree)` returned `True`. With `gh pr create --fill`, the hook denied at the limit and was silent below it, but its injected runner recorded Git commands and 28 simulated `gh` calls with that worktree as cwd. Real local Git resolved `--git-common-dir` to `foreign/.git`, and `git config --show-origin --get remote.origin.url` identified `foreign/.git/config`. Thus the hook runs Git with a foreign repository as its repository, meeting the specified blocker criterion.

Fix: validate the worktree record’s `commondir` using files only, resolving it to home’s common directory before accepting the root. Add a regression case that redirects `commondir` to a foreign repository and verifies both the decision and runner trace.

The real-fixture probes used `gh pr create --fill`, an injected runner, one simulated in-progress run at the limit, and no runs below it. “D/S” means deny at the limit and silent below it. Roots are identified by fixture names instead of device/inode numbers. The initial root set was `{home, live, relative, symparent, pointer, back, cross, commondir}`.

| World | Observed roots | `holds()` | At/below |
|---|---|---:|---|
| Main checkout; live linked worktree; live subdirectory | Initial set | true | D/S |
| Stale path reused by unrelated clone, foreign linked worktree, or copied live worktree | Initial set; each stale path excluded | false | D/S |
| Relative `.git` pointer | Initial set | true | D/S |
| Pointer with trailing space and CRLF | Initial set minus `pointer` | false | D/S |
| Pointer with CRLF, `..`, or symlinked target | Initial set | true | D/S |
| Back-pointer through symlink or different case | Initial set | true | D/S |
| Record back-pointer changed to another worktree’s `.git` | Initial set minus `cross` | false | D/S |
| Foreign `commondir` | Initial set minus `cross`; `commondir` retained | true | D/S; foreign repository reached |
| Live worktree under symlinked parent | Initial set minus `cross` | true | D/S |
| Worktree added using a relative path | Previous set plus `relative-add` | true | D/S |
| Main checkout with `.git` replaced by a file pointing to the moved Git directory | `Home.of` raised `CannotRun: ... git listed none`; no `holds()` result | unavailable | NOT RUN deny at both limits |

A synthetic prunable marker removed `live` from `_home_roots`; I did not obtain hook decisions for an actual prunable record. For the foreign clone, linked-worktree, and copy probes, the recorded runner calls did not use those paths as cwd. The `commondir` probe is the exception described above.

The pins read as 302 mutations, 57 matrix shards, 58 heavy jobs, row-9 values 58/59, and a 99-second price. The renamed row-9 mutation and all four new mutations were applied in scratch copies: each exited 5 under its named stop case and printed that case as failing. An initial four-mutation attempt exited 1 before the named cases because the scratch copies lacked `.claude/settings.json`; the reported results are from the corrected retry.

| Command or check | rc | Result |
|---|---:|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 | 666/666 |
| `python3 scripts/check-run-hook.py --self-test` | 0 | 187/187 |
| `python3 scripts/sweep-costs.py --fit` | 0 | Both schedules fit; 57 shards |
| Five scratch mutation runs, named-case stop | 5 each | All five named cases failed |
| Local fixture probe script | 0 | Results above |

**NOT RUN:** Actual prunable-record hook decisions; at/below decisions for a successfully constructed main-checkout `.git`-file layout; a separate check that below-limit home controls wrote reservations; foreign-path variants of every pointer spelling. The main-checkout fixture’s exact error was `CannotRun: this repository's checkouts could not be read in .../mainfile: git listed none`.

## Loosening answers
LOOSENING-CHECK e45e984eec2e: finding: ci-capacity hooks can run with an unreadable cwd when CLAUDE_PROJECT_DIR is set; master exited 1
LOOSENING-CHECK 1f319862125d: not a loosening
LOOSENING-CHECK 573e3b1d7893: finding: ci-capacity hooks can run with an unreadable cwd when CLAUDE_PROJECT_DIR is set; master exited 1
LOOSENING-CHECK 49e58190a11a: finding: ci-capacity hooks can run with an unreadable cwd when CLAUDE_PROJECT_DIR is set; master exited 1
LOOSENING-CHECK e3eb603b770a: not a loosening
LOOSENING-CHECK db3a3627a6ed: not a loosening
LOOSENING-CHECK ef66fc74f600: not a loosening
LOOSENING-CHECK 075c53883a24: not a loosening
LOOSENING-CHECK 67a5af9d56f5: not a loosening
LOOSENING-CHECK aaf31c45917d: not a loosening
LOOSENING-CHECK 5610409e2592: not a loosening
LOOSENING-CHECK 23dd576cdec4: not a loosening
LOOSENING-CHECK c926f564cb49: not a loosening
LOOSENING-CHECK 470b0d132a74: not a loosening
LOOSENING-CHECK 8afc375614ac: not a loosening
LOOSENING-CHECK 515f0ea0cbc4: not a loosening
LOOSENING-CHECK fc5e65deb3e0: not a loosening
LOOSENING-CHECK d7a71c59f293: not a loosening
LOOSENING-CHECK ea51189a6b45: not a loosening
LOOSENING-CHECK bb5b664d36d5: not a loosening
LOOSENING-CHECK ea393a43bc7e: not a loosening
LOOSENING-CHECK 45e7e2adbc3b: not a loosening
LOOSENING-CHECK 3abddcaad557: not a loosening
LOOSENING-CHECK 92e62c33c570: not a loosening
LOOSENING-CHECK 42f7d5eb3dfe: not a loosening
LOOSENING-CHECK 5c37797b2863: not a loosening
LOOSENING-CHECK 21a2901ea7e8: not a loosening
LOOSENING-CHECK 13eb27bea456: not a loosening
LOOSENING-CHECK 62b19b3678e3: not a loosening
LOOSENING-CHECK a6a1b136fdbd: not a loosening
LOOSENING-CHECK 92c4d7540277: not a loosening
LOOSENING-CHECK e9f24a3d9453: not a loosening
VERDICT: NOT CONVERGED
