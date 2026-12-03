<!-- codex-review: model=gpt-6.1-terra -->

PROOF OF SUBJECT

```text
21529563ee75c3159a17762e784269a980f4f472
21529563 Spec review r1 coordinator doc, backlog #811: 22 findings folded at 79072072
```

1. **High — The capacity gate does not cover every way CI starts, and can miss the commands it names.** [Spec:380](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/concurrency-spec-811/docs/superpowers/specs/2026-12-03-concurrency-control-design.md:380), [spec:416](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/concurrency-spec-811/docs/superpowers/specs/2026-12-03-concurrency-control-design.md:416). A PreToolUse Bash hook sees the outer command, not necessarily the `git push` or `gh` invocation inside a Python script, shell script, alias, or Git operation. In particular, the table names `batch-ci.py` operations but does not specify how their subprocesses obtain reservations. Scheduled workflows also start without a command; the spec expressly excludes the nightly schedule from the count. [strace-measure.yml:14](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/concurrency-spec-811/.github/workflows/strace-measure.yml:14) adds a path-filtered PR workflow with six shards and a dispatch trigger, absent from the resource table. The seeded tests of table rows do not establish coverage of these routes. The stated “every command” and “no run is started beside another” outcomes therefore do not hold.

2. **High — Excluding the target PR’s run can admit overlapping work without ensuring replacement.** [Spec:391](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/concurrency-spec-811/docs/superpowers/specs/2026-12-03-concurrency-control-design.md:391), [spec:401](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/concurrency-spec-811/docs/superpowers/specs/2026-12-03-concurrency-control-design.md:401). The design treats a PR as having one replaceable run, but its workflows have separate concurrency behavior and a PR can also have a manually rerun or dispatched workflow. Excluding the PR’s entire run inventory without establishing which specific runs the event cancels can allow additional work while old work continues. The independent one-PR and one-batch limits also explicitly allow a full PR run and a full batch sweep together, contrary to [the S1 effect](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/concurrency-spec-811/docs/superpowers/specs/2026-12-03-concurrency-control-design.md:514) and the claim that a second run adds no throughput. Master-push jobs and scheduled jobs are additionally uncapped.

3. **High — The ticket lease can displace a still-working holder.** [Spec:327](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/concurrency-spec-811/docs/superpowers/specs/2026-12-03-concurrency-control-design.md:327). Hook activity is not a heartbeat: a subagent can make a long Bash call or run a background process with no subsequent checked call. Once expiry and the last-seen interval pass, a second grant can succeed while the first process still writes. Refusing the old holder’s *next* checked write cannot fence that already-running process. The falsifier at line 374 tests an expired holder only while nobody else holds the resource, so it does not observe this failure.

4. **Medium — Existing line citations contradict the measured “zero” claim.** [Spec:195](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/concurrency-spec-811/docs/superpowers/specs/2026-12-03-concurrency-control-design.md:195). At the measurement commit, `git grep 'backlog\.md:[0-9]'` finds, for example, [architecture-review-2026-09-25-decision-family.md:78](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/concurrency-spec-811/docs/reviews/architecture-review-2026-09-25-decision-family.md:78), which identifies a backlog row by line. Current docs also contain HTML citations and local links. The spec correctly says line citations break, but its “0 files” measurement and implied absence of affected citations are false.

5. **Medium — The replay is reproducible, but its same-row result and downstream saving are stronger than its observation.** [Spec:91](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/concurrency-spec-811/docs/superpowers/specs/2026-12-03-concurrency-control-design.md:91), [Appendix A:707](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/concurrency-spec-811/docs/superpowers/specs/2026-12-03-concurrency-control-design.md:707). `changed[first] & changed[second]` establishes that both commits changed a row somewhere, not that the conflicting hunks are in that row. Conversely, treating every remaining path conflict as eliminated by a row split assumes the representation and ordering introduce no other conflicts. Thus 6 is a count of pairs with both a backlog conflict and a shared changed row; 21 and 12 are modeled scenarios, not measured results of the implementation. The prose sometimes calls them what the separation “would” remove.

6. **Medium — The post-shipment replay cannot test the migrated ledgers as written.** [Spec:283](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/concurrency-spec-811/docs/superpowers/specs/2026-12-03-concurrency-control-design.md:283), [spec:647](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/concurrency-spec-811/docs/superpowers/specs/2026-12-03-concurrency-control-design.md:647). Appendix A hard-codes the three old paths, parses rows only from `docs/backlog.md`, and tests membership against those exact paths. After migration, conflicting `docs/backlog/<N>.md` or log-directory paths are not recognized as ledger paths, and row-only changes do not populate `changed`. Merely changing `START` and `END` cannot run the stated layer-1 falsifier or remeasure the pin trigger.

