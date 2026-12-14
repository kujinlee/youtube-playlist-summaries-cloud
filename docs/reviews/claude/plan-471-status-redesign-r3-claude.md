Reviewed head: e4cae699b3fada29167a98df8707d16f333d9672

# Redesign round 3, Claude half: `plan-471-status-redesign` (backlog #471 plan)

Subject: `docs/superpowers/plans/2026-12-13-backlog-status-facet.md` at `1f19c01b3`. The round-2 fold is
`33170b7b9`; I read `git diff 695d03256 33170b7b9 -- docs/superpowers/plans/` and its commit body.

## Summary

The fold closes five of Codex's seven round-2 findings fully: R2-CX-2, -5, -6 and -7, and R2-CX-3 apart from a
Low on its git adapter. **R2-CX-1 is not closed.** Under the round-2 rule, Group A ("parses only text the case
builds") has to be green under the strict probe at the end of Step 2. Two things make that impossible, and both
predate this fold:

- `gen-backlog-page` and `gen-features-page` read the real file in the suite body itself, not inside a case. The
  probe raises there, so no Group A case in those suites ever runs.
- The probe empties the pending set even for cases that bind their own set.

The new collision check (R2-CX-4) works for verbatim copies. Its JSON-escaped form can never match real data:
I measured that all 910 rows contain non-ASCII characters, and `json.dumps` with its default settings escapes them.

Counts: 1 High, 2 Medium, 4 Low. Four findings are fix-induced: F3 and F4 (`status-redesign-binding`), F5
(`status-redesign-gate`) and F6 (`status-redesign-tests`). None of the fix-induced findings is High.

**What I ran** (in the scratchpad, never against the real `docs/backlog.md`):
- **Case 5.2's fenced harness, verbatim.** The model page gives `[]`. The `parked`-closed mutant is red. The
  swapped-argument call is red. (I checked that the harness is unchanged in the fold diff.)
- **A model of `fixture_collisions` with `J = json.dumps(L)[1:-1]`, over a line holding 🟡, `—` and `"`.** It
  names a source built with `json.dumps(L)`, but **misses a hand-written double-quoted literal**. With
  `ensure_ascii=False` it names the hand-written one instead. Dropping J entirely changes only the
  `json.dumps`-built input.
- **A model of clause 6's sequence prefix.** The four 3.26 heads give `[]` for A,B,C and the sentence for each of
  the other three. The dict-equality mutation passes B,A, so 3.26 kills it.
- **A scan of all 910 real row lines (three forms each) against the 127 `scripts/*.py` files (13.2 MB).** No hit,
  so there is no false positive today. It took 7.7 s, so the roughly 90 pending rows will take about 0.8 s per
  `--check`.

**Totals checked against the listed entries:**

| Total | Sum checked | Result |
|---|---|---|
| New cases (from the table rows) | 15 + 12 + 30 + 4 + 17 + 11 + 4 | 93 ✓ |
| New mutations | 8 + 7 + 29 + 2 + 17 + 9 + 5 | 77 ✓ |
| Task 3's 29 | 12 + 11 + 5, then + 1 in `gen-backlog-page` | 28 + 1 = 29 ✓ |
| Task 5's 17 | 6 + 2 + 2 + 7 | 17 ✓ (each name counted) |
| Task 1's 8 | 2 kept (1.1, 1.2) + 6 deleted (1.3–1.15) | 8 ✓ |
| `backlog_status` pin chain | 8; 8 + 7 = 15; 15 + 28 = 43; 43 − (6 + 7 + 28) + 5 | 8 → 15 → 43 → 7 ✓ |
| Cases deleted in Task 7 | 13 + 12 + 29 + 1 + 4 + 2 | 61 ✓ |

## Findings

### F1 — High — Group A cannot be green under the probe at Step 2: real-file reads in the suite body abort the suite

- `fix_induced: false`. The cause is the probe (round-1 fold `48c1a3e87`) meeting real-file reads in the suite
  body. Before this fold, Step 2's "whole list green" was unsatisfiable for the same reason. The round-2 fold
  narrowed the obligation to Group A but left it unsatisfiable, so this is R2-CX-1 not closed, not a new defect
  from the fold.
- Component: `status-redesign-task-order`.
- Plan: Task 5, the group table (line 974) and Step 2 (lines 991–996).
- **Failing scenario.** Several of the "Group B" reads run in `_self_test_body` itself, not inside a case lambda:
  - `scripts/gen-backlog-page.py:3545`: `_REAL_ROWS: list[dict] = [... parse(BACKLOG.read_text().splitlines())]`
  - `scripts/gen-backlog-page.py:3902, 3922, 3940, 4026, 4070`
  - `scripts/gen-features-page.py:1494`: `_real_rows = backlog_rows()`

  With `BACKLOG_STATUS_PROBE=strict`, `parse` raises `ShapeError` on the first legacy row at line 3545, while the
  cases are still being registered. `_self_test_body` dies before ANY case runs, Group A's included. Every Group A
  case of `gen-backlog-page` and `gen-features-page` is then unobservable under the probe at the end of Step 2. The
  FAILS IF clause ("a group-A case is red under `BACKLOG_STATUS_PROBE=strict` at the end of Step 2") cannot be
  passed. The implementer either stops or edits Group B reads, and line 978 forbids the edit.
- **Fix.** Step 1 makes each real-file read lazy: move it inside its case's lambda, or behind a memoised helper
  called from inside the lambdas. A Group B red is then a per-case red and the rest of the suite still runs.
  Alternatively, take Codex's other option: run the probe over a migrated scratch copy of the backlog. Either way,
  list the body-level read sites by line, the way the plan already counts "fourteen sites".

### F2 — Medium — the probe empties a set the case bound itself, so pin-binding cases and every `classify_rows` caller are red under the probe

- `fix_induced: false`. The probe's "treats the pending set as empty" comes from the round-1 fold (it appears in
  `48c1a3e87`). The round-2 Group A definition takes it in unchanged. This is another strand of R2-CX-1 / R1-CL-H3
  that is not closed.
