Reviewed head: e5bc84c0956c1981426f650e9208abee7ac9a03d

# fix-493-regen-hook-failure — round 5, Claude adversarial re-check

**Subject:** branch `fix-493-regen-hook-failure`, head `e5bc84c09`. **Scope:** what changed after the r4 convergence
(`bca145bed`): the merge of origin/master `d674626fd` (ledger resolution only) and the fold `d674626fd..HEAD`
(`d78643aa6`, `e5bc84c09`). Mandate: try to REFUTE.

## What was checked, and how

| Claim | Method | Result |
|---|---|---|
| The since_ns case drives two DISTINCT dates | read `scripts/regen-pages.py:982-998`: `_dated_marks(1_600_000_000e9)` and `_dated_marks(1_700_000_000e9)`, each a fresh temp dir | holds — a hard-coded constant `since_ns` passes one call and fails the other |
| fresh dated exactly, older raised + rewritten, newer kept with its note | expectation `{"fresh": (0, "exit 1: late\n"), "older": (0, "exit 1: late\n"), "newer": (10**9, "exit 1: newer\n")}` against `mark_failed` (`scripts/explainer-serve.py:543-566`): the `>=` early return keeps the newer marker; `os.utime(ns=(since_ns, since_ns))` dates the others exactly | holds; offsets are integer-ns deltas, not float mtimes |
| regen-pages mutation dies by the case it names | applied the manifest edit (`since_ns=since_ns)` -> `since_ns=None)`) to a scratch copy of `scripts/` and ran `--self-test` | named case `[FAIL]`s (139/148 vs an unmutated scratch baseline of 141/148; the 7 baseline failures are ambient repo-root cases from running outside the repo) |
| explainer-serve mutation dies by the case it names | loaded the original and the mutated module from scratch and evaluated the case body | original True; mutant returns `sorted(REGENERABLE)[0]` for both names (raises IndexError where REGENERABLE is empty; a real page name, never `zz-alpha`/`zz-beta`, inside the suite) — the runner's falsy branch and its `except` arm (`explainer-serve.py:6332-6340`) both print `[FAIL]` |
| `expect` strings match a case title exactly once | AST-walked every `case(...)` title in both files | 1 match each |
| pins and counts | `len()` of `regen-pages.json` = 82, `explainer-serve.json` = 301, equal to the pins in `expected_mutations.py`; no duplicate mutation names; USAGE lines say 150 / 541; `regen-pages.py --self-test` prints `150/150` | consistent |
| sweep-growth allowance | `check-sweep-growth.py --base origin/master` | rc 0, growth 887.4 s, allowance 888 s from 4 rows — covered |
| merge resolution of the two ledgers | multiset of lines: merge == parent1 + parent2 − merge-base, for `scripts/sweep-growth.jsonl` and `docs/reviews/decision-scheme/decision-log.jsonl` | missing [] / extra [] / no conflict markers; both parse as JSONL (213 sweep rows, no duplicate rows) |

## Gates run (rc + last line)

- `python3 scripts/regen-pages.py --self-test` — rc 0 — `150/150 self-test cases passed`
- `python3 scripts/check-fixture-variation.py` — rc 0 — `fixture variation OK — 3228 parameter(s) examined across 122 file(s); 97 known-unvaried ratcheted, 115 exempt with a written reason`
- `python3 scripts/check-plan-code.py --anchors .` — rc 0 — `anchors: every mutation anchor resolves exactly once — 116 manifests, 8865 entries read under .`
- NOT RUN: `explainer-serve.py --self-test` in full, and `check-plan-code.py --mutate . --only …` (the per-mutant cost of the 301-mutation explainer-serve manifest is far past the call bound); the kills above were established by direct evaluation instead.

## Findings

- **CL5-L1** `scripts/regen-pages.py:999` — the fold's edit left `_mk2 =pathlib.Path(...)` (missing space after `=`).
  Cosmetic; the line was touched only because the new block was inserted above it. Evidence: `grep -n '_mk2 =pathlib'`.
- **CL5-I1** `scripts/regen-pages.py:985` — `_dated_marks` leaves its two `mkdtemp` directories behind, as the
  neighbouring `_mk`/`_mk2` cases already do. Information only; matches the file's existing pattern.

Nothing above Low. The new cases assert what their titles claim, both mutations die by the case they name, pins,
counts and the sweep allowance agree, and the merge kept both sides of both ledgers without dropping or duplicating a
row.

VERDICT: CONVERGED
