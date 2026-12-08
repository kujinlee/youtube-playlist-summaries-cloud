Reviewed head: 7006e50c60230f4fa63fa08d1e0c7046ca944af0

# Backlog #848 — round 3, Claude half (adversarial code review of the r2 fold)

Subject: `git diff 790adb60 7006e50c` (the r2 fold), read against the whole change. Codex does not run this round
(alternation). Probes ran on this machine (macOS, Homebrew Python 3.14 and CommandLineTools Python 3.9) against
real `ps`; mutations ran in a scratch copy (`git archive 7006e50c scripts .claude/hooks .claude/settings.json`)
outside the repository.

## Findings

### M1 — MEDIUM · fix-induced · watch-heartbeat — `_runs_watchdog` accepts ANY program whose first operand is agent-watchdog.py (`tail -f`, `less`, `vim`, `cat`, `rm`)

`scripts/agent-watchdog.py:455-469`. The docstring says "the first word after the INTERPRETER that is not an
option", but nothing checks that `words[0]` is an interpreter: the code takes the first non-option word after
ANY first word.

Evidence (real processes, real `ps -ww -o pid=,uid=,command=`, then `watchdog_pids`):

| process started | `ps` command column | confirmed as a watchdog |
|---|---|---|
| `python3 -u …/agent-watchdog.py 30 --from-ledger` | `…/MacOS/Python -u …/agent-watchdog.py 30 --from-ledger` | True (correct) |
| `/usr/bin/python3 …/agent-watchdog.py 30` | `…/Python3.framework/…/MacOS/Python …/agent-watchdog.py 30` | True (correct) |
| `tail -f …/agent-watchdog.py` | `tail -f …/agent-watchdog.py` | **True** |

Pure calls: `_runs_watchdog("vim scripts/agent-watchdog.py")`, `"cat agent-watchdog.py"`, `"tail -f
scripts/agent-watchdog.py"`, `"rm -f agent-watchdog.py"`, `"sh scripts/agent-watchdog.py"` → all **True**
(`grep -n x scripts/agent-watchdog.py` → False only because `x` is the first operand).

Consequence: the r2 H1 claim in `check-idle-stop.py`'s bounds ("a reused pid … covers nothing") is false for a
crashed watchdog's still-fresh heartbeat (≤ BEAT_FRESH_S, 180 s) whose pid is reused by the same user's
`less/tail/vim/cat …agent-watchdog.py` — and an agent no longer needs to start a fake watchdog to forge cover:
a heartbeat naming the pid of its own `tail -f scripts/agent-watchdog.py` background job passes. Not a BLOCKER:
the natural path needs a pid reuse inside 180 s by a viewer of this exact file, and deliberate forgery is a
stated bound (`watchdog_pids` docstring). The self-test case at `:1705-1713` has no non-interpreter viewer
(`printf python3 …` is refused only because its first operand is `python3`).

