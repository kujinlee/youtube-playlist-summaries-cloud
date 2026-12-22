# An expired agenda, an owner stop with no ask, and plan progress from merges — implementation plan (backlog #997, backlog #998, backlog #999)

> **Anchor:** `goal-tree` — **ADR:** 0010, 0016
> **Goal:** Shows every thread of work under the owner request it serves, what waits on the owner, and which plans are not ticked closed.

**Status:** 🟠 current — DRAFT plan, written 2026-12-22 at `da86da277` from backlog #997, backlog #998 and
backlog #999 (the rows are the spec) and the *Later slices — named, not planned* table of
`docs/superpowers/plans/2026-12-18-goal-tree-true-status.md`. Not yet reviewed.

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:subagent-driven-development — a NEW subagent per task,
> fold and review round. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Three status lines stop being believed past the point they are true: an agenda past its declared end
reads EXPIRED, a gate that stops for the owner cannot fire without an open ask, and a plan's progress is read from
merged commit subjects with the hand-ticked count beside it, labelled.

**Architecture:** Three slices, one per backlog row, each its own pull request and each mergeable alone. Slice A
and slice C change `scripts/goal-tree.py` in disjoint functions (the agenda block; the plans block). Slice B
changes `scripts/check-inventory.py` and adds one guard, and shares no code with A or C. Every new judgment is a
PURE function that takes its clock or its inputs as parameters, so its cases need no live git and no real time.

**Tech Stack:** Python 3 standard library; each script's own `--self-test`; mutation manifests under
`scripts/mutations/`; one new step in `.github/workflows/ci.yml`.

**Spec:** `docs/backlog.md` rows 997, 998 and 999, read whole. Their acceptance lines, verbatim:

- backlog #997 — *Fails if:* "a synthetic agenda whose window ended an hour ago renders without the EXPIRED heading."
- backlog #998 — *Fails if:* "a synthetic owner-stop with no matching ask passes the guard."
- backlog #999 — *Fails if:* "the wave-2 plan reads as 0 tasks landed on a master that contains PR #731."

## Which rows share code

| Slice | Row | Scripts changed | Shares with |
|---|---|---|---|
| A | backlog #997 | `scripts/goal-tree.py` (agenda functions, NEEDS YOU heading) | C: the same FILE, its manifest and its pin; no function |
| B | backlog #998 | `scripts/check-inventory.py`, new `scripts/check-owner-stop.py`, `ci.yml` | nothing |
| C | backlog #999 | `scripts/gen-work-lines.py`, `scripts/begin-plan.py`, `scripts/goal-tree.py` (plans functions) | A: the same file, manifest and pin |

A and C both append to `scripts/mutations/goal-tree.json` and both move the `scripts/goal-tree.py` pin in
`scripts/mutations/expected_mutations.py`. Whichever lands second merges master in and restates the pin as
master's count plus its own additions. Slice S2 of the 12-18 plan (not on master at `da86da277`) touches the same
file; the same merge rule applies to it.

## Global Constraints

- **Cannot run is a failure.** An unreadable clock, end time, merged log, plan file or ask store prints NOT READ
  or exits 2 and says *treat this as NOT RUN*. None of them prints the reassuring form.
- **No time-relative text in a snapshot.** Expiry is judged when a reader renders, with the reader's clock; the
  snapshot stores the declared end time and nothing derived from "now". A snapshot key is set only when non-empty.
- **One rule, one place.** The agenda is read only through `snap_agenda`; a plan file only through
  `gen-work-lines.parse_plan`; the ask store only through `check-ask-store.read_asks`; a plan's task headings only
  through `check-plan-task-order`'s `_TASK_HEAD`. No task adds a second reader of any of them.
- **Stamps are `MINUTE_FMT`** (`%Y-%m-%d %H:%M`), the owner's local time, as every stamp in `goal-tree.py` is.
- **Evidence, not verdict.** Slice C prints which tasks merged subjects NAME. It never prints "done" for a task.
- **The repository is public.** No fixture, case name or document quotes a private `.claude/plans/` file or
  `.claude/inflight.jsonl`. Merged commit subjects are public and may be quoted.
- **Never written by a task:** `docs/dashboard-entries.md` (frozen), the owner's `.claude/inflight.jsonl`.
- **No bare number keys in prose:** `backlog #N`, `PR #N`.
- **Report formats are contracts.** `check-plan-progress.py --status` is parsed by `backfill-work-lines.py`; this
  plan does not change it. `check-page-types.py` reads the `<section class="agenda` prefix; it stays a prefix.

## Review Focus

1. **An agenda recorded before this plan has no end time.** It must read `end NOT DECLARED`, never EXPIRED and
   never plain "the current plan" (Task 1 row 6, Task 2 row 4).
2. **The page is rebuilt by a reader hours after the snapshot was taken.** Expiry must follow the build's clock,
   not the snapshot's (Task 2 row 5).
3. **The owner answered the ask but the inventory does not yet record the answer.** The stop still fires and no
   ask is OPEN; the guard must say which of the two is missing, not just fail (Task 5 row 5).
