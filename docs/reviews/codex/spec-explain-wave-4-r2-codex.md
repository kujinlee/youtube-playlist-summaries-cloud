<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

### CX-1 — MAJOR — (c) — P4 can pass without rendering the promised fallback page

**Place:** [§1 P4(c) and §2 input table](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:104).

**Input:** A build encounters an unreadable ledger line after an earlier complete snapshot exists.

**What happens:** The table promises exit 2 **and a page rendered from the earlier snapshot**. P4(c) requires the refusal message and says a page is written *only where* the table says so. That prohibits a page in the wrong cases but does not require one in this case. An implementation that never renders a fallback page can pass P4.

**What should happen:** The observation should fail if the fallback page is absent or does not say it is old.

**Evidence:** Compared P4(c) with the corrupt-ledger row and F23. This is a logical acceptance-test gap; I did not run F23.

### CX-2 — MAJOR — (c) — P9 can pass with the coordination conventions missing

**Place:** [§1 P9 and §2 part K](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:143).

**Input:** Ship a conventions file that lists every input and says `docs/asks/` must hold `.gitkeep`, but says nothing about how to write ledger entries or threads.

**What happens:** Both P9 observations pass, although part K promises those conventions and H4 makes documenting coordination conventions a condition of shipping the tree.

**What should happen:** P9 should fail when the ledger and threads conventions are absent.

**Evidence:** Compared P9 with part K and the binding H4 record. No executable test is needed for this counterexample.

### CX-3 — MAJOR — (c) — P8 still does not observe the command file rebuilding this repository’s page

**Place:** [§1 P7–P8 and cut 7](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:123).

**Input:** The command file works in the new world and mentions that a reader should run a command named by a refusal; the named runner also works when invoked independently. Following the file here nevertheless does not invoke that runner during the rebuild sequence.

**What happens:** P7(c) tests the file only in the new world. P8(b) tests the runner independently, and P8(c) checks for an instruction in the text. All can pass without establishing that following the file here rebuilds the served page. This leaves the round 1 regression unobserved.

**What should happen:** An observation should follow the command file here and fail unless the served page is rebuilt after that invocation begins.

**Evidence:** Read cut 7, P7(c), P8(b)–(c), and the existing command file. I did not execute the runner or the proposed command file.

### CX-4 — MAJOR — (c) — Question 1 prices option A below the binding H4 bar

**Place:** [§6 question 1, “What ships” and recommendation](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:293).

**Input:** Add the four F3 components under H4’s stated pricing rule.

**What happens:** The table uses all four `next_project_hours`, totaling 3.0 hours. H4 explicitly includes the `hook-regen-*` hooks in the components that pay their public bar. The inventory gives `hook-regen-backlog-page` 2.0 public hours and 0.5 next-project hours. Applying the named exception gives **4.5 hours**, not 3.0; with the spec’s assumed 0.5-hour saving, the stated net difference is **4.0 argued hours**, before the unpriced work, rather than 2.5.

**What should happen:** The owner’s comparison and its priced difference should use the binding bar, or identify a decision that changes it.

**Evidence:** Ran F3’s closure command against the scratch 24-component map; it named the four components. Read their `cost` fields in `docs/marketplace/inventory.json` and H4. H4’s general “within 1 h” wording and its explicit hook list are themselves in tension for this hook; the table does not disclose that tension.

### CX-5 — MAJOR — (a) — Question 1 says the runner never includes unmerged work

**Place:** [§6 question 1, option A, “What the owner gets”](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:298).

**Input:** Add an in-flight ledger entry in the main checkout, then build through the runner before that work has merged.

**What happens:** The cell says the page is built from the remote’s copy, “never from unmerged work,” citing F25. The runner uses the remote copy for generator code and tracked tree inputs, but deliberately reads the **live main-checkout ledger, goal-tree log and plans**. F25 does not test the broader claim. The distinction matters to the option comparison.

**What should happen:** Describe the remote-copy guarantee for the inputs it covers and disclose the live inputs.

**Evidence:** Read `scripts/regen-pages.py`’s build sequence and live-state description, `goal-tree.py`’s ledger behavior, and F25. This scenario was not run.

### CX-6 — MAJOR — (a) — F25 does not establish P8’s claim about this repository

**Place:** [§1 P8, “Before”](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:140).

**Input:** Check the sentence “The runner does build the page with a scratch home and a stand-in `gh` [F25]” in P8, which is about this repository.

**What happens:** F25 ran in a **world containing the runner’s closure**, not a clone of this repository. It does not establish the claimed observation for P8’s repository input.

**What should happen:** Cite a run in the specified repository clone or mark that observation NOT RUN.

**Evidence:** Compared P8’s input and citation with F25’s “In” column and world description. I did not run the clone-and-runner scenario.

## Held

**Suite:** I ran **8 of 27 rows**: F1–F5, F19, F20 and F27. All eight reproduced their stated material output. F2 reported `0 gaps` but also listed unresolved loads, so it alone does not establish runtime closure. F5 used a marker-writing Git stand-in that supplied a scratch common-directory path. F27 reproduced when run over the scratch world’s shipped scripts; the same search over the whole repository has additional matches.

For the done items, the observations that can make them fail are: P1 a missing subset member, closure gap or CI step; P2 a failed command, stale/wrong-path page, absent-script name or incorrect repository refusal; P3 a missing or misplaced node, waiting item or link, unwanted text, or failed link; P4 a wrong exit, missing required successful page or defective refusal, subject to CX-1; P5 a failed route, missing tray or unsuccessful JSON response; P6 a wrong link count or dangling node ID; P7 a missing shipped file, prohibited text or failed world command; P8 a failed suite, independent runner, instruction or mutation check, subject to CX-3; P9 a missing file, input name or `.gitkeep` instruction, subject to CX-2; P10 either of the specified line checks failing. These observations are stated concretely enough to attempt, except for the missing observations identified above.

The cut hours sum to **8.5**. Parts A–L sum to **14.5**. Multiplying by 1.67 and 2.11 gives **24.215–30.595 hours**, consistent with the rounded **24–31** range. The 24-component closure, four additional runner components, F19 counts, and F20 inventory of command-file and CI references reproduced.

**Safety disclosure:** The closure checker I ran invoked real, local read-only Git subprocesses internally. They did not reach the network or modify tracked files, but they were not marker-writing stand-ins as requested.

## Not checked

I did not complete F6–F18 or F21–F26. Their full runs require scratch-world histories, page builds, server requests, or suites with subprocesses; I did not establish marker-writing stand-ins for every executed program in those paths. In particular, I did not re-run F13, F21, F22–F26, the real-`gh` half of F8, or the runner comparison. The failed preliminary F5 attempt with a Git stand-in that returned an error is not counted as a reproduction; the corrected stand-in produced F5’s refusal.

I did not complete an exhaustive audit of runtime file opens, commands and templates beyond the closure check, or an exhaustive caller audit for every cut. I did not run the mutation sweep, CI, a browser, or `check-explain-waves.py --run`. The owner’s port was not contacted, no network command was run, and no tracked file was changed.

VERDICT: NOT CONVERGED
