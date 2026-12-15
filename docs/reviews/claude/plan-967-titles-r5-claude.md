Reviewed head: 8ee98e1391e7db9fa951746541a046176fcb25a3

# Round 5 (Claude half): backlog #967 plan, the round-4 fold

**Subject:** `git diff adbbc0e20 5fc505940 -- docs/superpowers/plans/`, which covers Task 4's `read_pass`, `end_pass` and
`_exited`, `REPORT_GRACE`, `REPORT_MAX`, `TITLE_PASS_BOUND` = 152 s, cases P13 to P15, mutations T4z to T4ac, and the
L1 wording. Plan file: `docs/superpowers/plans/2026-12-15-transcript-titles.md`.
**Mandate:** try to REFUTE the claim that the fold is correct. This is past round 3, so the round cap applies: anything
short of a BLOCKER is filed.

## What was run

Every run used scratch copies under `/Users/kujinlee/.claude-tmp/claude-501/s/810838017353/scratchpad/r5-967/`, a
fake binary and synthetic fixtures. There were no model calls and no server, and the mutation sweep was not run.

1. **Assembly.** I re-assembled the plan's Task 1–5 blocks into the unedited `scripts/transcript_browser.py`,
   reusing the r4 fold's assembler (`assemble2.py`, which finds each block by its first line). The result is byte
   for byte the r4 fold's `final-check.py` (`cmp`). Before the assembly, I confirmed with `cmp` that the base file
   matches the worktree's script.
2. **The suite on macOS (Darwin 25.5, Python 3.14.4).** **117/117**, rc 0, 30.0 s. This matches the plan's 117
   cases and its idle time of about 29 s.
