# Architecture review (Phase 6) — the capacity-gate plan's `fail_closed` and `s1b_probe` components (backlog #811)

Convened 2026-12-04 on THRASHING in two components of the subject `plan-811`: in each, round 2 and round 3
carried a finding caused by the previous round's fix. Subject:
`docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md` at `807d82cc`. Nothing is built. The spec
(`docs/superpowers/specs/2026-12-03-concurrency-control-design.md`, owner-approved) is not changed and none of
its decisions is moved. The ADRs are not reopened; none of them decides either question.

## Verdict — CHANGE THE PLAN, in both components

1. **`fail_closed`: REDESIGN. Only the running script can refuse.** `answer` in `scripts/ci-capacity.py` becomes
   the one place a deny is written, and every path of `--hook` ends in one mapping from three values
   (`starts`, `outcome`, `override`). The wrapper and the launcher hold no deny, no trigger pattern and no
   override name. Round 2's `{}` success line is withdrawn with the deny that read it.
2. **`s1b_probe`: REDESIGN. The verdict is a lookup on a SET, not an ordered rule list.** Each poll sample has
   one shape (`NOJOB`, `QUEUED`, `RUNNING`); the word is read from the set of shapes seen. `HELD` is set
   equality with `{NOJOB}`.
3. **Neither is a prose floor.** In both, each fix was a correct answer to its finding and still produced the
   next one, from the same mechanism. A prose floor would show findings on new ground; these did not.
4. **Round-3 findings:** C1 and C2 are removed by the redesigns. C3–C7 are fixed by small folds. None is
   declined. Nothing needs a spec change, so nothing is NEEDS OWNER.
5. **One thing the owner may want to know.** The redesign narrows what "fails closed" covers. A crash inside the
   running script still denies. A script that cannot be STARTED no longer denies: it says NOT RUN and lets the
   command through. Fail-closed on a crash was the planner's decision (P2), not the spec's, so this is the
   planner's to narrow. It returns the hook to the owner's 2026-10-27 rule that a missing hook does not block.

## The class

### `fail_closed`

> **The deny decision was restated in shell layers that cannot run the classifier.** Each copy decides from
> the raw trigger words alone, so each copy lacks whatever policy the script has, and the next finding is the
> next policy the copy lacks.

