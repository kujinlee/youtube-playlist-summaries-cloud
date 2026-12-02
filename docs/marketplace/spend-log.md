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

⚠ **RECONSTRUCTED AFTER THE FACT, NOT TIMED LIVE.** No run log was kept while Tasks 1–10 ran, so each line's Start
and End are the first and last timestamped records of the run's own transcript, read back on 2026-12-01 and shown in
local time to the minute: a subagent's `subagents/agent-*.jsonl` in the coordinating session's Claude Code project
folder, or a Codex review's `~/.codex/sessions/.../rollout-*.jsonl`. These files live on the machine that ran the
work, not in this repository; the Source column names each one. Minutes are End − Start of those truncated clock
times. Two bounds: a run's transcript can include idle time it spent waiting, and **the coordinator's own time
between runs is not recorded** in any line. A Codex line is paired with its round by order of start time in the
task's worktree, an inference; the filed review in `docs/reviews/codex/` names the round.

| Run | Task | Kind (build / fold / review) | Start | End | Minutes | Source |
|---|---|---|---|---|---|---|
| Task 2 build | 2 | build | 11-30 04:26 | 11-30 05:47 | 81 | subagent transcript `agent-aw1-task2-build-bd` |
| Task 2 behaviours review, Codex | 2 | review | 11-30 04:31 | 11-30 04:31 | 0 | Codex session `rollout-2026-11-30T04-31-09-01a22c70` |
| Task 2 r1 review, Claude | 2 | review | 11-30 05:48 | 11-30 06:03 | 15 | subagent transcript `agent-aw1t2-r1-claude-33` |
| Task 2 r1 review, Codex | 2 | review | 11-30 05:48 | 11-30 05:51 | 3 | Codex session `rollout-2026-11-30T05-48-18-01a22cb6` |
| Task 2 r1 fold | 2 | fold | 11-30 06:04 | 11-30 06:39 | 35 | subagent transcript `agent-aw1t2-r1-fold-0856` |
| Task 2 r2 review, Claude | 2 | review | 11-30 06:40 | 11-30 06:53 | 13 | subagent transcript `agent-aw1t2-r2-claude-27` |
| Task 2 r2 fold | 2 | fold | 11-30 06:54 | 11-30 07:05 | 11 | subagent transcript `agent-aw1t2-r2-fold-de9f` |
| Task 2 r3 review, Codex | 2 | review | 11-30 07:12 | 11-30 07:16 | 4 | Codex session `rollout-2026-11-30T07-12-17-01a22d03` |
| Task 3 behaviours review, Codex | 3 | review | 11-30 08:51 | 11-30 08:51 | 0 | Codex session `rollout-2026-11-30T08-51-17-01a22d5e` |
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

| Row | Tasks | Runs | Summed minutes | Review rounds | Elapsed (labelled, not used) |
|---|---|---|---|---|---|
| Cuts A and D | 2–5 | 31 | 579 (9.65 h) | 12 | 11-30 04:26 → 12-01 08:38 |

**Cuts A and D** covers cut A (Tasks 2, 3 and 4: the serve copy, registration, and the three Refresh states) and cut
D (Task 5: the regen hook's cases ship with the hook). Its review rounds count each task's numbered rounds once (Task
2: 3, Task 3: 3, Task 4: 2, Task 5: 4); a round with both halves is one round, and a behaviours-table review before
the build is a run but not a round. **There is no argued figure to compare it with:** the spec priced the eight
components, not the cuts, so this row is a measurement and nothing more. Cut C moved to wave 4 (spec §8 Q2) and has
no runs here. The elapsed span includes the night between 11-30 and 12-01 and is not used as a cost.
