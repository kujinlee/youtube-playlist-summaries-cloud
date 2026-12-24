Reviewed head: 62d515918745c82ddd9229949ab31dd7006848d8

# fix-1010 — round 1 — Claude half

Range: `origin/master...62d515918`. Every experiment ran on a `git archive` copy outside the repository, with a stub `gh`, except the timings in CL-1 and the job lists in CL-2, which are read-only calls to GitHub. The Codex half was not read. On the copy the self-test passed 359/359 (41 s) and `check-plan-code.py --anchors .` passed.

## Findings

### CL-1 — MAJOR — the jobs read may not fit its time share on real runs, and then the line names nothing
`scripts/check-stalled-work.py` `gh_started` (line 1334) under `CAPACITY_SHARE` (line 302).

The five list queries and then every `gh run view` share 7.5 s. The builder's stub answers at once; GitHub does not. I timed `gh run view <id> --json status,jobs` on ten real `CI` runs of about 122 jobs (2026-12-23, first read of each):

| Run | State when read | Time |
|---|---|---|
| 51500236403 | in progress, attempt 1 | 4.2 s (repeats 4.2 to 4.5 s) |
| 51477169973 | completed, attempt 1 | 8.1 s |
| 51376507821 | completed, attempt 1 | 14.1 s (repeats 8.6 s, 8.8 s) |
| 51105209056 | completed, attempt 1 | 12.5 s |
| 51034877874 | completed, attempt 1 | HTTP 502 after 11.2 s |
| 51162829313 | completed, attempt 2 | 12.5 s |
| 51398283424, 51297347200, 51268606248, 51227284269 | completed, attempts 2 and 3 | HTTP 502 after about 11.2 s each |

A run with no jobs (50572815942, the held one of the row) took 1.1 s. The five lists took 0.8 to 1.1 s, leaving about 6.5 s. One run of ten fits.

- **Bound on this evidence:** the only run read while in progress DID fit, with about 2 s to spare. The rest were finished, and a live run may answer faster. No in-progress re-run was available to time.
- **Input:** the row's two runs, the working one's view taking 8 s (stub).
- **Observed:** `cancel nothing yet: which run is doing work could not be read (the heavy CI run count passed its 7.5s deadline during gh run view 2)`, at 7.5 s. Safe, but not the advice the branch exists to give.
- **Expected:** the working run kept and the held one named.
- **Fix:** do not fetch every job. One started job settles the question, and the first page is cheap: `gh api .../actions/runs/<id>/jobs?per_page=10` took 0.9 to 1.8 s on three of the slow or failing runs above (`per_page=30` took 4.4 s). Read one small page. A started job there means started. If `total_count` is larger than the page and none has started, read the rest or say unread. A held run has no jobs, so it stays one cheap call. The run's status then needs its own cheap read (0.7 s measured without `jobs`).

### CL-2 — MINOR — a held "re-run failed jobs" run can read as started, because the new attempt carries the old jobs as `completed`
`scripts/check-stalled-work.py` `run_started` (line 1308), and the message at line 877.

- **Measured:** run 51227284269, attempt 2, `run_started_at` 03:56:10Z, `created_at` 02:21:47Z. In the first ten jobs of its job list, all marked attempt 2 and `completed/success`, nine carry a `started_at` from 02:21 to 02:51, before attempt 2 existed. They are attempt 1's results, carried over.
- **Input (stub):** run 1, older and held, 121 jobs `completed/success` and one `queued`; run 2 with a job in progress.
- **Observed:** `run 1, run 2 each have a job a runner took, so cancelling one throws work away: choose by hand which 1 to stop`. For run 1's current attempt this is false, and the held run is never named.
- **Expected:** run 1 named for cancel, or at least a sentence that does not claim both are doing work.
- **Not verified:** that GitHub already lists the carried jobs while the attempt is still held by the concurrency group. The row's held re-run listed none.
- **Fix:** for `attempt > 1`, count a `completed` job as started only when its `startedAt` is not before the attempt's start; or state the bound in the docstring and soften the message ("each show a job a runner took, possibly in an earlier attempt").

### CL-3 — MINOR — a hung recent-runs query now removes the cancel advice (a regression)
`scripts/check-stalled-work.py` `capacity_facts` (line 1359) and `_collect` (line 1566).

