Reviewed head: a7c75cef139f2ebbdc3050835e308d5f63aa0f7c

# fix-790-anchors-only, round 1, Claude half (adversarial)

Subject: Task 1 of `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`, backlog #790. The change adds
`check-plan-code.py --anchors [ROOT]`, calls it from `.githooks/pre-push` and from CI `verify` (W-1), and rewrites
`docs/process-checklists.md` rule 4. Diff: `git diff origin/master...HEAD`, 8 files.

## What I ran (at a7c75cef)

| Command | Result |
|---|---|
| `python3 scripts/check-plan-code.py --anchors` | rc 0, `113 manifests, 8228 entries`, 3.5 s wall |
| `python3 scripts/check-plan-code.py --self-test` | rc 0, `614/614 passed`, 83 s |
| `python3 scripts/check-plan-leak.py --self-test` | rc 0, `120/120 self-test cases passed`, 39 s |
| The hook, run from a temporary git repository holding one manifest whose anchor is not found | rc 1, `pre-push: REFUSED`; the hook blocks |
| The hook with `GIT_DIR=<this worktree's gitdir>`, run from a directory outside the tree | the skip fires: `no scripts/mutations/ in <scratch dir>`. Finding M2 |
| `--anchors` over built worlds: an unreadable target (mode 000), a non-UTF-8 target, a non-dict entry, a directory named `sub.json`, a missing target | rc **0**, rc **0**, rc 1 (traceback), rc 1, rc 1. Finding M1 |

The full mutation sweep was not run, as the brief said. The two new mutations were checked by reading them:
dropping `return 1` falls through to `return 0`, so case 2 goes red; `return 2` → `return 0` on an empty directory
turns case 5 red.

## Answers to the brief's four questions

1. **Same resolve as the harness?** Mostly. Both use `load_manifests(root)` for the same `sorted(glob("*.json"))`,
   and both run `anchor_problems`, so the rule is the same: each edit is applied in sequence and must match exactly
   once. `run_mutations` (line 3440) applies the same rule late, on the staged copy. **There is one divergence,
   and it fails open (M1):** a target that cannot be read or decoded is refused by the harness but passes `--anchors`.
2. **Can the pre-push skip fire in this repo and fail open?** Yes (M2). It fires for `git --git-dir=… push`
   run from outside the tree.
3. **Does the CI step run on every PR, and does its failure fail the job?** Yes. `verify` has no job-level `if:`
   and no `paths:` filter. It runs on `pull_request` to master, on `push` to master and `batch/**`, and on the
   schedule. The step has no `continue-on-error`, so a non-zero exit fails the job. If the self-test step before
   it fails, this step is skipped, but the job is already red.
4. **Can each new case fail for the reason its name claims?** Cases 1 to 5 can: each builds its own world, and
   case 4 goes through `main([...])`. The two wiring cases, W-1 and the pre-push case, match a string, so they
   can pass while the wiring is broken (L1). Two clauses of `anchors_main` have no case at all (L2).

## Findings

### M1 (MEDIUM): `--anchors` reports "every mutation anchor resolves exactly once" for a target it could not read

`scripts/check-plan-code.py:2342`. `_read` turns `OSError` and `UnicodeDecodeError` into `None`. Then
`anchor_problems` reaches `if src is None: continue` (line ~2296). That line's comment says "an unknown target is
refused by its own rule, not here", but in `--anchors` no such rule exists. `load_manifests` checks only
`is_file()`, and the harness's refusal lives in the `--mutate` path: the home-escape loop, lines ~2620-2626,
reports `CANNOT RUN — unreadable`, and crashes on a decode error. So a manifest that the harness refuses gets
rc 0 here, along with the all-clear line at 2351, which counts the entries it READ rather than the ones it
resolved.

**Failure scenario, reproduced:** a target with mode 000, or one containing a stray non-UTF-8 byte (for example
from a paste), holds a manifest whose anchor matches nothing. `--anchors` prints `every mutation anchor resolves
exactly once — 1 manifests, 1 entries` with rc 0. The pre-push hook and W-1 both pass, and the sweep then refuses
the manifest. This is the house rule *"cannot run" is a FAILURE, never a pass*, and it breaks the function's own
docstring: "A resolve over nothing is never a pass." **Fix:** in `anchors_main`, an unreadable target should be a
problem, either rc 2 CANNOT RUN naming the target, or rc 1. Add a case for each.

### M2 (MEDIUM): the pre-push skip fires in this repository whenever the push runs with `--git-dir` from outside the tree

`.githooks/pre-push:15-22`. `top=$(git rev-parse --show-toplevel)`. When `GIT_DIR` is set without
`GIT_WORK_TREE`, git treats the current directory as the top of the work tree, so `top` becomes whatever
directory the push was started from. `$top/scripts/mutations` does not exist there, so the step prints its
"steps aside" line and the push goes on to the plan-leak check alone. `check-plan-leak.py` names this invocation
shape as a real one: its docstring, line 63, r2 F3, says `git --git-dir=… push` from another directory. The hook's
comment says the skip is "the plan-leak suite's bare worlds, never this repository", which is refuted.

