# CI capacity gate, then GitHub's group behind it — implementation plan (backlog #811, slices S1 and S1b)

> **Anchor:** `dev-speed` — **ADR:** none
> **Goal:** A change gets its verdict as fast as the evidence allows, with mutation coverage identical.

**Status:** 🟠 current — DRAFT plan, written 2026-12-04. Nothing is built. Phase 2: dual adversarial review to
convergence or the round cap (`docs/review-method.md` §0 Q4c) before any task is dispatched.

> **For agentic workers:** REQUIRED SUB-SKILL: `superpowers:subagent-driven-development` — a NEW subagent per
> task, per fold and per review round. Steps use checkbox (`- [ ]`) syntax.

**Goal:** A command that would start a second heavy CI run while one is in flight is refused, with the pull
request in flight and the override named (slice S1). After a probe on this account passes, GitHub itself holds
heavy runs to one at a time for a start the gate cannot see (slice S1b).

**Architecture:**
- One stdlib script, `scripts/ci-capacity.py`, owns the rule: what a heavy run is, how many fit, whether a
  push starts one, and the reservation that makes "ask, then start" safe inside one clone.
- One thin PreToolUse `Bash` hook, `.claude/hooks/ci-capacity.sh`, hands the outer command to that script.
- `scripts/batch-ci.py` asks the script itself, because its pushes are invisible to a hook.
- `scripts/check-stalled-work.py --hook` gains one line, counted by the SAME function the gate uses.
- S1b changes `ci.yml`'s `concurrency:` block and adds a PostToolUse step that cancels a replaced run only
  after the push has landed.

**Tech Stack:** Python 3 standard library only (`fcntl`, `json`, `subprocess`, `argparse`), `git`, `gh`, bash
for the two hook wrappers. No new dependency.

**Spec:** `docs/superpowers/specs/2026-12-03-concurrency-control-design.md` (owner-APPROVED 2026-12-03).
S1 is §5.1, §5.2, §5.4 and the fourth symptom of §6.1. S1b is §5.5. The owner's answers are §9
(Q1 = D, D2 = refuse with the override named). Executors read the spec's §5 and §6 beside this plan.

---

## Global Constraints

Copied from the spec; every task's requirements include them.

- **A heavy run** is one run of the workflow named `CI` (`.github/workflows/ci.yml`) whose event is
  `pull_request`, or `push` to a branch under `batch/`, that is not completed. Whoever started it.
- **The limit is 1 heavy run in flight**: a pull-request run OR a batch run, not one of each (§9 Q1).
- **It counts workflow RUNS, never pull requests.**
- **The one exception is exact:** a push to a pull request's branch is allowed at the limit only when EVERY
  heavy run in flight is one that push replaces, which is a `CI` run with event `pull_request` on that same
  pull request.
- **Whether a push starts a run is decided LOCALLY**: `git merge-tree --write-tree origin/<base> <pushed-sha>`.
  Exit 0 counts. Exit 1 starts no run and is never refused. Any doubt counts.
- **The gate never reads GitHub's `mergeable` field.** No query may request it.
- **At the limit the gate REFUSES** and names the pull request whose run is in flight and the override.
- **A merge is never refused:** `gh pr merge` and `batch-ci.py land`'s merges.
- **A reservation ends** when its run appears in the query, or after ten minutes (600 seconds).
- **`gh` unreachable says NOT RUN**, never silence. Exit codes: 0 ok, 1 refused or failed, 2 CANNOT RUN.
- **The hook is a best-effort choke point.** The bound of §5.4 is printed in the script's docstring word for
  word in meaning: a push inside another script, an alias, a git hook, the web page, another clone, another
  machine and a scheduled run are NOT covered.
- **One rule, one place:** the layer-4 line and `batch-ci.py` call `ci-capacity.py`; neither re-implements
  the count.
- **The repository is PUBLIC.** Every string a hook prints about a branch or pull request passes through
  the same shaping `check-stalled-work.py` uses (`shape`), and no task reads anything under `.claude/plans/`.
- **Coordinator-owned files** are edited by the coordinator only, as the steps marked **[COORDINATOR]** say:
  `.github/workflows/ci.yml`, `scripts/mutations/expected_mutations.py`, `scripts/sweep-growth.jsonl`,
  `docs/backlog.md`, `docs/decision-log.jsonl`.
- **No single blocking call over about 270 seconds** in any task. A subagent never waits on CI: it reports,
  the coordinator polls.

## Review Focus

Five input classes the spec implies and does not name. Each is pinned by a behaviour row in the task that
owns the code (the row is cited).

1. **A command shape the parser has not met**: `cd <dir> && git push`, `git -C <dir> push`, two starts in one
   compound command, an environment prefix, a subshell. Expected: a shape that cannot be resolved COUNTS; it is
   never read as "starts nothing". (Task 3, rows 9–12.)
2. **A run status the script does not know** (`waiting`, `requested`, `pending`, or a new word). Expected: any
   status other than `completed` is in flight. (Task 1, row 4.)
3. **A branch that is the head of two open pull requests.** Expected: no run is treated as replaced, so the
   push is refused at the limit. (Task 3, row 8.)
4. **A reservation file that is corrupt, or written by a session that died.** Expected: corrupt is CANNOT RUN
   and names the file; a dead holder's reservation ends at 600 seconds. (Task 4, rows 5–6.)
5. **More runs than the query returns.** Expected: when the answer holds exactly the requested number of rows
   and the last one is not completed, the gate says CANNOT RUN (the count may be truncated). (Task 2, row 5.)

---

## Decided by the planner

Each is a fork the spec leaves open. Marked where it is used.

| # | DECIDED BY THE PLANNER — owner may revisit | Why |
|---|---|---|
| P1 | The override is the prefix `ALLOW_CI_OVER_CAPACITY=1`, read from the command text by the hook and from the environment by `--ask` | §9 D2 asks for the shape of the default-branch push hook's escape; one name serves the hook and `batch-ci.py` |
| P2 | When the gate CANNOT RUN (`gh` down, a timeout, a corrupt reservation file) it DENIES a counted command, with NOT RUN and the override in the text | "cannot run is a failure, never a pass"; an outage that stops `gh` also stops the push, so the denial costs little |
| P3 | The resource table is `scripts/ci-capacity.json`; the lock and the reservations are `<git common dir>/concurrency/lock` and `<git common dir>/concurrency/ci-reservations.json` | §5.2 says "the same `flock` as layer 2", which is not built (S5); S1 creates the one lock file and S5 reuses it |
| P4 | The hook has no `if:` filter; the script returns before any `git` or `gh` call when the command text holds none of `push`, `gh pr`, `gh run`, `gh workflow` | one `if:` pattern cannot name six commands; the early return keeps an unrelated `Bash` call at one Python start |
| P5 | A push typed as the outer command to a `batch/` branch is counted as a heavy start | §5.2 defines a batch push as heavy; §5.1's table lists only the script's push |
| P6 | `gh pr ready` is refused at the limit but writes no reservation | §5.1 says "gated anyway" and that it starts nothing today; a reservation for no run would block others for ten minutes |
| P7 | The layer-4 line is counted by importing `ci-capacity.py`'s functions, with its own `gh` call inside the hook's existing deadline | §6.1 says "the same `gh` query", but that query lists pull requests, not runs; importing keeps one rule |
| P8 | `batch-ci.py` asks through its injectable `run` (`python3 scripts/ci-capacity.py --ask …`) and reads the exit code only | the script's cause is its rc, never its text; a contract case binds the argv to the real parser |
| P9 | The S1b group key is `ci-heavy` for a `pull_request` event or a `batch/` ref, and today's key otherwise; `cancel-in-progress: false` | §5.5: one group for the two heavy kinds, today's keys for the schedule and the master push |
| P10 | The S1b probe runs on two throwaway pull requests whose branches carry the group change, timed to straddle the nightly schedule | a `pull_request` run uses the workflow file of its own merge commit, so the group can be measured before `ci.yml` changes on master |
| P11 | Lines beside an ADMIT travel as the hook's `additionalContext`; Task 5 measures that channel with a sentinel before relying on it | `check-usage-pace.py` records that channel as NOT measured on this machine for PreToolUse |

