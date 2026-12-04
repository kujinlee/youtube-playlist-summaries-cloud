Reviewed head: 750f5c75be83422ec06d1adb6caa837a2b910b0a

# Plan #811, round 5, Claude half: adversarial review of `docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md`

Subject commit `43b7b2ac` (round-4 fold), reviewed at `750f5c75`. I checked that the round-4 fold holds: B1, the in-flight `--status` queries
(Interfaces, plan lines 241-251; Task 2 rows 14-15 and their two mutations), and B2, the `env` option parsing (Task 3 step 3, lines 399-405;
Task 3 row 35, Task 5 row 29, and three mutations). Both fixes are present and each has a case that would go red. The fold left three defects behind.
There is also one BLOCKER that is not fix-induced: it is the same class as B2, and that fold closed it for `env` only.

## Findings

### R5-1: BLOCKER. A wrapper with options, `sudo`/`xargs`, or a command-string interpreter hides a `gh` start, which is then admitted at the limit. fix_induced: no (the class of round-4 B2)

**Where:** Task 3, *How a command is read*, steps 3, 5 and 6 (plan lines 397-398, 422-424, 431-433).

**Evidence.** Step 3 skips the wrapper words by a fixed grammar: `command`, `nohup`, `time`, `nice [-n N]`, `timeout [flags] DURATION`. Step 5
says "Every other segment is positively NOT a start, whatever words it contains". Step 6 has a catch-all for a start after an unknown leading
word, but it covers ONLY the pair `git push` ("an argv that holds the consecutive words `git` and `push` after some other leading word
(`xargs git push`, `sudo git push`) is doubt too"). No such rule exists for `gh`. The B2 fold parsed `env`'s options and left the other
wrappers and `gh` uncovered. `shlex.split` gives these argvs (run, see the rc table):

| Command | argv | Read by the plan as |
|---|---|---|
| `sudo gh pr create --fill` | `['sudo','gh','pr','create','--fill']` | step 5: not a start |
| `xargs gh pr create` | leading `xargs` | not a start |
| `timeout -k 5 60 gh pr create` | `['timeout','-k','5','60','gh','pr','create']` | `-k` is taken as a flag and `5` as DURATION, so the command word is `60`: not a start |
| `time -p gh pr create`, `command -p gh pr create`, `nice -5 gh pr create` | an option that the fixed grammar does not list | not a start |
| `bash -c 'gh pr create --fill'`, `sh -c 'git push origin feat'`, `eval "git push origin feat"` | the start is ONE quoted word: `['bash','-c','gh pr create --fill']` | not a start. Step 6's subshell rule covers `$(…)`, backticks and `( … )` only; the `git push` pair rule reads consecutive WORDS, and here they sit inside one word |

At the limit, each of these starts a heavy run with no refusal and no reservation. The round-5 brief defines a BLOCKER as a defect that makes the
built gate admit over capacity, and this is one. Round 4 graded B2, the identical shape for `env -u`, as a BLOCKER. Spec §5.4's bound
("a push inside another script, an alias…") covers code the hook cannot read. These commands are in the command text the hook reads, and the
plan's own principle (Review Focus 1, line 87) is that "a shape that cannot be resolved COUNTS; it is never read as 'starts nothing'". The
S1b group would bound this, but it ships later and only if the probe passes.

**Fix (closes the class, not one wrapper):**
1. Step 6: extend the after-a-leading-word doubt rule from `git push` to `gh` followed by `pr|run|workflow|api|repo`: `counts=True`,
   `branch=None`. With that rule, wrapper option grammars stop mattering. A wrapper the parser cannot read fails closed.
2. Step 6: when any single argv word (a quoted string, for example the operand of `-c` or `eval`), re-split by `shlex`, holds `git … push`
   or `gh pr|run|workflow|api|repo`, the segment is doubt. `git commit -m "push fix"` is still not a start because the message lacks `git`,
   so Review Focus 7 holds. The cost is one refusal at the limit for a commit message that quotes a whole `gh pr create`, which the override
   passes.
3. Add a Task 3 row 36 for the eight commands above (each `counts=True`, `branch=None`) and a Task 5 hook row for `bash -c 'gh pr create --fill'`
   at the limit (expected: a deny). Add two mutations: "the after-leading-word rule tests only `git push`" (red on `sudo gh pr create`) and "a
   quoted word is not re-split" (red on `bash -c`).

If the coordinator rules that this shape falls under §5.4's bound instead, the bound must at least be written in the docstring and in
*Bounds this plan does not close*. Today neither names it, and that silence is the defect.

### R5-2: Medium. *Bounds* still states the hole that B1 closed, so it now contradicts the plan. fix_induced: yes (round-4 B1)

**Where:** *Bounds this plan does not close*, plan lines 1344-1346: "The heavy count reads the newest 100 `CI` runs. A heavy run in flight that is
older than 100 newer `CI` runs is missed … it is not closed."

**Evidence.** The Interfaces section (lines 241-251) and Task 2 row 14 now count exactly that run through the five `--status` queries. A
docstring or process row copied from *Bounds* would understate what the gate does. More importantly, it would misstate the residual hole: the
real one is a NEW status word outside the five (line 248-249), and *Bounds* never states it.

**Fix:** replace the bullet's first two sentences with the residual bound from line 248: "A heavy run in an in-flight status other than the five
queried (a new GitHub status word) is seen only within the newest 100 `CI` runs. The status filter's matching of a re-run by its current status
is RECORDED, not measured."

### R5-3: Medium. Task 8 inherits B1's six `gh` calls inside the every-prompt layer-4 hook's 15-second budget. fix_induced: yes (round-4 B1)

**Where:** Task 8 (plan lines 957-961, row 5). Interfaces' cost note (lines 249-251).

**Evidence.** Task 8 imports `gh_runs` (P7). After B1, `gh_runs` issues six serial `gh run list` calls: the recent 100 plus five `--status`
calls. Task 8 routes them through `check-stalled-work.py`'s `Budget`. That check runs on EVERY prompt (UserPromptSubmit) against
`DEADLINE_S = 15` (`scripts/check-stalled-work.py:182`). Its docstring says expiry is "a framed CANNOT RUN" for the whole measurement
(lines 71-74), and its existing work measured 1.42 s cold. Six more network calls, each about 1 s (ESTIMATE), add several seconds to every
prompt. On a slow network they push the WHOLE check past its deadline. That outcome is not row 5's case, which covers only a `CannotRun` from rc 1 on
the runs query, and it would turn every other stalled-work line into NOT RUN. The Interfaces cost note says "six `gh` calls under the
lock". The gate path actually makes eight: the six, the light query, and the PR query (lines 252-256), plus a `git fetch`.

**Fix:** issue the six heavy queries CONCURRENTLY inside `gh_runs` (start every Popen, then collect, all bounded by the one deadline), so the
wall cost is about one call. Add a Task 8 row: a fake `gh` that sleeps 1 s per call, `gh_runs` under a 3 s `Budget`, must return. Correct the
cost note to eight calls. At minimum, layer 4 needs only the five in-flight queries, because it reports what is running, so it may skip the
recent-100 query.

### R5-4: Low. After B1, the recent-100 truncation rule is redundant, and a stuck old run turns it into a standing CANNOT RUN. fix_induced: yes (round-4 B1)

**Where:** Task 2 row 5 (line 353) and its mutation (line 373). Review Focus 5 (lines 96-99).

**Evidence.** The rule says exactly `limit` rows from the recent `ci.yml` query, with the last row not completed, is CANNOT RUN. Before B1, that
rule was the only guard against an in-flight run past row 100. Now the five status queries count every in-flight run whatever its age, so the
rule protects nothing. It can still fire in one case: a `CI` run stuck in `queued`/`waiting` (a light one, a schedule or master push, which
`is_heavy` ignores) that 99 newer `CI` runs overtake. Then every counted command is CANNOT RUN, and P2 denies it, until that run ends. The
override passes this, so the coordinator is not locked out, but every start pays the override.

**Fix:** drop the recent-100 truncation test, which the status queries replaced. Rewrite row 5 as "exactly `limit` rows, the last not completed,
and that run also returned by a status query: no `CannotRun`; the run is counted once". Re-aim the mutation at the union's de-duplication by
`databaseId`, which would double-count the run.

## Questions 1-7: what I tried to refute and could not

- (1) Fidelity: every §5.1 command has a refusal row (Task 5 row 1). §5.2's batch definition is P5. §5.4's FAILS IF list has a row each.
  §5.5 is Tasks 10-13. §6's over-capacity line is Task 8. I found nothing built beyond the spec.
- (2) Fail-loud: CANNOT RUN denies (P2). Empty output, `{}`, a missing field, and a full answer are each a row (Task 2). Crash, lock and
  deadline go through the single mapping (Task 5 rows 15, 17, 26-28). Stale reservations end at 600 s. The lock is `LOCK_NB` with a deadline,
  so a crashed holder's `flock` dies with its process. The override passes every CANNOT RUN (P12). I found no lockout other than R5-4's
  override-cost case.
- (3) Classification: merges are never gated (rows 19, 29, Task 5 row 7). Apart from R5-1, I found no start the classifier misses.
- (4) Race: the decision is read under the lock (row 14), sibling starts are provisional (row 22), and a same-branch second push waits (row 9).
  I could not build an over-limit interleaving inside one clone. Across clones it is S1b, which the plan states.
- (5) Hook channel: Task 5 Step 1 has a NOT RUN arm (no logged PreToolUse) separate from its FAILS arm, and the P11 failure STOPS with an owner
  question. Those are real falsifiers.
- (6) S1b: the probe FAILS on `OVERLAPPED` and passes only on set equality `{NOJOB}`. The schedule and master push keep today's keys, so the
  nightly sweep is outside `ci-heavy` (Task 12 row 3), and Task 13 Step 3 observes it after the merge.
- (7) Test-first: every task has a failing-case step before implementation, and each new B1/B2 mutation names a case that would go red.

## What I ran

| Check | rc | Note |
|---|---:|---|
| Extracted fenced Python interface block, executed | 0 | |
| Both fenced JSON blocks, `json.loads` | 0 | |
| Fenced YAML block, `ruby -ryaml` | 0 | parses; the group expression is a string, not evaluated by GitHub |
| `shlex.split` of the R5-1 commands (`scratchpad/r5/extract.py`) | 0 | argvs as quoted in R5-1 |
| `python3 scripts/check-docs.py` | 0 | |
| `python3 scripts/check-anchors.py` | 0 | |
| `python3 scripts/check-plan-file-tags.py` | 0 | |
| `python3 scripts/check-reference-namespace.py --base origin/master` | 0 | committed tree at `750f5c75` |
| `python3 scripts/check-doc-citations.py --base origin/master` | 0 | committed tree at `750f5c75` |

## NOT RUN

- GitHub calls and the live probe. This review made no network calls. Whether `gh run list --status` matches a re-run by its current status
  is still RECORDED only.
- The hook-channel measurement (Task 5 Step 1). It needs a fresh session.
- Implementation self-tests and mutations: nothing is built.
- The latency figures in R5-3: ESTIMATES, not measured.

VERDICT: NOT CONVERGED
