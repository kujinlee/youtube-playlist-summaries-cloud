Reviewed head: 32edfda0ed7100dd11888e039d14b95854e90e51

# Backlog #823 slice 1 and #824 (one runner for a suite split into parts): round 3, Claude half

Scope: `git diff b8bc4e666 HEAD -- scripts` first, then `a03ef0a22..HEAD` for scripts, docs/marketplace and docs/backlog.md.
macOS, Python 3.14.4. No false green and no signal to a foreign process was found. Four MINOR findings.

| Suite (HOME in a temporary folder) | Result |
|---|---|
| `suite_parts.py --self-test` | exit 0, 54/54, 10.8 s |
| `ci-capacity.py --self-test` | exit 0, 1122/1122, 56 s |
| `check-selftest-counts.py --self-test` | exit 0, 129/129 |
| `check-fixture-variation.py --self-test` | exit 0, 87/87 |

Also: `check-shipping-sets.py --self-test` 241/241; `check-sweep-growth.py --base a03ef0a22` exit 0 (growth 2,325 s, allowance 2,325 s).

## Findings

### CL-1 (MINOR): an interrupt that lands inside `_end` leaves the parts running, and no bound says so
- **Where:** `scripts/suite_parts.py`, `_end`, and the docstring paragraph HOW IT ENDS.
- **Input:** two hanging parts, each with a sleeping grandchild; `record` raises, so `_end` runs; a `KeyboardInterrupt` arrives in
  `_end` (injected once at the first `_exited`, once at the second `_signal`).
- **What happens:** `run_parts` raises; 4 processes were still running after the first, 2 after the second. The rest of the cleanup,
  for the other parts too, is skipped.
- **What should happen:** the docstring says "However `run_parts` ends ... the process group of every part it started gets
  SIGKILL". The stated bound on an interrupt covers only the moment between a process's start and its assignment. Either name this
  one there too, or signal all groups in a `finally`.
- **Bounded by:** the parts end themselves when the starter exits (case 36), which is soon for ci-capacity. No false green: it is a raise.
- **FIX-INDUCED:** no. The question to the kernel (8462e6921) adds a very short step before the first signal, but the hole was there before.

### CL-2 (MINOR): two sentences of the bound on lost statuses are not true for two inputs
- **Where:** `scripts/suite_parts.py`, STATED BOUNDS, "Something else in the calling process can reap a part ..." and the sentence after it.
- **Input 1:** `record` sets SIGCHLD to be ignored while a part is live, and the part is cut at the deadline. The kernel then
  reaps the leader at our first SIGKILL, and the second SIGKILL of the loop goes to a number that is already free.
  3 of 3 runs: 1 signal sent after the reaping (my `kill` checked with `waitid` and did not deliver it). The bound gives this only to
  "a SIGCHLD handler".
- **Input 2:** a green part that left a `sleep`, reaped by something else AFTER `_exited` read its status and before `_end`. 3 of 3 runs
  (the reaping placed there by a wrapper): `Outcome(problems=(), not_run=0)`, 1 process left, 0 signals. The bound says "that status is
  lost, the part is a problem". Here the status is not lost and nothing reports the leftover. It also happened once without a wrapper, to
  one of two parts, under a real reaping handler; six more such runs lost both statuses, as the bound says.
- **What should happen:** the same accepted behaviour, with the bound naming both. The verdict itself is right in both cases.
- **Why not higher:** the exposure is the one the round 2 ruling accepted (a number reused within about 0.1 s). No caller in the change
  does either thing.
- **FIX-INDUCED:** yes for input 1's sentence (8462e6921); no for input 2.

### CL-3 (MINOR): case 54 stays green when only the first part is asked about
- **Where:** `scripts/suite_parts.py`, case 54 and the first loop of `_end`.
- **Input:** a `break` after `_exited(proc)` in that loop. The scratch copy: exit 0, 54/54.
- **What happens:** the case lists the reaped leader first and the held one second, so a loop that asks only once still passes. With
  that edit a second or later part that something else reaped would be signalled by its number.
- **What should happen:** the reaped leader stands after the held one, or on both sides of it. The delivered code is right: with three
  parts and the middle one reaped, only the other two were signalled.
- **FIX-INDUCED:** yes (8462e6921 added the case).

### CL-4 (MINOR): showing a part's last 20,000 characters reads its whole output into memory
- **Where:** `scripts/suite_parts.py`, `_Part.show`, `self.out.read().decode(...)`.
- **Input:** a part that prints 1.5 GB and exits 7.
- **What happens:** 20,173 characters are printed, but the parent's peak memory rose from 410 MB to 2,538 MB, and it took 6.7 s.
  Nothing limits a part's output before the 900 s deadline, so a part that prints in a loop can exhaust memory, and the parent then
  dies without its verdict.
