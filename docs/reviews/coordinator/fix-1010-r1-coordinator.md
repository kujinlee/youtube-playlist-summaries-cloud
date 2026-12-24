# Backlog #1010 (the OVER-CAPACITY line): round 1 ruling and fold (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-1010
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-1, severity: Low, aim: deliverable, fix_induced: false, component: check-stalled-work, disposition: fixed, summary: "a run status word outside the known ones is accepted, and that run can be named for cancelling"}
  - {id: CL-1, severity: High, aim: deliverable, fix_induced: false, component: check-stalled-work, disposition: fixed, summary: "reading every job of a run often does not fit the 7.5 s share, so the line names nothing"}
  - {id: CL-2, severity: Low, aim: deliverable, fix_induced: false, component: check-stalled-work, disposition: fixed, summary: "a held re-run that lists its earlier attempt's completed jobs reads as started: stated as a bound, and the line no longer claims every such run is doing work"}
  - {id: CL-3, severity: Low, aim: deliverable, fix_induced: false, component: check-stalled-work, disposition: fixed, summary: "a hung recent-runs query takes the job reads' time"}
  - {id: CL-4, severity: Low, aim: deliverable, fix_induced: false, component: check-stalled-work, disposition: fixed, summary: "the requested fields, the reads made together and the number to stop were pinned by no case"}
  - {id: CL-5, severity: Low, aim: deliverable, fix_induced: false, component: check-stalled-work, disposition: fixed, summary: "two docstring sentences about cost and shares were out of date"}
```

Reviewed head: 62d515918745c82ddd9229949ab31dd7006848d8 (both halves). Folded at 6bed022f8 (code, cases, mutations);
the sweep-growth row, the decision-log row and this file are in the commit after it.

Codex: NOT CONVERGED, 1 minor. Claude: NOT CONVERGED, 1 major, 3 minor, 1 nit. None filed.
The block above uses the log's words: major is High; minor and nit are Low.
`scripts/ci-capacity.py` was not edited: PR #797 and backlog #1022 hold changes to it.

| Finding | Ruling | What changed | Evidence |
|---|---|---|---|
| CX-1 minor: an unknown run status is accepted | FIX, TDD | `run_started` refuses a status outside `IN_FLIGHT_STATUSES` plus `completed`, ci-capacity's own words. The line then names no run and quotes the word. | Reproduced on a copy of the reviewed code: with run 2 answering `new_word`, the line said `gh run cancel 2`. Case `#1010 r1 CX-1` asks it with and without a started job. |
| CL-1 major: the job reads may not fit the share | FIX, TDD | Per counted run, two calls together: the run's status, and one page of 10 jobs. A started job there settles the run. If none has started, the other pages are read together, inside the same budget. "Not started" needs as many different jobs as every page's `total_count` says; anything less is unread and names no run. A run past 300 jobs (`JOBS_MAX`) with none started on page 1 is not read on. | Timings below. Five `#1010 r1 CL-1` cases: settled by page 1, a started job on the last page, 25 of 25 not started, 25 of 26 unread, past the cap. |
| CL-2 minor: carried-over jobs read as started | BOUND stated, message changed | The module docstring states it. The line now says the runs "each show a job a runner took (a re-run also lists its earlier attempt's jobs), so cancelling one may throw work away". | Reproduced on the reviewed code. It errs on the safe side: that run is never named. The reviewer measured that carried jobs carry the NEW `run_attempt`, so that field cannot tell them apart. `started_at` could, but only after reading every page of such a run. The one held re-run measured (50572815942) listed no jobs. |
| CL-3 minor: a hung recent query removes the advice | FIX, TDD | `recent_in_time`: the count waits for the recent answer only until half of its own share (`JOBS_SHARE`) is left, then goes on with the five's runs, as it already did for a failed one. The cancelled-run line keeps its full share. No bound was lengthened. | Two `#1010 r1 CL-3` cases: one end to end, where the stub holds the recent answer until a job read arrives, and one for the wait itself (two amounts of time left, and an answer that has come). Real hook with a stub `gh`, below. |
| CL-4 minor: three behaviours unpinned | FIX | The "asked for only over the limit" case compares the whole commands. A barrier of 4 proves the reads overlap, and no clock is compared. Three started runs at limit 1 must say 2. | Mutations for the page size, the runs, a run's status and first page, its other pages, and the number: each killed. |
| CL-5 nit: docstring sentences | FIX | Signal (e) says counting costs no query more and the job reads do, and that both spend `CAPACITY_SHARE`. The comment at the constant says the same. | `check-docs.py` OK. |

## What ci-capacity's own rule says about a partial sample

It has none to reuse. `_sample_shape` classifies whatever list it is given and never looks at a total. The nearest rule
is `_in_flight_from`: a list that may be truncated is CannotRun. The fold applies that principle to jobs: a sample can
prove "started", and only a complete list can prove "not started".

## Read times, 2026-12-23, read-only `gh api`

All runs had finished; no run was live to time.

| Read | Time |
|---|---|
| One page of 10 jobs, runs of about 122 jobs | 0.83 to 1.82 s |
| One page of 100 jobs | 3.0 s and 5.1 s; HTTP 502 after about 10.8 s on 6 of 8 runs tried |
| `gh_started`, two runs, page 1 settles both (6 tries) | 0.87 to 1.75 s |
| `gh_started`, every page of every run read (9 tries, one or two runs) | 2.22 to 3.79 s |
| The five list queries, once | 0.79 s |

The worst of these added together is about 4.6 s of the 7.5 s share. On the three runs examined, page 1 held the job
that started first in the whole run: the list is in job-id order, `verify` and then the sweep shards.

The real hook with a stub `gh`, on a loaded machine (deadline 15 s):

| Stub | Time | Line |
|---|---|---|
| answers at once | 7.2 s | held run named for cancel |
| job reads hang | 11.3 s | cancel nothing yet, with the reason |
| recent query hangs | 10.5 s | held run named; the cancelled-run check says NOT RUN |

## Bounds that remain

- A run named as not started can start between the read and the cancel (stated before this fold).
- CL-2's bound, above.
- When the recent answer comes after half the share, the count is the five's alone, so a run in a status word the five
  do not ask for is not counted. A failed recent answer already did this.
- The live-run time is NOT MEASURED: no run was in progress.

## Re-bound mutations

Seven entries carry the moved text: the no-budget count (#811 T8 r1), the five answers alone (#840), and the #1010
entries for queued jobs, a failed read, not JSON, no job list, and `in_progress` with none started. One more names a
renamed case. Their intent is unchanged.

## Gates

- `check-stalled-work.py --self-test`: 369/369 (359 before).
- Mutations 253 -> 267. All 22 touched entries (14 new, 8 changed) and the 8 other #1010 entries that share the code were
  run one by one on copies: 30 of 30 killed by the named case, beside a passing control. The full `--mutate` was NOT RUN.
- The results of the document and ratchet guards are in the fold's report; `check-sweep-growth.py` reads 381.6 s
  against the amended row's 382 s.

## Thrashing

No finding came from an earlier fold: this is the first round. Round 2 should attack the page rule (an answer that is
short, repeated or changing between pages) and the wait on the recent answer.
