Reviewed head: f5105d51cd29c600335286e08384b8638219c19c

# status-s1-classify — round 1 — Claude half

Reviewed range: `332fe3370..f5105d51c` (backlog #471, plan `docs/superpowers/plans/2026-12-13-backlog-status-facet.md`,
slice S1 = Tasks 1 and 2). Every command that edits files ran in a scratch copy
(`.../scratchpad/review-s1-claude/tree`, a `git archive` of the head with `node_modules` linked), never in the worktree.

## What I ran, and what it said

| Check | Result |
|---|---|
| `backlog_status.py --self-test` | 27/27, rc 0 |
| `backlog_status.py --owner-list` | `920 rows read. Settled: open 521, parked 3, needs-you 0, done 304. Left to you: unmapped 56, contradicted-by-tick 25, done-word-reads-open 2, needs-you-candidate 0, item-tick-without-severity 9` — matches the builder's figures; 828 + 92 = 920 |
| `check-plan-code.py --mutate . --only scripts/backlog_status.py` (scratch copy) | 15 mutations, 15 killed, 15 attributed to the named case, 0 survivors |
| `check-plan-code.py --anchors` (scratch copy) | every anchor resolves exactly once, 118 manifests |
| `check-fixture-variation.py` | OK, 124 files, rc 0 |
| `check-ratchet-contract.py`, `check-shipping-sets.py --map` and `--closure` | rc 0, 0, 0 (closure: 0 gaps) |
| `check-selftest-counts.py` | ran for 11 min, exit 0 for the pipeline, but its result line went into a `tail` I wrote and was lost. **Treat as NOT RUN** by me |
| `git diff 332fe3370..HEAD -- docs/backlog.md docs/asks` | empty. No reader imports `backlog_status` (grep over `scripts/*.py` and `.github`: only the three pin/registry scripts and `ci.yml`) |

## What I tried to break and could not

- **Every row counted exactly once.** `counts` puts a row in `clean` iff `reasons` is empty, else in `owner[rs[0]]`;
  `classify` returning `None` always yields `unmapped`, so `clean[None]` cannot happen. Over the real file the
  buckets sum to 920 and `parse` returns 920 rows for 920 numbered table lines, 920 distinct numbers.
- **Settled rows vs the backlog text.** Two random samples of 25 settled `open` rows, 25 settled `done` rows and all
  3 `parked` rows read against the cells: none wrong. A full scan found **no** settled `open`/`parked` row that
  today's `status_closed` reads closed and **no** settled `done` row it reads open, so Decision 8 (iii) holds over
  every settled row. A regex scan of settled-open rows for closing words near the front (`CLOSED|DONE|FIXED|…`) and
  of settled-done rows for `OPEN|PARTLY|pending` turned up 16 rows (46, 293, 406, 677, 807; 55, 106, 698, 740, 755,
  652, 851, 886 …); each reads as the rule says on inspection (prose after the word, or a `✅ fixed on branch
  (PR pending)` whose closure today's rule already reads). Rows 2, 66 and 384 say "needs decision" / "waits on the
  owner" yet settle `open`: each carries `NEEDS-OWNER answered — …` after its last marker, so `needs_owner` is
  correctly false.
- **The real ask is accepted.** `ask_text(owner_list(real rows), counts, …)` is 13,535 bytes, `write_ask` into a temp
  store, `check-ask-store.read_asks` → 1 ask, 0 problems, `decision_errors` empty; every table line has 6 pipes,
  although real Status heads carry `PR #439`-style numbers and backticks.
- **My own mutations (23, on a scratch copy).** Killed: the Status-cell tick not read; `done-word-reads-open`
  removed; a multi-glyph `was` accepted; the exact-token branch removed; case-sensitive map; `filed` not skipped;
  backtick kept; `proposed` always `open`; pin without `rstrip`; `item required` dropped; dict / constants / string
  forms of the walker each disabled; digits skipped by `first_word`; docstrings not exempt (reddens on
  `check-goal-status.py`, `goal-tree.py`); the candidate gated off; `proposed_item` taken from the last glyph.
  Survivors are the LOWs below.
- **A fifth value.** Case 1.1 compares `STATUSES` with an independent literal; the manifest's fifth-value mutation
  is killed. The four are stated once in non-test code; `_counts_line`, the grammar line and `counts` iterate
  `STATUSES`.

## The builder's deviations

1. Local `SUITE_NAMES` copy — acceptable for the packaging reason given, and a copy that falls behind does fail red.
   But the copy inherits a gap that makes the skip miss where suites live (M1).
2. Ticked Status in 1.13/1.15 — correct: without the tick `status_closed` reads the row open and 1.15's rows would
   also carry `done-word-reads-open`.
3. Second inputs for fixture variation — fine; each is a genuine second value.
4. `--root` and rc 2 on unreadable file / git failure / unread lines — right shape, but two of the three refusals
   have no case (L2).
5. `open(path, "xb")` — better than an exists-then-write check (no race). Killed by its mutation.
6. `¦` and `'` substitution in `status_head` — fine; it is display only and the ask says the head is "Status now".
7. Pins: `check-shipping-sets` 429 → 434 with the five edges named; `EXAMINED_KEYS` 19 keys — `check-fixture-variation`
   passes on both.

## Findings

### M1 — MEDIUM — `value_statements` / `SUITE_NAMES`: case 1.2's skip misses `_self_test_body`, where this repository's suites live

`value_statements` skips only functions named exactly `_self_test` or `self_test` (and defs nested in them). Since
backlog #382 the suite body is a separate top-level `_self_test_body` (123 files under `scripts/` define one,
including `gen-backlog-page.py:2974` and `goal-tree.py:7876`, the S2 readers), and `goal-tree` also splits cases
into `_self_test_cases`, `_self_test_cases_768`. This file's own suite shows it: run the walker over
`scripts/backlog_status.py` as if it were any other file,

