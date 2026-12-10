# Marketplace milestone — spend log

One row per slice, appended by the coordinator at the end of it. Weekly usage % comes from the pace line, before and
after the slice.

| Slice | Date | Agent runs | Review rounds | Weekly usage % before | after |
|---|---|---|---|---|---|
| Task 2 (`scripts/mkt_isolate.py`) | 2026-11-15 | 1 build agent | 0 so far | not available to the building agent | not available to the building agent |
| Task 3 (`scripts/mkt_stage.py`) | 2026-11-15 | not recorded — row added late by the r1 fold (Claude m3) | 0 so far | not available to the building agent | not available to the building agent |
| Task 4 (packaging spike, GO) | 2026-11-15 | 1 build agent; headless runs: 2 stranger worlds × (`claude plugin marketplace add` + `claude plugin install`), no model call, stranger token unused | 0 so far | not available to the building agent | not available to the building agent |
| PR #594 round-1 fold (Tasks 2–4) | 2026-11-15 | 1 fold agent; no headless `claude` model call, stranger token unused | round 1 folded | not available to the fold agent | not available to the fold agent |
| Task 14 (tier-A install experiment) | 2026-11-19 | 1 build agent; headless `claude -p` model calls on the stranger account: 6 skill runs (5 counted in world 2 + 1 discarded in world 1), 0.81 USD as reported by `--output-format json` | 0 so far | not available to the building agent | not available to the building agent |
| Task 15 (tier-B install experiment, oh-my-claudecode) | 2026-11-19 | same build agent; 5 headless `claude -p` skill runs on the stranger account, 1.10 USD as reported by `--output-format json`; one full public clone (read-only, remote removed) | 0 so far | not available to the building agent | not available to the building agent |

## Wave 1 (explain plugin)

⚠ **RECONSTRUCTED AFTER THE FACT, NOT TIMED LIVE.** No run log was kept while Tasks 1–12 ran, so each line's Start
and End are the first and last timestamped records of the run's own transcript, read back on 2026-12-01 and shown in
local time to the minute: a subagent's `subagents/agent-*.jsonl` in the coordinating session's Claude Code project
folder, or a Codex review's `~/.codex/sessions/.../rollout-*.jsonl`. These files live on the machine that ran the
work, not in this repository; the Source column names each one. Minutes are End − Start of those truncated clock
times; a run under a minute shows the seconds in brackets, has Minutes `<1`, and is summed as 0. Two bounds: a
run's transcript can include idle time it spent waiting, and **the coordinator's own time between runs is not
recorded**, except the two coordinator lines after the slice S7 build (Task 11 work committed by the coordinator,
timed from its own transcript and the commit times). **Plan Task 7's FAILS IF clause "a time is not a clock time
taken from `date`" is therefore NOT MET for wave 1**: these times come from the same system clock, but read back
after the fact rather than taken live, and so Task 12's clause that the steering page grade wave 1's cost `measured` is NOT MET too (it is graded `reconstructed`); backlog #788 makes wave 2 log them live. A Codex line is paired with its round by order of start time in the
task's worktree, an inference; the filed review in `docs/reviews/codex/` names the round.

