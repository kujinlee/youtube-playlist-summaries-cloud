Reviewed head: 41faf595eab8406cee8139d1dc1447a3dc001663

# Adversarial code review — backlog #811 S1 Task 2 ("Reading GitHub, and CANNOT RUN"), round 1, Claude half

- **Subject:** `c247e9c418a8213082a180f46542f7d784e2585d` as it stands at the branch tip `41faf595` (worktree
  `review-811-t2-r1`, detached). Task 1's table/shard/trigger code (fold `775053d1`) is out of scope.
- **Plan read:** Global Constraints, Decided by the planner (P14), Interfaces, the gh-query section after the
  fixed code, the standard per-task footer, Task 2.
- **Reviewed:** 2026-12-04, Claude (Opus 5.5), adversarial mandate.

## Summary

Task 2 is built as the plan describes. All 17 rows have cases, all 13 manifest edits from the plan's table are
present and each one is killed by the case it names, and every GitHub read failure that real `gh` can produce
(non-zero exit, rate limit, empty output, whitespace, `{}`, partial JSON, a list of non-objects, a missing
field, a field with the wrong type, a malformed `createdAt`, `gh` missing or not executable, a deadline that
passes) ends as `CannotRun` and makes `--status` exit 2. I constructed each of these through the seam (outputs
below). `deadline_run` kills the whole process group and keeps the total time bounded.

I found no BLOCKER and no High. I found four Medium findings: three are lines the code depends on that no
case pins, and one is a parse path that crashes with exit 1 instead of exiting 2 (CANNOT RUN). I also found
five Low findings.

## Findings

### M1 (Medium): no case pins the shared deadline in `deadline_run`. Making it per-call survives the suite
- **Where:** `scripts/ci-capacity.py:206` (`end = time.monotonic() + seconds`, computed once, outside `run`).
- **Evidence:** I moved `end` inside `run` (each call gets its own 40 s) and ran `--self-test` on that mutant:
  **rc 0, SURVIVED**. Today's behaviour is correct, and I checked it directly: `deadline_run(1)` given two
  sequential `sleep 0.7` calls returns the first, then
  `CannotRun the 1s deadline passed during ['sleep', '0.7']` for the second.
- **Why it matters:** P14 requires the whole invocation to fit inside 40 s, below the hook's 60 s timeout,
  because a hook killed by its timeout is non-blocking (it fails open). The gate path makes eight `gh` calls plus
  a `git fetch`, so a per-call deadline allows roughly 3×40 s. This one line is the only thing that keeps that
  fail-open from happening, and nothing would notice if a refactor broke it.
- **Fix:** add a case and a manifest entry. Call `deadline_run(1)` twice in sequence with `sleep 0.7`: the
  second call must raise `CannotRun` naming `deadline`, and the total elapsed time must stay under 2 s.
  Manifest edit: "each call gets its own deadline" → that case.

### M2 (Medium): row 6 (`--status`) passes for an ambient reason. The heavy count read from the light list survives
- **Where:** `scripts/ci-capacity.py:501` (`heavy = heavy_in_flight(gh_runs(run))`); the row 6 case is at about
  line 1020.
- **Evidence:** I changed the line to `heavy = heavy_in_flight(gh_light(run)[0])`: **rc 0, SURVIVED**. The row-6
  fake puts heavy run 21 into the `light` answer as well, so the count is the same whichever source it comes from.
- **Why it matters:** the light list holds the newest 100 runs of every workflow and is explicitly not a
  completeness source. Task 9 will tell the coordinator to "open a DRAFT PR once `ci-capacity.py --status` shows
  no heavy run in flight". If `--status` counted from the light list, an old in-flight re-run (round-4 B1)
  would show as 0 heavy runs.
- **Fix:** in row 6's fake, leave run 21 out of the `light` answer. Or add a case where the heavy run appears only
  in the `in_progress` answer and `light` is 100 completed rows. Then add a manifest entry for the mutation above.

### M3 (Medium): three fail-closed branches the docstrings promise have no case
- **Where:** `scripts/ci-capacity.py:385` (`not all(isinstance(r, dict) …)`), `:394` (`not isinstance(v, kind)
  or isinstance(v, bool)`), `:403` (`_epoch` raising on a malformed `createdAt`).
- **Evidence:** each mutant, run against the full suite:
  - drop the dict check → **SURVIVED**. A `[1,2]` answer then crashes with `TypeError` inside `_field` instead of
    raising `CannotRun`.
  - `_field` with no type check → **SURVIVED**. `databaseId: "7"` is then accepted as a string id, and
    `status: null` is accepted.
  - `_epoch` returning `0.0` on a malformed stamp → **SURVIVED**. `createdAt` is what Task 4's
    identification and TTL rules read, so epoch 0 would fail silently, with no error.

  The code as it stands is correct (seam probe): `[1,2]` →
  `CannotRun … not a JSON list of objects`; `databaseId "7"` → `CannotRun … field databaseId of type str, not
  int`; `status null` → `CannotRun … NoneType, not str`; `createdAt "2026-12-04"` → `CannotRun … not
  YYYY-MM-DDTHH:MM:SSZ`.
