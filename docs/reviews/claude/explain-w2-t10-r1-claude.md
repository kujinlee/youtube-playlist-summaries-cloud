Reviewed head: 342862f13c48821cea9526a18b272fd11cae8f54

# Explain wave 2, Task 10 (cut F): round 1, Claude half

Scope: `git diff explain-w2-t9...HEAD`, one commit, 342862f13. Plan Task 10 read whole, both amendments included,
and Tasks 11 and 13 read too.

## What I ran

| Check | Result |
|---|---|
| `gen-backlog-page.py --self-test` | 312/312, rc 0 |
| `check-explain-waves.py --self-test` | 244/244, rc 0 |
| `check-anchors.py` / `gen-goals-page.py` / `check-group-claims.py` / `check-fixture-variation.py --self-test` | 38/38, 117/117, 47/47, 87/87, all rc 0 |
| `check-explain-waves.py --wave 2 --run --require <the W-5 list>` | 9 met, 4 not met, 0 not run, rc 0 (`w2-no-foreign-content` MET) |
| `check-plan-code.py --anchors .` | every anchor resolves (121 manifests, 9652 entries) |
| `check-sweep-growth.py` | OK, 238.6 s growth against a 240 s allowance |
| Mutation slice, check-explain-waves, first 2 entries as committed (copy of the tree, pin set to 2) | **FAILED: 2 killed, 0 attributed** |
| Same slice with each `expect` re-joined into its string (the control) | OK: 2 killed, 2 attributed |
| Mutation slice, gen-backlog-page, the 8 new Task 10 entries | OK: 8 killed, 8 attributed |
| `main` against 13 malformed or edge-case data files (copy of the tree) | see the PageDataError section |
| check-features and check-reference-namespace, data file moved aside | both work; self-tests 132/132 and 76/76 |

## Findings

### BLOCKER B1: every string `expect` in `scripts/mutations/check-explain-waves.json` was split into a list of single characters

`scripts/mutations/check-explain-waves.json`: 146 of its 167 entries. This is the cause of the +26,868-line diff.
Each entry whose `expect` was a string at t9 now holds `list(that_string)`, for example
`"expect": ["t","h","e"," ","r", ...]`. The 20 entries whose `expect` was already a list are untouched. Joining each
list back gives the t9 string exactly, apart from the two entries the commit meant to re-expect. So the bytes were
rewritten by something that iterated a string where it expected a list.

`check-plan-code.py` (the attribution block, `wants = [want] if isinstance(want, str) else list(want or [])`, then
`unnamed = [(w, m) ... if len(m) != 1]`) requires every list member to equal exactly one red case name. A single
character matches none, so every killed mutation in the file is unattributed, which is a red verdict.

- **Measured:** in a copy of the tree with the manifest cut to its first 2 entries and the pin set to 2,
  `check-plan-code.py --mutate . --only scripts/check-explain-waves.py` gives `FAILED — ... 2 killed, 0 attributed to
  the case each names`, rc 1. It prints one line per character ("`expect` 'r' matched 0 red case(s)").
- **Control:** the same copy with each character list joined back into its string gives `OK — ... 2 killed, 2
  attributed`, rc 0.
- **Consequence:** this PR's diff names `check-explain-waves.json`, so the PR sweep selects it and goes red. If it
  were merged, the nightly full sweep would red on 146 entries. `--anchors` cannot see this because it does not read
  `expect` (OK above). The commit's claim that check-explain-waves went 166 to 167 with each entry dying via its named
  case cannot have been measured on this file.
- **Fix:** rewrite the file from t9's text with the 3 intended edits (the Task 7 entry's anchor and expect, the
  Task 9 entry's expect, the new Task 10 entry), keeping string expects as strings. Then re-run the check-explain-waves
  slice. Worth adding a refusal in `check-plan-code.py` for a list `expect` whose members are single characters, or for
  any member that is not a plausible case name. That would be a separate row.

### MEDIUM M1: with no data file, the self-test now dies with a traceback before its tally (t9 reached its tally)

`scripts/gen-backlog-page.py:2768` (`_real = load_page_data(DATA)`) and its derivations at body level, for example
`:3174` `_dep = next(iter(_real.depends))` and `:3219` `_gnum = next(...)`. With `docs/backlog-page.json` absent,
`_real` is the empty `PageData` and `next(iter(...))` raises `StopIteration` **outside any case**. The result is a
traceback and no `N/N` line.

- **Measured** (copy of the tree, data file moved aside): t10 gives a `StopIteration` traceback at `:3174`. t9's
  script in the same tree gives `301/304 passed`.
- **Why it matters now:** Task 13 has to make the suite answer "rc 4, exactly the real-content cases named NOT RUN"
  in a world with no data file (the spec ships none). Its interface counts "the 11 real-content cases". Task 10
  threaded `_real` through about 40 cases and several body-level derivations, so the 11 is stale. Task 13 now also has
  to move body-level derivations into guarded cases. This does not block Task 11.
