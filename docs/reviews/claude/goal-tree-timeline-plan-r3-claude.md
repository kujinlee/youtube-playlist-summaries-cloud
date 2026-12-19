Reviewed head: 7f92f1af4576278c4cb2a3adf89d17710747c47e
(r2 fold 48c7b102c + the round-3 decision-log row)

# Plan review r3 (Claude half) — backlog #969, `docs/superpowers/plans/2026-12-17-goal-tree-timeline.md`

Mandate: REFUTE. Findings first, ordered by severity. `fix_induced` means the r2 fold (48c7b102c) caused it.

## Findings

### R3-CL-M1 — Task 8 Step 4 hands the timeline `now`, not the aware build instant (fix_induced: YES)

- **Plan line:** 1640: `timeline_html(timeline(snap, landed, now, past, nxt), repo, past, nxt)`. Line 1639, in the same
  step, says "`timeline` is given the same instant", meaning `clock_at[0]`.
- **Failing input:** a page built at 2026-11-01 09:30Z, inside the repeated hour after fall-back. Or any build
  where the process zone is not America/Los_Angeles.
- **Evidence:** inside `agenda_html(snap, now=None, built=None)` (Task 3 WITH), `now` is `render_page`'s
  `built if judge is None else judge`. That is `main`'s SECOND stamp, a naive wall-clock string. The aware
  instant is `built`/`clk`. So the timeline's Today, its "as of this build" heading and `tl_hidden`'s offsets
  are computed from the stamp that r2 Codex H1 retired. This re-opens H1 for the timeline while S1's headings
  use `clk`. One page could then show two different "today"s.
- **Provenance:** in r1 (3be2e7630, line 1192–1195) both sentences said `now`, which was then "the ONE house
  stamp", so they agreed. The r2 fold rewrote the `main` sentence to `clock_at[0]` and left this one alone.
- **Fix:** write `timeline(snap, landed, clk, past, nxt)`. Add a prose case to Task 8: a build at `_fb969`
  (aware) puts Today on Sun 11-01 and offsets match `build_instant`.

### R3-CL-M2 — every stored stamp is still process-local, but the readers treat it as house time (fix_induced: YES)

- **Plan lines:** 98–104 (Decision 12: "its two existing stamps are cut from it as before … Every stored `at` is
  read as house wall time") and 890–895 (`read_clock` WITH: `return t.strftime(MINUTE_FMT), t.strftime(SECOND_FMT)`
  with `t = now(utc).astimezone()`, the PROCESS zone).
