<!-- codex-review: model=gpt-6.1-terra effort=high -->

CX1-1 — **Major** — [Task 3, first step](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md:348). The plan claims the existing header reader can supply both R10 observations without changing the reader. In a scratch copy, `anchor_claims('> **Anchor:** welcome-screen — **ADR:** none')` returned `[]`; the form `> **Anchor:** \`welcome-screen\`` returned one malformed claim. The reader’s [regular expression](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/scripts/check-anchors.py:87) requires backticks. Task 3 stops only if *neither* form is found, so it proceeds but cannot implement its case at line 344 using the required sole reader. **Fix:** extend that reader and its tests, account for its named-suite list, and have Task 3 verify both forms before proceeding.

CX1-2 — **Major** — [Task 1 cases and FAILS IF](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md:270). The plan requires the old-page observation to change from MET to NOT MET, then says the task fails if a wave 2–4 target changes its answer. I ran today’s `under_root_rule` with exit 0, an in-root reported path, an existing earlier file and no home page: it returned `True` and “inside the page root.” The new case expressly requires NOT MET for that observation. **Fix:** permit this named strengthening while requiring the other existing observations and valid builds to retain their answers.

CX1-3 — **Major** — [G2 targets](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md:303). The plan says these targets cover G2’s roots and start states. The case lists an absent root, an empty root and both full-root states, but does not name the empty-root run with an earlier marked goals page. The smallest-data target checks card equality alone; it does not require a successful fresh write, no home file and one question box. Nor does its specified card check exclude an extra card. A broken run can therefore satisfy the named target while G2 is false. Spec §3 and correction CX4-2 require the applicable start states and exactly one card per node. **Fix:** enumerate both states for each existing root, apply all G2 predicates to the smallest-data run, and add negative cases for an extra card and an old page accepted as new.

CX1-4 — **Major** — [G1 target](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md:265). The plan tests a closed subset missing the generator, but its rule and FAILS IF do not require the exact 25 members. Spec G1, lines 102–106, also refuses a closed subset with extra or substituted members. Such a subset can pass the stated cases. **Fix:** compare the whole member set with wave 4’s 24 plus `gen-goals-page`, and add closed-superset and substitution cases.

CX1-5 — **Major** — [G4 target](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md:337). `w5-page-words` rejects the literal count `716`, but its cases do not reject another invented file count. Spec G4, lines 130–136, refuses **any** count of files that the world did not count. The separate prose FAILS IF at line 354 does not specify an observation or negative case for the target named in the done-item table. **Fix:** supply the world’s actual counts to the rule and add a case with a false count other than 716.

CX1-6 — **Major** — [Task 3 PR case and Task 4 build boundary](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md:345). The plan assumes the current per-pair deduplication retains the newest commit. A scratch call to `thread_prs` with document `a` returning `old`, dated 2026-01-01, and document `b` returning the same PR number as `new`, dated 2026-02-01, returned the **old** record. [The code](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/scripts/gen-goals-page.py:376) uses `setdefault` in document order. Task 3’s case does not specify the cross-document ordering, and Task 4 says to report a differing card rather than patch the generator. Spec §9 CX4-4 promises the newest commit per number. **Fix:** add the cross-document case and fix the union to select the newest record before Task 4.

CX1-7 — **Major** — [Task 1 spec edits](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md:274). The task directs the builder to update the §5 `main` row, while its FAILS IF at line 282 refuses a change to any sentence outside the six §9 corrections. The required §5 change is outside those corrections. **Fix:** expressly exempt the §5 evidence update from that FAILS IF.

CX1-8 — **Major** — [Points reported, point 1](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md:515). The plan reports that old Git was not run, but treats the run as something to do “if the owner wants” while allowing build tasks to proceed. Spec §5, line 219, says the plan runs both `main` and Git older than 2.47 **before it builds**. The owner’s [ask answer](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/asks/2027-01-01-explain-wave-5-spec.md:10) approved the spec; it did not waive that run. **Fix:** perform the old-Git trial before dispatch, or report the conflict and obtain the owner’s decision on the deviation.

CX1-9 — **Minor** — [Prices](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md:227). The sentence “The only measured figure is the average of twelve build runs” misstates the source of 163 minutes. Spec §6 says the 1,957 minutes include 709 build, 692 review and 556 fold minutes; the [acceptance record](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/marketplace/wave-4-acceptance.md) likewise identifies the recorded whole-wave total. Thus 163 is an all-in total divided by twelve builds, not the mean duration of a build run. **Fix:** call it the recorded all-in rate per build task and retain its stated omissions.

CX1-10 — **Minor** — [Mutation bookkeeping](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md:115). The instruction to append the seconds `check-sweep-growth.py` names is placed before the task commit in the footer. [The checker](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/scripts/check-sweep-growth.py:48) reads committed blobs only, so it cannot price uncommitted entries. In the scratch trial, after committing the estimated entries, it reported growth of 108.0 seconds for Task 1 and 997.9 seconds cumulatively for all six, with zero allowance. **Fix:** tell the builder to commit the entries, run the checker, add the named allowance with a real reason, and amend or make a follow-up commit before rerunning it.

## Held