- **What should happen:** seek to the tail and read that; the count of characters not shown then becomes a count of bytes.
- **FIX-INDUCED:** no.

## Held

- **A. No false green.** Through ci-capacity's real `_self_test`, a control of 1122 green stub records exits 0. Beside it, 16 altered summaries
  each gave exit 2: `true`/`false`, `1.0`, `1e5`, `1e0`, 100001 (as `total` and as `not_run`), a string, `NaN`, `null` for a count,
  5,000 digits, three numbers, an object, a blank line after, a red record on the summary's own line, 100,000 brackets. `-0` and a
  `\r\n` end are the same correct summary and stay green. A count of exactly 100,000 exits 4 in 100,003 lines. A red record in a part
  that is also a problem gave exit 1 with its name, before the summary, after it, and with the part exiting 0.
- **B.** Eleven combinations of problem, red, NOT RUN and green over two parts (and one part with only NOT RUN). Exit 1 whenever a case
  was red, else 2 whenever a part was a problem, else 4. Each problem is printed as CANNOT RUN with "Any case it had not recorded is
  NOT RUN", and the honest count of the other part is still printed.
- **C.** What the parent exits with, for a raise in a part's body:

  | Raise | Parent |
  |---|---|
  | `ValueError`, `MemoryError`, `KeyboardInterrupt`, `GeneratorExit`, `SystemExit` with 0, nothing or a string, a `BrokenPipeError` of the body's own | 1, one relayed red case naming it |
  | the record pipe really broken, or its descriptor closed | 2: no summary can arrive, and the part's output is shown |
  | `os._exit(0)` | 2 |
  | `Stopped` with no red case | 2 (the part exits 5) |
  | a red case off the main thread; a duplicate name | 1 |

  A `Fatal` raised by hand with no failed case would be a green part, as in any suite on `suite_stop`; nothing in ci-capacity raises one.
- **D.** Nothing left and no signal to a reaped number for: a normal end, the deadline, a raise and a real SIGINT in `record`, `Popen`
  failing with `OSError` and with `ValueError`, `argv_for` raising, `record` waiting for a part. One leader reaped elsewhere does not
  stop the cleanup of the others. Under a reaping handler the leftovers and the late signals are the stated bound (and CL-2).
- **E.** 25 hanging parts, deadline 4 s: 4.06 s. The same with 3 MB of output each: 5.19 s, 503,845 characters. A `record` of 0.3 s,
  deadline 3 s: 3.18 s. A grandchild flooding the pipe: 0.17 s when the leader exits; 6.2 s for a 5 s deadline when it hangs. 25 groups
  that a fake `kill` never ends: 7.56 s, which is the 5 s and 0.1 s for each other part.
- **F.** By syntax tree, the only cases gone from ci-capacity are the four on the old group cleanup; `suite_parts.py` cases 29 and 32 to 34
  hold their subjects. Nine `#823` cases are new: 1117 - 4 + 9 = 1122. Importing the script loads `suite_stop` and not `suite_parts`,
  which is imported only in `_self_test`, `_self_test_parts` and `_task5_cases`, all reached only by `--self-test`.
- **G.** The unmutated scratch copies were green first (`suite_parts` whole; ci-capacity's part `t5b`). Then, read by
  `parse_fail_names`: `suite_parts.json` entries for cases 23, 41, 52, 53, 54, 6 and 7, and all eleven `#823` entries of
  `ci-capacity.json`, each turned the case it names red. The five new entries turned red exactly that case and no other. Two of my own
  edits of the limit (the limit itself refused; only `not_run` limited) turned case 52 red, and one that stops the cleanup of the
  others turned case 54 red.
- **H.** The comments in `_count_tail`, `_self_test_parts` and `_self_test`, the counts 54 and 1122, the pins 63 and 489, and backlog rows
  #823 and #824 agree with the code. The exceptions are CL-1 and CL-2.

## Not checked

- Linux: everything ran on macOS only.
- The mutation entries that round 2 did not add or change were not run, except those listed under G. `check-plan-code.py --mutate` was
  not run (the brief forbids it), so neither was the early-stop routing of the ci-capacity entries.
- The eleven ci-capacity mutants ran against part `t5b` and not against the whole suite.
- The hook itself was not executed; the claim on it rests on the import check and the call sites.
- No timing of the 63 mutants for the sweep price.

VERDICT: CONVERGED
