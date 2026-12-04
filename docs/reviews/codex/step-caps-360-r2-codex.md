<!-- codex-review: model=gpt-6.1-terra -->

**VERDICT: NOT CONVERGED**

**Medium — The self-test-counts cap does not ensure the hung suite is named.** [.github/workflows/ci.yml:817](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/step-caps-360/.github/workflows/ci.yml:817) claims that 600 seconds plus the normal run leaves the message reachable. The per-suite bound is real: [check-selftest-counts.py:469](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/step-caps-360/scripts/check-selftest-counts.py:469) sets `timeout: float = 600`, and [line 584](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/step-caps-360/scripts/check-selftest-counts.py:584) constructs `"{name}: --self-test did not finish. NOT CHECKED."` But the pool waits for **all** futures before returning ([line 563](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/step-caps-360/scripts/check-selftest-counts.py:563)); `main` calls `report` only after the audit returns ([line 793](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/step-caps-360/scripts/check-selftest-counts.py:793)). In the normal CI path it prints no progress or timeout name during the run. A late-starting hang, or multiple hangs combined with delayed work, can therefore put the final report past 900 seconds; a cap kill leaves the name unprinted. The 292-second normal maximum is an observation, not a bound on the remaining work.

**Medium — The explain cap does not guarantee every hung child is named.** [.github/workflows/ci.yml:975](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/step-caps-360/.github/workflows/ci.yml:975) makes the same guarantee using one 240-second timeout. [check-explain-wave1.py:497](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/step-caps-360/scripts/check-explain-wave1.py:497) does pass `timeout=240`; [line 215](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/step-caps-360/scripts/check-explain-wave1.py:215) raises ``NotRun(f"`{' '.join(argv)}` did not finish within {timeout} s")``. Targets run sequentially, and each result is printed and flushed ([line 636](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/step-caps-360/scripts/check-explain-wave1.py:636)). Two hung suite targets can consume 480 seconds: the first name can print, but the six-minute step cap can kill the second before its timeout message. A single child starting after 120 seconds likewise can miss the cap.

**Medium — Row 360 repeats the unsupported guarantee.** [docs/backlog.md:350](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/step-caps-360/docs/backlog.md:350) says the caps ensure “the hung item stays named.” The two cases above refute that statement. Its **BUILT, FALSIFIER NOT RUN** status and job-deadline residue accurately state the outstanding live verification and the 30-minute job limit.

Rows [#800 and #801](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/step-caps-360/docs/backlog.md:772) describe plausible outstanding work. In particular, `sweep_limit_pin` counts timeout keys only within the sweep job and requires exactly one ([check-plan-code.py:1415](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/step-caps-360/scripts/check-plan-code.py:1415)). Row #800’s growth figures are historical claims; this review did not independently establish the daily growth rate.

I measured the latest **35 completed workflow runs with completed `verify` jobs**, created December 2 05:55 through December 3 08:28 UTC, using `gh run list` and the Actions jobs API. Completed-step maxima, in workflow order, were **13, 9, 1, 14, 11, 29, 292, 153, and 112 seconds** for checkout, Node setup, Python setup, install, typecheck, unit tests, self-test counts, shipping-sets, and explain respectively. Their caps are **240, 240, 240, 240, 240, 240, 900, 360, and 360 seconds**. Every cap exceeds its sampled maximum; **none is under twice its sampled maximum**. This sample does not independently verify the fold’s full 159-job window.

| Check | rc | Result |
|---|---:|---|
| `check-plan-code.py --self-test` | 0 | 508/508 |
| `sweep-costs.py --self-test` | 0 | 65/65 |
| `check-merge-ready.py --self-test` | 0 | 463/463 |
| `ci-durations.py --self-test` | 0 | 93/93 |
| `batch-ci.py --self-test` | 0 | 185/185 |
| `compaction-state.py --self-test` | 0 | 129/129 |
| `check-docs.py` | 0 | Passed |
| `gen-backlog-page.py --self-test` | 0 | 253/253 |
| `check-features.py` | 0 | Passed |
| YAML parse via `js-yaml` | 0 | Passed |

**NOT RUN:** the live `sleep 3600` falsifier; real-duration multi-hang and late-start experiments. The timeout findings above follow from the cited control flow. No repository files were changed and no GitHub writes were made.

VERDICT: NOT CONVERGED
