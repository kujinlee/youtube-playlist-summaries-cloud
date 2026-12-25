Reviewed head: 308f6d04d3ced67021e65d12ae3ae91d7157a770

# Backlog #823 slice 1 and #824, round 1, Claude half

Diff: `a03ef0a22..308f6d04d`. Machine: macOS, Python 3.14.4, unless a line says otherwise. All probes ran on copies in a scratch folder.

Suites as delivered: `suite_parts` 38/38 (exit 0), `ci-capacity` 1118/1118 (exit 0), `check-selftest-counts` 129/129 (exit 0), `check-fixture-variation` 87/87 (exit 0).

## Findings

### CL-1, MAJOR: two of the 42 mutants cannot finish inside the sweep's own limit, so the mutation sweep is red on a correct tree

- **Where:** `scripts/mutations/suite_parts.json`, entries "suite_parts: records are read only once the part has exited" and "suite_parts: a part's stdout is its record pipe"; `scripts/suite_parts.py`, `_self_test_body` (`drive`'s default `deadline=90`, and case 5's `for d in (2, 10, 60)`).
- **Input:** either entry's edit, run through `check-plan-code.py`'s own `run_suite_parts` with `suite_limit(control)`.
- **What happens:** the suite has no early stop, so a mutant runs every case, and each case the mutant hangs waits out its fixed 60 s or 90 s deadline. The limit is `min(600, max(120, 20 x control))`. A run over the limit is exit 2, which `check-plan-code.py` reports as "did NOT COMPLETE ... treat this mutation as NOT CHECKED" with `ok = False`.
- **What should happen:** every entry ends inside the limit, killed by its named case.
- **Evidence:** control timed alone three times: 6.4, 6.3, 6.2 s, exit 0, so the limit is 125.2 s. Each mutant then ran ALONE:
  - records only once exited: exit 2 at 125.2 s, "CANNOT RUN ... did not finish in 125.2s. NOT CHECKED."
  - stdout is the record pipe: exit 2 at 125.2 s, the same message.
  - With no limit (other suites running beside them) they took 246 s and 228 s and were killed by their named cases, so the entries are sound and only the time is wrong. The control would have to take over 12.3 s for both to fit; the branch's own CI estimate is 11 s (limit 220 s).
- **Related:** `sweep-costs.json` prices every mutant at 11 s. "the end of a part is taken from its pipe" took 99 s, "a part does not watch for its starter" 88 s and "a problem is recorded as a red case too" 80 s, within the limit (three mutants at a time). The other 36 I ran each went red (exit 1) in under 30 s. The price, and the 963 s in `sweep-growth.jsonl`, are therefore too low.
- **Fix to consider:** give `drive` a much shorter default deadline and shorten case 5's last try, or let the suite stop at the first expected red (`MUTATION_EARLY_STOP`). Then re-time the slow mutants, not only the control.
- Not a BLOCKER: CI runs, and the verdict is a false red, not a false green.
- FIX-INDUCED no (round 1)

### CL-2, MINOR: an exception in a part's suite body is reported as CANNOT RUN (exit 2), not as the red case it is

- **Where:** `scripts/ci-capacity.py`, the child side of `_self_test` / `_count_tail`; the rule is in `suite_parts.py`'s docstring ("exit 2 ... UNLESS a case was red: then 1").
- **Input:** part `t6` whose body raises `ValueError` outside a case.
- **What happens:** `--part t6` alone exits 1 with `[FAIL] suite body ended early: ValueError`. The whole run exits 2: "CANNOT RUN — part t6: exit 1; its summary says 1/2 passed, its records say 1/1." The red shows only as `t6 |   [FAIL] suite body ended early: ValueError`. `suite_stop` counts its own red without calling `child.record`, while `finish` sends that count.
- **What should happen:** the red is relayed as a record, and the run exits 1.
- **Consequence:** the run stays red. A mutant that makes a body raise is NOT CHECKED instead of judged.
- **Evidence:** run on a scratch copy, both ways.
- FIX-INDUCED no (round 1)

### CL-3, MINOR: cases a part reports as NOT RUN are dropped by ci-capacity

