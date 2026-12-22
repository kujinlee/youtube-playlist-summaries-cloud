Reviewed head: c802912b5547b30808edaea9aabe23befadcd325

# Goal-tree true status S1 (backlog #996), round 1, Claude half

Scope: `git diff 26308e607...HEAD`, plan `docs/superpowers/plans/2026-12-18-goal-tree-true-status.md` Tasks 1-5.
Everything below was run against c802912b5 in this worktree or in a `git archive HEAD` copy under the session
scratchpad. I did not write the owner's ledger or any served page.

## Findings

### HIGH 1: two Task 2 mutation entries crash the suite before their named case runs. The mutation gate rejects both.

`scripts/goal-tree.py:789` builds the per-verdict buckets from the mapping's values:
`by = {v: [] for v in _DW_OF.values()}`. Manifest entries `scripts/mutations/goal-tree.json` [836]
("`unread` maps to DW_OPEN") and [838] ("`abandoned` maps to DW_MET") edit `_DW_OF` itself (line 778). That drops
`unread` or `dead` from the VALUES, so `by` loses that key. The loop at line 797 (`if by[verdict]`) then raises
`KeyError` on the first build that has any ref. The traceback I captured from the [836] mutant goes
`derive → derive_thread → _ledger_dw → eval_done_when:797 KeyError: 'unread'`. It is raised inside a T3/T4
world (line 7057), so the suite ends with `[FAIL] suite body ended early: KeyError` before T2 row 8 or row 4 runs.

**Verified with the real harness.** I ran a git copy with the goal-tree manifest cut to [836, 838, 837] and the pin
set to 3, then ran `check-plan-code.py --mutate . --only scripts/goal-tree.py`. Output:
`✗ mutation 'backlog #996 T2: \`unread\` maps to DW_OPEN': \`expect\` '⭐ backlog #996 T2 row 8 …' matched 0 red
case(s) — it was caught by something else: ['suite body ended early: KeyError']`. The same happened for
`abandoned` → row 4. The run ended `FAILED — … 3 killed, 1 attributed to the case each names`, rc 1. ([837] was
attributed.)

**Failure scenario.** The PR's sweep selects `goal-tree.json` because the diff changes it. If the sampled set
includes either entry, the PR goes red. If not, the next nightly full sweep goes red with a `sweep-red` issue.
Either way, the pin comment in `expected_mutations.py:506` is false for these two entries: "7 added on
eval_done_when … none retired", and later Tasks say "Each killed by hand by its named case".

**Fix (either one).** Key the buckets from the four verdict constants instead of the mapping, e.g.
`by = {v: [] for v in (DW_UNREAD, DW_DEAD, DW_OPEN, DW_MET)}`. The mutant then reaches row 8 / row 4 and reads
open/met there. Or keep `by` as it is and re-anchor the two mutants on the `text`/`by[...]` append rather than
`_DW_OF`. Afterwards, re-run these two entries through the harness, not by hand.

### MEDIUM 1: a PR merged into a non-master base reads `DONE?`, and the evidence hides "not on master".

`eval_done_when` (`scripts/goal-tree.py:781`) reads each ref through `_blocker` (line 745). For a PR,
`_blocker` maps `_pr_state(...) == "merged"` to `done` with no qualifier. `_pr_state` (line 1385) returns
`merged` for `src["all"][n] == "MERGED"` even when the PR is NOT on master's log. Its own detail says
`— not on master's log`, but `_blocker` discards the detail. This is a stacked PR merged into its base branch, and
the repo uses stacked PRs. Its entry reads `⏳ in flight · DONE? (PR #9 done) · … · close: session-state.py --done
<id>`, which tells the operator to close an entry whose work has not landed. **Verified** (probe p1.py):
`all={9:"MERGED"}`, 9 not in `merged_by_pr` → `('met', 'PR #9 done')`.

The brief names "sha on branch not master" as a met-when-not-true case. The plan has no row for it.
`after` inherits the same reading from before S1, which is why this is MEDIUM rather than HIGH: the verdict is an
annotation with a question mark, and nothing is placed by it. Fix: in `eval_done_when`, treat a PR whose
`_pr_state` detail ends `not on master's log` as `open`, with that text as evidence, or at least carry the
qualifier into the evidence. Add a T2 row for it.