3. **The suite on Linux** (Docker `python:3.12`, kernel from Docker Desktop's VM). **108/117.** All 9 failures are
   `CANNOT RUN — node is not on PATH`, the jsdom cases, which this environment cannot run. **P1–P15 are all green**,
   P12 included. Wall time was **359 s**, against 30 s on Darwin. See F1.
4. **Order probe** (`probe.py`): `read_pass` was driven directly against stand-in children, on both OSes.

| Child does | Darwin | Linux |
|---|---|---|
| prints report, closes stdout, lingers 0.2 s, exits **3** | `{"broken": 3}`, 0.24 s | `{"broken": 3}`, 5.24 s |
| prints report, exits 0 (exit closes stdout: exit, then EOF) | report, 0.03 s | report, 5.01 s |
| prints report, exits 5 | `{"broken": 5}` | `{"broken": 5}` |
| prints report, closes stdout, SIGTERMs itself | `{"broken": -15}` | `{"broken": -15}` |
| prints report, forks a grandchild that HOLDS stdout 3 s, exits 0 | report, 3.03 s | report, 8.02 s |
| prints report, exits 0 within the grace, a grandchild (no stdout) still alive in the group | report, 0.05 s | report, 5.03 s |
| prints report, closes stdout, never exits | `{"broken": -9}`, 2.05 s | `{"broken": -9}`, 7.01 s |
| prints a valid JSON report of exactly `REPORT_MAX` bytes | read as the report, not `big` | same |

5. **WNOWAIT mutation.** I dropped `os.WNOWAIT` from `_exited`'s `waitid`, so `_exited` reaps the child. The
   probe's "closes, exits 3" child then read as a SUCCESS (rc 0), because `Popen.wait` maps ECHILD to returncode 0.
   The suite turned red on 4.4 and P9, which read exit codes 2 and 1 as `{"broken": 0}`. So the "does not reap"
   property has cases, even though P13 itself uses only exit 0. No finding.

## The hunt questions

- **Does REPORT_GRACE plus `waitid(WNOWAIT)` fix the −9 misread in every order?** Yes. The orders tested were:
  report then exit; exit then EOF; close, then exit nonzero or by signal; close and hang. Each reads correctly on
  both OSes, and the exit status survives the non-reaping poll. With a grandchild holding stdout, the parent waits
  for EOF, which arrives when the grandchild closes the pipe. The real pass cannot build that shape: `call_model`'s
  `Popen` gives each call `stdout=PIPE`, and nothing else in the pass inherits fd 1 (plan's `call_model`, the
  `subprocess.Popen(title_argv(...), stdin=PIPE, stdout=PIPE, stderr=DEVNULL)` block). Nothing in
  `explainer-serve.py` reaps with `-1` or ignores SIGCHLD; its `waitpid` calls are all pid-specific. So `_exited`
  cannot raise ECHILD because some other caller reaped the child.
- **Is `os.waitid`/`WNOWAIT` available and correct on both OSes?** Yes: Python 3.14 on Darwin (`os.WNOWAIT` = 32)
  and Python 3.12 on Linux. Both return `None` while the child runs and keep the zombie for `end_pass`.
- **Does the byte cap misfire on a legitimate report?** No. A 1 MiB valid report is read as a report. The real
  report has seven fields, and `why` holds at most `TITLE_FAIL_STOP`-bounded fixed sentences, so it is a few KB.
- **Is the 152 s bound true of the code?** Yes. EOF can arrive at the limit, then come the grace (2), the kill loop
  (one `KILL_DRAIN`) and the reap (a second `KILL_DRAIN`). The only extras are the `sleep(0.01)` granularity, which
  the plan states, and microseconds of parsing. The over-limit and over-cap exits skip the grace. On Linux every
  pass spends the first `KILL_DRAIN` in full (F1), and that is still inside the bound.
- **Do the counts and the pin match?** Yes. Cases: 48 + 10 + 7 + 14 + 29 + 9 = 117, and 117 ran. Mutations:
  44 + 7 + 8 + 11 + 29 + 9 = 108. Task 4's table has 29 rows (`plan:1801-1831`), so 70 → 99. Task 5 goes 99 → 108.
  The total is 62 + 4 = 66, which is 64 new plus 2 re-bound. Task 4's interim count of 108 cases is also correct:
  48 + 10 + 7 + 14 + 29.
- **L1 wording.** Every "never writes" in the plan now says "the title cache" (`plan:213, 241, 339, 2228, 2266`).

## Findings

**F1 — High. On Linux, every `end_pass` spends the full `KILL_DRAIN` (5 s). The suite takes 359 s there, not 29 s,
and every CI cost figure in the plan is about 12 times too low. Not caused by the r4 fold; caused by the Phase-6
redesign (`end_pass` is unchanged since then).**
Evidence: in `plan:1573-1579`, `end_pass` loops `os.killpg(p.pid, SIGKILL)` until it raises `ProcessLookupError` or
`PermissionError`. On Linux, `killpg` on a group whose only member is the unreaped (zombie) leader returns 0, so the
loop never breaks early. The r4 fold makes that state certain on the normal path: `_exited`'s `WNOWAIT` deliberately
leaves the leader a zombie (`plan:1586-1594`). The Phase-6 code already reached the same state whenever the child
exited before EOF. MEASURED: each probe row above costs 5.0 s more on Linux than on Darwin, and the full suite
costs 359 s against 30 s. P12 alone is 40 × `end_pass`, so it takes about 200 s.
The plan already guessed at this and called it "slow, not wrong. Not measured" (`plan:2193-2196`). The cost is
real, and CI is Linux. Three of the plan's statements are Darwin-only:
- the suite's time (`plan:75`, `plan:288`);
- Task 6 Step 4's "sweep's cost for this script is about 108 × 29 s" (`plan:2101-2102`);
- the hand-timed `sweep-costs.json` entry and the `sweep-growth.jsonl` seconds that Step 4 tells the builder to
  re-time locally.

The CI sweep's shards are balanced on that cost table (`ci.yml:1224-1227`). A PR touching
`scripts/transcript_browser.py` selects all 108 mutants, and the nightly sweep runs them too. At about 360 s per
mutant, that is roughly 11 h for this one target against shards priced at 29 s a mutant. Each mutant fits under
`SUITE_TIMEOUT_CEILING` = 600 s, but the shards would blow their budgets.
This fails LOUDLY: the sweep goes over budget or CANNOT RUN. Correctness does not change: on Linux all P cases are
green and every probe row reads right. So I file it rather than block. It must be settled before Task 4 is built,
because Task 6 would otherwise record Darwin costs for a Linux CI.
Possible directions, all unmeasured:
- stop the kill loop once the leader has exited (`waitid` `WNOWAIT`) and no non-zombie member remains, read from
  `ps -o stat= -g <pgid>` or `/proc`;
- give the suite a shorter `KILL_DRAIN` (fewer seconds per pass, but not the shape);
- time the cost entry on Linux.

Each one changes `end_pass`, the component the stop condition watches. Its "FAILS IF" list (`plan:2208-2211`) does
not name this, and the finding is not caused by the fold, so it does not fire the retreat. The coordinator should
still route it consciously.

**F2 — Low. The plan's Linux paragraph and its "Linux NOT verified" bound now have a measurement they do not cite.
Not caused by the r4 fold (the paragraph predates it).**
`plan:2193-2196` should state the measurement: 5.0 s more per pass, 359 s per suite, zero wrong results. Bound 5,
"a hung child holds the lock … at most 152 s" (`plan:2174-2175`), is correct as written. On Linux, though, every
ordinary press is also about 5 s slower. The product runs on the owner's Mac, where the probe shows no delay, so
this matters for CI and for any Linux user.

**F3 — Low. P13 covers the grace only with exit status 0. Not caused by the r4 fold; this is a coverage note, and the
property is guarded elsewhere.**
A child that closes stdout and then exits NONZERO inside the grace has no case of its own. The WNOWAIT mutation
above shows that 4.4 and P9 catch the reap-instead-of-peek defect, but they do so through the normal exit order, not
the close-then-linger one. A fourth P13 child (close, linger, exit 3 → `{"broken": 3}`) would pin it directly. This
is optional.

No BLOCKER was established. The fold does what it says in every order tried, on both OSes, and its bound, counts and
pin are correct. F1 is a real CI-cost defect in the Phase-6 `end_pass`, which the fold neither caused nor fixed, and
it is filed for a decision before Task 4 is built.

VERDICT: CONVERGED
