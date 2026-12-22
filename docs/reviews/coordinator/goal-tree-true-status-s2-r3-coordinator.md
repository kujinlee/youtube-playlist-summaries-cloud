# Round 3 — `goal-tree-true-status-s2` — coordinator — NOT CONVERGED (Claude); folded

Subject: goal tree true status S2, backlog #1000 (plan `docs/superpowers/plans/2026-12-18-goal-tree-true-status.md`
Task 6). Round 3 is the Claude half alone (alternation). Claude (`docs/reviews/claude/goal-tree-true-status-s2-r3-claude.md`)
reviewed head `37395611c` and reported NOT CONVERGED: 1 HIGH, 2 MEDIUM, 1 LOW. All four were accepted and fixed in
`57585ff9f`.

REVIEW GAP: codex — alternation (round 3 is the Claude half)

```yaml
round: 3
fixes_nontrivial: true
subject: goal-tree-true-status-s2
halves:
  claude: ran
  codex: alternation
findings:
  - {id: CL-1, severity: High, aim: gate, fix_induced: false, component: goal-tree, disposition: fixed, summary: "the manifest mutation `hand=None` (a free step not ticked carries no stored hand stamp) is equivalent under free_step_hand's stored-shape fallback, so it survives every sweep"}
  - {id: CL-2, severity: Medium, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "changes() (the Timeline and --since) printed a hand tick as `✅ merged` and a plan's ticked count bare, with no NOT VERIFIED"}
  - {id: CL-3, severity: Medium, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "agenda_history read only the frozen `ticked` flag, so an agenda replaced before Task 6 showed its hand tick as a plain done step"}
  - {id: CL-4, severity: Low, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "record_agenda read the stored `hand` field directly, a second reader of the tick rule"}
```

## Rulings