---

## File map

| File | Slice | Change |
|---|---|---|
| `scripts/ci-capacity.py` | S1, S1b | NEW: the rule, the reservation, `--hook`, `--ask`, `--release`, `--status`, `--self-test`; S1b adds `--post-hook` |
| `scripts/ci-capacity.json` | S1 | NEW: the resource table |
| `scripts/mutations/ci-capacity.json` | S1, S1b | NEW: the mutation manifest |
| `.claude/hooks/ci-capacity.sh` | S1 | NEW: thin PreToolUse wrapper |
| `.claude/hooks/ci-capacity-post.sh` | S1b | NEW: thin PostToolUse wrapper |
| `.claude/settings.json` | S1, S1b | one PreToolUse entry; S1b one PostToolUse entry |
| `scripts/batch-ci.py` | S1 | asks before the `batch/` push and once at the start of `land`; releases |
| `scripts/mutations/batch-ci.json` | S1 | entries for the two call sites |
| `scripts/check-stalled-work.py` | S1, S1b | the "more heavy runs than the limit" line; S1b names a cancelled run on an open pull request's head |
| `scripts/mutations/check-stalled-work.json` | S1, S1b | entries for the new line |
| `docs/dev-process.md` | S1 | reword the draft-pull-request line; one pointer row |
| `docs/process-checklists.md` | S1 | the full row for the new check |
| `.github/workflows/ci.yml` | S1, S1b | **[COORDINATOR]** S1: a self-test step; S1b: the `concurrency:` block |
| `scripts/mutations/expected_mutations.py`, `scripts/sweep-growth.jsonl`, `docs/backlog.md` | S1, S1b | **[COORDINATOR]** pins, growth line, status ticks |
| `scripts/sweep-costs.json` and the registries Task 9 names | S1 | the new target's rows |

## Interfaces (fixed here; every task uses these names)

The executor writes the bodies. A later task relies on exactly these names and types.

```python
from typing import Callable, NamedTuple, Optional

Run = Callable[[list], tuple]   # run(argv) -> (rc, stdout, stderr); injected, as in batch-ci.py

class CannotRun(Exception): ...

class WorkflowRun(NamedTuple):
    id: int
    workflow: str        # the workflow's name, e.g. "CI"
    event: str           # "pull_request", "push", "schedule", "workflow_dispatch"
    branch: str          # gh's headBranch
    sha: str             # gh's headSha
    status: str          # anything but "completed" is in flight
    conclusion: str      # "" while in flight
    created: float       # epoch seconds, from createdAt

class OpenPR(NamedTuple):
    number: int
    branch: str          # headRefName
    sha: str             # headRefOid
    base: str            # baseRefName

class Start(NamedTuple):
    kind: str            # "pr-create" "push" "pr-reopen" "pr-ready" "rerun" "batch" "land" "dispatch" "none"
    branch: Optional[str]
    sha: Optional[str]
    counts: bool         # True: this command starts a heavy run, or it is in doubt
    replaces: frozenset  # run ids this start replaces; empty unless kind == "push"

class Answer(NamedTuple):
    verdict: str         # "ADMIT" "REFUSE" "CANNOT-RUN" "IGNORE"
    lines: tuple         # what is printed: the refusal, the light runs, the queue-rule lines
    reservation: Optional[str]

HEAVY_WORKFLOW = "CI"
RESERVATION_TTL_S = 600
OVERRIDE = "ALLOW_CI_OVER_CAPACITY"

def load_table(path) -> dict: ...
def is_heavy(r: WorkflowRun) -> bool: ...
def in_flight(runs: list) -> list: ...
def heavy_in_flight(runs: list) -> list: ...
def gh_runs(run: Run, limit: int = 100) -> list: ...
def gh_prs(run: Run) -> list: ...
def classify(command: str, cwd: str, prs: list, runs: list, run: Run) -> list: ...   # one Start per start found
def decide(start: Start, runs: list, reservations: list, limit: int) -> str: ...     # "ADMIT" or "REFUSE"
def with_reservation(common_dir: str, now: float, fn: Callable) -> object: ...       # holds the flock around fn
def answer(command: str, cwd: str, run: Run, now: float, override: bool) -> Answer: ...
def main(argv=None, run: Run = None, stdin_text: Optional[str] = None, now: Optional[float] = None, out=print) -> int: ...
```

The two `gh` queries, with the field names `gh` version 2.88.1 lists for `--json` (MEASURED 2026-12-04 from
the tool's own field list; neither names `mergeable`):

- runs: `gh run list --limit 100 --json databaseId,workflowName,event,headBranch,headSha,status,conclusion,createdAt`
- pull requests: `gh pr list --state open --limit 100 --json number,headRefName,headRefOid,baseRefName`

The resource table, `scripts/ci-capacity.json`:

```json
{
  "schema": 1,
  "runner_slots": {"value": 20, "source": "RECORDED, ci.yml (PR #445)"},
  "heavy_jobs_per_heavy_run": {"value": 39, "source": "MEASURED, ci.yml: verify + 38 shards"},
  "heavy_runs_in_flight": {"limit": 1, "source": "a decision, spec section 9 Q1"},
  "not_limited": [
    {"what": "a push to master", "jobs": 2, "source": "MEASURED, the two workflow files"},
    {"what": "the nightly sweep", "jobs_at_once": 12, "source": "MEASURED, ci.yml max-parallel"},
    {"what": "a strace-measure run", "jobs": 6, "source": "MEASURED, strace-measure.yml"}
  ]
}
```

## The standard per-task footer

Every task ends with these, in this order. A task's own steps come before them.

- [ ] Run `python3 scripts/ci-capacity.py --self-test` (and the self-test of every other script the task
      touched). Read the rc as its own command, never after a pipe. Expected: rc 0 and the count in the docstring.
- [ ] Run each new manifest entry locally: `python3 scripts/check-plan-code.py --mutate . --only <script>`.
      Expected: every entry goes red via the case it names. Do not pass `--allow-long-local`.
- [ ] Commit with `git commit -F <file>`, naming explicit paths.
- [ ] Report as FINAL TEXT: the sha, the self-test count, each rc. Do not wait on CI.

---

# Slice S1 — the capacity gate

## Task 1: The resource table and the count

**Files:** Create `scripts/ci-capacity.py`, `scripts/ci-capacity.json`, `scripts/mutations/ci-capacity.json`.

**Produces:** `load_table`, `WorkflowRun`, `is_heavy`, `in_flight`, `heavy_in_flight`, `decide` for a `Start`
with an empty `replaces`, `--self-test`, and the script's docstring (purpose, the §5.4 bound, the exit codes,
`--self-test  # N cases`).

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | A pull-request run of `CI` is heavy | `event="pull_request"`, `workflow="CI"` | `is_heavy` is True |
| 2 | A batch push is heavy; a master push is not | `event="push"`, branch `batch/x` and then `master` | True, then False |
| 3 | Another workflow's pull-request run is light | `workflow="strace-measure"`, `event="pull_request"` | False |
| 4 | Any status but `completed` is in flight | statuses `queued`, `in_progress`, `waiting`, `requested`, `pending`, `brand-new-word`, `completed` | the first six are in flight; `completed` is not |
| 5 | Below the limit a counted start is admitted | no heavy run, no reservation, limit 1 | `decide` returns `ADMIT` |
| 6 | At the limit a counted start is refused | one heavy run in flight | `REFUSE` |
| 7 | A pull-request run and a batch run are not both admitted | a batch run in flight, a `pr-create` start; then the reverse | `REFUSE` both ways |
| 8 | A start that does not count is admitted at the limit | `counts=False`, one heavy run in flight | `ADMIT` |
| 9 | The table's 39 equals the workflow | read `ci.yml`: one `verify` job plus the shard list's length | equals `heavy_jobs_per_heavy_run`; the case fails when the list changes |
| 10 | The table's 12 and 6 equal the workflows | `max-parallel` in `ci.yml`; the shard list in `strace-measure.yml` | equal |
| 11 | A workflow gains a `types:` line | a fixture workflow text with `types: [ready_for_review]` under `pull_request` | the scan reports it; the repository's own three workflow files report none |
| 12 | `ci.yml` gains a dispatch trigger | fixture text with `workflow_dispatch:` under `on:` of the `CI` workflow | the scan reports it; the real `ci.yml` reports none |
| 13 | A table with a missing key or a limit below 1 | fixture JSON | `CannotRun`, naming the key |

