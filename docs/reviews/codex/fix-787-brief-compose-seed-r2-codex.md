<!-- codex-review: model=gpt-6.1-terra -->

### X2-M1 — FIFO seed files hang the self-test

**Severity:** Medium  
**BLOCKER:** no  
**Caused by this branch:** no; f80fc68e behaves the same.  
**Location:** [scripts/brief-compose.py:900](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-787-brief-compose-seed/scripts/brief-compose.py:900)

Replacing either the seed fragment or seed page with a FIFO in the scratch checkout caused `--self-test` to remain blocked until the 15-second timeout. Neither case reached a red report or ran the remaining cases. Both inputs also timed out at f80fc68e.

**Fix:** Refuse non-regular seed inputs before opening them, including at the other self-test paths that read the seed page, and report the affected path as a failed case.

### Commands run

- `python3 scripts/brief-compose.py --self-test` — exit 0; 313/313 passed.
- `python3.12 scripts/brief-compose.py --self-test` — exit 0; 313/313 passed.
- Scratch mutation harness — applied each of the ten new mutations individually; all ten exited red at their named case.
- Scratch seed-input harness — missing, unreadable, invalid UTF-8, directory, empty, dangling link, link loop, 10 MB file, and invalid tags for each seed input exited red and completed. Both FIFO inputs timed out after 15 seconds.
- Base-commit FIFO comparison — both inputs timed out after 10 seconds.
- Scratch link probes — linked `docs` and linked `docs/explainers` were refused from the project top directory; composition succeeded through each link from a subdirectory and with another root.
- Scratch source-repository gate probe — exit 4; 308/308 passed, with four cases marked NOT RUN.
- Scratch base/branch comparisons — one ordinary compose and one `--reship-seed` invocation had identical exit codes, messages, and output bytes.
- In-process self-test — exit 0; `REPO` and `extract_tray` were restored to their original objects. Inspection of reused outputs found their success checks also require a successful return code.
- `git status --short` — clean. The scratch checkout and review scripts were deleted.

## Loosening answers
LOOSENING-CHECK 69cbec3b63d0: not a loosening
LOOSENING-CHECK be9f7eea1822: not a loosening
LOOSENING-CHECK c121c404dc1d: not a loosening
LOOSENING-CHECK ca2995261953: not a loosening
VERDICT: NOT CONVERGED
