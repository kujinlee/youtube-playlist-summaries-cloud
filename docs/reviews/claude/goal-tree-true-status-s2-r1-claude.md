Reviewed head: 329e1fbb5e73baa2a0bb36949c1f909d06ad493e

# goal-tree true status S2, Task 6, round 1: Claude half

Subject: `git diff da86da277..HEAD` (scripts/goal-tree.py, scripts/mutations/goal-tree.json,
scripts/mutations/expected_mutations.py, scripts/sweep-growth.jsonl). Plan: Task 6 of
`docs/superpowers/plans/2026-12-18-goal-tree-true-status.md`. Backlog #1000's *Fails if*: any rendered line from a
hand-written source lacks the NOT VERIFIED mark.

## What was run (all at the reviewed head)

| Check | Result |
|---|---|
| `python3 scripts/goal-tree.py --self-test` | `910/910 self-test cases passed`, rc 0 |
| `python3 scripts/check-plan-code.py --anchors .` | `every mutation anchor resolves exactly once — 121 manifests, 9735 entries`, rc 0 |
| The 12 new T6 manifest entries, applied one at a time to a `git archive HEAD` copy (not this worktree), running `_cases_1000_t6` against each | 12 of 12 KILLED by every case their `expect` names; baseline 0 failures |
| The 2 re-bound entries (recap drop, backlog #650 recorded-wait hidden) | same intent, anchor moved to the changed line only |
| Re-worded expectations in existing cases (the `(declared)` → `(declared · NOT VERIFIED)` swaps, the recap prefix match) | read one by one; none changed what the case claims. The recap case now matches a prefix (`<p class="recap">{recap} · `), still asserting the sentence is shown |

My own census of what goal-tree prints, independent of the new PROVENANCE table: tree leaves (state, detail, thread
wait, ledger wait and `until`, expired waits), the plans block, the agenda (PRIORITY, done-open flags, head, `changes
if`, `now:`, focus, age, stale, steps, earlier-agenda history), NEEDS YOU (backlog rows, documents, asks, ledger
WAITS-ON-OWNER through `done_note`), Running now and Owed on the page (`_owed_html`, `_held_html`), and the page
legend. Two hand-written status claims reach the output unmarked (CL-1, CL-2).

## Findings

### CL-1 (MEDIUM): a free step ticked by hand is frozen as `merged` in the agenda history, then shown as ✅ and counted as done with no mark

- `scripts/goal-tree.py:3651`: `derive_agenda` gives a ticked free step `state="merged"`.
- `scripts/goal-tree.py:3714`: `record_agenda` freezes `derive_agenda(prev, …)["steps"]` states into the `replaced`
  record. So a hand tick is stored as `{"n": k, "state": "merged"}`, with nothing to tell it apart from a merged PR.
- `scripts/goal-tree.py:4241` `history_line`: `{done}/{len} done by then` counts `state == "merged"`. That line is
  printed in `--print` (`_agenda_body_lines`) and as the page's collapsed summary.
- `scripts/goal-tree.py:5049`: the page's expanded history draws each step as `{n}. ✅ {text}`, with no detail and no
  mark.
- `scripts/goal-tree.py:889`: PROVENANCE classes `"agenda history"` as `derived`. Only part of it is derived. A hand
  tick in the current agenda carries `NOT VERIFIED — ticked by hand <age> ago`, and the same tick loses it the moment
  the agenda is replaced.
- Same class, lower weight: `agenda_context` prints `⚠ every step is done — the plan is finished` when every step is
  done (`:4153`). That counts hand ticks the same way, without a mark.
- **Fix:** freeze a ticked free step as its own state (for example `ticked`, or keep `FREE` plus a `hand` flag in the
  frozen record). Have `history_line` say `N done by then (k of them ticked by hand · NOT VERIFIED)`, and have the
  expanded history draw the step's tick mark. Add `agenda history (hand ticks)` as a `hand` kind to PROVENANCE and to
  the case's literal. An old `replaced` record cannot be told apart, so it stays a stated bound.

### CL-2 (MEDIUM): an Owed item whose only recorded wait is a `--until` date renders `waits for: until 11-20` with no mark

- `scripts/goal-tree.py:1322`: the tag is appended only `if recorded`. `live_until` (hand-written `--until` dates) is
  joined after it, and is untagged when `recorded` is empty. Measured at the head:
  - `owed_reason({"until": [{"date": "2026-11-20", "waits": None}]}, "2026-11-10 10:00")` → `('until 11-20', None, False)`
  - with `"waits": "the vendor"` inside the until entry → `('until 11-20', None, False)`
  - with a recorded wait as well → `('the owner (declared · NOT VERIFIED); until 11-20', …)`. Here the date sits after
    the tag, outside the region it marks.
- The leaf renders the same entry as `· until 11-20 (ledger entry X · declared · NOT VERIFIED)` (`derive_thread`,
  `said` branch). PROVENANCE's own comment on `"ledger wait"` says `(and its --until dates)`. So one hand-written
  source is marked in the tree and unmarked in the page's Owed list. This is the builder's choice of "tag once after
  the list", and it misses the until-only shape.
- **Fix:** tag the joined hand part (recorded waits and live untils) once, whenever either is non-empty, before the
  derived prerequisites. Update the existing case at `:7940`, which asserts the bare `until 11-20`. Add a row-1 kind
  (or a row-1 fixture entry) with an until-only Owed entry.

### CL-3 (LOW): row 2 (no derived line carries the mark) checks one derived kind in one form

- `scripts/goal-tree.py:7516`: the adjacent negative reads only the merged leaf, through `tree_lines`. The plan's row 2
  says "no `derived` line holds the mark" over the same snapshot, in text and HTML.
- An over-mark on any other derived line would pass every case. Examples: `DECLARED_TAG` appended to an open-PR
  detail, to a NEEDS YOU backlog row, or to the page's merged leaf. Only one manifest entry (merged-leaf over-mark)
  witnesses row 2.
- **Fix:** in row 2, also assert that the open PR leaf (add one to the fixture) and the `backlog #12` leaf's own state
  clause carry no mark, in `render_text` and `render_page` both.

### Builder's choices, judged

| Choice | Verdict |
|---|---|
| Tag stored in the leaf's `detail` | Allowed by row 7 / Step 6. Consequence: logged snapshots from before S2 replay unmarked, recorded as the bound and pinned by row 7. Accepted |
| Owed list tags recorded waits once after the list | Accepted, except the until-only shape (CL-2) |
| A ledger entry's "wait date passed" clause unmarked | Accepted: the claim (the date has passed) is checked against the clock, and `not started` is read from the checkouts. The thread's own expired wait keeps its tag |
| Free steps store a `hand` time, ticks `ticked_at` | Accepted. Ages are taken from the agenda record and the tick record, not the snapshot (rows 4 and 5 prove two distinct inputs in one case). The age is measured to the snapshot's `at`, not page-view time. This is consistent with the rest of the tree |
| Ages via `age_text` in days | Accepted; row 6 pins `age NOT READ` for both helpers |
| A goal node's `state:` mapped to its `done:` | Accepted: `done_open_line` is the only place a node's done word reaches the output (grep of `done_open`) |

## Verdict

The mark is present and mutation-witnessed on every kind the table names. Self-test and anchors are green, and all
12 new mutations are killed by their named cases. Two hand-written status claims still reach the output with no
mark: hand ticks inside the agenda history (CL-1), and until-only Owed waits (CL-2). Both are instances of the
row's own *Fails if*. Row 2's negative is narrow (CL-3).

VERDICT: NOT CONVERGED
