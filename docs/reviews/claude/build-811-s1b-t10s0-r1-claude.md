Reviewed head: df0aa39c95b186478a072426403454645c1b4361

# build-811-s1b-t10s0 — round 1, Claude half

Subject: `git diff be3caa77..df0aa39c` (backlog #811 S1b, Task 10 Step 0: `overlap_verdict`, `--overlap-verdict`,
six manifest mutations, one sweep-growth line). Spec: plan `2026-12-04-concurrency-capacity-gate.md` Task 10
(lines 1556-1660). Reviewed at df0aa39c.

## What I ran

| Command | Result |
|---|---|
| `python3 scripts/ci-capacity.py --self-test` (rc as its own command) | rc 0, `716/716 self-test cases passed`, 54 s |
| the six `t10-*` manifest mutations applied by hand to a COPY (rsync of the worktree minus `.git`/`node_modules`), each with `--self-test --part t12` | all six rc 1, each with its named `expect` case in the FAIL lines |
| eleven further hand mutations on the copy (below) | ten killed, one SURVIVES (L1) |
| 13 adversarial logs run through `--overlap-verdict` (generator: scratchpad `r811cl/gen.py`) | table below; three read HELD that should not (H1, M1) |

Row 12 compares against a literal dict written in the case (`literal = {(): "INCONCLUSIVE", ...}`), never
`SHAPE_WORDS`: good. Row 8 swaps both the arguments and every sample pair: good. Row 1's last sample
`(e_done, l_running)` is outside the window, so the row does exercise the window rule.

## Findings

### H1 (HIGH) — a final view whose run is NOT completed can read HELD

`scripts/ci-capacity.py:_overlap` never reads either final view's run-level `status`. E_end is the max
`completedAt` of the jobs the final view LISTS; if EARLY is still `in_progress` and its later jobs are not yet in
the list (a `needs:`-gated job such as `mutation-sweep-complete` before its dependency finishes; or the poll ended
at its 120-minute bound), E_end is too early and a LATE that ran while EARLY was still running reads HELD.

Probe `p1-early-not-completed.jsonl`: five in-window samples LATE `pending`/no job, then a final line with EARLY
`status: in_progress` holding one completed job (end T0+600) and LATE completed with L_start T0+700:

```
HELD
shapes: NOJOB 5, QUEUED 0, RUNNING 0 (5 in-window sample(s) of 6); RUNNING from the timestamps (L_start < E_end): no
```

LATE completed while EARLY was not, which is overlap by definition; the tool prints the PASS word with rc 0. The
plan puts "INCONCLUSIVE if the poll ended before both completed" in the PASS paragraph, i.e. on the coordinator,
but the verdict is meant to be code (round-2 F6/F7) and the docstring already claims `a`, `b` are "completed
`gh run view` objects" without checking it. Reachability is narrow (needs a timeout or a needs-gated job missing
from the list), but this is the false-PASS direction and the fix is one clause.

Fix: in guard 1, `INCONCLUSIVE` unless both final views have `status == "completed"`; a case built from p1's world.
Optionally also require every LATE job `status == "completed"` (already implied by `whole`).

### M1 (MEDIUM) — absence of `jobs` is read as NOJOB, the PASS shape

`_jobs` returns `[]` for a view with no `jobs` key, a non-list `jobs`, or `{}`; `_sample_shape` turns `[]` into
`NOJOB`; and `_in_window` counts a LATE view with no `status` as "not completed". So a sample that carries no
evidence at all becomes evidence for HELD.

- `p2-empty-late-views.jsonl` (every LATE sample `{}`, as a poller writing `{}` on a failed `gh` call would) → `HELD`, NOJOB 5.
- `p3-late-no-jobs-key.jsonl` (LATE samples `{"status":"queued","attempt":1}`, no `jobs`) → `HELD`, NOJOB 5.

Real `gh run view --json ...,jobs` always emits `jobs`, so this needs a poller fault — but Step 4's poller is
written by hand by the coordinator and is not under test, and the reader accepts the fault silently. NOJOB must
be positive evidence: a run view that exists, has a string `status`, and a `jobs` LIST that is empty.

Fix: `overlap_report` (or `_overlap`) refuses — CANNOT RUN naming the line — any view lacking a string `status`
or a list `jobs`; one case per refusal. (The EARLY side fails safe today: `p11`, EARLY `{}`, drops the samples
and reads INCONCLUSIVE.)

