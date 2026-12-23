# Task 7 round 1 — `goal-tree-true-status-s2` — coordinator — NOT CONVERGED (both halves); folded

Subject: goal tree true status S2, backlog #1000 (plan `docs/superpowers/plans/2026-12-18-goal-tree-true-status.md`
Task 7: an unread source is said in every section it feeds). Round 1 ran both halves on head `e02ebbb35`. Codex
(`docs/reviews/codex/goal-tree-true-status-s2-t7-r1-codex.md`) reported NOT CONVERGED: 2 HIGH, 1 MEDIUM, 1 LOW.
Claude (`docs/reviews/claude/goal-tree-true-status-s2-t7-r1-claude.md`) reported NOT CONVERGED: 4 MEDIUM, 3 LOW. Three
pairs are one finding seen twice (CX-1 = CL-4, CX-2 = CL-6, CX-3 = CL-1), so there are 8 distinct findings. All 8 were
accepted, and the fixes are in `83eec2c38`.

```yaml
round: 1
fixes_nontrivial: true
subject: goal-tree-true-status-s2-t7
halves:
  claude: ran
  codex: ran
findings:
  - {id: CX-1, same_as: CL-4, severity: High, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "with the ledger unread, a row thread that a ledger entry works on reads a silent `⬜ queued`, with no NOT READ"}
  - {id: CX-2, same_as: CL-6, severity: High, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "an agenda log that is a directory or not UTF-8 raises a traceback out of main instead of a NOT READ on the agenda block"}
  - {id: CX-3, same_as: CL-1, severity: Medium, aim: gate, fix_induced: false, component: goal-tree, disposition: fixed, summary: "row 3's identity walk misses nested targets, |=, .update/.setdefault on src, aliases, and resolves a loop variable from the wrong loop"}
  - {id: CX-4, severity: Low, aim: gate, fix_induced: false, component: goal-tree, disposition: fixed, summary: "the merged-unread header case's name claims both forms, but the header exists only on the page"}
  - {id: CL-2, severity: Medium, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "with two or more sources of Now unread, the recap keeps only the last warning"}
  - {id: CL-3, severity: Medium, aim: gate, fix_induced: false, component: goal-tree, disposition: fixed, summary: "Owed's ledger NOT READ line is pinned by no case"}
  - {id: CL-5, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "a done-when ref unread through `merged`, gh or `branch_rows_error` says NOT READ with no reason"}
  - {id: CL-7, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "the PLANS heading says `— 0` while the plans were not read"}
```

## Rulings

