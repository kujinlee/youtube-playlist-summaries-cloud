# Architecture review (Phase 6) — the test seam of the teardown cases in `explainer-serve.py` (backlog #888)

Convened 2026-12-09 by round 3 of `fix-888-serve-teardown`
(`docs/reviews/coordinator/fix-888-serve-teardown-r3-coordinator.md`). Subject: `scripts/explainer-serve.py` at
`9cb0500c` (code identical to the reviewed head `b49c0164`; the two later commits add review documents only),
component **real-sigint-cases** — the self-test cases over `reap_child`, `end_shards`, `end_run`, the sweep and the
five `interrupts_deferred` sites. The production teardown is not reopened: no round has a production finding
since r2. `CONTEXT.md` and `docs/adr/` were read first; ADR-0014 (*a guard's `main()` takes its world as a
parameter, and its self-test drives it*) is the precedent this review applies one level down, to a callee.

What was RUN: the code reads quoted below, and four experiments in a scratch folder outside the repository
(*Measured*). Nothing in the repository was edited. The full self-test was NOT re-run here; round 3 ran it
twice at this code (507/507).

## Verdict — REDESIGN of one seam: `reap_child` takes its three system calls as parameters, and its logic cases drive a model child

**Q1: it is a mechanism defect, in the test seam, not in the teardown.** The test (`docs/review-method.md`,
*Can a redesign remove it?*): a different shape dissolves all three findings, measured below.

The mechanism: `reap_child` reaches `os.kill`, `os.waitpid` and `time.sleep` only through module globals.

```
def reap_child(pid: int) -> None:
    ...
            os.kill(pid, signal.SIGTERM)
    ...
            time.sleep(0.05)
```

A case that must control what those calls do has two options, and each one is a finding:

| The case controls the world by | What it costs | Finding |
|---|---|---|
| starting a real child and timing it | a wall clock, or a sleep that stands for "the child is ready" | X-M1 (r2), CL-L1 (r3) |
| replacing the module's `time` or `os` for the call | every thread in the process reads the replacement | CL-L2 (r3) |

Round 2's X-L2 needed a case for "an exception that is not SIGINT, raised mid-wait". The fold took both options
in one case (`_reap_raises_mid_wait`):

```
child = subprocess.Popen(["sh", "-c", 'trap "" TERM; exec sleep 30'])
time.sleep(0.3)      # let the shell install its ignore before the reap's SIGTERM
...
globals()["time"] = _SleepRaises()
```

**The evidence that the seam is the cause, from the same fold.** `end_shards(procs, grace)` already takes its
world as a parameter: `procs` is duck-typed. Round 2's fix for X-M1 used that (`_StuckShard`, a stand-in whose
`wait` records the timeout it is handed), and round 3 found nothing in it. `reap_child` has no such parameter,
and the same fold, in the same commit, produced CL-L1 and CL-L2 there. Where the seam exists the fix held; where
it does not, the fix reproduced the class.

**The redesign, in one line:** `reap_child(pid, *, kill=os.kill, waitpid=os.waitpid, sleep=time.sleep)`; its
logic cases pass a model child; the cases that need a real signal keep real processes, and assert state only.
No other production signature changes.

## The arming evidence

`python3 scripts/check-review-decision.py`, run at `9cb0500c`:

```
ARCHITECTURE_REVIEW — thrashing: 'real-sigint-cases' carried fix-induced findings in r2 and r3
  scope-rank: NO LEAD — 2 components tied at 2 appearance(s) — first place is the tie-break, not evidence
              tied: real-sigint-cases, reap-child
```

| Round | Finding | Caused by | Checked how |
|---|---|---|---|
| 2 | X-M1: ceilings of under 1 s and under 3 s in the real-SIGINT cases | the r1 fold, which added those cases | r2 Codex; the r2 fold replaced both |
| 3 | CL-L1: a fixed 0.3 s stands for "the shell ignores SIGTERM" | the r2 fold (the X-L2 case is new in it) | experiment E1 below |
| 3 | CL-L2: the X-L2 case replaces the module-global `time` | the r2 fold | experiment E2 below |

