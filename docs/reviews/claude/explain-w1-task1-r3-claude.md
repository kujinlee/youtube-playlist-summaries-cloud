Reviewed head: 7004c25745ca7544523ca42d0e79aea4f444c2b8

# Round 3 — `explain-w1-task1` — Claude half (adversarial)

Subject: plan Task 1 of `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` (backlog #762), branch
`explain-w1-s1-instruments`. Whole task `0c059222..7004c257`; round-2 fold `4a8fa64f..7004c257`.

## Runs (this head, this worktree)

| Command | rc | Result |
|---|---|---|
| `python3 scripts/check-explain-wave1.py --self-test` | 0 | `76/76 self-test cases passed` (23.0 s) |
| `python3 scripts/check-explain-wave1.py --run` | 1 | `2 met, 11 not met, 2 not run` — expected before Tasks 2-9; `server-suite-wave1-only` NOT MET on the Traceback |
| `python3 scripts/check-plan-code.py --self-test` | 0 | `506/506 passed` |
| `python3 scripts/check-shipping-sets.py --self-test` | **1** | `201/202` — see M1 |
| `python3 scripts/explainer-serve.py --self-test` (full repo) | 0 | one line, `self-test: 343/343 passed`; no `SKIP`/`NOT RUN`/`Traceback`/`[FAIL]` text, so `SUITE_REFUSED` cannot false-refuse today's passing suite; docstring declares 343 |

All 15 mutation edit anchors in `scripts/mutations/check-explain-wave1.json` occur exactly once in the script.
Break on a `git archive 7004c257` copy: dropping `and drift is None` turns two cases red (74/76), as the r2
coordinator table claims.

Note: I ran one read-only `gh pr checks 664` before re-reading the brief's "do not touch GitHub"; it showed `verify`
failing. Nothing was written to GitHub. The finding below stands on the local run, not on that read.

## Findings

### M1 — MAJOR — the r2 fold breaks `check-shipping-sets.py --self-test` (the Phase-6 edge pin); fix_induced: true

`scripts/check-explain-wave1.py:91` (`_count_drift` loads `SCRIPTS / "check-plan-code.py"` by
`spec_from_file_location`) adds a new exec edge `scripts/check-explain-wave1.py -> scripts/check-plan-code.py`.
`exec_edges(REPO, "scripts/check-explain-wave1.py")` now returns
`[brief-compose.py, check-plan-code.py, check-shipping-sets.py, fixture_git.py]` (round 1 pinned three of these
four). The pin at `scripts/check-shipping-sets.py:2877` (the case "Phase 6: over every tracked `.py` the reader's edge
SET is PINNED") was not updated:

```
[FAIL] Phase 6: ... got (373, 'd67e7aa947b5b0dd', []) want (372, '5cc6cc9b6333c021', [])
201/202 self-test cases passed     (rc 1)
```

`4a8fa64f:scripts/check-explain-wave1.py` contains no `check-plan-code` reference (`grep -c` = 0), so the r2 fold
caused it. **Failure scenario:** CI's `check-shipping-sets self-test` step (`.github/workflows/ci.yml`, just above the
new wave-1 steps) goes red on PR #664. The fold ran its own suite, but not the suite of the script that pins every
script's edges. The fix is either re-pin with the usual hand-diffed comment (372 + 1 = 373, gained
`check-explain-wave1.py -> check-plan-code.py`, lost 0) or remove the dependency. This answers brief question 1c:
the dependency graph saw the new coupling and refused it. The fold missed the graph's signal. (Edge reading:
`check-selftest-counts.py` is read with `ast`, not executed, so it is correctly not an exec edge. It IS a `--changed`
dependency by string constant, which over-selects in the safe direction.)

### N1 — MINOR — the `[FAIL]` and `Traceback` refusals in `SUITE_REFUSED` are unwitnessed; fix_induced: false (caused by the r1 fold)

`scripts/check-explain-wave1.py:333` and the case at `:854` ("rc 0 with a [FAIL] line or a traceback is NOT MET").
That case's inputs (`"[FAIL] x"`, `"Traceback (most recent call last):"`) carry no tally, so the `every` clause
already makes them NOT MET. Break on a copy: `SUITE_REFUSED = ("NOT RUN", "SKIP")` →
`76/76 self-test cases passed`. **Failure scenario:** a Task-9 edit miscounts (for example `ok += 1` reached on the
exception path) and the suite prints `  [FAIL] x` then `self-test: 343/343 passed`, rc 0. With the refusal deleted or
mis-spelled, no case goes red. Today the clause is present, so the target would refuse that output; only its guard is
missing. The fix is to give the case a tally equal to the declaration (`"[FAIL] x\nself-test: 343/343 passed"`,
`doc: decl(343)`, and the same for Traceback), plus a mutation that drops them. This existed at `4a8fa64f`: the r1 fold
added the tally requirement that made these inputs NOT MET for an ambient reason.

### N2 — NIT — the `SKIP` refusal is case-sensitive; fix_induced: true

`scripts/check-explain-wave1.py:333`. Suppose a suite prints `skipped: a case` and still counts that case as passed,
so the tally equals the declaration. The rule reads MET. The pin cannot see a count-preserving skip. This is a
bound on what any tally-plus-declaration rule can prove, not a regression: the real server prints no such line today.
Either state the bound in the rule's docstring or refuse case-insensitively.

### N3 — NIT — `_count_drift` borrows without the `borrow_errors` guard `check-selftest-counts.py` uses; fix_induced: true

`scripts/check-explain-wave1.py:86-97` versus `scripts/check-selftest-counts.py:383-427`. Suppose `count_drift` is
renamed upstream. The rule then raises `AttributeError` rather than a named "re-point the borrow" refusal. This is
loud, not silent: six cases call `_count_drift`, so the self-test goes red in CI. That makes it a diagnosability nit.

## Questions the brief asked, answered

1. **Can a skipped or nothing-ran suite read MET?** Not by the routes I could build. No output fails `every`. `0/0`
   fails both `> 0` and the pin. A reduced tally fails the pin. An upper-case `SKIP`/`NOT RUN` line is refused. The
   remaining hole is a count-preserving skip, either lowercase (N2) or one that prints nothing. Only a case-level
   observation could close it, and that bound is inherent to the design.
   **Can the declaration and the real count disagree unnoticed?** No. `_declared_doc` reads the wave-1 tree's copy,
   which is byte-identical to the repository's. `check-selftest-counts.py` proves that same declaration against the
   full-repository run with the same parser (`declares`/`check_one` call the same `count_drift`). So the two runs are
   pinned to one number, and a wave-1-conditional case list reads NOT MET. `explainer-serve.py` does not honour
   `PLAN_CODE_MUTATION_RUN`, so a mutation-run environment cannot shorten it.
   **Coupling:** see M1. The dependency graph noticed it; the fold did not update the pin.
2. **New hole from a fold?** M1 (r2 fold). N1 predates it (r1 fold).
3. Runs: above.

VERDICT: NOT CONVERGED
