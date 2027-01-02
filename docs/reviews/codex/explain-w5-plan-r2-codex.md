<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — Major. The conventions page can omit which commit wins.**  
[Task 4](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md:397) tests that the page explains what the pull-request line counts; line 405 tells the writer to say each number appears once. Neither requires it to say that the **newest commit** wins. [Spec §9, CX4-4](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md:314) explicitly requires the conventions page to say so. A page omitting that fact passes the named target. Fix: require and test that sentence in Task 4.

**CX2-2 — Major. The proposed shard increase leaves the capacity gate red.**  
[Points reported](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md:536) says to raise `SHARD_CEILING` to 156 and update the workflow history and suite cases holding the number. It does not name the capacity table, which also pins the derived job count. In the scratch copy, calling `ci_heavy_jobs` and `table_drift` with 156 returned:

```text
heavy jobs at 156: 158
drift: ['heavy_jobs_per_heavy_run: table 146, workflow 158']
```

[`scripts/ci-capacity.json`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/scripts/ci-capacity.json:4) pins 146, and [`scripts/ci-capacity.py`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/scripts/ci-capacity.py:4499) has a corresponding assertion; its suite runs in CI. Fix: include the capacity table, its derived assertions and associated mutation anchors in the conditional increase.

**CX2-3 — Major. Task 6 does not make the data-dependent suite cases work in used 1.**  
[Task 6](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md:458) permits its two data-file cases to be NOT RUN when roots are absent, but requires both to run in used 1. The existing suite reads the project’s real data and requires a backlog relation for the repository-specific node `stable-blob-addressing`: [`gen-goals-page.py` lines 1530 and 1568–1575](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/scripts/gen-goals-page.py:1568). Used 1 is required to have roots naming its **own** nodes, not that node. Merely adding the specified NOT RUN handling leaves a valid used world failing. Fix: make the running cases use project-independent fixtures or derive their expectations from that world, while retaining the named NOT RUN behavior.

**CX2-4 — Major. The proposed anchor pattern treats prose as a claim.**  
[Task 3](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md:350) accepts any lowercase word followed by an em dash. Running its exact pattern gave:

```text
'**Anchor:** the — page explains the design.' => (None, 'the')
'**Anchor:** none' => (None, 'none')
```

The plan’s prose cases test “the page” and “none.”, which do not expose these matches. Widening the shared gate this way can reject a document over prose it previously ignored. Fix: define and test a discriminator for bare anchor headers that excludes ordinary prose, while retaining both R10 forms.

**CX2-5 — Minor. The stated merge order contradicts the shared-PR option.**  
The [slice map](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md:184) says Task 2 must be **merged first** for Task 3, and Task 5 must be **merged first** for Task 6. Lines 200–203 also allow 2 with 3 and 5 with 6 in the same pull request. Those tasks can be built serially on one branch, but the earlier task cannot first be merged by that same unmerged PR. Fix: distinguish “completed and reviewed first” from “merged first” for shared PRs.

## Held

- **A:** The reviewed G2 cases include both existing-root start states, the absent-root exception, duplicate cards and the smallest-data comparison. CX2-1 and CX2-3 identify gaps elsewhere; the complete clause-by-clause audit remains unfinished.
- **B:** The round 1 ruling and correction were read. The new case tables address several of its stated gaps, including exact subset membership and the missing G2 start state. I cannot certify every repair without the trials listed below.
- **C:** The pattern in the plan matches the two representative nearly right forms as described, but CX2-4 refutes the broader prose claim.
- **D:** The plan now leaves `w4_page_run` unchanged and confines the intended exception to an old page taken as new. I did not reproduce the implementation trial.
- **E:** Task 3 specifies `%ct` and newest-per-number across the pair, and its case names two same-day commits. I did not implement and run that repair.
- **F:** `python3 scripts/check-plan-task-order.py docs/superpowers/plans/2027-01-01-explain-plugin-wave-5.md` reported `7 tasks produce, 7 consume — ✅ no forward references`. CX2-5 is a separate ordering contradiction.
- **G:** Arithmetic gives 97 entries and 996 minutes. The unrounded per-entry price is 1,862.38 seconds; the table’s per-task rounded figures sum to 1,863. A scratch manifest with 97 additional entries made `sweep-costs.py --fit` report **8,047 of 8,280 seconds** and **4,054 of 4,080 seconds**. CX2-2 concerns the proposed conditional remedy.
- **H:** The scratch pricing run above was repeated. I did not repeat all newly stated RUN measurements.
- **I:** CX2-5 identifies a contradiction. I did not complete a full cross-document audit of every stated fact.

## Not checked

- **A–B:** Every clause, named case and round 1 repair was not independently exercised.
- **C:** I did not patch the shared reader in the scratch archive and rerun all repository document, suite and mutation-anchor comparisons.
- **D–E:** The requested scratch implementations and complete regression comparisons were not run.
- **F:** I did not independently establish every consumed name beyond the task-order checker and the lines discussed above.
- **G:** I did not run the complete capacity suite after changing the ceiling; the capacity-table drift was directly evaluated.
- **H:** Docker, old-git, served-page, and the other corrected measurement trials were not rerun.
- **I:** The complete plan/spec consistency audit remains open.
- The loosening checks omitted below were not established well enough to answer. Their merge-gate answers remain on HOLD.

## Loosening answers
LOOSENING-CHECK 9fa50bc4c0f4: not a loosening
LOOSENING-CHECK 5a626b4f26a2: not a loosening
LOOSENING-CHECK d319fb1371c8: not a loosening
LOOSENING-CHECK 97e88d3aecb0: not a loosening
LOOSENING-CHECK 90dff0d38df7: not a loosening
LOOSENING-CHECK d09c57408835: not a loosening
LOOSENING-CHECK 85ea836f693e: not a loosening
LOOSENING-CHECK 02e2b0e25f77: not a loosening
VERDICT: NOT CONVERGED
