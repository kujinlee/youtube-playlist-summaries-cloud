Reviewed head: e06a3baf35005c8795c52b898b755f50d0dad9a5

# fix-933-batch-ci-cleanup — round 1, Claude half

Subject: `git diff origin/master...HEAD` (backlog #933: four clean-up fixes in `scripts/batch-ci.py`, plus manifest edits in
`scripts/mutations/batch-ci.json`).

## What was run

- `python3 scripts/batch-ci.py --self-test` at HEAD: **240/240 passed, rc 0**.
- `python3 scripts/check-plan-code.py --anchors .`: every anchor resolves exactly once (115 manifests).
- Every mutation this diff adds or edits, plus the two X1-L1 mutations whose subject the diff changed, was applied BY HAND
  to a copy of `scripts/` (same substring replacement as the harness, the anchor asserted to occur once), and the full
  self-test was run on each mutant:

| Mutation | Result |
|---|---|
| backlog #933 (1) the folder is deleted BEFORE git is asked | killed, by its named case only (`got (1, 1)`) |
| backlog #933 (2) a successful plan keeps its worktree | killed, the named case among 4 red |
| backlog #933 (2) a landing refresh never drops its worktree | killed, the named case among 2 red |
| backlog #933 (3) a clean-up's raise is no longer caught | killed, both named cases red |
| backlog #933 (4) two ids are released without a guard | killed, its named case red |
| X1-L1: a clean-up that raises leaves the temporary parent (expect extended) | killed, both named cases red |
| X1-L1: the folder of a half-made worktree is left to git (anchor rewritten) | killed, named case red |
| redesign: plan deletes the local branch (anchor rewritten) | killed, all 3 named cases red |
| CL-L1: plan removes its worktree only when every member was handled (anchor rewritten) | killed, named case red |
| **T7 fold: two ids are refused but neither is released (anchor rewritten)** | **mutant does not parse: SyntaxError, no case named** (F1) |
| **X1-L1: an error raised by the clean-up replaces the failed add's (unchanged entry)** | **SURVIVED, 240/240 green** (F2) |

Each fix was also checked against the input that the row describes. (1) An undeletable `ro/` (mode 0500) inside the
worktree: git is asked first, the entry goes, and only the folder stays. (3) A `write-tree` failure followed by a clean-up
that raises: the run is CANNOT RUN (rc 2) with the first failure, both in `plan` and in `_refresh`. (4) Two ids where the
first release raises: the second id is still released. Reverting each fix makes its case go red (table above).

## Findings

### F1 — High — `scripts/mutations/batch-ci.json:1610-1617` — the rewritten "T7 fold" mutant is a SyntaxError

The anchor became `        _release_at_exit(run, root, out, i)         # what it reserved goes now`, which is only a
PREFIX of the new line. The line now continues `; a raise is said (backlog #933 CL3-L4)` (`batch-ci.py:1455`). The
replacement `        pass` keeps that tail, so the mutant reads:

```
        pass; a raise is said (backlog #933 CL3-L4)
```

Failing input: apply that entry and run the self-test. The result is `SyntaxError: invalid syntax` at line 1455, rc 1, and
not one `[FAIL]` line. `check-plan-code.py --mutate` reads rc 1 with no case attributed as unattributed (the
`unnamed` branch near line 3790), so the expect `T7 fold R1-CL-L4: an admit that prints TWO reservation ids …` is not
satisfied. The PR's CI selects this manifest (the diff touches it), so the sweep goes red. The mutation also no longer
tests anything. Fix: anchor on the whole line, comment tail included, or make the replacement `        pass  #`.

### F2 — High — `scripts/batch-ci.py:938-941` + `scripts/mutations/batch-ci.json` ("X1-L1: an error raised by the clean-up replaces the failed add's") — fix (3) made `raise failed` dead code, and its mutation now SURVIVES

`_drop_worktree` now catches every `Exception` itself (lines 955-960). So in `_worktree`, the handler
`except Exception: raise failed` around `_drop_worktree(run, root, wt)` can no longer be reached. Only a
`BaseException` (Ctrl-C) gets out, and that handler does not catch one. The unchanged mutation `raise failed` → `raise`
therefore changes nothing.

Failing input: apply that mutation and run the self-test. It returns **240/240 passed, rc 0**, measured. The mutation
sweep reports it SURVIVED (red). Fix: delete the dead `try/except Exception: raise failed` in `_worktree` together with
its mutation entry. Its behaviour is now guaranteed by `_drop_worktree` and witnessed by the X1-L1 "clean-up that itself
RAISES" case. The alternative is to re-target the mutation at `_drop_worktree`'s new `except Exception`, which mutation
(3) already does.

### F3 — Low — `scripts/batch-ci.py:2309-2314` and `2352-2361` — duplicated fake-hook blocks

The `release_crash_once` block, the `write_tree_fails` block and the `remove_crash` block each appear twice, one after the
other. The second copy of each is unreachable: the first copy pops the flag, or returns, or raises. This is harmless and
looks like a paste accident. Delete the second copies.

### F4 — Low — `scripts/batch-ci.py:955-960` — a raising clean-up after a SUCCESSFUL `plan` no longer stops the push

This is intended and documented ("so does the result of a run that had none"). It is recorded here because the brief asks
for every change in exit code. On master, a clean-up that raised after a whole `plan --push` gave a traceback before
`_send` (rc 1, nothing pushed). Now it prints one `⚠` line, and the batch is pushed with rc 0. The only thing left behind
is a registered entry for a folder that `finally` already deleted, and `git worktree prune` drops it, as the BOUND line
says. Master never answered CANNOT RUN here, so this does not loosen a rc 2. No change needed.

VERDICT: NOT CONVERGED
