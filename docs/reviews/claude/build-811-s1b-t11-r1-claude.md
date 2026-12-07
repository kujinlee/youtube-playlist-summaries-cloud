Reviewed head: cc1735c0586b31524eb1140b909531737722a8f1
# Review: build-811-s1b-t11, round 1, Claude half

Subject: backlog #811 S1b Task 11 (push first, cancel after) plus the issue #713 fix. Worktree detached at cc1735c0.
Spec: docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md, Task 11 (lines 1688-1756), with Task 3 `_push_start`
and the Task 4 lock read for context.

## Gates run

| Command | Result |
|---|---|
| `python3 scripts/ci-capacity.py --self-test --part t11` | 13/13, rc 0, 9.3 s |
| `python3 scripts/ci-capacity.py --self-test` (full) | 749/749, rc 0, 61 s (matches the docstring's "749 cases") |
| The 6 T11 manifest mutations, applied by hand on a COPY (`git archive cc1735c0` into scratch), `--part t11` each | all 6 killed, each by the case its manifest names (rc 1) |
| `T4: LOCK_NB is dropped` applied on a COPY, `--part t5a` | completes in 67.8 s (baseline t5a 50.0 s), rc 1, killed by "T5 row 26" and "T5 row 26 (control)", both `('unbounded wait', ...)`; `--part t5b` 11/11 in 11.3 s. Issue #713's hang is gone. |

## Findings

### B1 (BLOCKER) — an up-to-date push cancels the run of the CURRENT head, with nothing replacing it

`scripts/ci-capacity.py:_push_start` sets `replaces` to EVERY heavy pull_request run in flight on the branch, without
comparing the run's `headSha` with the pushed sha. `_pending_records` records them, and `_cancel_after` cancels when
`git ls-remote` answers the recorded sha. When the remote ALREADY has that sha before the push (a retried push, a second
`git push` after the first landed, a push from a worktree that is already in sync), the push is "Everything
up-to-date", GitHub starts NO new run, `ls-remote` equals the recorded sha, and the run of that very sha is cancelled.
This is exactly the costly error: a cancel with no replacement. The PR is left with a cancelled check until someone
re-runs it.

Probe (`probe.py uptodate`, a local bare origin, run 77's headSha = the current head X, local feat == origin feat == X):

```
pending: [{'tool_use_id': 'u1', 'branch': 'feat', 'sha': '4fec8713…', 'remote': 'origin', 'run_ids': [77], ...}]
real push rc 0 Everything up-to-date
post: ... "CI capacity: the push of feat landed; cancelled run 77, the run it replaces."
CANCELS: [['gh', 'run', 'cancel', '77']]
```

The plan's Rule ("ONLY when the answer equals the recorded sha") permits this, so it is a spec gap as well as a code
defect; "the answer equals the recorded sha" is not the same as "this push moved the branch". No case covers it: every
T11 fixture run carries `headSha "c"*40`, a sha never pushed, so the distinction is invisible to the suite.

Fix (clearly specified, does not move the goal): record only the runs whose `headSha` differs from the pushed sha (in
`_pending_records`, or by carrying the run sha through `Start`), so a run of the sha being pushed is never a
replacement. Add a row 13: "the remote already has the sha, run R is for that sha: the push is up to date; no record
(or no cancel argv)", and a mutation that drops the sha filter. (An alternative, recording `ls-remote`'s answer BEFORE
the push and cancelling only when it changed, costs a network call in the Pre hook; the headSha filter costs nothing.)

### M1 (MEDIUM) — the post hook's worst-case time exceeds its 60 s timeout, and the record is deleted before the cancel

`post_hook` takes the record under the lock (`_locked`, up to `LOCK_DEADLINE_S` = 15 s while a Pre hook reads GitHub
under that lock), then `git ls-remote` (up to `INVOCATION_DEADLINE_S` = 40 s) and one `gh run cancel` per id (40 s
each). Worst case 15 + 40 + 40 = 95 s, over the settings entry's `"timeout": 60`. When the harness kills the hook, the
record is ALREADY gone (`_take_pending` deletes before `_cancel_after` runs), the wrapper's NOT RUN line never prints
(the wrapper is killed too), and the cancel is lost silently: "a cancel that should happen and silently doesn't".
Suggest a post-hook budget (e.g. a shorter deadline for ls-remote and the cancels, summing under 60 s), or deleting the
record only after the lines are produced. Not measured live; the arithmetic is from the constants at
`scripts/ci-capacity.py:119-122`.

### M2 (MEDIUM, unverified inference) — a backgrounded push: the Post event can fire before the push finishes

If the Bash call is `run_in_background`, Claude Code returns (and, I believe, fires PostToolUse) when the job starts, not
when the push ends. `ls-remote` then answers the OLD remote head, the record is deleted, and the line says "the push of
feat did not land", which is false: the push lands seconds later and its replaced run is never cancelled. Safe
direction, but a wrong message. The Step 1 measurement did not cover a backgrounded call. Either measure it in Step 7, or
state the bound in the module docstring (a backgrounded push is not cancelled after).

### M3 (MEDIUM) — Step 7's live check verifies only the landed path, not PostToolUseFailure output

`post_hook` answers a failed push with `{"hookSpecificOutput": {"hookEventName": "PostToolUseFailure",
"additionalContext": ...}}`. Step 1 measured that the event FIRES with the same tool_use_id; nothing measured that the
harness ACCEPTS `additionalContext` in a PostToolUseFailure hook's JSON (if it rejects it, the hook may surface as a hook
error on every rejected push). Step 7 pushes "a clean commit", so only the PostToolUse path is exercised live. Suggest
adding one rejected push to Step 7's live check (or the coordinator measuring it in the scratch-settings harness used for
Step 1).

