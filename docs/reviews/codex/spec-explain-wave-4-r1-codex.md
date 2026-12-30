<!-- codex-review: model=gpt-6.1-terra effort=high -->

**VERDICT: NOT CONVERGED.** The acceptance conditions contain contradictions and can pass without delivering the features they name. The runner alternative is also materially mispriced, and two facts rows did not reproduce as written.

**CX-1 — MAJOR — (c), [§1, P4 and §2 table](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:75)**  
**Input:** A world without `docs/goal-tree-answers.json` or `.claude/inflight.jsonl`, using the table’s specified successful build.  
**What happens:** P4 applies to *every* table row and requires a message naming the missing file or step. The table says both absences build successfully and remain so. A normal successful build need not print either absence, so it can satisfy the table and fail P4. The `master` row has the same problem after its successful build.  
**Should happen:** P4 must distinguish successful optional-input cases from refusals, with an observable result for each.  
**Evidence:** In the scratch world, the stand-in-`gh` build succeeded without either file and printed neither absence.

**CX-2 — MAJOR — (c), [§1, P6 and P7](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:87)**  
**Input:** Build features before goal tree; separately, ship an empty `.claude/commands/goal-tree.md`.  
**What happens:** Wave 3 deliberately omits links when the target page is absent. P6’s “each link” assertion then passes over zero links after the goal tree is subsequently built, unless features is rebuilt. P7 accepts an empty command file: it exists and names neither an outside script nor a port, but prints nothing. Both items can pass while their promised capabilities are missing.  
**Should happen:** The observations must require the expected links after the stated build sequence and require the shipped command to produce the tree.  
**Evidence:** The scratch features build before copying the goal tree reported `not linked … goal-tree`; after copying it and rebuilding, it produced four links. P7’s two stated predicates accept an empty file.

**CX-3 — MAJOR — (c), [§1, “The world”](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:108)**  
**Input:** Create an empty `docs/asks/`, stage the world, and make its one commit.  
**What happens:** Git does not track empty directories, so the specified “empty tracked `docs/asks/`” cannot exist. A fresh checkout lacks that directory and the page build refuses it.  
**Should happen:** The world must specify a tracked placeholder or another concrete way to preserve the empty store.  
**Evidence:** The scratch world’s commit contained no `docs/asks/` entry; removing the untracked directory made `goal-tree.py --out o.html` exit 2 with `docs/asks/ is missing`. The shipped ask-store checker itself names `.gitkeep` for this purpose.

**CX-4 — MAJOR — (b), [F13 and F21](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:182)**  
**Input:** Run `--print`, add `scripts/backlog-status-migration.json` with `{"pending":{}}`, then run `--print` again, as F13 states. Similarly, add the ledger entry and ask and run `--print`, as F21 states.  
**What happens:** `--print` replays the previously logged snapshot. In F13 the output remained identical and the waiting row did not appear. The stated outputs appeared only after running `--snapshot --print`; the same fresh snapshot was needed to observe the new F21 inputs.  
**Should happen:** The facts must state and run the snapshot command that produces the claimed outputs.  
**Evidence:** Scratch runs of both F13 variants, followed by `--snapshot --print`; the latter showed `waiting until picked: 1 … backlog #3`. A fresh F21 snapshot showed both the ask and the ledger entry.

**CX-5 — MAJOR — (b), [F19 and §4 cut 5 risk](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:188)**  
**Input:** Count lines containing `master` before each file’s first self-test function.  
**What happens:** The counts are 89 for `goal-tree.py` and 18 for `session-state.py`, rather than 30 and 7. The other two counts reproduce as 3 and 2. The cited risk repeats the 30-line figure.  
**Should happen:** The row must give the actual count or the precise narrower counting command and what it measures.  
**Evidence:** A Python line count ending at the first self-test definition in each of the four named files.

