# Architecture review (Phase 6) — the capacity gate's `capacity-docs` component (backlog #811, S1 Task 9)

Convened 2026-12-06 on THRASHING. `check-merge-ready.py --pr 708` holds PR #708: the build subject
`build-811-t9` carried fix-induced `capacity-docs` findings in round 4 (R4-CX-B2, R4-CX-B3, from the round-3
fold) and in round 5 (R5-CL-L1, R5-CL-L2, from the round-4 fold). Subject: the
`.claude/hooks/ci-capacity.sh` + `scripts/ci-capacity.py` row of `docs/process-checklists.md` → *Mechanically
enforced checks — the full rows*, at `3d9bd4e2` (branch `build-811-s1-t9`), and the code it describes
(`scripts/ci-capacity.py`, `scripts/batch-ci.py` `_ask`, `.claude/hooks/ci-capacity.sh`). No code is changed
by this review. The spec (`docs/superpowers/specs/2026-12-03-concurrency-control-design.md`, owner-approved)
is not changed and none of its decisions is moved. `CONTEXT.md` and `docs/adr/` were consulted; no ADR decides
what a checklists row holds and none is reopened.

## Verdict — REDESIGN (wording only): finish the round-4 cut. The row stops being a copy

**The class is alive after round 4, at a lower severity, and one more cut removes it.** Round 4 answered
"prose floor" and removed the row's restated DECISION CONDITIONS. It left the row's restated DEFINITIONS and
BOUNDS, and three of round 5's four findings sit in exactly those sentences.

1. **The row now states no rule of the gate.** What a heavy run is, the limit, reservations, CANNOT RUN,
   `--repair`, `unread` and the BOUND are stated once, in the module docstring of `scripts/ci-capacity.py`.
   The row says so and points there.
2. **The row keeps what no script says about itself:** how to type the override, when to open a draft pull
   request, the two situations where the gate is not running, and which line is the lagging check.
3. **Applied in this worktree, not committed.** One line of `docs/process-checklists.md`: 2,330 characters
   before, 1,418 after. Round 5's probe table needed 16 rows to cover the old row; the new row has seven
   sentences of fact.
4. **Backlog #843 (round 5's four LOW): three are removed by the cut, one moves.** See *The four LOW*.
5. **No script or check is recommended.** A check that every named symbol exists would have caught 0 of the
   15 `capacity-docs` findings (see *The candidates*).
6. **Nothing is NEEDS OWNER.** The rewritten row has had no review half. That is owed before the merge (see
   *The bet*).

## What the row is for, and who reads it

**Its reader is a person or agent who has already opened `docs/process-checklists.md` to act on the gate.**
MEASURED: a search of `docs/` (outside `docs/reviews/`, `docs/superpowers/`, `docs/backlog.md` and
`docs/explainers/`), `CONTEXT.md`, `AGENTS.md`, `.claude/commands` and `.agents` for `ci-capacity` finds the
row itself, the one-line spine row (`docs/dev-process.md`, *What is mechanically enforced*) and one roadmap
tick. No script reads the row. No refusal message points at it: the refusal names what is in flight and the
override itself (`scripts/ci-capacity.py` `_refusal`: "ONE line naming each heavy run in flight … and each
reservation held … then the override").

The spine row already says where the bound is: "best-effort, the bound is in the script". The full row then
restated it. That made three copies of the bound: spec §5.4, the module docstring (`BOUND (spec §5.4), stated:
…`) and the row.

**Where the copy came from: the plan asked for it.** Plan Task 9 Step 1
(`docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md`): "Put the full row (the command table of
§5.1, the bound of §5.4, P1–P8) in `docs/process-checklists.md`". The builder did what the step says. The
step is the defect: it orders a second copy of a table, a bound and eight plan decisions that the script
already owns, in a document nothing checks against the script.

**The row is an outlier among its peers.** MEASURED on this tree: the table has 29 rows; the median row is
343 characters; before this review the `ci-capacity` row was the longest, at 2,330.

## The class

**A prose sentence that restates what the code decides or defines, kept in a file no check reads against the
code. Each one is as precise as its author's last reading, and a reviewer who opens the code finds the
clause it left out.**

All 15 `capacity-docs` findings of the five rounds, by the kind of sentence they are about (classified for
this review from the round documents and the two halves they cite):

