Reviewed head: b871ec1aac2a1d230c57f818c3708dec6bb489b1

# Round 7: `build-811-t5`, the Claude half

Scope: the round-6 fold `git diff f1c5ef87..b871ec1a`. `_home_roots` now also requires a linked-worktree record's
`commondir` to resolve to home's common directory (R6-CX-B1). This round is past the round cap
(`docs/review-method.md` §0 Q4c), so only a BLOCKER is fixed; everything below is LOW and goes to the backlog.

**No BLOCKER found.** Every redirected `commondir` that makes real git leave home also makes the gate drop the root.
In those worlds the hook never handed its runner the redirected worktree as cwd and wrote nothing into the foreign
`.git`. The one mismatch with git is a false deny, the safe direction. One world gives the gate a foreign repository,
but it is reached only by editing home's own `.git` (the trust root) and is older than this fold.

## Findings

### R7-CL-L1 (LOW, filed, not fixed): a `commondir` that differs from home's only in letter case is not home, though git treats it as home

- `scripts/ci-capacity.py:2559` compares `_pointer(os.path.join(gd, "commondir"), gd) == common` as realpath
  STRINGS. On macOS's case-insensitive file system `os.path.realpath` keeps the letter case it was given.
- Evidence (world C5): the record's `commondir` is `<T>/HOME/.GIT\n`, and home is `<T>/home/.git`. Real git
  `rev-parse --git-common-dir` there prints `<T>/HOME/.GIT`, which is home's directory. Observed:
  `in_roots False, holds False`. At the limit: deny, naming PR #9 and the override. Below the limit: nothing
  printed, nothing reserved, and git runs only in home's top.
- This is a false deny (unread), the safe direction. git never writes a `commondir` like this itself.
- The module comment at `:2459-2460` says roots are "compared by device and inode ... (so letter case and links name
  the same directory)". That is true of `holds()`, but not of the `commondir` comparison or the `gitdir`
  back-pointer comparison.
- **Fix:** compare `_ident(...)` of both sides (as `holds` does), or narrow the comment to `holds`.

### R7-CL-L2 (LOW, filed, pre-existing, trust root): a `commondir` file in home's own MAIN `.git` makes the gate adopt the foreign repository as home

- `Home.of` (`scripts/ci-capacity.py:2578-2586`) takes `common` from `git rev-parse --git-common-dir` run in `top`.
  Git honours `$GIT_DIR/commondir` for the main `.git` too.