`capacity_facts` waits for the recent answer before it asks for jobs. Both shares are 7.5 s from the same moment, so when the recent query runs out its share, nothing is left for the job reads.

- **Input (stub):** the five lists and both views fast; the recent `gh run list` hangs.
- **Observed:** `cancel nothing yet … passed its 7.5s deadline before gh run view 1`. No view is ever asked. On master the same input still gave cancel advice (naming the wrong run, as filed).
- **Expected:** a slow recent answer costs only its own note, as the comment at `RECENT_SHARE` says ("never the heavy count's").
- **Fix:** give the job reads a share of their own, or start them on the five's runs without waiting for the recent answer.

### CL-4 — MINOR — three behaviours the branch relies on are pinned by no case
I applied each edit alone to a copy and ran the whole self-test.

| Edit | Result |
|---|---|
| `gh_started` asks for `--json jobs` instead of `status,jobs` | no #1010 case fails (one unrelated F4 failure from machine load, below). In production every read would then be "no status word", so the advice would never appear |
| `ci_capacity().run_all(ask, ids)` → `map(ask, ids)` (one after another) | 359/359 pass. The docstring says "asked together", and with CL-1's timings this decides whether two views fit |
| `which {len(started) - limit} to stop` → `which 1 to stop` | 359/359 pass; no case has two or more runs too many |

**Fix:** compare the whole argv in the "asked for only over the limit" case; add a case where two views must overlap in time (a barrier in the fake budget); add three started runs at limit 1 ("which 2").

### CL-5 — NIT — docstring sentences now out of date
- Module docstring, signal (e): "it is the set the gate counts and **costs no query more**". Over the limit it now costs one per counted run.
- Same section: "The five queries get HALF the deadline (`CAPACITY_SHARE`) of their own", and the comment at line 300. The job reads now spend that share too, and that is CL-1's cause.

## The F4 self-test case (the coordinator's extra question)

"F4: with gh hung, the hook returns INSIDE its timeout with a framed CANNOT RUN naming gh" holds two different margins.

- **Time:** the hook must return in 30 s with `--deadline 3`. It took 3.3 s at load about 15 and at most 6.4 s at load about 100. That margin is wide.
- **The text, which is what fails:** the block must say `passed its 3s deadline during gh api graphql`. That needs the git calls before it, and the load of `ci-capacity.py`, to finish inside the 3 s; otherwise the block names a git call. At load about 15 this still passed 5/5 at a 1 s deadline and failed 5/5 at 0.4 s, so it needs roughly 0.6 s and has about 2.4 s to spare. At load about 100, 3 s failed for both versions (master 5 of 6, branch 4 of 6). I also saw the case itself fail once in a loaded suite run: `got (True, 0, True, False)`.

The builder's suspicion of machine load is right. **This branch does not make the case tighter:** with gh hung, the five lists never answer, so no `gh run view` is issued, and side by side the two versions pass and fail at the same deadlines, within the noise. A sturdier case would accept a deadline message that names any call, or raise its `--deadline`.

## Held
- **A started run named for cancelling:** not produced by both started; two started and one held; three runs at limit 2; a run between jobs; only a skipped job; an ended run; a failed, late, malformed or incomplete answer for one of two runs. An unread answer for any one run names no run. The stated bound (a run can start between the read and the cancel) is real and is written down.
- **More than one page of jobs:** `gh run view` returned all 122 jobs of a run, past its 100 per page.
- **The hook's time bound:** with a view hung, or the recent query hung, `hook_output` returned in 7.5 to 7.6 s and still printed the OVER-CAPACITY line. The added calls use the same share, so they cannot extend it.
- **The started rule is reused, not copied:** `_sample_shape` and `_job_fault` are called in the module already loaded for the count, so no new import can fail in the hook. Its own `CannotRun` is caught.
- **Mutations:** all 14 new ones and the 5 re-bound ones were run one by one on copies. Each was killed, with its named case among the failures. Several also fail other cases, which the harness allows. The full `--mutate` was not run.
- **The measured case** gives the right line end to end; the same input on master names the working run.

## Not run
The full `--mutate` (by instruction), and any timing of a held or in-progress re-run on GitHub (none existed during the review).

VERDICT: NOT CONVERGED
