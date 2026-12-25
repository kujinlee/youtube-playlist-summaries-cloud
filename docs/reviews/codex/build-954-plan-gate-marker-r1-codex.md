<!-- codex-review: model=gpt-6.1-terra -->

- **CX-1 — BLOCKER — [check-plan-gate-marker.py:129](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-954-plan-gate-marker/scripts/check-plan-gate-marker.py:129), `recorded_verdict`.** A valid coordinator record titled `# Round 1 — CONVERGED on the spec only` is accepted as convergence of the plan. In a scratch Git repository with that record and a cited plan, the checker returned `FINISHED` and the implementation hook exited 0. The title expressly limits the verdict; the gate should refuse until the plan itself has converged. The same parser also accepts `# CONVERGED — round 3 owed` and a `# CONVERGED` line inside a code fence in direct probes.

- **CX-2 — BLOCKER — [check-plan-gate.sh:34](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-954-plan-gate-marker/.claude/hooks/check-plan-gate.sh:34), marker serialization; [check-plan-gate-marker.py:85](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-954-plan-gate-marker/scripts/check-plan-gate-marker.py:85), `marked_plans`.** I wrote an unreviewed plan whose filename was the full path of an already finished plan followed by a newline and `unreviewed.md`. The write hook put the name across two marker lines. The checker treated the first line as the finished plan and ignored the remainder; the implementation hook exited 0. It should refuse or encode the filename unambiguously.

- **CX-3 — MAJOR — [check-plan-gate-marker.py:320](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-954-plan-gate-marker/scripts/check-plan-gate-marker.py:320), `gather` and order check.** For backlog #954’s actual example, `2026-12-12-explainer-subject-backlinks.md`, the checker exits 1 because the plan changed on `origin/master` after coordinator round 4 was added. That may be a defensible conservative rule, but it means the stated backlog acceptance condition—a converged, merged plan must not keep refusing—is still unmet for the incident that motivated the change. The refusal’s instruction that titling and merging the coordinator record opens the gate does not explain this case; it requires another review or a manual removal after checking.

- **CX-4 — MINOR — [check-plan-gate-marker.py:306](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-954-plan-gate-marker/scripts/check-plan-gate-marker.py:306), `gather`.** In a scratch repository, replacing the reviewed regular plan file with a symlink to identical bytes, or changing its executable mode, still produced hook exit 0. CRLF conversion produced exit 2. The implementation compares contents, not Git file type or mode, so descriptions of the plan being “merged unchanged” overstate what is verified.

## Held

The required self-test ran with a temporary `HOME`: **56/56 passed**. The scratch checks also found that an empty marker, a marker without a `plan:` line, and a marker containing only an indented `plan:` line returned 1; a valid CRLF marker and a valid marker without a final newline returned 0. A valid plan line followed by an indented second plan line returned 0. A directory passed directly to the checker returned 1.

On this checkout, checker timings for markers naming 1, 5, 20, and 112 plans were respectively **0.66, 1.35, 4.44, and 23.64 seconds**. The 112-plan run reported **2 finished**, matching the builder’s count. Because entries accumulate, old plans that the checker cannot prove finished continue to block later dispatches until the marker is removed or their evidence changes.

With `python3` missing from `PATH`, the scratch hook exited 0 during its payload classification. That behavior predates this change. The suite covers missing and crashing checker scripts, linked worktrees, review-agent dispatch, newer rounds, and several other cases, but those suite results do not replace all the independent attacks requested.

## Not checked

I did not complete the requested six independent mutants, concurrent writer race, full filename and review-subject matrix, all hook output variants, or a live harness timeout experiment. The settings entry does not specify its own timeout, and I did not establish from an authoritative local source whether the harness allows or blocks when its default timeout expires. I also did not independently verify every changed documentation and sweep-cost sentence. These gaps limit this review.

## Loosening answers
LOOSENING-CHECK 87d62672d29a: finding: an implementation dispatch with a marker still present now passes when the checker reports all named plans finished; previously the marker had to be removed
VERDICT: NOT CONVERGED
