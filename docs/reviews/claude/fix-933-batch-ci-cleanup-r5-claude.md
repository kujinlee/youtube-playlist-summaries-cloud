Reviewed head: 478fd9a96adc112d81f517479e32c8ab9ea956db

# fix-933-batch-ci-cleanup — review round 5 (re-check), Claude half

- **Reviewed head:** `478fd9a96adc112d81f517479e32c8ab9ea956db`
- **Subject:** `6a111c8f6` (r4 fold: three EXEMPT reasons, backlog #940, r4 records) and `478fd9a96` (sweep-growth row).
- **Mode:** re-check, adversarial (try to refute). Nothing filed, nothing pushed.

## Findings

### R5-H1 (High): the r4 fold is not in effect. `6a111c8f6` adds a SECOND `EXEMPT` assignment, and Python keeps the stale one

`git show 6a111c8f6 --stat` reports **+1135 lines** in `scripts/check-fixture-variation.py`. The commit was supposed to change three reasons. Instead it inserted a whole new block at `scripts/check-fixture-variation.py:1529-2662` (a header comment, then `EXEMPT: dict[str, str] = {` at :1538) in front of the original `EXEMPT` at `:2673-2914`. Top-level definitions, HEAD vs parent:

```
HEAD:   1538: EXEMPT   2673: EXEMPT   2917: def _is_case_arg
parent: 1538: EXEMPT                  1782: def _is_case_arg
```

Python binds the name twice, so the LAST literal (`:2673`) is the one in force. That literal is byte-identical to the parent's. Measured by importing the module:

```
len(EXEMPT) = 113
batch-ci.py:renew.n         => "... the PR number it carries is each member's own, varied by the e2e's land runs over several members ..."
batch-ci.py:bind.head_branch => "... the head branch comes from the PR view `v`, varied across the e2e's members"
batch-ci.py:bind.sha        => "... the sha is the refresh commit `_refresh` builds itself, a different commit on every refresh"
'#940' in EXEMPT['batch-ci.py:renew.n'] -> False
```

These are the claims Codex r4 marked false: CX4-M1, "varied across members", where only PR 2 / `pr2` is refreshed, and CX4-L1, "a different commit on every refresh". `docs/reviews/coordinator/fix-933-batch-ci-cleanup-r4-coordinator.md:19,26` records both as FIXED. The gate's own output agrees with the import: `check-fixture-variation.py` prints `113 exempt with a written reason`, the old count. The new reasons exist only in dead code.

The dead first literal is also malformed. It holds 161 keys. From `:1635` on (`"check-agent-large-read.py": ("decide.doc", ...)`) it continues with per-file TUPLE entries spliced in from the `KNOWN_UNVARIED`/`EXAMINED_KEYS` region, so values of type `str` and `tuple` are mixed under a `dict[str, str]` annotation. This looks like a mechanical edit that pasted a large span. If someone later deletes the second copy, thinking it is the duplicate, the live `EXEMPT` becomes that malformed literal.

- **Failing input:** `python3 -c "import importlib.util as u; s=u.spec_from_file_location('m','scripts/check-fixture-variation.py'); m=u.module_from_spec(s); s.loader.exec_module(m); print(m.EXEMPT['batch-ci.py:bind.sha'])"` prints "a different commit on every refresh". It should print the r4-fixed text that cites `commit-tree` at batch-ci.py:1417.
- **Fix:** restore `scripts/check-fixture-variation.py` from `6a111c8f6^`, then change only the three reason strings in the single `EXEMPT`. The resulting diff should be about 4 lines. Check that `grep -c '^EXEMPT' scripts/check-fixture-variation.py` prints 1 and that the import above shows the new text.

### R5-M1 (Medium): the duplicate-key guard cannot see a re-bound ratchet name, which is how R5-H1 got through

`_duplicate_ratchet_keys` (`scripts/check-fixture-variation.py:3251-3306`) creates `seen` fresh for each assignment node (`seen: "set[str]" = set()` inside the `for node in tree.body` loop). So two `EXEMPT = {...}` literals with the same keys produce no duplicates. Its docstring says it exists for the PR #295 r5 High: "the last one silently replaces the first … the guard stayed GREEN". R5-H1 is the same failure one level up, a repeated NAME rather than a repeated key, and the self-test passes it (67/67).

- **Failing input:** the current HEAD file. `_duplicate_ratchet_keys(open('scripts/check-fixture-variation.py').read())` returns `[]`, even though `EXEMPT` is assigned twice and every reason in the first copy is discarded.
- **Fix (proposed, a hypothesis):** report any name in `wanted` that is assigned more than once in `tree.body`, plus a self-test case with two `EXEMPT` literals. This could be filed rather than folded, but R5-H1 itself has to be folded.

### R5-L1 (Low): the line range cited in the reasons and in backlog #940 misses the `pr2` line

The new reasons (dead, per R5-H1) and backlog #940 cite `batch-ci.py:3052-3058` for "refreshes ONE member, PR 2 on `pr2`". At HEAD, `"REFRESHED PR #2"` is at :3053 and `refreshed = gh.head(2)` is at :3056. The T7 row 6 case starts at :3058, and its `["--bind", gate["ids"][-1], "--branch", "pr2", "--sha", refreshed]` is at :3062, outside the cited range. Citing :3050-3062 would cover it.

### Claims checked and found TRUE (in the text that is meant to be live)

- "one call site each": `renew(n)` is at `batch-ci.py:1419` and `bind(v["headRefName"], c)` at `:1422`. Those are the only non-def calls in the file.
- `bind.sha`: "the commit `_refresh` builds itself with `commit-tree` (batch-ci.py:1417) and pushes" is true (:1417 `commit-tree`, :1421 push of `c`, :1422 `bind(..., c)`). T7 row 6 asserts `--sha refreshed` where `refreshed = gh.head(2)` (:3056, :3062).
- The #933 `_refresh` call at `:2661` passes `None, None` for `renew`/`bind` and stops at `write-tree`. It does not reach them, so it varies nothing there.
- Backlog #940's claims are accurate. Only PR 2/`pr2` is refreshed, so a mutant `renew(2)` or `bind("pr2", c)` would pass, and the FAILS-IF names an observable mutant outcome.
- Q2 (could a case vary the expression?): no. The arguments are fixed expressions (`n`, `v["headRefName"]`, `c`) inside `_refresh`'s body, with one site each, so no added case can vary the expression. The exemption is needed for the static reading. The run-time gap is exactly #940's second-member fix. No different fix would clear the static finding short of restructuring `_refresh`.

### 478fd9a96 (sweep-growth row)

The row's reason is true. `check-sweep-growth.py --base origin/master` (local ref, no fetch) measures growth 45.9 s against an allowance of 46 s from the 1 row, and prints `OK — covered by the allowance.` No finding.

## Commands run (in the worktree, at the head above)

| Command | rc | Last line |
|---|---|---|
| `python3 scripts/check-fixture-variation.py` | 0 | `fixture variation OK — 3213 parameter(s) examined across 121 file(s); 97 known-unvaried ratcheted, 113 exempt with a written reason` |
| `python3 scripts/check-fixture-variation.py --self-test` | 0 | `67/67 passed` |
| `python3 scripts/gen-backlog-page.py --self-test` | 0 | `254/254 passed` |
| `python3 scripts/check-features.py` | 0 | `feature map: 45 nodes (30 built, 4 absent, 11 stateless); 31 backlog areas all claimed exactly once` |
| `python3 scripts/check-docs.py` | 0 | `Documentation integrity OK` |
| `python3 scripts/check-plan-code.py --anchors .` | 0 | `anchors: every mutation anchor resolves exactly once — 115 manifests, 8809 entries read under .` |
| `python3 scripts/check-sweep-growth.py --base origin/master` | 0 | `OK — covered by the allowance.` |
| module import of `check-fixture-variation.py`, `EXEMPT[...]` | — | stale r3 reasons live; `len(EXEMPT) == 113` (R5-H1) |
| AST scan of top-level assignments | — | `EXEMPT` at :1538 (161 keys, str+tuple values) and :2673 (113 keys, == parent) |

All gates are green over a file whose fold is dead code. Green here does not mean the r4 fold landed.

VERDICT: NOT CONVERGED
