# Architecture review (Phase 6) — the watchdog heartbeat and its identity check (backlog #848)

Convened 2026-12-06 on THRASHING by `docs/reviews/coordinator/fix-848-stop-needs-agent-watch-r3-coordinator.md`.
Subject: branch `fix-848-stop-needs-agent-watch` at `6f31e810` (code identical to the round-3 reviewed head
`7006e50c`; the later commit changes review records only). Component: the heartbeat writer in
`scripts/agent-watchdog.py` (`write_beat`, `main`), the reader (`fresh_watches`, `_read_beat`, `watchdog_pids`,
`_confirmed_pids`, `_runs_watchdog`) and the Stop hook that calls it (`scripts/check-idle-stop.py:main`). No code
is changed by this review. `CONTEXT.md` and `docs/adr/` were consulted: no ADR decides how one local process
proves to another that it is alive, and none is reopened.

## Verdict — REDESIGN: the watchdog holds a lock; the hook probes it; `ps` and the command-line grammar go

1. **It is thrashing, and it has one root.** Rounds 1, 2 and 3 each found that the evidence of "a watchdog is
   watching" can be produced by something that is not a watchdog. Each fold answered with a new description of a
   watchdog for the reader to match.
2. **The root is one decision: the reader INFERS liveness from things a watchdog leaves behind** — a command
   text, then a file, then a pid plus a `ps` line. None of them is held by the process, so each needs a rule for
   telling a real one from a look-alike.
3. **The coordinator's hypothesis holds, with one correction.** Round 2's `ps` check is not a weaker new copy.
   It is round 1's root cause again, read through a different door (below).
4. **Recommendation: candidate B.** The watchdog holds `flock(LOCK_EX)` on `<pid>.lock` for its lifetime. The
   hook probes it with a shared, non-blocking lock. The kernel releases the lock when the process dies. The
   heartbeat file stays, for the two questions a lock cannot answer: what is watched, and is it still polling.
5. **It removes R3-M1 and R3-L1 by deletion, and half of R3-M2.** The other half of R3-M2 is one case. R3-L2 is
   outside this component; it was measured here and is a bound, not a defect.
6. **This repository already made this decision once.** `scripts/ask_answerer.py:watcher_running` reads "the
   LOCK it holds for its lifetime, never from a pid". It was never written down as a practice, so the round-1
   fold rebuilt the pid file.
7. **Nothing is NEEDS OWNER.** The redesign is owed one review half before the merge.

## 1. Root cause, with code evidence

**Is it one design decision? Yes.** `fresh_watches` decides cover from four facts, and only the last is about a
process (`scripts/agent-watchdog.py:fresh_watches`):

```python
    left = PS_TIMEOUT_S if deadline is None else min(PS_TIMEOUT_S, deadline - clock())
    out: "set[str]" = set()
    for pid in identify(set(candidates), left):
        out.update(x for x in candidates.get(pid, []) if isinstance(x, str))
```

`identify` is `watchdog_pids`, which runs `ps -ww -o pid=,uid=,command= -p …` and hands each line to
`_runs_watchdog`:

```python
    if os.path.basename(words[0]) == WATCHDOG_SCRIPT:
        script = words[0]
    else:
        script = next((w for w in words[1:] if not w.startswith("-")), "")
    return os.path.basename(script) == WATCHDOG_SCRIPT and "--self-test" not in words
```

So "a watchdog is alive" is, in the code, "a process of this user has a command line whose first operand is
named `agent-watchdog.py`". That is a description of a watchdog. A description can be matched by anything that
fits it.

**The chain, round by round.**

| Round | Evidence the reader trusted | What matched it without being a watchdog |
|---|---|---|
| before round 1 | the TEXT of a background shell's command, from the Stop payload | a `printf`, a prefix, a `grep`/`tail` line (R1-H1, R1-L1) |
| round-1 fold | a FILE named `<pid>.json`, fresh, with any live pid | any live process; a reused pid (R2-H1) |
| round-2 fold | the file, plus the TEXT of that pid's command line, from `ps` | `tail -f …/agent-watchdog.py`, `vim`, `cat`, `less` (R3-M1) |
| round-3 proposal | the same, plus a regular expression for interpreter names | not yet reviewed |