| Finding | Ruling | Cause: round-2 fold | What changed | Case |
|---|---|---|---|---|
| CL-1 HIGH | **ACCEPTED — RETIRED and replaced** | no (the masking dates from the r1 fold's fallback, `dfa3b30e6`) | No observation can tell the stored stamp of an OPEN free step from free_step_hand's fallback. The fallback gives `{"ticked": False, "at": ag_at}` for state `free`. The one caller that reads `at` (`agenda_lines`) passes the snapshot agenda's `at`, which is the same `ag["at"]` the stamp stores. The other caller (the `every step is done` count) reads only `ticked`. So `hand=None` is equivalent and is retired, with its reason in `expected_mutations.py`. In its place: the stored stamp drops its time (`"at": None`). The stamp is then present but empty, the fallback is not consulted, and the step prints `age NOT READ` where row 4 expects an age. | `⭐ backlog #1000 T6 row 4` (existing). Control: the retired mutant SURVIVES on this head (`923/923`) |
| CL-2 MEDIUM | **ACCEPTED** | no (`changes()` was not touched by any Task 6 commit) | In `changes()`, an agenda-step move whose new step is a hand tick gets ` · ticked by hand · NOT VERIFIED`. The test is `(free_step_hand(st) or {}).get("ticked")`: the one predicate, not a third copy. Both plan lines carry the tree's words: `(t/n ticked by hand · NOT VERIFIED)` for a newly owing plan, and `a/n → b/n (ticked by hand · NOT VERIFIED)` for progress. Two existing `#389` cases had their expected strings updated to the marked wording. `story()` counts these lines by prefix, so its sentence is unchanged. | `⭐ backlog #1000 T6 r3 CL-2`: two snapshots of ONE agenda. Step 1 (PR #442) goes open → merged and step 2 (free) is ticked by hand. The plan goes 2/5 → 3/5, and a second plan is newly owing. Asserted in `changes()` and in the page's Timeline `<li>`s, for a new after-snapshot and for one logged before Task 6 (stamp popped). The PR step carries no mark, in all four |
| CL-3 MEDIUM | **ACCEPTED** | no (the line is the r1 fold's; the r2 fold did not search the history path for the class) | `agenda_history` adds `ag["ticked"]` (the tick records `agendas()` already folds in, the reading `derive_agenda` uses) to the frozen `ticked` set. This is exact for old records and needs no guess at their shape. | `⭐ backlog #1000 T6 r3 CL-3`: an old `replaced` record (no `ticked` flag) plus its tick record. In text, the history line counts `(1 of them ticked by hand · NOT VERIFIED)`. On the page, the expanded step is marked. The PR-merged step carries no mark |
| CL-4 LOW | **ACCEPTED** | no (the r1 fold's line) | `record_agenda` now freezes `ticked` through `(free_step_hand(s) or {}).get("ticked")`. There is no behaviour change, because it reads `derive_agenda`'s fresh output, which always carries `hand`. So no new case and no new mutation: the change cannot be observed. The existing r1 CL-1 freeze mutation was re-bound to the new line and is still killed. | (existing) `⭐ backlog #1000 T6 r1 CL-1: a free step ticked by hand is frozen as TICKED` |

**CL-4 grep** — `grep -n '\["hand"\]\|get("hand"' scripts/goal-tree.py`:

- before (`6169d0c6d`): `926:    h = st.get("hand")` and
  `3734:                          | ({"ticked": True} if isinstance(s.get("hand"), dict) and s["hand"].get("ticked") else {})`
- after (`57585ff9f`): `926:    h = st.get("hand")`. ONE reader: `free_step_hand`.

**TDD.** Both new cases were added first and seen red on `6169d0c6d`'s code (`921/923`):

- CL-2 got the unmarked `agenda step 2: free → ✅ merged — restart it`, `plan not ticked closed, new: p-beta.md (1/4)`
  and `plan progress: p-alpha.md 2/5 → 3/5` in all four views.
- CL-3 got `([False], [False], [False])`, want `([True], [True], [False])`.

After the fix the suite read `923/923`. The cases build their own snapshots and log records in memory, and no owner
file was written.

## Mutations

| Manifest | Count | What |
|---|---|---|
| goal-tree | 900 → 905 | **1 retired and replaced** (CL-1): `hand=None` (equivalent) → the stored stamp drops the agenda's time. **5 added**: the Timeline's agenda-step mark dropped; the mark read from a stored stamp only (`st.get("hand")`), which reverts the one-predicate fix; a newly owing plan's count unmarked; plan progress unmarked (CL-2, 4); `agenda_history` ignoring the tick records (CL-3). **1 re-bound**, same intent ("r1 CL-1: a hand-ticked free step frozen without `ticked`"), to the CL-4 line. |

Hand-kill run: a `git archive` copy of `57585ff9f`, one copy per mutation. Each mutation was applied alone, the
self-test was run, and its named case was looked for among the FAIL lines:

```
KILLED 1/1 | rc=1 fails=3 | 920/923 | r3 CL-1 (replaces the equivalent `hand=None`): stored stamp drops the agenda's time
KILLED 1/1 | rc=1 fails=1 | 922/923 | r1 CL-1: a hand-ticked free step frozen without `ticked` (re-bound)
KILLED 1/1 | rc=1 fails=1 | 922/923 | r3 CL-2: the Timeline's agenda-step line drops the hand-tick mark
KILLED 1/1 | rc=1 fails=1 | 922/923 | r3 CL-2: the hand-tick mark reads only a STORED stamp
KILLED 1/1 | rc=1 fails=2 | 921/923 | r3 CL-2: a newly owing plan's ticked count drops its mark
KILLED 1/1 | rc=1 fails=3 | 920/923 | r3 CL-2: plan progress drops its mark
KILLED 1/1 | rc=1 fails=1 | 922/923 | r3 CL-3: agenda_history ignores the tick records
SURVIVED 0/1 | rc=0 fails=0 | 923/923 | RETIRED control: hand=None
```

The `expected_mutations.py` pin is now 905, with the change noted in its comment. Other Task 6 entries that the r1
fallback could shadow: the reviewer's sample found only this one, and its ticked sibling was killed. The open-step
stamp is the only stored value the fallback rebuilds exactly. A ticked step's fallback has `at` None, which differs
from the stored tick time. So no other entry can be equivalent in this way.

## Gates (last lines)

- `goal-tree.py --self-test`: `923/923 self-test cases passed`
- `check-plan-code.py --anchors .`: `anchors: every mutation anchor resolves exactly once — 121 manifests, 9754 entries read under .`
- `check-fixture-variation.py`: `fixture variation OK — 3553 parameter(s) examined across 127 file(s); 95 known-unvaried ratcheted, 131 exempt with a written reason`. Its one ⭐ note names `check-plan-progress.py`, not this diff.
- `check-selftest-counts.py --only scripts/goal-tree.py`: `self-test counts: 1 of 108 pinned suite(s) verified by running them (scope: --only): goal-tree.py. The full run is CI's.` The docstring reads 923.
- `check-ratchet-contract.py`: `ratchet contract OK`
- `check-sweep-growth.py --base origin/master`: before the row it REFUSED at 399.9 s, 64 s past the allowance. ONE 64 s row was appended and committed. The result is in the commit that carries this file.
- `check-plan-leak.py --base origin/master --head HEAD`: `plan-leak: plan strings 1991 · 8-word windows 11265 · added runs 182 · hits 0`

## Bet for round 4

Round 4 is the Codex half, and it is the CAP: anything it finds is FILED unless it is a BLOCKER. **Bet:** it converges.
The rule for a stored hand stamp now has one reader (`free_step_hand`), and every surface that shows a hand tick goes
through it: the step mark, the done count, the Timeline, and the freeze. The history reads the tick records, the same
source `derive_agenda` reads.

**Failure observation:** a round 4 finding that a hand-written tick or count reaches any surface (text, page,
Timeline, `--since`, history) without NOT VERIFIED, or that a PR-merged step reads as hand-ticked, fails the bet. If its
cause is a line THIS fold changed, it is also the second fix-induced round in `goal-tree`, and Phase 6 arms.
