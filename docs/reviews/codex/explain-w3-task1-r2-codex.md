<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX-1 — MAJOR — [scripts/check-explain-waves.py, `W3_KEPT` and `w3_keeps_rule`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t1/scripts/check-explain-waves.py:3784)**

Claim: the kept-page failure reports a reason and says the page is kept, in the form required by Task 3.

Instead, the expression accepts a negation and does not require a page name. In an isolated call, `w3_keeps_rule` returned MET with `FAILED — x; page is not kept as it was` for all four kept-page situations. It also matches `FAILED — x; kept as it was`. Both violate the plan’s `FAILED — <reason>; <page> is kept as it was` sentence.

Fix: require a nonempty reason, the semicolon, a nonempty page identifier, and the affirmative `is kept as it was` clause. Add negative cases for a missing page and a negated statement.

**CX-2 — MAJOR — [scripts/check-explain-waves.py, `W3_SET_ASIDE` and `set_aside`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w3-t1/scripts/check-explain-waves.py:3621)**

Claim: the home-page comparison sets aside only the named exclusions and preserves other whitespace.

Instead, `\s*` before the excluded legend consumes arbitrary whitespace *preceding* the legend. In an isolated call, `w3_home_rule` returned MET when one page had a newline before the legend and the other had two spaces and two newlines there. The same issue applies before the excluded self-test sentence. Thus a changed page can satisfy the target despite the round-1 whitespace fix.

Fix: delimit the exclusions without consuming adjacent page content, or specify and remove only the precise surrounding characters that the plan permits. Test whitespace immediately before both exclusions.

## Held

- **A:** The count-growth rule now checks net list growth, row comparison uses a counter of whole copies, and the kept-page rule requires more than a bare `FAILED`. CX-1 and CX-2 refute the full claim. I did not establish a wrong result accepted by every other target.
- **B:** The new `ok` matcher agrees with the exact line format added to Tasks 2 and 4. I found no demonstrated correct build that the new row comparison or failure-sentence check necessarily rejects.
- **C:** The default `serve_and_drive` slug remains the wave-2 page. Signal death is now classified as NOT RUN, and timeout cleanup targets the child’s process group.
- **D:** `run` records NOT RUN independently of whether the target is required, continues after a rule exception, and gives NOT RUN exit precedence. The new workflow self-test examines `if` and `continue-on-error` on the two steps.
- **E:** The new cases exercise the intended count, row-copy, whitespace, NOT RUN and signal-death boundaries. The timeout case observes a started descendant and checks whether it survives.
- **F:** The plan now specifies the `ok` lines and the kept-page sentence; the implementation’s broader acceptance of that sentence is CX-1. The whitespace docstring’s “not a character more” claim is contradicted by CX-2.

## Not checked

- **A:** I did not construct a counterexample for every wave-3 target or run Tasks 2–6.
- **B:** I did not prove that every valid template and every correct implementation can meet `due_rows`, or execute a completed Task 2–6 build.
- **C:** I did not run wave 1 or 2 acceptance, test a detached descendant, or exercise every child-failure path.
- **D:** I did not execute the complete workflow or test every valid YAML representation of its steps.
- **E:** I did not run the mutation sweep or independently establish that every new and re-anchored mutation kills its named case.
- **F:** I did not verify every changed target row and docstring against every plan and specification clause.

## Loosening answers
LOOSENING-CHECK ad436a24ec02: not a loosening
LOOSENING-CHECK baa69b4c7a3a: not a loosening
LOOSENING-CHECK 3feb3da29a36: not a loosening
LOOSENING-CHECK 2a9333afb5e1: not a loosening
LOOSENING-CHECK 44e70b3973e0: not a loosening
LOOSENING-CHECK afb3cbbd2361: not a loosening
LOOSENING-CHECK 1341662a562e: not a loosening
LOOSENING-CHECK 0e7d89764938: not a loosening
LOOSENING-CHECK a5885f8c50fb: not a loosening
LOOSENING-CHECK 61b56fe3b641: not a loosening
LOOSENING-CHECK 19efb041721d: not a loosening
LOOSENING-CHECK 06627db15ea6: not a loosening
LOOSENING-CHECK c456985faff0: not a loosening
LOOSENING-CHECK aff564c769bf: not a loosening
LOOSENING-CHECK be92a3e27dba: not a loosening
LOOSENING-CHECK 95401cfe3864: not a loosening
LOOSENING-CHECK 6173ce8611ea: not a loosening
VERDICT: NOT CONVERGED
