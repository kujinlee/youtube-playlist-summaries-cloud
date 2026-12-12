Reviewed head: c4bd77f7c7235e40ebab785e0d812133db2ab441

# Round 3 — `fix-942-usage-pace-parallel` — Claude half (adversarial)

**Subject:** `c4bd77f7c` (diff `git diff origin/master...HEAD`, fork point `140c63e77a2d`).
**Mandate:** try to refute (a) the 2.2 s read-wait is caught idle, (b) no false refusal under parallel load,
(c) the figures agree, (d) no other loosening vs origin/master. Re-examine the r2 declines of CX2-M1 and CX2-L1.

## What was run (all on 2026-12-11, this machine, 12 cores)

| Run | Result |
|---|---|
| `python3 scripts/check-usage-pace.py --self-test`, branch, alone (load avg 25) | **rc 0**, last line `447/447 self-test cases passed`, 39.5 s wall |
| 6 concurrent `--self-test`, branch, background (load avg 22 → 44 during the run) | **0 of 6 red**; each `447/447`, rc 0 |
| Mutant m1: `read_payload` default deadline 1 s → 2.2 s (the manifested r1 mutation), scratch copy of `scripts/` + `.claude/hooks/` | rc 1, `445/447`; both held-open cases red via the timing conjunct alone: `got (0, False, 'deny')` and `got (0, False, True)` |
| Mutant m2: every hook read site `payload = read_payload() or ""` → `payload = (time.sleep(1.5), read_payload())[1] or ""` (4 sites), branch | **rc 0, `447/447` — survives** |
| Same m2 on `origin/master`'s `check-usage-pace.py` | rc 1, `444/446`; both held-open cases red (`exits within the deadline + 1.5 s`) |
| `python3 scripts/check-sweep-growth.py --base origin/master` | growth 22.2 s, allowance 23 s from 2 rows, `OK`, rc 0 |

Scratch trees: `/Users/kujinlee/.claude-tmp/claude-501/s/503812403465/scratchpad/r3-942/{m1,m2,mm2}`. No tracked
file was edited.

## (a) The 2.2 s read-wait — NOT refuted

m1 is red idle on both held-open cases, killed only by `took_h - base_h < READ_DEADLINE_S + HELD_MARGIN_S`
(`scripts/check-usage-pace.py:3009`, `:3015`); rc and decision stay right. The manifest names the wake case only
(`scripts/mutations/check-usage-pace.json`, last entry), which is consistent with the r1 load measurement.

## (b) Parallel load — NOT refuted

0 red in 6 concurrent self-tests. Lighter than r1's 8 suites + 48 busy loops (not repeated here), but it is the
shape the ask names, and it is the shape `check-selftest-counts.py` runs.

## (c) Figures — consistent

- Manifest `scripts/mutations/check-usage-pace.json`: 225 entries (origin/master 223), no duplicate names; both new
  mutations' `edits` anchors occur exactly once in the file; pin `scripts/mutations/expected_mutations.py` = 225,
  and its note (223 → 224 → 225, 4 expects renamed) matches the diff.
- Docstring `scripts/check-usage-pace.py:179` says 447 cases; the run prints 447/447.
- `scripts/sweep-growth.jsonl`: two rows, 12 s + 11 s = 23 s, covering the measured 22.2 s.
- Backlog row 942 (`docs/backlog.md:920`) and the code comment (`scripts/check-usage-pace.py:2956-2971`) agree on
  2.38–3.02 s, 0.96–1.19 s idle, 0.43–1.40 s under load, 0 of 24, and the 8-of-8 wake witness.

## (d) Loosening vs origin/master, and the r2 declines

### CL3-L1 (Low) — CX2-M1's decline answers only the LOAD population of "slow baseline"; a real start-up defect in that population now passes, and the bound is not written down

`scripts/check-usage-pace.py:2998-3015`. The r2 coordinator declined CX2-M1 because "that input IS the false
refusal backlog #942 was filed for" — i.e. it treated every (slow baseline, slow held run) input as load. It is
not only load. Mutant m2 adds a 1.5 s delay to every hook invocation before its stdin read (so it inflates the
closed-stdin baseline and the held run equally). Master's absolute `held < 2.5 s` killed it (2 cases red,
`444/446`); the branch's difference bound passes it (`447/447`). Nothing else in the suite bounds a hook's
wall-clock start-up: every other hook call is `subprocess.run(..., timeout=30)` (`:2826`). So a hook latency
regression of up to ~30 s on every prompt/spawn/wake is now invisible, where master caught anything above ~1 s.

Why only Low: no wall-clock bound can tell a sleeping hook from a loaded machine, so some loss is the inherent
price of #942, and master's coverage of start-up was incidental (its title is about the read deadline). The
loosening is a reasonable trade — but it is a loosening, and neither the code comment (which says only that "every
r4 X1 mutant stays red", true but narrower), the `expected_mutations.py` "WHAT IS NOT MUTATED" note, nor the backlog
row states it. **Fix:** one sentence in the comment at `:2956` and in the backlog row: "the bound no longer limits
the hook's own start-up; a hook slowed equally with stdin closed and open passes (measured: +1.5 s on every hook
passes, red on master)". Optional, if the owner wants some of it back: bound the baseline's CHILD CPU time
(`resource.getrusage(RUSAGE_CHILDREN)` delta around `startup`), which is load-robust and would catch a CPU-bound
start-up regression (not a sleep).

### CX2-L1 decline — agreed

The 75.1 / 65.1 band edges remain asserted in-process at a fixed `NOW` (`:2102-2106`), and the hook passes the
figure to the same `block_zone`. A regression that is hook-specific AND keyed to exactly 75.1 is contrived. The new
`lag=300` case at 82.5 is a real witness (the 75.1 mutation kills it), so the move bought determinism without
losing the edge.

### Rest of the diff

- Parse case on `time.process_time()` (`:1317-1320`): the guarded regression (19.3 s) is CPU work in this process,
  so CPU time measures it; a blocking-I/O regression in `day_start` would no longer be caught by this case, but the
  counted spy case that follows (`:1321+`) is the skip's property witness. Not a finding.
- `held_open` now starts its clock before `Popen` (`:2980`): symmetric with `startup`; marginally stricter vs master
  (includes fork/exec). Not a loosening.
- Prompt baseline is taken before `fresh()` (`:3010-3011`) and both baselines are sequential with their held runs,
  so drift between them is uncovered (r1/r2 already state this bound). Observed slack this round: none needed.

No other loosening found.

VERDICT: CONVERGED
