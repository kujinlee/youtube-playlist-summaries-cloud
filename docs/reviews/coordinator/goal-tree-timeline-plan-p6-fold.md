# Phase 6 fold — `goal-tree-timeline-plan` (backlog #969) — coordinator — the Clock redesign applied; r3's four findings folded

Not a review round. This file records the fold that applies the Recommendation of
[`architecture-review-2026-12-17-goal-tree-timeline.md`](../architecture-review-2026-12-17-goal-tree-timeline.md).
That review was convened by round 3 ([`goal-tree-timeline-plan-r3-coordinator.md`](goal-tree-timeline-plan-r3-coordinator.md)),
which called THRASHING in `clock-zone`. Its name carries no `-r<N>-`, so `check-review-rounds.py`, `check-review-decision.py`
and `check-stalled-work.py` do not read it as a round. The precedent is `titles-s1-phase6-fold-coordinator.md`.

The plan is `docs/superpowers/plans/2026-12-17-goal-tree-timeline.md`. Row 969 of `docs/backlog.md` is the spec. The row's
goal is unchanged.

## The redesign, as applied

- **One `Clock(at, tz)` alone writes and reads stamps.** It is immutable, with `at` held as aware UTC. It provides
  `wall`, `stamp` (the ONE writer), `read` (the ONE reader), `day`, `midnight(back)` (through the zone's own rules)
  and `age` (elapsed, UTC minus UTC).
- **Every clock-taking function opens with `_clock(clock)`,** which raises `TypeError` on a `str`, a datetime or
  anything else.
- **`HOUSE_TZ` and its helpers are deleted.** There is no module-level `zoneinfo` import; the zone is only ever
  injected (`main(..., zone=None)`).
- **Every case injects its zone.** The fixtures are `_PST`, a fixed −8 offset, and `America/Los_Angeles`, imported
  inside the cases that need DST.
- **A landed record carries only `instant`.** Its day and minute are rendered through the clock (Task 7).

## Changes per task

| Task | Change |
|---|---|
| Header | Status notes this fold. Architecture describes the Clock. The measured-table row about the agenda clock is renamed, and the RUN row is re-measured. Decision 5: `clock=None` and the `TypeError`. Decision 6: `clock.midnight(X)`. Decision 12 is replaced by the Clock decision. New **Bounds (Phase 6, written down)** (4 items) and **Decided now** (8 items). Constraints: 60 mutations, pin 892, S1 +26, plus "every case injects its zone". Review focus 7 is rewritten. |
| 1 | Case 1.7 also asserts the refusal message `"dates every group"`, so T1e and T1h are told apart (R3-CL-M3). |
| 2 | Rewritten around `Clock`, `_clock`, `read_stamp` and `stamp_day`. Cases 2.7–2.12 are new: C1 refusal, an aware-only clock, writer and reader in one zone, the fall-back instant, midnight across DST, and the process-zone rule string. Mutations K1–K6 are added; T2f becomes K6; T2h and T2i are retired. |
| 3 | `main` builds one Clock (`build_clock[0]`, set by `read_clock`). `write_page`, `page_fragment`, `render_page`, `agenda_html` and `render_text` take and pass `clock`. New case 3.9 (C7) and mutation T3f. Step 4's re-read list is re-measured (below). |
| 5 | `step_nodes(snap, ag, clock=None)`. |
| 6 | `git_instant(iso)` replaces `_house_minute`. A record's keys are exactly `instant, keys, pr, sha, subject` (6.1, 6.6). `read_landed(root, run, clock, …)` opens with `_clock`; a `None` clock gives "no build clock: the window has no end". The window is `--since=midnight(days)` / `--until=at`, and the filters use `<= c.at`. 6.4b runs at the fall-back instant. 6.5 gains the `--until` rc-128 subcase (R3-CL-L1). New case 6.7 (C1). T6e is retired, and T6g is re-anchored. |
| 7 | `past_items(snap, landed, clock)`, with a note on where an item's time comes from. New rule 7.9: PST versus UTC rendering, and a `str` clock raises. New mutation T7f. |
| 8 | `timeline(snap, landed, clock, …)` opens with `_clock`; today is `clock.day()`. Rule 9 reads "as of this build, 12-17 09:30 PST". New case 8.14 (C1). Step 4 wires `build_clock[0]`. |
| 9 | Step 1's `--since` wording follows Task 6. |

## r3 dispositions

| Finding | Disposition | Evidence |
|---|---|---|
| **R3-CL-M1** (Task 8 passed `now`, a stamp, where the aware instant belonged) | **Impossible by construction** | `def _clock(clock):` / `if clock is not None and not isinstance(clock, Clock):` / `raise TypeError(...)`. `timeline` and `read_landed` open with `c = _clock(clock)`. Cases 6.7 and 8.14 hand a stamp, a naive datetime and a bare aware datetime, and each raises. K1 (removing the check) goes red on 2.7 and 6.7. |
| **R3-CL-M2** (an aware build instant against stamps stored process-local: a 30 h old plan shows no warning under `TZ=UTC`) | **Impossible by construction** | `read_clock` builds `c = Clock(...)` and returns `c.stamp(MINUTE_FMT), c.stamp(SECOND_FMT)`. Every stored stamp is written by `Clock.stamp` (`return self.wall(instant).strftime(fmt)`) and read by `Clock.read` (`return read_stamp(stamp, self.tz)`), so both sides use one zone. `age` is `self.at - t`, UTC minus UTC. K3 (the writer stamps in another zone) goes red on 2.9 and five more. |
| **R3-CL-M3** (the T1h branch masked T1e) | **Folded** | Case 1.7 asserts the message, so the two refusals are told apart. T1e goes red on 1.7 and T1h on 1.7b. |
| **R3-CL-L1** (no case for a failing `git log`) | **Folded** | 6.5 adds `("--until", (128, ""))` → `"git log origin/master exited 128"`. T6f goes red on 6.5. |

## Extracted and RUN

The harness is in the scratchpad, outside the repo:
- it applies all 28 `# REPLACE`/`# WITH` pairs to a copy of the worktree's `scripts/goal-tree.py`;
- it inserts the `# RUN: impl` blocks;
- it runs every `# RUN: cases` block.

| Zone | Extracted cases | Whole `--self-test` of the copy |
|---|---|---|
| default (`America/Los_Angeles`) | 42 of 42 | 847 of 853 |
| `TZ=UTC` | 42 of 42 | 847 of 853 |
| `TZ=Asia/Tokyo` | 42 of 42 | 847 of 853 |

- **853** is 852 plus C7's 3.9.
- **The 6 red cases** are exactly Task 3 Step 4's re-read list, all of them the title change.
- **Without Task 1's dated fixture, 4 more cases are red:** the `main` end-to-end cases, which record the undated
  `AG`. That is Decision 4's refusal working as specified. The plan says to fix the FIXTURE; the run with the fixture
  edit applied is the one counted above.
- **One case is green that was red in the r2 fold:** "a missing agenda file is CANNOT RUN". The reason is a side
  effect: 3.9 records an agenda in the shared directory first. Step 4 says so.

**The fall-back instant: 2026-11-01 01:30 America/Los_Angeles, at both folds.** The probe built a
`Clock(<that instant, fold=f>, America/Los_Angeles)` under each of the three process zones. The output was identical
in all three, which shows the injected zone, not the process's, governs.

| fold | `at` (UTC) | `stamp()` | `read(stamp)` | `midnight(0)` | `age("2026-10-31 02:00")` | 24 h warning |
|---|---|---|---|---|---|---|
| 0 (PDT) | 08:30 | `2026-11-01 01:30` | 08:30 | 07:00 | 23:30 | none |
| 1 (PST) | 09:30 | `2026-11-01 01:30` | **08:30** | 07:00 | 24:30 | shown, labelled `PST` |

- **Ages and the warning are elapsed time,** measured from the aware instant: the warning appears only past 24 h.
- **A stamp written at fold 1 reads back one hour early.** That is exactly the plan's Bound 1, and it was written
  down rather than fixed.

## Mutations, on the copy

Run per zone, each with the dated fixture applied. A mutation counts as killed only if it goes red on the case it names.

| Zone | Killed by the named case |
|---|---|
| default | 36 of 36 |
| `TZ=UTC` | 36 of 36 |
| `TZ=Asia/Tokyo` | 36 of 36 |

The 36 are T1a–e, g, h; T2a–e, g; K1–K6; T3a–f; T6a–d, f–i; T8a, b, k.

## Not applied, and why

- **24 mutations have no fenced case to run against:** T1f (case 1.8), T4×3, T5×6, T7×6 and T8c–j (8). Tasks 4, 5
  and 7, case 1.8, and Task 8's cases past 8.1c are written as prose rules for the builder to turn into cases. Those
  mutations are verified when the builder's cases exist, per slice.
- **Nothing else from the Recommendation was left out.** The plan's goal and the row are unchanged.
