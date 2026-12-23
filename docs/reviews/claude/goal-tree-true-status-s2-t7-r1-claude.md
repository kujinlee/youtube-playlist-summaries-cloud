Reviewed head: 241793268902f504a705deb825064cd51d47ffa7

# Goal-tree true status S2, Task 7: Claude review, round 1

Scope: `git diff 28fb4df76 HEAD`: `scripts/goal-tree.py`, `scripts/mutations/goal-tree.json`,
`scripts/mutations/expected_mutations.py`, `scripts/sweep-growth.jsonl`. The plan is Task 7 of
`docs/superpowers/plans/2026-12-18-goal-tree-true-status.md`. Stance: try to refute the work.

## What I ran (each result is the command's output, not a recollection)

- `python3 scripts/goal-tree.py --self-test` at HEAD printed **946/946 self-test cases passed**, rc 0, in 40 s.
- A scratch probe imports goal-tree.py and builds the same world as `_cases_1000_t7` (that world is
  copied, not imported). It drove all 11 `collect` marks one at a time and printed `render_text` and the
  page for each: `/Users/kujinlee/.claude-tmp/claude-501/s/642214957085/scratchpad/t7r1/probe.py`. It
  also drove one combination (the ledger, gh and the checkouts unread together).
- Row 3, new-shape injection: `/Users/kujinlee/.claude-tmp/claude-501/s/642214957085/scratchpad/t7r1/shapes.py`
  works on a `git archive HEAD` copy. It inserts one shape after the `src["fates"], src["fates_error"] = None, None`
  line of `collect` and runs only the row 3 case. Three controls went RED as they should
  (`errors["newkey"]=`, `errors.update(...)`, `src["newsrc_error"]=`).
- Mutations: `/Users/kujinlee/.claude-tmp/claude-501/s/642214957085/scratchpad/t7r1/mut.py` runs on the
  git-archive copy. It applies one manifest entry, runs the full `--self-test` on a sibling file and matches
  `[FAIL]` lines against `expect`. Control (no edit): 946/946. **I killed all 15 Task 7 entries by hand,
  each by the case its `expect` names:** the 10 new ones (indices 905–914) and the 5 re-bound ones (265,
  608, 755, 863, 864). I did not use `--allow-long-local` or the full `--mutate`.
- Counts: the manifest holds 915 entries and `EXPECTED_MUTATIONS["scripts/goal-tree.py"]` is 915. The
  docstring says 946 cases, which matches the run. `check-sweep-growth.py --base 28fb4df76` printed: growth 129.0 s,
  allowance 129 s, **OK**. `check-plan-code.py --anchors .` printed: every anchor resolves exactly once,
  9764 entries.

Per-mark sweep, one source unread at a time: every pair the literal lists says NOT READ or CANNOT RUN,
with the reason, in text and on the page. Pairs the literal should also hold, or that hold only
partly, are listed below.

## Findings

### CL-1: MEDIUM. Row 3's identity walk lets several assignment shapes through, including a loop variable resolved from the wrong loop

`scripts/goal-tree.py:7658-7695` (`_cases_1000_t7`, row 3). The plan says "any OTHER key shape FAILS the
case by name rather than being skipped". I inserted each shape below into `collect` on a copy and ran row 3.
**Every one left row 3 green:**

| Injected into `collect` | Row 3 |
|---|---|
| `_ks = ("newkey",)` then `for key in _ks: errors[key] = "x"` | GREEN. `loop` is keyed by NAME across the whole function, so `key` resolves to the backlog loop's `{"backlog"}` and the new key is never seen |
| `errors \|= {"newkey": "x"}` | GREEN. An AugAssign whose target is a `Name` is skipped |
| `src["errors"].update(newkey="x")` | GREEN. The Call check only matches a receiver that is the bare `Name` `errors` |
| `_e = errors; _e["newkey"] = "x"` | GREEN. An alias is not followed |
| `src.update(newsrc_error=None)`, `src.update({...})`, `src.setdefault("newsrc_error", None)` | GREEN. A src key gets no Call check |
| `src = dict(src, newsrc_error=None)` | GREEN |