| Run | Task | Kind (build / fold / review) | Start | End | Minutes | Source |
|---|---|---|---|---|---|---|
| Task 2 build | 2 | build | 11-30 04:26 | 11-30 05:47 | 81 | subagent transcript `agent-aw1-task2-build-bd` |
| Task 2 behaviours review, Codex | 2 | review | 11-30 04:31 (:09) | 11-30 04:31 (:42) | <1 (33 s; summed as 0) | Codex session `rollout-2026-11-30T04-31-09-01a22c70` |
| Task 2 r1 review, Claude | 2 | review | 11-30 05:48 | 11-30 06:03 | 15 | subagent transcript `agent-aw1t2-r1-claude-33` |
| Task 2 r1 review, Codex | 2 | review | 11-30 05:48 | 11-30 05:51 | 3 | Codex session `rollout-2026-11-30T05-48-18-01a22cb6` |
| Task 2 r1 fold | 2 | fold | 11-30 06:04 | 11-30 06:39 | 35 | subagent transcript `agent-aw1t2-r1-fold-0856` |
| Task 2 r2 review, Claude | 2 | review | 11-30 06:40 | 11-30 06:53 | 13 | subagent transcript `agent-aw1t2-r2-claude-27` |
| Task 2 r2 fold | 2 | fold | 11-30 06:54 | 11-30 07:05 | 11 | subagent transcript `agent-aw1t2-r2-fold-de9f` |
| Task 2 r3 review, Codex | 2 | review | 11-30 07:12 | 11-30 07:16 | 4 | Codex session `rollout-2026-11-30T07-12-17-01a22d03` |
| Task 3 behaviours review, Codex | 3 | review | 11-30 08:51 (:17) | 11-30 08:51 (:55) | <1 (38 s; summed as 0) | Codex session `rollout-2026-11-30T08-51-17-01a22d5e` |
| Task 3 build | 3 | build | 11-30 08:52 | 11-30 09:55 | 63 | subagent transcript `agent-aw1t3-build-b824f5` |
| Task 3 r1 review, Codex | 3 | review | 11-30 10:07 | 11-30 10:09 | 2 | Codex session `rollout-2026-11-30T10-07-15-01a22da3` |
| Task 3 r1 review, Claude | 3 | review | 11-30 10:07 | 11-30 10:21 | 14 | subagent transcript `agent-aw1t3-r1-claude-c5` |
| Task 3 r1 fold | 3 | fold | 11-30 10:22 | 11-30 11:06 | 44 | subagent transcript `agent-aw1t3-r1-fold-1a3a` |
| Task 3 r2 review, Codex | 3 | review | 11-30 10:56 | 11-30 10:59 | 3 | Codex session `rollout-2026-11-30T10-56-51-01a22dd1` |
| Task 3 r2 fold | 3 | fold | 11-30 11:00 | 11-30 11:35 | 35 | subagent transcript `agent-aw1t3-r2-fold-e2d8` |
| Task 3 r3 review, Claude | 3 | review | 11-30 11:40 | 11-30 11:54 | 14 | subagent transcript `agent-aw1t3-r3-claude-ad` |
| Task 4 build | 4 | build | 11-30 19:25 | 11-30 20:07 | 42 | subagent transcript `agent-a47a4a1386088d2f8` |
| Task 4 r1 review, Claude | 4 | review | 11-30 20:08 | 11-30 20:28 | 20 | subagent transcript `agent-a276e6dc2a4a1ce44` |
| Task 4 r1 review, Codex | 4 | review | 11-30 20:08 | 11-30 20:12 | 4 | Codex session `rollout-2026-11-30T20-08-30-01a22fca` |
| Task 4 r1 fold | 4 | fold | 11-30 20:28 | 11-30 20:47 | 19 | subagent transcript `agent-a4df466b2d78d77c3` |
| Task 4 r2 review, Codex | 4 | review | 11-30 20:52 | 11-30 20:55 | 3 | Codex session `rollout-2026-11-30T20-52-50-01a22ff2` |
| Task 5 build | 5 | build | 11-30 21:38 | 11-30 22:23 | 45 | subagent transcript `agent-aexplain-w1-task5-` |
| Task 5 r1 review, Claude | 5 | review | 12-01 06:47 | 12-01 07:11 | 24 | subagent transcript `agent-areview-w1t5-r1-cl` |
| Task 5 r1 review, Codex | 5 | review | 12-01 06:47 | 12-01 06:53 | 6 | Codex session `rollout-2026-12-01T06-47-11-01a23212` |
| Task 5 r1 fold | 5 | fold | 12-01 07:11 | 12-01 07:19 | 8 | subagent transcript `agent-afold-w1t5-r1-386f` |
| Task 5 r2 review, Codex | 5 | review | 12-01 07:24 | 12-01 07:25 | 1 | Codex session `rollout-2026-12-01T07-24-22-01a23234` |
| Task 5 r2 fold | 5 | fold | 12-01 07:26 | 12-01 07:35 | 9 | subagent transcript `agent-afold-w1t5-r2-e180` |
| Task 5 r3 review, Claude | 5 | review | 12-01 07:35 | 12-01 07:40 | 5 | subagent transcript `agent-areview-w1t5-r3-cl` |
| Task 5 Phase 6 review | 5 | review | 12-01 07:40 | 12-01 08:09 | 29 | subagent transcript `agent-ap6-w1t5-control-b` |
| Task 5 r3 fold (Phase 6 redesign) | 5 | fold | 12-01 08:10 | 12-01 08:34 | 24 | subagent transcript `agent-afold-w1t5-r3-7f32` |
| Task 5 r4 review, Codex | 5 | review | 12-01 08:35 | 12-01 08:38 | 3 | Codex session `rollout-2026-12-01T08-35-04-01a23275` |
| Task 1 behaviours review, Codex | 1 | review | 11-29 23:33 | 11-29 23:34 | 1 | Codex session `rollout-2026-11-29T23-33-36-01a22b5f` |
| Task 1 build (with the plan-review fold) | 1 | build | 11-29 23:34 | 11-30 00:46 | 72 | subagent transcript `agent-aw1-task1-2f5a8b1c` |
| Task 1 r1 review, Claude | 1 | review | 11-30 00:47 | 11-30 01:06 | 19 | subagent transcript `agent-aw1-task1-r1-claude` |
| Task 1 r1 review, Codex | 1 | review | 11-30 00:47 | 11-30 00:51 | 4 | Codex session `rollout-2026-11-30T00-47-05-01a22ba2` |
| Task 1 r1 fold | 1 | fold | 11-30 01:07 | 11-30 01:34 | 27 | subagent transcript `agent-aw1-task1-r1-fold-46` |
| Task 1 r2 review, Codex | 1 | review | 11-30 01:34 | 11-30 01:36 | 2 | Codex session `rollout-2026-11-30T01-34-52-01a22bce` |
| Task 1 r2 fold | 1 | fold | 11-30 01:36 | 11-30 01:54 | 18 | subagent transcript `agent-aw1-task1-r2-fold-40` |
| Task 1 r3 review, Claude | 1 | review | 11-30 01:55 | 11-30 02:04 | 9 | subagent transcript `agent-aw1-task1-r3-claude` |
| Task 1 r3 fold | 1 | fold | 11-30 02:04 | 11-30 02:25 | 21 | subagent transcript `agent-aw1-task1-r3-fold-b7` |
| Task 1 r4 review, Codex | 1 | review | 11-30 02:26 | 11-30 02:29 | 3 | Codex session `rollout-2026-11-30T02-26-14-01a22bfd` |
| Task 1 r4 review, Claude (fallback) | 1 | review | 11-30 02:34 | 11-30 02:52 | 18 | subagent transcript `agent-aw1-task1-r4-claude` |
| Task 1 Phase 6 review | 1 | review | 11-30 02:57 | 11-30 03:07 | 10 | subagent transcript `agent-aw1-task1-phase6-ed` |
| Slice S5 build (Tasks 6–7) | 6–7 | build | 12-01 06:48 | 12-01 07:54 | 66 | subagent transcript `agent-abuild-w1-s5-263496` |
| Task 6 r1 review, Codex | 6 | review | 12-01 07:55 | 12-01 08:02 | 7 | Codex session `rollout-2026-12-01T07-55-30-01a23251` |
| Task 6 r1 review, Claude | 6 | review | 12-01 07:55 | 12-01 08:21 | 26 | subagent transcript `agent-areview-w1t6-r1-cla` |
| Task 6 r1 fold | 6 | fold | 12-01 08:22 | 12-01 08:53 | 31 | subagent transcript `agent-afold-w1t6-r1-63ee17` |
| Task 6 r2 review, Codex | 6 | review | 12-01 08:53 | 12-01 08:59 | 6 | Codex session `rollout-2026-12-01T08-53-02-01a23286` |
| Task 6 master merge | 6 | fold | 12-01 12:44 | 12-01 12:58 | 14 | subagent transcript `agent-amerge-s5-master-28f` |
| Task 6 r3 review, Claude (merge resolution) | 6 | review | 12-01 13:56 | 12-01 15:19 | 83 | subagent transcript `agent-areview-673-r3-c15b4` |
| Task 6 r4 review, Claude (ledger merge) | 6 | review | 12-01 15:48 | 12-01 15:49 | 1 | subagent transcript `agent-areview-673-r4-62151` |
| Slice S6 build (Tasks 8–10) | 8–10 | build | 12-01 06:48 | 12-01 09:48 | 180 | subagent transcript `agent-abuild-w1-s6-cde40d` |
| S6 r1 review, Codex | 8–10 | review | 12-01 09:48 | 12-01 09:53 | 5 | Codex session `rollout-2026-12-01T09-48-56-01a232b9` |
| S6 r1 review, Claude | 8–10 | review | 12-01 09:48 | 12-01 10:09 | 21 | subagent transcript `agent-areview-s6-r1-f6c522` |
| S6 r1 fold | 8–10 | fold | 12-01 10:10 | 12-01 11:24 | 74 | subagent transcript `agent-afold-s6-r1-116597c5` |
| S6 r2 review, Codex | 8–10 | review | 12-01 12:19 | 12-01 12:26 | 7 | Codex session `rollout-2026-12-01T12-19-34-01a23343` |
| S6 r2 fold | 8–10 | fold | 12-01 12:27 | 12-01 12:43 | 16 | subagent transcript `agent-afold-s6-r2-9ff2654b` |
| S6 r3 review, Claude (first start, stopped) | 8–10 | review | 12-01 13:19 (:28) | 12-01 13:19 (:32) | <1 (4 s; summed as 0) | subagent transcript `agent-areview-s6-r3-dbedac` |
| S6 r3 review, Claude | 8–10 | review | 12-01 13:19 | 12-01 13:27 | 8 | subagent transcript `agent-areview-s6-r3b-03293` |
| S6 r3 close | 8–10 | fold | 12-01 13:27 | 12-01 13:32 | 5 | subagent transcript `agent-aclose-s6-r3-6367bc9` |
| S6 Phase 6 review | 8–10 | review | 12-01 13:32 | 12-01 13:39 | 7 | subagent transcript `agent-aphase6-s6-89c8f5dc` |
| S6 master merge | 8–10 | fold | 12-01 17:01 | 12-01 17:22 | 21 | subagent transcript `agent-a44110c1188c24454` |
| S6 r4 review, Claude (merge resolution) | 8–10 | review | 12-01 17:22 | 12-01 17:38 | 16 | subagent transcript `agent-a2f184728ea8a8837` |
| S6 r5 review, Codex | 8–10 | review | 12-01 18:59 | 12-01 19:01 | 2 | Codex session `rollout-2026-12-01T18-59-56-01a234b1` |
| Slice S7 build (Tasks 7, 11, 12; the acceptance run passed at 22:08, `wave-1-acceptance.md`) | 7–12 | build | 12-01 21:19 | 12-01 22:18 | 59 | subagent transcript `agent-aexplain-w1-s7-build` |
| Task 11 sweep-defect fix committed, coordinator (`348091c8`) | 11 | fold | 12-01 22:56 | 12-01 22:57 | 1 | coordinating session's transcript (resumed after the disk filled) and the commit time |
| Task 11 timeout case and sweep-growth row, coordinator (`47703a20`) | 11 | fold | 12-01 22:57 | 12-01 23:07 | 10 | coordinating session's transcript and the commit time |
| Task 11 behaviours review, Codex | 11 | review | 12-01 21:22 | 12-01 21:23 | 1 | Codex session `rollout-2026-12-01T21-22-49-01a23534` |

