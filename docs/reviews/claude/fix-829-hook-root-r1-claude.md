Reviewed head: 3cad163a61e88441422a72e71342ea0f190cee77

# fix-829-hook-root, round 1, Claude half (adversarial)

Subject: backlog #829, `git diff origin/master...HEAD` (`.claude/hooks/run-hook.sh`, `scripts/check-run-hook.py`).
Every experiment ran on `git archive` copies under the scratchpad (`review-829-cl/{head,master,patched}`), with
`GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1`. No real hook was run against the live session.

## What was verified (not findings)

- (e) `python3 scripts/check-run-hook.py --self-test` on the HEAD archive: `209/209 self-test cases passed`, rc 0,
  101 s. Mutants n1–n7, n4b, m10 (re-anchored) and M26 (killer reduced to CI27) are each reported `killed`.
- (e) FAILS-IF is red on origin/master's launcher. Running HEAD's checker `main()` with
  `launcher=<master archive>/.claude/hooks/run-hook.sh` gives rc 1, and the ⭐ FAILS-IF world fails with
  `got (7, '.../cirogue/.claude/hooks/probe.sh') want (7, '.../main/.claude/hooks/probe.sh')`. W8, W9, W14 and the other
  eight foreign cases are red there too.
- (e) `scripts/mutations/check-run-hook.json`: all 51 manifests' anchors occur exactly once in HEAD's
  `check-run-hook.py`, and every `expect` case name appears in the self-test output. No manifest mutates
  `run-hook.sh` directly, so the in-script MUTANTS list is the launcher's coverage. I did NOT run the
  `check-plan-code.py --mutate` sweep for this manifest, because 51 × ~100 s does not fit a 270 s call.
- (c) ci-capacity: the `ci-capacity*` branch (`run-hook.sh:99-104`) is byte-identical, and `not_run` is reached only in
  the `else` branch, so its routing is unchanged. Usage-pace: the cwd in the main checkout or a proven worktree reaches
  the same `root` as before, so #513's resolution is unchanged there. It CHANGES in two documented cases: a foreign cwd
  now resolves the PROJECT's main checkout (the fix), and a walked checkout with CLAUDE_PROJECT_DIR unset is now NOT
  RUN with the fixed JSON line, where it used to run. Both are intended.
- (d) `git_clean` unsets every exported `GIT_*` (`compgen -e`) and runs under `perl alarm 5`. In my test, with the cwd
  in a worktree and `GIT_DIR`/`GIT_COMMON_DIR`/`GIT_WORK_TREE` all naming a foreign repo, the worktree's copy still
  ran. `GIT_CONFIG_PARAMETERS` setting `core.worktree` did not steer it either.
- Robust: a symlinked CLAUDE_PROJECT_DIR, a trailing slash, a wrong-case path (APFS), and the `/var` → `/private/var`
  form all still ran the worktree's own copy. None fell through to main, the r1 shape the 10-26 review rejected.

## Findings

### R1-CL-M1 — MEDIUM — a foreign directory whose `.git` points at the project's git dir is "proven" and its own hook runs (claim (a) refuted)

`.claude/hooks/run-hook.sh:135-139`. The proof is "git, asked at the walked checkout, names THAT checkout as top
level AND the project's common dir". git reports exactly that for any directory whose `.git` merely REFERENCES the
project's repository, because git derives the top level from where it found `.git`, not from the project's worktree
registry. A tar or zip archive can carry each of these shapes. `git clone` cannot, since git refuses `.git` paths in
a tree. Script: `review-829-cl/exp1.sh`, with `CLAUDE_PROJECT_DIR=$X/P` (P a repo with a worktree W):

| cwd | `.git` there | HEAD launcher | origin/master launcher |
|---|---|---|---|
| `A` | file `gitdir: $X/P/.git` | `RAN:FOREIGN-A` rc 0 | `RAN:FOREIGN-A` |
| `A2` | file `gitdir: ../P/.git` (relative, no absolute path needed) | `RAN:FOREIGN-A2` | same |
| `B` | dir with `commondir` = `$X/P/.git` + `HEAD` | `RAN:FOREIGN-B` | same |
| `B2` | dir with relative `commondir` `../../P/.git` | `RAN:FOREIGN-B2` | same |
| `C` | symlink → `$X/P/.git` | `RAN:FOREIGN-C` | same |
| `D` | file `gitdir: $X/P/.git/worktrees/W` (impersonates worktree W) | `RAN:FOREIGN-D` | same |

