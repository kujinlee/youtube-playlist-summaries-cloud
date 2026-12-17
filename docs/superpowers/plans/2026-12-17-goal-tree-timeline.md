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
read; every date endpoint is checked against the year it resolves to when recording. Nothing is built.

> **For agentic workers:** REQUIRED SUB-SKILL: `superpowers:subagent-driven-development` — a NEW subagent per
> task, per fold and per review round. Steps use checkbox (`- [ ]`) syntax. Read backlog #969 whole before
> writing code (`grep -n '^| 969 ' docs/backlog.md`): the plan states decisions, the row states the request.

**Goal:** On the goal-tree page, the agenda's "All steps" section is ONE timeline around the day the page was
BUILT: what landed on each of the past X days, and what is planned for the next Y days. Every heading is a date
the page computed. Each step is a list item that wraps, with its status, the keys it reads and its goals as
indented child lines.

**Architecture:** Everything is in `scripts/goal-tree.py`. Three layers, each pure and each under cases.
(1) **Dates:** `dated_when` reads a dated group heading, `when_dates` gives it a year, and `day_heading`,
`range_heading` and `undated_heading` write every heading from real dates and the build clock. Every wall time is
read in ONE zone, `HOUSE_TZ` (America/Los_Angeles), and ages compare instants; the build is ONE aware instant. (2) **Nodes:**
`step_nodes` is the ONE source of the steps for `--print` and the page; `steps_html` renders it as nested lists.
(3) **Timeline:** `read_landed` fetches, then reads master's commits and the rows `docs/backlog.md` closed, up to
the build's instant; `past_items` dates what was done, and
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
| The build clock reaches the agenda | `render_page` calls `agenda_html(newest, built if judge is None else judge)` | read |
| The suite today | 852 of 852 cases, 49 s wall clock; mutation pin 832 | `python3 scripts/goal-tree.py --self-test`; `expected_mutations.py` |
| Mutations whose anchor a task REMOVES | 7 (listed in *Global constraints*); `collect` is no longer edited, so backlog #497's anchor stays | r1 fold: every anchor in `scripts/mutations/goal-tree.json` resolved against the functions each task rewrites (`agenda_step_items`, `agenda_html`'s All-steps and history joins, `render_text`'s call) |
| The subject form of a batch | `REF_RE` reads one key per prefix: `(backlog #493 #940 #941 #942) (#742)` gives `backlog 493` only | r1 Claude H2, re-read in `page_markup.KEY_REF` |
| Rows closed with no merge naming them | over the 30 days to `073c40b33`: 142 commits touched `docs/backlog.md`; 135 row closes (a `+` line classified `done`, its `-` line not); **59** of them in a commit whose subject does not name the row (one audit commit closed 31). `git log -p --unified=0` over the file took 1.8–2.7 s | a measuring script over `git log origin/master --since=30d -p --unified=0 -- docs/backlog.md`, statuses through `backlog_status.classify` |
| The build clock | `main.read_clock` is the process's naive local clock; `--page` alone never calls `collect`, so nothing fetches | read |
| Row closes that only a merge commit's diff holds | over the 60 days to `073c40b33`: **0** merge commits on master (first-parent or not; the newest of 82 merges ever is 2026-07-30); `git log -p` of `docs/backlog.md` read 323 commits and 215 closes in 2.57 s, `-m --first-parent` and `--first-parent --diff-merges=first-parent` the same 215 (set difference empty both ways) in 2.32 s and 2.41 s | r2 fold, a measuring script over the three `git log` forms, statuses through `backlog_status.classify` |
| The code blocks marked RUN below | executed against the worktree's `scripts/goal-tree.py` (Task 1's two edits applied to an in-memory copy): 24 of 24 cases passed, also under `TZ=UTC` and `TZ=Asia/Tokyo` (*Self-review*) | the extract-and-run script in the scratch directory |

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
5. **Every relative word is computed from the BUILD clock.** A caller with no clock (`built=None`) gets headings
   with no relative word at all, never one computed from the snapshot's or the agenda's time.
6. **Master's merges are read at BUILD time and are never stored in a snapshot.** `read_landed` FETCHES
   (`git fetch --quiet origin ASK_FETCH_REFSPEC`, 60 s), names `origin/master`'s tip, then reads the log between
   HOUSE midnight X days back and the build's own instant. A failed fetch is said on the page and the past days are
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
12. **One zone, one cutoff, one AWARE build instant.** `HOUSE_TZ = ZoneInfo("America/Los_Angeles")`. `main`
    reads the build clock ONCE as an aware instant, `build_at` (`_dt.datetime.now(_dt.timezone.utc).astimezone()`:
    its two existing stamps are cut from it as before, and the instant itself is what dates, ages and cuts — r2
    Codex H1: a house wall stamp read back is ambiguous for the hour after fall-back). `build_instant(built)` takes
    an aware datetime as it is, and reads a house stamp (a fixture, an injected `now`) under `house_instant`'s fold-0
    BOUND; a naive datetime is refused. Every stored `at` is read as house wall time; git's `%cI` (with its offset)
    is converted. The cutoff is the build instant: `--until=` it, and a row after it is dropped in Python too. Ages
    subtract in UTC.
13. **A subject names every key after its prefix.** `subject_keys` expands `backlog #A #B, #C and #D`; it places a
    merge under every goal any key names, once, and is the key set rule 7.4 excludes.
14. **A backlog row closed with no merge naming it is dated by `docs/backlog.md`'s own log** (`parse_closes`): one
    `row` item, `backlog #N closed`, dated_by `closed in docs/backlog.md on master`, unless the closing commit is a
    listed merge whose subject keys already name the row. Both logs walk master's FIRST-PARENT line, and the patch
    log diffs a merge against its first parent (`--diff-merges=first-parent`), so a close that only a merge commit
    carries is read (r2 Codex H2; 0 such merges in the last 60 days, measured, and no cost measured). Output the
    parser does not recognise is `closes_why` (NOT READ), never an empty list.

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
- **Every mutation named in a task is seen RED by hand first** against the case it names, then added to
  `scripts/mutations/goal-tree.json`. Local runs are PARTIAL: `python3 scripts/check-plan-code.py --mutate .
  --only scripts/goal-tree.py`. Run `python3 scripts/check-plan-code.py --anchors` after every task.
