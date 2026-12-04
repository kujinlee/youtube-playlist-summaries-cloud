# Architecture review (Phase 6) — the capacity-gate plan's `gh_query` and `classifier` components (backlog #811)

Convened 2026-12-04, the second Phase 6 on the subject `plan-811`. `gh_query` is THRASHING: round 4's
BLOCKER came from round 3's fix, and three of round 5's findings came from round 4's fix. `classifier` is
not thrashing by the rule, and carried a finding in every one of five rounds. Subject:
`docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md` at `06a970fd`. Nothing is built. The spec
(`docs/superpowers/specs/2026-12-03-concurrency-control-design.md`, owner-approved) is not changed and none
of its decisions is moved. The ADRs are not reopened; none decides either question. The first Phase 6
(`fail_closed`, `s1b_probe`) held and is not reopened.

## Verdict — CHANGE THE PLAN, in both components

1. **`gh_query`: REDESIGN. One completeness source for the heavy count.** The five `--status` answers,
   each certifying itself, are the only thing that makes the count complete. The recent-100 answer only
   ADDS runs and its size is never tested. Round 3's truncation rule on the recent answer is deleted. The
   queries are issued together, and the every-prompt line (Task 8) asks the five status queries alone.
2. **`classifier`: REDESIGN. The direction was the defect; the reader is inverted** (new planner decision
   P18). A segment whose text spells a start COUNTS unless a short closed list of proofs shows it starts
   nothing. A wrapper nobody listed now costs a refusal and can no longer cost an admission.
3. **Round-5 findings:** R5-1 (BLOCKER), R5-2 and R5-4 are removed by the redesigns. R5-3 is fixed by a
   change the redesign made possible and is held by two rows. None is filed. None is declined.
4. **Nothing is NEEDS OWNER.** The inversion needs no spec change (below). P18 states its price and the
   alternative, and is marked as the owner's to revisit.

## The class

### `gh_query`

**A list ordered by creation was asked a question about status, and each fix added another list with its
own truncation rule to one merged answer.**

- Round 3 (C5) narrowed the query to `--workflow ci.yml` and kept one rule: 100 rows whose last is in
  flight means "maybe truncated".
- Round 4 (B1, BLOCKER) showed the recent 100 cannot see an old run that is still in flight, so five
  `--status` queries were added, with a second truncation rule of their own.
- Round 5 then found the two rules disagreeing in *Bounds* (R5-2), six serial calls not fitting the
  every-prompt hook's 15 seconds (R5-3), and the first rule now redundant and able to hold the gate at
  CANNOT RUN for as long as one old run stays in flight (R5-4).

Each fix was right. Each left two sources both claiming to make the count complete.

### `classifier`

**A positive reader decides "not a start" by failing to recognise, so every surface form it has not met
fails open.**

Ten findings in five rounds, each a new spelling: a later line, a heredoc, `env` options, `gh -R`, and in
round 5 `sudo gh pr create`, `timeout -k 5 60 gh …`, `bash -c 'gh pr create'`, `sh -c 'git push …'`. The
fixes did not cause each other, which is why the thrashing rule did not arm. The mechanism was the same
every time: the set of shell spellings is open, the reader's list is closed, and the gap admits.

## The candidates

### `gh_query`

| Candidate | Verdict |
|---|---|
| Patch the three round-5 findings one by one | Rejected: leaves two completeness rules; the next disagreement is the next finding |
| One query with a checkable total | Not available that I know: `gh run list` takes one `--status`; GitHub's REST runs endpoint returns a total and also filters by one status. RECORDED from documentation, not measured (no network call was made) |
| **The status answers are the only completeness source; the recent answer adds and never certifies** | **Chosen.** Removes a rule; adds none |

### `classifier`

| Candidate | Verdict |
|---|---|
| Add `sudo`, `bash -c`, `sh -c`, `timeout` flags to the wrapper list | Rejected: an eleventh patch to an open set. `xargs`, `eval`, `ssh`, a function, a path-qualified `gh` are already waiting |
| Execute nothing, parse with a real shell grammar | Rejected: far larger than the defect, and still cannot see through `bash -c` strings without the same inversion |
| **Invert: text that spells a start counts unless PROVEN to start nothing** | **Chosen.** The open set moves to the refusing side |

The inversion also REMOVES mechanism: round 4's `env` option table and the `timeout` and `nice` flag
grammar are gone. A wrapper with an option is simply unread, and unread counts.