This is not a regression, since master runs them too. It is a residual hole in the defect the PR closes: the header
(`run-hook.sh:10-13`) says "Any other repository (... a stray `.git`) is never trusted", and that claim is false for
these shapes. A relative `gitdir: ../../.git` or a `.git` symlink in an archive unpacked anywhere inside the project
(for example the existing `./clone/` or a scratch dir) needs no knowledge of absolute paths.

**Fix (sketch, tested):** also require `root` to be a worktree the PROJECT has registered. The registry lives in
`<common>/worktrees/*/gitdir` plus the main worktree, and a foreign directory cannot write it. For example, after the
string comparison:

```bash
wl=$(git_clean -C "$proj" worktree list --porcelain -z 2>/dev/null | tr '\0' '\001' && echo .) || wl=
case $'\001'"${wl%.}" in *$'\001'"worktree $root"$'\001'*) ;; *) root=$proj;; esac
```

Applied to a copy (`review-829-cl/patched`): A, A2, B, B2, C and D all run `RAN:main`, W runs `RAN:worktree`, and
HEAD's checker over the patched launcher reports `ok — every world as required — 110 world(s)`, rc 0. It costs a
third git call only off the project-dir fast path. A case per shape (at least the `.git` symlink and the relative
`gitdir:` file) should pin it, with a mutant that drops the registry check.

### R1-CL-L1 — LOW — any broken stray `.git` makes every hook NOT RUN, gates included (fail-open), where an empty `.git` directory runs the project's copy

`run-hook.sh:135-136`. The "git cannot read" NOT RUN is justified for a pruned worktree, the 10-26 review's r1. It
also fires for ANY unreadable `.git` inside the project, though. With the cwd at `P/fx`, where `P/fx/.git` is an empty
FILE, the result is `run-hook: NOT RUN probe.sh — git cannot read the repository at .../P/fx`, rc 1, so
`block-default-branch-push.sh` and the plan gate do not run, while a `git -C <project> push origin master` issued from
that cwd is still a real push. With an empty `.git` DIRECTORY at `P/fy`, git walks past it, the proof fails, and the
result is `RAN:main`. Master was also NOT RUN here (no hook in `fx`), so this is not a regression. But the PR
widens the trusted set everywhere except this one shape. A pruned worktree is recognisable without parsing:
`git_clean -C "$proj" worktree list --porcelain` lists it as `prunable`, or it is absent. Consider NOT RUN only when
`root` was registered and is now unreadable, and the project's copy otherwise. Or at least add a case that pins
today's choice for a non-worktree broken `.git`, so it is a decision and not an accident. (`.remember/.git` in the real
checkout IS readable: git returns its own common dir and top level, so `.remember/` now correctly gets the project's
hooks.)

### R1-CL-L2 — LOW — the #829 row's literal "Fix:" ("never the cwd's") is not what shipped; the departure should be stated on the row

(f) Keeping a proven project worktree on its OWN copy follows the 10-26 hook-launch ADR, which the row itself says to
review first, and #867 is filed for the worktree case. So I judge the scope call sound: #829's FAILS-IF (a scratch
repository) is met, red on master and green on HEAD. The row text still says "resolve every hook from
$CLAUDE_PROJECT_DIR's checkout ..., never the cwd's", though, and a reader closing #829 against that sentence will
think a worktree routing defect was fixed. When ticking #829, note that "the project's worktrees still run their own
copy (ADR 10-26); that is #867", or cross-reference #867. R1-CL-M1's shape D (impersonating a worktree) shows why
"proven worktree" needs the registry check either way.

## Not findings (checked, held)

- (b) No new NOT RUN is reachable from the main checkout or a project worktree with CLAUDE_PROJECT_DIR set: the fast
  path `root == projp` needs no git, and a live worktree always proves. The new exits are `not_run` (exit 1, one
  stderr line) and, for usage-pace, `usage_not_run` (exit 0, fixed JSON), the same channels as the missing-hook
  path. A hung git is killed at 5 s and becomes the same NOT RUN. Nothing exits 2 or blocks.
- Paths with spaces, glob characters or a trailing newline: every comparison is quoted, and `projp`/`seen` keep the
  sentinel. W13 (newline) passes on HEAD.

VERDICT: NOT CONVERGED
