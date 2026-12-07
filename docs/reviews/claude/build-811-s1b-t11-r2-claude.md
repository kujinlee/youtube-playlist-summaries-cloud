Reviewed head: 625a3c0c87a244ca72447a31d559a6327c49d3af

# build-811-s1b-t11 — round 2, Claude half (adversarial)

Subject: `git diff 03f4c5c3..625a3c0c` (768bde8e R1-B1, 625a3c0c R1-H1..L5), worktree `.claude/worktrees/review-811-t11-r2cl`.
Nothing was filed, pushed, fetched or cancelled on GitHub; every `gh` call in the probes went to a stub on PATH.

## Gates run

| Command | Result |
|---|---|
| `python3 scripts/ci-capacity.py --self-test` (worktree, rc read as its own command) | rc=0, `762/762 self-test cases passed`, 56 s |
| `--self-test --part t11` on a copy (`scratchpad/t11r2copy`) | 25/25, 18 s |
| Hand mutations on the copy (`scratchpad/mut.py`, part t11) | 6 killed, 4 survived (table below) |
| Manifest anchor resolve over `scripts/mutations/ci-capacity.json` at 625a3c0c vs 03f4c5c3 | 4 anchors NOT FOUND, 1 anchor ambiguous (2 matches) at 625a3c0c; all resolve at 03f4c5c3 |
| 20 no-record `--post-hook` invocations, timed (×2) | 0.40 s / 0.43 s per call wall |
| 12 adversarial hook-pair probes (`scratchpad/probe/drive.py`, bare origin + stub `gh`) | table below |

## Round-1 fixes — verified

| Fix | Real? | Case can fail? |
|---|---|---|
| B1 — run whose headSha == pushed sha never replaced | yes (`_pending_records`: `sha_of.get(i) not in (None, s.sha)`); probe P1 | yes — mutation `B1-sha-exclusion` killed by row 13 |
| B1 — dry run records nothing | yes (`_read_push` → `counts=False, replaces=frozenset()`); probe P12 | yes — `dry-run` killed by row 14 |
| H1 — post entries on every Bash | yes (`.claude/settings.json`: both post entries carry no `if`) | n/a — cost is finding M1 below |
| M1 — bounded stdin | yes (`main` --post-hook reads via `bounded_read.read_stream`) | covered |
| M2 — record dropped only after the cancel outcome | yes | yes — `M2-drop-before` killed by row 18 |
| M2 — worst case 47 s vs 60 s timeout | NOT as stated — see L1 | row 19 sums only STDIN_WAIT + POST_DEADLINE_S + 2×LOCK_DEADLINE_S |
| M3 — unknown-outcome line | yes | yes — `M3-event` killed by row 16 |
| L2 — cwd isdir | yes | yes — killed by row 21 |
| L5 — `bounded` alarm restore | yes: old handler restored, a prior ITIMER_REAL put back with its remaining time (min 1 ms) | n/a |
| Shard 64→65 / heavy_jobs 65→66 | consistent: ci.yml 65 shards, ci-capacity.json 66 "verify + 65 shards", self-test row 9 expects 66; grep found no reader assuming 64/65 | yes (row 9) |

## Findings

### HIGH-1 — The fold unbound five T11/T5 mutation anchors; the PR's selected sweep will refuse them
`scripts/mutations/ci-capacity.json`. At 625a3c0c these resolve 0 times: `t11-ls-remote-comparison-inverted`,
`t11-record-names-every-heavy-run-in-flight` (anchors the pre-fold `records[:] = _pending_records(starts, tool_use_id, now)`),
`t11-record-matched-without-tool-use-id` and `t11-record-matched-by-command-text-and-cwd` (anchor the removed
`_take_pending` kept/hits lines). The anchor of "gh_runs returns [] when gh exits non-zero" (`    if rc != 0:\n`) now
matches 2 times because the new `_skips_ci` repeats it. `check-plan-code.py` returns ok=False for NOT FOUND and for an
ambiguous anchor, so CI's diff-selected sweep goes red on this PR once the fold is pushed. All resolve at 03f4c5c3.
Fix: re-anchor the four on the current text, lengthen the `rc != 0` anchor to a unique one, run
`check-plan-code.py --mutate . --only scripts/ci-capacity.py` (part) before push.

### MEDIUM-1 — Wrong cancel: a pushed head carrying the `skip-checks: true` trailer cancels the PR's only run
`ci-capacity.py:_SKIP_MARKERS` / `_skips_ci` know `[skip ci]`-style subject markers but not GitHub's trailer form
(`skip-checks: true` after a blank line), which also starts no workflow run. Probe P10: commit `p10\n\n\nskip-checks: true`,
push → record `[13]`, post-hook "landed; cancelled run 13" — the replacement never starts, so the PR is left with no
CI run. This is the costly error class the brief names; rare in this repo, hence MEDIUM. Fix: add the trailer
(`skip-checks: true` / `skip-checks:true`, case-insensitive) and a case.

