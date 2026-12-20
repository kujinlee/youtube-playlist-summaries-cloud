Reviewed head: 87eec9232352835e670b340c60c39908820faf42

# explain wave 2 Task 8, round 3, Claude half (adversarial code review; Codex sits out by alternation)

Focus: the round-1 fold (16ab16147) as a whole tree at HEAD, hunting what rounds 1 and 2 did not look at.

## Checked

| Command / probe | What it showed |
|---|---|
| `python3 scripts/gen-backlog-page.py --self-test` | 300/300, rc 0 (35 s wall, run beside two other suites) |
| `python3 scripts/check-explain-waves.py --self-test` | 244/244, rc 0 |
| `python3 scripts/check-explain-waves.py --wave 2 --run` | 7 MET, 6 NOT MET, 0 NOT RUN (rc 1, as expected). The four data/reader guards (g3, goals, group-claims, home-page-unchanged) MET |
| `python3 scripts/check-plan-code.py --anchors .` | every anchor resolves exactly once, 121 manifests; `gen-backlog-page.json` holds 116 entries = `expected_mutations.py` |
| `python3 scripts/check-sweep-growth.py --base explain-w2-t7` | growth 177.6 s, allowance 178 s (2 rows), OK |
| `python3 scripts/check-sweep-growth.py --base origin/master` | growth 220.7 s, allowance 232 s (3 rows), OK (Task 7 not yet on master) |
| Sweep-growth arithmetic by hand | `sweep-costs.json` prices gen-backlog-page at 22.202 s a mutation; 8 x 22.202 = 177.6; 5 x 22.202 = 111.0; 3 x 22.202 = 66.6, 66.6 - 56 = 10.6, rounded up to 11; 56 + 122 = 178. The r1 row's reason text matches the numbers. The first row's now-false clause ("the rest of the 56 s is the stacked Task 7 row") is left as written because the ledger is append-only; the second row states the correction. No finding |
| Self-test cost of the new cases | the R4 case (200,000 nested arrays) loads in 0.018 s; loading the real file takes 0.0004 s. The fold does not measurably raise the suite's price, which matters because `check-sweep-growth.py` says a slowdown that is not re-priced is invisible to it. No finding |
| The committed file's shape | 7 keys in `DATA_KEYS` order; summaries 70 keys, answers 1 key (row 1, 3 pairs), depends 6 keys, 6 groups (members 7/3/6/10/11/3, each sorted ascending), 1 root. No key has surrounding whitespace; summaries and depends keys are NOT in ascending order (so order really is carried by the file) |
| Is the 6-digit bound stated or invented? | `grep 999999|six digits|leading zero` over the plan and spec: no hit. It is invented by coordinator ruling R2 and stated in the `ROW_KEY` comment. The backlog's highest row is 1012 (`docs/backlog.md`), three orders of magnitude below 999999. No valid file is rejected by it. No finding |
| A VALID file the new refusals reject | none found: the committed file loads; a repeated VALUE is untouched (only repeated keys are refused); `" 3"` is refused as a row key, but the committed file has no such key |
| `RecursionError` from a programming bug (monkey-patched `_page_data_of` with unbounded recursion) | becomes `PageDataError: … nested too deeply to read: maximum recursion depth exceeded` (finding L1) |
| Error-text truncation, 5,000-character keys | `rows()` truncates (message 207 chars); a repeated key, an unknown top-level key and a `notes` name do not (messages 5,158 / 5,162 / 5,160 chars) (finding L2) |
| Behaviour 1's reversed copy | reverses summaries and depends keys (both multi-key, really permuted), the groups list (6 groups), answers keys (ONE key: a no-op) and answers row 1's pairs (3 pairs: really permuted). Group members are NOT reversed (finding L3) |
| Inner values the loader accepts | members `0`, `-5`, `10**7`, a repeated member `[3, 3]`; an empty `answers` row; an empty root slug and empty strings; a lone surrogate `"\ud800"` in a summary (findings L4, L5) |

## Findings

### LOW L1 — the RecursionError catch relabels any RecursionError as "nested too deeply", including a programming bug (CAUSED by the fold, R4)