- **Fix, either way works:** compute the `_real`-derived values lazily inside the cases that use them, so a missing
  file fails or is NOT RUN per case. Or name the larger real-content set in the plan's Task 13 interface now.

### MEDIUM M2: B3 matches the spec and plan, but a missing data file leaves no trace anywhere

What is decided: spec §8 Q2-A, "a data file in the project (for example `docs/backlog-page.json`), read by the
generator; **absent means empty**", and plan Task 10 behaviour 3, "no data file | a staged world with a backlog
only | **rc 0**, a page with rows, no group or dependency section invented". So rc 0 is right, not a refusal.

The issue is the silence, which neither line requires. Measured: with the file absent, `main` gives rc 0, empty
stderr, and a page with the rows but no groups and no order section. Nothing on stdout or on the page says the data
file was missing. For a project that never had one this is fine. For this repository, a renamed or deleted file looks
the same as a full run to the hook and to a page reader. CI's `check-anchors` G3 refusal (Task 9 behaviour 3) catches
it here, but only in CI. The same holds for a **dangling symlink** at `docs/backlog-page.json`, which is also rc 0 and
silent (measured). Plan Task 8 behaviour 10 made a directory "not absent", and a broken link arguably belongs on the
same side.

- **Suggested:** one stdout line, `no docs/backlog-page.json — groups and dependencies empty`, at rc 0 (the spec
  allows that), and treat `is_symlink() and not exists()` as a `PageDataError`. This is a judgement call, not a spec
  violation, so it is MEDIUM rather than HIGH.

### No finding: the 8 new gen-backlog-page mutations

Measured in a copy of the tree, with the manifest cut to the 8 Task 10 entries and the pin set to 8:
`OK — 8 mutation(s), 8 killed, 8 attributed to the case each names, 0 survivor(s)`. These are the spec's four
(ship this repository's data, render no rows, point the loader at an empty file, drop one group), plus the read at
import and the three "handed" entries. I did not run the other 122 entries of that manifest.

### LOW L1: the module docstring still describes the `GROUPS` literal

`scripts/gen-backlog-page.py:29-38` ("Everything except `GROUPS` is parsed...", "`GROUPS` is the exception...") and
`:1491` ("the mistake `GROUPS` makes"). The literal is gone; these should say `docs/backlog-page.json`'s groups.

### LOW L2: the re-pointed reader mutations still name cases that speak of "the generator's literal"

The three re-pointed entries (`check-anchors.json`, `gen-goals-page.json`, `check-group-claims.json`) still mean
something. Each mutant reads this repository's real file while ignoring the path it was handed, and each named case
plants a data file whose content the real file lacks. So a reader that ignores its injected path is still caught, and
no other entry in those manifests duplicates it (checked by name and anchor). Their `expect` case names still end
"which the generator's literal lacks", which is now wrong in substance. Renaming the cases is a 6-place edit (3 cases
and 3 expects). The kill itself is UNVERIFIED: I did not run those three slices.

## Hunt items with no finding

- **(1) Does any helper read module state?** Grep finds no `load_page_data(`/`DATA` read outside `main` and the
  self-test. `build`, `drift_notes_for` and `card` take `data` with no default, and there is no `global`, closure or
  `data=None` fallback. The "HANDED" case drives dep_rank, the svg, the mermaid, the card's dependency box, the drift
  notes and `report_run` with both an empty `PageData` and the real one. The group-dropping test hands `build` a
  modified copy. `INDEX_TITLE` and `RELATIONS` stay in the script as vocabulary, which the plan allows.
- **(3) PageDataError paths, through `main`:** not JSON, groups of the wrong type, a bad relation, a non-decimal row
  key, version 2, a repeated key, a directory at the path, non-UTF-8 bytes, an unreadable file (mode 000) and 100k
  nested arrays. Each gives exactly 1 stderr line naming the file, rc 2, and an `--out` file left byte-identical
  (pre-seeded "OLD"). No traceback. The only rc-0 paths are absent, a dangling symlink (M2) and a depends root not in
  roots (a drift note, existing behaviour).
- **(4) Import with no data file:** fine. Nothing at import touches `DATA`'s content, and the behaviour 5 case and
  its mutation cover it.
- **(6) Loosening:** `W2_CUT_F` adds to W-5 and loosens nothing. The ratchet logic is untouched. The
  check-fixture-variation edit removes two names from `KNOWN_UNVARIED`, which tightens it.
- **(7) Counts:** 304 to 312 matches the docstring. The gen-backlog-page pin of 130 equals the manifest's 130. The
  check-explain-waves pin of 167 equals the manifest's 167 (the count is right, the content is not: see B1).
  Sweep-growth: 8 × 22.202 = 177.6 s, recorded as 178, and 1 × 30.0, both at the `sweep-costs.json` prices.
- **Task 11:** nothing here blocks it. `DEFAULT_OUT` is untouched, and the new behaviour 3/4 cases pass `--out`.

VERDICT: NOT CONVERGED
