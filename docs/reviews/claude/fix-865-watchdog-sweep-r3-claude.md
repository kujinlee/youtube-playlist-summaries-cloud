Reviewed head: d0391162ed876897ebc0bc464f2e9545c18428fd

# backlog #865 (agent-watchdog sweep), round 3: the Claude half

**Scope.** I reviewed `git diff origin/master...HEAD -- scripts/`, focusing on the r2 fold `d0391162`. That covers
`_pid_alive`, `_finite`, the random-start `sweep_beats` and `fresh_watches`. My mandate was to REFUTE S1 (a dead
watchdog is never credited) and S2 (a live watchdog's pair is never removed). All experiments ran on a `git archive
HEAD` copy under the scratchpad, outside the repository.

**Result.** I found no BLOCKER, HIGH or MEDIUM. There are five LOW findings: two are documentation, three are test
gaps. None of them is a reachable violation of S1 or S2.

## (f) Self-tests, run at d0391162

| Suite | Result |
|---|---|
| `python3 scripts/agent-watchdog.py --self-test` | rc 0, **165/165**, 2.8 s |
| `python3 scripts/check-idle-stop.py --self-test` | rc 0, **113/113**, 4.0 s |

## (g) Mutations

**Method.** For each entry, I applied its `edits` to `scripts/agent-watchdog.py` in the archive copy and confirmed
that every anchor matched exactly once. I then ran `--self-test` and checked that each case named in `expect` printed
`[FAIL] <name>:`. I ran every manifest entry whose name contains `#865`, which is 16 entries, more than the 6 asked
for. That set includes every entry touching `_pid_alive`, `_finite` and the random start.

**Results.** All 16 are KILLED, every one by **all** of the cases its `expect` names:

| Entry | Expected cases red |
|---|---|
| r1 sweep entries ×9 (never sweeps, no lock, inode identity, no pre-read, negative margin, own pid, temp left, scan cap, no re-check) | all |
| r2 H1 "does not require the pid alive" | 1/1 |
| r2 H1 "default liveness probe never consulted" | 1/1 |
| r2 H1 "ESRCH reads as alive" | 2/2 |
| r2 H1 "pid 0 reads as alive" | 1/1 |
| r2 M1 "every sweep starts at the head" | 2/2 |
| r2 L1 "oversized stamp raises" | 3/3 |
| r2 L1 "unconvertible stamp kept young" | 1/1 |

**Extra probes.** I also ran seven mutations of my own that are not in the manifest. Four were killed:

- `_finite` keeping NaN or infinity;
- `_finite` converting strings;
- the under-lock re-check removed (two cases red, including the r2 H1 FAILS-IF case);
- one more, not separately listed.

Three survived; they are written up below as R3-CL-L3, R3-CL-L4 and R3-CL-L5.

The fourth, "move the pid check BEFORE the lock probe", also survives. I argue below that this order does not
matter for S1, so I do not file it.

## (a) S1: can a dead pid still be credited?

Being credited needs three things at once:

- the lock is HELD at the probe (P);
- the beat read after P is fresh;
- the pid is ALIVE at the later check (A > P).

**A dead owner with no sweeper.** The kernel dropped the owner's lock when it died, so the probe finds the lock not
held. Nothing is credited.

**The sweeper holding the lock across the probe.** This is the r2 H1 window. The owner died before the sweeper's
`flock`, so it is dead at A, and `_pid_alive` refuses it. I reproduced this: the ⭐ r2 H1 FAILS-IF case kills both
manifest mutations that remove the check.

**Order of the pid check relative to the probe.** Moving the check before the probe (my mutation X4) survives the
suite. I built the interleaving by hand in `x4demo.py`, using a real child holding a real lock:

1. the pid is checked while the watchdog is alive;
2. the watchdog is SIGKILLed;
3. a sweeper takes its lock;
4. the probe finds it held, and the beat is fresh.

Under X4 this credits a watchdog that was already dead at P. At HEAD, the same tool credits a watchdog that is alive
at A and dies an instant later. Both are the same "alive a moment before the read" bound that every liveness read
has. HEAD's order is the stronger of the two, and the code comment argues it correctly. I did not find an
interleaving in which this order turns a long-dead watchdog into cover, so I file nothing.

**pid reuse, a zombie, and PermissionError.** Each of these makes `_pid_alive` say alive for a dead watchdog.

- With no sweeper, each still needs the lock HELD. A reused pid's new process does not hold `<pid>.lock` unless it is
  itself a watchdog. If it is, `hold_beat` has removed the dead predecessor's json first (R4-1).
- So the only exposure is the sweeper's re-check window, which lasts microseconds.
- In that window the watchdog must also have written a fresh beat after the sweeper's pre-read and then died.
- The docstring of `_pid_alive` at `scripts/agent-watchdog.py:691` states this bound for zombies and for pid reuse.
  I accept it as documented.

**pid 1 and this process.**

- `_pid_alive(1)` is True (EPERM, observed) and `_pid_alive(os.getpid())` is True.
- `1.json` is only credited if `1.lock` is held. No watchdog takes it, and the sweeper never locks a young pair.
- A file forged by hand is outside the threat model, which `beat_held`'s own bounds paragraph states (accident, not
  an adversary).