**The correction to the hypothesis.** The round-1 coordinator named the shared cause of five findings in these
words: "coverage is read from the TEXT of a shell command. Text can be forged, can match by prefix". It listed
R1-L1 as "a grep/tail line counts as cover. Removed by the redesign." The round-2 fold then added a `ps`
command-line match. R3-M1 is R1-L1 again: a `tail` line counts as cover. The design did not add a weaker second
copy; it walked back to the first one. The only thing that changed is who supplies the text (the harness
payload, then `ps`).

**R3-M1 reproduced on the branch's own code, with a real process.** A `tail -f` of the script was started, and a
heartbeat naming its pid was written to a temp directory outside the repository:

| Call (real `ps`, `scripts/agent-watchdog.py` at `6f31e810`) | Result |
|---|---|
| `fresh_watches(dir, time.time())` over a heartbeat naming the pid of `tail -f …/agent-watchdog.py` | `{'/tmp/some-builder'}` (false cover) |

**Which round-3 findings belong to this root.**

| Finding | Belongs to the root? | Why |
|---|---|---|
| R3-M1 a viewer passes the identity check | yes | it IS the root |
| R3-M2 (b) `ps` is given only the time left: no case | yes | the `left` arithmetic exists only to bound `ps` |
| R3-M2 (a) the per-heartbeat deadline check: no case | no: a test floor | any reader that loops over files owes it |
| R3-L1 the self-test's stand-in child is not killed on a raise | yes | the child exists only so `ps` has a real command line to show |
| R3-L2 one directory's listing is not bounded | no | it is in `observe`, the ledger pass, not the heartbeat |

## 2. Evidence — what `flock` and `ps` do on this machine

macOS 26.5.2, APFS. Every probe ran in a temp directory under `/tmp`, outside the repository, on Homebrew Python
3.14.4; the lines marked (both) were repeated on the CommandLineTools `/usr/bin/python3` 3.9.6. The holder takes
`fcntl.flock(fd, LOCK_EX | LOCK_NB)` and sleeps. The probe opens the file `O_RDONLY | O_NONBLOCK | O_NOFOLLOW`,
requires a regular file and tries `flock(fd, LOCK_SH | LOCK_NB)`.