`scripts/gen-backlog-page.py` `load_page_data`: `except RecursionError as exc: raise PageDataError(f"{path}: nested too
deeply to read: {exc}")` wraps the WHOLE of `_page_data_of`, parse and shape walk. Measured: replacing `_page_data_of`
with a function that recurses forever yields `PageDataError: …/b.json: nested too deeply to read: maximum recursion
depth exceeded`. Failure scenario: a later edit to the shape walk (Task 9/10 add fields) introduces accidental recursion;
Task 10's `main` turns a `PageDataError` into one refusal line and rc 2, so the author sees "your data file is nested too
deeply" about a valid file, and the traceback that names the bug is only in `__cause__`, which a one-line refusal does not
print. Today the shape walk has no recursion, so nothing fires at this head. Narrower: catch around `json.loads` only (the
R4 doc says the walk "has no recursion of its own"), or keep the walk catch but word it "the data file could not be
checked" and keep the exception class in the text.

### LOW L2 — the 24-character truncation covers row keys only; three other key-naming refusals print the key whole (partly CAUSED by the fold: R1's `unique` is new)

`rows()` shows `repr(k[:24]) + "… (N characters)"`, but `unique()` (R1, new in the fold), the unknown top-level key and the
`notes` name each use `repr(k)` / `{name!r}` whole. Measured: a repeated 5,000-character key gives a 5,158-character
message; an unknown 5,000-character top-level key 5,162; a 5,000-character `notes` name 5,160. The R3 ruling says "a key
over 24 characters is shown as its first 24 plus its length", which is true of only one of the four paths. Also the
members refusal prints `{members!r}` whole (a 50,000-deep members list parses and is refused with its full repr).
Cosmetic: the refusal is still a `PageDataError` naming the file; only its length is unbounded.

### LOW L3 — behaviour 1's case name says "every movable order reversed", but group members are not reversed, and the answers-key reversal is a no-op (CAUSED by the fold, R5)

`_permuted` reverses summaries/depends keys, the groups list, answers keys and each answers row's pairs. The committed
file has ONE answers key, so reversing answers keys changes nothing; the answers `False` is earned by the pair reversal
alone (row 1 has 3 pairs), which is fine but not what the name implies. Group members (every list of 3-11) are not
reversed at all. Not a hole in the instrument: the real-file comparison `d.groups == GROUPS` compares member lists in
order, so a loader that reverses members is caught there; and because every member list is ascending in both the file
and the literal, a loader that SORTS members would pass both halves, but that loader is behaviourally identical on this
data. The defect is the claim: the case name and the R5 ruling overstate what the control permutes. Fix the wording
("summaries and depends keys, the groups list, answers pairs"), or reverse members too.

### LOW L4 — members are not bounded like row keys: 0, negatives, 10**7 and repeats load (NOT caused by the fold; the fold's R2 rationale exposes it)

`_page_data_of` checks members only for `type(m) is int`. Measured: `members: [0, -5]`, `[10000000]` and `[3, 3]` all
load. R2 refuses row 0 and rows above 999999 as row KEYS on the ground that "the backlog's rows start at 1", yet a group
member is the same kind of value and is not held to it. Failure scenario: a hand edit types `[0]` or duplicates a member;
the loader passes it, and what happens next is left to `sanitise_groups` (UNVERIFIED end to end: Task 9/10 do not read the
loader yet). Same posture as before the fold, so not a regression; the inconsistency is new.

### LOW L5 — a lone surrogate in any string loads, and a later UTF-8 write raises UnicodeEncodeError (NOT caused by the fold)

Measured: `{"summaries": {"3": "\ud800"}, …}` loads as `{3: '\ud800'}`; writing that string with `encoding="utf-8"` raises
`UnicodeEncodeError: … surrogates not allowed`. The generator writes its fragment with `args.out.write_text(fragment)`
(`scripts/gen-backlog-page.py:5381`). Failure scenario from Task 10, when the file is the page's only source: a summary
holding `\ud800` passes the loader and the generator dies with a traceback at the write, not with the loader's
`PageDataError` naming the file and key. End-to-end UNVERIFIED (Task 10 is not built); the loader half and the encode half
are each measured. Adversarial-only input; a `s.encode("utf-8")` probe inside `text_of` would close it.

## Areas examined with no finding

- The 6-digit bound (invented, stated, 1012 vs 999999), whitespace keys (none in the committed file), repeated values
  (untouched), sweep-growth arithmetic and reason text, self-test cost of the new cases, anchors and counts (300 cases,
  116 mutations), the wave-2 run (7 / 6 / 0). Mutation kills were not re-run: Codex round 2 applied all eight in memory
  and each failed only its named case, and the brief asks not to repeat that.

VERDICT: CONVERGED
