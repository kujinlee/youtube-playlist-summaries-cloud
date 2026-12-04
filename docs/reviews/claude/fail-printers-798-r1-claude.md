Reviewed head: 3e9dcc7d85f7ede669d5b8e96f639a4170052d79

# fail-printers-798 — round 1, Claude half

**Subject:** branch `fail-printers-798` (backlog #798), reviewed at `3e9dcc7d85f7` — `git diff fail-shape-655-775...HEAD`
(commits 67a42a44 build, 272930ef + 3e9dcc7d landing). Stacked on `fail-shape-655-775` (PR #686).

**Claim under review:** every self-test runner that prints a raised exception into a `[FAIL]` line (22 suites) now
prints it through `fixture_git.raised(exc)`, so `check-plan-code.parse_fail_names` (name = text before the LAST
`": got "`) still returns the case name; each suite has a `_raised` wrapper, one parse-back case and one mutation.

**Method:** the REAL `parse_fail_names` (check-plan-code.py:3141) imported and run on lines built from
`fixture_git.raised`; every changed suite's `--self-test` run from `/tmp` (another cwd); four call-site reverts and
six manifest mutations applied by hand in a detached scratch worktree; the gates listed at the end.

## Findings

### M1 (Medium) — `fixture_git.raised` re-creates the delimiter itself when the message STARTS with `got `

`scripts/fixture_git.py:186`:

```python
return f"{prefix} {type(exc).__name__}: {str(exc)[:200].replace(': got', ':got')}"
```

The break-up is applied to the message only. The helper's OWN separator `": "` followed by a message beginning
`got ` forms `": got "` again. Measured with the real parser:

```
'got 3 want 4' -> 'RAISED AssertionError: got 3 want 4'  parse -> ["my case: got 'RAISED AssertionError"]
'got '         -> 'RAISED AssertionError: got '          parse -> ["my case: got 'RAISED AssertionError"]
'got'          -> 'RAISED AssertionError: got'           parse -> ['my case']      (repr's quote saves it)
```

So the claim "still reads THIS case's name whatever the message says" (the docstring of every `_raised` wrapper,
and backlog row 798) is false for any message beginning `got ` — a natural shape for an assertion message. Zero
`raise X("got …")` / `assert …, "got …"` sites exist in `scripts/*.py` today (grep), so it is latent, but library
exceptions are not under this repo's control. The fixture_git case does not test it (its inputs are `x: got y`,
`x: got`, a long `x…`).
**Fix:** break up the assembled tail, e.g. `(": " + msg).replace(": got", ":got")` or apply the replace to the whole
returned string; add a `ValueError('got y')` sub-case to the fixture_git case (its mutation then also dies on it).

Every other shape asked about holds (21 messages × 5 line formats, real parser): `x: got y`, `x: got` at the end,
`x:  got y`, `x\n: got y`, unicode, `" : got : got : got "`, messages straddling the 200 cut (195–199 `a` + `: got…`,
`a*198 + ': go'`, `a*199 + ':'`), 1,200-char ` got` runs, `x:\tgot`, `x: got'`, `x: got" want`, NBSP. The only other
break was `x\n[FAIL] evil: got 1 want 2` printed WITHOUT `!r` — no changed suite prints unrepr'd (all 22 use
`{…!r}`), so it is not reachable today (info, not a finding).

### M2 (Medium) — the 22 per-suite cases and mutations exercise the `_raised` WRAPPER, never the runner that prints

The new case in each suite is `_raised(ValueError('x: got y'))` formatted into a hand-typed line; each manifest entry
mutates the wrapper's body (`return fixture_git.raised(exc)` → the old f-string). Nothing drives the runner's
`except` branch — the call site this PR actually changed. Reverting the CALL SITE survives (scratch worktree, real
`--self-test`):

| suite | call site reverted to the old f-string | rc | result |
|---|---|---|---|
| `scripts/ci-durations.py:724` | `got = _raised(exc)` | 0 | 94/94 passed |
| `scripts/recall-llm.py:1345` | `print(f"[FAIL] … {_raised(exc)!r} …")` | 0 | 202/202 passed |
| `scripts/mkt_seed_repo.py:205` | `got = _raised(e)` | 0 | 15/15 passed |

So the property the PR claims — "every runner prints a raise through `fixture_git.raised`" — has no guard in any of
the 22 suites, and the 22 wrapper mutations (most of the +106 s sweep growth) each prove only that a one-line
wrapper delegates, which the fixture_git case + mutation already proves for the helper. Backlog row 798's closure
text says the wrapper exists "so each suite's own case and mutation exercise its own code" — they exercise the
wrapper, not the printer (`a mutation of the call site` is exactly what *unit coverage does not compose* asks for).
**Fix (either):** a case per suite that runs the suite's real `case`/`check` runner on a thunk raising
`ValueError('x: got y')` under `redirect_stdout`, restores the counters, and asserts the captured line's parse-back
(compared to True); re-anchor each mutation on the runner's call site. Or, if that cost is not wanted, drop the 22
wrapper mutations, keep the fixture_git one, and restate the row's claim as "the helper is guarded; the 22 call
sites are not".