### L1 (LOW) — one malformed record poisons the file permanently, with no repair path

`_load_pending` raises `CannotRun` if ANY row lacks a key or has a non-numeric field it later uses; a row with `"at":
"x"` passes `_load_pending` (keys only) and then crashes `_take_pending`'s `now - r["at"]` (probe `garbage`: "crashed
with TypeError"; the file is left as it was). Every later post hook is NOT RUN and every later Pre hook appends the
"will NOT be cancelled" note, until someone edits the file by hand. Loud, so LOW; `--repair` handles only the reservation
file. Validate the field types in `_load_pending`, or drop malformed rows with a line.

### L2 (LOW) — an unreadable stdin or a missing cwd is silent

`main --post-hook` with a stdin read that raises returns rc 0 with NOTHING printed (probe: `0 []`); `post_hook` with no
`cwd` returns `""`. The Pre hook answers both shapes with a NOT RUN line; here a record written by the Pre hook is left
to expire unread, with no line naming the run left in flight. A one-line NOT RUN on these paths would match the rest of
the module.

### L3 (LOW) — a record of THIS call found stale is deleted without a line

`_take_pending` drops stale rows before matching, so a push that took 600 s or more (the post hook arriving after the
TTL) loses its cancel with no output. Row 8 asks only "deleted, nothing cancelled"; a line naming the run left in
flight would make it loud.

### L4 (LOW) — a landed push that starts no run still cancels

A commit message carrying `[skip ci]` (GitHub honours it for `pull_request` too) lands, `ls-remote` agrees, and the old
run is cancelled with nothing replacing it. `git log` shows 2 such subjects in the last 2000 commits, so rare here.
Name it in the module's bounds, or skip the record when the pushed head commit's message carries a skip string.

### L5 (LOW) — the 8 s alarm in T5 row 26 is a fixed wall-clock budget, and the off-main-thread path is unbounded

`bounded` (in `_task5_cases`) allows 8 s for two hook calls that each run several git subprocesses while the lock is
held. Under a loaded sweep shard that is the likeliest place for a false red ("unbounded wait"). The alarm is restored in
`finally` (`setitimer(0)`, then the old handler), and `Unbounded(BaseException)` passes the hook's `except Exception`,
so it cannot become a plausible answer; nothing else in the module uses SIGALRM. When run off the main thread `bounded`
falls back to the unbounded call; no part runs that way today, so this is only a note.