| # | Situation | Probe result |
|---|---|---|
| 1 | no lock file | not held (`open` fails, ENOENT) |
| 2 | a lock file nobody holds | not held (the probe acquired it) |
| 3 | held by a live process (both) | HELD (`BlockingIOError`, EAGAIN) |
| 4 | holder stopped with SIGSTOP | HELD |
| 5 | holder killed with SIGKILL, probed 0.2 s later | not held |
| 6 | a live `tail -f` of the lock file | not held |
| 7 | holder started a child through `subprocess` (as the watchdog's `git status` is), then SIGKILL; the child lives | not held |
| 8 | holder forked a child WITHOUT exec, then SIGKILL; the child lives | **HELD** |
| 9 | holder made the descriptor inheritable on purpose and spawned with `close_fds=False`, then SIGKILL | **HELD** |
| 10 | a symlink to a held lock file | not held (`open` fails, ELOOP) |
| 11 | a FIFO at the lock path | not held (not a regular file; the open did not block) |
| 12 | held on a SECOND descriptor of the probing process itself (both) | HELD |
| 13 | another READER holds `LOCK_SH`: a `LOCK_SH` probe / a `LOCK_EX` probe (both) | not held / **HELD** |
| 14 | a writer asks `LOCK_EX | LOCK_NB` while a reader holds `LOCK_SH` (both) | refused; acquired once the reader closed |
| 15 | temp + rename over the locked path (both) | not held: the lock stays on the old file |
| 16 | `fcntl.lockf` (POSIX record lock) on a second descriptor of the same process | acquired: no conflict inside one process |
| 17 | 256 held locks probed in one pass | 256 HELD in 6.3 ms |

`less`, `cat` and `vim` were also started on the lock file; without a terminal they exited at once, so only the
`tail -f` row is a live viewer. Row 6 stands for "a process that has the file open and holds no lock".

What the rows decide:

- **5, 6, 7:** a dead watchdog, a viewer and the watchdog's own exec'd children do not hold the lock. This is the
  property `ps` was approximating.
- **4, 8, 9:** a lock can be held by something that is not polling. So the lock is not sufficient alone; the
  freshness of `updated_at` (BEAT_FRESH_S, 180 s) stays, and bounds each of these to three minutes.
- **13:** the probe must be `LOCK_SH`. A `LOCK_EX` probe makes two Stop hooks that run at once vouch for each
  other, which fails OPEN.
- **14:** the watchdog must retry the lock at the next poll, because a hook's probe holds it for an instant.
- **15:** the lock cannot live on a file that is replaced by rename. `write_beat` renames, so the lock needs its
  own file.
- **16:** `flock`, not `lockf`. A record lock is also dropped when the process closes ANY descriptor of the file.
- **12:** a self-test can hold the lock in its own process. No stand-in child is needed for the unit cases.

**Cost of the current identity check.** `watchdog_pids` over one pid: 6 ms per call, five runs. `ps` is cheap
here; its cost is the grammar, not the time.

**The other candidates' load-bearing facts.**

- Unix socket: the path of a socket in the heartbeat directory of this repository's main checkout is 102 bytes
  for a seven-digit pid. macOS refuses an `AF_UNIX` path of 104 bytes or more ("AF_UNIX path too long",
  reproduced at 110+). A checkout two characters deeper cannot bind.
- R3-L2, measured for the first time: listing one directory of 200,000 entries with `os.scandir` took 354 to
  363 ms (warm cache, three runs); `os.walk`'s first yield took 369 ms. That is about 1.8 µs per entry.

**The recommended design, prototyped on a copy** (`git archive HEAD` into `/tmp`, made a repository of its own;
not committed, not in the worktree). Three edits to `scripts/agent-watchdog.py`: a `hold_beat` and a `beat_held`
function as described above; `main` takes the lock before `write_beat`; `fresh_watches` asks `beat_held` per
heartbeat where it asked `identify`.

| Probe on the prototype (a real `agent-watchdog.py 30 x=<copy>` in the background) | `fresh_watches` |
|---|---|
| the watchdog is running | covers the copy, 1.03 ms |
| the watchdog is stopped with SIGSTOP, heartbeat still fresh | covers (bounded by BEAT_FRESH_S) |
| the watchdog is killed with SIGKILL; `<pid>.json` and `<pid>.lock` are left behind, the json still fresh | `set()`, 0.88 ms |
| a fresh heartbeat and an unheld lock file naming a live `tail -f scripts/agent-watchdog.py` | `set()` |
| the same, plus a second `tail -f` of the lock file itself | `set()` |
| `python3 scripts/agent-watchdog.py --self-test` | 136/138 |
| `python3 scripts/check-idle-stop.py --self-test` | 108/113 |

The seven failing cases are the ones that assert the old evidence. Two in `agent-watchdog.py`: the default
identity confirms a child by its command line; `main` leaves only `<pid>.json` behind. Five in
`check-idle-stop.py`: each builds cover from "a fresh heartbeat of a live pid" with no lock held. They are
rewritten, not dropped (section 4). The baseline on the same copy was 138/138 and 113/113.

## 3. The candidates

| | A. keep; fold the four R3 findings | B. a held lock in its own file — RECOMMENDED | C. lock the heartbeat file itself | D. a Unix socket | E. a start token |
|---|---|---|---|---|---|
| Deletes | nothing | `_runs_watchdog`, `watchdog_pids`, `_confirmed_pids`, `PS_TIMEOUT_S`, `WATCHDOG_SCRIPT`, the `left` arithmetic, three self-test children in `agent-watchdog.py`, one in `check-idle-stop.py`, five manifest rows | as B | as B | nothing: liveness still needs `ps` |
| Adds | an interpreter-name pattern; two cases; a `try/finally` | `hold_beat`, `beat_held`, one lock file per watchdog | as B, plus in-place writes or a lock handed from file to file | a listener, a connect timeout, a path-length rule | a token nobody can check without a channel |
| R3-M1 | patched; the grammar grows (`python3.14`, the framework `Python`, `env`, `uv run`, `pypy3`) | removed: no command line is read | removed | removed | not removed |
| R3-M2 | owes both cases | (b) removed by deletion; (a) owes one case | as B | (a) owes a case; a new timeout owes another | owes both |
| R3-L1 | patched | removed: no stand-in child in `check-idle-stop.py` | as B | not removed: a listener needs a process or a thread | patched |
| R3-L2 | not touched | not touched | not touched | not touched | not touched |
| New risks | the fifth identity rule; argv stays settable by any process | rows 4, 8, 9 (bounded by freshness); a lock file deleted under a live watchdog; a filesystem with no `flock` | row 15: a rename drops the lock, so writes go in place and a reader can see a half-written file (a false block) | 104-byte path limit (measured: 102 here); stale socket files; `connect` on a full backlog | none new; nothing fixed |
| Reader's worst case | 4 + 1 + 3 = 8 s as coded; 9 s if the unwitnessed `min` regresses | 4 + 1 + 3 = 8 s; no subprocess, so no regression can add to it | as B | 8 s plus the connect timeout | as A |

**Why not A.** It is the fourth description of a watchdog. The round-3 half's own pattern,
`[Pp]ython(\d+(\.\d+)*)?`, already rejects a real watchdog started through `env`, `uv run` or `pypy3`, and every
such rejection is a false block that a later round will report. A also keeps argv, which the `watchdog_pids`
docstring itself says "a process can set".

**Why not C.** One file is tidier, and row 15 forbids the tidy version. Writing in place under the lock gives a
moment when the file is empty or half new. A lock handed from the old file to the new one across the rename
works, and needs two descriptors and an ordering argument. B needs neither: `write_beat` is not changed at all.

**Why not D or E.** D fails on a measured limit of this machine. E proves who wrote the file at start, which is
not the question; the question is whether that writer is alive now.

**What B does not do.** It does not stop an agent that deliberately starts a process to hold the lock and watch
nothing. Nothing in this component can: the watchdog is itself a process the agent starts. That bound is already
stated in `watchdog_pids`; it moves to `beat_held` (see section 6, item 1).

**Each risk the brief names, answered.**

| Risk | Answer |
|---|---|
| Stale lock | Cannot exist: the kernel drops the lock with the process (row 5). A stale lock FILE is inert (row 2). |
| NFS, or any filesystem without `flock` | The probe treats only EWOULDBLOCK as held; any other error is not held, which blocks a stop once. The writer says "heartbeat NOT WRITTEN" once, as today. The heartbeat directory is in the git common dir, on local APFS here. |
| The watchdog is exec'd | The descriptor is close-on-exec (Python's default for `os.open`), so the lock is dropped: no cover, block once. |
| A child outlives the watchdog holding the lock | Not through `subprocess` (row 7). Through a bare fork, yes (row 8); the script has none (`grep os.fork`: no match). If one appeared, freshness ends the cover after 180 s. The build makes the descriptor explicitly non-inheritable and mutates that line. |
| The reader itself takes the lock | It takes it SHARED and closes at once. Two readers do not block each other (row 13). A watchdog that arms in that instant is refused once and retries at its next poll (row 14). |
| A wedged or stopped watchdog | Holds the lock (row 4). `updated_at` older than BEAT_FRESH_S ends the cover, as today. |

