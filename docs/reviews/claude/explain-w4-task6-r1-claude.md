Reviewed head: 47b439059be6fcb9529d338e2786dbaf2e119282

Change read: `git diff 212a57b56..HEAD`, six files. "OLD" and "NEW" below are `scripts/backlog_vocab.py` before and
after the change, each run in one scratch project (the shipped scripts, the template backlog, no record file).

## Findings

### CL-1 (MINOR) The remedy the goal tree prints for an answered row does not work in a new project

- **Place:** `scripts/goal-tree.py:5546` and `:5764` (text and page), reached now through `needs_owner` (`:2302`).
- **Claim:** for a listed row that an ask has answered, the tree says `if so, write NEEDS-OWNER answered`.
- **True instead:** with no pending row, `needs_owner` reads only the status word, so writing that text changes
  nothing. Scratch project, ask file with `decision: backlog #3` and an answer, `goal-tree.py --snapshot --print`:
  - NEW, row 3 `needs-you`: listed, with `answered in 2026-12-30-spelling — if so, write NEEDS-OWNER answered`.
  - NEW, row 3 `needs-you NEEDS-OWNER answered`: STILL listed, with the same advice.
  - NEW, row 3 `open`: `nothing waits on you`.
  - OLD: the row was not listed in any of the three, so the advice was never shown for it.
- **Why not MAJOR:** the sentence is in code this task does not touch, and it is already wrong here for each row that
  is not pending. The task makes it reachable in a new project. `.agents/skills/needs-you/SKILL.md:81-86` has the right
  instruction (change the word) and keeps the marker for pending rows only.
- **Smallest fix:** for a row that is not pending, say `if so, change its status word to open, parked or done`.
  `SETTLED_REMEDY` (`:2336`) has the same text. If not folded here, it belongs to a later goal-tree cut.

### CL-2 (MINOR) A new project's row in an older or free form now stops the whole page, and the message explains itself with a word the project does not know

