<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — BLOCKER — G6, lines 106–120: a refusal must leave no page.**  
The claim is that every refusing row must “leave a page behind” false. Applied after an earlier successful build, that requires removing the existing served page. Wave 4 explicitly preserves an earlier page on a refusal that writes none: its P4(c) says the page “has the bytes it had before the run, or is absent if it was absent.” Building literally to G6 can therefore erase this repository’s served page.  
**Smallest fix:** Run each refusing case both with and without an existing page; require the existing page’s bytes to remain unchanged, and require no page to be created in the other case.

**CX1-2 — MAJOR — G1 and T1, lines 76–79 and 241: the proposed closure test cannot pass for the stated subset.**  
Running the specified command against wave 4 returned exit 1, `outside: gen-goals-page`, **and 13 `missing:` components**, including `goal-tree` and `session-state`. The checker says at `scripts/check-shipping-sets.py:1150` that exit 0 requires *equality* between the generator’s transitive closure and the whole subset. Adding only `gen-goals-page` to the existing 24 therefore still leaves those 13 missing. A build could manufacture unrelated dependency edges to satisfy equality while leaving the actual shipping set inadequately checked.  
**Smallest fix:** Check that the generator’s closure has no components outside wave 5, and separately check the shipping set’s closure and membership. Correct T1 to include the `missing:` output.

**CX1-3 — MAJOR — §1 and question 1, lines 31–46 and 196–206: the page comparison is false and incomplete.**  
In a scratch world, a valid data file with `roots: {"welcome-screen":{"label":"welcome","detail":""}}` and `depends: {"1":["survives","welcome-screen",""]}` produced this on the goals card:

```text
Backlog hanging off it
backlog #1 · survives
```

The goal tree also showed `queued · backlog #1`. Thus the table’s blanket “no” for backlog rows on both pages is false: the pages select and describe rows differently. The same trial committed documents for **two** goals in `Example (#42)`; both goals cards showed `PR #42 … on 3 documents`. That cross-document fan-out is a fifth useful thing omitted from the comparison. Also, `scripts/gen-goals-page.py:825–826` selects the plan’s status when a pair has one, so the card does not show **each** document’s declared status. At lines 605 and 953–960 it chooses the newest document with milestones, which can be a spec rather than a plan.  
**Smallest fix:** Compare the actual selection and display of backlog rows, distinguish pair status from each document’s status and a milestone spine from a plan, and add PR fan-out. Reassess question 1 against the corrected table.

**CX1-4 — MAJOR — §2, G2 and G5: a ninth cut is missing.**  
In a scratch project on `main`, with no remote, no `gh` and no commit, I built the backlog and features pages, then the goals page. The goals page built with filled cards; the goal-tree command exited 2 because `origin` and `gh` were absent. Counts from the resulting pages were:

```text
features exists True  links /goals 0
goal-tree exists False
goals exists True     links /goal-tree 4
```

The existing features page did not acquire links when goals was built, while goals linked to a page that could not be built. G5 tests a world where all three other pages have already been built; it does not cover this owner’s sequence. The wave 4 spec’s F14 also records that a features page must be rebuilt to acquire later pages’ links.  
**Smallest fix:** Add the build-order and absent-page cuts, specify how links become current and how absent targets are handled, and test the sequence. Preserve wave 4’s explicit remote/`gh` requirement unless the owner chooses to change it.

**CX1-5 — MAJOR — G2, lines 81–86: a wrong build can pass.**  
The item checks that `goals.html` exists, but not that this invocation wrote it or that its cards contain the project’s nodes. A generator that exits 0 without updating a pre-existing page containing one question box meets the stated checks in the populated page-root world; a generator that writes a question box and no cards can also satisfy the empty-world checks.  
**Smallest fix:** Record the page before the command, require this run to write it, and check the expected node IDs and representative content.

**CX1-6 — MAJOR — G3, lines 88–94: the two examples do not establish correct cards.**  
A build can render the four changed values for the example goal, while dropping a second goal’s documents, the plan name, or every milestone except the changed one. Neither world as specified has to contain a second documented goal, and none of those omissions makes a shown value false or makes the example goal “a name only.” My two-goal scratch build produced three documents across two cards, so this is a normal project shape, not a hypothetical input outside the page’s domain.  
**Smallest fix:** Include two documented goals, assert each document appears under the right node, and assert the complete expected pairs and milestones, including absence and status cases.

**CX1-7 — MAJOR — G4, lines 96–99: repository-specific text can remain while the item passes.**  
The item only rejects uncounted file counts and nonexistent paths. The generator’s line 1050 contains the repository-specific text `(ADR-0016)` alongside `docs/features.md`; that path exists in the world, so retaining the ADR reference passes G4. Likewise, a repository-specific sentence containing neither a count nor a path passes.  
**Smallest fix:** Assert the specific unwanted claims are absent, including the bare ADR reference, and test that any replacement claims are derived from the project.

**CX1-8 — MAJOR — G5, lines 101–104: working HTTP responses do not prove links reach the intended cards.**  
A build can link every feature and tree card to `/goals#goal-wrong`: `/goals` returns 200, and every card has a link to `/goals`, so G5 passes even though every fragment is wrong. Wave 4 P6 explicitly checks that each fragment names an ID on its destination.  
**Smallest fix:** Require each source node’s link to use its own slug and verify that the target page contains that ID. Include the absent-page case in CX1-4.