- **Where:** `scripts/ci-capacity.py`, `_self_test_parts` (keeps only `.problems` of the `Outcome`).
- **Input:** a part that calls `fixture_git.not_run('three cases', 'no docker')`, with the declared count equal to the cases that ran.
- **What happens:** the part alone exits 4, "NOT RUN: three cases — no docker". The whole run exits 0 and says nothing. If the declared count includes the missing cases it exits 1 with a `[DRIFT]` line that does not say what was not run. The comment in `_count_tail` that a missing case turns the count check red is true only in that second case.
- **What should happen:** a non-zero `not_run` is printed and gives exit 4, or is refused.
- **Reach:** none today; the ci-capacity suite makes no `not_run` call. That is why this is not rated as a false green.
- **Evidence:** run on scratch stubs at both declared counts.
- FIX-INDUCED no (round 1)

### CL-4, MINOR: two ways to lose a late or cut record without a word, neither a stated bound

- **Where:** `scripts/suite_parts.py`, `_Part.why` (never looks at `self.buf`) and `run_parts` (stops reading once the leader has exited).
- **Input 1:** bytes with no newline after the summary, including a complete red record lacking only its newline. **Input 2:** a grandchild that writes a red record after its leader has exited.
- **What happens:** exit 0, no message, in both.
- **What should happen:** input 1 is "wrote something unreadable", as the docstring says. Input 2 is a stated bound.
- **Reach:** only a raw write to the pipe, or a forked descendant using the part's `Child`; `Child.record` itself always writes the newline. Adding `or self.buf` to the unreadable check keeps all 38 cases green, so no case binds this either way.
- **Evidence:** both driven through ci-capacity's real `_self_test` over stub parts.
- FIX-INDUCED no (round 1)

### CL-5, MINOR: two ways a started process outlives `run_parts`, neither a stated bound

- **Where:** `scripts/suite_parts.py`, `_exited`/`_end`, and `_start`. The docstring says "However `run_parts` ends ... the process group of every part it started gets SIGKILL".
- **Input 1:** SIGCHLD ignored in the starter, a leader that exits, a living grandchild in its group. `_exited` marks the leader reaped, so `_end` skips the group: 1 of 2 processes still alive 1 s later. The part itself is reported as a problem.
- **Input 2:** `KeyboardInterrupt` between `Popen` and `started.append`. `_end` never learns of the part: 2 of 2 processes still alive 2 s later. They end when the starter does.
- **What should happen:** input 2 is closed by recording the process before anything can raise; input 1 is stated as a bound, since skipping a reaped leader's number is right.
- **Evidence:** both run with harmless sleeping stubs, which I then ended.
- FIX-INDUCED no (round 1)

### CL-6, MINOR: `deadline_s` can be overrun by far more than the 5 s of cleanup when `record` is slow

- **Where:** `scripts/suite_parts.py`, `_Part.read` (20 rounds of 64 KiB with no look at the deadline).
- **Input:** a part writing records without end, `record` taking 0.5 ms, `deadline_s=3`.
- **What happens:** the call returned after 67.2 s, having relayed 84,844 records.
- **What should happen:** the deadline is checked between rounds, or the bound is stated: deadline, plus up to about 1.3 MiB of records per part and read times the cost of `record`, plus 5 s.
- **Reach:** not ci-capacity's 1118 records. The wait is bounded, not endless.
- FIX-INDUCED no (round 1)

### CL-7, MINOR: on a Python without `os.waitid` the suite reports a red case and names neither the call nor the version

- **Where:** `scripts/suite_parts.py`, `_exited`; the docstring states the need, the program does not.
- **Input:** `/usr/local/bin/python3.12` on macOS, and `/usr/bin/python3` (3.9.6).
- **What happens:** `ci-capacity.py --self-test` prints `[FAIL] suite body ended early: AttributeError`, `0/1 self-test cases passed`, exit 1. `suite_parts.py --self-test` ends in a traceback, exit 1.
- **What should happen:** CANNOT RUN, exit 2, naming `os.waitid` and the Python version.
- Not a regression: the old ci-capacity runner used `os.waitid` too.
- FIX-INDUCED no (round 1)

### CL-8, MINOR: behaviour no case binds, and six cases no mutation binds

- **Where:** `scripts/suite_parts.py` cases and `scripts/mutations/suite_parts.json`.
- **Edits that keep 38/38 green:**
  - the check of the parts' total ignores `not_run`;
  - SIGKILL sent once instead of up to 20 times;
  - the wait for the groups' end removed, though the docstring promises it;
  - `show` splitting on `"\n"` instead of `splitlines()`, after which a `\r` or `\x85` in a part's output can put `[FAIL] ` at the start of a line for `parse_fail_names`.