4. **A subject names another plan's task with the same number,** or the same plan's amendment that lands no task
   (`Task 13` against `Task 1`; "wave 1" against "wave 2"; PR #778). The matcher is scored on adjacent
   negatives, not on a forced choice (Task 8 rows 3 to 7).
5. **A `tasks-from:` path that climbs out of the repository** or names a file that is gone (Task 8 rows 9, 10).

## Decided by the planner

| # | DECIDED BY THE PLANNER — owner may revisit | Why |
|---|---|---|
| P1 | The agenda's end is a declared line, `until: YYYY-MM-DD HH:MM`, required by `--record-agenda`. The free-prose `window:` line stays and is never parsed for a date. | The row says "records its end time when written". Parsing "Fri 12-18 02:00" out of prose would be a guess with no year. |
| P2 ⚑ | **Owner fork, decided: NEEDS YOU says it in its heading and does not count it as a decision.** With no item waiting, the heading reads `NEEDS YOU — no decision waits on you, and the agenda EXPIRED <when> — no current agenda`; with items, the same clause follows the count. The alternative is a counted item of kind `action`. | NEEDS YOU counts decisions only the owner can make. An expired agenda is cleared by recording a new one, which the assistant does. A counted item would be a standing false positive every Friday morning. The row's words ("NEEDS YOU says so") are met either way. Reversible: one function. |
| P3 | An expired agenda's steps are still printed, under the EXPIRED heading. | Hiding them loses the record of what was planned; the heading already says it is not current. |
| P4 ⚑ | **Owner fork, decided: an owner stop names its ask by SLUG, and the ask is any OPEN file `docs/asks/<date>-<slug>.md` or `<date>-<slug>-<more>.md`.** The alternative is a marker line inside the ask body. | The row says "names its ask file". The date cannot be known by the gate, and a stop can re-fire the day after an answer (it did: 12-18, then 12-19), so the name is a slug plus a free tail. A body marker would need a second grammar in the ask store. |
| P5 | The guard's caller is a CI step in the job that already runs `check-inventory (live)`. No Claude Code hook is added, though the 12-18 plan's table guessed "a script and a hook". | The failure was in CI: `ci.yml` turns rc 3 into a warning. A hook would see only local runs. |
| P6 | The guard's registry holds one stop, `check-inventory`. `check-merge-ready.py`'s exit 3 (HOLD) is NOT registered. | A HOLD is per pull request and the house rule lets the coordinator clear a low-risk one; it is not always the owner's. Stated under Bounds. |
| P7 ⚑ | **Owner fork, decided: a plan DECLARES the phrase its merges carry**, `<!-- lands-as: explain wave 2 -->`, beside its task headings. A private plan file that is one slice of a committed plan points at it with `<!-- tasks-from: docs/superpowers/plans/<file>.md -->`. A plan with neither reads `tasks landed NOT DECLARED`. The alternative, guessing the phrase from the file name, was measured and rejected below. | No key links a plan to a commit subject today. The file is `explain-plugin-wave-2`; the subjects say "Explain wave 2". A guessed phrase finds 0 of 12. |
| P8 | The derived line is shown on the goal tree (text and page) and by a new `goal-tree.py --landed PLAN`. `check-plan-progress.py --status` is left alone. | Its one-line format is a parsed contract. Which surface printed "0 of 52" on 12-18 could not be determined from the repository; the goal tree is the page the row's parent, backlog #996, is about. |
| P9 | The third `--done-when` form (a plan task) that the 12-18 plan's P3 defers to backlog #999 is NOT built here. | Task 8 produces the function it needs; wiring it into the ledger evaluator is a separate, reviewable change. Named under Later. |

**Measured for P7, 2026-12-22, over the 1005 first-parent subjects of `origin/master` at `da86da277`** (the
block under *Task 8* is the code that was run): the phrase `explain wave 2` matches 11 subjects naming 12 distinct
tasks of the plan's 18 (`3, 4, 5, 5b, 5c, 6, 7, 8, 9, 10, 11, 12`); Tasks 3 and 4 both come from PR #731. Not
named: `1, 2, 13, 14, 15, 16`. PR #778, the plan's own amendment ("Explain wave-2 plan amendment: Tasks 5b/5c
unblock Task 6"), is NOT matched, only because it spells the phrase with a hyphen. That is luck, not a rule; it is
a stated bound.

## File map

| File | Slice | Change |
|---|---|---|
| `scripts/goal-tree.py` | A | `parse_agenda` reads `until:`; `derive_agenda`, `snap_agenda`, `_agenda_records` carry it; new `agenda_expiry`, `agenda_note`; `_agenda_body_lines`, `agenda_html`, `needs_lines`, `needs_html` use them |
| `scripts/mutations/goal-tree.json`, `scripts/mutations/expected_mutations.py` | A, C | new entries; pin |
| `scripts/check-inventory.py` | B | `OWNER_STOP`; the rc 3 line names the ask |
| `scripts/check-owner-stop.py` | B | NEW guard, with `--self-test` |
| `scripts/mutations/check-owner-stop.json`, `scripts/mutations/check-inventory.json`, `scripts/mutations/expected_mutations.py` | B | new manifest; entries; pins |
| `.github/workflows/ci.yml` | B | step `check-owner-stop` after `check-inventory (live)`; its self-test step |
| `docs/dev-process.md`, `docs/process-checklists.md` | B | one pointer row; one full row |
| `scripts/gen-work-lines.py` | C | `LANDS_AS`, `TASKS_FROM`; `parse_plan` returns both |
| `scripts/begin-plan.py` | C | `--lands-as`, `--tasks-from`; a re-arm keeps both lines |
| `scripts/goal-tree.py` | C | `tasks_named`, `plan_landed`; `open_plans` and `collect` carry the result; the plans block prints it; `--landed` |
| `scripts/mutations/gen-work-lines.json`, `scripts/mutations/begin-plan.json` | C | new entries; pins |
| `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md` | C | one `lands-as:` comment line under its header |
| `docs/backlog.md`, `scripts/sweep-growth.jsonl` | all | [COORDINATOR] status ticks and growth rows, in each slice's pull request |

## Interfaces (fixed here; every task uses these names)

**Slice A, in `scripts/goal-tree.py`.**

- Agenda grammar: one more head line, `until: YYYY-MM-DD HH:MM`. `parse_agenda(text) -> dict` returns
  `{"window", "until", "change_if", "steps"}`; `until` is the string as written. `parse_agenda` RAISES `Malformed`
  when the line is absent, repeated, or not exactly `MINUTE_FMT`.
- Agenda record and snapshot: key `until` (str), present only when declared. `_agenda_records` and `snap_agenda`
  accept a record without it and refuse one whose `until` is not a `MINUTE_FMT` string.
- `agenda_expiry(ag: dict, now: str | None) -> tuple[str, str | None]` — PURE. Returns one of
  `("undeclared", None)`, `("current", until)`, `("expired", until)`, `("unread", why)`. Expired means
  `now >= until`. `unread` when `now` is None or not `MINUTE_FMT`.
- `agenda_note(snap: dict, now: str | None) -> str | None` — PURE. `the agenda EXPIRED <until> — no current agenda`
  when `snap_agenda(snap)` is `ok` and `agenda_expiry` is `expired`; else None.
- `_agenda_body_lines(snap: dict, now: str | None = None) -> list[str]` — `now` None means `snap.get("at")`.
- Headings, exact:
  - current: `AGENDA — the current plan, set <at> · until <until> · <window>`
  - expired: `AGENDA — EXPIRED <until> — no current agenda (set <at> · <window>)`
  - undeclared: `AGENDA — the current plan, set <at> · <window> · end NOT DECLARED`
  - unread: `AGENDA — set <at> · <window> · expiry NOT READ (<why>)`
- Page: the same four in `agenda_html`; an expired section is `<section class="agenda expired">`.

**Slice B.**

- `scripts/check-inventory.py`: `OWNER_STOP = {"rc": 3, "step": "H4", "ask": "marketplace-d1-checkpoint"}`. Every
  rc 3 path ends with the line
  `Its ask: an OPEN docs/asks/<YYYY-MM-DD>-marketplace-d1-checkpoint.md (write it with /needs-you).`, built from
  `OWNER_STOP["ask"]`.
- `scripts/check-owner-stop.py`:
  - `STOPS = (("scripts/check-inventory.py", "OWNER_STOP"),)` — script path, name of its declaration.
  - `ask_fits(stem: str, slug: str) -> bool` — PURE. True when `stem` is `<YYYY-MM-DD>-<slug>` or
    `<YYYY-MM-DD>-<slug>-<more>`.
  - `judge(rc: int, stop: dict, open_stems: list[str], answered_stems: list[str], problems: list[str]) -> tuple[int, str]`
    — PURE. Returns the exit code for this stop and one line.
  - `main`: `--root DIR` (default the repository), `--self-test`. For each stop: import the declaration by path,
    run the script with `--root`, read its rc, read the asks through `check-ask-store.read_asks` and
    `read_answered_asks`, call `judge`. Exit is the highest code, where 2 outranks 1.
  - Exit codes: 0 no stop fired, or every fired stop has an open ask; 1 a stop fired with no open ask; 2 CANNOT RUN.

**Slice C.**

- `scripts/gen-work-lines.py`: `LANDS_AS` and `TASKS_FROM`, comment regexes in the shape of `SERVING`.
  `parse_plan` returns two more keys, `lands_as: str | None` and `tasks_from: str | None`.
- `scripts/begin-plan.py`: `--lands-as PHRASE`, `--tasks-from PATH`, written by `render_plan` under the
  `serving:` line; a re-arm of an existing slug keeps both lines when the flags are not passed.
- `scripts/goal-tree.py`:
  - `tasks_named(subject: str, phrase: str) -> list[str]` — PURE. The task ids `subject` names, in order, without
    repeats; `[]` unless `subject` contains `phrase` (casefolded, literal).
  - `plan_landed(phrase: str, task_ids: list[str], merged_rows: list[tuple]) -> dict` — PURE.
    `merged_rows` is `collect`'s `(sha, pr, subject)` list. Returns
    `{"phrase", "tasks": [id...], "named": [[id, pr]...], "stray": [[id, pr]...]}`: `named` is one entry per task
    id of the plan that a subject names, with the OLDEST naming pull request; `stray` is ids named under the phrase
    that are not task ids of the plan.
  - Each open plan in the snapshot gains `landed` (that dict) when it could be derived, else `landed_why` (str)
    when declared but unreadable, else neither (not declared).
  - `landed_text(p: dict) -> str` — PURE. One clause for the plans block (forms under Task 9).
  - CLI: `goal-tree.py --landed PLAN` prints `landed_text` for one plan file; rc 2 when the merged log or the
    plan is unreadable.

## The standard per-task footer

Every task ends with these, in this order.

- [ ] Run `--self-test` of every script the task touched. Read each rc as its own command, never after a pipe.
      Expected: rc 0, and the count the script's docstring states (update the docstring's count in the same task).
