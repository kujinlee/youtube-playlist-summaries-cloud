Reviewed head: 37395611c68e33e85aa3be8cbfbbebcaa7dd3189

# Round 3 — `goal-tree-true-status-s2` — Claude half (adversarial)

Scope: `git diff da86da277 HEAD -- scripts/` (Task 6 and its r1 and r2 folds), with the round 2 fold
(`git diff e4de6b142 775838006`) read line by line. Stance: refute.

## Findings

### CL-1 — HIGH — a manifest mutation SURVIVES: "a free step not ticked carries no stored hand stamp, so no mark"

- **Where:** `scripts/mutations/goal-tree.json`, the entry with that name. Its edit is
  `hand={"ticked": False, "at": ag["at"]}` → `hand=None` (at `scripts/goal-tree.py:3673`, `derive_agenda`).
  Its `expect` is the two "T6 row 1 (text/HTML)" cases.
- **Evidence:** applied alone to a `git archive HEAD` copy, then `goal-tree.py --self-test`:
  `rc=0 fails=0`, `921/921 self-test cases passed`. The mutant is equivalent. `free_step_hand`
  (`scripts/goal-tree.py:921-933`) rebuilds the same stamp from the stored shape: state `free` gives
  `{"ticked": False, "at": ag_at}`, and `ag_at` is the same `ag["at"]`. The output is identical, so no case can
  kill it. The same mutant applied to `e4de6b142`'s `goal-tree.py` also survives (`920/920`), so the masking dates
  from the round 1 fold (`dfa3b30e6`, r1 CX-2's fallback in `free_step_mark`), not round 2. The round 1 and 2 kill
  runs hand-killed only their OWN new entries. Nobody re-ran the Task 6 entries that the r1 fallback now shadows.
- **Consequence:** the PR's selective sweep picks the goal-tree manifest because the diff names it. The nightly full
  sweep runs it too. Either sweep will report a survivor, and the pin `expected_mutations.py: 900` counts a
  mutation that pins nothing.
- **Fix:** retire this entry, or re-bind it to a mutation that is NOT equivalent. One that the existing cases kill
  is `hand={"ticked": False, "at": None}` (the step then prints `age NOT READ` where row 4/5 expect an age). Hand-kill
  that one by its named case. Then re-run every OTHER Task 6 entry whose line the r1 fallback can shadow. In this
  sample that is only this entry: its ticked sibling ("a free step ticked by hand drops its mark") was KILLED.
- **Cause: round-2 fold line — no.** The masking line was re-shaped by round 2 (it now reads
  `return {"ticked": False, "at": ag_at}` inside `free_step_hand`). The behaviour, and the survival, are the same
  at `e4de6b142`, before that fold.

### CL-2 — MEDIUM — the Timeline renders a hand tick as `✅ merged` and the plan count bare, with no NOT VERIFIED

- **Where:** `changes()` at `scripts/goal-tree.py:1909-1913` (`plan not ticked closed, new: … (t/n)` and
  `plan progress: … a/n → b/n`) and `:1946-1947`
  (`agenda step {n}: {was} → {glyph} {state} — {text}`). Its output reaches `render_page`'s Timeline
  (`:5399-5402`, each change line as an `<li>`) and the `--since` answer (`:3312-3313`).
- **Evidence:** probe (scratchpad, the git-archive copy). There are two snapshots of one agenda: in the second,
  free step 1 is ticked by hand and the plan's count goes 2/5 → 3/5. `changes(a, b)` returns
  `plan progress: p-alpha.md 2/5 → 3/5` and `agenda step 1: free → ✅ merged — restart the server`.
  `render_page([a, b], NOW)` prints both, unmarked, as Timeline `<li>`s. Two of PROVENANCE's own `hand` kinds
  (`free step ticked`, `plan ticked count`) therefore reach the page without the mark. A hand tick also reads as
  a merged step there, which is the "reverse" case question 2 asks about. The census named `render_page` but
  missed the Timeline's change lines (the plan's bound at line 854 predicts this class).
- **Fix:** in `changes()`, mark an agenda-step move whose new step is a hand tick
  (`free_step_hand(st) or {}).get("ticked")`, i.e. the ONE predicate) with ` · ticked by hand · NOT VERIFIED`.
  Mark both plan lines with the same `ticked by hand · NOT VERIFIED` words the tree uses. Add a case with two
  snapshots that asserts the Timeline `<li>` carries the mark, plus its adjacent negative (a PR-sourced step
  merging carries none).
- **Cause: round-2 fold line — no.** `changes()` was not touched by any Task 6 commit.

### CL-3 — MEDIUM — an agenda replaced BEFORE Task 6 shows its hand tick as plain `✅` / `done by then`, unmarked

- **Where:** `agenda_history` at `scripts/goal-tree.py:4260`
  (`ticked = {x.get("n") for x in ag["replaced"]["states"] if … x.get("ticked") is True}`). It is read by
  `history_line` (`:4270`) and the page's expanded history (`:5077-5079`).