- Component: `status-redesign-task-order` (it is also a binding question).
- Plan: Task 5 Interfaces, lines 854–858; group table line 973.
- **Failing scenario.** These cases build their own text, so they are Group A by definition, yet each needs a set
  it binds itself:
  - 3.25 binds `EVERY_ROW` and expects today's rule.
  - 5.3 and 5.6 (second inputs) and 5.14–5.17 bind fixture pins.
  - `classify_rows` is `parse` under `bound_pending(EVERY_ROW)`, so the Task 1–3 cases that classify legacy rows
    (3.3, 3.6, 3.8, 3.10, 3.16, 3.21 and the owner-list cases) need it too.

  With the probe "treating the pending set as empty", each of these refuses its own deliberately legacy rows, so
  it is red under the probe at Step 2. That contradicts the same sentence's "exactly as Task 6 will": Task 6
  honours a bound set.
- **Fix.** The probe replaces only the no-record default: the `EVERY_ROW` that `PENDING` takes at import when no
  record exists. Any explicit `bound_pending(...)`, `EVERY_ROW` included, wins. Say so in the Interfaces line, and
  add one case: under the probe, `bound_pending({7: pin})` still reads row 7 as pending.

### F3 — Medium — the escaped collision form `json.dumps(L)[1:-1]` can never match a real fixture, and case 3.30 is built so that it hides this

- `fix_induced: true`. The round-2 fold's R2-CX-4 change introduced `J = json.dumps(L)[1:-1]`, in Decision 11 and
  in the `fixture_collisions` interface.
