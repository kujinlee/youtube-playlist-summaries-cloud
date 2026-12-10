Reviewed head: 6bf9b3b8a9ba086858829639db14a88457ed7732

# fix-836-batch-ci-lows, redesign round 3, Claude half

Four Lows, no High, no Medium, no BLOCKER. No input I ran gave a false green, an incomplete landing reported as LANDED,
or the removal of a worktree that the run did not make. `HEAD` below is the reviewed head, `base` is f80fc68e.

## Findings

### CL3-L1 (Low, BLOCKER no): a folder that cannot be deleted now also leaves its worktree registered

`scripts/batch-ci.py:946-954` (`_drop_worktree`). Caused by round 1's fold: yes. Base: no, it behaves better here.

- Input I ran: a worktree from `_worktree` that holds a folder of mode 0500 with one file in it, then `_drop_worktree`.
  Also a whole `plan --push` whose fake check-merge-ready leaves such a folder.
- Output of the plan: HEAD `rc=0 left=(2, 2)` (registered, folders); base `rc=0 left=(0, 2)`.
- What happens: the fold deletes the folder first. The delete takes `.git` but not the read-only folder, and
  `git worktree remove` then fails. Git lists the entry as `prunable gitdir file points to non-existent location`. On
  base, git dropped the entry although it could not delete the folder. Nothing is printed on either.
- Should happen: the entry goes whenever git can drop it. `git worktree prune` removes it, and the plan is right, so Low.
- Suggested fix: run `git worktree remove --force --force` first, and only if it fails delete the folder and run it again.
- BLOCKER tests: (1) no, (2) yes, (3) yes.

### CL3-L2 (Low, BLOCKER no): no case notices a temporary worktree kept after a GOOD plan, after a crash, or by a refresh

`scripts/batch-ci.py:1054` (`plan`) and `:1393` (`_refresh`) are the clean-ups; `kept()` (`:2370-2400`) is asserted only
for a plan that stops part-way and for a failed `add`. The code is right today; this is about what protects it.

- Input I ran: three mutants of HEAD through the whole of `_e2e` (125 cases; the unmodified control had 0 red), and the
  same three of base (103 cases).

| Mutant | HEAD | base |
|---|---|---|
| `plan` keeps its worktree when it succeeded | 0 red | 3 red |
| `plan` keeps its worktree on an error that is not CannotRun | 0 red | 0 red |
| `_refresh` never drops its worktree | 0 red | 0 red |

- Only the first row is lost protection. Base's three red cases are ones that look for a leftover local branch, which the
  redesign removed. From reading: so it came with the redesign, not with the fold.
- Suggested fix: assert `kept() == (0, 0)` after one successful `plan --push` and after one landing refresh, and add a
  mutation for each.
- BLOCKER tests: (1) no, (2) yes, (3) yes.

### CL3-L3 (Low, BLOCKER no): an error raised by the clean-up still replaces the original failure in `plan` and `_refresh`

`scripts/batch-ci.py:1054` and `:1393`. `_merge_ready` (`:980`) has the same shape, from reading only. Caused by the
fold: no.

- Input I ran: `git write-tree` fails with `THE-REAL-FAILURE`, then starting `git worktree remove` raises OSError.
- Output: `plan --push` ends `OSError:CLEANUP-ERROR`, and so does `land --land`.
- Should happen: CANNOT RUN (rc 2) with the real failure. From reading, the script ends in a traceback instead (exit 1),
  which chains the first error. Nothing was sent by the plan, and no reservation was left in either.