### LOW 1: replay row's "nothing was closed" check is vacuous.

`_cases_996_replay` patches `_SS.ledger_done` and asserts it was never called. `derive` and the renderers never
call it, and the CLI `--done` path goes through `ledger_take` (`scripts/session-state.py:662`). So the assertion
cannot fail from any edit S1 could make. "kept" also compares the in-memory list's JSON, not the file's bytes.
Neither weakens the replay's real assertion: mutant [871] was killed by replay row 2 (verified below).

### LOW 2: `_PLAN_TASK_RE` is case-sensitive.

`scripts/session-state.py` `_PLAN_TASK_RE = re.compile(r"\bTask\s*\d+")`. `--done-when 'plan Task3'` gets the
specific "a plan task as a finish line is not built yet" refusal. `'task 3'` gets only the generic "is not a list
of refs" refusal. Both are refused with exit 2 (verified), so nothing is written. Only the message is less
specific.

### LOW 3: `PR #0` and `PR #007` are accepted.

`parse_done_when('PR #0')` returns `['PR #0']`, and `'PR #007'` normalises to `['PR #7']` (verified). `PR #0`
cannot exist, so it evaluates `unread` forever and the entry reads `done-when NOT READ` permanently. That is loud,
not silent, so this is LOW. This is the existing `parse_after` grammar, shared with `--after`.

## What was checked and held

| Check | Result |
|---|---|
| `session-state.py --self-test` | 196/196, rc 0 |
| `goal-tree.py --self-test` | 900/900, rc 0 |
| `check-selftest-counts.py --jobs 4` | 108 scripts verified, rc 0 |
| `check-sweep-growth.py --base origin/master` | OK, covered by the 533 s allowance, rc 0 |
| `check-plan-code.py --anchors .` | 121 manifests, 9698 entries, every anchor resolves once, rc 0 |
| `check-fixture-variation.py` (as ci.yml) | OK, rc 0 |
| Writer: `--add` without `--done-when` | refused exit 2 before the lock; no other script writes ledger entries (the others only write test fixtures) |
| Writer: malformed `--done-when` (`None`, `NONE`, ` none`, `none, PR #7`, `PR #7,`, `pr #7`, trailing space, `PR #-1`, `task 3`) | each refused, ValueError → exit 2 |
| Writer: `--set-done-when` on a missing id | False → exit 1 |
| Old entries (no key) | `DW_NONE` → `NOT VERIFIED — hand-written <age> ago`; unparsable `at` → `age NOT READ` |
| Evaluator: closed-unmerged PR | `dead` with `closed unmerged`, never met |
| Evaluator: gh down / merged log down / both / fates None / damaged value (`<script>`, lowercase, falsy) | `unread` each, never met or open |
| Evaluator: closed backlog row | met; open row → open |
| Page/text sites (probe p2.py, every verdict, a hostile `<script>` in id/what/done_when) | sentence beside the id at NEEDS YOU, the thread's in-flight clause, placed, IN FLIGHT UNDER NO GOAL, parked group; dead in ledger problems; legend in text and page |
| Agenda Now / Running now / Owed | `_now_text` and `agenda_html`'s `item()` both carry `notes` via `dw_html` (read; covered by T4 row 1's agenda rows and mutant [865]) |
| Owed-idle lines, timeline, Running-now checkout line | id only, as the plan's table excludes them by design |
| HTML escaping | no raw `<script>alert` in the fragment; both inline scripts pass `node --check` (rc 0) |
| Mutations run in a git-archive copy, suite stopped at the named cases | **killed by the named case:** goal-tree [837, 839, 840, 841, 842] (T2), [843, 849, 856] (T3), [861, 866, 867] (T4), [871] (T5 replay row 2); session-state [180, 181, 183, 185] (T1, red via the named case). **Not attributed:** goal-tree [836, 838], see HIGH 1 |

VERDICT: NOT CONVERGED