| Row | Tasks | Runs | Summed minutes | Review rounds | Elapsed (labelled, not used) |
|---|---|---|---|---|---|
| Cuts A and D | 2–5 | 31 | 579 (9.65 h) | 12 | 11-30 04:26 → 12-01 08:38 |
| Wave 1 component work | 1, 6–12 | 37 | 871 (14.52 h) | 13 | 11-29 23:33 → 12-01 23:07 |

**Cuts A and D** covers cut A (Tasks 2, 3 and 4: the serve copy, registration, and the three Refresh states) and cut
D (Task 5: the regen hook's cases ship with the hook). Its review rounds count each task's numbered rounds once (Task
2: 3, Task 3: 3, Task 4: 2, Task 5: 4); a round with both halves is one round, and a behaviours-table review before
the build is a run but not a round. **There is no argued figure to compare it with:** the spec priced the eight
components, not the cuts, so this row is a measurement and nothing more. Cut C moved to wave 4 (spec §8 Q2) and has
no runs here. The elapsed span includes the night between 11-30 and 12-01 and is not used as a cost.

**Wave 1 component work** covers every run of Task 1 and Tasks 6–11 — the runs of Tasks 2–5 are the other row —
from the first build dispatch (Task 1's behaviours review, 11-29 23:33) to the last Task 11 commit before review
(`47703a20`, 12-01 23:07, the End of the second coordinator line; the acceptance run itself passed at 22:08 and is
in `docs/marketplace/wave-1-acceptance.md`). The 38 minutes between the S7 build's End (22:18) and the coordinator
resuming (22:56) are a full disk, no work, and are in no line. The slice S7
build is one run that also did Task 12 (this row and the ticks), which cannot be split out of it, so the row's
Tasks cell reads `1, 6–12`. Its review rounds count each task's numbered rounds once (Task 1: 4, Task 6: 4, slice
S6 as one subject, Tasks 8–10: 5); the review rounds of Tasks 7, 11 and 12 are owed by the coordinator after this
line was written and are not in it. Two slices ran their builds in parallel (S5 and S6 both started 12-01 06:48);
the sum counts each, as the unit requires.

**The argued price it is divided by** (spec §7; plan, *Choices the spec left open*, 5):

| Argued price | What it covers | Ratio measured / argued |
|---|---|---|
| 4.75 h | the 8 components of spec §3 (the next-project column, 4.25 h, plus 0.5 h for one row) | 871 min / 285 min = **3.06** |
| 8.75 h | the same 8 components **plus** the 4.0 h of work §8's answers added (Task 8 1.0 h, Task 9 1.5 h, Task 10 1.5 h, priced in the plan before the work started) | 871 min / 525 min = **1.66** |

**The second ratio, 1.66, is the one that covers the work this row measured**: the row contains the runs
of Tasks 8–10, and 4.75 h does not price them. Which ratio re-prices waves 3–7 is the owner's decision (human step
W1-H1), and **waves 3–7 are re-priced only after wave 2 is measured** (spec §7, *Re-pricing follows H4*: "re-priced after waves 1–2"), not from this row alone. Both
ratios are agent-run time against argued figures; neither includes the coordinator's time between runs, which is
not recorded.

## Wave 2 prerequisites

Plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`, Tasks 1–4 (logged apart from the wave, spec §8
Q9-C and Q10-C). **Timed live:** one line per agent run, written when the run is dispatched; Start and End are
typed from `date '+%m-%d %H:%M'` at dispatch and at return (with its year, `date '+%Y-%m-%d %H:%M'`, when the
checker refuses a line as ambiguous or unplaceable — it never guesses the year). Cites names the run's agent id or its `--review-id`.
Row is the plan's pricing row (`prerequisite`). `scripts/check-spend-log.py` (Task 4) grades each line `measured`
from the cited record, or `reconstructed` from the typed times; the typed times are used only for the latter.

Coordinating sessions: none yet.

| Run | Task | Kind | Cites (agent id or review id) | Start | End | Row |
|---|---|---|---|---|---|---|

## Wave 2 (backlog page)

Same plan, Tasks 5–16; same rules as the section above. Row is the plan's pricing row: `component work` (Tasks 5,
6, 15, 16) or `cuts E–I` (Tasks 7–14).

Coordinating sessions: none yet.

| Run | Task | Kind | Cites (agent id or review id) | Start | End | Row |
|---|---|---|---|---|---|---|
