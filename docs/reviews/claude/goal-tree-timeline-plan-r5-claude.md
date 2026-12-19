Reviewed head: c3d3c2b72d88d1a7bd5aa025628454354687211c
(the R4 fold: Phase 6 retreat to candidate D)

# Plan review r5 (Claude half, a RE-CHECK of the R4 fold) — backlog #969, `docs/superpowers/plans/2026-12-17-goal-tree-timeline.md`

REVIEW GAP: codex — alternation; r5 is the Claude re-check of the R4 fold, past the round cap (findings FILED unless a BLOCKER)

Mandate: check that the R4 fold applied the Phase 6 retreat (candidate D) as worded in
`docs/reviews/architecture-review-2026-12-17-goal-tree-timeline.md` → *Stop condition* item 3. That item is the acceptance test.
This is not a fresh bug hunt. Round cap (`docs/review-method.md` §0 Q4c): every non-BLOCKER finding is marked FILE.

VERDICT: CONVERGED (see the last line)

## 1. Candidate D applied exactly — yes

- `grep -nE "Clock|HOUSE_TZ|astimezone|zoneinfo|ZoneInfo|tz=|utcoffset|%z|tzinfo|aware"` over the plan finds no
  zone-aware time in any code block of Tasks 2, 3, 6, 7 or 8. The hits are:
  - prose saying the `Clock` is retired (lines 17–18, 487–488, 587, 712, 955, 1580);
  - the bad INPUTS of cases 2.7 (`tzinfo=_U`, line 548) and 6.7 (line 1402), which must RAISE `TypeError`. That is the
    stop condition's item 4 check, not a use of zones.
- The four clauses of item 3, each found in the plan:
  - **Stamps stay naive.** `read_stamp` uses `strptime` and attaches no zone (lines 600–609). `read_clock`'s WITH writes
    `t.strftime(SECOND_FMT)` and never converts (lines 979–986).
  - **Git dates use `--date=format-local`.** `GIT_DATE = f"--date=format-local:{SECOND_FMT}"` (line 1427), on every
    `git log` (`read_landed`, lines 1538 and 1543).
  - **A day is the first ten characters.** `stamp_day` is `str(stamp)[:10]` (line 615).
  - **An age is a naive subtraction.** `age = read_stamp(b) - t` (line 686).
- Item 4's FAILS-IF list is clean:
  - no `HOUSE_TZ` and no module-level `zoneinfo`;
  - `_build` refuses anything but a `str` or `None` (lines 620–628);
  - no `x if clock is None else clock`;
  - a landed record carries only `at` (case 6.1 asserts its key set);
  - no mutation's table entry needs a zone (each Task 2/6 step says so; checked below under four zones).
- Task 8 Step 4 hands `timeline` the same `build_at` (`timeline_html(timeline(snap, landed, build_at, past, nxt), …)`),
  so R3-CL-M1's two-"today" seam is closed too.

## 2. The two bounds — written, emitted, and true

- **In the plan.** They are written in *Bounds* (lines 124–135) and in Decided-now item 5.
- **In the code.**
  - `AGE_BOUND` and `CUT_BOUND` are constants (lines 595–597).
  - `AGE_BOUND` ends every age warning (line 691). Cases 2.4 and 2.4b assert it, and mutation N4 kills it.
  - Task 8 rule 8 and case 8.15 make both bounds the notes' last two lines (mutation T8l). ⚠ 8.15 and T8l are PROSE
    cases, so the page emission is not seen red at plan time. That is already filed: backlog #989's "25 after the R4
    fold adds T8l".
- **(a) is true. Constructed example:** plan written 2026-10-31 12:00, built 2026-11-01 11:30 under America/Los_Angeles.
  - The wall-clock age is 23.5 h, and `plan_age_warning` returns `None`.
  - The real elapsed time, measured via UTC, is `1 day, 0:30:00`: over 24 h, yet no warning.
  - The spring case is the mirror image: 03-07 12:00 → 03-08 12:15 is 23:15 elapsed, and it DOES warn.