| Round | Findings | Restated code fact | Row's own sentence | Omission |
|---|---|---|---|---|
| 1 | R1-B2, R1-CL-M2, R1-CL-L1, R1-CL-L2 | 2 (B2 the silent commands, M2 layer 4's line) | 2 (L1 the draft rule, L2 the 60 s kill) | 0 |
| 3 | R3-CL-B1, B2, B3, L1 | 4 | 0 | 0 |
| 4 | R4-CX-B1, B2, B3 | 3 | 0 | 0 |
| 5 | R5-CL-L1, L2, L3, L4 | 3 (L1 the heavy definition, L3 the silent merge, L4 "at most 600 s") | 0 | 1 (L2) |
| **All** | **15** | **12** | **2** | **1** |

Round 2 carried no `capacity-docs` finding (its one finding was `capacity-price`).

- Round 3's fold answered four missing clauses by adding them. Round 4 found two of the added sentences
  overstated (`fail_hook` counts COUNTED starts; `_ask` accepts one id even beside the no-reservation line).
- Round 4's fold removed those sentences and named symbols in their place. Round 5 found one symbol that
  decides only part of the sentence it was attached to: the row said "Heavy: an unfinished `CI` run …
  (`is_heavy`)", and `is_heavy` reads the workflow, the event and the branch, never the status
  (`scripts/ci-capacity.py` `is_heavy`, `in_flight`, `heavy_in_flight`).
- The severity fell with each cut: three BLOCKER in round 3, three in round 4, none in round 5.

**Thrashing or prose floor?** Both words are true and they do not conflict. It is thrashing in the armed
sense: two consecutive rounds, one component, findings caused by the previous fold. Its cause is a prose
floor: the code did not move in any of the five rounds, only the restatement did. Round 4 named the right
cause and applied half the remedy. It deleted the sentences that restate `decide`, `_claimed`, `fail_hook`
and `_ask`, and kept the sentences that restate the heavy definition, the reservation's lifetime, the silent
commands and the bound. Round 5's L1, L3 and L4 are in three of the kept ones. They are not the tail of the
cut. They are what the cut did not reach.

**R5-CL-L2 is the opposite pull, and it shows why a rewrite could not converge.** L2 says the cut row no
longer names `--repair` or `unread`. A row judged as "the full account of the gate" is found incomplete
whenever it points. The same row judged as "true to the code" is found wrong whenever it restates. A
reviewer holding both standards has a finding against every possible row. The remedy is to pick one, in the
row's own text: the row now says it restates no rule and names where the account is, so an omitted rule is a
question about the docstring, never about the row.

**Can a redesign remove it?** Yes, and it needs no mechanism. The module docstring of `scripts/ci-capacity.py`
(75 lines) already states every fact the row restated, and it is edited in the same change as the code and
reviewed by every code round of Tasks 1 to 8. MEASURED against the docstring at `3d9bd4e2`:

| The row restated | The docstring's own words |
|---|---|
| heavy run, the limit | "A HEAVY RUN is one run of the workflow named `CI` … that is not completed. Whoever started it. THE LIMIT is 1 heavy run in flight" |
| the bound | "BOUND (spec §5.4), stated: … NOT covered, each by name: …" |
| reservations, the override, CANNOT RUN | "THE RESERVATION (Task 4). … ALLOW_CI_OVER_CAPACITY=1 turns a refusal into an admit that still records and a CANNOT RUN into rc 0 with the NOT RUN line, never a write." |
| `--repair` (R5-CL-L2) | "A corrupt file is CANNOT RUN naming `--repair`." |
| `unread` (R5-CL-L2) | "OUTSIDE HOME every spelled start is `unread` (plan P18/P19 …)" |
| a merge, and a parser crash (R5-CL-L3) | "A merge is not gated." and "a crash is a NOT RUN deny." |

Two facts the old row's bound carried are not in the module docstring's BOUND paragraph. Both have an owner:
"a command word BUILT at run time … is not spelled" is `has_trigger`'s docstring, and "the local merge
answer can differ from GitHub's when the base moves between the fetch and the push" is spec §5.4. The row
points at both files.

## The candidates

| Candidate | Price | Verdict |
|---|---|---|
| Leave the row; keep backlog #843 open | the row keeps its restated sentences, each a future finding; three known inaccuracies ship | **Rejected** |
| Fix the four LOW as backlog #843 proposes ("cite `heavy_in_flight`; name `--repair` and `unread` by symbol; …") | a sixth precise rewrite of the same sentences. Rounds 3 and 4 each did this and each fold was the next round's subject | **Rejected** |
| A check that every symbol the row names exists | a new script. Round 5's probe table found every named symbol EXISTS, and all 15 findings were about what a sentence SAYS. It would have caught 0 of 15 | **Rejected** |
| Generate the row from the docstring | a new generator and a regeneration gate, for one row. `docs/dev-process.md` already states the cheaper rule: "The script is the truth. These lines are pointers, not restatements" | **Rejected** |
| Reduce the row to one pointer and nothing else | loses four things no script says about itself: the override is a prefix on the command, the draft-pull-request rule, the two not-gating situations, the lagging check | **Rejected** |
| **Point at the docstring for every rule; keep only what to DO** | seven sentences remain that can still be wrong; a reader must open the script for the rules | **Chosen, applied** |

## The row as it now stands

What it keeps, and what each kept sentence was checked against in this review:

| Kept sentence | Read against |
|---|---|
| a `gh` or `git push` command that would start a second one is refused | `decide`: "REFUSE" when `len(heavy) + len(reservations) >= limit`; limit 1 in `scripts/ci-capacity.json` (round 5 probe 2) |
| Override: prefix the command (the hook reads the command, `--ask` the environment) | `hook`: `override = _override(command)`; round 5 probe 6 |
| open a draft pull request only when `--status` shows no heavy run; it counts GitHub's runs only | `status_lines` (round 5 probe 13); wording unchanged since the round-1 fold |
| a main checkout without the hook is NOT gated; `run-hook.sh` prints one NOT RUN line on stderr | `.claude/hooks/run-hook.sh`, the `ci-capacity*` branch of `usage_not_run`: one `echo … >&2; exit 1` |
| a hook killed at its 60 s timeout is NOT gated and nothing of ours prints | `.claude/settings.json`: `"timeout": 60`; BY READING, not executed (as in round 5) |
| layer 4's line begins `OVER-CAPACITY ci … heavy CI runs in flight, limit N:` | `scripts/check-stalled-work.py`, its own cases quote the line |
| `--self-test` shows the routes §5.1 lists are gated, not that no other route exists | spec §5.4, the last sentence of FAILS IF |

Removed: the heavy definition and `is_heavy`; the six classifier symbols; the silent `gh workflow run` and
`gh pr merge` sentence and its self-test rows; the `batch-ci.py` `_ask` sentence; the CANNOT RUN sentence;
the reservation paths, the 600 s and its three earlier ends; the trigger sentence; the whole bound list; the
P-numbers; "GitHub's own group (slice S1b) covers them", which spoke in the present tense of a slice that is
not built.

## The four LOW of backlog #843

| Finding | After the cut |
|---|---|
| R5-CL-L1: `is_heavy` cited for "unfinished" | **Removed.** The sentence and the citation are gone |
| R5-CL-L2: `--repair` and `unread` no longer named | **Removed.** The row names both and says the docstring states them |
| R5-CL-L3: "`gh pr merge` pass SILENTLY" is false on a parser crash | **Removed.** The sentence is gone; the docstring states both halves |
| R5-CL-L4: "at most 600 s" is longer for a reservation dated in the future | **Moves.** The row no longer says it. The module docstring says "A reservation ends at RESERVATION_TTL_S", which has the same edge; `_age`'s docstring holds the precise rule ("until its own run, a release or `now` passes `at + 600`") |

None belongs in this pull request as a separate fix. The cut is the fix for three. The fourth is one clause
of a docstring in a script with pinned mutations, so it stays filed.

## Evidence

- **The row's length and its peers:** counted by a scratch script over the table under *Mechanically enforced
  checks — the full rows* in this worktree: 29 rows, median 343 characters, the row 2,330 before and 1,418
  after.
- **The 15 findings:** enumerated from the `findings:` blocks of
  `docs/reviews/coordinator/build-811-t9-r{1..5}-coordinator.md`, filtered to `component: capacity-docs`
  (4 + 0 + 4 + 3 + 4). The three kinds are this review's classification, by reading each finding.
- **The docstring:** read through `ast.get_docstring` on `scripts/ci-capacity.py` at `3d9bd4e2`; the quotes
  above are from that output.
- **The symbols the row named before the cut:** each of `is_heavy`, `_read_gh_argv`, `_gh_start`, `_read_api`,
  `_push_start`, `_claimed`, `decide`, `fail_hook`, `is_own_run`, `has_trigger`, `RESERVATION_TTL_S` has a
  definition in `scripts/ci-capacity.py`; `_ask` in `scripts/batch-ci.py`. All existed, which is the measured
  reason a symbol-existence check finds nothing here.
- **NOT measured:** `ci-capacity.py --self-test` was not run (no code changed). The 60 s kill was not
  executed. Whether an agent meeting a refusal ever opens this row was not observed. The module docstring was
  not reviewed sentence by sentence against the code; this review read it only for the facts the row had
  restated.

## What the redesign does not remove

- **Seven sentences remain, and each can be wrong.** They are fewer, and three of them are about files other
  than `scripts/ci-capacity.py` (`run-hook.sh`, `.claude/settings.json`, `scripts/check-stalled-work.py`).
- **The module docstring is prose too.** It can drift from its own code. It differs from the row in two ways:
  it is in the diff of every change to the script, and the code rounds read it. Nothing checks it mechanically.
- **The table's other long rows.** Three more rows exceed 1,400 characters (`block-default-branch-push.sh`,
  `check-memory-index-budget.py`, `check-plan-code.py`). They were not examined. `docs/process-checklists.md` has no line budget.

