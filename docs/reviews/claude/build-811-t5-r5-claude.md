Reviewed head: 3897bae6d0e6cc11bed3ab6d55edae595113f787

# Round 5 — `build-811-t5` — Claude half (adversarial, scoped to the r4 fold `99f594e3..3897bae6`)

Past the round cap (`review-method.md` §0 Q4c): only a BLOCKER is fixed before merge. One BLOCKER found, in the
POSITIVE half's root set (`Home.of`), which the fold made load-bearing for repository identity but did not cover;
one LOW, filed.

All probes ran in scratch fixtures under the session scratchpad (outside the repository), calling `hook()` from the
reviewed file with an injected runner that records every argv; real git 2.49.0 for git, a fake for gh. No network,
no real `gh`.

## Findings

### R5-CL-B1 — BLOCKER — a stale worktree path reused by an unrelated repository is home

`scripts/ci-capacity.py:2507-2517` (`Home.of`: the roots are the inodes of whatever is NOW at each path
`git worktree list` names) with `:2519-2535` (`Home.holds`: a boundary whose inode is a root is home) and
`:2576` (`at = cwd if place.holds(cwd)`: gh and git then run in that directory).

`git worktree list` keeps a linked worktree whose directory was deleted by hand (`rm -rf`, not
`git worktree remove`) until it is pruned, and does not even mark it `prunable` once something at that path has a
`.git` again (it checks only that `<path>/.git` exists). So if an unrelated repository is later cloned at the same
path, `Home.of` takes the NEW directory's inode as a home root, `holds` stops at its `.git` and answers True, and the
hook treats a start in a foreign repository as home's. This is exactly the class this fold set out to close (a
directory git treats as a different repository judged home); the fold checked the boundary, not that the boundary
belongs to home.

Input (fixture `w` = home; `wt` = `git -C w worktree add wt other`, then `rm -rf wt`, then
`git clone <unrelated repo> wt`):

- `git -C w worktree list --porcelain` still names `wt` → True; `Home.of(w).holds(wt)` → **True**;
  `git -C wt rev-parse --git-common-dir` (real git) → `wt/.git` (a different repository).
- Hook, cwd `wt`, `git push origin feat`, home at the limit (one in-flight heavy run), argv traced: the hook runs
  `git -C wt config --get-all remote.origin.push`, `git -C wt config --get-all branch.feat.merge`,
  `git -C wt show-ref …`, `git -C wt rev-parse …`, `git -C wt rev-parse --git-common-dir` — **git with the foreign
  repository as its repository, reading its configuration**.
- `gh pr create --fill` from `wt`: `git -C wt symbolic-ref --short -q HEAD`, `git -C wt rev-parse --verify -q
  feat^{commit}`, and the reservation is **written into the unrelated repository's**
  `wt/.git/concurrency/ci-reservations.json` (`{"holder": "wt", "kind": "pr-create", "branch": "feat", …}`); home's
  file stays `[]`.
- gh runs with cwd `wt` and no `-R` (`:537`, `:595`), so real gh lists the UNRELATED repository's runs. With a
  runner whose gh answers for the repository the cwd's origin names (as gh does with no `-R`), at home's limit:
  `git push origin feat` → **no output (admitted silently)**, `gh pr create --fill` → **no output (admitted
  silently)**. Control, the same repository at its own path: **deny**. The DECIDED rule (a push for an unrelated
  repository is refused at the limit) is broken. The gh modelling is an assumption about gh's cwd resolution; the
  config read and the foreign-`.git` write above are traced directly and stand without it.

Severity: BLOCKER under the brief's definition on two counts (the hook reads a foreign repository's config and
writes into its git directory; an unrelated repository's start is admitted at the limit). Not fix-induced by r4; it
is reached through the same predicate (`holds`) the Phase 6 stop condition made the only positive test.

**Fix (no git run in the candidate, file system only):** accept a root only when its `.git` resolves to home. In
`Home.of`, after reading `worktree list`, keep a listed path only if (a) `path/.git` is a directory whose realpath is
home's common directory (the main worktree), or (b) `path/.git` is a file whose `gitdir:` realpath is
`<home common dir>/worktrees/<id>` AND that directory's `gitdir` file's realpath is `path/.git` (git's own
back-pointer); drop `prunable` records too. Equivalently do the same check in `holds` at the boundary.
Case (new row): the stale-path-reused world above — at the limit a deny naming PR #9 and the override for a push and
for `gh pr create`; below it nothing printed and nothing written in home's file or in `wt/.git`; no git or gh argv
naming `wt`; control: a live linked worktree of home (and a directory in it) still reserves its branch. One mutation
per clause (a), (b)'s forward pointer, (b)'s back-pointer.

### R5-CL-L1 — LOW (file) — an invalid `.git` directory is a boundary to the hook but not to git: lost reservation

`scripts/ci-capacity.py:2530`. `holds` stops at ANY `.git` entry; git's discovery (`setup.c`,
`setup_git_directory_gently_1`) skips a `.git` DIRECTORY that fails `is_git_directory` and keeps walking up.