- [ ] **Step 1: Write the failing cases.** Add the self-test harness (the `case(name, got, want)` shape of
      `scripts/check-agent-long-call.py`) and rows 1–13 as cases. Rows 9–12 read the workflow files as TEXT by
      a line scan, as `scripts/check-python-pin.py` does (PyYAML is not installed).
- [ ] **Step 2: Run** `python3 scripts/ci-capacity.py --self-test`. Expected: rc 1, every case failing on a
      missing name.
- [ ] **Step 3: Implement** `load_table`, `is_heavy`, `in_flight`, `heavy_in_flight`, `decide` and the two
      workflow scans. Write `scripts/ci-capacity.json` exactly as in *Interfaces*.
- [ ] **Step 4: Run the self-test.** Expected: rc 0.
- [ ] **Step 5: Manifest.** Add to `scripts/mutations/ci-capacity.json`:

| Edit (the logic change; the executor fixes the exact strings) | Case that must go red |
|---|---|
| `is_heavy` accepts any workflow name | row 3 |
| `is_heavy` drops the `batch/` prefix test (every push is heavy) | row 2 |
| `in_flight` tests `status == "in_progress"` instead of `!= "completed"` | row 4 |
| `decide` compares with `>` instead of `>=` | row 6 |
| `decide` counts only runs whose event equals the start's kind | row 7 |
| the 39 check reads the table's own value on both sides | row 9 |

- [ ] The standard per-task footer.

## Task 2: Reading GitHub, and CANNOT RUN

**Files:** Modify `scripts/ci-capacity.py`, `scripts/mutations/ci-capacity.json`.

**Consumes:** Task 1. **Produces:** `gh_runs`, `gh_prs`, `CannotRun`, `--status`, the default `Run` (a
subprocess runner that kills its process group at a 20-second deadline for the whole invocation, the pattern
of `Budget` in `scripts/check-stalled-work.py`).

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Rows become `WorkflowRun`s | a fake `run` returning two JSON rows | two values, fields mapped as in *Interfaces* |
| 2 | `gh` exits non-zero | fake rc 1, stderr "HTTP 502" | `CannotRun` |
| 3 | `gh` prints something that is not a JSON list | fake stdout `{}` and then `not json` | `CannotRun` both times |
| 4 | `gh` is missing or the deadline passes | fake raising `FileNotFoundError`; a real child that sleeps past a 1-second test deadline | `CannotRun`; the sleeping child is dead afterwards |
| 5 | The answer may be truncated | exactly `limit` rows, the last not completed | `CannotRun` naming the limit |
| 6 | `--status` prints the count and each run in flight | one heavy and one light run in flight | rc 0; one line each, the heavy one marked; the limit printed |
| 7 | `--status` cannot run | fake rc 1 | rc 2; the text contains `CANNOT RUN` and `NOT RUN` |
| 8 | Neither query names `mergeable` | the argv each function builds | no element contains `mergeable` |
| 9 | A row missing a field | a row without `status` | `CannotRun`, never a default |

- [ ] **Step 1: Write rows 1–9 as failing cases.** `main` is driven with `run=` and `out=` injected.
- [ ] **Step 2: Run the self-test.** Expected: rc 1 on the new cases only.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the self-test.** Expected: rc 0.
- [ ] **Step 5: Manifest.**

| Edit | Case |
|---|---|
| `gh_runs` returns `[]` when rc is non-zero | row 2 |
| the truncation test is removed | row 5 |
| `--status` returns 0 on `CannotRun` | row 7 |
| a missing `status` defaults to `"completed"` | row 9 |

- [ ] The standard per-task footer.

## Task 3: Which commands start a run, and whether a push does

**Files:** Modify `scripts/ci-capacity.py`, `scripts/mutations/ci-capacity.json`.

**Consumes:** Tasks 1–2. **Produces:** `Start`, `classify`, and `decide` for a push with a non-empty
`replaces`.

**How a command is read.** The text is split on `&&`, `||`, `;` and `|` outside quotes with `shlex`. Leading
`NAME=value` words are skipped. A leading `cd <dir>` segment and `git -C <dir>` change the directory the
rest is resolved in. Each segment that is one of the commands below yields one `Start`. A segment the reader
cannot resolve, and any text containing `push` inside `$(`, a backtick or a subshell, yields a `Start` with
`counts=True` and `branch=None` (doubt counts).

**How a push is classified** (§5.1). For `git push [flags] [<remote> [<refspec>…]]`:
1. Target branch and pushed commit come from the refspec (`src:dst`, a bare name, `HEAD`), or, with no
   refspec, from the current branch and its upstream. A delete (`:dst`, `--delete`) and a tag start nothing.
2. Target is the default branch: `counts=False` (2 jobs, never refused). Target under `batch/`: counts (P5).
3. No open pull request has that branch as its head: `counts=False`.
4. Exactly one does: `git fetch origin <base>`, then `git merge-tree --write-tree origin/<base> <sha>`.
   Exit 0 counts; exit 1 does not; a failed fetch or any other exit counts.
5. `replaces` is the ids of the `CI` runs in flight with event `pull_request` whose branch is that head.
   When two open pull requests share the head, `replaces` is empty and the push counts.

`decide` for a push at the limit: `ADMIT` only when every heavy run in flight is in `replaces` and every live
reservation is for that same branch.