## For the coordinator to file

Not folded here.

1. **Amend backlog #843** to the one item that survives: the module docstring of `scripts/ci-capacity.py`
   says "A reservation ends at RESERVATION_TTL_S" where a future-dated reservation lives to `at + 600`
   (`_age`). Items 1 to 3 are closed by this cut once it has been reviewed. The row's file becomes
   `scripts/ci-capacity.py`.
2. **The plan step that ordered the copy.** A plan step of the form "put the full row (the table of §X, the
   bound of §Y, decisions P1–Pn) in the checklists" writes a copy that cost five rounds here. A backlog row
   for `docs/process-checklists.md` → the plan-writing or spec-contents list: a registration step names the
   row's JOB (what to do, where the account is), never content to copy. Whether it can be a check on plan
   text is not known.

## What was decided this milestone and not written down

- **What a full row is for.** The table's header says each row is "its full account". The spine says the
  rows are "pointers, not restatements". Round 4 chose the second reading for this row and wrote the choice
  only in a round document. It is now in the row's own text.
- **Round 4 overrode plan Task 9 Step 1.** The step asks for §5.1's command table, §5.4's bound and P1 to P8
  in the row. The round-4 fold dropped the command table, and this review drops the rest. The plan is not
  edited (the task is built). The override is recorded here.