Input: `mkdir w/fixture w/fixture/.git` (empty). Real git in `w/fixture`: common dir `w/.git`, toplevel `w` (home).
Hook, cwd `w/fixture`, `git push origin feat`: `holds` → False → `unread`. At the limit: deny (safe). Below the
limit: no output and home's file `[]` — **a push to home's remote holds no reservation**. Same shape for a directory
with `HEAD` + `objects/` + `refs/` whose `HEAD` git rejects (`validate_headref`): `_is_git_dir` says boundary, git does
not. Safe direction at the limit, so LOW. Fix: treat `p/.git` as a boundary only when it is a file (git dies on an
invalid gitfile: unread is right there) or `_is_git_dir(p/.git)`.

## Probes that held (no finding)

| Probe (cwd or command; home `w`) | `holds` | at limit | below limit | argv naming the foreign repo |
|---|---|---|---|---|
| bare repo nested `w/nested.git`, and its `refs/`, `objects/`, `hooks/`, `refs/heads` (push) | False | deny | none, `[]` | none |
| same, `gh pr create --fill` in `nested.git/objects` | False | deny | none, `[]` | none |
| `git -C nested.git push origin feat` from `w` | — | deny | none, `[]` | none |
| `cd nested.git/refs && git push origin feat` from `w` | — | deny | doubt reserved in home (branch null) | none |
| `w/gfile/.git` FILE `gitdir: <foreign>/.git` (and a subdirectory) | False | deny | none, `[]` | none |
| a foreign repository's linked worktree inside `w` | False | deny | none, `[]` | none |
| `GIT_DIR=…`, `GIT_DIR=… GIT_WORK_TREE=…`, `env GIT_DIR=…`, `export GIT_DIR=…;`, `--git-dir=`, `--git-dir X`, `--work-tree=`, `GIT_CEILING_DIRECTORIES=w`, `-c safe.bareRepository=explicit`, `GIT_DIR=… gh pr create` | — | deny | doubt reserved in home (branch null) | none |
| symlink in home → foreign repo; symlink in home → nested bare | False | deny | none, `[]` | none |
| `cd lnF && …`, `cd lnF/.. && …` from `w` | — | deny | doubt reserved in home | none |
| symlink outside → home | True | deny | reserves `feat` in home | — |
| home root; home's linked worktree and a subdirectory; a directory named `*.git` with only `refs/` | True | deny / own-run admit | reserves its branch | — |
| cwd inside home's own `.git`, and `.git/refs` (the fold's stated choice) | False | deny | none, `[]` (unread: counted at the limit, no reservation below; `--fail-hook` places it at home's top and releases nothing, correct) | — |
| `.git` garbage file in a subdirectory (git: fatal invalid gitfile) | False | deny | none | — |
| R4-CX-L1: unreadable cwd (deleted, mode 0) inside and outside home | row 42 passes on this head; its mutation is killed (below) | | | |

`safe.bareRepository=explicit` (git refuses an implicit bare repository) can only make git fail where the hook says
`unread`: the safe direction.

## Mutations (applied by hand to a `git archive HEAD` copy under the scratchpad; full `--self-test` each)

| Entry | Named case failed | Other failures | Tally |
|---|---|---|---|
| Home.holds stops only at a .git entry | row 41 ×1 | 0 | 663/664 |
| a git directory needs no HEAD | row 41 ×1 | 0 | 663/664 |
| a git directory needs no objects/ | row 41 ×1 | 0 | 663/664 |
| a git directory needs no refs/ | row 41 ×1 | 0 | 663/664 |
| an unreadable cwd is judged outside home | row 42 ×1 | 0 | 663/664 |
| the 55 check reads the table's own value on both sides (renamed row 9) | "a shard added … drift on the 55" ×1 | 1 (its sibling "a table whose 55 became 56") | 662/664 |

Each anchor occurs exactly once in the file. Pins: `scripts/mutations/ci-capacity.json` has 298 entries =
`expected_mutations.py` 298. Shards: ci.yml matrix 54; table `heavy_jobs_per_heavy_run` 55 (verify + 54); row-9 pins
55/56; price 89 s (control, recontrol, mutation) with 298 mutations in `sweep-costs.json`.

## Commands

| Command | rc | Result |
|---|---|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 | 664/664, 37 s wall |
| `python3 scripts/check-run-hook.py --self-test` | 0 | 187/187 |
| `python3 scripts/sweep-costs.py --fit` | 0 | 7728 mutations in 54 shards; FITS schedule 7586/7680 s (1%), other 3823/4080 s (6%) |
| 6 hand-applied mutants, full self-test each | 1 each | table above |

## NOT RUN

- The real `gh` (forbidden). R5-CL-B1's "admitted at the limit" leg depends on gh resolving the repository from the
  cwd's origin when no `-R` is given; it was modelled, not observed. The foreign config read and the write into the
  foreign `.git` were traced directly.
- Whether the foreign-config `git fetch` path (`:1298`, `merge-tree` precheck for a push to a branch with an open PR)
  runs a configured program (`core.sshCommand`) from the stale-path repository: one attempt did not reach the fetch
  (the push read as a doubt first); not established either way.
- `GIT_OBJECT_DIRECTORY`/`commondir`-based git directories without `objects/` in the Bash shell's environment
  (backlog-level: the hook's environment stands for the shell's, already noted in the repo-trust review).
- Linux and bash 5; macOS only.

VERDICT: NOT CONVERGED
