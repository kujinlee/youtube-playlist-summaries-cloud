Reviewed head: b6786cf4e241f88a30d4c2a3d1f65387e79c9982

# Round 4 (the round cap) — `prune-batch-landed` (backlog #982) — Claude half

Codex is skipped by alternation. The focus is the r3 fold, `git diff a454bfd0a..HEAD` (commit 15cf37f38), read in the
context of `git diff origin/master...HEAD`. At the cap, only a BLOCKER reopens the branch. Every finding below has
its true severity.

## Findings

### R4-CL-B1 — BLOCKER — a CI gate on this branch is red: `check-fixture-variation.py` (exit 1, 10 parameters)

- **Where.** `.github/workflows/ci.yml:864` runs `python3 scripts/check-fixture-variation.py` on every PR. At HEAD it
  prints `FAILED — 10 parameter(s) never varied by any case` and exits 1:
  - `check-stalled-work.py:1423` `archived_aware(main=, present=)`;
  - `prune-merged-worktrees.py` `evaluate(published=)`;
  - `prune-merged-worktrees.py:534` `evaluate_detached(b=, row=, now=, refused=, landed=, unfetched=, published=)`,
    which has exactly one direct call site in the suite.
- **Scenario.** The branch is pushed and its PR's `ci.yml` job goes red on this step. The branch cannot merge.
- **When it went red.** I extracted each commit with `git archive` and ran the check on it:

  | Commit | Result |
  |---|---|
  | `origin/master` | rc 0 |
  | `af9e65183` (the feature) | rc 0 |
  | `b6e39ea61` (the r1 fold) | rc 1, 3 parameters: `archived_aware` ×2, `evaluate.published` |
  | `62616940a` (the r2 fold) | rc 1, 10 parameters |
  | `a454bfd0a` | rc 1, 10 parameters |
  | HEAD | rc 1, the same 10 parameters |

  No earlier round reported it: no review file for this subject mentions fixture variation, and Codex r3 did not
  run the check.
- **Caused by the r3 fold?** No. The r1 and r2 folds caused it. The r3 fold left the set unchanged.
- **Fix.** Either vary each parameter, or add each key to `EXEMPT` (`scripts/check-fixture-variation.py:1578`) with
  the reason one value is right. Varying needs a second `evaluate_detached` call, or `published` passed as a
  non-default value to `evaluate`. The exemption route is what the existing `evaluate.*` entries use: a helper
  reached through `evaluate` and varied by the `_world` cases. Then re-run the check and confirm it exits 0.

### R4-CL-H1 — HIGH — the work-state keep fires on hook-written `.remember/compaction/` captures, so most merged checkouts will no longer be archived

- **Where.** `scripts/gen-work-lines.py:72` defines `WORK_STATE_DIRS = (PLANS_REL, ".superpowers", ".remember")`.
  `scripts/prune-merged-worktrees.py:604` `keep_work_state` keeps a checkout when ANY file sits under one of those
  directories. r3 now calls it for branch checkouts too (`:502`).
- **Measured.** The PreCompact hook writes `.remember/compaction/<session_id>/{snapshot.md,receipt.json}` into
  checkouts.
  - **In the archive: 86 of the 103 archived checkouts hold one.** The 86 checkouts carry seven session ids between
    them, and four ids account for 25, 25, 20 and 16 checkouts. The same session's capture also exists in the main
    checkout: `ee35bdb4…` is there, and in this worktree with a different mtime. So the file is a per-session hook
    capture, copied across checkouts. It is not work held nowhere else.
  - **In the dry run.** No reader that the archive skip affects (`goal-tree`, `plan_dirs`, `check-banner-armed`)
    reads `.remember/compaction` at all. `--dry-run` today already shows `comp-suite-s4-gate` carrying this keep
    reason. Its other reason would lapse once its commits are pushed.
  - **Nothing else in the archive is under these directories.** None of the 103 holds a file under `.claude/plans`
    or `.superpowers`, and none holds a `.remember` file other than compaction captures.
- **Scenario.** Under the r3 rule, about 83% of the checkouts that history shows the archiver retiring would be KEPT.
  They stay registered at their live paths, so `goal-tree` walks them again. Backlog #982 exists to remove exactly
  that budget problem: 99 checkouts made every live checkout NOT READ. It fails toward keeping, so nothing is lost
  or hidden, and by the cap's definition it is not a BLOCKER.