**Does the spec permit it?** Yes. §5.4 says the hook "reads the text of the outer command" and "when in
doubt it counts". No FAILS IF clause forbids refusing a command that starts nothing. The repository
already has the precedent: `block-default-branch-push.sh` refuses shell syntax it cannot read (PR #542).

## The redesign

### `gh_query` (plan: *Interfaces*, Task 2, Task 8, *Bounds*)

- `gh_in_flight`: five `--status` queries. Fewer than `limit` rows is the whole set; exactly `limit` is
  CANNOT RUN; a failed query is CANNOT RUN (never a partial union).
- `gh_recent`: the newest 100 `CI` runs. Serves the rerun lookup, a reservation's `seen` set, and a status
  word outside the five. Its row count is never tested.
- `gh_runs`: the union by `databaseId`, all six issued at once through `run_all` (fixed as code).
- Task 8's line calls `gh_in_flight` only: five calls, together, inside the hook's existing `Budget`.

### `classifier` (plan: P18, Task 3 *How a command is read*, Task 5)

1. `has_trigger(text)` (fixed as code): the word `gh` by basename, or `git` with a later word `push`,
   wherever it sits. No trigger: not a start.
2. The precise reader gives a resolved `Start`, skipping only plain wrapper words.
3. Five proofs, a closed list, say a triggered segment starts nothing: a quiet `gh`, a quiet `git`, a text
   tool, `batch-ci.py`, assignments only. Three conditions bound them: the skipped words hold no trigger,
   nothing executes the output, the reader read the segment.
4. Anything else is kind `unread`: `counts=True`, `branch=None`.

## Which cited findings become impossible

| Finding | After the redesign |
|---|---|
| R5-1 BLOCKER, four wrapper forms admitted | Impossible by direction: each holds the trigger and none has a proof. Task 3 row 36, Task 5 row 29 |
| R5-2, *Bounds* contradicts the query text | Impossible: there is one rule to state. *Bounds* rewritten |
| R5-4, the redundant recent-100 rule | Impossible: the rule is deleted. Task 2 row 5 pins that it stays deleted |
| R5-3, six serial calls in a 15-second hook | NOT impossible by structure. Fixed: the calls are concurrent and Task 8 makes five, not six. Held by Task 2 row 16 and Task 8 row 9 |

## Evidence

All of it is from scratch scripts run during this review, not from built code.

- **Prototype of the inverted reader** (it reads no refspec, so it is NOT the built classifier). 100
  hand-written commands and the 68 commands the plan's new rows name: 0 mismatches. `has_trigger` true
  implied P4's early return passes, on every command tried (0 violations).
- **Cost, MEASURED on that prototype** over 40,012 distinct `Bash` commands from 451 of this project's
  recent session transcripts: 3,311 pass P4; 805 read as a start, 2,146 proven, 23 `unread`; 0 crashes.
  One owner's commands. It bounds nothing about another user's shell habits.
- **`run_all` and `has_trigger` as written in the plan**, extracted from the plan and run: six calls held
  at a `threading.Barrier(6)` all released; serial calls broke the barrier; one failure raised; order kept.
- **The real `Budget.call`** of `scripts/check-stalled-work.py` from five threads: five 1-second children
  returned in 1.03 seconds; five 5-second children against a 1-second budget raised `CannotRun`.
- **NOT measured:** real `gh` under six simultaneous calls; whether GitHub throttles them; that `--status`
  matches a re-run's current status. Each is labelled in the plan.

## What the redesign does not remove

- **A wrong proof admits.** The proofs are a positive list again, a small one. `sort` was dropped from the
  text tools during this review because `--compress-program` executes. Each entry has a row; the list is
  closed.
- **The textual bound.** A start the text does not spell (`g''h`, a script, `hub`, an alias) is not seen.
  This is §5.4's bound; S1b covers it.
- **False refusals.** `rg -n 'git push' docs` is refused at the limit and reserves below it. Task 3 row 40
  pins four such commands so a change in the price shows as a red case.
- **A status word GitHub adds later** is seen only within the recent 100.
- **A parser bug** in splitting, quoting or substitution reading.

## Plan sections edited

Status; Review Focus 1, 5, 7; planner decision P18; *Interfaces* (signatures, the two fixed functions, the
query bullets, cost); Task 2 (rows 5, 12, 15–17, mutations); Task 3 (*How a command is read*, rows 22,
35–41, mutations); Task 5 (rows 29–30, mutations); Task 8 (consumes, rows 5 and 9, mutation); *Bounds*;
Post-Plan Gate items 9 and 10.

## What was decided in this plan and not written down

- An `unread` start RESERVES below the limit. The other shape (refuse at the limit, reserve nothing) is
  named in P18. Written down now.
- A segment holding an unquoted parenthesis is unread. Written in Task 3 step 2.
- `G=gh` alone is not proven: the stricter reading was chosen over a special case. Task 3 row 38.

## The REDESIGN bet, and the stop condition

**The bet:** the next review round finds no admitted start in `classifier` and no rule disagreement in
`gh_query`.

**It FAILS if** a later round shows either of:

1. a command whose text holds the trigger words and is ADMITTED at the limit by something other than a
   listed proof or the stated textual bound; or a listed proof that is unsound (the command executes what
   it is given);
2. two rules in `gh_query` that disagree about when the heavy count is complete, or a path that returns a
   count after a status answer failed or was full.

A finding of false REFUSAL is not a failure of the bet: it is P18's stated price, and goes to the owner as
a question of cost. **Stop condition:** if (1) fires twice through the proof list, the list is the wrong
tool and the proofs should be cut to `gh`'s own allowlist and `batch-ci.py` alone.

## Out of scope

The spec, the ADRs, the first Phase 6's two components, the reservation design, S1b.