### L6 (LOW, procedural) — the brief's diff base is not an ancestor of the subject

`git merge-base --is-ancestor fdcffab1 cc1735c0` is false: the branch is cut from 1a16a92e, and fdcffab1 (master's docs
commit #712) is not in it. So `git diff fdcffab1..cc1735c0` shows #712's edits reverted (the needs-you answer, backlog
#847, the probe result). Those are NOT changes made by this branch (`git diff 1a16a92e..cc1735c0` touches 6 files, none of
them docs), and #712 changed nothing in Task 11's section. Merge master in before the merge check (house rule), and
review against 1a16a92e.

## What was checked and found sound

- Correlation is by `tool_use_id` alone (`_take_pending`); row 12 checks byte-identity of the other record, and the
  manifest's command-text mutant is killed.
- Remote and branch: the record always says `origin`, and `replaces` is non-empty only for the allow-listed `git push
  origin <one refspec>` shapes whose origin is home (Task 3). Probe `headref`: `HEAD:refs/heads/feat`, `-u`, `feat:feat`,
  `+feat` and `git -C <w> push` each record `('feat', 'origin', …)`; an explicit URL, another remote (`upstream`), two
  refspecs, and two chained pushes each record nothing.
- A real rejected push: row 3 really runs `git push` against the fixture's bare origin and asserts `rejected` in stderr.
  My own variant (`uptodate_rejected`: a pre-push hook refuses; PostToolUseFailure) cancelled nothing and said "did not
  land".
- ls-remote failure is loud (row 4 + its mutant), and an ls-remote that RAISES is mapped to "could not answer"
  (`_cancel_after`'s `except Exception`).
- The lock: `_add_pending` runs in `with_reservation`'s `after`, inside the same `flock` as the reservation write;
  `_take_pending` runs under `_locked`. Both resolve `<git common dir>/concurrency/`, so a linked worktree and the main
  checkout share the file. The record is written only on the ADMIT path (`records[:]` is assigned just before the ADMIT
  return), and a write failure becomes a visible note on the admit, never a deny.
- Plumbing: the wrapper never blocks (exit 0 or 1, NOT RUN on stderr); `main --post-hook` always returns 0;
  `run-hook.sh`'s `ci-capacity*` routing covers the new name; both settings entries carry `"if": "Bash(*push*)"` and
  timeout 60; the PostToolUseFailure `ci-capacity-fail.sh` entry is kept (row 11).
- An injected cancel argv cannot carry shell text: `int(i)` on each run id (probe `garbage`: a `"77; rm"` id crashes
  with a NOT RUN line, no cancel).

## Probe table

| Probe (`/Users/kujinlee/.claude-tmp/claude-501/s/001930516083/scratchpad/t11probe/probe.py <name>`) | Input | Result |
|---|---|---|
| `uptodate` | origin == local == X, run 77 for X, real push "Everything up-to-date" | **cancel 77 (B1)** |
| `uptodate_rejected` | a pre-push hook refuses a real push; PostToolUseFailure | no cancel, "did not land" — correct |
| `headref` | 9 push shapes | the allow-listed 5 record `origin/feat`; URL, `upstream`, two refspecs, two pushes record nothing |
| `garbage` | corrupt JSON; a non-integer run id; `"at": "x"`; no cwd; non-JSON; unreadable stdin | NOT RUN lines for the first three (the bad `at` persists, L1); silent for the last three (L2) |
| `ttl_add` | a stale record of another call, then an unrelated post hook | the stale record is reaped |
| LOCK_NB mutant on a copy | `--part t5a` / `t5b` | 67.8 s, rc 1, killed by row 26 + control; t5b 11.3 s |
| the 6 T11 mutants on a copy | `--part t11` | all killed by their named cases |

Note: the first attempt to write the probe through a Bash heredoc was REFUSED by the live PreToolUse gate (the heredoc
text named a push; read as an unread start while PR #714's run was in flight). That is backlog #845's known
over-counting, not this subject; I wrote the file with the Write tool instead.

Counts: BLOCKER 1, HIGH 0, MEDIUM 3, LOW 6.

VERDICT: NOT CONVERGED
