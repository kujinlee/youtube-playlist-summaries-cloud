Reviewed head: 69ed669124e94bbbdbe0f3688918fdc217e5dc10

# fix-878-serve-flake, round 1, Claude half

Scope: `git diff f80fc68e..69ed6691`. All runs were on macOS with a load average of about 360 to 400. The Docker daemon did not
answer, so nothing ran on Linux.

The product fix holds: I could not make `start` accept a listener that is not ours, or wait without a limit. The port
reservation holds too. One existing timing case is now easier to turn red with a short pause, which is the kind of
flake this branch sets out to remove.

## Findings

### CL1-M1 — a pause of under a second now reds the backlog #861 patience case, which f80fc68e passed

- Severity MEDIUM. BLOCKER: no (a false red, not a false green). Caused by this branch: yes.
- Where: `scripts/explainer-serve.py:10322-10332` (`_patience_spent`, the assertion `round(time.monotonic() - began)`
  equal to 2 and 3), through `patient_identity` at 2393-2402.
- Cause: before, an overrun in one try shortened the next, because all tries shared one clock deadline. Now each try is
  charged its allowance, so overruns add up. The case still requires the total to round to the patience, so 0.5 s of
  overrun reds it.
- Input: a silent listener, with the asking process frozen (SIGSTOP) 1.4 s into the first 1.5 s try, for 0.75 s. I ran
  the case's timing expression alone, not the whole suite. Two runs of each gave the same verdicts:

| patience | frozen | f80fc68e | 69ed6691 |
|---|---|---|---|
| 2 s | 0.75 s at 1.4 s | 2.16 s, green | 2.65 s and 2.67 s, RED |
| 3 s | 0.75 s at 1.4 s | 3.00 s, green | 3.65 s and 3.66 s, RED |
| 2 s | 0.75 s at 0.3 s (inside the try) | 2.00 s, green | 2.00 s, green |
| 2 s | 6 s at 1.4 s | 7.41 s, RED | 7.91 s, RED |

- The last row is older than this branch, but it matters for backlog #914: if runner pauses are the cause, as the commit
  infers, this case stays red under the same pause.
- It did not go red in my four full suite runs. The pause has to cross the end of a try by at least 0.5 s.
- Fix: stop asserting a wall-clock upper limit here. The modelled-clock cases already fix the number and length of the
  tries. Keep the real listener for the lower limit (at least the patience, less a small margin) and the None, or count
  the tries with a recording `ask`. Keep the quick non-JSON answer as a count of one ask, not a rounded 0 s.

### CL1-L1 — the SUITE_PORTS case goes red on a machine whose ephemeral range includes 20000-29999

- Severity LOW. BLOCKER: no. Caused by this branch: yes (new case).
- Where: `scripts/explainer-serve.py:8768-8772`, the `_handed_out(50) & set(SUITE_PORTS)` term.
- Input: Linux with `net.ipv4.ip_local_port_range = 1024 65535`. COMPUTED, not run: each bind(0) lands in the range with
  probability about 0.155, so 50 of them miss it with probability about 0.0002, and the suite is red nearly every time.
  With a partial overlap (29000-60999, about 3%) it is red in about 80% of runs, so it is also not deterministic.
- The case name says "nor a port bind(0) hands out here", so a red may be intended. Nothing says what the reader should
  do about it, and f80fc68e's suite has no such case.
- Fix: say in the comment that this red is intended and what it means, or keep only the fixed comparison
  (`SUITE_PORTS.stop <= 32768`), which alone kills the range mutation.

### CL1-L2 — running out of file descriptors is reported as "no free port"

- Severity LOW. BLOCKER: no. Caused by this branch: yes.
- Where: `scripts/explainer-serve.py:1849-1860`. `except OSError` treats every error as "port taken".
- Input: RLIMIT_NOFILE 30, then `suite_port()` in a loop. Observed: 26 ports given, then
  `RuntimeError: no free port in range(20000, 30000)`, after trying all the numbers. The real cause is EMFILE.
- It does not affect the suite at the macOS default: the full self-test passed 531/531 under `ulimit -n 256`.
- Fix: continue only on EADDRINUSE (and EACCES), and let any other error propagate.

## The claims, one by one

- (a) Holds. Through the real `start`, listeners that are not ours were all refused with rc 3: silent 5.34 s, dripping
  5.12 s, closing at 1.4 s 4.82 s, closing at 1.2 s 1.42 s, a forged late answer 1.95 s. The base gave the same verdicts
  in similar times. At the default patience there are at most four tries (1.5, 1.5, 1.5, 0.5 s). Each try has one
  deadline, so only the pauses themselves add time. `classify_listener` is unchanged.
- (b) Reproduced, freezing only my own server and second start. One 6 s pause: base rc 3, head rc 0. Two 6 s pauses: base
  rc 3, head rc 0. A 2 s pause and no pause: rc 0 on both. One run of each. Freezing a first start and its child for 11 s
  at the first probe after the fork also gave rc 0 on the head.
- (c) Holds. Eight processes holding 200 ports each got 1,600 distinct numbers. The socket is not inheritable, so an
  exec does not carry it. A plain fork does: the number stays reserved until that child exits. That only keeps one
  number out of use, so it is not a finding. Two full suites run at once both passed.
- (d) By reading only, for Linux. Neither bind sets SO_REUSEADDR, so a port in TIME_WAIT or held by another program is
  skipped, which is the safe direction. The server binds IPv4 loopback only, as the probe does. For ranges see CL1-L1.
- (e) Holds. Every remaining bind(0) site in the self-test keeps its own listener open on the port. The closed-port case
  now uses a reserved port nothing listens on, so it still tests a refused connection.
- (f) All five new mutations are killed by the case they name. For flakes see CL1-M1 and CL1-L1.
- (g) The re-anchored mutation is killed by its named case. Its effect is now smaller: extra asks, not the whole
  patience, and its new name says so. The other backlog #861 mutation (asks only once) is still killed by the stalled
  server case. The commit message says both CI causes are inferred and that the #878 fix was not measured on Linux.

## Commands run

| Command | Result |
|---|---|
| `python3 scripts/explainer-serve.py --self-test`, run 1 | rc 0, 531/531 |
| the same under `ulimit -n 256`, run 2 | rc 0, 531/531 |
| two at once, runs 3 and 4 | rc 0 and rc 0, 531/531 each |
| pause probe, base and head | as in (b) |
| listener probe, base and head | as in (a) |
| reservation probe (8 processes, fork, exec, descriptor limit) | as in (c) and CL1-L2 |
| patience timing probe, base and head, twice | CL1-M1 |
| the 8 backlog #878, #914 and #861 R1-1 cases on a scratch copy: control, then 7 mutations | control rc 0; 7 of 7 killed by the named case |
| `check-selftest-counts.py --only scripts/explainer-serve.py` | first try stopped at my 32 s limit; re-run rc 0 |
| `check-fixture-variation.py`, `check-ratchet-contract.py` | first try stopped at my 32 s limit; re-run rc 0 each |
| `check-sweep-growth.py`, `sweep-costs.py --fit`, `check-reference-namespace.py`, `anchor_resolve.py` | rc 0 each |

No run ended INCOMPLETE or printed a CANNOT RUN verdict, so the earlier "2/3 passed" result was not reproduced or explained.

NOT RUN: anything on Linux (`docker version` gave no answer in 15 s); a machine with a changed ephemeral range; the other
280 mutations; `check-docs.py`.

VERDICT: NOT CONVERGED