The tie in the ranking is one seam seen twice: `reap-child` (X-H1 in r1, X-L2 in r2) is the production side of
the function whose test side is CL-L1 and CL-L2. This review examines both.

**One correction to the convening record.** Round 3 says the `time` swap "adds a second instance" beside
master's `_SleepInterrupted`. At `9cb0500c` there is one: this branch deleted `_SleepInterrupted`
(`git diff origin/master...HEAD` shows it removed) and the r2 fold added `_SleepRaises`. Master has one `time`
swap and one `os` swap (`_OsReapsThenRaises`); so does the head. The exposure is the same size as master's, not
larger. It does not change the verdict: the test is whether a redesign removes it.

## Measured (2026-12-09, macOS, Python 3.14.4, scratch folder outside the repository)

| # | Claim | Result | How |
|---|---|---|---|
| E1 | the 0.3 s sleep is load-bearing (CL-L1) | with no sleep the child died by the SIGTERM in 40 of 40 starts; with 0.3 s, 0 of 10 | the case's own `sh -c 'trap "" TERM; exec sleep 30'`, SIGTERM sent after the `Popen` returned |
| E1 | readiness by construction needs no sleep | 0 of 40 died | `Popen(["sleep", "30"], preexec_fn=<ignore SIGTERM>)`, SIGTERM sent at once; the form the file's own `_DEFERRAL_PROBE` already uses (`spawn`) |
| E2 | the `time` swap kills a thread that polls inside it (CL-L2) | the real `shard-watchdog` thread died on the first swap: `RuntimeError: another handler raised` | the real module loaded, `_shard_watchdog` started, the case's swap done around the real `reap_child`. ⚠ `SHARD_WATCHDOG_POLL` was SHORTENED to 0.0002 s so a poll fell inside the swap |
| E2 | the swap's width at the real poll | median 0.12 ms, max 0.17 ms over 30 swaps: about 0.02% of one 0.5 s poll period | an ESTIMATE from the width, not a measured failure rate |
| E3 | the 0.2 s after `os.kill(os.getpid(), SIGINT)` is not needed for the handler to run | the handler had run by the next statement in 5000 of 5000 sends with one thread, and 5000 of 5000 with two | a recording handler, checked on the line after `os.kill`. Bound: this machine only; 0 in 5000 allows a rate up to about 0.06%; Linux CI was not measured |
| E4 | the seam removes the class | 4 model cases green; each mutation red by its own case only (table below); 16 drives in 0.003 s; 0 processes started | `reap_child`'s own text extracted from the file by `ast`, three substitutions (`os.kill(` ×3, `os.waitpid(` ×4, `time.sleep(` ×1), driven by a model child |
| E4 | production behaviour through the defaults | a real child that ignores SIGTERM was reaped (ECHILD after); `__kwdefaults__` are the real `os.kill`, `os.waitpid`, `time.sleep` | the same extracted function, called with `pid` only |

E4's mutations, applied to the extracted function:

| Mutation | Case that went red | Other cases |
|---|---|---|
| manifest `#888 r2 (X-L2)`: the cleanup arm reduced to `raise` | X-L2: a non-SIGINT raise mid-wait | green |
| manifest `#863 r3 (restored …)`: `unreaped = True` | #863 r3: interrupted just after the reap | green |
| new: `range(40)` becomes `range(4000)` (the 2 s bound) | ignores SIGTERM: 2 s of polls, then SIGKILL | green |

Not measured: the redesign's cases are not written into the suite, so none was seen red or green there; the
suite's run time and the mutation sweep's cost after the change (the branch is at 747 s of a 747 s allowance,
`check-sweep-growth.py`, round 3); any flake rate on a CI runner.

## Q2 — every case in the self-test with one of the three shapes