- **(b) is true, constructed with REAL git** (a scratch repo, `TZ=America/Los_Angeles`). Four commits:
  - `a` at 00:30 PDT;
  - `b` at the FIRST 01:45 (PDT, 08:45Z);
  - `c` at the SECOND 01:15 (PST, 09:15Z);
  - `d` at the second 01:40 (09:40Z).

  `git log --date=format-local:… --until='2026-11-01 01:30:00'` returned a, b and c: git read 01:30 as the PST
  instant. `read_landed` with build `2026-11-01 01:30:00` (the second 01:30, 09:30Z) then kept only `c`. **`b`, merged
  45 minutes BEFORE the build, is dropped by the string cut.** That is a merge inside the repeated hour on the wrong
  side of the cut, exactly as CUT_BOUND says. Outside that hour, git's reading and the string compare agree.

## 3. Defects the fold introduced — none blocking

**What I ran.** I extracted every block of the plan (fold4's `run.py`, copied to scratch `plan-969/recheck5/`). The run
applied 27 REPLACE/WITH edits and the 40 cases gave:

| `TZ` | cases passed |
|---|---|
| unset | 40 of 40 |
| `UTC` | 40 of 40 |
| `Asia/Tokyo` | 40 of 40 |
| `America/Los_Angeles` | 40 of 40 |

**Mutations.** The fold's `muts.py` ran every reachable mutation except T3f under `TZ=America/Los_Angeles`, a zone the
fold did not use for mutations. **35 of 35 died** on the case their row names. T3f needs the whole suite and was not
re-run. Its fold-time result stands.

**Formats.** The stamp format matches between writer and reader:
- git's `%cd` under `GIT_DATE` printed `2026-11-01 01:40:00` (19 characters). The real-git probe confirms that
  `git_stamp`'s strict `strptime(…, SECOND_FMT)` reads it.
- The cut is normalised to `SECOND_FMT` (`cut = read_stamp(b).strftime(SECOND_FMT)`, line 1532), so a minute build stamp
  still compares 19 characters against 19. Mutation T6j guards it.
- Zero-padded `YYYY-MM-DD HH:MM:SS` strings sort as times.

**Findings:**

- **R5-CL-L1 (FILE, Low; fix_induced: yes) — `_build` lets an offset-bearing str through and drops the offset.**
  `read_stamp` reads only the first 19 (or 16) characters, so `_build("2026-12-17 09:30:00+09:00")` returns it, and
  `read_stamp` gives naive 09:30 (probed). The docstring says "an unreadable `str` RAISES ValueError". The same holds
  for the injected-`now` path in `read_clock`'s WITH (line 980), so trailing text after a minute is also accepted. No
  writer produces such a string today, so this is a gap in the boundary check, not a zone seam. Fix: `_build` requires
  `read_stamp(s) is not None and len(s) in (16, 19)`, plus one case.
- **R5-CL-L2 (FILE, Low; fix_induced: yes) — the documents disagree about which cases set `TZ`.**
  - The R4 coordinator doc says "every case is zone-free except 2.11, 2.12 and 7.9". Plan line 491 says "except 2.12",
    and case 2.11 (lines 559–562) sets no `TZ`.
  - The Self-review (r2 entry) still cites case "2.4d", which no longer exists.

  Both are prose only. The plan's own text is the correct one.
- **R5-CL-L3 (FILE, Low) — case 2.12 is a canary that no mutation kills.** Its children under two zones must agree with
  the parent. Under D every input is a naive string, so it goes red only if a future edit reads the machine's zone, for
  example `datetime.now()` inside a heading function. That is its purpose. But no row of the mutation table makes the
  code zone-dependent, so it has never been seen red. Fix: one mutation, for example `day_start` returning
  `_dt.date.today()`-relative, killed on 2.12.

## 4. Backlog #989 — honest

It records both items the R4 fold filed rather than fixed:
- R4-CX-Medium1: case 3.9 masks the missing-agenda-file case.
- R4-CX-Low1: mutations whose case is prose only, counted 24 before and 25 after T8l. The plan's "other 25 (T1f and
  Tasks 4, 5, 7, 8)" agrees.

Each has a FAILS-IF. The time-precision limits D accepts — bounds (a) and (b), and the "reader who travels" — are not
in #989. The retreat clause puts them in the plan and on the page, not in the backlog, and the plan records all three
(Bounds; Decided now 1). Nothing D leaves unfixed is missing from the plan or the backlog.

## Verdict

No BLOCKER. The retreat was applied as item 3 words it. Both bounds are written, emitted and demonstrably true. The
three Low findings are to be FILED (round cap).

VERDICT: CONVERGED