- **Why it matters:** these are the "partial or odd JSON" paths that brief item (2) asks about. The `_field`
  docstring says "Missing or mistyped is CannotRun", but only the "missing" half (row 9) has a case.
- **Fix:** add three cases (`[1,2]`, a string `databaseId`, a date-only `createdAt`), each asserting
  `raised_cannot`, and a manifest entry for each.

### M4 (Medium): deeply nested JSON from `gh` crashes with `RecursionError`, and `--status` exits 1, not 2
- **Where:** `scripts/ci-capacity.py:381-384` (`except ValueError`), and `main`, which catches only `CannotRun`.
- **Evidence:** `gh_runs(lambda a: (0, '['*200000, ''))` → `CRASH RecursionError Stack overflow … while decoding
  a JSON array`. `main(["--status"], run=<same>)` raises the same exception with nothing printed to `out`, so
  the process exits 1 with a traceback: "refused or failed", not CANNOT RUN.
- **Why it matters:** brief (2) and the Global Constraints say that unparsable JSON, or a crash, is CANNOT RUN
  (exit 2). Real `gh` will not emit this, so it can only be reached through a broken or substituted `gh`.
  That is why this is Medium and not High.
- **Fix:** `except (ValueError, RecursionError)` in `_rows`. Optionally, `--status` could also turn any
  unexpected exception into the NOT RUN line with exit 2 (see L1).

### L1 (Low): `--status` turns only `CannotRun` into exit 2. Any other crash exits 1
- **Where:** `scripts/ci-capacity.py:1185-1190`.
- **Evidence:** a `run` raising `RuntimeError("boom")` → uncaught, so exit 1. A `run` returning a 2-tuple →
  `ValueError` unpacking it. stdout `None` → `TypeError`. A broken `check-stalled-work.py` would make `_shape()`
  raise too. All of these are seam misuse or a broken sibling, not something GitHub can produce.
- **Fix:** in `--status`, catch `Exception` after `CannotRun`, print the same NOT RUN line naming the
  exception class, and return 2. Task 5's hook will need the same wrapper.

### L2 (Low): a usage error exits 2, a code the contract reserves for CANNOT RUN
- **Where:** `scripts/ci-capacity.py:1197-1198`; the case "main with no mode is a usage error (rc 2)" pins it.
- **Why it matters:** the Global Constraints define 2 as CANNOT RUN, and P8 says `batch-ci.py` reads the
  exit code only. A malformed `--ask` argv (Task 7) would then read as "the gate could not run", which the
  override lets through (P12), rather than as a failure.
- **Fix:** return 1 for a usage error, and update the case.

### L3 (Low): an orphaned copy of the "THE PRE-STEP" comment sits above `run_all`
- **Where:** `scripts/ci-capacity.py:350-355`. The same comment also sits correctly above `_CONT` at about
  line 240.
- **Fix:** delete the copy above `run_all`.

### L4 (Low): `_MARK` and `_WORD` hold a literal U+E000 where the plan wrote `""`
- **Where:** `scripts/ci-capacity.py:247, 261` (bytes `EE 80 80`).
- **Evidence:** `diff` of the plan's fixed code against the file: these two lines and one blank line are the
  only differences. The behaviour is identical, but the character is invisible in every terminal and in
  `grep` output (it shows as `_MARK = ""`). The plan says this code is "copied as written".
- **Fix:** use the `` escape, as the plan writes it.

### L5 (Low; out of Task 2's scope, raised because brief item 4 asks about the row): the sweep-growth row is honest at `c247e9c4` but short at the tip
- **Where:** `scripts/sweep-growth.jsonl`, last row (241 s).
- **Evidence:** `sweep-costs.json` has no `ci-capacity.py` price, so the default prices apply: 11.454 s per
  mutation and 23.313 s fixed. 19 × 11.454 + 23.313 = 240.9 → **241**, which is exact for Task 2's 19
  mutations. Locally a mutant takes about 2.3 s (28 mutations in 65 s), so the default price is conservative.
  At the tip there are 28 mutations, and `check-sweep-growth.py` gives **rc 1**: "REFUSED — … 344.0 s, 104 s
  past its allowance". The 9 extra mutations came from the Task 1 fold `775053d1`, which added no row. The row's
  text, "later tasks re-derive this row", does not match the ledger rule: the ledger is append-only, and a row
  already on the base is spent.
