# Round 4 — `goal-tree-timeline-plan` (backlog #969) — coordinator — NOT CONVERGED (Codex half); the Phase 6 retreat → candidate D

```yaml
round: 4
fixes_nontrivial: true
subject: goal-tree-timeline-plan
halves:
  codex: ran
  claude: gap
findings:
  - {id: R4-CX-High1, severity: High, aim: deliverable, fix_induced: true, component: clock-zone, disposition: fixed}
  - {id: R4-CX-High2, severity: High, aim: deliverable, fix_induced: true, component: clock-zone, disposition: fixed}
  - {id: R4-CX-Medium1, severity: Medium, aim: deliverable, fix_induced: true, component: cases, disposition: filed}
  - {id: R4-CX-Low1, severity: Low, aim: deliverable, fix_induced: false, component: cases, disposition: filed}
```

REVIEW GAP: claude — alternation

Round 4 is the Codex half (rounds 2+ alternate, owner 2026-10-28). It read the Phase 6 fold `352669111` plus the
round-4 decision-log row `cec88f1cf`; the review is `docs/reviews/codex/goal-tree-timeline-plan-r4-codex.md`
(2 High, 1 Medium, 1 Low, NOT CONVERGED). This is the 4th bug hunt, so the round cap applies
(`docs/review-method.md` §0 Q4c): findings are FILED unless a BLOCKER. The two Highs are not filed but removed,
because the architecture review's own pre-agreed retreat replaces the component they live in.

## The retreat ruling

`docs/reviews/architecture-review-2026-12-17-goal-tree-timeline.md` → *Stop condition*, item 3, verbatim:

> **Pre-agreed retreat.** If that round carries a `clock-zone` finding caused by this redesign — a seam where two
> zones or two kinds of time value can still meet, a `Clock` method that must guess, or a case whose result
> depends on the machine's zone — the route is not retried. The plan falls back to **candidate D**: no aware
> datetime in the agenda or the timeline at all. Stamps stay the script's naive strings; git dates are read with
> `--date=format-local`; a day is a stamp's first ten characters; an age is a naive subtraction. Two bounds are
> then WRITTEN on the page's notes and in the plan: an age is up to one hour off across a daylight-saving change,
> and a merge inside the repeated hour can sit on the wrong side of one build's cut. Row 969 names neither zone
> nor that precision, so D does not move the goal: notify and continue, no ask.

Round 4 carries two such findings. R4-CX-High1 is "a `Clock` method that must guess" (`read_stamp`/`Clock.age`
choosing between the two instants of a repeated-hour stamp). R4-CX-High2 is "a seam where two zones … can still
meet" (`main.read_clock` calls `astimezone()` in the process zone and then builds a `Clock` in another). **Ruling:
the trigger fired. The `Clock` route is not retried, and the plan is folded to candidate D.** D does not move the
goal, so there is no ask.

## Q5 — thrashing

Each finding answered (`docs/review-method.md` Q5):
- **High1: caused by the previous fold (Phase 6): yes.** The `Clock` that guesses was introduced by that fold.
- **High2: caused by the previous fold: yes.** The fold's `read_clock` introduced the `astimezone()` → `Clock(…, zone)` seam.
- **Medium1: caused by the previous fold: yes.** C7's case 3.9 is new in that fold.
- **Low1: no.** The prose-only cases predate it.

This makes r2, r3 and r4 three consecutive rounds with fix-induced findings in the clock-zone component. That
thrashing is what the Phase 6 stop condition was pre-committed against. The answer is the retreat above, not a
fifth patch to the component.

## The bet

The decision-log row written before round 4 named this failure observation: "an r4 clock-zone finding caused by
the redesign". **The bet LOST.** Two such findings arrived, and they named exactly the shapes item 3 lists.

## What changed (the R4 fold, candidate D)

- **No aware datetime anywhere** in the agenda or timeline. `build_at` is the build's naive `SECOND_FMT` string (or
  `None`). `_build` refuses anything else: `TypeError` for a non-str, `ValueError` for an unreadable str.
  `read_stamp` returns a naive datetime, a day is `stamp[:10]`, `day_start` returns the string `"YYYY-MM-DD 00:00:00"`,
  and an age is a naive subtraction. The `Clock`, `HOUSE_TZ` and every zone injection are deleted.
  `main.read_clock` takes one naive reading (or an injected naive stamp) and never calls `astimezone`, so High2 has
  no seam left. High1 is now a written bound instead of a guess.
- **Task 6:** `git log` runs with `GIT_DATE = --date=format-local:<SECOND_FMT>`. A landed record carries only `at`
  (19 characters). `git_stamp` replaces `git_instant`. The window is `--since=<day_start>` / `--until=<cut>`, and
  rows are kept by `r["at"] <= cut`. New mutations: T6j and T6k. T6e is retired.
- **The two bounds, in the plan and on the page:**
  - `AGE_BOUND` ends every age warning (Task 2, case 2.4b, mutation N4).
  - `AGE_BOUND` and `CUT_BOUND` are the timeline notes' last lines (Task 8 rule 8, case 8.15, mutation T8l).
  - The plan's *Bounds* section states (a) and (b).
- **Cases:** every case is zone-free except 2.11, 2.12 and 7.9, which set `TZ` themselves in a subprocess.
  Case 3.9 is kept and is now zone-free, using an injected naive reading.
- **Mutations:** T2f, T2h, T2i and K1–K6 are retired, and N1–N4 are added. That makes 61 in all, with a pin of
  832 + 61 = 893.
- **Filed, not fixed (round cap): backlog #989.** It covers R4-CX-Medium1 and R4-CX-Low1. Task 3 points at it.

## Exit check (run in the fold, scratch directory `plan-969/fold4/`)

- **Extracted blocks:** 27 `# REPLACE`/`# WITH` edits applied, 40 of 40 cases passed, under the default zone, `TZ=UTC` and `TZ=Asia/Tokyo`.
- **Whole `--self-test` of the dumped module:** 847 of 853 in each of the three zones. The 6 red cases are Task 3
  Step 4's re-read list (the title change).
- **The repeated hour:** a build at 2026-11-01 01:30 local was probed with fold=0 and fold=1, under the default
  zone, `TZ=UTC`, `TZ=Asia/Tokyo` and `TZ=America/Los_Angeles`. All four zones gave the same output: one
  `build_at`, one day, one heading and one warning. The naive strftime is the same for both folds.
- **Mutations:** all 36 the extracted blocks can reach (T1 except T1f, T2 with N1–N4, T3, T6, T8a, T8b, T8k) died by the case their table row names. That is 36 of 36 in the default zone, 36 of 36 under `TZ=UTC` and 36 of 36 under `TZ=Asia/Tokyo`. T3f was run through the whole suite. The other 25 of the 61 have prose cases only (backlog #989).
