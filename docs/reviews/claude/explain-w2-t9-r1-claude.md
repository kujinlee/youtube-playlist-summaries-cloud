Reviewed head: 621055d1274ae8e8b8baf40369db59bbd17e8dc7

# explain-w2-t9 — round 1, Claude half (adversarial)

Scope: `git diff explain-w2-t8...HEAD` (6a35e6d4d, 621055d12). This is plan Task 9 (cut F′): the three readers read
`docs/backlog-page.json`. I read the plan's Task 9 in full, including both ⟳ amendments, and Task 10.

## What I ran

| Check | Result |
|---|---|
| `check-anchors.py --self-test` | 33/33, rc 0 |
| `gen-goals-page.py --self-test` | 111/111, rc 0 |
| `check-group-claims.py --self-test` | 40/40, rc 0 |
| `check-explain-waves.py --self-test` | 244/244, rc 0 |
| `--wave 2 --run` (no `--require`) | 8 MET / 5 NOT MET, rc 1. This is the ratchet: MET targets are not required in this run |
| `--wave 2 --run --require <the ci.yml W-5 list>` | 8 MET, rc 0 |
| Real-repo verdicts: `check-anchors.py`, `check-group-claims.py` | rc 0 / rc 0 |
| Old literal parsers (the regexes at `explain-w2-t8`) vs `json.load` of the data file | `roots` sets equal. `depends` lists equal, in the same order, ints identical. GROUPS tuples equal, members are `int` lists on both sides. On real data, no verdict can change |
| Old readers (`explain-w2-t8`'s three files) in a scratch worktree at HEAD, `--only` the four data targets | All NOT MET. G3 names decoy `w2-decoy-root`, goals names decoy `backlog #987655`, groups names `W2 decoy group`. Refuses-missing: rc 0 for each single-key input |
| Hybrid G3 reader (`roots` from the data file, `depends` from the literal) | `w2-g3-still-reads` NOT MET, naming `w2-decoy-dep-root`. Both G3 observations have their own decoy |
| `check-plan-code --mutate . --only` each reader (scratch worktree) | 14/14, 13/13 and 48/48 killed, each attributed to the case it names |
| The two check-explain-waves mutations, each applied in a copy | Each turns its named case "behaviour 1's wave" red, plus the W-5 pin. 242/244 |
| `check-plan-code --anchors .` | every anchor resolves once |
| `check-fixture-variation.py` | OK |
| `check-sweep-growth.py --base origin/master` | OK, growth 341.1 s vs allowance 342 s |
| `check-sweep-growth.py --base explain-w2-t8` | **REFUSED, 30.3 s vs 30 s**. See M1 |

Malformed-input probe, through each reader's `main`/`check` with its data path pointed at a temp file:

- Each of these is a clean rc 2 `CANNOT RUN` naming the file: a directory at the path, non-JSON, a JSON list, `null`, non-UTF-8.
- Each of these is a clean rc 2 `CANNOT RUN` that also names the key: `roots`/`depends` missing alone, `roots`/`depends` a list, a depends entry of arity 2 or holding an int, `groups` missing, `groups` a dict, `groups` empty.
- String members exit rc 1 with findings, never silent.
- A non-list `members` raises a traceback. See L1.

## Findings

### M1 — MEDIUM: the sweep-growth row under-records by 1 s; the PR-only gate goes red once PR #784 lands
`scripts/sweep-growth.jsonl:308` (row `explain-w2-t9`, `"seconds": 30`).

The branch adds 4 mutations:
- check-explain-waves: 30.0 s
- gen-goals-page: 0.14 s
- check-anchors: 0.092 s
- check-group-claims: 0.041 s

That totals 30.27 s, and the row records 30. Measured:
`python3 scripts/check-sweep-growth.py --base explain-w2-t8` → `REFUSED — this branch raises the sweep's predicted cost
by 30.3 s, 1 s past its allowance` and it prints the row to append, with `"seconds": 1`.

It passes against `origin/master` today only because the stacked Task 8 rows carry 0.8 s of rounding slack (r3 rounded
133.2 up to 134). Failure scenario:
1. PR #784 squash-merges.
2. This branch merges master in.
3. The fork point now holds Task 8's manifests and rows, so this branch's allowance is its one 30 s row.
4. CI's `check-sweep-growth.py --base "origin/$GITHUB_BASE_REF"` (ci.yml:1233) exits 1.

Fix: record 31. The reason also says the three reader mutations "cost 0.2 s together". They cost 0.27 s.

### L1 — LOW: a non-list `members` in the data file tracebacks instead of a clean refusal
`scripts/check-group-claims.py:337` (`load_groups`), consumed at `claim_errors` `for n in members`.

Measured: a data file with `"members": 21` or `"members": null` makes `check(BACKLOG, data)` raise
`TypeError: 'int' object is not iterable`. The CLI then exits 1 with a traceback, and rc 1 means "a finding" in this
script's contract, not CANNOT RUN.

It is never a pass, so the plan's FAILS IF is not breached. But the loader checks that `groups` is a list of objects
and stops there. The other two readers check their value shapes (the depends arity/type) and refuse cleanly. This is
the one malformed path the brief asked about that tracebacks. A hand-edited JSON file makes this far more likely than
the Python literal ever did. Before this change, `load_page_data` (Task 8, r3 "members held to the row rule") was the
only member check, and it is deliberately not called here.

Fix: refuse in `load_groups` when a present `members` is not a list of ints, with the file and key named. That needs a
case and a mutation.

### L2 — LOW: the stated kept generator uses omit check-group-claims' row parser, which the plan's table does not list
`scripts/check-group-claims.py:221-235` (`_gen_rows` → `load_rows` → `gen-backlog-page.parse`).

The brief claims the kept generator uses are exactly gen-goals-page's `publish_rows` and check-group-claims'
`_index_words`. Behaviour 9 says the table's uses "are the only remaining ones". There is a third: the
`_gbp_rows` import for `parse`, added by backlog #471 Task 4 (978db15c7, 2026-12-16), after the plan's table was
written.

It is not content: it parses rows, not ROOTS/DEPENDS/GROUPS. So no behaviour is wrong. But the claim as written is
inaccurate, and the PR should name the third use rather than assert two.

Related bound, not a defect today: the behaviour-9 text case looks for `\.\s*GROUPS\b` and `"_gbp"`. A
`getattr(_gen_rows(), "GROUPS")` would pass it, and `_gen_rows()` already hands this file a live generator module.

### L3 — LOW: each reader's "old location" mutation is killed by a case that pins the path constant
`scripts/mutations/{check-anchors,gen-goals-page,check-group-claims}.json`, last entry. Each mutation moves `DATA` to
the generator path, and it dies through the `_shipped` / "reads the shipped data file at docs/backlog-page.json" case,
which compares `DATA`'s path string and reads the keys.

That kills the mutation as written. A reversion that keeps `DATA` but reads the literal inside the reader is
different: I measured that the old readers and a hybrid G3 are each refused by the wave-2 guards' decoys, not by any
reader suite. The same holds for the behaviour-9 text cases, which catch only the old parser names. This is
acceptable: the spec's mutation is the path, and the decoy is check-explain-waves' job. Noting it so nobody cites
these three mutations as proof that the suite would catch a reader going back to the literal.

## Hunt items with no finding

1. **Same verdicts on real data.** Verified equal. Types and order match: JSON `depends` keys are strings, and both
   G3 (`item` is only formatted) and goals (`int(n)`) handle that. Members are ints on both sides. One semantic
   widening: goals' old `DEPENDS_ROW` skipped an empty root and the new reader includes it. That makes no difference on
   real data, where no root is empty.
2. **Missing-key paths.** Each reader is rc 2 on its own key missing alone, a wrong type or a missing file, and never
   rc 0 on any of them. `roots: {}` with `depends: {}` passes G3 and the goals page. That is content saying "none",
   the same as an empty literal did before, not an unread value.
3. **Behaviour 9.** No `ROOTS`, `DEPENDS` or `GROUPS` read, by text or by import, outside the suites. L2 covers the
   extra non-content use.
4. **The data guards.** Each is MET because the plant in the data file is reached, and each turns NOT MET by its decoy
   under the old reader. G3's two observations are each guarded (hybrid run). Refuses-missing is MET with each key
   missing alone, and NOT MET (rc 0 twice) under the old reader. No guard is MET for an ambient reason.
5. **W-5 addition.** It is required by the ratchet: an unrequired MET target makes `--run` exit 1. It mirrors how
   Task 7 extended W-5, it only tightens, and its mutation dies via the named case. **argv change.** `main` recurses
   into `self_test` if `--self-test` is in `sys.argv`, so the reset is needed. `sys.argv[:1]` drops a string literal
   that is not a load, and hides no real load from check-shipping-sets.
6. **Mutations and counts.** Mutations die where claimed, anchors resolve and expected counts match. The sweep-growth
   arithmetic is M1.

**Task 10.** Nothing here blocks the literals leaving. Each kept import reads only `publish_rows`, `INDEX_TITLE`,
`INDEX_DEK` or `parse`, and no reader suite compares against the literals.

VERDICT: NOT CONVERGED