- **Evidence:** this is the same class as r1 CX-2 and r2 CX-1 (only a stamp stored since Task 6 is read), on a third
  path. Probe: a `replaced` record with `states: [{n:1, merged}, {n:2, merged}]` (no `ticked`, the pre-Task-6
  shape) whose step 2 is a free step prints, in text and on the page,
  `agenda #1 · set … · 2/2 done by then · w0` and `2. ✅ water the plants`, with no mark. This happens in the
  owner's real log, read-only: `.claude/agenda-log.jsonl` holds 50 `replaced` records, 0 with `"ticked": true`, and 1
  tick (`of: 1, step: 2`, 2026-11-04 16:18), whose agenda was replaced at 18:12 with step 2 `merged`. Agenda #1's
  history renders that hand tick as a plain done step today.
- **Fix:** the tick records are already folded into the agenda by `agendas()` (`ag["ticked"]`, which
  `derive_agenda` reads). In `agenda_history`, take `n in ticked or n in ag.get("ticked", [])`. That is exact for old
  records, needs no shape guess, and stays one rule. Add a case with an old `replaced` record (no `ticked` flag)
  plus a tick record, and its adjacent negative (a PR-sourced merged step carries no mark).
- **Cause: round-2 fold line — no.** The line is from the r1 fold (`dfa3b30e6`). The r2 fold fixed the same class
  on the `every step is done` path and did not search for the class on the history path.

### CL-4 — LOW — `record_agenda` still reads the stored `hand` field directly, a second reader of the tick rule

- **Where:** `scripts/goal-tree.py:3734`:
  `| ({"ticked": True} if isinstance(s.get("hand"), dict) and s["hand"].get("ticked") else {})`.
- **Evidence:** the round 2 ruling says that after the fold "no second copy of the rule is left". This is one. It
  reads `derive_agenda`'s FRESH output, which always carries `hand` for a free step, so it agrees with
  `free_step_hand` today. No behaviour differs, and I found no other reader of the stored field:
  `grep '"hand"'` gives only `derive_agenda`, `free_step_hand`, this line, and the cases.
- **Fix:** `(free_step_hand(s) or {}).get("ticked")`, so the predicate the ruling names is the only reader.
- **Cause: round-2 fold line — no** (the r1 fold's line).

## Checks run (on this head)

| Check | Result |
|---|---|
| `goal-tree.py --self-test` | `921/921 self-test cases passed`, rc 0 (35 s). The docstring says 921 |
| `check-plan-code.py --anchors .` | `every mutation anchor resolves exactly once — 121 manifests, 9749 entries` |
| `check-fixture-variation.py` | `fixture variation OK — 3553 parameter(s) … 95 known-unvaried ratcheted, 131 exempt`. Its one ⭐ note names `check-plan-progress.py`, not this diff |
| Manifest count | `goal-tree.json` holds 900. Pin `expected_mutations.py:509` 900. 874 at `da86da277` + 26 new = 900. 6 entries re-bound |
| Growth rows | 155 + 168 + 13 s for 12 + 13 + 1 mutations at 12.9 s each (154.8 / 167.7 / 12.9): consistent |
| Hand kills (git-archive copy, each alone, named case looked for among FAIL lines) | 15 sampled, 14 KILLED: re-bound `#650 recorded wait hidden`, `#652 not started beside worktree`. New: T6 `free step ticked drops its mark`, `derived merged line carries the mark`, `unread age prints 0 min`. r1 `CL-2 live/unread date`, `CX-2 open`, `CX-2 hand-ticked`, `CX-4 --print clock`, `CL-1 frozen without ticked`, `CL-1 agenda_history drops ticked`, `CL-1 adjacent negative`, `CL-1 every-step count`. r2 `CX-1`. **SURVIVED: T6 `a free step not ticked carries no stored hand stamp`** (CL-1; also survives at `e4de6b142`) |

**Question 2 (one place):** `free_step_hand` is the one rule for STORED snapshot steps. The mark and the count both
call it. It returns a stamp only for state `free`, for a `merged` step whose detail starts `ticked by hand (` (the
wording `derive_agenda` gives only to a hand tick; `derive_thread` details never start that way), or when a stored
`hand` dict is present. A PR-merged step therefore cannot read as hand-ticked through it. The reverse does happen
outside it: CL-2 (Timeline) and CL-3 (old history). CL-4 is the one remaining direct reader.

**Thrashing check:** none of the four findings comes from a line the round 2 fold changed. The fold's own edits
(`free_step_hand`, the count line, the two re-bound mutations, the new mutation) behave as the ruling says, and all
three of its mutations were killed by their named cases here.

## Verdict

NOT CONVERGED. One HIGH: a surviving manifest mutation, which the PR's and the nightly's sweeps will report. Two
MEDIUM: hand-written status reaches the page unmarked on two paths the census missed (the Timeline, and pre-Task-6
history). One LOW. None is caused by the round 2 fold, so the bet's thrashing observation is NOT met. Under the
round cap, round 4 files anything that is not a BLOCKER. CL-1 is a gate failure the next sweep shows mechanically,
so the coordinator should fix it rather than file it.

VERDICT: NOT CONVERGED