- Evidence (world E): `<T>/home2/.git/commondir` is set to `<foreign>/.git`.
  - Real git in `home2` resolves its common dir to `<foreign>/.git`.
  - `Home.of(home2)` gives `roots = {ident(foreign)}`, `repo = "example.invalid/o/r"` (foreign's origin), and
    `holds(home main) = False`.
  - Separately, with home's `.git/commondir` naming the foreign `.git`: a push from `foreign` is treated as home.
    The runner got cwd `<foreign>` (hardened git), it reserved below the limit, and it wrote
    `<foreign>/.git/concurrency/` (observed True).
  - From home's main checkout the start is unread, yet git runs in `top`, which git itself resolves to the foreign
    repository.
- This needs write access to home's `.git`, which already allows anything (hooks, `include.path`). Git also calls
  that repository home, so this is no escalation. It is not induced by the fold.
- It is the main-checkout twin of R6-CX-B1, so I am recording it rather than calling it a BLOCKER.
- **Fix:** in `Home.of`, read `--absolute-git-dir` too, and raise CannotRun (deny) unless it equals `common` or its
  parent is `common/worktrees`.

### Observations (not findings)

- **Record files other than `commondir` (task 2):**
  - D1: `config.worktree` with `include.path` naming the foreign config is ignored by git without
    `extensions.worktreeConfig`. The real repository has it unset (`git config --get extensions.worktreeConfig`
    rc=1), so this is inert here.
  - D2: with the extension set in home, the include IS read. With the gate's real `hardened()` argv, the foreign
    `core.fsmonitor` marker did not fire. A first probe runner that skipped `hardened()` fired it, and that probe
    did not test the gate. That config is home's own by git's definition (the same as an `include.path` in
    `home/.git/config`).
  - D4: a `config` file in the record is ignored by git.
  - D3: a record `HEAD` symlinked to a foreign `HEAD` stays a root. Git then refuses the directory
    ("not a git repository", rc 128, with no upward walk), and the hook denies at and below the limit, the safe
    direction.
  - D5: a hand-made relative `gitdir` stays home.
- **Malformed records** (empty, unreadable, a directory, a leading space; worlds C6, C7, C8, C13): home's own
  `git worktree list` dies (`fatal: failed to read .git/worktrees/<id>/commondir`), so `Home.of` raises CannotRun.
  Every start, including from home's main checkout, is then denied at and below the limit. This fails closed, git
  itself is broken in that state, and it is not fold-induced.

## Per-world probes

Fixtures were built under `/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/cl-r7-probes/worlds`, using
`git init`, `git worktree add`, and hand edits (`probe.py`, `probe2.py` in the parent directory).
- The probes call `Home.of`, `Home.holds` and `hook()` with `limit=1` and an injected runner that records argv and
  cwd and runs git in that cwd.
- The command is `git push origin feat`. "At" means one in-progress CI run (on PR #9's branch); "below" means none.
- "reserved" means the home reservation file is non-empty after the call. "cwd" is the runner's cwd set.
- `<T>` is the fixture root.

| World | Real git common dir | In roots | holds | At the limit | Below the limit | Foreign `.git` written / marker | Agrees with git |
|---|---|---|---|---|---|---|---|
| A main checkout | home | yes | yes | deny (PR #9 + override), cwd home | reserved, cwd home | no / no | yes |
| A2 subdirectory of main | home | (subdir) | yes | deny, cwd home/sub | reserved | no / no | yes |
| B linked (`../..`) | home | yes | yes | deny, cwd wt | reserved | no / no | yes |
| B2 subdirectory of linked | home | (subdir) | yes | deny | reserved | no / no | yes |
| B3 `--relative-paths` (`gitdir` relative) | home | yes | yes | deny | reserved | no / no | yes |
| B4 added under a symlinked parent | home | yes | yes | deny, cwd realpath | reserved | no / no | yes |
| C1 absolute home common | home | yes | yes | deny | reserved | no / no | yes |
| C2 relative with `..` | home | yes | yes | deny | reserved | no / no | yes |
| C2b `../../worktrees/../` | home | yes | yes | deny | reserved | no / no | yes |
| C3 trailing CRLF | home | yes | yes | deny | reserved | no / no | yes |
| C3b trailing space | rc 128, not a repository | no | no | deny (unread), cwd home top | nothing printed or written | no / no | yes |
| C3c no newline | home | yes | yes | deny | reserved | no / no | yes |
| C3d `\r\n\r\n` | home | yes | yes | deny | reserved | no / no | yes |
| C4 symlink to home `.git` | home | yes | yes | deny | reserved | no / no | yes |
| C5 case-changed `HOME/.GIT` | home (different case) | **no** | **no** | deny (unread) | nothing | no / no | **false deny (L1)** |
| C6 empty | `git worktree list` dies | Home.of CannotRun | n/a | deny (CANNOT RUN), no calls | deny | no / no | fail-closed |
| C6b only a newline | rc 128 | no | no | deny (unread) | nothing | no / no | yes |
| C7 unreadable (000) | dies | CannotRun | n/a | deny | deny | no / no | fail-closed |
| C8 a directory | dies | CannotRun | n/a | deny | deny | no / no | fail-closed |
| C9 foreign absolute | foreign | no | no | deny (unread), cwd home top | nothing | no / no | yes |
| C10 symlink to foreign `.git` | foreign | no | no | deny (unread) | nothing | no / no | yes |
| C11 relative to foreign | foreign | no | no | deny (unread) | nothing | no / no | yes |
| C12 foreign + CRLF | foreign | no | no | deny (unread) | nothing | no / no | yes |
| C13 leading space | dies | CannotRun | n/a | deny | deny | no / no | fail-closed |
| C14 missing | rc 128 | no | no | deny (unread) | nothing | no / no | yes |
| C15 a symlink to a file naming foreign | foreign | no | no | deny (unread) | nothing | no / no | yes |
| C16 a FIFO | not run (git would block) | `_pointer` returns None | n/a | n/a | n/a | n/a | n/a |
| D1 `config.worktree` include, no extension | home | yes | yes | deny | reserved | no / no | yes |
| D2 the same + `extensions.worktreeConfig`, hardened runner | home | yes | yes | deny | reserved | no / **no** | yes (home's config) |
| D3 record `HEAD` → foreign `HEAD` | rc 128 | yes | yes | deny (CANNOT RUN) | deny | no / no | safe (L-obs) |
| D4 record `config` file | home (ignored) | yes | yes | deny | reserved | no / no | yes |
| D5 relative `gitdir` by hand | home | yes | yes | deny | reserved | no / no | yes |
| E home main `.git/commondir` → foreign | foreign | roots = {foreign} | home False, foreign True | deny, cwd foreign | reserved in **foreign** `.git` | **yes** / no | L2 (trust root) |

Real repository (read-only), compared against `git worktree list --porcelain` in the main checkout:
- 41 worktrees listed (the fold's 40 plus this review's), 0 prunable. `Home.of` gives 41 roots, and no listed
  worktree is missing.
- Every worktree's `--git-common-dir` is the main repository's `.git`.
- `holds` is True for the main checkout, this worktree, and `scripts/`.

Mutations, applied by hand in a scratch copy (`cl-r7-probes/mut`: `scripts/`, `.github/`, `.claude/`). Each was run
with `--self-test --part t5a`:

| Mutation | Result |
|---|---|
| control | 50/50, rc 0 |
| r5 "a worktree record need not name the path back" (re-anchored to the `gitdir` line alone; the anchor is unique) | rc 1, exactly 1 failure: the named row-43 R5-CL-B1 case |
| r6 "a linked worktree's record need not name home's common directory in commondir" | rc 1, exactly 1 failure: the named row-43 R6-CX-B1 case |

Consistency checks:
- The manifest has 303 entries, and `expected_mutations.py` pins `scripts/ci-capacity.py: 303`.
- `ci.yml` has a 58-shard matrix. `ci-capacity.json` says `heavy_jobs_per_heavy_run` 59
  ("verify + 58 shards"), and the row-9 cases pin 59.
- `sweep-costs.json` prices ci-capacity at 101 s (69.98 s × 1.44).

## Commands

| Command | rc | Result |
|---|---|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 | 667/667 |
| `python3 scripts/check-run-hook.py --self-test` | 0 | 187/187 |
| `python3 scripts/sweep-costs.py --fit` | 0 | FITS: 7743 mutations in 58 shards; schedule 7628/7680 s (1% spare), other 3844/4080 s |
| probes (`probe.py`, `probe2.py`) | 0 | the table above |
| mutations by hand (`runmut.py`) | n/a | control green; both killed by their named case only |

## NOT RUN

- C16 (a `commondir` that is a FIFO): real git was not run there, since it would block. Only `_pointer` was
  observed, and it returns None.
- `gh pr create` in the redirected worlds: only `git push` was probed per world. The fold's own row-43 case covers
  `gh pr create` in the foreign and missing worlds.
- The full mutation sweep: only the two named mutations were run.
- The `--fail-hook` path in the redirected worlds.

VERDICT: CONVERGED