- **Cases with no manifest entry:** 6, 8, 13, 14, 24, 31. Each CAN fail: each went red for two breaks of mine. What is missing is protection against a later weakening of the case.
- **What should happen:** a case for the total with `not_run` and for `\r`/`\x85` at least, and an entry for each of the six cases.
- FIX-INDUCED no (round 1)

## Held

- **A.** ci-capacity's real `_self_test` over stub parts gave the right non-zero exit for: a crash before, between and after cases; an exception or SIGSEGV after the summary; two summaries; a record after the summary; every false `ran`/`passed`/`not_run`/total tried; red records of 70 KB and 2 MB; a 200 KB name; 50,000 records; a closed pipe; no parts; the same part twice; a deadline cut; a part that cannot start; death by signal; a program that never calls `child()`. A crash after a red gives 1, a crash without one gives 2. Exceptions: CL-3 and CL-4. A negative `not_run` in a summary is accepted (`finish(2, 2, -1)` with exit 0: no problem, `Outcome.not_run == -1`); no caller can send one today.
- **B.** Names with newlines, surrogates and duplicates arrive intact. Output holding `[FAIL]`, a summary line, `\r`, `\x85`, `\u2028`, `\x0b`, `\x1c` and a `suite_stop:` line was never read by `parse_fail_names` as the parent's. Exception: CL-2.
- **C.** No reader takes exit 2 as green:
  - `check-plan-code.py`: `if rc == 2:` then `ok = False`, "treat this mutation as NOT CHECKED"; a control needs exit 0.
  - `check-selftest-counts.py`: `if rc != 0:` returns a problem. Its text, "its own cases are red", is inexact for 2.
  - `gates-for-pr.py` `status_of`, used by `pre-ci-gates.py`: `return {0: "PASS", 2: "CANNOT RUN"}.get(rc, "FAIL")`.
  - `ci.yml` runs `python3 scripts/ci-capacity.py --self-test` as a step, so any non-zero exit fails it.
- **D.** Nothing was left after: a finished leader with a living or forking grandchild, a deadline, a raise out of `record`, or a raise inside `_end`. With the starter ended by SIGTERM, SIGKILL, SIGHUP or SIGINT, the group was gone within 0.52 s. A reaped leader is not signalled (case 34). Exceptions: CL-5.
- **E.** No deadlock found: a grandchild holding the pipe (0.1 s), one flooding it without a newline beside a hung leader (4.9 s for a 4 s deadline), a full pipe, 300 MB of stdout (0.9 s, 20,125 characters shown). Bound: CL-6.
- **F.** Four case names went from ci-capacity ("T4 fold R2-M1", "T5 carry-over" L1, L2, L3); five `#823:` cases came. suite_parts cases 29, 33 and 34 cover the four, and the two retired mutations' equivalents there are killed. All six new ci-capacity mutations are killed by their named case. A mutant run stops at the first expected red (exit 5), and a stop at the first case took 1.6 s. Importing `ci-capacity.py` does not import `suite_parts`; its two imports are inside self-test functions, so the hook path does no extra work.
- **G.** No shipped file imports `suite_parts`; only its mutation manifest is in a shipping set.
- **H.** Each of the 38 cases went red for at least two breaks.
- **I.** The counts are true (38 cases, 1118 cases, 42 and 484 manifest entries), and so are the backlog #823 and #824 cells. The comments and messages that are not exact are named in CL-1 (price), CL-3, CL-5 and CL-8.

## Not checked

- Nothing ran on Linux. That `os.waitid` with `WNOWAIT`, `killpg`, `set_blocking` and `pass_fds` behave the same on Linux with Python 3.12 is from documentation only.
- `check-plan-code.py --mutate` was not run (the brief forbids it). CL-1 calls its `run_suite_parts` and `suite_limit` directly. CI's own timing is unknown.
- The mutation "a part whose starter is gone kills the group it is in, its own or not" was not run, because it could signal a group I did not start.
- With SIGCHLD ignored, the kernel reaps a leader at exit, so `_end` could in theory signal a reused number in a very small window. Reasoned, not reproduced.
- How the 963 s in `sweep-growth.jsonl` was computed; `check-sweep-growth.py` was not run.

VERDICT: NOT CONVERGED