- [ ] Bump the touched script's pin in `scripts/mutations/expected_mutations.py` to the new manifest count, in the
      SAME commit as the manifest entries and BEFORE the mutation run.
- [ ] Run each new manifest entry: `python3 scripts/check-plan-code.py --mutate . --only <script>`. Expected:
      every new entry goes red through the case it names. If the local run is refused for length, STOP and
      report; do not pass `--allow-long-local`.
- [ ] After any edit to a manifested script: `python3 scripts/check-plan-code.py --anchors .`, rc 0.
- [ ] Commit with `git commit -F <file>`, naming explicit paths.
- [ ] Report as FINAL TEXT: the sha, each self-test count, each rc. Do not wait on CI.

---

# Slice A — an agenda past its end reads EXPIRED (backlog #997)

### Task 1: The agenda declares its end, and the store carries it

**Files:**
- Modify: `scripts/goal-tree.py` — `parse_agenda`, `AGENDA_FIELDS` and `_agenda_records`, `derive_agenda`,
  `snap_agenda`, the module docstring's grammar example, the `--record-agenda` help text.
- Modify: `scripts/mutations/goal-tree.json`, `scripts/mutations/expected_mutations.py`.
- Modify: every LIVING instruction that shows the agenda grammar. Find them with
  `grep -rn "record-agenda" docs .claude/skills .claude/commands .agents`; skip `docs/dashboard-entries.md`,
  `docs/reviews/` and dated plans.

**Interfaces:**
- Consumes: `MINUTE_FMT`, `Malformed`, `parse_agenda`, `derive_agenda`, `snap_agenda` (all on master).
- Produces: the `until` key on a parsed agenda, an agenda record and `snap["agenda"]`.

