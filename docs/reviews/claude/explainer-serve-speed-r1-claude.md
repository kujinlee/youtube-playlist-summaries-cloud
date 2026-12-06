Reviewed head: 01307119d009f0b4741eab60474534438177afa6

# explainer-serve-speed (backlog #822, PR #703) — round 1, Claude half

Subject: `git diff origin/master...01307119` (origin/master = ce26c326). Design questions already filed as
backlog #823–#828 are not re-reported.

## Findings

### R1-CL-H1 — HIGH: the dispatch change makes `check-plan-code.py --self-test` red (the #481 adopters case)

- **Where:** `scripts/explainer-serve.py` `main()`, `if a.self_test or a.suite_shard:` (diff hunk at old line 8445).
- **Evidence:** `check-plan-code.py --self-test` at this head: `601/605 passed`, rc 1. Three of the four reds
  are environmental (this worktree has no `node_modules`). The fourth is caused by this diff:
  `[FAIL] ⭐ #481 r3 M1: the four adopters' REAL dispatch (...) opts in: got [('explainer-serve.py', (False,
  'opted in, but it reaches the entry `self_test` as an attribute; `stop_routing` reads the exit path in the
  plain form only')), ...]`. Controlled: `opts_in(<source> + "\nMUTATION_EARLY_STOP = True\n")` over
  `git show origin/master:scripts/explainer-serve.py` returns `(True, None)`; over the head file it returns
  `(False, 'opted in, but it reaches the entry `self_test` as an attribute; ...')`. So the PR turns a
  check-plan-code case red in CI, and if explainer-serve later opts in to early stop (#481), it is refused
  as a load problem.
- **Fix:** keep the plain form `opts_in` accepts: `if a.suite_shard: return _self_test(a.suite_shard)` on its own
  line, then the unchanged `if a.self_test: return _self_test()`. Re-run `check-plan-code.py --self-test` and
  read that case. (Related, not a finding: if explainer-serve ever opts in, the `--suite-stop` argument the
  parent gets is not passed on to the shards. The fix above does not change that.)

### R1-CL-H2 — HIGH: new mutation 1 ("a shard runs every index i % K == 0") cannot be attributed, so the sweep reports it as a failure

- **Where:** `scripts/mutations/explainer-serve.json`, entry `backlog #822: a shard runs every index i % K == 0, ...`.
- **Evidence:** I applied the entry to a `git archive` copy outside the repository and ran `--self-test`: rc 1, and the
  expected case `#822 _shard_of: K shards run every index exactly once, ...` is printed as `[FAIL]` **6 times**
  (`grep -cxF` = 6; for comparison, mutations 2, 3 and 4 each print it once). The mutant makes every shard run
  shard 0's indices, so the pure case runs, and fails, in all six. `check-plan-code.py` (`unnamed = [(w, [f for f
  in fails if w == f]) ...]; len(m) != 1`) sets `ok = False` and prints "`expect` ... matched 6 red case(s) ... An
  expect must name EXACTLY ONE". This entry is never recorded as killed, so this is not a BLOCKER. But any sweep
  shard that draws it goes red, and that is the outcome #822 was meant to stop. "Each killed by hand"
  (sweep-growth row) checked the red, not the exactly-once rule.
  This is a class problem: under sharding, any mutant that makes one case run in several shards cannot be attributed.
- **Fix:** choose a mutant whose real-run effect still runs each case once, but that the pure case still detects.
  For example, `j % k == i` → `j % k == (i + 1) % k` (a permuted partition: the case's shard sizes become
  `[3, 2, 2, 3]`, so the case goes red exactly once). Or, if the duplicate is the property to guard, name
  the merge's CANNOT RUN instead. Check the exact-once count with `grep -cxF "  [FAIL] <expect>"` on the
  mutant's output, or run `check-plan-code.py --mutate . --only scripts/explainer-serve.py` limited to this entry.

### R1-CL-M1 — MEDIUM: a HUNG case's shard outlives a timeout (the `@PID` check only runs between cases)

- **Where:** `_self_test_body`, `if shard_parent is not None and os.getppid() != shard_parent: sys.exit(2)`;
  `_run_shards`.
- **Evidence:** in a scratch copy I registered `case("HANG-PROBE", lambda: time.sleep(300) or True)` and ran
  `subprocess.run([python, "scripts/explainer-serve.py", "--self-test"], capture_output=True, timeout=110)`, the same
  call `run_suite_parts` makes. It printed `timed out after 110.0`. Then, at +5 s, +25 s, +45 s and +65 s,
  `ps` still showed `69784 1 ... --suite-shard 1/6@69782`: an orphan (ppid 1) still inside the hung case. I
  killed it by pid. Before this PR the timeout killed the one suite process, which held the hung case. Now the
  harness's kill reaches only the parent, and a shard stuck in a case runs until that case returns: forever,
  for a real hang. On CI that orphan keeps using the runner during later mutants' timed runs. Shards that are
  between cases do stop, as the orphan case shows.
- **Fix:** in a shard, start a daemon watchdog thread that polls `os.getppid() != shard_parent` about every 0.5 s.
  When the parent is gone it calls `_thread.interrupt_main()`, so the `with fixture_git.isolated()` cleanup runs,
  and calls `os._exit(2)` after a short grace if the main thread does not unwind. Add a case: a shard whose
  current case blocks is gone within N s of its parent's death.

### R1-CL-L1 — LOW: the price is from a 12-core timing, and my concurrent timing could not reproduce it

- **Where:** `scripts/sweep-costs.json` hand-timed note; backlog row 822's FAILS IF ("three at once takes 80 s or more locally").
- **Evidence:** I ran three copies of `--self-test` at once: all `465/465 passed`, rc 0, in **126 s** wall. The
  load average was 229 at the time because other agents and the Codex half were running, so this does not
  refute the stated 55–56 s. It does show that the six-shard suite's wall time depends on free cores. The
  price (56 × 1.44 = 81) is a 12-core local number. A CI `ubuntu-latest` runner has fewer cores, so six shards
  oversubscribe it, and the 1.44 factor was measured for serial suites. The rule is applied as written:
  `sweep-costs.py --fit` rc 0, 2 % and 7 % to spare.
- **Fix:** none required now. Re-price from the first CI timing of this target's control (the nightly). Consider
  stating in the note that the figure assumes ≥ 6 free cores.

### R1-CL-I1 — INFO: small edges in `_run_shards` / `merge_shards`

- On the problem path the parent prints no `N cases NOT RUN` line, even when shards reported some (only the
  INCOMPLETE line appears).
- A shard killed by a signal has a negative rc, and it is returned as-is: `-9` → exit status 247. The harness
  reads that as neither 1 nor 2, so a signal-killed mutant run counts as a survivor and is re-run. Before
  sharding it behaved the same, so this is not a regression. Mapping a negative rc to 2 (CANNOT RUN) would be
  clearer.
- `--suite-shard ""` falls through to starting the server (`a.self_test or a.suite_shard` is falsy). The flag is
  internal.

## Refutation attempts that held

1. **False green:** a shard crash (no summary) gives a problem and a non-zero rc. A shard that ran too few cases,
   different totals, or a duplicated partition all give CANNOT RUN. In the duplicated-partition mutant the parent
   printed `the shards registered [465] cases and ran 468`. An rc that disagrees with the counts is a problem.
   Only the LAST stdout line is read as a summary, so a summary forged mid-output is relayed as text. Removing each
   check turns its case red: mutations 2, 3 and 4 each reddened their named case exactly once (rc 1).
2. **Isolation:** 3 concurrent `--self-test` runs: 465/465 each, rc 0, no stderr. My 5 concurrent scratch-copy runs
   (control + 4 mutants), running at the same time as the Codex half, gave a green control. No collisions were seen.
3. **Harness:** shards write to their own temp files, not inherited pipes, so `subprocess.run(..., timeout=)`
   returns at its timeout (measured: 110.0 s) rather than blocking on a pipe. Orphans stop between cases,
   not inside a hung case (M1).
4. `sweep-costs.py --fit` rc 0. `check-sweep-growth.py --base origin/master`: growth 342 s, covered, rc 0.
   `check-fixture-git-isolation.py`: rc 0.
5. **Case count:** 456 → 465 = the 9 cases in `_shard_cases`, all accounted for. None of them cannot fail:
   each of the four mutations reddens its case. The pure `_partition` case also checks order and sizes.

## Commands

| Command | rc |
|---|---|
| `python3 scripts/explainer-serve.py --self-test` ×3 concurrently (head) | 0, 0, 0 (465/465, 126 s wall at load avg 229) |
| `python3 scripts/sweep-costs.py --fit` | 0 |
| `python3 scripts/check-plan-code.py --self-test` | 1 (601/605: 3 reds are environmental, a missing `node_modules`; 1 is caused by this diff, H1) |
| `opts_in(...)` on the master vs head `explainer-serve.py` | `(True, None)` vs `(False, ...)` |
| scratch copy: control `--self-test` | 0 (465/465) |
| scratch copy: mutations 1–4 `--self-test` | 1, 1, 1, 1 (named case red 6, 1, 1, 1 times) |
| scratch copy: hang probe under `subprocess.run(timeout=110)` | TimeoutExpired; orphan shard alive at +65 s |
| `python3 scripts/check-sweep-growth.py --base origin/master` | 0 |
| `python3 scripts/check-fixture-git-isolation.py` | 0 |

## NOT RUN

- `check-plan-code.py --mutate .` through the real harness on this target: I measured the attribution rule by
  reading its code (`unnamed`) and reproducing each mutant's output by hand, not through a harness run.
- CI-runner timing (fewer cores): not measured.
- The `check-plan-code.py --self-test` node_modules cases: not run green, because this worktree has no `node_modules`.

VERDICT: NOT CONVERGED