- Base: `land` gives the same output (run). `plan` has the same shape (reading only: my fault, at `write-tree`, is not a
  command base's `plan` runs).
- The fold fixed this for `_worktree` alone. It is not X2-L1, which is about the registration left behind.
- Suggested fix: let `_drop_worktree` report an Exception in one line, as `_release_at_exit` does.
- BLOCKER tests: (1) no, (2) yes, (3) yes.

### CL3-L4 (Low, BLOCKER no): two printed ids, and a release that raises, keep both reservations

`scripts/batch-ci.py:1441-1442` (`_ask`, the loop that releases each id). Caused by the fold: no. Base: same output (run).

- Input I ran: the gate admits and prints two ids, and the first `--release` raises OSError.
- Output: `rc=OSError:RELEASE-ERROR`, both ids live, nothing sent.
- Should happen: CANNOT RUN (rc 2), with the second id released. As it is, both wait for their expiry.
- Suggested fix: call `_release_at_exit` in that loop.
- BLOCKER tests: (1) no, (2) yes, (3) yes.

## The questions asked

1. **Exits.** I swept 552 faulted runs (table below). Apart from the findings, what can stay behind is:
   - a registered entry, when `git worktree remove` is itself the command that fails (X2-L1, declined);
   - a reservation, when the ask was cut off after the gate had made it, or when the release itself fails;
   - a batch branch on GitHub with its reservation released, when the send took effect but reported a failure. The run
     says so (rc 2, or the interrupt). A refresh in that state is sent but not bound.
   - When `--bind` raises after the refresh was sent, the error propagates and REFRESHED is never printed. Base does the
     same (run).
2. **Can the clean-up remove another worktree?** Not in what I ran: two locked worktrees of others, one of them
   `<tmp>/wt`, with the temporary directory reached through a symlink. Both survived with their registrations. A relative
   temporary directory and `worktree.useRelativePaths` left nothing behind.
3. **Can `land`'s last release hide a failed landing?** Not in what I ran.
   - With an interrupt after each of the 36 commands of a whole landing, and every later release raising, all 36 runs
     ended in the interrupt.
   - With each command failing instead, rc 0 came three times: twice for `git worktree remove` and once for the last
     release. Each time every PR was merged and master's tree was the control's.
4. **Merge states.**
   - A fast-forward member is a member of the batch under `merge.ff` true, only and false. I checked for two parents
     under false on HEAD and under only on base.
   - A member already in the base is CANNOT RUN (rc 2) naming its PR. Base is also rc 2, without the PR.
   - If an ejected member's `merge --abort` fails, the next member is ejected too, for the earlier one's conflict or for
     "You have not concluded your merge". The batch sent holds only the good member. Base gives the same result.
5. **Backlog rows.** All three closing sentences hold.
   - 836: in the landing that needs a refresh, the second ask is the command directly before the send. Mutation 107 (ask
     while still holding the old reservation) goes red.
   - 837: none of the 228 faulted plans left a local `batch/` branch.
   - 839: mutations 124 (CANNOT RUN), 126 (a crash) and 150 (Ctrl-C) each turn red the case they name, and the three
     names differ.
6. **Mutations.** Thirteen older ones turn red the case they name: 39, 45, 79, 104, 107, 109, 110, 122, 124, 126, 128,
   133 and 136. So do 150 (the redesign's) and 151 (the fold's). Numbers are positions in
   `scripts/mutations/batch-ci.json`, from 0.

Loosening id 46902801b486: the fold closed round 1's finding. Mutation 151 keeps the worktree of a plan that stops
part-way, and the R2-F5 case goes red. CL3-L2 is about other exits.

## What I ran

Everything but the self-test ran from one scratch copy, in throwaway repositories with a local bare remote, a fake `gh`
and a fake capacity gate.

- `python3 scripts/batch-ci.py --self-test` in the worktree: 233/233 passed, 1m51s.
- The 15 mutations above, through `_e2e`. 124, 126 and 150 ran every case; the others stopped once the named case was red.
- Seven runs for CL3-L2: one control, three mutants of HEAD, three of base.
- The fault sweep, on HEAD only, with the fault at each command in turn:

| Run | Faults | Runs |
|---|---|---|
| `plan --push`, two members (76 commands) | fails without acting; fails after acting; interrupt after | 228 |
| `land --land` that needs a refresh (63 commands) | fails without acting; fails after acting; interrupt before; OSError after | 252 |
| `land --land`, whole (36 commands) | fails without acting; interrupt after, with every later release raising | 72 |

- The targeted probes, on HEAD and on base. The probes of other worktrees, a relative temporary directory and
  `useRelativePaths` ran on HEAD only.

## Not run

- The older mutations not listed above, and the fold's other 13.
- The sweep on base. Comparisons with base come from the targeted probes.
- OSErrors at each command of `plan` after the fold (round 1 swept them before it).
- Python 3.12, the real `gh`, the real capacity gate, and GitHub.
- The loosening answers come from reading the diff, except where a run is named above.

## Loosening answers
LOOSENING-CHECK 328fbcdfe207: finding: a plan now proceeds when a local branch of the batch's name exists, which master refused; intended and harmless, since no local branch is made or touched
LOOSENING-CHECK d0908b3439d1: finding: the same removed refusal as 328fbcdfe207: a local branch of the batch's name no longer stops a plan; intended and harmless
LOOSENING-CHECK 9155d4ec6b6e: not a loosening
LOOSENING-CHECK b7ea075aea34: not a loosening
LOOSENING-CHECK 0ecf35f59ef1: not a loosening
LOOSENING-CHECK c41cbc175ad6: not a loosening
LOOSENING-CHECK 56a542430130: not a loosening
LOOSENING-CHECK 56c695ee186d: not a loosening
LOOSENING-CHECK 8b621981b7fa: not a loosening
LOOSENING-CHECK fb9296ae66c0: not a loosening
LOOSENING-CHECK 936169d7aac2: not a loosening
LOOSENING-CHECK 9d18f2b397a7: not a loosening
LOOSENING-CHECK d69642d2c12d: not a loosening
LOOSENING-CHECK d6d23b4dd873: not a loosening
LOOSENING-CHECK 22d947f6da22: not a loosening
LOOSENING-CHECK 8ee005f28c22: not a loosening
LOOSENING-CHECK 0d8806ba0e02: not a loosening
LOOSENING-CHECK a3d1e5e238db: not a loosening
LOOSENING-CHECK 92150e7dadfc: not a loosening
LOOSENING-CHECK a64bfd2e4b38: not a loosening
LOOSENING-CHECK 71fbcf613ca8: not a loosening
LOOSENING-CHECK 31c024d03e1f: not a loosening
LOOSENING-CHECK a90b4693f2cb: not a loosening
LOOSENING-CHECK 46902801b486: not a loosening
LOOSENING-CHECK 3d88b8ee4f84: not a loosening
LOOSENING-CHECK 0948cebf4c08: not a loosening

VERDICT: CONVERGED
