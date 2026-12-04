# Architecture review (Phase 6) — explain wave 2 design spec, §7: how wave 2 is timed

- **Subject:** `docs/superpowers/specs/2026-12-02-explain-plugin-wave-2-design.md` at `d5d9f0d0`: §7 (*The
  calibration record*, spec:270-358), §8 Q10 (spec:536-554) and prerequisite P-T (spec:305-311). One component.
- **Armed by:** THRASHING. Three consecutive rounds each found a §7 defect that the previous round's fold created
  (§1 below).
- **Read first:** `docs/review-method.md` → *The stop condition* and *The arming condition — full account*;
  `CONTEXT.md`; `docs/adr/` (no ADR governs the spend log or the review verdicts; none is re-litigated); the two
  coordinator documents `explain-w2-spec-r{1,2}-coordinator.md`; the round 3 Claude half; backlog row 788
  (`docs/backlog.md:733`); `docs/marketplace/spend-log.md`, section *Wave 1 (explain plugin)*.
- **Changed by this review:** this file only. The spec is not edited, nothing is committed, nothing on GitHub.
- **Tagging:** **[M]** = measured by me this session (a file read at the cited line, or a command run).
  **[I]** = inferred, not measured.

## Conclusion

**Thrashing, in one mechanism, and a redesign removes it. The rest of round 3 is prose floor.**

