Reviewed head: 76c190ae37ebdcef988cc683046d0bb296e08f5b

Claude half, adversarial round 3 of the plan `docs/superpowers/plans/2026-12-22-status-followups-997-999.md`
(backlog #997, #998, #999). Mandate: refute. For each mutation I wrote out the mutant and the named case's input
and decided whether the case goes red. I re-ran the stated counts, extracted and ran the fenced matcher, and
quoted the code each claim leans on.

What held (checked, not assumed):
- **Fenced Task 8 matcher** extracted to scratch and run: rc 0, all 12 asserts pass, the three new range asserts included.
- **Counts at da86da277:** 13 first-parent subjects carry the phrase; 1005 first-parent subjects; 13 within `-n500`
  (`MERGED_DEPTH = 500`, goal-tree.py:156); newest such merge 2026-07-30. Range grep over origin/master: 15 ranges,
  none descending, none wider than 20, so the Slice C bound sentence holds. `tasks_named` over the real `-n500`
  corpus names exactly 12 tasks (3, 4, 5, 5b, 5c, 6–12); #677 and #727 name none. The wave-2 plan has 18 task headings.
  `count_steps` on the wave-2 plan: (0, 52) at 83996d9c2 and f80fc68e2, (9, 62) at da86da277.
- **Code claims:** check-inventory's error returns (:854-864) come before the single H4 stop (:880-881), and the
  status stream is stderr under `--render` (:853). `read_answered_asks` (check-ask-store.py:475) is
  `read_asks(want="answered")`. `SERVING` is `re.M`, anchored (gen-work-lines.py:90). A re-arm keeps `serving:`
  (begin-plan.py:709). `run_status` prints its line order as stated (check-plan-progress.py:587).
  `derive_agenda` returns an explicit dict (goal-tree.py:3603), so `until` must be added there, and Task 1 says so.
  `agendas()` uses `dict(rec, ...)` (:3533), so extra keys are kept.
- **Mutation kills confirmed by writing out mutant and input:** every Task 1 mutation; all 11 Task 2 mutations,
  including the round-2 needs_html kill proof (`needs_lines(snap)` at :4759 without `now`); Task 4 (multi-edit
  manifests are supported); Task 5 except CL-1 and CL-2; Task 7 except CL-3; Task 8 except CL-4; all of Task 9;
  all of Task 10.
- **Every round-2 fold line was re-checked and holds:** the matcher, Task 8 row 8, the range mutation, the
  Task 10 "BEFORE the first line" row, Task 2 row 11 and its mutation, the "Add cases 1 to N" step lines,
  Task 11 Step 2, and the range bound.

## Findings

### CL-1 — MEDIUM — Task 5's mutation "`main` ignores `read_asks`' problems → row 8" can survive

- **Location:** Task 5, mutation table, the `read_asks` problems entry. Interfaces: `main` reads BOTH `read_asks`
  and `read_answered_asks` and exits 2 on every problem.
- **Evidence:** `read_answered_asks` (check-ask-store.py:475) is `read_asks(want="answered")`. It runs the same
  `_judge_asks` over the same directory listing, so it returns the same problems: a missing directory, a bad
  name (:497), a load failure.
  - The mutant drops only `read_asks`' problem list.
  - Row 8's broken store still produces the same problem through `read_answered_asks`, so `main` still exits 2.
  - Row 8 stays green and the mutant survives.
- **Fix:** do one of these.
  - The mutant drops both problem lists (one edit per call site in a single entry).
  - Or state that `main` takes problems from `read_asks` only and ignores the duplicate list, and keep the mutation.
- **Cause:** round-2 fold line — no.

### CL-2 — MEDIUM — Task 5 row 10 ("2 outranks 1") does not fix the order of its two stops, and stop injection is unspecified

- **Location:** Task 5, the case table, row 10, and the mutation "the exit is the first stop's code". Interfaces:
  `main(argv)` with only `--root` and `--self-test`.
- **Evidence:**
  - If row 10 lists the unreadable stop (code 2) first, the mutant returns 2 and the case stays green. The plan
    does not say which stop comes first.
  - `STOPS` is a module constant, and no Interface lets `main` receive fixture stops. So it is unspecified how
    rows 1–9 and row 10 inject one stop or two.
- **Fix:**
  - Row 10 lists the fired-with-no-ask stop (code 1) FIRST.
  - Give `main` an injectable `stops` parameter (defaulting to `STOPS`) in the Interfaces block.
- **Cause:** round-2 fold line — no.

### CL-3 — MEDIUM — Task 7 row 5 may not kill "LANDS_AS loses its line anchors"

- **Location:** Task 7, the case table, row 5 ("the words `lands-as: x` inside a step line"), and its mutation.
- **Evidence:** an unanchored `LANDS_AS` still requires the `<!-- … -->` wrapper.
  - A step line that holds the bare words `lands-as: x` without a comment is rejected by the mutant too, so the
    case stays green.
  - Only a step line that holds an inline `` `<!-- lands-as: x -->` `` tells the two apart. This plan's own
    Slice C text quotes the marker inline in exactly that way.
- **Fix:** row 5's input is a step line that contains the full inline comment
  (`- [ ] mention <!-- lands-as: x --> here`), and the case asserts that it is NOT read as a declaration.
- **Cause:** round-2 fold line — no.

### CL-4 — MEDIUM — Task 8 row 14 ("PR 776 then PR 790") does not pin the order of `merged_rows`

- **Location:** Task 8, the case table, row 14 (the oldest merge naming a task wins).
- **Evidence:** `collect` builds rows in `git log` order, NEWEST first (goal-tree.py:2720-2734, `rows.append` in log
  order).
  - If the fixture lists 776 before 790 (oldest first), a "first seen wins" implementation passes row 14.
  - On real data that same implementation keeps the NEWEST merge, which is the opposite of the row's intent.
  - The mutant "last seen wins" behaves the same way with the fixture order flipped.
- **Fix:** do one of these.
  - The fixture lists rows newest first, as `collect` emits them (790, then 776).
  - Or define "oldest" by an explicit key (merge date, or the smaller PR number) and say so in Interfaces.
- **Cause:** round-2 fold line — no.

### CL-5 — MEDIUM — Tasks 1 and 2 do not name the existing exact-heading self-test cases they change

- **Location:** Task 1 and Task 2, the steps that say nothing else fails and the self-test is rc 0.
- **Evidence:** existing cases assert the old heading text exactly.
  - goal-tree.py:12615-12620 expects `"AGENDA — the current plan, set 2026-11-04 09:00 · until the reset"` from a
    snapshot with no `at`.
  - :12729 expects the exact meta `<p class="meta">the current plan · set 2026-11-04 09:00 (23 h 15 m before this
    snapshot) · w</p>`.
  - :13401 checks a substring.
  - Under Task 1/2 these inputs read `expiry NOT READ` (no `at`) or `end NOT DECLARED` (no `until`), so the cases
    must be restated.
  - The plan does not list them. An implementer meeting a red case under "nothing else FAILS" is free to loosen it,
    which weakens the case silently.
- **Fix:** list the three sites in Task 1/2 with their new expected strings. Say which keep the "current plan" form
  by giving the fixture an `until` and a snapshot `at`.
- **Cause:** round-2 fold line — no.

### CL-6 — LOW — Global Constraints still calls `_PRIMARY["status"]` "anchored on its FIRST line"

- **Location:** Global Constraints (around plan line 69).
- **Evidence:** backfill-work-lines.py:788 compiles `_PRIMARY["status"]` with `re.M`. Task 10's corrected mutation
  row already says this, so the plan now contradicts itself. Line 69 was not touched by the round-2 diff.
- **Fix:** reword it to "anchored per line (`re.M`)".
- **Cause:** round-2 fold line — no.

### CL-7 — LOW — Task 2 row 9 "follows the last group head" is ambiguous

- **Location:** Task 2, row 9 (the NEEDS YOU clause line among items).
- **Evidence:** when the open ask sits in the last group, "follows the last group head" can mean right after the
  head or after that group's items. P2 says "follows the group heads".
- **Fix:** state the exact index (for example, "the line after the last item of the last group").
- **Cause:** round-2 fold line — no.

### CL-8 — LOW — Task 1 row 4 "exactly MINUTE_FMT" is not pinned against lenient strptime

- **Location:** Task 1, row 4 (`until:` must be exactly `MINUTE_FMT`).
- **Evidence:** Python's `strptime` accepts single-digit fields, so `2026-1-5 2:00` parses. No case checks a
  round-trip (`strftime(strptime(v)) == v`), so a lenient implementation passes every row.
- **Fix:** add a row with `until: 2026-1-5 2:00` expecting a problem, and say that the check is a round-trip.
- **Cause:** round-2 fold line — no.

### CL-9 — LOW — Task 10 does not say that master's `next:` line moves to line 3

- **Location:** Task 10, row 1 (line 2 = `tasks:`).
- **Evidence:** `run_status` prints `next: …` as line 2 today (check-plan-progress.py:587). The new line goes
  between line 1 and `next:`. The plan is consistent with this, but any reader keyed to line 2 is not named.
- **Fix:** one sentence stating that `next:` becomes line 3, plus a grep for readers of that line.
- **Cause:** round-2 fold line — no.

## Verdict

Counts: 0 BLOCKER, 0 HIGH, 5 MEDIUM, 4 LOW. None of them is caused by a line the round-2 fold changed. Every
round-2 line was re-checked and holds, so the round-2 coordinator's bet stands ("no HIGH, nothing from the
round-2 lines"). This round is not thrashing.

The four MEDIUM mutation gaps are concrete: each is a mutant that a named case cannot kill as written, with a
one-line fix. CL-5 risks a silent weakening of existing cases. These are real defects in the plan's proof
obligations, so the plan is not converged. All nine are clearly specified, and under the round cap (round 4+
files unless BLOCKER) they can be folded or filed without another full round.

VERDICT: NOT CONVERGED