How the set was built: every `time.sleep(`, every `time.monotonic()`, every `globals()["time"|"os"|"signal"]`
and every `os.<name> =` in the suite (from `scripts/explainer-serve.py:3770` to the end) was read in context,
with a second pass for a `sleep(` or clock under another spelling (none found). A poll under a ceiling reached
only on failure (`_wait_until`, backlog #861) is NOT one of the shapes and is not counted.

- **A** — a real child process, and a wall-clock ceiling in the assertion.
- **B** — a fixed sleep that stands for readiness, or for "it would have happened by now".
- **C** — a replaced `time`, `os` or `signal` (the module global, or an attribute of the module itself).

**In the component: 9 cases, 11 shape instances.**

| Case (start of its name) | A | B | C |
|---|---|---|---|
| `#863 P6-1 end_shards interrupts a shard so it unwinds, and kills one that ignores the interrupt` | `1.0 <= took < 10` | | |
| `#888 r2 X-L2 reap_child: a non-SIGINT exception during the SIGTERM wait …` | | 0.3 s | `time` |
| `#863 r3 reap_child interrupted just after it reaped the child …` | | | `os` |
| `#888 E2 fork_claimed defers a process-directed SIGINT …` | | 0.1 s and 0.2 s (probe) | |
| `#888 r1 X-H1 after_fork's reap of a timed-out child …, under a REAL SIGINT` | | 0.2 s (`poke`) | |
| `#888 r1 X-H2 end_shards under a REAL SIGINT` | `< 20.0` | 0.2 s (`poke`) | |
| `#888 r1 X-M3 the suite's sweep under a REAL SIGINT` | | 0.2 s (`poke`) | |
| `#888 r1 X-M3 suite_servers()' block exit under a REAL SIGINT` | | 0.2 s (`poke`) | |
| `#888 r1 X-M3 start's tracking under a REAL SIGINT` | | 0.2 s (`poke`) | |

The `os` swap is harmless to the watchdog today (its fake delegates `getppid`), and it is the same shape.

**In the rest of the file: 23 cases.** They predate this branch and are outside its diff.

| Shape | Count | Cases (start of each name) |
|---|---|---|
| A | 4 | `⛔ review r3 R3-F3: ...and a git that IGNORES SIGTERM is SIGKILLed` (`< 2`); `⛔⛔ review r2 F4: a Refresh timeout whose runner left a descendant OUTSIDE its group` (`< 5`); `#861 after the fork: a child that already EXITED` (`< 5.0`); `#861 r1 (R1-3) after the fork under SIGCHLD = SIG_IGN` (`< 5.0`) |
| B | 13 | `#631 --stop with a pidfile naming an UNRELATED live process`; `#631 r1 X2 --stop spares a pid running THIS script`; `#631 r1 X1/X4 a forged answer with no token`; `#631 Phase 6 an OLDER server (no /__whoami)`; `#631 r1 X2 a listener whose argv only MENTIONS the file`; `#863 r1 F1 a start tracks only what it created`; `#748 a captured signed stop stops ITS server`; `#748 the Handler shuts its server down ONLY on a request signed with its token`; `#748 r1 XM1: a valid stop whose ack cannot be written`; `#631 r2 Y3 a record write that FAILS`; `#631 r2 Y4 two concurrent starts on one port`; `⛔⛔ review r1 X3: a Refresh timeout sends the RUNNER SIGTERM first` (1.2 s); `#822 r1 (R1-CL-M1): a shard INSIDE a hung case` (2 s, its control) |
| C | 6 | `os.kill` replaced on the `os` MODULE (`_stop_sends`): `#748 B3: --stop on a server that ACCEPTS`, `#748 B1/B3: --stop on a listener that REFUSES`, `#748 r1 CL3: --stop whose answer was LOST`, `r5 F1: a --stop refused because the server RESTARTED`; `os.environ` and seven `os` functions replaced on the module: `the help renders with NO environment and NO filesystem`, `/src/ resolves a root with NOTHING set` |

**Total: 32 cases** of the 507 the suite runs, with 34 shape instances (A 6, B 20, C 8; two cases carry two).

Direction matters and differs. The first seven B cases above sleep 0.2 s and then assert a process is STILL
alive: a slow runner turns a real defect green there, not a correct run red. The other six were not traced
case by case.

Six more cases are neighbours, counted separately because no child process is timed: a deadline of the code
under test is read off the wall clock against a thread or a socket. `#627 fetcher: a slow fetch never holds the
page load` (`< 2.0`), `#627 r1 … a poke never waits on a fetch it did not start` (`< 1.0`), `review r2 X2: two
overlapping Refresh clicks` (`<= limit + 0.25`), `#631 r1 X8 listener_identity: a drip-feeding listener`
(`< 3`), `#861 r1 (R1-1) patient_identity: a silent listener` (elapsed rounds to exactly 2 and 3),
`#748 request_stop keeps the deadline it is given` (`< timeout + 0.5`).

## Q3 — the seam

### Production: one signature

```
def reap_child(pid: int, *, kill=os.kill, waitpid=os.waitpid, sleep=time.sleep) -> None:
```

In its body `os.kill(` becomes `kill(` (3 sites), `os.waitpid(` becomes `waitpid(` (4), `time.sleep(` becomes
`sleep(` (1). Both callers (`claim_child`, `after_fork`) keep calling `reap_child(pid)`. The defaults are bound
when the function is defined, so behaviour is identical and a later swap of the module's `time` or `os` cannot
reach it. Nothing else in production changes:

| Function | Change | Why none is needed |
|---|---|---|
| `end_shards(procs, grace)` | none | `procs` is already the seam (`_StuckShard`) |
| `end_run`, `sweep_claims`, `end_claims`, `suite_servers` | none | their cases assert state (a claim file, a directory, a process) and stub this module's own functions, which no other thread calls |
| `interrupts_deferred`, `fork_claimed`, `after_fork` | none | a deferral is only proven by a real signal (r1 X-M3); see the probes below |

### Cases

One model child for the suite, `_ModelChild(ignores_term, sleep_raises, raise_after_reap)`: states alive, zombie,
reaped; `kill` on a reaped child is recorded as a stray; a blocking `waitpid` on a live child fails the case;
`sleep` records its argument. No process, no sleep, no replaced global.

| Case | Change | FAILS IF |
|---|---|---|
| `#888 r2 X-L2 reap_child: a non-SIGINT exception …` | driven on the model: ignores SIGTERM, `sleep` raises `RuntimeError`. The `sh` child, the 0.3 s and the `time` swap go | the error does not propagate, or the model child is not reaped when it does, or a signal was sent after the reap |
| `#863 r3 reap_child interrupted just after it reaped …` | driven on the model: `waitpid` reaps, then raises `KeyboardInterrupt`. The `os` swap and both real children go | any signal is sent to the model child after it was reaped |
| NEW: `reap_child` on a child that ignores SIGTERM polls for 2 s in all, then SIGKILLs and reaps | model only; the bound is the sum of the `sleep` arguments, not a clock | the sleeps do not sum to 2.0, or the signals are not SIGTERM then SIGKILL, or the child is not reaped |
| `#888 E2 fork_claimed defers …` (probe) | the 0.1 s goes (`Thread.start()` returns once the thread runs); the 0.2 s becomes a wait for the observation: the probe wraps `interrupts_deferred` to keep the list it yields, and waits until that list is non-empty, under a ceiling reached only on failure. With no deferral the `KeyboardInterrupt` ends the wait inside the wrapper, as today | unchanged: `[interrupted, claimed, alive]` is not `[True, True, True]` in either world |
| the five `_DEFERRAL_PROBE` cases | `poke` waits the same way | unchanged for X-H1, the sweep, the block exit and `start` |
| `#888 r1 X-H2 end_shards under a REAL SIGINT` | as above, and `time.monotonic() - began < 20.0` becomes `shard.returncode == -signal.SIGKILL` | the interrupt does not arrive, or the shard is not waited for, or it ended any way but `end_shards`' SIGKILL (a wait for it to exit by itself ends with return code 0), or the root remains |
| `#863 P6-1 end_shards interrupts a shard …` | `took` and its element go; the result is four elements | the mark is missing, the first shard did not exit, the second did not end by SIGKILL, or a stand-in was not interrupted first, killed, and handed a timeout within its grace |

The real-process witness for `reap_child`'s defaults stays, and is not new: the X-H1 probe drives `after_fork`
into `reap_child(pid)` on a real child that ignores SIGTERM by `preexec_fn`, and reads `reaped`.

### Mutations

| Manifest entry (`scripts/mutations/explainer-serve.json`) | Action |
|---|---|
| `backlog #888 r2 (X-L2): reap_child drops its own cleanup …` | RE-ANCHOR: its text holds `os.kill(pid, signal.SIGKILL)` and `os.waitpid(pid, 0)` |
| `backlog #863 r3 (restored by #888 r2, X-L2) …` | RE-ANCHOR: its text holds `os.waitpid(pid, os.WNOHANG)[0] == 0` |
| `#863 P6-1: end_shards kills a shard at once …` | anchor unchanged; RE-RUN, its case's tuple changes |
| `#888 (P6-871-1)`, `#888: interrupts_deferred records … never delivers`, and the five `#888 r1` deferral entries (X-H1, X-H2, the sweep, the block exit, `start`) | anchors unchanged (production text is); RE-RUN all seven, the probes' wait changed |
| `#863 Codex r1 H3: an interrupt in the claim's stamp skips the reap` | unchanged: it anchors `reap_child(pid)` in `claim_child` |
| NEW, optional: the 2 s bound (`range(40)`) | names the new case. Whether any entry covers that bound today was not checked |

After the edit, run the all-manifest anchor resolve: the substitutions also touch text near other entries.

## Alternatives, and why not

| Alternative | Verdict |
|---|---|
| Patch the two instances (round 3's fixes: `_popen_ready` for the shell; a fake `sleep` that raises on the main thread only) | removes CL-L1 and narrows CL-L2; the `time` and `os` swaps stay, and the next `reap_child` branch that needs a case meets the same two options |
| Inject `sleep` only | removes CL-L2; the X-L2 case still needs a real child and its readiness, and the `os` swap in the `#863 r3` case stays |
| One clock-and-killer object through every teardown function (`end_shards`, `end_claims`, `end_server`, `await_gone`, `end_group`) | six signatures for functions whose cases show none of the three findings; it designs for findings that do not exist |
| Run the `reap_child` cases in a child process, as the probes do | the swap can no longer reach the watchdog; the fixed sleep stays and each case pays a process and an import |

## What the redesign does NOT cover (each with its observation)

1. **The 23 cases outside the component, and the six neighbours.** Listed above; none is changed. They are a
   finding to FILE as one class, with the list, not work for this branch.
2. **The deferral cases still send a real signal to a real process.** Which thread the kernel picks is not
   controlled. E3 found the handler prompt in 10000 of 10000 sends on one machine; the proposed wait does not
   depend on that, but its ceiling is reached if a signal is lost.
3. **The model child is a model.** It encodes three facts about `waitpid` and `kill` (0 while running, the pid
   once, ECHILD after). Where the kernel differs, only the X-H1 probe and the `claim_child` case see it. EINTR
   and a pid reused by a stranger are not modelled.
4. **Nothing stops the next case from replacing `time` or `os` again.** A SHAPE guard over the suite's text
   could refuse it; the six existing C cases would need an exemption each. Proposed as a filed item, not built.
5. **Stubs of this module's own functions stay** (`process_stamp`, `end_server`, `read_claim`). The watchdog's
   body calls none of them (`os.getppid`, `time.sleep`, `signal.pthread_kill`, `os._exit`); other threads were
   not enumerated.
6. **`reap_child`'s 2 s wait and `end_shards`' grace stay real time in the real-process cases.** They are no
   longer asserted against a clock; they still cost the seconds.

## Stop condition

The redesign has failed if a later round finds, in the cases over `reap_child`, `end_shards`, `end_run`, the
sweep or the deferral sites, a wall-clock ceiling, a fixed sleep standing for readiness, or a replaced `time`,
`os` or `signal`; or finds that `reap_child(pid)` behaves differently from `b49c0164`. Round 4 is past the round
cap (`docs/review-method.md` §0 Q4c): such a finding is FILED unless it is a BLOCKER.

## What was decided here that was not written down

- A case about what a function DECIDES drives a model; a case about what the kernel DOES starts a real process
  and asserts state only. `end_shards` already followed this; `reap_child` did not.
- A child is ready by construction (`preexec_fn`) or by a handshake (`_popen_ready`), never by a sleep. The
  file's own comment at `_wait_until` says it for waits (backlog #861); nothing said it for starts.
