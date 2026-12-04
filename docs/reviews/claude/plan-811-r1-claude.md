Reviewed head: ad37f135ba779a1fce62d36295b46aa85c7b4b86

# Plan review, round 1, Claude half — backlog #811, slices S1 and S1b

Subject: `docs/superpowers/plans/2026-12-04-concurrency-capacity-gate.md` at `ad37f135`, against the approved spec
`docs/superpowers/specs/2026-12-03-concurrency-control-design.md` §5, §5.5, §6, §8, §9, §10. Mandate: refute.

## Findings

### H1 (High) — `gh pr update-branch` starts a full run and nothing classifies it (fail-open)

- **Where:** plan Task 3 "How a command is read" ("Each segment that is one of the commands below yields one
  `Start`"); Start kinds in *Interfaces*; P4's trigger words.
- **Evidence:** `gh pr update-branch --help` (gh 2.88.1, run here): "Update a pull request branch with latest
  changes of the base branch" — a server-side merge of the base into the head, i.e. a `synchronize` that starts a
  full 39-job run. It passes P4's early return (`gh pr`), matches no kind, so it yields no `Start` and is admitted
  at the limit with no line. Same class: `gh api …/actions/runs/<id>/rerun`, `gh api -X PUT …/pulls/<n>/update-branch`
  (no trigger word at all, so the early return skips them). The spec's table (§5.1) also omits update-branch, but
  §5.1's rule is "doubt counts", and the plan's reader turns an unknown `gh pr` subcommand into "starts nothing".
- **Fix:** classify `gh pr|run|workflow` by an explicit NON-starting allowlist (`view list checks diff status merge
  comment close edit review checkout watch download cancel delete …`); every other subcommand counts with
  `branch=None`. Add `update-branch` as a named `pr-update` kind (counts, reserves, its branch is the PR's head).
  Add a row: `gh pr update-branch 7` at the limit → deny; and a row for an unknown subcommand → counts. State in
  the docstring bound that `gh api` is not read (or add `api` to the trigger words with the same doubt rule).

### H2 (High) — the hook will count `python3 scripts/batch-ci.py plan --push` and deadlock the script against itself

- **Where:** Task 3 reader + P4; Task 7 ("`batch-ci.py` asks for itself"); Task 3 row 19 covers only `land`.
- **Evidence:** `scripts/batch-ci.py:1328` defines `--push`. The typed command contains `push`, so P4's early return
  does not fire. The plan says "A segment the reader cannot resolve … yields counts=True" and P5 introduces a
  `batch` kind; an executor can reasonably read this command as an unresolvable or `batch` start. If the hook
  ADMITs it, it writes a reservation (holder: the hook); then the script's own `--ask batch` re-counts under the
  lock, sees one live reservation, and REFUSEs itself — `STOP — CI capacity` on every batch run, at zero heavy runs.
  If the hook REFUSEs it at the limit, that is a double gate the spec does not ask for (§5.1: "INVISIBLE to the
  hook … The script calls `ci-capacity.py` itself").
- **Fix:** a Task 3 row: `python3 scripts/batch-ci.py plan --push` (and any `batch-ci.py` invocation) yields NO
  `Start`; a Task 5 row that the hook writes no reservation for it; a mutation "the batch-ci exclusion is removed"
  that goes red there. Also say what an unrecognised command whose text merely contains `push` is (e.g.
  `git commit -m "push fix"`, `python3 foo.py --push`): positively NOT a start, distinct from "unresolvable".

### H3 (High) — newline-separated commands and heredocs: a second-line `git push` is read as an argument

- **Where:** Task 3: "The text is split on `&&`, `||`, `;` and `|` outside quotes with `shlex`."
- **Evidence:** a newline (and `&`) is a command separator in bash; the plan does not split on it. The command
  `git add x\ngit push origin feat` becomes one segment whose shlex argv is `git add x git push origin feat` →
  classified as `git add` → no `Start`. Multi-line Bash calls are common here (the house rule passes long text via
  heredocs: `git commit -F - <<'EOF'` … `EOF` then the push in a LATER call — but a push in the same call after a
  heredoc is also legal). Conversely the BODY of a heredoc containing the words `git push` would be read as a
  command. Neither shape is in Review Focus 1 or rows 9–12.
- **Fix:** split on unquoted newlines and `&` as well; strip heredoc bodies (from `<<[-]['"]?WORD` to the line
  `WORD`) before splitting. Rows: `git add x⏎git push origin feat` → the push `Start`; a heredoc whose body
  contains `git push` and whose command is `cat` → no `Start`. Mutation: "newline is not a separator" → red.

### H4 (High) — the override cannot get past CANNOT RUN, so P2 can lock the coordinator out

- **Where:** P2; Task 4 Rules ("With `ALLOW_CI_OVER_CAPACITY=1` … a REFUSE becomes an ADMIT"); Task 4 row 10
  ("CANNOT RUN writes nothing", rc 2); Task 5's CANNOT RUN text ("Refused; prefix ALLOW_CI_OVER_CAPACITY=1 to
  proceed"); Post-Plan Gate item 5.
- **Evidence:** the only stated override transition is REFUSE → ADMIT. No row in Task 4 or Task 5 drives the
  override while the gate CANNOT RUN. An executor implementing Task 4's rule literally leaves CANNOT-RUN + override
  = deny, so the printed advice is false and a `gh` outage or a corrupt `ci-reservations.json` (Review Focus 4,
  Task 4 row 6) blocks every PR open and every counted push until someone hand-repairs the file. For `--ask` the
  same: `batch-ci.py` receives rc 2 and stops whatever the environment says.
- **Fix:** state the rule: with the override, CANNOT RUN becomes ADMIT with the NOT RUN line printed beside it, and
  writes no reservation (the file may be the corrupt thing). Rows: Task 5 "`gh` unreachable + override prefix →
  no deny, the NOT RUN line in the context"; Task 4 "corrupt file + override → rc 0, file untouched". Mutation:
  "the override applies only to REFUSE" → red on both.

### H5 (High) — the probe's FAILS IF clauses compare the wrong runs; clause 2 cannot fail at all

- **Where:** Task 10 Steps 2–3 and "The probe FAILS IF"; Post-Plan Gate item 6.
- **Evidence (clauses 1 and 3):** at Step 3 the run in progress is A's FIRST run (call it R0, started at Step 2).
  With `cancel-in-progress: false`, run 1 (the empty-commit push to A) waits PENDING behind R0; run 2 (B's
  web re-run) then becomes the group's pending run and, per the documented one-pending rule (§5.3), CANCELS run 1.
  So in a correct group run 1 never reaches `in_progress`; in a BROKEN group (e.g. the expression falls through to
  per-ref keys) run 2 starts at once beside R0 while run 1 waits in A's own group behind R0. In both worlds no
  job of run 1 is `in_progress` beside run 2, and run 1 never "runs" — clause 1 and clause 3 as worded are NOT
  OBSERVED either way. The defect the probe exists to catch passes it.
- **Evidence (clause 2):** a `schedule` run always uses the DEFAULT branch's workflow file, so during the probe
  the nightly run is keyed by master's unchanged group `ci-CI-schedule-refs/heads/master`
  (`.github/workflows/ci.yml:53-55`). The probe branches' `ci-heavy` group shares no key with it, so "the scheduled
  run is pending behind, or cancelled by, a probe run" cannot be produced by any GitHub behaviour of the new
  expression. It is not a gate in Task 10; only Task 13 Step 3 (after the merge) can observe it.
- **Fix:** clause 1 → "jobs of any two distinct probe runs (R0, run 1, run 2) `in_progress` in one sample";
  clause 3 → "run 2 is `in_progress` while R0 is `in_progress`". Record run 1's final state (expect: cancelled
  while pending) as the measurement of the one-pending rule. Move clause 2 out of the probe, say it is owed to
  Task 13 Step 3, and state that S1b merges with that clause unmeasured (or re-run the probe's else-branch with
  a `push` to a `batch/probe-*` branch to at least show batch joins `ci-heavy`).

### M1 (Medium) — a hook crash, a hook timeout and an unbounded `flock` wait all ADMIT

- **Where:** Task 5 Contract ("It always exits 0 … The wrapper … turns every non-zero exit into 1"), settings entry
  `"timeout": 60`; Task 4 (`fcntl.flock(LOCK_EX)`); Task 2's 20-second deadline.
- **Evidence:** `.claude/hooks/agent-long-call.sh` (the copied pattern) says it outright: "exit 2 would BLOCK, so a
  broken checker must never be able to stop a Bash call … exit 1, non-blocking". That is right for an advisory
  hook and wrong for this one under P2: an uncaught exception (a bug, `git` missing, an `OSError` on the lock
  dir) becomes exit 1 and the push runs with no gate. `LOCK_EX` without `LOCK_NB` waits forever; each holder may
  spend up to its own 20 s deadline under the lock, so three queued hooks exceed the 60 s hook timeout, and a hook
  timeout is also non-blocking. Row 12 only covers malformed stdin.
- **Fix:** in `--hook`, wrap everything after the stdin parse in a broad `except` that emits the CANNOT RUN deny
  when the text holds a trigger word; take the lock with `LOCK_NB` + retry until the invocation deadline, then
  CannotRun; assert in the self-test that the script's deadline (20 s + lock wait) is below the settings timeout.
  Rows: an injected `RuntimeError` inside `classify` on `gh pr create` → a deny with NOT RUN; a lock held by
  another process past the deadline → a deny with NOT RUN within the deadline.

### M2 (Medium) — reservations leak for 10 minutes whenever the admitted command never runs or fails

- **Where:** Task 4 Rules (two end conditions only); Task 5 row 11 (compound command refused whole); Global
  Constraint "A reservation ends when its run appears … or after ten minutes".
- **Evidence:** PreToolUse hooks on one event run in parallel (RECORDED: Claude Code hook docs; not measured
  here), so the "push hook is unchanged and still first" of Task 5 Step 5 orders nothing:
  `block-default-branch-push.sh`, `agent-long-call.sh` (a subagent push with `timeout` > 270 s), or the owner's
  permission prompt can deny a call AFTER this hook wrote a reservation. A `gh pr create` that fails ("a pull
  request already exists") leaves one too. In a compound command, Task 5 row 11 refuses the whole command, but
  nothing says the reservations already written for its admitted earlier starts are rolled back. Each case blocks
  every other start in the clone for 600 s with a refusal naming a holder that started nothing.
- **Fix:** (a) decide all `Start`s of one command first and write reservations only if all are admitted (row:
  row 11's command leaves the file unchanged); (b) record the `tool_use_id` in the reservation and release it from
  a PostToolUseFailure hook (Task 11 already builds that seam — move its Step 1 measurement into S1); (c) the
  refusal for a reservation prints `python3 scripts/ci-capacity.py --release <id>`. Name the remaining bound
  (a deny by another hook fires no Post event) in the docstring.

### M3 (Medium) — the fallback channel for admit lines goes to the owner, not the model; the measurement step is not runnable by a subagent

- **Where:** P11; Task 5 Step 1.
- **Evidence:** `scripts/check-usage-pace.py:72-73` records "additionalContext reaches only the model" and
  `systemMessage` goes to the OWNER. The admit lines (light runs, the queue rule) are advice to the coordinator
  model; the fallback silently changes the audience, so on a FAIL the queue rule reaches no one who acts on it.
  And "register a PreToolUse hook in a scratch settings file, run one Bash call, ask the model" cannot be done
  inside a running subagent: hooks are snapshotted at session start.
- **Fix:** name the mechanism (`claude -p --settings <scratch.json> "<run echo hi, then report the sentinel>"`,
  recording the Claude Code version) and make the fallback a PostToolUse `additionalContext` on the same call
  (documented as model-visible) keyed by `tool_use_id`, not `systemMessage`.

### M4 (Medium) — S1b's two halves activate at different moments; the group can be live while the cancelling hook is not

- **Where:** Task 11 ("This task ships BEFORE the group change"), Task 12 Step 4; Post-Plan Gate item 4.
- **Evidence:** both tasks are in ONE pull request ("this slice's pull request"), so "ships before" has no
  runtime meaning. On merge, every pull-request run's merge commit carries the new `ci.yml`, so `ci-heavy` is live
  on GitHub at once; the PostToolUse cancel is live only in sessions whose hooks were loaded from a checkout that
  has it (hooks are read at session start from `$CLAUDE_PROJECT_DIR`, the main checkout, which is not on the
  merged master until it is fast-forwarded). In that window a push to a PR leaves its stale run running and the
  replacement PENDING behind it for the stale run's full length (85–225 min for a full sweep is the schedule's
  figure; a PR run is shorter but still the whole run). Same for S1: Task 9 Step 7's live check can FAIL for
  activation, not logic.
- **Fix:** ship Task 11 in its own PR, verify it live (a post-hook cancel observed after a push), and only then
  merge Task 12's `ci.yml` change; add an "activation" step to S1 and S1b: fast-forward the main checkout and
  restart the session (or confirm via `/hooks`) before the live checks, and record that in the merge note.

### M5 (Medium) — two mutations are bound to cases that cannot kill them

- **Where:** Task 4 Step 5, "the re-read of GitHub under the lock is replaced by the value read before it → row 3";
  Task 8 row 5 with its mutation "CannotRun from the runs query prints nothing".
- **Evidence:** in row 3 GitHub shows nothing to both processes throughout; serialisation comes from the
  reservation file read under the lock, so a mutant that uses the pre-lock GitHub answer still yields exactly one
  rc 0 — it survives. Separately, `check-stalled-work.py` has its own `CannotRun` class, and `ci-capacity.py` will
  define another (*Interfaces*). Row 5 injects "`runs` raising `CannotRun`" without saying whose; a case injecting
  the stalled-work class passes while the real path (ci-capacity's `gh_runs` raising ITS class) escapes the
  handler and crashes the prompt hook — unit coverage that does not compose.
- **Fix:** add a Task 4 row with a counting fake `gh`: first call shows no run, the call under the lock shows a
  heavy run → REFUSE; bind the mutation there. Make Task 8 row 5 call the REAL `ci_capacity.gh_runs` with a fake
  `run` returning rc 1, and catch `ci_capacity.CannotRun` explicitly (or make one class import the other).

### M6 (Medium) — the spec's falsifier "batch-ci.py pushes at the limit … seeded by running the script" is met only with a faked gate

- **Where:** Task 7 rows 1–11 (the ask's rc is the fake's); spec §5.4 FAILS IF.
- **Evidence:** every Task 7 row answers `--ask` from the fake `run`; row 10 checks the argv parses. No case runs
  `batch-ci.py` against the real `ci-capacity.py` with a fake `gh` at the limit, so a wrong kind/limit/branch in
  the composed path (e.g. H2's self-reservation, or `--ask batch` counting its own holder) is invisible.
- **Fix:** one composed row: `batch-ci.main([... "--push"], run=router)` where `router` sends the ask argv to the
  real `ci_capacity.main(argv, run=fake_gh)` with one heavy run in flight → rc 1, no push argv; and with none →
  rc 0, push argv after the ask. Also build the ask path from the script's own root, not a cwd-relative
  `scripts/ci-capacity.py`.

### M7 (Medium) — Task 4 row 3 runs real processes with no stated `gh` substitute

- **Where:** Task 4 row 3 ("two real processes … against one fixture clone").
- **Evidence:** real `--ask` processes use the default `Run`, i.e. the real `gh`. In CI (Task 9 Step 4 adds the
  self-test to `ci.yml`) and locally that is a network call against the live repository, nondeterministic and a
  violation of the self-test's isolation; the "20 of 20" result would depend on live runs.
- **Fix:** specify a fake `gh` executable prepended to `PATH` in the fixture (it prints `[]` after a short sleep,
  e.g. 0.2 s, which also widens the race window so the "flock removed" mutant dies reliably), and a case asserting
  the self-test never resolves the real `gh` (e.g. `PATH` holds only the fixture's bin plus git's directory).

### L1 (Low) — a push to a pull request whose base is not `master` is counted, though `ci.yml` starts no run for it

- **Where:** Task 3 step 3–4; `.github/workflows/ci.yml:15-16` (`pull_request: branches: [master]`).
- **Evidence:** a stacked PR's push starts no `CI` run, yet step 4 runs `merge-tree` against its base and counts it.
  Conservative (wrongly counts, never wrongly admits), but it refuses legitimate stacked-PR pushes at the limit.
- **Fix:** read the `pull_request.branches` filter by the same line scan as Task 1 rows 9–12 and count only PRs
  whose base matches; a row for base `other` → `counts=False`.

### L2 (Low) — the open-PR query has no truncation check

- **Where:** Task 2 row 5 applies the truncation rule to runs only; `gh_prs` uses `--limit 100`.
- **Evidence:** with ≥100 open PRs a missing PR makes a push "no open pull request" → `counts=False` → admitted.
- **Fix:** the same rule for `gh_prs` (exactly 100 rows → CannotRun) and a row.

### L3 (Low) — the reservation's end rule compares a local clock with GitHub's `createdAt`

- **Where:** Task 4 Rules (`created >= at`).
- **Evidence:** a local clock ahead of GitHub's by a few seconds makes the run's `createdAt` < `at`; the
  reservation then lives its full 600 s beside its own run. If that run fails or is cancelled quickly, the clone
  stays blocked by a reservation for a run that is gone.
- **Fix:** a skew allowance (`created >= at - 60`), stated, with row 11 moved to `at - 120`.

### L4 (Low) — Global Constraints contradict Task 7

- **Where:** Global Constraint "A merge is never refused: `gh pr merge` and `batch-ci.py land`'s merges" vs Task 7
  row 5 ("`land` refused at its start merges nothing").
- **Evidence:** the spec itself holds both (§5.1 table vs C3-M3), and the plan copies the contradiction. An executor
  reading the constraint list could drop `land`'s ask.
- **Fix:** reword the constraint: "`gh pr merge` is never refused; `batch-ci.py land` asks once at its start for
  its possible refresh push (§5.1 C3-M3), so a refused `land` merges nothing."

### L5 (Low) — interface names that do not exist in `check-stalled-work.py`

- **Where:** Task 8 "a `runs=` parameter on `main` beside the existing `prs=`".
- **Evidence:** `prs=` is on `collect` (`scripts/check-stalled-work.py:936`), `run` (:1061) and `main` (:1080); the
  fetch that must take `runs=` is `collect`, inside its `Budget`. Say so, or the executor adds the call outside the
  Budget (the hook's 30 s timeout).
- **Fix:** name `collect(..., runs=...)` and require the runs call to use `b.call` (the Budget), not the
  ci-capacity default runner's own 20 s deadline.

### L6 (Low) — command shapes not in Review Focus 1

`git -c k=v push`, `git --git-dir=… push`, `git push --all` / `--mirror` / several refspecs, `timeout 60 git push`,
`env X=1 gh pr create`, `command gh pr create`. Each should count (doubt) or resolve; add them to row 11/12 so the
reader is pinned on them.

## Questions the Post-Plan Gate asked, answered

1. Every FAILS IF of §5.4 / §5.5 / §6.2 has a row: yes, except §5.4's "seeded by running the script" (M6) and
   §5.5's probe clauses, which are mis-specified (H5).
2. `decide`'s push exception cannot admit two heavy runs: I found no interleaving inside one clone (the all-in-
   `replaces` + same-branch-reservations test holds); over-admission comes only via unclassified starts (H1, H3).
3. `land`'s null-branch reservation: it can be dropped early by ANY heavy run created after `at` (another clone's,
   or a web re-run) — the land's later refresh then runs uncounted locally. Bounded by layer 4; worth one line in
   the bound.
4. Task 11 ordering: a window exists (M4).
5. P2 vs the override: it can lock the coordinator out (H4).
6. The probe can fail: clauses 1 and 3 as worded cannot, clause 2 cannot (H5).

## What I ran

| Command | rc | Result |
|---|---|---|
| extract + parse the plan's 5 fenced blocks (python `ast`, `json`) | 0 | python interface parses; both JSON blocks parse; YAML not parsed (no PyYAML); bash block not run (it is the gates list) |
| `gh pr update-branch --help`; `gh run rerun --help` (gh 2.88.1) | 0 | update-branch exists (H1); `--job` takes a job id, which is never in the run list (counts as unknown — fine) |
| line read of `ci.yml` shard list | 0 | 38 shards + `verify` = 39, matches the table; `max-parallel` 12 for schedule; `strace-measure.yml` shard list 6 |
| `.claude/settings.json` hook listing | 0 | `if:` and `PostToolUseFailure` are both already used (Task 11 rows 10–11 are buildable) |
| `python3 scripts/check-docs.py` | 0 | `docs/dev-process.md` 215 / 220 — Task 9's one row fits, 4 lines of runway left |
| `timeout 120 python3 scripts/check-docs.py` | 127 | `timeout` is not on this macOS; re-run without it (row above) |

## NOT RUN

- No `gh`/network call; GitHub's group behaviour, the hook channel (P11) and the `tool_use_id` seam were not measured.
- Parallel execution of PreToolUse hooks (M2) is RECORDED from Claude Code documentation, not measured here.
- No task code exists to run; mutation bindings were checked by reasoning only (M5).

VERDICT: NOT CONVERGED
