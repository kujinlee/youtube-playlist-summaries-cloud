Reviewed head: 2734ac8d8378019a2386e1807ccb74b02e25fd1f

# Architecture review (Phase 6) — the explainer-serve self-test's teardown under an interrupt (backlog #871)

Convened 2026-12-09 on THRASHING, armed by `docs/reviews/coordinator/fix-863-redesign-r3-coordinator.md` and owed
since (backlog #871). Subject: `scripts/explainer-serve.py` on master at the head above, which carries the merged
backlog #863 redesign (PR #720, `b8e2c825`). Component: `fork_claimed`, `claim_child`, `reap_child`,
`suite_servers`, `end_server`, `sweep_claims`, `_run_shards`' cleanup, `end_shards`, `_shard_watchdog`, and the cases
tagged `#863 r2` and `#863 r3`. No code is changed by this review. `CONTEXT.md` and `docs/adr/` were read: no ADR
decides this component and none is reopened. Every run was made outside the repository, on a `git archive` copy or by
importing the script read-only, under `/Users/kujinlee/.claude-tmp/claude-501/s/503812403465/scratchpad/p6-871/`.

This is the second Phase 6 review of this component. The first
(`architecture-review-2026-12-07-863-serve-teardown.md`) redesigned WHAT is tracked (one immutable claim per start).
Its design shipped and is not reopened here. This review is about what happens when the teardown itself is
interrupted, which is where the redesign's own review rounds thrashed.

## Verdict — REDESIGN, a small one. Not a supervisor process

1. **It is thrashing of the mechanism kind, and a redesign removes it** (the test in `docs/review-method.md`, *Can a
   redesign remove it?*). Three more instances of the same class are on master today, each constructed against the
   real code (E2, E3, E4). One of them shows that a round-2 fold does not do what it says: `fork_claimed`'s SIGINT
   mask does not hold in a shard.
2. **Two roots.** (i) The suite cancels a shard by raising `KeyboardInterrupt` in the thread that does the teardown,
   so every line of the teardown is a cancellation point. (ii) A claim has no single lifecycle: it is held twice (the
   file, and the shard's in-memory list) and it is deleted by DIRECTORY, at two sites that have not observed its
   server gone.
3. **Recommended (option O2):** defer the interrupt over each teardown section, and let a claim be removed only by
   the code that just observed that claim's server gone. Filed as backlog #888.
4. **The supervisor process named in backlog #871 is not recommended.** It cannot own the servers by parenthood, so
   it would own them by claim, which is what `sweep_claims` already does. The case it adds cover for (everything
   killed outright) left nothing in 8 of 8 measured runs (E5). It stays filed with an arrival trigger (backlog #890).

## a. The composition defect — why each fold made the next finding

Finding names are those of `docs/reviews/coordinator/fix-863-redesign-r{1,2,3}-coordinator.md`.

| Step | What the fold added | What that made reachable | Found as |
|---|---|---|---|
| r1 H3 | `claim_child` reaps the child in a `finally` when no claim was written (`scripts/explainer-serve.py:1881`) | `reap_child` now runs ON an interrupt path, and it was written for a quiet one: its wait could be interrupted | r2 R2-H2 |
| r1 H1 | every shard claims under one root, and the suite sweeps what is left (`sweep_claims`, `:1903`; `_run_shards`, `:5945`) | the claim FILE became a record another process depends on, while `suite_servers()` still deleted its claim directory as private scratch | r2 R2-H1 |
| r2 R2-H2 | `reap_child` catches `BaseException`, kills and waits (`:3693`) | the handler runs from any line of the `try`, including after `waitpid` already reaped | r3 R3-M1 |
| r2 R2-H2 | `fork_claimed` blocks SIGINT on the main thread with `pthread_sigmask` (`:1891`–`:1900`) | nothing in review. **It does not hold in a shard** (E2) | this review, P6-871-1 |
| r2 R2-H1 | `suite_servers()` deletes its claims only when `ended` is true (`:1970`–`:1978`) | the same rule was not applied to the two sites beside it: `start`'s own `finally` (`:1959`–`:1966`) and the suite's `rmtree` after the sweep (`:5944`–`:5948`) | this review, P6-871-2 and P6-871-3 |

Every fold has the same shape: *an interrupt at point p loses a server, so add code at p*. The added code has points
of its own. The property being chased is "for EVERY point in the teardown, an interrupt there leaves each live server
reachable by some owner". That is one obligation per line, and it grows with each fold. A reviewer finds one line per
round. This is the **mechanism** row of the method's table, not the branch-coverage row: no finite list of guarded
points closes it.

**Root 1: cancellation is an asynchronous exception aimed at the thread that tears down.** The suite ends a shard
with SIGINT so that "its main thread raises KeyboardInterrupt and each `suite_servers()` block unwinds"
(`end_shards`, `:5982`–`:5988`). The watchdog does the same (`:6034`). So the design USES the interrupt as its unwind
signal, and then needs every line of the unwind to survive a second one.

**Root 2: a claim has no single lifecycle.** A claim is written by the start's parent (`:1878`), copied into the
shard's `started` list (`:1961`–`:1966`), and removed by `shutil.rmtree` of its directory at `:1978` and of the
whole root at `:5948`. Neither `rmtree` looks at what it removes. Between the write and the copy the server is in
the file only; after an `rmtree` it is in neither.

### The three instances found by this review (all constructed, none observed in a real run)

| # | Instance | Evidence |
|---|---|---|
| **P6-871-1** | `fork_claimed`'s mask blocks SIGINT for the MAIN THREAD only. A shard has a second thread, the watchdog (`:6037`, started at `:6051` before any case runs). A process-directed SIGINT (`p.send_signal(signal.SIGINT)`, `:5988`, or a terminal Ctrl-C) is taken by that thread, and Python then raises `KeyboardInterrupt` in the main thread, inside the "masked" section. The watchdog's own signal is thread-directed (`pthread_kill`, `:6034`) and IS held | E1: 3 of 3 runs with a second thread, the interrupt arrived inside the section. E2: the real `fork_claimed`, interrupt injected at `claim_child`'s entry: with a second thread, no claim was written and the child was alive |
| | The case that pins the mask runs it in a child process with ONE thread (`:9196`–`:9229`), so it passes for a reason the shard does not share | source read; E2's single-thread run matches the case |
| **P6-871-2** | One interrupt in `suite_servers()`' `start`, after `launch()` returned and before the server is appended (`:1959`–`:1966`). The server is not in `started`, so the block exit ends nothing, sets `ended`, and deletes the claim | E3: claimed at the fork, tracked 0, claim file gone, child alive |
| **P6-871-3** | A second interrupt while the suite sweeps: `sweep_claims` raises, and the `finally` deletes the claims root, including claims not yet swept (`:5944`–`:5948`). This is R2-H1 one level up | E4: claims root gone, both claimed children alive |

How wide the windows are was not measured. P6-871-2 is a file read wide. P6-871-3 needs two interrupts. P6-871-1 is
the gap between `os.fork()` returning and `claim_child`'s `try`. Like R3-M1, they are reachable, not seen.

## b. Can a redesign remove the class?

| Change | Removes | Does not remove |
|---|---|---|
| **The interrupt is deferred over a teardown section.** One helper swaps the SIGINT handler for a recorder, runs the section, restores the handler and re-raises once (E6). It works at the Python level, so it does not depend on which thread the kernel picked | Root 1 inside the section: no line of it is a cancellation point. R2-H2, R3-M1 and P6-871-1 have no window left. `reap_child`'s `except BaseException` arm and the `pthread_sigmask` pair have no caller that needs them (inference: `after_fork`'s call at `:3667` is the product path, not the suite's) | A hard kill: SIGKILL, or the watchdog's `os._exit(2)` after `SHARD_WATCHDOG_GRACE` (`:6036`). A start on a non-main thread is unaffected either way: Python raises `KeyboardInterrupt` in the main thread only |
| **A claim is removed only by the code that observed its server gone.** `end_server` returns `left`; the caller unlinks THAT claim file when `left` is "gone". No `rmtree` of a claims directory: an empty one is removed with `rmdir`, a non-empty one is left for the sweep | Root 2: R2-H1, P6-871-2 and P6-871-3 by construction. The `ended` flag goes. Whatever interrupts or kills the shard, the claim is still on disk | A sweep that itself never runs (the suite's parent killed outright). That is bound B2 of the first review, unchanged |
| **The block exit reads the claims directory, not a list.** `suite_servers()` ends what `sweep_claims(its directory)` finds, with the signed stop first | the second copy of ownership (`started`), and the non-atomic copy step that E3 hits. The registry stays, for the last check's verdict only | — |

The two changes need each other. Deferral alone makes a shard unable to abandon a slow teardown, and one server's
teardown can take about 13 s (`SUITE_STOP_WAIT` 5 s at `:1746`, two 3 s waits at `:1805`, plus the stop's own wait)
against a 3 s grace (`:5765`). So `end_shards` will SIGKILL such a shard, and only a claim that is still on disk lets
the suite's sweep finish the job. (Inference from the constants; not measured.)

## c. The options

| | Option | Removes | Cost | Verdict |
|---|---|---|---|---|
| O0 | Keep guarding: fold P6-871-1, -2, -3 one by one | three points | three more handlers, each with new points | **Rejected.** It is the pattern that armed this review |
| O1 | Deferral only | Root 1 | one helper, 4 call sites | Not enough alone (section b, last paragraph) |
| **O2** | **Deferral + the claim lifecycle + the block exit reads its directory** | Roots 1 and 2 | estimated, not measured: about 60 changed lines; `ended`, the mask, and `reap_child`'s `except` arm retire with mutation rows 253, 254, 255 and 256; about 4 rows are added | **Recommended.** Backlog #888 |
| O3 | O2, plus the NEXT run sweeps what a dead run left: claims roots live under one known directory, each names its suite (pid and stamp), and a start-of-run sweep ends the claims of any root whose suite is gone | hard kills of everything (bound B2), late | a second sweep entry, an owner record per root, and a new risk: sweeping a LIVE concurrent run's servers if the owner check is wrong | **Filed, not built** (backlog #890), until a leak is observed |
| O4 | A supervisor process that owns every server's teardown (the candidate in backlog #871) | the same as O3, promptly | a new long-lived process, a channel to it, its own death and its own cases | **Not recommended** |

Why O4 does not do what the row hoped. The hope was "no shard signals a pid itself, so there is no window". But:

- A supervisor cannot be the servers' parent. A started server calls `os.setsid()` (`:3603`), and one started through
  the CLI is reparented to launchd (bound B7's own text, `:1738`). macOS has no way for another process to adopt it
  (inference: no subreaper call was looked for or tried). So a supervisor owns servers by CLAIM, and `sweep_claims`
  is already that owner.
- The windows are not in the signalling. They are in cancellation reaching the teardown (Root 1) and in the claim
  being deleted unseen (Root 2). A supervisor moves the teardown to a process the interrupt does not reach, which is
  what deferral does in place, without a second process to keep alive.
- What a supervisor adds over O2 is cover for "every process of the run was killed". Measured: 0 processes left in 8
  of 8 runs (E5). And 0 of the 76 `explainer-serve.py` processes alive on this Mac started after PR #720 merged (E7).

## d. Attempts to refute the recommendation

| Attempt | Result |
|---|---|
| "The mask already removes Root 1, so only Root 2 is open" | **Refuted** by E1 and E2: it does not hold with a second thread, and every shard has one |
| "A handler swap fails the same way the mask does, or loses the interrupt" | Not refuted. E6: with a second thread and two process-directed SIGINTs, the section ran to its end 3 of 3 times and the interrupt was raised at its exit |
| "Killed runs leak in practice, so only a supervisor (O4) or O3 is enough" | Not shown. E5: SIGKILL to the suite's parent at 6, 9, 12, 15, 18, 22 and 27 s, and SIGINT at 12 s: 0 processes left after 15 s, 8 of 8. ⚠ 0 in 8 does not exclude a leak rate up to about 31% (95% bound), and the runs never held a server that refuses its stop. That is why O3 is filed with a trigger and not dismissed |
| "Deferral makes Ctrl-C slow" | True and accepted: a shard finishes the section it is in. `end_shards` still SIGKILLs it after the grace, and under O2 the suite's sweep then ends its servers |
| "O2 is another fold by accretion" | It deletes more than it adds: the `ended` flag, the mask pair, the `except BaseException` arm, the `started` list, and both `rmtree` calls go. The stop condition below is the check |

## e. Stop condition

For the build of backlog #888:

1. **Entry.** E2 (thread run), E3 and E4 become three cases, each RED on the head above before any change.
2. **Done.** In the component, `grep -c "pthread_sigmask"` is 0, `reap_child` has no `except BaseException`, and no
   `shutil.rmtree` names a claims directory. Fails if any of the three is non-zero.
3. **Reconvene, do not fold,** if a review round of the build reports (a) an interrupt that lands INSIDE a deferred
   section, or (b) a claim removed without a "gone" observation of its server. Either one means this review's
   account of the roots is wrong. Any other finding is folded under the ordinary round cap.
4. **O3 and O4 are not built on speculation.** Backlog #890 arrives only when a server that STARTED after the #888
   build merged is found alive more than an hour after its run. The observation is E7's command.

## f. What was decided in this component that is not written down

1. **`KeyboardInterrupt` is the teardown's unwind signal.** `end_shards` and the watchdog both rely on it. No comment
   says that this makes every teardown line a cancellation point.
2. **Two kinds of SIGINT reach a shard.** The watchdog's is thread-directed (`:6034`); the suite's and the terminal's
   are process-directed (`:5988`). Only the first is held by the mask.
3. **A claims directory is both scratch and an ownership record.** `suite_servers()` creates it with `mkdtemp`
   (`:1948`) and the suite reads it as "what a killed shard left" (`:1904`).
4. **The orphans that started backlog #863 are still alive.** Its row says they "are reaped separately, by pid". 76
   are alive today, all older than a day (E7). Filed as backlog #889.
5. **The mask's case runs in a world with one thread** (`:9197`: "In a CHILD PROCESS"), chosen so the shard's own
   main thread is not signalled. That choice is why the case cannot see P6-871-1.

## Commands run (rc)

Probes are in `/Users/kujinlee/.claude-tmp/claude-501/s/503812403465/scratchpad/p6-871/probes/`. Python 3.14.4,
macOS. Every child a probe forked was killed and reaped by that probe.

| # | Command | rc | Result |
|---|---|---|---|
| | `git rev-parse HEAD`; the seven `fix-863-redesign` coordinator documents; source reads at the lines cited | 0 | `2734ac8d…` |
| E0 | `git archive HEAD scripts` into `head/`; `python3 head/scripts/explainer-serve.py --self-test` | 0 | `self-test: 499/499 passed`, 37.8 s; 0 processes of the copy left |
| E1 | `python3 probes/e1_mask.py nothread` and `… thread`, 3 times each | 0 | `nothread: no interrupt inside the masked section; KeyboardInterrupt after unmask` (3 of 3). `thread: KeyboardInterrupt INSIDE the masked section; none after` (3 of 3) |
| E2 | `python3 probes/e2_real.py scripts/explainer-serve.py e2-nothread`, then `e2-thread` | 0 | `e2-nothread: fork_claimed KeyboardInterrupt; claim written: True; child alive: True`. `e2-thread: fork_claimed KeyboardInterrupt; claim written: False; child alive: True` |
| E3 | `python3 probes/e2_real.py scripts/explainer-serve.py e3` | 0 | `e3: KeyboardInterrupt left the block; claimed at the fork: True; tracked: 0; claim file still there: False; child alive: True` |
| E4 | `python3 probes/e2_real.py scripts/explainer-serve.py e4` | 0 | `e4: KeyboardInterrupt left the sweep; claims root still there: False; children alive: [True, True]` |
| E5 | `python3 probes/e5_kill.py head <secs> SIGKILL` for 6, 9, 12, 15, 18, 22, 27; `… 12 SIGINT` | 0 | 0 left 15 s after the signal in every run; 7 to 13 processes were alive before it in the five runs whose count line was kept. For 9, 15 and 27 the count line was cut by my own output filter; the probe prints one `left:` line per survivor and printed none. The 12 and 22 s runs and the SIGINT run counted by the copy's path, the rest by pids new since a baseline |
| E6 | `python3 probes/e6_defer.py`, 3 times | 0 | `thread, 2 process-directed SIGINTs: section steps completed 2/2; KeyboardInterrupt raised at the section's exit` (3 of 3) |
| E7 | `ps -axo etime=,args=` filtered to `explainer-serve`, at 12-09 06:16; `git log -1 --format=%cI b8e2c825` | 0 | 76 processes, all older than one day (48 of them 5 days old); the youngest 1 day 17 h. PR #720 merged 2026-12-08 07:32 -08:00, 22 h 44 min earlier, so none started after it. ⚠ How many self-test runs happened on this Mac in that time is unknown |

Not run: the O2 design itself (not implemented, by the brief; E6 prototypes only the deferral helper), any mutation
row, Codex, and a kill of a run that holds a server refusing its stop. The 76 old processes were not touched.
