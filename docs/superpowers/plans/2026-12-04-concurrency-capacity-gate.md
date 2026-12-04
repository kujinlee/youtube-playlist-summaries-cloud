# CI capacity gate, then GitHub's group behind it — implementation plan (backlog #811, slices S1 and S1b)

> **Anchor:** `dev-speed` — **ADR:** none
> **Goal:** A change gets its verdict as fast as the evidence allows, with mutation coverage identical.

**Status:** 🟠 current — DRAFT plan, written 2026-12-04; round 1 of its review folded the same day (Codex
X1–X7, Claude H1–H5, M1–M7, L1–L6); round 2 (Codex F1–F7) folded the same day. Nothing is built. Phase 2: dual adversarial review to convergence or the
round cap (`docs/review-method.md` §0 Q4c) before any task is dispatched.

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
- **`gh pr merge` is never refused.** `batch-ci.py land` asks ONCE at its start, for its one possible refresh
  push (§5.1, C3-M3), so a refused `land` merges nothing; its merges themselves are never gated.
- **A reservation ends** when ITS OWN run is identified in the query (Task 4's identification rule), when it
  is released by id, or after ten minutes (600 seconds). A run that merely appears on a null or equal branch
  never ends someone else's reservation (round-1 X1), and neither does a run the reservation already `seen`,
  whatever its sha (round-2 F3).
- **`gh` unreachable says NOT RUN**, never silence. Exit codes: 0 ok, 1 refused or failed, 2 CANNOT RUN.
- **The gate fails CLOSED.** An incomplete answer (a list that may be truncated, empty or malformed output),
  a crash, or a lock not taken within the deadline is CANNOT RUN, and CANNOT RUN DENIES a counted command
  (P2). The override passes a CANNOT RUN as well as a REFUSE (P12), so the coordinator is never locked out.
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

Seven input classes the spec implies and does not name. Each is pinned by a behaviour row in the task that
owns the code (the row is cited).

1. **A command shape the parser has not met**: `cd <dir> && git push`, `git -C <dir> push`, two starts in one
   compound command, an environment prefix, a subshell, a push on a LATER LINE of a multi-line command, a
   heredoc whose body says `git push`, `git -c k=v push`, `timeout 60 git push`, `env X=1 gh pr create`,
   `command gh pr create`, `git push --all`. Expected: a shape that cannot be resolved COUNTS; it is never read
   as "starts nothing". (Task 3, rows 9–12, 21–26.)
2. **A run status the script does not know** (`waiting`, `requested`, `pending`, or a new word). Expected: any
   status other than `completed` is in flight. (Task 1, row 4.)
3. **A branch that is the head of two open pull requests.** Expected: no run is treated as replaced, so the
   push is refused at the limit. (Task 3, row 8.)
4. **A reservation file that is corrupt, or written by a session that died.** Expected: corrupt is CANNOT RUN,
   names the file and the `--repair` command, and is never silently overwritten; a dead holder's reservation
   ends at 600 seconds. (Task 4, rows 5–6, 16.)
5. **More rows than the query returns.** Expected: when the runs answer holds exactly the requested number of
   rows and the last one is not completed, or the open-PR answer holds exactly its limit, the gate says CANNOT
   RUN (the answer may be truncated). Empty stdout is CANNOT RUN; `[]` is a valid answer. (Task 2, rows 5,
   10–11.)
6. **A `gh` subcommand the reader does not list** (`gh pr update-branch`, a future one, `gh api -X POST …`).
   Expected: only an explicit allowlist of read-only subcommands starts nothing; any other `gh pr|run|workflow`
   subcommand, and a non-GET `gh api`, counts. (Task 3, rows 27–29.)
7. **Text that merely contains a trigger word**: `git commit -m "push fix"`, `python3 scripts/batch-ci.py plan
   --push`, `python3 foo.py --push`. Expected: positively NOT a start, distinct from "unresolvable".
   `batch-ci.py` asks for itself (§5.1), so the hook must not reserve for it as well. (Task 3, rows 19, 30.)
   Through the REAL wrapper, such a command is admitted: the script answers it explicitly, never with silence
   the wrapper would read as a crash (round-2 F1; Task 5 row 21).

---

## Decided by the planner

Each is a fork the spec leaves open. Marked where it is used.

| # | DECIDED BY THE PLANNER — owner may revisit | Why |
|---|---|---|
| P1 | The override is the prefix `ALLOW_CI_OVER_CAPACITY=1`, read from the command text by the hook and from the environment by `--ask` | §9 D2 asks for the shape of the default-branch push hook's escape; one name serves the hook and `batch-ci.py` |
| P2 | When the gate CANNOT RUN (`gh` down, a timeout, a corrupt reservation file) it DENIES a counted command, with NOT RUN and the override in the text | "cannot run is a failure, never a pass"; an outage that stops `gh` also stops the push, so the denial costs little |
| P3 | The resource table is `scripts/ci-capacity.json`; the lock and the reservations are `<git common dir>/concurrency/lock` and `<git common dir>/concurrency/ci-reservations.json` | §5.2 says "the same `flock` as layer 2", which is not built (S5); S1 creates the one lock file and S5 reuses it |
| P4 | The hook has no `if:` filter; the script returns (with the explicit IGNORE answer, Task 5) before any `git` or `gh` call when the command text holds neither the substring `push` nor the word `gh` (`\bgh\b`). The wrapper's trigger test is the same pattern | one `if:` pattern cannot name six commands; the early return keeps an unrelated `Bash` call at one Python start. The early return only skips work: passing it does not make text a start (Review Focus 7). The word `gh`, not `gh pr`, because a global option may sit between them (`gh -R o/r pr create`, round-2 F4) |
| P5 | A push typed as the outer command to a `batch/` branch is counted as a heavy start | §5.2 defines a batch push as heavy; §5.1's table lists only the script's push |
| P6 | `gh pr ready` is refused at the limit but writes no reservation | §5.1 says "gated anyway" and that it starts nothing today; a reservation for no run would block others for ten minutes |
| P7 | The layer-4 line is counted by importing `ci-capacity.py`'s functions, with its own `gh` call inside the hook's existing deadline | §6.1 says "the same `gh` query", but that query lists pull requests, not runs; importing keeps one rule |
| P8 | `batch-ci.py` asks through its injectable `run` (`python3 scripts/ci-capacity.py --ask …`) and reads the exit code only | the script's cause is its rc, never its text; a contract case binds the argv to the real parser |
| P9 | The S1b group key is `ci-heavy` for a `pull_request` event or a `batch/` ref, and today's key otherwise; `cancel-in-progress: false` | §5.5: one group for the two heavy kinds, today's keys for the schedule and the master push |
| P10 | The S1b probe runs on two throwaway pull requests whose branches carry the group change. It is NOT timed against the nightly schedule: a `schedule` run always uses master's `ci.yml`, so the probe branches cannot put it in their group, and the schedule clause is owed to Task 13 (round-1 H5) | a `pull_request` run uses the workflow file of its own merge commit, so the group can be measured before `ci.yml` changes on master |
| P11 | Lines beside an ADMIT travel as the hook's PreToolUse `additionalContext`, measured first (Task 5 Step 1). If that measurement FAILS, S1 STOPS at Task 5 Step 1 and returns to the owner: no fallback channel is built in this plan (round-2 F5). Never `systemMessage`: `scripts/check-usage-pace.py` records that it reaches the OWNER, not the model (round-1 M3, X4) | the admit lines are advice to the coordinator model, and the spec (§5.2) requires them beside an ADMIT; a fallback needs its own per-call correlation, which is a design the owner should choose, not a branch this plan carries unbuilt |
| P17 | `run-hook.sh` runs a `ci-capacity*` hook from the session's MAIN checkout, as it runs a `usage-pace-*` hook (backlog #513), and when that checkout lacks the hook it DENIES a trigger-word command with a fixed CANNOT RUN JSON instead of exiting 1 (round-2 F2) | a capacity gate governs a resource every worktree shares, so it must not change with the branch being edited; an older linked worktree without the hook would otherwise bypass the gate silently. The owner's 2026-10-27 rule (a missing hook is non-blocking) is kept for every other hook; #513 is the precedent for the exception |
| P12 | The override passes CANNOT RUN as well as REFUSE. Under the override a CANNOT RUN becomes an ADMIT that prints the NOT RUN line and writes NO reservation (the file or the lock may be the broken thing) | P2 must not lock the coordinator out (round-1 H4, X7) |
| P13 | A corrupt reservation file is never overwritten. `--repair` (under the lock) renames it to `ci-reservations.json.corrupt-<epoch>`, starts an empty file, and prints both names; every CANNOT RUN about the file names that command | a recovery path that loses nothing silently (round-1 X7) |
| P14 | The lock is taken with `LOCK_NB` and retried until a 15-second lock deadline; the whole invocation (lock wait plus `gh` and `git`) has a 40-second deadline, below the hook's 60-second timeout; a self-test case asserts both numbers against `.claude/settings.json` | a hook killed by its timeout is non-blocking, so the script must give up first and deny (round-1 M1, X note) |
| P15 | The reservation records the hook's `tool_use_id`; a PostToolUseFailure hook releases the reservations of a call that failed. Built in S1 only if Task 5 Step 1 measures the `tool_use_id` seam; otherwise a failed command's reservation lives to 600 seconds, the refusal prints `--release <id>`, and the docstring says so | a command that never ran must not block the clone for ten minutes (round-1 M2) |
| P16 | A command's starts are decided together: reservations are written only when EVERY start of the command is admitted | a refused compound command must leave no reservation behind (round-1 M2) |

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
| `.claude/hooks/run-hook.sh`, `scripts/check-run-hook.py` | S1 | the `ci-capacity*` main-checkout exception and its fail-closed missing-hook answer (P17) |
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
    kind: str            # "pr-create" "push" "pr-reopen" "pr-ready" "pr-update" "rerun" "api" "batch" "land" "dispatch" "none"
    branch: Optional[str]
    sha: Optional[str]
    counts: bool         # True: this command starts a heavy run, or it is in doubt
    replaces: frozenset  # run ids this start replaces; empty unless kind == "push"
    run_id: Optional[int] = None   # the run a "rerun" names

class Reservation(NamedTuple):
    id: str
    holder: str
    kind: str
    branch: Optional[str]  # None: identified by release or expiry only (round-1 X1)
    sha: Optional[str]     # the pushed commit, when known
    run_id: Optional[int]  # a rerun's run
    seen: frozenset        # EVERY heavy run id the query returned when it was written, completed or not; never "its own run" (round-2 F3)
    tool_use_id: Optional[str]
    at: float

class Answer(NamedTuple):
    verdict: str         # "ADMIT" "REFUSE" "CANNOT-RUN" "IGNORE"
    lines: tuple         # what is printed: the refusal, the light runs, the queue-rule lines
    reservation: Optional[str]

HEAVY_WORKFLOW = "CI"
RESERVATION_TTL_S = 600
CLOCK_SKEW_S = 60
LOCK_DEADLINE_S = 15
INVOCATION_DEADLINE_S = 40      # below the hook's 60-second timeout (P14)
PR_LIMIT = 1000
OVERRIDE = "ALLOW_CI_OVER_CAPACITY"

def load_table(path) -> dict: ...
def is_heavy(r: WorkflowRun) -> bool: ...
def in_flight(runs: list) -> list: ...
def heavy_in_flight(runs: list) -> list: ...
def gh_runs(run: Run, limit: int = 100) -> list: ...
def gh_prs(run: Run, limit: int = PR_LIMIT) -> list: ...
def classify(command: str, cwd: str, prs: list, runs: list, run: Run) -> list: ...   # one Start per start found
def decide(start: Start, runs: list, reservations: list, limit: int) -> str: ...     # "ADMIT" or "REFUSE"
def is_own_run(r: Reservation, run: WorkflowRun) -> bool: ...                         # Task 4's identification rule
def with_reservation(common_dir: str, now: float, fn: Callable) -> object: ...       # holds the flock around fn
def answer(command: str, cwd: str, run: Run, now: float, override: bool) -> Answer: ...
def main(argv=None, run: Run = None, stdin_text: Optional[str] = None, now: Optional[float] = None, out=print) -> int: ...
def overlap_verdict(a: dict, b: dict, samples: list) -> str: ...   # S1b, Task 10 Step 0: "HELD" "OVERLAPPED" "STARVED" "CANCELLED" "INCONCLUSIVE"
```

The two `gh` queries, with the field names `gh` version 2.88.1 lists for `--json` (MEASURED 2026-12-04 from
the tool's own field list; neither names `mergeable`):

- runs: `gh run list --limit 100 --json databaseId,workflowName,event,headBranch,headSha,status,conclusion,createdAt`
- pull requests: `gh pr list --state open --limit 1000 --json number,headRefName,headRefOid,baseRefName`
  (`gh` pages internally up to `--limit`; exactly 1000 rows is CANNOT RUN, round-1 X5/L2)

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
subprocess runner that kills its process group at the invocation deadline (`INVOCATION_DEADLINE_S`, P14), the
pattern of `Budget` in `scripts/check-stalled-work.py`).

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
| 10 | The open-PR answer may be truncated | `gh_prs` given exactly `PR_LIMIT` rows, none of them the target branch; the same at `PR_LIMIT - 1` rows | `CannotRun` naming the limit; then a list (round-1 X5: a target beyond the returned page never reads as "no pull request") |
| 11 | Empty or whitespace stdout from either query | fake rc 0, stdout `""`, then `"\n"` | `CannotRun` each time; stdout `[]` is a valid empty list |

- [ ] **Step 1: Write rows 1–11 as failing cases.** `main` is driven with `run=` and `out=` injected.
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
| the open-PR truncation test is removed | row 10 |
| empty stdout is parsed as `[]` | row 11 |

- [ ] The standard per-task footer.

## Task 3: Which commands start a run, and whether a push does

**Files:** Modify `scripts/ci-capacity.py`, `scripts/mutations/ci-capacity.json`.

**Consumes:** Tasks 1–2. **Produces:** `Start`, `classify`, and `decide` for a push with a non-empty
`replaces`.

**How a command is read** (round-1 H1, H2, H3, L6).
1. Heredoc bodies are removed first: from a `<<[-]['"]?WORD` operator to the line that is exactly `WORD`
   (with `<<-`, after leading tabs). A heredoc whose terminator never appears is doubt: the whole text counts
   with `branch=None` if it holds a trigger word.
2. The rest is split on `&&`, `||`, `;`, `|`, `&` and NEWLINE outside quotes (a backslash-newline joins lines).
3. In each segment, leading `NAME=value` words and the wrapper words `env` (with its `NAME=value` words),
   `command`, `nohup`, `time`, `nice [-n N]`, `timeout [flags] DURATION` are skipped. A leading `cd <dir>`
   segment and `git -C <dir>` change the directory the rest is resolved in; `git -c k=v` and
   `--git-dir=…`/`--work-tree=…` are git global options, skipped (a `--git-dir` the reader cannot resolve is
   doubt).
4. What is left is a START only when its argv is `git [global options] push …`, `gh pr <sub>`, `gh run <sub>`,
   `gh workflow <sub>`, or `gh api …`. `gh pr|run|workflow` subcommands are read through an explicit
   NON-STARTING allowlist — `gh pr`: `view list checks diff status merge comment close edit review checkout
   develop lock unlock`; `gh run`: `view list watch download cancel delete`; `gh workflow`: `view list enable
   disable` — and the starting ones below; ANY other subcommand counts with `branch=None`. `gh api` counts
   (`kind="api"`, `branch=None`) when its method is not GET (`-X`/`--method` other than GET, or `-f`/`-F`/
   `--field`/`--raw-field`/`--input` without `-X GET`), except a path ending in `/merge` (a merge is never a
   start); a GET is a read.
   **`gh` options before the subcommand** (round-2 F4). Between `gh` and its command word, and between
   `pr|run|workflow` and its subcommand, the reader skips `-R X`, `--repo X` and `--repo=X`. Any OTHER word
   beginning with `-` in either position, or a `gh` whose command word cannot be found, is doubt: `counts=True`,
   `branch=None`. (`gh --version` and `gh --help` alone hold no command word and are doubt too: they cost one
   refusal at the limit, never a missed start.)
5. Every other segment is positively NOT a start, whatever words it contains: `git commit -m "push fix"`,
   `python3 foo.py --push` (a push inside a script is §5.4's stated bound), and any invocation of
   `batch-ci.py`, which asks `ci-capacity.py` itself (§5.1) — the hook writes no reservation for it.
6. Doubt counts (`counts=True`, `branch=None`): a `git push` whose refspec or directory cannot be resolved
   (a `$VAR`, a glob, `--all`, `--mirror`, an unresolvable `--git-dir`); and any `$(…)`, backtick or `( … )`
   subshell whose text contains the argv pair `git push` or `gh pr|run|workflow|api`, at any depth. Inside a
   segment, an argv that holds the consecutive words `git` and `push` after some other leading word
   (`xargs git push`, `sudo git push`) is doubt too.
7. Several refspecs in one push yield one `Start` each.

**How a push is classified** (§5.1). For `git push [flags] [<remote> [<refspec>…]]`:
1. Target branch and pushed commit come from the refspec (`src:dst`, a bare name, `HEAD`), or, with no
   refspec, from the current branch and its upstream. A delete (`:dst`, `--delete`) and a tag start nothing.
2. Target is the default branch: `counts=False` (2 jobs, never refused). Target under `batch/`: counts (P5).
3. No open pull request has that branch as its head: `counts=False`. A pull request whose base is not listed
   by `ci.yml`'s `pull_request: branches:` filter (read by the same line scan as Task 1 rows 9–12; a scan that
   finds no filter, or cannot parse it, counts every base) starts no `CI` run: `counts=False` (round-1 L1).
4. Exactly one does: `git fetch origin <base>`, then `git merge-tree --write-tree origin/<base> <sha>`.
   Exit 0 counts; exit 1 does not; a failed fetch or any other exit counts.
5. `replaces` is the ids of the `CI` runs in flight with event `pull_request` whose branch is that head.
   When two open pull requests share the head, `replaces` is empty and the push counts.

`decide` for a push at the limit: `ADMIT` only when every heavy run in flight is in `replaces` and there is NO
live reservation, on any branch (round-1 X2). A reservation for the same branch is a start not yet resolved;
the second push waits until the first one's run is identified (then it is in `replaces`) or the reservation
is released or expires. Below the limit `decide` counts heavy runs plus live reservations, as before.

`gh pr update-branch <n>` is a server-side merge of the base into the head, a `synchronize`: kind `pr-update`,
`branch` = that pull request's head, `counts=True`, `replaces` empty (doubt: the spec's exception is for a
push, and this plan does not widen it).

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
| 21 | A push on a later line | `git add x⏎git push origin feat` (a real newline) | the push `Start` of row 5 |
| 22 | A heredoc body is not a command | `cat > f <<'EOF'⏎git push origin feat⏎EOF`; then the same followed by a line `git push origin feat` | no `Start`; then exactly one |
| 23 | `&` separates | `sleep 1 & git push origin feat` | the push `Start` |
| 24 | Wrapper words and git global options | `timeout 60 git push origin feat`, `env X=1 gh pr create --fill`, `command gh pr create`, `git -c k=v push origin feat` | the same `Start` as the bare command, each |
| 25 | `--all`, `--mirror`, and an unresolvable `--git-dir` | `git push --all`; `git push --mirror`; `git --git-dir=$D push` | `counts=True`, `branch=None` each |
| 26 | Several refspecs | `git push origin feat other` (both with open pull requests) | two `Start`s |
| 27 | `gh pr update-branch` counts | `gh pr update-branch 7` | kind `pr-update`, `counts=True`, branch = PR 7's head |
| 28 | An unknown `gh` subcommand counts | `gh pr frobnicate 7`, `gh run frobnicate 9` | `counts=True`, `branch=None` each |
| 29 | `gh api` by method | `gh api repos/o/r/actions/runs/9/rerun -X POST`; `gh api repos/o/r/pulls`; `gh api -X PUT repos/o/r/pulls/7/merge` | `counts=True` `kind="api"`; no `Start`; no `Start` |
| 30 | Text that only contains a trigger word | `git commit -m "push fix"`; `python3 scripts/batch-ci.py plan --push`; `python3 scripts/batch-ci.py land feat`; `python3 foo.py --push` | no `Start` each |
| 31 | A pull request whose base `ci.yml` does not list | the only open pull request for `feat` has base `other` | `counts=False`; a fixture `ci.yml` with no `branches:` filter makes the same push count |
| 32 | `gh` options before the subcommand (round-2 F4) | `gh -R o/r pr create --fill`; `gh --repo=o/r pr create`; `gh pr -R o/r create`; `gh --frob pr create`; `gh -R o/r pr list` | kind `pr-create` `counts=True` for the first three; `counts=True` `branch=None` for the fourth; no `Start` for the fifth |

- [ ] **Step 1: Codex review of this behaviours table** before any case is written (more than 8 behaviours,
      several error paths: `docs/process-checklists.md` → *Per-Task Checklist*). Fold what it finds into the table.
- [ ] **Step 2: Write rows 1–32 as failing cases.** Row 16 builds its two worlds in ONE case; row 22 builds
      its two worlds in ONE case; row 29's three commands are one case.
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
| newline is not a separator | row 21 |
| heredoc bodies are not removed | row 22 (first world) |
| the wrapper word `timeout` is not skipped | row 24 |
| `--all` resolves to the current branch | row 25 |
| `update-branch` is added to the non-starting allowlist | row 27 |
| an unknown `gh` subcommand starts nothing | row 28 |
| a non-GET `gh api` starts nothing | row 29 |
| a segment whose text contains `push` is read as an unresolvable push | row 30 |
| the base filter is ignored (every base counts) | row 31 |
| the `-R`/`--repo` skip is removed (the word after `gh` must be the command) | row 32 (first command) |
| an unknown option before the subcommand is skipped as if it were `-R` | row 32 (fourth command) |
| the early return tests `gh pr` instead of the word `gh` | Task 5 row 22 |
| a same-branch live reservation admits a push at the limit (the round-0 rule) | Task 4 row 9 |

- [ ] The standard per-task footer.

## Task 4: The reservation, under one lock

**Files:** Modify `scripts/ci-capacity.py`, `scripts/mutations/ci-capacity.json`.

**Consumes:** Tasks 1–3. **Produces:** `with_reservation`, `is_own_run`, `--ask <kind> [--branch B] [--sha S]
[--holder H]`, `--release <id>`, `--bind <id> --branch B --sha S`, `--repair`, and the `Reservation` record of
*Interfaces*.

**Rules.**
- The directory is `<git rev-parse --git-common-dir>/concurrency/` (P3), made on first use. Every read and
  write of `ci-reservations.json` happens while `fcntl.flock(LOCK_EX | LOCK_NB)` is held on `lock` in that
  directory, retried until `LOCK_DEADLINE_S`; a lock not taken by then is CANNOT RUN naming the lock file
  (P14). GitHub is read ONLY under the lock for the decision: the runs list `classify` used before the lock is
  never the one `decide` sees (round-1 X6).
- Under the lock the script reads GitHub, drops each reservation that has ENDED, decides every start of the
  command (P16), and writes only if all are admitted.
- **A reservation has ended** when `now - at >= 600`; or it was released by id; or `is_own_run` is true for a
  heavy run in the query. `is_own_run(r, run)`:
  - `r.run_id` set (a rerun): that run is in flight;
  - else `r.sha` set: `run.headSha == r.sha`, `run.branch == r.branch`, `run.id not in r.seen`, and
    `run.created >= r.at - CLOCK_SKEW_S` (round-2 F3: an older run of the same branch and sha, in flight or
    completed when the reservation was written, is never its own run);
  - else `r.branch` set: `run.branch == r.branch`, `run.id not in r.seen`, and
    `run.created >= r.at - CLOCK_SKEW_S` (round-1 L3);
  - **Reruns.** `seen` holds every heavy run id the query returned, completed ones included, so a re-run of
    an older run (which keeps its id, RECORDED from GitHub's documentation, not measured) never ends a
    branch or sha reservation. A re-run of a run older than the query's 100 rows is caught only by the
    `created` clause, which holds only if a re-run keeps its `createdAt` (RECORDED, not measured) — a stated
    bound. A push of a sha whose run already exists starts no new run, so its reservation ends by release or
    600 seconds, never early.
  - else (`r.branch` is None — `land`, and every doubt start): NEVER. It ends only by release, `--bind`, or
    expiry. A run on some other branch, or on no branch, never ends it (round-1 X1).
- `--bind <id> --branch B --sha S` sets a null-branch reservation's branch and sha under the lock; `land`
  calls it after its refresh push, so that reservation then ends when its own run appears.
- `--ask` exits 0 and prints the reservation id on ADMIT, 1 on REFUSE, 2 on CANNOT RUN.
- **The override** (`ALLOW_CI_OVER_CAPACITY=1` in the environment): a REFUSE becomes an ADMIT that still
  records its reservation and prints that the override was used. A CANNOT RUN becomes an ADMIT (rc 0) that
  prints the NOT RUN line and writes NO reservation (P12).
- **A corrupt file** is CANNOT RUN naming the file and `python3 scripts/ci-capacity.py --repair`; nothing
  overwrites it except `--repair` (P13).

**Enumerated Behaviors** (real processes run against a fixture clone with a FAKE `gh` executable first on
`PATH`: it prints the JSON its fixture file holds, after a 0.2-second sleep that widens the race window. The
self-test's `PATH` is the fixture's bin directory plus `git`'s directory only, round-1 M7)

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | An admit records a reservation | `--ask pr-create --branch a`, nothing in flight | rc 0; the file holds one record for `a`, `seen` empty |
| 2 | A live reservation counts | then `--ask pr-create --branch b`, GitHub still showing nothing | rc 1 |
| 3 | Two raced calls do not both pass | two real processes started together against one fixture clone, from two linked worktrees | exactly one rc 0 and one rc 1, in 20 of 20 repeats |
| 4 | A reservation ends when ITS run appears | the fake then shows a heavy run on `a` created after `at` | the record is dropped; the count is 1 run, not 2 |
| 5 | A reservation ends at 600 seconds | `now = at + 599`, then `at + 600`, no run | counted, then dropped |
| 6 | A corrupt file | the file holds `not json` | rc 2; the text names the file, `--repair` and NOT RUN; the file's bytes are unchanged |
| 7 | `--release` removes exactly its record | two records; release one id | the other remains; an unknown id is rc 1 |
| 8 | The override admits and still reserves | at the limit, `ALLOW_CI_OVER_CAPACITY=1` in the environment | rc 0; a record written; the output names the override |
| 9 | A second push to the same branch waits for the first | a live push reservation for `feat` (sha `s1`, its run not yet visible), then a push to `feat` (sha `s2`) at the limit, the only heavy run being `feat`'s old run; then the fake shows `s1`'s run | `REFUSE`, naming the reservation; then `ADMIT` (`s1`'s run is in `replaces`, the reservation has ended) (round-1 X2) |
| 10 | CANNOT RUN writes nothing | `gh` fails under the lock | rc 2; the file is unchanged |
| 11 | A run older than the reservation does not end it | a heavy run on `a` with `created < at - 60`, then one already in `seen` | the reservation stays, both times |
| 12 | A `land` reservation is not ended by an unrelated run (round-1 X1, the BLOCKER's interleaving) | `--ask land` admits (branch null); the fake shows a web-started heavy run on `zzz` created after `at`, then shows it `completed`; then `--ask pr-create --branch b` | the `land` record survives every step; the last ask is rc 1 naming `batch-ci-land` |
| 13 | `--bind` makes a `land` reservation end on its own run | then `--bind <id> --branch m --sha s`; the fake shows a heavy run on `m` with sha `s` | the record is dropped |
| 14 | The decision reads GitHub under the lock | a counting fake `gh`: its first call shows no run, every later call shows one heavy run; the hook path classifies, then decides | `REFUSE` (round-1 X6, M5) |
| 15 | The override passes CANNOT RUN | `gh` fails; then the file is corrupt; each with the override | rc 0 each; the NOT RUN line printed; no record written; the corrupt file's bytes unchanged (round-1 H4, X7) |
| 16 | `--repair` | a corrupt file | rc 0; the old bytes are in `ci-reservations.json.corrupt-<epoch>`; the new file is `[]`; then `--ask` works |
| 17 | A lock held past the deadline | a live process holds `lock` and never releases it | `--ask` returns rc 2 naming the lock within `LOCK_DEADLINE_S + 2` seconds; the holder is then killed by the case |
| 18 | The self-test never reaches the real `gh` | `shutil.which("gh", path=<the case PATH>)` | the fixture's fake, never another |
| 19 | A rerun's reservation ends when its run is in flight again | `--ask rerun` for completed run 9; the fake then shows run 9 `in_progress` | the record is dropped |
| 20 | An older run of the SAME branch and sha does not end a sha reservation (round-2 F3, the interleaving) | heavy run 5 on `feat`, sha `s`, created 30 seconds before `at` (inside `CLOCK_SKEW_S`, so only `seen` can protect the record), in flight; `--ask push --branch feat --sha s` under the override; the fake shows run 5 still in flight, then `completed`; then `--ask pr-create --branch b`; then the fake shows run 6 on `feat`, sha `s`, created after `at` | the record survives while run 5 runs and after it completes; the `b` ask is rc 1 naming the reservation; run 6 drops the record |
| 21 | A re-run of a COMPLETED older run does not end it | the query at the ask holds run 4 on `feat`, sha `s`, `completed`, created 30 seconds before `at` (inside `CLOCK_SKEW_S`, so only `seen` can protect the record); the fake then shows run 4 `in_progress` (same id, same `createdAt`) | the record survives (run 4 is in `seen`) |

- [ ] **Step 1: Write rows 1–21 as failing cases.** Rows 3 and 17 use real processes and a real lock; they are
      the only cases allowed to be slow, and each states its repeat count or deadline in its name.
- [ ] **Step 2: Run the self-test.** Expected: rc 1 on the new cases only.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the self-test.** Expected: rc 0.
- [ ] **Step 5: Manifest.**

| Edit | Case |
|---|---|
| the `flock` call is removed | row 3 |
| the decision uses the runs list read before the lock | row 14 |
| live reservations are not added to the count | row 2 |
| `>= 600` becomes `> 600` | row 5 |
| `is_own_run` drops the `created >= at - CLOCK_SKEW_S` clause | row 11 |
| `is_own_run` drops the `seen` test | row 11 |
| `is_own_run` treats a null branch as matching any run (the round-0 rule) | row 12 |
| `--bind` does not set the branch | row 13 |
| a corrupt file is read as an empty list | row 6 |
| the override skips writing the reservation on a REFUSE | row 8 |
| the override applies only to REFUSE | row 15 |
| `--repair` overwrites without keeping the old bytes | row 16 |
| `LOCK_NB` is dropped (an unbounded wait) | row 17 |
| a rerun's reservation is matched by branch, not run id | row 19 |
| the sha clause of `is_own_run` drops the `seen` test (branch and sha only, the round-1 rule) | row 20 |
| `seen` records only the runs in flight, not the completed ones | row 21 |

- [ ] The standard per-task footer.

## Task 5: The hook, the refusal and the override

**Files:** Create `.claude/hooks/ci-capacity.sh`, and — only if Step 1 measures the `tool_use_id` seam —
`.claude/hooks/ci-capacity-fail.sh`. Modify `scripts/ci-capacity.py`, `.claude/settings.json`,
`scripts/mutations/ci-capacity.json`, and (P17) `.claude/hooks/run-hook.sh`, `scripts/check-run-hook.py`.

**Consumes:** Tasks 1–4. **Produces:** `answer`, `--hook`, and (P15) `--fail-hook`.

**Contract.** `--hook` reads the PreToolUse JSON on stdin (`tool_input.command`, `cwd`, `tool_use_id`). It
always exits 0. A denial is `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision":
"deny", "permissionDecisionReason": "<text>"}}` on stdout. An admit with lines prints them on the channel
Step 1 verified (P11) with NO `permissionDecision`. **Every successful invocation prints exactly ONE JSON
object on ONE stdout line, and nothing else** (round-2 F1): an admit with no lines, an IGNORE, a command with
no start, the P4 early return and a non-`Bash` tool all print the literal `{}`. Silence is never a success
answer: it is how a crash looks.

**It fails CLOSED** (round-1 M1). Everything after the stdin parse runs inside one broad `except`: an
uncaught exception, a lock not taken by `LOCK_DEADLINE_S`, or the `INVOCATION_DEADLINE_S` passing produces
the CANNOT RUN deny when the text holds a trigger word (P4), and `{}` otherwise. The wrapper
(`.claude/hooks/ci-capacity.sh`, the shape of `.claude/hooks/agent-long-call.sh` otherwise) keeps the raw
stdin and the script's stdout. **Success** is: the script exited 0 AND its stdout is exactly one line that
begins `{` and ends `}`. On success the wrapper prints that line unchanged, except `{}`, for which it prints
nothing, and exits 0. **Anything else** (a non-zero exit, empty stdout, two lines, a truncated object) is
CANNOT RUN: when the raw stdin matches the trigger words the wrapper prints a fixed CANNOT RUN deny itself (so
a script that cannot even start still denies); a non-matching input exits 1 (non-blocking) with a NOT RUN line
on stderr.

**The launcher** (P17, round-2 F2). `run-hook.sh` would run the hook of the cwd's checkout and exit 1
(non-blocking) where that checkout lacks it, so an older linked worktree would bypass the gate. A
`ci-capacity*` name therefore takes `run-hook.sh`'s backlog #513 path: the hook runs from the session's MAIN
checkout, as git names it, never the worktree's copy. Where the main checkout cannot be named, or lacks the
hook, `run-hook.sh` reads stdin and, when it matches the trigger pattern, prints the same fixed CANNOT RUN
deny JSON at exit 0; a non-matching input keeps the existing NOT RUN exit 1. The trigger pattern in
`run-hook.sh` is a second copy of the wrapper's: a `check-run-hook.py` case compares the two texts and fails
when either changes alone. The wrapper finds `ci-capacity.py` beside itself (`$(dirname)/../../scripts`), so
the script also comes from the main checkout. The remaining bound, stated in the
docstring: the harness killing the hook at its 60-second timeout is non-blocking; P14's 40-second deadline
exists so that never happens, and row 17 asserts the numbers.

**The refusal text** (D2), one paragraph, every name passed through `shape`:
`CI capacity: REFUSED — 1 of 1 heavy runs in flight: PR #<n> (<branch>), run <id>, <age> old. This command
would start another. Merge or wait for that run, or prefix ALLOW_CI_OVER_CAPACITY=1 to start it anyway.`
For a reservation it names the holder, its age and `python3 scripts/ci-capacity.py --release <id>` in place of
the run (round-1 M2). For CANNOT RUN (P2, P12):
`CI capacity: NOT RUN — <reason>. Treat the count as unknown. Refused; prefix ALLOW_CI_OVER_CAPACITY=1 to
proceed.` — and, for a corrupt file, the `--repair` command.

**A command that never ran** (P15, round-1 M2). The reservation records the hook input's `tool_use_id`.
`--fail-hook` reads the PostToolUseFailure JSON and releases every reservation with that `tool_use_id` whose
command held exactly ONE start (a failed compound command may have started its first part; its
reservations stay to 600 seconds). A call denied by another hook or by the permission prompt fires no Post
event: that reservation lives to 600 seconds, and the refusal it causes names `--release <id>` — the bound,
stated in the docstring. If Step 1 does not measure the seam, `--fail-hook` is not built and the docstring
says a failed command's reservation lives to 600 seconds.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | One refusal per refused row of §5.1 | at the limit: `gh pr create`, `gh pr create --draft`, `gh pr reopen 7`, `gh pr ready 7`, `gh run rerun <heavy id>`, a clean push to another pull request's branch, `gh pr update-branch 7` | a deny for each, seven cases |
| 2 | The refusal names the pull request and the override | row 1's first command | the reason contains the in-flight pull request's number and `ALLOW_CI_OVER_CAPACITY=1` |
| 3 | The override admits | the same command with the prefix | no deny; a reservation exists |
| 4 | The own-run push is not refused | the only heavy run is the pushed pull request's own, no live reservation | no deny |
| 5 | A merge-commit push to a pull request GitHub calls CONFLICTING, then UNKNOWN | the fake rows carry that field; another pull request's run is in flight; the pushed commit is clean | a deny both times |
| 6 | A conflicting push is not refused | at the limit | no deny, no reservation |
| 7 | Never refused | at the limit: `gh pr merge 7 --squash`, `gh workflow run strace-measure.yml`, a push to a branch with no pull request, `python3 scripts/batch-ci.py plan --push` | no deny; the reservation file unchanged |
| 8 | `gh` unreachable | fake rc 1 on the runs query, command `gh pr create` | a deny whose reason contains `NOT RUN` |
| 9 | `gh` unreachable and the command starts nothing | `git status` | stdout is exactly `{}`; `run` not called |
| 10 | `gh pr ready` reserves nothing | below the limit | no deny; the reservation file has no new record (P6) |
| 11 | Two starts, one refused | `git push origin feat && gh pr create`, where only the second is over the limit | a deny (the whole command is refused); the reservation file is byte-identical to before (P16) |
| 12 | Malformed hook JSON, or a tool that is not `Bash` | stdin `not json`; stdin `{"tool_input": {"command": "gh pr create"` (truncated); `tool_name: "Edit"` | wrapper exit 1 with a NOT RUN stderr line and no deny; a CANNOT RUN deny (the raw text holds a trigger word); script stdout `{}`, wrapper exit 0 and no output |
| 13 | The wrapper reaches the script | run `.claude/hooks/ci-capacity.sh` with row 1's JSON against a fixture | the same deny JSON |
| 14 | The hook is registered | read `.claude/settings.json` | one PreToolUse `Bash` entry runs `run-hook.sh ci-capacity.sh`, with no `if:` and `"timeout": 60` |
| 15 | A crash inside the script denies | an injected `RuntimeError` in `classify`, command `gh pr create` | a CANNOT RUN deny (round-1 M1) |
| 16 | A script that cannot start denies | the wrapper pointed at a script path that does not exist, command `gh pr create` | the wrapper's fixed CANNOT RUN deny |
| 17 | The deadlines fit the timeout | `LOCK_DEADLINE_S`, `INVOCATION_DEADLINE_S`, and the settings entry's `timeout` | `LOCK_DEADLINE_S < INVOCATION_DEADLINE_S < timeout`; the case fails if any number changes alone |
| 18 | The override passes CANNOT RUN at the hook | fake rc 1 on the runs query, `ALLOW_CI_OVER_CAPACITY=1 gh pr create` | no deny; the NOT RUN line on the admit channel; no reservation written (P12) |
| 19 | A failed single-start command releases its reservation (only if P15 is built) | `--hook` admits `gh pr create` with `tool_use_id` `t1` and another start with `t2`; `--fail-hook` with `t1` | `t1`'s record is gone; `t2`'s stays |
| 20 | A failed compound command keeps its reservations (only if P15 is built) | row 11's command, both admitted, then `--fail-hook` | both records stay |
| 21 | A trigger word that starts nothing passes the REAL wrapper (round-2 F1) | at the limit, `.claude/hooks/ci-capacity.sh` run as a process with the hook JSON of `python3 scripts/batch-ci.py plan --push`, then of `git commit -m "push fix"` | the script's stdout is `{}` each time; the wrapper exits 0 with empty stdout (no deny); the reservation file is byte-identical to before |
| 22 | A `gh` global option reaches the gate (round-2 F4) | at the limit, `--hook` with `gh -R owner/repo pr create --fill` | a deny naming the in-flight pull request |
| 23 | The wrapper rejects a half answer | the wrapper pointed at a stub script that prints `{"hookSpecificOutput": ` (no close) and exits 0, then one that prints two lines `{}` `{}`, each with command `gh pr create` | the wrapper's fixed CANNOT RUN deny, both times |
| 24 | An older linked worktree runs the MAIN checkout's gate (P17, round-2 F2; in `check-run-hook.py`) | a real main checkout holding a probe `ci-capacity-probe.sh` that prints a marker; a linked worktree whose checkout lacks it; `run-hook.sh ci-capacity-probe.sh` from the worktree | the main copy's marker; exit 0 — never the NOT RUN exit 1 |
| 25 | A main checkout lacking the gate denies a trigger word (P17; in `check-run-hook.py`) | `run-hook.sh ci-capacity-missing.sh` where no checkout holds it, stdin the hook JSON of `gh pr create`; then of `ls` | the fixed CANNOT RUN deny JSON at exit 0; then exit 1 with the NOT RUN stderr line. A third world compares `run-hook.sh`'s trigger pattern with the wrapper's: equal |

- [ ] **Step 1: [COORDINATOR] Measure the two hook seams** (P11, P15). A subagent cannot do this: hooks are
      read at session start. In a scratch directory, write a settings file registering (a) a PreToolUse
      `Bash` hook that prints `additionalContext` holding a sentinel word and logs its stdin, (b) a
      PostToolUse and a PostToolUseFailure `Bash` hook that log their stdin. Run
      `claude -p --settings <scratch.json> "Run: echo hi; then run: false; then report any sentinel word you were shown"`
      and record the Claude Code version (`claude --version`).
      **FAILS IF** (P11) the sentinel is not in the answer. Then S1 STOPS here (round-2 F5): write the
      observation and the version into backlog #811, and notify the owner in one line with the question
      "PreToolUse additionalContext does not reach the model on Claude Code <version>; ship S1 with the
      queue-rule line delivered on a PostToolUse channel (a new design with its own per-call correlation), or
      ship it without the line, or wait?" No task after this step is dispatched until the owner answers.
      **FAILS IF** (P15) the logged PreToolUse and PostToolUseFailure inputs of the `false` call do not carry
      one equal, non-empty `tool_use_id`, or PostToolUseFailure does not fire for it — then `--fail-hook` and
      rows 19–20 are not built. Record both results, the version, and the scratch files' text in the script's
      docstring.
- [ ] **Step 2: Write rows 1–25 (without P15, every row but 19–20) as failing cases.** Rows 24–25 go in
      `check-run-hook.py`'s self-test, over its real `git worktree add` worlds.
- [ ] **Step 3: Run the self-test.** Expected: rc 1 on the new cases only.
- [ ] **Step 4: Implement `answer`, `--hook`, the wrapper, the `run-hook.sh` exception (P17) and the settings
      entry** (and, with P15, `--fail-hook`, its wrapper, and a PostToolUseFailure `Bash` entry with no `if:`).
      `run-hook.sh` changes take effect only from the main checkout, after the merge (its own L2). The
      PreToolUse settings entry:

```json
{
  "type": "command",
  "command": "bash \"${CLAUDE_PROJECT_DIR:-.}\"/.claude/hooks/run-hook.sh ci-capacity.sh",
  "timeout": 60
}
```

- [ ] **Step 5: Run the self-test**, then `python3 scripts/check-run-hook.py --self-test` and
      `bash .claude/hooks/block-default-branch-push.sh --self-test`. Expected: rc 0 each (the push hook is
      unchanged). Hooks on one event may run in parallel (RECORDED, Claude Code documentation; not measured):
      no ordering between this hook and the push hook is assumed anywhere.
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
| reservations are written per start, before every start is decided | row 11 |
| `pr-ready` writes a reservation | row 10 |
| the broad `except` returns no output | row 15 |
| the wrapper exits 1 on a non-zero script exit whatever the input | row 16 |
| the override passes only REFUSE at the hook | row 18 |
| `--fail-hook` releases every reservation, not those with its `tool_use_id` (only with P15) | row 19 |
| IGNORE prints nothing instead of `{}` | row 21 |
| the wrapper treats `{}` as a deny-worthy answer (or passes it only when non-empty) | row 21 |
| the wrapper's success test accepts any non-empty stdout | row 23 |
| (`run-hook.sh`) the `ci-capacity*` case arm is removed (the cwd's checkout is used) | row 24 |
| (`run-hook.sh`) a missing `ci-capacity*` hook exits 1 whatever the input | row 25 |

      ⚠ `check-plan-code.py --mutate` mutates `scripts/<stem>.py` only, never a shell file (the docstring of
      `scripts/check-run-hook.py` says so). The rows above that edit a SHELL file — the three wrapper rows
      (16, 21's second, 23) and the two `run-hook.sh` rows — are applied as in-self-test mutants, the way
      `check-run-hook.py` already kills `run-hook.sh`'s: `ci-capacity.py --self-test` copies the wrapper,
      applies each edit, runs the named case against the copy and fails if it stays green; the two
      `run-hook.sh` mutants join `check-run-hook.py`'s own set.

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

**Where.** The gate's path is built from the script's own root (`root / "scripts" / "ci-capacity.py"`), never
a cwd-relative `scripts/ci-capacity.py` (round-1 M6). In `plan`, after the `if not push:` DRY RUN return and
BEFORE the `_git(run, root, "push", …)` of the batch branch: `run(["python3", <gate>, "--ask", "batch",
"--branch", branch, "--sha", <the batch commit>, "--holder", "batch-ci"])`. In `land`, before its first merge
and only when `do_land` is true: `--ask land --holder batch-ci-land:<branch>` (branch null, Task 4). `_refresh`
does NOT ask: the admission at the start of `land` covers its one push. After `_refresh`'s push succeeds,
`land` runs `--bind <id> --branch <member head> --sha <pushed sha>`, so the reservation ends when that run
appears (round-1 X1). When `land` returns without having called `_refresh`'s push, it runs `--release <id>`
with the id the ask printed. Because the hook reads any `batch-ci.py` invocation as no start (Task 3 row 30),
the script is gated exactly once. rc 1 is `STOP — CI capacity: …` and returns 1 with nothing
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
| 6 | An admitted `land` is not asked again at its refresh, and binds | two members; the second is DIRTY after the first lands | one ask in total; the refresh push argv runs; then one `--bind <id>` argv naming that member's head and the pushed sha; no release |
| 7 | `land` releases when it exits without a refresh | row 4; then a `land` that stops on an existing STOP path after the ask | one `--release <id>` argv with the id the ask printed, in both |
| 8 | The gate cannot run | the fake answers rc 2 | rc 2; `CANNOT RUN`; nothing pushed or merged |
| 9 | A `land` that only reports (`do_land` false) does not ask | the report form | no ask argv |
| 10 | The argv is the gate's real grammar | each argv this script builds, parsed by `ci-capacity.py`'s `parse_args` (loaded by path) | each parses; a misspelled flag would not |
| 11 | The ask is skipped by nothing else | a pushing run with every optional flag the script has | row 1's order still holds |
| 12 | The composed path: the REAL gate decides (spec §5.4, "seeded by running the script") | `main([... "plan", "--push"], run=router)`, where `router` sends any argv naming `ci-capacity.py` to the real `ci_capacity.main(argv[2:], run=fake_gh)` (loaded by path) and records every other argv; `fake_gh` shows one heavy run in flight; then none | rc 1, `STOP`, no push argv; then rc 0 with the push argv after the ask (round-1 M6) |
| 13 | The gate path does not depend on the cwd | row 1 run with the process cwd set to a temporary directory | the ask argv names `<root>/scripts/ci-capacity.py` |

- [ ] **Step 1: Write rows 1–13 as failing cases** in `batch-ci.py`'s self-test.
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
| the `--bind` after the refresh push is removed | row 6 |
| the ask argv uses `--status` in place of `--ask batch` (rc 0 whatever the count) | row 12 |
| the gate path is the cwd-relative `scripts/ci-capacity.py` | row 13 |

- [ ] The standard per-task footer, with `--only scripts/batch-ci.py` as a second mutation run.

## Task 8: Layer 4's line — more heavy runs than the limit

**Files:** Modify `scripts/check-stalled-work.py`, `scripts/mutations/check-stalled-work.json`.

**Consumes:** `gh_runs`, `heavy_in_flight`, `load_table` from `ci-capacity.py`, loaded by path (P7).
**Produces:** one new state, `OVER-CAPACITY`, in `STALLED_STATES` and in the FIRST tier of `HOOK_TIERS`
(it is waste happening now), and a `runs=` parameter on `collect` (`scripts/check-stalled-work.py`, beside its
`prs=`), threaded through `run` and `main` as `prs=` is. The runs call goes through `collect`'s `Budget`
(`b.call`), never `ci-capacity.py`'s own default runner and deadline (round-1 L5).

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
| 5 | The runs query cannot run | the REAL `ci_capacity.gh_runs` (loaded by path) given a fake `run` returning rc 1, so the exception raised is `ci_capacity.CannotRun`, not this script's own `CannotRun` class | one line saying the heavy-run count was NOT RUN and why; every other line of the check is unchanged (round-1 M5: the handler catches the class the real path raises) |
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
- [ ] **Step 7: Activation, then the live check, once, after the merge** (round-1 M4). Hooks are read from the
      main checkout at session start. First fast-forward the main checkout to the merged master, then confirm
      the hook is LIVE in the running session (`/hooks` lists `ci-capacity.sh`, or the owner restarts the
      session; a hook not live makes this check NOT RUN — activation, never a FAIL of the logic). Then, with a
      heavy run in flight, type `gh pr create --draft --fill` on a scratch branch. **FAILS IF** no refusal is
      printed, or the refusal names no pull request. Repeat the command with the cwd in a linked worktree cut
      BEFORE the merge (it lacks the hook): **FAILS IF** no refusal is printed (P17, round-2 F2). Record the
      commit it was verified against, and how
      activation was confirmed, in the pull request's merge note.

---

# Slice S1b — GitHub's group behind the gate

S1b starts only after S1 is merged. Its first task is a measurement, and the slice stops there if it fails or
is INCONCLUSIVE twice. It ships as TWO pull requests (round-1 M4): S1b-1 is Task 11 alone, verified live;
S1b-2 is Task 12's `ci.yml` change, merged only after S1b-1 is merged AND active in the coordinator's session
(Task 11 Step 7).

## Task 10: The probe (runs FIRST)

**[COORDINATOR]** for Steps 1–7 — they touch GitHub and a workflow file. Nothing in the repository's master
changes. No single wait over about 270 seconds: the observation is a background poll the coordinator reads.
Step 0 is a subagent's.

**What it measures** (§5.5, "NOT MEASURED"): on this account, do two heavy runs in ONE group run one at a
time, when one of them is started from GitHub's web page. The nightly-schedule clause is NOT measured here: a
`schedule` run uses master's `ci.yml`, whose key the probe branches cannot change, so no probe outcome could
fail it (round-1 H5). It is owed to Task 13 Step 3, and S1b merges with it unmeasured until then.

**Positive evidence is required** (round-1 X3, H5). Two runs only, so the one-pending rule (a third start
cancels a waiting one) cannot hide the result. **No re-run is used** (round-2 F7): the web-page start is the
OPENING of a pull request, a fresh run whose `attempt` is 1, so each run's `createdAt` is the moment it was
requested, with no dependence on how GitHub stamps a re-run.

**The verdict is code, tested on fixtures** (round-2 F6, F7). `overlap_verdict(a, b, samples)` in
`scripts/ci-capacity.py` reads two runs (`createdAt`, `attempt`, `conclusion`, and each job's `status`,
`startedAt`, `completedAt`) and the poll samples, and returns one word. EARLY is the run with the earlier
`createdAt`, LATE the other; E_end is the latest `completedAt` of EARLY's jobs; L_start the earliest
`startedAt` of LATE's jobs. In this order:

1. `INCONCLUSIVE` if either `attempt` is not 1, any of those timestamps is missing, either run has no job
   with a `startedAt`, or `LATE.createdAt >= E_end` (LATE was not requested while EARLY was in flight).
2. `CANCELLED` if either conclusion is `cancelled`.
3. `OVERLAPPED` if `L_start < E_end` — positive evidence the two ran at once.
4. `HELD` if `L_start >= E_end` and at least one sample, taken while EARLY had a job `in_progress`, shows
   LATE not completed with NO job yet created — a run waiting on its group has no jobs (RECORDED from GitHub's
   documentation, not measured).
5. `STARVED` if `L_start >= E_end` and every such sample shows LATE with at least one job created and
   `queued` — LATE was waiting for a RUNNER, not for the group (20 slots, 39 jobs a run: plausible).
6. `INCONCLUSIVE` otherwise (no sample in the window, or samples of both shapes).

| # | Fixture | Expected |
|---|---|---|
| 1 | held: LATE created during EARLY, a sample with LATE `pending` and no jobs, L_start after E_end | `HELD` |
| 2 | overlapping: L_start before E_end | `OVERLAPPED` |
| 3 | starved: L_start after E_end, every in-window sample shows LATE's jobs `queued` | `STARVED` |
| 4 | LATE created after E_end | `INCONCLUSIVE` |
| 5 | LATE's `attempt` is 2 | `INCONCLUSIVE` |
| 6 | a job's `completedAt` missing | `INCONCLUSIVE` |
| 7 | EARLY `cancelled`, timestamps otherwise as row 2 | `CANCELLED` |
| 8 | the order of `a` and `b` swapped in rows 1 and 2 | the same words (EARLY is by `createdAt`, not by argument) |
| 9 | L_start exactly equal to E_end, with row 1's sample | `HELD` (the boundary is `<`) |

- [ ] **Step 0 (subagent, on the S1b-1 branch, before Step 1):** write rows 1–9 as failing cases in
      `ci-capacity.py`'s self-test, implement `overlap_verdict` and `--overlap-verdict <log.jsonl>` (prints the
      word and the six timestamps; rc 0 for any word, rc 2 for an unreadable log), run the self-test (rc 0),
      and add to the manifest: `<` becomes `<=` in step 3 (row 9); step 4's "no job created" test is dropped
      (row 3 reads `HELD`); the `attempt` test is dropped (row 5); EARLY is the first argument (row 8). The
      standard per-task footer. It ships with S1b-1.
- [ ] **Step 1:** Cut two scratch branches from master, `probe-group-a` and `probe-group-b`. On each, change
      ONLY `ci.yml`'s `concurrency:` block to the block in Task 12, and add one differing comment line so the
      two heads differ. Push both: a push to a branch that is neither master nor `batch/**` starts no `CI` run
      (`ci.yml`'s `push: branches:`), so nothing runs yet.
- [ ] **Step 2:** Open pull request A with `gh pr create` (under the override). Its run is P.
- [ ] **Step 3:** Within 60 seconds of P's creation, open pull request B for `probe-group-b` from GitHub's web
      page. Its run is Q (§5.5: two heavy starts within a minute, one from the web page). Start nothing else on
      A or B until Step 5.
- [ ] **Step 4:** Start a background poll (every 15 seconds, until both P and Q are `completed` or 120 minutes
      pass) that appends one JSON line `{"at": <epoch>, "runs": {<P>: …, <Q>: …}}` of
      `gh run view <id> --json attempt,status,conclusion,createdAt,jobs` to a raw log. Keep the raw log. After
      both complete, append the final `gh run view` of each, then run
      `python3 scripts/ci-capacity.py --overlap-verdict <log>` from the S1b-1 branch.
- [ ] **Step 5:** Close both pull requests and delete both branches.
- [ ] **Step 6:** Write the result into this plan under *Probe result*: the date, P's and Q's ids, each branch's
      commit, the six timestamps the verdict printed, and the word.

**PASS** only on `HELD`. **The probe FAILS** on `OVERLAPPED` — the observation a per-ref (broken) group
produces: P and Q each start at once. **INCONCLUSIVE** on `STARVED`, `CANCELLED` or `INCONCLUSIVE`, or if the
poll ended before both completed. An INCONCLUSIVE probe is repeated once; a second INCONCLUSIVE is treated as
a FAIL for Step 7 (S1b is not built) and the gap is written in backlog #811.

- [ ] **Step 7: On a FAIL, stop.** S1b is not built; the result is option A of §9 Q1 with its stated bound.
      Record the failing observation in backlog #811 and notify the owner in one line.

### Probe result

Not run yet.

## Task 11: Push first, cancel after (pull request S1b-1)

**Files:** Create `.claude/hooks/ci-capacity-post.sh`. Modify `scripts/ci-capacity.py`,
`.claude/settings.json`, `scripts/mutations/ci-capacity.json`.

**Consumes:** `Start.replaces` (Task 3), the lock (Task 4), Task 5 Step 1's seam result. **Produces:**
`--post-hook`, and the pending-cancel record `{"tool_use_id", "branch", "sha", "remote", "run_ids", "at"}` in
`<git common dir>/concurrency/ci-pending-cancels.json`.

**Precondition — correlation, or STOP** (round-1 X4). The record is keyed ONLY by `tool_use_id`. If Task 5
Step 1 (and this task's Step 1, which repeats it for PostToolUse) did not measure one equal, non-empty
`tool_use_id` on the PreToolUse and the PostToolUse/PostToolUseFailure inputs of one `Bash` call, S1b STOPS
here: no command-text fallback is allowed (two identical commands would share a key). The only exception is a
different per-invocation key that a measurement shows is collision-free for two concurrent identical
commands; that measurement is then written into this task before any case is.

**Rules** (§5.5, C3-M2). When `--hook` ADMITS a push whose `replaces` is not empty, it writes one
pending-cancel record under the lock, keyed by the hook input's `tool_use_id`. `--post-hook` reads the
PostToolUse JSON; for a record with the same `tool_use_id` it runs `git ls-remote <remote> refs/heads/<branch>`
and, ONLY when the answer equals the recorded sha, runs `gh run cancel <id>` for each recorded id. Then it
deletes the record. Any other answer cancels nothing. A record older than 600 seconds is deleted unread.
While GitHub's per-pull-request group still exists (between S1b-1 and S1b-2), the cancel finds the run
already cancelled, and that `gh` failure is ignored.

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
| 12 | Two identical commands, two records | two records with the SAME command text, cwd, branch and remote, `tool_use_id` `t1` and `t2`; `--post-hook` for `t1` | only `t1`'s record is read and deleted; `t2`'s is byte-identical (round-1 X4) |

- [ ] **Step 1: [COORDINATOR] Measure the seam for PostToolUse**, by Task 5 Step 1's method: the PreToolUse and
      the PostToolUse inputs of one successful `Bash` call, and the PostToolUseFailure input of a `git push` to
      a local bare repository that exits non-zero, each logged. **FAILS IF** the ids differ, are absent, or
      neither Post event fires for the failed push — then S1b STOPS (the precondition above), the result is
      written into backlog #811, and the owner is notified in one line.
- [ ] **Step 2: Write rows 1–12 as failing cases.** Row 3 pushes for real to the fixture's bare `origin`.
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
| the record is matched by command text and cwd | row 12 |

- [ ] The standard per-task footer.
- [ ] **Step 7: [COORDINATOR] Merge S1b-1, activate, verify live.** Merge pull request S1b-1, fast-forward the
      main checkout, and confirm the post hook is live in the running session (as Task 9 Step 7). Then push a
      clean commit to a pull request whose run is in flight. **FAILS IF** the post hook's line (the cancel, or
      "already cancelled" while the per-pull-request group still exists) is absent from that call's
      output, or a pending-cancel record for that call is still in `ci-pending-cancels.json` afterwards. Only after a PASS does S1b-2 (Task 12's `ci.yml`
      change) merge.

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
- [ ] **Step 4: [COORDINATOR]** Replace the `concurrency:` block in `ci.yml` with the block above, in pull
      request S1b-2, only when Task 10's result says PASS and Task 11 Step 7 says PASS.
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
- [ ] **Step 3:** The nightly-schedule clause of §5.5, which Task 10 does not measure (round-1 H5): at the
      first nightly schedule after S1b-2 merges that is requested while a heavy run is in flight (or a heavy
      run requested while the schedule is), poll both runs as Task 10 Step 4 does, from the later one's
      creation until both complete, and run `--overlap-verdict` on the log (round-2 F6: the same tested code,
      the opposite polarity). **PASS** only on `OVERLAPPED` — positive evidence that neither waited for the
      other. **FAILS IF** the word is `HELD` (one waited on the heavy group), or `CANCELLED` without a manual
      cancel. `STARVED` (waiting for a runner, not the group) and `INCONCLUSIVE` are neither: watch the next
      such night. If no night yields `OVERLAPPED`, `HELD` or `CANCELLED` within 14 nights, the clause is
      recorded NOT OBSERVED in backlog #811 — never as a pass.
- [ ] **Step 3b (not probed in Task 10):** the first `batch/` push after S1b-2 merges while a pull request's
      heavy run is in flight. **FAILS IF** jobs of both are `in_progress` in one sample. Recorded NOT OBSERVED,
      never a pass, if it does not occur before Step 5.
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
- A reservation whose command was denied by another hook, by the permission prompt, or failed as a compound
  command lives to 600 seconds (P15); the refusal it causes names `--release <id>`. A `land` reservation
  (branch null) ends only by `--bind`, `--release` or 600 seconds.
- `is_own_run`'s branch-and-time rule (Task 4) trusts the local clock to within `CLOCK_SKEW_S`; a larger skew
  can let a reservation end early or late, by at most the skew. ESTIMATE, not measured.
- The pull request query reads at most `PR_LIMIT` rows and fails CLOSED at exactly that many; it does not
  page.
- Every figure about GitHub's group behaviour is RECORDED from documentation until Task 10 measures it,
  including `overlap_verdict`'s premise that a run waiting on its group has no jobs; a sample of neither
  shape is INCONCLUSIVE, never a pass.
- A re-run of a heavy run older than the runs query's 100 rows is kept from ending a reservation only by the
  `created` clause, which assumes a re-run keeps its `createdAt` (RECORDED, not measured; Task 4).
- P17's launcher exception lives in `run-hook.sh`, which is read from the project directory: it protects a
  linked worktree only once the main checkout holds the merged change (Task 9 Step 7 checks it).

## Post-Plan Gate

Dual adversarial review of this plan to convergence or the round cap, both halves in round 1. Ask each
reviewer to REFUTE, not confirm:

1. that every FAILS IF clause of the spec's §5.4, §5.5 and §6.2 (fourth symptom) has a behaviour row here;
2. that `decide`'s push exception (Task 3 rows 17–18, Task 4 row 9) cannot admit two heavy runs;
3. that the reservation's end rule (Task 4: own run by id, by sha and branch unseen and after `at`, or by branch unseen and after `at`; release;
   `--bind`; 600 s) cannot drop a reservation early — in particular for a second admission on the SAME
   branch while the first is unresolved (Task 4 row 9), or for a `land` whose branch is null until `--bind`;
4. that Task 11's ordering (cancel shipped before the group) leaves no window where a stale run blocks its
   own replacement for longer than the push;
5. that P2 (deny on CANNOT RUN) cannot lock the coordinator out when the override is typed;
6. that the probe (Task 10) can actually fail, and cannot pass without positive evidence: name an outcome
   GitHub could produce for FAIL, and show every missing observation lands in INCONCLUSIVE;
7. that the hook cannot ADMIT on a crash, a timeout, a missing script or a malformed input that holds a
   trigger word (Task 5 rows 12, 15–17, 23–25), and cannot DENY a command that starts nothing because the
   script answered it with silence (row 21);
8. that S1b cannot proceed with a post-hook correlated by anything but a measured `tool_use_id` (Task 11's
   precondition, row 12).