## 4. Decision — candidate B, and the build list

**The rule, in one sentence:** a builder is watched when a heartbeat that is fresh names its worktree, AND the
lock file beside that heartbeat is held. The lock answers "alive"; `updated_at` answers "polling"; `watches`
answers "watching what". No fact about a process is read from text.

### `scripts/agent-watchdog.py`

1. **Add `hold_beat(directory, pid) -> int`.** Creates the directory; opens `<pid>.lock` with
   `O_RDWR | O_CREAT | O_NOFOLLOW`, mode 0600; calls `os.set_inheritable(fd, False)` explicitly; takes
   `fcntl.flock(fd, LOCK_EX | LOCK_NB)`; on refusal closes the descriptor and raises OSError.
2. **Add `beat_held(directory, pid, flock=fcntl.flock) -> bool`.** Opens `<pid>.lock` with
   `O_RDONLY | O_NONBLOCK | O_NOFOLLOW`; False unless it is a regular file; `flock(fd, LOCK_SH | LOCK_NB)`;
   **True only on `BlockingIOError`**; False when the probe acquires, and False on any other OSError; always
   closes. It never creates the file. The open of "a regular file, non-blocking, no link followed" is the rule
   `_read_beat` already has: share one helper, do not write it twice.
3. **`fresh_watches(directory, now, deadline=None, clock=time.monotonic, held=None)`.** `held` defaults to
   `beat_held`. ONE loop: before each file, `if spent(): return set()`; read; validate as today (name, pid,
   window, freshness, skew); then `held(directory, pid)`; then add the watches. Delete `candidates`, `left`, the
   `identify` parameter and the `spent()` check after the loop.
