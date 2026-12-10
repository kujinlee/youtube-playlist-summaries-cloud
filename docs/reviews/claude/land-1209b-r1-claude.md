Reviewed head: ee110f85a9952609adeb5aa05db7af10164a2822

# land-1209b — review round 1, Claude half

Base: origin/master `9112631b`. Scope, in order: the new code (`41a2fd08..ee110f85`), the two merges (`cd43fc82`, `26945868`), then
explain wave 2 Task 3 (`1eeaffe5^..9f4d7278`). Inputs were run on exports and clones in a scratch directory; no tracked file was
changed. The Codex half of this round was not read.

Result: no HIGH, no MEDIUM, two LOW. Claims (a), (b), (d) and (e) held. Claim (c) held except for CL1-L1: one protection was lost.

## Findings

### CL1-L1 (LOW) — the moved Status cases left the suite whose case count is checked

- Where: `scripts/page_markup.py:4` (its `--self-test` line declares no count), `scripts/check-selftest-counts.py:131` (`POPULATION`).
- Origin: new code (`ee110f85`). Component: page-markup. BLOCKER: no.
- `check-goal-status.py` declares `# 73 cases` at `41a2fd08` and is in `POPULATION`, so a case deleted from it turns CI red. The
  grammar's cases are now in `page_markup.py`, which declares no count and is not in `POPULATION`.
- Input run: delete the one case `a shipped declaration parses` from each tree.

| Tree | Suite | `check-selftest-counts.py --only check-goal-status.py` |
|---|---|---|
| `41a2fd08` | 72/72, rc 0 | rc 1: `[DRIFT] the docstring declares 73 cases; the suite ran 72` |
| `ee110f85` | page_markup 271/271, rc 0 | rc 0 |

  On `ee110f85` the check-goal-status self-test, `check-fixture-variation.py` and `check-ratchet-contract.py` also stay rc 0. On that
  head, `check-selftest-counts.py --only page_markup.py` answers rc 2, "not in POPULATION".
- Extent: 20 of the 40 `case` calls in `_status_grammar_cases` are named by no mutation's `expect` (matched by case name). Deleting one
  of the others should turn the mutation sweep red instead; that half is reasoned, not run.
- Why LOW: nothing is wrong at this head, every case is present and passes, and it takes a later edit that deletes a test to matter.
  It is not a BLOCKER for the same reason: the green over this tree is true. page_markup's earlier cases were never counted.
- Fix (local): declare `python3 scripts/page_markup.py --self-test  # 272 cases` and add `page_markup.py` to `POPULATION`, with
  whatever pins that guard's own suite and manifest need.

### CL1-L2 (LOW) — the approval instructions name the old reader

- Where: `docs/process-checklists.md:330`. Origin: new code (`ee110f85` edited this paragraph). Component: page-markup (documentation).
  BLOCKER: no.
- The paragraph now says the grammar is stated in `scripts/page_markup.py`, but still says the walkthrough banner and its send gate
  "read it with `check-goal-status.approval`". `explainer-serve.py` calls `page_markup.approval` and no longer loads check-goal-status.
- Input run: `grep -n "check-goal-status" scripts/explainer-serve.py` finds nothing; the same search finds the sentence at line 330.
- Fix: change the name to `page_markup.approval`.

## Claims

**(a) The move changed no behaviour — held.** All 13 names read through check-goal-status are page_markup's own objects. Patterns,
flags, constants and the bytecode of the four functions equal `41a2fd08`'s. Old against new: 0 differences over 4,548 files under
`docs/`, and 0 over 100,000 generated hostile Status lines (15,575 of them approved, so both answers were exercised). A pattern search
of `scripts/` and `.claude/` found no outside reader of the private names that left check-goal-status.

**(b) No `approved` or `open` for an unreadable Status — held.** `approval_verdict` was driven old against new:
- 130 pages in `docs/explainers`: identical, 14 approved and 116 `none`.
- 21 hostile documents: identical. Empty, no Status, BOM, invalid UTF-8, UTF-16, NUL, bare Status, unknown marker, 🟠 with no word, line
  19, U+2028 and a lone surrogate all answer `unread`. A missing document and a directory, run on the new tree only, also do.
- 40,000 generated documents: 0 differences, and `unread` was answered exactly when `parse_status` gave no state.
- The removed "did not load" branch is unreachable: page_markup is a top-level import, so a failed load stops the server (by reading).

**(c) The subset is complete and nothing was loosened — held except CL1-L1.**
- The map lists the eight components. A directory holding only their files loads `explainer-serve.py` and answers `approved`, `open`
  and `unread` correctly.
- `check-explain-wave1.py --run` on ten targets: 10 met, 0 not met. They include closure-server, closure-skill, subset-gate-closed
  (0 gaps), subset-gate-fires (it does fire) and server-suite-wave1-only (525/525). The command exits 1 only because I passed no
  `--require` list.
- `check-shipping-sets.py --self-test`, which holds the edge pin: 241/241. `check-fixture-variation.py` and `check-sweep-growth.py`: OK.

**(d) The merges dropped or duplicated nothing — held.** A three-way comparison by key (mutation names, JSONL rows, case and function
names, backlog ids) found no loss or duplicate in either merge. `--remerge-diff` shows unions, updated counts and pins, and the fourth
argument on the `composer_calls` stub. All 8,371 mutation entries resolve to exactly one anchor. The combined suites pass (below).

**(e) The moved cases and mutations still test their names — held.** 30 entries moved, 1 is new, none was lost; no case name
disappeared. All 30 moved entries, the new second-`HEAD_LINES` entry and two others in check-goal-status were applied on scratch
clones: 33 of 33 went red through the case each names, with no traceback.

**Task 3 (the Codex span).** No defect found. Its 8 mutations (`started_at` / `ended_at`) were applied: 8 of 8 went red through the
case each names. X-L1 is already backlog #908 and is not repeated.

## Suites run, all rc 0

page_markup 272/272, check-goal-status 35/35, explainer-serve 525/525, ask_answerer 136/136, codex-review 247/247, brief-compose
304/304, goal-tree 765/765, gen-features-page 79/79, gen-backlog-page 254/254, gen-goals-page 95/95, regen-pages 133/133,
check-anchors 27/27, record-review-verdict 101/101, check-spend-log 40/40, check-explain-wave1 134/134, check-fixture-variation 67/67,
check-shipping-sets 241/241. Also OK: check-goal-status, check-docs, check-ratchet-contract, check-vocabulary-collisions, and
check-selftest-counts `--only` for check-goal-status, check-spend-log, ask_answerer, brief-compose and codex-review.

Two earlier check-shipping-sets runs do not count: one hit my own 250 s cap, and one ran in a clone without `node_modules`.

## Not checked

- The full `check-selftest-counts.py` (it hit my 250 s cap) and the full mutation sweep; both are CI's.
- explainer-serve's own mutations: their anchors resolve, but none was applied.
- The banner and the send gate in a browser.
- A live Codex run writing the new span fields.
- The other eight `check-explain-wave1` targets that CI requires.

VERDICT: CONVERGED