### MEDIUM-2 — Per-call cost: the post hook adds ~0.4 s to every successful Bash call
H1 made `ci-capacity-post.sh` the only unconditional PostToolUse Bash hook. Measured 0.40/0.43 s wall per call (20 calls,
twice, load ~5) for a payload with no record, vs 0.048 s for a bare `python3 -c pass`. Breakdown: compiling the
8183-line script 0.19 s (run as a script, so no .pyc), `main` 0.09 s of which `Home.of`'s three `_home_git` calls
0.077 s. A shell fast path — one `git rev-parse --git-common-dir` and `[ -s "$dir/concurrency/ci-pending-cancels.json" ]`
— measured 0.014 s. Against "development speed is the owner's first priority" this is a tax on every command of
every session. Near-zero design that keeps every spelling covered: the wrapper exits 0 before Python unless the pending
file exists and is not `[]` (note `_drop_pending` leaves a `[]` file — delete the file when the list empties, or grep for
the payload's tool_use_id); a record for this call can only exist if the pre-hook wrote one, so absence is a proof, not
a guess. Optionally move the post path into a small importable module so its bytecode caches.

### LOW-1 — The 47 s worst case omits `Home.of`; the true bound can exceed the 60 s hook timeout
`post_hook` calls `Home.of` (three `_home_git`, each timeout=10) before `_needs_post`, outside `POST_DEADLINE_S`.
Worst case ≈ 2 + 30 + 15 + 2×15 ≈ 77 s > 60 s. Row 19 sums only `STDIN_WAIT + POST_DEADLINE_S + 2*LOCK_DEADLINE_S`, so it
cannot see it. With MEDIUM-2's fast path the no-record case never reaches it; the record case still can. Fix: do the
lockless `_needs_post` check first (it needs only the common dir), and put the git reads inside the deadline or the sum.

### LOW-2 — A lock-wait failure after a successful cancel reports the opposite of what happened
In `post_hook`, if `_drop_pending`'s lock wait fails after `_cancel_after` succeeded, the except path replaces the
cancel lines with NOT RUN "may be left in flight", and the record is later reaped with "nothing was cancelled" — both
false (the run was cancelled). Safe direction, misleading text. Related: the pre-hook holds the lock while reading
GitHub (up to `INVOCATION_DEADLINE_S` 40 s) against the post hook's 15 s lock wait, so a concurrent pre-hook can make a
due cancel lost behind a NOT RUN line. Fix: keep the cancel outcome lines and append the drop failure.

### LOW-3 — Runs matched by head branch name only; a fork's run with the same branch name is cancelled
`_push_start`: `replaces` = in-flight heavy pull_request runs with `r.branch == dst`. Probe P9: a second run on `feat`
with another head sha (`fff…`, standing for a fork PR or an unrelated older head) was cancelled with the PR's own.
Solo repo, so rare. Fix: also require the run's PR number (or head repository) to match the pushed PR.

### LOW-4 — Untested branches (surviving hand mutations)
- `skip-None-records` (`if skip is not False` → `if skip`): an unreadable commit message records a cancel; no case
  drives `_skips_ci` → None. The manifest's only skip mutation (`if False`) tests the True branch.
- `needs_post-stale`: another call's stale record not surfaced by `_needs_post`; no case.
- `skipci-marker-lower`: case-insensitive marker match untested (probe P11 shows `[Skip CI]` behaves correctly).
- `event-default`: forcing `event = "PostToolUse"` survives — no case drives a `PostToolUseFailure` payload through
  `post_hook` to the "did not land" line (probes P2/P3 show it works end to end).
Fix: one case per branch.

### LOW-5 — Stale header comment
`.claude/hooks/ci-capacity-post.sh` header still says "PostToolUse and PostToolUseFailure hook on Bash(*push*)"; since
H1 it runs on every Bash call.

## Hand mutations (copy, `--part t11`)

| Mutation | Result |
|---|---|
| B1-sha-exclusion | KILLED (row 13) |
| dry-run | KILLED (row 14) |
| M3-event | KILLED (row 16) |
| L2-isdir | KILLED (row 21) |
| M2-drop-before | KILLED (row 18) |
| needs_post-invalid | KILLED (row 20) |
| skip-None-records | SURVIVED |
| needs_post-stale | SURVIVED |
| skipci-marker-lower | SURVIVED |
| event-default | SURVIVED |

## Probe table (`scratchpad/probe/drive.py`: bare origin + clone in a temp dir outside the repo, stub `gh` on PATH logging argv; real `--hook`, real command, real `--post-hook`)

| # | Command | Record | Post-hook says | Cancels | Verdict |
|---|---|---|---|---|---|
| P1 | push up to date; runs for current head (1) and older head (2) | feat [2] | landed; cancelled run 2 | 2 | correct — current head's run 1 excluded (B1) |
| P2 | rejected non-fast-forward | feat [3] | did not land; run 3 not cancelled | — | correct |
| P3 | `--force-with-lease`, stale lease | feat [4] | did not land; run 4 not cancelled | — | correct |
| P4 | `-f origin HEAD:refs/heads/feat` | feat [5] | landed; cancelled run 5 | 5 | correct |
| P5 | two pushes in one call, feat lands, zzz rejected | feat [6], zzz [7] | feat landed, cancelled 6; zzz did not land, 7 kept | 6 | correct |
| P6 | tag push | none | — | — | correct |
| P7 | push to another remote, same repo | refused at limit, no record | — | — | correct (no replaces) |
| P8 | `commit && push` | refused at limit, no record | — | — | correct (safe) |
| P9 | run on same branch name, other sha | feat [11, 12] | cancelled 11 and 12 | 11, 12 | LOW-3 |
| P10 | head carries `skip-checks: true` trailer | feat [13] | cancelled 13 | 13 | **WRONG CANCEL — MEDIUM-1** |
| P11 | head subject `[Skip CI]` | none (pre-hook names the skip) | — | — | correct |
| P12 | `--dry-run; true` | none | — | — | correct |

No probe cancelled the current head's run, a run on another branch, or a run behind a push that did not land.

VERDICT: NOT CONVERGED