Fix: when `words[0]` is not the script, require `os.path.basename(words[0])` to match an interpreter
(`re.fullmatch(r"[Pp]ython(\d+(\.\d+)*)?", …)` — covers `python3`, `python3.14` and macOS's framework `Python`),
else False. Add `tail -f scripts/agent-watchdog.py`, `less agent-watchdog.py` and `vim agent-watchdog.py` to the
`:1705` case as False, and a mutation that drops the interpreter check.

### M2 — MEDIUM · fix-induced · tests — two R2-H2 bound claims have no case that fails without them

The fold claims "the deadline is checked before each file and before `ps`, which gets only the time left"
(`fresh_watches` docstring, `:539-541`; `check-idle-stop.py` docstring: the heartbeat read "adds nothing to the
sum"). Breaking each in the scratch copy, both suites stay green (the one agent-watchdog failure is the scratch
copy's missing `docs/process-checklists.md`, present in the baseline too):

| mutation | agent-watchdog | check-idle-stop |
|---|---|---|
| drop the per-file `if spent(): return set()` in the `for n in sorted(names)` loop (`:563-564`) | 137/138 (baseline) — **SURVIVES** | 113/113 — **SURVIVES** |
| `left = PS_TIMEOUT_S` instead of `min(PS_TIMEOUT_S, deadline - clock())` (`:576`) | 137/138 — **SURVIVES** | 113/113 — **SURVIVES** |

The existing r2 H2 hook case (deadline already passed at the read) is caught by the `if not candidates or
spent()` after the loop, so it cannot see either. Impact on the bound is small (the `ps` overrun is ≤ 1 s:
4 + 1 DRAIN + 1 + 3 = 9 s < 10 s), so the HOOK bound still holds — but the docstring's "adds nothing to the sum"
is unwitnessed. Fix: (a) a `fresh_watches` case with a clock that crosses the deadline after the FIRST of two
valid beats, asserting set() and that the second file was never opened; (b) a case whose clock leaves 0.2 s and
whose `identify` records its `timeout` argument, asserting it is ≤ 0.2; add both as mutations.

### L1 — LOW · fix-induced · tests — the check-idle-stop stand-in watchdog leaks if the suite raises

`scripts/check-idle-stop.py:1260-1261` starts `watcher` (sleeps 300 s); it is killed only at `:1429-1430`, not in
a `finally`. Any exception between them leaves a 300-second orphan holding a fixture directory. agent-watchdog's
own stand-ins use `try/finally` (`:1673`, `:1691-1694`). Fix: wrap the body after `Popen` in `try/finally`.

### L2 — LOW · NOT fix-induced · hook-bounds — the walk's per-file deadline does not bound one directory's LISTING

`observe` (`:236-246`) checks the deadline per FILE, but `os.walk` lists a whole directory (scandir to the end)
before yielding it, so one directory with very many entries overruns the deadline by its listing time.
Inference, NOT measured. Fix if wanted: walk with an explicit `os.scandir` loop that checks the deadline per entry.

## Questions in the brief, answered

1. Identity. False positives: M1. Real watchdogs rejected (block once, never allow; documented except `-m`):
   path with a space (probed: False), a symlink not named agent-watchdog.py (`aw.py`, probed: False),
   `python3 -X utf8` (probed: False), `python3 -m …` (pure: False). `python3 -u` and the CLT `/usr/bin/python3`
   framework path are accepted (probed). `ps` missing, timed out or odd output → `set()` (code `:481-490`,
   `_confirmed_pids` digit/uid/arity checks) → nothing covered → blocks once; no exception escapes (`_unwatched`
   catches anything from `beats`).
2. Bounds. Deadline `started + LEDGER_BUDGET_S` (4 s) is shared by the ledger pass and `fresh_watches`
   (`check-idle-stop.py` `beats` passes it — mutation `hook_beats_nodeadline` is killed). Heartbeat scan ≤ 256
   entries via `d_type` (no stat, no open); reads are O_NONBLOCK|O_NOFOLLOW, regular-only, ≤ 64 KiB; `ps`
   ≤ min(1 s, left). Worst case as coded: 4 s + 1 s DRAIN + ≤ 0 s (ps inside the deadline) + 3 s gh ≈ 8 s plus
   interpreter start, under 10 s; if M2's `min` regressed silently, 9 s. A FIFO in a walked worktree is
   `lstat`ed, never opened; a FIFO/symlink/dir named `<pid>.json` in the beat dir is skipped (killed mutations).
   Residual: L2, and a `ps` in uninterruptible sleep (subprocess.run waits after kill) — the same class as
   `git status`, pre-existing.
3. Cases fail for their claimed reason — 18 mutations, 16 killed by the case that names them (table below), 2
   survivors (M2).
4. NOT WATCHABLE blocks once per stop attempt (the continuation passes), every turn until `--set-worktree`,
   `--done`, or the agent stops being live — by design. It fires only for an entry with no worktree whose id
   equals a live agent's name/teammate id; in the real ledger (17 lines) no worktree-less id equals any live
   agent name in this session, so it does not fire there. The problem-path command excludes blind entries.
5. Exit codes: no new ones. Docstring counts: 138 and 113 match the runs. Stale claim: "adds nothing to the sum"
   rests on M2's unwitnessed `min`.

## Mutations (scratch copy; baseline agent-watchdog 137/138 because `docs/` is absent there, check-idle-stop 113/113)

| mutation | killed by |
|---|---|
| `_runs_watchdog` → True | 4 agent-watchdog cases + check-idle-stop "r2 H1 main" |
| drop the uid check | `_confirmed_pids` case |
| drop the future-skew bound | 2 + 2 cases |
| drop the BEAT_MAX_FILES break | the scan-cap case |
| drop O_NONBLOCK/O_NOFOLLOW | the FIFO case |
| drop `is_file(follow_symlinks=False)` | the scan-filter case |
| drop the fstat S_ISREG check | the FIFO-holding-a-beat case |
| drop the BEAT_MAX_BYTES refusal | the large-beat case |
| drop the walk's per-file deadline | 2 cases |
| drop R2-M2 re-watch | the M2 probe |
| drop NOT WATCHABLE | 3 + 1 cases |
| hook passes no agents | M1 hook case |
| `_unwatched` without `not b[1]` | the realpath('') case |
| hook `fresh_watches` without the deadline | the r2 H2 hook case |
| `agent_names` reads only the raw id | M1 hook case |
| drop `--self-test` refusal | 3 cases |
| drop the per-file `spent()` in `fresh_watches` | **SURVIVES** (M2) |
| `ps` gets PS_TIMEOUT_S, not the time left | **SURVIVES** (M2) |

## Commands

| command | rc |
|---|---|
| `python3 scripts/agent-watchdog.py --self-test` | 0 (138/138) |
| `python3 scripts/check-idle-stop.py --self-test` | 0 (113/113) |

NOT RUN: the mutation manifests through `check-plan-code.py --mutate` (I ran my own 18 by hand instead); any
Linux `ps`; L2's large-directory overrun (not measured); the hook end to end from `.claude/hooks/` with a real
Stop payload.

Counts: BLOCKER 0, HIGH 0, MEDIUM 2, LOW 2. M1 is fix-induced in watch-heartbeat — by the brief's rule, that is
the one more fix-induced finding in that component.

VERDICT: NOT CONVERGED