Controls `errors["newkey"] = "x"`, `errors.update(newkey="x")` and `src["newsrc_error"] = None` all went
RED. The first row of the table is the worst case, because it is the documented mechanism (the loop variable
`key`) quietly resolving to the wrong set. Today `collect` uses none of these shapes (an AST scan found no
`src.update`/`setdefault` call and no write to `errors` outside `collect`), so nothing is silent at HEAD. But
a new unread mark written in one of these shapes would leave the section silent, and row 3 exists to catch
exactly that. **Fix:** resolve a loop variable from the `For` node that encloses the assignment (walk the
parents), and FAIL by name when that node's iterable is not a literal. Report any `Call` whose receiver is
`errors`, `src` or `src["errors"]`, other than a read-only `get`. Report any `AugAssign` on `errors` or `src`,
and any `Assign` whose value is the bare `Name` `errors` or `src` (an alias), or that rebinds `src`. Add one
injected-shape case: a copy of `collect`'s source with one shape inserted must turn the comparison red.

### CL-2: MEDIUM. With two or more sources of Now unread, the recap keeps only the last warning and drops the ledger's

`scripts/goal-tree.py:4076-4077` (`agenda_recap`). When `items` is empty, every pass of the loop rebuilds
`head` from the literal `"No declared work is running or owed"`. Each pass therefore throws away the warning
the previous pass added, and also the checkouts' CANNOT RUN added by the branch above the loop. Probe with
the ledger, gh and the checkouts all unread. The page's recap reads, verbatim:

> `No declared work is running or owed (⚠ NOT READ — the open PRs: PRS GONE — an open PR cannot be seen); …`

The line does not mention the ledger, even though the ledger is the source of "declared work". It also
drops the checkouts' CANNOT RUN. Running now and Owed below it still say both, but the recap states that
nothing is declared while the ledger was not read. That is the plan's FAILS IF in the line the owner reads
first. Row 1 drives one source at a time, so it cannot see this. **Fix:** compute the base once
(`head if items else "No declared work is running or owed"`), then append EVERY warning: the checkouts'
warning and each `sources_unread` line. Add a case with the ledger and gh both unread that asserts the recap
holds both reasons.

### CL-3: MEDIUM. Owed's ledger NOT READ line is pinned by no case; deleting it leaves the whole suite green

`scripts/goal-tree.py:5126`. Task 7 added `⚠ NOT READ — the in-flight ledger: … — owed work cannot be seen`
to the page's Owed list. Probe mutation: replace that `<li>` with `''`. The Owed list then renders EMPTY
while the ledger is unread, with no `nothing owed`, which is the silent section this task exists to remove.
Result: **946/946 passed**, rc 0. The cause is that `section()` (`:7611`) probes the page's "agenda Now" as
ONE joined span from `Agenda` to `Focus` (`between`, `:7599`). `says()` is satisfied by any NOT READ anywhere
in that span, here the copy under Running now, so a sub-list that goes empty is invisible. (The same joining
hides the recap.) The builder treated "the ledger unread marks Owed" as an open decision. The behaviour is
right, but nothing guards it. **Fix:** give the page's Owed its own probe (`between(us, "Owed", ("Focus",))`),
list it in `UNREAD_AUDIT`'s ledger row, and add the manifest entry above, which goes red via that row 1 case.

### CL-4: MEDIUM. With the ledger unread, the row thread a ledger entry works on reads `⬜ queued`, with no NOT READ

The ledger feeds a thread's in-flight state, a section the literal should hold. Probe, ledger read:

> `└─ ⏳ backlog #12 · split it — no PR names it yet · in flight: build the split · replay-3: …`

Ledger unread, text and page alike:

> `└─ ⬜ queued · backlog #12 · split it — no PR names it yet`

`queued` is a definite claim that nobody is working on the thread, made from a ledger that was not read. That is
the "reads none" case of the FAILS IF. The literal's ledger row lists only the two in-flight groups, Now and
NEEDS YOU. The plan's table says the same, so the plan is silent here, not the build. **Fix:** a thread that is
not `merged`/`closed`, whose state would come from the ledger, says `NOT READ — ledger: <why>` instead of
`queued`, or carries it beside `queued`. Add `"row thread lines"` (and the PR thread lines whose state can be
`queued`) to the ledger row of `UNREAD_AUDIT`, so row 1 drives it.

### CL-5: LOW. A done-when ref unread through `merged` or `branch_rows_error` says NOT READ but gives no reason