- **Failing input:** run the process with `TZ=UTC` (CI's zone; also any non-LA machine). The agenda is recorded
  at 2026-12-16 03:00Z and the page is built 30 h later.
- **Evidence (run, `scratchpad/plan-969/r3c/zone.py`, using the plan's own functions after all 26 edits):**

  | process TZ | stored `at` | `plan_age_warning` | `undated_heading` |
  |---|---|---|---|
  | America/Los_Angeles | `2026-12-15 19:00` | ⚠ … 1 d 6 h before … | Tue 12-15 … 2 days ago |
  | UTC | `2026-12-16 03:00` | **None** | Wed 12-16 … 1 day ago |
  | Asia/Tokyo | `2026-12-16 12:00` | **None** | Wed 12-16 … 1 day ago |

  A 30-hour-old plan carries no warning, which breaks row 969's 24 h FAILS IF. The undated group is also filed
  under the wrong house day. The `recorded` passed to `parse_agenda` (Task 1, `read_clock()[0]`) is the same
  shifted stamp, so year resolution near New Year moves too. Case 2.4c ("one zone whatever the process's")
  tests only the pure helper with a hand-made UTC instant. No case drives `main`'s stamps, so all 37 cases pass
  in every zone.
- **Provenance:** in r1 `main` wrote `house_stamp(now)` (3be2e7630 line 91, 610). The r2 fold restored the
  process-local cut ("as before") when it made the instant aware.
- **Fix:** cut both stamps with `house_stamp(t)` (`[:16]` for the minute). Add a case that runs `read_clock`
  with an injected aware UTC clock and asserts the stamp is the house wall time.

### R3-CL-M3 — T1e cannot go red; the r2 fold's T1h branch masks it (fix_induced: YES)

- **Plan lines:** 351–356 (the two `elif` branches) and 415 (T1e → dies on 1.7). Line 1717 records T1e as
  "seen red at plan time".
- **Failing input:** the T1e mutation, `elif recorded is not None and dated_when(when) is None:` → `elif False:`.
- **Evidence:** with T1e applied, the extracted suite is still **37 of 37**. An undated `later`, `today` or
  `tomorrow` falls through to the new `when_dates(when, recorded) is None` branch (T1h, added at r2). That
  branch refuses with the same `line 4` and `WHEN_FORM` (`MM-DD`) that 1.7 checks for. Its message is wrong
  for that input ("no such day in the year it resolves to"), but 1.7 does not read the message. So the T1e
  branch is unobservable, and the "seen red" record is false at this head.
- **Fix:** make 1.7 assert the T1e message, for example `"dates every group" in msg`. Alternatively, merge the
  two branches and keep the two messages distinct by test.

### R3-CL-L1 — T6f cannot go red: no case gives the window `git log` a non-zero exit (fix_induced: NO)

- **Plan lines:** 1387–1388 (`if rc != 0: return dict(out, why=…)`) and 1414 (T6f "dies on 6.5").
- **Evidence:** with T6f (`if rc != 0:` → `if False:`) the suite is still **37 of 37**. Case 6.5 fails the fetch,
  fails `log -1` (which returns early, before the window log), and feeds `--until` an rc of 0 with junk. No
  subcase answers `--until` with rc ≠ 0. The same shape was in the r1 text.
- **Fix:** add a subcase to 6.5: `_run969([*_ok969[:2], ("--until", (128, ""))])`, wanting
  `"git log origin/master exited 128"`.

## Checked and holding (no finding)

- **Extract and run:** I built my own harness (not the coordinator's): `scratchpad/plan-969/r3c/run.py`. It
  applies all 26 REPLACE/WITH pairs in order, and each old text is asserted to occur exactly once. It then
  executes the impl and case blocks, with the #509 fixtures lifted from the suite. Result: **37 of 37 in the
  default zone (America/Los_Angeles), under TZ=UTC and under TZ=Asia/Tokyo.** The fall-back instant
  (`_fb969`, 2026-11-01 09:30Z) is exercised by 2.4d and 6.4b in all three zones.
- **Mutations run against the extracted blocks (33):** T1a–d, T1g, T1h, T2a–i, T3a–e, T6a–d, T6h, T6i, T8a,
  T8b and T8k each turn red on the case(s) the plan names. T6e is red under TZ=UTC only, as the plan states.
  T1e and T6f survive (M3, L1). T1f, T6g and the T4/T5/T7 mutations need code from later tasks and were not
  run.
- **Cases that pass against unimplemented code:** none found. Every S1/S3 case went red under its mutation.
- **`--until` with the instant's microseconds:** git accepts `--until=2026-12-16T12:00:00.123456-08:00` and
  returns the same set as without the microseconds (checked against this repo's `origin/master`).
- **Row 969 vs the plan:** undated groups are shown under the recorded day, dates resolve to the nearest year,
  first-parent closes are read and the timeline goes in day order. I found no contradiction beyond M1 and M2,
  which break the plan's own one-zone rule (Decision 12) rather than the row's wording, except for the 24 h
  warning in M2.

## Thrashing note

All three Medium findings (M1–M3) were caused by the r2 fold. r2's ten findings were all caused by the r1 fold.
That is **two consecutive rounds whose findings came from the previous round's fix**, in the components
`undated-groups`/build-clock and `cases`. That meets the Phase 6 arming condition (`dev-process.md`), and
this is round 3 of the cap.

VERDICT: NOT CONVERGED