**CX-6 — MINOR — (c), [§6, question 1, option A](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:227)**  
**Input:** Measure `regen-pages` closure against the proposed wave-4 subset, rather than against wave 2.  
**What happens:** The table says installing the runner adds 14 components and 8.75 hours. Most are already in the proposed wave-4 set. The closure check reports four outside components: `gen-goals-page`, `hook-regen-backlog-page`, `hook-regen-goals-page`, and `regen-pages`, whose inventory estimates total 3.0 hours. This materially changes the comparison presented to the owner.  
**Should happen:** The option should price additions relative to this wave’s proposed subset and state any remaining unmeasured work.  
**Evidence:** `check-shipping-sets.py --component-closure` against the scratch 24-component map, followed by a lookup of those four inventory rows.

**CX-7 — MAJOR — (a), [§2 input table, §1 P3, and §6 question 1](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:138)**  
**Input:** Audit the cited facts against these present-behaviour claims.  
**What happens:** The citation `[F6]–[F12]` does not establish the table’s absent-ledger, absent-answers, or corrupt-ledger outcomes; none of those rows tests those inputs. F11 shows links in HTML but does not establish P3’s claim that they fail HTTP checks. Question 1 says “nothing works without `--out`,” although F6 itself records successful `--agenda` after a snapshot. The §4 statement that an absent migration record makes every row old-style has no fact citation, even though F13 is the relevant row.  
**Should happen:** Each present-behaviour claim needs a fact that actually demonstrates it, or an explicit NOT RUN; the question’s today column must reflect the working commands.  
**Evidence:** Compared the fact commands and outputs with the claims; ran F6 and inspected F11’s generated HTML.

**CX-8 — MAJOR — (a), [opening facts claim and §1 “Not claimed”](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-spec/docs/superpowers/specs/2026-12-29-explain-plugin-wave-4-design.md:9)**  
**Input:** Read the assertions that every fact row was run and that every run used a stand-in `gh`.  
**What happens:** F3 and F20 are explicitly READ rows; F8 explicitly says it ran real `gh` before the stand-in. F8 therefore also does not support the blanket statement that every run used a stand-in. The cut-8 claim that the nightly lines “can never be answered” is stronger than F17, which records only one response. In my scratch run the stand-in answered the sweep-issues query with `[]`, and the report said `SWEEP-RED ISSUES: none open`.  
**Should happen:** The provenance claims must match the runs and distinguish an unavailable project-specific signal from one that can never be answered.  
**Evidence:** Read F3, F8, F17 and F20; ran `session-state.py` in the scratch world with the marker-writing stand-in.

## Held

- The trial cumulative 24-component subset passed the repository closure check with `0 gaps`; the check also reported unresolved loads, so that result alone does not establish runtime closure.
- F1, F2, F4–F7, F9–F12, F14 and F18 reproduced their stated material results. The cut hours sum to 7.5, and the section 2 total sums to 11.5.
- P1 has observable map, closure and CI predicates. P2 has observable exit, output-path and repository-refusal predicates. P3’s stated checks can detect missing template IDs, misplaced tested thread, missing tested waiting entries and the named unwanted text. P5 can detect a missing route, question box or successful JSON response. P8 can detect a failing or undersized suite and either missing named page element. These observations do not establish untested cases beyond their stated inputs.
- The binding H4 record says the next-project bar, goal tree as-is with coordination conventions documented, and no publication. I found no cut explicitly directing publication.

## Not checked

**Suite:** I ran or partially ran **17 of 21 rows**; **12 fully reproduced**, **2 differed** as reported above, and **3 were partial**: F8’s real-`gh` half was prohibited, F17 depended on unspecified stand-in responses, and F21’s output required the additional snapshot command. F3 and F20 are READ rows, not runnable commands. F15 was not run: its server request executes the real goal-tree query, whereas the safety instruction requires test-executed programs to be marker-writing stand-ins. F16 was not run because its suites execute subprocesses whose safety under the stated stand-in constraint was not established.

I did not complete an exhaustive runtime-path audit of every shipped component or prove that all callers and required CI/mutation declarations are covered. I did not test a real GitHub login or browser. No tracked file was changed, no network command was run, and the owner’s server was not contacted.

VERDICT: NOT CONVERGED