- **Place:** `scripts/backlog_vocab.py:43-44` ("the project never had the older form of a status, so each row states its
  own"); the message is raised by `parse` in `scripts/gen-backlog-page.py`.
- **Observed, one row of the template altered:** Status `OPEN`, empty, `in progress`, `open, soon` or `✅ done`. OLD:
  page rc 0. NEW: page rc 1, no page, for example `REFUSED: backlog #2: its Status cell starts with "OPEN", which is not
  one of open, parked, needs-you, done, and the row is not pending`; the goal tree says `NOT KNOWN: a source was NOT READ`.
- **What holds:** nothing false is said, the row and the four words are named, so a reader can repair it. The template
  states the four words. A missing Status column is refused the same way by OLD and NEW.
- **What does not:** absence of the record does not show that a project "never had the older form", and "the row is not
  pending" means nothing where there is no pending set.
- **Two quieter changes of the same kind:** `open — NEEDS-OWNER pick one` was listed as waiting by OLD and is silently
  not listed by NEW; an Item cell that leads with a tick is refused by `check-docs.py` in NEW only, citing backlog #471.
- **Smallest fix:** end the message with `write one of the four words first`, and reword the comment to "is taken to
  have no row in the older form".

### CL-3 (MINOR) A sentence the change made false: the inventory's note on this module

- **Place:** `docs/marketplace/inventory.json:1898`.
- **Claim:** "with no record beside it every row is pending (today's rule)".
- **True instead:** `_initial_pending()` returns `{}`; `import backlog_vocab` beside no record prints `{}`.
- **Smallest fix:** "with no record beside it no row is pending, and each is read by its own status word".

### CL-4 (MINOR) The known correction near `gen-backlog-page.py:4593` has two more places that must move with it

- **Place:** the case name at `scripts/gen-backlog-page.py:4606`, "with no migration record every row is read by today's
  rule", and the `expect` that repeats it at `scripts/mutations/gen-backlog-page.json:1065`.
- **True instead:** the case binds `EVERY_ROW` itself; it shows nothing about an absent record, and its name is now false.
- **Risk:** if only the comment is corrected, the name stays false. If the name is corrected without the `expect`, CI's
  sweep rejects that mutation.
- **Smallest fix:** rename to "with every row pending, each is read by today's rule" in both files.

### CL-5 (MINOR) A record that is there but unusable can still read as "nothing pending", and no case of the new path sees it

- **Place:** `scripts/backlog_vocab.py`, `_initial_pending` and its docstring ("A file that is there is read, whatever
  it holds: an empty or broken one raises").
- **True instead:** a dangling link gives `{}` with no error, since `exists()` is False for it. Three wrong versions pass
  all 11 cases in a scratch copy: `is_file()` for `exists()` (a folder would then read as no record);
  `.get("pending", {})` for `["pending"]` (a record without that key reads as nothing pending); and
  `json.loads(RECORD_PATH.read_text())` for `load_record` (a repeated key is no longer refused).
- **Effect here:** none today. A dangling link in this repository turns the own-record case red.
- **Smallest fix:** add a record without `pending` (`KeyError`) and one with a repeated key (`ValueError`) to the case
  of the empty file; test `exists() or is_symlink()`, or say "a dangling link counts as absent".

### CL-6 (MINOR) The inverted mutation entry's name says the opposite of its edit

- **Place:** `scripts/mutations/backlog_vocab.json:69`, "backlog #471: with no record PENDING is {} instead of EVERY_ROW".
- **True instead:** the edit puts `EVERY_ROW` in place of `{}`. The name now describes the correct code, and a sweep
  report would print it as the defect. The plan keeps the entry's place; it does not ask for the name to stay.
- **Smallest fix:** "with no record PENDING is EVERY_ROW instead of {}".

## Held

- **A.** Template project: OLD drew rows 1 to 4 as `undecided-open` and row 5 as `undecided-closed`, and the tree said
  nothing waits. NEW draws open, open, needs-you, parked, done, and the tree lists `decision · [backlog] backlog #3`.
  Page and tree agree in every variant tried, including the refusals. Limits: CL-1, CL-2.
- **B.** `backlog_status.classify_rows` and the wave 2/3 code in `check-explain-waves.py` bind `EVERY_ROW` themselves, so
  the empty map does not reach them. With no record, `backlog_status.py --check`, `--check --base` and `--verify --base`
  each print the no-record sentence, rc 0.
- **C.** This repository: 0 pending, 92 decided, so the map is `{}` before and after. Record states, tried in scratch
  copies with the source marker present:

  | State | Import | `backlog_vocab.py --self-test` |
  |---|---|---|
  | absent, dangling link | `{}` | rc 1, "our own record file is present" |
  | truncated | `JSONDecodeError` | rc 1 |
  | a folder | `IsADirectoryError` | rc 1 |
  | `decided` emptied | `{}` | rc 1, the same case |
  | `decided` cut to one row | `{}` | rc 0, NOT seen by this suite |

  By reading, `pending_errors` also refuses a lost record on a pull request ("the base has a migration record and this
  tree has none"). I did not test whether `--check --base` sees the last state.
- **D.** `backlog_vocab.py` 11/11, `backlog_status.py` 107/107, `gen-backlog-page.py` 354/354 in the worktree. Outside the
  source repository the own-record case is NOT RUN and the suite exits 4, as `fixture_git.suite_rc` states. No new case
  reads a clock or the network. Limit: CL-5.
- **E.** `check-plan-code.py --anchors .`: every anchor resolves once, counts equal the pins (9 and 120). By hand in
  scratch copies, each named case is red: the inverted entry (2 red cases), the present record ignored (2), the
  classifier reading the project's set (32; the plan measured 31). `check-sweep-growth.py --base 212a57b56`: growth 18.0 s,
  allowance 18 s, OK.
- **F.** Beyond the two known places: CL-2's comment, CL-3, CL-4, CL-6.
- **G.** Each row of the plan's case table has its case, with the stated input and expected value. The first FAILS IF
  (the template's `needs-you` row not listed) does not occur.
- **H.** For this repository: not a loosening. The map is the same, a lost record turns a suite red that did not before,
  and `parse` and `check-docs.py` become stricter in a project with no record. One rule is relaxed there: the refusal of
  a pending row whose tick and status disagree has no row left to apply to; the status word decides instead.

## Not checked

- **A.** The full goal tree answered rc 2 in every trial, OLD and NEW: my stand-in for `gh` returned a list where one
  query wants an object. The waiting list, which these claims are about, was read and printed.
- **B.** `check-features.py` could not run in the scratch project (no `docs/goal-tree-answers.json`); its handling of the
  refusal, `session-state.py`, and the wave 2/3 cases were read, not run. The suites of `goal-tree.py`,
  `check-features.py` and `check-explain-waves.py` were not run.
- **C.** Our own backlog page was not built from both versions and compared; "unchanged" rests on the equal map.
- **D.** The new cases were not run under load or in another order.
- **E.** No `--mutate` run, as the brief forbids it. My scratch copy for the classifier entry was not first run
  unmutated, so the difference of 32 and 31 is unexplained.
- `check-selftest-counts.py` did not finish: it runs every suite, and I stopped it after about 12 minutes.
  `check-fixture-variation.py` was therefore not run.

VERDICT: CONVERGED