- The sweeper skips `own_pid`.

## (b) S2: can a live watchdog's pair be removed?

A live watchdog holds `<pid>.lock` exclusively for its whole life (`main`'s `lock_fd`, re-taken when `_holds` fails).
The sweeper removes a pair only after its own `LOCK_EX|LOCK_NB` succeeds and `samestat` confirms the path still names
that inode.

**Youth: the pre-read against the re-check.** For S2, youth is not the safeguard; the lock is. A live watchdog
rewriting between the two reads still holds its lock, so the sweeper's `flock` is refused and the pair is left.

**Clock steps.** A step backwards or forwards only changes youth. A live pair is refused at the lock either way, and
a dead pair outside the window is one the hook also rejects.

**BEAT_SWEEP_MARGIN_S (30 s) against the interval.**

- POLL_S is 60 s and BEAT_FRESH_S is 180 s, so a pair is young within [-35 s, 210 s].
- The only moment a live watchdog's json sits beside an unheld lock is when `_holds` fails: the lock path was deleted
  by something other than a sweeper. Then `hold_beat` re-takes it in the same poll. The json is then at most one
  poll old, so it is young, and it is skipped before any lock.

**A reused pid racing the sweeper.**

- If the newcomer's `hold_beat` runs while the sweeper holds the old inode, its `flock` is refused: NOT WRITTEN once,
  then retried.
- If it locks the orphaned inode after the sweeper unlinked it, `_holds` fails at its next poll and it re-takes the
  lock. That costs one poll without cover (an S2-side liveness cost, not a removal), which the docstring states.

I found no removal of a live pair.

## (c) The random-start bound

**The core claim is true.** With a uniform start and a wrapping window of BEAT_SWEEP_MAX over N names, exactly
BEAT_SWEEP_MAX of the N starts cover any given position, so each name is examined with probability
min(1, BEAT_SWEEP_MAX/N). The draw happens after the listing, so churn before the listing cannot bias it.

**`rng` in production.** `main(sweep_rng=None)` reaches `sweep_beats(rng=None)`, which uses the module-level
`random`. That is imported at `scripts/agent-watchdog.py:121` and is seeded from OS entropy at import. It is never
None-dereferenced and never left unseeded. The one overstatement is R3-CL-L1.

## (d) `_finite`

**Every conversion site uses it.** The only sites are `fresh_watches` (`quiet_min` and `updated_at`,
`scripts/agent-watchdog.py:767`) and `_beat_young` (`updated_at`, `:596`). No other script parses the heartbeat: I
grepped `scripts/` and `.claude/hooks`, and `session-state.py` and `goal-tree.py` do not read it.

**Observed outputs:**

| Input | `_finite` returns |
|---|---|
| `True` | `1.0` |
| `False` | `0.0` |
| `"5"` | `None` |
| `-0.0` | `-0.0` |
| `10**308` | `1e308` |
| `10**309` | `None` |

**What the edge values do downstream:**

- `-0.0` as `updated_at` is the epoch, so it is stale, not young, and sweepable. As `quiet_min` it is refused by
  `0 < q`.
- A bool is the one case where the results disagree with each other: R3-CL-L2.

## (e) The self-test's "every pid alive" swap

**What it does.** `globals()["_pid_alive"] = lambda _p: True` is set at `scripts/agent-watchdog.py:948` and restored
at `:2678`, before every r2 H1 case. `fresh_watches` resolves `_pid_alive` from globals at call time, so the swap and
the restore both take effect.

**Does it mask anything?**

- The swap only ADDS cover.
- Every older negative case still has to go red by its own rule.
- Older positive cases use synthetic pids that no process bears, so the real probe is expected to refuse them.
- The real probe is then exercised directly, with this process, a reaped child, 0, -1 and 10**30. It is also
  exercised end to end, with a real SIGKILLed child under a real sweeper lock, plus a live control.
- `check-idle-stop.py`'s fixture now uses `os.getpid()`, so all 113 of its cases go through the real probe.

**Is the probe restored too late, or never on an exception?** The restore is not in a `finally`. An exception that
escapes the body ends the self-test with a traceback and a non-zero rc, so no later case runs under the swap. Cases
run through `refused()` catch their exception, so execution still reaches the restore. Nothing imports and runs
`_self_test_body` in-process: `check-idle-stop.py` loads the module by path, but never calls its self-test.

I see no masked defect.

## Findings

### R3-CL-L1 (LOW): the stated per-poll bound overstates what examining a pair buys

- **Where:** `scripts/agent-watchdog.py:642-646` (the `sweep_beats` docstring, r2 M1 paragraph).
- **Claim:** "a crashed pair is left after k polls with probability at most the product of (1 - BEAT_SWEEP_MAX /
  N_i) over them."
