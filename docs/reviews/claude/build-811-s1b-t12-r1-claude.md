Reviewed head: 82968ef65ad7b57ec887addf1ae16c7cd769d8f4

# Backlog #811 S1b Task 12 (S1b-2), round 1, Claude half

Subject: origin/master eef80f27 .. 82968ef6 (commits 496899d9 Task 12, 82968ef6 sweep-growth row). Brief:
`prompt-811-t12-r1.txt`. Everything below marked RAN was run in this worktree or on a `git archive` copy of
HEAD under the scratchpad, never in the repository.

## The security finding from the automated review: CONFIRMED (R1-1)

GitHub's documented concurrency semantics (RECORDED from GitHub's documentation, not measured here): a group
holds at most one running and one pending run; when a new run is queued into a group that already has a
pending one, the pending one is cancelled and the new one takes its place, and `cancel-in-progress: false`
does not change that (it only spares the RUNNING one). The probe (plan Task 10) measured the holding half;
the replacement half is the premise of this task's own OVER-CAPACITY re-run line, and `ci.yml:51-52` says so.

A `pull_request` run from a fork is evaluated in the base repository's context, so `github.event_name ==
'pull_request'` is true for it and the group expression at `.github/workflows/ci.yml:61` sends it to
`ci-heavy`. `on.pull_request.branches: [master]` (`ci.yml:15-16`) admits a fork PR against master. Nothing in
the spec (`docs/superpowers/specs/2026-12-03-concurrency-control-design.md`: the only fork mentions are
lines 221 and 295, about the allocator) or the plan considers a fork PR joining the shared group.

Consequence: an outside contributor who keeps one fork-PR run pending (one push per pending window) replaces
every owner pull-request run and every `batch/**` run that queues behind the running one, indefinitely, and a
fork run that is RUNNING holds every owner run pending for its whole length (the probe's runs took 50-53 min).
Before S1b-2 a fork PR had its own `ci-…-refs/pull/N/merge` group and could cancel nothing of the owner's.
The owner's side then sees: `check-stalled-work.py` re-run lines for the owner's PRs (a re-run re-queues and
can be replaced again), and nothing at all for a replaced `batch/**` run (R1-3). `own_prs` excludes
`isCrossRepository` nodes (`scripts/check-stalled-work.py:579-584`), so the fork's own PRs never surface.

Bound on the finding (NOT verified, no network allowed): the repository's "require approval for workflows
from fork pull requests" setting. With the public-repo default (approval for first-time contributors), the
first run waits on the owner's approval; whether a run in `action_required` occupies the group is not known
to me, and after the contributor's first approved/merged contribution the default no longer asks. The repo
records no such setting and no check reads it, so the gate cannot assume it.

Severity HIGH, not BLOCKER: it is an availability attack, needs a fork PR, and is visible (cancelled runs);
it is not a confidentiality or integrity break.

## Findings

### R1-1 HIGH — a fork pull request joins `ci-heavy` and can keep replacing the owner's pending runs

`.github/workflows/ci.yml:61`. Evidence above. Proposed fix, and everything that must move with it:

1. **ci.yml** — only same-repository PRs join the heavy group:
   `group: ${{ ((github.event_name == 'pull_request' && github.event.pull_request.head.repo.full_name == github.repository) || startsWith(github.ref, 'refs/heads/batch/')) && 'ci-heavy' || format('ci-{0}-{1}-{2}', github.workflow, github.event_name, github.ref) }}`.
   A fork PR then falls to the else-branch key `ci-CI-pull_request-refs/pull/N/merge`, its own per-PR group.
   Decide (and write down) whether a fork's group should cancel in progress — if yes, `cancel-in-progress`
   becomes an expression and the scan's `== "false"` test (`scripts/ci-capacity.py:881`) must model it;
   keeping it plain `false` is the smaller change (a fork's own pushes still replace only its own pending run).
2. **The scan** — RAN: with that edit, `ci_group_mode` still says `shared` but `heavy_group_drift` raises
   CannotRun (`(github.event_name == 'pull_request' && …)` matches neither `_COND_EVENT`
   (`scripts/ci-capacity.py:847`) nor `_COND_REF`). Add a third condition kind, e.g. `_COND_SAME_REPO_PR =
   ^\(github\.event_name == 'pull_request' && github\.event\.pull_request\.head\.repo\.full_name ==
   github\.repository\)$` → `("same-repo-event", "pull_request")`. `_GROUP_EXPR`'s one-level paren pattern
   already admits the new text (measured: it matched).
3. **The drift check** — `_GROUP_GRID` (`scripts/ci-capacity.py:915`) needs a fork dimension (a
   `pull_request` from a fork vs. from this repository), and `heavy_group_drift`'s `in_group` must evaluate the
   new kind. `is_heavy` cannot follow: `RUN_FIELDS` (`scripts/ci-capacity.py:281`) carries no head repository
   (and to my knowledge `gh run list --json` offers none — RECORDED, not verified offline). So either the gate
   keeps counting fork runs as heavy (conservative for the count; then the grid's fork row is a DECLARED,
   named asymmetry the drift check expects, not silence), or the run reader learns the head repository by
   another query. State which, in the plan.
4. **Cases** — T12 row 1 (repo still `shared`), row 2's `ci_group_conditions` expectation
   (`[("same-repo-event", "pull_request"), ("branch-prefix", "batch/")]`), the "third condition" case's
   `ci_text.replace(...)` anchor text, and a new case: a fork PR's run is not in the group; the fork-guard
   dropped from the group alone is drift.
5. **Mutation rows** — one new row (the head-repo test dropped from `in_group` / the cond kind read as a plain
   event) killed by the new fork case; re-check the six t12 anchors still resolve once (the branch-prefix anchor
   is unaffected); pin `ci-capacity.py` +1 or +2.
6. **check-merge-ready.py** — the `ACCOUNTED_MENTIONS` key (`scripts/check-merge-ready.py:326-328`) is the
   exact group line; it must be re-keyed to the new line.
7. **Plan and spec** — the Task 12 block (plan ~line 1845), Enumerated Behavior row 2 ("the same two
   `is_heavy` tests" is no longer exact), the `ci.yml` comment block, and the spec's P9 wording; add a Task 13
   observation or a written bound for fork PRs.

### R1-2 LOW — `check-stalled-work.py`'s docstring says the shared group "never cancels"; GitHub does

`scripts/check-stalled-work.py:77-78`: "Since S1b-2 the shared `ci-heavy` group never cancels, so such a run
was cancelled by hand or by the gate". False: a queued run replaces (cancels) the group's pending run — and
that is this line's MAIN producer (two owner PRs pushed while a third runs), as `ci.yml:51-52` itself says.
The code is right; the explanation names the wrong cause and would mislead whoever triages the line. Fix:
"…a run GitHub replaced while it was pending (the group keeps one pending run), or one cancelled by hand. The
gate's own cancel (Task 11) moved the head and is silent."

### R1-3 LOW — a replaced `batch/**` run gets no layer-4 line

The cancelled-run line reads only `event == "pull_request"` runs on open PR heads
(`scripts/check-stalled-work.py`, `cancelled_facts`). Since S1b-2 a `batch/**` push's run is in `ci-heavy` and
is replaced exactly like a PR run (any PR push while it waits). `scripts/batch-ci.py:29,794-814` reports a
cancelled run as NO VERDICT / re-run, so it is not silent for whoever runs `batch-ci.py status`, but nothing
prompts that. Fix: either a line for a cancelled `batch/` push run on a branch tip with no later run, or one
sentence in the docstring's BOUND and in the ci.yml comment naming `batch-ci.py status` as the check.

### R1-4 LOW — `ci_group_mode`'s `shared` is a substring test; it misreads several blocks (composite saves it)

RAN (`scan.py` below), `ci_group_mode` / `heavy_group_drift` on edited copies of the real ci.yml:

| variant | mode | drift |
|---|---|---|
| reordered keys, trailing comment, `'concurrency'` in a comment | shared | [] (correct) |
| `'false'` quoted, `${{ false }}`, cancel missing, block scalar, flow mapping, 4-space keys, unquoted `ci-heavy` | CannotRun | — (fail closed, fine) |
| group `'ci-heavy'` for EVERY run (master + schedule join; violates #405) | **shared** | CannotRun |
| else-branch replaced by `'ci-heavy'` (everything heavy) | **shared** | **[]** |
| else-branch replaced by a constant `'other'` (schedule and master share one key: #651) | **shared** | **[]** |
| `ci-heavy` only inside other text (`ci-${{ github.ref }}-'ci-heavy'`) | **shared** | CannotRun |
| `github.event_name == 'pull_request_target' \|\|` added | shared | **[]** (grid has no such event) |
| job-level `concurrency:` with `cancel-in-progress: true` on `verify` | shared | [] (ignored) |

Every bold row is still red in the self-test as a WHOLE, because rows 2 and 3 run against the same ci.yml
(`heavy_group_drift` CannotRun, or `ci_group_else != GROUP_ELSE_KEY`) — and `ci_group_mode`'s only consumer
is that self-test, which matches plan row 1's own wording ("contains `'ci-heavy'`"). So no defect reaches a
verdict today. But `ci_group_mode` alone is not a reader of "shared"; the day it gains a run-time consumer it
will mislabel. Fix (cheap): make `shared` require `_GROUP_EXPR` to match and the else-branch to equal
`GROUP_ELSE_KEY` — i.e. `ci_group_mode` calls `_group_parts`. Optionally derive `_GROUP_GRID`'s events from
the `on:` trigger scan (Task 1's) so an added trigger is in the grid, and refuse (CannotRun) a job-level
`concurrency:` in ci.yml, since the workflow-level answer is not the whole answer when one exists.

### R1-5 LOW — no mutation row binds plan row 3 or the event-condition branch

The six ci-capacity rows cover row 1 (five) and the branch-prefix half of row 2. Nothing mutates
`ci_group_else` / `_group_parts`'s `other` group (row 3), or `(kind == "event" and event == v)` in
`heavy_group_drift`. Both are killed by existing cases if mutated (row 3's equality case; row 2's grid case),
so this is coverage-of-the-manifest, not of the code: add two rows (else returned as GROUP_ELSE_KEY constant
→ row 3's "else-branch without the event" case; the event clause dropped → row 2's grid case), pin +2.

## What I tried to refute and could not

- **b. Drift.** RAN: the batch prefix renamed alone, a third condition, `is_heavy` widened/narrowed alone —
  each reported (the self-test's cases, and my `land/` and `push` edits). Not reported: an added event the
  grid lacks (R1-4).
- **c. The cancelled-run line.** Re-run: `gh run rerun` keeps the run id, so the cancelled row becomes
  queued/in-progress and drops out (the list shows the latest attempt); a re-run on a NEW run id is covered by
  row 6. Gate cancel + new head: row 7, silent (code: `r.sha not in heads`). Non-CI workflow: filtered
  (`r.workflow == cc.HEAVY_WORKFLOW`), case present. Read failure: `recent_read` turns either CannotRun into a
  `recent-unread:` note, `note_lines` prints it, `hook_block` prints it even with nothing stalled; the
  production wiring case drives `main` through a stub `gh` that fails. Confirmed by mutation (below). An
  exception OTHER than the two CannotRun classes (e.g. a `TypeError` inside `gh_recent`) would propagate out
  of `collect` — the existing CANNOT RUN path for the whole check, so loud, not silent.
- **d. Master push and schedule.** Push to master: event `push`, ref `refs/heads/master` → neither condition →
  `ci-CI-push-refs/heads/master`; schedule → `ci-CI-schedule-refs/heads/master`; `cancel-in-progress: false`
  for both (as before). No PR or batch run can enter either key, and neither can enter `ci-heavy`. The Task 13
  Step 3 observation is still owed (plan, unchanged).
- **e. Mutations.** Pins: `ci-capacity.json` 367 rows, `check-stalled-work.json` 180 rows; both equal the
  `expected_mutations.py` pins. Applied 6 new rows on a `git archive` copy, each went red on the case it names
  (table in Commands).
- **f. Self-tests.** All three green.

## Commands (all RAN; rc shown)

- `git log --oneline -3; git diff --stat eef80f27..HEAD; git diff eef80f27..HEAD -- <each changed script>` — rc 0
- `python3 scripts/ci-capacity.py --self-test` — rc 0, `800/800 self-test cases passed`
- `python3 scripts/check-stalled-work.py --self-test` — rc 0, `287/287 self-test cases passed`
- `python3 scripts/check-merge-ready.py --self-test` — rc 0, `464/464 self-test cases passed`
- `python3 <scratch>/scan.py scripts/ci-capacity.py .github/workflows/ci.yml` (23 block variants; table in R1-4) — rc 0
- row counts of both manifests (367, 180) — rc 0
- `git archive HEAD | tar -x` into the scratchpad, then `python3 <scratch>/mut.py <copy> <manifest> <row names>`
  (applies each row's edits, runs the script's `--self-test`, checks the named case is listed FAIL, restores):
  - `#811 T12 row 5: the cancelled-run test drops "is the open pull request's head"` — self-test rc 1, named case red
  - `#811 T12 row 6: the cancelled-run test drops "no later run on that sha"` — rc 1, named case red
  - `#811 T12 row 4: the cancelled-run line is not emitted` — rc 1, named case red
  - `#811 T12 wiring: a recent read that cannot answer clears silently` — rc 1, named case red
  - `t12-row1 the scan accepts cancel-in-progress true as shared` — rc 1, named case red
  - `t12-row2 the group's branch-prefix condition is never in the group` — rc 1, named case red
  - driver rc 0 both runs
- `grep` of the spec and plan for fork / cross-repository handling — rc 0 (none for the group)

Not run: anything against GitHub (no network, no gh, per the brief), so the fork-approval setting and
whether an `action_required` run occupies the group are unverified.

VERDICT: NOT CONVERGED
