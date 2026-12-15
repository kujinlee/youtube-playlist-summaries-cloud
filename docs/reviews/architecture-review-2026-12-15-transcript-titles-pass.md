# Architecture review (Phase 6) — what bounds a title pass on the transcript page (backlog #967 plan)

Convened 2026-12-15 by round 3 of `plan-967-titles`
(`docs/reviews/coordinator/plan-967-titles-r3-coordinator.md`): rounds 2 and 3 each carry findings caused by the
fold before them, in the component `titles-plan-bound`. Subject: Tasks 2, 3 and 4 of
`docs/superpowers/plans/2026-12-15-transcript-titles.md` at `26bf558f0`. Nothing was implemented here and the plan
is not edited; this document names the change and the fold makes it. No ADR is reopened (none decides this subject;
`CONTEXT.md` has no term for it).

## Verdict — REDESIGN: a title pass is ONE child process, and the server never calls the model

Today the plan runs the pass INSIDE the server: six worker threads share a queue, a cache and a set of live calls
with the build that started them, and a pass that hits its limit walks away from threads that are still running.
Every fold since round 1 added a guard on memory those abandoned threads can still touch.

The redesign removes the sharing instead of guarding it:

1. **The pass is a process.** `Refresh titles` (and the command line) start ONE child, `transcript_browser.py
   --title-pass`, in its own process group. The parent reads the child's one-line report for at most the pass
   limit and then ends the child's group, whatever happened. A pass cannot be "abandoned while its threads run":
   ending it ends everything it owns.
2. **Inside the child, one thread owns the state.** The queue, the counts, the cache and every save belong to the
   child's main thread. A call thread runs one call and returns a value; it holds no lock and sees no flag.
3. **One pass at a time is one writer.** The child holds a lock on the cache directory for its whole life. A
   second pass finds it held, reports `busy` and starts no call. The cache then has one writer, so no merge.
4. **`build` only reads the cache.** `build` loses its `title_rounds` argument. A page load cannot start a call
   because no path from `page_response` reaches code that can.

Measured in a scratch prototype (fixture text, a fake binary, no model call): 8 of 8 cases green alone, and 24 of
24 suite runs green under load (6 at once twice, 12 at once once, on 12 cores) — the load under which round 3
measured the plan's cases 3.15 and 3.18 red 6 times of 6.

⚠ One claim made while convening this review was REFUTED by measurement and is corrected here: a single
`killpg` does NOT end a group whose threads are launching children. See *The kill, measured*.

## The class

Each fold answered a true finding by adding a guard on shared memory; the next round found what the guard missed.

| Round | Finding | What the fold added |
|---|---|---|
| 1 | Codex 2: the joins had no deadline; a pass trusted every call to return | a pass limit with timed joins, a `closed` flag, a `running` set, `LIVE` + `LIVE_LOCK`, `kill_live`, a locked re-read-and-merge save, retention by `seen` |
| 2 | Codex 1: a save under the pass lock blocks the limit · Codex 2: `seen` stamped only at titling saves, and a stale writer overwrote a newer `seen` · Codex 3: a call launched before it was registered outlives its pass | a copy of the cache taken outside the lock, a polled save wait of 5 s, a per-pass `shut` Event carried in a thread-local, a check before and after `Popen`, `seen` stamped on every build, a monotonic `seen` merge |
| 3 | Claude M1, L1, L3, L4, L5 (all fix-caused) and L2 | nothing — the coordinator convened this review |

The round-2 fixes are fix-caused by round 1's fold, and five of round 3's six by round 2's. That is the arming
condition (`docs/review-method.md` → *The arming condition — full account*), and one more guard would be a third
turn of the same route.

**What all of them guard.** Counted in the plan's code (Task 2 `call_model`/`kill_live`, Task 3 `title_sections`,
Task 4 `save_titles`/`title_all`), the pass's bound and its cache use 18 mechanisms:

| # | Mechanism | Exists because |
|---|---|---|
| 1 | six worker threads that pop a shared queue | speed |
| 2 | the pass `lock` | threads share the queue, counts and cache |
| 3 | the `closed` flag | a thread can outlive its pass |
| 4 | the `running` set and the "abandoned" marking | same |
| 5 | timed joins against `TITLE_PASS_LIMIT` | a thread cannot be killed |
| 6 | the per-pass `shut` Event | a thread can launch after its pass ended |
| 7 | `PASS_LOCAL`, a thread-local | to hand 6 to `call_model` |
| 8 | `LIVE` + `LIVE_LOCK` | the pass must find its calls to kill them |
| 9 | the `shut` check before `Popen` | 6 |
| 10 | the `late` check after `Popen` | 6 and 8 race |
| 11 | `kill_live` | 5 leaves calls running |
| 12 | `on_new` given a COPY made outside the lock | a save under 2 blocks 5 |
| 13 | the `count` lock and unsaved counter | saves start from threads |
| 14 | the polled save wait, `TITLE_SAVE_WAIT` | another writer's lock would block 5 |
| 15 | the sum 140 + 5 + 60 ≤ 240, with `TITLE_BUILD_ROOM` not enforced | the pass runs under the build lock |
| 16 | `seen` stamped on every build, so a page load writes the cache | retention by viewing |
| 17 | the monotonic `seen` merge | 16 gives many writers |
| 18 | the directory lock + re-read-and-merge | many writers |

Thirteen of the eighteen (2–4, 6–10, 12–14, 17, 18) exist only because a pass shares memory or a file with
something that outlives or overlaps it. They hold eight shared mutable objects: the pass lock, `closed`, `running`,
the `shut` Event, the thread-local, `LIVE`, `LIVE_LOCK`, the `count` lock.

**Why the 240 s matters at all.** `BUILD_WAIT = 240` in `scripts/transcript_browser.py` is how long a FIRST page
load waits for a build already running; a load with a page on disk serves the file and waits for nothing. The pass
is coupled to it only because the plan runs titling inside `build`, under the build `LOCK`.

## The candidates, measured

| | A — keep, add the round-3 guards | B — in-process, one call at a time | C — command line only | D — detached pass, the press returns at once | **P — the pass is a child process** |
|---|---|---|---|---|---|
| Mechanisms for the bound and the cache | 18 + at least 3 (a case for the pre-launch check, a guarded `on_new`, a parsed `seen`) | 9 | 7 | 8 + a way to show titles that arrive later | **7** |
| Shared mutable objects between threads | 8 | 1 (`LIVE`, for the kill) | 0 | 0 | **0** |
| Writers of the cache file | every build and every pass | every build and every pass | one | one | **one** |
| A page load can write or wait on the cache | yes (L4) | yes | no | no | **no** |
| The build trusts a call to return | no (5 mechanisms) | YES — round 1 Codex 2 returns | n/a | no | **no** |
| Titles for 60 sections | about 30 s (plan estimate, not measured) | 60 × 2.9 s = 174 s computed from the plan's one measured call; about 31 fit a 90 s deadline | about 30 s | about 30 s | about 30 s + one extra read of the archive, 3.6 s measured in the plan for 7 days |
| Keeps "press once, the page comes back titled" | yes | yes, six times slower | NO — the button no longer titles | NO — a second press (up to 60 more calls), or a pass that rewrites the page | **yes** |
| Round-3 findings removed in kind | 0 of 6 (each patched) | 3 (M1, L1, L5) | 6 | 5 or 6 | **5, and L5 folded in one case** |
| Needs the owner | no | yes (speed) | yes | yes | **no** |

P's seven: (1) the child in its own group, ended by the parent; (2) the parent's bounded read of the report — the
limit; (3) the lock held for the child's life; (4) a thread pool whose threads return a value; (5) the per-call
timeout, which kills that call; (6) a save every few titles and at the end, by the main thread, by atomic replace;
(7) the retention stamp, written by the child only. The spend bounds (`TITLE_CALLS`, the deadline to START a call,
the fail-stop) are kept by every candidate and counted by none.

- **A** is refuted by rounds 2 and 3 themselves.
- **B** removes the threads but not the trust: a build that calls the model on its own thread hangs when a call
  hangs past its timeout's kill, which is round 1's finding. It also changes what the owner gets (speed).
- **C** is the smallest design and is the RETREAT (see *Stop condition*). It changes what was asked for.
- **D** has the strongest "never hangs", but the titles are not there when the press returns. Each way to show
  them later is a new shared thing: a second press that spends again, or a pass that rewrites the page (two
  writers of the page, and a pass begun for 7 days overwriting a page since rebuilt for 30).
- **P** keeps the press exactly as the owner approved it and removes the sharing.