- **Caused by the r3 fold?** Yes for branch checkouts, which is CX-H2's extension. The detached half dates from r2
  (CL2-H1).
- **Fix.** Narrow the `.remember` entry to the handoff a reader actually looks for, `.remember/remember.md`, or
  exclude `.remember/compaction/`. Add a fixture: a merged, clean branch checkout whose only ignored file is
  `.remember/compaction/<id>/snapshot.md` is ARCHIVED, beside the existing `plan` twin, which is KEPT.

### R4-CL-L1 — LOW — the pre-r3 bound is now measured, not assumed

- **Measured.** The coordinator's r3 bound says "checkouts archived BEFORE this fix are not re-examined". It leaned
  on r1's "0 of 99 held a plan". Today, 0 of 103 archived checkouts hold any file under `.claude/plans` or
  `.superpowers`, and their only `.remember` content is compaction captures (see H1). So the readers' skip hides no
  plan, SDD ledger or handoff today.
- **Caused by the r3 fold?** No. This is an observation, not a defect.
- **Fix.** Quote the 103 figure in the backlog row's bound.

## What I checked in the r3 fold and found correct

- **`archived_at` against the real log** (414 lines, 207 counted moves).
  - Matching: 103 recorded archive paths are registered with git, and all 103 match git's `HEAD` exactly (0
    mismatches).
  - goal-tree: `list_checkouts` (the real one, on the main checkout) lists 10 checkouts. That is 114 registered,
    minus 103 archived, minus the main checkout.
  - gen-work-lines: `plan_dirs` returns 11 (main + 10) with no note.
  - So the identity change does not re-expose the archive, and the field written before r3 (field 4, full 40-hex)
    matches.
- **Every early return in `evaluate` carries a reason.** `keep_work_state` sits only on the path that would
  otherwise archive, so no path archives without asking it.
- **`plan_dirs` HEAD parsing.** A record with no `HEAD` line (bare) keeps `None` and is never skipped.
- **`check-stalled-work`** still keys by OLD path, and only when the old path is not a directory. The r3 change does
  not touch it.
- **Same-path, same-HEAD bound.** This is the r3 docstring's stated bound, and I accept it as stated.

## Check results (head b6786cf4e)

| Check | Result |
|---|---|
| `prune-merged-worktrees.py --self-test` | 174/174, rc 0 (57 s) |
| `gen-work-lines.py --self-test` | 46/46, rc 0 |
| `goal-tree.py --self-test` | 856/856, rc 0 |
| `check-stalled-work.py --self-test` | 348/348, rc 0 |
| `check-banner-armed.py --self-test` | 247/247, rc 0 |
| `check-plan-code.py --anchors .` | rc 0: every anchor resolves exactly once (118 manifests, 9,368 entries) |
| `check-reference-namespace.py --base origin/master` | rc 0, no bare `#N` added |
| `check-fixture-variation.py` | **rc 1, 10 parameters (R4-CL-B1).** Deterministic: the same set at `a454bfd0a`, and rc 0 on `origin/master` |
| `check-review-rounds.py` | rc 0: 1,748 parsed, 0 silent gaps, no verdict contradicted. It takes no subject argument |
| `check-diff-coverage.py --self-test` | 61/61, rc 0 |
| Dry run, `prune-merged-worktrees.py --dry-run` | KEPT 9, would archive 0. It was never run without `--dry-run` |

No timing flake occurred, so nothing was re-run.

## r3 mutations, each killed by hand on a scratch `git archive` copy

| Mutation | Result |
|---|---|
| prune: `keep_work_state(row)` removed from `evaluate` | named case "KEPT plan: work-state file .claude/plans/x.md" FAILS (166/174) |
| prune: `archived_at` records `""` for the HEAD | named case "982 r3 CX-H1: archived_at names …" FAILS (173/174) |
| prune, re-bound CL2-H1: `if held:` → `if False:` | named case FAILS (161/174) |
| gen-work-lines: the skip ignores HEAD | WT1b FAILS (45/46) |
| goal-tree: the skip ignores HEAD | "⭐ backlog #982 r3 CX-H1 …" FAILS (855/856, on a full-tree copy; a scripts-only copy is not a valid base) |

VERDICT: NOT CONVERGED
