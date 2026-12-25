Reviewed head: d18d09adf20b47b4f33082c794c56ae426ad3fb6

# Backlog #1010 (the OVER-CAPACITY line names the wrong run): adversarial review, round 3 (Claude half)

REVIEW GAP: codex — alternation

Subject: `git diff origin/master...HEAD` on `fix-1010-held-run`, with the round 2 fold (`6f3a60980..HEAD`) read
separately. Every experiment ran on a clone of the head outside the repository, through the real script or the real
`stalled-work.sh` hook, with a stub `gh` on `PATH`.

No BLOCKER, no MAJOR. Two MINORs, two NITs. I found no answer of `gh` that makes the shipped code name a working run.
None of the four was caused by the round 2 fold; each finding says which commit it comes from.

## Findings

### CL3-1 — MINOR — two parts of the "every job was listed" rule have no case: breaking either one names a run whose list moved between two page reads

`scripts/check-stalled-work.py:1366`, `if {p["total_count"] for p in pages} != {len({j["id"] for j in jobs})}: return None`.

**Input:** run 1 held with 0 jobs; run 2 `queued`, its pages read while its list changes. Two forms:
- *shift:* both pages say 20, and the second repeats id 2010, so 19 different jobs of 20 were seen.
- *grow:* the first page says 20, the second says 21; 20 different jobs were seen.

**Observed at the head:** correct. Both give "cancel nothing yet … gh listed 20 of 20 jobs of run 2 and none of them has
started". **Observed with one edit each:**

| edit | self-test | advice |
|---|---|---|
| `len({j["id"] for j in jobs})` → `len([j["id"] for j in jobs])` | 371/371 pass | *shift*: `gh run cancel 2` |
| `{p["total_count"] for p in pages}` → `{pages[0]["total_count"]}` | 371/371 pass | *grow*: `gh run cancel 2` |

The unseen job may be the one at work, so this is the defect the change exists to prevent. Manifest entry 254 replaces
the whole condition with `False`, which the 25-of-26 case answers; nothing answers for its two halves.
**Expected:** a case for each form, and a mutation for each edit.
**Fix-induced:** no, for the round 2 fold. Both halves arrived in the round 1 fold (`6bed022f8`) without a case; the
round 2 fold only dropped `str(…)` from the id. It is a hole in the tests, not wrong behaviour.
**Proposed fix:** the two inputs above as one case through `_1010`, plus two manifest entries.

### CL3-2 — MINOR — the look-by-hand command does not show whether the run is still live, which is what the line asks the person to check

`scripts/check-stalled-work.py:896-903` (`capacity_item`, the unread branch).

**Input:** any unread reason; the clearest is "run N has ended since it was counted".
**Observed:** the line says "Check, and if the count is really over the limit, choose and cancel the extra by hand", then
prints commands that show only the job total and one line per job. I pasted the printed command, unchanged, against real
run 50572815942 (completed, cancelled while held): it prints `0`. A live held run also has 0 jobs, so it prints the same
`0`. The person cannot tell a run that is over from one that waits, so cannot tell whether the count is over the limit.
The same is missing for "reads in_progress but none of its jobs has started".
**Expected:** the commands show each run's status next to its jobs.
**Fix-induced:** by the round 1 fold, not the round 2 fold. `62d515918` printed `gh run view N --json status,jobs`;
`6bed022f8` replaced it and lost the run's status; the round 2 fold rewrote the command and left that as it was.
**Reach:** the advice stays safe (nothing is named). It costs the person a second look-up.
**Proposed fix:** print `gh api "repos/{owner}/{repo}/actions/runs/N" --jq .status` beside each jobs command.

### CL3-3 — NIT — the message counts listed jobs where the rule counts different ones, so it can contradict itself

`scripts/check-stalled-work.py:1391` (`gh_started`).

**Input:** the *shift* and *grow* answers of CL3-1; also a total of 0 with one job listed.
**Observed:** "gh listed 20 of 20 jobs of run 2 and none of them has started", which reads as proof that the run may be
cancelled, given as the reason not to. The other input prints "1 of 0".
**Fix-induced:** no, for the round 2 fold (round 1 fold text). **Proposed fix:** count different ids and add "its job
list did not agree with its job count".

### CL3-4 — NIT — two texts still point at the read this change stopped trusting

- `scripts/check-stalled-work.py:3336-3337`: the comment says the real reader runs "over a fake `gh run view`". The reader
  has called `gh api` since the round 1 fold.
- `scripts/check-stalled-work.py:906` (the unsure branch): it tells the person to look with `gh run view N --json status`,
  the word #1010 measured as `queued` for both the working and the held run. It does settle that branch's own question
  (did the run end?), but not which run to cancel. It is on `origin/master` too (backlog #840).

**Fix-induced:** no. **Proposed fix:** correct the comment; file the second or give both branches one command.

## Held (tried, could not break)

- **The measured shape through the hook:** held run with 0 jobs, older; worker with 19 jobs in progress; both `queued`.
  Only the held run is named. The same with a `pending` held run and with a 122-job worker between two jobs.
- **An honest held run is named:** 0 jobs, waiting jobs only, and skipped jobs only are all named when another run is kept.
- **Odd answers name no run and give a reason:** a total of 0 with a job, a boolean total, boolean, float or repeated
  ids, a conclusion of `false` or a list, an ended run, a list that shifts or grows between pages. An id of 4,000 digits
  is accepted as a whole number, which is right.
- **A job cancelled before a runner took it** reads as started, so its run is not named. That is the safe side.
- **Time, through the hook (15 s limit):** job reads hang 10.3 s; page 3 hangs 10.0 s; the recent answer hangs 10.2 s with
  the held run still named and a NOT RUN note; that plus 1.2 s per read 10.1 s; both hang 10.2 s, none named; six runs of
  122 waiting jobs 4.4 s. No child process was left behind.
- **The printed command as pasted:** in bash and in zsh it exits 0 and reads all 13 pages of real run 51374595001 (122
  jobs). `{owner}/{repo}` is filled in by `gh`, so it must be pasted inside a checkout, as here.
- **The 35 #1010 mutations (manifest entries 239-273), each run on its own copy:** all go red via the case they name. None
  duplicates another: those that fail the same cases (242/243, 245/246/248, 255/256, 261/262/263, 267/268/269) edit
  different code. The growth buys distinct pins; CL3-1 is what they miss.
- **My own edits that pass 371/371 besides CL3-1, none a finding:** `type(x) is int` → `isinstance` for the id and for the
  total (GitHub sends no booleans); dropping `cwd=repo` from the job read; `JOBS_MAX` of 30, or `<` for `<=` at 300 (a
  smaller limit names fewer runs); catching only this file's `CannotRun` around the job read. Edits to the order of the
  runs, the ended-run check, `JOBS_SHARE` went red.
- **Gates on the clone:** self-test 371/371; `check-plan-code --anchors .`, `check-docs`, `check-ratchet-contract`,
  `check-sweep-growth --base origin/master` (30,522.9 s of 30,650 s allowed) all pass.

## Not run

- The full mutation sweep, and CI. The 35 entries were run by my own loop, not by `check-plan-code --mutate`; unrelated
  timing cases also failed in some of those copies, seven suites being run at once.
- A live over-capacity moment on GitHub: no heavy run was in flight. The live reads were of finished runs only.
- Whether GitHub really shifts or repeats jobs between two page reads: the two forms in CL3-1 are built, not observed.

## Loosening answers

`check-merge-ready.py --flagged-block`, run from the worktree, exited 0 and printed nothing: no line is flagged, so
there is nothing to answer.

VERDICT: CONVERGED