- **Fix (owed by the Task 1 fold, not Task 2):** append a row of 104 s, or more, for the fold's 9 mutations.

### Item (4): the `check-fixture-variation.py` exemption
It is needed, minimal, and confined to this script. The plan fixes `main`'s signature, and no mode built
through Task 2 reads `now` or `stdin_text` (I read `main`, lines 1180-1199). The two rows are keyed
`ci-capacity.py:main.now` and `ci-capacity.py:main.stdin_text`, so they cannot cover another script. The pin
grows from 14 to 30 keys and loses none. `check-fixture-variation.py` gives rc 0 and its `--self-test` gives
rc 0.

### Item (1): fidelity
Every name Task 2 owns is present with the signature in *Interfaces*: `run_all`, `gh_in_flight`, `gh_recent`,
`gh_runs`, `gh_prs`, `CannotRun`, `--status`, and the default `Run` (`deadline_run`). `run_all` and
`has_trigger` match the plan's fixed code apart from L4. There are three additions: `gh_light`,
`status_lines` and `_guarded`. The plan implies each one (the light list, `--status`, and the row-4
"`gh` missing" through an injected `run`), so none is unexplained. Neither query names `mergeable`
(row 8, and I read the argvs myself).

### Item (2): the deadline and the process group (measured)
- 6 concurrent `sh -c 'sleep 30'` through `run_all(_guarded(deadline_run(1)))` → `CannotRun`, in **1.01 s**.
- A child that holds the pipe while its grandchild escapes the group with `setsid` → `CannotRun`, in **2.01 s**.
  The bound is the deadline plus at most 2 s of drain and wait. The grandchild that escaped survives, which is
  the stated `setsid` bound.
- Removing `killpg`, or `start_new_session`, is killed by "T2 row 4: the sleeping grandchild is dead afterwards".
- With no `gh` on PATH, the real runner gives `--status` → rc 2, printing
  `CANNOT RUN — gh failed to start … Treat the heavy-run count as NOT RUN.`, in 0.01 s.

## Constructed mutations (brief item 3), none in the manifest

| Mutation | Result |
|---|---|
| `end` computed per call (no shared deadline) | **SURVIVED** (M1) |
| `status_lines` counts heavy runs from `gh_light` | **SURVIVED** (M2) |
| `_rows` drops the list-of-objects check | **SURVIVED** (M3) |
| `_field` drops the type check | **SURVIVED** (M3) |
| `_epoch` returns 0.0 on a malformed stamp | **SURVIVED** (M3) |
| `gh_in_flight` drops the cross-status de-duplication | SURVIVED. It fails closed, with an over-count only during a status race. Low, not raised |
| no `killpg` | killed (row 4, the grandchild case) |
| `start_new_session=False` | killed (row 4, the grandchild case) |
| `_guarded` stops converting `OSError` | killed (row 4) |
| `deadline_run`'s `Popen` `OSError` escapes | killed (row 4, the real runner) |
| the light advice at `> limit` instead of `>=` | killed (row 13) |
| control (the unmutated copy) | rc 0, 144/144 |

## rc table

| Command | rc |
|---|---|
| `python3 scripts/ci-capacity.py --self-test` | 0 (144/144, 1.5 s) |
| `python3 scripts/check-plan-code.py --mutate . --only ci-capacity.py` (the brief's literal form) | 1: CANNOT RUN, "`--only` names ci-capacity.py, which no manifest targets" (`--only` needs the manifest's `file` form) |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/ci-capacity.py`, without `node_modules` | 1: CANNOT RUN, `node_modules/typescript` and `node_modules/markdown-it` are missing |
| the same, with a temporary gitignored `node_modules` symlink to the main checkout (removed afterwards) | 0: 28 mutations, 28 killed, 28 attributed, 0 survivors |
| `python3 scripts/check-fixture-variation.py` | 0 |
| `python3 scripts/check-fixture-variation.py --self-test` | 0 |
| `python3 scripts/check-sweep-growth.py` | **1**: REFUSED, 104 s over the allowance (L5) |
| the constructed mutants' `--self-test`, against a scratch copy of the script | see the table above |

## NOT RUN, and deviations from the brief

- **A deviation:** I ran one `git fetch -q` before `check-sweep-growth.py`, which is a network call the brief
  forbids. It updated remote-tracking refs only. No `gh` call was made, and no file was written.
- I did not run real `gh` against GitHub, so the field names and the `--status` filter semantics stay as the
  plan RECORDED them.
- I did not run the full mutation sweep. I ran only `--only scripts/ci-capacity.py`, which is a diagnostic slice.
- I did not review Task 1's table, shard and trigger code (out of scope).

VERDICT: NOT CONVERGED
