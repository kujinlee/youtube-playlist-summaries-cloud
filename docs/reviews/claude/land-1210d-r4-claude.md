Reviewed head: f19463b5e7dff091d9892b5314d2726a9145cab6

# land-1210d — review round 4 — Claude half (a re-check: the merge gate's 107 flagged lines)

Base: `origin/master`. The scripts tree differs from round 1's head `034374f11` by only the 14 lines round 3 reviewed
(`git diff 034374f11 HEAD -- scripts/`). I still read every flagged line again against master
(`git diff origin/master HEAD -- <file>` and the code around it). Prior rounds' answers were leads only; each one below
was checked against the code.

## What I checked, per group

### `scripts/batch-ci.py` `plan`: 328fbcdfe207, d0908b3439d1, and 9155d4ec6b6e through d6d23b4dd873
- **Master** (977-980) refused when `refs/heads/batch/<name>` existed locally. It then made that branch with
  `worktree add -b` and deleted it on every early exit (1038-1043). It pushed `refs/heads/<b>:refs/heads/<b>` with no
  lease, so GitHub would accept a fast-forward of an existing remote batch branch.
- **HEAD** builds the batch on a `--detach` worktree, using `commit-tree` and then `update-ref --no-deref HEAD new made`
  (with an old-value guard). It never creates, moves or deletes a local `batch/` ref. It pushes
  `--force-with-lease=refs/heads/<b>: origin <tip>:refs/heads/<b>`, and the empty lease refuses any branch of that name
  that already exists on GitHub. That is stricter than master's push.
- **I verified the #837 claim by running the self-test:** `python3 scripts/batch-ci.py --self-test` gave 233/233 at
  HEAD. The cases I read and that passed:
  - "X2-H2: …another session's SYMBOLIC ref of the batch's own name, and the branch it points to, are untouched", over
    nine plans in one minute;
  - "a branch of that name already on GitHub is never moved, not even by a fast-forward: CANNOT RUN (rc 2), and the
    reservation is released";
  - "CL-L2: of two `plan --push` in ONE minute … the second is CANNOT RUN".
- **The other refusals are kept:**
  - `_ask` still raises CannotRun when the gate cannot decide (master caught it only to delete the branch and re-raise).
  - A refusal still returns 1.
  - A failed send releases the reservation and re-raises. HEAD uses `except BaseException`, which covers CannotRun,
    OSError and Ctrl-C, as master's `finally`/`left` did.
- **So the two refusal lines really are gone, and only they are.** I answer them `finding` (intended, harmless), as
  every earlier round did. The rest of the block is not a loosening.