**CX1-9 — MAJOR — G7 and G8, lines 122–130: both regression items admit broken builds.**  
For G7, a self-test that crashes with exit 2 passes “FAILS IF the suite exits 1”; so does an exit 4 with cases unexpectedly not run. For G8, the plan can list all changed lines as exceptions, including removal of cards or replacement of the page body; the item also does not require a newly built page to be compared rather than a stale one. Both builds are wrong for their owners while satisfying the literal predicates.  
**Smallest fix:** Require the exact permitted self-test result and account for every skipped case. Build fresh before and after, restrict and justify expected differences in the spec, and assert preservation of the repository’s meaningful page content.

**CX1-10 — MAJOR — §5 and question 2, lines 155 and 215–218: the draft reverses an approved decision and attributes unapproved work to it.**  
The approved [wave 3 checkers spec](docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-checkers-design.md) says at Q1 that the recommended and approved answer is **A: library only; `check-anchors.py` is not claimed to work**. Moving the floor, cutoff and folders into the data file is option **B**, which was not chosen. That spec does not approve moving `check-goal-status.py` exemptions into the data file either. Consequently, the recommendation that both checks “wait for … the approved checkers spec” conceals work and changes the earlier decision in silence.  
**Smallest fix:** State the approved choice accurately; price and present any reversal or new exemption mechanism as a decision for the owner.

**CX1-11 — MAJOR — §6 and question 1, lines 171–180 and 200–206: the estimate is not supported by the claimed rate.**  
The arithmetic `1,957 / 12 ≈ 163`, `4 × 163 / 60 ≈ 11`, and `1.5 × 9.3 ≈ 14` is sound. But twelve **build runs** are treated as twelve comparable future **tasks**, although the record calls them 12 builds, 11 folds and 63 reviews over Tasks 1–13. It does not establish that four proposed tasks will have the same review and fold distribution. The [acceptance record](docs/marketplace/wave-4-acceptance.md) also excludes Task 14, eight joint review rounds and their folds, and coordinator work, while including about 255 minutes of laptop sleep. The draft mentions some exclusions only in risks, yet presents 11–14 hours in the decision table as the cost before wave 6. The current spec review and any added cuts also have no demonstrated price.  
**Smallest fix:** Label the figures as a rough scenario, show the excluded work and sleep adjustment beside the owner’s options, and re-estimate after correcting the scope and tests.

**CX1-12 — MINOR — terminology and appendix, lines 18–24, 37–46 and T1: the reader is given inconsistent names and incomplete evidence.**  
[CONTEXT.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/CONTEXT.md:138) defines a *node* as the shared entity shown on all three pages, and distinguishes a goal-tree *thread* from an implementation plan. The draft says “one card per goal” and uses “threads” for the goal-tree work lines while the goals generator also calls paired documents threads. That obscures that all nodes, including features and trunks, get cards, and that the two thread notions differ. T1 also omits the `missing:` lines shown in CX1-2.  
**Smallest fix:** Define node and distinguish work threads from spec/plan pairs in the draft; transcribe T1’s complete material output.

## Held

- **A:** In the scratch pages, the features card showed the decision title, and the goals card showed the decision status, date and amendment count. The stronger table claims have the defects above.
- **B:** Repeated T3–T6 confirmed the missing-data refusal, backlog’s absent-means-empty behavior, rejection of the two-key file by backlog, and the plain goals command writing under the scratch home. The no-commit trial built filled goals cards after supplying data and a page root. The missing build-order cut is CX1-4.
- **C:** Concrete passing-but-wrong builds are identified for G1–G8 in CX1-1, CX1-2 and CX1-5 through CX1-9.
- **D:** T19 reproduced both repository-specific exemption failures. The scratch self-test reproduced T17’s `116/118` with the minimal data file. The preservation problem applies to every refusing G6 row.
- **E:** The hook closure command did report the four stated `outside:` components. Wave 4 explicitly left Refresh out and required a remote and `gh` for the tree.
- **F:** The acceptance record supports 86 runs, 1,951.9 minutes, 32.5 hours, 28.3 hours without the recorded sleep, and the 15.0- and 19.20-hour comparisons. The arithmetic is addressed in CX1-11.
- **G:** Deferring the goals page until after wave 6 changes the order approved in wave 4. The checker decision and cost presentation have the defects above.
- **H:** I repeated eight appendix rows at least in relevant part: T1, T3, T4, T5, T6, T13, T17 and T19. Their outputs supported the observations described above, except T1’s omitted `missing:` lines. Scratch files were deleted.

## Not checked

- **A:** I did not independently verify every cell of the comparison table against all three complete card bodies or serve them over HTTP.
- **B:** I did not test old Git, real `gh`, or every possible new-project sequence. The scratch trial used Python 3.14.4 and a stand-in `gh` where needed.
- **C:** The counterexamples are constructions against the written predicates, not implemented alternative builds.
- **D:** I did not rerun all nine G6 rows or verify each proposed after-state against this repository.
- **E:** I did not run the runner, hook or Refresh endpoint, or independently establish every future wave 6 consequence.
- **F:** I did not independently sum all 86 timestamp intervals or verify the inventory’s 3.5-hour figure.
- **G:** I did not exhaustively verify every consequence in all six options.
- **H:** T2, T7–T12, T14–T16, T18 and T20 were not all independently repeated; in particular I did not run the HTTP checks. No past session transcript was opened.

VERDICT: NOT CONVERGED
