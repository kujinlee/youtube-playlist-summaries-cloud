<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX-1 — MAJOR — Task 4, `w4-missing-input-R<n>` and “How each part of P4 is made able to fail”.** The list claims that a page newer than the run’s start proves that the run wrote it. A pre-existing page with a future modification time can satisfy that comparison without being written. Conversely, a page correctly rewritten on a filesystem with whole-second timestamps can have the same timestamp as the start and be refused. The table also records before and after bytes but does not require a write to the intended page when the bytes are unchanged. Task 3 already specifies comparing file lists, digests and times, but even those cannot prove a same-byte rewrite when the timestamp is unchanged. Add cases for a future-dated old page, a same-second rewrite, and a same-byte rewrite; specify an observable write mechanism or report the limits of the observation. The approved spec itself defines “newer” as an mtime comparison, so changing that definition requires the owner’s decision.

**CX-2 — MAJOR — Task 4, row setup and suite cases.** The listed checks do not establish that the intended input was damaged or that the earlier snapshot represents the first thread before the second was appended. For example, a fabricated R3 observation can contain the expected words from an unrelated line and an earlier page from an incorrectly prepared snapshot. The required successful first-build exit code alone does not identify what that build captured. Add a case per row that verifies the precise precondition and damage, plus cases where the expected words occur only in unrelated output, the snapshot already contains the second thread, or a different input fails first. Match the diagnostic in its relevant line and source, not merely anywhere in the output.

**CX-3 — MAJOR — Task 4, `w4-main-page`.** Its NOT MET conditions omit the command’s exit code, although the global constraint says an observation without an exit code cannot be MET. A failed build can leave a sufficiently new page without `master`, satisfying the listed page conditions. Add cases for a missing exit code and a nonzero exit with such a page; require exit 0.

**CX-4 — MAJOR — Task 4, `w4-main-page` and `w4-main-state-report`; spec P4(e).** Searching all page and report text for `master` can reject correct project data: a thread or goal can contain that word, and a path or name can contain it independently of the branch. Likewise, [session-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/session-state.py:707) has warning lines for thread parsing and other reporting problems; a warning is not inherently evidence of the branch check’s result. Add cases containing `master` in a thread, goal, and path, and a separate warning unrelated to the checked thread. Check the branch-derived fields and the specific thread-check diagnostic. The spec currently asks for the broader text tests, so this correction needs a spec decision.

**CX-5 — MAJOR — Task 4, `follow_command_file`.** The follower’s behavior is specified for one fenced block, but the current [command file](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/.claude/commands/goal-tree.md) contains a semicolon-separated shell line and inline commands with placeholders. Task 10 changes the executable block to two commands but retains prose and examples. The plan does not define multiple blocks, comments, continuations, placeholders, shell operators or variables, multiple backtick spans, or repeated refusals. A follower that repeatedly runs a refusal naming itself need never end. Add cases and rules that:

- identify the intended executable block and reject ambiguity;
- handle comments and continuations, and refuse unresolved placeholders;
- define shell syntax and variable handling, or explicitly reject unsupported forms;
- select one unambiguous complete command, including its arguments, from a refusal;
- reject multiple candidates and terminate repeated or cyclic refusals with a bounded failure.

The existing two-command stand-in and exit-1 cases do not distinguish these behaviors.

**CX-6 — MAJOR — Task 4, `w4-command-text`.** “A port number or a backlog row number” has no defined matching rule. A bare-number matcher can reject the four numbered rules Task 10 must keep; matching only `7391` or `backlog #363` misses other ports and rows. Matching only `scripts/foo.py` also misses outside scripts expressed by another path or command form. Add negative cases for a different port, a different backlog reference and an outside script, and positive cases for the required numbered rules and permitted commands. Define matches by their textual context rather than bare digits.

**CX-7 — MAJOR — Task 4, `w4-conventions`.** Naming each input does not establish that the page says what happens without it, that `.gitkeep` is required rather than merely mentioned, or that the sentences about the branch, nightly sweep and `check-ask-store.py` are correct. The two executable examples do not exercise those claims. Add cases where each input is named beside a false outcome, `.gitkeep` is described as optional, and each required explanatory sentence is absent or false; retain positive cases for correct text. Task 12 requires these statements, but Task 4’s target does not observe them.