### L1 (LOW) — the sample-level RUNNING branch has no killing case

Hand mutation on the copy: delete `if any(_when(j.get("startedAt")) is not None for j in jobs): return RUNNING`
from `_sample_shape` → `--self-test --part t12` rc 0 (survives). Every fixture with a RUNNING sample also has
L_start < E_end, so the timestamps decide. Add a case where a RUNNING sample is the only RUNNING evidence (final
L_start ≥ E_end, e.g. stale/inconsistent final view) expecting OVERLAPPED, and a manifest entry. In consistent
data the two agree, which is why it is LOW.

### L2 (LOW) — Step 4's "append the final view of each" vs the reader's "last line holds both"

The plan says "After both complete, append the final `gh run view` of each"; `overlap_report` requires every
line to name both runs and takes the LAST line as the final views. A coordinator appending one line per run gets
`p4-final-two-lines.jsonl` → rc 2 `line 6 ... names the runs 11`. Loud, so not costly, but the contract is
written in two places that disagree on shape. State the line shape in the plan's Step 4 (one line,
`{"at":…,"runs":{P:…,Q:…}}`) or let the reader merge trailing single-run lines.

### L3 (LOW, unverified: no network) — job-time assumptions about real `gh` output are not checked

- A job whose `startedAt`/`completedAt` is gh's zero time (a skipped or never-started job, if gh renders it so)
  makes `whole` false and the whole probe INCONCLUSIVE (`p5-skipped-zero.jsonl`). Two INCONCLUSIVE probes are a
  FAIL by Step 7. Whether a `conclusion: skipped` job carries real stamps or zero ones is not shown by any fixture.
- If GitHub stamps `startedAt` on a job that is still `queued` for a runner, a QUEUED sample reads RUNNING →
  OVERLAPPED (`p6-queued-with-startedAt.jsonl`), turning a retryable STARVED into a FAIL. `_sample_shape` reads
  `startedAt`, not `status`, per the plan's definition.

Both are the "mock tests the contract you imagined" shape. Cheap check before Step 4: run
`gh run view <any past PR run of CI> --json attempt,status,conclusion,createdAt,jobs` and run the reader's
`_when`/`_sample_shape` over it; or decide skipped jobs are excluded from E_end/L_start explicitly.

## Probe table

| Log / mutation | Got | Expected / note |
|---|---|---|
| p8 clean held log (control) | HELD rc 0 | HELD |
| p1 EARLY final `in_progress`, later job unlisted | **HELD** | INCONCLUSIVE (H1) |
| p2 LATE samples `{}` | **HELD** | not HELD (M1) |
| p3 LATE samples without `jobs` | **HELD** | not HELD (M1) |
| p4 final views on two single-run lines | rc 2 CANNOT RUN | contract mismatch (L2) |
| p5 EARLY skipped job with zero times | INCONCLUSIVE | conservative; real shape unverified (L3) |
| p6 queued LATE job with a `startedAt` | OVERLAPPED | depends on real gh shape (L3) |
| p7 fractional-second stamps | INCONCLUSIVE | conservative; gh prints whole seconds |
| p9 LATE view `null` | rc 2 CANNOT RUN | correct |
| p10 `attempt` as string `"1"` | INCONCLUSIVE | conservative |
| p11 EARLY sample `{}`, LATE running | INCONCLUSIVE | safe direction |
| p12 LATE final has no jobs | INCONCLUSIVE | correct |
| p13 stale poll line after the final one | INCONCLUSIVE | safe direction |
| mut: in-window drops LATE-not-completed | killed (row 13 b) | |
| mut: in-window drops EARLY in_progress | killed (rows 1, 3, 8) | |
| mut: LATE.createdAt ≥ E_end guard dropped / `>` | killed (row 4 a/b) | |
| mut: CANCELLED guard dropped | killed (row 7) | |
| mut: `whole` dropped | killed (row 6) | |
| mut: zero time accepted | killed (row 6 zero-time) | |
| mut: E_end = min / L_start = max | killed (row 9 b, report) | |
| mut: equal createdAt allowed | killed (row 8 b) | |
| mut: sample RUNNING branch deleted | **survives** | L1 |
| the six manifest `t10-*` mutations | all killed by their named case | |

VERDICT: NOT CONVERGED
