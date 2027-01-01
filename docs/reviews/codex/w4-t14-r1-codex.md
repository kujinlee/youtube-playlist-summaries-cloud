<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — Major — [backlog row 1115](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/w4-t14/docs/backlog.md:1088): the completed result omits required project inputs.**

The row says that a new project with only the shipped files builds the page with one command, and marks done a fail condition covering an empty folder with its own Git history. CI’s successful project also has project documents, an asks directory, a fetched `origin`, and a stand-in `gh`. The approved spec explicitly keeps the remote and `gh` mandatory.

Evidence:

```text
$ rg -n -A12 '^def wave4_world' scripts/check-explain-waves.py
5069-    """A new project that ships wave 4: the subset's files, the three template documents and an empty folder
5070-    of asks ...; its bare origin, fetched ...; and a `gh` of its own.
5073-    given = {**two_documents(ctx.src), THREADS: threads, f"{ASKS}/.gitkeep": "", ...}
5081-    return Project(world, tree, stand_in_gh(world, log)
```

```text
$ rg -n 'a remote `origin`|a logged-in `gh`|Making `gh`' docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md
247:| R5 | a remote `origin` | 2 ... | ... none ...
248:| R6 | a logged-in `gh` ... | 2 ... | ... none ...
258:... Making `gh`, the remote or the ledger optional (owner decision).
```

The named CI log likewise reports R5 and R6 MET because each exits 2 and writes no page when there is no snapshot. **Smallest fix:** state the prerequisites in the result and reconcile the row’s fail condition and done status with the approved scope. As written, the row’s broader fail condition remains open.

**CX1-2 — Minor — [backlog row 1115](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/w4-t14/docs/backlog.md:1088): the historical diagnosis is stated as current.**

The row says “today: the plain command stops because the page runner is not shipped,” then says the same command now builds the page. The CI output records the latter behavior:

```text
$ gh run view 53080945393 --job 164370460736 --log
... MET: w4-plain-builds — rc 0, docs/explainers/goal-tree.html written, nothing under the home folder
```

**Smallest fix:** date the diagnosis or change “today” to “before this work.”

**CX1-3 — Minor — [acceptance hours](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/w4-t14/docs/marketplace/wave-4-acceptance.md:81), [spend summary](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/w4-t14/docs/marketplace/spend-log.md:661), and the roadmap tick: the recorded elapsed intervals do not establish a lower bound on active hours spent.**

The 1,951.9-minute arithmetic is reproducible, but the record says three included runs each span about 85 minutes when the Mac was asleep. Omitted work makes the total incomplete, while included idle time inflates it; without knowing how those amounts compare, the figure is not established as a lower bound on active work.

```text
$ rg -n 'lower bound|about 85' docs/marketplace/spend-log.md docs/marketplace/wave-4-acceptance.md
docs/marketplace/spend-log.md:555: ... (Task 3 build, Task 6 r1 fold, Task 11 r1 fold) include about 85 minutes in which nothing ran.
docs/marketplace/spend-log.md:661:**Read both as lower bounds.**
docs/marketplace/wave-4-acceptance.md:88:**The hours are a lower bound.**
docs/marketplace/wave-4-acceptance.md:96:In the other direction, three runs include about 85 minutes in which the Mac was asleep.
```

**Smallest fix:** call the figures sums and ratios of recorded run elapsed time, state that they include idle time and omit work, and avoid calling them lower bounds on hours spent unless that bound is established.

## Held

- **A:** Opened GitHub runs **53080945393**, job 164370460736, and **52979849463**, attempt 2, job 164179382621. For W4-2, the head, job, step conclusion and 03:29:01–03:34:58 UTC times match. All 37 target lines and their counts match the job log. GitHub reports the tested merge commit’s tree as `c6b9b64125868c1e67ac73b6353101545b109718`, also the tree of merged commit `71b7b3274`.
- **B:** `git log origin/master` identifies #826, #828, #830, #832 and #834 as the wave PRs. Manifest diffs show additions in each of the four build PRs. Their listed PR heads have the same trees as their respective merged commits. GitHub reports success for their listed runs and growth steps; #832 attempt 2’s sweep-complete job also reports success.
- **C:** A script read the manifests at both named commits: all ten displayed pairs match, and none of the 126 base lists is shorter or deleted. It counted 86 spend rows: 12 builds, 11 folds and 63 reviews. Summing the checker’s rounded task totals gave 1,951.9 minutes, 32.5 hours, and ratios 1.69 and 2.17. CX1-3 qualifies the lower-bound claim.
- **D:** The r6, r7 and r8 verdict timestamps, converted from UTC to PST and rounded to minutes, match the added lines. The spend checker reports all three measured and zero refusals.
- **E:** The roadmap identifies the build PRs and CI result. The backlog completion claim and its retained diagnosis have the defects in CX1-1 and CX1-2.
- **F:** `git diff --name-only origin/master...HEAD` lists only the four documents. No script, mutation list or pin is changed. The present-tense backlog statement is addressed in CX1-2.

## Not checked

- **A:** No separate browser or macOS page trial was run; the acceptance record itself says the CI step does not establish those.
- **B:** GitHub returned HTTP 502 twice when `gh run view` requested the full job list for #832 attempt 2. The attempt, growth job and sweep-complete job were checked through individual GET endpoints, but I did not independently count its 144 shard jobs.
- **C:** Active time during omitted work was not reconstructed; the log does not record it.
- **D:** No session transcript content was opened or printed.
- **E:** I did not run a new-project build; the finding uses the approved scope, fixture construction and named CI output.
- **F:** No repository file was changed.

VERDICT: NOT CONVERGED
