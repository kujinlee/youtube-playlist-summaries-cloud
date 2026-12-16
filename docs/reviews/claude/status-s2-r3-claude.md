Reviewed head: ffa63398f40c6de9dc1bd75ff37bfa5ce4e654c6

# Round 3 (Claude half): backlog #471 slice S2, the round-1 fold and the whole slice

**Subject:** the fold `git diff 3bcdac63b..1d3358aec` read line by line, and the slice `git diff 24f8c6c39..HEAD`
checked for anything the fold broke. Brief: try to REFUTE that the slice is correct. The real `docs/backlog.md` was
never migrated or edited. Every probe built its own text, or read the real file without writing to it.

## What was run (macOS, 2026-12-15, at ffa63398f, clean tree)

| Check | Result |
|---|---|
| `backlog_status.py --self-test` | 64/64, rc 0 |
| `check-reference-namespace.py --self-test` | 75/75, rc 0 |
| `gen-backlog-page.py --self-test` | 284/284, rc 0 |
| `check-plan-code.py --self-test` | 658/658, rc 0 |
| `check-sweep-growth.py --base origin/master` | OK: growth 1,041.3 s against an allowance of 1044 s from 6 rows, rc 0 |
| `sweep-costs.py --fit` | FITS: 7% spare on the schedule, 8% on the other, rc 0 |
| `backlog_status.py --verify --base origin/master` | 0 problems, rc 0 |
| `backlog_status.py --check --base origin/master` | first record, 0 problems, rc 0 |
| Fold mutation entries, read against their cases | backlog_status +4, check-reference-namespace +5, gen-backlog-page +1. Each has a reason it goes red, traced below. The pins (62→66, 38→43, 106→107) match the manifests, and the sweep-growth row prices exactly those counts |
| Numbered lines in `docs/backlog.md` | 922 at HEAD and at 1d3358aec, equal to the record's counts sum (922). The docstring bound's "922 of 922" still holds |

NOT run: the full mutation sweep and `--allow-long-local`, as the brief says.

## Can each new case fail? (traced by hand against the code it guards)

- **Case 3.32** (`the first record's pending set is exactly the rows the migration gives a reason`). Row 2 (`✅ FIXED`) is clean, because `done` is closed and so the tick does not contradict it. Row 3 (`BUILT`) is unmapped. Row 4 (`OPEN ✅`) is a mapped word that has a reason (contradicted-by-tick).
  - The `classify(...) is None` mutation drops row 4 from `owed`, so the first element, `verify(base, h, r)`, stops being `[]`.
  - `owed - pending` misses the smuggled row 2.
  - `pending - owed` misses the worded row 3. No other check names row 3: `open BUILT` is the base line with that word written in, and the base reads it open.
  - The empty set misses both.
  - All four mutants are killed.
- **Namespace, dev-process case.** With the path gate removed, `| 31 | text | x | done #17 |` against its base `open #17` is a rebuild that `status_only` accepts. That gives 0 violations where the case wants 1, so the case goes red. The `STATUS_PATH` mutant that names another file sends the twin `docs/backlog.md` case red.
- **Answered rebuild cases.**
  - Removing the answered tries sends `ANS` red. `done open ✅` comes only from `answered=True`, because `answered=False` re-prepends the word after stripping it.
  - Cutting the items to `(None,)` sends `ITM` red.
  - In `ITM` the unanswered try raises, because its Item cell leads with ✅ and has no `(was`. So a `return out` on the first `ValueError` ends the search before the item tries, and that mutant goes red too.
  - The double-space negative holds because the rebuild must match exactly.
- **gen-backlog-page 5.2b.** If the closed set is bound at import, a rebinding of `_BS.CLOSED` has no effect, so the `'"parked"' in js` element goes red.

## Refutation attempts that did NOT find a defect

- **`verify`: a correct record that is refused.** On the first run (`record=None`), `migrate` and `verify` classify the same base text with the same `classify_rows` and `reasons`. The two cannot disagree, and the real file shows 0 problems. On a re-run with a record, `migrate` skips rows that are already worded. A newly arrived master row whose cell starts with a status word AND has a reason would be left unpending. `verify` refuses that, which is the correct direction: the check catches the migrator.
- **`verify`: a wrong record that passes.**
  - A pending pin whose value is wrong passes `verify`, because `verify` binds pins taken from the head lines, never the record's pins. `pending_errors` names it on every `--check`, and CI runs that on the same PR (`ci.yml`, the "pending-set gate" step). Probe: `verify` gave `[]`, and `pending_errors` named row 2.
  - A clean `parked` row given `open` passes. That is the BOUND stated in Decision 8 ("a word that should be `parked` mapped `open` passes (iii)"), so it is not a finding.