**Failure scenario, reproduced with the hook run directly** (`GIT_DIR=<.git/worktrees/fix-790-anchors-only>`,
cwd the scratch directory): `pre-push: no scripts/mutations/ in <scratch> — no mutation anchors to resolve`. A
fold commit with an unbound anchor that is pushed this way reaches the remote. That is exactly backlog #790's
FAILS IF. CI still catches it, but only after the push.

**Fix:** derive the tree from the git dir instead of from the current directory. For a linked worktree, use
`$(git rev-parse --git-dir)/gitdir`'s parent; for the main checkout, use the parent of `--git-common-dir`. Or fail
closed: refuse when `scripts/mutations/` is missing but the repository's HEAD tree has it (`git cat-file -e
HEAD:scripts/mutations`), and keep the skip only for repositories whose commits lack it, which are the suite's
worlds.

### L1 (LOW): the two wiring cases pass when the wiring is broken

`scripts/check-plan-code.py:9921-9926`.

- The W-1 case looks for `"\n        run: python3 scripts/check-plan-code.py --anchors\n"` anywhere in `ci.yml`.
  Its name says it is in "verify's job". The case still passes if the step is moved into `mutation-sweep`, which is
  skipped on master pushes (`if:` at line 1291), or if it gains `if: false` or `continue-on-error: true`.
- The pre-push case looks for `check-plan-code.py" --anchors` anywhere in the hook. It still passes if the call
  is moved into the `else` branch, after the `exec`, or behind `|| true`.

Nothing else runs the hook's anchor branch. `check-plan-leak.py --self-test` copies the hook into worlds that have
no `scripts/mutations/`, so it only ever takes the skip. That makes the hook's blocking behaviour, the clause
backlog #790 names, untested. I verified it by hand above, and the hook blocks at a7c75cef.

**Failure scenario:** a later edit wraps the call as `... --anchors "$top" || true`. Every case stays green, and
the hook stops refusing.

**Fix:** parse the W-1 step from `verify`'s step list and assert that it has no `if:` or `continue-on-error`. For
the hook, add a case to `check-plan-leak.py`'s suite (it already builds hook worlds) with one bound manifest and
one unbound manifest, asserting rc 0 and rc ≠ 0.

### L2 (LOW): two clauses of `anchors_main` have no case, so a mutant of either survives

`scripts/check-plan-code.py:2332` and `2344`.

- `bad = list(problems)` could become `bad = []`. Then a manifest whose target does not exist, or whose JSON is
  invalid, or that is empty, or that repeats a name, passes `--anchors` with rc 0. `anchor_problems` skips the
  unknown target and no case feeds a `load_manifests` problem.
- The `except (OSError, UnicodeDecodeError)` → rc 2 branch has no case either.

**Failure scenario:** a refactor drops the `problems` from `load_manifests`, and a manifest named for a deleted
script passes the hook and W-1. The sweep catches it later, but after the push.

**Fix:** add one case, a manifest whose target is missing → rc 1 naming it, and a mutation `bad = list(problems)`
→ `bad = []`. Optionally add a manifest that is not valid UTF-8 → rc 2.

### L3 (LOW): `--anchors` silently overrides the other modes

`scripts/check-plan-code.py:10017`. `--mutate . --anchors` runs only the anchors pass and returns rc 0 without
mutating anything. `--anchors --only scripts/x.py` ignores `--only` and resolves every manifest. Retired flags
(`--evidence`, `--compare`) given with `--anchors` skip their retirement refusal.

**Failure scenario:** a CI or script edit that appends `--anchors` to the existing `--mutate .` invocation turns
the sweep step into a one-second green. **Fix:** refuse `--anchors` combined with `--mutate`, `--only` or any
mode flag (rc 2), the way `shard_mode_refusal` does for shard flags.

### L4 (LOW): a dirty working tree can block a clean push, with no documented way out

`.githooks/pre-push:17`. The hook comment and checklist rule 4 cover one direction: an uncommitted fix can hide a
committed unbound anchor. They do not cover the reverse. A work-in-progress manifest edit that is not committed
yet blocks a push of commits that are clean. `ALLOW_PLAN_LEAK=1` does not bypass this step, and `--no-verify`
needs `ALLOW_DANGEROUS_PUSH=1`.

**Failure scenario:** mid-fold, the coordinator pushes the previous commit for CI and is refused over an anchor
that commit does not contain. **Fix:** document the direction and its remedy (commit, or set the WIP aside before
pushing), or resolve over the pushed commits (`git archive <local_sha>`) instead of the working tree.

## Verdict reasoning

M1 is a fail-open in the very command whose purpose is to refuse. M2 lets the skip that is "never this
repository" fire in this repository, which defeats the backlog's own FAILS IF clause. Neither is a BLOCKER:
CI's W-1 reads the commit, M2's path does not exist there, and M1 needs an unreadable target. Both are cheap and
clearly specified fixes, so they should be folded before merge.

VERDICT: NOT CONVERGED