4. **`main`.** A `lock_fd`. At every poll, before `write_beat`: if there is no `lock_fd`, or the file at the
   lock path is no longer the one `lock_fd` is open on (compare `st_dev` and `st_ino`, as
   `check-idle-stop.py:_is_at` does), close the old one and call `hold_beat`. If the lock cannot be taken, do
   NOT write the heartbeat this poll, say the existing "heartbeat NOT WRITTEN" line once, and try again next
   poll. In `finally`: remove `<pid>.json`, remove `<pid>.lock`, close the descriptor.
5. **Delete** `_runs_watchdog`, `watchdog_pids`, `_confirmed_pids`, `PS_TIMEOUT_S`, `WATCHDOG_SCRIPT`.
6. **Docstrings.** The module's THE HEARTBEAT paragraph and the `# ── backlog #848 r1` comment block state the
   rule above. `beat_held` carries the two bounds: a deliberate lock-holder that watches nothing; and a holder
   that is alive and not polling, bounded by BEAT_FRESH_S. Update the self-test count in the usage line.

### `scripts/check-idle-stop.py`

7. **No change outside the docstring and the self-test.** `main`'s `beats` already calls
   `fresh_watches(beat_dir(main_dir), now, started + LEDGER_BUDGET_S, clock)`, and that call keeps its shape.
8. **Docstring, THE SIGNALS COST:** the sentence "and one `ps` (r2 H1) given min(PS_TIMEOUT_S 1 s, the time
   left)" becomes "and one non-blocking lock probe per heartbeat". The worst case stays 8 s.
9. **Self-test:** delete the `watcher` child (`subprocess.Popen` of a fake `agent-watchdog.py`). Each fixture
   that needs cover calls `hold_beat` on a pid of its choosing in the test process (row 12) and closes the
   descriptor in a `finally`. The pid no longer has to be a real process.

### Self-test cases — `scripts/agent-watchdog.py`

Delete the cases of `watchdog_pids`, `_confirmed_pids` and `_runs_watchdog` (five) and the three children
`child`, `impostor` and `dead848`. Add, with these names in full:

- **K1** `⭐ #848 p6 beat_held: a lock HELD by hold_beat on another descriptor of this process is held; once that descriptor closes it is not; a missing lock file is not`
- **K2** `⭐ #848 p6 beat_held: a lock another reader holds SHARED is not held — the probe is LOCK_SH, so two Stop hooks at once never vouch for each other`
- **K3** `⭐ #848 p6 beat_held: a SYMLINK to a held lock file, a DIRECTORY named <pid>.lock on which a lock is held, and a FIFO so named are not held, and none blocks`
- **K4** `#848 p6 beat_held: a probe whose flock fails with anything but EWOULDBLOCK (ENOLCK) is not held`
- **K5** `⭐ #848 p6 probe: a REAL child process holding <pid>.lock covers; killed with SIGKILL it covers nothing at once, its fresh <pid>.json still on disk` (the one real process; `try/finally`)
- **K6** `⭐ #848 p6 fresh_watches: with the DEFAULT probe a fresh heartbeat covers only while its own <pid>.lock is held — no lock file, an unheld lock file, and a lock held under ANOTHER pid's name cover nothing`
- **K7** `⭐ #848 p6 fresh_watches: a deadline that passes after the FIRST of two fresh held heartbeats covers nothing, and the second is never opened` (R3-M2 a)
- **K8** `⭐ #848 p6 main: the watchdog holds <pid>.lock before it writes <pid>.json, still holds it at the next poll, and removes both files when it exits` (replaces "main writes ITS heartbeat (<pid>.json) while it watches, and removes it when it exits")
- **K9** `⭐ #848 p6 main: a lock file deleted between two polls is created and held again at the next poll`
- **K10** `#848 p6 main: a lock that cannot be taken writes NO heartbeat, is said ONCE on stderr, and is taken at the next poll once it is free`
- **K11** `#848 p6 hold_beat: the lock descriptor is not inheritable, so a child the watchdog starts cannot keep the lock after it dies`

