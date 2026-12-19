# The goal tree's "All steps" becomes one dated timeline and a real nested list — implementation plan (backlog #969)

> **Anchor:** `goal-tree` — **ADR:** none
> **Goal:** Shows every thread of work under the owner request it serves, what waits on the owner, and which plans are not ticked closed.

**Status:** 🟠 current — DRAFT plan, written 2026-12-17 at `073c40b33` from backlog #969 (the row is the spec; the
owner's requests of 2026-12-14 at 15:24, 15:27, 15:33 and 15:42). DRAFT pending dual review: Phase 2, dual
adversarial review to convergence or the round cap (`docs/review-method.md` §0 Q4c) before any task is dispatched.
Round 1 folded 2026-12-17 (`docs/reviews/coordinator/goal-tree-timeline-plan-r1-coordinator.md`): undated groups are
refused when recording and never placed under a day; rows closed with no merge are dated from `docs/backlog.md`'s
log; one zone and a fixed build cutoff; the build fetches. Round 2 folded 2026-12-17
(`docs/reviews/coordinator/goal-tree-timeline-plan-r2-coordinator.md`): a stored undated group is shown under the
date its agenda was RECORDED (the row's words); the build is one AWARE instant end to end; merge commits' diffs are
read; every date endpoint is checked against the year it resolves to when recording. **Phase 6 redesign folded
2026-12-17** (`docs/reviews/architecture-review-2026-12-17-goal-tree-timeline.md`, the fold
`docs/reviews/coordinator/goal-tree-timeline-plan-p6-fold.md`): the house zone is gone. **Round 4 folded
2026-12-17 to candidate D** (`docs/reviews/coordinator/goal-tree-timeline-plan-r4-coordinator.md`): the `Clock` is
gone too — no aware datetime anywhere in the agenda or the timeline; every time is the script's own naive stamp
string (git's dates read with `--date=format-local`), a day is a stamp's first ten characters, an age a naive
subtraction, and the two bounds that follow are said on the page. Nothing is built.

> **For agentic workers:** REQUIRED SUB-SKILL: `superpowers:subagent-driven-development` — a NEW subagent per
> task, per fold and per review round. Steps use checkbox (`- [ ]`) syntax. Read backlog #969 whole before
> writing code (`grep -n '^| 969 ' docs/backlog.md`): the plan states decisions, the row states the request.

**Goal:** On the goal-tree page, the agenda's "All steps" section is ONE timeline around the day the page was
BUILT: what landed on each of the past X days, and what is planned for the next Y days. Every heading is a date
the page computed. Each step is a list item that wraps, with its status, the keys it reads and its goals as
indented child lines.

**Architecture:** Everything is in `scripts/goal-tree.py`. Three layers, each pure and each under cases.
(1) **Dates:** `dated_when` reads a dated group heading, `when_dates` gives it a year, and `day_heading`,
`range_heading` and `undated_heading` write every heading from real dates and the build's stamp. The build's
time is ONE naive stamp string, `build_at` — the second stamp `read_clock` already writes — checked by `_build`;
a day is its first ten characters and an age is a naive subtraction of two stamps. (2) **Nodes:**
`step_nodes` is the ONE source of the steps for `--print` and the page; `steps_html` renders it as nested lists.
(3) **Timeline:** `read_landed` fetches, then reads master's commits and the rows `docs/backlog.md` closed, up to
the build's stamp; `past_items` dates what was done, and
`timeline` joins done and planned into day groups that `timeline_html` and `timeline_lines` render. The agenda
log's record shape does not change, and the snapshot gains only optional keys.

**Tech stack:** Python 3.12, standard library only; the script's own `--self-test` with `case(name, got, want)`;
page JavaScript as a string constant checked under `node`, the way `SINCE_JS` is; mutations in
`scripts/mutations/goal-tree.json`, pinned in `scripts/mutations/expected_mutations.py`.

**Spec:** backlog #969 in `docs/backlog.md`. Context only: backlog #968 (the transcripts executive summary),
backlog #499 and backlog #509 (the agenda and its digest), backlog #970 (a step's declared status source).

## What was read and measured for this plan (2026-12-17, at `073c40b33`)

| Claim | Value | How |
|---|---|---|
| Where a heading comes from today | `WHEN_RE = re.compile(r"^## (\S.*)$")`; `parse_agenda` stores `m.group(1).strip()` as each step's `when`; `agenda_step_items` emits it as a `("when", …)` item, unchanged | read in `scripts/goal-tree.py` |
| Where the one-line items come from | `agenda_html` joins `agenda_step_items` into `<pre class="tree">` right after `<h3>All steps</h3>`; a step line is `n. glyph text — detail → goals` | read |
| Where past work is shown | `agenda_history` (newest first), rendered under `<details class="fold agenda-hist-all">` "Earlier agendas (N)", each agenda's steps in a `<pre class="tree">` | read |
| The agenda log's record shapes | `agenda`: `at`, `change_if`, `id`, `kind`, `steps`, `window`; a step: `refs`, `text`, `when`. `replaced`: `at`, `kind`, `of`, `states`; a state: `n`, `state`. `tick`: `at`, `kind`, `of`, `step`. Every `at` is 16 characters (`MINUTE_FMT`) | the KEYS of `.claude/agenda-log.jsonl` counted by a script; no content was printed or copied |
| Tick times are dropped on read | `agendas()` appends only `rec["step"]` to `ticked`; `derive_agenda` and `agenda_history` carry no tick time | read |
| Stored headings that start with a digit | 0 of 74 distinct headings; 0 match the dated form | counted over the log, shapes only |
| What a snapshot stores about merges | per thread, `merged_at`; no list of every merged PR. `collect` reads `git log origin/master -n500` with `--date=format-local:` and `--format=%h%x09%cd%x09%s` | read (`collect`, `derive`) |
| What must never be stored | a value that depends on the moment the tree is DRAWN (the comment above `MINUTE_FMT`: the bucket is never stored) | read |
| The build clock reaches the agenda (BEFORE this plan) | `render_page` calls `agenda_html(newest, built if judge is None else judge)`; Task 3 passes the build stamp beside it | read |
| The suite today | 852 of 852 cases, 49 s wall clock; mutation pin 832 | `python3 scripts/goal-tree.py --self-test`; `expected_mutations.py` |
| Mutations whose anchor a task REMOVES | 7 (listed in *Global constraints*); `collect` is no longer edited, so backlog #497's anchor stays | r1 fold: every anchor in `scripts/mutations/goal-tree.json` resolved against the functions each task rewrites (`agenda_step_items`, `agenda_html`'s All-steps and history joins, `render_text`'s call) |
| The subject form of a batch | `REF_RE` reads one key per prefix: `(backlog #493 #940 #941 #942) (#742)` gives `backlog 493` only | r1 Claude H2, re-read in `page_markup.KEY_REF` |
| Rows closed with no merge naming them | over the 30 days to `073c40b33`: 142 commits touched `docs/backlog.md`; 135 row closes (a `+` line classified `done`, its `-` line not); **59** of them in a commit whose subject does not name the row (one audit commit closed 31). `git log -p --unified=0` over the file took 1.8–2.7 s | a measuring script over `git log origin/master --since=30d -p --unified=0 -- docs/backlog.md`, statuses through `backlog_status.classify` |
| The build clock | `main.read_clock` is the process's naive local clock; `--page` alone never calls `collect`, so nothing fetches | read |
| Row closes that only a merge commit's diff holds | over the 60 days to `073c40b33`: **0** merge commits on master (first-parent or not; the newest of 82 merges ever is 2026-07-30); `git log -p` of `docs/backlog.md` read 323 commits and 215 closes in 2.57 s, `-m --first-parent` and `--first-parent --diff-merges=first-parent` the same 215 (set difference empty both ways) in 2.32 s and 2.41 s | r2 fold, a measuring script over the three `git log` forms, statuses through `backlog_status.classify` |
| The code blocks marked RUN below | executed against the worktree's `scripts/goal-tree.py` with all 27 `# REPLACE`/`# WITH` edits applied to a copy (R4 fold, candidate D): 40 of 40 cases passed under the default zone, `TZ=UTC` and `TZ=Asia/Tokyo`; the copy's whole `--self-test` 847 of 853 in each zone, the 6 being Task 3 Step 4's list (*Self-review*) | the extract-and-run script in the scratch directory |

## Decisions this plan makes

1. **A date is read from the heading text, where it is rendered; the record does not change.** A step's `when`
   stays the string the coordinator wrote. `when_dates(when, recorded)` reads the date at derive and render time.
   No migration, and a log written before this plan reads by the same rule.
2. **The dated form is `## MM-DD`, or `## MM-DD..MM-DD`, then an optional label.** The year is the one that puts
   the first date nearest the agenda's recorded time, and that year must hold BOTH ends within 183 days of it
   (`02-29` recorded in 2026 or 2027 is no date: no 02-29 is that near). A range is at most 31 days, which is also
   what refuses a reversed range (`12-18..12-15` reads as 363 days).
3. **`parse_agenda` refuses a heading that starts with a digit and is not a date.** No stored heading starts with
   a digit (measured), so no recorded agenda is affected. A reader never raises on a stored heading.
4. **An undated heading is REFUSED when recording, and so is a date the resolved year does not hold**
   (`parse_agenda(text, recorded=<the clock>)`, from `main`'s `--record-agenda` only: `## later`, `## 02-29` in
   2026 and `## 02-28..02-29` in 2026 are refused). A STORED undated group is shown, as the row says, **under the
   date its agenda was RECORDED, labelled when it was written and how many days ago, never as today**: its own
   group headed `Mon 12-14 (undated plan, written 12-14 15:02, 3 days ago)`, with no relative word even when it
   was written on the build's day, band `always`; its own words sit on a sub-line, `its own heading said "today" —
   not a date this page computed`. It is never joined to Today's group or a past day's. See *Open decisions* 1.
5. **Every relative word is computed from the BUILD stamp.** A caller with no build stamp (`build_at=None`) gets
   headings with no relative word at all, never one computed from the snapshot's or the agenda's time. A function
   that takes `build_at` given anything but `None` or a `str` RAISES `TypeError`, and a `str` that is not a stamp
   `ValueError` (`_build`).
6. **Master's merges are read at BUILD time and are never stored in a snapshot.** `read_landed` FETCHES
   (`git fetch --quiet origin ASK_FETCH_REFSPEC`, 60 s), names `origin/master`'s tip, then reads the log between
   midnight X days before the build's day (`day_start(build_at, X)`) and the build's own stamp, both naive strings
   git reads in the zone it prints with (`--date=format-local`). A failed fetch is said on the page and the past days are
   marked NOT COMPLETE. When the tip differs from the snapshot's `head`, the page says the plan's states are the
   snapshot's. Storing a sliding window would log a new snapshot each time a merge left it.
7. **A step that declares a status source is not listed as done; its merge is.** Past groups list merges, hand
   ticks, and steps dated only by their agenda's replacement. The plan groups show a step's live state.
8. **A done item sits under its FIRST goal in tree order** and names its other goals on its line. An item no goal
   names sits under "no goal".
9. **The current plan is never hidden by the window.** X hides past days of done work; Y hides plan groups that
   start after it. An undated or overdue plan group is always shown, as its OWN group: a single-day plan joins a
   day group only for today or a later day, so a past day's group holds done work alone.
10. **`--print` keeps one line per step.** Its headings and its past days come from the same functions as the
    page's; only the page gets nested lists (the row's complaint is the page's `<pre>`).
11. **The "Earlier agendas" fold stays** (owner 2026-11-04: kept for analytics) and its steps become a list too.
12. **The build has ONE time, a naive stamp `build_at`** (Phase 6 candidate D, the R4 fold). `main`'s
    `read_clock` writes it exactly as today (`strftime(SECOND_FMT)` of the reading, never converted) and keeps it;
    nothing makes an aware datetime. Every stamp — stored, built, or git's under `--date=format-local` — is wall
    time in this process's zone, the script's convention since it began. A day is `stamp[:10]`; midnight X days
    back is `day_start(build_at, X)`; an age is `read_stamp(b) - read_stamp(recorded)`. The cutoff is `build_at` at
    second precision: `--until=` it, and a row after it is dropped in Python too, by a string compare. **There is
    no house zone and no injected zone.** Two bounds follow, and the page says both (below, and Task 8 rule 8).
13. **A subject names every key after its prefix.** `subject_keys` expands `backlog #A #B, #C and #D`; it places a
    merge under every goal any key names, once, and is the key set rule 7.4 excludes.
14. **A backlog row closed with no merge naming it is dated by `docs/backlog.md`'s own log** (`parse_closes`): one
    `row` item, `backlog #N closed`, dated_by `closed in docs/backlog.md on master`, unless the closing commit is a
    listed merge whose subject keys already name the row. Both logs walk master's FIRST-PARENT line, and the patch
    log diffs a merge against its first parent (`--diff-merges=first-parent`), so a close that only a merge commit
    carries is read (r2 Codex H2; 0 such merges in the last 60 days, measured, and no cost measured). Output the
    parser does not recognise is `closes_why` (NOT READ), never an empty list.

## Bounds (candidate D, the R4 fold — written down, and shown on the page)

Both are constants in the script (`AGE_BOUND`, `CUT_BOUND`, Task 2), and both are said where the reader of an age
warning sees them: `AGE_BOUND` ends every age warning (Task 2, 2.4/2.4b) and both are lines of the timeline's
notes (Task 8 rule 8, case 8.15).

- **(a) An age is up to one hour off across a daylight-saving change.** An age is the naive difference of two wall
  stamps, so a plan written before a change and paged after it is aged by wall time, an hour more or less than
  elapsed time. Case 2.4b states it.
- **(b) A merge inside the repeated hour can sit on the wrong side of one build's cut.** In the fall-back hour a
  wall time names two instants; git prints both as the same naive stamp, and the cut compares wall times. Case
  6.4b states it.

## Decided now (Phase 6, "what did we decide that isn't written down")

1. A stored stamp means wall time in the WRITER's process zone. **A reader who travels** (a log written under one
   `TZ`, paged under another) sees stamps as written, shifted by the difference: decided acceptable, not bounded
   on the page (one owner, one machine; the R4 fold moved it here from the bounds).
2. "House" is moot: there is no house zone and no injected zone.
3. No `zoneinfo` import and no `tzdata` requirement: nothing here names a zone.
4. The page is never built in CI; CI runs only the suite, whose result no zone changes (each case is zone-free or
   sets `TZ` in its own subprocess).
5. The fall-back hour's ambiguity is bound (b), said on the page.
6. `judge` is a second reading of time: headings and ages obey the build stamp; `now` and `judge` keep their
   existing consumers unchanged.
7. A done item's day comes from naive stamps only — a stored stamp (tick, replacement) or the one git wrote (a
   landed row) — one form, one sort (Task 7).
8. A mutation must die in every zone; one that needs a zone to die is not added (T6e is retired).

## Global constraints

- **Privacy.** The repository is PUBLIC and `.claude/agenda-log.jsonl` is local. No agenda text from it appears
  in a case, a manifest, a commit message, a review or this plan. Fixtures are synthetic.
