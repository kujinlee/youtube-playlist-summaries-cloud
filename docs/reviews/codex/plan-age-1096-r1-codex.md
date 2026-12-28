<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX1-1 — MAJOR — [goal-tree.py:4514](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-age-1096/scripts/goal-tree.py:4514), `agenda_digest` / `step_refs`.** Claims A and E say a merge named by a step is not stale. A step `work on PR #60` produces no status refs, so a subsequent PR #60 merge appears as late. The probe returned `['PR #60 (merged 12-25 10:00)']`. Prose mentions are intentionally excluded from *status* derivation, but this rule also excludes them from the staleness check. At `ef31966e6`, the same prose-named PR was also falsely reported when represented by a goal thread; the new merge list extends the false alarm to unlisted PRs. **Fix:** derive separate, bounded mention refs from the full step text for staleness, without changing status-source semantics.

**CX1-2 — MAJOR — [goal-tree.py:3116](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-age-1096/scripts/goal-tree.py:3116), `parse_merged_log` / `merges_since`.** Claim A says every merged PR is considered. The parser accepts only subjects ending in `(#N)`. The local `origin/master` history contains the real subject `Merge pull request #40 from kujinlee/docs/roadmap-post-merge-reconcile`; feeding it to `parse_merged_log` returned an empty PR list. The missing PR is silent rather than NOT READ. The parser also missed it at `ef31966e6`, although that version did not attempt the new complete merge list. **Fix:** identify merge commits as well as squash subjects, and report uncertainty for commits whose PR identity cannot be established.

**CX1-3 — MAJOR — [goal-tree.py:1572](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-age-1096/scripts/goal-tree.py:1572), `merges_since`.** Claim A includes a merge after the plan in the plan’s own minute. Both timestamps are reduced to minutes and `when > at` drops equal values. The probe returned `{'rows': []}` for a merge and plan both stamped `10:00`, even though the merge could have occurred later that minute. The earlier version likewise could not distinguish the order. **Fix:** preserve sufficiently precise, offset-aware instants; for legacy minute-only stamps, report the ambiguity instead of treating it as no later merge.

**CX1-4 — MAJOR — [goal-tree.py:4485](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-age-1096/scripts/goal-tree.py:4485), `plan_minutes`.** Claim C says age is elapsed time. The function subtracts naive local clock readings. With `TZ=America/Los_Angeles`, a plan from March 7 at 12:00 read March 8 at 12:01 is reported as 24 h 01 m old, although `mktime` measured 23 h 01 m. Conversely, October 31 at 12:00 to November 1 at 12:00 is actually 25 h but reports 24 h and is not stale. The old version had no age-based stale warning, so it also missed the latter; the false spring warning is new. **Fix:** store and compare instants with offsets or epochs, and explicitly handle ambiguous legacy stamps. Merge ordering needs the same treatment across a clock change.

**CX1-5 — MAJOR — [check-stalled-work.py:825](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-age-1096/scripts/check-stalled-work.py:825), `agenda_stale` / `agenda_item`.** Claim D says the page and note agree and the note stays one line. The hook recovers structured facts by searching free text for marker phrases. A late thread named `fake was set 99 h 00 m ago, more than 24 h` made the hook report `age: 99 h 00 m` for a two-hour-old plan, although the page had no age warning. A label containing `merged after this plan was set` truncated the hook’s subject to `fake`. A newline inside the forged age survived into `agenda_item` and created a second note line. At `ef31966e6`, the subject-marker collision already truncated the subject; the false age and unshaped age newline are new. **Fix:** return structured stale facts from the shared derivation and render both surfaces from them; validate or shape every field at the note boundary.

**CX1-6 — MINOR — [backlog.md:1065](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/plan-age-1096/docs/backlog.md:1065), row #1096.** Claim F says the words “a plan is not stalled by time” are gone everywhere. They remain in the row, alongside the unqualified present-tense statement “Age is never a reason either.” `rg` found the occurrence. The same text was present at `ef31966e6`. **Fix:** describe that behavior explicitly as the prior state and remove the retired sentence.

## Held

- **A:** The sampled `issue #60`, `PR #600`, and `PR #60-#65` step texts did not accidentally resolve to PR #60. This does not establish all namespace and range cases.
- **B:** Direct page, text and hook-derivation probes reported NOT READ for a malformed merge list and a snapshot predating the field.
- **C:** The mutation for treating exactly 24 h as stale was not completed in this sample. The new two-clock hook case did go red for its named fault: substituting `time.time()` for the run’s supplied clock.
- **D:** A thread label containing `<script>` was escaped in the page probe. See CX1-5 for note failures.
- **E:** The changed hook path derives agenda facts from the logged snapshot and introduces no network call in that path.
- **F:** The literal search found the remaining occurrence reported in CX1-6.
- **G:** Nine changed or new mutations reached their expected failing cases: the two re-anchored #509 age guards, same-minute merge, malformed agenda, and five new hook age/read/item mutations. The re-anchored impossible-date and malformed-agenda guards still caught their named faults. Additional unchanged mutations also went red.

## Not checked

- **A:** Exhaustive subject forms, multiple backlog-row combinations, and every zone were not tested.
- **B:** Live gh and git outages and preservation of unrelated stalled-work lines were not exercised end to end.
- **C:** All future, missing-stamp, finished and expired-plan combinations were not independently exercised.
- **D:** The live `--print` and hook commands were not run against network sources; probes called their derivation and rendering functions.
- **E:** Hook latency was not benchmarked.
- **F:** The search does not establish that every historical comment or skill description is accurate.
- **G:** The mutation runner checked that each expected case appeared among failures; it did not establish that each failed exactly once or exclude unrelated failures. The first selection was stopped after eight completed results; the remaining targeted hook mutations were run separately.

The initial probe created two ignored Python bytecode files in the worktree; I removed them. The scratch directory was deleted and `git status --short` was empty.

## Loosening answers
LOOSENING-CHECK 85e573d6c7bc: not a loosening
LOOSENING-CHECK 916085b1adbb: not a loosening
LOOSENING-CHECK 122bb4997933: not a loosening
LOOSENING-CHECK fcf3ea2b71ce: not a loosening
LOOSENING-CHECK 47fce55ca973: not a loosening
LOOSENING-CHECK 1a65f5bb6619: not a loosening
LOOSENING-CHECK 4fc77331712a: not a loosening
LOOSENING-CHECK 9b3787aa5bba: not a loosening
LOOSENING-CHECK ec80da220f32: not a loosening
LOOSENING-CHECK b3487060ba5c: not a loosening
LOOSENING-CHECK f99388d04682: not a loosening
LOOSENING-CHECK 783b71b00cdc: not a loosening
LOOSENING-CHECK 72e913360d2f: not a loosening
LOOSENING-CHECK 15e86fdd433e: not a loosening

VERDICT: NOT CONVERGED