**Size, for scale only.** The plan's blocks for this (`call_model`, `_kill_group`, `kill_live`, `title_sections`,
`save_titles`, `title_all`) are about 245 lines. The prototype's equivalents are 122 lines; it has no retention
stamp, no opt-in check and a simpler report, so the honest comparison is "roughly half", not that ratio.

### The kill, measured

Darwin 25.5.0, Python 3.14.4, 12 cores. A fake pass: six threads that do nothing but launch `/bin/sleep`.

| How the parent ends the group | Runs | Children left alive |
|---|---|---|
| ONE `killpg(SIGKILL)` | 300 | 26 (and 29 or 30 in an earlier run of 300 whose count included one or two rows of the measuring shell) |
| `killpg` repeated until it raises (`ESRCH`, or `EPERM` — what macOS returns when only zombies are left) | 600 | 0 |
| the same, and the group must then read empty for 0.25 s | 500 | 0; a member appearing after the group read empty: 0 times |

So about 9% of single kills left a child: a child being forked while the kill walks the group is not yet in it.
The repeat needed a second kill in 28 of 500 and 37 of 600 runs, never a third. Zero in 1,100 bounds the miss rate
below about 0.3% at 95%, for this machine and this load; it is not a proof.

Two things follow, and both go into the fold:

1. `end_pass` kills **until the group reads empty**, bounded by `KILL_DRAIN`, BEFORE the child is reaped (while
   the child is unreaped its pid cannot be reused, so the group id still names this pass).
2. The kill at the limit should never meet a launch on correct code: the child's main thread starts no call after
   `TITLE_DEADLINE` (90 s) and the parent's limit is `TITLE_PASS_LIMIT` (140 s) or later. The race needs a child
   that is both hung and still launching. That separation is by TIME, in one thread's loop — not by a flag.

For comparison, the plan's own answer to this race (the `late` check after `Popen`) is deterministic in user space
where the group kill is statistical. P gives that up and gets back the fact that nothing else is shared.

## The exact change

Shapes, not final code; the fold writes it and review reads it. Names follow the plan's.

**Task 2 — the one call.** `call_model` loses `PASS_LOCAL`, `LIVE`, `LIVE_LOCK`, both `shut` checks,
`start_new_session=True` and `kill_live`. It launches the call in the CHILD'S group, waits `TITLE_CALL_TIMEOUT`,
and on a timeout kills that pid and drains for `KILL_DRAIN`. What a killed call left behind dies with the group.
The suite-binary guard stays.

**Task 3 — the pass.** `title_sections` keeps its signature's spend bounds and its report. Its body becomes one
loop on the calling thread:

```python
with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
    while True:
        while queue and len(flying) < workers:
            why = stop_reason()          # calls, failures, deadline — read by THIS thread only
            if why:
                stop = stop or why
                break
            key = queue.pop(0); started += 1
            flying[ex.submit(call, prompts[key])] = key
        if not flying:
            break
        done, _ = concurrent.futures.wait(flying, return_when=concurrent.futures.FIRST_COMPLETED)
        for f in done:                   # results, failures, cache writes and on_new: THIS thread only
            ...
```

No `lock`, `closed`, `running`, `shut`, timed join, `limit` or "abandoned" state. `on_new` is called by the main
thread with the cache itself.

**Task 4 — who runs it.**

- `--title-pass <out> --days N`: refuses unless it leads its own process group and `titles.on` is present; takes
  `flock(LOCK_EX | LOCK_NB)` on the cache directory and keeps it until exit (busy → prints `{"busy": true}`, rc 0,
  no call); loads sections and the cache; runs `title_sections`; saves every `TITLE_SAVE_EVERY` and at the end
  with `write_private`; prints ONE line of JSON: the counts, the stop reason and `failed` as key → a reason from
  a fixed list (never section text).
- `run_pass(out, days) -> dict` in the parent: `Popen(..., start_new_session=True)`, read stdout until EOF or
  `TITLE_PASS_LIMIT + margin`, then `end_pass` in a `finally`. Returns the report, or `{"limit": True}`, or
  `{"broken": rc}`. A save error in the child is a nonzero exit, so it reaches the page as `broken`.
- `refresh_response`: when titling is on, `run_pass` FIRST and OUTSIDE the build `LOCK`; a `busy` report answers
  409 as a build in flight does today; then `build(days)` as today, and the page shows the report (Decision 8's
  four states are unchanged; a failed key shows its reason from the report).