### L1 (Low) — recall-llm's fragment-mismatch line lost text it used to show

`scripts/recall-llm.py:1375` printed `str(exc)` in full; it now prints `_raised(exc)` — prefixed and cut to 200
characters. The fragment test itself still reads the full `str(exc)` (correct), but when the expected fragment sits
past character 200 the `[FAIL]` line no longer shows whether it was there. Diagnostic only.

### L2 (Low, pre-existing, not a regression) — `raised()` calls `str(exc)` unguarded

An exception whose `__str__` raises makes `raised()` raise inside the runner's `except`, crashing the suite instead of
reporting a red case (measured: `RuntimeError no str`). The old `f"{exc}"` did the same, so not introduced here.

### Info

- **cwd (question 3):** `check-doc-citations.py --self-test` run from `/tmp` fails 1 case (78/79) — the case at
  `scripts/check-doc-citations.py:1447` reads `scripts/check-doc-citations.py` relative to the cwd. Pre-existing and
  untouched by this diff; from the worktree it is 79/79. The other 22 runs from `/tmp` passed.
- **Import edge (question 3):** every changed suite already imported `fixture_git` inside its self-test before this
  branch (count ≥1 at base for all 22); `check-explain-wave1` reuses its existing `_fixture_git()` loader.
  `check-shipping-sets.py --map docs/marketplace/components.json` → 0 gaps.
- **Two-dot diff shows a deleted decision-log row** — not a branch change: the base advanced (4f445cbf, retroactive
  row) after this branch forked at 05f91d5a. Merge the base before the PR. A decision-log row for this subject is owed
  before round 2 (deferred to landing per the shared guards).

## The REFUTE list, answered

1. **Inventory:** no runner-shaped `[FAIL]` printer interpolating an exception was missed. Remaining exception text in
   `scripts/` is helper returns (the stated layer-2 BOUND — e.g. `ask_answerer.py:1914`, `check-publishability.py:1371`,
   `check-merge-ready.py:4635/4668`, `strace-measure.py`'s twin of the runner prints on a continuation line).
   Not-sites verified: `check-rc-contract.py:513`, `check-surface-recall.py:483`, `strace-measure.py:623`
   (continuation line); `coverage_verdict.py:232`, `check-sweep-growth.py:661`, `check-usage-pace.py:2021` (type
   only). The row's line numbers for the last two are off by one (622, 2020) — cosmetic.
2. **Round trip:** holds for every shape asked EXCEPT a message beginning `got ` (M1).
3. **Load edge / cwd:** no new edge; shipping map 0 gaps; the one cross-cwd failure is pre-existing (Info).
4. **Hand-applied mutations** (scratch worktree, real `parse_fail_names` on the output): fixture_git, ci-durations,
   recall-llm, check-memory-link, check-test-counts, mkt_seed_repo — all rc 1, failing names = exactly the new case,
   `expect` matched. None equivalent; each killed by its own new case only. But see M2: the mutation sits on the
   wrapper, so the call site is unguarded.
5. **prune-merged-worktrees:** the case is now `"the git worlds ran to the end"` (1 occurrence,
   `prune-merged-worktrees.py:881`); no base manifest expected the old dynamic name (0 matches), so nothing to update.
6. **Pins / growth / row:** 7,193 manifest entries load, `own_pin_problems()` = [], 23 new entries carry `798`;
   `check-sweep-growth --base fail-shape-655-775` growth 105.2 s ≤ 106 s allowance; no `expect` contains `": got "`;
   row 798 present once, `gen-backlog-page --self-test` 253/253.

## Gates (rc)

| gate | rc | note |
|---|---|---|
| 23 changed scripts `--self-test` (from `/tmp`) | 0 ×22, 1 ×1 | check-doc-citations 78/79 from `/tmp` only (pre-existing cwd case); 79/79 from the worktree. check-shipping-sets 214/214 in 424 s, batch-ci 186/186, prune-merged-worktrees 108/108, fixture_git 67/67 — measured under load |
| `check-selftest-counts.py` | 0 | 99 scripts verified |
| `check-fixture-variation.py` | 0 | |
| `check-shipping-sets.py --map docs/marketplace/components.json` | 0 | 0 gaps |
| `check-ratchet-contract.py` | 0 | |
| `check-docs.py` | 0 | |
| `check-sweep-growth.py --base fail-shape-655-775` | 0 | 105.2 s ≤ 106 s |
| all-manifest anchor resolve (`anchor_problems`) | 0 problems | 7,193 entries |
| `gen-backlog-page.py --self-test` | 0 | 253/253 |

**NOT RUN:** the full mutation sweep (out of scope, > 10 min); the 17 per-suite mutations not hand-applied;
`test:integration` / `test:e2e` (no app code changed).

VERDICT: NOT CONVERGED
