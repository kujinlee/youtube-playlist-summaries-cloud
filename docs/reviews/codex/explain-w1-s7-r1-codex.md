<!-- codex-review: model=gpt-6.1-terra -->

**Findings**

- **High — The calibration rows do not meet the required timing standard.** [spend-log.md:17](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w1-s7/docs/marketplace/spend-log.md:17) says the times were reconstructed from transcript timestamps, can include idle time, and pair Codex runs to rounds by inference. Task 7 requires clock times taken from `date`; these are estimates of run durations. Three lines also have End equal to Start, including [Task 2’s behaviours review:29](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w1-s7/docs/marketplace/spend-log.md:29), contrary to the explicit End-after-Start criterion. **Reproduction:** parsed all 66 run lines and compared their timestamp strings; three have equal endpoints. The rows sum to 579 and 850 minutes, and the stated 850/285 = 2.98 and 850/525 = 1.62 ratios are arithmetically correct, but their numerator remains reconstructed.

- **High — Acceptance crashes on an unmet source-tree precondition instead of reporting CANNOT RUN.** [check-explain-wave1.py:173](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w1-s7/scripts/check-explain-wave1.py:173) calls `component_files`, whose `CannotRun` from `tracked()` is not caught by `wave1_tree` or `acceptance`. **Reproduction:** in the fresh `git archive HEAD` copy, ran `python3 scripts/check-explain-wave1.py --acceptance --world "$(mktemp -d)"` before initializing Git. It exited **1** with a traceback ending `CannotRun: git ls-files ... fatal: not a git repository`, rather than rc 2 and CANNOT RUN.

- **Medium — The steering page does not recompose byte-identically.** [publishable-components.html:201](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w1-s7/docs/explainers/2026-11-23-brief-publishable-components.html:201) embeds generation time and Git state. **Reproduction:** composed the fragment with its title, slug, existing page as source and a temporary output; `cmp` returned 1. The diff changed the generated timestamp and revision. The literal requested `python3 scripts/brief-compose.py` also exits 2 because `--content` and `--slug` are required. The fragment does add the measured grade, and its diff leaves other wave rows unchanged.

- **Medium — The roadmap ticks completion while the calibration requirement remains unmet.** [roadmap-to-launch.md:2462](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w1-s7/docs/roadmap-to-launch.md:2462) marks wave 1 and S7 complete, including a “measured” component row. The reconstructed timing and equal endpoints above fail the plan’s stated conditions for Tasks 7 and 12.

**Verification**

| Check or experiment | Result |
|---|---:|
| `check-explain-wave1.py --self-test` | 0 — 126/126 |
| `check-fixture-variation.py` | 0 |
| `check-docs.py` | 0 |
| `gen-backlog-page.py --self-test` | 0 — 253/253 |
| Remove `and not said` from the step-1 acceptance predicate, then run self-test | 1 — 125/126; the named NOT RUN case went red |
| Acceptance from uninitialized archive | 1 — traceback; expected CANNOT RUN, rc 2 |
| Bare `brief-compose.py` | 2 — required arguments missing |
| Compose with explicit arguments, then `cmp` | 1 — generation metadata differs |

The implementation uses one `mkt_isolate` world and calls `build_world`, `preflight`, then writes the repository in the planned order. The mutation above demonstrates coverage of one step-1 clause; it does not establish that every named step detects every broken condition.

**NOT RUN / not established:** The initialized-copy live acceptance run did not finish during this review, so I did not independently verify the recorded output against commit `096eb8ef` or establish that the record was generated rather than typed. I did not independently locate every external transcript or prove that every Task 2–5 run has a line. The source-tree precondition experiment and static inspection do not exhaust all acceptance preconditions.

VERDICT: NOT CONVERGED
