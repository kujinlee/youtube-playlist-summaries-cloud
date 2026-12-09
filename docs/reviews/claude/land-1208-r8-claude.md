Reviewed head: 706bf878f3ae75e3b3852b72b1fef8c3fe6e293a

# land-1208 — review round 8, Claude half

## Verdict

**CONVERGED** — no BLOCKER and no HIGH. One MEDIUM and one LOW, both FILED under the round cap (r8 ≥ r4).

## Scope

`git diff 1bcbd474..706bf878 -- scripts/`: `scripts/check-run-hook.py` (`short_log`, its call site in `run_worlds`,
the `CannotRun` message in `_suite_over_world`, the new self-test row) and `scripts/mutations/check-stalled-work.json`
(one `expect` renamed).

## Findings

### R8-CL-M1 (MEDIUM, filed) — the "perl it is GIVEN" variation cannot fail: a `short_log` that ignores `perl` passes

`scripts/check-run-hook.py:1900-1904` (the `noperl_short` fixture):

```python
nolog = x / "short-log-noperl.log"
nolog.write_text("5\tstatus\n")
false_bin = shutil.which("false") or "/usr/bin/false"
noperl_short = short_log(nolog, w.paths["fakebin-timer"] / "git", false_bin)
```

The timer fake's log path is baked in when the fake is written (`timer_fake(p["fakebin-timer"] / "git", p["gitlog"], ...)`,
line 726), so the real fake ALWAYS logs to `gitlog`, never to `nolog`. `timer_fake_fault(perl, fake, nolog)` therefore
reads `[]` from `nolog` whatever `perl` is — a real perl execs the fake, which writes to `gitlog`, and the check still
sees nothing. The assertion `noperl_short == (None, <fault>)` holds for the code AND for the mutant the comment says it
guards against.

Measured: mutant `m1_ignore_perl` (`timer_fake_fault(perl, ...)` → `timer_fake_fault(find_perl(), ...)` inside
`short_log`), applied to a COPY of the tree (`git archive HEAD` into the scratch dir), full
`check-run-hook.py --self-test`: **266/266 passed, rc 0**; the row reads `got (([(5, 'status')], None), None, True, None,
True)`, identical to the unmutated run. `check-fixture-variation.py` is satisfied because the parameter IS varied
(rc 0) — it cannot see that the variation's world makes the parameter irrelevant.

The comment's claim ("the perl it is GIVEN is the one that drives the check … the healthy fake, driven by a 'perl' that
runs nothing, logs no alarm") is not witnessed.

Fix (measured on a replay driver of the row's exact expressions): use the fake's own log for that input —
`w.paths["gitlog"].write_text("5\tstatus\n"); noperl_short = short_log(w.paths["gitlog"], <fake>, false_bin)`. With that,
the unmutated code still passes and `m1_ignore_perl` goes red: `got=(([(5, 'status')], None), None, True,
[(5, 'status')], False)`.

Not a production defect: the only non-test call site (`run_worlds`, line 1395) passes `find_perl()`, so the mutant and
the code behave the same there today. It is a test that cannot fail for the property it names.

### R8-CL-L1 (LOW, filed) — a transient harness loss is now attributed to the code (exit 1, not 2)

`scripts/check-run-hook.py:878-884`: `short_log` returns the last run's calls (red) whenever `timer_fake_fault` passes
AFTER the three runs. A harness fault that dropped log lines intermittently across all three runs but not during the
single `--version` probe now reads as a code red rather than CANNOT RUN. Both are non-passing, so this does not fail
open; it only shifts attribution, and the docstring states it as a fact ("the CODE made fewer calls") rather than the
inference it is. Accepted as the design PR #724 shards 13/14 called for; noted only.

### Checked and not a finding

- **Ordering (Q1).** `short_log` reads `log` (`seen = read_calls(log)`) BEFORE `timer_fake_fault` unlinks and rewrites
  it; `log` at the call site is `w.paths["gitlog"]`, the same file the fake writes, and it still holds the last
  observed run (nothing touches it between `observe_calls` returning and `short_log`). A short `calls` cannot pass:
  `len(calls) < owed == len(c.want_calls)`, so the `want_calls` comparison differs and the world is red.
- **Call sites.** `grep short_log`: one production call (line 1395), three in the self-test row (1895, 1898, 1904).
- **The row can fail (Q2)** for the other mutants, via a replay driver of the row's exact expressions against mutated
  copies: `m2_swap_arms` RED, `m3_read_after` (read the log after the fault check) RED (`healthy == ([], None)`),
  `m4_always_red` RED, `m5_always_cannot` RED. Only `m1_ignore_perl` survives (R8-CL-M1), confirmed by the full suite.
- **Renamed expect (Q3).** `check-plan-code.py` matches by exact equality (`[f for f in fails if w == f]`, ~line 3547,
  requiring exactly one match). The expect `"hook_block: nothing stalled and no note adds NOTHING to context"` equals the
  `check(...)` name at `scripts/check-stalled-work.py:2069` byte for byte, occurs once there, and the old name occurs
  nowhere under `scripts/`.

## Commands run

| Command | rc | Tail |
|---|---|---|
| `python3 scripts/check-run-hook.py --self-test` (worktree) | 0 | `266/266 self-test cases passed` |
| same, on a tree copy with mutant `m1_ignore_perl` | 0 | `266/266 self-test cases passed` (the mutant survives) |
| row replay driver, 5 mutants + original | — | orig PASS; m1 PASS; m2–m5 RED |
| row replay driver with the proposed fixture fix | — | orig PASS; m1 RED |
| `python3 scripts/check-fixture-variation.py` | 0 | `fixture variation OK — 3097 parameter(s) examined across 119 file(s); 98 known-unvaried ratcheted, 105 exempt` |
| `python3 scripts/check-selftest-counts.py --only check-run-hook.py` | 0 | `1 of 102 pinned suite(s) verified … check-run-hook.py` |
| `python3 scripts/check-stalled-work.py --self-test` | 0 | `327/327 self-test cases passed` |

Mutant copies and the driver are in `/Users/kujinlee/.claude-tmp/claude-501/s/503812403465/scratchpad/r8/`; the worktree
was not edited apart from this file.

VERDICT: CONVERGED
