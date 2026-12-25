# Backlog #1010 (the OVER-CAPACITY line): round 2 ruling and fold (coordinator)

REVIEW GAP: claude — alternation

```yaml
round: 2
fixes_nontrivial: true
subject: fix-1010
halves:
  codex: ran
  claude: gap
findings:
  - {id: CX2-1, severity: High, aim: deliverable, fix_induced: true, component: check-stalled-work, disposition: fixed, summary: "a job that reads in_progress with the conclusion skipped is left out, so its run reads as not started and is named for cancelling"}
  - {id: CX2-2, severity: High, aim: deliverable, fix_induced: true, component: check-stalled-work, disposition: fixed, summary: "a job with no id still satisfies the count of different jobs, so a malformed list reads as complete"}
  - {id: CX2-3, severity: Low, aim: deliverable, fix_induced: true, component: check-stalled-work, disposition: fixed, summary: "the command to look by hand prints only the first 10 jobs, and no conclusion"}
```

Reviewed head: fa2b560c10e15334c5981522b0d7313350492a2a. Folded at 58af23663 (code, cases, mutations, growth row).
Codex: NOT CONVERGED, 2 major, 1 minor. None filed. Major is High and minor is Low, the log's words.
`scripts/ci-capacity.py` was not edited.

| Finding | Caused by the r1 fold? | Reproduced on the reviewed code | What changed |
|---|---|---|---|
| CX2-1 | Yes, as the reviewer ruled. The skip rule it leans on is ci-capacity's `_sample_shape` and is older than the fold. | `gh run cancel 2` for a run whose job reads `in_progress` and `skipped` | The one rule below |
| CX2-2 | Yes: the fold's count turned a missing id into the text `None` | `gh run cancel 2` for a job list with no id | The one rule below |
| CX2-3 | Yes: the fold wrote that command | The printed command asked for `per_page=10` once, statuses only | `gh api --paginate`, still 10 a page, printing each page's total and each job's status and conclusion |

## The rule, in one place (`run_started`)

CX2-1 and CX2-2 are one class: "not started" was concluded from what a job is not. A run is now not started only when
every job has a whole-number id and is one still to start (a waiting word with a null conclusion, or completed and
skipped), and there are as many different ids as every page's total says. Any other job names no run, and the line
quotes its id, status and conclusion. A started job still settles a run first, by ci-capacity's rule.

## Real job lists read, 2026-12-23, read-only `gh api`

| Source | Runs | What the jobs read |
|---|---|---|
| This repository: the newest 60 runs, plus cancelled, failed and the held re-run 50572815942 | 75, all finished | 4239 jobs, matrix shards and re-runs included: completed with success, cancelled, failure or skipped. Every id a whole number, every total matched. The held re-run lists 0 jobs. |
| Ten public repositories, runs in flight | 88 | `in_progress`, `queued` and `waiting` jobs all with a null conclusion; `completed` with success or skipped. No job was neither started nor still to start. |
| `run_started` itself over runs in flight on five of them | 33 | 20 not started, 11 started, 2 refused (below) |

This repository had no run in flight, so its own queued and in-progress jobs were NOT READ live; the public runs stand in
for them. No job reading `pending` or `requested` was seen anywhere: those two words are accepted on ci-capacity's list.

The 2 refused runs read `in_progress` with no started job. A second look found three such runs, each listing one skipped
job. That refusal is older than both folds, is a stated bound, and was kept: the next job of such a run may start at any
moment, so not naming it is the safe side. The docstring now says the shape is real.

The printed command was run as printed, with real run ids: 122 jobs over 13 pages, and 0 for the held re-run, exit code 0.
The 122-job read took 7.8 s when timed on its own.

## Gates

- `check-stalled-work.py --self-test`: 371/371 (369 before). Two cases are new; the look-by-hand command is compared whole.
- Mutations 267 -> 274: 7 new, 1 re-bound. All 35 #1010 entries were run one by one on copies and killed by the named
  case, beside a passing control. One entry's anchor was shortened after its run; the edited file it makes is the same. The
  full `--mutate` was NOT RUN.
- `check-sweep-growth.py`: 477.1 s against the branch's one row, amended from 382 s to 478 s.

## Thrashing

Not yet, and it is one round away. All three findings came from the round 1 fold, in one component. Round 1 had no
fix-induced finding, so this is the first such round; the trigger is two in a row. A round 3 finding caused by this fold
arms the architecture review. These are not prose-floor findings: two of them named a run for cancelling on bad evidence.
The fold replaces the r1 test with a list of what is accepted, so a shape nobody thought of is refused, not named.