**FAILS IF:** `--record-agenda` accepts a file with no `until:` line, or a recorded `until` does not reach
`snap_agenda`'s result.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | The end is read | `until: 2026-12-25 02:00` among the head lines | `parse_agenda(...)["until"] == "2026-12-25 02:00"` |
| 2 | Two distinct ends give two distinct values | the same text with `2026-12-25 02:00`, then `2027-01-01 02:00`, in ONE case | the two results differ and each equals its input |
| 3 | Absent end is refused | no `until:` line | `Malformed`, message contains `until: YYYY-MM-DD HH:MM` |
| 4 | Wrong shape is refused | `until: Fri 12-25 02:00`; `until: 2026-12-25`; `until: 2026-12-25 02:00:00`; `until: 2026-13-01 02:00` | `Malformed` for each, naming the line number |
| 5 | Repeated end is refused | two `until:` lines | `Malformed` |
| 6 | An old record still reads | an agenda record with no `until` key | `snap_agenda` returns `ok`, and the agenda dict has no `until` key |
| 7 | A stored bad end is malformed | a record whose `until` is `12` (int), or `"soon"` | `_agenda_records` raises `Malformed`; `snap_agenda` returns `malformed` |
| 8 | The end survives the store | `record_agenda` then the snapshot | `snap_agenda(snap)[1]["until"]` equals the declared string |
| 9 | Nothing else moved | an agenda with `until:` | `window`, `change_if` and every step equal what the same text gave before, with the line removed |

- [ ] **Step 1:** Add cases 1 to 9 to the self-test. Every existing agenda fixture that goes through
      `parse_agenda` gains an `until:` line; record how many fixtures changed in the commit message.
- [ ] **Step 2:** Run `python3 scripts/goal-tree.py --self-test`. Expected: the new cases FAIL, nothing else does.
- [ ] **Step 3:** Implement. `until:` is recognised only before the first `## ` or `- ` line, like `window:`.
- [ ] **Step 4:** Run the self-test. Expected: rc 0.
- [ ] **Step 5:** Update the living instructions found by the grep, then the standard footer.

| Edit | Case that must go red |
|---|---|
| `parse_agenda` no longer refuses an absent `until:` | row 3 |
| `parse_agenda` accepts any non-empty `until:` text | row 4 |
| `derive_agenda` drops `until` | row 8 |
| `_agenda_records` stops checking a stored `until` | row 7 |

### Task 2: EXPIRED, judged by the reader's clock, in the agenda and in NEEDS YOU

**Files:**
- Modify: `scripts/goal-tree.py` — new `agenda_expiry`, `agenda_note`; `_agenda_body_lines`, `agenda_html`,
  `needs_lines`, `needs_html`, and `render_text`'s call of `_agenda_body_lines`.
- Modify: `scripts/mutations/goal-tree.json`, `scripts/mutations/expected_mutations.py`.

**Interfaces:**
- Consumes: the `until` key (Task 1); `snap_agenda`, `needs_state`, `MINUTE_FMT`.
- Produces: `agenda_expiry`, `agenda_note`, the four headings of *Interfaces*.

**FAILS IF:** a synthetic agenda whose `until` is one hour before `now` renders, in the text or the page, without
`EXPIRED <until> — no current agenda`; or NEEDS YOU prints "nothing waits on you" over it.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | **The row's acceptance** | agenda `until: 2026-12-18 02:00`, `now = "2026-12-18 03:00"` | text heading is exactly the expired form; the page's section is `class="agenda expired"` and holds the same words |
| 2 | Before the end it is current | the same agenda, `now = "2026-12-18 01:59"`, in the SAME case as row 1 | the current form, with `until 2026-12-18 02:00` |
| 3 | The end itself is expired | `now == until` | expired |
| 4 | No declared end | an old record, any `now` | `end NOT DECLARED`; never `EXPIRED`; `agenda_note` is None |
| 5 | The reader's clock wins | snapshot `at` before the end, `now` after it | `_agenda_body_lines(snap, now)` and `agenda_html(snap, now)` are expired; with `now=None` they are current |
| 6 | No clock | `now=None` and a snapshot with no `at`; `now="yesterday"` | the unread form, `expiry NOT READ (...)`; never current, never expired |
| 7 | Steps are kept | row 1's agenda | every step line of row 2's output is present in row 1's |
| 8 | NEEDS YOU, nothing else waiting | row 1's snapshot, no needs items | first line contains `no decision waits on you` and `the agenda EXPIRED 2026-12-18 02:00 — no current agenda`, and does NOT contain `nothing waits on you` |
| 9 | NEEDS YOU, items waiting | row 1's snapshot with one open ask | the count line is unchanged and one more line carries the expired clause |
| 10 | NEEDS YOU, agenda current | row 2 | NEEDS YOU's lines equal what master prints |
| 11 | The page's NEEDS YOU follows the build clock | `needs_html(snap, now)` with `now` after the end, `at` before | the expired clause is in the section |
| 12 | Absent, none, malformed agendas | each `snap_agenda` kind but `ok` | `agenda_note` None; headings as on master |
| 13 | The page mark stays | any agenda kind | the section still starts `<section class="agenda` |

- [ ] **Step 1:** Add cases 1 to 13. Rows 1 and 2 are ONE case driving one agenda at two clocks.
- [ ] **Step 2:** Run the self-test. Expected: the new cases FAIL.
- [ ] **Step 3:** Implement `agenda_expiry` and `agenda_note`; thread `now` through `_agenda_body_lines` and its
      three callers. `needs_html` passes its `now` to `needs_lines` (on master it does not).
- [ ] **Step 4:** Run the self-test, then `python3 scripts/check-page-types.py --self-test` and
      `python3 scripts/check-stalled-work.py --self-test` (both read agenda output). Expected: rc 0 each.
- [ ] **Step 5:** The standard footer.

| Edit | Case that must go red |
|---|---|
| `agenda_expiry` compares with `>` in place of `>=` | row 3 |
| `agenda_expiry` returns `current` when `now` is unreadable | row 6 |
| `agenda_expiry` returns `expired` when `until` is absent | row 4 |
| `_agenda_body_lines` ignores its `now` and reads `snap["at"]` | row 5 |
| `agenda_html` calls `_agenda_body_lines` without `now` | row 1 (the page half) |
| `needs_lines` drops `agenda_note` when no item waits | row 8 |
| `needs_html` stops passing `now` | row 11 |