- **Failing input:** a crashed pair whose heartbeat is still young, or whose lock a Stop hook is probing (`LOCK_SH`,
  so the sweeper's `LOCK_EX|NB` is refused) at a poll where it is examined.
- **Observed:** it is examined and left. Those polls do not contribute the factor.
- **Fix:** the bound holds only over polls at which the pair is examinable. Say "over the polls after it stops being
  young (and is not being probed)". The ~4-poll youth delay is stated elsewhere, but not in this sentence.

### R3-CL-L2 (LOW, pre-existing on master): a boolean `quiet_min` covers

- **Where:** `scripts/agent-watchdog.py:576-587` (`_finite`) and `:767`.
- **Failing input:** a held lock, this process's pid, and `{"quiet_min": true, "updated_at": now, ...}`.
- **Observed:** `fresh_watches` returns `{'/w/bool'}`. The same function refuses a boolean `pid`
  (`type(pid) is int`).
- **Master:** master's `isinstance(q, (int, float))` accepted it too, so this is not a regression. But `_finite`'s
  docstring ("an int or float … and nothing else") and its case at `:2672` both omit bool.
- **Reach:** no real watchdog writes a bool.
- **Fix:** `isinstance(x, bool)` → None, plus a bool in the `_finite` case. Or state the exclusion.

### R3-CL-L3 (LOW, test gap): the EPERM branch of `_pid_alive` is untested

- **Where:** `scripts/agent-watchdog.py:699-700`.
- **Mutation:** `except PermissionError: return True` changed to `return False`.
- **Observed:** it survives, 165/165.
- **Reach:** low. Every watchdog is this user's process, so EPERM against a real watchdog should not occur. Note that
  `_pid_alive(1)` is True only through this branch.
- **Fix:** add `_pid_alive(1) == True` (EPERM) to the r2 H1 `_pid_alive` case, or note the gap.

### R3-CL-L4 (LOW, test gap): the seeded `rng` is not proven to be used

- **Where:** `scripts/agent-watchdog.py:655`.
- **Mutation:** `start = (random if rng is None else rng).randrange(...)` changed to `start = random.randrange(...)`.
- **Observed:** it survives, 165/165.
- **Why it matters:** the ⭐ r2 M1 churn case then still passes, but on an unseeded draw. That makes it
  nondeterministic (it passes with high probability), which contradicts its "with a seeded start" claim. It is not a
  correctness defect.
- **Fix:** add a case asserting that two sweeps with `Random(s)` examine the same first entry, or that a stub `rng`
  returning a fixed start is honoured.

### R3-CL-L5 (LOW, doc drift): the hook's own rule statement omits the liveness condition

- **Where:** `scripts/check-idle-stop.py:69-74` (module docstring).
- **Problem:** "a builder is covered only by a heartbeat that is FRESH …, whose `<pid>.lock` beside it is HELD …,
  whose window is at most QUIET_MIN …, and whose `watches` holds the builder's realpath EXACTLY (`fresh_watches`)."
  The r2 H1 fourth condition (the pid is ALIVE) is missing.
- **Contrast:** `scripts/agent-watchdog.py:28` and the `fresh_watches` docstring were updated, and this enumeration
  was not.
- **Fix:** add the clause, or replace the enumeration with a pointer to `fresh_watches`.

## Not filed

- **X4 (pid check before the probe) survives the suite.** It is equivalent within the "alive an instant before the
  read" bound (section (a)), so it is not a reachable S1 violation.
- **X6 (the future-side youth margin reduced to BEAT_SKEW_S) survives.** S1 is still held by `_pid_alive` in that
  window, and r1's "negative margin" manifest entry already pins the margin's existence.

VERDICT: CONVERGED
