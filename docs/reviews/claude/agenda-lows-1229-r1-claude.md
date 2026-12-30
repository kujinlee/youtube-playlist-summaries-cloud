Reviewed head: fac778adbd37567b2b74699f5a71c6ae768c261a

## Findings

### CL-1 — MAJOR — a replay tells the reader to record the next agenda, right under the note that it was recorded
- **Where:** `scripts/goal-tree.py`, `agenda_context`, the last two blocks (about lines 4941 to 4954). Reaches `--print`, `--page` and the owner's `/agenda`.
- **Input:** a logged snapshot whose agenda (id 1, set 2026-12-17 20:00) has every step done; the agenda log then holds agenda 1, its `replaced` record, and agenda 2 (2026-12-18 02:30). Bare `--print` and bare `--page --out <file>`, clock 2026-12-18 03:00.
- **What happens:** both exit 0 and say, one under the other:
  - `⚠ a newer agenda was recorded 2026-12-18 02:30, and this snapshot does not hold it. …`
  - `⚠ STALE — … merged after this plan was set, and no step names them; the coordinator re-records the agenda (Refresh does not clear this).`
  - `⚠ every step is done — the plan is finished. Record the next one.`
- **Why it matters:** a finished or stale plan is the usual reason to record the next agenda, so this is row 1044's own scenario. The remedy printed has already been carried out; following it replaces the new agenda. "Refresh does not clear this" is false too: a complete Refresh reads the new agenda.
- **Should happen:** over an `agenda_gap` that names a recorded agenda, no line asks for one to be recorded.
- **Evidence:** driven through `main` on a temporary root (text and page), and the replay piped through the awk filter copied from `~/.claude/scripts/agenda.sh`: all three lines pass it.
- **Fix:** in `agenda_context`, when `snap.get("agenda_gap")`, drop the remedy from both lines: end the stale line after the reasons (no `; the coordinator re-records the agenda (Refresh does not clear this)`), and end the done line at `every step is done` (keep the ticked-by-hand count). Add a case with a snapshot whose steps are all done and which is stale, over the two-agenda log, asserting that neither `Record the next one` nor `re-records` is in the text or in the page's agenda section, and a mutation for each line.

### CL-2 — MAJOR — NEEDS YOU says nothing of a newer agenda unless the snapshot's own agenda has expired
- **Where:** `scripts/goal-tree.py`, `agenda_note` (about lines 4991 to 5005): `agenda_gap` is used only in the `expired` branch. `docs/backlog.md`, row 1044, closing text.
- **Input:** the same two-agenda log, clock 2026-12-18 01:30 or 03:00, and a snapshot whose agenda is current, has no declared end, is `None`, is from before agendas, or was not read.
- **What happens:** for current, no end and none: `NEEDS YOU — nothing waits on you (…)`, and on the page `Needs you — nothing`. For the other two, the old sentence ("was not captured in this snapshot", "was NOT READ"), with no word of the newer agenda. A log that is malformed, absent or empty is not mentioned there in the same states.
- **Should happen:** the claim under review is that the text, the page and NEEDS YOU say so whenever the log holds a newer agenda, and the row says without a condition "under the heading and in NEEDS YOU says that a newer one was recorded, when, and that this snapshot does not hold it". That holds for one state only. The practical harm is small: the agenda section says it in every one of these states, and what NEEDS YOU does print is not false.
- **Evidence:** matrix run through `main`: 7 snapshot states by 7 logs by 2 clocks, text and page.
- **Fix, either one:** (a) narrow the row: "under the heading, and in NEEDS YOU when the snapshot's agenda is past its end"; the function's docstring already says NEEDS YOU speaks only of expiry. Or (b) in `agenda_note`, for every state other than `expired`, return or append the gap, with a case for the current state and a mutation. (a) is enough.

### CL-3 — MINOR — a snapshot with no agenda calls the log's agenda "newer" even when it was recorded before the snapshot
- **Where:** `scripts/goal-tree.py`, `agenda_gap`, `which = "a newer agenda" if kind == "none" or mine in held else …`; and the case "a snapshot with no agenda, one from before agendas …", which asserts it.
- **Input:** a snapshot of 2026-12-18 01:00 with `agenda: null`; a log whose only agenda was recorded 2026-12-17 20:00.
- **What happens:** `AGENDA — none recorded when this snapshot was taken`, then `⚠ a newer agenda was recorded 2026-12-17 20:00, …`: an agenda five hours older than the snapshot, so the two lines contradict each other. The docstring says `newer` is said only where the log shows it.
- **When:** only if the log was missing or empty at the snapshot and an older one was put back, or the clock was moved. Rare.
- **Evidence:** the matrix, pairs "none" with "same" and "none" with "ticked since".
- **Fix:** say `the newest agenda` for `kind == "none"` as well (`if mine in held`), and change the expected text in the two cases. Or give the case an agenda recorded after 01:00 and state the bound in the docstring.

## Held
- `--self-test`: exit 0, 1137 of 1137. `check-plan-code.py --anchors .`: exit 0, 126 manifests, every anchor found once.
- The matrix, 98 pairs: every print and page exited 0. Beyond CL-1 to CL-3 I found no false statement about the agenda, and "no current agenda" was not said over a gap.
- Compared with the script at `6f225e0b8` on the same 98 pairs: the agenda and NEEDS YOU lines are identical when the snapshot holds the newest agenda, when it was ticked since, and when neither holds one.
- The note never reached the disk: the snapshot log was byte-identical after every replay.
- A run that derives (`--snapshot`, `--agenda`, with or without a hole) speaks from its own reading. READ in the code, not run: `render_page`'s `head` and `--print`'s `shown` take `live`, which carries no note. `--record-agenda X --print` derives no snapshot, so it does get the note. Removing `live is None and` turns no case red; I found no output it changes.
- The log as a folder, and an `at` holding markup and a line break: said, on one line; the markup is escaped on the page.
- `/agenda`: its filter keeps the words of the warning, without the two leading spaces and after a blank line.
- By hand, in a scratch copy: the warning removed under the page's "not captured" heading (no mutation covers it) and "current as of" restored over a gap each turned red the case that names it (1135 of 1137).
- `--record-agenda` with `~/`, relative, absolute, a name starting with `~` in the current folder, an unknown `~user`, `~root`, and no HOME: read from the right place, or CANNOT RUN with exit 2 and nothing recorded. `--landed` with `~/` and relative: read, printed as given. `--out` already used `home_path`; I found no other path option.
- The growth row's figure is right (15 x 12.9 = 193.5 s).

## Not checked
- The manifest's own mutations were read, not run, except the "current as of" one.
- `regen-pages.py` and `/agenda` were not run end to end, because both write the served page.
- `check-stalled-work.py` (`agenda_facts`) also reads the newest logged snapshot and can report a stale agenda that was already replaced. Read, not run; it predates this change, and row 1044 names only `--print` and `--page`.

VERDICT: NOT CONVERGED