| Finding | Ruling | What changed | Case |
|---|---|---|---|
| CX-1 = CL-4 HIGH | **ACCEPTED** | `derive_thread` adds ` · NOT READ — the in-flight ledger: <why> — work in flight here cannot be seen` when `errors["ledger"]` is set and the state is one the ledger could change (`_LEDGER_FED_STATES`: next, notfound, superseded, withdrawn, blocked). A merged, done or parked thread is not touched, because the ledger cannot change what those say. The text tree and the page both draw the line from `derive_thread`. `UNREAD_AUDIT`'s ledger row gains `row thread lines`, so row 1 probes it. | `⭐ backlog #1000 T7 row 1: ledger unread alone — row thread lines …` (generated from the audit), in --print and on the page. The leaf regex was widened to accept a state word (`⬜ queued · backlog #12 · …`) |
| CX-2 = CL-6 HIGH | **ACCEPTED** | `read_agenda_log` catches `OSError` and `UnicodeDecodeError` and raises `Malformed("<name> NOT READ (<Type>: <msg>)")`. `main` already turns a `Malformed` into the agenda block's NOT READ, a printed MALFORMED line and a non-zero rc. | `⭐ backlog #1000 T7 r1 CX-2/CL-6: through main, an agenda log that is a directory or not UTF-8 …`. Both shapes run through `main` in a fake run world. Each asserts the agenda block says NOT READ and the error, MALFORMED is printed, rc is non-zero, and `main` does not raise. rc is 2, not 1, because the fake world leaves another source unread, so the case accepts 1 or 2 |
| CX-3 = CL-1 MEDIUM | **ACCEPTED** | Row 3's walk is rewritten (`walk_marks`). Targets are flattened recursively (tuples, lists, starred, nested subscripts). A loop variable resolves by its OWN enclosing `for`, and a loop over a non-literal iterable resolves to nothing. Every other write shape on `errors`, `src` or `src["errors"]` FAILS BY NAME: augmented assignment (`\|=`), any method call except `.get`, any alias (`e = errors`), and any rebinding beyond the one Dict-literal init. Unknown shapes are refused, not ignored. **Bound:** a callee that is handed `errors` or `src` and writes it is not seen. | `⭐ backlog #1000 T7 row 3 r1 CX-3/CL-1: every unresolved write shape on a copy of collect — …`: 14 shapes, each inserted into a copy of `collect`, each must make the walk refuse. On the pre-fold walk (`oldwalk.py` on `e02ebbb35`'s code), 11 of the 14 passed unseen. Only the wrong-loop variable, `errors.update` and `errors.setdefault` were caught |
| CX-4 LOW | **ACCEPTED** | The header exists only on the page. The case name now says `on the page only (--print draws no such section)` whenever a probe has one form. `UNREAD_AUDIT`'s header comment records that `header` and `Owed` are page-only. The scope column stays `both`, so the scope semantics are unchanged, as ruled. The manifest entry's `expect` was renamed to match. | `⭐ backlog #1000 T7 row 1: merged unread alone — header says NOT READ or CANNOT RUN and the reason, on the page only (--print draws no such section)` |
| CL-2 MEDIUM | **ACCEPTED** | `agenda_recap` builds a list of every warning (checkouts CANNOT RUN or k NOT READ, then each unread source) and appends all of them to the head. Before, each one overwrote the last. | `⭐ backlog #1000 T7 r1 CL-2: the ledger and the checkouts unread (and with gh too) — the recap says every one`. On the old code, ledger plus checkouts alone stayed green, and the three-source combination went red |
| CL-3 MEDIUM | **ACCEPTED** | No behaviour change: Owed already said NOT READ. The audit's ledger row gains `Owed`, so row 1 now probes it in its own section (the page's `Owed` … `Focus` slice). The case was green on the old code, so the guard is proven by mutation: deleting the line goes red. | `⭐ backlog #1000 T7 row 1: ledger unread alone — Owed …`, page only |
| CL-5 LOW | **ACCEPTED** | New `_ref_unread_why(ref, src)`. A PR ref gives the `merged` and `gh` errors joined by `; `. A backlog ref gives `fates_error`, or else `branch_rows_error`. `eval_done_when` prints `<ref> state not read — <why>`. The audit's `merged` and `branch_rows_error` rows gain `done-when PR refs` and `done-when`. One existing case (`⭐ backlog #996 T2 row 8`) had its expected string updated to the new wording: `PR #442 state not read — log not read; list not read`. | `⭐ backlog #1000 T7 row 1: merged unread alone — done-when PR refs …`, `… branch_rows_error unread alone — done-when …` |
| CL-7 LOW | **ACCEPTED** | The PLANS heading prints `NOT READ (<why>)` in place of the count when the plans were not read. The audit's plans row gains `PLANS heading`. | `⭐ backlog #1000 T7 row 1: plans unread alone — PLANS heading …` |

**TDD.** Every new case was added first and run against the pre-fold code: `948/954`, 6 red. They were the 4 new
generated row-1 probes (merged done-when PR refs, ledger row thread lines, plans PLANS heading, branch_rows_error
done-when), CL-2's recap (`[(True, True), (False, True, False)]`), and CX-2 through main (it raised `IsADirectoryError`
and `UnicodeDecodeError`). Two new cases were green on the old code. CL-3's Owed probe pins behaviour that already
existed, and is proven by mutation. Row 3's case pins the walk, and was shown failing on the old walk with `oldwalk.py`
(11 of 14 shapes missed). After the fixes the suite read `954/954`. Every case builds its world in memory or in a temp
directory, and no owner file was written.

## Mutations

| Manifest | Count | What |
|---|---|---|
| goal-tree | 915 → 923 | **8 added**: a thread line reading a silent queued with the ledger unread (`and state in ():`, CX-1); `read_agenda_log` catching only `UnicodeDecodeError`, and only `OSError` (CX-2, 2); the recap keeping only the last warning (`warns[-1:]`, CL-2); the page's Owed `<li>` emptied (CL-3); `_ref_unread_why` returning nothing for a PR ref, and dropping `branch_rows_error` for a backlog ref (CL-5, 2); the PLANS heading printing `len(plans)` while unread (CL-7). **1 re-bound**, same intent: "a done-when backlog ref unread by a failed fates read drops the read's reason", to the `_ref_unread_why` line. **1 expect renamed**: the header case's page-only name (CX-4). None retired. |