**Enumerated Behaviors** (fixtures are real repositories in a temporary directory with a local bare `origin`;
`gh` is the fake `run`)

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | `gh pr create` counts, draft or not | `gh pr create --draft --fill`, then without `--draft` | one `Start`, kind `pr-create`, `counts=True`, both times |
| 2 | `gh pr reopen`, `gh pr ready`, `gh run rerun` of a heavy run count | each command; the rerun's id names a completed `CI` pull-request run | kinds `pr-reopen`, `pr-ready`, `rerun`; `counts=True` |
| 3 | A rerun of a light run, and `gh workflow run`, do not count | a rerun id of a `Schema gates` run; `gh workflow run strace-measure.yml` | `counts=False`; kind `dispatch` for the second |
| 4 | A rerun whose id is not in the list | an unknown id | `counts=True` |
| 5 | A push whose commit merges cleanly with the base | open pull request for `feat`; the pushed commit merges cleanly | `counts=True`; `replaces` holds that pull request's own run |
| 6 | A push whose commit still conflicts with the base | same, the pushed commit conflicts with `origin/master` | `counts=False` |
| 7 | A merge commit that resolves the conflict | the pull request was conflicting before; the pushed merge commit is clean | `counts=True`, exactly as row 5 |
| 8 | One branch, two open pull requests | two fake pull-request rows with the same head | `counts=True`, `replaces` empty |
| 9 | The directory comes from `cd` or `-C` | `cd <fixture> && git push origin HEAD:refs/heads/feat`; `git -C <fixture> push origin feat`, run from another cwd | the same `Start` as row 5 |
| 10 | Two starts in one command | `git push origin feat && gh pr create --fill` | two `Start`s |
| 11 | A push the reader cannot resolve | `git push origin "$BR"`; `(cd x; git push)`; `` `git push` `` | `counts=True`, `branch=None` |
| 12 | The override prefix does not hide the command | `ALLOW_CI_OVER_CAPACITY=1 git push origin feat` | the same `Start` as row 5 |
| 13 | A push to a branch with no pull request, to the default branch, a delete, a tag | four commands | `counts=False` each |
| 14 | A push to `batch/x` typed directly | `git push origin batch/x` | kind `batch`, `counts=True` |
| 15 | The fetch fails, or `merge-tree` exits 2 | `origin` removed; a fake `run` giving rc 2 for `merge-tree` | `counts=True` both times |
| 16 | The answer ignores `mergeable` | row 5's and row 7's fake rows carrying `"mergeable": "CONFLICTING"`, `"UNKNOWN"`, `"MERGEABLE"` in turn | three identical `Start`s each |
| 17 | The own-run exception | limit 1; the only heavy run in flight is in `replaces` | `decide` returns `ADMIT` |
| 18 | The exception is exact | same push; another pull request's run, then a batch run, also in flight | `REFUSE` both times |
| 19 | A merge is never a start | `gh pr merge 12 --squash`, `python3 scripts/batch-ci.py land …` | no `Start` |
| 20 | A command with none of the words | `ls -la`, `git status` | no `Start`, and `run` was never called |

- [ ] **Step 1: Codex review of this behaviours table** before any case is written (more than 8 behaviours,
      several error paths: `docs/process-checklists.md` → *Per-Task Checklist*). Fold what it finds into the table.
- [ ] **Step 2: Write rows 1–20 as failing cases.** Row 16 builds its two worlds in ONE case.
- [ ] **Step 3: Run the self-test.** Expected: rc 1 on the new cases only.
- [ ] **Step 4: Implement `classify` and extend `decide`.**
- [ ] **Step 5: Run the self-test.** Expected: rc 0.
- [ ] **Step 6: Manifest.**

| Edit | Case |
|---|---|
| `merge-tree` exit 1 is treated as counting | row 6 |
| `merge-tree` exit 0 is treated as not counting | row 5 |
| a failed fetch yields `counts=False` | row 15 |
| an unresolvable push yields no `Start` | row 11 |
| `replaces` is filled for every open pull request's runs, not only this head's | row 18 |
| `replaces` is filled when two pull requests share the head | row 8 |
| `--draft` returns no `Start` | row 1 |
| the push exception admits when ANY heavy run is in `replaces` (`any` for `all`) | row 18 |
| the early return is removed (the script queries on every command) | row 20 |
| `cd <dir>` is ignored | row 9 |

- [ ] The standard per-task footer.

## Task 4: The reservation, under one lock

**Files:** Modify `scripts/ci-capacity.py`, `scripts/mutations/ci-capacity.json`.

**Consumes:** Tasks 1–3. **Produces:** `with_reservation`, `--ask <kind> [--branch B] [--holder H]`,
`--release <id>`, and the reservation record `{"id", "holder", "branch", "kind", "at"}`.

**Rules.** The directory is `<git rev-parse --git-common-dir>/concurrency/` (P3), made on first use. Every
read and write of `ci-reservations.json` happens while `fcntl.flock(LOCK_EX)` is held on `lock` in that
directory. Under the lock the script re-reads GitHub, drops each reservation that has ended, decides, and
writes. A reservation has ended when `now - at >= 600`, or when a heavy run exists with `created >= at` and
(the reservation's branch is null or equals the run's branch). `--ask` exits 0 and prints the reservation id
on ADMIT, 1 on REFUSE, 2 on CANNOT RUN. With `ALLOW_CI_OVER_CAPACITY=1` in the environment a REFUSE becomes
an ADMIT that still records its reservation and prints that the override was used.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | An admit records a reservation | `--ask pr-create --branch a`, nothing in flight | rc 0; the file holds one record for `a` |
| 2 | A live reservation counts | then `--ask pr-create --branch b`, GitHub still showing nothing | rc 1 |
| 3 | Two raced calls do not both pass | two real processes started together against one fixture clone, from two linked worktrees | exactly one rc 0 and one rc 1, in 20 of 20 repeats |
| 4 | A reservation ends when its run appears | the fake then shows a heavy run on `a` created after `at` | the record is dropped; the count is 1 run, not 2 |
| 5 | A reservation ends at 600 seconds | `now = at + 599`, then `at + 600`, no run | counted, then dropped |
| 6 | A corrupt file | the file holds `not json` | rc 2; the text names the file and says NOT RUN |
| 7 | `--release` removes exactly its record | two records; release one id | the other remains; an unknown id is rc 1 |
| 8 | The override admits and still reserves | at the limit, `ALLOW_CI_OVER_CAPACITY=1` in the environment | rc 0; a record written; the output names the override |
| 9 | A push's reservation for its own branch does not block that branch | a reservation for `feat`, then a second push to `feat` | `ADMIT` |
| 10 | CANNOT RUN writes nothing | `gh` fails under the lock | rc 2; the file is unchanged |
| 11 | A run older than the reservation does not end it | a heavy run on `a` with `created < at` | the reservation stays |

- [ ] **Step 1: Write rows 1–11 as failing cases.** Row 3 uses real processes and a real lock; it is the only
      case allowed to be slow, and it states its repeat count in its name.
- [ ] **Step 2: Run the self-test.** Expected: rc 1 on the new cases only.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the self-test.** Expected: rc 0.
- [ ] **Step 5: Manifest.**

| Edit | Case |
|---|---|
| the `flock` call is removed | row 3 |
| the re-read of GitHub under the lock is replaced by the value read before it | row 3 |
| live reservations are not added to the count | row 2 |
| `>= 600` becomes `> 600` | row 5 |
| the "its run appeared" test drops the `created >= at` clause | row 11 |
| a corrupt file is read as an empty list | row 6 |
| the override skips writing the reservation | row 8 |