```
value_statements(Path("scripts/backlog_status.py").read_text(), SUITE_NAMES)
→ 11 hits: line 391 (the independent `four` tuple), lines 417–426 (the walker fixtures), line 517 (the counts dict)
```

It passes today only because the walker skips this file by name. **Failure scenario:** S2 Task 5 gives every fixture
a word; a `gen-backlog-page` or `goal-tree` case that asserts per-value counts (`{"open": 2, "parked": 1,
"needs-you": 0, "done": 1}`, as case 2.1 here does) or a fixture backlog string holding all four words lands in
`_self_test_body`, and case 1.2 goes red on exactly what Decision 1 says is expected ("Test fixtures are expected to
hold an independent literal of the four words … so 1.2 skips self-test functions"). The builder then has to rename,
split or contort the fixture — or widen the walker under pressure. It fails red, not open, hence MEDIUM, not HIGH.
**Fix:** skip every function whose name starts with `_self_test` or `self_test` (or: every function reachable by
name from the suite entry point); add a temp-tree form with the four only inside `_self_test_body` and one inside a
top-level `_self_test_cases`, each expected not named; and a mutation reverting to exact-name matching.

### L1 — LOW — `counts`: the per-first-reason split has no case

Mutation `owner[rs[0]]` → `owner[rs[-1]]` survives (2.4 checks only the sum; 2.6 checks the text echoes whatever
counts it is given). These numbers go into the ask and the commit message. **Fix:** in 2.4 also assert the `owner`
dict for a row with stacked reasons (1.14's row: `unmapped` 1, nothing under `item-tick-without-severity`).

### L2 — LOW — `owner_list_main`: two of the three CANNOT RUN exits are untested

Removing the `if unread:` refusal, or the `r.returncode != 0` refusal, both survive (2.10 exercises only the missing
file). Removing the first turns a parser that skips lines into a clean, smaller count printed with rc 0 — the
repository's own "cannot run is a failure" rule, unguarded. **Fix:** in 2.10 add a temp repo whose backlog has a
malformed table line (rc 2, `NOT CHECKED`) and a root that is a directory with `docs/backlog.md` but no `.git`
(rc 2).

### L3 — LOW — `write_ask` cap, `status_head` truncation and the multi-reason sort have no case

Each survives a mutation: the cap check removed (the plan's Task 2 interface requires the refusal); `[:80]` removed;
the sort keyed on the LAST reason (2.3's rows each have one reason). **Fix:** one oversize text refused with the size
named and nothing written; one 200-character status whose table cell is ≤ 80 characters; add a stacked-reason row to
2.3.

### L4 — LOW — `reasons`: a settled value's closedness is checked for `open`/`parked`/`done` but not `needs-you`

A Status beginning with the exact token `needs-you` on a row that today reads closed (`needs-you ✅ …`) gets no reason,
so it is settled clean as `needs-you`, which Decision 8 (iii) (`done` exactly when closed) would later reject. 0 such
rows today (needs-you 0). **Fix:** make the contradiction test `value != "done" and closed-evidence` rather than
`value in ("open", "parked")`.

### L5 — LOW — `owner_list_main` labels a working-tree count with HEAD

It reads `docs/backlog.md` from the working tree and prints `Measured at <HEAD>`; with an edited, uncommitted backlog
the line names a commit whose file it did not count. The plan's Step 3 copies that line into the commit message.
**Fix:** refuse (or say `+dirty`) when `git status --porcelain -- docs/backlog.md` is non-empty, or read the file
with `git show HEAD:docs/backlog.md`.

## Counts

BLOCKER 0, HIGH 0, MEDIUM 1, LOW 5.

## NOT RUN by me

- `check-selftest-counts.py`: it ran (11 min) but I lost its result line; NOT RUN.
- The full mutation sweep (by the brief), `test:integration` / `test:e2e` (nothing in this slice reaches them).

NOT CONVERGED

VERDICT: NOT CONVERGED