- **The suite's time.** 852 cases take 49 s (measured). Every mutation re-runs the suite, so the plan's **56** new
  mutations (T1 8, T2 9, T3 5, T4 3, T5 6, T6 9, T7 5, T8 11 — counted from the tasks' tables after the r2 fold)
  add predicted sweep seconds that `check-sweep-growth.py` judges on each slice's PR.
- **Seven existing mutations lose their anchor and are RE-BOUND, each seen red by its own case; their count does
  not change.** Task 3: *"the text output drops the agenda block (backlog #499, the call site)"* (`render_text`'s
  `ag = agenda_lines(snap)` gains `built`) and *"#509 r1 Codex L2: the page drops the first line of All steps"*
  (its `agenda_step_items(snap, ag)` call gains the clock; it is re-bound again in Task 5). Task 5: *"agenda group labels render as plain step text, not titles (owner 11-11 14:52)"*, *"a group is told
  from a step by indentation again (PR #559 r1)"*, *"a group title is not escaped (PR #559 r1)"*, *"#509: the step
  line drops its goal (owner 2026-11-05)"* (the `goal = (" → "…` line of the page), and *"earlier-agenda wrapper
  closes after the first row (PR #669 r1)"* (`"</pre></details>")`). Confirmed still bound after their task, by
  `check-plan-code.py --anchors`: *"the page omits the earlier agendas"*, the CSS *"the group title loses its
  accent style rule (PR #559 r1)"*, `agendas`' replay-record mutation, and `_agenda_body_lines`' print anchors.
- **The docstring's case count** (`--self-test  # 852 cases`) is set to the total the suite prints, in each task.
- **Shared ledgers are the coordinator's at landing:** `docs/backlog.md`, `expected_mutations.py` (832 + 56 =
  **888**, raised per slice by that slice's count: S1 +22, S2 +9, S3 +25), `scripts/sweep-growth.jsonl`.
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

- **S1** (meets: computed headings, build clock not write time, no step under a day it was not planned for,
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
  --first-parent origin/master --since=<7 days, house midnight> --until=<build>` lists is not a subset of the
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
7. **A build in another zone, at midnight, across DST.** A UTC process at 00:30 UTC is 16:30 the day before in the
   house zone; a merge after the build's instant is not listed; a plan 24.5 elapsed hours old across fall-back
   warns; a build INSIDE the repeated fall-back hour keeps its own instant (2.4b, 2.4c, 2.4d, 6.1, 6.4, 6.4b).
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


case("969 1.7 ⛔ RECORDING refuses an undated group, naming its line and the form; a READER still accepts it",
     [("line 4" in _bad969d(f"window: w\n## 12-15\n- a\n## {w}\n- b\n"),
       "MM-DD" in _bad969d(f"window: w\n## 12-15\n- a\n## {w}\n- b\n")) for w in ("later", "today", "tomorrow")]
     + [_bad969d("window: w\n## 12-15\n- a\n## 12-16..12-18 later\n- b\n"),
        [st["when"] for st in parse_agenda("window: w\n## later\n- b\n")["steps"]]],
     [(True, True)] * 3 + ["ACCEPTED", ["later"]])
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

### Task 2: every heading is computed

**Files:** Modify `scripts/goal-tree.py`: the functions below, right after `when_dates`. Cases in `_cases_969`.

**Interfaces — produces:**
`day_heading(day: date, today: date | None = None) -> str`;
`range_heading(first: date, last: date, today: date | None = None, label: str = "") -> str`;
`undated_heading(recorded: str, built=None) -> str`; `undated_note(when: str) -> str`;
`plan_age_warning(recorded: str, built) -> str | None`;
`group_heading(when: str, recorded: str, built=None) -> str` (the one function a renderer calls);
`build_instant(built) -> datetime | None`; `_day(stamp) -> date | None`; `_build_day(built) -> date | None`.
`built` is the BUILD clock: an aware datetime (what `main` passes, Decision 12) or a house stamp (a fixture, an
injected `now`).

- [ ] **Step 1: write the cases**

```python
# RUN: cases
D, T = _dt.date, _dt.date(2026, 12, 17)        # 2026-12-17 is a Thursday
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
     [undated_heading("2026-12-14 15:02", "2026-12-17 09:30"), undated_heading("2026-12-16 08:00", "2026-12-17 09:30"),
      undated_heading("2026-12-17 08:00", "2026-12-17 09:30"), undated_heading("t", "2026-12-17 09:30"),
      undated_note("today")],
     ["Mon 12-14 (undated plan, written 12-14 15:02, 3 days ago)",
      "Wed 12-16 (undated plan, written 12-16 08:00, 1 day ago)",
      "Thu 12-17 (undated plan, written 12-17 08:00, 0 days ago)",
      "undated plan, written at an unreadable time (t)",
      'its own heading said "today" — not a date this page computed'])
case("969 2.4 a plan more than 24 h older than the BUILD carries a warning with its recorded time; at 24 h "
     "exactly it does not, 15 s past it does; an unreadable time is NOT KNOWN, never silent",
     [plan_age_warning("2026-12-16 09:30", "2026-12-17 09:30"),
      plan_age_warning("2026-12-16 09:30", "2026-12-17 09:30:15"),
      plan_age_warning("2026-12-11 15:02", "2026-12-17 09:30"),
      plan_age_warning("t", "2026-12-17 09:30"), plan_age_warning("2026-12-16 09:30", "t")],
     [None,
      "⚠ this plan was written 2026-12-16 09:30, 1 d 0 h before this page was built (2026-12-17 09:30 "
      "America/Los_Angeles)",
      "⚠ this plan was written 2026-12-11 15:02, 5 d 18 h before this page was built (2026-12-17 09:30 "
      "America/Los_Angeles)",
      "⚠ this plan's recorded time is unreadable (t): its age is NOT KNOWN",
      "⚠ the build time is unreadable (t): this plan's age is NOT KNOWN"])
case("969 2.4b ⛔ the age is ELAPSED time across a DST change: 10-31 12:00 to 11-01 11:30 is 24.5 h (fall back), "
     "03-07 12:00 to 03-08 12:15 is 23.25 h (spring forward)",
     [plan_age_warning("2026-10-31 12:00", "2026-11-01 11:30"), plan_age_warning("2026-03-07 12:00", "2026-03-08 12:15")],
     ["⚠ this plan was written 2026-10-31 12:00, 1 d 0 h before this page was built (2026-11-01 11:30 "
      "America/Los_Angeles)", None])
case("969 2.4c one zone whatever the process's: an aware UTC instant is stamped in HOUSE wall time, and a house "
     "stamp reads back as the same instant",
     [house_stamp(_dt.datetime(2026, 12, 17, 8, 30, tzinfo=_dt.timezone.utc)),
      house_instant("2026-12-17 00:30:00") == _dt.datetime(2026, 12, 17, 8, 30, tzinfo=_dt.timezone.utc),
      house_instant("2026-12-17 00:30") is not None, house_instant("yesterday")],
     ["2026-12-17 00:30:00", True, True, None])
_fb969 = _dt.datetime(2026, 11, 1, 9, 30, tzinfo=_dt.timezone.utc)     # 01:30 PST: the SECOND 01:30 of fall-back
case("969 2.4d ⛔ an AWARE build instant inside the repeated fall-back hour is kept: 01:30 PST is 24.5 h after "
     "10-31 02:00 PDT and warns (read back from its house stamp it would be 01:30 PDT, 23.5 h, and would not); "
     "a naive datetime is refused, a house stamp is read",
     [plan_age_warning("2026-10-31 02:00", _fb969), build_instant(_fb969) == _fb969,
      build_instant(_dt.datetime(2026, 11, 1, 1, 30)), build_instant("2026-11-01 01:30") is not None,
      build_instant(None), _build_day(_dt.datetime(2026, 12, 17, 7, 0, tzinfo=_dt.timezone.utc))],
     ["⚠ this plan was written 2026-10-31 02:00, 1 d 0 h before this page was built (2026-11-01 01:30 "
      "America/Los_Angeles)", True, None, True, None, _dt.date(2026, 12, 16)])
case("969 2.5 with NO build clock a heading holds no relative word and no age",
     [day_heading(T), range_heading(T, T), undated_heading("2026-12-14 15:02"),
      group_heading("12-15..12-18 x", "2026-12-14 15:02"), group_heading("today", "2026-12-14 15:02")],
     ["Thu 12-17", "Thu 12-17 (planned)", "Mon 12-14 (undated plan, written 12-14 15:02)",
      "Tue 12-15 – Fri 12-18 (planned, x)", "Mon 12-14 (undated plan, written 12-14 15:02)"])
case("969 2.6 group_heading dates a dated heading against the BUILD day, never the recorded day",
     [group_heading("12-17", "2026-12-14 15:02", "2026-12-17 09:30"),
      group_heading("12-17", "2026-12-14 15:02", "2026-12-18 00:10")],
     ["Today — Thu 12-17 (planned)", "Yesterday — Thu 12-17 (planned)"])
```

- [ ] **Step 2: run the suite** — expected: a `NameError` on `day_heading`.

- [ ] **Step 3: add the functions after `when_dates`**

```python
# RUN: impl
from zoneinfo import ZoneInfo          # (Task 2 adds this to the module's imports)

# backlog #969: ONE zone for every wall time the agenda and the timeline compare — the build clock, an agenda's or a
# tick's `at`, and master's commit times. A process run under another TZ (CI is UTC) reads the same days.
HOUSE_TZ_NAME = "America/Los_Angeles"
HOUSE_TZ = ZoneInfo(HOUSE_TZ_NAME)
DAY_WORDS = {0: "Today", -1: "Yesterday", 1: "Tomorrow"}
PLAN_OLD_HOURS = 24


def house_instant(stamp):
    """PURE. `YYYY-MM-DD HH:MM[:SS]` read as HOUSE wall time -> an aware instant; None when it is not a time.
    ⚠ BOUND: a wall time inside the fall-back hour reads as its FIRST occurrence (fold 0), one inside the
    spring-forward gap under the offset before it; a stored `at` carries no offset, so nothing finer is knowable."""
    s = str(stamp)
    for fmt, width in ((SECOND_FMT, 19), (MINUTE_FMT, 16)):
        try:
            return _dt.datetime.strptime(s[:width], fmt).replace(tzinfo=HOUSE_TZ)
        except ValueError:
            continue
    return None


def house_stamp(instant) -> str:
    """PURE given an aware instant: its HOUSE wall time to the second. A naive one is this process's local time
    (what `_dt.datetime.now()` returns) and is converted, never relabelled."""
    return instant.astimezone(HOUSE_TZ).strftime(SECOND_FMT)


def _day(stamp):
    """PURE. `YYYY-MM-DD HH:MM[:SS]` (HOUSE wall time) -> its date; None when it is not a time."""
    t = house_instant(stamp)
    return t.date() if t is not None else None


def build_instant(built):
    """PURE. The BUILD's instant. An aware datetime (what `main` passes: Decision 12) is taken AS IT IS, so the
    hour after fall-back is never read twice over (r2 Codex H1); a house stamp (a fixture, an injected `now`) is read
    by `house_instant`, under its fold-0 BOUND; a naive datetime, or anything else, is None."""
    if isinstance(built, _dt.datetime):
        return built if built.tzinfo is not None else None
    return house_instant(built) if built else None


def _build_day(built):
    """PURE. The BUILD's day in the house zone; None when there is no build clock."""
    t = build_instant(built)
    return t.astimezone(HOUSE_TZ).date() if t is not None else None


def day_heading(day, today=None) -> str:
    """PURE. `Thu 12-17`, led by Today, Yesterday or Tomorrow when `today` (the BUILD's day) makes it one."""
    word = DAY_WORDS.get((day - today).days) if today is not None else None
    return f"{word} — {day:%a %m-%d}" if word else f"{day:%a %m-%d}"


def range_heading(first, last, today=None, label: str = "") -> str:
    """PURE. A planned group's heading: its day, or both ends of its range, and that it is PLANNED."""
    span = day_heading(first, today) if first == last else f"{first:%a %m-%d} – {last:%a %m-%d}"
    return f"{span} (planned{', ' + label if label else ''})"


def undated_heading(recorded: str, built=None) -> str:
    """PURE. The heading of a STORED group that has no date (recorded before backlog #969). The row: it is shown
    "under the date its agenda was RECORDED, labelled 'written <date>, <n> days ago', never as 'today'" — so it
    is led by that date with NO relative word, even when written on the build's day, and given the build clock it
    says how many days ago. Its own words are NOT in the heading (they may be a relative word); `undated_note`
    gives them a line of their own."""
    day, today = _day(recorded), _build_day(built)
    if day is None:
        return f"undated plan, written at an unreadable time ({recorded})"
    n = (today - day).days if today is not None else None
    ago = "" if n is None else f", {n} day ago" if n == 1 else f", {n} days ago"
    return f"{day:%a %m-%d} (undated plan, written {day:%m-%d} {str(recorded)[11:16]}{ago})"


def undated_note(when: str) -> str:
    """PURE. The sub-line under an undated group: its own words, marked as the plan's and not a computed date."""
    return f'its own heading said "{when}" — not a date this page computed'


def group_heading(when: str, recorded: str, built=None) -> str:
    """PURE. THE heading of one group of steps: computed from its date when it has one, else `undated_heading`."""
    got, today = when_dates(when, recorded), _build_day(built)
    return range_heading(got[0], got[1], today, got[2]) if got else undated_heading(recorded, built)


def plan_age_warning(recorded: str, built):
    """PURE. The warning a plan more than PLAN_OLD_HOURS older than the BUILD carries; None when it is not.
    `recorded` is a HOUSE wall time, `built` the build clock (`build_instant`); compared as INSTANTS in UTC:
    subtracting two aware times that share one zone object is a wall-clock difference in Python, wrong by an hour
    across a DST change. Seconds count."""
    r, b = house_instant(recorded), build_instant(built)
    if r is None:
        return f"⚠ this plan's recorded time is unreadable ({recorded}): its age is NOT KNOWN"
    if b is None:
        return f"⚠ the build time is unreadable ({built}): this plan's age is NOT KNOWN"
    age = b.astimezone(_dt.timezone.utc) - r.astimezone(_dt.timezone.utc)
    if age <= _dt.timedelta(hours=PLAN_OLD_HOURS):
        return None
    hours = int(age.total_seconds() // 3600)
    return (f"⚠ this plan was written {str(recorded)[:16]}, {hours // 24} d {hours % 24} h before this page was "
            f"built ({house_stamp(b)[:16]} {HOUSE_TZ_NAME})")
```

- [ ] **Step 4: run the suite** — expected: 870 cases pass (2.1–2.6 with 2.4b, 2.4c and 2.4d). Set the docstring's count.

- [ ] **Step 5: mutations**

| Mutation | Edit | Dies on |
|---|---|---|
| T2a the relative word loses its date | `return f"{word} — {day:%a %m-%d}" if word` → `return word if word` | 2.1 |
| T2b an undated group's title carries a relative word | `undated_heading`'s `f"{day:%a %m-%d} (undated plan, …"` → `f"{day_heading(day, today)} (undated plan, …"` | 2.3 |
| T2c a plan is old only after 48 h | `PLAN_OLD_HOURS = 24` → `PLAN_OLD_HOURS = 48` | 2.4, 2.4b |
| T2d the age is counted from the recorded day | in `undated_heading`, `today = _day(recorded), _build_day(built)` → `today = _day(recorded), _day(recorded)` | 2.3 |
| T2e a dated heading ignores the build day | `range_heading(got[0], got[1], today, got[2]) if got` → `range_heading(got[0], got[1], _day(recorded), got[2]) if got` | 2.6 |
| T2f the age is wall-clock, not elapsed | `b.astimezone(_dt.timezone.utc) - r.astimezone(_dt.timezone.utc)` → `b - r` | 2.4b |
| T2g seconds are dropped | `((SECOND_FMT, 19), (MINUTE_FMT, 16))` → `((MINUTE_FMT, 16),)` | 2.4 |
| T2h the build clock is relabelled, not converted | `instant.astimezone(HOUSE_TZ).strftime(SECOND_FMT)` → `instant.strftime(SECOND_FMT)` | 2.4c |
| T2i the build instant is round-tripped through a house stamp | `return built if built.tzinfo is not None else None` → `return house_instant(house_stamp(built))` | 2.4d (and 6.4b) |

All nine were seen red against the plan's own blocks in the r2 fold, on the cases named.

- [ ] **Step 6: commit** — subject `Goal-tree timeline S1 (backlog #969): headings computed from dates and the build clock`.

### Task 3: the section uses them

**Files:** Modify `scripts/goal-tree.py`: `agenda_step_items`, `agenda_step_lines`, `_agenda_body_lines`,
`agenda_lines`, `render_text`, `agenda_html`, `render_page`, `write_page`, `main` (the build clock), and `CSS`.

**Interfaces — consumes:** `group_heading`, `plan_age_warning`, `undated_note`, `when_dates`, `build_instant`.
**Produces:** `agenda_step_items(snap, ag, built=None)` (kinds `when`, `note`, `step`),
`agenda_step_lines(snap, ag, built=None)`, `agenda_lines(snap, built=None)`, `render_text(..., built=None)`,
`agenda_html(snap, now=None, built=None)`, `render_page(..., build_at=None)`, `page_fragment(..., build_at=None)`, `write_page(..., build_at=None)` —
`built` is the caller's BUILD clock (an aware instant from `main`, or a house stamp), `None` when it has none.

- [ ] **Step 1: write the cases.** Fixtures: the suite's `_a509`, `_sn509` (recorded `2026-11-04 09:00`, groups
  `today` and `after`, both UNDATED), `_d969` (one range group), `_s969` (one single-day group) and `_r969` (the
  `_a509` steps regrouped under `11-06`, `11-05`, `11-07` and one undated `today`).

```python
# RUN: cases (the r2 fold ran these against the replacements in Step 3, under three process zones)
_b = "2026-11-06 10:00"
_d969 = dict(_a509, steps=[dict(_a509["steps"][0], when="11-06..11-08 after the reset")])
_s969 = dict(_a509, steps=[dict(_a509["steps"][0], when="11-06")])
_r969 = dict(_a509, steps=[dict(st, when=w) for st, w in zip(_a509["steps"], ("11-06", "11-06", "11-05", "11-07", "today"))])
_h = agenda_html(dict(_sn509, repo="o/r"), _b)
_all = _h.split("<h3>All steps</h3>", 1)[1].split("<details", 1)[0]
_ttl969 = lambda h: re.findall(r'<span class="ag-when">(.*?)</span>', h.split("<h3>All steps</h3>", 1)[1])
case("969 3.1 All steps titles each group by group_heading: an undated stored group is shown under the date its "
     "agenda was recorded, written when and how many days ago",
     re.findall(r'<span class="ag-when">(.*?)</span>', _all),
     ["Wed 11-04 (undated plan, written 11-04 09:00, 2 days ago)"] * 2)
_rel969 = [t for t in _ttl969(agenda_html({"goals": [], "repo": "o/r", "agenda": _r969}, _b))
           if re.search(r"(?i)today|yesterday|tomorrow|this week", t)]
case("969 3.2 ⛔ every title in All steps that holds a relative word holds a date in the same title — three "
     "of them over a page with dated groups on three days, and the undated group's title holds none",
     [bool(re.search(r"\d\d-\d\d", t)) for t in _rel969], [True] * 3)
case("969 3.3 ⛔ the same snapshot built a day later moves the dated title's relative word; the stored agenda "
     "is the same",
     [_ttl969(agenda_html({"goals": [], "repo": "o/r", "agenda": d}, b))
      for d in (_d969, _s969) for b in ("2026-11-06 10:00", "2026-11-07 10:00")],
     [["Fri 11-06 – Sun 11-08 (planned, after the reset)"]] * 2
     + [["Today — Fri 11-06 (planned)"], ["Yesterday — Fri 11-06 (planned)"]])
case("969 3.4 ⛔ a plan over 24 h older than the build shows the warning, once, as a warn paragraph; a newer "
     "one shows none",
     [_h.count('<p class="warn">' + html.escape(plan_age_warning("2026-11-04 09:00", _b))),
      "this plan was written" in agenda_html(dict(_sn509, repo="o/r"), "2026-11-04 20:00")], [1, False])
_tx969 = agenda_lines(_sn509, _b)
case("969 3.5 --print titles the groups by the same function with the caller's clock: two undated titles, each "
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
case("969 3.8 ⛔ --print's relative word is computed against the BUILD clock it is given, never the agenda's write "
     "time: with no clock the title is the bare date",
     [[ln.strip() for ln in render_text(_rt969, at).split("\n") if "Fri 11-06" in ln]
      for at in ("2026-11-07 10:00", None)],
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
def agenda_step_items(snap: dict, ag: dict, built=None) -> list[tuple[str, str]]:
```

```python
# REPLACE (agenda_step_items: the title, and an undated group's note)
            when = st["when"]
            out.append(("when", when))
```

```python
# WITH
            when = st["when"]
            out.append(("when", group_heading(when, ag["at"], built)))   # backlog #969: computed, never the raw words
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
def agenda_step_lines(snap: dict, ag: dict, built=None) -> list[str]:
    """PURE. The text form of agenda_step_items; a note is indented under its title."""
    return [f"  {ln}" if k == "note" else ln for k, ln in agenda_step_items(snap, ag, built)]
```

  The text form, with the warning one line after the `AGENDA —` line, and `--print`'s clock:

```python
# REPLACE (agenda_lines)
def agenda_lines(snap: dict) -> list[str]:
```

```python
# WITH
def agenda_lines(snap: dict, built=None) -> list[str]:
```

```python
# REPLACE (agenda_lines: the call)
    return agenda_head_lines(snap) + _agenda_body_lines(snap)
```

```python
# WITH
    return agenda_head_lines(snap) + _agenda_body_lines(snap, built)
```

```python
# REPLACE (_agenda_body_lines)
def _agenda_body_lines(snap: dict) -> list[str]:
```

```python
# WITH
def _agenda_body_lines(snap: dict, built=None) -> list[str]:
```

```python
# REPLACE (_agenda_body_lines: the warning and the clock)
    out = [f"AGENDA — the current plan, set {ag['at']} · {ag['window']}"]
```

```python
# WITH
    out = [f"AGENDA — the current plan, set {ag['at']} · {ag['window']}"]
    if built is not None and (warn := plan_age_warning(ag["at"], built)):
        out.append(f"  {warn}")
```

```python
# REPLACE (_agenda_body_lines: the steps)
    out += [f"  {ln}" for ln in agenda_step_lines(snap, ag)]
```

```python
# WITH
    out += [f"  {ln}" for ln in agenda_step_lines(snap, ag, built)]
```

```python
# REPLACE (render_text)
def render_text(snap: dict, at=None, nodes=None, open_rows=None) -> str:
    ag = agenda_lines(snap)
```

```python
# WITH
def render_text(snap: dict, at=None, nodes=None, open_rows=None, built=None) -> str:
    ag = agenda_lines(snap, at if built is None else built)
```

  The page: the warning under the meta lines, the note as its own span, the BUILD clock throughout:

```python
# REPLACE (agenda_html)
def agenda_html(snap: dict, now=None) -> str:
```

```python
# WITH
def agenda_html(snap: dict, now=None, built=None) -> str:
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
    clk = now if built is None else built    # backlog #969: the BUILD's clock dates the titles and ages the plan
    if clk is not None and (warn := plan_age_warning(ag["at"], clk)):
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
        for k, ln in agenda_step_items(snap, ag, clk)) + "</pre>")
```

```python
# REPLACE (CSS: S1's <pre> wraps — r1 Codex High: S1 claims wrapping, so S1 delivers it; S2 removes the <pre>)
section.agenda pre.tree{overflow-x:auto}
```

```python
# WITH
section.agenda pre.tree{white-space:pre-wrap;overflow-wrap:anywhere}
```

  The build's ONE aware instant (Decision 12, r2 Codex H1), from `main` to the page and to `--print`. The default
  clock becomes aware (`now(utc).astimezone()`: the two stamps it is cut into read exactly as before), an injected
  naive clock is taken as the process's local time, and an injected `now` string as house wall time:

```python
# REPLACE (main: one cell for the instant)
    fixed = now
```

```python
# WITH
    fixed = now
    clock_at: list = [None]     # backlog #969: the BUILD's aware instant, of the same reading as the two stamps
```

```python
# REPLACE (main: read_clock keeps the instant)
        if fixed is not None:
            return fixed, fixed
        t = (clock or _dt.datetime.now)()
        return t.strftime(MINUTE_FMT), t.strftime(SECOND_FMT)
```

```python
# WITH
        if fixed is not None:
            clock_at[0] = build_instant(fixed)
            return fixed, fixed
        t = (clock or (lambda: _dt.datetime.now(_dt.timezone.utc).astimezone()))()
        clock_at[0] = t if t.tzinfo is not None else t.astimezone()
        return t.strftime(MINUTE_FMT), t.strftime(SECOND_FMT)
```

```python
# REPLACE (main: the page gets the instant)
        print("\n".join(page_report(a.out, write_page(a.out, log, now, live, judge=judge, nodes=tree(),
```

```python
# WITH
        print("\n".join(page_report(a.out, write_page(a.out, log, now, live, judge=judge, build_at=clock_at[0], nodes=tree(),
```

```python
# REPLACE (main: --print gets the instant)
        print(render_text(shown, now, nodes=tree(), open_rows=read_open_rows(root, tree())))
```

```python
# WITH
        print(render_text(shown, now, nodes=tree(), open_rows=read_open_rows(root, tree()), built=clock_at[0]))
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
# REPLACE (render_page: the agenda gets the instant)
    parts.insert(7, agenda_html(newest, built if judge is None else judge))
```

```python
# WITH
    parts.insert(7, agenda_html(newest, built if judge is None else judge, build_at))
```

  BOUND: no case drives `main` across the fall-back hour; the wiring is read by Task 9's built page, and the
  instant's own rule by 2.4d and 6.4b.

- [ ] **Step 4: re-read the existing cases this changes; loosen none.** The r2 fold ran the WHOLE suite with
  every `# REPLACE`/`# WITH` of Tasks 1 and 3 applied and the `# RUN: impl` blocks of Tasks 1, 2, 6 and 8 added
  to the module: **841 of 852** passed, and the 11 red ones are this step's list (each re-read by its own claim,
  none loosened). SIX are the title change: *"agenda_lines groups by when, numbers the steps…"*, *"⭐ #509:
  each step line ends with its goals…"* (the `undated_note` line now sits between steps), *"⭐ owner 11-11
  14:52…"*, *"⭐ PR #559 r1…"*, *"⭐ #509 r1 Codex L2: the page keeps every when heading…"*, *"an agenda with no
  change-if draws every step…"*. FIVE are Decision 4's refusal on record,
  because `main`'s end-to-end fixture records the shared undated agenda `AG` (`## today`, `## after`): *"⭐ main
  records an agenda, ticks it, and --print shows it…"*, *"⭐ main lends a step the `waits on`…"*, *"the logged
  snapshot carries the agenda…"*, *"⭐ main logs the history IN the snapshot…"* and *"⛔ a missing agenda file is
  CANNOT RUN…"* (its `--tick-agenda 0` finds no agenda). Fix the FIXTURE, never the rule: those cases record a
  DATED copy of `AG` (`## 11-04`, `## 11-05`, recorded at `2026-11-04 12:00`), and the rendering cases keep the
  undated `AG` as a STORED agenda (it still parses with no `recorded`). Known: *"⭐ owner 11-11 14:52: each `## <when>` group in All steps is a
  TITLE"* (its two titles become `group_heading` values); *"⭐ PR #559 r1: an indented or HTML-bearing group is
  still a title, escaped"* (r2 Codex L1: the title is now the computed heading; the escaped words sit in the
  `ag-note` that follows it — assert `&lt;b&gt;t&lt;/b&gt;` is in that note and `<b>t</b>` nowhere on the page);
  the case holding `'<pre class="tree"><span class="ag-when">g</span>\n'` (its agenda is recorded at `"t"`, so its
  title is the unreadable-time form and a note follows it). A fixture recorded at `"t"` rendered WITH a clock now
  also carries the NOT KNOWN warning: a case that counts warn paragraphs is re-read against that, never widened.

- [ ] **Step 5: re-bind two mutations.** *"the text output drops the agenda block (backlog #499, the call site)"*
  anchors on `"    ag = agenda_lines(snap)\n    return"`: its edit becomes
  `"    ag = agenda_lines(snap, at if built is None else built)\n    return"` → `"    ag = []\n    return"`, same
  case, seen red. *"#509 r1 Codex L2: the page drops the first line of All steps"* anchors on
  `        for k, ln in agenda_step_items(snap, ag)) + "</pre>")`: its edit becomes the same line with
  `(snap, ag, clk)` → `(snap, ag, clk)[1:]`, same case, seen red (Task 5 re-binds it again). *"a group title is
  not escaped (PR #559 r1)"*, *"agenda group labels render as plain step text"* and *"a group is told from a step
  by indentation again"* keep their anchors (each still occurs once); confirm each is still red.

- [ ] **Step 6: mutations**

| Mutation | Edit | Dies on |
|---|---|---|
| T3a All steps shows the raw words | in `agenda_step_items`, `group_heading(when, ag["at"], built)` → `when` | 3.1 |
| T3b the page's titles get no clock | in `agenda_html`, `agenda_step_items(snap, ag, clk)` → `agenda_step_items(snap, ag, None)` | 3.3 |
| T3c an old plan carries no warning | `if clk is not None and (warn := plan_age_warning(ag["at"], clk)):` → `if False:` | 3.4 |
| T3d S1's `<pre>` does not wrap | the new rule's `white-space:pre-wrap;overflow-wrap:anywhere` → `overflow-x:auto` | 3.6 |
| T3e `--print` dates against no clock | in `render_text`, `agenda_lines(snap, at if built is None else built)` → `agenda_lines(snap, built)` | 3.8 |

All five were seen red against the plan's own blocks in the r2 fold, on the cases named.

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
`step_nodes(snap: dict, ag: dict, built: str | None = None) -> list[dict]`: the groups in agenda order, each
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

**Files:** Modify `scripts/goal-tree.py`: `MASTER_LOG_FMT`, `CLOSE_LOG_FMT`, `PAST_MAX`, `SUBJECT_KEYS_RE`,
`subject_keys`, `parse_landed`, `parse_closes`, `landed_goals`, `row_keys`, `read_landed`, beside `collect`.
`collect` is NOT edited (r1: rewriting its `git log` call unbound backlog #497's mutation, and nothing needs it).

**Interfaces — produces:**
`subject_keys(subject) -> list[(kind, n)]`, every key after a `backlog #`/`PR #` prefix, in order, each once;
`parse_landed(text) -> list[dict]`, each `{"sha", "at" (house minute), "instant", "pr": int | None, "subject",
"keys"}`, newest first; `parse_closes(text) -> list[dict]`, each `{"sha", "at", "instant", "row"}`;
`landed_goals(keys, goals) -> list[str]`; `row_keys(row)` = its keys plus its PR;
`read_landed(root, run, built, days=PAST_MAX, fetch=True) -> dict` with `rows`, `closes`, `why`, `tip`,
`tip_at`, `fetched`, `fetch_why`, `closes_why`; `built` is the build clock (`build_instant`: `main` passes the
aware instant). In order: `git fetch --quiet origin ASK_FETCH_REFSPEC` (60 s; a failure is recorded in
`fetch_why` and the read goes on over the local ref); `git log -1 origin/master` names the tip (unreadable →
`why`); then the FIRST-PARENT log and the first-parent `-p --unified=0 --diff-merges=first-parent` log of
`docs/backlog.md` (r2 Codex H2: a merge commit's own diff is read), both bounded by `--since=` HOUSE midnight
`days` before the build's day and `--until=` the build's instant, and both filtered on that instant in Python as
well. A malformed line of the master log is `why`, never skipped; a line of the patch log that is neither a
commit line nor a patch line is `closes_why` (NOT READ), never an empty list (r2 Codex M2).

- [ ] **Step 1: cases**

```python
# RUN: cases
_log969 = ("abc1234\t2026-12-17T05:05:00Z\tTitles S2 (backlog #967): one press (#762)\n"
           "def5678\t2026-12-15T08:00:00-08:00\ta direct commit\n")
case("969 6.1 a line of master's log is a sha, its HOUSE minute (a UTC time converted), its PR number or None, "
     "its subject and its keys",
     [{k: r[k] for k in ("sha", "at", "pr", "subject", "keys")} for r in parse_landed(_log969)],
     [{"sha": "abc1234", "at": "2026-12-16 21:05", "pr": 762, "subject": "Titles S2 (backlog #967): one press (#762)",
       "keys": [("backlog", 967)]},
      {"sha": "def5678", "at": "2026-12-15 08:00", "pr": None, "subject": "a direct commit", "keys": []}])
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


case("969 6.2 ⛔ a line that is not sha, an ISO time WITH an offset and a subject is MALFORMED, never skipped",
     [_mal969(lambda: parse_landed("abc1234 no tabs\n")), _mal969(lambda: parse_landed("abc1234\tyesterday\tx\n")),
      _mal969(lambda: parse_landed("abc1234\t2026-12-15T08:00:00\tno offset\n")), parse_landed("")],
     [True, True, True, []])
_g969 = [{"slug": "alpha", "requests": [{"when": "2026-10-01 09:00"}], "threads": [{"refs": [["backlog", 941]]}]},
         {"slug": "beta", "requests": [{"when": "2026-10-02 09:00"}],
          "threads": [{"refs": [["PR", 762]]}, {"refs": [["backlog", 967]]}]},
         {"slug": "gamma", "requests": [{"when": "2026-10-03 09:00"}], "threads": [{"refs": [["backlog", 1]]}]}]
_b742 = parse_landed("aaa0001\t2026-12-16T10:00:00-08:00\tBatch (backlog #493 #940 #941 #942) (#742)\n")[0]
case("969 6.3 a merge is under every goal with a thread naming its PR or ANY key its subject names, in the "
     "tree's order, ONCE; a commit no goal names has none",
     [landed_goals(row_keys(r), _g969) for r in parse_landed(_log969)] + [landed_goals(row_keys(_b742), _g969)],
     [["GOAL 2 · beta"], [], ["GOAL 1 · alpha"]])
_patch969 = ("@@C c0ffee1\t2026-12-16T09:00:00-08:00\tAudit: close rows\n"
             "-| 10 | a | x | S | — | open |\n+| 10 | a | x | S | — | done — by hand |\n"
             "-| 11 | b | x | S | — | done |\n+| 11 | b | x | S | — | done, reworded |\n"
             "+| 12 | c | x | S | — | done |\n"
             "@@C c0ffee2\t2026-12-15T09:00:00-08:00\tFile a row\n-| 13 | d | x | S | — | parked |\n"
             "+| 13 | d | x | S | — | open |\n")
case("969 6.6 a row is CLOSED by a commit whose `+` line is done while its `-` line was not; a reworded done row, "
     "a row added done and a reopened row are not closes",
     [(c["sha"], c["at"], c["row"]) for c in parse_closes(_patch969)], [("c0ffee1", "2026-12-16 09:00", 10)])
_calls969 = []


def _run969(answers):
    """A fake `run`: the first answer whose key is in the command line answers it; every call is recorded."""
    def run(cmd, cwd, timeout):
        _calls969.append(cmd)
        return next((a for k, a in answers if k in " ".join(cmd)), (0, ""))
    return run


_ok969 = [("fetch", (0, "")), ("log -1", (0, "abc1234\t2026-12-17T05:05:00Z\ttip (#762)\n")),
          (" -p ", (0, _patch969)),
          ("--until", (0, "fff0000\t2026-12-17T18:00:00Z\tafter the cutoff (#999)\n" + _log969))]
_calls969.clear()
_rl969 = read_landed("r", _run969(_ok969), "2026-12-17 09:30:00", 7)
case("969 6.4 ⛔ read_landed FETCHES first, names the tip, asks git for HOUSE midnight 7 days back up to the "
     "build's instant, and drops a commit after that cutoff",
     (_calls969[0][:3], [r["sha"] for r in _rl969["rows"]], _rl969["tip"], _rl969["fetched"], _rl969["why"],
      [c for c in _calls969 if "--until=2026-12-17T09:30:00-08:00" in c and "-p" not in c][0][3],
      [c["row"] for c in _rl969["closes"]],
      "--first-parent" in [c for c in _calls969 if "--until=2026-12-17T09:30:00-08:00" in c and "-p" not in c][0],
      {"--first-parent", "--diff-merges=first-parent"} <= set([c for c in _calls969 if "-p" in c][0])),
     (["git", "fetch", "--quiet"], ["abc1234", "def5678"], "abc1234", True, None,
      "--since=2026-12-10T00:00:00-08:00", [10], True, True))
_calls969.clear()
_rb969 = read_landed("r", _run969([("fetch", (0, "")), ("log -1", _ok969[1][1]), (" -p ", (0, "")),
                                    ("--until", (0, "bbb0002\t2026-11-01T01:45:00-08:00\tafter it (#2)\n"
                                                     "bbb0001\t2026-11-01T01:45:00-07:00\tbefore it (#1)\n"))]),
                     _dt.datetime(2026, 11, 1, 9, 30, tzinfo=_dt.timezone.utc), 7)
case("969 6.4b ⛔ an AWARE build instant inside the repeated fall-back hour is the cutoff AS IT IS: 01:45 PDT "
     "(before it) is listed, 01:45 PST (after it) is not, and git is asked up to 01:30 PST (r2 Codex H1)",
     ([r["sha"] for r in _rb969["rows"]], [c for c in _calls969 if c[:3] == ["git", "log", "origin/master"]][0][4]),
     (["bbb0001"], "--until=2026-11-01T01:30:00-08:00"))
_nf969 = read_landed("r", _run969([("fetch", (128, "fatal"))] + _ok969[1:]), "2026-12-17 09:30:00", 7)
case("969 6.5 ⛔ a failed fetch is SAID and the read goes on; git failing, a malformed line or an unreadable "
     "build time is a why with no rows, never an empty window",
     [(_nf969["fetched"], _nf969["fetch_why"], len(_nf969["rows"])),
      read_landed("r", _run969([("log -1", (128, "fatal"))]), "2026-12-17 09:30")["why"],
      bool(read_landed("r", _run969([("log -1", _ok969[1][1]), ("--until", (0, "junk\n"))]), "2026-12-17 09:30")["why"]),
      read_landed("r", _run969(_ok969), "t")["why"],
      read_landed("r", _run969(_ok969[:2]), "2026-12-17 09:30")["rows"]],
     [(False, "git fetch exited 128", 2), "origin/master is not readable (git log exited 128)", True,
      "the build time 't' is not a time", []])
_hdr969 = ("@@C c0ffee1\t2026-12-16T09:00:00-08:00\tAudit: close rows\n\n"
           "diff --git a/docs/backlog.md b/docs/backlog.md\nindex 1111111..2222222 100644\n--- a/docs/backlog.md\n"
           "+++ b/docs/backlog.md\n@@ -10 +10 @@ ## Rows\n"
           "-| 10 | a | x | S | — | open |\n+| 10 | a | x | S | — | done — by hand |\n")
_jk969 = read_landed("r", _run969([("fetch", (0, "")), ("log -1", _ok969[1][1]), (" -p ", (0, "fatal: x\n")),
                                    ("--until", (0, _log969))]), "2026-12-17 09:30", 7)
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
MASTER_LOG_FMT = "--format=%h%x09%cI%x09%s"     # sha, committer time WITH its offset, subject
CLOSE_LOG_FMT = "--format=@@C %h%x09%cI%x09%s"  # the same, marked, before each commit's patch of docs/backlog.md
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


def _house_minute(iso: str):
    """PURE. git's `%cI` -> the HOUSE minute, or None when it is not a time with an offset."""
    return local_minute(iso, HOUSE_TZ)


def parse_landed(text: str) -> list[dict]:
    """PURE. `git log` in MASTER_LOG_FMT -> one dict a commit, as git orders them (newest first). `at` is the
    commit's HOUSE minute, `instant` its aware time (compared with the build cutoff), `keys` its `subject_keys`."""
    out = []
    for ln in text.splitlines():
        sha, _, rest = ln.partition("\t")
        iso, _, subj = rest.partition("\t")
        at = _house_minute(iso)
        if not sha or at is None:
            raise Malformed(f"a line of master's log is not sha, ISO time and subject: {ln[:80]!r}")
        m = SUBJECT_PR_RE.search(subj)
        out.append({"sha": sha, "at": at, "instant": _dt.datetime.fromisoformat(iso), "subject": subj,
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
            iso, _, subj = rest.partition("\t")
            at = _house_minute(iso)
            if not sha or at is None:
                raise Malformed(f"a commit line of docs/backlog.md's log is not sha, ISO time and subject: {ln[:80]!r}")
            cur, before = {"sha": sha, "at": at, "instant": _dt.datetime.fromisoformat(iso), "subject": subj}, {}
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


def read_landed(root, run, built: str, days: int = PAST_MAX, fetch: bool = True) -> dict:
    """What landed on origin/master from the HOUSE midnight `days` before the build's day up to the build's own
    instant (the CUTOFF: a commit after it is dropped, whenever git is asked). FETCHES first, so a page built by
    `--page` alone is as fresh as the build; a failed fetch is SAID, and the read goes on against the local ref.
    -> {"rows", "closes", "why", "tip", "tip_at", "fetched", "fetch_why", "closes_why"}: `why` is set, with rows
    and closes empty, when master's log could not be read; `closes_why` when only docs/backlog.md's patch was not."""
    out = {"rows": [], "closes": [], "why": None, "tip": None, "tip_at": None, "fetched": False, "fetch_why": None,
           "closes_why": None}
    cut = build_instant(built)      # r2 Codex H1: an aware instant as it is, never read back from a house stamp
    if cut is None:
        return dict(out, why=f"the build time {built!r} is not a time")
    if fetch:
        rc, msg = run(["git", "fetch", "--quiet", "origin", ASK_FETCH_REFSPEC], root, 60)
        out["fetched"], out["fetch_why"] = rc == 0, (None if rc == 0 else f"git fetch exited {rc}")
    else:
        out["fetch_why"] = "not asked to fetch"
    rc, tip = run(["git", "log", "-1", "origin/master", MASTER_LOG_FMT], root, 30)
    tips = parse_landed(tip) if rc == 0 and tip.strip() else []
    if not tips:
        return dict(out, why=f"origin/master is not readable (git log exited {rc})")
    out["tip"], out["tip_at"] = tips[0]["sha"], tips[0]["at"]
    house = cut.astimezone(HOUSE_TZ)
    since = _dt.datetime.combine(house.date() - _dt.timedelta(days=days), _dt.time(), HOUSE_TZ)
    window = [f"--since={since.isoformat()}", f"--until={house.isoformat()}"]
    # r2 Codex H2: master's FIRST-PARENT line, and a merge's diff against its first parent — measured over 60 days,
    # the same 215 closes as a plain `-p` and no slower; a close only a merge commit carries is read
    rc, log = run(["git", "log", "origin/master", *window, "--first-parent", MASTER_LOG_FMT], root, 30)
    if rc != 0:
        return dict(out, why=f"git log origin/master exited {rc}")
    rc2, patch = run(["git", "log", "origin/master", *window, "--first-parent", "--diff-merges=first-parent", "-p",
                      "--unified=0", CLOSE_LOG_FMT, "--", "docs/backlog.md"], root, 30)
    try:
        rows = [r for r in parse_landed(log) if r["instant"] <= cut]
    except Malformed as exc:
        return dict(out, why=str(exc))
    closes, closes_why = [], None
    if rc2 != 0:
        closes_why = f"docs/backlog.md's log exited {rc2}: rows closed with no merge NOT READ"
    else:
        try:
            closes = [c for c in parse_closes(patch) if c["instant"] <= cut]
        except Malformed as exc:
            closes_why = f"{exc}: rows closed with no merge NOT READ"
    return dict(out, rows=rows, closes=closes, closes_why=closes_why)
```

- [ ] **Step 4: run, set the count.**
- [ ] **Step 5: mutations** (each was run against the plan's own blocks in the r1 or r2 fold and seen red on
  the case named) — T6a only the first key after a prefix is read (`for n in (first, *re.findall(…))` →
  `for n in (first,)`), dies on 6.1b and 6.3; T6b a commit after the build's instant is kept (the `instant <=
  cut` filter dropped), dies on 6.4; T6c nothing fetches (`if fetch:` → `if False:`), dies on 6.4 and 6.5;
  T6d a reworded done row reads as a close (the `before[n] not in _BS.CLOSED` clause dropped), dies on 6.6;
  T6e git's time is not converted (`local_minute(iso, HOUSE_TZ)` → `local_minute(iso)`), dies on 6.1 and 6.6
  ONLY when the process's zone is not the house's (seen red under `TZ=UTC`, which is CI's; it SURVIVES a run in
  America/Los_Angeles — the manifest entry runs its suite with `TZ=UTC`, or the mutation is not added); T6f a failed `git log` reads as an empty window (`if rc != 0:` → `if False:`), dies on
  6.5; T6g a line with no offset is accepted (the offset check dropped), dies on 6.2; T6h a merge's own diff is
  not read (`"--diff-merges=first-parent", ` dropped), dies on 6.4; T6i output the parser does not know is read as
  no closes (`if cur is None or not ln.startswith(_PATCH_LINE):` → `if False:`), dies on 6.6b. T6h and T6i were
  seen red in the r2 fold; the build instant's round trip (T2i) also dies on 6.4b.
- [ ] **Step 6: commit** — subject `Goal-tree timeline S3 (backlog #969): master's merges are read at build time`.

### Task 7: what was done, and when

**Files:** Modify `scripts/goal-tree.py`: `agendas`, `derive_agenda`, `agenda_history`, `snap_agenda`,
`snap_history`; new `past_items`.

**Interfaces — produces:**
- `agendas()` gives each agenda `ticked_at: [[step, at], …]` beside `ticked`; `derive_agenda`'s result and each
  `agenda_history` entry carry it. `snap_agenda` and `snap_history` accept its absence and return malformed
  for a value that is not a list of `[int, str]` pairs.
- `past_items(snap: dict, landed: dict) -> list[dict]` (`landed` is `read_landed`'s result), each
  `{"at": "YYYY-MM-DD HH:MM", "kind": "pr" | "commit" | "row" | "tick" | "replaced", "text": str,
  "goals": list[str], "dated_by": str, "sha": str | None}`, newest first. `dated_by` is one of exactly:
  `merged on master`, `committed to master with no PR`, `closed in docs/backlog.md on master`, `ticked by hand`,
  `done by then: dated by its plan's replacement, the latest it can be`.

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
- **7.8** ⛔ a batch merge `(backlog #493 #940 #941 #942) (#742)` is ONE `pr` item under every goal any of its
  keys names; a step declaring `backlog #941`, frozen `merged`, gives no `replaced` item beside it.

⚠ BOUND, written in `past_items`' docstring: a derived step whose merge is older than `PAST_MAX` days and whose
text was first frozen `merged` inside the window reads as a `replaced` item; the label says how it was dated.

- [ ] **Step 1: write cases 7.1 to 7.8. Step 2: run, fail. Step 3: implement. Step 4: run, set the count.**
- [ ] **Step 5: mutations** — T7a tick times are dropped again (`ticked_at` never appended), dies on 7.2; T7b a
  repeated step keeps its LATEST replacement (`min` → `max`), dies on 7.4; T7c a merged PR's step is listed
  twice (the `landed` exclusion → `False`), dies on 7.5; T7d closes are not listed (the `row` loop → nothing),
  dies on 7.7; T7e a close already named by its merge is listed twice (the `row_keys` exclusion → `False`),
  dies on 7.7; (7.8's exclusion is T7c's line read over `row_keys`, so T7c dies on 7.8 too).
- [ ] **Step 6: commit** — subject `Goal-tree timeline S3 (backlog #969): done work is dated by merge, tick or replacement`.

### Task 8: one timeline, and its window

**Files:** Modify `scripts/goal-tree.py`: new `PAST_DAYS = 7`, `NEXT_DAYS = 7`, `tl_hidden`, `TL_JS`,
`timeline`, `timeline_html`, `timeline_lines`; `agenda_html`, `_agenda_body_lines`, `render_page`,
`write_page`, `render_text` gain `landed=None`; `main` reads it and gains `--past-days` and `--next-days`;
the page's script line (where `since_script()` is emitted) also emits `TL_JS`; `CSS`.

**Interfaces — consumes:** `step_nodes`, `past_items`, `read_landed`, `day_heading`, `when_dates`.
**Produces:**
- `tl_hidden(band: str, off: int, past: int, nxt: int) -> bool` and the same rule in `TL_JS`.
- `timeline(snap, landed, built, past=PAST_DAYS, nxt=NEXT_DAYS) -> dict`:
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
   named, never merged in silence).
9. **The Today heading** reads `Today — Thu 12-17 · as of this build, 12-17 09:30 America/Los_Angeles` (Claude
   L4: the build's own instant, in the one zone).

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
- [ ] **Step 3: run, see them fail. Step 4: implement.** `main` reads `landed = read_landed(root, run,
  clock_at[0])` once when `a.page or a.print_` — `clock_at[0]` being the ONE aware build instant Task 3 reads
  (r2 Codex H1: never its house stamp, which loses the fall-back hour) — and passes it and the two day counts
  down; `timeline` is given the same instant. A test passes `fetch=False` through an injected `run` that answers the fetch. `agenda_html` replaces its
  `<h3>All steps</h3>` block with `timeline_html(timeline(snap, landed, now, past, nxt), repo, past, nxt)`;
  with `now` None it renders the plan groups only, under `<h3>All steps</h3>`, with no relative word.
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
  (seen red against the plan's own block in the r1 fold).
- [ ] **Step 7: commit** — subject `Goal-tree timeline S3 (backlog #969): All steps is one timeline around the build day`.

### Task 9: the built page, the documents, the row

**Files:** Modify `scripts/goal-tree.py` (the module docstring's agenda paragraph and its case count);
`docs/dashboard-entries.md` only if it shows an agenda heading (`grep -n 'record-agenda' docs/dashboard-entries.md`);
`docs/backlog.md` row 969 (the coordinator's, at landing).

- [ ] **Step 1: build a preview and read it.** `python3 scripts/goal-tree.py --page --out "$TMPDIR/gt-969.html"`,
  then run one script over the built file that prints only COUNTS: headings in the timeline; headings holding a
  relative word; of those, how many hold `MM-DD` (the two must be equal); `<pre` inside the agenda section
  (must be 0); and the SHA SETS (Codex blind spot: counts can match while a merge is missing): the set from
  `git log origin/master --first-parent --since=<house midnight 7 days back> --until=<the build's instant>
  --format=%h`, minus the page's `data-sha` values of `data-kind="pr"` and `data-kind="commit"` items in groups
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
- **Mutations seen red at plan time.** Against the plan's own blocks: T1e, T2a–h, T6a–e (T6e only under
  `TZ=UTC`), T8k, and in the r2 fold T2i, T6h, T6i — each on the case its table names. The rest need their task's code; each task's mutation
  step sees them red before adding them.
- **Not verified here.** The seven re-binds were located by resolving every anchor of
  `scripts/mutations/goal-tree.json` against the functions each task rewrites; they were not run. The count of
  existing cases that Tasks 3 and 5 re-read is not enumerated: each task gives the search that finds them.
- **Types.** `built` is the AWARE build instant from `main` (`clock_at[0]`); `build_instant` also reads a
  `SECOND_FMT` or `MINUTE_FMT` house stamp (tests) and refuses a naive datetime; it is shown cut to 16
  characters of its house stamp. `landed` is `read_landed`'s dict or `None`. A `step_nodes` group is the unit
  `timeline` places.