- [ ] The standard per-task footer.

## Task 5: The hook, the refusal and the override

**Files:** Create `.claude/hooks/ci-capacity.sh`. Modify `scripts/ci-capacity.py`, `.claude/settings.json`,
`scripts/mutations/ci-capacity.json`.

**Consumes:** Tasks 1–4. **Produces:** `answer`, `--hook`.

**Contract.** `--hook` reads the PreToolUse JSON on stdin (`tool_input.command`, `cwd`). It always exits 0.
A denial is `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
"permissionDecisionReason": "<text>"}}` on stdout. An admit with lines prints
`{"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": "<lines>"}}` with NO
`permissionDecision` (P11). No start found: no output. The wrapper is the shape of
`.claude/hooks/agent-long-call.sh`: it runs the script and turns every non-zero exit into 1.

**The refusal text** (D2), one paragraph, every name passed through `shape`:
`CI capacity: REFUSED — 1 of 1 heavy runs in flight: PR #<n> (<branch>), run <id>, <age> old. This command
would start another. Merge or wait for that run, or prefix ALLOW_CI_OVER_CAPACITY=1 to start it anyway.`
For a reservation it names the holder and its age in place of the run. For CANNOT RUN (P2):
`CI capacity: NOT RUN — <reason>. Treat the count as unknown. Refused; prefix ALLOW_CI_OVER_CAPACITY=1 to
proceed.`

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | One refusal per refused row of §5.1 | at the limit: `gh pr create`, `gh pr create --draft`, `gh pr reopen 7`, `gh pr ready 7`, `gh run rerun <heavy id>`, a clean push to another pull request's branch | a deny for each, six cases |
| 2 | The refusal names the pull request and the override | row 1's first command | the reason contains the in-flight pull request's number and `ALLOW_CI_OVER_CAPACITY=1` |
| 3 | The override admits | the same command with the prefix | no deny; a reservation exists |
| 4 | The own-run push is not refused | the only heavy run is the pushed pull request's own | no deny |
| 5 | A merge-commit push to a pull request GitHub calls CONFLICTING, then UNKNOWN | the fake rows carry that field; another pull request's run is in flight; the pushed commit is clean | a deny both times |
| 6 | A conflicting push is not refused | at the limit | no deny, no reservation |
| 7 | Never refused | at the limit: `gh pr merge 7 --squash`, `gh workflow run strace-measure.yml`, a push to a branch with no pull request | no deny |
| 8 | `gh` unreachable | fake rc 1 on the runs query, command `gh pr create` | a deny whose reason contains `NOT RUN` |
| 9 | `gh` unreachable and the command starts nothing | `git status` | no output; `run` not called |
| 10 | `gh pr ready` reserves nothing | below the limit | no deny; the reservation file has no new record (P6) |
| 11 | Two starts, one refused | `git push origin feat && gh pr create`, where only the second is over the limit | a deny (the whole command is refused) |
| 12 | Malformed hook JSON, or a tool that is not `Bash` | stdin `not json`; `tool_name: "Edit"` | exit 0, no output for `Edit`; for malformed stdin the wrapper's exit is 1 with a line on stderr saying NOT RUN |
| 13 | The wrapper reaches the script | run `.claude/hooks/ci-capacity.sh` with row 1's JSON against a fixture | the same deny JSON |
| 14 | The hook is registered | read `.claude/settings.json` | one PreToolUse `Bash` entry runs `run-hook.sh ci-capacity.sh`, with no `if:` and `"timeout": 60` |

- [ ] **Step 1: Measure the admit channel (P11).** In a scratch settings file, register a PreToolUse hook that
      prints `additionalContext` holding a sentinel word, run one `Bash` call, and ask the model for the word.
      **FAILS IF** the word is not visible to the model. On a fail, admit lines go out as a top-level
      `systemMessage` instead; record which channel was verified, and against which Claude Code version, in
      the script's docstring.
- [ ] **Step 2: Write rows 1–14 as failing cases.**
- [ ] **Step 3: Run the self-test.** Expected: rc 1 on the new cases only.
- [ ] **Step 4: Implement `answer`, `--hook`, the wrapper and the settings entry.** The settings entry:

```json
{
  "type": "command",
  "command": "bash \"${CLAUDE_PROJECT_DIR:-.}\"/.claude/hooks/run-hook.sh ci-capacity.sh",
  "timeout": 60
}
```

- [ ] **Step 5: Run the self-test**, then `python3 scripts/check-run-hook.py --self-test` and
      `bash .claude/hooks/block-default-branch-push.sh --self-test`. Expected: rc 0 each (the push hook is
      unchanged and still first).
- [ ] **Step 6: Manifest.**

| Edit | Case |
|---|---|
| `--hook` prints nothing on REFUSE | row 1 (`gh pr create`) |
| the refusal omits the override's name | row 2 |
| CANNOT RUN prints nothing | row 8 |
| the override check is always true | row 1 (`gh pr reopen 7`) |
| `pr-ready` is dropped from the commands read | row 1 (`gh pr ready 7`) |
| `rerun` is dropped from the commands read | row 1 (`gh run rerun`) |
| a compound command stops at its first `Start` | row 11 |
| `pr-ready` writes a reservation | row 10 |

- [ ] The standard per-task footer.

## Task 6: What is printed beside an admit

**Files:** Modify `scripts/ci-capacity.py`, `scripts/mutations/ci-capacity.json`.

**Consumes:** Task 5. **Produces:** the light-run lines and the queue-rule line in `Answer.lines`.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Light runs in flight are printed | an admit while a `schedule` run of `CI`, a master push and a `strace-measure` run are in flight | three lines, each with the workflow, the event and the table's job count for it |
| 2 | Nothing light in flight | an admit, nothing else in flight | no light-run line |
| 3 | The queue-rule line | an admit for branch `a`; open pull request `b` is not merged, its latest `CI` pull-request run concluded `success`, and `git merge-tree --write-tree <a> <b>` exits 1 | one line naming `b`'s pull request: merge it first, or this run is voided when it merges |
| 4 | No line when the two do not conflict | same, `merge-tree` exits 0 | no line |
| 5 | No line when `b`'s latest run is not green | conclusion `failure`; then still in flight | no line |
| 6 | `b`'s head is not in the local object store | the fake row names a sha the fixture lacks | a line saying NOT RUN for that pair, never silence |
| 7 | The line is advice | row 3 | the verdict is still `ADMIT` |
| 8 | "Latest" is by creation time | `b` has an older `success` and a newer `failure` | no line |
| 9 | The lines also ride a refusal | a refusal while the nightly sweep is in flight | the reason contains the light-run line |

- [ ] **Step 1: Write rows 1–9 as failing cases.** Row 3 and row 4 are built in one case with two worlds.
- [ ] **Step 2: Run the self-test.** Expected: rc 1 on the new cases only.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the self-test.** Expected: rc 0.
- [ ] **Step 5: Manifest.**

| Edit | Case |
|---|---|
| the light-run lines are not appended | row 1 |
| the queue-rule test accepts any conclusion | row 5 |
| the queue-rule test treats `merge-tree` exit 0 as a conflict | row 4 |
| a missing object prints nothing | row 6 |
| "latest" takes the first row, not the newest | row 8 |
| a queue-rule line turns the verdict into `REFUSE` | row 7 |

