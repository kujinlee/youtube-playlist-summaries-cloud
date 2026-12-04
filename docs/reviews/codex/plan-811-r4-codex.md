<!-- codex-review: model=gpt-6.1-terra -->

**1. BLOCKER — an in-flight rerun can disappear behind 100 newer completed runs**

[Task 2, row 5](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-811/docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md:340); **fix_induced: yes**, from round-3 C5’s filtered 100-run query and its truncation rule.

The plan treats a 100-row response as incomplete only when the last returned run is not completed. An older CI run can be rerun while 100 newer CI runs remain completed. If the rerun retains its original creation ordering, the query can return those 100 completed rows and omit the in-flight rerun. The gate then sees zero heavy runs and admits another start.

This is broader than the stated old-rerun reservation-matching bound at [Task 4](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-811/docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md:552): it affects the capacity count itself. The spec requires counting “a re-run … while it runs” and says incomplete visibility must not silently pass ([spec §5.2](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-811/docs/superpowers/specs/2026-12-03-concurrency-control-design.md:531), [§5.4](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-811/docs/superpowers/specs/2026-12-03-concurrency-control-design.md:634)).

**Fix:** Query all relevant in-flight statuses independently of creation age, with pagination and an explicit truncation failure. Add a fixture with 100 newer completed CI runs and an older in-flight rerun; the gate must refuse or return CANNOT RUN.

**2. BLOCKER — an `env` option hides a CI-starting outer command**

[Task 3, steps 3–5](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-811/docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md:381); **fix_induced: no**.

The parser skips `env` and its `NAME=value` words, but does not specify handling `env` options. For `env -u FOO gh pr create --fill`, the remaining argv starts with `-u`, so step 5 positively classifies the segment as no start. The command can create a pull request and start CI at the limit without querying capacity. The spec requires `gh pr create` to be counted and refused at the limit ([spec §5.1](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-811/docs/superpowers/specs/2026-12-03-concurrency-control-design.md:483)).

**Fix:** Parse supported `env` options and their operands before classifying the command; treat an unrecognized or malformed wrapper as doubt when it can contain a start. Add an at-limit wrapper-level test for `env -u FOO gh pr create --fill` and a mutation that removes option handling.

| Executed check | rc |
|---|---:|
| Fenced Python interface block | 0 |
| Both fenced JSON blocks parsed | 0 |
| Fenced YAML block parsed | 0 |
| `check-docs.py` | 0 |
| `check-anchors.py` | 0 |
| `check-plan-file-tags.py` | 0 |
| `check-reference-namespace.py --base origin/master` | 0 |
| `check-doc-citations.py --base origin/master` | 0 |

**NOT RUN:** GitHub probes and live workflow observations; Claude hook-channel measurement; implementation self-tests and mutations, because the planned implementation does not yet exist. The two findings above follow from the written plan rather than execution of an implementation.

VERDICT: NOT CONVERGED