1. **Root cause.** §7 tries to *prove* which runs belong to wave 2, by pattern-matching two stores it does not own
   (the harness's `subagents/*.meta.json` and the shared `docs/reviews/verdicts/` directory). Neither store has a
   field that means "wave". So each fold invents a membership rule, and the next round finds where the rule and the
   store disagree.
2. **What a redesign removes.** Drop the enumeration. The spend log is a **declared list**; each line cites **one
   record by its exact id**; a checker reads the minutes from that record and refuses a duplicate id. Round 3's H1
   (double count), L5 (prefix is not the house naming) and M2's duplicate half then cannot occur. M3 and the rest
   of M2 are answered in text.
3. **What this costs.** The claim "every prefixed run is listed" goes. It is replaced by a printed listing of
   unlisted runs that a reader judges; the listing never gates. The bound is stated: that the list is complete, and
   that a listed run belongs to the wave, rest on the coordinator's declaration.
4. **One fact §7 has wrong [M].** §7 says a Codex run leaves "nothing with a time" (spec:297). Wave 1 timed its 21
   Codex runs from `~/.codex/sessions/…/rollout-*.jsonl` (`spend-log.md:19`, and each Codex line's Source cell).
   The wrapper leaves nothing; the Codex CLI does. P-T is still worth keeping, for a different reason: it removes
   the *pairing* inference that `spend-log.md:27-28` admits to.
5. **One finding of mine [M].** In wave 1's log the grade `reconstructed` and §7's grade `measured` read the same
   source for a Claude run: the first and last record of the subagent transcript (`spend-log.md:16-18`; spec:314).
   The only difference §7 adds is *who reads it* (a script, not a hand) and *that the reading is reproducible*.
   §7 should say that, and stop implying a different source.

## 1. The thrashing evidence

| Round | Finding in §7 | Caused by | Redesign removes it? |
|---|---|---|---|
| r1 (Codex H3, Claude H2) | "written live" cannot be observed | the draft | yes: do not rest a grade on when a line was typed |
| r2 (Codex H1) | the tolerance join passes a line typed afterwards and refuses honest ones | r1 fold (added the join) | yes: no comparison against typed numbers. Done by the r2 fold |
| r2 (Codex H2) | a Codex run has no joinable timed record | r1 fold (the join needs one) | answered by P-T |
| r3 (Claude H1) | `w2-*.verdict.json` also matches Claude halves: exit 1, or a double count, or a ~0-minute `measured` run | r2 fold (added the glob and P-T) | **yes** for the first two cases: no glob. The third case is P-T's own text |
| r3 (Claude M2) | any agent id in the project passes; a duplicate passes | r2 fold (item 4) | **half**: duplicates refused by construction; wave membership is declared, not proven |
| r3 (Claude M3) | a `reconstructed` run's minutes have no stated source | r2 fold (typed lines "carry nothing") | no. Under-specified text; one sentence fixes it |
| r3 (Claude L5) | `w2-` matches 0 of 1133 descriptions and neither wave's review ids | r2 fold (the prefix) | **yes**: no prefix |

The r3 half's own read was "H1 is not join-shaped and is fixed by a field filter". The test in
`review-method.md:325` is not the shape of the finding but **can a redesign remove it?** H1, L5 and half of M2 all
come from one clause (item 3's enumeration, spec:322-326) and all go when it goes. That is a mechanism defect.

**What a patch would meet in round 4 [M], which is why I do not recommend patching item 3:**

- A glob wide enough for the house naming (`*w2-*`) matches this spec's own reviews (`explain-w2-spec-r1-codex`,
  `-r2-codex`, `-r3-claude` are in `docs/reviews/verdicts/` today). The spec's review is not wave-2 build work.
- `description` is free text and not unique: 1121 distinct values over 1134 `.meta.json` files; "Claude adversarial
  review r1" appears 4 times.
- `.meta.json` carries `spawnDepth`: 654 files say 0 and 480 say 1. What the two values mean was not determined.
  If one of them marks a run dispatched by another run, an enumeration counts the child inside the parent's span
  and again on its own.
- Of the 150 most recent subagent transcripts, 5 hold a gap of more than 30 minutes between two consecutive
  records. First-to-last is not always working time. Cause not determined (the wave-1 log states this bound at
  `spend-log.md:21-22`; §7 dropped it).
- `gitBranch` on a subagent record is not the worktree's branch: runs whose `cwd` is the `explain-w2-spec` worktree
  record `gitBranch: master` (6 of the 150 sampled; this run is one). Item 6's attribution rule
  (`cwd`/`gitBranch`, spec:344-346) leans on that field.

## 2. Root cause, at more length

Backlog row 788 asks for one thing: Start and End written live with `date`, **or** an owner ruling that transcript
timestamps are enough (`docs/backlog.md:733`). It does not ask for a proof that every run was counted.

Round 1 showed "live" is unobservable. From there each fold kept the word `measured` and moved its meaning:

1. r1 fold: `measured` = a typed line that agrees with a transcript within a tolerance.
2. r2 fold: `measured` = minutes read from a harness record, **plus** a proof that the list of runs is complete for
   everything carrying a prefix.

The second half of step 2 is the new surface. It needs a key that says "this run is wave 2". The harness assigns
no such key, and `docs/reviews/verdicts/` is written by two tools under one id grammar
(`record-review-verdict.py:424` [M]; `codex-review.py` `verdict_record`, the dict at `:853-867` [M]). A rule laid
over stores with other owners will keep meeting their real contents.

## 3. Options, priced against backlog row 788's intent

Row 788's intent, as I read it [I]: the wave-2 cost should not be a number the coordinator rebuilt by hand after
the fact, because that number feeds the ratio that re-prices waves 3–7 (spec §8 Q11).

| Option | What it is | Cost | Meets row 788? | Round 3 findings |
|---|---|---|---|---|
| **S — scope down (recommended)** | Declared list; each line cites one record by exact id; a checker reads the minutes; no enumeration; unlisted runs are printed, not gated; P-T narrowed | A checker script (as today) and P-T, size S each, unpriced, logged apart. Loses "every prefixed run is listed" | Yes, in the restated form: the minutes are read by a script from a record the coordinator did not write, reproducibly. Not in the literal form ("live"), which round 1 showed nothing can meet | H1, L5 removed; M2 half removed, half bounded; M3 answered |
| **R — one run registry** | A hook on the `Agent` tool and the Codex wrapper append one line per dispatch to a ledger, keyed by the harness's `tool_use` id | Size M or more: a new hook in `.claude/settings.json` (a `PreToolUse Agent` hook exists there already [M], so the seam is real), a ledger format, its guard, its mutation manifest, its own review rounds. **It still needs a wave key**: the hook sees a description, not a wave, so the membership problem moves into the hook unchanged | Yes, more strongly on ownership. No better on membership | H1, L5 removed; M2 not removed |
| **P — patch item 3** | Filter verdicts by `tool == "codex-review"`, widen the glob, add uniqueness | Smallest edit. The five facts under §1 are what round 4 finds | As today | H1 answered; L5 trades for a collision with the spec's own reviews |
| **F — drop `measured`, file it** | Wave 2 is logged as wave 1 was; the owner rules transcript timestamps sufficient (the alternative row 788 itself names) | Nothing built. The ratio stays `reconstructed`; Codex pairing stays an inference; a hand reading again | Only by the ruling | All four moot |

**Why S and not R.** R's real gain is that the ledger is written at dispatch, so a transcript that ages out loses
nothing. That is worth having, and it is not worth a hook, a format and a review cycle inside the wave whose point
is the backlog page. R also does not solve membership. File R as a backlog row; S does not block it.

**Why S and not F.** S costs one small script more than F and buys the one thing that was actually wrong with wave
1's record: it was a hand reading that nobody can re-run.

**How much P-T is worth [M].** Wave 1's log has 68 run lines and 1450 minutes. 21 lines are Codex runs and sum to
67 minutes, 4.6% of the total. So P-T decides the grade of under a twentieth of the minutes. It is kept because a
row can only grade `measured` if every run in it does, and because it replaces an admitted inference. If the owner
would rather not touch the wrapper, Q10-D below is the same design without it.

## 4. Replacement text for the fold

Apply to the spec at `d5d9f0d0`. Everything in §7 **above** "**Backlog #788's "live" requirement, restated.**"
(spec:270-287) stays as it is.

### 4a. Replace spec:289-358 (from "**Backlog #788's "live" requirement, restated.**" through the **FAILS IF** paragraph) with:

> **Backlog #788's "live" requirement, restated.** A run's minutes are `measured` when a script reads them from
> **a record the harness wrote during the run, named on the run's line by its exact id**. This is the same source
> wave 1's log was read from by hand (`docs/marketplace/spend-log.md:16-20`). What changes is that the reading is
> done by a checker anyone can re-run, and that a Codex run's record is tied to its review by the wrapper and not
> by an inference. It proves the run's duration from a source the coordinator did not author. It does not prove
> that the coordinator listed every run of the wave, nor that a listed run belongs to the wave: both are the
> coordinator's declaration (item 4 gives a reader the means to audit the first). The plan amends backlog #788's
> row to this wording.
>
> **What the harness records, independently of the coordinator.** Inspected this session (UTC):
>
> | Record | File | Seen |
> |---|---|---|
> | a Claude agent run, background or foreground | the run's `<session>/subagents/agent-<id>.jsonl`, every record carrying `timestamp`; a `.meta.json` beside it holds `description` and `toolUseId` | rounds 1 and 2; 1134 such files at the Phase 6 review |
> | a Codex run | the Codex CLI's own `~/.codex/sessions/…/rollout-*.jsonl`, which wave 1's log used (`spend-log.md:19`). **The wrapper writes nothing with a time**: `run_codex` (`scripts/codex-review.py:1311`) unlinks its message file (`:1375-1378`), and the verdict json (`verdict_record`, the dict at `:853-867`) has no timestamp. So a rollout file can be paired with a review only by start time, an inference (`spend-log.md:27-28`) | round 2; corrected by the Phase 6 review |
>
> **Prerequisite P-T (Codex timing), named here because the design needs it.** Before wave 2's first Codex run,
> `codex-review.py` records `started_at` and `ended_at` (UTC, ISO 8601) in the verdict json it already writes:
> taken in `main`, before the first `run_codex` call and after the last, so they span every attempt. They are
> passed to `verdict_record` as one optional argument that is **absent from the record when not passed**, the way
> `loosening_answers` is. `scripts/record-review-verdict.py` builds the Claude half's record from the same function
> (`:190`) and does not pass it. FAILS IF a verdict the changed wrapper writes after running Codex lacks either
> field; `ended_at` precedes `started_at`; a record whose `tool` is `record-review-verdict` carries either field;
> or the wrapper's `--self-test` has no case that goes red when the fields are dropped. Size S, logged apart from
> wave 2's rows like backlog #789/#790; it applies to every later wave. What it does not prove: that the committed
> file was not edited afterwards (git shows such an edit as a separate change to it).
>
> **Wave 2's design, recommended as §8 Q10-C** (subject to §8 Q9 and Q10):
>
> 1. **The spend log is a declared list of runs, and each line cites one record by exact id.** A Claude agent run
>    (build, fold, or a Claude review half) cites its agent id, the `<id>` of `agent-<id>.jsonl`, taken from the
>    `Agent` result. A Codex run cites its `--review-id`. A Claude review half is always an agent line and never a
>    review-id line. No name prefix is required and nothing is found by pattern.
> 2. **A run's minutes come from the record its line cites.** For an agent id: the one file `agent-<id>.jsonl`
>    under the project's transcript folder, first record's `timestamp` to last. For a review id: the one file
>    `docs/reviews/verdicts/<review-id>.verdict.json`, and only if its `tool` is `codex-review` and it carries
>    P-T's two fields; `started_at` to `ended_at`. The unit stays the inventory's: the sum of agent-run durations,
>    including review to convergence under the round cap. Elapsed time is labelled, not used. Bound, as wave 1's
>    log states it: a transcript's span can include time the run spent idle.
> 3. **A checker anyone can run on the owner's machine** (`spend-log --check-wave 2`, or the plan's name for it)
>    prints one line per listed run with its grade, its minutes and, for an agent run, the `description` its
>    `.meta.json` holds, so a reader can see what the cited run was.
>    - **`measured`**: the cited record was found and the minutes were read from it.
>    - **`reconstructed`**: no such record (a transcript aged out, a verdict with no P-T fields, a `tool` that is
>      not `codex-review`). The run's minutes are then the line's own typed Start and End, which the coordinator
>      takes with `date` at dispatch and at return, as backlog #788 first asked. These typed numbers are used
>      **only** for a `reconstructed` run, are labelled so, and are never compared with a harness record. A
>      `reconstructed` line with no typed Start and End is refused.
>    - The checker **exits 1** if two lines cite the same id; if an agent id matches more than one transcript file;
>      or if a line is `reconstructed` and has no typed Start and End. It **exits 2** (CANNOT RUN, never a pass) if
>      it cannot read the transcript folder or the verdicts directory at all. A missing record grades a run; it
>      does not fail the checker.
>    - A row's total is its `measured` minutes plus its `reconstructed` minutes, printed apart. The row is graded
>      `measured` only if every run in it is; otherwise it says how many minutes of how many are `reconstructed`,
>      and any ratio built on the row carries that grade.
> 4. **Unlisted runs are printed for a reader, not gated.** The spend log names the coordinating session ids. The
>    checker prints every subagent run in those sessions' folders that no line cites and whose first record falls
>    between the wave's earliest listed start and latest listed end, with its `description` and span. The
>    coordinator works several threads at once, so most of that listing is other work; nothing can tell the wave's
>    runs from the rest by rule, which is why this is a listing and not a check. It cannot fail on its content.
> 5. **The checker runs, and its whole output is committed beside the rows, before the wave's last merge.**
>    Transcripts are not in the repository: this project's folder holds 7 session files, the oldest dated
>    2026-11-02, which looks like a retention window of about 30 days. That window was not verified against the
>    harness's setting; a run whose transcript ages out before the check is graded `reconstructed` by item 3.
> 6. **Coordinator time is a third row**, labelled `estimated`, reported apart and never added to the ratio. The
>    plan states the attribution rule and, before wave 2 starts, runs it over wave 1's coordinating transcript and
>    records what it attributes. `gitBranch` is not used: subagent records whose `cwd` is a worktree were seen
>    carrying `gitBranch: master`. If no rule attributes the coordinator's time credibly, the row says
>    "not recorded", as wave 1's does, and that is stated, not hidden.
> 7. **Everything is priced before it starts.** The plan gives each task an argued figure in the inventory's unit,
>    cuts included. It records beside each the steering page's figure and the spec's figure, which differ (§8 Q11).
> 8. **Two rows**, as wave 1: cuts (E–I) and component work.
>
> What this proves: each `measured` minute was read by a re-runnable script from a record the harness wrote during
> the run that the line names, and no run is counted twice. What it does not prove: that every run of the wave is
> listed, or that a listed run is the wave's (both declared; item 4 is the audit aid); that a span holds no idle
> time; or that a committed verdict was not edited afterwards (P-T's bound).
>
> **FAILS IF** the plan's Task 1 is dispatched while any task has no argued figure; a Codex run of the wave is
> dispatched before P-T has merged; the checker of item 3 exits non-zero or CANNOT RUN at the wave's last merge;
> its output, item 4's listing included, is not committed beside the rows; either row is absent at the wave's last
> merge; or the wave-3 plan is written while either wave-2 row is absent. Under §8 Q10-D the second clause is
> dropped. Under §8 Q10-A or Q10-B the second, third and fourth clauses are replaced by that option's own, and the
> rows cannot be graded `measured`.

### 4b. Replace Q10's options (spec:538-554, the bullets C, A, B and the closing paragraph) with:

> - **C (recommended) — §7's design:** the spend log is a declared list; each line cites one harness record by
>   exact id (a Claude run's agent id; a Codex run's `--review-id`, timed by prerequisite P-T); a checker anyone
>   can run reads the minutes and grades each run `measured` or `reconstructed`; unlisted runs in the wave's window
>   are printed for a reader. It is the only option under which someone other than the coordinator can re-derive
>   the cost. Cost: a new checker script and P-T, both unpriced, logged apart from wave 2's rows like backlog
>   #789/#790; the checker runs only on the owner's machine, where the transcripts are; a Claude run whose
>   transcript ages out first (about 30 days, not verified) is graded `reconstructed` from its typed `date` pair;
>   **that the list is complete, and that each listed run is the wave's, is declared and not proven**; the
>   coordinator row stays `estimated` or "not recorded".
> - **D — C without P-T.** The wrapper is not changed. A Codex line cites its `~/.codex/sessions` rollout file, as
>   wave 1's did, paired with its review by start time, and is graded `reconstructed`. Cost: no row with a Codex
>   run in it can grade `measured`. Scale: in wave 1, Codex runs were 21 of 68 lines and 67 of 1450 minutes (4.6%).
> - **A — live `date` lines only, and a coordinator row** (the draft's recommendation, withdrawn at round 1). Cost:
>   nothing can check that a line was written live, so the grade rests on the coordinator's word; every End is late
>   by however long the coordinator takes to notice a return, so the minutes are biased upward.
> - **B — transcript timestamps are ruled sufficient, read by hand** (the alternative backlog #788 names). Cost:
>   the record is rebuilt by hand after the fact again and nobody can re-run the reading; a lost transcript loses
>   the line. An owner ruling makes it acceptable, not live.
>
> Not offered for wave 2, filed instead: **one run registry** written at dispatch by a hook on the `Agent` tool
> and by the Codex wrapper. It would survive transcript retention. It is a hook, a ledger format and their guards,
> and it still could not tell which wave a dispatch belongs to (Phase 6 review,
> `docs/reviews/coordinator/architecture-review-2026-12-02-w2-spec-timing.md`).
>
> Under A or B the wave-2 rows are graded `reconstructed`, as wave 1's are. Backlog #788's own FAILS IF ("written
> after the run ended") has the same unobservable wording; the plan amends that row to match the answer here.

### 4c. Three small edits elsewhere, so the spec agrees with itself

- **§2 done item 9** (spec:53-56): keep; it already says a missing record grades and does not fail. No edit needed.
- **§8 Q10's heading count and Q11-D** ("the first wave timed by the method §8 Q10 settles"): unchanged.
- **§9 "Harness records (§7)"** (spec:604-605): add "Phase 6 review: wave 1's Codex lines were timed from
  `~/.codex/sessions` rollout files (`spend-log.md:19`); the `spawnDepth` values and the >30-minute gaps in 5 of
  150 transcripts were counted, their causes not determined."

## 5. How each round 3 finding ends

| Finding | After §4 |
|---|---|
| H1, case 1 (exit 1 on an unlisted Claude verdict) | **Removed by construction.** Nothing enumerates the verdicts directory |
| H1, case 2 (a Claude half counted twice) | **Removed by construction.** A Claude half is an agent line only; a review-id line whose verdict's `tool` is not `codex-review` is not timed from it; duplicate ids exit 1 |
| H1, case 3 (P-T fields leak into the Claude record at ~0 minutes) | **Answered.** P-T passes the fields as an optional argument absent by default, and its FAILS IF names a `record-review-verdict` record carrying them |
| M2, duplicates | **Removed by construction.** Exit 1 |
| M2, a listed run that is not the wave's | **Answered with a bound.** Declared, not proven; the checker prints the run's `description` beside the line |
| M3 | **Answered.** A `reconstructed` run's minutes are its typed `date` pair, used only there |
| L5 | **Removed by construction.** There is no prefix |
| L4 (the tray, not §7) | Out of this review's component. The fold handles it as the r3 half proposes |

## 6. Owed outside the spec

- **A backlog row for option R** (the run registry), with the bound that it does not solve wave membership. The
  fold or the coordinator files it; this review changes no other file.
- **Row 788's wording** is amended by the plan, as the spec already says.

## 7. What I ran, and what I did not

| Command | Result |
|---|---|
| read `docs/backlog.md:733`; spec:255-358, :536-612; the r3 Claude half; the r2 coordinator document | quoted above |
| read `scripts/codex-review.py:845-870`, `:1090-1112`, `:1305-1318`, `:1365-1380`; `grep` for `verdict_record(` and `run_codex(` | the record dict has no timestamp; `main` (`:1381`) calls `run_codex` at `:1587` and `verdict_record` at `:1541` |
| read `scripts/record-review-verdict.py:183-196`, `:424` | builds its record from `_cx.verdict_record`, writes to the shared directory |
| `.claude/settings.json` hooks, listed by event and matcher | a `PreToolUse` hook on `Agent` exists (`usage-pace-spawn.sh`); no hook records a dispatch |
| `.meta.json` survey over this project's `*/subagents/` | 1134 files; `spawnDepth` 654 × 0, 480 × 1; 1121 distinct `description` values |
| the 150 most recent `agent-*.jsonl`: `cwd`, `gitBranch`, largest gap between consecutive records | 5 with a gap over 30 minutes; `gitBranch: master` on runs whose `cwd` is a worktree |
| `docs/marketplace/spend-log.md` run lines, summed by Source cell | 21 Codex lines, 67 minutes; 47 other lines, 1383 minutes; total 1450 = 871 + 579 |

**NOT RUN / not determined:** what `spawnDepth` 0 and 1 mean; why 5 transcripts hold a long gap; whether a
`codex exec` started by the wrapper always writes a rollout file (3 files exist under today's date; not matched to
runs); the ~30-day retention; the checker and P-T (neither is built); the coordinator-time rule against wave 1's
coordinating transcript. No ADR was found that bears on this component.