**CX-8 — MAJOR — Task 4, suite cases and mutation entries.** The suite specifies one MET and one NOT MET observation per P4 letter, plus a few omissions, but no independently named cases for each row’s damage, diagnostic, page state and setup. A rule that hard-codes MET for an individual row, ignores a second required word, or uses the wrong row’s expected cell can pass the generic cases. Add a per-row MET case and targeted NOT MET cases for wrong exit, each required word, traceback, absent script and the row’s page state, as applicable. The plan estimates five mutations but does not specify their anchors or `expect` names, so the list does not establish that each of the five can be killed by a named case.

**CX-9 — MAJOR — Task 4, registration and job cap.** Task 4 requires eleven rows immediately and each row runs twice after setup; some runs also need a successful initial build. The plan measures neither this work nor its interaction with the other steps of `verify-2`, whose job cap is 30 minutes ([ci.yml](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/.github/workflows/ci.yml:840)). Increasing the individual W4-2 step cap cannot extend the job cap. Add a measured total job-duration and headroom check to Task 4 before requiring the eleven targets, with a stop-and-report condition if the job does not fit.

## Held

- **A:** The spec explicitly excuses R1’s missing template advice and R7’s `main` behavior today. I did not obtain valid row observations to establish whether another cell differs.
- **B:** The cells describe particular scenarios, not every possible failure mode. For example, [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/goal-tree.py:6080) treats an answers path that is not a regular file as no answers; R13 specifically describes invalid JSON or the wrong JSON shape. [session-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t4/scripts/session-state.py:286) distinguishes a missing ledger from a non-regular or oversized ledger. These do not establish outcomes for every requested damage form.
- **C:** Wrong damage, an earlier unrelated failure, an unrelated diagnostic substring and a snapshot of the wrong state are not ruled out by the listed cases; CX-2 and CX-8 address them.
- **D:** A future-dated page can pass without a write, and a valid same-second rewrite can fail; CX-1. The spec’s `none` cell requires unchanged page bytes or absence, not absence of log or snapshot writes. A write elsewhere is not evidence that the intended page was written.
- **E:** The current and planned command forms and missing follower rules are covered by CX-5. The follower does not yet exist, so its actual parser behavior cannot be measured.
- **F:** Correct project data can contain `master`, and warning lines have other causes; CX-4.
- **G:** Context is necessary to distinguish numbers in forbidden references from the four required numbered rules; CX-6. The conventions target’s semantic gaps are in CX-7.
- **H:** The generic suite cases do not force the per-row distinctions in CX-8. The five estimated mutations have no specified anchors or expected case names, so their kills cannot be established from this list.
- **I:** The global exit-code constraint conflicts with the listed main-page rule; CX-3. The literal `master` checks also constrain legitimate data under the approved spec; CX-4. Job-cap compatibility remains unmeasured; CX-9.

## Not checked

- **A:** I attempted the requested 26-run scratch probe. Its baseline failed during import before any row was exercised; the scratch environment selected `/usr/bin/python3` 3.9 rather than the current `python3` 3.14. The outputs were tracebacks and no page, so they are not row results. The temporary folder was deleted. I cannot identify the additional differing cell from this run.
- **B:** I did not run the full absent, empty, unreadable, directory, malformed, missing-command and hanging-command matrix for all thirteen inputs.
- **C–H:** Task 3 and Task 4’s proposed helpers and rules do not exist in this tree. The findings are deductions from their specified observations and cases, not executions of those future rules.
- **I:** I did not run CI, a workflow, a network request, a full mutation sweep or a timed W4-2 step. No repository file was changed.

## Loosening answers
LOOSENING-CHECK 10e4d3fc6018: finding: a direct write to the old default served path is allowed when neither the running tree nor its main checkout registers a runner, where master refused it
LOOSENING-CHECK 2ee3a62ea535: finding: the refusal is skipped for a direct write to the old default served path when neither tree registers a runner
LOOSENING-CHECK ba6e3033008f: finding: the refusal is skipped for a direct write to the old default served path when neither tree registers a runner
LOOSENING-CHECK e625d61f4336: finding: the refusal is skipped for a direct write to the old default served path when neither tree registers a runner
LOOSENING-CHECK 10f1d57f7a89: finding: the direct write can proceed instead of returning 2 when neither tree registers a runner
LOOSENING-CHECK 0a3436a58749: not a loosening
LOOSENING-CHECK cdf05f5af45b: not a loosening
VERDICT: NOT CONVERGED
