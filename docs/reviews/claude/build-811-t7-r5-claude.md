Reviewed head: 1175af5935d3170ea3fd88b717b3ace1e5ef505d

# backlog #811 S1 Task 7, round 5 (scoped, final tree): Claude half

Subject: `git diff 8a448da6..1175af59`. That covers fc5b90fd (the round-4 records and backlog #839), 60709c2c (self-test
row 8's failing fake gate now also prints an id-shaped line) and 1175af59 (rewords backlog #838). The only code
change is `scripts/batch-ci.py:2291-2293`, which is a test fixture.

Method: a scratch clone of 1175af59, outside the repository, under the session scratchpad. Each mutation was applied
by exact string replacement (anchor count asserted to be 1), the full `--self-test` was run, every `[FAIL]` line
was collected, and the file was restored. `git status` stayed clean after every batch.

## Findings

No BLOCKER, HIGH or MEDIUM findings.

- **NIT (not required): row 8 does not assert that the id-shaped line is never released.**
  `scripts/batch-ci.py:2296-2298`. The new fake prints `dddddddddddddddd` at rc 2. The case checks the rc, the
  CANNOT RUN wording, that nothing was pushed and that no branch was left behind. It does not check
  `gated(order[mark:], "--release") == []`. Today the rc 2 path raises before any id is parsed, so nothing is
  released, and no mutation in the manifest releases on that path. Adding the assertion would pin that behaviour.
  Severity: NIT. File it, or drop it.

## Probe table

| # | Probe | Result |
|---|---|---|
| 1 | Mutation 116 (`!= 0` becomes `not in (0, 2)`) on 1175af59 | rc 1. Exactly ONE `[FAIL]`: **T7 row 8**. It got `(0, False, False, [git push …batch/20261106-1811…], 'bat…')`, so the batch was pushed and the branch kept. |
| 1c | CONTROL: mutation 116 plus row 8's OLD fixture (`gate["rc"] = 2` with no id line) | rc 0, **211/211**. The CI survivor reproduces: before 60709c2c the case could not fail. The fix is what turns the mutant red. |
| 1b | Unmutated self-test at 1175af59 | rc 0, 211/211 (73 s) |
| 2a | X1, made up for this review: rc 2 handled like rc 1 (`if r.returncode in (1, 2):` in the refusal branch) | rc 1. Red: **T7 row 8** (got rc 1, want 2: a CANNOT RUN reported as a capacity STOP) and the REAL-gate override case. |
| 2b | X2, made up for this review: the `rc != 0` CannotRun check deleted (`if False:`) | rc 1. Red: **T7 row 8** only (the batch pushed). |
| 3 | 115: the id is dropped | 7 red, including the named case "T7 row 7: a land that lands whole…" |
| 3 | 120: a usage error read as a STOP | 1 red, the named case |
| 3 | 121: the doubled `CI capacity:` prefix | 2 red, including the named case |
| 3 | 122: the doubled full stop | 2 red, including the named case |
| 3 | 123: no id and no override line read as an admit | 1 red, the named case |
| 3 | 124: the override line in another wording | 1 red, the named case |
| 3 | 125: two ids admit and the last is taken | 2 red, including the named case (R1-CL-L4) |
| 3 | 126: two ids, neither released | 2 red, including the named case |
| 3 | 127: a duplicated id released once per line | 1 red, the named case (R2-CX-B1) |
| 4 | Anchor uniqueness across every `scripts/mutations/*.json` | 7838 anchors, 0 not exactly-once. `batch-ci.json` holds **132** mutations (pin 132). |

Probe 2 conclusion: row 8 tests what its name says. With the correct code it is CANNOT RUN (rc 2), nothing is
pushed and no local branch is left. The case also catches all three ways of mishandling rc 2: taken as an admit
(116, X2) and taken as a refusal (X1). The new id line does not let the case pass for an ambient reason. Under the
correct code the rc check fires before any id is parsed. Under the mutants the id line is exactly what lets the
mutant push, which is what the case detects.

Probe 3 conclusion: none of the mutations that touch `_ask` or its rc handling (115, 116, 120–127) share row 8's old
blind spot. Each one turns its own named case red.

## Commands and rc

| Command | rc |
|---|---|
| `python3 scripts/batch-ci.py --self-test` | 0 (211/211) |
| `python3 scripts/check-selftest-counts.py --only scripts/batch-ci.py` | 0 |
| `python3 scripts/check-fixture-variation.py` | 0 (2939 parameters, 119 files) |
| `python3 scripts/check-reference-namespace.py --base origin/master` | 0 (no bare `#N` added) |

## NOT RUN

- The full `check-plan-code.py --mutate` sweep, and the mutations outside `_ask`'s rc handling. Only the 10
  manifest mutations listed above and 2 mutations made up for this review were run.
- No GitHub or CI calls were made, as the brief required.

VERDICT: CONVERGED
