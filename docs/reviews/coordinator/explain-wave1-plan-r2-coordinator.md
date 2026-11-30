# Round 2 — `explain-wave1-plan` — coordinator — NOT CONVERGED (Codex); folded

Subject: `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` at `65d7441c` (reviewed head), folded on
branch `explain-wave1-plan` from `3c62863b`. The approved spec is
`docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md`.

REVIEW GAP: claude — alternation

The one half that ran:
- Codex: `docs/reviews/codex/explain-wave1-plan-r2-codex.md`. 1 BLOCKER, 4 MAJOR, 1 MINOR. NOT CONVERGED.

Round 2 runs one half (`docs/review-method.md`, *Round topology*). I checked every finding against the code at
`3c62863b`, and **every finding held**. None is rejected. **All six were caused by round 1's fold**: each one
names text that the r1 fold added (`git diff 9bed395c 65d7441c` on the plan). So `fix_induced: true` on all six.

```yaml
round: 2
fixes_nontrivial: true
subject: explain-wave1-plan
halves:
  codex: ran
  claude: gap
findings:
  - {id: C1, severity: High, aim: deliverable, fix_induced: true, component: acceptance-run, disposition: fixed}
  - {id: C2, severity: High, aim: deliverable, fix_induced: true, component: acceptance-run, disposition: fixed}
  - {id: C3, severity: High, aim: instrument, fix_induced: true, component: server-suite, disposition: fixed}
  - {id: C4, severity: High, aim: instrument, fix_induced: true, component: ratchet, disposition: fixed}
  - {id: C5, severity: High, aim: instrument, fix_induced: true, component: per-task-footer, disposition: fixed}
  - {id: C6, severity: Medium, aim: deliverable, fix_induced: true, component: steering-page, disposition: fixed}
```

**Counts.** 6 findings: **1 BLOCKER, 4 MAJOR, 1 MINOR.** All 6 are fixed. None is rejected and none is filed.

## Thrashing watch

C1 and C2 both sit in `acceptance-run`, the seam that round 1's C1 fold rewrote. This is the **first** round
whose findings came from the previous round's fix in that component. The arming condition of
`docs/dev-process.md` (two consecutive rounds of this kind in one component) is **not met yet**. If round 3 finds
a fix-caused defect in `acceptance-run`, Phase 6 arms.

For that reason I did not patch the seam a second time. I read the library first: `world_env`, `boundary`,
`run_isolated` and `read_audit`. Then I chose a design that fits the library **as it is**:
- One `run_isolated` call runs a driver script (`drive.py`) inside the world.
- The driver sets the page root and the port for its own children.
- The driver composes the page, starts the server, sends the `GET`, stops the server, and waits for the server's
  pid to exit. All of this happens inside one record.

**`mkt_isolate` needs no change**, so no library task and no manifest change was added.

## Findings

