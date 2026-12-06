Reviewed head: 14df583f9d4e72e65cded6afdada72429124d8a8

# Round 3 — `explainer-serve-speed` (PR #703, backlog #822) — Claude half

Subject: `git diff origin/master...HEAD` at 14df583f, attention on the round-2 fold `821c4c7f..14df583f`
(each shard reports the identities of the cases it executed; the parent checks them against the assignment).

## Findings

No BLOCKER, HIGH or MEDIUM. Two LOW observations, neither changes the verdict.

### LOW-1: the union check cannot fire while the per-shard check holds. It still works as a backstop, so keep it.
`scripts/explainer-serve.py:5540-5547`. With `_shard_problem` intact, every shard that passes it ran exactly
`range(n, total, k)` with matching names, and the `suites` check makes `total` and `names` the same for all
shards. Their union is therefore every index exactly once, so `twice` and `never` cannot fire. The fold's claim
that no input fails the union check alone is correct.

It is not dead code, though. On a scratch copy with mutation 1 (`if got != want:` -> `if False:`) applied, the
round-2 swap input (shard 0 executing `[[1,"c1"],[2,"c2"]]`) still returns
`("case 1 'c1' ran in shards [0, 1] — every case must run once", 2)`. So it catches the defect if the per-shard
check ever regresses. That mutant is killed only because the regression case checks the per-shard message.
Fix (optional): reword the comment from "kept as the suite-level statement" to say what the check is: a backstop
that fires only if the per-shard check regresses, which is why no single-site mutation of it can be killed.

### LOW-2: the parent trusts the registry the shards report and never counts cases itself
`scripts/explainer-serve.py:5472,5486,5531`. The assignment is computed from each shard's reported `total` and
`names`. If every shard reports the same smaller suite, the result is rc 0. Probe: two shards each reporting
`total 2` over `["c0","c1"]` returned `(passed 2, ran 2, not_run 0, None, rc 0)`. A real shard reports `total`
from its own registration. All shards run the same code with the same environment and cwd, so this happens only
if a case is registered under a condition that is true in the parent and false in every shard. One such gate
exists today: `if shard is None: _shard_partition_cases(case)` at line 8848. It is covered because the parent
runs those cases itself (`_run_partition_cases`). An AST scan of every `case(...)` call found 307 inside a
`With` or `For` and none inside an `If`, so no other gate exists today. Shards run with `stdin=DEVNULL`, so a
future registration gated on `isatty()` would also be silently dropped. Not a defect today.
Fix (optional, later): a guard case that asserts `case(...)` never appears under an `If` other than that one,
or a note at line 8848.

## Brief questions, answered

1. **Can rc be 0 while a case did not run exactly once, or failed?** I found no way.
   - The identity is appended at line 8856 before the `try`, from `at` (the registered index that
     `_shard_of`'s pair carries) and the name of the tuple being run. Both come from the same `selected` list
     the loop iterates.
   - A case that raises is caught, still recorded, and not counted in `ok`, so `passed < ran` gives rc 1.
   - A `BaseException` such as `SystemExit(0)` ends the shard without a summary. That is a crash problem:
     the shard's positive rc is kept, otherwise 2, never 0.
   - Duplicate names are harmless because identities key on `(index, name)`. A probe with
     `["a","a","b","b"]` merged correctly.
   - A conditional registration that differs between shards changes `total` or the digest, which raises the
     "different suites" problem. A conditional that differs between the parent and all shards is LOW-2.
   - Only the LAST stdout line is parsed. A forged earlier summary is relayed as output. A second, red summary
     printed last is honoured: probe result `rc 0 which its own counts do not give`, rc 2.
   - Output after the summary, even one blank line, is "gave no summary", rc 2. It fails closed, but it could
     flake if a grandchild that outlives the shard writes to the shard's stdout file.
   - A `bool` index is refused because `_is_count` excludes `bool`.
2. **Same registry in the parent and the shard?** The parent does not register the suite. It uses the shards'
   own reports, checked against each other by digest. See LOW-2.
3. **The union check has no mutation.** True. It is unreachable only while the per-shard check holds, and it is
   a measured backstop (LOW-1). Keep it and reword the comment.
4. **Mutations.** I applied each of the 4 new entries by hand to its own copy of `scripts/` outside the
   repository and ran the full suite:

   | # | mutation | rc | red cases |
   |---|---|---|---|
   | 1 | `if got != want:` -> `if False:` | 1 | 1: the equal-counts swap case only (471/472) |
   | 2 | `if names[i] != name:` -> `if False:` | 1 | 1: the wrong-name case only |
   | 3 | identities check -> `if False and (...)` | 1 | 1: the missing/malformed case (TypeError) |
   | 4 | names check -> `if False and (...)` | 1 | 1: the missing/malformed case (TypeError) |

   Each is killed by its named case, exactly once. The pin is 224, and the manifest count of entries for
   `scripts/explainer-serve.py` is 224.
5. **Price and growth.** 57.03 x 1.44 = 82.12, rounded up to 83. The growth row: 4 x 83 = 332, plus 220
   kept mutations x 3 = 660, plus control and re-control 2 x 3 = 6, totals 998, which matches the row.
   `sweep-costs.py --fit` exits 0 (FITS: schedule 1% to spare, other 6%). The local suite time this round was
   40.7 s wall for one copy running alone. I did not re-time three copies at once.

## Commands

| Command | rc | Result |
|---|---|---|
| `python3 scripts/explainer-serve.py --self-test` | 0 | 472/472 passed, 40.66 s wall, 0 `[FAIL]` |
| `python3 scripts/check-plan-code.py --self-test` (node_modules symlink, removed after) | 0 | 605/605 passed |
| `python3 scripts/sweep-costs.py --fit` | 0 | FITS both budgets |
| 4 mutants, each a full `--self-test` on a scratch copy | 1 each | 471/472, the named case red |
| `merge_shards` probes (swap, duplicate names, shrunk registry, red, rc lie, trailing line, two summaries, bool index) on HEAD and on mutant 1 | n/a | as reported above |

## NOT RUN

- Three-copies-at-once re-timing of the price (the 57.03 s figure is taken from the fold, not re-measured).
- `test:integration` / `test:e2e` (unrelated to this script).
- The CI `--mutate` sweep for this manifest (the mutants were checked by hand instead).

VERDICT: CONVERGED
