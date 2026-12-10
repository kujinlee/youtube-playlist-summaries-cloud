Reviewed head: bfd28787f5deadb842c8aa4d932c3572c0c0cedd

# Round 2 — `fix-790-anchors-only` — Claude half

Scope: the r1 fold `2abb7cd2` and the whole diff `origin/master...HEAD`. Baseline at this head:
`check-plan-code.py --self-test` 627/627 (81 s); `--anchors` over the real tree rc 0, 113 manifests and 8236 entries.

## Round-1 findings: did the fold close them?

- **X-H1, closed.** `_read` records every `OSError`/`UnicodeDecodeError` in `unreadable`, and each one goes into `bad`, so the run returns rc 1.
  There is a case for non-UTF-8 and a case for mode 000. A directory or a missing target falls to `load_manifests`' `is_file()`
  problem instead, also rc 1.
- **X-H2, closed for every shape in the finding. Two edge shapes remain (L1, L2 below).** I ran the real hook by hand in scratch repos:
  - `GIT_DIR=../main/.git` (relative) from a third directory, with main's anchor unbound: rc 1, the anchor named.
  - a bare clone: rc 1, REFUSED. This fails closed, as documented.
  - `GIT_WORK_TREE` naming another tree: that tree is read. This is the documented order and the user's own statement, so it is not a finding.
- **X-M3, closed for the four forms named.** The forms are `if: false`, `continue-on-error`, `|| true`, and moving the step out of `verify`.
  - The hook cases run the real `.githooks/pre-push` in temporary git repos.
  - A `| tee` or `|| true` added to the hook's python line, or the call moved into the `else` branch, turns case "the REAL hook over a repo whose anchor resolves nowhere BLOCKS" red.
  - `.githooks` is in `HARNESS_TREE`, so the hook cases also run under the sweep's staged tree.
  - Other step and job keys still pass the structural reader (L3).
- **CL-L2, closed.** `bad = []` is killed by its named case (measured below), and an unreadable manifest returns rc 2 with a case.
- **CL-L3, closed.** `--anchors` with `--mutate` or `--only` returns rc 2. `--shard` and `--shard0` with `--anchors` are refused too (rc 2, measured), by the existing
  "shard without --mutate" rule.
- **CL-L4, closed as documented.** The hook comment and `process-checklists.md` item 4 describe both directions and the remedy.

## The new mutations: does each die for the reason its name gives?

I applied three of them on separate scratch copies of the tree (scripts, docs, .github, .githooks, .claude, .agents, supabase)
and ran the full self-test in each:

| Mutation | Result | Failing cases |
|---|---|---|
| X-H1 "stops recording an unreadable target" | 625/627, rc 1 | Its named case "a target that is NOT UTF-8" and the mode-000 sibling. Both die on the all-clear. |
| X-M3 "looks for the step in the whole file" | 626/627, rc 1 | Only its named case, "W-1 MOVED out of verify". |
| CL-L2 "drops what load_manifests refuses" | 626/627, rc 1 | Only its named case, "a manifest whose target does NOT EXIST". |

I read the other five against their named cases and saw no anchor that could also be answered by a different case. `--anchors` over the real tree
resolves all 426 check-plan-code entries.

## Findings

### L1 — LOW — `.githooks/pre-push:35`: a stale linked-worktree `gitdir` makes the hook check the WRONG tree and pass

The hook trusts `<gitdir>/gitdir` without checking that the tree it names points back to this git dir.

Reproduced:
1. Create a linked worktree `wt` and commit.
2. `mv wt wt2` (no `git worktree repair`). Git keeps working from `wt2`, because `wt2/.git` still points at the gitdir.
3. Put a different tree at the old path `wt` whose anchors resolve.
4. Make `wt2/scripts/am.py` unbind its anchor.
5. Run the hook from `wt2`.

The output is `rc=0`, then "anchors: every mutation anchor resolves exactly once … read under …/wt". The hook read the tree at the old path, not the one being pushed.

If the old path is simply gone, the hook refuses, which is fail-closed. The wrong-tree pass needs that path to be re-occupied by a tree that has `scripts/mutations/`.
Example: a new worktree created at a recycled `.claude/worktrees/<name>` after a manual move. This is rare, and CI W-1 still reads the commit, hence LOW.

Fix: accept `top` only when it points back to this git dir. For a linked worktree, `$top/.git` should read `gitdir: $gd`. Otherwise use `pwd`: when `GIT_DIR` is unset, git starts the hook in the worktree top.

### L2 — LOW — `.githooks/pre-push:35,39`: a worktree made with relative paths is always REFUSED

git 2.48+ writes the worktree's `gitdir` file as a relative path when `worktree.useRelativePaths=true` or `git worktree add --relative-paths` is used.
The path is relative to `$gd`. Here it read `../../../../wt/.git`.

The hook takes `dirname` of that and tests it relative to its own cwd, which is the worktree top. That lands nowhere, so every push from such a
worktree is refused with "cannot tell which working tree this push is from". That message is wrong: the tree is perfectly knowable.

Reproduced at git 2.49.0: rc 1, REFUSED. This fails closed, and this repository writes absolute paths today (its worktree's gitdir file is absolute,
and `worktree.useRelativePaths` is unset both locally and globally), hence LOW.

Fix: if the content is not absolute, resolve it against `$gd` (`cd "$gd" && cd "$(dirname "$rel")" && pwd`).

### L3 — LOW — `scripts/check-plan-code.py:2401,2408`: the W-1 reader denylists two keys, so other non-fatal shapes pass

The docstring of `anchors_ci_problems` says "A shape the reader does not know is a problem, never a pass", but the code checks only two keys by name.

I measured these fixtures with `anchors_ci_problems`; each returned `[]`:
- a step-level `"if": false` with a quoted key (GitHub Actions reads it as `if`);
- a step-level `'continue-on-error': true`;
- a step-level `shell: true {0}`, which runs `true <script>` and exits 0 without running the check;
- a job-level `"if": false`;
- a job-level `defaults: run: shell: true {0}`.

(`working-directory: /tmp` also passes the reader, but it fails closed in CI because the script is not found there.)

These edits are not plausible as accidents, hence LOW. But the docstring's claim is false as written.

Fix: make the step an allowlist, with keys ⊆ {`name`, `run`}, and refuse any job-level `if`, `continue-on-error` or `defaults` key, quoted or not.
Or narrow the docstring to the keys it actually reads.

## Not findings (checked)

- **The hook's exit status.** There is no pipe and no `set -e` dependence. `python3 … >&2 || { …; exit 1; }` blocks on any non-zero, a crash included.
- **A manifest of valid JSON whose entries are not dicts.** `load_manifests` raises `AttributeError`, giving a traceback at rc 1. The push is still blocked.
- **A submodule, or a separate git dir not named `.git`.** The hook falls to REFUSED, which fails closed.

VERDICT: CONVERGED
