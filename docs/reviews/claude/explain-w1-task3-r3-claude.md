Reviewed head: 1394dec13121c780be7160502d3763d65d69bb5f

# Explain wave 1, plan Task 3 (registration, backlog #762), review r3, Claude half

Subject: the round-2 fold (565b305f, e5da8e5c, 1394dec1) plus 34cb8130 and 28db4394, on branch
`explain-w1-s3-registration`, PR #668. Read against round 2 (Codex) and its coordinator record, round 1's three
documents, plan Task 3 (behaviours 7, 18, 19) and Task 4, and spec §5.

Mandate: refute that each round-2 finding is fixed and that its fix added no defect.

## Checks run

| Check | Result |
|---|---|
| `python3 scripts/explainer-serve.py --self-test` | rc 0, `418/418 passed` (2 min 10 s) |
| `python3 scripts/regen-pages.py --self-test` | rc 0, `128/128 self-test cases passed` |
| `python3 scripts/check-sweep-growth.py --base origin/master` | rc 0, growth 6,699.7 s, allowance 6,700 s from 3 rows |
| `python3 scripts/check-merge-ready.py --flagged-block` | rc 0, no output (no loosening ids flagged) |
| 4 mutations killed by hand, each on its own `git archive HEAD` copy in the scratch dir | each killed by the case it names (below) |

Mutations killed by hand (the named `expect` case was the line printed `[FAIL]`, suite rc 1):

1. "review r2 F2: the runner is not re-checked at Refresh, …" → killed by "review r2 F2: a runner swapped AFTER
   registration for a symlink to a runner OUTSIDE scripts/ is refused at Refresh …".
2. "review r2 F2: Refresh runs the registered NAME, …" → killed by "review r2 F2: Refresh runs the runner's RESOLVED
   path …".
3. "review r2 F4: a table named as a keyword …" → killed by "plan Task 3 behaviour 10 REGENERABLE rebound through
   globals().update(REGENERABLE=...) …".
4. "plan Task 3: the runner's name is not checked as a bare *.py name, …" (the F5 re-pointing) → killed by "plan
   Task 3 behaviour 7 a runner named ./x.py, which resolves inside scripts/ …".

## Each round-2 finding, attempted refutation

- **F1 (anchors).** Every edit anchor of the four mutations I applied occurred exactly once in the HEAD copy (my
  harness asserted `count == 1` before replacing). `check-sweep-growth.py` loads all manifests and prints a number,
  not CANNOT RUN. Not refuted.
- **F2 (containment at use).** `scripts/explainer-serve.py:2913-2926`: under the page lock, `_resolved_inside`
  re-resolves `PAGE_RUNNER` and the argv carries `str(runner)`, the resolved path. A refusal `return`s inside the
  inner `try`, so the `finally: lock.release()` runs; no other state is written before it. A relative path cannot
  reach here (`PAGE_RUNNER` is `SCRIPTS / <validated bare name>`), and a symlinked parent is handled because both
  sides of the comparison are resolved. The resolved runner sits in the same directory as the name, so the real
  runner's `SCRIPTS = pathlib.Path(__file__).resolve().parent` (`scripts/regen-pages.py:124`) is unchanged. Not
  refuted. See L2 for the one input it re-reads that it could have pinned.
- **F3 (sweep-growth).** Re-derived: 164 kept mutations 55 → 85 s = 4,920; control and re-control 52 → 80 = 56;
  the 20 new server mutations (164 → 184) at 85 = 1,700; 2 new regen-pages mutations at 11.7 = 23.4. Total
  6,699.4 s against the check's 6,699.7 s, and the rows sum 409 + 5,951 + 340 = 6,700. The 5,951 row equals
  4,920 + 56 + 7 × 30 (round-1's 7 re-priced) + 9 × 85 (round-1 fold's 9) exactly. It is a faithful count, and the
  re-price is labelled an estimate by ratio, not a CI timing. Not a loosening.
- **F4 (string / keyword table writes).** The two new branches catch `setattr(..., "REGENERABLE", …)`,
  `globals()["REGENERABLE"]`, `globals().update(REGENERABLE=…)`, `dict(REGENERABLE=…)`, a dict-literal key and
  implicit concatenation (`'REGEN' 'ERABLE'` is folded to one constant by the parser). regen-pages.py's derived
  name `regenerable.__name__.upper()` evaluates to the same key, so what that suite's AST check accepts is unchanged
  (its suite is green and it contains no other table-name string: grep found none). The fix is sound for what it
  claims; L1 is about what the stated bound leaves out.
- **F5.** Mutation 4 above.
- **Pins and counts.** `expected_mutations.py` pins 184 for the server; the manifest diff adds exactly four entries
  (rest re-anchored); suites are 418 and 128 as the coordinator record says.

## Findings

**L1 — Low — `scripts/explainer-serve.py:298-306` (the `_table_writes` docstring bound) and `:310-321`.**
The bound says the only writes not seen are "through an alias" or "a name built at run time". I ran
`_table_writes` over a runner whose literal is followed by each of these lines; every one returned `[]`, and every
one changes the table at run time while the server keeps the registered literal:
- `dict.update(REGENERABLE, {'alpha-page': 'x.py'})` and `dict.__setitem__(REGENERABLE, 'alpha-page', 'x.py')`
  (the mutator branch roots at `dict`, not the table);
- `import operator; operator.setitem(REGENERABLE, 'alpha-page', 'x.py')` (the table is passed as an argument);
- `class REGENERABLE: ...` at module level, `def REGENERABLE(): ...`, or a module-level `match` capture
  `case REGENERABLE:` (the name is bound by a `ClassDef`/`FunctionDef`/`MatchAs` string, not a `Name` in `Store`);
- `exec("REGENERABLE['alpha-page'] = 'x.py'")` (a literal source string, not a name built at run time).
Failure scenario: a runner that registers with `REGENERABLE = {'alpha-page': 'fixture-gen-alpha.py'}` and later
calls `dict.update(REGENERABLE, {'alpha-page': 'fixture-gen-beta.py'})` passes the start check, and a Refresh of
`alpha-page` passes the server's 404 check against the alpha generator while the runner runs beta. These gaps
predate round 2 (round 1's scan had them) and the threat model is a trusted runner in `scripts/`, so this is
Low. Fix either way: treat any `Load` of a table name as a call argument and the four binding constructs as writes,
or rewrite the bound so it lists these instead of claiming only alias and run-time names escape. Not fix-induced.

**L2 — Low — `scripts/explainer-serve.py:2916-2917`.** The Refresh re-check compares against
`PAGE_RUNNER.parent.resolve()` as it is NOW, not the `scripts/` the server registered from. If `scripts/` itself is
replaced after `start` by a symlink to another directory that holds a valid runner of the same name, the re-check
passes and that other directory's runner is executed. This needs write access to the repository root, the same
trust class as the accepted residual in the comment above it, so it is Low. Pinning the resolved `scripts/` at
registration would close it at no cost.

Note (not a finding): the residual comment's own argument ("whoever can write `scripts/` can already rewrite this
server") applies equally to the swap F2 fixes, since planting a symlink in `scripts/` needs that same access. The
re-check therefore guards against drift and mistakes, not an attacker. That is a fine reason to keep it; the
comment could say so.

## Verdict reasoning

All five round-2 findings are fixed, each new or re-pointed mutation I tried dies by its named case, the
sweep-growth row is an exact count, and the fold introduced no defect I could construct. L1 and L2 are Low,
pre-existing or same-trust-class, and suitable to file rather than to hold the PR.

## Loosening answers

VERDICT: CONVERGED