- [ ] The standard per-task footer.

## Task 7: `batch-ci.py` asks for itself

**Files:** Modify `scripts/batch-ci.py`, `scripts/mutations/batch-ci.json`. Modify `scripts/ci-capacity.py`
only to expose its argument parser as `parse_args(argv)`.

**Consumes:** Task 4's `--ask` and `--release`. **Produces:** two call sites and one release.

**Where.** In `plan`, after the `if not push:` DRY RUN return and BEFORE the `_git(run, root, "push", …)` of
the batch branch: `run(["python3", "scripts/ci-capacity.py", "--ask", "batch", "--branch", branch,
"--holder", "batch-ci"])`. In `land`, before its first merge and only when `do_land` is true:
`--ask land --holder batch-ci-land:<branch>`. `_refresh` does NOT ask: the admission at the start of `land`
covers its one push. When `land` returns without having called `_refresh`'s push, it runs
`--release <id>` with the id the ask printed. rc 1 is `STOP — CI capacity: …` and returns 1 with nothing
pushed or merged; rc 2 is the script's existing `CANNOT RUN — … Treat this as NOT RUN.` with rc 2. The
override reaches the child through the environment (P1).

**Enumerated Behaviors** (driven through `main(argv, run=fake)`, as the script's existing cases are)

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | The batch push asks first | a pushing run; the fake admits | the ask argv is recorded BEFORE the push argv |
| 2 | Refused, it pushes nothing | the fake answers the ask with rc 1 | rc 1; output begins `STOP`; no push argv was run |
| 3 | A dry run does not ask | no push flag | no ask argv |
| 4 | `land` asks once, before its first merge | two members, both clean; the fake admits | exactly one ask; it precedes the first `gh pr merge` argv |
| 5 | `land` refused at its start merges nothing | the fake answers rc 1 | rc 1; `STOP`; no merge argv, no push argv |
| 6 | An admitted `land` is not asked again at its refresh | two members; the second is DIRTY after the first lands | one ask in total; the refresh push argv runs; no release |
| 7 | `land` releases when it exits without a refresh | row 4; then a `land` that stops on an existing STOP path after the ask | one `--release <id>` argv with the id the ask printed, in both |
| 8 | The gate cannot run | the fake answers rc 2 | rc 2; `CANNOT RUN`; nothing pushed or merged |
| 9 | A `land` that only reports (`do_land` false) does not ask | the report form | no ask argv |
| 10 | The argv is the gate's real grammar | each argv this script builds, parsed by `ci-capacity.py`'s `parse_args` (loaded by path) | each parses; a misspelled flag would not |
| 11 | The ask is skipped by nothing else | a pushing run with every optional flag the script has | row 1's order still holds |

- [ ] **Step 1: Write rows 1–11 as failing cases** in `batch-ci.py`'s self-test.
- [ ] **Step 2: Run** `python3 scripts/batch-ci.py --self-test`. Expected: rc 1 on the new cases only.
- [ ] **Step 3: Implement the two asks and the release.**
- [ ] **Step 4: Run both self-tests.** Expected: rc 0 each.
- [ ] **Step 5: Manifest** (`scripts/mutations/batch-ci.json`).

| Edit | Case |
|---|---|
| the ask before the batch push is removed | row 1 |
| a refusal before the batch push is ignored (rc not read) | row 2 |
| the ask in `land` moves after the first merge | row 4 |
| a refusal in `land` is ignored | row 5 |
| `_refresh` asks again and stops on rc 1 | row 6 |
| the release is removed | row 7 |
| rc 2 from the ask is treated as an admit | row 8 |

- [ ] The standard per-task footer, with `--only scripts/batch-ci.py` as a second mutation run.

## Task 8: Layer 4's line — more heavy runs than the limit

**Files:** Modify `scripts/check-stalled-work.py`, `scripts/mutations/check-stalled-work.json`.

**Consumes:** `gh_runs`, `heavy_in_flight`, `load_table` from `ci-capacity.py`, loaded by path (P7).
**Produces:** one new state, `OVER-CAPACITY`, in `STALLED_STATES` and in the FIRST tier of `HOOK_TIERS`
(it is waste happening now), and a `runs=` parameter on `main` beside the existing `prs=`.

**The line.** `OVER-CAPACITY: <n> heavy CI runs in flight, limit <limit>: <branch> run <id>, …` with the
action `cancel all but the front: gh run cancel <id>`. Reservations are not counted here: this line reports
what GitHub is running. The runs query runs inside the hook's existing `Budget`.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Two heavy runs in flight, limit 1 | injected `runs` returning two | one `OVER-CAPACITY` line naming both runs |
| 2 | One heavy run | one | no such line |
| 3 | Light runs do not count | one heavy run plus the nightly sweep and a master push | no such line |
| 4 | The limit is the table's | a fixture table with limit 2, two heavy runs; then three | no line; then a line |
| 5 | The runs query cannot run | injected `runs` raising `CannotRun` | one line saying the heavy-run count was NOT RUN and why; every other line of the check is unchanged |
| 6 | The line survives the hook's line cap | `--hook` with nine other items | the `OVER-CAPACITY` line is among the lines printed |
| 7 | Branch names are shaped | a run whose branch holds a plan-like slug | the printed text passes through `shape` |
| 8 | The count is the gate's count | the same runs list given to `ci-capacity.heavy_in_flight` and to this line | the two numbers are equal, at two different lists in ONE case |

- [ ] **Step 1: Write rows 1–8 as failing cases** in `check-stalled-work.py`'s self-test.
- [ ] **Step 2: Run** `python3 scripts/check-stalled-work.py --self-test`. Expected: rc 1 on the new cases only.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run it.** Expected: rc 0, the docstring's count raised by the number of new cases.
- [ ] **Step 5: Manifest** (`scripts/mutations/check-stalled-work.json`).

| Edit | Case |
|---|---|
| the comparison `> limit` becomes `>= limit` | row 2 |
| the line counts every run in flight, not the heavy ones | row 3 |
| the limit is the literal 1 | row 4 |
| `CannotRun` from the runs query prints nothing | row 5 |
| `OVER-CAPACITY` moves to the last tier | row 6 |

- [ ] The standard per-task footer, with `--only scripts/check-stalled-work.py`.

## Task 9: Registration, the reworded rule, and the slice's gates

**Files:** `docs/dev-process.md`, `docs/process-checklists.md`, `scripts/sweep-costs.json`, the registries
below, and the **[COORDINATOR]** files.

- [ ] **Step 1: Reword the draft-pull-request rule** (§5.2's last paragraph). In `docs/dev-process.md`, the
      `scripts/check-plan-code.py` row of *What is mechanically enforced* ends "open a DRAFT PR at slice
      start". Replace those words with: "open a DRAFT PR once `ci-capacity.py --status` shows no heavy run in
      flight (the gate refuses it otherwise)". Add ONE pointer row to the same table:
      `.claude/hooks/ci-capacity.sh` + `scripts/ci-capacity.py` — "a command that would start a second heavy
      CI run is refused (`ALLOW_CI_OVER_CAPACITY=1`); best-effort, the bound is in the script". Put the full
      row (the command table of §5.1, the bound of §5.4, P1–P8) in `docs/process-checklists.md` →
      *Mechanically enforced checks — the full rows*.
- [ ] **Step 2: Price the new target.** Time `python3 scripts/ci-capacity.py --self-test` three times, take
      the median, multiply by 1.44, round up, and add the `scripts/ci-capacity.py` row and its `hand-timed:`
      source line to `scripts/sweep-costs.json`, in the form of the `scripts/check-regen-features-hook.py` row.
      Re-price `scripts/batch-ci.py` and `scripts/check-stalled-work.py` the same way if their self-tests
      grew by more than a second.
- [ ] **Step 3: Run each registry and do what its message says.** Each is a separate command; read each rc.
      `python3 scripts/check-selftest-counts.py --changed`; `python3 scripts/check-ratchet-contract.py`;
      `python3 scripts/check-guard-coverage.py`; `python3 scripts/check-fixture-variation.py`;
      `python3 scripts/check-shipping-sets.py --map docs/marketplace/components.json`; `python3 scripts/check-plan-code.py --self-test`
      (its shipped-manifest list names every manifest). Expected: rc 0 each after the entries they ask for.
- [ ] **Step 4: [COORDINATOR]** Add the pin for `scripts/ci-capacity.py` (and raise the pins of the two
      extended manifests) in `scripts/mutations/expected_mutations.py`. Append the growth line to
      `scripts/sweep-growth.jsonl` with the seconds Step 2 measured. Add the `ci-capacity self-test` step to
      `.github/workflows/ci.yml` beside the `check-agent-long-call self-test` step.
- [ ] **Step 5: Run the document and PR-only gates**, each as its own command:

```bash
python3 scripts/check-docs.py
python3 scripts/check-anchors.py
python3 scripts/check-plan-file-tags.py
python3 scripts/check-reference-namespace.py --base origin/master
python3 scripts/check-doc-citations.py --base origin/master
```

      Expected: rc 0 each. The two `--base` gates read the COMMITTED tree: commit first.
- [ ] **Step 6: [COORDINATOR]** In `docs/backlog.md`, mark backlog #811's interim rule ("CI runs on the FRONT
      pull request only while landing a queue") as replaced by the gate and the queue rule, and tick S1 in
      the roadmap, in this slice's pull request. Open the pull request when
      `python3 scripts/ci-capacity.py --status` shows no heavy run in flight.
- [ ] **Step 7: Live check, once, after the merge.** With a heavy run in flight, type
      `gh pr create --draft --fill` on a scratch branch. **FAILS IF** no refusal is printed, or the refusal
      names no pull request. Record the commit it was verified against in the pull request's merge note.

---

# Slice S1b — GitHub's group behind the gate

S1b starts only after S1 is merged. Its first task is a measurement, and the slice stops there if it fails.

## Task 10: The probe (runs FIRST)

**[COORDINATOR]** — it touches GitHub and a workflow file. Nothing in the repository's master changes.

**What it measures** (§5.5, "NOT MEASURED"): on this account, do two heavy runs in ONE group run one at a
time, when one of them is started from GitHub's web page; and is the nightly sweep left alone?

- [ ] **Step 1:** Cut two scratch branches from master, `probe-group-a` and `probe-group-b`. On each, change
      ONLY `ci.yml`'s `concurrency:` block to the block in Task 12, and add one differing comment line so the
      two heads differ.
- [ ] **Step 2:** Open pull request A (`ALLOW_CI_OVER_CAPACITY=1` is not needed for the first). Open pull
      request B as a draft, let its run start under the override, cancel that run at once, and wait for A's
      run to be the only one in flight. Time this so A's run is in flight at 08:30 UTC, when the nightly
      schedule fires.
- [ ] **Step 3:** Within one minute: push an empty commit to A's branch under the override (run 1), and in
      GitHub's web page press "Re-run all jobs" on B's cancelled run (run 2).
- [ ] **Step 4:** Every 30 seconds for 10 minutes, record
      `gh run list --limit 20 --json databaseId,event,headBranch,status,createdAt` and, for each of the two
      runs, `gh run view <id> --json jobs`. Keep the raw output.
- [ ] **Step 5:** Cancel both runs, close both pull requests, delete both branches.
- [ ] **Step 6:** Write the result into this plan under *Probe result*: the date, the two run ids, the
      commit of each branch, and each observation below as OBSERVED or NOT OBSERVED.

**The probe FAILS IF** any of these is observed:
1. a job of run 1 and a job of run 2 are `in_progress` in the same sample;
2. the scheduled run is `pending` behind, or cancelled by, a probe run (if no scheduled run started during
   the window, this is recorded NOT OBSERVED and stays owed to Task 13);
3. run 2, started from the web page, lands in a different group (it starts at once while run 1 runs).

Also recorded, not gating: what happened to A's earlier run when run 1 was pushed (with `cancel-in-progress`
off it should keep running, and run 1 should wait), and whether a third start cancels a waiting one.

- [ ] **Step 7: On a FAIL, stop.** S1b is not built; the result is option A of §9 Q1 with its stated bound.
      Record the failing observation in backlog #811 and notify the owner in one line.

### Probe result

Not run yet.

## Task 11: Push first, cancel after

**Files:** Create `.claude/hooks/ci-capacity-post.sh`. Modify `scripts/ci-capacity.py`,
`.claude/settings.json`, `scripts/mutations/ci-capacity.json`.

**Consumes:** `Start.replaces` (Task 3), the lock (Task 4). **Produces:** `--post-hook`, and the pending-cancel
record `{"tool_use_id", "branch", "sha", "remote", "run_ids", "at"}` in
`<git common dir>/concurrency/ci-pending-cancels.json`.

**Rules** (§5.5, C3-M2). When `--hook` ADMITS a push whose `replaces` is not empty, it writes one
pending-cancel record under the lock, keyed by the hook input's `tool_use_id`. `--post-hook` reads the
PostToolUse JSON; for a record with the same `tool_use_id` it runs `git ls-remote <remote> refs/heads/<branch>`
and, ONLY when the answer equals the recorded sha, runs `gh run cancel <id>` for each recorded id. Then it
deletes the record. Any other answer cancels nothing. A record older than 600 seconds is deleted unread.
This task ships BEFORE the group change: while GitHub's per-pull-request group still exists, the cancel finds
the run already cancelled, and that `gh` failure is ignored.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | An admitted push to a pull request with its own run in flight records the run | `--hook` on that push | one record with that run's id and the pushed sha |
| 2 | The push landed | `--post-hook`; the fixture remote's branch head equals the sha | `gh run cancel <id>` was run once; the record is gone |
| 3 | The push FAILED as non-fast-forward | a real rejected push in the fixture; then `--post-hook` | no cancel argv; the record is gone |
| 4 | `ls-remote` cannot answer | the remote removed | no cancel; a line saying the cancel was NOT RUN and the run id it left |
| 5 | A different `Bash` call's post hook | another `tool_use_id` | the record is untouched; nothing is cancelled |
| 6 | The cancel finds the run already finished | `gh run cancel` returns non-zero | exit 0; one line naming the run; the record is gone |
| 7 | A push with nothing to replace | `replaces` empty | no record is written |
| 8 | A stale record | `now = at + 600` | deleted, nothing cancelled |
| 9 | Only the recorded ids are cancelled | another pull request's run is also in flight | its id is in no cancel argv |
| 10 | The hook is registered | read `.claude/settings.json` | one PostToolUse `Bash` entry runs `run-hook.sh ci-capacity-post.sh` with `"if": "Bash(*push*)"` |
| 11 | A failed push fires the post step too | read `.claude/settings.json` | the same wrapper is also registered under PostToolUseFailure for `Bash(*push*)` |

- [ ] **Step 1: Measure the seam.** Confirm with a sentinel that the PreToolUse and PostToolUse inputs of one
      `Bash` call carry the same `tool_use_id`, and which of PostToolUse and PostToolUseFailure fires for a
      `git push` that exits non-zero. **FAILS IF** the ids differ or are absent; then key the record by the
      command text plus cwd, and say so in the docstring.
- [ ] **Step 2: Write rows 1–11 as failing cases.** Row 3 pushes for real to the fixture's bare `origin`.
- [ ] **Step 3: Run the self-test.** Expected: rc 1 on the new cases only.
- [ ] **Step 4: Implement** `--post-hook`, the wrapper and the two settings entries.
- [ ] **Step 5: Run the self-test.** Expected: rc 0.
- [ ] **Step 6: Manifest.**

| Edit | Case |
|---|---|
| the `ls-remote` comparison is removed (always cancel) | row 3 |
| the comparison is inverted | row 2 |
| the cancel loop covers every heavy run in flight | row 9 |
| a failed `ls-remote` cancels | row 4 |
| the record is matched without its `tool_use_id` | row 5 |

- [ ] The standard per-task footer.

## Task 12: The group, and layer 4's cancelled-run line

**Files:** **[COORDINATOR]** `.github/workflows/ci.yml`. Modify `scripts/ci-capacity.py`,
`scripts/check-stalled-work.py`, both manifests.

The block that replaces today's `concurrency:` block (P9). Its comment keeps the existing warnings about the
master push and the schedule, and adds that the gate, not GitHub, now cancels a replaced pull-request run:

```yaml
concurrency:
  group: ${{ (github.event_name == 'pull_request' || startsWith(github.ref, 'refs/heads/batch/')) && 'ci-heavy' || format('ci-{0}-{1}-{2}', github.workflow, github.event_name, github.ref) }}
  cancel-in-progress: false
```

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | The gate knows which group is installed | a line scan of `ci.yml`'s `concurrency:` block | `shared` when the group text contains `'ci-heavy'` and `cancel-in-progress` is `false`; `per-pr` for today's text; anything else is `CannotRun` |
| 2 | The heavy definition and the group agree | the two conditions in the group expression | they are `pull_request` and the `batch/` ref, the same two `is_heavy` tests; the case fails when either side changes alone |
| 3 | The schedule and the master push keep today's keys | the expression's else-branch | it is the `format` of workflow, event and ref |
| 4 | A cancelled run on an open pull request's head produces a line | `check-stalled-work.py` with a `CI` pull-request run, conclusion `cancelled`, whose sha is an open pull request's head, and no later run on that sha | one `OVER-CAPACITY` line: the run was cancelled, nothing reports for this head, re-run it |
| 5 | A cancelled run on an old commit is silent | the run's sha is not the pull request's head | no line |
| 6 | A cancelled run followed by a newer run on the same head is silent | a later run on that sha exists | no line |
| 7 | The gate's own cancel is not reported | Task 11 cancelled the run and the push moved the head | no line (the sha is no longer the head) |

- [ ] **Step 1: Write rows 1–7 as failing cases** (rows 1–3 in `ci-capacity.py`, rows 4–7 in
      `check-stalled-work.py`). Rows 1–3 fail today because the block is the per-pull-request one: row 1 is
      written to expect `shared`.
- [ ] **Step 2: Run both self-tests.** Expected: rc 1 on the new cases only.
- [ ] **Step 3: Implement** the scan and the line.
- [ ] **Step 4: [COORDINATOR]** Replace the `concurrency:` block in `ci.yml` with the block above, in this
      slice's pull request, only when Task 10's result says PASS.
- [ ] **Step 5: Run both self-tests.** Expected: rc 0 each.
- [ ] **Step 6: Manifest.**

| Edit | Case |
|---|---|
| the scan accepts `cancel-in-progress: true` as `shared` | row 1 |
| the cancelled-run test drops "is the open pull request's head" | row 5 |
| the cancelled-run test drops "no later run on that sha" | row 6 |
| the cancelled-run line is not emitted | row 4 |

- [ ] The standard per-task footer, then Task 9's Steps 2, 3 and 5 again for this slice's changes, and
      **[COORDINATOR]** the pins and the growth line.

## Task 13: Verification on GitHub, after the merge

**[COORDINATOR]**. Each observation is recorded with the commit of master it was made against.

- [ ] **Step 1:** With pull request A's run in flight, push a clean commit to A through the gate.
      **FAILS IF** A's earlier run is still `in_progress` two minutes after the push landed.
- [ ] **Step 2:** Push to A a commit the remote rejects as non-fast-forward.
      **FAILS IF** A's run in flight is cancelled.
- [ ] **Step 3:** At the next nightly schedule that overlaps a heavy run: **FAILS IF** the scheduled run is
      pending behind the heavy run, or either was cancelled by the other. This closes Task 10's clause 2 if
      it was NOT OBSERVED there.
- [ ] **Step 4:** Start a second heavy run from the web page while one runs. **FAILS IF** jobs of both are in
      progress in one sample, or `check-stalled-work.py --hook` prints no `OVER-CAPACITY` line while both are
      in flight.
- [ ] **Step 5:** Tick S1b in the roadmap and in backlog #811 with those observations.

---

## Gates for each slice's pull request

Local, before the push: every self-test this plan touches; `check-plan-code.py --mutate . --only <script>` for
each of the three scripts; Task 9 Step 3's registries; Task 9 Step 5's document gates.
In CI: the pull request's selected sweep. `python3 scripts/check-merge-ready.py --pr <N>` from the pull
request's worktree decides the merge. Both slices change a hook and `.claude/settings.json`, and S1b loosens
nothing but changes `ci.yml`: expect the script to answer for itself, and treat a HOLD as the owner's.

## Bounds this plan does not close

- The command reader is a second reader of `git push` beside `block-default-branch-push.sh`. They answer
  different questions; doubt counts in this one. A shape neither has met is Review Focus 1.
- The gate reads GitHub at one moment; a base that moves between the fetch and the push can make the local
  merge answer differ from GitHub's. Task 8's line is the lagging check.
- The reservation covers one clone. Another clone, another machine and the web page are covered only by S1b.
- The mutation entries show each named case is load-bearing. They do not show the cases are complete.
- Every figure about GitHub's group behaviour is RECORDED from documentation until Task 10 measures it.

## Post-Plan Gate

Dual adversarial review of this plan to convergence or the round cap, both halves in round 1. Ask each
reviewer to REFUTE, not confirm:

1. that every FAILS IF clause of the spec's §5.4, §5.5 and §6.2 (fourth symptom) has a behaviour row here;
2. that `decide`'s push exception (Task 3 rows 17–18, Task 4 row 9) cannot admit two heavy runs;
3. that the reservation's end rule (Task 4) cannot strand a reservation, or drop one early, for a `land`
   whose branch is null;
4. that Task 11's ordering (cancel shipped before the group) leaves no window where a stale run blocks its
   own replacement for longer than the push;
5. that P2 (deny on CANNOT RUN) cannot lock the coordinator out when the override is typed;
6. that the probe (Task 10) can actually fail: name an outcome of each clause that GitHub could produce.