- **A, D:** The G3b cases explicitly cover both used worlds and their shared PR; G5 names the used world’s topic page. Coverage gaps found are CX1-3 through CX1-5.
- **B:** The task-order checker returned `7 tasks produce, 7 consume — ✅ no forward references`. The named existing interfaces I looked up exist. Task 1’s changed answer is CX1-2.
- **C:** The five displayed task rows sum to the displayed rounded sweep total of 999 seconds, and the minutes sum to 996. CX1-7 and CX1-9 identify contradictions I found.
- **E:** In a scratch wave-4 world plus the generator, M2–M5, M9 and M10 reproduced their stated outcomes. The scratch here-suite returned `118/118 self-test cases passed`. I also tried R10’s two malformed headers and R11’s Draft status in a used scratch project: both malformed headers were omitted and Draft rendered “no status declared,” consistent with the carried descriptions.
- **F:** With a scratch home and free port, `/goals` returned 200 and the scratch page before and after adding `goals` to `SERVED_ROOT_PAGES`, with the variable unset. The header result is CX1-1. A duplicate PR number appeared once in a scratch pair; CX1-6 records the newest-commit failure across documents.
- **G:** A scratch simulation added the estimated 62 entries at the named target prices. `sweep-costs.py --fit` reported FITS at every cumulative task; after Task 6 the “other” line was `4051 s against a 4080 s budget`. `check-sweep-growth.py` reported 997.9 seconds of cumulative growth and refused with no allowance. The simulated entries used unique placeholder anchors, so their actual mutation validity and a future partition with different names were not established.
- **H:** The scratch closure reported `0 gaps` before and after adding a features-generator load. The server result above supports the unset-root case. The plan names the existing root, seed, link and NOT RUN owners; CX1-1 exposes the header-reader conflict.
- **I:** The ask records Q1 A and the recommended Q2 B; the plan carries those answers. The old-Git deviation is CX1-8.
- **J:** The header-reader instruction, Task 1’s answer requirement and the uncommitted growth measurement require correction as described in CX1-1, CX1-2 and CX1-10.

## Not checked

- **A, D:** I did not execute future wave-5 rules or exhaustively construct a counterexample for every G1–G8 clause. The targets do not yet exist.
- **B, H:** I did not implement the tasks or run the changed wave 1–4 targets and runner. The closure trial was a scratch dependency probe, not the future implementation.
- **C, E:** I did not independently rerun every Measured row or verify every READ assertion. The used scratch project exercised the carried R10 and R11 behavior, but was not a reconstruction of every detail of the spec’s C2 world.
- **F:** The server probe used a scratch marker page to identify the served path. No owner server or port 7391 was contacted.
- **G:** No mutation was executed. Real entry names and anchors can change shard packing; the fit result is an estimate for the simulated entries.
- **I, J:** I did not verify every possible implementation choice or every sentence a future builder might need to resolve.

The scratch directory was deleted. `git status --short` returned no output.

## Loosening answers
LOOSENING-CHECK 9b94b56218ba: not a loosening
LOOSENING-CHECK dca0a54f2ef5: not a loosening
LOOSENING-CHECK 4cfcb83265e5: not a loosening
LOOSENING-CHECK 803d567fca3c: not a loosening
LOOSENING-CHECK b36a1f0a1355: not a loosening
LOOSENING-CHECK e5ecf4e76db5: not a loosening
LOOSENING-CHECK eede1648282d: not a loosening
LOOSENING-CHECK 398b0b471546: not a loosening
LOOSENING-CHECK 42bf7238ec44: not a loosening
LOOSENING-CHECK ac8f2fd732db: not a loosening
LOOSENING-CHECK 38f18a1ca658: not a loosening
LOOSENING-CHECK a8c57e4037ec: not a loosening
LOOSENING-CHECK 5d0b8067a3b0: not a loosening
LOOSENING-CHECK e8ded4f0afe2: not a loosening
LOOSENING-CHECK aa174ebfd141: not a loosening
LOOSENING-CHECK f147366b062d: not a loosening
LOOSENING-CHECK 9fa50bc4c0f4: not a loosening
LOOSENING-CHECK 5a626b4f26a2: not a loosening
LOOSENING-CHECK d319fb1371c8: not a loosening
LOOSENING-CHECK 97e88d3aecb0: not a loosening
LOOSENING-CHECK 90dff0d38df7: not a loosening
LOOSENING-CHECK e4b4084cbf17: not a loosening
LOOSENING-CHECK ce250dbea0a4: not a loosening
LOOSENING-CHECK 76be1df6416f: not a loosening
LOOSENING-CHECK 2576240752c7: not a loosening
LOOSENING-CHECK 5af7fe68d334: not a loosening
LOOSENING-CHECK 4ed918f278c8: not a loosening
LOOSENING-CHECK 72971964cc68: not a loosening
LOOSENING-CHECK a526bae962be: not a loosening
LOOSENING-CHECK 130a81534a83: not a loosening
LOOSENING-CHECK 172e61c2d356: not a loosening
LOOSENING-CHECK d09c57408835: not a loosening
LOOSENING-CHECK 85ea836f693e: not a loosening
LOOSENING-CHECK 02e2b0e25f77: not a loosening
LOOSENING-CHECK b23c130806ca: not a loosening
LOOSENING-CHECK a948ddf68e3f: not a loosening
LOOSENING-CHECK 87a9bdbf8201: not a loosening
LOOSENING-CHECK e1de25cc33d8: not a loosening
LOOSENING-CHECK df718fc310c1: not a loosening
LOOSENING-CHECK 81c5ecd32323: not a loosening
VERDICT: NOT CONVERGED
