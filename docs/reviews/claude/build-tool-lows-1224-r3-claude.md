Reviewed head: 23a001f9187849208d18a28ace7c551c2d9f9e51

# Four small tool fixes (backlog #938, #893, #927, #928): review round 3, Claude half

Subject: `git diff ab5a8ba71 HEAD`. The suites ran on the unmodified tree under a temporary HOME.

| Suite | Result |
|---|---|
| strace-measure | 46/46, rc 0 |
| check-usage-pace | 450/450, rc 0 |
| mkt_isolate | 111/111, rc 0 |
| push-command | 355/355, rc 0 |
| explainer-serve | 573/573, rc 0 |
| check-explain-waves (file not in the diff) | 305/307, rc 1; both reds discussed under "Not checked" |

The machine was heavily loaded throughout (load average 100 to 400).

## Findings

### CL-1: MAJOR. A str or bytes subclass whose methods lie is recorded as another directory

- **Where:** `scripts/mkt_isolate.py`, `_reached` (in `SITECUSTOMIZE`), the `isinstance(x, (str, bytes))` branch.
- **Input:** in a world, `os.listdir(x)` or `os.scandir(x)`, where `x` is a `str` (or `bytes`) subclass holding the path of
  a directory OUTSIDE the world, and whose replaced methods (`startswith`, `split`, `partition`, `__getitem__`) answer
  as if it held a path inside. The same happens for a path object whose `__fspath__` returns such an `x`: the event
  carries that subclass object.
- **What happens:** the listing returns the outside directory's file. The hook gives `x` to `os.path.realpath`, which calls
  the replaced methods, so the event records the inside directory and `foreign_paths` finds nothing.
- **What should happen:** the outside directory is recorded and counted as foreign, or the value counts as unknown.
- **Evidence:** run in a real world on Python 3.12.9 and 3.14.4, for listdir and scandir, str and bytes: names listed `['f']`
  (the outside file), foreign paths `[]`.
- **Why MAJOR and not BLOCKER:** it is round 2's CX-1 again, for text instead of a descriptor: a check passes that should
  fail. The coordinator ruled CX-1 Medium because only a program that means to deceive does this, and such a program can
  write to the log directly. The same reasoning applies here, so I give the same level. No honest str subclass I tried
  is affected. If the coordinator prefers to declare it a bound, one sentence in the `read_audit` docstring settles it.
- **What the text claims:** the case added in `23a001f91` is named "a path or an int is recorded by the directory listed", and
  its comment says "one row per kind of value a listing accepts". Neither is true for this kind, and it has no row.
  The int subclass, its exact twin, does have one.
- **Possible fix:** copy the exact value before resolving it: `str.__str__(x)` and `bytes.__getitem__(x, slice(None))` each
  returned a plain copy of the true value for a lying subclass (run on this Mac's `python3` only, outside the hook).
- **FIX-INDUCED: no.** The defect came with the r1 fold, `d3d9fff7d` (`realpath(x)`). Only the untrue sentence and case name came
  with `23a001f91`.

### CL-2: MINOR. The hook swallows an exception that the program's own signal handler raises

- **Where:** `scripts/mkt_isolate.py`, `_reached`, `except Exception: pass`.
- **Input:** a program sets a SIGALRM handler that raises an ordinary exception (a deadline) and lists directories; the
  alarm arrives while the hook is resolving a listing.
- **What happens:** the exception is dropped, the listing succeeds and the deadline never fires. In a loop of 4000 deadlines
  around `os.listdir`, 321 were lost on 3.12 and 55 on 3.14. With 1500 deadlines around `os.walk` over 84 directories,
  349 were lost on 3.12 and 614 on 3.14 (counts vary by run). Without the hook (`-I`): 0 in every run.
- **What should happen:** the program's own error reaches the program. The comment says "An error here never reaches the program"
  and the case says the hook "changes neither the answer nor the error of a listing".
- **Why MINOR:** no program run in a world today uses a raising alarm handler. Those I found are in
  `check-main-drivable.py` and `ci-capacity.py`, which do not run in one.
- **FIX-INDUCED: no** (`d3d9fff7d`).

### CL-3: MINOR. After an interrupt at the wrong moment, every later listing of that thread is foreign

- **Where:** `scripts/mkt_isolate.py`, `_reached`, the `_BUSY` bookkeeping.
- **Input:** KeyboardInterrupt from a real alarm, repeated, caught by the program, which then carries on.
- **What happens:** an interrupt in the short gap where the thread is in `_BUSY` but not under the `finally` (or during the
  `finally`) leaves the thread there for good. Every later listing of an in-world directory is then recorded as "a directory
  was listed and its path could not be read", with no hint of the cause. It took 1449 interrupts on 3.12 and 589 on 3.14.
- **What should happen:** later listings are resolved again. The direction is safe: foreign, never silently inside.
- **FIX-INDUCED: no** (`d3d9fff7d`).

### CL-4: MINOR. "The hook never asks a listed value a second time" stays green when the hook asks and drops the answer

- **Where:** `scripts/mkt_isolate.py`, the case "backlog #893 review r2: the hook never asks a listed value a second time",
  function `kinds`.
- **Input:** two scratch mutants, each putting one line before `me = _thread.get_ident()`:
  `if not isinstance(x, (int, str, bytes, type(None))): x.__index__()`, and the same call for int subclasses only.
- **What happens:** no backlog #893 case goes red. The only red, CL2-M3, was also red in the unmutated control (see
  "Not checked"). The case sees only WHICH directory is recorded, so it cannot see a second question whose
  answer is not used. That question runs the program's code inside the hook.