- **Namespace exemption: new prose that stays exempt.** Every rebuild comes from `migrate_line` and matches exactly. It adds only one of the four words, and in answered mode it replaces only the Item cell's `✅ [(was …)]` head with a glyph or nothing. Lines are taken from a budget that `Counter(base) - Counter(head)` caps, and each use consumes it, so a duplicate is judged. The `k.startswith("| N |")` prefix cannot match another number. The one way found to get a bare key past the exemption is a removal (I2 below), and it is not new prose.
- **gen-backlog-page: an import-time read of the closed set.** No module-level binding of `CLOSED`, `STATUSES` or `NEEDS_YOU` remains in `scripts/*.py` (grep for `^NAME = …CLOSED|STATUSES|NEEDS_YOU`). `parse` (1617, 1623), `_rule_words` (1852), `by_state` (2053) and the footer (2670) all read `_BS.…` at call time. No script or manifest still names `SHOWN_CLOSED` or `STATE_SHOWN_JS`.

## Findings

### Low

**L1. `verify` raises instead of naming the row when a reasoned row is dropped from `pending` and left without a word** (`scripts/backlog_status.py:726-729`, the `bound_pending({... record["pending"] ...})` and `GB.parse(head_text…)`).
- **Scenario (probe):** base rows `OPEN x`, `BUILT`, `PARKED y`. Migrate, then delete row 2 (`BUILT`, unmapped) from `record["pending"]` and leave its line untouched. The fold's new sentence for this case is "backlog #2 is given a reason by the migration, and is not pending". It is computed into `out` but never printed. The head parse runs with row 2 not pending, so the strict parser raises `ShapeError: backlog #2: its Status cell starts with BUILT …`. `verify_main` does not catch it, so the PR gets a traceback and rc 1.
- **Impact:** this is the most natural form of the Codex High's "reverse" direction ("forgot to list it"). It fails CLOSED, so it is not a correctness hole, but the diagnosis is the strict parser's and not the comparison's. The comment at 724-725 says the opposite: "never a refusal from the strict parser". Case 3.32's "worded" variant gives the row a word, so it never reaches this path.
- **fix_induced:** no. The parse under record pins only is older than the fold. The fold added the sentence that this path makes unreachable.
- **Fix:** bind the pins of `owed | pending` for the head parse, so that any row the migration gives a reason is read by today's rule. Alternatively, catch `GB.ShapeError` around the parse and fall through to the sentences already in `out`. Add the unworded variant to case 3.32.

### Info

**I1. `verify` does not check the first record's shape** (`scripts/backlog_status.py:752-756`, the counts loop).
- An extra `counts` key (`"bogus": 9`), or a non-empty `asks` on the first record, passes. Probe: `[]`.
- Neither is read by any gate in a way that matters. `pending_errors` checks `decided` against ask files, and the appended-only rule starts from the base's `asks`.
- **fix_induced:** no.
- **Fix (optional):** check `set(record["counts"]) == set(STATUSES) | {"pending"}`, and that `asks` and `decided` are empty on the creating PR.

**I2. An answered rebuild with an `item` part can leave a reference bare and still be exempt** (`scripts/check-reference-namespace.py:419`, `_rebuilds`'s answered tries; `migrate_line` drops the whole `(was …)`).
- **Constructed:** base `| 40 | ✅ (was PR) #17 is the thing | … | OPEN ✅ |` (0 violations). The `--apply` output `| 40 | 🟡 #17 is the thing | … | open OPEN ✅ |` has 1 violation with no budget, and 0 under the exemption.
- **Measured on the real file:** every pending row × 4 words × 6 item choices is 2160 rebuilds, and none has more violations than its base line. The pending set only shrinks, and new rows carry no ✅ Item (Decision 7), so the population cannot grow.
- **fix_induced:** yes, in the sense that the answered tries came from the fold (R1-CL-L1). Harmless as measured.
- **Fix (optional):** state it as a bound in the docstring paragraph that the fold added. Alternatively, require `len(keys(form)) <= len(keys(k))` judged, that is, a rebuild may not judge MORE keys than its base.

**I3. The plan's Task 5 text still names `SHOWN_CLOSED` / `STATE_SHOWN_JS`** (`docs/superpowers/plans/2026-12-13-backlog-status-facet.md:914-922, 968-974, 1005`). The code now has `shown_closed()` / `state_shown_js()`. Task 7's "`undecided-closed` leaves `SHOWN_CLOSED`" now refers to a name that does not exist.
- **fix_induced:** yes (the rename came from R1-CL-L4).
- **Fix:** add a one-line note to the plan, or edit Task 7's wording when Task 7 is written.

## Summary

No BLOCKER, High or Medium. The fold's three repairs each hold under attack:
- the independent pending-set comparison;
- the `docs/backlog.md`-only exemption, with the answered rebuilds;
- the call-time closed set.

Each new case goes red when the line it guards is removed. The pins, the manifests, the sweep-growth row and the fit agree. L1 is a diagnostic gap that fails closed. I1 to I3 are optional.

VERDICT: CONVERGED