| Round | Finding | What the mechanism did | The fix, and what it moved |
|---|---|---|---|
| 1 | M1 | a crash or a timeout admitted | the wrapper gained its own deny, keyed on the trigger pattern |
| 2 | F1 (BLOCKER) | that deny refused harmless commands holding a trigger word: the copy lacked the script's "this starts nothing" | every success prints `{}`, so silence means a crash |
| 2 | F2 | an older worktree's missing hook bypassed the gate | the launcher gained a second fixed deny and a second copy of the pattern |
| 3 | C1 (High) | both fixed denies ignore `ALLOW_CI_OVER_CAPACITY=1` and refuse `gh pr merge`: the copies lacked the override and the "merge is never refused" rule | (C1's own fix: teach the shell copies the override and a narrower pattern) |

The policy the script holds has at least four parts: which commands start a run, the limit, the override, and
the merge rule. Shell cannot hold the first without re-implementing Task 3's parser. So any shell deny is a
policy with parts missing, and review finds the missing part one at a time.

### `s1b_probe`

> **The verdict was an ordered first-match rule list with "at least one sample" clauses over a mixed sample
> log.** It inferred a cause (held by the group, or starved of runners) from which rule was asked first, so
> each added rule opened a schedule that reaches an earlier rule.

| Round | Finding | What the mechanism did | The fix, and what it moved |
|---|---|---|---|
| 1 | H5 / X3 | timestamps alone cannot tell "held" from "starved" | poll samples were added |
| 2 | F6 / F7 | a re-run restamps the run; the samples had no rule | `overlap_verdict` rules 1–6 and a 9-row fixture |
| 3 | C2 (High) | rule 4 ("at least one sample with no job") comes before rule 6 ("both shapes"), so one early sample turns a runner-starved run into `HELD` and the probe passes | (C2's own fix: `all` plus a grace period of G seconds) |

## The candidates

### `fail_closed`

| | Candidate | Removes the class? |
|---|---|---|
| **A (adopted)** | Only `answer` refuses. Shell layers are pipes: they pass stdout through, and say NOT RUN at exit 1 when the script cannot start | Yes. A shell deny cannot lack a policy because there is no shell deny |
| B | C1's own fix: the shell denies honour the override and use a narrower pattern | No. Three copies of the policy remain. The next finding is the next part the copies lack (a quoted override, `env X=1 gh …`, `gh -R o/r pr merge`) |
| C | One shared shell function both shell layers call | No. It is still a second classifier, written in shell |

**Why not B.** It is the same move as rounds 1 and 2: give the copy one more part of the policy. Three rounds
show what that costs.

**Why A is allowed.** The spec asks for two things here: the check says NOT RUN when `gh` cannot be reached,
and `gh pr merge` is never refused. Both are kept, the second now by construction. Denying on a crash is the
plan's P2. A keeps P2 wherever the script is running and can read the command.

**The mapping.** `override` is read first, as a plain string test, before anything that can fail. `starts` is
read by Task 3's parser with no `git` or `gh` call; a parser crash makes it UNKNOWN. `outcome` is ADMIT, REFUSE
or CANNOT RUN; every exception, lock deadline and invocation deadline becomes CANNOT RUN and nothing else. Then
one table gives the answer (plan Task 5).

### `s1b_probe`

| | Candidate | Removes the class? |
|---|---|---|
| **A (adopted)** | Reduce the samples to a set of shapes; the word is a total lookup over the 8 possible sets | Yes. There is no rule order and no "at least one" clause, so no schedule can reach an earlier rule |
| B | C2's own fix: `all` instead of `any`, after a grace period G | No. G is another timing rule. How long jobs take to appear is not known, so G is a guess review can attack |
| C | Keep the order; add fixture 10 | No. It tests against one schedule |

## Which cited findings become impossible

| Finding | After the redesign |
|---|---|
| r2 F1 (a harmless trigger-word command denied) | Impossible from a shell layer: none can deny. Inside the script, a command read as starting nothing is answered before the world is consulted |
| r3 C1 (the override ignored) | Impossible: the override is read before any failure, and every deny passes through the one mapping that tests it. 0 of the 9 override cells deny |
| r3 C1 (`gh pr merge` refused on a missing hook or script) | Impossible: those states do not deny |
| r3 C2 (`HELD` on a mixed log) | Impossible: a set holding `NOJOB` and `QUEUED` is not equal to `{NOJOB}` |
| r3 C2 (the same route to a false FAIL in Task 13 Step 3) | Impossible, same reason |

r2 F2 (the worktree bypass) stays fixed by P17's ROUTING to the main checkout, which this review keeps. Only
P17's deny half is withdrawn.

## Evidence

**MEASURED** (local Mac, `python3`, 2026-12-04, scratch files, not committed):

- A transcription of the new `overlap_verdict` lookup, run on fixtures 1–14: all 14 give the plan's expected
  word, rc 0. All 8 subsets of the three shapes were compared with a literal table: 4 `OVERLAPPED`, 1 `HELD`,
  1 `STARVED`, 2 `INCONCLUSIVE`.
- The old rule ("`NOJOB` is in the set") gives `HELD` on fixture 10's set. So fixture 10 separates the two
  designs.
- A transcription of the Task 5 mapping over its 18 cells (3 `starts` × 3 `outcome` × 2 `override`): a deny in
  exactly 5 cells, none under the override, none where `starts` is known and empty. rc 0.
- The plan's Python interface block runs (rc 0) and its two JSON blocks parse.

**READ, not run:**

- `.claude/hooks/run-hook.sh`: a missing hook exits 1 with a NOT RUN line today, except the `usage-pace-*`
  case. The redesign uses the first behaviour and the routing of the second.
- The spec's requirements on failure (its §5.4 FAILS IF list and §5.1's merge rule).

**NOT MEASURED:**

- Anything about the implementation. Both transcriptions test the plan's TABLES against the plan's fixtures.
  They do not show that code written from the plan will match. Task 5 rows 26–28 and Task 10 Step 0 do that.
- Whether the stderr line of a non-blocking hook reaches the model. The plan treats it as not reaching.
- That a run waiting on its concurrency group has no jobs. This is the probe's premise, from GitHub's
  documentation.
- `gh run list --workflow ci.yml` accepting a file name (C5), `gh repo sync -b` starting a `synchronize` run
  (C7), and headless tool denial firing no Post event (C6). Each is labelled RECORDED in the plan.
- No GitHub call and no `claude -p` call was made.

## What the redesign does not remove

**`fail_closed`:**

- **Three states are not gated.** The main checkout lacks the hook file; `python3` or the script cannot start;
  the harness kills the hook at 60 seconds. Each says NOT RUN on stderr and none blocks. Round-1 M1 stays
  closed only for failures inside the running script (an exception, the lock deadline, the invocation deadline,
  `gh` unreachable). This is the price of the redesign and the plan's *Bounds* states it.
- **A parser bug is the opposite failure.** If Task 3's parser raises, `starts` is UNKNOWN and every
  trigger-word command is denied, `gh pr merge` among them, until the override is typed. Row 27 pins it.
- The override is still a string anyone can type. That is P1, unchanged.

**`s1b_probe`:**

- **The premise.** A runner-starved run whose jobs are not CREATED for the whole window reads `{NOJOB}`, which
  is `HELD`. No rule over polled job lists can tell these apart. Only measuring the premise can.
- Sampling is every 15 seconds. A shape that lasts less than that can be missed.
- A starved run with one early no-job sample is now `INCONCLUSIVE`, not `STARVED`. Both are non-pass words and
  the probe repeats once, so the cost is one repeat.

## The remaining round-3 findings

| Finding | Severity | Disposition | Where in the plan |
|---|---|---|---|
| C3 sibling starts of one command do not count each other | High | fixed | Task 4 *Rules* (provisional reservations, decided in order); row 22; one mutation |
| C4 `gh pr` starts have no stated branch | Medium | fixed | Task 3 *Where a `gh pr` start gets its `branch` and `sha`*; Task 3 row 34; Task 4 row 23. `pr-reopen` stays doubt (a closed pull request is not in the open-PR query): a stated 600-second cost |
| C5 truncation can hide an old heavy run | Medium | fixed, bound narrowed not closed | *Interfaces* (`--workflow ci.yml` for the heavy count; a second, advice-only query for light runs); Task 2 rows 5, 12, 13; *Bounds* |
| C6 the hook-seam measurement does not allow `Bash` | Medium | fixed | Task 5 Step 1 (`--allowedTools Bash`; an empty PreToolUse log is NOT RUN, not a FAIL). Task 11 Step 1 inherits it |
| C7 `gh repo sync -b` read as not a start | Low | fixed | Task 3 item 5; row 33 |

## Plan sections edited

Status line; *Global Constraints* (the fail-closed bullet); *Review Focus* 7; P4 and P17; the file map's
`run-hook.sh` row; *Interfaces* (the two run queries); Task 2 (rows 5, 12, 13, Step 1, manifest); Task 3
(item 5, branch resolution, rows 33–34, Step 2, manifest); Task 4 (*Rules*, rows 22–23, Step 1, manifest);
Task 5 (contract, *One decision, in one place*, the shell layers, the launcher, the named bound, the shell
stderr text, rows 9, 12, 15, 16, 21, 23, 25, new rows 26–28, Step 1, Step 2, manifest, the shell-mutant note);
Task 10 (the lookup, fixtures 10–14, Step 0); *Bounds*; Post-Plan Gate item 7.

## What was decided in this plan and not written down

- **"Fails closed" had no stated scope.** P2 said CANNOT RUN denies. It never said which layer may say so.
  Rounds 1 and 2 answered "every layer" by adding denies. The plan now says: the running script only.
- **Round 2's P17 departed from the owner's 2026-10-27 rule** (a missing hook does not block). The r2
  coordinator note recorded the departure. This review reverses it, and the plan says so in P17.
- **The probe's premise was a rule, not a stated premise.** It is now named as RECORDED in the lookup itself
  and in *Bounds*.

## The REDESIGN bet, and the stop condition

**The bet:** the next review half finds no fix-induced finding in `fail_closed` or in `s1b_probe`.

**`fail_closed` FAILS IF** the next half finds, in the plan, a deny written anywhere but `answer`'s mapping, or
a path of `--hook` that reaches a deny without passing the override test, or a command the parser reads as
starting nothing that is denied. **If it fails:** no further patch. The question "should this gate deny on a
failure at all, or only say NOT RUN?" goes to the owner, because the alternative left is to drop P2.

**`s1b_probe` FAILS IF** the next half builds a sample log whose word depends on the ORDER or the COUNT of its
samples, or a set other than `{NOJOB}` that returns `HELD`. **If it fails:** the cause is the premise
(inferring a cause from polled job lists), not the rule. The next route is a positive group-only signal, or
the owner's question whether to ship S1b without a probe.

A finding about the accepted bounds above (the three not-gated states; the `{NOJOB}` premise) does not fail
the bet: they are stated costs. A finding that one of them is larger than stated does.

## Out of scope

- The other components of the plan (`reservation`, `classifier`, `gh_query`, `hook_channel`) beyond the C3–C7
  folds. They did not thrash.
- The spec. Nothing here asks for a change to it.
- Measuring the probe's premise. That is the probe's own job (Task 10).

## Proposed backlog rows (not filed here)

- Measure whether a non-blocking hook's stderr reaches the model. If it does, the three not-gated states are
  visible to the coordinator and the bound shrinks.
- If S1b's probe returns `INCONCLUSIVE` twice, record the shapes log: it is the first real data on the premise.