| Id | Sev | Finding | Verified at | Disposition |
|---|---|---|---|---|
| C1 | BLOCKER | Task 11 passes `EXPLAINER_SERVE_ROOT` (and needs the port) through the env that `run_isolated` passes. If it adds them, `boundary` refuses the world. If it leaves them out, the server uses 7391 and `<HOME>/explainers` | `world_env` builds exactly `ENV_KEYS` (`HOME`, `TMPDIR`, `PATH`, `LANG`, `PYTHONPATH`, `GIT_CONFIG_NOSYSTEM`). `boundary` adds the reason "world env holds key(s) outside the declared set". `run_isolated` calls `boundary` and runs with `env={**world.env, RUN_KEY: token}`. `boundary` reads only the `World` object, never what a child passes on | **Fixed.** `world.env` never carries the two variables. The driver inside the world builds `{**os.environ, EXPLAINER_SERVE_ROOT, EXPLAINER_SERVE_PORT}` for its children. The port comes from the driver's `argv`, and the root from its cwd. New behaviour 8: `world.env`'s keys equal `ENV_KEYS` at every call, and the page lands under `<repo>/docs/explainers`, not `<world.home>/explainers`. New mutation: putting the variable into `world.env` turns the run into CANNOT RUN |
| C2 | MAJOR | The server's start and its `--stop` were separate `run_isolated` calls. The start record ends when the start command exits, so the server's reads during the `GET` fall outside every record | `run_isolated`'s docstring: "a record reads the bytes written from its start to its top process's exit". `read_audit` drops events whose token is not the record's own (it adds an `earlier:` entry) and names survivors (`outlived the record`). `start()` in `explainer-serve.py` forks, and the child serves | **Fixed.** Steps 3 and 4 are now one `run_isolated` call of `drive.py`, which returns only after the server's pid is gone (it reads the pid from `--status`'s `pidfile` line). **Measured:** a CPython audit hook added before `os.fork()` fires in the child (pid 48674 logged its own `open` of `/etc/hosts`). So the forked server's reads carry the driver's `MKT_ISOLATE_RUN` token and belong to this record. Step 7 is NOT MET if any record carries an `earlier:` or `outlived the record` entry. New behaviours: 9 (the server outlives the driver gives NOT MET) and 10 (a read inside the `GET` handler is captured and named) |
| C3 | MAJOR | Task 9 says one case is run at a second page root "where it must fail", and also that the suite exits 0 with no failed case. The plan names no inner predicate | Task 9's prose and behaviour 3 in the plan at `65d7441c`. The suite's `case(name, fn)` marks `[FAIL]` when `fn()` is false (`explainer-serve.py` self-test) | **Fixed.** The suite defines `archive_round_trip(root) -> bool`. The ONE case asserts `(good, bad) == (True, False)`, so the bad root's False makes the case pass. Behaviour 3 is reworded the same way for the ask and compose fixture halves. New mutation: a predicate that ignores the body sees `(True, True)`, and the case goes red |
| C4 | MAJOR | Task 9 moves CI to `--require all`. Then Task 10 adds target 16 as NOT MET, so CI goes red during Task 10's red step | Task 9 Step 3 and Files list; Task 10 Step 1. Task 1's rule: rc 1 when a required target is NOT MET | **Fixed — the order changed.** Task 9 adds `server-suite-wave1-only` to the list **by name**. Task 10 Step 3 switches the list to `all`, and only after target 16 is MET. The plan now says why this order is safe: at Step 1, target 16 is NOT MET and not required, so rc is still 0. At Step 2 it turns MET and becomes required in the same pull request (behaviour 14). After Task 10, no task adds a target |
| C5 | MAJOR | The footer leaves out the conditional adversarial review of the behaviours table that comes before the tests. The Post-Plan Gate leaves out its tracking and the human notification | `docs/process-checklists.md` → *Per-Task Checklist*, line 2 of the block, and *Behaviors adversarial review (conditional)*. *Post-Plan Gate Checklist* (TaskCreate items, `PushNotification` at convergence) | **Fixed, once.** A new footer step 2 quotes the checklist's words and runs `codex-review.py` with `--review-id explain-w1-task<N>-behaviours-codex` before the red step. It has a per-task table of the plan's reading: tasks 1, 2, 3, 8, 10 and 11 qualify. The executor re-checks this against the table as it stands. The Post-Plan Gate section now lists the checklist's five steps as TaskCreate items, including the `PushNotification` that leads with W1-H1 |
| C6 | MINOR | Task 12's Files list names the steering page but not its fragment, which the task edits | Task 12's Files line at `65d7441c` | **Fixed.** The Files list names the `.fragment.html` (edited) and the `.html` (recomposed, never hand-edited) |

## The plan's code, re-run

I extracted all three fenced blocks again. I ran them on a `git archive` copy of `3c62863b`, with `git init` and
`git add -A` on the copy.
- Both JSON blocks parse.
- The closure algorithm gives these component counts, which match the spec's *Today* column:
  - `skill-explain-topic`: 22;
  - `explainer-serve`, `gen-features-page` and `regen-pages`: 20;
  - `brief-compose`: 3.
- I did not re-sum the hours this round. Round 1 summed them on `9bed395c`.

I also ran the fork-inheritance check that C2's fix depends on (above).