### Task 3: Re-record the live agenda with its end — [COORDINATOR], after slice A merges

**Files:** none tracked. Runs in the main checkout.

**Interfaces:**
- Consumes: `--record-agenda` with `until:` (Task 1).
- Produces: nothing a later task reads.

- [ ] **Step 1:** Write the current agenda file with `until:` set to the next weekly reset and record it.
- [ ] **Step 2:** `python3 scripts/goal-tree.py --snapshot --print`. Expected: the AGENDA heading is the current
      form and shows `until`. Quote the line in the session's closing table.
- [ ] **Step 3:** Tick backlog #997 `done` in the slice's pull request (written before the PR is opened).

---

# Slice B — an owner stop cannot fire without an open ask (backlog #998)

### Task 4: `check-inventory` names the ask its stop needs

**Files:**
- Modify: `scripts/check-inventory.py` — `OWNER_STOP`; both rc 3 prints; the docstring's exit-code paragraph.
- Modify: `scripts/mutations/check-inventory.json`, `scripts/mutations/expected_mutations.py`.

**Interfaces:**
- Consumes: `CHECKPOINT_STEPS` (on master).
- Produces: `OWNER_STOP`; the `Its ask:` line.

**FAILS IF:** a run that exits 3 prints no line naming `marketplace-d1-checkpoint`.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Unanswered stop names its ask | fixture world: checkpoint fired, `checkpoint_answer` null | rc 3; the LAST line is the `Its ask:` line of *Interfaces* |
| 2 | Re-fired stop names its ask | answered over a different checkpoint | rc 3; the last line is the same; the "answer … different checkpoint" line is still printed before it |
| 3 | No stop, no ask line | did not fire; fired and answered | rc 0; no line contains `Its ask:` |
| 4 | Errors outrank | rc 1 and rc 2 worlds | no `Its ask:` line |
| 5 | The declaration and the print agree | `OWNER_STOP` | `OWNER_STOP["rc"] == 3`, `OWNER_STOP["step"] in CHECKPOINT_STEPS`, and row 1's line contains `OWNER_STOP["ask"]` |
| 6 | `--render` keeps stdout clean | row 1 with `--render` | the ask line is on stderr, with the other status lines |

- [ ] **Step 1:** Add cases 1 to 6. **Step 2:** self-test, new cases FAIL. **Step 3:** implement.
      **Step 4:** self-test rc 0; update the docstring's case count. **Step 5:** the standard footer.

| Edit | Case that must go red |
|---|---|
| the unanswered rc 3 path drops the `Its ask:` line | row 1 |
| the re-fired rc 3 path drops it | row 2 |
| the line prints a literal slug, not `OWNER_STOP["ask"]`, and the constant changes | row 5 |

### Task 5: The guard — a fired stop with no open ask fails

**Files:**
- Create: `scripts/check-owner-stop.py`, `scripts/mutations/check-owner-stop.json`.
- Modify: `scripts/mutations/expected_mutations.py` (a new pin); the classification table
  `scripts/check-guard-coverage.py` reads (SHAPE: it relates one exit code to files read at one moment).

**Interfaces:**
- Consumes: `OWNER_STOP` (Task 4); `check-ask-store.py`'s `read_asks`, `read_answered_asks`, `ASKS_REL`.
- Produces: `STOPS`, `ask_fits`, `judge`, and the exit codes of *Interfaces*.

**FAILS IF:** a synthetic owner stop (a fixture script that exits its declared `rc`) with no open ask whose name
fits exits 0 from the guard.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | **The row's acceptance** | stop fired, `docs/asks/` holds only `.gitkeep` | exit 1; the line names the script, the step and `docs/asks/<YYYY-MM-DD>-<slug>.md` |
| 2 | An open ask satisfies it | the same world plus an open `2026-12-22-<slug>.md`, in the SAME case as row 1 | exit 0; the line names that file |
| 3 | A tail is allowed | open `2026-12-22-<slug>-2.md` | exit 0 |
| 4 | Adjacent names do not fit | open asks named `2026-12-22-<slug>x.md`, `2026-12-22-x-<slug>.md`, `2026-12-22-<other>.md`; a file `<slug>.md` with no date | exit 1 for each |
| 5 | Answered is not open | the only fitting ask has `## Answer` | exit 1; the line says the ask IS answered and the gate still stops, so the answer is not recorded where the gate reads it |
| 6 | No stop fired | the script exits 0 | exit 0, `did not fire`; true with and without a fitting ask |
| 7 | The script itself failed | the script exits 1, 2, or a code that is neither 0 nor its declared `rc` | exit 2, `treat this as NOT RUN` |
| 8 | The ask store is unreadable | `docs/asks/` missing; a fitting name that is not UTF-8 | exit 2; a `read_asks` problem is never read as "no ask" |
| 9 | The declaration is unreadable | a `STOPS` script with no such name, or one missing `rc`, `step` or `ask`, or an `ask` that is not `[a-z0-9]+(-[a-z0-9]+)*` | exit 2 |
| 10 | 2 outranks 1 | two stops: one fired with no ask, one unreadable | exit 2, both lines printed |
| 11 | `ask_fits` is anchored at both ends of the slug | `("2026-12-22-a", "a")`, `("2026-12-22-a-b", "a-b")`, `("2026-12-22-a-b-c", "a-b")` True; `("2026-12-22-ab", "a")`, `("2026-12-22-x-a", "a")`, `("a", "a")` False | as stated |
| 12 | Two registered slugs may not shadow each other | `STOPS` declaring slugs `a` and `a-b` (an ask `<date>-a-b` would fit both) | exit 2 naming both slugs, before any script is run |
| 13 | The live repository | `python3 scripts/check-owner-stop.py` at the task's commit | exit 0 (the checkpoint is answered on master); the line is quoted in the report |

- [ ] **Step 1:** Write the self-test with cases 1 to 12 over temporary worlds; the stop script in a world is a
      three-line fixture that exits a chosen code. **Step 2:** run it, cases FAIL. **Step 3:** implement; `main`
      is a net (an unanticipated exception is exit 2, `INTERNAL ERROR`). **Step 4:** self-test rc 0, then row 13.
