Reviewed head: e0296534e6afcf2050787aa378d489d62b24d6cb

# Plan 967 (transcript titles) — review round 3, Claude half

Subject: `docs/superpowers/plans/2026-12-15-transcript-titles.md` at the head above (the round-2 fold commit).
This was an adversarial review: the brief was to find defects, not to confirm the plan. Each finding says
whether the round-2 fold caused it.

## What was run

- **The plan's code, task by task, in a scratch copy** (`git archive` of the head; nothing in the repository was
  written except this file).
  - The ```python fences of Tasks 1 to 5 were assembled into `transcript_browser.py`, one variant per task,
    together with the Task 4 and Task 5 edits to `build`, `refresh_response`, `main` and `render`.
  - The suites gave **58, 65, 83, 100 and 109** cases, all green. These are the counts the plan states.
  - Run time on an idle machine: 109 cases in 14.9 s (wall clock, `time -p`). The plan states 15.4 to 15.9 s.
- **Mutations of my own**, each run against the full Task 5 suite:

| Mutant | Result |
|---|---|
| M1: drop `call_model`'s post-Popen `late` check | RED, 3.18 |
| M2: call `on_new` inside the pass lock | RED, 3.17 |
| M3: merge without comparing `seen` | RED, 4.17 |
| M4: `kill_live` takes its snapshot without setting `shut` | RED, 3.18 |
| M5: the save waits for the lock without a bound | RED, 4.16 |
| M6: the final save is skipped on a GET (`or` → `and`) | RED, 12 cases |
| M7: drop the pre-Popen check `if shut.is_set(): raise TitleFailed("not started…")` | **SURVIVES** (finding L1) |

- **Load runs:**
  - six full Task 5 suites at once: **6 of 6 red**, on 3.15 and 3.18;
  - three at once, twice: 6 of 6 green;
  - plus a direct probe of the 3.15 shape (finding M1).

## Findings

### MEDIUM

**M1. Cases 3.15 and 3.18 go red on correct code under load: a child killed before it writes its pid counts as
alive.** Fold-caused: **YES for 3.18** (added at the fold); 3.15 and `alive()` date from round 1.

- **The defect is in the case.** `alive(f)` returns `True` when the pid file was never written ("it never said
  its pid: count it as alive, so a case reading this goes red").
- **When it happens.** The fake child is a fresh Python interpreter, and it writes its pid only once it is
  running. 3.15 gives the pass `limit=1.0`; 3.18 gives `limit=0.3` plus a 1.0 s delayed launch. Under load the
  interpreter is not running by then, so the pass kills it **before it writes the file**. That is exactly the
  behaviour under test, and the case reads it as a live child.
- **Measured.**
  - Six suites in parallel: both cases red in all six. Three in parallel: green.
  - Probe of the 3.15 shape, under load: `pidfile_at_end=False alive=None`, so the file never existed.
  - Probe of the same shape, idle: `pidfile_at_end=True`, and the child is gone 2.5 s later.
- **Why it matters.** Every mutation re-runs the whole suite (plan, "The suite's run time"). A false red on
  a loaded runner, or in a local sweep running suites side by side, reads as a killed mutant or a broken build.
  **Not verified:** whether CI runs several suites at once on one runner.
- **Fix.** Assert on the pid of the child actually launched, not on what the child managed to write. For
  example, record `p.pid` through the `Popen` subclass that 3.18 already installs (3.15 can install the same
  hook), then check that pid with `os.kill(pid, 0)`.
  - A missing file must stay red only when NO process was launched. That is a different observation, and it
    needs its own assertion.

### LOW

**L1. The pre-launch `shut` check in `call_model` has no case.** Mutant M7 removes `if shut is not None and
shut.is_set(): raise TitleFailed("not started: its pass had ended")` and the full suite stays 109/109.
Fold-caused: **YES** (the fold added the check).

- **What its removal costs.** A worker that picks up a key just as the pass closes launches a process. The
  post-Popen `late` check then kills it before `communicate` writes the prompt. So nothing is spent, but a
  process is started for nothing.
- **Fix.** Either give the guard a case (a call made on a thread whose `shut` is already set must start no
  process: count the `Popen` calls) and name the mutation, or delete it as redundant.
  - As written, it is guarded code that no case holds, and the plan's own rule wants a named mutation for it.

**L2. Two processes titling at once send the same sections twice.** This is the CLI's `--title-rounds N` beside
the server's Refresh, or two CLI runs. Fold-caused: **NO** (round-1 design).

- **Why.** `title_all` loads the cache once (`cache, note = load_titles(path)`). Every pass and every round
  then works on that in-memory dict. `save_titles` merges INTO the file and never back into `cache`.
- **Effect.** Both processes queue the same sections in the same `KIND_FIRST` order, so each pays for the
  same ones. The CLI's later rounds also never see the titles the server made meanwhile.
- **Bound.** At most one pass's worth per press: 60 calls on a cheap model. The plan states the two-writer
  property only as "no LOSS" (Decision 10), which holds.
- **But the plan's FAILS IF row says "an unchanged section is sent a second time"**, and this sends one twice.
- **Fix.** State it as a BOUND beside that row. Or, cheaper, re-read the file at the start of each round
  (`cache.update` for keys whose file entry is newer), which closes the multi-round half.

**L3. The `seen` merge and the prune floor compare ISO strings that carry a UTC offset.** Fold-caused: **YES
for the merge** (the monotonic merge is new); the floor dates from round 1.

- **How it goes wrong.** `stamp = at.isoformat(timespec="seconds")` uses the local offset. Two writers under
  different `TZ` settings (a server started from launchd, a shell CLI), or one write each side of a DST change,
  produce strings whose lexical order is not their time order. The error is at most the offset difference
  (hours), against a 31-day window. Harmless as a retention matter, but "no writer moves `seen` back" is not
  strictly true.
- **Also.** `load_titles` accepts any string as `seen`, so a hand-edited `"x"` sorts above every date: it is
  never pruned and wins every merge.
- **Fix.** Stamp in UTC (`at.astimezone(dt.timezone.utc)`), and refuse in `load_titles` a `seen` that does not
  parse with `fromisoformat`.

**L4. Every build that shows a cached title now writes the cache file.** Fold-caused: **YES** (Decision 7's
every-build stamp).

- **Why.** The stamp has one-second resolution, so practically every build finds an older `seen` and saves.
- **The plan's wording understates it:** "saves when a cached title it shows carries an older `seen`".
- **Cost.** In practice every GET's first build takes the directory flock, runs `git check-ignore` (in
  `write_private`), and rewrites the whole file. It can also wait up to `TITLE_SAVE_WAIT` (5 s) behind a CLI
  save.
- **Correctness.** Nothing is wrong, and 5 s fits the GET's `BUILD_WAIT`.
- **Fix.** Say plainly that a GET writes the file whenever titles are cached, so it is not read as a rare
  path; or stamp at day resolution, which is enough for a 31-day window.

**L5. A save that raises inside a worker's `on_new` kills that worker thread silently.** Fold-caused: **YES**
(`on_new` moved outside the lock, out of the `try` around the call).

- **The path.** `every()` calls `save_titles`, which reaches `write_private`. That can raise `CannotRun`
  (git does not confirm the path is ignored) or `OSError`.
- **What happens.**
  - The exception leaves `work()` with no handler, so `threading.excepthook` prints a traceback to the server's
    stderr and that worker ends.
  - The pass goes on with one fewer worker. No key is lost (`running.discard` already happened), and the final
    save in `title_all`'s `finally` raises the same error loudly.
  - So the outcome is acceptable, but unplanned, and no case covers it.
- **Fix.** Catch the error in `every()` and carry it to the page note, as the final save's False is carried.

## Checked and found sound

- **The pass lock and `on_new` outside it** (3.17, M2 red).
- **The ordering of a late launch under `LIVE_LOCK`** (3.18, M1 and M4 red; apart from the flake in M1 above).
- **`kill_live` sends the signal only**, and the owning thread reaps the child. A `killpg` on a group the owner
  has just reaped can get `ProcessLookupError`, which is caught. Pid reuse inside that window is theoretical:
  noted, not filed.
- **An abandoned worker's save racing the final save.**
  - Both use separate fds in one process, so `flock` excludes them. The worker's save holds the lock only for
    one read, `git check-ignore` and an atomic write, well under the 5 s wait.
  - The merge keeps the file's entry on an equal `seen` (strict `>`), so a later write of an older snapshot
    loses no title.
  - I expected a false "could not be saved" note here and did not find one.
- **The time bound.** 140 + 5 + 60 ≤ 240 is asserted (3.12). `TITLE_BUILD_ROOM` is honestly labelled an
  unenforced allowance. A GET that waits past `BUILD_WAIT` costs a 503, not money.
- **A GET can never spend.**
  - `page_response` builds with `title_rounds` 0. So `max_calls=0`, no worker thread is started, and no
    `call_model` runs.
  - The opt-in file `titles.on` is read with `is_file()` on every build, and titling off forces `rounds` to 0.
  - The CLI refuses `--title-rounds > 0` when titling is off.
  - A cross-site POST is refused before any build (`refresh_refused` requires an Origin naming this server).
- **`seen` retention.** A section any build shows is re-stamped at that build's time, so only text no build has
  shown for 31 days is pruned. The twin-key BOUND is stated.

## NOT RUN

- No real model call (no `claude -p`). The Task 6 live gate is the coordinator's.
- No real transcripts were read, and no server was started on port 7391. The route cases ran only inside the
  plan's own self-test.
- `check-plan-code.py --mutate` was not run. M1 to M7 were applied by hand in scratch, one at a time.
- Whether CI runs suites concurrently on one runner (which decides how often M1 fires there) was not checked.

VERDICT: NOT CONVERGED