The existing unit cases that pass a `yes` identity keep their assertions and pass `held=lambda _d, _p: True`.
"a heartbeat whose pid `identify` does not confirm as a watchdog covers nothing" becomes the `held → False`
form of the same case.

### Self-test cases — `scripts/check-idle-stop.py`

The five cases the prototype turned red are rewritten over a held lock, and one gains its negative:

- **H1** `⭐ #848 p6 main: a fresh heartbeat whose <pid>.lock is HELD and names the worktree's realpath exits 0, silent; the same stop once the lock is released exits 2` (replaces "#848 main: the same stop with a fresh heartbeat of a live pid …")
- **H2** `⭐ #848 p6 main: a fresh heartbeat whose lock NOBODY holds covers nothing, nor a held one stamped 120 s in the future → exit 2 each; held and BEAT_SKEW_S ahead still covers → exit 0` (replaces "#848 r2 H1 main: …")
- "#848 r2 M1 identity", "#848 r1 main identity" and "#848 END TO END: the same launcher once a fresh heartbeat …"
  keep their names with "of a live pid" reworded to "whose lock is held", and build their cover with `hold_beat`.

### Mutations

`scripts/mutations/agent-watchdog.json` — DELETE the five rows named `#848 r2 H1: the hook's ps answer is not
filtered to this user`, `… any process whose argv names agent-watchdog.py anywhere is a watchdog`, `… the
self-test of agent-watchdog.py is a watchdog`, `… a script executed directly is not recognised`, `… any pid is
passed to ps`. RE-BIND `#848 r1: a dead pid's heartbeat covers` to K6 and `#848 r1: the heartbeat is never
removed` to K8. ADD, each with the full case name above as `expect`:

| Mutation | `expect` |
|---|---|
| the probe takes LOCK_EX | K2 |
| a probe that ACQUIRES the lock reads as held | K1 |
| any OSError from the probe's flock reads as held | K4 |
| the probe follows a symlink (no O_NOFOLLOW) | K3 |
| the probe accepts any file type (no S_ISREG check) | K3 |
| `fresh_watches` never asks whether the lock is held | K6 |
| the lock is probed under a fixed name, not the heartbeat's pid | K6 |
| the per-heartbeat deadline check is dropped | K7 |
| the watchdog takes no lock | K8 |
| the watchdog takes LOCK_SH | K8 |
| the lock file is never removed | K8 |
| the watchdog never re-takes a lock file that is gone | K9 |
| a failed lock still writes the heartbeat | K10 |
| the lock descriptor is made inheritable | K11 |

`scripts/mutations/check-idle-stop.json` — RE-BIND the rows whose case was renamed: `#848 r1 L2: the builder's
path is compared as the ledger spells it` to H1; `#848: the hook reads no heartbeat` to the reworded END TO END
case; `#848 r2 H2: the hook's heartbeat read has no deadline` keeps its case. No new row: the hook's code does
not change.

Then: `scripts/mutations/expected_mutations.py`, `scripts/sweep-growth.jsonl` and
`scripts/check-fixture-variation.py` follow the manifests; run the all-manifest anchor resolve and both
`--self-test`s. Each new mutation is seen red on a copy by the case it names.

### R3-L2 — a bound, and one backlog row

