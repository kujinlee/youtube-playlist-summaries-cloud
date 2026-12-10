Reviewed head: b627205c966607409f3245c48752f8100a42cc65

# explain-w2-seam — review round 2, Claude half (adversarial)

Subject: the round-1 fold, `git diff 1e9ba349..b627205c`, in the context of `git diff origin/master...b627205c`
(backlog #789, explain wave 2 Task 2). HEAD was b627205c throughout and the tree was clean.

## What was run

"Linux" is the local `python:3.12` container (Python 3.12.16, amd64) as a non-root user, with the `lsof` binary from
Ubuntu 24.04's package (4.95.0) and, where stated, Debian's 4.99.4. It is not the GitHub runner. macOS is Python 3.14.4.

| Check | Result |
|---|---|
| `check-explain-wave1.py --self-test`, macOS | 157/157, 57 s |
| the same, three baselines at once beside three mutated copies, macOS | 157/157 each |
| the same, Linux, lsof 4.95.0 | 157/157, 91 s |
| `mkt_isolate.py --self-test`, macOS | 75/75 |
| 18 of the `check-explain-wave1.json` mutations, each on its own scratch copy (indexes 68-85) | 18/18 red through every case they name |
| Constructed inputs through `acceptance()` (scratch `probe.py`), macOS and Linux | the findings below |
| Raw `lsof` answers on Linux, both versions | table under claim 3 |
| Live `--acceptance`, macOS | rc 1: step 1 NOT MET, steps 2-5 and 7 MET (CL2-M4) |

## Findings

### CL2-M1 (Medium) — a world root swapped for a symlink gets an unrelated process killed
- **Where:** `scripts/check-explain-wave1.py:858` (`_within`), called at `:876`. Component: acceptance-kill.
  Caused by the round-1 fold: yes.
- **Input:** an unrelated process listens on the run's port from a directory outside the world. The subject renames
  the world root and puts a symlink in its place, to `/` or to the outsider's parent directory.
- **Result, macOS and Linux:** the outsider was signalled and died, and the output said "a server this run left on
  port N: stopped". Control, the same outsider with no swap: spared, "not this run's, SIGTERM not sent".
- **Why:** `samefile(p, root)` follows `root` at teardown time, and the subject can write that path. This refutes
  claim 1. It needs both the swap and an outsider that took the port after preflight, hence Medium.
- **Fix, tried on a copy:** save `os.stat(world.root)` right after the world is cleared by preflight, and compare with
  `os.path.samestat`. Both outsiders then survived on macOS and Linux, and the self-test stayed 157/157 (macOS). It
  needs its own case and mutation.

### CL2-M2 (Medium) — a page that is a symlink loop is a traceback on CI's Python
- **Where:** `scripts/check-explain-wave1.py:966-968` (`_page_inside`). Component: acceptance-driver-records.
  Caused by the fold: yes (the function is new in it).
- **Input:** drive.py reports a page `docs/explainers/loop.html` that is a symlink to itself.
- **Result:** Python 3.12: `RuntimeError: Symlink loop from ...`, uncaught by `acceptance`. Python 3.14: step 3 NOT MET.
  This refutes claim 4 on the version CI pins.
- **Same line, milder:** a 5000-character page name is rc 2 CANNOT RUN (`OSError`, File name too long) on Linux with
  3.12, and step 3 NOT MET on macOS with 3.14. The subject's bad value is reported as the checker's failure to run.
- **Fix, tried on a copy:** catch `(ValueError, OSError, RuntimeError)`. Both inputs are then step 3 NOT MET on both.

### CL2-M3 (Medium) — audit lines with the run's own token and bad fields are tracebacks
- **Where:** `scripts/mkt_isolate.py:397-412` and `:424`, and `_alive` at `:436`. Component: acceptance-driver-records.
  Caused by the fold: no. CL1-M4 fixed only the deep-nesting member of this class.
- **Input:** through the real `run_isolated`, the subject appends one line carrying its `MKT_ISOLATE_RUN` token.
- **Result, macOS and Linux:** `{"ev":"open","pid":5}` KeyError; `"path":[1]` TypeError; `{"ev":"start"}` KeyError;
  a start with pid 2**70 OverflowError. `acceptance` catches none of these types. The `finally` teardown still runs.
- **Scope:** claim 4 is worded about drive.py's output, so this is outside its letter; it is the same kind of input.
- **Fix (not run):** check each event's fields by type and range where `ev` is checked, and raise `CannotRun`.

### CL2-M4 (Medium) — the live acceptance run is NOT MET at this head
- **Where:** `scripts/check-explain-wave1.py:690` (`ACCEPT_ALLOW`). Component: acceptance-preflight.
  Caused by the fold: no. This branch does not change `explainer-serve.py`.
- **Input:** `--acceptance` with an empty world and a free port, macOS.
- **Result:** rc 1, NOT MET: step 1. `explainer-serve.py --self-test` fails 5 of 499 cases inside the world: 4 launch
  `true` and 1 launches `pgrep`, and neither is in `ACCEPT_ALLOW`. Outside the world the suite is 499/499. The cases
  are tagged backlog #861 and #863.
- **Fix (not run):** allow the two programs, or make those cases use `sys.executable`. Which one is a design choice:
  `ACCEPT_ALLOW` also states what a stranger's machine must have.

### CL2-L1 (Low) — BOUND (c) does not list every server left running
- **Where:** `scripts/check-explain-wave1.py:716-719`. Component: acceptance-kill. Caused by the fold: yes.
- **Inputs and results, macOS and Linux:** (a) our server's working directory inside the world is deleted: rc 2, left
  running, and said. (b) The world root is renamed and recreated: rc 1, left running, and called "outside the world".
- This refutes "the complete list" in claim 2. The general "OS could not be asked" case is also absent from the bound,
  though its message says a server may still be running.
- **Fix:** CL2-M1's saved identity stopped the server in (b) when tried. (a) needs a phrase in the bound.

### CL2-L2 (Low) — an over-long number from `lsof` is a traceback
- **Where:** `scripts/check-explain-wave1.py:837`. Component: acceptance-kill. Caused by the fold: yes.
- **Input:** a stand-in `lsof` printing 5000 digits. **Result, both systems:** `ValueError` (the 4300-digit limit),
  not rc 2. A real `lsof` will not print this; it is a literal exception to "unparseable ends in rc 2" in claim 3.
- **Fix (not run):** test `len(w) <= 10` before `int(w)`.

### CL2-L3 (Low) — a dead server its parent never reaped is called STILL ALIVE
- **Where:** `scripts/check-explain-wave1.py:803`, used at `:887` and `:891`. Component: acceptance-kill.
  Caused by the fold: not established.
- **Input:** a server in the world whose parent never waits for it. **Result, both systems:** "signalled, STILL ALIVE"
  while `ps` shows state Z. Only the report is wrong; nothing is left serving.
- **Fix (not run):** say "still listed by the OS", or judge by whether the pid is still the listener.

### CL2-L4 (Low) — a busy port still builds the world
- **Where:** `scripts/check-explain-wave1.py:1010-1016`. Component: acceptance-preflight. Caused by the fold: no; the
  fold moved only the range check (CL1-L1) before the build.
- **Input:** real `mkt_isolate`, a port already listening, then the same `--world` again with a free port.
- **Result, both systems:** rc 2 "already listening", then rc 2 "is not an empty directory". Claim 5's "a refused port
  builds no world" holds for the range only.
- **Fix (not run):** ask whether the port answers before `build_world` as well; keep the later check.

### CL2-L5 (Low) — a non-UTF-8 file name in a leak line cannot be printed
- **Where:** the step 7 output of `acceptance`, printed by `accept_main`. Component: acceptance-driver-records.
  Caused by the fold: no.
- **Input:** a record whose `opened` holds `/etc/\udcff`. **Result:** `acceptance` returns rc 1 correctly, but encoding
  its output as UTF-8 raises `UnicodeEncodeError`. The encoding was run; the real `print` in `accept_main` was not.
- **Fix (not run):** escape such characters when the line is built.

### CL2-L6 (Low) — `accept_main`'s docstring names the wrong owner of the port range
- **Where:** `scripts/check-explain-wave1.py:1147`. Component: acceptance-preflight. Read, not run.
- It says the range is "`mkt_isolate.preflight`'s alone". It is now `mkt_isolate.port_reason`'s, which `acceptance`
  also asks directly at `:1010`.

## The claims

1. **Ownership: refuted** by CL2-M1. What held: an outsider on the port with no swap is spared, and the mutations that
   signal a named pid, skip the cwd question or compare path spellings all go red.
2. **Cleanup: the stopping held, "complete list" is refuted** (CL2-L1). A server in a non-ASCII directory and both pids
   of a forked server were stopped on both systems.
3. **The OS cannot be asked: held, except CL2-L2.** Linux answers, the same on 4.95.0 and 4.99.4:

   | Question | lsof | The checker |
   |---|---|---|
   | own listener | rc 0, the pid | used |
   | no listener | rc 1, both streams empty | nothing there |
   | another user's listener | rc 1, both streams empty | could not ask, because the port answers |
   | cwd of another user's process | rc 0, no output | could not ask |
   | cwd of a pid that does not exist | rc 1, both streams empty | not driven directly |
   | deleted cwd | rc 0, the path plus ` (deleted)` | could not ask, rc 2 |

   Another user's listener looks exactly like no listener to `lsof`, so the `socket_answers` check is what tells them
   apart. A listener that does not answer that check (another user's, full backlog or a different address) would read
   as nothing there: reasoned, not run.
4. **Driver records: refuted on Python 3.12** by CL2-M2. No malformed record I tried produced a MET.
5. **Contract and port:** the range half held; a busy port builds a world (CL2-L4). The contract read was covered only
   by the self-test, not by new inputs of mine.
6. **Tests: held for the sample.** 18 of 18 mutations were red through the cases they name.

## Other questions
- **Broken by the fold:** CL2-M1, CL2-M2, CL2-L1 and CL2-L2 are in code it added. I found nothing else that regressed.
- **Processes left behind:** a final process listing showed none from these runs. I did not interrupt a suite midway.
- **Flakiness:** none seen with six suites at once on macOS, or in one Linux run. That is a small sample.

## Not checked
- The GitHub runner itself, and a live `--acceptance` run on Linux.
- The full mutation manifest, and every `mkt_isolate.json` mutation. Mutations sampled, by index in
  `check-explain-wave1.json`: 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85.
- `check-shipping-sets.py`'s `exec_edges_text` on CRLF files: read only.

## Why not converged
CL2-M1 breaks the property the fold was written to give, and CL2-M2 is a traceback on the Python version CI uses.
Both have small local fixes that worked on a scratch copy.

VERDICT: NOT CONVERGED