`scripts/goal-tree.py:806-808` (`eval_done_when`). The reason is appended only for a `backlog #` ref under
`fates_error`. Probes:
- `merged` unread: the parked entry reads `done-when NOT READ (PR #442 state not read)`.
- `branch_rows_error` unread: `done-when NOT READ (backlog #12 state not read)`, in IN FLIGHT, in Owed and on
  the now: line.

Neither carries its source's reason. The footer `⚠ CANNOT RUN — merged: …` does carry it, so the gap is
small. The literal does not list done-when for those two marks. **Fix:** append `src["errors"]["merged"]` (or
`gh`) for a PR ref, and `branch_rows_error` for a backlog ref whose row lives only on a branch. Add
`"done-when"` to those literal rows.

### CL-6: LOW. An unreadable agenda log crashes `main` with a traceback instead of saying NOT READ on the agenda block

`scripts/goal-tree.py:3643-3645` (`read_agenda_log`), and its call in `main`, which is guarded only by
`except Malformed` (around `:5896-5901`). Measured on files:
- a non-UTF-8 log raises `UnicodeDecodeError`;
- a directory at the path raises `IsADirectoryError`.

Both escape `main`'s `except Malformed` / `except TreeUnreadable`, so no snapshot is logged and no page is
written. The comment above that `try` promises the agenda log "never takes the snapshot down with it". This is
loud, not silent, so the FAILS IF is not met (the builder's open decision). But row 5's literal row is
"the agenda log unread", and these are the commonest ways for it to be unread. **Fix:** inside
`read_agenda_log`, turn `OSError` and `UnicodeDecodeError` into `Malformed(f"{path.name} NOT READ (…)")`.
Row 5's path then covers them. Add one case with a non-UTF-8 log.

### CL-7: LOW. The PLANS block heading says `— 0` while the plans were not read

`scripts/goal-tree.py:4630`. Probe, plans unread:

> `PLANS NOT TICKED CLOSED — 0, from every checkout's .claude/plans/ …`
> `└─ ⚠ NOT READ — XPLANS WENT AWAY`

The row underneath tells the truth, but the heading's `— 0` is a count of none drawn from a source that was not
read. **Fix:** print `— NOT READ` in place of the count when `unread_why(snap, "plans")` is set.

### On the builder's open decisions

- **The header is on the page only.** Fine. `render_text` has no header line (probed), so there is nothing to
  mark in `--print`. Task 8's `behind_line` is the text form's master line.
- **A different row-2 mutation** (entry 914: `needs_not_read` emptied when `errors["ledger"]` is set). Fine. It
  is the plan's "NEEDS YOU prints the all-clear when the ledger is unread". Row 2 sets the asks unread too, so a
  narrower mutation that drops only the ledger would leave the asks' NOT READ standing and survive row 2. Killed
  by row 2, and by three older cases.
- **Ledger unread also marks Owed and the recap.** The behaviour is correct. Owed is unguarded (CL-3), and the
  recap overwrites earlier warnings (CL-2).
- **An agenda-log `OSError` in `main` is uncaught.** A defect, but LOW (CL-6).

### Checked and refuted (no finding)

- `documents` unread prints `waiting until picked: nothing`. That is correct: `documents` feeds only the
  `blocking` group (`goal-tree.py:4815`), and `blocking now` carries `— and NOT READ`.
- `unread_why`'s prefix match: `asks: ` cannot match an `answered asks: …` line, because the comparison is
  `startswith`.
- `master_head` with the fetch failed: `collect` leaves `head` as `None` whenever `errors["merged"]` is set, so
  no stale sha is shown beside it.
- All 15 Task 7 mutations were killed by their named cases (see above). The 129 s growth row matches the
  checker. Anchors resolve.

## Verdict

None of the 11 marks, unread alone, leaves a listed section silent, and the counts, mutations and growth
row all hold. Four MEDIUM findings remain:
- a hole in the identity walk (CL-1);
- recap warnings overwritten when two sources are unread (CL-2);
- a Task 7 fix that no case guards, demonstrated by a surviving mutant (CL-3);
- a ledger-fed thread state that reads `queued` when unread (CL-4).

Three LOW findings (CL-5 to CL-7) can be filed.

VERDICT: NOT CONVERGED