Not part of the build. At 1.8 µs per entry (measured, warm cache) one directory needs about a million entries to
use the hook's 2 s of slack. The recommendation for the coordinator: file one backlog row, "the ledger pass's
deadline does not bound one directory's listing (measured 0.36 s per 200,000 entries)", and add the figure to
`observe`'s docstring in the build. No explicit `scandir` loop now.

## 5. FAILS-IF — what the next review half would show if the redesign failed

The build is owed ONE review half. If that half reports any of these, there is **no further fold**: the findings
are filed and the owner decides.

1. **A look-alike counts as cover.** Any process that never called `hold_beat` on that `<pid>.lock` is counted
   as a watchdog by `fresh_watches` with the default probe.
2. **A second identity rule is asked for.** Any finding whose fix adds a predicate about the PROCESS beside the
   lock and the freshness stamp (a pid check, a command line, a token, a process start time).
3. **The reader can wait.** A probe or a heartbeat read measured blocking, or a fix that needs a new timeout
   constant in the heartbeat read, or a worst case above 4 + 1 + 3 = 8 s.
4. **A real watchdog is not seen.** `python3 scripts/agent-watchdog.py 30 --from-ledger`, started as the block
   message says, on this machine, is not counted as cover by the hook after its first poll.
5. **Two or more behaviour findings caused by this build's own new code** in `hold_beat`, `beat_held`,
   `fresh_watches` or the lock handling in `main`. (A missing case on a new branch is a test floor: it is folded
   once and does not count here.)

Not a failure: a finding that an agent can deliberately hold the lock. That is the stated bound of item 1 below.

## 6. What was decided in this task and is not written down

1. **The threat is accident, not an adversary.** The cover evidence must survive a crash, a reused pid, a stale
   file and a bystander process. It does not have to survive the stopping agent forging it on purpose: the
   watchdog is a process the agent starts, so the agent can always start a hollow one. This is stated once, deep
   in the `watchdog_pids` docstring. It is not stated where reviewers look, so rounds 2 and 3 each priced a
   forgery path as a finding. It belongs in the module docstring's THE HEARTBEAT paragraph, as the first bound.
2. **Three claims, three kinds of evidence.** "Alive", "still polling" and "watching this worktree" are separate
   claims. The design so far asked one file to carry all three, and patched it when it could not. After the
   build: the lock, `updated_at`, and `watches`. Nobody wrote which evidence answers which claim.
3. **"Liveness is read from a held lock, never from a pid" was already this repository's answer.**
   `scripts/ask_answerer.py:watcher_running` says so in its docstring, and its `watch` retries the lock five
   times because "a reader probing the lock holds it for an instant" (row 14, found there first). It lives in
   one docstring. It is not in `docs/portable-practices.md` and not in memory, and the round-1 fold's brief did
   not find it. One difference to carry over with care: `watcher_running` treats ANY OSError as "running". For
   the Stop hook that direction is fail-open; `beat_held` must treat only EWOULDBLOCK as held (case K4).
4. **Nobody owns the 2 s between the hook's 8 s worst case and its 10 s timeout.** Interpreter start, the import
   of `agent-watchdog.py` by path, the log write (LOG_WAIT_S, 0.5 s) and R3-L2's listing all draw on it, and no
   line adds them up.
5. **Nobody removes a crashed watchdog's files.** Only a clean exit does (`main`'s `finally`). The scan stops at
   BEAT_MAX_FILES (256) directory ENTRIES, and after the build a watchdog has two. Past about 128 crashed
   watchdogs a live one may fall outside the scan, which blocks every stop. With a lock a safe sweep exists (a
   file whose lock can be TAKEN is dead). It is not in this build; it is a second backlog row for the
   coordinator to file.

## What was not run

- No Linux run: `flock` and `ps` were probed on macOS only.
- No NFS or other network filesystem.
- `less`, `cat` and `vim` as live viewers of the lock file (they exit without a terminal); `tail -f` stands in.
- The hook end to end from `.claude/hooks/` with a real Stop payload.
- The mutation sweep: the prototype is three edits on a copy, not the build.
- R3-L2 on a cold cache.