- [ ] **Step 5:** `python3 scripts/check-ratchet-contract.py` and `python3 scripts/check-guard-coverage.py`.
      Expected: rc 0 once Task 6 gives the guard its caller; until then the ratchet's missing-caller line is the
      ONLY failure. Then the standard footer.

| Edit | Case that must go red |
|---|---|
| `judge` returns 0 when the stop fired and no stem fits | row 1 |
| `judge` counts answered stems as open | row 5 |
| `ask_fits` uses `in` in place of the anchored match | row 4 |
| `judge` returns 0 on a script rc that is neither 0 nor the declared `rc` | row 7 |
| `main` ignores `read_asks`' problems | row 8 |
| the exit is the first stop's code, not the highest | row 10 |
| the shadowing check is removed | row 12 |

### Task 6: CI runs the guard; the pointer rows; the replay

**Files:**
- Modify: `.github/workflows/ci.yml` — two steps after `check-inventory (live)`: `check-owner-stop self-test`,
  `check-owner-stop`. The `check-inventory (live)` step keeps printing rc 3 as a warning; its comment gains one
  line saying the next step is what fails when the stop has no ask.
- Modify: `docs/dev-process.md` (one row in *What is mechanically enforced*), `docs/process-checklists.md` (the
  full row), `.claude/skills/needs-you/` (one sentence: an ask for a gate's stop takes the name the gate prints).

**Interfaces:**
- Consumes: `scripts/check-owner-stop.py` (Task 5).
- Produces: nothing a later task reads.

**FAILS IF:** the workflow has no step that runs `python3 scripts/check-owner-stop.py` without `|| true`,
`continue-on-error` or an rc rewrite.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | The replay of 12-18 | a scratch copy of the tree at the commit BEFORE the H4 answer was recorded (`checkpoint_answer` null), its `docs/asks/` without a fitting open ask | `check-inventory.py` rc 3, `check-owner-stop.py` rc 1; both lines quoted in the pull request body |
| 2 | Today | the task's commit | rc 0 and rc 0 |
| 3 | The step cannot be softened silently | the two new step bodies | each is the bare command; `check-python-pin.py` and `check-ratchet-contract.py` rc 0 |
| 4 | The spine's budget | `python3 scripts/check-docs.py` | rc 0 with the new row |

- [ ] **Step 1:** Add the steps and rows. **Step 2:** run rows 2 to 4. **Step 3:** run row 1 in a scratch copy
      outside the repository, never in the working tree. **Step 4:** the standard footer (no manifest in this
      task). [COORDINATOR]: tick backlog #998 `done` and append the growth row in the same pull request.

---

# Slice C — a plan's progress is read from merged subjects (backlog #999)

### Task 7: A plan declares the phrase its merges carry

**Files:**
- Modify: `scripts/gen-work-lines.py` — `LANDS_AS`, `TASKS_FROM`, `parse_plan`.
- Modify: `scripts/begin-plan.py` — `--lands-as`, `--tasks-from`, `render_plan`, the re-arm path that already
  keeps `parent-source:`.
- Modify: `scripts/mutations/gen-work-lines.json`, `scripts/mutations/begin-plan.json`,
  `scripts/mutations/expected_mutations.py`.

**Interfaces:**
- Consumes: `SERVING`, `parse_plan`, `render_plan` (on master).
- Produces: `lands_as` and `tasks_from` on a `parse_plan` record; the two flags.

**FAILS IF:** a plan file carrying `<!-- lands-as: explain wave 2 -->` parses with `lands_as` None.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Both are read | a plan with both comment lines | the two values, stripped |
| 2 | Two phrases, two values | `lands-as: alpha one`, then `lands-as: beta two`, in ONE case | each result equals its input |
| 3 | Absent is None | neither line | both None; every other key equals master's |
| 4 | Empty is None | `<!-- lands-as:  -->` | None, not `""` |
| 5 | Inline text is not a declaration | the words `lands-as: x` inside a step line, not a whole-line comment | None |
| 6 | `begin-plan` writes them | `--lands-as "explain wave 2" --tasks-from docs/superpowers/plans/x.md` | both lines in the new file, under `serving:`; `parse_plan` reads them back |
| 7 | Refused values | `--lands-as` under 2 words or containing `-->` or a newline; `--tasks-from` absolute, containing `..`, or not ending `.md` | rc 2 naming the flag; no file written |
| 8 | A re-arm keeps them | re-arm an existing slug without the flags | both lines survive, byte for byte |
| 9 | No flags, no lines | a plain arm | the file equals master's output |

- [ ] **Step 1:** cases in both self-tests. **Step 2:** both FAIL on the new cases only. **Step 3:** implement.
      **Step 4:** both self-tests rc 0, then `python3 scripts/backfill-work-lines.py --self-test` (it replays
      `begin-plan` output) rc 0. **Step 5:** the standard footer.

A phrase of one word is refused (row 7) because one word matches too many subjects; the measurement for P7 used
three.

| Edit | Case that must go red |
|---|---|
| `parse_plan` reads `lands_as` from `SERVING` | row 2 |
| `LANDS_AS` loses its line anchors | row 5 |
| the re-arm drops `lands-as:` | row 8 |
| `--tasks-from` accepts `..` | row 7 |

### Task 8: The matcher, and what a plan's merges name

**Files:**
- Modify: `scripts/goal-tree.py` — `tasks_named`, `plan_landed`; `open_plans` carries `lands_as` and
  `tasks_from`; `collect` fills `landed` or `landed_why`; `derive` copies them into the snapshot's plans.
- Modify: `scripts/mutations/goal-tree.json`, `scripts/mutations/expected_mutations.py`.

**Interfaces:**
- Consumes: `lands_as`, `tasks_from` (Task 7); `collect`'s `src["merged_rows"]` and `errors["merged"]`;
  `_sibling("check-plan-task-order")._TASK_HEAD` for a plan's task ids (read as it is; that script is not edited).
- Produces: `tasks_named`, `plan_landed`, and `landed` / `landed_why` on each snapshot plan.

**FAILS IF:** over the corpus below, `plan_landed("explain wave 2", <the 18 ids>, <the subjects>)` names fewer
than the 12 tasks, or names any task for a subject in the negative set.

The matcher that was run for the P7 measurement. The implementer may restructure it; rows 1 to 8 are the contract.

```python
import re

TASK_LIST = re.compile(r"\bTasks?\s+(\d+[a-z]?(?:\s*(?:,|/|and|&)\s*\d+[a-z]?)*)")
TASK_ID = re.compile(r"\d+[a-z]?")


def tasks_named(subject, phrase):
    if phrase.casefold() not in subject.casefold():
        return []
    ids = []
    for m in TASK_LIST.finditer(subject):
        for t in TASK_ID.findall(m.group(1)):
            if t not in ids:
                ids.append(t)
    return ids


assert tasks_named("Explain wave 2 Task 5b: status vocabulary moves (#779)", "explain wave 2") == ["5b"]
assert tasks_named("Land 12-10: page types (explain wave 2 Tasks 3 and 4) (#731)", "explain wave 2") == ["3", "4"]
assert tasks_named("Explain wave 1 S5 (plan Task 6): one page (#700)", "explain wave 2") == []
assert tasks_named("Explain wave-2 plan amendment: Tasks 5b/5c unblock Task 6 (#778)", "explain wave 2") == []
assert tasks_named("Explain wave 2 Task 12: one strict reader (#789)", "explain wave 2") == ["12"]
```

**The corpus** is an INDEPENDENT literal in the self-test, copied from `git log origin/master` and not computed by
the code under test: the 11 matching subjects (PR #731, PR #776, PR #779, PR #780, PR #782 through PR #787, PR #789), and this negative
set, each adjacent to a positive:

| Negative subject | Adjacent to | Why it must name nothing |
|---|---|---|
| `Explain wave 1 S5 (plan Task 6): …` | wave 2 Task 6 | another plan's phrase |
| `Explain wave-2 plan amendment: Tasks 5b/5c unblock Task 6 … (#778)` | wave 2 Tasks 5b, 5c, 6 | hyphenated phrase; lands no task |
| `CI capacity gate S1 Task 9 (backlog #811): …` | wave 2 Task 9 | no phrase |
| `Backlog #811 Task 13: …` | wave 2 Task 1 | no phrase; and `13` is not `1` |
| `Explain wave 2: the plan, converged at round 3 (#…)` (synthetic) | any | phrase, no task |
| `Explain wave 2 Task 21: … ` (synthetic) | wave 2 Task 2 | `21` is not a task id of the plan: reported under `stray`, never under `named` |

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | **The row's acceptance** | the corpus, the 18 ids | `named` holds exactly `3, 4, 5, 5b, 5c, 6, 7, 8, 9, 10, 11, 12`; Tasks 3 and 4 both carry PR 731 |
| 2 | Without PR #731 | the same corpus minus that one subject, in the SAME case as row 1 | `named` loses exactly `3` and `4` |
| 3 | Another plan's phrase | negative 1 | nothing named |
| 4 | Spelling is literal | negative 2 | nothing named; the case's name says this is the stated bound, not a design goal |
| 5 | No phrase | negatives 3 and 4 | nothing named |
| 6 | Ids are whole | a subject `… Task 13 …` under the phrase, plan ids `1` and `13` | names `13`, not `1`; `Task 5b` names `5b`, not `5` |
| 7 | A stray id | negative 6 | `stray == [["21", <pr>]]`, `named` unchanged |
| 8 | Lists | `Tasks 3 and 4`, `Tasks 5b/5c`, `Tasks 1, 2 and 3`, `Task 7 (Cut E)` | `[3,4]`, `[5b,5c]`, `[1,2,3]`, `[7]` |
| 9 | `tasks-from` is read from the plan's own checkout | a private plan pointing at a committed plan | ids are that file's headings; the phrase is that file's `lands-as`, and a phrase on the private file is ignored with a note |
| 10 | `tasks-from` cannot be read | the file is gone; the path resolves outside the checkout (a symlink) | `landed_why` names the path; no `landed` key |
| 11 | Declared phrase, no task headings | `lands-as` on a file with no `### Task N:` | `landed_why`: `no task headings` |
| 12 | The merged log was not read | `errors["merged"]` set | `landed_why` starts `merged log NOT READ`; never an empty `named` |
| 13 | Not declared | no `lands-as` anywhere | neither key on the plan |
| 14 | The oldest naming merge is kept | two subjects naming Task 5, PR 776 then PR 790 | `named` holds `["5", 776]` once |
| 15 | Null cells | a merged row whose subject is empty | skipped; no exception |

- [ ] **Step 1:** Extract the fenced block above to a file and run it. Expected: no output, rc 0.
- [ ] **Step 2:** Add cases 1 to 15. **Step 3:** self-test, new cases FAIL. **Step 4:** implement.
- [ ] **Step 5:** self-test rc 0, then the standard footer.

| Edit | Case that must go red |
|---|---|
| `tasks_named` stops requiring the phrase | row 5 |
| `TASK_ID` reads digits only | row 6 (the `5b` half) |
| `plan_landed` puts an id that is not a task id under `named` | row 7 |
| `collect` returns an empty `landed` when the merged log is unread | row 12 |
| `plan_landed` keeps the newest naming merge | row 14 |
| the `tasks-from` read skips the stays-under-the-checkout test | row 10 |

### Task 9: The plans block prints it, with the hand count labelled

**Files:**
- Modify: `scripts/goal-tree.py` — `landed_text`; the `PLANS NOT TICKED CLOSED` block of the text render and its
  page twin; `changes()`; the `--landed` flag in `main`.
- Modify: `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md` — one line, `<!-- lands-as: explain wave 2 -->`,
  under its header.
- Modify: `scripts/mutations/goal-tree.json`, `scripts/mutations/expected_mutations.py`.

**Interfaces:**
- Consumes: `landed`, `landed_why` (Task 8); `NOT_VERIFIED` (on master since PR #791).
- Produces: `landed_text`, `--landed`.

**FAILS IF:** a plan line shows a bare `a/b` with no label, or a declared plan whose merges name 12 tasks shows no
derived count.

Clause forms, exact, each followed by the hand count:

- derived: `tasks named in merged subjects 12 of 18 (not named: 1, 2, 13, 14, 15, 16)`
- all named: `tasks named in merged subjects 18 of 18`
- with strays: the derived form plus ` · also named, not in the plan: 21`
- unreadable: `tasks landed NOT READ (<landed_why>)`
- not declared: `tasks landed NOT DECLARED`
- the hand count, always: `steps ticked <a>/<b> (hand-written, NOT VERIFIED)`

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | **The row's acceptance, printed** | a plan with Task 8 row 1's `landed`, ticked 0 of 52 | the line contains the derived form with `12 of 18` and `steps ticked 0/52 (hand-written, NOT VERIFIED)` |
| 2 | Two results, two lines | row 1's plan and one with 3 of 18, in ONE case | the two clauses differ and each matches its input |
| 3 | Not declared | no keys | `tasks landed NOT DECLARED` and the labelled hand count |
| 4 | Unreadable | `landed_why` | the NOT READ form; never `0 of` |
| 5 | Text and page agree | rows 1, 3, 4 | the page's plan row holds the same clause as the text |
| 6 | An old snapshot | a plan dict with no new keys, replayed with `--snapshot` | row 3's form; no exception |
| 7 | `changes()` | previous 10 named, current 12 | one line `plan tasks named: <plan> 10 → 12 of 18`; the existing `plan progress:` line is unchanged |
| 8 | `--landed` | `python3 scripts/goal-tree.py --landed <a fixture plan>` with an injected merged log | prints row 1's clause, rc 0; rc 2 and `treat this as NOT RUN` when the log or the file is unreadable |
| 9 | The label uses the one constant | the hand count clause | built from `NOT_VERIFIED` |

- [ ] **Step 1:** cases 1 to 9. **Step 2:** self-test FAILS on them. **Step 3:** implement; add the one comment
      line to the wave-2 plan. **Step 4:** self-test rc 0.
- [ ] **Step 5:** Evidence, against the real tree, quoted in the pull request body:
      `python3 scripts/goal-tree.py --landed docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`.
      Expected: at least `12 of 18`, with 3 and 4 not among the not-named. The number may be higher than 12 by
      the time this runs; a number lower than 12 is a failure.
- [ ] **Step 6:** `python3 scripts/check-anchors.py`, `python3 scripts/check-docs.py` (a plan file changed), then
      the standard footer. [COORDINATOR]: tick backlog #999 `done` and append the growth row in the same pull
      request.

| Edit | Case that must go red |
|---|---|
| the plans block prints the bare `a/b` | row 1 (the label half) |
| `landed_text` prints `0 of N` for `landed_why` | row 4 |
| the page's plan row omits the clause | row 5 |
| `changes()` compares the hand count for the new line | row 7 |
| `--landed` exits 0 on an unread merged log | row 8 |

---

## Gates for each slice's pull request

Local, before the push: `--self-test` of every script the slice touched; `python3 scripts/check-plan-code.py
--mutate . --only <script>` for each; `python3 scripts/check-plan-code.py --anchors .`; the document guards
`ci.yml` lists; `python3 scripts/check-docs.py`; `python3 scripts/check-selftest-counts.py`. In CI: the pull
request's selected sweep. `python3 scripts/check-merge-ready.py --pr <N>` from the pull request's worktree decides
the merge.

- Slice A loosens nothing: `--record-agenda` becomes stricter. Evidence: Task 2 row 1 green, red under Task 2's
  first and fifth manifest edits.
- Slice B adds a failing step to CI and softens none. Expect merge-ready to read the `ci.yml` edit line by line;
  the `check-inventory (live)` step's rc 3 handling is unchanged. Evidence: Task 5 row 1 and Task 6 row 1.
- Slice C. Evidence: Task 8 row 1 green and red under its manifest; Task 9 step 5's line.

## Bounds this plan does not close

- **Slice A.** An agenda recorded before slice A reads `end NOT DECLARED` until Task 3 re-records it. `until` is
  the owner's local wall time with no zone; a snapshot read in another zone is judged against the wrong clock.
  A wrong `until` (a typo a week out) is believed. Nothing records a new agenda when one expires.
- **Slice B.** The guard knows the stops in `STOPS` and no others: a new gate that stops for the owner and is not
  registered is invisible to it, and nothing scans `ci.yml` for an rc rewritten to a warning. `check-merge-ready`'s
  HOLD is not registered (P6). The guard checks that an open ask with the right NAME exists, not that its text is
  about the stop. It reads the working directory's `docs/asks/`, so an untracked ask satisfies it locally and not
  in CI. An ask answered in one commit while the gate's own record is updated in a later one is red in between;
  that is intended.
- **Slice C.** A subject NAMING a task is not proof the task is complete: an amendment or a partial landing that
  spells the phrase exactly would be counted (PR #778 escapes only by its hyphen). A merge whose subject omits the
  phrase or the word `Task` is not seen: Tasks 1 and 2 of the wave-2 plan read as not named today, and whether
  they landed is not established by this plan. Only the newest 500 subjects of `origin/master` are read
  (`MERGED_DEPTH`), and only those ending in a pull-request number. Plans with no `lands-as:` line, which is every
  existing plan but one after Task 9, read NOT DECLARED. `check-plan-progress.py --status` still prints the hand
  count alone (P8).

## Later slices — named, not planned

| Work | Why not here |
|---|---|
| The third `--done-when` form: a ledger entry finished when a plan's task is named by a merge (the 12-18 plan's P3) | consumes `plan_landed`; changes the ledger evaluator, a separate review |
| A scan of `ci.yml` for any step that turns a non-zero rc into a warning without a registered stop | a class guard over workflow text, with its own false-positive corpus |
| `lands-as:` backfilled onto the open plans that have merged tasks | per-plan judgment of the right phrase; [COORDINATOR] work, no code |
