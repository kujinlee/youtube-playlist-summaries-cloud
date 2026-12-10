Reviewed head: 24fdd71bd2e9078123cd6eb63248c5765db107fa

# goal-tree-needs-lows — round 3, Claude half

Subject: `git diff origin/master HEAD` (backlog #900, #903, #904, #907, and the bound for backlog #901).
Result: one MEDIUM, which is on master already and was not caused by this branch, and two LOWs. The branch's four claims hold as worded. The verdict is NOT CONVERGED only because the MEDIUM meets the three BLOCKER tests in `docs/review-method.md`.

## Findings

### CL3-M1 — a specs or plans directory that cannot be listed reads as "nothing waits on you"

- Severity: MEDIUM. BLOCKER: yes, by the three tests as written (input run, false all-clear, local fix). It needs an unusual file permission, so it is not graded HIGH.
- Caused by this branch: **no**. `origin/master`'s `goal-tree.py` gives the same output. Caused by an earlier round's fix: no.
- Where: `scripts/goal-tree.py`, `needs_from_documents`, which trusts `living_documents` (`scripts/check-goal-status.py:155-158`). That function skips a path that is not a directory, and `Path.glob` returns nothing for a directory it may not list. Its docstring says it "RAISES on an unreadable tree"; that is true for a file, not for a directory.
- Input run: a fixture tree with one spec whose Status is `🟠 needs-you — x`. Readable, it is listed under "blocking now: 1". Then `chmod 000` (and, separately, `100`) on `docs/superpowers/specs`, and `chmod 000` on `docs/superpowers`.
- Observed, each time: `NEEDS YOU — nothing waits on you (ask files, the in-flight ledger, the backlog and the specs' and plans' Status lines were all read)`, the quiet "Needs you — nothing" on the page, and an empty `cannot`, so nothing stops the snapshot being logged. A dangling link at that path does the same.
- Control: `chmod 000` on the spec FILE, on `docs/asks`, on an ask file, on the backlog or on the ledger each says NOT READ.
- Fix: in `needs_from_documents`, list each existing `docs/<sub>` of `cgs.SUBDIRS` with `os.listdir` inside the `try`, and catch `OSError` beside `ValueError`. A missing directory stays "no documents", which existing fixtures rely on. I ran this on the scratch copy: the unreadable directories and the dangling link became NOT READ, the missing directory did not change, and the self-test stayed at 773/773. It needs a case and a mutation.
- If the coordinator prefers to keep this branch to its own rows, this is a candidate for its own backlog row. I found no existing row for it.

### CL3-L1 — an ask file only the second read found unreadable leaves the all-clear standing, under a line that states the wrong consequence

- Severity: LOW. BLOCKER: no. The failure is still named directly under the all-clear, the snapshot is not logged, and the file must arrive between two back-to-back reads.
- Caused by this branch: yes (the new route for backlog #903). Caused by an earlier round's fix: no.
- Where: `scripts/goal-tree.py:2552-2556` and `mark_lines`.
- Input run: the real ask readers, with a file renamed into `docs/asks/` after the open read and before the answered read. I used an open ask with mode 000, then an empty file. Three runs each, same result.
- Observed at this head: `nothing waits on you (ask files, … were all read)`, then `⚠ the answered-ask mark NOT READ — a row an ask already answered may still be listed as waiting: docs/asks/2026-12-10-new.md: could not be opened`. At the base: both groups NOT READ. The real consequence is that an OPEN ask may be missing, which the line does not say, and "ask files were all read" is contradicted by the line below it.
- Why it is only LOW: a readable ask arriving in the same gap is missed with no line at all, at the base too, and the next run lists it. The list is correct as of the open read.
- Fix: send file problems that only the answered read returned to `errors["asks"]`, as backlog #903's own text proposed, and keep the separate line for a read that raised or timed out, which is what backlog #900 is about. Or word the line for both consequences.

### CL3-L2 — no case fails when the mark line is drawn on the page without escaping

- Severity: LOW. BLOCKER: no. Caused by this branch: yes. Caused by an earlier round's fix: no.
- Where: `scripts/goal-tree.py:3931`, and the `_unread6` helper in the backlog #900 cases.
- Run: replacing `{html.escape(ln)}` with `{ln}` in that line left the self-test at 773/773. The fixture's message holds no character that escaping changes. The code itself is right: `needs_mark_not_read: "<img src=x>"` is drawn as `&lt;img src=x&gt;`.
- Fix: put a `<` in the fixture's error message.

## The claims

- **Backlog #900 holds.** Run with the answered read returning None, `([], None)`, `(None, [])` and a malformed ask, and raising `SystemExit` in its thread: each gives the separate line and leaves both groups known. The open read raising, returning None, hanging or dying with `SystemExit` gives NOT READ in both groups.
- **Backlog #903 holds as closed.** CL3-L1 is about where the problem is shown, not whether it is.
- **Backlog #904 holds.** Ten values, including `True`, `False` and `1.5`, written to a log and read back through `read_log` and `resolve_snapshot`. Only `[]` gives an all-clear, and only `[]` gives new or cleared lines.
- **Backlog #907 holds.** U+2028, U+2029, U+0085, vertical tab, form feed and U+001C do not end a line in the Status re-read or the heading. CR and CRLF do.
- **The closures** of backlog #900, #903, #904 and #907 say what the code does, and backlog #901 correctly stays open.
- **The new cases can fail.** `known` with `or` for `and`, and `needs_state` reading the raw value, each turned the expected case red. CL3-L2 is the exception found.

## X2-L1, declined in round 2: the reason holds

The log has 566 snapshots. 565 hold a list and one, the first (2026-10-28 03:50), has no `needs` key. Round 1's base comparison predates its own fold, so I ran it again at this head. NEEDS YOU is the same for every snapshot. The timeline differs at one, the second, which no longer reports 17 items as "needs you, new". Nothing was known about them before that snapshot, so the old lines were not supported.

## Note, not a finding

The decision-log row for this subject says it stopped at round 2 (`rounds_at_termination: 2`). This round makes that out of date.

## Commands run

- `python3 scripts/goal-tree.py --self-test` in the worktree: exit 0, 773/773.
- Scratch `probe.py`: failed, hung and malformed reads, permissions, line separators, log round trip, escaping. Exit 0.
- Scratch `probe2.py`, at this head, at `origin/master`'s `goal-tree.py`, and with the CL3-M1 fix: directory failures. Exit 0. Its first case, the late ask, was not deterministic because another reader could open the file before its mode changed; that case is not used.
- Scratch `probe3.py`: the late ask, arriving by rename. Three runs at this head and one at the base.
- Scratch `log.py`: base against head over the 566 logged snapshots, read only. Exit 0.
- Scratch `mut.py`, on one copy of `scripts` and the files the suite reads: control 773/773; four hand mutations, two caught, one survivor reported as CL3-L2, and one survivor that only changes which wording an empty list gets and is not a defect; the CL3-M1 fix, 773/773. Two earlier control runs were void because the copy lacked files the suite reads.

Not covered: the served page in a browser, a live `gh` read, `goal-tree.py --snapshot` (the brief forbids it), `regen-pages.py --self-test` (only a comment changed there), and the mutation manifest, which round 1 ran for its 15 entries and round 2 for the fold's.

VERDICT: NOT CONVERGED
