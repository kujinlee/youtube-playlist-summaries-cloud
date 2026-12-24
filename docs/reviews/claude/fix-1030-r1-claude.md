Reviewed head: b617dced37dedeb223ac6afaf004eeb9e52ec9cc

# Backlog #1030 and #1032, review round 1, Claude half

Subject: `git diff b4bcc9bba HEAD -- scripts/`. Everything was run on a scratch copy of the needed files, with a
temporary HOME and stand-ins for `git` and `gh`. The self-test ran on that copy: 1088 of 1088 passed.

No BLOCKER and no MAJOR. Five MINOR findings. CL-1 is new page behaviour made by this diff, so the verdict is NOT
CONVERGED.

## Findings

### CL-1 — MINOR — on an incomplete run the page can give one goal two numbers
- **Where:** `scripts/goal-tree.py`, `render_page` (`head`, and `tree`, which takes only `agenda` from `head`).
- **Predates the diff:** no. At b4bcc9bba the same input gives one number.
- **Input:** log a snapshot with one goal `g`, whose first request is 2026-02-01, and an agenda step on it. Then add a
  goal `older` whose first request is 2026-01-01 to `docs/goal-threads.md`. Then run `--snapshot --page` with
  `git fetch` failing.
- **What happens:** the agenda section says `GOAL 2 · g`. The tree below it says `GOAL 1 · g`. `goal_numbers` ranks
  goals by first request, so the live reading and the logged one number them differently.
- **What should happen:** one number for one goal on one page, or a sentence that says the numbers may differ. The new
  comment in `render_page` allows only for a step that reads CANNOT RUN over a leaf that keeps its state.
- **Evidence:** the same probe on both versions. HEAD: agenda `GOAL 2 · g`, tree `GOAL 1`. b4bcc9bba: `GOAL 1` in both.
- **Bound:** it needs an incomplete run and a goal that was added early in the order, or deleted, since the last logged
  snapshot. The goal's name is right in both places.

### CL-2 — MINOR — the exit codes of `--agenda` are written nowhere, and exit 1 has two meanings
- **Where:** `main`, the `--agenda` help text; the module docstring.
- **Predates the diff:** no.
- **Input:** `--help`; then `--agenda` over (a) an agenda log that is a directory, (b) a malformed threads file.
- **What happens:** the help gives no exit code (`--landed` does give its own). Both (a) and (b) exit 1. In (a) an
  `AGENDA — NOT READ` line is printed. In (b) no agenda line is printed, only `MALFORMED — …`.
- **What should happen:** the help says what 0, 1 and 2 mean. A script is due to use this mode, so it needs them.
- **Evidence:** measured. 0: reading whole, also with an EXPIRED agenda or none recorded. 1: agenda log unreadable, or
  threads file malformed. 2: a hole in the reading, a missing threads file, a missing `features.md`, not a git
  repository, or another mode beside it.

### CL-3 — MINOR — with a hole and a malformed agenda log together, the hole is not named first
- **Where:** `main`, the `--agenda` branch.
- **Predates the diff:** no.
- **Input:** a torn agenda log and a failing `git fetch`, then `--agenda`.
- **What happens:** the first line is `MALFORMED — …`. `CANNOT RUN — this reading is INCOMPLETE` is second. The exit
  code is 2. The case is named "exits 2, names the hole first", but it tests a hole alone.
- **What should happen:** the hole first, or a case name limited to a hole alone. Nothing is hidden: both lines print.
- **Evidence:** probe output. Also, replacing `return 2 if hole else rc` with `return rc or (2 if hole else 0)` keeps
  the suite green, so no case fixes which code wins.

### CL-4 — MINOR — two docstrings no longer say all that is true
- **Where:** `behind_line` and `needs_lines`.
- **Predates the diff:** no. The text is old; this diff made it incomplete.
- **What happens:** `behind_line` calls itself "The --print line" that `main` prints "immediately before the tree".
  `--agenda` now prints it too, with no tree. `needs_lines` says it reports an agenda past its end. It now also reports
  an agenda, or an expiry, that was NOT READ.
- **What should happen:** each names the new use.
- **Evidence:** read at HEAD, and the new behaviour of each seen in output.

### CL-5 — MINOR — three `--agenda` behaviours have no case that fails without them
- **Where:** the self-test cases for backlog #1032, and `agenda_view_lines`.
- **Predates the diff:** no.
- **What happens:** each of these edits leaves the suite fully green:
  1. `dict(snap, agenda_history=[]) if hist else snap` becomes `dict(snap, agenda_history=[])`. An unreadable list of
     earlier agendas is then hidden. The docstring says it is "left to `agenda_lines`, which says NOT READ".
  2. The missing-threads-file refusal is skipped for `--agenda`.
  3. The PRIORITY order is not read for `--agenda`. I did not find an agenda line that this changes, so this one may
     be harmless.
- **What should happen:** a case for 1, which guards a NOT READ sentence, and a case for 2.
- **Evidence:** each edit was run through the whole self-test: exit 0, no failure.

## Held

- **Claim 1.** I found no input where NEEDS YOU and the agenda speak from different readings. Tried: `gh` down after
  the agenda ended, `git fetch` failing, a newer agenda than the logged one, a torn agenda log, a bare `--page` over an
  older snapshot. A torn last line in the snapshot log exits 1 and writes no page. The case of no logged snapshot was
  read, not run.
- **Both clocks agree.** NEEDS YOU is judged at the minute and the agenda at the second of one clock reading. An end is
  a whole minute, so they cannot disagree. By reading.
- **Claim 2.** Every unread source I tried was named. None became "nothing" or an empty agenda.
- **Claim 3.** The self-test shows `--agenda` changes no file, prints the same over a torn snapshot log, and refuses
  the other modes. Its heading is the one `--print` gives. `--out` beside it is ignored without a word.
- **Claim 4.** A text search of `scripts/`, the hooks and the commands found one outside caller of a changed renderer:
  `check-page-types.py`, which calls `needs_html` and `agenda_html` for the section's class. The class did not change.
- **Claim 5.** All 18 new mutations turn the case they name red, and the printed values I read fit the stated reason.
  17 turn exactly one case red. The `--landed` one had a second red, `backlog #862 Phase 6`, a timing case. The
  machine's load was over 200 then, and that mutation does not touch the code it times. I take it as load; I did not
  re-run it alone. Six older mutations re-bound to `head` or `tree` still turn their named case red.
- **Two edits of my own were caught:** using the live reading only when it is complete, and judging `--agenda` by the
  clock from before the fetch.
- **A threads file that is not UTF-8** ends `--agenda` in a `UnicodeDecodeError` traceback. `--snapshot` does the same
  at b4bcc9bba, so this predates the diff. It is loud, and not counted as a finding.

## Not checked

- Nothing was run against the real repository's logs, the real `gh`, or the network.
- The page was read as HTML text, not looked at in a browser.
- `check-plan-code.py --mutate`, the other `scripts/` self-tests, and the PR-only gates were not run. For
  `check-page-types.py` and `check-fixture-variation.py` I read only the lines that name these functions.
- `~/.claude/scripts/agenda.sh`, outside the repository, was read and not run.
- Two runs at the same time were not tried.

VERDICT: NOT CONVERGED