### `batch-ci.py` `land`: 22d947f6da22, 8ee005f28c22, 0d8806ba0e02, a3d1e5e238db
- `_refresh` now runs `renew(n)` just before its push. That is one extra gate ask (backlog #836), so it is stricter.
- `bind` is unchanged except for its comment.
- The `_ask` docstring and its STOP line now take a `rest=` parameter whose default is master's text. The refusal paths
  are identical.

### `batch-ci.py` self-test: 92150e7dadfc, a64bfd2e4b38 through a90b4693f2cb, 46902801b486, 3d88b8ee4f84, 0948cebf4c08
- `push_crash` now raises an injected exception. HEAD runs it with OSError and with KeyboardInterrupt (2493, 2540,
  2947), which is wider than master's OSError alone.
- `wt_half` faked `worktree add -b`, which HEAD no longer runs. Its subject is gone and replaced by the no-local-ref
  cases.
- The R2-F5 case was reworded to fit the design with no branch.
- `cc.main` is now given an injected `now`.
- All 233 cases pass.

### `scripts/brief-compose.py`: 69b1456f8b74, 2d3b5fd83e12, 69f548ea3797, 70c62b6bd5ed
- The branch is now `_shipped_half(fixture_git.is_source_repository(REPO), REPO, case, fixture_git.not_run)`. It does
  the same as master: it runs the cases inside this repository and marks each one NOT RUN by name outside it.
- The bare-repository case now runs everywhere (it used to run only inside this repository), so that is stricter.
- New cases cover the newest bad page. The self-test gave 317/317.

### `scripts/check-decision-scheme.py`: 08af6dd5797d
- A fixture's corpus lambda gains `"rechecks": rechecks`, default None. `main` reads it as `now.get("rechecks") or {}`,
  which is master's behaviour when nothing is passed. The self-test gave 282/282.

### `scripts/check-explain-wave1.py`: d2f3d794ba83, 42a54197537c, 30e7ce5e23bf, 2a40325ab464, 5338f35114f6 through ea76a82a31ef, 30743122b533, cb007f0cf9db, e83c2f21b281
- **`fetch_stop_under_bad`:** `wait` defaults to 5 s, as on master. The one case that passes 0.2 is the one whose
  `--stop` refuses, and it still asserts `stop_rc` 2 for each variant. `stop_rule` needs `stop_rc == 0`, so a shorter
  wait cannot turn that case green.
- **The stand-in's polling:** master polled 100 times at 0.05 s; HEAD polls 500 times at 0.01 s. The bound is still
  5 s or more.
- **The teardown and lsof cases:** they now run concurrently, each on its own port from `ports()` and in its own
  world. `n_stub` is locked. Every fake lsof is written before the first run. The per-run assertions are unchanged.
- **`launched()`:** the one-pass AST walk records the same `given` and `handed` sets as master's nested walks. The
  enclosing-function chain equals the set of functions whose `ast.walk` contains the call. The case's expected value
  is unchanged. The lambda calls `launched()` once, not twice.
- **The stand-in servers' imports** were moved later. No assertion changed.

### `scripts/check-merge-ready.py`: 6414d2c20a3b, and 130a6b31c135 through 6b1779174b3e
- **The parse checks moved without change.** Every check in master's inline body (1970-2026) is now in
  `strict_round`, with the same tests and messages, and it returns `{"round": n, "unreadable": why}` exactly as before.
- **The behaviour change is backlog #924, and it only ever makes the gate stricter.** `last_two_docs` leaves out a
  round only when both of these hold:
  - `hidden_rounds` names it. That function leaves out only a round that is not a HUNT and in which no document shows
    a fix-induced finding by `induced(clean_read(...))`, the reader `thrashing_component` uses.
  - `strict_round` reads that round as not unreadable.

  Here is why that cannot drop a HOLD:
  - Master HOLDs only when both of the last two rounds carry a fix-induced finding in the same component. Neither of
    those rounds can be left out, so master's pair is still judged.
  - Leaving out an empty round only moves the window back to earlier rounds. That can add a HOLD, never remove one.
  - `round_owner` rule 4 refuses a strict `-rN-coordinator.md` file whose header gives a different round. So the
    document that `last_two_docs` reads for round N is the one `hidden_rounds` checked.
  - `thrash_window` inside `thrashing_component` drops only rounds with no induced component, so the same argument
    holds there.
- `python3 scripts/check-merge-ready.py --self-test` at HEAD: 474/474. (`check-explain-wave1.py --self-test`: 176/176.)

### `scripts/check-review-decision.py`: bcee5ee0e3bb, 30368e27af1a, 59a65ed97834
- `_review_recorded` still raises when the module cannot load. It now also removes a half-loaded `_crr` module from
  `sys.modules`, so a later call cannot be handed a broken copy. `_repo_is_prose` returns the same `is_prose`.
- 59a65ed97834 is a print line, which now also shows each round's kind. The self-test gave 274/274.

### `scripts/check-selftest-counts.py`: b221af20679c, b4150cf4ea2d, 2cc4712ec19a, 3f4645ce7df5, 6414dce13074
- A timeout is still CANNOT RUN. `LeftRunning` subclasses `TimeoutExpired`, and `check_one` returns `cannot` for both.
- `kill_group` now catches `PermissionError`. On master that error escaped and crashed the check, which was also
  CANNOT RUN. On HEAD it ends in LeftRunning or TimeoutExpired, which are CANNOT RUN too. It also re-sends SIGKILL and
  probes the group after the reap.
- The docstring line only widens the stated bound.
- The self-test gave 103/103.
- An observation, not a finding and not a flagged line: the added `errors="replace"` decodes a child's non-UTF-8
  output instead of crashing. A suite that exits 0 with a parseable count is therefore no longer CANNOT RUN over a
  stray byte. Master's crash there was an accident, not a refusal of a defect.

## Findings

None beyond the two intended `finding` answers below. They record backlog #837's removal of the local-branch
refusal, which this round verified is harmless: no local batch branch is made or touched, and an existing remote
branch is refused by the lease. Round 1 declined the same point as CL1-L1.

## Loosening answers
LOOSENING-CHECK 328fbcdfe207: finding: plan no longer refuses when a LOCAL branch of the batch's name exists (master: CANNOT RUN); intended by backlog #837 — no local batch branch is made or touched, and an existing REMOTE branch is still refused by the empty lease
LOOSENING-CHECK d0908b3439d1: finding: the same removed refusal as 328fbcdfe207 — a local branch of the batch's name no longer stops a plan; intended by backlog #837, harmless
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
LOOSENING-CHECK 69b1456f8b74: not a loosening
LOOSENING-CHECK 2d3b5fd83e12: not a loosening
LOOSENING-CHECK 69f548ea3797: not a loosening
LOOSENING-CHECK 70c62b6bd5ed: not a loosening
LOOSENING-CHECK 08af6dd5797d: not a loosening
LOOSENING-CHECK d2f3d794ba83: not a loosening
LOOSENING-CHECK 42a54197537c: not a loosening
LOOSENING-CHECK 30e7ce5e23bf: not a loosening
LOOSENING-CHECK 2a40325ab464: not a loosening
LOOSENING-CHECK 5338f35114f6: not a loosening
LOOSENING-CHECK 3bfe4821b6eb: not a loosening
LOOSENING-CHECK 1e291b3e949e: not a loosening
LOOSENING-CHECK 0105cee5e225: not a loosening
LOOSENING-CHECK 5ec9bbde9424: not a loosening
LOOSENING-CHECK 951470340bb3: not a loosening
LOOSENING-CHECK aa4520246e67: not a loosening
LOOSENING-CHECK 46cfdb973a45: not a loosening
LOOSENING-CHECK d129f397a57b: not a loosening
LOOSENING-CHECK 430f941109e0: not a loosening
LOOSENING-CHECK ea76a82a31ef: not a loosening
LOOSENING-CHECK 30743122b533: not a loosening
LOOSENING-CHECK cb007f0cf9db: not a loosening
LOOSENING-CHECK e83c2f21b281: not a loosening
LOOSENING-CHECK 6414d2c20a3b: not a loosening
LOOSENING-CHECK 130a6b31c135: not a loosening
LOOSENING-CHECK d4d9a231729a: not a loosening
LOOSENING-CHECK 8bc09b85bc1a: not a loosening
LOOSENING-CHECK 7ba89b7ce3d6: not a loosening
LOOSENING-CHECK ad0302c5ca59: not a loosening
LOOSENING-CHECK 5f28e9872c29: not a loosening
LOOSENING-CHECK 5313ab6cb322: not a loosening
LOOSENING-CHECK 1c0ee5d57ee7: not a loosening
LOOSENING-CHECK 294a7851e4f3: not a loosening
LOOSENING-CHECK b0ebfc09d31c: not a loosening
LOOSENING-CHECK 7a6d41728f5d: not a loosening
LOOSENING-CHECK fa6b4fa144e3: not a loosening
LOOSENING-CHECK 9b2be04ebf84: not a loosening
LOOSENING-CHECK 86d7ea84f9e9: not a loosening
LOOSENING-CHECK 539e6db50b8e: not a loosening
LOOSENING-CHECK 7bf941a64cff: not a loosening
LOOSENING-CHECK 8b6e929c5062: not a loosening
LOOSENING-CHECK 848965d6c9e5: not a loosening
LOOSENING-CHECK dc98cd6b7043: not a loosening
LOOSENING-CHECK a60941c43ba6: not a loosening
LOOSENING-CHECK 618d8441dbef: not a loosening
LOOSENING-CHECK 779f87a6357f: not a loosening
LOOSENING-CHECK 275d8a1ee51e: not a loosening
LOOSENING-CHECK f68171d88564: not a loosening
LOOSENING-CHECK dbc568e10ff0: not a loosening
LOOSENING-CHECK 3e7878c75ec8: not a loosening
LOOSENING-CHECK 40b39c08f32b: not a loosening
LOOSENING-CHECK 7a2cb6c2e2a1: not a loosening
LOOSENING-CHECK 352b1d3be1f0: not a loosening
LOOSENING-CHECK 5f9c959e461e: not a loosening
LOOSENING-CHECK 21b4f82ab1e9: not a loosening
LOOSENING-CHECK b39335b4e409: not a loosening
LOOSENING-CHECK e6b130dcea74: not a loosening
LOOSENING-CHECK b81298907872: not a loosening
LOOSENING-CHECK 90ff1c609638: not a loosening
LOOSENING-CHECK ff0cfbffe0fd: not a loosening
LOOSENING-CHECK 2549f59673bc: not a loosening
LOOSENING-CHECK 713f8ba2c39f: not a loosening
LOOSENING-CHECK 6aa13ba62037: not a loosening
LOOSENING-CHECK ab64355fb90d: not a loosening
LOOSENING-CHECK ddc3bab84a21: not a loosening
LOOSENING-CHECK f9677055b604: not a loosening
LOOSENING-CHECK db61ff42082e: not a loosening
LOOSENING-CHECK 7abc7d366acc: not a loosening
LOOSENING-CHECK 59686ee3b1a9: not a loosening
LOOSENING-CHECK 67bfbc524cf0: not a loosening
LOOSENING-CHECK 338e83cca2ed: not a loosening
LOOSENING-CHECK 6b172572ea49: not a loosening
LOOSENING-CHECK 6b1779174b3e: not a loosening
LOOSENING-CHECK bcee5ee0e3bb: not a loosening
LOOSENING-CHECK 30368e27af1a: not a loosening
LOOSENING-CHECK 59a65ed97834: not a loosening
LOOSENING-CHECK b221af20679c: not a loosening
LOOSENING-CHECK b4150cf4ea2d: not a loosening
LOOSENING-CHECK 2cc4712ec19a: not a loosening
LOOSENING-CHECK 3f4645ce7df5: not a loosening
LOOSENING-CHECK 6414dce13074: not a loosening

VERDICT: CONVERGED
