<!-- codex-review: model=gpt-6.1-terra effort=high -->

**The review is not converged.** The table’s “none” outcome is not enforced, its general rule contradicts both table rows and an omitted input, and P4 can pass without establishing that the promised snapshot or branch check was used.

**CX-1 — MAJOR, (c): “none” can leave a page visible.**  
[Section 2, R1/R2/R10/R11](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:237) defines “none” as *no page*, including after an earlier successful build. [P4(d)](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:132) checks only that no page is **newer** than the failed run.

Input: build successfully to `persist.html`, remove `docs/goal-threads.md`, then build again to the same path. In the scratch world, the second command exited 2 and the old page remained. P4’s timestamp condition would pass for the equivalent served path, although the table says no page remains. The facts use a different output path for the second run and therefore do not establish the table’s outcome. The spec needs an observable, consistent decision for the existing served page and a check that enforces it.

**CX-2 — MAJOR, (c): the rule above the table contradicts its outcomes and an omitted input.**  
[The rule](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:240) says an absent or wrong hand-written input leaves no page. R3 instead says a missing hand-written backlog leaves an earlier page; R12 says the same for an unreadable ledger line. Both fallback outcomes reproduced in the scratch world.

Input: put `not json` in `docs/goal-tree-answers.json`. The current generator exited 0 and wrote a **new** page warning that answers were not shown. This input is absent from the table, while the rule says it should leave no page; no cut names that change, and the plan says the answers file’s effect is not verified. The owner cannot rely on the rule and rows as a single agreed behavior. The spec needs to resolve the conflicting outcomes, including the malformed answers case.

**CX-3 — MAJOR, (c): P4 can pass without delivering the page it describes.**  
For an “earlier” cell, [P4(d)](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:132) checks only the file time and two phrases. Input: a failed live read after a snapshot exists; an implementation writes a fresh placeholder containing `could NOT run` and `newest COMPLETE snapshot`, but omits the saved tree. The stated observation passes, although the table promises a page **written from the newest complete snapshot**. Similarly, P4(b) does not establish that a “new” page contains this run’s data.

Evidence: the scratch runs confirmed the current fallback writes both phrases, but those phrases alone do not identify its contents. The acceptance case should distinguish a known earlier snapshot from a placeholder or a different snapshot, and distinguish current data from stale data for “new.”

**CX-4 — MAJOR, (c): P4(e) can pass while the branch check is missing.**  
[P4(e)](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:134) only forbids two strings in `session-state.py --done` output. Input: a `main` world with an entry naming a committed thread; a changed command silently skips the check, or exits unsuccessfully without either forbidden string. P4(e) passes even though cut 5’s branch-aware check is absent.

In a scratch remote with `main` and no `master`, the existing command printed `thread NOT CHECKED — origin/master...` and removed the entry. The acceptance case needs evidence that the intended ref was actually checked, including its result and successful command completion.

**CX-5 — MAJOR, (b): F7’s quoted login message does not reproduce.**  
[F7](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:282) states the message contains `gh pr list exited 4`. With a marker-writing `gh` stand-in exiting 4, the actual text was `gh: gh pr list: exited 4:`. The literal quoted text in F7 is absent. F30 also refers to F7 for its words. The table’s R6 uses the reproducible `gh pr list: exited` spelling, but a check copied from F7 would expect the wrong message.

## Held

- The scratch table runs reproduced the stated current fallback behavior for missing backlog, asks, origin, login and an unreadable ledger line, both with and without a prior snapshot. Missing threads/features and malformed thread input refused without writing the *new output path*.
- With a genuinely `main`-only scratch remote and no prior snapshot, F9’s refusal reproduced. F31’s `--print-out` refusal, `main` warning, `master` result and single `master` occurrence on the page also reproduced.
- The trial 24-component closure reported `0 gaps`; the goal-tree and runner component-closure results matched F1 and F3. This does not resolve the closure reader’s reported unresolved loads.
- The stated argued hours sum to 15.0.

## Not checked

**Suite accounting:** 10 of the 31 fact rows were run completely: F1, F2, F3, F5, F6, F7, F9, F23, F30 and F31. **Eight reproduced; F7 and F30 differed** in the quoted login wording described in CX-5. F8, F12 and F22 were run partially; their observed behavior matched, but their complete stated outputs were not verified. The other 18 rows were not run: F4, F10–F11, F13–F21 and F24–F29.

F29 and F28 require the specified repository clone, which the review’s safety instructions prohibit. The server, runner, full self-test and mutation rows were not run; I did not establish that their subordinate executions would meet the stand-in and process restrictions. Real GitHub was not contacted. Consequently, this review does not establish all runtime dependencies, every caller, every owner-question outcome, or every cut-to-observation mapping.

The R7 *post-wave* outcomes cannot yet be run. The scratch fixture’s initial R7 trial retained an `origin/master` ref; a separate `main`-only trial verified today’s refusal and the F31 warning, but does not validate the unimplemented post-wave behavior.

VERDICT: NOT CONVERGED
