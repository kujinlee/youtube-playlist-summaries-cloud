# Architecture review (Phase 6) — a self-test split into parallel child processes (`parallel-parts`, PR #702 and PR #703)

- **Subject:** the code that runs one `--self-test` as several child processes and merges their results. Two
  implementations exist, both written 2026-12-05:
  - PR #702 (backlog #811 S1 Task 4), `scripts/ci-capacity.py` at `e236fcee`: `_self_test_parts`, `_pump`,
    `_end_groups` (lines 2251–2356), 11 named parts.
  - PR #703 (backlog #822), `scripts/explainer-serve.py` at `01307119`: `_shard_of`, `_shard_parent`, `merge_shards`,
    `_run_shards` (lines 5306–5419 of that commit), 6 modulo shards.
- **Armed by:** THRASHING in component `parallel-parts` of `build-811-t4`. Round 2 carried R2-CX-M1 (fix-induced by the
  parallel split) and round 3 carried R3-CL-L1 (fix-induced by the R2-CX-M1 fold).
- **Read first:** `CONTEXT.md` (→ *Control*, *Mutation*, *Cannot-run*); `docs/adr/` 0001–0016 (ADR-0014 governs; none
  re-litigated); `docs/reviews/codex/build-811-t4-r2-codex.md`, `docs/reviews/claude/build-811-t4-r3-claude.md`,
  `docs/reviews/coordinator/build-811-t4-r{2,3}-coordinator.md`.
- **Changed by this review:** nothing tracked. Every experiment ran in `git archive` copies outside the repository.
- **Tagging:** **[M]** measured in this review by running the thing (macOS, Python 3.14.4, 12 cores); **[I]** inferred
  from reading the quoted lines. Line numbers are `e236fcee` unless a commit is named.

## Conclusion

**A WRONG HOME, NOT A WRONG ALGORITHM. One shared module removes the class, and neither PR has to wait for it.**

The three review findings are not new. Each is a lesson this repository had already paid for in a sibling script, and
`ci-capacity.py` paid again because the process-group lifecycle is written by hand in each script that needs it:

| Finding on PR #702 | Where the same lesson is already written |
|---|---|
| R2-CX-M1: a crashed leader's group is never killed | `scripts/session-state.py:189` (`_run`: "that group is killed when the call ends, for ANY reason", PR #425 r2) |
| R3-CL-L1: `killpg` on a pid already reaped | `scripts/check-selftest-counts.py:497` ("The leader is NOT reaped until after the SIGKILL, so the group id cannot be reused"); `scripts/explainer-serve.py:8159` (backlog #748 r1: no `finally` cleanup signals a bare pid, with an AST case that enforces it) |
| R3-CL-L2: `PermissionError` on a zombie-only group on macOS | `scripts/check-stalled-work.py:251` ("r3 F4: on macOS killpg raises PermissionError when the group holds only the zombie leader") |
| R3-CL-L3: deleting the cleanup call passes every case | ADR-0014: the caller takes its world from module globals, so no case can drive it |

`start_new_session` with `os.killpg` appears together in 14 files under `scripts/` [M: grep]. `ci-capacity.py` itself holds two
separate copies (`deadline_run` at line 265, `_self_test_parts` at line 2312). [I] The copies read for this review (7 of the 14) do not agree on all four of:
kill before or after the reap, which errors are tolerated, whether the kill is conditional on `poll()`, and what
happens to the pipes.

The second cause is ADR-0014's. `_self_test_parts` reads its parts, its child's argv and its deadline from module
globals, so the suite cannot run it on a stub. This review measured the result: three one-line edits to it, one of
which turns a red suite green, pass all 606 cases (finding F2).

## Diagnosis — why the fixes kept inducing findings

| Step | Commit | What it did about child lifetime | What that left |
|---|---|---|---|
| 1 | `3db28f4e` | `subprocess.run` per part in a thread pool, output merged at the end (the same shape as PR #703 today) | no early stop |
| 2 | `22f4cb19` | early stop needs each case as it happens: `Popen(start_new_session=True)`, a reader thread per part, `killpg` only `if proc.poll() is None` | R2-CX-M1: a crashed leader's group is skipped |
| 3 | `5d929610` | `killpg` every started part, exited or not, tolerating `ProcessLookupError` and `PermissionError` | R3-CL-L1 (the pid was reaped at line 2327 first) and R3-CL-L2 (the new `PermissionError` arm has no case) |
| 4 | Task 5 brief | L1's proposed fix: `killpg` at the end of the part's output, before `wait()`; skip a reaped leader | [I] a part whose descendant holds its stdout never reaches end of output, so that kill runs only at the 900 s deadline |

Each fold was correct for the finding it answered. Each changed one of the four choices above without the other three
in view, because they are not in one place and no case can drive the function that makes them.

## Findings

### F1 — High (structural) · the process-group lifecycle of a parallel self-test has no owner

- **Evidence.** The table in *Conclusion*. Two implementations of the same job were written on the same day and share
  no line. `ci-capacity.py:252` says of its other copy that it is "the pattern of `Budget` in check-stalled-work.py":
  the pattern is copied by citation, not imported.
- **Recommendation.** One module owns it (see *Design*). This review does not recommend migrating the other single-child copies
  now. They run one child, not a set, and each has converged. File it (row C below).

### F2 — High · `_self_test_parts` decides the suite's verdict and no case reaches it

- **Evidence [M].** In full-tree copies of `e236fcee`, each edit alone, `python3 scripts/ci-capacity.py --self-test`:

  | Edit to `_self_test_parts` | Result |
  |---|---|
  | control, no edit | rc 0, 606/606, 11.0 s |
  | line 2329 `if m is None or … :` → `if False:` (a crashed, short or contradicting part is never reported) | rc 0, 606/606 |
  | lines 2321–2324: the deadline branch records nothing | rc 0, 606/606 |
  | line 2336 `st.record(name, passed, detail)` → `st.record(name, True, detail)` | rc 0, 606/606 |
  | control with one planted red case (`T4 fold R2-M1…` forced to fail in the child) | rc 1, 605/606 |
  | the line-2336 edit with the same planted red case | **rc 0, 606/606, no `[FAIL]` line** |

- The manifest has 2 entries for this machinery out of 237, both on `_end_groups` [M]. R3-CL-L3 is one instance of
  this finding, not a separate one.
- The declared-count tail (`_count_tail`) is a second net for a short run: in a copy missing files, a crashed part
  under the first edit still ended rc 1 with `[DRIFT] the docstring declares 606 cases; 420 ran` [M]. It is no net for
  the line-2336 edit, where the count is right and the verdicts are wrong.
- **Not a wrong verdict today:** the control with a planted red case goes red [M]. It is unguarded, not broken.
- **Recommendation.** The runner takes its parts, its child command and its deadline as parameters, and a suite drives
  it on stub children (ADR-0014). In the shared module this is written once.

### F3 — Medium · PR #702's parts leave their caller's process group, which every caller relies on

- **Evidence [M].** A part made to hang (`time.sleep(90)` in part `t3a`), the suite started in its own session, then:

  | What the caller does at its limit | PR #702 (`ci-capacity.py`) | PR #703 (`explainer-serve.py`) |
  |---|---|---|
  | SIGKILL the group (`check-selftest-counts.py:486` `run_self_test`, `check-merge-ready.py:1692`) | the hung part is alive 14 s later | nothing left 0.3 s later |
  | SIGKILL the direct child only (`check-plan-code.py` `run_suite_parts`: `subprocess.run(…, timeout=cap)`) | the hung part is alive 18 s later | the hung shard is alive 18 s later |
  | SIGKILL the direct child, nothing hung | the parts end within 6 s, on a broken pipe at their next relayed case | the shards end within 6 s, at their next case's parent check |

- `start_new_session=True` at line 2312 is the `setsid` that 9 scripts and `CLAUDE.md` state as their bound ("a
  process that leaves its group is not killed"). Both scripts are in `check-selftest-counts.py`'s `POPULATION` (lines
  193 and 338), so that gate's group kill no longer contains `ci-capacity.py`'s suite.
- `SELF_TEST_PART_TIMEOUT_S = 900` is above the harness's ceiling (`SUITE_TIMEOUT_CEILING = 600`,
  `check-plan-code.py:133`), so under the harness the parent is always killed before its own deadline can fire [I].
- **Recommendation.** Own groups are right (they are what makes R2-CX-M1 fixable). They need the other half: each
  child ends its own group when its starter is gone. PR #703 has the idea (`I/K@PID`, `os.getppid()`), checked only
  between cases; a watcher thread in the child covers a hung case too.

### F4 — Medium · PR #703 has no deadline and cannot reach a crashed shard's descendants

- **Evidence [I]**, `01307119:scripts/explainer-serve.py`: `_run_shards` waits with `rc = p.wait()` (line 5394, no
  timeout); its `finally` kills only `if p.poll() is None`, with `p.kill()` on the leader alone (5400–5403). The
  shards are in the suite's own group, so there is no group the suite could kill without killing itself. This is
  R2-CX-M1 again, in the other file, on a suite whose cases start real servers.
- `_run_shards` is not drivable either: its only call is `_self_test` (line 5304). Its residue is small (start, wait,
  read, print), because the accounting is the pure `merge_shards`.
- **Recommendation.** Accept for the merge (the caller's limit bounds it, and a group kill does reach the shards);
  remove by migration.

### F5 — Low · the two disagree on what a crashed part is, and `CONTEXT.md` says a third thing

- PR #702 records a crash as a FAILED case, `part <name> finished` (rc 1). PR #703 prints `CANNOT RUN` and returns the
  shard's own rc, "1 for a traceback", else 2 (`merge_shards` docstring). `CONTEXT.md` → *Cannot-run*: "a third
  outcome, distinct from pass and from fail". Neither is wrong for a reader of the exit status (both are red). The
  decision is unwritten (see the last section).

### F6 — Low · PR #702's relay shares stdout with whatever a case prints

- `_self_test_parts` tells a case record from text by the prefix `ci-capacity case ` and a tally by a regex on any
  line (2333–2338) [I]. A case whose child prints such a line is counted. PR #703's last-line summary has the same
  shape and is cross-checked against the shard's rc and the registered total. A dedicated descriptor
  (`pass_fds`) for records removes it.

## Which implementation is closer to right

Neither. They are right about different halves, and the halves do not overlap.

| Concern | PR #702 `ci-capacity.py` | PR #703 `explainer-serve.py` |
|---|---|---|
| Merge of results | inline in the spawn loop, unguarded (F2) | **right:** pure `merge_shards`, 6 cases, 3 mutations |
| Every case ran exactly once | by the declared total and duplicate names only | **right:** registered total equals the sum of `ran`, totals agree |
| An rc that contradicts the counts | checked at line 2329, unguarded | **right:** checked and guarded |
| Deadline on the children | **right:** one monotonic deadline (line 2316) | none (F4) |
| A crashed child's descendants | **right** since the r2 fold (`_end_groups`) | unreachable (F4) |
| The caller's group kill reaches the children | no (F3) | **right** |
| Children stop when the starter dies | by accident (broken pipe) | **right** between cases; not for a hung case |
| Early stop (backlog #481) | **right:** cases relayed live into the one reporter | not possible: output is read after all shards end |
| Partition | **right:** named parts, stable when a case is added | `i % K`: one new case moves every later case to another shard [I] |
| Kill ordering | kills after the reap (R3-CL-L1) | never signals a bare pid (backlog #748's rule) |

PR #703 is the safer of the two as merged code: its failure modes are bounded by the caller. PR #702 is the more
capable, and the design below is PR #702's lifecycle with PR #703's accounting.

## Design — `scripts/suite_parts.py`

Named beside `scripts/suite_stop.py`, whose reporter it feeds. One entry, its world as parameters (ADR-0014):

```
run_parts(parts, argv_for, record, *, deadline_s, env=None) -> None
```

- `parts`: names. `argv_for(name)`: the child's command. `record(name, passed, detail)`: the caller's reporter
  (`st.record` for an early-stop suite, a plain counter for `explainer-serve.py`).
- **Spawn:** each child in its own session, with a record pipe passed by `pass_fds` (F6) and the starter's pid.
- **Child side**, `suite_parts.child(...)`: writes one JSON record per case and a final summary
  (`total`, `ran`, `passed`, `not_run`) to the record pipe; a daemon thread ends the child's own group when
  `os.getppid()` is no longer the starter (F3).
- **Deadline:** one monotonic deadline for all parts.
- **End of every run, for any reason:** each started group gets SIGKILL **while its leader is unreaped**, tolerating
  `ProcessLookupError` and `PermissionError`, then the leader is reaped with a bounded drain. One function, called
  from one `finally`. A leader is reaped nowhere else.
- **Accounting:** PR #703's `merge_shards`, moved and made incremental: a part with no summary, a summary that
  disagrees with the records relayed, an rc its counts do not give, or totals that do not add up is reported through
  `record` under one fixed name per part, and the module's return says CANNOT RUN (F5 decides the rc).
- **Its own suite** drives `run_parts` on stub children (a few lines of Python each, no git, no server).

### What it removes

| Finding | After |
|---|---|
| R2-CX-M1 | one case: a stub whose leader exits 7 with a sleeping grandchild; asserted gone at return |
| R3-CL-L1 | impossible by construction: the kill precedes the only reap, and an unreaped leader holds its pid |
| R3-CL-L2 | one case: a stub that has exited and is not reaped; the cleanup returns normally |
| R3-CL-L3, F2 | the cleanup call, the crash report, the deadline report and the relayed verdict are each a manifest entry over stub children |
| F3 | one case per caller behaviour: starter SIGKILLed while a stub hangs; the stub is gone within a bound |
| F4 | `explainer-serve.py` gains the deadline and the group kill by importing them |
| F6 | records travel on their own descriptor |

### What it does not remove

- A descendant that calls `setsid` itself is still not killed. That is the repository's stated bound, unchanged.
- The single-child copies of the pattern in the other scripts stay (row C).
- Process-lifecycle code stays subtle. The module makes its mistakes cost one review instead of one per script.
- Parallel parts multiply a suite's processes by its part count. With three sweep copies at once the 11 parts run
  26–28 s against 10–11 s alone (the PR's own timing, `scripts/sweep-costs.json:13`). The module does not change that.

### Cost — ESTIMATES, none measured

| Item | Estimate | Basis |
|---|---|---|
| Module | about 200 lines of code, 200 of suite | the two implementations are 105 and 110 lines; `suite_stop.py` is 687 with its suite |
| Its suite | 15 to 20 cases, a few seconds | stub children only; `suite_stop.py`'s 31 cases run 1.2 s |
| Its manifest | about 20 mutations at about 5 s: about 110 s of sweep | `suite_stop.py`: 22 mutations priced 2 s |
| Removed from `ci-capacity.json` | 2 mutations at 41 s: 82 s | counted [M] |
| Removed from `explainer-serve.json` | 3 or 4 mutations at 81 s: 243–324 s | counted at `01307119` [M] |
| Net sweep | lower by roughly 200–300 s | the three rows above |
| Registration | `POPULATION` in `check-selftest-counts.py`, `expected_mutations.py`, `sweep-costs.json`, one `sweep-growth.jsonl` row, a caller for `check-ratchet-contract.py` | the lists `suite_stop.py` is in |

A possible gain, not costed: `explainer-serve.py` is the sweep's most expensive target at 81 s for each of 218
mutations (`01307119:scripts/sweep-costs.json`). It cannot adopt early stop while its shards report only at the end.
Through `run_parts` its cases arrive live, so it could.

## RECOMMENDATION

1. **PR #702 merges as-is.** Every finding is in the self-test's runner, none in the gate. The suite's verdict is right
   today (control with a planted red case: rc 1 [M]). The Phase 6 gate is answered by this document.
2. **PR #703 merges as-is.** It restores a control that is over its 120 s limit now. Its gaps (F4) are bounded by its
   caller.
3. **Task 5 of backlog #811 does NOT fold R3-CL-L1, L2 or L3 into `ci-capacity.py`.** Remove them from its brief. A
   fourth in-place fold of `_end_groups` is the thrashing this review was armed to stop, and step 4 of the diagnosis
   table shows the proposed L1 fix already has a gap. Task 5 should not edit lines 2251–2356.
4. **Build `scripts/suite_parts.py` as its own slice** (row A), after PR #702 and PR #703 merge, in parallel with
   Task 5 (disjoint lines of `ci-capacity.py`; the slice that lands second merges master in). Order inside the slice:
   the module with its suite and manifest; migrate `ci-capacity.py` (it deletes `_pump`, `_end_groups`, the loop and
   2 manifest entries); migrate `explainer-serve.py` (it deletes `_run_shards` and `merge_shards`, keeps `_shard_of`).
5. **No third script splits its self-test by hand** before row A lands. If one must (a control over its limit), it
   copies PR #703's shape, not PR #702's: it fails safe under a caller's kill.

## Backlog rows to file

- **A** 🟠 **A self-test split into child processes has two hand-written runners and no owner; build
  `scripts/suite_parts.py` and migrate `ci-capacity.py` then `explainer-serve.py`** — Phase 6 2026-12-05
  (`parallel-parts`) F1/F2/F4; supersedes R3-CL-L1, L2, L3 of `build-811-t4`.
- **B** 🟠 **`ci-capacity.py`'s `_self_test_parts` is reached by no case: recording every relayed failure as passed
  survives 606/606 and turns a red suite green** — Phase 6 F2; closed by row A's migration, filed separately so it is
  not lost if A slips.
- **C** 🟡 **`start_new_session` + `killpg` is written by hand in 14 scripts, which do not agree on kill-before-reap,
  tolerated errors and pipe handling** — Phase 6 F1; not for now, trigger: the next review finding in any of them.
- **D** 🟡 **`ci-capacity.py`'s parts leave the caller's process group, so `check-selftest-counts.py`'s and
  `check-merge-ready.py`'s group kill no longer contains a hung part (measured alive 14 s after)** — Phase 6 F3;
  closed by row A.
- **E** 🟡 **A crashed part of a split self-test is rc 1 in both runners while `CONTEXT.md` calls cannot-run a third
  outcome: decide and write it** — Phase 6 F5; a decision, to be settled in row A's spec.
- **F** 🟡 **`explainer-serve.py` could adopt mutation early stop (backlog #481) once its shards report cases live:
  218 mutations at 81 s** — Phase 6, an opportunity; depends on row A.

## What was decided this milestone that is not written down

1. **Self-test parallelism is now the lever for fitting the mutation sweep.** Two suites took it on one day. Nothing
   says when a suite may split, who prices the extra processes, or that the runner must be shared.
2. **A part may leave its caller's process group.** PR #702 decided it at line 2312. It contradicts the bound that
   `CLAUDE.md` and 9 scripts state, and no document records the exception.
3. **A crashed part is a failure (rc 1), not a cannot-run (rc 2).** Both PRs chose it, differently worded (F5).
4. **Parts are named and fixed (PR #702) or `i % K` (PR #703).** Each PR's comment gives its own reason; neither
   mentions the other.
5. **The part count is a constant, never the core count** (`explainer-serve.py`'s comment says so; `ci-capacity.py`
   does it silently). So a suite's local time and its CI time diverge by design, and prices are taken with three
   copies at once.
6. **Round-3 Lows were deferred to "the next task that edits the file".** That routes a component's thrashing into
   another task's brief, where the arming condition no longer counts it.

## Verification — what this review ran, and what it did NOT

| Check | Result |
|---|---|
| `ci-capacity.py --self-test`, full-tree copy of `e236fcee` | rc 0, 606/606 |
| Three hand edits to `_self_test_parts`, each alone | each rc 0, 606/606 (F2) |
| Planted red case, with and without the line-2336 edit | rc 1 without, rc 0 with (F2) |
| Starter SIGKILLed, direct child only, nothing hung, both scripts | children gone within 6 s in each |
| Starter SIGKILLed, direct child only, one part hung, both scripts | 1 process left in each |
| Starter's group SIGKILLed, one part hung, both scripts | PR #702: 1 left; PR #703: 0 left |

**NOT RUN:** anything on Linux (the `killpg` errno for a zombie-only group is macOS-measured by round 3, not here);
the mutation harness itself (`--mutate`); `explainer-serve.py`'s full suite unmodified to completion; the claims
tagged [I], which are from reading; every number in *Cost*, which is an estimate. The scratch copies were left with
no process running (checked with `pgrep`).