- **The module docstring is the gate's account.** Tasks 1 to 8 grew it section by section and every round
  read it, and nothing said that it, not the checklists row and not the spec, is where a rule of the built
  gate is looked up. The spec holds the design and the reasons; the docstring holds what is built.
- **An omission is not a finding against a pointer row.** Round 5 graded L2 LOW and filed it. Under the
  row's declared job it is a question about the docstring, and the docstring names both.

## The REDESIGN bet, and the stop condition

**The bet:** the one review half this rewritten row is owed finds no sentence of the row that the code
contradicts, and no finding caused by this cut.

**It FAILS if** that half shows one of the seven kept sentences is false of the code at the reviewed head. A
finding that the row omits a rule of the gate does not fail the bet: the row says where the rules are.

**Stop condition:** a kept sentence found false is DELETED, never repaired, when its fact has an owner in a
script. If a second round still finds a finding caused by the previous deletion, the row is reduced to its
first three sentences (the rule, the refusal, the pointer) and the operating sentences are filed as one
backlog row. No third rewrite. On a document, rounds can be right forever
(`docs/review-method.md` → *The arming condition — full account*).

## Out of scope

The spec, the ADRs, the plan's other tasks, the code of `scripts/ci-capacity.py`, `scripts/batch-ci.py` and
the hooks, the one-line spine row in `docs/dev-process.md`, and the other 28 rows of the table.
