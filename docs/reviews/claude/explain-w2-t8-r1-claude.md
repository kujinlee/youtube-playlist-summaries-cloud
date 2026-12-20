Reviewed head: 576f73cfa193cdd7d4c6fcd3d6c635b9ac49c7c7

# explain wave 2 Task 8, round 1, Claude half (adversarial code review)

Scope: `git diff explain-w2-t7...HEAD` (commits 9ec3d3986, b3f5e3154): `docs/backlog-page.json`,
`scripts/gen-backlog-page.py` (DATA, PageDataError, PageData, load_page_data, 10 cases), its manifest (+3),
`expected_mutations.py` (108 -> 111), one `scripts/sweep-growth.jsonl` row.

## What was run

| Check | Result |
|---|---|
| `python3 scripts/gen-backlog-page.py --self-test` | 296/296, rc 0 |
| `python3 scripts/check-explain-waves.py --self-test` | 244/244, rc 0 |
| `python3 scripts/check-explain-waves.py --wave 2 --run` | 7 met, 6 not met, 0 not run (matches the claim); w2-g3/goals/group-claims-still-reads MET |
| `python3 scripts/check-plan-code.py --anchors .` | every anchor resolves once (121 manifests) |
| The 3 new mutations, applied to copies of the generator inside `scripts/` and each `--self-test` run | each 295/296, the ONLY red case being the one its `expect` names (behaviour 4, 9, 6) |
| Behaviour 1 field by field, by hand | summaries, answers, roots, depends, groups `==` the literals; key ORDER also equal (`list(a) == list(lit)` for every dict); answers are list-of-tuple, groups 4-tuples with a list of int members, as the literals |
| `notes` completeness | every comment line in the literal range (gen-backlog-page.py 124-660) is in `notes`, except the INDEX_TITLE/INDEX_DEK block (412-425) and RELATIONS' line (638), which stay in the script by design |
| `check-sweep-growth.py --base origin/master` | OK, growth 109.7 s vs allowance 110 s (2 rows) |
| `check-sweep-growth.py --base explain-w2-t7` | **REFUSED**, growth 66.6 s vs allowance 56 s (finding M1) |
| 20 hand-built inputs through `load_page_data` | see L1, L2; every other wrong shape (non-string summary, group of 3 fields, group as a list, answers pair of 3, answers as a dict, roots value a string, root label an int, member `true`, version `true` / `1.0`, non-UTF-8 bytes, a BOM, an empty file) is refused with the key named |

## Findings

### MEDIUM M1 — the sweep-growth row is 11 s short once Task 7 (PR #783) lands; CI's sweep-growth step goes red

`scripts/sweep-growth.jsonl:305` records 56 s and its reason says "the rest of the 56 s is the stacked Task 7 row
priced at the base fork point", i.e. it assumes the three new mutations cost less than 56 s. They cost 66.6 s on
their own. Measured: `python3 scripts/check-sweep-growth.py --base explain-w2-t7` prints `growth 66.6 s … allowance
56 s from 1 row(s)` and `REFUSED — … 11 s past its allowance. +66.6 s scripts/gen-backlog-page.py`. CI runs
`check-sweep-growth.py --base "origin/$GITHUB_BASE_REF"` (`.github/workflows/ci.yml:1233`). Against today's master
it passes only because Task 7's row (54 s) over-covers Task 7's own growth (109.7 s total vs 110 s allowance, 0.3 s
of slack). Failure scenario: PR #783 (in CI now) squash-merges; this branch's PR, based on master, now diffs only its
own row (56 s) against 66.6 s of growth, and the PR-only sweep-growth step refuses. Fix: the row's seconds should be
the growth this task alone adds (67), and its reason should not lean on the Task 7 row.

### LOW L1 — duplicate JSON keys and colliding row keys load silently, last one wins

`scripts/gen-backlog-page.py` `load_page_data` → `json.loads(text)` and `rows()` (`out[int(k)] = v`). Measured:
`{"summaries": {"3": "a", "3": "b"}, …}` loads as `{3: 'b'}`; a duplicated top-level `summaries` key loads the
second; `{"3": "a", "03": "b"}` loads as `{3: 'b'}`; `"007"` loads as row 7. The docstring says "anything else
wrong … raises PageDataError". Failure scenario (from Task 10 on, when the file is the only source): a hand edit
that pastes a second `"52": …` summary, or a merge that leaves two `answers` entries for one row, silently drops one
and the page renders the other with no refusal. The Python literal had the same last-wins property, so this is not a
regression against the literals; it is a gap against the loader's own contract. Cheap fix:
`json.loads(text, object_pairs_hook=…)` refusing a repeated key, and `[1-9][0-9]*|0` for row keys.

### LOW L2 — a deeply nested file escapes as RecursionError, not PageDataError

Measured on Python 3.14.4: a file whose `summaries` is 200,000 nested `[` raises `RecursionError: Stack overflow …
while decoding a JSON array` out of `load_page_data`. The `except ValueError` around `json.loads` does not catch it.
Failure scenario: in Task 10, `main` turns a `PageDataError` into one refusal line and rc 2 (Task 10 behaviour 4);
this input gives a traceback instead. Adversarial-only input; catch `RecursionError` beside `ValueError`.

### LOW L3 — behaviour 1's case cannot see an ORDER change in the dict fields

The case compares `d.summaries == SUMMARIES` etc.; dict equality ignores order. Today the orders are equal (checked
by hand above), and the generator mostly sorts (`sorted(...)` over DEPENDS at 848/911), but `ROOTS.items()` (839,
902, 4133) is iterated in file order, so with two or more roots a reordered `roots` object would change the page and
still pass case 1. Not a defect at this head (one root). Comparing `list(d.roots.items()) == list(ROOTS.items())`
(and the same for the other dicts) would make "field by field" include order.

## Areas examined with no finding

- Refusal paths 4-10 each refused for the reason the case names: every case builds its bad input from `_doc_text`,
  whose unchanged control loads in cases 6 and 8, so a PageDataError there can only come from the one changed field.
  Case 9 checks the version text outside the path; case 4/10 check the path is named.
- Behaviour 10: a directory raises IsADirectoryError (OSError) -> PageDataError; only FileNotFoundError is "absent".
- `check-explain-waves.py` data guards with the file now present: `plant_sites` (stage "literals") plants into both
  the literal and the data file, since the file holds every key; `plant_data` marks only strings, so the planted
  file keeps the loader's shape (depends' relation/root untouched); `refuses_edits` drops one key from the real file.
  MET for g3/goals/group-claims is still earned by the literal (what the readers read at this stage), as designed.
- Composition: Task 9's readers use `json.load` and their own keys, not `load_page_data`, and the file's raw shape
  (`roots` slug -> {label, detail}, `depends` row -> [relation, root, note], `groups` objects) is what those readers
  and `DATA_WITHOUT_ROOTS` expect. Task 10's import-with-no-file case is unaffected: nothing loads at import.
  `depends` roots are not checked against `roots` by the loader; `depends_errors` already owns that.
- Case count 286 -> 296 matches 10 added cases; manifest count 108 -> 111 matches 3 added entries.

VERDICT: NOT CONVERGED
