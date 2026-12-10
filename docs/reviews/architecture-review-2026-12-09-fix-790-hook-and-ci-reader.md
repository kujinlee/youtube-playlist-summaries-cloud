Reviewed head: 234b65ab983dd7f69bc55c4de622826b21b194b4

# Architecture review (Phase 6, short form) — the #790 pre-push hook and the W-1 ci.yml reader

Convened 2026-12-09 on THRASHING, armed by `docs/reviews/coordinator/fix-790-anchors-only-r3-coordinator.md`.
Subject: branch `fix-790-anchors-only` at the head above (backlog #790). Components: `.githooks/pre-push` (the
`pre-push-hook` component) and `anchors_ci_problems` in `scripts/check-plan-code.py` with its cases (the
`wiring-cases` component). `CONTEXT.md` and `docs/adr/` were read; no ADR decides either component.

## Thrashing evidence

| Round | Component | Finding | Caused by |
|---|---|---|---|
| r2 | pre-push-hook | CL2-L1, CL2-L2 | r1's X-H2 fold (the `gitdir`-file read) |
| r2 | wiring-cases | CL2-L3 | r1's X-M3 fold (a step-level denylist) |
| r3 | pre-push-hook | X3-H1 (two `.git` files naming one git dir) | r2's CL2-L1 points-back test |
| r3 | wiring-cases | X3-M1 (`needs:` a skipped job), X3-M2 (an escaped `"if"` key) | r2's CL2-L3 allow-list |

Two consecutive rounds whose findings came from the previous round's fix, in each of two components: the arming
condition holds for both. X3-M3 (a `--separate-git-dir` checkout refused) is not fix-induced; it predates the branch.

## Can a redesign remove it? Yes, for both

- **The hook guessed which tree it was in.** Each round read a recorded path (the `gitdir` file, then a
  points-back test over it) and each round found a layout where the record lies. The redesign reads no record: git
  starts the hook at the top of the pushed tree, so `git rev-parse --show-toplevel` names it, and git resolves the
  rest.
- **The reader proved a negative over YAML.** A denylist is always one shape short (`continue-on-error`, then
  quoting, then `needs` and escapes). The redesign is an allow-list at every level that FAILS CLOSED on any syntax it
  cannot read as a plain key.

## Premise measurements (git 2.49.0, real pushes to a local bare remote)

| Layout | `--show-toplevel` is the pushed tree? |
|---|---|
| main checkout; a subdirectory of it | yes |
| linked worktree; relative-paths worktree | yes |
| X3-H1, both halves (moved tree and the copy in its old path) | yes |
| `--separate-git-dir` checkout (X3-M3) | yes |
| `--git-dir` + a `--work-tree` naming the right tree | yes |
| ⛔ `--git-dir` (or `GIT_DIR`) with no work tree, from outside any tree | **no — git takes the cwd as the top** |
| ⛔ the same, from inside ANOTHER checkout | **no — that checkout's anchors would be read (r1's X-H2 reopened)** |

The two ⛔ rows REFUTED the premise as first written ("refuse if it fails or is empty": it never fails there).

**Amendment:** `top` is accepted only if git, run in `top` with `GIT_DIR`, `GIT_WORK_TREE` and `GIT_COMMON_DIR`
cleared, resolves the same `--absolute-git-dir` as the hook, both compared as physical paths (`pwd -P`). Anything
else refuses. Under it both ⛔ rows refuse, as does `--git-dir` + a `--work-tree` naming the wrong tree; every
other row reads the right tree. The clearing is `unset` in a subshell, because `env -u` is not POSIX.

## Decision

Both redesigns are folded as the r3 fix (one commit). The hook keeps the anchors call, the plan-leak `exec` and the
"no check-plan-code.py beside this hook" branch; the `gitdir`-file read, `_points_back` and the `GIT_WORK_TREE`
branch are deleted. The reader allows, and only allows:

| Level | Allowed keys |
|---|---|
| workflow | `name`, `on`, `permissions`, `concurrency`, `jobs` |
| `verify` job | `runs-on`, `timeout-minutes`, `steps` |
| W-1 step | `name`, `run` |

A quoted or escaped key, an anchor, alias or merge (`&`, `*`, `<<`), a tag, a flow collection, a block scalar, an
odd indent or a quoted job name is UNREADABLE and never compared. A key given twice, or a second `verify` job, is a
problem.

**Narrower than the r3 coordinator's list, deliberately:**
- **`env` is NOT allowed at the workflow level.** `BASH_ENV` set there is sourced by the step's non-interactive
  bash, which can make the step exit 0 without running the check.
- **The job omits `name` and `env`** because the real `verify` job uses neither; an allow-list grows by need.
- **`defaults` is allowed nowhere** (`defaults: run: shell:` replaces the step's command).

## Bounds

- **The reader cannot see GitHub's own semantics.** It reads text; it proves the step is present, unconditional and
  runs the check, not that GitHub schedules the job (a disabled workflow, a branch-protection setting or a runner
  outage are all invisible).
- **`on:` is not read.** The triggers today are `pull_request` → `master`, `push` → `master` and `batch/**`, and a
  `schedule` (`30 8 * * *`); the real-ci.yml case names them, so a change shows in review, not in this gate. A
  `paths-ignore` or `paths` filter added under `on:` would skip the job and is NOT caught.
- **The reader reads ONE step, and does not model what one step does to the next** (r4 CL4-L2, declined under
  the round cap). An EARLIER step of `verify` can reach W-1 without touching any key the reader checks: it can
  write `BASH_ENV=…` to `$GITHUB_ENV` (W-1's bash then sources that file), prepend a `python3` shim through
  `$GITHUB_PATH`, or overwrite `scripts/check-plan-code.py`. Refusing a workflow-level `env:` does NOT close the
  BASH_ENV route; only review sees these.
- **The hook runs only where it is installed** (`scripts/install-git-hooks.sh`, per clone); CI's W-1 step is the
  backstop. A push from a bare repository has no tree and refuses.