Hand-kill run: a `git archive` copy of `83eec2c38` in the scratchpad, one copy of `scripts/goal-tree.py` per mutation.
Each mutation was applied alone, the full self-test was run, and its named case was looked for among the FAIL lines.
The unedited copy is the control:

```
CONTROL rc=0 954/954 self-test cases passed
KILLED by named case — rc=1, 1 FAIL — backlog #1000 T7: the page header says only `unread` when the merged read failed — 953/954 self-test cases passed
KILLED by named case — rc=1, 1 FAIL — backlog #1000 T7: a done-when backlog ref unread by a failed fates read drops the read's reason — 953/954 self-test cases passed
KILLED by named case — rc=1, 1 FAIL — backlog #1000 T7 r1 CX-1: with the ledger unread a thread line reads a silent ⬜ queued — 953/954 self-test cases passed
KILLED by named case — rc=1, 1 FAIL — backlog #1000 T7 r1 CX-2: an agenda log that is a directory raises past main — 953/954 self-test cases passed
KILLED by named case — rc=1, 1 FAIL — backlog #1000 T7 r1 CX-2: an agenda log that is not UTF-8 raises past main — 953/954 self-test cases passed
KILLED by named case — rc=1, 1 FAIL — backlog #1000 T7 r1 CL-2: the recap keeps only the last warning — 953/954 self-test cases passed
KILLED by named case — rc=1, 1 FAIL — backlog #1000 T7 r1 CL-3: the page's Owed list goes empty, with no NOT READ, when the ledger was not read — 953/954 self-test cases passed
KILLED by named case — rc=1, 2 FAIL — backlog #1000 T7 r1 CL-5: a done-when PR ref unread by the merge log or gh drops the reason — 952/954 self-test cases passed
KILLED by named case — rc=1, 1 FAIL — backlog #1000 T7 r1 CL-5: a done-when backlog ref unread by the branches read drops the reason — 953/954 self-test cases passed
KILLED by named case — rc=1, 1 FAIL — backlog #1000 T7 r1 CL-7: the PLANS heading says `— 0` while the plans were not read — 953/954 self-test cases passed
```

The `expected_mutations.py` pin is now 923, with the change noted in its comment. `check-plan-code.py --anchors .`
first refused two new entries that repeated an earlier entry's anchor (the CX-2 not-UTF-8 narrowing and the CL-5
branches entry). Both were re-bound to longer, distinct anchors before the commit.

## Gates (last lines)

- `goal-tree.py --self-test`: `954/954 self-test cases passed`. The docstring reads 954.
- `check-plan-code.py --anchors .`: `anchors: every mutation anchor resolves exactly once — 121 manifests, 9772 entries read under .`
- `check-fixture-variation.py`: `fixture variation OK — 3553 parameter(s) examined across 127 file(s); 95 known-unvaried ratcheted, 131 exempt with a written reason`. Its one ⭐ note names `check-plan-progress.py`, not this diff.
- `check-selftest-counts.py --only goal-tree.py`: `self-test counts: 1 of 108 pinned suite(s) verified by running them (scope: --only): goal-tree.py. The full run is CI's.`
- `check-ratchet-contract.py`: `ratchet contract OK`
- `check-sweep-growth.py`: before the row it REFUSED at 632.1 s, 104 s past the allowance (8 new mutations at about 12.9 s each). ONE 104 s row was appended and committed after this file. Its result is in that commit.
- `check-plan-leak.py --base origin/master --head HEAD`: `plan-leak: plan strings 1991 · 8-word windows 11265 · added runs 260 · hits 0`

## Bet for round 2

Round 2 is ONE half (alternation): the Codex half, since round 1 ran both. **Bet:** it converges. Every unread source in
`UNREAD_AUDIT` now names every section it feeds, including the four sections the reviewers found unsaid (row thread
lines, Owed, done-when, the PLANS heading). Row 1 probes each (source, section) pair in each form that draws it. Row 3's
walk refuses any write shape it cannot resolve, rather than letting it pass.

**Failure observation:** a round 2 finding that some section prints a count, `nothing`, an all-clear or a plain state
while a source it reads was not read, without NOT READ and a reason, fails the bet. So does a write to `errors` or `src`
in `collect` that row 3 neither resolves nor refuses (other than through a callee, the stated bound). If its cause is a
line THIS fold changed, that is the first fix-induced round in Task 7's `goal-tree` work. A second consecutive one would
arm Phase 6.
