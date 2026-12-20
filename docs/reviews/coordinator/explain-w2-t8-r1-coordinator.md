# Round 1 — `explain-w2-t8` — coordinator — NOT CONVERGED (both halves); folded

Subject: explain-plugin wave 2, Task 8 (plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`):
`docs/backlog-page.json` and its one loader, `load_page_data` in `scripts/gen-backlog-page.py`, with 10 cases, 3
mutations and one sweep-growth row. Both halves reviewed head `576f73cfa`. Codex
(`docs/reviews/codex/explain-w2-t8-r1-codex.md`) reported NOT CONVERGED: 2 MEDIUM, 1 LOW. Claude
(`docs/reviews/claude/explain-w2-t8-r1-claude.md`) reported NOT CONVERGED: 1 MEDIUM, 3 LOW. Claude's L1 covers both
Codex MEDIUMs: CX-M1 (colliding row keys) and CX-M2 (duplicate JSON keys) are each one half of CL-L1.

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w2-t8
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: wave2-page-data-loader, disposition: fixed}
  - {id: CX-M2, severity: Medium, aim: deliverable, fix_induced: false, component: wave2-page-data-loader, disposition: fixed}
  - {id: CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: wave2-page-data-loader, disposition: fixed}
  - {id: CL-M1, severity: Medium, aim: instrument, fix_induced: false, component: sweep-growth-ledger, disposition: fixed}
  - {id: CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: wave2-page-data-loader, disposition: fixed}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: wave2-page-data-loader, disposition: fixed}
  - {id: CL-L3, severity: Low, aim: instrument, fix_induced: false, component: wave2-page-data-loader, disposition: fixed}
```

## Rulings

| Ruling | Findings | What was done, and what was MEASURED |
|---|---|---|
| R1 | CX-M2 = CL-L1 (duplicate keys) | **FIXED.** `json.loads(text, object_pairs_hook=unique)`: a key repeated in ANY object raises `PageDataError` naming the file and the key, and is re-raised as itself, not wrapped as "not JSON". **Measured red first** at head `9964b2b33`: `"version": 2, "version": 1` LOADED (summaries `{3: 's'}`), and `{"3": "s", "3": "t"}` LOADED as `{3: 't'}`. After: both `PageDataError … key 'version': repeated in one object` / `key '3': …`. Case *r1 R1* (the control loads). Mutation *a repeated key accepted*, killed by r1 R1 alone (299/300). |
| R2 | CX-M1 = CL-L1 (non-canonical row keys) | **FIXED.** `ROW_KEY = [1-9][0-9]{0,5}` (fullmatch) for every row-keyed field (`summaries`, `answers`, `depends`, through the one `rows()` helper). **Choice stated: row 0 is refused** — the backlog's rows start at 1, so no literal could hold row 0 as a backlog row; and at most 6 digits (1-999999). **Measured red first:** `"03"` LOADED as row 3; `"3"` + `"03"` LOADED as `{3: 'y'}`; `"007"` in answers LOADED as row 7; `"0"` in depends LOADED as row 0. After: each `PageDataError` naming the field and the key. Case *r1 R2*. Mutation *a leading-zero or row-0 key accepted* (`[0-9]{1,6}`), killed by r1 R2 alone. |
| R3 | CX-L1 | **FIXED** by R2's length bound: refused before `int()`. A key over 24 characters is shown as its first 24 plus its length. **Measured red first:** a 5,000-digit key raised raw `ValueError: Exceeds the limit (4300 digits) …`; a 7-digit key LOADED. After: both `PageDataError`; a 6-digit key loads. Case *r1 R3*. Mutation *the length bound dropped* (`[0-9]*`), killed by r1 R3 alone. |
| R4 | CL-L2 | **FIXED.** `load_page_data` reads the file, then calls `_page_data_of(path, text)` (the parse and the whole shape walk) inside `except RecursionError`, raising `PageDataError: … nested too deeply to read`. The shape walk has no recursion of its own; the catch covers it anyway, and covers a `repr` in an error message. **Measured red first:** 200,000 nested arrays as a summary raised `RecursionError: Stack overflow (used 16352 kB) while decoding a JSON array`. After: `PageDataError` naming the file. Case *r1 R4* (a shallow nesting is refused for its shape). Mutation *the RecursionError catch dropped*, killed by r1 R4 alone. |
| R5 | CL-L3 | **FIXED.** Behaviour 1 compares `list(items())` for `summaries`, `answers` and `depends`, each root's `(slug, list(fields.items()))`, and `groups` as a list; and loads a copy of the real file with every movable order reversed (summaries/depends keys, the groups list, answers keys and each row's pairs), which must be unequal on those four. `roots` cannot move: the file has ONE root, and the loader rebuilds each root's fields in `ROOT_FIELDS` order — stated in the case name. **Measured:** a production mutant, the loader returning each row-keyed field reversed (equal as a dict), SURVIVED the head's behaviour 1 (296/296 on the head's script with the mutant applied) and is killed by the new behaviour 1 alone (299/300). That mutant was chosen over mutating the case's own comparison, because it is a real loader defect the old case could not see. |
| R6 | CL-M1 | **FIXED.** A NEW row appended to `scripts/sweep-growth.jsonl` (the existing one unedited): 122 s = this fold's 5 mutations × 22.202 s (111 s) + the 11 s the first row under-recorded (3 × 22.202 = 66.6 s vs 56 s). Task 8's eight mutations = 177.6 s = 56 + 122, so the branch passes against `explain-w2-t7` without Task 7's row. **Measured:** `check-sweep-growth.py --base explain-w2-t7` and `--base origin/master` (see the fold commit's report). |

## Counts

Self-test 296 → 300 (+4: r1 R1, R2, R3, R4; behaviour 1 rewritten in place). The docstring says 300. Mutations
111 → 116 (`expected_mutations.py` matched). Each new mutation was applied to a copy of the generator in `scripts/` and
run through the whole self-test: each went red at 299/300 with ONLY its named case failing. The harness sweep was not
run locally: the 10-minute local refusal applies.

## Route and bet

**ACCRETE.** These are loader and case fixes inside one script, plus one ledger row. None came from an earlier fold.
This subject's decision-log row, carrying the bet for round 2, was appended to
`docs/reviews/decision-scheme/decision-log.jsonl` before round 2.