- **FAILS IF (the row), each with its case:** a heading shows a relative word without its computed date (2.1,
  2.3, 2.5, 3.2 — including the unreadable-time fixture); a relative word is computed against an agenda's write
  time (2.6, 3.3, 3.8); a PR merged in the past X days is missing (6.4, 8.2, 8.3, 8.11, 8.12; Task 9 compares SHA sets);
  a planned step appears under a date it was not planned for (1.7, 1.7b, 1.8, 2.3, 8.4, 8.6b); an agenda older than
  24 h renders without its recorded date and a warning (2.4, 2.4b, 2.4d, 3.4); a step's status or goals render on its title's
  line (5.1, 8.13); an item line does not wrap (3.6 for S1's `<pre>`, 5.3 for every `li` of the section).
- **No stored value depends on the build moment.** The agenda log's records do not change; a NEW record must date
  every group (Decision 4). The snapshot gains only `parts` (per step) and `ticked_at`
  (per agenda), both OPTIONAL: `snap_agenda` and `snap_history` accept their absence and refuse a wrong shape.
- **ONE source for the text and the page.** `step_nodes` and `timeline` feed both renders.
- **No case's result depends on the machine's zone.** Every case is zone-free (string stamps, a fake `run`, a
  naive injected reading) except 2.11, 2.12 and 7.9, which run a subprocess and set `TZ` themselves; the R4 fold
  ran every block under the default zone, `TZ=UTC` and `TZ=Asia/Tokyo`.
- **Every mutation named in a task is seen RED by hand first** against the case it names, then added to
  `scripts/mutations/goal-tree.json`. Local runs are PARTIAL: `python3 scripts/check-plan-code.py --mutate .
  --only scripts/goal-tree.py`. Run `python3 scripts/check-plan-code.py --anchors` after every task.
- **The suite's time.** 852 cases take 49 s (measured). Every mutation re-runs the suite, so the plan's **61** new
  mutations (T1 8, T2 10, T3 6, T4 3, T5 6, T6 10, T7 6, T8 12 — counted from the tasks' tables after the R4 fold;
  every one dies in every zone, Phase 6 not-written-down 8)
  add predicted sweep seconds that `check-sweep-growth.py` judges on each slice's PR.
- **Seven existing mutations lose their anchor and are RE-BOUND, each seen red by its own case; their count does
  not change.** Task 3: *"the text output drops the agenda block (backlog #499, the call site)"* (`render_text`'s
  `ag = agenda_lines(snap)` gains `built`) and *"#509 r1 Codex L2: the page drops the first line of All steps"*
  (its `agenda_step_items(snap, ag)` call gains the build stamp; it is re-bound again in Task 5). Task 5: *"agenda group labels render as plain step text, not titles (owner 11-11 14:52)"*, *"a group is told
  from a step by indentation again (PR #559 r1)"*, *"a group title is not escaped (PR #559 r1)"*, *"#509: the step
  line drops its goal (owner 2026-11-05)"* (the `goal = (" → "…` line of the page), and *"earlier-agenda wrapper
  closes after the first row (PR #669 r1)"* (`"</pre></details>")`). Confirmed still bound after their task, by
  `check-plan-code.py --anchors`: *"the page omits the earlier agendas"*, the CSS *"the group title loses its
  accent style rule (PR #559 r1)"*, `agendas`' replay-record mutation, and `_agenda_body_lines`' print anchors.
- **The docstring's case count** (`--self-test  # 852 cases`) is set to the total the suite prints, in each task.
- **Shared ledgers are the coordinator's at landing:** `docs/backlog.md`, `expected_mutations.py` (832 + 61 =
  **893**, raised per slice by that slice's count: S1 +24, S2 +9, S3 +28), `scripts/sweep-growth.jsonl`.
- **Concurrency.** Branch `prune-batch-landed` (backlog #982, unmerged) edits `list_checkouts`,
  `parse_worktree_list`, a block in `_cases_815` and the docstring's case-count line. No task here reads or
  edits those functions. The merge is expected to be mechanical: one conflict on the case-count line (take the
  suite's printed total) and one on the pin in `expected_mutations.py` (add both deltas).

## Slices

| Slice | Tasks | Branch | Ships alone because |
|---|---|---|---|
| S1 honest dates | 1, 2, 3 | `timeline-s1-dates` | the section keeps its shape; every heading becomes a computed date, an undated stored group says so instead of sitting under a day, a new agenda must date its groups, an old plan carries a warning, and the `<pre>` wraps. This alone ends the measured misreading |
| S2 the nested list | 4, 5 | `timeline-s2-list` | markup and one optional snapshot key; headings and data are S1's |
| S3 the timeline | 6, 7, 8, 9 | `timeline-s3-timeline` | adds the past days, the window and the controls on top of S1's headings and S2's list |

In order. Each slice's tasks edit one file and run in order. ⛔ **Row 969 is ticked only when S3 lands**: its
FAILS IF about past merges needs S3's timeline, and S1 and S2 do not claim it. Each slice's PR states which of
the row's clauses it meets (below); a clause a slice meets stays met in every later slice (its case stays).

**FAILS IF, per slice (what a reviewer observes on a built preview):**

- **S1** (meets: computed headings, build stamp not write time, no step under a day it was not planned for,
  the 24 h warning, wrapping): a heading between `<h3>All steps</h3>` and the next `<h3>` or `<details>` holds
  "today", "yesterday", "tomorrow" or "this week" with no `MM-DD` in the same heading; or an undated group's title
  holds a relative word, or is not led by the weekday and date its agenda was recorded; or `--record-agenda`
  accepts `## later` or `## 02-29` in a year with no 02-29; or a plan recorded more than 24 h before the build shows no
  `⚠ this plan was written`; or the CSS rule for `section.agenda pre.tree` lacks `white-space:pre-wrap` and
  `overflow-wrap:anywhere`.
- **S2** (adds: status and goals on their own lines): `<pre` occurs anywhere inside `<section class="agenda">`; or
  a `.st-title` element holds anything but the step's escaped text; or a `section.agenda li` has no
  `overflow-wrap:anywhere` rule.
- **S3** (adds: past merges, row closes, the window; the row's whole FAILS IF): the SET of shas that `git log
  --first-parent origin/master --since=<midnight 7 days before the build's day> --until=<the build's stamp>` (with `--date=format-local`) lists is not a subset of the
  page's `data-sha` values on MERGE items (`data-kind` `pr` or `commit`) in groups that are not hidden, or the two
  counts differ; or a row close `parse_closes` reads over that window is not a `data-kind="row"` item; or a step under a dated heading sits in a day group of another date; or a
  done item's status or goals sit on its title's line; or the Done heading does not name the tip it read and
  whether it fetched; or changing "Past" on the page shows no further day.

## Review focus

Eight inputs the row implies and its FAILS IF does not name. Each has a case in the task that owns the code.

1. **A plan recorded just before the new year** (`## 01-02` recorded 12-29; `## 12-30..01-02`). Expected: the
   year nearest the recorded time, and a range that crosses the year (1.3).
2. **A heading that looks like a date and is not** (`## 13-01`, `## 12-18..12-15`, `## 3 things first`).
   Expected: refused when recording, naming the line and the form (1.6); read as undated if already stored (1.2).
3. **Master not readable at build** (no `origin/master`, git fails), **or not fetched** (offline). Expected: the
   past days say `merges on master NOT READ` (or `NOT fetched at this build`) and that they are not complete;
   never an empty "nothing landed" (8.5, 8.11, 8.12).
4. **A direct commit with no PR, and a merge no goal names.** Expected: both listed on their day, the second
   under "no goal" (6.1, 6.3, 8.2).
5. **A snapshot taken before this plan** (no `parts`, no `ticked_at`), and one whose new keys have a wrong shape.
   Expected: the first renders; the second is MALFORMED, said in the section (4.3, 7.3).
6. **A window of 0 days, and a blank number field.** Expected: today and the current plan still show; a blank or out-of-range field is clamped and said (8.6, 8.1c).
7. **A build in another zone, at midnight, across DST.** The day is the stamp's own first ten characters, so no
   zone moves it: the same stamps give the same days under PST, UTC and Tokyo (2.11, 2.12, 7.9, each setting
   `TZ` in a subprocess); a merge after the build's stamp is not listed (6.4); an age across fall-back is wall time
   and says bound (a) (2.4b); a merge in the repeated hour is placed by wall time and the page says bound (b)
   (6.4b, 8.15).
8. **A batch subject** `(backlog #493 #940 #941 #942) (#742)` and an audit commit closing 31 rows. Expected: every
   key places the merge, once; each closed row is one `row` item (6.1b, 6.3, 6.6, 7.7, 7.8).

---

## S1 — honest dates

### Task 1: the dated heading

**Files:** Modify `scripts/goal-tree.py`: new constants and two functions right above `parse_agenda`; one branch
of `parse_agenda`; `parse_agenda`'s docstring example (its `## today` becomes `## 11-05`, `## after the reset`
becomes `## 11-06..11-08 after the reset`, and a line saying an undated heading is still accepted). Cases in a
new `_cases_969(case)` beside `_cases_815`, called where `_cases_815` is called.

**Interfaces — produces:** `dated_when(when: str) -> tuple[tuple[int, int], tuple[int, int], str] | None`;
`when_dates(when: str, recorded: str) -> tuple[date, date, str] | None`; `WHEN_FORM: str`;
`parse_agenda(text, recorded=None)` — `recorded` given means RECORDING.

- [ ] **Step 1: write the cases (they fail: the names do not exist)**

```python
# RUN: cases
D = _dt.date
case("969 1.1 `MM-DD` is one day, `MM-DD..MM-DD` a range, and the text after it is the label",
     [dated_when("12-15"), dated_when("12-15..12-18"), dated_when("12-15..12-18 until the weekly reset"),
      dated_when(" 12-15 "), dated_when("12-30..01-02"), dated_when("02-29")],
     [((12, 15), (12, 15), ""), ((12, 15), (12, 18), ""), ((12, 15), (12, 18), "until the weekly reset"),
      ((12, 15), (12, 15), ""), ((12, 30), (1, 2), ""), ((2, 29), (2, 29), "")])
case("969 1.2 a heading that is not a date is UNDATED, never an error: words, a date no calendar holds, a "
     "reversed range, a range over 31 days, a date fused to a word, an ISO date",
     [dated_when(w) for w in ("today", "this week", "13-01", "02-30", "12-18..12-15", "12-15..01-20",
                              "12-15evening", "2026-12-15")], [None] * 8)
case("969 1.3 the year is the one nearest the agenda's recorded time, and a range may cross the new year",
     [when_dates("12-15", "2026-12-14 15:02"), when_dates("01-02", "2026-12-29 09:00"),
      when_dates("12-30..01-02 x", "2026-12-29 09:00"), when_dates("12-30", "2027-01-02 09:00")],
     [(D(2026, 12, 15), D(2026, 12, 15), ""), (D(2027, 1, 2), D(2027, 1, 2), ""),
      (D(2026, 12, 30), D(2027, 1, 2), "x"), (D(2026, 12, 30), D(2026, 12, 30), "")])
case("969 1.4 undated, an unreadable recorded time, 02-29 with no leap year within 183 days, or a range whose "
     "last day the resolved year does not hold: None, never a guess",
     [when_dates("today", "2026-12-14 15:02"), when_dates("12-15", "t"), when_dates("02-29", "2026-02-20 09:00"),
      when_dates("02-29", "2027-02-20 09:00"), when_dates("02-28..02-29", "2026-02-20 09:00"),
      when_dates("02-29", "2028-02-20 09:00")],
     [None] * 5 + [(D(2028, 2, 29), D(2028, 2, 29), "")])


def _bad969(text):
    try:
        parse_agenda(text)
    except Malformed as exc:
        return str(exc)
    return "ACCEPTED"


case("969 1.5 a dated and an undated heading are both recorded exactly as written",
     [st["when"] for st in parse_agenda("window: w\n## 12-15..12-18 until the reset\n- a\n## later\n- b\n")["steps"]],
     ["12-15..12-18 until the reset", "later"])
case("969 1.6 ⛔ a heading that starts with a digit and is not a date is REFUSED, naming its line and the form",
     [("line 2" in _bad969(f"window: w\n## {w}\n- a\n"), "MM-DD" in _bad969(f"window: w\n## {w}\n- a\n"))
      for w in ("13-01", "12-18..12-15", "2026-12-15", "3 things first")], [(True, True)] * 4)
```

- [ ] **Step 2: run `python3 scripts/goal-tree.py --self-test`** — expected: a `NameError` on `dated_when`.

- [ ] **Step 3: add the constants and the two functions above `parse_agenda`**

```python
# RUN: impl
# backlog #969: a group heading may carry the DATE it plans for. `## 12-15`, `## 12-15..12-18`, then an optional
# label. The record keeps the heading as written; the date is read from it wherever it is rendered.
DATED_WHEN_RE = re.compile(r"^(\d\d)-(\d\d)(?:\.\.(\d\d)-(\d\d))?(?:\s+(\S.*))?$")
WHEN_SPAN_MAX = 31      # days. A reversed range (`12-18..12-15`) reads as 363 days, so this refuses it too
WHEN_NEAR_MAX = 183     # days: the resolved first day is within half a year of the recorded day, or it is no date
WHEN_FORM = ("a group heading that starts with a digit is a date: `## MM-DD` or `## MM-DD..MM-DD` (at most "
             f"{WHEN_SPAN_MAX} days), then an optional label")


def dated_when(when: str):
    """PURE. A dated heading -> ((month, day), (month, day), label); None for any other text. Never raises."""
    m = DATED_WHEN_RE.match(when.strip())
    if not m:
        return None
    a = (int(m[1]), int(m[2]))
    b = (int(m[3]), int(m[4])) if m[3] else a
    try:
        first, last = _dt.date(2024, *a), _dt.date(2024, *b)     # 2024 is a leap year, so 02-29 is a date
    except ValueError:
        return None
    if (last - first).days % 366 > WHEN_SPAN_MAX:
        return None
    return a, b, (m[5] or "").strip()


def when_dates(when: str, recorded: str):
    """PURE. A heading and the time its agenda was recorded -> (first day, last day, label), or None when the
    heading is undated, `recorded` is not a time, or no year within WHEN_NEAR_MAX days holds BOTH ends (`02-29`
    recorded in 2027 is no date: the nearest 02-29 is a year away). The year is the one that puts the first day
    NEAREST the recorded day; a last day before the first is in the following year."""
    got = dated_when(when)
    if got is None:
        return None
    a, b, label = got
    try:
        base = _dt.datetime.strptime(str(recorded)[:16], MINUTE_FMT).date()
    except ValueError:
        return None
    near = []
    for year in (base.year - 1, base.year, base.year + 1):
        try:
            near.append(_dt.date(year, *a))
        except ValueError:
            pass
    if not near:
        return None
    first = min(near, key=lambda d: abs((d - base).days))
    if abs((first - base).days) > WHEN_NEAR_MAX:
        return None
    try:
        last = _dt.date(first.year, *b)
        if last < first:
            last = _dt.date(first.year + 1, *b)
    except ValueError:
        return None
    return first, last, label
```

- [ ] **Step 4: in `parse_agenda`, refuse a digit-led heading that is not a date, and, when RECORDING, an undated one or a date the resolved year does not hold.** Two replacements (the run script applies both to an in-memory copy and finds each old text once):

```python
# REPLACE (parse_agenda's signature)
def parse_agenda(text: str) -> dict:
```

```python
# WITH
def parse_agenda(text: str, recorded: str | None = None) -> dict:
```

```python
# REPLACE (parse_agenda's heading branch)
        elif (m := WHEN_RE.match(line)):
            when = m.group(1).strip()
```

```python
# WITH
        elif (m := WHEN_RE.match(line)):
            when = m.group(1).strip()
            if when[:1].isdigit() and dated_when(when) is None:
                problems.append(f"line {i}: {WHEN_FORM}: {line!r}")
            elif recorded is not None and dated_when(when) is None:
                problems.append(f"line {i}: an agenda recorded from now on dates every group (backlog #969); "
                                f"{WHEN_FORM}: {line!r}")
            elif recorded is not None and when_dates(when, recorded) is None:
                problems.append(f"line {i}: no such day in the year it resolves to from {str(recorded)[:16]}; "
                                f"{WHEN_FORM}: {line!r}")
```

  `main`'s `--record-agenda` path calls `parse_agenda(text, recorded=read_clock()[0])` — the same clock the
  record is stamped with, read once more BEFORE `collect` so a refused agenda fetches nothing (BOUND: the two
  readings are seconds apart; they resolve a different year only for a date 183 days away, which both refuse or
  both accept but at a new-year edge). Every READER (`agendas`, the replay, `snap_agenda`) passes no `recorded`,
  so a stored `## g` still reads.

```python
# REPLACE (main: --record-agenda checks dates against its own clock, before any fetch)
            ag = parse_agenda(text)
```

```python
# WITH
            ag = parse_agenda(text, recorded=read_clock()[0])
``` The two agenda files the suite RECORDS
  through `main` (the `AG` text written to `agenda.txt`, and `agenda2.txt`'s `## g`) are written dated —
  `AG.replace("## today", "## 11-04").replace("## after", "## 11-05..11-08 after")` and `## 11-05` — and
  their assertions are unchanged; the `parse_agenda(AG)` cases keep `AG` as it is.

```python
# RUN: cases
def _bad969d(text, recorded="2026-12-14 15:02"):
    try:
        parse_agenda(text, recorded=recorded)
    except Malformed as exc:
        return str(exc)
    return "ACCEPTED"


case("969 1.7 ⛔ RECORDING refuses an undated group, naming its line, the form and THIS rule's own words (r3 "
     "CLAUDE M3: the year branch also names line and form); a READER still accepts it",
     [("line 4" in _bad969d(f"window: w\n## 12-15\n- a\n## {w}\n- b\n"),
       "MM-DD" in _bad969d(f"window: w\n## 12-15\n- a\n## {w}\n- b\n"),
       "dates every group" in _bad969d(f"window: w\n## 12-15\n- a\n## {w}\n- b\n"))
      for w in ("later", "today", "tomorrow")]
     + [_bad969d("window: w\n## 12-15\n- a\n## 12-16..12-18 later\n- b\n"),
        [st["when"] for st in parse_agenda("window: w\n## later\n- b\n")["steps"]]],
     [(True, True, True)] * 3 + ["ACCEPTED", ["later"]])
case("969 1.7b ⛔ RECORDING checks every end against the year it resolves to: 02-29 and 02-28..02-29 recorded in "
     "2026 are refused, naming the line; 02-29 recorded in 2028 is accepted (r2 Codex H4, M1)",
     [("line 2" in _bad969d("window: w\n## 02-29\n- a\n", "2026-02-20 09:00"),
       "line 2" in _bad969d("window: w\n## 02-28..02-29 x\n- a\n", "2026-02-20 09:00")),
      _bad969d("window: w\n## 02-29\n- a\n", "2028-02-20 09:00")],
     [(True, True), "ACCEPTED"])
```

  **1.8** (needs `main`, NOT RUN at plan time) `main(["--record-agenda", f])` with `## later` in `f` prints
  `MALFORMED —` naming line and form, returns 1, and the agenda log gains no record.

- [ ] **Step 5: run the suite** — expected: every case passes, 861 in all (1.1–1.8 with 1.7b). Set the docstring's count.

- [ ] **Step 6: mutations, each seen red, then added to the manifest**

| Mutation | Edit | Dies on |
|---|---|---|
| T1a a reversed or over-long range is a date | `% 366 > WHEN_SPAN_MAX` → `% 366 > 366` | 1.2 |
| T1b the year is always the recorded year | `key=lambda d: abs((d - base).days)` → `key=lambda d: d.year != base.year` | 1.3 |
| T1c a range never crosses the year | `if last < first:` → `if False:` | 1.3 |
| T1d a digit-led non-date is recorded | `if when[:1].isdigit() and dated_when(when) is None:` → `if False:` | 1.6 |
| T1e recording accepts an undated group | `elif recorded is not None and dated_when(when) is None:` → `elif False:` | 1.7 |
| T1f `main` records without the date rule | `--record-agenda`'s `parse_agenda(text, recorded=read_clock()[0])` → `parse_agenda(text)` | 1.8 |
| T1g a date a year away resolves | `if abs((first - base).days) > WHEN_NEAR_MAX:` → `if False:` | 1.4 |
| T1h recording accepts a day the resolved year lacks | `elif recorded is not None and when_dates(when, recorded) is None:` → `elif False:` | 1.7b |

- [ ] **Step 7: commit** — `git add scripts/goal-tree.py scripts/mutations/goal-tree.json`, subject
  `Goal-tree timeline S1 (backlog #969): a group heading may carry its date`.

### Task 2: every heading is computed, against the build's own stamp

**Files:** Modify `scripts/goal-tree.py`: the functions below, right after `when_dates`. Cases in `_cases_969`.

**Interfaces — produces:**
`read_stamp(stamp) -> datetime | None` (the NAIVE wall time a stored `YYYY-MM-DD HH:MM[:SS]` names; no zone is
attached, read or assumed); `stamp_day(stamp) -> date | None` (the day a stamp NAMES: its first ten characters);
`_build(build_at) -> str | None`; `day_start(build_at, back=0) -> str`;
`day_heading(day: date, today: date | None = None) -> str`;
`range_heading(first: date, last: date, today: date | None = None, label: str = "") -> str`;
`undated_heading(recorded: str, build_at=None) -> str`; `undated_note(when: str) -> str`;
`plan_age_warning(recorded: str, build_at) -> str | None`;
`group_heading(when: str, recorded: str, build_at=None) -> str` (the one function a renderer calls);
`AGE_BOUND`, `CUT_BOUND` (the two written bounds, Decision 12).
`build_at` is the BUILD's own stamp (Decision 12): the `SECOND_FMT` string `main`'s `read_clock` wrote, or `None`
when the caller has none. **Every function that takes it opens with `_build(build_at)`, which RAISES `TypeError`
on anything but a `str` or `None` (a datetime, aware or naive, a date) and `ValueError` on a `str` that is not a
stamp** — nothing is converted, so no zone can enter (Phase 6 candidate D). There is no `Clock`, no `tzinfo`, no
`astimezone` and no `zoneinfo` anywhere in the agenda or the timeline: a day is a stamp's first ten characters, an
age is a naive subtraction of two stamps.

- [ ] **Step 1: write the cases.** Every case here is ZONE-FREE (naive strings in, strings out) except 2.12,
  which sets `TZ` itself in two children to show the results do not move with the machine's zone.

```python
# RUN: cases
D, T = _dt.date, _dt.date(2026, 12, 17)        # 2026-12-17 is a Thursday
_B = "2026-12-17 09:30:00"                     # backlog #969: the build's own stamp, as read_clock writes it


def _raises969(f, *a):
    """The name of the exception `f(*a)` raises, or "no error"."""
    try:
        f(*a)
    except Exception as exc:                       # noqa: BLE001 — the case reads WHICH exception
        return type(exc).__name__
    return "no error"


_U = _dt.timezone.utc
case("969 2.1 a day's heading is its weekday and date; today, yesterday and tomorrow say the word AND the date",
     [day_heading(T + _dt.timedelta(days=n), T) for n in (0, -1, 1, -3, 2)],
     ["Today — Thu 12-17", "Yesterday — Wed 12-16", "Tomorrow — Fri 12-18", "Mon 12-14", "Sat 12-19"])
case("969 2.2 a planned range says both ends, that it is planned, and its label; one day is that day's heading",
     [range_heading(D(2026, 12, 15), D(2026, 12, 18), T, "until the weekly reset"),
      range_heading(D(2026, 12, 18), D(2026, 12, 18), T)],
     ["Tue 12-15 – Fri 12-18 (planned, until the weekly reset)", "Tomorrow — Fri 12-18 (planned)"])
case("969 2.3 ⛔ an undated STORED group is shown under the date its agenda was RECORDED, labelled when it was "
     "written and how many days ago — never a relative word, not even when written on the build's day — and "
     "holds none of its own words; an unreadable recorded time is said",
     [undated_heading("2026-12-14 15:02", _B), undated_heading("2026-12-16 08:00", _B),
      undated_heading("2026-12-17 08:00", _B), undated_heading("t", _B), undated_note("today")],
     ["Mon 12-14 (undated plan, written 12-14 15:02, 3 days ago)",
      "Wed 12-16 (undated plan, written 12-16 08:00, 1 day ago)",
      "Thu 12-17 (undated plan, written 12-17 08:00, 0 days ago)",
      "undated plan, written at an unreadable time (t)",
      'its own heading said "today" — not a date this page computed'])
case("969 2.4 a plan more than 24 h older than the BUILD carries a warning with its recorded time, the build's "
     "stamp and the written age bound; at 24 h exactly it does not, 15 s past it does; an unreadable recorded "
     "time is NOT KNOWN, never silent; with no build stamp there is no age",
     [plan_age_warning("2026-12-16 09:30", _B), plan_age_warning("2026-12-16 09:30", "2026-12-17 09:30:15"),
      plan_age_warning("2026-12-11 15:02", _B), plan_age_warning("t", _B), plan_age_warning("2026-12-16 09:30", None)],
     [None,
      "⚠ this plan was written 2026-12-16 09:30, 1 d 0 h before this page was built (2026-12-17 09:30); " + AGE_BOUND,
      "⚠ this plan was written 2026-12-11 15:02, 5 d 18 h before this page was built (2026-12-17 09:30); " + AGE_BOUND,
      "⚠ this plan's recorded time is unreadable (t): its age is NOT KNOWN",
      None])
case("969 2.4b ⛔ BOUND (a), measured: the age is WALL-CLOCK time, so across a daylight-saving change it is up to "
     "one hour off — 10-31 12:00 to 11-01 11:30 is 23.5 h (24.5 h elapsed where clocks fall back) and does not "
     "warn; 03-07 12:00 to 03-08 12:15 is 24.25 h (23.25 h elapsed where they spring forward) and warns",
     [plan_age_warning("2026-10-31 12:00", "2026-11-01 11:30:00"),
      plan_age_warning("2026-03-07 12:00", "2026-03-08 12:15:00")],
     [None, "⚠ this plan was written 2026-03-07 12:00, 1 d 0 h before this page was built (2026-03-08 12:15); "
      + AGE_BOUND])
case("969 2.7 ⛔ (C1) a naive datetime, an aware datetime and a date handed as the build time each RAISE "
     "TypeError; a str that is not a stamp RAISES ValueError — nothing is converted",
     [_raises969(f, "2026-12-16 09:30", bad)
      for f in (plan_age_warning, undated_heading)
      for bad in (_dt.datetime(2026, 12, 17, 9, 30), _dt.datetime(2026, 12, 17, 17, 30, tzinfo=_U), T)]
     + [_raises969(group_heading, "12-17", "2026-12-14 15:02", _dt.datetime(2026, 12, 17, 9, 30))]
     + [_raises969(f, "2026-12-16 09:30", "t") for f in (plan_age_warning, undated_heading)],
     ["TypeError"] * 7 + ["ValueError"] * 2)
_n969 = (_dt.datetime(2026, 12, 17, 9, 30, 15), _dt.datetime(2026, 6, 2, 3, 4, 5))
case("969 2.8 ⛔ a stamp reads back as the NAIVE wall time that wrote it, at two distinct times; a plan written "
     "at X is 30 h old to a build at X + 30 h (warns) and 20 h old to one at X + 20 h (silent)",
     [[(read_stamp(t.strftime(SECOND_FMT)) == t, read_stamp(t.strftime(SECOND_FMT)).tzinfo) for t in _n969],
      plan_age_warning("2026-12-17 09:30", (_n969[0] + _dt.timedelta(hours=30)).strftime(SECOND_FMT)) is not None,
      plan_age_warning("2026-12-17 09:30", (_n969[0] + _dt.timedelta(hours=20)).strftime(SECOND_FMT))],
     [[(True, None), (True, None)], True, None])
case("969 2.11 ⛔ midnight X days back is the day the build's stamp names, minus X days, at 00:00:00 — across "
     "fall-back it is still 10-27; the build's day is its stamp's first ten characters",
     [day_start("2026-11-03 10:00:00", 7), day_start("2026-12-17 00:10:00"), stamp_day("2026-12-16 23:30:00")],
     ["2026-10-27 00:00:00", "2026-12-17 00:00:00", D(2026, 12, 16)])
import subprocess as _sp969
_c8 = ("import importlib.util as u, sys\n"
       "s = u.spec_from_file_location('gt969', sys.argv[1]); m = u.module_from_spec(s); s.loader.exec_module(m)\n"
       "print([m.plan_age_warning('2026-10-31 12:00', '2026-11-01 11:30:00'), m.day_start('2026-11-03 10:00:00', 7),\n"
       "       m.undated_heading('2026-11-01 01:30', '2026-11-03 10:00:00')])\n")
_z969 = [_sp969.run([sys.executable, "-c", _c8, __file__], capture_output=True, text=True, timeout=60,
                    env={**os.environ, "TZ": z, "PYTHONPATH": str(pathlib.Path(__file__).resolve().parent)}
                    ).stdout.strip() for z in ("PST8PDT,M3.2.0,M11.1.0", "Asia/Tokyo")]
case("969 2.12 ⛔ (sets TZ itself) the results do not depend on the machine's zone: two children, under "
     "TZ=PST8PDT,M3.2.0,M11.1.0 and TZ=Asia/Tokyo, print the same age, midnight and heading as this process",
     _z969, [str([plan_age_warning("2026-10-31 12:00", "2026-11-01 11:30:00"), day_start("2026-11-03 10:00:00", 7),
                  undated_heading("2026-11-01 01:30", "2026-11-03 10:00:00")])] * 2)
case("969 2.5 with NO build stamp a heading holds no relative word and no age",
     [day_heading(T), range_heading(T, T), undated_heading("2026-12-14 15:02"),
      group_heading("12-15..12-18 x", "2026-12-14 15:02"), group_heading("today", "2026-12-14 15:02")],
     ["Thu 12-17", "Thu 12-17 (planned)", "Mon 12-14 (undated plan, written 12-14 15:02)",
      "Tue 12-15 – Fri 12-18 (planned, x)", "Mon 12-14 (undated plan, written 12-14 15:02)"])
case("969 2.6 group_heading dates a dated heading against the BUILD day, never the recorded day",
     [group_heading("12-17", "2026-12-14 15:02", _B), group_heading("12-17", "2026-12-14 15:02", "2026-12-18 00:10:00")],
     ["Today — Thu 12-17 (planned)", "Yesterday — Thu 12-17 (planned)"])
```

- [ ] **Step 2: run the suite** — expected: a `NameError` on `AGE_BOUND`.

- [ ] **Step 3: add the functions after `when_dates`** (no import is added: no aware time, no `zoneinfo`)

```python
# RUN: impl
DAY_WORDS = {0: "Today", -1: "Yesterday", 1: "Tomorrow"}
PLAN_OLD_HOURS = 24
# backlog #969 (Phase 6 candidate D): the two bounds of naive wall-clock time, WRITTEN where the reader sees them —
# AGE_BOUND in every age warning, both in the timeline's notes (Task 8)
AGE_BOUND = "an age is wall-clock time between two stamps: up to one hour off across a daylight-saving change"
CUT_BOUND = ("a merge inside the repeated fall-back hour can sit on the wrong side of this build's cut "
             "(a wall time names that hour twice)")


def read_stamp(stamp):
    """PURE. A stored `YYYY-MM-DD HH:MM[:SS]` -> the NAIVE wall time it names; None when it is not a time. No zone
    is attached, read or assumed: every stamp of this script is wall time in the process zone that wrote it."""
    s = str(stamp)
    for fmt, width in ((SECOND_FMT, 19), (MINUTE_FMT, 16)):
        try:
            return _dt.datetime.strptime(s[:width], fmt)
        except ValueError:
            continue
    return None


def stamp_day(stamp):
    """PURE. The calendar day a stored stamp NAMES (its own first ten characters); no zone is involved."""
    try:
        return _dt.datetime.strptime(str(stamp)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def _build(build_at):
    """The boundary check every function given the build's time opens with: the build's own stamp (a `str`
    `read_stamp` reads) or None. Anything else RAISES TypeError and an unreadable `str` RAISES ValueError — no
    value is converted, so no zone and no aware time can enter (Phase 6 candidate D)."""
    if build_at is not None and not isinstance(build_at, str):
        raise TypeError(f"the build time is a stamp str or None, got {type(build_at).__name__}: {build_at!r}")
    if build_at is not None and read_stamp(build_at) is None:
        raise ValueError(f"the build time is not a stamp: {build_at!r}")
    return build_at


def day_start(build_at: str, back: int = 0) -> str:
    """PURE. The stamp of midnight `back` days before the day `build_at` names. Days are named, never measured,
    so a daylight-saving change between them moves nothing."""
    return f"{stamp_day(_build(build_at)) - _dt.timedelta(days=back)} 00:00:00"


def day_heading(day, today=None) -> str:
    """PURE. `Thu 12-17`, led by Today, Yesterday or Tomorrow when `today` (the BUILD's day) makes it one."""
    word = DAY_WORDS.get((day - today).days) if today is not None else None
    return f"{word} — {day:%a %m-%d}" if word else f"{day:%a %m-%d}"


def range_heading(first, last, today=None, label: str = "") -> str:
    """PURE. A planned group's heading: its day, or both ends of its range, and that it is PLANNED."""
    span = day_heading(first, today) if first == last else f"{first:%a %m-%d} – {last:%a %m-%d}"
    return f"{span} (planned{', ' + label if label else ''})"


def undated_heading(recorded: str, build_at=None) -> str:
    """PURE. The heading of a STORED group that has no date (recorded before backlog #969). The row: it is shown
    "under the date its agenda was RECORDED, labelled 'written <date>, <n> days ago', never as 'today'" — so it
    is led by the day its stamp NAMES with NO relative word, even when written on the build's day, and given the
    build's stamp it says how many days ago. Its own words are NOT in the heading (they may be a relative word);
    `undated_note` gives them a line of their own."""
    b = _build(build_at)
    day = stamp_day(recorded)
    if day is None:
        return f"undated plan, written at an unreadable time ({recorded})"
    n = (stamp_day(b) - day).days if b is not None else None
    ago = "" if n is None else f", {n} day ago" if n == 1 else f", {n} days ago"
    return f"{day:%a %m-%d} (undated plan, written {day:%m-%d} {str(recorded)[11:16]}{ago})"


def undated_note(when: str) -> str:
    """PURE. The sub-line under an undated group: its own words, marked as the plan's and not a computed date."""
    return f'its own heading said "{when}" — not a date this page computed'


def group_heading(when: str, recorded: str, build_at=None) -> str:
    """PURE. THE heading of one group of steps: computed from its date when it has one, else `undated_heading`."""
    b = _build(build_at)
    got, today = when_dates(when, recorded), (stamp_day(b) if b is not None else None)
    return range_heading(got[0], got[1], today, got[2]) if got else undated_heading(recorded, b)


def plan_age_warning(recorded: str, build_at):
    """PURE. The warning a plan more than PLAN_OLD_HOURS older than the BUILD carries; None when it is not, or
    when there is no build stamp. The age is a NAIVE subtraction of two stamps — wall-clock time, so up to one
    hour off across a daylight-saving change, and the warning says so (AGE_BOUND). Seconds count."""
    b = _build(build_at)
    if b is None:
        return None
    t = read_stamp(recorded)
    if t is None:
        return f"⚠ this plan's recorded time is unreadable ({recorded}): its age is NOT KNOWN"
    age = read_stamp(b) - t
    if age <= _dt.timedelta(hours=PLAN_OLD_HOURS):
        return None
    hours = int(age.total_seconds() // 3600)
    return (f"⚠ this plan was written {str(recorded)[:16]}, {hours // 24} d {hours % 24} h before this page was "
            f"built ({b[:16]}); {AGE_BOUND}")
```

- [ ] **Step 4: run the suite** — expected: 872 cases pass (2.1–2.8, 2.11, 2.12 with 2.4b: 861 + 11; 2.9 and 2.10 are retired with the `Clock`). Set the docstring's count.

- [ ] **Step 5: mutations** — each must die in EVERY zone (the default, `TZ=UTC`, `TZ=Asia/Tokyo`): a mutation
  whose death needs a zone is not added (Phase 6, not-written-down 8). The cases are zone-free, so none does.

| Mutation | Edit | Dies on |
|---|---|---|
| T2a the relative word loses its date | `return f"{word} — {day:%a %m-%d}" if word` → `return word if word` | 2.1 |
| T2b an undated group's title carries a relative word | `undated_heading`'s `return f"{day:%a %m-%d} (undated plan, written` → `return f"{day_heading(day, stamp_day(b) if b else None)} (undated plan, written` | 2.3 |
| T2c a plan is old only after 48 h | `PLAN_OLD_HOURS = 24` → `PLAN_OLD_HOURS = 48` | 2.4, 2.4b |
| T2d the age is counted from the recorded day | in `undated_heading`, `n = (stamp_day(b) - day).days if b is not None else None` → `n = (day - day).days if b is not None else None` | 2.3 |
| T2e a dated heading ignores the build day | `range_heading(got[0], got[1], today, got[2]) if got` → `range_heading(got[0], got[1], stamp_day(recorded), got[2]) if got` | 2.6 |
| T2g seconds are dropped | `((SECOND_FMT, 19), (MINUTE_FMT, 16))` → `((MINUTE_FMT, 16),)` | 2.4 |
| N1 the build-time type check is removed | `if build_at is not None and not isinstance(build_at, str):` → `if False:` | 2.7 (and 6.7, 8.14) |
| N2 an unreadable build stamp is accepted | `if build_at is not None and read_stamp(build_at) is None:` → `if False:` | 2.7 |
| N3 midnight is the build's own day, whatever X | `- _dt.timedelta(days=back)} 00:00:00"` → `} 00:00:00"` | 2.11 |
| N4 the warning drops the written age bound | `built ({b[:16]}); {AGE_BOUND}")` → `built ({b[:16]})")` | 2.4, 2.4b |

T2f, T2h, T2i and K1–K6 are retired with the `Clock` (the R4 fold: Phase 6 candidate D). The R4 fold ran every
row above against the plan's own blocks under the default zone, `TZ=UTC` and `TZ=Asia/Tokyo`
(`docs/reviews/coordinator/goal-tree-timeline-plan-r4-coordinator.md`).

- [ ] **Step 6: commit** — subject `Goal-tree timeline S1 (backlog #969): headings computed from dates and the build's stamp`.

### Task 3: the section uses them

**Files:** Modify `scripts/goal-tree.py`: `agenda_step_items`, `agenda_step_lines`, `_agenda_body_lines`,
`agenda_lines`, `render_text`, `agenda_html`, `render_page`, `write_page`, `main` (the build stamp), and `CSS`.

**Interfaces — consumes:** `read_stamp`, `group_heading`, `plan_age_warning`, `undated_note`,
`when_dates`.
**Produces:** `agenda_step_items(snap, ag, build_at=None)` (kinds `when`, `note`, `step`),
`agenda_step_lines(snap, ag, build_at=None)`, `agenda_lines(snap, build_at=None)`, `render_text(..., build_at=None)`,
`agenda_html(snap, now=None, build_at=None)`, `render_page(..., build_at=None)`, `page_fragment(..., build_at=None)`,
`write_page(..., build_at=None)`; `main`'s signature is unchanged —
`build_at` is the caller's BUILD stamp (Task 2), `None` when it has none. **No fallback substitutes anything for
it** (Phase 6): `render_text`'s `at` and `agenda_html`'s `now` keep their existing consumers and never date a
heading or age a plan. `main`'s own `clock` parameter stays what it is today, the injected READING function, and
there is no zone parameter (candidate D: no zone is injected anywhere).

- [ ] **Step 1: write the cases.** Fixtures: the suite's `_a509`, `_sn509` (recorded `2026-11-04 09:00`, groups
  `today` and `after`, both UNDATED), `_d969` (one range group), `_s969` (one single-day group) and `_r969` (the
  `_a509` steps regrouped under `11-06`, `11-05`, `11-07` and one undated `today`).

```python
# RUN: cases (the R4 fold ran these against the replacements in Step 3, under three process zones; all zone-free)
_b = "2026-11-06 10:00:00"
_d969 = dict(_a509, steps=[dict(_a509["steps"][0], when="11-06..11-08 after the reset")])
_s969 = dict(_a509, steps=[dict(_a509["steps"][0], when="11-06")])
_r969 = dict(_a509, steps=[dict(st, when=w) for st, w in zip(_a509["steps"], ("11-06", "11-06", "11-05", "11-07", "today"))])
_h = agenda_html(dict(_sn509, repo="o/r"), build_at=_b)
_all = _h.split("<h3>All steps</h3>", 1)[1].split("<details", 1)[0]
_ttl969 = lambda h: re.findall(r'<span class="ag-when">(.*?)</span>', h.split("<h3>All steps</h3>", 1)[1])
case("969 3.1 All steps titles each group by group_heading: an undated stored group is shown under the date its "
     "agenda was recorded, written when and how many days ago",
     re.findall(r'<span class="ag-when">(.*?)</span>', _all),
     ["Wed 11-04 (undated plan, written 11-04 09:00, 2 days ago)"] * 2)
_rel969 = [t for t in _ttl969(agenda_html({"goals": [], "repo": "o/r", "agenda": _r969}, build_at=_b))
           if re.search(r"(?i)today|yesterday|tomorrow|this week", t)]
case("969 3.2 ⛔ every title in All steps that holds a relative word holds a date in the same title — three "
     "of them over a page with dated groups on three days, and the undated group's title holds none",
     [bool(re.search(r"\d\d-\d\d", t)) for t in _rel969], [True] * 3)
case("969 3.3 ⛔ the same snapshot built a day later moves the dated title's relative word; the stored agenda "
     "is the same",
     [_ttl969(agenda_html({"goals": [], "repo": "o/r", "agenda": d}, build_at=b))
      for d in (_d969, _s969) for b in ("2026-11-06 10:00:00", "2026-11-07 10:00:00")],
     [["Fri 11-06 – Sun 11-08 (planned, after the reset)"]] * 2
     + [["Today — Fri 11-06 (planned)"], ["Yesterday — Fri 11-06 (planned)"]])
case("969 3.4 ⛔ a plan over 24 h older than the build shows the warning, once, as a warn paragraph; a newer "
     "one shows none; a `now` with no build stamp neither dates nor ages (no fallback)",
     [_h.count('<p class="warn">' + html.escape(plan_age_warning("2026-11-04 09:00", _b))),
      "this plan was written" in agenda_html(dict(_sn509, repo="o/r"), build_at="2026-11-04 20:00:00"),
      "this plan was written" in agenda_html(dict(_sn509, repo="o/r"), "2026-11-06 10:00")], [1, False, False])
_tx969 = agenda_lines(_sn509, _b)
case("969 3.5 --print titles the groups by the same function with the caller's build stamp: two undated titles, each "
     "followed by its note, and the warning once",
     [[ln.strip() for ln in _tx969 if "(undated plan," in ln], sum("its own heading said" in ln for ln in _tx969),
      sum("this plan was written" in ln for ln in _tx969)],
     [["Wed 11-04 (undated plan, written 11-04 09:00, 2 days ago)"] * 2, 2, 1])
_rule969 = re.search(r"section\.agenda pre\.tree\{([^}]*)\}", CSS)
case("969 3.6 ⛔ S1's <pre> wraps: its rule holds pre-wrap and overflow-wrap:anywhere, and no agenda rule "
     "keeps overflow-x. BOUND: asserted from the style rule, no laid-out line is measured",
     [_rule969 is not None and "white-space:pre-wrap" in _rule969.group(1),
      _rule969 is not None and "overflow-wrap:anywhere" in _rule969.group(1),
      bool(re.search(r"section\.agenda[^{}]*\{[^}]*overflow-x", CSS))],
     [True, True, False])
case("969 3.7 an undated stored group's title is followed by its note, quoting its own words; a dated one has none",
     [_all.count(html.escape(undated_note("today"))), _all.count(html.escape(undated_note("after"))),
      agenda_html({"goals": [], "repo": "o/r", "agenda": _s969}, _b).count('class="ag-note"')],
     [1, 1, 0])
_rt969 = {"agenda": _s969, "goals": [], "undeclared": [], "cannot": [], "inflight_loose": [],
          "at": "2026-11-05 08:15"}
case("969 3.8 ⛔ --print's relative word is computed against the BUILD stamp it is given, never the agenda's write "
     "time nor the `at` beside it: with no build stamp the title is the bare date even when `at` is given",
     [[ln.strip() for ln in render_text(_rt969, "2026-11-07 10:00", build_at=c).split("\n") if "Fri 11-06" in ln]
      for c in ("2026-11-07 10:00:00", None)],
     [["Yesterday — Fri 11-06 (planned)"], ["Fri 11-06 (planned)"]])
```

- [ ] **Step 2: run the suite** — expected: 3.1 to 3.5, 3.7 and 3.8 fail (the titles are the raw words); 3.6
  fails (the rule still scrolls).

- [ ] **Step 3: implement.** In S1 the groups keep their stored order; Task 8 places them on the timeline. Each
  block below is one replacement (the run script applies them in order to an in-memory copy, finding each old text
  once). The steps, grouped, with a note after an undated group's title:

```python
# REPLACE (agenda_step_items: the signature)
def agenda_step_items(snap: dict, ag: dict) -> list[tuple[str, str]]:
```

```python
# WITH
def agenda_step_items(snap: dict, ag: dict, build_at=None) -> list[tuple[str, str]]:
```

```python
# REPLACE (agenda_step_items: the title, and an undated group's note)
            when = st["when"]
            out.append(("when", when))
```

```python
# WITH
            when = st["when"]
            out.append(("when", group_heading(when, ag["at"], build_at)))   # backlog #969: computed, never the raw words
            if when_dates(when, ag["at"]) is None:      # an undated group's own words, on a line of their own
                out.append(("note", undated_note(when)))
```

```python
# REPLACE (agenda_step_lines)
def agenda_step_lines(snap: dict, ag: dict) -> list[str]:
    """PURE. The text form of agenda_step_items."""
    return [ln for _, ln in agenda_step_items(snap, ag)]
```

```python
# WITH
def agenda_step_lines(snap: dict, ag: dict, build_at=None) -> list[str]:
    """PURE. The text form of agenda_step_items; a note is indented under its title."""
    return [f"  {ln}" if k == "note" else ln for k, ln in agenda_step_items(snap, ag, build_at)]
```

  The text form, with the warning one line after the `AGENDA —` line, and `--print`'s build stamp:

```python
# REPLACE (agenda_lines)
def agenda_lines(snap: dict) -> list[str]:
```

```python
# WITH
def agenda_lines(snap: dict, build_at=None) -> list[str]:
```

```python
# REPLACE (agenda_lines: the call)
    return agenda_head_lines(snap) + _agenda_body_lines(snap)
```

```python
# WITH
    return agenda_head_lines(snap) + _agenda_body_lines(snap, build_at)
```

```python
# REPLACE (_agenda_body_lines)
def _agenda_body_lines(snap: dict) -> list[str]:
```

```python
# WITH
def _agenda_body_lines(snap: dict, build_at=None) -> list[str]:
```

```python
# REPLACE (_agenda_body_lines: the warning and the build stamp)
    out = [f"AGENDA — the current plan, set {ag['at']} · {ag['window']}"]
```

```python
# WITH
    out = [f"AGENDA — the current plan, set {ag['at']} · {ag['window']}"]
    if (warn := plan_age_warning(ag["at"], build_at)):        # None with no build stamp
        out.append(f"  {warn}")
```

```python
# REPLACE (_agenda_body_lines: the steps)
    out += [f"  {ln}" for ln in agenda_step_lines(snap, ag)]
```

```python
# WITH
    out += [f"  {ln}" for ln in agenda_step_lines(snap, ag, build_at)]
```

```python
# REPLACE (render_text)
def render_text(snap: dict, at=None, nodes=None, open_rows=None) -> str:
    ag = agenda_lines(snap)
```

```python
# WITH
def render_text(snap: dict, at=None, nodes=None, open_rows=None, build_at=None) -> str:
    ag = agenda_lines(snap, build_at)        # backlog #969: the build stamp only — `at` is never a stand-in (Phase 6)
```

  The page: the warning under the meta lines, the note as its own span, the BUILD stamp throughout:

```python
# REPLACE (agenda_html)
def agenda_html(snap: dict, now=None) -> str:
```

```python
# WITH
def agenda_html(snap: dict, now=None, build_at=None) -> str:
```

```python
# REPLACE (agenda_html: the warning)
    if ag.get("change_if"):
        parts.append(f'<p class="meta">changes if: {html.escape(ag.get("change_if") or "")}</p>')
```

```python
# WITH
    if ag.get("change_if"):
        parts.append(f'<p class="meta">changes if: {html.escape(ag.get("change_if") or "")}</p>')
    if (warn := plan_age_warning(ag["at"], build_at)):   # backlog #969: the BUILD's stamp alone ages the plan
        parts.append(f'<p class="warn">{html.escape(warn)}</p>')
```

```python
# REPLACE (agenda_html: All steps)
        f'<span class="ag-when">{_html_line(ln, repo)}</span>' if k == "when" else _html_line(ln, repo)
        for k, ln in agenda_step_items(snap, ag)) + "</pre>")
```

```python
# WITH
        f'<span class="ag-note">{html.escape(ln)}</span>' if k == "note" else
        f'<span class="ag-when">{_html_line(ln, repo)}</span>' if k == "when" else _html_line(ln, repo)
        for k, ln in agenda_step_items(snap, ag, build_at)) + "</pre>")
```

```python
# REPLACE (CSS: S1's <pre> wraps — r1 Codex High: S1 claims wrapping, so S1 delivers it; S2 removes the <pre>)
section.agenda pre.tree{overflow-x:auto}
```

```python
# WITH
section.agenda pre.tree{white-space:pre-wrap;overflow-wrap:anywhere}
```

  The build's ONE stamp (Decision 12, Phase 6 candidate D), from `main` to the page and to `--print`. `read_clock`
  is today's code, untouched in what it reads and writes: the reading function's wall time, `strftime`d, NEVER
  converted (no `astimezone`, so a naive or an aware reading cannot be shifted into another zone — R4-CX-High2 has
  no seam to stand on). It also keeps the SECOND stamp it wrote as the build's `build_at`; an injected `now` string
  is the build stamp when `read_stamp` reads it, and no build stamp at all when it is not a time:

```python
# REPLACE (main: one cell for the build stamp)
    fixed = now
```

```python
# WITH
    fixed = now
    build_at: list = [None]  # backlog #969: the BUILD's own SECOND stamp, the one read_clock wrote (Decision 12)
```

```python
# REPLACE (main: read_clock keeps the stamp it wrote)
        if fixed is not None:
            return fixed, fixed
        t = (clock or _dt.datetime.now)()
        return t.strftime(MINUTE_FMT), t.strftime(SECOND_FMT)
```

```python
# WITH
        if fixed is not None:
            build_at[0] = fixed if read_stamp(fixed) is not None else None
            return fixed, fixed
        t = (clock or _dt.datetime.now)()
        build_at[0] = t.strftime(SECOND_FMT)    # backlog #969: written exactly as the log's stamp, never converted
        return t.strftime(MINUTE_FMT), t.strftime(SECOND_FMT)
```

```python
# REPLACE (main: the page gets the build stamp)
        print("\n".join(page_report(a.out, write_page(a.out, log, now, live, judge=judge, nodes=tree(),
```

```python
# WITH
        print("\n".join(page_report(a.out, write_page(a.out, log, now, live, judge=judge, build_at=build_at[0], nodes=tree(),
```

```python
# REPLACE (main: --print gets the build stamp)
        print(render_text(shown, now, nodes=tree(), open_rows=read_open_rows(root, tree())))
```

```python
# WITH
        print(render_text(shown, now, nodes=tree(), open_rows=read_open_rows(root, tree()), build_at=build_at[0]))
```

```python
# REPLACE (write_page: the signature)
               composer: list[str] | None = None, judge: str | None = None, nodes=None, open_rows=None) -> str:
```

```python
# WITH
               composer: list[str] | None = None, judge: str | None = None, nodes=None, open_rows=None,
               build_at=None) -> str:
```

```python
# REPLACE (write_page: its call to page_fragment — found by running the whole suite in the r2 fold)
    fragment = page_fragment(log, built, live, answers, answers_error, judge, nodes, open_rows)
```

```python
# WITH
    fragment = page_fragment(log, built, live, answers, answers_error, judge, nodes, open_rows, build_at)
```

```python
# REPLACE (page_fragment: the signature)
                  judge: str | None = None, nodes=None, open_rows=None) -> str:
    """The whole page as a brief-compose fragment
```

```python
# WITH
                  judge: str | None = None, nodes=None, open_rows=None, build_at=None) -> str:
    """The whole page as a brief-compose fragment
```

```python
# REPLACE (page_fragment: its call to render_page)
    body = page_markup.link_html(render_page(log, built, live, answers, answers_error, judge, nodes, open_rows),
```

```python
# WITH
    body = page_markup.link_html(render_page(log, built, live, answers, answers_error, judge, nodes, open_rows,
                                             build_at),
```

```python
# REPLACE (render_page: the signature)
                answers_error: str = "", judge: str | None = None, nodes=None, open_rows=None) -> str:
    """PURE. The page body: the newest snapshot as the current tree, then the timeline newest first.
```

```python
# WITH
                answers_error: str = "", judge: str | None = None, nodes=None, open_rows=None,
                build_at=None) -> str:
    """PURE. The page body: the newest snapshot as the current tree, then the timeline newest first.
```

```python
# REPLACE (render_page: the agenda gets the build stamp; `now` keeps its meaning, `judge` its consumers)
    parts.insert(7, agenda_html(newest, built if judge is None else judge))
```

```python
# WITH
    parts.insert(7, agenda_html(newest, built if judge is None else judge, build_at))
```

  **C7 — the wiring, end to end through `main`** (Phase 6 C7: any seam that drops or replaces the build stamp). Appended
  to the suite's `main` end-to-end block, after the refused-tick case, reusing its world (`r`, `out`, `fake(ok)`):

```python
# REPLACE (the suite: C7 joins main's end-to-end block)
        case("⛔ main exits 1 on a refused tick (a derived step)", _rc_badtick, 1)
```

```python
# WITH
        case("⛔ main exits 1 on a refused tick (a derived step)", _rc_badtick, 1)
        # backlog #969 (C7): the reading that STAMPS an agenda through main is the one that AGES it on the page
        _R969 = _dt.datetime(2026, 11, 4, 12, 0)       # NAIVE wall time, as the reading function returns today
        _af7 = r / "agenda969.txt"
        _af7.write_text("window: w\n## 11-05\n- backlog #12 · next one\n")
        _rc7, _pg7 = [], []
        with contextlib.redirect_stdout(io.StringIO()):
            _rc7.append(main(["--record-agenda", str(_af7), "--snapshot"], root=r, run=fake(ok)[0],
                             clock=lambda: _R969))
            for _h7 in (30, 20):
                _rc7.append(main(["--page", "--out", str(out)], root=r, run=fake(ok)[0],
                                 clock=lambda h=_h7: _R969 + _dt.timedelta(hours=h)))
                _pg7.append("this plan was written 2026-11-04 12:00, 1 d 6 h" in (out.read_text() if out.is_file() else ""))
        case("969 3.9 ⛔ (C7) END TO END: an agenda recorded through main at R and paged at R + 30 h carries the age "
             "warning; paged at R + 20 h it does not — one injected reading through every seam, no zone",
             (_rc7, _pg7), ([0, 0, 0], [True, False]))
```

  C7 is zone-free: the injected reading is naive and `read_clock` writes its wall time as it is. The daylight-saving
  bound is 2.4b's, and the built page is Task 9's.
  ⚠ **Filed, not fixed here (round cap): backlog #989** — 3.9 records a dated agenda into the shared fixture
  before *"⛔ a missing agenda file is CANNOT RUN…"*, masking that case (R4-CX-Medium1), and 25 mutations of Tasks
  1, 4, 5, 7 and 8 die only on prose cases (R4-CX-Low1; 24 at the Phase 6 fold, T8l added). The builder of this task fixes the first here (give the
  missing-agenda case its own world, or run 3.9 after it) and writes the prose cases as code in their tasks.

- [ ] **Step 4: re-read the existing cases this changes; loosen none.** The R4 fold ran the WHOLE suite with
  every `# REPLACE`/`# WITH` of Tasks 1 and 3 applied and the `# RUN: impl` blocks of Tasks 1, 2, 6 and 8 added
  to the module, under the default zone, `TZ=UTC` and `TZ=Asia/Tokyo` (the same result in each). With Task 1's
  dated fixture (below) applied: **847 of 853** (852 + C7's 3.9), and the 6 red ones are this step's list, each
  re-read by its own claim, none loosened — all six are the title change: *"agenda_lines groups by when, numbers
  the steps…"*, *"⭐ #509: each step line ends with its goals…"* (the `undated_note` line now sits between
  steps), *"⭐ owner 11-11 14:52…"* (its two titles become `group_heading` values), *"⭐ PR #559 r1…"* (r2 Codex
  L1: the title is now the computed heading; the escaped words sit in the `ag-note` that follows it — assert
  `&lt;b&gt;t&lt;/b&gt;` is in that note and `<b>t</b>` nowhere on the page), *"⭐ #509 r1 Codex L2: the page
  keeps every when heading…"*, *"an agenda with no change-if draws every step…"*. Without the dated fixture,
  FOUR more are red — Decision 4's refusal on record, because `main`'s end-to-end fixture records the shared
  undated `AG`: *"⭐ main records an agenda, ticks it…"*, *"⭐ main lends a step the `waits on`…"*, *"the logged
  snapshot carries the agenda…"* and *"⭐ main logs the history IN the snapshot…"*. Fix the FIXTURE, never the
  rule (Task 1's note: a DATED copy of `AG` and `## 11-05`). *"⛔ a missing agenda file is CANNOT RUN…"*, red in
  the r2 fold, is green either way here: 3.9 records a dated agenda before it, so its `--tick-agenda 0` finds
  one and is refused as the case says. A fixture recorded at `"t"` rendered WITH a build stamp carries the NOT KNOWN
  warning: a case that counts warn paragraphs is re-read against that, never widened.

- [ ] **Step 5: re-bind two mutations.** *"the text output drops the agenda block (backlog #499, the call site)"*
  anchors on `"    ag = agenda_lines(snap)\n    return"`: its anchor becomes the WITH's two lines (the call and its
  comment, then `return`) → `"    ag = []\n    return"`, same case, seen red. *"#509 r1 Codex L2: the page drops the
  first line of All steps"* anchors on `        for k, ln in agenda_step_items(snap, ag)) + "</pre>")`: its edit
  becomes the same line with `(snap, ag, build_at)` → `(snap, ag, build_at)[1:]`, same case, seen red (Task 5 re-binds it
  again). *"a group title is not escaped (PR #559 r1)"*, *"agenda group labels render as plain step text"* and *"a
  group is told from a step by indentation again"* keep their anchors (each still occurs once); confirm each is
  still red.

- [ ] **Step 6: mutations** — each dies in every zone (the cases are zone-free).

| Mutation | Edit | Dies on |
|---|---|---|
| T3a All steps shows the raw words | in `agenda_step_items`, `group_heading(when, ag["at"], build_at)` → `when` | 3.1 |
| T3b the page's titles get no build stamp | in `agenda_html`, `agenda_step_items(snap, ag, build_at)` → `agenda_step_items(snap, ag, None)` | 3.3 |
| T3c an old plan carries no warning | `if (warn := plan_age_warning(ag["at"], build_at)):   # backlog #969` → `if False:   # backlog #969` | 3.4 |
| T3d S1's `<pre>` does not wrap | the new rule's `white-space:pre-wrap;overflow-wrap:anywhere` → `overflow-x:auto` | 3.6 |
| T3e `--print` dates against no build stamp | in `render_text`, `ag = agenda_lines(snap, build_at)` → `ag = agenda_lines(snap)` | 3.8 |
| T3f `main` stamps with one reading and pages with none | `write_page(a.out, log, now, live, judge=judge, build_at=build_at[0],` → `write_page(a.out, log, now, live, judge=judge, build_at=None,` | 3.9 |

The R4 fold ran T3a–T3e against the plan's own blocks under three zones, and T3f through the whole suite
(`docs/reviews/coordinator/goal-tree-timeline-plan-r4-coordinator.md`).

- [ ] **Step 7: run the suite, set the count, commit** — subject
  `Goal-tree timeline S1 (backlog #969): All steps is titled by date, and an old plan says so`.

---

## S2 — the nested list

### Task 4: each key of a step has its own state

**Files:** Modify `scripts/goal-tree.py`: `derive_agenda`, `snap_agenda`.

**Interfaces — produces:** a derived step whose declared source (`step_refs(text)[0]`) names two or more keys
carries `parts: [{"ref": [kind, n], "state": str, "detail": str}, …]`, one per key in declared order, each from
`derive_thread({"key": f"step {n}", "refs": [ref], "waits": waits.get(_refset([ref]))}, src, now, by_row=True)`
— a part reads the waits recorded for that ONE key (Claude L1); BOUND: a wait recorded only for the step's whole
key set is not split across its parts, and the part then says what its key alone shows. A step with one
key or none carries no `parts`. `snap_agenda` accepts a step without `parts` and returns `malformed` for a
`parts` that is not a list of such dicts with a `_ref_ok` ref.

- [ ] **Step 1: cases** (the suite's `src()` fixture, where PR #20 is merged and backlog #11 is not started):
  **4.1** a step declaring `status: backlog #11, PR #20` has two parts, in that order, with different states,
  and its own `state` is unchanged from today's; **4.2** a step with one declared key, a free step, and a step
  that only mentions keys have no `parts` key; **4.4** see T4c; **4.3** `snap_agenda` reads a step with no `parts` as `ok`, and
  one with `parts: 1`, `parts: [{"ref": ["x", 1]}]` or a part missing `state` as `malformed`.
- [ ] **Step 2: run, see them fail. Step 3: implement. Step 4: run, set the count.**
- [ ] **Step 5: mutations** — T4a every part gets the step's whole source (`"refs": [ref]` → `"refs": source`),
  dies on 4.1; T4b a wrong-shaped `parts` is accepted (the new `snap_agenda` clause → `True`), dies on 4.3;
  T4c a part ignores its key's wait (`waits.get(_refset([ref]))` → `None`), dies on **4.4**: a part whose key
  has a recorded wait shows that wait's detail.
- [ ] **Step 6: commit** — subject `Goal-tree timeline S2 (backlog #969): a step naming several keys states each one`.

### Task 5: the steps are a nested list

**Files:** Modify `scripts/goal-tree.py`: new `step_nodes` and `steps_html` beside `agenda_step_items`;
`agenda_step_items` rebuilt on `step_nodes`; `agenda_html` (All steps and the "Earlier agendas" fold); `CSS`.

**Interfaces — produces:**
`step_nodes(snap: dict, ag: dict, build_at=None) -> list[dict]` (`build_at` the build's stamp, passed to `group_heading`): the groups in agenda order, each
`{"when": str, "heading": str, "steps": [node]}`, a node being `{"n": int, "title": str, "glyph": str,
"status": str, "reads": [{"label": str, "glyph": str, "status": str}], "goals": list[str] | None}`.
`title` is the step's text; `status` its `detail`; `reads` is one entry per declared key (from `parts` when
present, else the single declared key with the step's own state; empty for a free step); `goals` is
`step_goals`' list, `["no goal"]` when the step mentions keys and no goal claims it, `None` for a step that
mentions none (as today). `steps_html(groups: list[dict], repo) -> str`.

The markup, exactly:

```html
<div class="steps-all">
<h4 class="ag-when">Tue 12-15 – Fri 12-18 (planned, until the weekly reset)</h4>
<ol class="steps">
<li value="3"><div class="st-title">the step's text, linked</div>
<ul class="st-facts">
<li class="st-status">⏳ open, checks running</li>
<li class="st-read">backlog #940 — ✅ merged 12-12 01:34</li>
<li class="st-read">PR #742 — ⏳ open</li>
<li class="st-goals">→ GOAL 1 · beta, GOAL 2 · alpha</li>
</ul></li>
</ol>
</div>
```

`value` carries the step's number, so numbering continues across groups. Every text goes through `_html_line`.
A step with ONE declared key has one `st-read` line with no state of its own (its state is the `st-status`
line). The "Earlier agendas" fold renders each agenda's steps as `<ol class="steps">` of `<li value="n">` with
the glyph and text, no child list.

CSS: `section.agenda li{overflow-wrap:anywhere}` (EVERY list item of the section: steps, facts, the fold's,
and Task 8's done items — Claude M3); `section.agenda .st-facts{list-style:none}` with a left indent; S1's
`section.agenda pre.tree{…}` rule is DELETED, since no `<pre>` is left in the section.

- [ ] **Step 1: cases.** **5.1** ⛔ in the page built from `_sn509`, every `.st-title`'s inner HTML EQUALS the
  step's own `_html_line` text, compared per step in order (Codex blind spot: "holds no glyph" alone passes a
  title carrying other facts); each `<li value=…>` holds exactly one `st-title` and one `st-facts`; and the
  page's number of `st-title`s is the LITERAL `5`, the fixture's step count written into the case (r2 Codex M3:
  a per-step comparison over the titles the page holds passes when a step is dropped). **5.2** a
  step with `parts` has one `st-read` per key, each with its own glyph; the `_sn509` page's number of
  `st-goals` lines is a LITERAL written into the case (read once from the fixture's steps that mention a key;
  never computed by the code under test), so dropping the goals line goes red; a free step has an `st-status` and no `st-read` and no `st-goals`. **5.3** ⛔ the agenda section holds
  no `<pre`; the CSS rule `section.agenda li` holds `overflow-wrap:anywhere`, so every `li` of the section
  (steps, facts, fold, done items) is covered; no rule whose selector holds `steps`, `st-` or `done` sets
  `white-space`. BOUND, stated in the case's name: wrapping is asserted from the
  markup and the style rule; no case measures a laid-out line (Task 9 looks at the built page). **5.4**
  `agenda_step_lines` is unchanged for `_sn509` apart from Task 3's titles (one line per step, as today).
  **5.5** the numbers are the steps' own across two groups (`value="1"`, `value="2"`, then `value="3"` in the
  next group). **5.6** a step text holding `<b>` is escaped in `st-title`.
- [ ] **Step 2: run, see them fail. Step 3: implement. Step 4: run.**
- [ ] **Step 5: re-read the cases that split on `<pre class="tree">` inside the agenda** — find them with
  `grep -n "split('<pre class=\"tree\">'" scripts/goal-tree.py` and keep only those whose subject is
  `agenda_html`. Each now splits on `<div class="steps-all">`. **Re-bind six mutations** whose anchor this
  task removes (measured in the r1 fold), each to the line that now does the same job, each with its case and
  seen red: *"#509 r1 Codex L2: the page drops the first line of All steps"* (→ `steps_html`: drop the first
  group); *"agenda group labels render as plain step text, not titles (owner 11-11 14:52)"* (→ the
  `<h4 class="ag-when">`); *"a group is told from a step by indentation again (PR #559 r1)"* (→ `step_nodes`'
  new-group test); *"a group title is not escaped (PR #559 r1)"* (→ the heading's `_html_line`); *"#509: the step
  line drops its goal (owner 2026-11-05)"* (→ the `st-goals` line); *"earlier-agenda wrapper closes after the
  first row (PR #669 r1)"* (→ the fold's `</ol>`). Confirm still bound with `check-plan-code.py --anchors`:
  *"the page omits the earlier agendas"* and the CSS *"group title loses its accent style rule"*.
- [ ] **Step 6: mutations** — T5a the status is appended to the title (dies on 5.1); T5b the goals line is
  dropped (5.2's literal count); T5c one `st-read` for the whole source (5.2); T5d the
  `section.agenda li` rule loses `overflow-wrap:anywhere` (5.3); T5e `value=` omitted (5.5); T5f the last step
  of a group is not rendered (the loop over a group's steps stops one short), dies on 5.1's literal count.
- [ ] **Step 7: set the count, commit** — subject
  `Goal-tree timeline S2 (backlog #969): All steps is a nested list that wraps`.

---

## S3 — the timeline

### Task 6: what landed, read at build time

**Files:** Modify `scripts/goal-tree.py`: `MASTER_LOG_FMT`, `CLOSE_LOG_FMT`, `GIT_DATE`, `PAST_MAX`,
`SUBJECT_KEYS_RE`, `subject_keys`, `git_stamp`, `parse_landed`, `parse_closes`, `landed_goals`, `row_keys`,
`read_landed`, beside `collect`.
`collect` is NOT edited (r1: rewriting its `git log` call unbound backlog #497's mutation, and nothing needs it).

**Interfaces — produces:**
`subject_keys(subject) -> list[(kind, n)]`, every key after a `backlog #`/`PR #` prefix, in order, each once;
`git_stamp(text) -> str | None` (git's `%cd` under `GIT_DATE`, `--date=format-local:%Y-%m-%d %H:%M:%S`: the
committer's time as a 19-character NAIVE stamp in this process's zone, the form every stamp of the script has;
None for anything else — an offset, a minute, a word);
`parse_landed(text) -> list[dict]`, each `{"sha", "at", "pr": int | None, "subject", "keys"}`, newest first;
`parse_closes(text) -> list[dict]`, each `{"sha", "at", "subject", "row"}`. **A record carries one naive stamp**,
`at`, written by git in the same process zone as the build's own stamp (git inherits it): nothing aware is made
(Phase 6 candidate D);
`landed_goals(keys, goals) -> list[str]`; `row_keys(row)` = its keys plus its PR;
`read_landed(root, run, build_at, days=PAST_MAX, fetch=True) -> dict` with `rows`, `closes`, `why`, `tip`,
`tip_at` (the tip's minute, its stamp's first 16 characters), `fetched`, `fetch_why`, `closes_why`; `build_at` is
the build's stamp (`_build`: anything but a `str` RAISES `TypeError`, an unreadable `str` `ValueError`; `None` is a
`why`, no rows, and nothing is run). In order: `git fetch --quiet origin ASK_FETCH_REFSPEC` (60 s; a failure is
recorded in `fetch_why` and the read goes on over the local ref); `git log -1 origin/master` names the tip
(unreadable → `why`); then the FIRST-PARENT log and the first-parent `-p --unified=0 --diff-merges=first-parent`
log of `docs/backlog.md` (r2 Codex H2: a merge commit's own diff is read), both bounded by
`--since=day_start(build_at, days)` and `--until=<the cut>` — the cut is the build's stamp at second precision, a
naive string that git reads in the same zone it prints with — and both filtered on the cut in Python as well (a
string compare: two stamps of one form order as their times). ⚠ **BOUND (b), CUT_BOUND:** a merge inside the
repeated fall-back hour has a wall time that names two instants, so it can sit on the wrong side of one build's
cut (6.4b); the timeline's notes say so (Task 8 rule 8). A malformed line of the master log is `why`, never
skipped; a line of the patch log that is neither a commit line nor a patch line is `closes_why` (NOT READ), never
an empty list (r2 Codex M2).

- [ ] **Step 1: cases** — all zone-free: git is a fake `run` answering naive stamps, and every build stamp is a
  string.

```python
# RUN: cases
_log969 = ("abc1234\t2026-12-16 21:05:00\tTitles S2 (backlog #967): one press (#762)\n"
           "def5678\t2026-12-15 08:00:00\ta direct commit\n")
case("969 6.1 ⛔ a line of master's log is a sha, its naive stamp `at` as git wrote it, its PR number or None, its "
     "subject and its keys — and nothing else",
     [(sorted(r), {k: r[k] for k in ("sha", "at", "pr", "subject", "keys")}) for r in parse_landed(_log969)],
     [(["at", "keys", "pr", "sha", "subject"],
       {"sha": "abc1234", "at": "2026-12-16 21:05:00", "pr": 762, "subject": "Titles S2 (backlog #967): one press (#762)",
        "keys": [("backlog", 967)]}),
      (["at", "keys", "pr", "sha", "subject"],
       {"sha": "def5678", "at": "2026-12-15 08:00:00", "pr": None, "subject": "a direct commit", "keys": []})])
case("969 6.1b ⛔ every key after a prefix is read, each once; the trailing PR number is not a backlog key",
     [subject_keys("Batch (backlog #493 #940 #941 #942) (#742)"), subject_keys("x (backlog #952, #953 and #952) y"),
      subject_keys("PR #5/#6 and backlog #7 & #8"), subject_keys("no keys (#742)")],
     [[("backlog", 493), ("backlog", 940), ("backlog", 941), ("backlog", 942)],
      [("backlog", 952), ("backlog", 953)], [("PR", 5), ("PR", 6), ("backlog", 7), ("backlog", 8)], []])


def _mal969(fn):
    try:
        fn()
    except Malformed:
        return True
    return False


case("969 6.2 ⛔ a line that is not sha, a `YYYY-MM-DD HH:MM:SS` stamp and a subject is MALFORMED, never skipped — "
     "a time WITH an offset (git asked without GIT_DATE) and a minute are not stamps",
     [_mal969(lambda: parse_landed("abc1234 no tabs\n")), _mal969(lambda: parse_landed("abc1234\tyesterday\tx\n")),
      _mal969(lambda: parse_landed("abc1234\t2026-12-15T08:00:00-08:00\tan offset\n")),
      _mal969(lambda: parse_landed("abc1234\t2026-12-15 08:00\ta minute\n")), parse_landed("")],
     [True, True, True, True, []])
_g969 = [{"slug": "alpha", "requests": [{"when": "2026-10-01 09:00"}], "threads": [{"refs": [["backlog", 941]]}]},
         {"slug": "beta", "requests": [{"when": "2026-10-02 09:00"}],
          "threads": [{"refs": [["PR", 762]]}, {"refs": [["backlog", 967]]}]},
         {"slug": "gamma", "requests": [{"when": "2026-10-03 09:00"}], "threads": [{"refs": [["backlog", 1]]}]}]
_b742 = parse_landed("aaa0001\t2026-12-16 10:00:00\tBatch (backlog #493 #940 #941 #942) (#742)\n")[0]
case("969 6.3 a merge is under every goal with a thread naming its PR or ANY key its subject names, in the "
     "tree's order, ONCE; a commit no goal names has none",
     [landed_goals(row_keys(r), _g969) for r in parse_landed(_log969)] + [landed_goals(row_keys(_b742), _g969)],
     [["GOAL 2 · beta"], [], ["GOAL 1 · alpha"]])
_patch969 = ("@@C c0ffee1\t2026-12-16 09:00:00\tAudit: close rows\n"
             "-| 10 | a | x | S | — | open |\n+| 10 | a | x | S | — | done — by hand |\n"
             "-| 11 | b | x | S | — | done |\n+| 11 | b | x | S | — | done, reworded |\n"
             "+| 12 | c | x | S | — | done |\n"
             "@@C c0ffee2\t2026-12-15 09:00:00\tFile a row\n-| 13 | d | x | S | — | parked |\n"
             "+| 13 | d | x | S | — | open |\n")
case("969 6.6 a row is CLOSED by a commit whose `+` line is done while its `-` line was not; a reworded done row, "
     "a row added done and a reopened row are not closes",
     [(sorted(c), c["sha"], c["at"], c["row"]) for c in parse_closes(_patch969)],
     [(["at", "row", "sha", "subject"], "c0ffee1", "2026-12-16 09:00:00", 10)])
_calls969 = []


def _run969(answers):
    """A fake `run`: the first answer whose key is in the command line answers it; every call is recorded."""
    def run(cmd, cwd, timeout):
        _calls969.append(cmd)
        return next((a for k, a in answers if k in " ".join(cmd)), (0, ""))
    return run


_ok969 = [("fetch", (0, "")), ("log -1", (0, "abc1234\t2026-12-16 21:05:00\ttip (#762)\n")),
          (" -p ", (0, _patch969)),
          ("--until", (0, "fff0000\t2026-12-17 10:00:00\tafter the cutoff (#999)\n"
                          "eee0000\t2026-12-17 09:30:00\tat the cutoff (#998)\n" + _log969))]
_calls969.clear()
_rl969 = read_landed("r", _run969(_ok969), "2026-12-17 09:30", 7)
_win969 = [c for c in _calls969 if "--until=2026-12-17 09:30:00" in c and "-p" not in c]
case("969 6.4 ⛔ read_landed FETCHES first, names the tip and its minute, asks git — with GIT_DATE on every log — "
     "for midnight 7 days back up to the build's stamp at second precision, keeps a merge AT the cut and drops "
     "one after it",
     (_calls969[0][:3], [r["sha"] for r in _rl969["rows"]], _rl969["tip"], _rl969["tip_at"], _rl969["fetched"],
      _rl969["why"], _win969[0][3] if _win969 else None, [c["row"] for c in _rl969["closes"]],
      bool(_win969) and "--first-parent" in _win969[0],
      {"--first-parent", "--diff-merges=first-parent"} <= set([c for c in _calls969 if "-p" in c][0]),
      [GIT_DATE in c for c in _calls969 if c[:2] == ["git", "log"]]),
     (["git", "fetch", "--quiet"], ["eee0000", "abc1234", "def5678"], "abc1234", "2026-12-16 21:05", True, None,
      "--since=2026-12-10 00:00:00", [10], True, True, [True, True, True]))
_calls969.clear()
_rb969 = read_landed("r", _run969([("fetch", (0, "")), ("log -1", _ok969[1][1]), (" -p ", (0, "")),
                                    ("--until", (0, "bbb0003\t2026-11-01 01:45:00\tthe second 01:45 (#3)\n"
                                                     "bbb0002\t2026-11-01 01:45:00\tthe first 01:45 (#2)\n"
                                                     "bbb0001\t2026-11-01 01:15:00\tan 01:15 (#1)\n"))]),
                     "2026-11-01 01:30:00", 7)
case("969 6.4b ⛔ BOUND (b), stated: the cut compares WALL times, so inside the repeated fall-back hour both "
     "01:45s are after a 01:30 build and the 01:15 is before it, whichever occurrence of the hour each was; git "
     "is asked up to the same naive stamp",
     ([r["sha"] for r in _rb969["rows"]], [c for c in _calls969 if c[:3] == ["git", "log", "origin/master"]][0][4]),
     (["bbb0001"], "--until=2026-11-01 01:30:00"))
_c969 = "2026-12-17 09:30:00"
_nf969 = read_landed("r", _run969([("fetch", (128, "fatal"))] + _ok969[1:]), _c969, 7)
case("969 6.5 ⛔ a failed fetch is SAID and the read goes on; the tip's log failing, the WINDOW's log failing "
     "(r3 CLAUDE L1), a malformed line, or no build stamp is a why with no rows, never an empty window",
     [(_nf969["fetched"], _nf969["fetch_why"], len(_nf969["rows"])),
      read_landed("r", _run969([("log -1", (128, "fatal"))]), _c969)["why"],
      read_landed("r", _run969([*_ok969[:2], ("--until", (128, ""))]), _c969)["why"],
      bool(read_landed("r", _run969([("log -1", _ok969[1][1]), ("--until", (0, "junk\n"))]), _c969)["why"]),
      read_landed("r", _run969(_ok969), None)["why"],
      read_landed("r", _run969(_ok969[:2]), _c969)["rows"]],
     [(False, "git fetch exited 128", 3), "origin/master is not readable (git log exited 128)",
      "git log origin/master exited 128", True, "no build stamp: the window has no end", []])
_calls969.clear()
case("969 6.7 ⛔ (C1) read_landed RAISES TypeError on a naive datetime, an aware datetime or a date as the build "
     "time, and ValueError on a str that is not a stamp, before it runs anything",
     ([_raises969(read_landed, "r", _run969(_ok969), bad, 7)
       for bad in (_dt.datetime(2026, 12, 17, 9, 30), _dt.datetime(2026, 12, 17, 17, 30, tzinfo=_dt.timezone.utc),
                   _dt.date(2026, 12, 17), "t")], _calls969),
     (["TypeError"] * 3 + ["ValueError"], []))
_hdr969 = ("@@C c0ffee1\t2026-12-16 09:00:00\tAudit: close rows\n\n"
           "diff --git a/docs/backlog.md b/docs/backlog.md\nindex 1111111..2222222 100644\n--- a/docs/backlog.md\n"
           "+++ b/docs/backlog.md\n@@ -10 +10 @@ ## Rows\n"
           "-| 10 | a | x | S | — | open |\n+| 10 | a | x | S | — | done — by hand |\n")
_jk969 = read_landed("r", _run969([("fetch", (0, "")), ("log -1", _ok969[1][1]), (" -p ", (0, "fatal: x\n")),
                                    ("--until", (0, _log969))]), _c969, 7)
case("969 6.6b ⛔ git's own patch lines are read; any other line, before the first commit line or after it, is "
     "MALFORMED, and read_landed says the closes were NOT READ and keeps the merges (r2 Codex M2)",
     [[c["row"] for c in parse_closes(_hdr969)], _mal969(lambda: parse_closes("warning: x\n" + _hdr969)),
      _mal969(lambda: parse_closes(_hdr969 + "Binary files a/x and b/x differ\n")),
      (len(_jk969["rows"]), _jk969["closes"], _jk969["why"], "NOT READ" in (_jk969["closes_why"] or ""))],
     [[10], True, True, (2, [], None, True)])
```

- [ ] **Step 2: run, see `NameError`.**

- [ ] **Step 3: implement**

```python
# RUN: impl
MASTER_LOG_FMT = "--format=%h%x09%cd%x09%s"     # sha, committer time (GIT_DATE's form), subject
CLOSE_LOG_FMT = "--format=@@C %h%x09%cd%x09%s"  # the same, marked, before each commit's patch of docs/backlog.md
GIT_DATE = f"--date=format-local:{SECOND_FMT}"  # backlog #969: git writes the script's own naive stamp form
PAST_MAX = 30           # days of master's log the page reads: the most the "Past" control can show
SUBJECT_KEYS_RE = re.compile(r"\b(backlog|PR) #(\d+)((?:\s*(?:,|and|&|/)?\s*#\d+)*)")
_ROW_LINE_RE = re.compile(r"^([+-])\|\s*(\d+)\s*\|")
# what `git log -p` prints after a commit line (r2 Codex M2): anything else is NOT this parser's input
_PATCH_LINE = ("diff ", "index ", "@@ ", "new file mode", "deleted file mode", "old mode", "new mode",
               "similarity index", "rename from", "rename to", "\\ ", "+", "-")


def subject_keys(subject: str) -> list:
    """PURE. Every key a subject names, in order, each ONCE. A prefix covers the bare numbers after it:
    `(backlog #493 #940, #941 and #942) (#742)` is four backlog keys; the trailing `(#742)` is a PR number, read by
    SUBJECT_PR_RE, never a backlog key. `REF_RE` alone reads only the first key after a prefix."""
    out = []
    for kind, first, more in SUBJECT_KEYS_RE.findall(subject):
        for n in (first, *re.findall(r"#(\d+)", more)):
            if (kind, int(n)) not in out:
                out.append((kind, int(n)))
    return out


def git_stamp(text):
    """PURE. git's `%cd` under GIT_DATE -> the same 19-character naive stamp; None when it is not exactly one (a
    time with an offset, a minute, a word). Nothing aware is made: the stamp is wall time in this process's zone,
    which git inherited (Phase 6 candidate D)."""
    try:
        return _dt.datetime.strptime(str(text), SECOND_FMT).strftime(SECOND_FMT)
    except ValueError:
        return None


def parse_landed(text: str) -> list[dict]:
    """PURE. `git log` in MASTER_LOG_FMT and GIT_DATE -> one dict a commit, as git orders them (newest first).
    `at` is the commit's naive stamp (compared with the build's cut as a string), `keys` its `subject_keys`."""
    out = []
    for ln in text.splitlines():
        sha, _, rest = ln.partition("\t")
        stamp, _, subj = rest.partition("\t")
        at = git_stamp(stamp)
        if not sha or at is None:
            raise Malformed(f"a line of master's log is not sha, stamp and subject: {ln[:80]!r}")
        m = SUBJECT_PR_RE.search(subj)
        out.append({"sha": sha, "at": at, "subject": subj,
                    "pr": int(m.group(1)) if m else None, "keys": subject_keys(subj)})
    return out


def parse_closes(text: str) -> list[dict]:
    """PURE. `git log -p --unified=0` of docs/backlog.md in CLOSE_LOG_FMT -> one dict per row CLOSED by a commit:
    a `+` line of the row whose Status cell classifies `done` while the commit's `-` line of it did not.
    A non-blank line that is neither a commit line nor one of git's patch lines (`_PATCH_LINE`) is MALFORMED —
    output this parser does not know is never read as "no closes" (r2 Codex M2).
    ⚠ BOUNDS: a row ADDED already done is not a close; a row re-closed is listed at each close."""
    out, cur, before = [], None, {}
    for ln in text.splitlines():
        if ln.startswith("@@C "):
            sha, _, rest = ln[4:].partition("\t")
            stamp, _, subj = rest.partition("\t")
            at = git_stamp(stamp)
            if not sha or at is None:
                raise Malformed(f"a commit line of docs/backlog.md's log is not sha, stamp and subject: {ln[:80]!r}")
            cur, before = {"sha": sha, "at": at, "subject": subj}, {}
            continue
        if not ln.strip():
            continue
        if cur is None or not ln.startswith(_PATCH_LINE):
            raise Malformed(f"a line of docs/backlog.md's log is not a commit line or a patch line: {ln[:80]!r}")
        m = _ROW_LINE_RE.match(ln)
        if not m:
            continue
        n, status = int(m[2]), _BS.classify(ln[1:].strip().strip("|").split("|")[-1].strip())
        if m[1] == "-":
            before[n] = status
        elif status in _BS.CLOSED and n in before and before[n] not in _BS.CLOSED:
            out.append(dict(cur, row=n))
    return out


def landed_goals(keys, goals: list[dict]) -> list[str]:
    """PURE. The goals a set of keys serves, in the tree's order, each ONCE: every goal with a thread naming one.
    ⚠ BOUND: a subject that merely MENTIONS a row places the commit under that row's goal."""
    named = set(keys)
    return [goal_head(i, g["slug"]) for i, g in sorted(zip(goal_numbers(goals), goals), key=lambda ig: ig[0])
            if named & {tuple(r) for t in g["threads"] for r in t.get("refs") or []}]


def row_keys(row: dict) -> list:
    """PURE. A landed commit's keys: its subject's, then its PR number when the subject did not name it."""
    pr = [("PR", row["pr"])] if row.get("pr") is not None and ("PR", row["pr"]) not in row["keys"] else []
    return [*row["keys"], *pr]


def read_landed(root, run, build_at, days: int = PAST_MAX, fetch: bool = True) -> dict:
    """What landed on origin/master from midnight `days` before the build's day up to the build's own stamp (the
    CUT: a commit after it is dropped, whenever git is asked). FETCHES first, so a page built by `--page` alone is
    as fresh as the build; a failed fetch is SAID, and the read goes on against the local ref. Every time here is
    a naive stamp in this process's zone — git is asked with GIT_DATE — so the cut is a string compare.
    ⚠ BOUND (CUT_BOUND): a merge inside the repeated fall-back hour can sit on the wrong side of the cut.
    -> {"rows", "closes", "why", "tip", "tip_at", "fetched", "fetch_why", "closes_why"}: `why` is set, with rows
    and closes empty, when master's log could not be read; `closes_why` when only docs/backlog.md's patch was not."""
    out = {"rows": [], "closes": [], "why": None, "tip": None, "tip_at": None, "fetched": False, "fetch_why": None,
           "closes_why": None}
    b = _build(build_at)            # Phase 6 D: a datetime or a date RAISES, before anything runs
    if b is None:
        return dict(out, why="no build stamp: the window has no end")
    cut = read_stamp(b).strftime(SECOND_FMT)     # the build's stamp at second precision: one form to compare
    if fetch:
        rc, msg = run(["git", "fetch", "--quiet", "origin", ASK_FETCH_REFSPEC], root, 60)
        out["fetched"], out["fetch_why"] = rc == 0, (None if rc == 0 else f"git fetch exited {rc}")
    else:
        out["fetch_why"] = "not asked to fetch"
    rc, tip = run(["git", "log", "-1", "origin/master", GIT_DATE, MASTER_LOG_FMT], root, 30)
    tips = parse_landed(tip) if rc == 0 and tip.strip() else []
    if not tips:
        return dict(out, why=f"origin/master is not readable (git log exited {rc})")
    out["tip"], out["tip_at"] = tips[0]["sha"], tips[0]["at"][:16]
    window = [f"--since={day_start(b, days)}", f"--until={cut}", GIT_DATE]    # naive, read by git in its own zone
    # r2 Codex H2: master's FIRST-PARENT line, and a merge's diff against its first parent — measured over 60 days,
    # the same 215 closes as a plain `-p` and no slower; a close only a merge commit carries is read
    rc, log = run(["git", "log", "origin/master", *window, "--first-parent", MASTER_LOG_FMT], root, 30)
    if rc != 0:
        return dict(out, why=f"git log origin/master exited {rc}")
    rc2, patch = run(["git", "log", "origin/master", *window, "--first-parent", "--diff-merges=first-parent", "-p",
                      "--unified=0", CLOSE_LOG_FMT, "--", "docs/backlog.md"], root, 30)
    try:
        rows = [r for r in parse_landed(log) if r["at"] <= cut]
    except Malformed as exc:
        return dict(out, why=str(exc))
    closes, closes_why = [], None
    if rc2 != 0:
        closes_why = f"docs/backlog.md's log exited {rc2}: rows closed with no merge NOT READ"
    else:
        try:
            closes = [x for x in parse_closes(patch) if x["at"] <= cut]
        except Malformed as exc:
            closes_why = f"{exc}: rows closed with no merge NOT READ"
    return dict(out, rows=rows, closes=closes, closes_why=closes_why)
```

- [ ] **Step 4: run, set the count.**
- [ ] **Step 5: mutations** — each dies in every zone (the cases are zone-free; the R4 fold ran each under the
  default zone, `TZ=UTC` and `TZ=Asia/Tokyo`). T6a only the first key after a prefix is read
  (`for n in (first, *re.findall(…))` → `for n in (first,)`), dies on 6.1b and 6.3; T6b a commit after the build's
  stamp is kept (`if r["at"] <= cut]` → `]`), dies on 6.4; T6c nothing fetches (`if fetch:` → `if False:`), dies on
  6.4 and 6.5; T6d a reworded done row reads as a close (the `before[n] not in _BS.CLOSED` clause dropped), dies on
  6.6; T6f a failed WINDOW `git log` reads as an empty window (`if rc != 0:` → `if False:`), dies on 6.5's window
  subcase (r3 CLAUDE L1); T6g any text is a stamp (`return _dt.datetime.strptime(str(text), SECOND_FMT).strftime(SECOND_FMT)`
  → `return str(text)`), dies on 6.2; T6h a merge's own diff is not read (`"--diff-merges=first-parent", `
  dropped), dies on 6.4; T6i output the parser does not know is read as no closes
  (`if cur is None or not ln.startswith(_PATCH_LINE):` → `if False:`), dies on 6.6b; T6j a minute build stamp is
  compared as it is (`cut = read_stamp(b).strftime(SECOND_FMT)` → `cut = b`), dies on 6.4 (the merge AT the cut is
  dropped and git is asked to `09:30`); T6k the window's log is read without GIT_DATE
  (`f"--until={cut}", GIT_DATE]` → `f"--until={cut}"]`), dies on 6.4. T6e is retired (the P6 fold) and the
  `Clock`'s window mutations K4/K5 with it; the build-time check is N1's (Task 2; it dies on 6.7 too).
- [ ] **Step 6: commit** — subject `Goal-tree timeline S3 (backlog #969): master's merges are read at build time`.

### Task 7: what was done, and when

**Files:** Modify `scripts/goal-tree.py`: `agendas`, `derive_agenda`, `agenda_history`, `snap_agenda`,
`snap_history`; new `past_items`.

**Interfaces — produces:**
- `agendas()` gives each agenda `ticked_at: [[step, at], …]` beside `ticked`; `derive_agenda`'s result and each
  `agenda_history` entry carry it. `snap_agenda` and `snap_history` accept its absence and return malformed
  for a value that is not a list of `[int, str]` pairs.
- `past_items(snap: dict, landed: dict, build_at) -> list[dict]` (`landed` is `read_landed`'s result; `build_at`
  the build's stamp, `_build`-checked: a datetime or a date RAISES `TypeError`), each
  `{"at": "YYYY-MM-DD HH:MM", "kind": "pr" | "commit" | "row" | "tick" | "replaced", "text": str,
  "goals": list[str], "dated_by": str, "sha": str | None}`, newest first. `dated_by` is one of exactly:
  `merged on master`, `committed to master with no PR`, `closed in docs/backlog.md on master`, `ticked by hand`,
  `done by then: dated by its plan's replacement, the latest it can be`.
- **Where an item's time comes from (Phase 6 candidate D).** Every item's `at` is a stored NAIVE stamp's first
  16 characters: a `tick`'s and a `replaced` item's from `ticked_at` / `replaced_at` (wall time the recording
  build wrote), a `landed` row's or close's from its `at` (wall time git wrote under GIT_DATE, in the same process
  zone). One string sort orders them; a day is `stamp_day(at)`, a stamp's first ten characters, for every kind.
  With `build_at` None, `past_items` still returns every item (nothing needs a zone); Task 8 says the window has
  no end.

Rules, each a case:

- **7.1** every `landed` row is one item: `pr` when it has a PR number, else `commit`; its goals are
  `landed_goals(row_keys(row), goals)` — every key its subject names, each goal once (Claude H2).
- **7.2** every pair in `ticked_at`, of the current agenda and of every earlier one, is one `tick` item with
  that step's text. A tick whose time is not a time is not dated: it is counted in the timeline's notes (Task 8).
- **7.3** an old snapshot (no `ticked_at`) gives no tick item and no error; a wrong-shaped `ticked_at` makes
  `snap_agenda` (or `snap_history`) malformed.
- **7.4** a `replaced` item: a step of an EARLIER agenda whose frozen state is `merged`, that has no tick, and
  whose declared source (`step_refs(text)[0]`) names no key that any `landed` row's `row_keys` names and no
  row that a `landed` close names. Its time is the
  agenda's `replaced_at`. The same step text in several earlier agendas gives ONE item, at the EARLIEST
  `replaced_at` it was frozen `merged` — the tightest bound the log holds.
- **7.5** ⛔ a step that declares `PR #20`, frozen `merged`, with PR #20 in `landed`, gives ONE item, the `pr`
  one: never a second `replaced` item for the same work.
- **7.6** a step of the CURRENT agenda that is done with no merge and no tick gives no item (nothing dates it).
- **7.7** (Decision 14) every `landed` close is one `row` item, `backlog #N closed`, with the close's sha and
  time, goals from `landed_goals([("backlog", N)], goals)`; a close whose commit is a listed row whose
  `row_keys` already name `backlog #N` gives NO second item. Fixture: the 31-row audit shape — one commit,
  three closes, a subject naming none of them — gives three `row` items.
- **7.9** ⛔ (Phase 6 D) a landed row whose `at` is `2026-12-16 21:05:00` is the item `21:05` on day 12-16,
  run under the default zone, `TZ=UTC` and `TZ=Asia/Tokyo` in one case (a subprocess sets TZ itself): the time
  is the stamp git wrote, never re-rendered. `past_items(snap, landed, _dt.datetime(2026, 12, 17, 9, 30))` RAISES
  `TypeError`.
- **7.8** ⛔ a batch merge `(backlog #493 #940 #941 #942) (#742)` is ONE `pr` item under every goal any of its
  keys names; a step declaring `backlog #941`, frozen `merged`, gives no `replaced` item beside it.

⚠ BOUND, written in `past_items`' docstring: a derived step whose merge is older than `PAST_MAX` days and whose
text was first frozen `merged` inside the window reads as a `replaced` item; the label says how it was dated.

- [ ] **Step 1: write cases 7.1 to 7.9. Step 2: run, fail. Step 3: implement. Step 4: run, set the count.**
- [ ] **Step 5: mutations** — T7a tick times are dropped again (`ticked_at` never appended), dies on 7.2; T7b a
  repeated step keeps its LATEST replacement (`min` → `max`), dies on 7.4; T7c a merged PR's step is listed
  twice (the `landed` exclusion → `False`), dies on 7.5; T7d closes are not listed (the `row` loop → nothing),
  dies on 7.7; T7e a close already named by its merge is listed twice (the `row_keys` exclusion → `False`),
  dies on 7.7; (7.8's exclusion is T7c's line read over `row_keys`, so T7c dies on 7.8 too); T7f a landed
  row's time loses its minute (`row["at"][:16]` → `row["at"][:13]`), dies on 7.9 in every zone (the case sets
  each zone itself).
- [ ] **Step 6: commit** — subject `Goal-tree timeline S3 (backlog #969): done work is dated by merge, tick or replacement`.

### Task 8: one timeline, and its window

**Files:** Modify `scripts/goal-tree.py`: new `PAST_DAYS = 7`, `NEXT_DAYS = 7`, `tl_hidden`, `TL_JS`,
`timeline`, `timeline_html`, `timeline_lines`; `agenda_html`, `_agenda_body_lines`, `render_page`,
`write_page`, `render_text` gain `landed=None` (beside Task 3's `build_at`); `main` reads it and gains `--past-days` and `--next-days`;
the page's script line (where `since_script()` is emitted) also emits `TL_JS`; `CSS`.

**Interfaces — consumes:** `step_nodes`, `past_items`, `read_landed`, `day_heading`, `when_dates`.
**Produces:**
- `tl_hidden(band: str, off: int, past: int, nxt: int) -> bool` and the same rule in `TL_JS`.
- `timeline(snap, landed, build_at, past=PAST_DAYS, nxt=NEXT_DAYS) -> dict`: opens with `_build(build_at)` — a
  datetime or a date RAISES `TypeError`, an unreadable `str` `ValueError`; `today` is `stamp_day(build_at)`, its
  first ten characters;
  `{"groups": [group], "notes": [str]}`; a group is `{"band": "today" | "next" | "past" | "always",
  "off": int, "heading": str, "done": [past item], "plans": [step_nodes group], "hidden": bool}`.
  `landed` is `read_landed`'s dict, or `None` when the caller did not read it.
- `timeline_html(tl: dict, repo, past: int, nxt: int) -> str`; `timeline_lines(tl: dict) -> list[str]`.

How groups are made (each line has a case below):

1. **Today** is always first: band `today`, `off` 0, heading `day_heading(today, today)`.
2. **Plan groups** come from the CURRENT agenda's `step_nodes` groups. A group dated to ONE day that is today
   or later joins that day's group as its plan. A single day BEFORE today is never put in that day's group
   (that group holds done work only): it is its own overdue group, headed `Mon 12-15 (planned)`. A dated RANGE
   is its own group, headed `range_heading`, with `off` = its first day minus today. An UNDATED group is its own
   group, headed `undated_heading` (`Wed 12-16 (undated plan, written 12-16 22:00, 1 day ago)`: the RECORDED
   date and its age, never a relative word — the row's ruling) with `undated_note` beneath, band `always`, and
   is never put under any day's group (Decision 4).
3. **A plan group's band:** `next` when it starts after today; `always` when it is undated, or its last day is
   before today (overdue: its heading gains ` — ⚠ N not done` when N of its steps are not done), or it
   covers today.
4. **Past days** come from `past_items`, one group per day that has an item, band `past`, newest first.
5. **Order:** Today; then every dated `always` and `next` plan group by first day ascending; then every undated
   group in agenda order; then past days descending.
6. **Hidden:** `tl_hidden(band, off, past, nxt)`. A hidden group is still in `groups` and in the page, with the
   `hidden` attribute, so the control can show it. `notes` says how many are hidden on each side.
7. **A done item** sits under its first goal; items with no goal under `no goal`, last.
8. **`landed` is `None` or carries a `why`:** `notes` leads with
   `⚠ merges on master NOT READ (<why>): the past days below are NOT COMPLETE`, ticks and replacements are
   still listed, and `timeline_html` renders the note as `<p class="warn">`. **A `fetch_why`** gives
   `⚠ origin was NOT fetched at this build (<fetch_why>): merges after <tip_at> may be missing`, also a warn
   paragraph; **a `closes_why`** gives its own warn line. **When `tip` is not the snapshot's `head`**, a note
   says `plan states are the snapshot's (<head>); merges are read to <tip>` (Codex BLOCKER: the two clocks are
   named, never merged in silence). **Always, last:** the two bounds of candidate D, `AGE_BOUND` and
   `CUT_BOUND` (Task 2), each its own note line — so the reader of an age warning or of a day near the cut finds
   them on the same page: (a) an age is up to one hour off across a daylight-saving change; (b) a merge inside
   the repeated fall-back hour can sit on the wrong side of one build's cut.
9. **The Today heading** reads `Today — Thu 12-17 · as of this build, 12-17 09:30` (Claude L4: the build's own
   stamp, `build_at[5:16]`; no zone name — the stamp is the machine's wall time, as every stamp of the script is).

The page: `<h3>All steps: done and planned, by day</h3>`, then

```html
<p class="tl-ctl"><label>Past <input type="number" id="tl-past" min="0" max="30" value="7"> days</label>
<label>Next <input type="number" id="tl-next" min="0" max="30" value="7"> days</label>
<span id="tl-more"></span></p>
<section class="tl-day" data-band="today" data-off="0"><h4 class="ag-when">Today — Thu 12-17</h4>
<h5>Done — read from origin/master at abc1234 (fetched at this build)</h5>
<p class="focus-g"><span class="chip">GOAL 1 · alpha</span></p>
<ul class="tl-done"><li data-sha="abc1234"><div class="st-title">21:05 · PR #762 the subject</div>
<ul class="st-facts"><li class="st-status">merged on master</li>
<li class="st-goals">→ GOAL 1 · alpha, GOAL 2 · beta</li></ul></li></ul>
<h5>Planned</h5>
<!-- steps_html of this day's plan groups -->
</section>
```

- [ ] **Step 1: the window rule, in both languages, against ONE independent table**

```python
# RUN: cases
_T969 = [("past", -7, 7, 7, False), ("past", -8, 7, 7, True), ("past", -1, 0, 0, True),
         ("next", 7, 7, 7, False), ("next", 8, 7, 7, True), ("next", 1, 0, 0, True),
         ("today", 0, 0, 0, False), ("always", -20, 0, 0, False), ("always", 20, 0, 0, False)]
case("969 8.1 the window hides a past day older than X and a planned group starting after Y; never today, "
     "nor a group that is always shown",
     [tl_hidden(b, o, p, n) for b, o, p, n, _ in _T969], [w for *_, w in _T969])


def _node969(prog):
    import subprocess as _sp
    import tempfile as _tf
    with _tf.TemporaryDirectory() as dx:
        f = pathlib.Path(dx) / "p.js"
        f.write_text(prog, encoding="utf-8")
        try:
            r = _sp.run(["node", str(f)], capture_output=True, text=True, timeout=30)
        except FileNotFoundError:
            return "CANNOT RUN: node is not on PATH — treat this as NOT RUN"
        return r.returncode, r.stdout.strip()


case("969 8.1b the page's script holds the SAME rule: under node it answers the same table",
     _node969(TL_JS + "\nconsole.log(JSON.stringify(" + json.dumps([list(r[:4]) for r in _T969])
              + ".map(function(r){return module.exports.apply(null,r);})));"),
     (0, json.dumps([w for *_, w in _T969], separators=(",", ":"))))
_C969 = [["7", 7], ["-3", 0], ["99", 30], ["", 0], ["abc", 0], ["2.9", 2]]
case("969 8.1c a typed day count outside 0..PAST_MAX is clamped, never used raw (the page writes it back and "
     "says so)",
     _node969(TL_JS + "\nconsole.log(JSON.stringify(" + json.dumps([v for v, _ in _C969])
              + ".map(function(v){return module.exports.clamp(v);})));"),
     (0, json.dumps([w for _, w in _C969], separators=(",", ":"))))
```

```python
# RUN: impl
PAST_DAYS = NEXT_DAYS = 7


def tl_hidden(band: str, off: int, past: int, nxt: int) -> bool:
    """PURE. Whether the window hides a day group: a PAST day more than `past` days back, or a planned group
    that STARTS more than `nxt` days ahead. Today and an `always` group are never hidden. TL_JS holds the same
    rule for the page's controls; case 8.1b runs both against one table."""
    return -off > past if band == "past" else off > nxt if band == "next" else False


TL_JS = r"""(function(){
function tlHidden(band,off,past,next){return band==='past'?-off>past:band==='next'?off>next:false;}
function tlClamp(v){var x=Math.floor(Number(v));return isNaN(x)?0:Math.max(0,Math.min(__PAST_MAX__,x));}
if(typeof module!=='undefined'&&typeof document==='undefined'){module.exports=tlHidden;tlHidden.clamp=tlClamp;return;}
var p=document.getElementById('tl-past'),n=document.getElementById('tl-next');
if(!p||!n)return;
function apply(){var past=tlClamp(p.value),next=tlClamp(n.value),hid=0,said='';
if(String(past)!==p.value||String(next)!==n.value){said=' (days kept between 0 and __PAST_MAX__)';
p.value=past;n.value=next;}
document.querySelectorAll('.tl-day').forEach(function(d){
var h=tlHidden(d.dataset.band,+d.dataset.off,past,next);d.hidden=h;if(h)hid++;});
document.getElementById('tl-more').textContent=(hid?hid+' day group(s) outside this window':'')+said;}
p.addEventListener('input',apply);n.addEventListener('input',apply);apply();
})();""".replace("__PAST_MAX__", str(PAST_MAX))
```

  `TL_JS` is defined after `PAST_MAX` (it reads it once, at import).

- [ ] **Step 2: the timeline's cases.** Fixture: build `2026-12-17 09:30`; `landed` (a `read_landed` dict,
  `tip` `abc1234`, `fetched` true) holding one PR on 12-17, one on 12-16 under no goal, one PR on 12-15, one
  direct commit on 12-12, one PR on 12-08 (9 days back), and one close of `backlog #10` on 12-16; a snapshot
  whose `head` is `abc1234`; an agenda recorded `2026-12-16 22:00` with groups `12-17`, `12-18..12-20 x`,
  `12-30`, `12-15` (one step not done) and `later` (a stored undated group: the reader still accepts it).
  - **8.2** ⛔ every `landed` row inside 7 days is an item of a group that is not hidden: the PR on its day, the
    no-goal PR under `no goal`, the direct commit labelled `committed to master with no PR`.
  - **8.3** ⛔ the PR 9 days back is in a group with `hidden` true at 7 days, and not hidden at `past=9`; in the
    page it is present with the `hidden` attribute.
  - **8.4** ⛔ each step is in exactly ONE group, and that group's heading holds its planned date: the `12-17`
    step under `Today — Thu 12-17`, the range's steps under `Fri 12-18 – Sun 12-20 (planned, x)`, the `12-30`
    step in a `next` group hidden at 7 days, the `later` step under `Wed 12-16 (undated plan, written 12-16
    22:00, 1 day ago)` with its note (r2 Codex H3: the row's form, from `undated_heading`). No step appears
    under today unless its heading is dated today or covers it.
  - **8.6b** ⛔ (Codex High, Claude M2) the `12-15` plan is its OWN group `Tue 12-15 (planned) — ⚠ 1 not done`,
    band `always`; the past-day group `Tue 12-15` holds the 12-15 PR and no plan; no group whose heading names a
    day holds the `later` step.
  - **8.5** ⛔ `landed=None`, and a `landed` whose `why` is `git log origin/master exited 128`: the first note is the NOT
    READ line, the page holds it in a `<p class="warn">`, and no group says nothing landed.
  - **8.6** `past=0, nxt=0`: Today, the overdue `12-15` group (heading ends ` — ⚠ 1 not done`) and the `later`
    group are not hidden; every past day and the `12-18` range are.
  - **8.7** the order of headings is Today, then dated plan groups ascending by first day, then the undated
    group, then past days descending; the undated group's heading is the one 8.4 names, and the past-day group
    `Wed 12-16` is a DIFFERENT group from it (a heading naming 12-16 does not make the undated plan that day's).
  - **8.8** a day with no done item and no plan has no group; Today with neither says `nothing landed yet today`.
  - **8.9** `--print` (`timeline_lines`) lists the same groups under the same headings, one line per item,
    and only the groups that are not hidden.
  - **8.10** the page emits `TL_JS` once; `node --check` passes on it; the inputs' `value`s are the `past` and
    `nxt` the page was built with; `max` is `PAST_MAX`.
  - **8.11** ⛔ (Codex BLOCKER) a `landed` with `fetched` false and a `fetch_why`: the page holds the `NOT
    fetched at this build` warn paragraph, and the Done heading says `not fetched`; with `fetched` true it says
    `fetched at this build` and names `abc1234`.
  - **8.12** a snapshot whose `head` is not `tip`: one note names both; equal: no such note. A `closes_why`:
    its warn line.
  - **8.13** ⛔ every done `li` holds a `data-sha` (the close and the PRs) or none (a tick, a replacement), one
    `st-title` holding the time and text only, and its `dated_by` and goals as `st-facts` children; the
    `backlog #10` close is ONE `row` item.
  - **8.14** ⛔ (C1) `timeline` RAISES `TypeError` given a naive datetime, an aware datetime or a date as its
    build time; the fixture's build stamp is `"2026-12-17 09:30:00"` and the Today heading ends `12-17 09:30`.
  - **8.15** ⛔ (BOUNDS, R4) the notes' last two lines are `AGE_BOUND` and `CUT_BOUND`, with or without
    `landed`, and the page holds both in its notes.
- [ ] **Step 3: run, see them fail. Step 4: implement.** `main` reads `landed = read_landed(root, run,
  build_at[0])` once when `a.page or a.print_` — `build_at[0]` being the ONE stamp Task 3's `read_clock` wrote
  (candidate D: the same naive stamp the log carries; the fall-back hour's ambiguity is CUT_BOUND, said in the
  notes) — and passes it and the two day counts down; `timeline` is given the same stamp. A test passes
  `fetch=False` through an injected `run` that answers the fetch. `agenda_html` replaces its `<h3>All
  steps</h3>` block with `timeline_html(timeline(snap, landed, build_at, past, nxt), repo, past, nxt)`; with
  `build_at` None it renders the plan groups only, under `<h3>All steps</h3>`, with no relative word.
  `--past-days` and `--next-days` are integers from 0 to `PAST_MAX`; anything else is an argparse error.
- [ ] **Step 5: run the suite, set the count.** Existing cases that split on `<h3>All steps</h3>` are re-read.
- [ ] **Step 6: mutations** — T8a the window hides nothing in the past (`-off > past` → `False`), dies on 8.1;
  T8b the script's rule differs (`-off>past` → `-off>=past` in `TL_JS`), dies on 8.1b; T8c a hidden day is left
  out of the page, dies on 8.3; T8d a dated step falls under today (the single-day join keyed on today),
  dies on 8.4; T8e an unread log says nothing (the NOT READ note dropped), dies on 8.5; T8f an undated plan
  group obeys the window (band `always` → `past`), dies on 8.6; T8g `--print` lists hidden groups, dies on 8.9;
  T8h a failed fetch is not said (the `fetch_why` note dropped), dies on 8.11; T8i a past single-day plan joins
  its day's group (the "today or later" test dropped), dies on 8.6b; T8j a done item's facts are put on its
  title line, dies on 8.13; T8k the typed day count is used raw (`tlClamp` returns its input), dies on 8.1c
  (seen red against the plan's own block in the r1 fold); T8l the bounds are not said (the `AGE_BOUND`,
  `CUT_BOUND` notes dropped), dies on 8.15; N1 (Task 2) dies on 8.14 as well.
- [ ] **Step 7: commit** — subject `Goal-tree timeline S3 (backlog #969): All steps is one timeline around the build day`.

### Task 9: the built page, the documents, the row

**Files:** Modify `scripts/goal-tree.py` (the module docstring's agenda paragraph and its case count);
`docs/dashboard-entries.md` only if it shows an agenda heading (`grep -n 'record-agenda' docs/dashboard-entries.md`);
`docs/backlog.md` row 969 (the coordinator's, at landing).

- [ ] **Step 1: build a preview and read it.** `python3 scripts/goal-tree.py --page --out "$TMPDIR/gt-969.html"`,
  then run one script over the built file that prints only COUNTS: headings in the timeline; headings holding a
  relative word; of those, how many hold `MM-DD` (the two must be equal); `<pre` inside the agenda section
  (must be 0); and the SHA SETS (Codex blind spot: counts can match while a merge is missing): the set from
  `git log origin/master --first-parent --since=<midnight 7 days before the build's day> --until=<the build's stamp>
  --date=format-local:%Y-%m-%d %H:%M:%S --format=%h`, minus the page's `data-sha` values of `data-kind="pr"` and `data-kind="commit"` items in groups
  that are not hidden, must be EMPTY; and the shown items' count must EQUAL that set's size PER KIND (r2 Codex
  M4: a row close carries a `data-sha` too, so a missing merge can hide behind a close of the same commit) —
  the script prints each difference and each count. The `data-kind="row"` items are counted on their own and
  checked against `parse_closes` over the same window. Record the commit the preview was built at, the tip the page names, and whether it fetched,
  beside the numbers in the PR body.
- [ ] **Step 2: look at it once in a browser at 900 px wide** (the coordinator's, Phase 4): no horizontal
  scroll bar in the section; the Past field at 30 shows more days. A screenshot goes to `.screenshots/`.
- [ ] **Step 3: record a dated agenda once** (`## MM-DD` headings) with `--record-agenda`, rebuild, and confirm
  the plan groups sit under those dates. This is the first live use of the new grammar.
- [ ] **Step 4: sweep cost.** Append the predicted seconds to `scripts/sweep-growth.jsonl` (the coordinator's).
- [ ] **Step 5: tick backlog row 969** with the PR number, and commit.

---

## Open decisions

1. **Recording an UNDATED heading — DECIDED in the r1 fold: refused.** Both reviewers showed that accepting it
   and showing it under the recorded day reproduces the misreading the row exists to end (a "today" group
   rendered under Today on a later build). `--record-agenda` now refuses a group with no date (Decision 4,
   cases 1.7, 1.7b, 1.8); a STORED undated group, which the log already holds, is shown as its own group headed
   `Wed 12-16 (undated plan, written 12-16 22:00, 1 day ago)` — the recorded date and its age, as the row says —
   and never under a day's group (2.3, 3.1, 8.4, 8.6b). A plan that means "later" writes a range.
2. **A backlog row closed with no merge naming it — DECIDED in the r1 fold: dated from `docs/backlog.md`'s own
   log** (Decision 14, `parse_closes`, cases 6.6, 7.7). Measured over 30 days: 59 of 135 closes had no merge
   naming them, so the gap was not marginal. BOUNDS, stated on the item's label and in `parse_closes`'
   docstring: a row ADDED already done is not a close; a row re-closed after a reopen is listed each time; a
   close inside a commit that also reworded the row is still a close (its `-` line was not done); the read costs
   about 2 s per build.
3. **Authored sub-tasks.** The owner asked for "sub-tasks in an indented sub-list under their main task". The
   row's Fix reads that as the status, keys and goals of a step, and each key of a multi-key step. The agenda
   grammar has no sub-step line. **Recommended: no new grammar here**; if the owner wants to WRITE sub-steps
   (`  - sub`), that is a separate row.
4. **Defaults and order.** Past 7 and Next 7 days, at most 30; Today first, then the plan ascending, then past
   days newest first. **Recommended: as planned**; all four are constants and one sort.

## Self-review (run 2026-12-17, by the plan's author; re-run at the r1 and r2 folds)

- **Spec coverage.** Computed headings: Tasks 2, 3, 8. Build time, not write time: Decisions 5 and 12, cases 2.5,
  2.6, 3.3. Past by merge, row close, tick and replacement, labelled: Tasks 6, 7. Dated grammar, refused undated
  groups and the stored legacy heading: Tasks 1, 2, 3, 8. The 24 h warning: Tasks 2, 3. Adjustable X and Y:
  Task 8. The nested list, per-key children, wrapping: Tasks 3 (S1's `<pre>`), 4, 5. "A backlog row by its
  close": Decision 14.
- **Extract and run (r2 fold).** Every block marked `# RUN:` was extracted from this file and executed against
  the worktree's `scripts/goal-tree.py`, with every `# REPLACE`/`# WITH` edit (26, Tasks 1 and 3) applied in
  order to an in-memory copy of the source (each old text found exactly once): **37 of 37 cases passed** —
  Tasks 1, 2, 3 (3.1–3.8, now run: r2 Codex BLOCKER), 6 and Task 8 Step 1 (under `node`) — under the default
  zone, `TZ=UTC` and `TZ=Asia/Tokyo`; cases 2.4d and 6.4b hold a build instant inside the repeated fall-back
  hour. The strict `parse_closes` read the real first-parent patch log of `docs/backlog.md` over 60 days (323
  commits, 215 closes) and 365 days (501 commits, 264 closes) with no malformed line. The prose cases of
  Tasks 4, 5, 7 and 8 need their task's implementation and were not run.
- **Extract and run (P6 fold).** Re-run over the rewritten blocks under the default zone, `TZ=UTC` and
  `TZ=Asia/Tokyo`, with the dumped module's whole `--self-test`; counts in
  `docs/reviews/coordinator/goal-tree-timeline-plan-p6-fold.md`.
- **Extract and run (R4 fold, candidate D).** Re-run over the rewritten blocks (27 edits) under the default zone,
  `TZ=UTC` and `TZ=Asia/Tokyo`: 40 of 40 cases, and the dumped module's whole `--self-test` 847 of 853 in each
  (the 6 are Task 3 Step 4's list). A build at 2026-11-01 01:30 local, fold=0 and fold=1, gave one identical
  `build_at`, day, heading and warning under those three zones and `TZ=America/Los_Angeles`; counts in
  `docs/reviews/coordinator/goal-tree-timeline-plan-r4-coordinator.md`.
- **Mutations seen red at plan time.** In the R4 fold, against the plan's own blocks and in all three zones: every
  T1, T2 (with N1–N4), T3, T6 row the extracted blocks can reach, and T8a, T8b, T8k — 36 of the 61 rows, each on
  the case its table names. T2f, T2h, T2i, K1–K6 and T6e are retired. The other 25 (T1f and Tasks 4, 5, 7, 8)
  have prose cases only (backlog #989); each task's mutation step sees them red before adding them.
- **Not verified here.** The seven re-binds were located by resolving every anchor of
  `scripts/mutations/goal-tree.json` against the functions each task rewrites; they were not run. Task 3's re-read
  list is enumerated by the P6 fold's whole-suite run (Step 4); Task 5's is not: it gives the search that finds them.
- **Types (R4 fold, candidate D).** `build_at` is the build's naive `SECOND_FMT` stamp from `main` (`build_at[0]`)
  or `None`; every function that takes it passes it through `_build`, which raises `TypeError` on anything but a
  `str` (a datetime, aware or naive, or a date) and `ValueError` on a `str` that is not a stamp. No aware datetime
  is made anywhere in the agenda or the timeline. `built` and `judge` keep their
  existing string consumers. `landed` is `read_landed`'s dict or `None`. A `step_nodes` group is the unit
  `timeline` places.