7. **Medium — The reader inventory and its arithmetic are not independently reproducible as stated.** [Spec:228](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/concurrency-spec-811/docs/superpowers/specs/2026-12-03-concurrency-control-design.md:228). The table sums to 27, but no actual grep expression is supplied for the claimed direct-read count, and variable-based reads are acknowledged as omitted. “Seven content readers” is nevertheless presented as a count. The scan also finds [sweep-costs.py:43](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/concurrency-spec-811/scripts/sweep-costs.py:43), which describes a writer workflow that must change with the sweep ledger, and [strace-measure.yml](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/concurrency-spec-811/.github/workflows/strace-measure.yml:14), a CI dependency omitted from the capacity inventory. For the pin ledger, [check-merge-ready.py:1416](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/concurrency-spec-811/scripts/check-merge-ready.py:1416) and `check-plan-code.py` consume the pin file; it is not migrated, but they are material readers of the requested fourth path.

8. **Low — Appendix A’s read-only claim is inaccurate.** [Spec:688](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/concurrency-spec-811/docs/superpowers/specs/2026-12-03-concurrency-control-design.md:688). `git merge-tree --write-tree` writes tree objects to the Git object database. The appendix is reproducible, but it is not a no-write operation.

Round-one fix verification, against the current text:

| Finding | Result | Evidence |
|---|---|---|
| X-F1 | **Holds** | Fixed commit range and runnable Appendix A reproduce the printed replay counts; see finding 8 for its write claim. |
| X-F2 | **Holds** | Section and cutover order are stored per row; both table shapes are specified. |
| X-F3 | **Does not hold** | Historical loading and walk are specified, but the claim that no line citations exist is false; finding 4. |
| X-F4 | **Holds** | Whole-tree validation replaces P6; store operations share a lock and have a race test. |
| X-F5 | **Holds** | Payload uncertainty, symlink resolution, shell escapes, and four audit sets are stated; the live probe remains a prerequisite. |
| X-F6 | **Does not hold** | Command wrappers and scheduled events remain uncovered; finding 1. |
| X-F7 | **Does not hold** | The arithmetic is corrected and incompleteness disclosed, but the 27-line count lacks a reproducible query and seven readers remains a stronger count than established; finding 7. |
| X-F8 | **Does not hold** | Layer 4 is narrowed, but the post-migration layer-1 falsifier cannot observe the new paths; finding 6. |
| X-F9 | **Does not hold** | The shared-row count is qualified in the code but treated as the effect of the split in prose; finding 5. |
| C-H1 | **Does not hold** | PR creation is listed, but the complete gate and replacement assumptions fail; findings 1–2. |
| C-H2 | **Holds** | Capacity is S1 and section 8 states what backlog separation would and would not change. |
| C-H3 | **Holds** | Section/order metadata and both headers make byte-equality an implementable requirement. |
| C-H4 | **Holds** | Tickets are limited to exclusive resources; the symptom uses merge-tree. |
| C-H5 | **Holds** | First-use identity binding and the unbound-ticket limitation are explicit, subject to the required payload probe. |
| C-H6 | **Holds** | Q2 identifies the lost single rendered table and requires historical reconstruction. |
| C-M1 | **Holds** | File allow lists were removed and existing briefs described as deny lists. |
| C-M2 | **Does not hold** | Last-seen activity does not fence a long-running holder; finding 3. |
| C-M3 | **Holds** | One lock covers ticket-store operations, with a concurrent-grant test. |
| C-M4 | **Holds** | The two named scripts are required to acquire their own resources. |
| C-L1 | **Holds** | The two mechanical decisions are D1 and D2. |
| C-L2 | **Holds in the spec** | Questions are sequential and option descriptions are present. The walkthrough’s rendered behavior was not independently tested. |
| C-L3 | **Does not fully hold** | Master and schema jobs are listed, but the additional conditional strace workflow is omitted; finding 1. |

The shared Git common directory was verified for this linked worktree. The spec accurately bounds shell, `python -c`, Git and symlink enforcement: shell and Git writes escape the Edit/Write hook, while the proposed audit observes ledger changes afterward; `agent_id` is measured for Bash only. The allocator’s shared lock covers linked worktrees in this clone, not other clones. No proposed change to ADR-0001 or ADR-0007 was identified; Q2 explicitly asks the owner to decide the change to the recorded backlog-rendering decision.

| Check | rc | Result |
|---|---:|---|
| Subject, status and Git common directory | 0 | HEAD confirmed; linked worktree resolves to the main checkout’s Git directory |
| Read spec, round-one reviews and coordinator dispositions | 0 | Dispositions assessed above |
| Read `CONTEXT.md`, ADR files, requested backlog rows and script docstrings | 0 | Used for scope and design checks |
| Run Appendix A | 0 | All printed replay counts reproduced |
| Search requested directories for ledger paths and basenames | 0 | Checked reader and path references; five matching mutation manifests reproduced |
| Check backlog size and line citations at measurement commit | 0 | 1,881,541 bytes reproduced; line citations found |
| Inspect workflow triggers and capacity paths | 0 | Conditional six-shard workflow and scheduled events identified |

**NOT RUN:** GitHub calls; live subagent payload or hook probes; CI and mutation suites; a complete independent reconstruction of the 27 direct-read lines, 745-row count, shard count, or every reader’s runtime behavior; walkthrough browser interaction. No findings were filed. The review command wrote a temporary search-output file under `/tmp`, and the replay may have written Git objects; no tracked repository files were changed.

VERDICT: NOT CONVERGED
