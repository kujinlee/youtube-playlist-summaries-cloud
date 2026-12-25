<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX-1 — BLOCKER — Task 4, Step 2 and cases M3–M4.** The plan says to make `key_link` return `None` for an absent page, fix `fragment_parts`, and call `use_pages`. That removes the required heading words: [`xview_html`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-page-plan/scripts/gen-features-page.py:1189) currently emits each `goals` or `goal-tree` entry only when its href is truthy. P5(a) requires both words as plain text when their pages are absent. The listed M3 and M4 expectations check links and row text, but do not check those heading words. **Fix:** change `xview_html` to render the label without an anchor when the target is absent, and add a test that checks both labels in every node heading with both targets absent.

**CX-2 — MAJOR — Task 4, caller-state claim and Step 2.** The plan says the other `key_link` callers see `PAGES = None` because only the features generator calls `use_pages`. That is not true when code runs in the same Python process after the generator: the proposed value is module-global state, and the plan does not restore it. Both [`check-page-types.py`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-page-plan/scripts/check-page-types.py:107) and [`goal-tree.py`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-page-plan/scripts/goal-tree.py:133) import `page_markup` and call `key_link`. A subsequent explicit-output build can also inherit the previous build’s filtered state. **Fix:** scope and restore the state around the features build, including failure paths, or pass the page set without mutable shared state. Test sequential builds with different roots and a subsequent caller in one process.

**CX-3 — MAJOR — Task 3, “The build, in order,” steps 2 and 6.** The plan requires a private compose file followed by `os.replace`, but does not say the private file must be on the destination filesystem. The existing generator uses an unqualified [`TemporaryDirectory()`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-page-plan/scripts/gen-features-page.py:2362); retaining that pattern can put the temporary file on a different filesystem from a valid page root, where `os.replace` fails with a cross-device error. **Fix:** specify a private directory on the destination filesystem, cleanup and failure behavior, and a test exercising the replacement boundary.

**CX-4 — MAJOR — Task 1 target table and Task 3 K11.** The proposed P6 target reads the built paragraph, legend, and self-test sentence in two worlds; K11 checks those same text changes. Neither specified check requires P6(a), (b), or (f): each world’s own node names and open-row titles must appear, repository slugs must be absent, and the second world must contain none of the first world’s names. Task 5 says it adds no check that the targets do not already make. An implementation with hard-coded input names could therefore meet the stated checks while violating P6. **Fix:** make the P6 target and its red-first cases compare the two worlds’ input names, titles, areas, and excluded repository slugs against the rendered pages.

**CX-5 — MAJOR — Task 2 J2 and `w3-root-settings`.** P2(d) requires both generators, for each of nine settings and for both `--print-out` and a build, to agree on paths, exit codes, and folders created. J2 specifies only exit code and refusal text; the target table says the settings “agree” without naming the missing observations. A generator that creates a directory during `--print-out`, or writes to a different path during a build, can pass J2 as written. **Fix:** enumerate all four observations for both invocations and both generators, with red cases for a wrong path and an unwanted created folder.

## Held

- **A:** The plan identifies tasks for the eight P-items; that mapping alone does not establish the required observation coverage. CX-1, CX-4, and CX-5 identify gaps.
- **B:** The five actual external `key_link` callers named in Task 4 are present. The proposed isolation of their module state does not hold in-process; see CX-2.
- **C:** The current wave runner treats an unrequired `NOT MET` target as nonfatal and an unrequired `MET` target as an error, consistent with Task 1’s red-target approach. I did not establish that every required target can run successfully at that point.
- **G:** The argued hours sum to 14.5. The cited spend log gives 3,963.4 / 1,875 = 2.11 rounded, and the stated 30.6 hours follows from 14.5 × 2.11.

## Not checked

- **A:** I did not complete a letter-by-letter audit of every acceptance condition, failure clause, and owner answer.
- **B:** I did not verify every factual statement, count, seed-name reader, or caller list in the plan.
- **C:** I did not prove all six tasks can independently pass CI and merge, or exercise their parallel merge procedure.
- **D:** I did not audit every registration, mutation, and fixture instruction.
- **E:** I did not exercise refresh, failure markers, answer preservation, seed retry, or `check-page-types.py` end to end.
- **F:** I did not stage and run the shipped subset in a fresh project.
- **G:** I checked the arithmetic against the cited summary, not every underlying run record.
- **Flagged lines:** I inspected the hook and watchdog changes below. The remaining flagged paths were not reviewed sufficiently to answer them; their unanswered IDs remain on HOLD.

## Loosening answers
LOOSENING-CHECK c648ae32c940: finding: a blocked dispatch can proceed with the marker still present when the new marker checker returns exit 0 and a FINISHED line; master refused while the marker existed
LOOSENING-CHECK 87d62672d29a: finding: a blocked dispatch can proceed with the marker still present when the new marker checker returns exit 0 and a FINISHED line; master refused while the marker existed
LOOSENING-CHECK 09a6cebca519: not a loosening
LOOSENING-CHECK 1dcdc07e6019: not a loosening
LOOSENING-CHECK 38dda95f0cb0: not a loosening
VERDICT: NOT CONVERGED
