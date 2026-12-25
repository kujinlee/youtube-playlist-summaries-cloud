<!-- codex-review: model=gpt-6.1-terra -->

**Four findings:** one mutation-testing gap, two unnecessarily broad refusals or undocumented refusal bounds, and one inaccurate checklist promise. The required suite ran and passed **109/109**. The review is incomplete in the areas listed under Not checked.

**CX-1 — MAJOR — mutation coverage, [check-plan-gate.sh](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-954-plan-gate-marker/.claude/hooks/check-plan-gate.sh:23).** A scratch mutant changed the plan-path condition to also exclude paths containing `draft`. All 109 cases stayed green. With a marker already naming a recorded plan, writing `docs/superpowers/plans/2026-01-04-draft.md` then left that unreviewed plan out of the marker; an Agent dispatch exited 0. It should have added the draft path and refused the dispatch. I ran both the full suite against the mutated hook and that two-plan scratch scenario. Excluding drafts is a plausible edit by someone trying to distinguish working notes from plans, so this is a coverage finding under the requested criterion.

**CX-2 — MINOR — `lacks`, [check-plan-gate-marker.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-954-plan-gate-marker/scripts/check-plan-gate-marker.py:173).** A finished `docs/superpowers/plans/a/demo.md` is refused if an unrelated subject has the malformed line `converged_plan: docs/superpowers/plans/b/demo.md broken`. The diagnostic matches only the basename, so the unrelated record is treated as evidence against the finished plan. In a scratch repository, dispatch changed from exit 0 to exit 2 after adding that unrelated round. It should continue to pass: the malformed record names a different plan and subject.

**CX-3 — MINOR — `on_master` and its bounds, [check-plan-gate-marker.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-954-plan-gate-marker/scripts/check-plan-gate-marker.py:212).** A non-UTF-8 filename anywhere below `docs/reviews/coordinator/` makes the entire read unknown, including for unrelated subjects. I put `unrelated-\xff.md`, with `subject: unrelated`, into a scratch Git tree beside a valid recorded plan. Dispatch changed from exit 0 to exit 2 with “a file name is not UTF-8.” The decision to refuse such names is already recorded; the bounds should disclose that **one unrelated filename blocks every plan**, rather than leaving the scope implicit.

**CX-4 — MINOR — checklist, [process-checklists.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-954-plan-gate-marker/docs/process-checklists.md:27).** The sentence says that after fetching a plan’s record “the sentinel stops blocking.” With a marker naming recorded plan A and unrecorded plan B, the scratch hook correctly exited 2 after A’s record was present on `origin/master`. The sentence should make the promise conditional on **every** named plan being finished.

## Held

- The required `HOME`-isolated self-test passed **109/109**. The worktree has no Git-tracked changes from this review.
- Scratch Git probes returned the expected recorded commit and plan for packed refs, detached HEAD, a manually constructed shallow repository, a symbolic remote ref, a linked worktree, an include file, caller `GIT_*` variables, and alternates. The shallow case was constructed manually because cloning was prohibited.
- Comparing `read_head` at HEAD and `79210c5e1` over 6,745 blobs under `docs/reviews/` on local `origin/master` found no change in acceptance.
- An off-pattern `notes.md` using the valid folded YAML scalar `subject: >-` followed by `demo-plan` was missed and dispatch passed. This is within the stated general bound that `declared_subject` does not read every subject spelling.
- A Git stand-in that wrote a scratch marker and hung caused the checker to return `NOT FINISHED` after its per-call timeout.
- I sampled manifest entries **0–14 and 105–109**. Each has one `expect` name and its named case failed for the corresponding mutation. Several also caused other cases to fail. The five new entries respectively failed on the linked-worktree disk copy, duplicate copies, coordinator-name filter, `.md` filter, and second execution-skill name.

The following **18 mutant runs** completed. Some overlap existing manifest mutations and therefore do not satisfy the requested count of 15 independent weakenings. The hook runs changed the scratch hook itself and disabled the fixture’s clause-presence assertion so the suite could exercise that changed hook.

| Weakening | Suite |
|---|---|
| Ignore `unreadable` marker lines | Red |
| Accept duplicate header keys | Red |
| Ignore a same-number round | Red |
| Ignore unplaceable rounds | Red |
| Skip disk-ID comparison | Red |
| Skip absent-master-plan refusal | Red |
| Skip no-record refusal | Red |
| Skip open-findings refusal | Red |
| Accept malformed records | Red |
| Follow a plan symlink | Red |
| Accept a marker with no plans | Red |
| Skip recorded-ID comparison | Red |
| Ignore unknown marker lines | Red |
| Check only the first armed plan | Red |
| Classify Agent prompts containing `task` as review | Red |
| Require an exact execution-skill name | Red |
| Ignore extensionless plan paths | Red |
| Ignore paths containing `draft` | **Green; dispatch bypass reproduced in CX-1** |

A nineteenth attempted last-line mutation did not apply because its search text did not match; it was not run and is not counted.

## Not checked

- I did not complete 15 weakenings independent of the manifest, nor test a neighbour of **every** round-3 finding as requested.
- I did not follow the refusal instructions through every listed marker state or verify every changed sentence and sweep-cost claim.
- I did not observe what the external harness does when it terminates the whole hook. The relevant `settings.json` hook entry has no explicit timeout; the checker’s own Git timeout was tested separately.
- I did not verify every sampled manifest failure’s complete causal path beyond its named case and observed output.

## Loosening answers
LOOSENING-CHECK c648ae32c940: finding: a dispatch passes while the marker exists when every named plan has a qualifying record, which master refused
LOOSENING-CHECK 87d62672d29a: finding: a dispatch passes while the marker exists when every named plan has a qualifying record, which master refused
VERDICT: NOT CONVERGED