- `build(days, out, projects)`: back to today's signature. It calls `load_titles` and nothing else of Task 4.
- `main --title-rounds N`: `run_pass` N times, then one `build`.
- `save_titles` loses the lock, the polled wait, the merge and its `bool`. `title_all` and `TITLE_SAVE_WAIT`,
  `TITLE_BUILD_ROOM` and the 240 s sum are deleted. `TITLE_PASS_LIMIT` stays as the parent's bound.

**Retention without `seen`.** An entry records `last`: the newest START time of a section in the pass's window
that carries the key, in UTC, written only by the child. `load_titles` parses it with
`datetime.fromisoformat` and drops an entry whose `last` does not parse to an aware time. The child drops entries
whose `last` is older than `MAX_DAYS` plus one day, compared as datetimes. Nothing is stamped by viewing, so a
page load writes nothing. Bound: a key shown only through an identical newer section that no pass has loaded can
be pruned and titled again — one call.

**The suite.** A Python fake cannot cross the process boundary, so cases that drive `run_pass` pass a fake
EXECUTABLE by absolute path (the plan's suite-binary guard already refuses the real one inside a suite).
`title_sections` stays testable in-process with a fake `call`, as now.

### Cases

Removed or replaced (9 of the plan's): 3.12 (the 240 s sum), 3.14 (abandon at the limit), 3.15 (kill at pass
end), 3.17 (a blocking `on_new`), 3.18 (a late launch), 4.7 (merge), 4.8 (lock wait), 4.16 (bounded save wait),
4.17 (a page load stamps `seen`). 4.6 changes its field.

In their place, each run green in the prototype unless marked:

| Case | Asserts | Waits for |
|---|---|---|
| P1 | a pass titles 12 sections and saves 12 | the report |
| P2 | a second pass over the same sections starts no call | the report |
| P3 | while a pass runs, a second on the same cache reports `busy` and starts NO fake (a marker directory stays empty) | the first pass's group having 2+ members |
| P4 | ending a pass whose calls hang leaves no live member of its group | the group emptying |
| P5 | after that, the next pass is not `busy` — the lock died with the process | the report |
| P6 | a call's own child dies with the group | the group reaching 3+ members, then emptying |
| P7 | a pass that never ends is ended at the limit and reports `limit` | the limit |
| P8 | a call past its timeout fails, the fail-stop holds, and what it left (9 or 10 live processes, measured) is gone after the end | EOF, then the group emptying |
| P9 (not prototyped) | a save that raises in the child reaches the page as a failed pass, not a silent stop | the report |
| P10 (not prototyped) | a page load with titling on leaves the cache file's bytes and mtime unchanged | — |
| P11 (not prototyped) | `last` in a non-UTC or unparsable form is refused at load; the prune compares times, with two entries whose string order and time order differ | — |

Every wait is for an EVENT observed by the PARENT about the group it launched (`ps` by group id, EOF, the
report), with a far cap. None reads a file the child must have written by a deadline, which is what made 3.15
and 3.18 red under load.

The count of cases stays about level (9 out, 11 in). The mutation pin (the plan's 44 + 7 + 8 + 14 + 19 + 9 = 101)
must be re-derived by the fold for Tasks 2, 3 and 4; this review did not write mutations.

## The six round-3 findings

| Finding | Under P |
|---|---|
| **M1** — cases 3.15 and 3.18 red on correct code under load | REMOVED IN KIND. The cases that replace them (P4, P6, P8) assert on the group the parent launched and wait for events; 24 of 24 suite runs green at 6 and 12 at once. |
| **L1** — the pre-launch `shut` check has no case | REMOVED. There is no `shut` flag and no check to cover. |
| **L2** — two processes titling at once send the same sections twice | REMOVED. The lifetime lock makes a second pass report `busy` before it loads anything (P3). |
| **L3** — `seen` compared as strings with a local offset; any string accepted | REMOVED with `seen`. Its successor `last` is UTC, parsed, and refused when unparsable (P11) — that part is a FOLD, since the defect could be rebuilt in the new field. |
| **L4** — a page load writes the cache and can wait 5 s on its lock | REMOVED. Only the child writes; `build` reads (P10). |
| **L5** — a save raising in `on_new` kills a worker thread silently | FOLDED, one case. Saves run on the child's main thread, so the error ends the child with a nonzero exit and the parent reports a broken pass (P9). |

## Bounds that remain, to be stated in the plan

1. **A process that leaves the group is not killed** (`setsid`, `setpgid`) — the bound this repository already
   states for its hooks. Whether the real `claude` binary does this is NOT verified here; see *Not verified*.
2. **The group kill is statistical against a launch in flight** — 0 of 1,100 with the repeat, about 9% without.
   A survivor is one call that runs to its own end, uncounted.
3. **A press reads the archive twice** (the child, then the build): about 3.6 s more for 7 days by the plan's
   measurement; not measured for 30.
4. **The lock is advisory and local**: a second pass started against a different cache directory is a different
   pass. A network file system is out of scope.
5. **A hung child holds the lock until the parent's limit**, about 140 s, during which a press answers `busy`.
6. **If the SERVER dies mid-pass**, the child is not ended by anyone; it finishes on its own bounds (60 calls,
   the 90 s deadline, 45 s per call) and releases the lock at exit.

## Stop condition

1. The fold applies this document to Tasks 2, 3 and 4 and re-derives the cases and the mutation pin.
2. ONE review round reads the fold (the round cap applies: `docs/review-method.md` §0 Q4c).
3. **Pre-fixed retreat.** If that round carries a finding in `titles-plan-bound` caused by this redesign — a new
   guard needed on something shared between the parent and the child, or a case that is red on correct code under
   load — the route is not retried. The plan falls back to **candidate C**: the button rebuilds and never titles;
   titling runs only from `--title-rounds`. That changes what the owner asked for, so it goes to the owner as an
   ask at that point, not before.
4. This review FAILS if, after the fold, any of these can be observed: `build` or `page_response` reaching a
   function that can start a call; a `threading.Lock`, `Event` or thread-local in the pass's code; two writers of
   the cache file; a case in Tasks 2–4 whose wait is a duration.

## Not written down until now

1. **A section's key is stable only while the window does not cut it.** `load` drops each RECORD older than the
   window's start, so a section that straddles the cut has less text, a different key and a new call as the
   window moves or `days` changes. The plan says an unchanged section keeps its key; it does not say this.
2. **`BUILD_WAIT` binds only a first page load with no page on disk.** The plan's bound arithmetic read as if
   every load waited.
3. **`kill_live` kills EVERY call in `LIVE`, a registry shared by all passes in the process, not only its own
   pass's calls** — its `shut` Event is per pass, its kill is not. Harmless only while the build lock allows one
   pass at a time; the plan does not say it relies on that.
4. **The suite's fake titler is an in-process function.** Any design with a process boundary needs a fake
   executable and a guard at the boundary; nobody had decided that because nobody had needed it.
5. **"Never hangs" was being met by abandoning threads, not by ending work.** The plan never said that a pass at
   its limit leaves threads alive inside the server for the life of their calls.
6. **A page load was allowed to write.** Round 2's fold made every build stamp `seen`; "a GET never spends" was
   kept, but "a GET changes nothing" was given up without being stated.
7. **On macOS one `killpg` is not enough against a process that is forking** — measured above. The repository's
   other group kills (`run_in_group` in `scripts/explainer-serve.py`) were not examined against this.

## Not verified

- **No real model call was made and no real transcript was read.** Every measurement used fixture text and a fake
  binary.
- **Whether the `claude` binary stays in the child's process group.** FAILS IF, during Task 6's live gate,
  `ps -o pgid=` of a running call differs from the pass child's pid. If it does, bound 1 is the whole design's
  hole and the call must be tracked by pid as well.
- **Six real calls at once** — the plan's own NOT MEASURED stands.
- **The cost of a 30-day read**, and so bound 3 at 30 days.
- **Linux.** Every measurement is Darwin; `killpg` on a zombie-only group returns `ESRCH` there, which the
  repeat already treats as empty.
- **The plan's current code was not re-run here**; the 6-of-6 red under load is round 3's measurement
  (`docs/reviews/claude/plan-967-titles-r3-claude.md`), not this review's.
- **`run_in_group`** in `scripts/explainer-serve.py` against item 7 above — a lead, not a finding.
- The scratch prototype and stress scripts are not in the repository (they lived in a session scratch directory).
