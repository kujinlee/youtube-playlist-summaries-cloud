Reviewed head: a88e44d806d820599cfcb7539b81df72dcc7bf1b

# build-811-s1b-t10s0 — round 3, Claude half

Subject: `git diff 99878e2a..a88e44d8` (the round-2 fold: R2-H1 the window is both runs' status, R2-M1 skipped jobs
left out of a sample, R2-M2 an unknown job status is CANNOT RUN, R2-L1 two cases renamed as guards), read in the
context of `git diff be3caa77..a88e44d8`. Spec: plan `2026-12-04-concurrency-capacity-gate.md` Task 10 ("Two guards
come first" through Step 4). Reviewed at a88e44d8, clean tree.

## What I ran

| Command | Result |
|---|---|
| `python3 scripts/ci-capacity.py --self-test` (rc as its own command) | rc 0, `736/736 self-test cases passed` |
| `oldnew.py`: the R2-H1, R2-M1 (both halves) and R2-M2 fixtures through `overlap_verdict` imported from `git show 99878e2a:scripts/ci-capacity.py` and from a88e44d8 | old: `HELD` / `OVERLAPPED`,`OVERLAPPED` / `STARVED`; new: `OVERLAPPED` / `HELD`,`STARVED` / `CannotRun`. Each new case fails on 99878e2a for the reason its name claims |
| `mut.py`: the three new manifest mutations applied to a `git archive` copy of a88e44d8 (scratch, outside the repo), each run with `--self-test --part t12` | all three rc 1, each with its named `expect` case among the FAIL lines (window: 2 fails; skipped: 1; unknown status: 3) |
| `mklogs.py`: 8 adversarial logs in gh's real job shape (`databaseId`, `name`, `url`, `steps`, `conclusion: ""` while unfinished, zero-time stamps) through `--overlap-verdict` | table below |

## Probe table

| Log | World | Verdict, rc | Right? |
|---|---|---|---|
| L1 | LATE created 10 s before E_end; one in-window sample, LATE run `queued` with `jobs: []`; LATE's jobs listed `queued` only after EARLY completed; L_start after E_end | `HELD`, 0 | Spec-conformant; a false PASS only if LATE is requested in EARLY's last seconds — Step 3 (within 60 s of P) makes it unreachable. See L-1 |
| L2 | LATE run status `in_progress` (GitHub started it) with `jobs: []` in both in-window samples; L_start after E_end | `HELD`, 0 | Spec-conformant (NOJOB is "no job"), but the run status contradicts "held". See L-1 |
| L3 | broken group: LATE `queued`/no jobs, then a `queued` job (placeholder startedAt), then `in_progress`; finals overlap | `OVERLAPPED`, 0 (NOJOB 1, QUEUED 1, RUNNING 1) | yes |
| L4 | one transient gh failure: the poll wrote `null` for Q's view on line 2 | rc 2, CANNOT RUN line 2 | correct for the reader; costs a whole probe. See L-2 |
| L5 | held world, EARLY's run `requested` then `waiting` (a `waiting` job) then `in_progress`; LATE `pending` throughout | `HELD`, 0 (NOJOB 3) | yes — the wider window admits these samples and they add only NOJOB |
| L6 | EARLY `completed` in a sample, then re-run: final EARLY `in_progress`, attempt 2 | `INCONCLUSIVE`, 0 | yes |
| L7 | held world, but LATE's final holds a job `completed`/`cancelled` whose startedAt is the queued placeholder (createdAt + 1 s), run conclusion `failure` | `OVERLAPPED`, 0 | a false FAIL; unreachable in the probe. See L-3 |
| L8 | held world, EARLY's final holds a `skipped` job with zero-time stamps | `HELD`, 0 | yes |

The brief's fold-specific questions, answered:

- **A sample before LATE exists:** Step 4's poll starts after Step 3, so both ids exist on every line; a run that
  exists but has no job reads NOJOB (L1, L5), which the spec intends.
- **A run status `waiting`/`requested`:** inside the window (only `completed` is out), adding only what LATE's jobs
  show (L5). No false result.
- **EARLY completed in a sample but not in the final view:** the final-status and attempt guards make it
  INCONCLUSIVE (L6). The reverse is the ordinary case.
- **After LATE.createdAt but before LATE has a job:** NOJOB, as specified (L1, L2) — the only HELD-bearing gap, L-1.
- **The wider window (fold-induced?):** the samples it now admits are those where EARLY's run is not completed but no
  EARLY job is `in_progress` (queued, between jobs, or after the last job but before the run flips). A group-held LATE
  cannot have a job in any of them (the group releases on EARLY's RUN completing), so they add NOJOB in a held world
  and RUNNING in a broken one. I found no input on which the wider window turns a correct word into a wrong one.
- **Would a real Step 4 log hit CANNOT RUN from a job field?** No: GitHub's workflow-job `status` enum is exactly the
  six in `JOB_STATUSES` (`queued`, `in_progress`, `completed`, `waiting`, `requested`, `pending`), gh emits `status`
  on every job, and the extra fields gh emits (`databaseId`, `name`, `url`, `steps`) are ignored (L3, L5, L8 read
  clean). Only a failed gh call written into the log does (L-2).

## Findings

No BLOCKER, HIGH or MEDIUM. Nothing below is fix-induced.

### L-1 (LOW, pre-existing, spec) — NOJOB ignores LATE's RUN status

`scripts/ci-capacity.py:_sample_shape` reads only LATE's jobs, so a LATE whose run is `in_progress` or `queued` with
no job listed is NOJOB, the PASS shape — the same as a `pending` (group-held) run. L2 reads `HELD` although GitHub
had STARTED LATE. Reachability is low: the measured run 47659165981 lists a `queued` job within about a second of
the run's createdAt, and a broken group's LATE is created about 60 s into a ~10-minute EARLY, so a RUNNING or QUEUED
sample almost surely appears. The cheap hardening is evidence, not a rule change: print the set of LATE run
statuses seen across NOJOB samples on the shapes line, so Step 6's record shows whether "NOJOB" meant `pending`
(the documented held shape the probe tests). Command: `python3 scripts/ci-capacity.py --overlap-verdict
logs/L2-late-inprogress-nojobs.jsonl` → `HELD`, `NOJOB 2`.

### L-2 (LOW, pre-existing, plan Step 4) — one failed gh call voids the whole probe

`overlap_report` (strict since R1-M1, rightly) refuses any line whose view is not an object with a string `status`
and a `jobs` list. Step 4 says each line holds the output of `gh run view` but not what the poll writes when one of
~960 calls (2 runs × 4/min × 120 min) fails transiently. Written as `null` or an error object, the reader stops CANNOT
RUN (L4) and the probe — two heavy CI runs and the coordinator's time — is repeated. Fix in the plan's Step 4 text,
not the reader: a line is appended only when both gh calls exit 0 with JSON; a failed poll writes nothing (the next
one, 15 s later, is the evidence). Command: `--overlap-verdict logs/L4-gh-transient-null.jsonl` → rc 2.

### L-3 (LOW, pre-existing) — a never-started cancelled job's placeholder startedAt counts in L_start

`_overlap.ran` excludes only `conclusion == "skipped"`. A LATE job cancelled while still `queued` keeps the queued
placeholder startedAt (≈ LATE.createdAt + 1 s, MEASURED behaviour of a queued job), so L_start < E_end and the word is
`OVERLAPPED` — a false FAIL, which stops S1b (L7). Unreachable in this probe as far as I can see: the sweep matrix is
`fail-fast: ${{ startsWith(github.ref, 'refs/heads/batch/') }}` (false on `probe-group-*`), a failed `needs:` gives
`skipped`, and a cancelled RUN is caught by the CANCELLED guard first. Worth a sentence in Step 6's record ("if
L_start is within seconds of LATE.createdAt, read the jobs before calling it a FAIL"), not a code change now.

## Round-2 fold, checked

- R2-H1: `_in_window` is now `all(isinstance(v, dict) and v.get("status") != "completed" ...)`; the R2-H1 fixture
  reads `HELD` on 99878e2a and `OVERLAPPED` at a88e44d8; the mutation restoring the old window dies on two cases.
- R2-M1: `_sample_shape` filters `conclusion != "skipped"` AFTER the fault scan, so a skipped job is still checked
  for a valid status (it is `completed`, valid). Both halves of the case fail on 99878e2a.
- R2-M2: `_job_fault` is applied on every line and both runs in `overlap_report`, and in-window LATE samples in
  `overlap_verdict`. Its three log cases and the direct case all fail when the status check is disabled.
- R2-L1: the H2c case is renamed a GUARD; the H2a case is rewritten for the new window, and its first half (EARLY's
  run `queued`, LATE `in_progress` → OVERLAPPED) is a real regression case for R2-H1 (it fails under the window
  mutation).
- Header case count 736 matches the run; `expected_mutations.py` 329 = 326 + 3; the sweep-growth line's 3 × 115 = 345.

VERDICT: CONVERGED
