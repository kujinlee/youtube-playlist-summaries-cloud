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
Q9-C and Q10-C). **These lines were rebuilt from harness records on 2026-12-24, not typed live.** The plan asked for
each line to be typed at dispatch, and that was not done. Start and End are the first and last timestamps of the
record the line cites, in local time. Cites names the run's agent id or its `--review-id`.
Row is the plan's pricing row (`prerequisite`). `scripts/check-spend-log.py` (Task 4) grades each line `measured`
from the cited record, or `reconstructed` from the typed times; the typed times are used only for the latter.

The verdicts of the six Codex reviews of Tasks 1 and 2 carry no times, so those lines are `reconstructed`: their
times come from the review's own Codex session file, `~/.codex/sessions/2026/12/<day>/rollout-*.jsonl`, matched by
worktree and round. A run's minutes include any time its agent sat idle before it was resumed. The Task 3 build
holds one idle gap of 671 of its 699 minutes, and the Task 1 r2 Claude review one of 159 of its 223. Work shared by several
branches (landing batches, the sweep's shard count) is no task's run and is not listed.

Coordinating sessions: `279bdd64-8948-4e49-bcff-836d5c407b21`.

| Run | Task | Kind | Cites (agent id or review id) | Start | End | Row |
|---|---|---|---|---|---|---|
| Task 1 build | 1 | build | `aca29f8251ec9ac8b` | 2026-12-09 15:53 | 2026-12-09 16:31 | prerequisite |
| Task 3 build | 3 | build | `a85da0fcfb48e76bc` | 2026-12-09 15:53 | 2026-12-10 03:32 | prerequisite |
| Task 3 r1 review, Claude | 3 | review | `ac23072540f2acb4e` | 2026-12-09 16:22 | 2026-12-09 16:35 | prerequisite |
| Task 3 r1 review, Codex | 3 | review | `explain-w2-pt-r1-codex` | 2026-12-09 16:26 | 2026-12-09 16:27 | prerequisite |
| Task 1 r1 review, Codex | 1 | review | `fix-790-anchors-only-r1-codex` | 2026-12-09 16:33 | 2026-12-09 16:34 | prerequisite |
| Task 1 r1 review, Claude | 1 | review | `a86fe8467775bcf7b` | 2026-12-09 16:33 | 2026-12-09 16:39 | prerequisite |
| Task 3 r1 fold | 3 | fold | `a5543be855dae9741` | 2026-12-09 16:36 | 2026-12-09 16:47 | prerequisite |
| Task 1 r1 fold | 1 | fold | `a40aed17c6c4653f3` | 2026-12-09 16:40 | 2026-12-09 17:05 | prerequisite |
| Task 1 r2 review, Claude | 1 | review | `ab4c08dd826eeb8df` | 2026-12-09 17:06 | 2026-12-09 20:49 | prerequisite |
| Task 3 r2 review, Codex | 3 | review | `explain-w2-pt-r2-codex` | 2026-12-09 17:07 | 2026-12-09 17:07 | prerequisite |
| Task 4 build | 4 | build | `ad66b1a1c8eb39fd9` | 2026-12-09 17:36 | 2026-12-09 18:12 | prerequisite |
| Task 4 r1 review, Codex | 4 | review | `explain-w2-spend-checker-r1-codex` | 2026-12-09 18:12 | 2026-12-09 18:14 | prerequisite |
| Task 4 r1 review, Claude | 4 | review | `ad606bc5983354a44` | 2026-12-09 18:12 | 2026-12-09 18:25 | prerequisite |
| Task 4 r1 fold | 4 | fold | `a87c4d87f53e5ead3` | 2026-12-09 18:26 | 2026-12-09 18:43 | prerequisite |
| Task 4 r2 review, Codex | 4 | review | `explain-w2-spend-checker-r2-codex` | 2026-12-09 18:53 | 2026-12-09 18:56 | prerequisite |
| Task 4 r2 fold | 4 | fold | `a8cf6c01f68bdab94` | 2026-12-09 18:56 | 2026-12-09 19:13 | prerequisite |
| Task 4 r3 review, Claude | 4 | review | `ac88f2eb1ba36a9f7` | 2026-12-09 19:13 | 2026-12-09 19:18 | prerequisite |
| Task 4 r3 fold (year rule redesign) | 4 | fold | `aac6fbd9207844130` | 2026-12-09 19:20 | 2026-12-09 19:54 | prerequisite |
| Task 4 r4 review, Codex | 4 | review | `explain-w2-spend-checker-r4-codex` | 2026-12-09 19:55 | 2026-12-09 19:56 | prerequisite |
| Task 4 r4 fold | 4 | fold | `abaf47d9941543a73` | 2026-12-09 19:57 | 2026-12-09 20:14 | prerequisite |
| Task 4 r5 review, Claude | 4 | review | `acdbf562a05c6042c` | 2026-12-09 20:14 | 2026-12-09 20:19 | prerequisite |
| Task 4 r5 fold | 4 | fold | `ae357b45a1a968eda` | 2026-12-09 20:20 | 2026-12-09 20:42 | prerequisite |
| Task 4 r6 review, Codex | 4 | review | `explain-w2-spend-checker-r6-codex` | 2026-12-09 20:43 | 2026-12-09 20:44 | prerequisite |
| Task 4 r7 review, Claude | 4 | review | `aa37a430fa03ceb18` | 2026-12-09 20:45 | 2026-12-09 20:51 | prerequisite |
| Task 1 r2 fold (lows) | 1 | fold | `a4eb92dfe695a253c` | 2026-12-09 20:57 | 2026-12-09 21:13 | prerequisite |
| Task 1 r3 review, Codex | 1 | review | `fix-790-anchors-only-r3-codex` | 2026-12-09 21:15 | 2026-12-09 21:20 | prerequisite |
| Task 2 build | 2 | build | `a8ede2b3cf59594cf` | 2026-12-09 21:16 | 2026-12-09 21:44 | prerequisite |
| Task 1 r3 fold, first brief | 1 | fold | `a0e59553d9a3ebe3c` | 2026-12-09 21:21 | 2026-12-09 21:23 | prerequisite |
| Task 1 r3 fold, amended brief | 1 | fold | `ae28bb1f318811550` | 2026-12-09 21:24 | 2026-12-09 21:45 | prerequisite |
| Task 2 r1 review, Claude | 2 | review | `a37c654e163abe794` | 2026-12-09 21:48 | 2026-12-09 22:02 | prerequisite |
| Task 2 r1 review, Codex | 2 | review | `explain-w2-seam-r1-codex` | 2026-12-09 21:48 | 2026-12-09 21:50 | prerequisite |
| Task 1 r4 review, Claude | 1 | review | `a17aa4476da99f5e1` | 2026-12-09 21:48 | 2026-12-09 22:00 | prerequisite |
| Task 1 r4 fold | 1 | fold | `accd79913586486b7` | 2026-12-09 22:01 | 2026-12-09 22:21 | prerequisite |
| Task 2 r1 fold | 2 | fold | `abe7995ee9279eb7f` | 2026-12-09 22:03 | 2026-12-09 22:53 | prerequisite |
| Task 1 r5 review, Codex | 1 | review | `fix-790-anchors-only-r5-codex` | 2026-12-09 22:22 | 2026-12-09 22:25 | prerequisite |
| Task 1 r6 review, Claude | 1 | review | `ab65258c3c9a46ce2` | 2026-12-09 22:26 | 2026-12-09 22:35 | prerequisite |
| Task 2 r1 fold, ownership part | 2 | fold | `a0a56e05f386792b0` | 2026-12-09 22:54 | 2026-12-09 23:45 | prerequisite |
| Task 2 r2 review, Claude | 2 | review | `a1d661f665fbef072` | 2026-12-09 23:45 | 2026-12-10 00:15 | prerequisite |
| Task 2 r2 fold | 2 | fold | `a4d0cc6e727c6c7a5` | 2026-12-10 00:16 | 2026-12-10 01:50 | prerequisite |
| Task 2 r3 review, Codex | 2 | review | `explain-w2-seam-r3-codex` | 2026-12-10 01:51 | 2026-12-10 01:53 | prerequisite |
| Task 2 r3 fold | 2 | fold | `afcf1f15c93513099` | 2026-12-10 01:55 | 2026-12-10 02:20 | prerequisite |
| Task 2 r3 fold, hook directory | 2 | fold | `a05f5bc0f797dca70` | 2026-12-10 02:21 | 2026-12-10 03:03 | prerequisite |
| Task 2 r4 review, Claude | 2 | review | `aeee4d39730b8ce73` | 2026-12-10 03:29 | 2026-12-10 04:21 | prerequisite |
| Task 2 r4 fold | 2 | fold | `ae867cbac092d316a` | 2026-12-10 04:51 | 2026-12-10 05:45 | prerequisite |
| Task 2 r5 review, Codex | 2 | review | `explain-w2-seam-r5-codex` | 2026-12-10 05:49 | 2026-12-10 05:54 | prerequisite |

## Wave 2 (backlog page)

Same plan, Tasks 5–16; same rules as the section above. Row is the plan's pricing row: `component work` (Tasks 5,
6, 15, 16) or `cuts E–I` (Tasks 5b, 5c and 7–14; the plan's choice 20 puts 5b and 5c there).

**These lines were rebuilt from harness records on 2026-12-24, not typed live.** They cover Tasks 5–15, and
Task 16's two agent runs so far. Two Codex calls ended without a verdict and were made again (Task 8 r2 and Task 11 r4): each first
call's line cites its Codex session file, `~/.codex/sessions/2026/12/20/<name>.jsonl`, which gives its times, and is
`reconstructed`. The lines named "residuals" are backlog #1016, Task 15's leftovers, merged in Task 15's own pull
request. The longest idle gaps inside a run are 211 of the Task 12 build's 327 minutes and 139 of the Task 5c r1
fold's 159. Reviews and fixes of the plan document and its amendment are not listed.

Coordinating sessions: `ee35bdb4-9f4d-479b-848b-345c9effe36f`, `16dc5032-f2c7-4d06-ba4d-bff2c5ea6bee`.

| Run | Task | Kind | Cites (agent id or review id) | Start | End | Row |
|---|---|---|---|---|---|---|
| Task 5 build | 5 | build | `a394f7605f534a3b7` | 2026-12-18 15:49 | 2026-12-18 16:40 | component work |
| Task 5 r1 review, Codex | 5 | review | `explain-w2-s1-r1-codex` | 2026-12-18 16:41 | 2026-12-18 16:43 | component work |
| Task 5 r1 review, Claude | 5 | review | `a8909d23f1846597a` | 2026-12-18 16:41 | 2026-12-18 17:09 | component work |
| Task 5 r1 fold | 5 | fold | `a7679f1c989ad62fb` | 2026-12-18 17:09 | 2026-12-18 18:07 | component work |
| Task 5 r2 review, Codex | 5 | review | `explain-w2-s1-r2-codex` | 2026-12-18 18:07 | 2026-12-18 18:08 | component work |
| Task 5 r2 fold | 5 | fold | `ad146895e76135faa` | 2026-12-18 18:09 | 2026-12-18 18:29 | component work |
| Task 5 r3 review, Claude | 5 | review | `a6ca72bc4764f42e9` | 2026-12-18 18:30 | 2026-12-18 18:39 | component work |
| Task 5 Phase 6 review | 5 | review | `a4faf06757c9cf4e9` | 2026-12-18 18:40 | 2026-12-18 18:52 | component work |
| Task 5 Phase 6 fold | 5 | fold | `ab5614c127f4fb94b` | 2026-12-18 18:52 | 2026-12-18 19:33 | component work |
| Task 5 r4 review, Codex | 5 | review | `explain-w2-s1-r4-codex` | 2026-12-18 19:38 | 2026-12-18 19:43 | component work |
| Task 6 build, blocked by the plan | 6 | build | `a550b63f7693e2b4e` | 2026-12-19 08:35 | 2026-12-19 08:42 | component work |
| Task 5b build | 5b | build | `a0b3de32eaf2ebe0a` | 2026-12-19 11:20 | 2026-12-19 12:25 | cuts E–I |
| Task 5b r1 review, Codex | 5b | review | `explain-w2-5b-r1-codex` | 2026-12-19 12:29 | 2026-12-19 12:31 | cuts E–I |
| Task 5b r1 review, Claude | 5b | review | `ad558b157f4da3ef0` | 2026-12-19 12:29 | 2026-12-19 12:47 | cuts E–I |
| Task 5b r1 fold | 5b | fold | `afaf98397ed42b9b3` | 2026-12-19 12:41 | 2026-12-19 12:55 | cuts E–I |
| Task 5b r2 review, Codex | 5b | review | `explain-w2-5b-r2-codex` | 2026-12-19 12:55 | 2026-12-19 13:00 | cuts E–I |
| Task 5c build | 5c | build | `af144c353311adcd2` | 2026-12-19 13:31 | 2026-12-19 15:36 | cuts E–I |
| Task 5c r1 review, Claude | 5c | review | `adf10a39c05db92b7` | 2026-12-19 15:39 | 2026-12-19 15:53 | cuts E–I |
| Task 5c r1 review, Codex | 5c | review | `explain-w2-5c-r1-codex` | 2026-12-19 15:39 | 2026-12-19 15:44 | cuts E–I |
| Task 5b r3 review, Claude | 5b | review | `ae4d422dcca6265c5` | 2026-12-19 15:52 | 2026-12-19 15:57 | cuts E–I |
| Task 5c r1 fold | 5c | fold | `a7f8b3842063c6b16` | 2026-12-19 15:54 | 2026-12-19 18:32 | cuts E–I |
| Task 5c master merge | 5c | fold | `af8c0ee50eb552f11` | 2026-12-19 18:33 | 2026-12-19 18:48 | cuts E–I |
| Task 5c r2 review, Codex | 5c | review | `explain-w2-5c-r2-codex` | 2026-12-19 18:54 | 2026-12-19 19:01 | cuts E–I |
| Task 5c r3 review, Claude | 5c | review | `ae46aabc2e39d6815` | 2026-12-19 19:05 | 2026-12-19 19:12 | cuts E–I |
| Task 6 build after the plan amendment, first try | 6 | build | `aa7c5c280cbd1e595` | 2026-12-19 21:09 | 2026-12-19 21:15 | component work |
| Task 6 build, second try | 6 | build | `afed104a9e4dedfa2` | 2026-12-19 21:19 | 2026-12-19 21:23 | component work |
| Task 6 build, third try | 6 | build | `a5eb09766defeecb9` | 2026-12-19 21:25 | 2026-12-19 22:01 | component work |
| Task 6 r1 review, Codex | 6 | review | `explain-w2-t6-r1-codex` | 2026-12-19 22:02 | 2026-12-19 22:04 | component work |
| Task 6 r1 review, Claude | 6 | review | `a477d45bd4ac8d5d7` | 2026-12-19 22:02 | 2026-12-19 22:13 | component work |
| Task 6 r1 fold | 6 | fold | `a89a3114257e3ec70` | 2026-12-19 22:14 | 2026-12-19 22:33 | component work |
| Task 6 r2 review, Codex | 6 | review | `explain-w2-t6-r2-codex` | 2026-12-19 22:33 | 2026-12-19 22:35 | component work |
| Task 6 r2 fold | 6 | fold | `a0a1dc4ac7b2df620` | 2026-12-19 22:36 | 2026-12-19 22:53 | component work |
| Task 6 r3 review, Claude | 6 | review | `a9aa48477c1bceb06` | 2026-12-19 22:54 | 2026-12-19 23:04 | component work |
| Task 6 r3 fold | 6 | fold | `a04f613d0d34347b6` | 2026-12-19 23:05 | 2026-12-19 23:23 | component work |
| Task 6 r4 review, Codex | 6 | review | `explain-w2-t6-r4-codex` | 2026-12-19 23:24 | 2026-12-19 23:25 | component work |
| Task 6 r4 fold | 6 | fold | `ab366e8b28b4ddb48` | 2026-12-19 23:26 | 2026-12-19 23:51 | component work |
| Task 6 r4 fold, second part | 6 | fold | `a21b37e4323e739b5` | 2026-12-19 23:51 | 2026-12-20 00:01 | component work |
| Task 6 r5 review, Claude | 6 | review | `a383ff8d87d23339f` | 2026-12-20 00:02 | 2026-12-20 00:07 | component work |
| Task 6 CI fix, fixture variation | 6 | fold | `abbd29febc9bf42b7` | 2026-12-20 00:25 | 2026-12-20 00:41 | component work |
| Task 7 build | 7 | build | `aac4567fce56108db` | 2026-12-20 02:32 | 2026-12-20 03:37 | cuts E–I |
| Task 7 r1 review, Claude | 7 | review | `a7ff32dcd5d106bdf` | 2026-12-20 03:38 | 2026-12-20 03:42 | cuts E–I |
| Task 7 r1 review, Codex | 7 | review | `explain-w2-t7-r1-codex` | 2026-12-20 03:38 | 2026-12-20 03:40 | cuts E–I |
| Task 7 r2 review, Codex | 7 | review | `explain-w2-t7-r2-codex` | 2026-12-20 03:46 | 2026-12-20 03:48 | cuts E–I |
| Task 8 build | 8 | build | `a8b26b3de51973e05` | 2026-12-20 04:22 | 2026-12-20 05:05 | cuts E–I |
| Task 8 r1 review, Claude | 8 | review | `a83c31f832f58d3bc` | 2026-12-20 05:08 | 2026-12-20 05:15 | cuts E–I |
| Task 8 r1 review, Codex | 8 | review | `explain-w2-t8-r1-codex` | 2026-12-20 05:08 | 2026-12-20 05:12 | cuts E–I |
| Task 8 r1 fold | 8 | fold | `addd4b8b303336cc7` | 2026-12-20 05:16 | 2026-12-20 05:39 | cuts E–I |
| Task 8 r2 review, Codex, first call (no verdict) | 8 | review | `rollout-2026-12-20T05-40-19-01a293ae-85ee-7773-9a7c-8d5dc6166c4a` | 2026-12-20 05:40 | 2026-12-20 05:42 | cuts E–I |
| Task 8 r2 review, Codex | 8 | review | `explain-w2-t8-r2-codex` | 2026-12-20 05:42 | 2026-12-20 05:45 | cuts E–I |
| Task 8 r3 review, Claude | 8 | review | `ab9a745a87be2cfdf` | 2026-12-20 05:46 | 2026-12-20 05:51 | cuts E–I |
| Task 8 r3 fold, false start | 8 | fold | `a045bd36230ac747a` | 2026-12-20 05:53 | 2026-12-20 05:53 | cuts E–I |
| Task 8 r3 fold | 8 | fold | `a8340f1e5dab79837` | 2026-12-20 05:55 | 2026-12-20 06:24 | cuts E–I |
| Task 8 r4 review, Codex | 8 | review | `explain-w2-t8-r4-codex` | 2026-12-20 06:24 | 2026-12-20 06:28 | cuts E–I |
| Task 9 build | 9 | build | `abf054f1c686b850b` | 2026-12-20 07:41 | 2026-12-20 09:07 | cuts E–I |
| Task 9 r1 review, Codex | 9 | review | `explain-w2-t9-r1-codex` | 2026-12-20 09:07 | 2026-12-20 09:10 | cuts E–I |
| Task 9 r1 review, Claude | 9 | review | `a40d2d24e1bb9ddc4` | 2026-12-20 09:07 | 2026-12-20 09:18 | cuts E–I |
| Task 9 r1 fold | 9 | fold | `a48410a9482b95bbb` | 2026-12-20 09:21 | 2026-12-20 09:45 | cuts E–I |
| Task 9 r2 review, Claude | 9 | review | `a5178c866bcfab67c` | 2026-12-20 09:45 | 2026-12-20 09:55 | cuts E–I |
| Task 9 r2 fold | 9 | fold | `a5c57267b4b2cd1eb` | 2026-12-20 09:56 | 2026-12-20 10:23 | cuts E–I |
| Task 9 r3 review, Codex | 9 | review | `explain-w2-t9-r3-codex` | 2026-12-20 10:23 | 2026-12-20 10:28 | cuts E–I |
| Task 9 r4 review, Claude | 9 | review | `a341d54e1b2b309ae` | 2026-12-20 10:30 | 2026-12-20 10:42 | cuts E–I |
| Task 10 build | 10 | build | `add4e549bc67ccd00` | 2026-12-20 10:48 | 2026-12-20 12:02 | cuts E–I |
| Task 10 r1 review, Claude | 10 | review | `a0b0131568618e16c` | 2026-12-20 12:03 | 2026-12-20 12:20 | cuts E–I |
| Task 10 r1 review, Codex | 10 | review | `explain-w2-t10-r1-codex` | 2026-12-20 12:03 | 2026-12-20 12:06 | cuts E–I |
| Task 10 r1 fold, false start | 10 | fold | `a44205179044385da` | 2026-12-20 12:21 | 2026-12-20 12:21 | cuts E–I |
| Task 10 r1 fold | 10 | fold | `a28b184dbd6ed5a58` | 2026-12-20 12:23 | 2026-12-20 13:06 | cuts E–I |
| Task 10 r2 review, Codex | 10 | review | `explain-w2-t10-r2-codex` | 2026-12-20 13:08 | 2026-12-20 13:11 | cuts E–I |
| Task 10 r2 fold | 10 | fold | `a126d030ea31f8f81` | 2026-12-20 13:11 | 2026-12-20 13:53 | cuts E–I |
| Task 10 r3 review, Claude | 10 | review | `ab8681ad6abed903f` | 2026-12-20 13:53 | 2026-12-20 14:11 | cuts E–I |
| Task 10 r4 review, Codex | 10 | review | `explain-w2-t10-r4-codex` | 2026-12-20 14:16 | 2026-12-20 14:27 | cuts E–I |
| Task 11 build | 11 | build | `ae6b34acd79f5cb1a` | 2026-12-20 14:29 | 2026-12-20 15:31 | cuts E–I |
| Task 11 r1 review, Claude | 11 | review | `abf330f785a2ec6a3` | 2026-12-20 15:50 | 2026-12-20 16:04 | cuts E–I |
| Task 11 r1 review, Codex | 11 | review | `explain-w2-t11-r1-codex` | 2026-12-20 15:50 | 2026-12-20 16:00 | cuts E–I |
| Task 11 r1 fold | 11 | fold | `a0cead0b347e55929` | 2026-12-20 16:05 | 2026-12-20 17:17 | cuts E–I |
| Task 11 r2 review, Codex | 11 | review | `explain-w2-t11-r2-codex` | 2026-12-20 17:17 | 2026-12-20 17:22 | cuts E–I |
| Task 11 r3 review, Claude | 11 | review | `ae4be236c8db27dab` | 2026-12-20 17:27 | 2026-12-20 17:44 | cuts E–I |
| Task 11 r3 fold | 11 | fold | `aa4dca919142fa475` | 2026-12-20 17:45 | 2026-12-20 18:52 | cuts E–I |
| Task 11 r4 review, Codex, first call (no verdict) | 11 | review | `rollout-2026-12-20T18-52-43-01a29683-fe4e-7c52-a2b3-4221a2e53350` | 2026-12-20 18:52 | 2026-12-20 18:54 | cuts E–I |
| Task 11 r4 review, Codex | 11 | review | `explain-w2-t11-r4-codex` | 2026-12-20 18:55 | 2026-12-20 19:37 | cuts E–I |
| Task 10 r5 review, Claude (final tree) | 10 | review | `a39f6e765e4401962` | 2026-12-20 19:06 | 2026-12-20 19:13 | cuts E–I |
| Task 12 build | 12 | build | `aw2-t12-build-3e00693c8059ab62` | 2026-12-21 11:02 | 2026-12-21 16:29 | cuts E–I |
| Task 12 r1 review, Claude | 12 | review | `aw2-t12-r1-claude-3d69a7c066fe755e` | 2026-12-21 16:30 | 2026-12-21 16:42 | cuts E–I |
| Task 12 r1 review, Codex | 12 | review | `explain-w2-t12-r1-codex` | 2026-12-21 16:30 | 2026-12-21 16:37 | cuts E–I |
| Task 12 r1 fold | 12 | fold | `aw2-t12-fold1-a7dc74ea7892703a` | 2026-12-21 16:42 | 2026-12-21 18:06 | cuts E–I |
| Task 12 r2 review, Codex | 12 | review | `explain-w2-t12-r2-codex` | 2026-12-21 18:06 | 2026-12-21 18:13 | cuts E–I |
| Task 12 suite runtime cut | 12 | fold | `aw2-t12-speed-8c30a2fcae2a70e8` | 2026-12-21 21:58 | 2026-12-21 23:07 | cuts E–I |
| Task 12 r3 review, Claude | 12 | review | `aw2-t12-r3-claude-c0793a07f47b28f6` | 2026-12-21 23:07 | 2026-12-21 23:22 | cuts E–I |
| Task 12 r3 fold, false start | 12 | fold | `aw2-t12-fold3-3e577e42207f2535` | 2026-12-21 23:18 | 2026-12-21 23:18 | cuts E–I |
| Task 12 r3 fold | 12 | fold | `aw2-t12-fold3b-8bca677c6c6d7624` | 2026-12-21 23:19 | 2026-12-21 23:38 | cuts E–I |
| Task 12 r4 review, Codex | 12 | review | `explain-w2-t12-r4-codex` | 2026-12-21 23:38 | 2026-12-21 23:48 | cuts E–I |
| Task 13 build | 13 | build | `aw2-t13-build-16c664c7cf9ed3b7` | 2026-12-22 02:33 | 2026-12-22 03:17 | cuts E–I |
| Task 13 r1 review, Codex | 13 | review | `explain-w2-t13-r1-codex` | 2026-12-22 03:20 | 2026-12-22 03:22 | cuts E–I |
| Task 13 r1 review, Claude | 13 | review | `aw2-t13-r1-claude-97ef4b92897e08f7` | 2026-12-22 03:20 | 2026-12-22 03:29 | cuts E–I |
| Task 13 r1 fold | 13 | fold | `aw2-t13-fold1-3c65db08907f6a46` | 2026-12-22 03:29 | 2026-12-22 04:11 | cuts E–I |
| Task 13 r2 review, Codex | 13 | review | `explain-w2-t13-r2-codex` | 2026-12-22 04:11 | 2026-12-22 04:13 | cuts E–I |
| Task 14 build | 14 | build | `aw2-t14-build-5333f0f376765466` | 2026-12-22 04:33 | 2026-12-22 05:21 | cuts E–I |
| Task 14 r1 review, Codex | 14 | review | `explain-w2-t14-r1-codex` | 2026-12-22 05:22 | 2026-12-22 05:25 | cuts E–I |
| Task 14 r1 review, Claude | 14 | review | `aw2-t14-r1-claude-7a9e9541eee5e43a` | 2026-12-22 05:22 | 2026-12-22 05:31 | cuts E–I |
| Task 14 r1 fold | 14 | fold | `aw2-t14-fold1-70c556eb9da009ad` | 2026-12-22 05:32 | 2026-12-22 05:50 | cuts E–I |
| Task 14 r2 review, Claude | 14 | review | `aw2-t14-r2-claude-25f1af8ca62f8d54` | 2026-12-22 05:51 | 2026-12-22 05:54 | cuts E–I |
| Task 15 build, step 1 | 15 | build | `aw2-t15-step1-674d960f7f8e1de4` | 2026-12-22 06:46 | 2026-12-22 06:50 | component work |
| Task 15 build, step 4 | 15 | build | `aw2-t15-step4-1fe643f70f93cc12` | 2026-12-22 11:26 | 2026-12-22 12:44 | component work |
| Task 15 r1 review, Claude | 15 | review | `aw2-t15-r1-claude-b6cf94baa1dab5fe` | 2026-12-22 12:45 | 2026-12-22 12:59 | component work |
| Task 15 r1 review, Codex | 15 | review | `explain-w2-t15-r1-codex` | 2026-12-22 12:45 | 2026-12-22 12:58 | component work |
| Task 15 r1 fold | 15 | fold | `aw2-t15-r1-fold-1262cccf8e6a101a` | 2026-12-22 12:59 | 2026-12-22 13:33 | component work |
| Task 15 r2 review, Codex | 15 | review | `explain-w2-t15-r2-codex` | 2026-12-22 13:33 | 2026-12-22 13:38 | component work |
| Task 15 r2 fold | 15 | fold | `aw2-t15-r2-fold-a8e9cb3598db626a` | 2026-12-22 13:39 | 2026-12-22 14:32 | component work |
| Task 15 r3 review, Claude | 15 | review | `aw2-t15-r3-claude-8bca7bd7a17754a9` | 2026-12-22 14:33 | 2026-12-22 14:48 | component work |
| Task 15 Phase 6 review | 15 | review | `aw2-t15-phase6-28a5f7e0b090cc6e` | 2026-12-22 14:49 | 2026-12-22 14:59 | component work |
| Task 15 redesign build | 15 | build | `aw2-t15-redesign-build-cf65f5326ac3ac29` | 2026-12-22 15:00 | 2026-12-22 16:48 | component work |
| Task 15 r4 review, Codex | 15 | review | `explain-w2-t15-r4-codex` | 2026-12-22 16:51 | 2026-12-22 16:57 | component work |
| Task 15 residuals build | 15 | build | `afix-1016-build-a578c0db33dfeac5` | 2026-12-22 17:13 | 2026-12-22 18:10 | component work |
| Task 15 residuals r1 review, Claude | 15 | review | `afix-1016-r1-claude-b1fe3676a5e8fed2` | 2026-12-22 18:18 | 2026-12-22 18:28 | component work |
| Task 15 residuals r1 review, Codex | 15 | review | `fix-1016-t15-residuals-r1-codex` | 2026-12-22 18:18 | 2026-12-22 18:22 | component work |
| Task 15 master merge | 15 | fold | `at15-merge-master-3a1be64df19fc9c4` | 2026-12-22 18:22 | 2026-12-22 18:44 | component work |
| Task 15 residuals r1 fold | 15 | fold | `afix-1016-r1-fold-f9e5d71234abfab6` | 2026-12-22 18:29 | 2026-12-22 18:41 | component work |
| Task 15 residuals r2 review, Codex | 15 | review | `fix-1016-t15-residuals-r2-codex` | 2026-12-22 18:44 | 2026-12-22 18:48 | component work |
| Task 15 residuals r2 fold | 15 | fold | `afix-1016-r2-fold-abc74d399c97ac34` | 2026-12-22 18:48 | 2026-12-22 19:00 | component work |
| Task 15 residuals r3 review, Claude | 15 | review | `afix-1016-r3-claude-4f65fc7e4dfc3310` | 2026-12-22 19:02 | 2026-12-22 19:08 | component work |
| Task 15 residuals r3 fold | 15 | fold | `afix-1016-r3-fold-f89a89de2347312e` | 2026-12-22 19:15 | 2026-12-22 19:30 | component work |
| Task 15 residuals r4 review, Codex | 15 | review | `fix-1016-t15-residuals-r4-codex` | 2026-12-22 19:32 | 2026-12-22 19:36 | component work |
| Task 15 CI fix, fixture variation | 15 | fold | `at15-fixture-variation-9a6e888a99364bc9` | 2026-12-22 20:36 | 2026-12-22 20:47 | component work |
| Task 15 local gate run before the push | 15 | fold | `at15-gates-1ea9ac645d929a94` | 2026-12-22 20:52 | 2026-12-22 21:32 | component work |
| Task 15 residuals r5 review, Codex | 15 | review | `fix-1016-t15-residuals-r5-codex` | 2026-12-22 21:33 | 2026-12-22 21:35 | component work |
| Task 15 CI fix, mutation sweep | 15 | fold | `afix-795-sweep-1a072d291a266338` | 2026-12-23 05:53 | 2026-12-23 07:02 | component work |
| Task 15 r6 review, Claude (CI fix) | 15 | review | `areview-795-r6-54655ac0bd87ce71` | 2026-12-23 07:37 | 2026-12-23 07:42 | component work |
| Task 16 acceptance run and record | 16 | build | `aw2-t16-accept-0b744644475a81a4` | 2026-12-24 08:55 | 2026-12-24 09:05 | component work |
| Task 16 run lines of this section | 16 | build | `aw2-spend-log-818c719bd54408fb` | 2026-12-24 08:55 | 2026-12-24 09:02 | component work |

| Row | Tasks | Runs | Measured minutes | Reconstructed minutes | Review rounds | Elapsed (labelled, not used) |
|---|---|---|---|---|---|---|
| Cuts E–I | 5b, 5c, 7–14 | 74 | 2042.2 (72 runs) | 4.0 (2 runs) | 33 | 12-19 11:20 → 12-22 05:54 |
| Wave 2 component work | 5, 6, 15, 16 | 54 | 1046.2 (54 runs) | 0 | 15 | 12-18 15:49 → 12-24 09:05 |
| Coordinator time, `estimated` | the wave | — | — | — | — | 353 minutes attributed; in no ratio |

The minutes are the checker's (`docs/marketplace/spend-log-wave-2-check.txt`, its whole output): `Cuts E–I` 2046.2,
graded `reconstructed` because 4.0 of them are; `Wave 2 component work` 1046.2, graded `measured`. Task 16's own row
holds its two agent runs so far; the coordinator wrote the rest of it. Review rounds count each task's numbered
rounds once, as in wave 1's table; the Phase 6 reviews are runs and not rounds. The minutes include idle gaps inside
a run (the longest two are named above). The coordinator figure is the checker's estimate from the two sessions'
records that name a slice branch of the wave (18 + 335 minutes).

**What waves 3–7 are re-priced by** (wave 2 spec §8 Q11, option A: one pooled ratio, measured over plan-priced, wave
2's cuts included because its plan priced them; the component-only ratios beside it):

| Ratio | Measured | Priced by the plan | Result | Grade |
|---|---|---|---|---|
| **Pooled, waves 1 and 2** | 871 + 2046.2 + 1046.2 = 3963.4 min | 525 + 960 + 390 = 1,875 min | **2.11** | `reconstructed` |
| Wave 1, component work only | 871 min | 525 min | 1.66 | `reconstructed` |
| Wave 2, component work only | 1046.2 min | 390 min | 2.68 | `measured` |
| Wave 2, cuts only | 2046.2 min | 960 min | 2.13 | `reconstructed` |

**Wave 1's 579 cut minutes are in no ratio, because wave 1 never priced them.** So the pool joins a wave without its
cuts to a wave with them, and can understate a later wave that needs cuts like wave 1's (the cost Q11 states). The
prerequisites (Tasks 1–4) are on neither side. **The plan's Task 16 said 1,635 priced minutes**, which would give
2.42: that figure kept the cuts' price from before Tasks 5b and 5c joined the row. The plan now carries the
correction. Nothing in `docs/marketplace/inventory.json` moves: its figures are the argued ones, and wave 3's own
plan applies the ratio.

## Wave 3 (features page)

Plan `docs/superpowers/plans/2026-12-25-explain-plugin-wave-3-page.md`, Tasks 1–6; same rules as wave 2's section. Times
are read from the harness records, not typed live. Two folds had an agent:
round 1 of Task 1 and round 1 of Task 3. The coordinator wrote every other fold itself, so those have no agent run and
no line. Row is the plan's pricing row: `cuts J, K, M` (Tasks 2–4) or `component work` (Tasks 1, 5 and 6). Task 6
had no agent run.

Coordinating sessions: `913c51d8-3c5d-4598-ac38-2d4251e38347`.

| Run | Task | Kind | Cites (agent id or review id) | Start | End | Row |
|---|---|---|---|---|---|---|
| Task 1 build | 1 | build | `abuild-w3-t1-afdd48c0c2e3962f` | 2026-12-25 21:27 | 2026-12-25 22:42 | component work |
| Task 1 r1 review, Claude | 1 | review | `arev-w3t1-r1-a960ca098ca4d1aa` | 2026-12-25 22:43 | 2026-12-25 22:59 | component work |
| Task 1 r1 review, Codex | 1 | review | `explain-w3-task1-r1-codex` | 2026-12-25 22:43 | 2026-12-25 22:46 | component work |
| Task 1 r1 fold | 1 | fold | `afold-w3t1-r1-8333f66bf8663b34` | 2026-12-25 23:01 | 2026-12-25 23:45 | component work |
| Task 1 r2 review, Codex | 1 | review | `explain-w3-task1-r2-codex` | 2026-12-25 23:46 | 2026-12-25 23:49 | component work |
| Task 1 r3 review, Codex | 1 | review | `explain-w3-task1-r3-codex` | 2026-12-25 23:57 | 2026-12-25 23:58 | component work |
| Task 1 Phase 6 review | 1 | review | `aarch-w3-text-c79058d4c92bb908` | 2026-12-25 23:59 | 2026-12-26 00:05 | component work |
| Task 1 r4 review, Codex | 1 | review | `explain-w3-task1-r4-codex` | 2026-12-26 00:13 | 2026-12-26 00:15 | component work |
| Task 2 build | 2 | build | `abuild-w3-t2-2992931e6c60573b` | 2026-12-26 02:29 | 2026-12-26 03:13 | cuts J, K, M |
| Task 2 r1 review, Claude | 2 | review | `areview-w3-t2-r1-0ab62a61dc9fadaf` | 2026-12-26 03:14 | 2026-12-26 03:28 | cuts J, K, M |
| Task 2 r1 review, Codex | 2 | review | `explain-w3-task2-r1-codex` | 2026-12-26 03:14 | 2026-12-26 03:21 | cuts J, K, M |
| Task 2 r2 review, Codex | 2 | review | `explain-w3-task2-r2-codex` | 2026-12-26 03:34 | 2026-12-26 03:37 | cuts J, K, M |
| Task 3 build | 3 | build | `abuild-w3-t3-9abb8fadefddac4c` | 2026-12-26 03:40 | 2026-12-26 04:46 | cuts J, K, M |
| Task 3 r1 review, Claude | 3 | review | `areview-w3-t3-r1-21751f3f508b8f9a` | 2026-12-26 04:47 | 2026-12-26 05:06 | cuts J, K, M |
| Task 3 r1 review, Codex | 3 | review | `explain-w3-task3-r1-codex` | 2026-12-26 04:47 | 2026-12-26 04:51 | cuts J, K, M |
| Task 3 r1 fold | 3 | fold | `afold-w3-t3-r1-71c6a4bceb383dd1` | 2026-12-26 05:09 | 2026-12-26 05:39 | cuts J, K, M |
| Task 3 r2 review, Codex | 3 | review | `explain-w3-task3-r2-codex` | 2026-12-26 05:39 | 2026-12-26 05:43 | cuts J, K, M |
| Task 3 r3 review, Codex | 3 | review | `explain-w3-task3-r3-codex` | 2026-12-26 05:50 | 2026-12-26 05:54 | cuts J, K, M |
| Task 4 build | 4 | build | `abuild-w3-t4-eb3720e726fa05a8` | 2026-12-26 05:57 | 2026-12-26 06:48 | cuts J, K, M |
| Task 4 r1 review, Claude | 4 | review | `areview-w3-t4-r1-2b5bd60097dd3f90` | 2026-12-26 06:50 | 2026-12-26 07:04 | cuts J, K, M |
| Task 4 r1 review, Codex | 4 | review | `explain-w3-task4-r1-codex` | 2026-12-26 06:50 | 2026-12-26 07:04 | cuts J, K, M |
| Task 4 r2 review, Codex | 4 | review | `explain-w3-task4-r2-codex` | 2026-12-26 07:16 | 2026-12-26 07:20 | cuts J, K, M |
| Task 4 r3 review, Codex | 4 | review | `explain-w3-task4-r3-codex` | 2026-12-26 07:24 | 2026-12-26 07:27 | cuts J, K, M |
| Task 5 build | 5 | build | `abuild-w3-t5-c9aeaaddea318c68` | 2026-12-26 07:32 | 2026-12-26 08:23 | component work |
| Task 5 r1 review, Claude | 5 | review | `areview-w3-t5-r1-614b39fb7641a2d2` | 2026-12-26 08:23 | 2026-12-26 08:30 | component work |
| Task 5 r1 review, Codex | 5 | review | `explain-w3-task5-r1-codex` | 2026-12-26 08:23 | 2026-12-26 08:26 | component work |
| Task 5 r2 review, Codex | 5 | review | `explain-w3-task5-r2-codex` | 2026-12-26 08:49 | 2026-12-26 08:52 | component work |
| Task 5 r3 review, Codex | 5 | review | `explain-w3-task5-r3-codex` | 2026-12-26 09:07 | 2026-12-26 09:09 | component work |
| Task 5 architecture review | 5 | review | `aarch-w3-t5-1c8ae31e1c472958` | 2026-12-26 09:10 | 2026-12-26 09:24 | component work |
| Task 5 r4 review, Codex | 5 | review | `explain-w3-task5-r4-codex` | 2026-12-26 09:41 | 2026-12-26 09:43 | component work |
| Task 2 r3 review, Claude | 2 | review | `areview-w3-t2-r3-028b9a920f5cc13e` | 2026-12-26 10:08 | 2026-12-26 10:23 | cuts J, K, M |
| Task 2 r4 review, Codex | 2 | review | `explain-w3-task2-r4-codex` | 2026-12-26 13:36 | 2026-12-26 13:38 | cuts J, K, M |
| Task 3 r4 review, Claude | 3 | review | `areview-w3-t3-r4-bdab744e3dba20ad` | 2026-12-26 12:54 | 2026-12-26 13:24 | cuts J, K, M |
| Task 3 r5 review, Codex | 3 | review | `explain-w3-task3-r5-codex` | 2026-12-26 13:52 | 2026-12-26 14:02 | cuts J, K, M |
| Task 3 r6 review, Codex | 3 | review | `explain-w3-task3-r6-codex` | 2026-12-26 14:23 | 2026-12-26 14:28 | cuts J, K, M |
| Task 4 r4 review, Claude, interrupted | 4 | review | `a166fed1c1cce20de` | 2026-12-26 14:17 | 2026-12-26 14:19 | cuts J, K, M |
| Task 4 r4 review, Claude | 4 | review | `a39388f75221e93f2` | 2026-12-26 14:23 | 2026-12-26 14:41 | cuts J, K, M |
| Task 4 r5 review, Codex | 4 | review | `explain-w3-task4-r5-codex` | 2026-12-26 14:51 | 2026-12-26 15:06 | cuts J, K, M |
| Task 4 r6 review, Codex | 4 | review | `explain-w3-task4-r6-codex` | 2026-12-26 15:23 | 2026-12-26 15:26 | cuts J, K, M |
| Task 4 r7 review, Codex | 4 | review | `explain-w3-task4-r7-codex` | 2026-12-26 21:31 | 2026-12-26 21:36 | cuts J, K, M |
| Task 5 r5 review, Claude | 5 | review | `aw3t5-r5-claude-1723eff7fc742a3b` | 2026-12-26 15:25 | 2026-12-26 15:53 | component work |
| Task 5 r6 review, Codex | 5 | review | `explain-w3-task5-r6-codex` | 2026-12-26 21:37 | 2026-12-26 21:41 | component work |

| Row | Tasks | Runs | Measured minutes | Reconstructed minutes | Review rounds | Elapsed (labelled, not used) |
|---|---|---|---|---|---|---|
| Cuts J, K, M | 2–4 | 25 | 387.6 (25 runs) | 0 | 17 | 12-26 02:29 → 12-26 21:36 |
| Wave 3 component work | 1, 5, 6 | 17 | 265.5 (17 runs) | 0 | 10 | 12-25 21:27 → 12-26 21:41 |
| Coordinator time, `estimated` | the wave | — | — | — | — | 318 minutes attributed; in no ratio |

The minutes are the checker's (`docs/marketplace/spend-log-wave-3-check.txt`, its whole output). Idle gaps inside a run
were not looked for.

**The two calibration rows of plan Task 6**, beside the 2.11 the plan used:

| Ratio | Measured | Priced by the plan | Result | Grade |
|---|---|---|---|---|
| Wave 3, cuts only | 387.6 min | 8.0 h = 480 min | **0.81** | `measured` |
| Wave 3, component work only | 265.5 min | 6.5 h = 390 min | **0.68** | `measured` |
| The ratio the plan used: pooled, waves 1 and 2 | 3963.4 min | 1,875 min | 2.11 | `reconstructed` |

**These ratios are not like wave 2's, so read them as a lower bound.** They count agent runs, and in this wave the
coordinator wrote most of the folds: wave 2's section lists 54 fold runs, this one two. With the estimated 318
coordinator minutes added, the wave is 971.1 minutes over 870 priced, or 1.12. That figure mixes an estimate into a measurement and is no
calibration row. The checkers plan keeps the 2.11 it was approved with.

## Wave 3 (feature-tree checkers)

Plan `docs/superpowers/plans/2026-12-26-explain-plugin-wave-3-checkers.md`, Tasks 1–7; same rules as wave 2's section.
Times are read from the harness records, not typed live. Row is the plan's pricing row: its task number.

Coordinating sessions: `913c51d8-3c5d-4598-ac38-2d4251e38347`, `a2fd8c88-9b51-48f3-a7c3-f3cb8fc73c0c`.

| Run | Task | Kind | Cites (agent id or review id) | Start | End | Row |
|---|---|---|---|---|---|---|
| Task 1 build | 1 | build | `abuild-w3c-t1-0dfc25e6026fc9f0` | 2026-12-27 16:45 | 2026-12-27 17:29 | task 1 |
| Task 1 r1 review, Claude | 1 | review | `arev-w3c-t1-r1-56158617273be07b` | 2026-12-27 17:30 | 2026-12-27 17:43 | task 1 |
| Task 1 r1 review, Codex | 1 | review | `explain-w3-checkers-task1-r1-codex` | 2026-12-27 17:30 | 2026-12-27 17:33 | task 1 |
| Task 1 r1 fold | 1 | fold | `afold-w3c-t1-r1-2e87c4868db1b423` | 2026-12-27 17:45 | 2026-12-27 19:25 | task 1 |
| Task 1 r2 review, Codex | 1 | review | `explain-w3-checkers-task1-r2-codex` | 2026-12-27 19:26 | 2026-12-27 19:28 | task 1 |
| Task 1 r2 fold | 1 | fold | `afold-w3c-t1-r2-3a95f87adc0b5e2a` | 2026-12-27 19:31 | 2026-12-27 20:02 | task 1 |
| Task 1 r3 review, Claude | 1 | review | `arev-w3c-t1-r3-f7c46341b88c9fe2` | 2026-12-27 20:34 | 2026-12-27 21:00 | task 1 |
| Task 2 behaviours review, Codex | 2 | review | `explain-w3-checkers-task2-behaviours-r1-codex` | 2026-12-27 21:03 | 2026-12-27 21:06 | task 2 |
| Task 4 behaviours review, Codex | 4 | review | `explain-w3-checkers-task4-behaviours-r1-codex` | 2026-12-27 21:03 | 2026-12-27 21:07 | task 4 |
| Task 1 r3 fold | 1 | fold | `afold-w3c-t1-r3-872ccd238349ea6f` | 2026-12-27 21:03 | 2026-12-27 21:30 | task 1 |
| Task 1 r4 review, Codex | 1 | review | `explain-w3-checkers-task1-r4-codex` | 2026-12-27 21:31 | 2026-12-27 21:36 | task 1 |
| Task 2 build | 2 | build | `abuild-w3c-t2-d8584d49924508df` | 2026-12-27 21:32 | 2026-12-27 22:36 | task 2 |
| Task 2 r1 review, Claude | 2 | review | `arev-w3c-t2-r1-a35b290857dfcfe4` | 2026-12-27 22:37 | 2026-12-27 22:54 | task 2 |
| Task 2 r1 review, Codex | 2 | review | `explain-w3-checkers-task2-r1-codex` | 2026-12-27 22:38 | 2026-12-27 22:39 | task 2 |
| Task 2 r1 fold | 2 | fold | `afold-w3c-t2-r1-51c0b31bb0722b73` | 2026-12-27 22:57 | 2026-12-27 23:16 | task 2 |
| Task 2 r2 review, Codex | 2 | review | `explain-w3-checkers-task2-r2-codex` | 2026-12-27 23:16 | 2026-12-27 23:21 | task 2 |
| Task 2 r3 review, Codex | 2 | review | `explain-w3-checkers-task2-r3-codex` | 2026-12-27 23:37 | 2026-12-27 23:40 | task 2 |
| Task 2 r4 review, Claude | 2 | review | `arev-w3c-t2-r4-15aa958dc0495a7c` | 2026-12-28 00:07 | 2026-12-28 00:29 | task 2 |
| Task 3 build | 3 | build | `abuild-w3c-t3-72589a1cb8c2a1d1` | 2026-12-27 23:26 | 2026-12-27 23:58 | task 3 |
| Task 3 r1 review, Claude | 3 | review | `arev-w3c-t3-r1-507cfee5a40d9b1b` | 2026-12-28 00:07 | 2026-12-28 00:39 | task 3 |
| Task 3 r1 review, Codex | 3 | review | `explain-w3-checkers-task3-r1-codex` | 2026-12-28 00:07 | 2026-12-28 00:11 | task 3 |
| Task 3 r2 review, Codex | 3 | review | `explain-w3-checkers-task3-r2-codex` | 2026-12-28 01:19 | 2026-12-28 01:21 | task 3 |
| Task 3 r3 review, Claude | 3 | review | `arev-w3c-t3-r3-c03c1ce8c2c0e777` | 2026-12-28 01:26 | 2026-12-28 01:54 | task 3 |
| Task 4 build | 4 | build | `abuild-w3c-t4-30993c0a095b2e49` | 2026-12-28 01:27 | 2026-12-28 02:01 | task 4 |
| Task 4 r1 review, Claude | 4 | review | `arev-w3c-t4-r1-ace5ee8ea31c6968` | 2026-12-28 02:02 | 2026-12-28 02:20 | task 4 |
| Task 4 r1 review, Codex | 4 | review | `explain-w3-checkers-task4-r1-codex` | 2026-12-28 02:03 | 2026-12-28 02:09 | task 4 |
| Task 4 r1 fold | 4 | fold | `afold-w3c-t4-r1-1b5b0f6ae672c74c` | 2026-12-28 02:23 | 2026-12-28 02:44 | task 4 |
| Task 4 r2 review, Codex | 4 | review | `explain-w3-checkers-task4-r2-codex` | 2026-12-28 02:45 | 2026-12-28 02:48 | task 4 |
| Task 4 r3 review, Codex | 4 | review | `explain-w3-checkers-task4-r3-codex` | 2026-12-28 02:54 | 2026-12-28 02:56 | task 4 |
| Task 4 r4 review, Claude | 4 | review | `arev-w3c-t4-r4-afafedc506ac7e60` | 2026-12-28 02:59 | 2026-12-28 03:14 | task 4 |
| Task 5 build | 5 | build | `abuild-w3c-t5-3a5732226e9da4dc` | 2026-12-27 23:26 | 2026-12-28 00:07 | task 5 |
| Task 5 r1 review, Claude | 5 | review | `arev-w3c-t5-r1-6ac05229aa30c9e2` | 2026-12-28 00:13 | 2026-12-28 00:36 | task 5 |
| Task 5 r1 review, Codex | 5 | review | `explain-w3-checkers-task5-r1-codex` | 2026-12-28 00:13 | 2026-12-28 00:25 | task 5 |
| Task 5 r2 review, Codex | 5 | review | `explain-w3-checkers-task5-r2-codex` | 2026-12-28 00:45 | 2026-12-28 00:50 | task 5 |
| Task 5 r3 review, Codex | 5 | review | `explain-w3-checkers-task5-r3-codex` | 2026-12-28 01:00 | 2026-12-28 01:03 | task 5 |
| Task 5 r4 review, Codex | 5 | review | `explain-w3-checkers-task5-r4-codex` | 2026-12-28 01:15 | 2026-12-28 01:18 | task 5 |
| Task 5 r5 review, Codex | 5 | review | `explain-w3-checkers-task5-r5-codex` | 2026-12-28 01:25 | 2026-12-28 01:29 | task 5 |
| Task 5 architecture review | 5 | review | `aarch-w3c-t5-7f6a7981af4324f8` | 2026-12-28 01:33 | 2026-12-28 01:58 | task 5 |
| Tasks 4 and 5 join r1 review, Claude | 4 | review | `arev-join45-r1-43bf62cd54f22fbf` | 2026-12-28 03:26 | 2026-12-28 03:47 | tasks 4 and 5 |
| Tasks 4 and 5 join r1 review, Codex | 4 | review | `explain-w3-checkers-join45-r1-codex` | 2026-12-28 03:26 | 2026-12-28 03:31 | tasks 4 and 5 |
| Tasks 4 and 5 join r2 review, Codex | 4 | review | `explain-w3-checkers-join45-r2-codex` | 2026-12-28 05:22 | 2026-12-28 05:26 | tasks 4 and 5 |
| Task 6 build | 6 | build | `abuild-w3c-t6-a2ba6bf3e13679eb` | 2026-12-28 05:29 | 2026-12-28 06:32 | task 6 |
| Task 6 r1 review, Claude | 6 | review | `arev-w3c-t6-r1-65a32f913706de79` | 2026-12-28 06:35 | 2026-12-28 06:57 | task 6 |
| Task 6 r1 review, Codex | 6 | review | `explain-w3-checkers-task6-r1-codex` | 2026-12-28 06:35 | 2026-12-28 06:39 | task 6 |
| Task 6 r2 review, Codex | 6 | review | `explain-w3-checkers-task6-r2-codex` | 2026-12-28 07:03 | 2026-12-28 07:09 | task 6 |
| Task 6 r3 review, Codex | 6 | review | `explain-w3-checkers-task6-r3-codex` | 2026-12-28 07:11 | 2026-12-28 07:14 | task 6 |
| Task 6 r4 review, Codex | 6 | review | `explain-w3-checkers-task6-r4-codex` | 2026-12-28 07:20 | 2026-12-28 07:23 | task 6 |
| Tasks 4 and 5 join r3 review, Codex | 4 | review | `explain-w3-checkers-join45-r3-codex` | 2026-12-28 09:05 | 2026-12-28 09:09 | tasks 4 and 5 |
| Tasks 4 and 5 join r4 review, Claude | 4 | review | `arev-j45-r4-90dc2a8c28b0a250` | 2026-12-28 12:00 | 2026-12-28 12:15 | tasks 4 and 5 |

| Row | Tasks | Runs | Measured minutes | Reconstructed minutes | Review rounds | Elapsed (labelled, not used) |
|---|---|---|---|---|---|---|
| Cuts L and N | 2–5 and their joins | 34 | 502.8 (34 runs) | 0 | 23 | 12-27 21:03 → 12-28 12:15 |
| Checkers component work | 1, 6 | 15 | 355.0 (15 runs) | 0 | 8 | 12-27 16:45 → 12-28 07:23 |
| Coordinator time, `estimated` | the plan | — | — | — | — | 286 minutes attributed; in no ratio |

The minutes are the checker's, from `python3 scripts/check-spend-log.py --wave "Wave 3 (feature-tree checkers)"
--no-descriptions --coordinator explain-w3c`: 49 run lines, 0 refusals, exit code 0. Review rounds count the two reviews
of behaviours before a build, and the architecture review of Task 5, as one round each. Idle gaps inside a run were not
looked for. Tokens are not recorded.

**The two calibration rows of checkers plan Task 7**, beside the 2.11 the plan used:

| Ratio | Measured | Priced by the plan | Result | Grade |
|---|---|---|---|---|
| Checkers, cuts L and N only | 502.8 min | 6.5 h = 390 min | **1.29** | `measured` |
| Checkers, component work only | 355.0 min | 2.5 h = 150 min | **2.37** | `measured` |
| The ratio the plan used: pooled, waves 1 and 2 | 3963.4 min | 1,875 min | 2.11 | `reconstructed` |

**Read both as lower bounds**, for two reasons:

- **The coordinator wrote folds itself, and they are no agent run.** Task 6's are commits `ebdbb7567` (round 1, 07:01),
  `b7bc1af61` (round 2, 07:10) and `92cfad437` (round 3, 07:19); round 4 folded nothing. Folds of Tasks 3, 4 and 5, and
  the two answers to red sweep shards on PR #817 (`fc4935557`, 11:36, and `3da6dcbf8`, 11:58), are the coordinator's
  too. How long each took: not recorded.
- **Task 7's own run is not in the rows**, because it was not over when this was written, while its 0.4 h is in the 2.5 h
  priced.

**What the rows hold and leave out.** The third join review also read the merges of backlog #1096 and backlog #1100 to
backlog #1102, and the fourth read the two answers to the red shards; both are counted whole. The builds, folds and
reviews of backlog #1096 and backlog #1100, which shipped in PR #817 as well, are not this plan's and have no row. Task 3's
third review first cited its verdict file, which holds no times (28.0 minutes, `reconstructed`); it now cites its
transcript (27.8 minutes, `measured`).

## Wave 4 (goal tree)

Plan `docs/superpowers/plans/2026-12-29-explain-plugin-wave-4.md`, Tasks 1–14; same rules as wave 2's section.
Times are read from the harness records, not typed live. Row is the plan's pricing row: its task number.

Coordinating session: `a2fd8c88-9b51-48f3-a7c3-f3cb8fc73c0c`.

⚠ The Mac was asleep from 09:33 to 10:58 on 2026-12-30 (`pmset -g log`), except for one minute. The measured minutes of a run that
spans that time (Task 3 build, Task 6 r1 fold, Task 11 r1 fold) each include about 85 minutes in which nothing ran, about 255 in all.

| Run | Task | Kind | Cites (agent id or review id) | Start | End | Row |
|---|---|---|---|---|---|---|
| Task 1 build | 1 | build | `abuild-w4-t1-568113b2d88bd9f8` | 2026-12-30 02:18 | 2026-12-30 02:40 | task 1 |
| Task 1 r1 review, Claude | 1 | review | `arev-w4-t1-r1-45802ad87b7675ba` | 2026-12-30 02:42 | 2026-12-30 02:54 | task 1 |
| Task 1 r1 review, Codex | 1 | review | `explain-w4-task1-r1-codex` | 2026-12-30 02:42 | 2026-12-30 02:48 | task 1 |
| Task 1 r2 review, Codex | 1 | review | `explain-w4-task1-r2-codex` | 2026-12-30 02:59 | 2026-12-30 03:01 | task 1 |
| Task 2 behaviours review, Codex | 2 | review | `explain-w4-task2-behaviours-r1-codex` | 2026-12-30 03:15 | 2026-12-30 03:18 | task 2 |
| Task 2 build | 2 | build | `abuild-w4-t2-18f1d35f221ce3a6` | 2026-12-30 03:21 | 2026-12-30 04:09 | task 2 |
| Task 2 r1 review, Codex | 2 | review | `explain-w4-task2-r1-codex` | 2026-12-30 04:09 | 2026-12-30 04:16 | task 2 |
| Task 2 r1 review, Claude | 2 | review | `arev-w4-t2-r1-0f68ae6673ee9a8b` | 2026-12-30 04:10 | 2026-12-30 04:37 | task 2 |
| Task 2 r1 fold | 2 | fold | `afold-w4-t2-r1-ee4f15998cf0a08b` | 2026-12-30 04:38 | 2026-12-30 04:59 | task 2 |
| Task 2 r2 review, Codex | 2 | review | `explain-w4-task2-r2-codex` | 2026-12-30 05:00 | 2026-12-30 05:02 | task 2 |
| Task 3 behaviours review, Codex | 3 | review | `explain-w4-task3-behaviours-r1-codex` | 2026-12-30 05:26 | 2026-12-30 05:32 | task 3 |
| Task 3 build | 3 | build | `abuild-w4-t3-0920367550abb7c6` | 2026-12-30 08:17 | 2026-12-30 11:21 | task 3 |
| Task 3 r1 review, Claude | 3 | review | `arev-w4-t3-r1-c80cb3bbaba76347` | 2026-12-30 11:29 | 2026-12-30 11:49 | task 3 |
| Task 3 r1 review, Codex | 3 | review | `explain-w4-task3-r1-codex` | 2026-12-30 11:29 | 2026-12-30 11:32 | task 3 |
| Task 3 r1 fold | 3 | fold | `afold-w4-t3-r1-c91cbd4e6d475bb6` | 2026-12-30 11:53 | 2026-12-30 12:25 | task 3 |
| Task 3 r2 review, Codex | 3 | review | `explain-w4-task3-r2-codex` | 2026-12-30 12:28 | 2026-12-30 12:33 | task 3 |
| Task 3 r3 review, Codex | 3 | review | `explain-w4-task3-r3-codex` | 2026-12-30 12:48 | 2026-12-30 12:54 | task 3 |
| Task 2 r3 review, Claude | 2 | review | `arev-w4-t2-r3-770d83dbf6159453` | 2026-12-30 13:43 | 2026-12-30 13:56 | task 2 |
| Task 4 behaviours review, Codex | 4 | review | `explain-w4-task4-behaviours-r1-codex` | 2026-12-30 08:23 | 2026-12-30 08:26 | task 4 |
| Task 8 behaviours review, Codex | 8 | review | `explain-w4-task8-behaviours-r1-codex` | 2026-12-30 10:58 | 2026-12-30 11:02 | task 8 |
| Task 8 plan correction | 8 | review | `aplan-w4-t8-2736fda3de1a38d4` | 2026-12-30 11:03 | 2026-12-30 11:16 | task 8 |
| Task 4 build | 4 | build | `a7a11253395f9482f` | 2026-12-30 16:46 | 2026-12-30 17:56 | task 4 |
| Task 4 r1 review, Claude | 4 | review | `a0954100505d1e2c3` | 2026-12-30 18:01 | 2026-12-30 18:23 | task 4 |
| Task 4 r1 review, Codex | 4 | review | `explain-w4-task4-r1-codex` | 2026-12-30 18:01 | 2026-12-30 18:05 | task 4 |
| Task 4 r1 fold | 4 | fold | `a5a0d52da68b00c41` | 2026-12-30 18:26 | 2026-12-30 19:06 | task 4 |
| Task 4 r2 review, Codex | 4 | review | `explain-w4-task4-r2-codex` | 2026-12-30 19:14 | 2026-12-30 19:19 | task 4 |
| Task 4 r3 review, Claude | 4 | review | `a6e42499d0ee1e21d` | 2026-12-30 19:33 | 2026-12-30 20:00 | task 4 |
| Task 5 build | 5 | build | `a6eeb0c333374c6fa` | 2026-12-30 16:46 | 2026-12-30 17:10 | task 5 |
| Task 5 r1 review, Claude | 5 | review | `a69f902271c0044d5` | 2026-12-30 17:11 | 2026-12-30 17:31 | task 5 |
| Task 5 r1 review, Codex | 5 | review | `explain-w4-task5-r1-codex` | 2026-12-30 17:11 | 2026-12-30 17:17 | task 5 |
| Task 5 r2 review, Codex | 5 | review | `explain-w4-task5-r2-codex` | 2026-12-30 17:56 | 2026-12-30 18:00 | task 5 |
| Task 5 r3 review, Claude | 5 | review | `afc729e3aa41d85be` | 2026-12-30 18:15 | 2026-12-30 18:30 | task 5 |
| Task 5 r4 review, Codex | 5 | review | `explain-w4-task5-r4-codex` | 2026-12-30 18:40 | 2026-12-30 18:44 | task 5 |
| Task 6 build | 6 | build | `abuild-w4-t6-b8d7c98e3608b96b` | 2026-12-30 08:30 | 2026-12-30 08:51 | task 6 |
| Task 6 r1 review, Claude | 6 | review | `arev-w4-t6-r1-6d1cef9f7aa9cc43` | 2026-12-30 09:02 | 2026-12-30 09:22 | task 6 |
| Task 6 r1 review, Codex | 6 | review | `explain-w4-task6-r1-codex` | 2026-12-30 09:02 | 2026-12-30 09:07 | task 6 |
| Task 6 r1 fold | 6 | fold | `afold-w4-t6-r1-0ac0046c531efc49` | 2026-12-30 09:24 | 2026-12-30 11:14 | task 6 |
| Task 6 r2 review, Codex | 6 | review | `explain-w4-task6-r2-codex` | 2026-12-30 11:14 | 2026-12-30 11:17 | task 6 |
| Task 6 r3 review, Codex | 6 | review | `explain-w4-task6-r3-codex` | 2026-12-30 11:27 | 2026-12-30 11:29 | task 6 |
| Task 7 build | 7 | build | `a1a7b2a43a126dd66` | 2026-12-30 17:11 | 2026-12-30 17:47 | task 7 |
| Task 7 r1 review, Claude | 7 | review | `a541754fd413ef926` | 2026-12-30 17:56 | 2026-12-30 18:15 | task 7 |
| Task 7 r1 review, Codex | 7 | review | `explain-w4-task7-r1-codex` | 2026-12-30 17:56 | 2026-12-30 17:59 | task 7 |
| Task 7 r1 fold | 7 | fold | `a9fe8246900ad7f74` | 2026-12-30 18:16 | 2026-12-30 19:05 | task 7 |
| Task 7 r2 review, Codex | 7 | review | `explain-w4-task7-r2-codex` | 2026-12-30 19:14 | 2026-12-30 19:18 | task 7 |
| Task 7 r3 review, Claude | 7 | review | `aa4b23ac87a614217` | 2026-12-30 19:33 | 2026-12-30 19:55 | task 7 |
| Task 8 build | 8 | build | `a73d8041062890e1c` | 2026-12-30 19:34 | 2026-12-30 21:31 | task 8 |
| Tasks 3-11 joined fold | 8 | fold | `abdaf760c2c10064c` | 2026-12-30 21:44 | 2026-12-30 22:21 | task 8 |
| Tasks 9 and 10 build | 9 | build | `a23b890030ceb3f57` | 2026-12-30 18:17 | 2026-12-30 19:06 | task 9 |
| Task 9 r1 review, Claude | 9 | review | `a2638aef193ee9895` | 2026-12-30 19:14 | 2026-12-30 19:27 | task 9 |
| Task 9 r1 review, Codex | 9 | review | `explain-w4-task9-r1-codex` | 2026-12-30 19:14 | 2026-12-30 19:16 | task 9 |
| Task 9 r1 fold | 9 | fold | `adacc26be55d80c0a` | 2026-12-30 19:34 | 2026-12-30 19:54 | task 9 |
| Task 9 r2 review, Codex | 9 | review | `explain-w4-task9-r2-codex` | 2026-12-30 19:56 | 2026-12-30 20:02 | task 9 |
| Task 9 r3 review, Claude | 9 | review | `af6c86ff427608c87` | 2026-12-30 20:04 | 2026-12-30 20:12 | task 9 |
| Task 9 r3 fold | 9 | fold | `a593cd23496c6280c` | 2026-12-30 20:13 | 2026-12-30 20:35 | task 9 |
| Task 9 r4 review, Codex | 9 | review | `explain-w4-task9-r4-codex` | 2026-12-30 20:39 | 2026-12-30 20:41 | task 9 |
| Task 11 build | 11 | build | `abuild-w4-t11-451d248161d57abb` | 2026-12-30 08:30 | 2026-12-30 08:47 | task 11 |
| Task 11 r1 review, Claude | 11 | review | `arev-w4-t11-r1-0c5a1ac8dcd7f5be` | 2026-12-30 08:59 | 2026-12-30 09:11 | task 11 |
| Task 11 r1 review, Codex | 11 | review | `explain-w4-task11-r1-codex` | 2026-12-30 09:00 | 2026-12-30 09:03 | task 11 |
| Task 11 r1 fold | 11 | fold | `afold-w4-t11-r1-97e2b53e582d6440` | 2026-12-30 09:12 | 2026-12-30 11:02 | task 11 |
| Task 11 r2 review, Codex | 11 | review | `explain-w4-task11-r2-codex` | 2026-12-30 11:04 | 2026-12-30 11:07 | task 11 |
| Task 11 r2 fold | 11 | fold | `afold-w4-t11-r2-7d06a5163355b717` | 2026-12-30 11:08 | 2026-12-30 11:18 | task 11 |
| Task 11 r3 review, Claude | 11 | review | `arev-w4-t11-r3-f6e3c344f9046069` | 2026-12-30 11:29 | 2026-12-30 11:35 | task 11 |
| Task 11 architecture review | 11 | review | `aarch-w4-t11-75190d42f53a3495` | 2026-12-30 11:38 | 2026-12-30 11:55 | task 11 |
| Task 3-11 joined r1 review, Claude | 8 | review | `a3102bca3e8859413` | 2026-12-30 22:38 | 2026-12-30 23:00 | task 8 |
| Task 3-11 joined r1 review, Codex | 8 | review | `explain-w4-joined-r1-codex` | 2026-12-30 22:38 | 2026-12-30 22:41 | task 8 |
| Task 3-11 joined r2 review, Codex | 8 | review | `explain-w4-joined-r2-codex` | 2026-12-30 23:12 | 2026-12-30 23:17 | task 8 |
| Task 3-11 joined r3 review, Claude | 8 | review | `arev-w4-joined-r3-3ce95ca1d903e87a` | 2026-12-30 23:37 | 2026-12-31 00:12 | task 8 |
| Task 3-11 joined r4 review, Codex | 8 | review | `explain-w4-joined-r4-codex` | 2026-12-31 00:22 | 2026-12-31 00:24 | task 8 |
| Task 3-11 joined architecture review of the branch lookup | 8 | review | `aarch-w4-lookup-f30a49215886f26f` | 2026-12-31 00:25 | 2026-12-31 00:33 | task 8 |
| Task 3-11 joined r5 review, Claude | 8 | review | `arev-w4-joined-r5-c0b1aa43d9e4c62b` | 2026-12-31 00:41 | 2026-12-31 01:44 | task 8 |
| Task 3-12 joined r6 review, Codex | 8 | review | `explain-w4-joined-r6-codex` | 2026-12-31 02:20 | 2026-12-31 02:25 | task 8 |
| Task 3-12 joined r7 review, Codex | 8 | review | `explain-w4-joined-r7-codex` | 2026-12-31 05:13 | 2026-12-31 05:23 | task 8 |
| Task 3-12 joined r8 review, Codex | 8 | review | `explain-w4-joined-r8-codex` | 2026-12-31 05:58 | 2026-12-31 06:05 | task 8 |
| Task 12 build | 12 | build | `abuild-w4-t12-3fd2df47de21576f` | 2026-12-31 00:05 | 2026-12-31 00:28 | task 12 |
| Task 12 r1 review, Claude | 12 | review | `arev-w4-t12-r1-d25bb2571f88fd64` | 2026-12-31 00:28 | 2026-12-31 00:43 | task 12 |
| Task 12 r1 review, Codex | 12 | review | `explain-w4-task12-r1-codex` | 2026-12-31 00:29 | 2026-12-31 00:34 | task 12 |
| Task 12 r2 review, Codex | 12 | review | `explain-w4-task12-r2-codex` | 2026-12-31 00:50 | 2026-12-31 00:59 | task 12 |
| Task 12 r3 review, Claude | 12 | review | `arev-w4-t12-r3-2b82b59c18b6f11b` | 2026-12-31 01:14 | 2026-12-31 01:38 | task 12 |
| Task 12 architecture review | 12 | review | `aarch-w4-conventions-0a9be47a4588d8b0` | 2026-12-31 01:45 | 2026-12-31 01:51 | task 12 |
| Task 13 build | 13 | build | `abuild-w4-t13-9f1efc6027487ee5` | 2026-12-31 01:59 | 2026-12-31 03:37 | task 13 |
| Task 13 r1 review, Claude | 13 | review | `arev-w4-t13-r1-f6a869b303bdb07c` | 2026-12-31 03:49 | 2026-12-31 04:13 | task 13 |
| Task 13 r1 review, Codex | 13 | review | `explain-w4-task13-r1-codex` | 2026-12-31 03:50 | 2026-12-31 04:00 | task 13 |
| Task 13 r1 fold | 13 | fold | `afold-w4-t13-r1-724d5a0623e108e8` | 2026-12-31 04:14 | 2026-12-31 05:59 | task 13 |
| Task 13 r2 review, Codex | 13 | review | `explain-w4-task13-r2-codex` | 2026-12-31 06:15 | 2026-12-31 06:18 | task 13 |
| Task 13 r3 review, Claude | 13 | review | `arev-t13-r3-553c9c5fd45cb98b` | 2026-12-31 06:53 | 2026-12-31 07:32 | task 13 |
| Task 13 r4 review, Codex | 13 | review | `explain-w4-task13-r4-codex` | 2026-12-31 07:37 | 2026-12-31 07:45 | task 13 |

| Row | Tasks | Runs | Measured minutes | Reconstructed minutes | Elapsed (labelled, not used) |
|---|---|---|---|---|---|
| The whole wave | 1 to 13 | 86 (12 builds, 11 folds, 63 reviews) | 1951.9 (86 runs) | 0 | 12-30 02:18 → 12-31 07:45 |

The minutes are the checker's, from `python3 scripts/check-spend-log.py --wave "Wave 4 (goal tree)" --no-descriptions
--coordinator explain-w4`: 86 run lines, 0 refusals, exit code 0. They are 32.5 hours. Tokens are not recorded.

| Ratio | Measured | Argued | Result | Grade |
|---|---|---|---|---|
| Against the plan's hours | 1951.9 min | 19.20 h = 1,152 min | **1.69** | `measured` |
| Against the spec's hours | 1951.9 min | 15.0 h = 900 min | 2.17 | `measured` |
| The two ratios the plan used | | | 1.67 and 2.11 | |

The plan priced 32 to 41 hours, and the spec 25 to 32.

**Both are sums of recorded run times, not hours of work.** They count the sleep of the Mac in three runs, about 255 minutes:
without it the sum is 1,696.9 minutes, 28.3 hours, 1.47 times the plan's hours. And they leave work out. What the rows leave out:

- **Task 14** has no line: its run was not over when this was written. Its 0.15 h is in the 19.20.
- **Task 10** has no line of its own. It was built with Task 9, and the joint run is in Task 9's minutes.
- **The joint review rounds of PR #834** (`w4-t13-and-defects-r1` to `-r8`) and their folds have no line. They read
  Task 13 together with twenty-one other small repairs and the CI-capacity hook.
- **What the coordinating session did itself**, folds included, is no agent run: not recorded.

The joined reviews of Tasks 3 to 12 are counted whole under Task 8. The lines of rounds 6 to 8 were added with this
summary, from the times in their verdict files.

## Wave 5 (goals page)

Plan `docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md`, Tasks 1–7; same rules as wave 2's section.
Times are read from the harness records, not typed live. Row is the plan's pricing row: its task number.

Coordinating session: `bcea923d-6296-4809-b143-f4fea45866ab`.

| Run | Task | Kind | Cites (agent id or review id) | Start | End | Row |
|---|---|---|---|---|---|---|
| Task 1 build | 1 | build | `abuild-w5-t1-aba6323d5136fb2d` | 2027-01-01 14:14 | 2027-01-01 15:30 | task 1 |
| Task 1 r1 review, Codex | 1 | review | `explain-w5-t1-r1-codex` | 2027-01-01 15:37 | 2027-01-01 15:42 | task 1 |
| Task 1 r1 review, Claude | 1 | review | `arev-w5-t1-r1-abc89ea26d7eb266` | 2027-01-01 15:37 | 2027-01-01 16:04 | task 1 |
| Task 1 r1 fold | 1 | fold | `afold-w5-t1-r1-483c918a2ac01f6e` | 2027-01-01 16:37 | 2027-01-01 16:55 | task 1 |
| Task 2 build | 2 | build | `abuild-w5-t2-2d571725d7e92793` | 2027-01-01 17:47 | 2027-01-01 19:54 | task 2 |
| Task 2 r1 review, Codex | 2 | review | `explain-w5-task2-r1-codex` | 2027-01-01 20:09 | 2027-01-01 20:15 | task 2 |
| Task 2 r1 review, Claude | 2 | review | `arev-w5-t2-r1-116d1314af8f0310` | 2027-01-01 20:09 | 2027-01-01 20:46 | task 2 |
| Task 2 r1 fold | 2 | fold | `afold-w5-t2-r1-e5253544db028bff` | 2027-01-01 20:48 | 2027-01-01 21:09 | task 2 |
| Task 2 r2 review, Codex | 2 | review | `explain-w5-task2-r2-codex` | 2027-01-01 21:42 | 2027-01-01 21:48 | task 2 |
| Task 2 r2 fold | 2 | fold | `afold-w5-t2-r2-53a735e6c75df3d9` | 2027-01-01 21:52 | 2027-01-01 21:57 | task 2 |
| Task 2 r3 review, Claude | 2 | review | `arev-w5-t2-r3-f6cb964136e911e3` | 2027-01-01 22:08 | 2027-01-01 22:43 | task 2 |
| Task 2 architecture review of the page writer | 2 | review | `aarch-page-writer-e111a19224d7d40b` | 2027-01-01 22:47 | 2027-01-01 23:02 | task 2 |
| Task 3 build | 3 | build | `abuild-w5-t3-19f893de34b59660` | 2027-01-01 22:47 | 2027-01-02 01:12 | task 3 |
| Task 2 page writer build | 2 | build | `abuild-w5-writer-b-e9f121f2b82a7019` | 2027-01-02 01:21 | 2027-01-02 01:32 | task 2 |
| Task 3 r1 review, Codex | 3 | review | `explain-w5-task3-r1-codex` | 2027-01-02 01:34 | 2027-01-02 01:44 | task 3 |
| Task 3 r1 review, Claude | 3 | review | `arev-w5-t3-r1-657c09605f18ea18` | 2027-01-02 01:34 | 2027-01-02 02:08 | task 3 |
| Task 3 r1 fold | 3 | fold | `afold-w5-t3-r1-1737a8db8b50da7e` | 2027-01-02 02:11 | 2027-01-02 02:51 | task 3 |
