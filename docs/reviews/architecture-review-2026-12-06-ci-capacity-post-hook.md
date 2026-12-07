# Architecture review (Phase 6) — the CI capacity gate's post hook (backlog #811 S1b Task 11)

Convened by THRASHING on branch `build-811-s1b-t11` (pull request #714), tip `1f79eb6e`: rounds 2 and 3 each
carried findings caused by the previous round's own fix, in one component — the post hook
(`.claude/hooks/ci-capacity-post.sh` and the `--post-hook` path of `scripts/ci-capacity.py`).

Read first: `CONTEXT.md` and `docs/adr/` 0001–0016. None of them decides anything about this component (no ADR
names the hook launcher, the capacity gate or the pending-cancel file), so nothing here re-litigates one.
Every load-bearing claim below was RUN, in a copy of this tree outside the repository
(`git archive` of `scripts/`, `.claude/hooks/`, `.claude/settings.json`, `.github/workflows/` at `1f79eb6e`, with
its own bare `origin`). A review half's finding was treated as a lead; the "Evidence" section says what each
probe showed. Machine: macOS, Python 3.14.4; timings are medians of 20 runs unless a row says otherwise.

## Verdict — REDESIGN, and a small one: the shell derives nothing, and the cancel set has one rule

The coordinator's hypothesis — *each fold added a second place deciding what the first already decided* — is
**CONFIRMED, with one correction**: it is not one design decision, it is the same move made on three different
subjects, and one of the three (the time bound) is not removed by any redesign of this component alone.

| Subject | First decider (already there) | Second decider (added by a fold) | Round 3 finding it produced |
|---|---|---|---|
| Where the pending file is | `run-hook.sh` `git_clean … rev-parse … --git-common-dir` — no `GIT_*`, 5 s alarm | `ci-capacity-post.sh` runs its own `git rev-parse --git-common-dir` — ambient `GIT_*`, no bound (round 2 fold of R2-M2) | R3-H1, R3-M1 |
| Which runs a push replaces | `_push_start`: `Start.replaces` (the plan's rule) | `_pending_records`: a `heads` filter fed by `_pr_heads` (round 2 fold of R2-L3) | R3-M2 |
| How long the hook may take | the settings entry's `timeout: 60` | a hand-added sum of constants in a comment and in self-test row 19 | R1-M2, R2-L1, R3-M1 (one per round) |

The chosen candidate is **C — the launcher hands down the common directory it already named; the wrapper tests
that path and runs no git; `_pending_records` loses its second identity rule.** It was built as a prototype
(7 lines added, 17 deleted, three files) and run against the same probes: every R3-H1 input now answers, a slow
git no longer adds a shell term, and the per-call cost is unchanged from today (63 ms against 62–74 ms).

## The chain, finding by finding

| Finding (round, half) | What it said | What caused it | Second decider? |
|---|---|---|---|
| R1-B1 | a push of the sha already running cancelled its own run | the first build; no fold | no — a plain defect, folded in round 1, holds (control in "Evidence") |
| R1-M2 | worst case 95 s against a 60 s timeout | the sum was never written | the bound is an inventory |
| R2-M2 | 0.38–0.43 s of Python on EVERY Bash call | the first build | no — a real cost; its fold is the origin of round 3 |
| R2-L1 | `Home.of`'s three git calls were in no sum | the round 1 fold's sum listed the callees it knew | the bound is an inventory |
| R2-L3 | a second run on the branch with another sha was cancelled too | the plan's rule, read as a defect | — (see "R3-M2") |
| **R3-H1** | under an ambient `GIT_DIR` the wrapper looks in the wrong repository, exits 0, and the record is never consumed | the round 2 fold of R2-M2 | **yes — path** |
| **R3-M1** | the wrapper's git call has no bound and is in no sum | the round 2 fold of R2-M2 | **yes — path, and the inventory** |
| **R3-M2** | an older head's run on the same pull request is left in flight | the round 2 fold of R2-L3 | **yes — identity** |
| **R3-L1** | mutation `t11-record-matched-by-command-text-and-cwd` does not do what its name says | the plan's manifest row names keys the record never had | no — a plan defect carried into the manifest |

Three of round 3's four findings come from the two round 2 folds. That is the thrashing shape, and both folds
have the same form: a new decider placed beside an existing one instead of asking the existing one.

## Evidence

### 1. The common directory is derived four times per post call

Quoted from the tree at `1f79eb6e`:

- `.claude/hooks/run-hook.sh`, `git_clean` — *"git, with no GIT_* variable from the session and a 5 s alarm"*:
  `exec perl -e 'alarm shift; exec @ARGV or exit 127' 5 git "$@"`, called as
  `git_clean -C "$root" rev-parse --path-format=absolute --git-dir --git-common-dir --show-toplevel`. The launcher
  holds `$common` when it reaches `exec bash "$hook"`.
- `.claude/hooks/ci-capacity-post.sh` — whose header says *"This file holds NO decision"*:
  `common=$(git -C "${CLAUDE_PROJECT_DIR:-$REPO_ROOT}" rev-parse --path-format=absolute --git-common-dir 2>/dev/null) && [ -n "$common" ] && [ ! -e "$common/concurrency/ci-pending-cancels.json" ] && exit 0`.
- `scripts/ci-capacity.py`, `Home.of` — runs `rev-parse --git-common-dir` through `_home_git` (`child_env`,
  `POST_HOME_GIT_S` = 3 s), uses the answer for `_home_roots`, and drops it.
- `scripts/ci-capacity.py`, `post_hook` — `common = common_dir(at, run)`: the same question a fourth time, inside
  `POST_DEADLINE_S`.

Three of the four are clean and bounded and agree. The wrapper's is the only one that keeps the session's
`GIT_*` and the only one with no bound — and it is the only one whose answer can end the call in silence.

Probe (`probe_head.py`; a pending record for this very call exists in the home repository; the push did not
land):

| Input, through the launcher | HEAD `1f79eb6e` | Prototype of C |
|---|---|---|
| clean environment (control) | answers about run 90, record consumed | same |
| `GIT_DIR=<another repository>` | **rc 0, SILENT, record still in the file** | answers, record consumed |
| `GIT_COMMON_DIR=<another repository>` | **rc 0, SILENT, record still in the file** | answers, record consumed |
| `GIT_DIR=/nonexistent/.git` | answers (git fails, falls through) | answers |
| `GIT_CEILING_DIRECTORIES=<parent>` | answers | answers |

R3-H1 is real, and wider than reported: `GIT_COMMON_DIR` does it as well as `GIT_DIR`. The Python path under the
same variables finds the record (`child_env` strips them) — the two deciders disagree, which is the defect.

Probe (`probe_worlds.py`): the launcher's `$common`, `Home.of`'s and `common_dir(at, run)`'s were compared in
seven worlds — main checkout; cwd in a linked worktree; `CLAUDE_PROJECT_DIR` a linked worktree; cwd in a foreign
repository; `CLAUDE_PROJECT_DIR` a symlink; `GIT_DIR` foreign; `GIT_COMMON_DIR` foreign. **SAME in all seven.**
So the launcher's answer is the one Python would reach; handing it down changes no outcome.

### 2. The time bound is a hand-kept inventory, and it is still short

`scripts/ci-capacity.py`, above `POST_DEADLINE_S`: *"bounded_read.STDIN_WAIT (2 s) + Home.of's three git calls
(3 x POST_HOME_GIT_S = 9 s) + POST_DEADLINE_S (15 s …) + two lock waits (2 x POST_LOCK_DEADLINE_S = …)"* — 46 s
against `timeout: 60`. Row 19 of the Task 11 self-test asserts the same sum from the same constants.

A git that sleeps before answering was put first on `PATH`, no pending file:

| git sleeps | wrapper alone, HEAD | launcher + a no-op hook | launcher + wrapper, HEAD | launcher + wrapper, prototype |
|---|---|---|---|---|
| 3 s | 3.4 s | 6.1 s | 9.2 s | 6.1 s |
| 20 s | **20.1 s** (no bound: R3-M1 real) | 20.0 s, rc 1 NOT RUN (see the note) | not run | — (wrapper alone: 6.5 s, the Python bounds) |

Note on the 20 s cell: the fake git is a shell script whose `sleep` child outlives the alarm and keeps the
`$(…)` pipe open, so the launcher waited for it; a fake git that is ONE hanging process ends at 5.1 s, rc 1. The
launcher's alarm kills the process it started, not that process's children — a bound of its own, outside this
component, recorded under item 9(b).

Two things follow. R3-M1 is real. And **the launcher's own git calls are in no sum either** — a term no round
reported: two calls in the usual layout, three when the project directory is a linked worktree whose main
checkout must be found, each up to 5 s. 46 + 15 = **61 s, over the 60 s timeout**; 56 s in the usual layout, a
4 s margin where the comment claims 14. Every round found one un-summed term (R1-M2, R2-L1, R3-M1) and this
review found a fourth, so the list is open-ended by construction: nothing ties a new callee to the sum. The plan
text (*"= 47 s, 13 s of margin"*) carries the same sum and is stale against the code's own constants.

### 3. The cancel set has two rules, and the second breaks the limit

`_push_start`: `replaces = frozenset(r.id for r in in_flight(ctx.runs) if r.workflow == HEAVY_WORKFLOW and
r.event == "pull_request" and r.branch == dst) if _sends_home(ctx, cwd) else none` — only with exactly one open
pull request on the branch. `_pending_records` then narrows it twice:
`ids = sorted(i for i in s.replaces if sha_of.get(i) not in (None, s.sha))` (round 1, R1-B1) and
`other = [i for i in ids if sha_of[i] != head]` (round 2, R2-L3), `head` coming from `_pr_heads`.

Probe (`probe_identity.py`): runs 11 (older head A) and 12 (current head B) in flight on `feat`, a push of C.

| Case | HEAD records for cancel | Prototype (filter deleted) |
|---|---|---|
| pull request head is B | **[12]** — 11 stays in flight, with a line saying so | [11, 12] |
| head unknown | **[]** | [11, 12] |
| head already C (GitHub answered after the push) | **[]** | [11, 12] |
| control, R1-B1: a push of B itself | [] | [11] — the run of the pushed sha is kept |

R3-M2 is real: with the filter, an admitted push that should replace two runs leaves one or both running, which
is the over-capacity state the gate exists to prevent. The third row is a race the filter created.
What R2-L3 feared — a run on the same branch name that belongs to another repository's pull request — cannot be
told by this filter at all: neither `WorkflowRun` nor `PR_FIELDS` (`"number,headRefName,headRefOid,baseRefName"`)
carries a head repository. An OPEN fork pull request of the same branch name already makes `len(heads) > 1`, and
`_push_start` then replaces nothing. The residue is a fork pull request closed moments ago whose run still runs.

### 4. What the fast path is worth

| Path, launcher included unless stated | Median |
|---|---|
| launcher + a hook that does nothing (the floor) | 47–54 ms |
| launcher + wrapper, fast path, HEAD | 62–74 ms |
| launcher + wrapper, **prototype of C** | **63 ms** |
| launcher + wrapper with the fast path removed (candidate B) | 381 ms |
| launcher + a Python entry importing the module through its cached bytecode (candidate D) | 233–237 ms |
| wrapper alone, HEAD, fast path (what R2-M2's fold measured) | 20 ms |
| `python3 ci-capacity.py --post-hook` alone | 336 ms |

R2-M2's "0.38 s before, 0.02 s after" compared the wrapper without the launcher; with it the true pair is about
0.38 s and 0.06 s. The saving is ~0.32 s on every Bash call, so the fast path stays. One git call costs 9 ms,
14 ms under the alarm; C removes one process where A adds one.

## The candidates

| | A — keep, fold the four | B — no shell fast path | **C — the launcher hands the path down** | D — a cached-import Python entry |
|---|---|---|---|---|
| Deletes | nothing | the wrapper's git call and test | the wrapper's git call; `_pr_heads` and the `heads` filter; `post_hook`'s second `common_dir` call | the wrapper's git call |
| Adds | a third copy of "unset `GIT_*`, alarm" in the wrapper; a narrower filter still | nothing | one positional argument from `run-hook.sh`; `Home.common` | a second Python entry point; a bytecode cache to keep fresh |
| R3-H1 | folded — until the two unset lists differ | removed | **removed** (the shell asks git nothing) | removed |
| R3-M1 | bounded, sum grows by 5 s | removed | **shell term removed**; the launcher term is written into the sum | removed |
| R3-M2 | a third identity rule | untouched | **removed** (one rule) | untouched |
| R3-L1 | rename | rename | rename | rename |
| Cost per Bash call | ~76 ms | **381 ms** | **~63 ms** | ~235 ms |
| New risk | the fourth derivation remains; the next fold is a fifth | 0.32 s on every call, the cost round 2 refused | `run-hook.sh`'s contract "the hook is passed NO argument" changes for `ci-capacity*`; a direct call without the launcher takes the slow path | a stale cache runs old code |

A is the move that produced rounds 2 and 3. B and D are correct and pay 4–6 times the cost for it. C is the
only one that both keeps the cost and reduces the number of deciders.

Why a positional argument and not an environment variable: the launcher's whole job is that nothing ambient
steers the hook. An argument can only come from the launcher; a missing or non-absolute one falls through to
Python, the safe direction (prototype, wrapper called with no argument: 412 ms, answers correctly).

## R3-M2 — the answer is the plan's rule, and a filed bound

The cancel set is `Start.replaces` minus runs of the pushed sha. That is the plan's Task 11 rule plus the R1-B1
fold, and nothing else. R2-L3's concern is a property of how `Start.replaces` is built, so it belongs to
`_push_start` and the run reader, needs a head-repository field neither read carries today, and is FILED, not
built here.

## What the build owes (for the coordinator to dispatch)

One builder, one commit series on `build-811-s1b-t11`. The prototype diff is the reference for items 1–4.

1. `.claude/hooks/run-hook.sh` — for a `ci-capacity*` hook, pass `$common` as the hook's only argument; every
   other hook still gets none. ONE `exec` line (clear the positional list, set it for `ci-capacity*`, then
   `exec bash "$hook" "$@"`), because `scripts/check-run-hook.py` mutants m15–m17 anchor on the `exec` text and
   an anchor that matches twice is refused.
2. `scripts/check-run-hook.py` — the case *"the hook is passed NO argument"* becomes two: none for an ordinary
   hook; exactly one, equal to the common directory, for a `ci-capacity*` hook, including under an ambient
   `GIT_DIR` and from a linked worktree. Re-anchor m14–m17; add a mutant that passes the argument to every hook
   and one that passes a `GIT_DIR`-steered value. Run its `--self-test`.
3. `.claude/hooks/ci-capacity-post.sh` — replace the git call with
   `case ${1:-} in /*) [ -e "$1/concurrency/ci-pending-cancels.json" ] || exit 0;; esac`. No git, no `GIT_*`
   handling. The header's "holds NO decision" becomes true or is reworded to name the one test it makes.
4. `scripts/ci-capacity.py` — `Home` keeps the common directory `Home.of` already read (`Home.common`);
   `post_hook` uses it and drops `common = common_dir(at, run)`. Delete `_pr_heads`, the `heads` parameter and
   the `other = …` filter with its two "will NOT be cancelled" lines; `_outcome` calls `_pending_records`
   without `heads`.
5. Self-test, Task 11 rows. Row 25 is re-purposed: runs on an older head AND the current head are both recorded
   and both cancelled; a run of the pushed sha is not (R1-B1 stays). Row 31 calls the wrapper WITH the
   directory: no file → no `python3`; file → `python3`; and gains three legs — no argument → `python3`; a
   relative argument → `python3`; ambient `GIT_DIR` and `GIT_COMMON_DIR` naming another repository with a record
   in home → `python3` starts and the record is consumed (through the launcher).
6. The bound. Row 19's sum gains the launcher's term, READ from `run-hook.sh` (the alarm seconds times the
   number of `git_clean` call sites), not a second literal; the comment above `POST_DEADLINE_S` says the same.
   The two post entries in `.claude/settings.json` go from `timeout: 60` to `75` (61 s worst case, 14 s margin,
   the margin the comment already claims); rows 10 and 11 expect 75. No constant is shortened.
7. `scripts/mutations/ci-capacity.json` — delete the two `t11-r2-… another head …` rows; add one for item 5's
   re-purposed row 25 (the cancel set drops the older head → red); re-anchor
   `t11-record-names-every-heavy-run-in-flight` (its anchor line loses `heads=_pr_heads(prs)`); rename
   `t11-record-matched-by-command-text-and-cwd` to what its edit does — matched by branch and remote instead of
   `tool_use_id` (R3-L1); add rows for the wrapper: the test inverted, the test removed, the argument ignored in
   favour of a git call. Update `scripts/expected_mutations.py` and `scripts/sweep-growth.jsonl` as the gates ask.
8. The plan, `docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md`, Task 11: the worst-case sentence
   (47 s) is replaced by the sum of item 6; the manifest table's *"matched by command text and cwd"* row is
   renamed as in item 7; one sentence states the cancel rule of "R3-M2" above and that the launcher supplies
   the wrapper's path.
9. FILE in `docs/backlog.md` (rows, not built here): (a) the fork bound — a run of another repository's pull
   request on the same branch name, after that pull request closes, is in `Start.replaces`; needs a head
   repository on the run read; owner `_push_start`. (b) one deadline per hook INVOCATION, launcher included,
   for the pre hook and the post hook, replacing the hand sum — the pre hook's sum omits the launcher too.
   (c) `Home.of` asks git three times for what the launcher already knows; handing it all down is a larger
   change than this task.
10. Gates before the review half: `ci-capacity.py --self-test`, `check-run-hook.py --self-test`, the manifest's
    Task 11 rows by `--only`, and the PR-only gates the Task 11 brief named.

On the prototype (items 1, 3, 4 only) `ci-capacity.py --self-test` ran 770 of 772 green; the two reds are rows
25 and 31, exactly the rows item 5 rewrites. Nothing else in the suite depended on the deleted code.

## What was decided across these rounds and not written down

1. **The launcher is the only place that turns a session into a repository.** `run-hook.sh` says so in its
   comments; nothing told a hook's author that a hook must therefore never ask git where it is. The round 2 fold
   broke a rule that existed only as the launcher's intent.
2. **A wrapper may hold one test if it derives nothing.** "This file holds NO decision" was the rule; the fast
   path made it false and the header was left standing.
3. **The post hook's price is paid on every Bash call, and 60 ms is the accepted price.** R2-M2 set a budget
   without stating one, and measured it without the launcher. Stated: launcher + wrapper with no pending file
   stays under 0.1 s; a change that starts Python there is a regression.
4. **Superseded means every earlier head.** The plan's `Start.replaces` says it; R2-L3 was folded as though the
   plan had meant "the current head only". No one wrote which reading was intended; "R3-M2" above does.
5. **The record is matched by `tool_use_id` alone.** The plan's manifest row still speaks of command text and
   cwd, keys the record never carried.
6. **The time bound is a sum someone must remember to extend.** Three rounds each extended it; the decision to
   keep a hand sum, and not one deadline, was never taken on purpose. Item 9(b) puts it in front of the owner.
7. **A closed fork pull request's run is treated as ours.** Accepted by default; item 9(a) records it.

## The REDESIGN bet, and the stop condition

The bet: after the build above, the post hook has ONE place that names the pending file's directory outside
Python (the launcher) and ONE rule for the cancel set (`Start.replaces` minus the pushed sha), and the next
review half finds no finding whose cause is this build's own change.

**FAILS IF** the next review half, on the built tree, shows any of:

1. An input — any `GIT_*` variable, any `CLAUDE_PROJECT_DIR`, any worktree layout — for which the wrapper exits 0
   while a record for that call exists in home's pending file.
2. Any `git`, `gh` or other child process started by `ci-capacity-post.sh` itself, other than `python3`.
3. A world in which the launcher's argument and `Home.common` name different directories.
4. A push admitted with `Start.replaces` = {X, Y} whose record omits X or Y for a reason other than "X is the
   pushed sha" — or a push of a sha whose own run is cancelled (R1-B1 returning).
5. A measured post call, launcher included, that outlives the settings timeout while every term of row 19's sum
   is honoured — a FIFTH un-summed term inside this component.
6. Launcher + wrapper with no pending file over 0.1 s median on the machine that measured 63 ms.
7. A finding that needs a new filter, a new derivation or a new constant in this component to fold.

**Stop condition.** If any of 1–7 appears: NO further fold. The finding is filed, the pull request stays a
draft, and the question goes to the owner with this document: remove the fast path (candidate B, 0.38 s per
call, no shell decision at all) or accept the stated bound. Findings outside this list follow the round cap
(`docs/review-method.md` §0 Q4c) as usual.

## Out of scope

- The pre hook's own time bound (its sum omits the launcher as well) — item 9(b).
- `Home.of`'s three git calls and `_home_roots` — item 9(c); ten rounds of the plan settled their rules.
- The head-repository field on run and pull-request reads — item 9(a).
- `.claude/settings.json` was not edited by this review, and no code in the worktree was changed; the prototype
  lives outside the repository.