- **What should happen:** the case counts the questions. `Fickle` already keeps `asked`; it should be 1 after each listing.
- **FIX-INDUCED: yes** (the case is from `23a001f91`). The product itself does not ask twice today.

## Held

- **A.** I ran the real `main` of push-command.py with harmless stand-in children. Refused kill: denied, floor not run, "still
  running", 3.28 s in all. Killed but the kill answers PermissionError: denied, 2.78 s. An escaped child holding the output:
  denied, 3.04 s. With a 300,000-character command the alarm ended the hook at 3.18 to 3.26 s in each mode, and the bash
  hook turns exit 142 into a deny. Nothing delayed the exit. `floor` still allows only on rc 0 with empty output.
- **B.** I found the readers by search: `one_run`, `measure_shard` and `merge`; no other file imports `run`. A real timed-out run
  went through `run`, `one_run` and `merge`: the record has rc None, green False and timeout True, and merge lists it
  under not green, timeouts and differing case counts. Nothing compares or adds the None or reads it as success.
- **C.** Eight threads of 300 listings each were all recorded. A fork while another thread was in `_BUSY` was harmless. Listings
  made by a signal handler, a generator or `__del__` during a resolve gave the same answers as without the hook; the inner
  ones are foreign and later ones correct. (CL-2 and CL-3 are the exceptions.)
- **D.** Same answer or error with and without the hook, on both versions, for a bool, 0/False, -1, -2, a closed descriptor, a
  file's descriptor, 2**31, 2**64, an empty string and a bytearray. The event does carry the str or bytes that an
  `__fspath__` returned, on 3.12 and 3.14: an object answering differently each time was recorded by the answer the listing
  used. An object lying about its `__class__` counts as unknown.
- **E.** `check-explain-waves.py` is the only other reader of `RunRecord.opened`, through `foreign_paths`. Its small-world cases
  passed with listing events present: every step is met, and nothing the program itself lists is reported.
  `mkt_stage.py` uses only the exit code.
- **F.** Apart from CL-4, every new or changed case went red under at least two different breaks, for the reason in its name.
  - `kinds`: recording always "unknown" turns 24 rows red and always the current directory turns the other 4 red, so none of
    the 28 rows is unable to fail.
  - strace-measure, push-command and check-usage-pace: three or more breaks each, among them only one of the two kill errors
    caught, no grace, a grace that is too long, and a timeout read as rc 0 or as an allow.
  - explainer-serve: two breaks for each of the four cases. Overlapping clicks: unbounded lock wait, rebuild given the full
    limit. Escaped descendant: larger drain bound, no wait after the drain. Silent listener: default timeout, longer read
    deadline. Dead child: not noticed, reported as rc 0. Each turned exactly its own case red. These ran with only the
    four cases registered, control green, because the load turned unrelated server cases red in full runs.
- **G.** All 17 new or changed entries (mkt_isolate 12, push-command 2, check-usage-pace 2, explainer-serve 1) match their
  text once and turn their named case red for the right reason. The pins equal the manifest lengths (104, 110, 227, 327).
  Predicted growth is 249.5 s against 250 s allowed, and the per-row seconds are right.
  "Exactly the one case" is NOT true of many: leaving `os.listdir` unrecorded turns 6 cases red, dropping listings
  from `opened` 5, and the push-command and check-usage-pace PermissionError entries 2 each. The harness needs only the named
  case, so I do not count this as a fault.
- **H.** I read every changed comment, docstring and case name. They are true and readable, except the sentences named in CL-1, CL-2
  and CL-4.

## Not checked

- **The two check-explain-waves reds are not proven environmental.** That file is unchanged in this diff and neither case
  concerns listings.
  - "closure_fetch: a CANNOT RUN closure": the wanted and actual text differ only where a message is cut at a
    fixed length, which my long temporary path moves.
  - "backlog #789 r2 CL2-L3 adjacent: a process `ps` cannot be asked about": called directly, `_pid_alive` gave the right answer 4
    times in 4, but the first start of each newly written `ps` took 3.3 to 6.2 s against its 10 s limit. A timeout there
    gives exactly the wrong answer I saw. I did not re-run the suite with a short path or on the base.
- **The mkt_isolate case CL2-M3 was red in my scratch control** as well as under mutation, and green in the clean suite
  run. It uses a 5 s limit, and the first start of a new script took 4.98 to 5.33 s here.
- **The harness itself:** `check-plan-code.py --mutate` was not run, as the brief forbids it. G's results come from my own runner
  over the same manifest edits.
- **Linux:** the `/proc/self/fd` branch was read, not run. Everything here ran on macOS.
- **A's bash wrapper** was checked from the exit code 142 onward; no real push was attempted.
- **The recorded test counts** in the docstrings match my suite runs, but I did not confirm the output of `check-selftest-counts`.

VERDICT: NOT CONVERGED