- Component: `status-redesign-binding`.
- Plan: Decision 11, lines 333–337; Task 3 Interfaces, lines 699–703; case 3.30, line 753.
- **Failing scenario.** `json.dumps` defaults to `ensure_ascii=True`, so 🟡 becomes `🟡` and `—` becomes
  `—`. A Python source file holds those characters literally. I measured all 910 numbered row lines at
  `1f19c01b3`: 910 contain a non-ASCII character, 545 contain `"`, and 0 are pure ASCII with a quote or backslash.
  So J matches no real fixture. A suite that writes a pending line inside a double-quoted literal (`"… \"x\" …"`)
  holds neither L nor J and is not named. That is exactly the case the decision says J exists for. Case 3.30's
  second input ("one holding `json.dumps(L)` inside a string literal"), if built with `json.dumps`, is green for
  the dead form, so the case proves nothing about real sources. Model run: a hand-written literal is missed; a
  `json.dumps`-built one is named.
- **Answering hunt item 5 (the fold's self-reported gap).** The J branch has no mutation, and the gap is real. On
  its own it would be Low: case 3.30's second input does kill a J-drop mutant. It is folded in here because the
  branch it would guard is dead anyway.
- **Fix.**
  - Use `J = json.dumps(L, ensure_ascii=False)[1:-1]`.
  - Build 3.30's second source by hand as `'X = "' + L.replace('\\', '\\\\').replace('"', '\\"') + '"'`, never with
    `json.dumps`.
  - Add a mutation that drops J (or reverts to `ensure_ascii=True`), expecting 3.30.
  - Extend the BOUND: a single-quoted literal escaping `'`, a raw string, and a triple-quoted string with `\\|`
    are not seen.

### F4 — Low — the collision scan's scope is stated two ways

- `fix_induced: true`. Both sentences were written by the round-2 fold.
- Component: `status-redesign-binding`.
- Plan: Decision 11, line 334 ("every file under `scripts/` (the record excepted)") against Task 3, line 703
  ("every `scripts/*.py`").
- **Failing scenario.** `scripts/fixtures/` exists (`check-publishability`, `sweep-costs`, `strace-lines`) and
  holds non-`.py` fixture data. A future fixture file there that copies a pending line is in scope by Decision 11
  and out of scope by the interface. An implementer following the interface ships the narrower scan, and the plan
  says nothing of the gap.
- **Fix.** Pick one. I recommend every text file under `scripts/` except the record, `__pycache__/` and `vendor/`,
  with case 3.30's child tree holding one copy under `T/scripts/fixtures/`. Or keep `*.py` and add the remainder to
  the BOUND.

### F5 — Low — `landed_state`'s real `show` must tell "no record at this ref" from "this ref does not exist", and nothing tests that adapter

- `fix_induced: true`. The R2-CX-3 fold introduced `landed_state` and the `show` contract.
- Component: `status-redesign-gate`.
- Plan: Task 3 Interfaces, lines 654–661; case 3.27, line 750.
- **Failing scenario.** `git show origin/master:scripts/backlog-status-migration.json` exits 128 both when the path
  is absent at the ref and when `origin/master` does not exist. Examples of the second: a clone with no `origin`
  remote, or one whose remote is named differently. An adapter that maps any non-zero exit to `None` reads the
  missing ref as "not landed", which is the fail-open the contract forbids. Case 3.27 drives `landed_state` with a
  stub, so a fail-open adapter passes every listed case and mutation. A fork clone, whose `origin` is the fork and
  may never have synced the record, is a second shape of the BOUND already written. Clause 4 in CI still refuses
  the growth, so this is defence in depth, hence Low.
- **Fix.**
  - Specify the adapter: `git rev-parse --verify --quiet REF^{commit}` (a non-zero exit raises), then
    `git cat-file -e REF:<path>` (a non-zero exit returns `None`).
  - Add a case that runs the REAL adapter in a temp repository with no `origin` and expects a raise. Add its
    mutation.
  - Add "a fork whose `origin` lacks the record" to the BOUND.

### F6 — Low — case 3.30's child `--check` run copies only `backlog_status.py`, but `--check` needs `gen-backlog-page` and a repository root, neither of which the case specifies

- `fix_induced: true`. Case 3.30's temp-tree child was added by the round-2 fold.
- Component: `status-redesign-tests`.
- Plan: case 3.30, line 753 ("the script copied as in 3.24"); Decision 9, line 286.
- **Failing scenario.** `--check` reads rows through `row_lines` and `gen-backlog-page.CELL_SPLIT`, and loads
  `gen-backlog-page` from its own directory. That module imports `page_chrome`, `page_markup` and `ask_answerer`
  (`scripts/gen-backlog-page.py:83–85`), and its `REPO` is its own `parent.parent` (`:88`). With only
  `backlog_status.py` in `T/scripts/`, the child dies with an ImportError, so "exits non-zero" holds for the wrong
  reason; only the `scripts/x.py` half keeps the case honest. An implementer who "fixes" the import by putting the
  real `scripts/` on `sys.path` makes the child read the REAL `docs/backlog.md` against the fixture record. The
  case may then stay non-zero for a reason that has nothing to do with collisions.
- **Fix.**
  - State `--check`'s root as `RECORD_PATH.parent.parent`.
  - Copy `gen-backlog-page.py` and its three siblings into `T/scripts/`.
  - Assert that the child's output names no ImportError and that the backlog it read is under `T`. For example,
    check that its output names row 13 at `T/docs/backlog.md`.

### F7 — Low — `norm_ask_path` says `\` is "removed", which turns `docs\asks\x.md` into `docsasksx.md`

- `fix_induced: false`. The wording is in the round-1 text and the round-2 fold did not change it. Case 3.28's
  second input, added by the round-2 fold, refuses either way.
- Component: `status-redesign-record`.
- Plan: Task 3 Interfaces, lines 636–637.
- **Failing scenario.** `--ask --write 'docs\asks\x.md'` stores `docsasksx.md` (a path that does not exist), and
  `--apply --ask` then refuses with "not a registered ask" for the spelling the owner typed.
- **Fix.** "`\` is replaced by `/`, and a leading `./` is removed". Add that input to case 3.23.

### Round-2 findings, closed or not

| Finding | State | Plan line |
|---|---|---|
| R2-CX-1 | **NOT CLOSED** (F1, F2) | 963–979, 991–996 |
| R2-CX-2 | closed: sequence prefix; clause 5 uses base order plus appends; case 3.26 with a killing mutation (model run) | 305–322, 749, 783–784 |
| R2-CX-3 | closed for the logic; F5 for the adapter | 229–230, 654–661, 704–705, 750 |
| R2-CX-4 | closed for verbatim copies; F3 for the escaped form; F4 for scope | 328–345, 699–703, 753, 1005 |
| R2-CX-5 | closed: refused, not rewritten; order is the order on disk | 266–271, 633–635, 751 |
| R2-CX-6 | closed: checked first, named `ValueError`, nothing rewritten | 678–681, 752 |
| R2-CX-7 | closed: temp copy, real `scripts/` asserted unchanged | 747 |

**Other hunt items checked, with nothing found:**
- **Group B membership.** I grepped every `scripts/*.py` that names `docs/backlog.md`. `goal-tree`'s suite writes
  `BACKLOG_FIXTURE` into temp roots. `check-docs`, `check-group-claims` and `check-backlog-closure` read the real
  file only in their CLI paths, which are listed. `gen-features-page`'s further `backlog_rows()` calls at
  `:2309, :2330` fall under "cases that call `backlog_rows()`".
- **`LANDING_REF` in CI, on shallow clones and on `batch/**`.** `landed_state` is consulted only by `--migrate`,
  and no CI step runs `--migrate`.
- **The unregistered-ask refusal ordering.** It precedes `read_answers` and every rewrite.

## Verdict

NOT CONVERGED. F1 (High) is R2-CX-1 not closed: Step 2's Group A obligation cannot be met by the suites as they
are. It is not fix-induced, and neither is F2. The fix-induced findings (F3 and F4 in `status-redesign-binding`, F5
in `status-redesign-gate`, F6 in `status-redesign-tests`) are Medium or Low. All of them trace to
the code the round-2 fold added, so they meet the arming condition's wording for `status-redesign-binding` and
`status-redesign-gate` (the second consecutive round with fix-induced findings in one component). The coordinator
should weigh that against their severity: F3 is a one-argument fix plus a hand-built fixture.

VERDICT: NOT CONVERGED
