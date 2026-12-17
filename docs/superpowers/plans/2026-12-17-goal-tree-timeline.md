# The goal tree's "All steps" becomes one dated timeline and a real nested list — implementation plan (backlog #969)

> **Anchor:** `goal-tree` — **ADR:** none
> **Goal:** Shows every thread of work under the owner request it serves, what waits on the owner, and which plans are not ticked closed.

**Status:** 🟠 current — DRAFT plan, written 2026-12-17 at `073c40b33` from backlog #969 (the row is the spec; the
owner's requests of 2026-12-14 at 15:24, 15:27, 15:33 and 15:42). DRAFT pending dual review: Phase 2, dual
adversarial review to convergence or the round cap (`docs/review-method.md` §0 Q4c) before any task is dispatched.
Nothing is built.

> **For agentic workers:** REQUIRED SUB-SKILL: `superpowers:subagent-driven-development` — a NEW subagent per
> task, per fold and per review round. Steps use checkbox (`- [ ]`) syntax. Read backlog #969 whole before
> writing code (`grep -n '^| 969 ' docs/backlog.md`): the plan states decisions, the row states the request.

**Goal:** On the goal-tree page, the agenda's "All steps" section is ONE timeline around the day the page was
BUILT: what landed on each of the past X days, and what is planned for the next Y days. Every heading is a date
the page computed. Each step is a list item that wraps, with its status, the keys it reads and its goals as
indented child lines.

**Architecture:** Everything is in `scripts/goal-tree.py`. Three layers, each pure and each under cases.
(1) **Dates:** `dated_when` reads a dated group heading, `when_dates` gives it a year, and `day_heading`,
`range_heading` and `undated_heading` write every heading from real dates and the build clock. (2) **Nodes:**
`step_nodes` is the ONE source of the steps for `--print` and the page; `steps_html` renders it as nested lists.
(3) **Timeline:** `parse_landed` reads master's merges at BUILD time, `past_items` dates what was done, and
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
| Mutations bound to the lines this plan replaces | 3: "the page drops the first line of All steps", "a group title is not escaped (PR #559 r1)", "the page omits the earlier agendas" | searched `scripts/mutations/goal-tree.json` for `agenda_step_items`, `ag-when`, `agenda-hist` |
| The code blocks marked RUN below | executed against the worktree's `scripts/goal-tree.py` (the Task 1 edit applied to an in-memory copy): 19 of 19 cases passed (*Self-review*) | the extract-and-run script in the scratch directory |

## Decisions this plan makes

1. **A date is read from the heading text, where it is rendered; the record does not change.** A step's `when`
   stays the string the coordinator wrote. `when_dates(when, recorded)` reads the date at derive and render time.
   No migration, and a log written before this plan reads by the same rule.
2. **The dated form is `## MM-DD`, or `## MM-DD..MM-DD`, then an optional label.** The year is the one that puts
   the first date nearest the agenda's recorded time. A range is at most 31 days, which is also what refuses a
   reversed range (`12-18..12-15` reads as 363 days).
3. **`parse_agenda` refuses a heading that starts with a digit and is not a date.** No stored heading starts with
   a digit (measured), so no recorded agenda is affected. A reader never raises on a stored heading.
4. **An undated heading is still accepted when recording.** It renders under the day its agenda was recorded,
   with its own words quoted beside that date. See *Open decisions* 1.
5. **Every relative word is computed from the BUILD clock.** A caller with no clock (`built=None`) gets headings
   with no relative word at all, never one computed from the snapshot's or the agenda's time.
6. **Master's merges are read at BUILD time and are never stored in a snapshot.** `read_landed` runs one local
   `git log origin/master --since=…` (no fetch; `collect` fetched when a snapshot was taken). Storing a sliding
   window would log a new snapshot each time a merge left it.
7. **A step that declares a status source is not listed as done; its merge is.** Past groups list merges, hand
   ticks, and steps dated only by their agenda's replacement. The plan groups show a step's live state.
8. **A done item sits under its FIRST goal in tree order** and names its other goals on its line. An item no goal
   names sits under "no goal".
9. **The current plan is never hidden by the window.** X hides past days of done work; Y hides plan groups that
   start after it. An undated or overdue plan group is always shown.
10. **`--print` keeps one line per step.** Its headings and its past days come from the same functions as the
    page's; only the page gets nested lists (the row's complaint is the page's `<pre>`).
11. **The "Earlier agendas" fold stays** (owner 2026-11-04: kept for analytics) and its steps become a list too.

## Global constraints

- **Privacy.** The repository is PUBLIC and `.claude/agenda-log.jsonl` is local. No agenda text from it appears
  in a case, a manifest, a commit message, a review or this plan. Fixtures are synthetic.
- **FAILS IF (the row), each with its case:** a heading shows a relative word without its computed date (2.1,
  2.3, 3.2); a relative word is computed against an agenda's write time (2.5, 3.3); a PR merged in the past X
  days is missing (8.2, 8.3); a planned step appears under a date it was not planned for (8.4); an agenda older
  than 24 h renders without its recorded date and a warning (2.4, 3.4); a step's status or goals render on its
  title's line (5.1); an item line does not wrap (5.3).
- **No stored value depends on the build moment.** The snapshot gains only `parts` (per step) and `ticked_at`
  (per agenda), both OPTIONAL: `snap_agenda` and `snap_history` accept their absence and refuse a wrong shape.
- **ONE source for the text and the page.** `step_nodes` and `timeline` feed both renders.
- **Every mutation named in a task is seen RED by hand first** against the case it names, then added to
  `scripts/mutations/goal-tree.json`. Local runs are PARTIAL: `python3 scripts/check-plan-code.py --mutate .
  --only scripts/goal-tree.py`. Run `python3 scripts/check-plan-code.py --anchors` after every task.
- **The suite's time.** 852 cases take 49 s (measured). Every mutation re-runs the suite, so the plan's 24 new
  mutations add predicted sweep seconds that `check-sweep-growth.py` judges on the PR.
- **Three existing mutations are RE-BOUND and their count does not change** (Tasks 3 and 5 name them).
- **The docstring's case count** (`--self-test  # 852 cases`) is set to the total the suite prints, in each task.
- **Shared ledgers are the coordinator's at landing:** `docs/backlog.md`, `expected_mutations.py` (832 + 24 =
  856), `scripts/sweep-growth.jsonl`.
- **Concurrency.** Branch `prune-batch-landed` (backlog #982, unmerged) edits `list_checkouts`,
  `parse_worktree_list`, a block in `_cases_815` and the docstring's case-count line. No task here reads or
  edits those functions. The merge is expected to be mechanical: one conflict on the case-count line (take the
  suite's printed total) and one on the pin in `expected_mutations.py` (add both deltas).

## Slices

| Slice | Tasks | Branch | Ships alone because |
|---|---|---|---|
| S1 honest dates | 1, 2, 3 | `timeline-s1-dates` | the section keeps its shape; every heading becomes a computed date and an old plan carries a warning. This alone ends the measured misreading |
| S2 the nested list | 4, 5 | `timeline-s2-list` | markup and one optional snapshot key; headings and data are S1's |
| S3 the timeline | 6, 7, 8, 9 | `timeline-s3-timeline` | adds the past days, the window and the controls on top of S1's headings and S2's list |

In order. Each slice's tasks edit one file and run in order.

**FAILS IF, per slice (what a reviewer observes on a built preview):**

- **S1:** the text between `<h3>All steps</h3>` and the next `<h3>` or `<details>` holds "today", "yesterday" or
  "this week" with no `MM-DD` in the same heading; or a plan recorded more than 24 h before the build shows no
  `⚠ this plan was written`.
- **S2:** `<pre` occurs anywhere inside `<section class="agenda">`; or a `.st-title` element holds a state glyph
  or `GOAL`.
- **S3:** a merge that `git log origin/master --since=<7 days>` lists has no item on the page; or a step under a
  dated heading sits in a day group of another date; or changing "Past" on the page shows no further day.

## Review focus

Six inputs the row implies and its FAILS IF does not name. Each has a case in the task that owns the code.

1. **A plan recorded just before the new year** (`## 01-02` recorded 12-29; `## 12-30..01-02`). Expected: the
   year nearest the recorded time, and a range that crosses the year (1.3).
2. **A heading that looks like a date and is not** (`## 13-01`, `## 12-18..12-15`, `## 3 things first`).
   Expected: refused when recording, naming the line and the form (1.6); read as undated if already stored (1.2).
3. **Master not readable at build** (no `origin/master`, git fails). Expected: the past days say
   `merges on master NOT READ` and that they are not complete; never an empty "nothing landed" (8.5).
4. **A direct commit with no PR, and a merge no goal names.** Expected: both listed on their day, the second
   under "no goal" (6.1, 6.3, 8.2).
5. **A snapshot taken before this plan** (no `parts`, no `ticked_at`), and one whose new keys have a wrong shape.
   Expected: the first renders; the second is MALFORMED, said in the section (4.3, 7.3).
6. **A window of 0 days, and a blank number field.** Expected: today and the current plan still show (8.6).

---

## S1 — honest dates

### Task 1: the dated heading

**Files:** Modify `scripts/goal-tree.py`: new constants and two functions right above `parse_agenda`; one branch
of `parse_agenda`; `parse_agenda`'s docstring example (its `## today` becomes `## 11-05`, `## after the reset`
becomes `## 11-06..11-08 after the reset`, and a line saying an undated heading is still accepted). Cases in a
new `_cases_969(case)` beside `_cases_815`, called where `_cases_815` is called.

**Interfaces — produces:** `dated_when(when: str) -> tuple[tuple[int, int], tuple[int, int], str] | None`;
`when_dates(when: str, recorded: str) -> tuple[date, date, str] | None`; `WHEN_FORM: str`.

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
case("969 1.4 undated, an unreadable recorded time, or 02-29 with no leap year near: None, never a guess",
     [when_dates("today", "2026-12-14 15:02"), when_dates("12-15", "t"), when_dates("02-29", "2026-02-20 09:00")],
     [None] * 3)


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
    heading is undated, `recorded` is not a time, or no year near it holds the date. The year is the one that puts
    the first day NEAREST the recorded day; a last day before the first is in the following year."""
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
    try:
        last = _dt.date(first.year, *b)
        if last < first:
            last = _dt.date(first.year + 1, *b)
    except ValueError:
        return None
    return first, last, label
```

- [ ] **Step 4: in `parse_agenda`, refuse a digit-led heading that is not a date.** Replace

```python
        elif (m := WHEN_RE.match(line)):
            when = m.group(1).strip()
```

with

```python
        elif (m := WHEN_RE.match(line)):
            when = m.group(1).strip()
            if when[:1].isdigit() and dated_when(when) is None:
                problems.append(f"line {i}: {WHEN_FORM}: {line!r}")
```

- [ ] **Step 5: run the suite** — expected: every case passes, 858 in all. Set the docstring's count.

- [ ] **Step 6: mutations, each seen red, then added to the manifest**

| Mutation | Edit | Dies on |
|---|---|---|
| T1a a reversed or over-long range is a date | `% 366 > WHEN_SPAN_MAX` → `% 366 > 366` | 1.2 |
| T1b the year is always the recorded year | `key=lambda d: abs((d - base).days)` → `key=lambda d: d.year != base.year` | 1.3 |
| T1c a range never crosses the year | `if last < first:` → `if False:` | 1.3 |
| T1d a digit-led non-date is recorded | `if when[:1].isdigit() and dated_when(when) is None:` → `if False:` | 1.6 |

- [ ] **Step 7: commit** — `git add scripts/goal-tree.py scripts/mutations/goal-tree.json`, subject
  `Goal-tree timeline S1 (backlog #969): a group heading may carry its date`.

### Task 2: every heading is computed

**Files:** Modify `scripts/goal-tree.py`: five functions right after `when_dates`. Cases in `_cases_969`.

**Interfaces — produces:**
`day_heading(day: date, today: date | None = None) -> str`;
`range_heading(first: date, last: date, today: date | None = None, label: str = "") -> str`;
`undated_heading(when: str, recorded: str, built: str | None = None) -> str`;
`plan_age_warning(recorded: str, built: str) -> str | None`;
`group_heading(when: str, recorded: str, built: str | None = None) -> str` (the one function a renderer calls);
`_day(stamp) -> date | None`.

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
case("969 2.3 an undated heading sits under the day its agenda was RECORDED: its words are quoted beside that "
     "date and its age in days; an unreadable recorded time is said",
     [undated_heading("today", "2026-12-14 15:02", "2026-12-17 09:30"),
      undated_heading("today", "2026-12-17 08:00", "2026-12-17 09:30"),
      undated_heading("today", "t", "2026-12-17 09:30")],
     ['Mon 12-14 — "today" in the plan\'s own words, written 12-14 15:02, 3 days ago',
      'Today — Thu 12-17 — "today" in the plan\'s own words, written 12-17 08:00, 0 days ago',
      '"today" in the plan\'s own words, written at an unreadable time (t)'])
case("969 2.4 a plan more than 24 h older than the BUILD carries a warning with its recorded time; at 24 h "
     "exactly it does not; an unreadable time is NOT KNOWN, never silent",
     [plan_age_warning("2026-12-16 09:30", "2026-12-17 09:30"),
      plan_age_warning("2026-12-16 09:29", "2026-12-17 09:30:15"),
      plan_age_warning("2026-12-11 15:02", "2026-12-17 09:30"),
      plan_age_warning("t", "2026-12-17 09:30")],
     [None,
      "⚠ this plan was written 2026-12-16 09:29, 1 d 0 h before this page was built (2026-12-17 09:30)",
      "⚠ this plan was written 2026-12-11 15:02, 5 d 18 h before this page was built (2026-12-17 09:30)",
      "⚠ this plan's recorded time is unreadable (t): its age is NOT KNOWN"])
case("969 2.5 with NO build clock a heading holds no relative word and no age: a date, or the words quoted",
     [day_heading(T), range_heading(T, T), undated_heading("today", "2026-12-14 15:02"),
      group_heading("12-15..12-18 x", "2026-12-14 15:02"), group_heading("today", "2026-12-14 15:02")],
     ["Thu 12-17", "Thu 12-17 (planned)", 'Mon 12-14 — "today" in the plan\'s own words, written 12-14 15:02',
      "Tue 12-15 – Fri 12-18 (planned, x)", 'Mon 12-14 — "today" in the plan\'s own words, written 12-14 15:02'])
case("969 2.6 group_heading dates a dated heading against the BUILD day, never the recorded day",
     [group_heading("12-17", "2026-12-14 15:02", "2026-12-17 09:30"),
      group_heading("12-17", "2026-12-14 15:02", "2026-12-18 00:10")],
     ["Today — Thu 12-17 (planned)", "Yesterday — Thu 12-17 (planned)"])
```

- [ ] **Step 2: run the suite** — expected: a `NameError` on `day_heading`.

- [ ] **Step 3: add the functions after `when_dates`**

```python
# RUN: impl
DAY_WORDS = {0: "Today", -1: "Yesterday", 1: "Tomorrow"}
PLAN_OLD_HOURS = 24


def _day(stamp):
    """PURE. `YYYY-MM-DD HH:MM[:SS]` -> its date; None when it is not a time."""
    try:
        return _dt.datetime.strptime(str(stamp)[:16], MINUTE_FMT).date()
    except ValueError:
        return None


def day_heading(day, today=None) -> str:
    """PURE. `Thu 12-17`, led by Today, Yesterday or Tomorrow when `today` (the BUILD's day) makes it one."""
    word = DAY_WORDS.get((day - today).days) if today is not None else None
    return f"{word} — {day:%a %m-%d}" if word else f"{day:%a %m-%d}"


def range_heading(first, last, today=None, label: str = "") -> str:
    """PURE. A planned group's heading: its day, or both ends of its range, and that it is PLANNED."""
    span = day_heading(first, today) if first == last else f"{first:%a %m-%d} – {last:%a %m-%d}"
    return f"{span} (planned{', ' + label if label else ''})"


def undated_heading(when: str, recorded: str, built=None) -> str:
    """PURE. A heading with no date: the day its agenda was RECORDED, then its own words QUOTED, when they were
    written and, given the build clock, how many days ago. Its words are never shown as the page's."""
    said = f'"{when}" in the plan\'s own words'
    day, today = _day(recorded), _day(built) if built else None
    if day is None:
        return f"{said}, written at an unreadable time ({recorded})"
    ago = f", {(today - day).days} days ago" if today is not None else ""
    return f"{day_heading(day, today)} — {said}, written {str(recorded)[5:16]}{ago}"


def group_heading(when: str, recorded: str, built=None) -> str:
    """PURE. THE heading of one group of steps: computed from its date when it has one, else `undated_heading`."""
    got, today = when_dates(when, recorded), _day(built) if built else None
    return range_heading(got[0], got[1], today, got[2]) if got else undated_heading(when, recorded, built)


def plan_age_warning(recorded: str, built: str):
    """PURE. The warning a plan more than PLAN_OLD_HOURS older than the BUILD carries; None when it is newer."""
    try:
        age = (_dt.datetime.strptime(str(built)[:16], MINUTE_FMT)
               - _dt.datetime.strptime(str(recorded)[:16], MINUTE_FMT))
    except ValueError:
        return f"⚠ this plan's recorded time is unreadable ({recorded}): its age is NOT KNOWN"
    if age <= _dt.timedelta(hours=PLAN_OLD_HOURS):
        return None
    hours = int(age.total_seconds() // 3600)
    return (f"⚠ this plan was written {recorded}, {hours // 24} d {hours % 24} h before this page was built "
            f"({str(built)[:16]})")
```

- [ ] **Step 4: run the suite** — expected: 864 cases pass. Set the docstring's count.

- [ ] **Step 5: mutations**

| Mutation | Edit | Dies on |
|---|---|---|
| T2a the relative word loses its date | `return f"{word} — {day:%a %m-%d}" if word` → `return word if word` | 2.1 |
| T2b the undated words are not marked as the plan's | `said = f'"{when}" in the plan\'s own words'` → `said = when` | 2.3 |
| T2c a plan is old only after 48 h | `PLAN_OLD_HOURS = 24` → `PLAN_OLD_HOURS = 48` | 2.4 |
| T2d the age is counted from the recorded day | `today = _day(recorded), _day(built) if built else None` → `today = _day(recorded), _day(recorded)` | 2.3 |
| T2e a dated heading ignores the build day | `range_heading(got[0], got[1], today, got[2]) if got` → `range_heading(got[0], got[1], _day(recorded), got[2]) if got` | 2.6 |

- [ ] **Step 6: commit** — subject `Goal-tree timeline S1 (backlog #969): headings computed from dates and the build clock`.

### Task 3: the section uses them

**Files:** Modify `scripts/goal-tree.py`: `agenda_step_items`, `agenda_step_lines`, `_agenda_body_lines`,
`agenda_lines`, `render_text`'s call of `agenda_lines`, and `agenda_html`.

**Interfaces — consumes:** `group_heading`, `plan_age_warning`. **Produces:**
`agenda_step_items(snap, ag, built=None)`, `agenda_step_lines(snap, ag, built=None)`,
`agenda_lines(snap, built=None)` — `built` is the caller's clock, `None` when it has none.

- [ ] **Step 1: write the cases.** Fixtures: the suite's `_a509`, `_sn509` (recorded `2026-11-04 09:00`, groups
  `today` and `after`), and `_d969 = dict(_a509, steps=[dict(_a509["steps"][0], when="11-06..11-08 after the reset")])`.

```python
# NOT RUN at plan time: these read the Task 3 code
_b = "2026-11-06 10:00"
_h = agenda_html(dict(_sn509, repo="o/r"), _b)
_all = _h.split("<h3>All steps</h3>", 1)[1].split("<details", 1)[0]
case("969 3.1 All steps titles each group with group_heading: the words quoted under the RECORDED day",
     re.findall(r'<span class="ag-when">(.*?)</span>', _all),
     [html.escape(group_heading("today", "2026-11-04 09:00", _b)),
      html.escape(group_heading("after", "2026-11-04 09:00", _b))])
case("969 3.2 ⛔ no title in All steps holds a relative word without a date in the same title",
     [bool(re.search(r"\d\d-\d\d", t)) for t in re.findall(r'<span class="ag-when">(.*?)</span>', _all)
      if re.search(r"(?i)today|yesterday|tomorrow|this week", t)], [True])
case("969 3.3 ⛔ the same snapshot built a day later moves the dated title's relative word; the stored agenda "
     "is the same",
     [re.findall(r'<span class="ag-when">(.*?)</span>', agenda_html({"goals": [], "repo": "o/r", "agenda": _d969}, b))
      for b in ("2026-11-06 10:00", "2026-11-07 10:00")],
     [["Fri 11-06 – Sun 11-08 (planned, after the reset)"]] * 2)
case("969 3.4 ⛔ a plan over 24 h older than the build shows the warning, once, as a warn paragraph; a newer "
     "one shows none",
     [_h.count('<p class="warn">' + html.escape(plan_age_warning("2026-11-04 09:00", _b))),
      "this plan was written" in agenda_html(dict(_sn509, repo="o/r"), "2026-11-04 20:00")], [1, False])
case("969 3.5 --print titles the groups by the same function, with the caller's clock",
     [ln.strip() for ln in agenda_lines(_sn509, _b) if "plan's own words" in ln],
     [group_heading("today", "2026-11-04 09:00", _b), group_heading("after", "2026-11-04 09:00", _b)])
```

  Case 3.3 as written has a bound: a RANGE heading holds no relative word, so both builds read
  `Fri 11-06 – Sun 11-08 (planned, after the reset)`; the implementer adds a second fixture whose heading is
  the single day `11-06` and asserts `Today — Fri 11-06 (planned)` then `Yesterday — Fri 11-06 (planned)`.

- [ ] **Step 2: run the suite** — expected: 3.1 to 3.5 fail (the titles are the raw words).

- [ ] **Step 3: implement.** `agenda_step_items` emits `("when", group_heading(st["when"], ag["at"], built))`
  and still starts a new group when `st["when"]` changes. `built` is threaded from `agenda_html`'s `now` and
  from `render_text`'s `at`. In `agenda_html`, `plan_age_warning(ag["at"], now)` is appended as
  `<p class="warn">…</p>` directly under the `meta` line when `now` is given and it is not `None`; in
  `_agenda_body_lines` it is one line after the `AGENDA —` line.

- [ ] **Step 4: re-read the existing cases this changes; loosen none.** Find them with
  `grep -n 'ag-when\|"today", "after"\|class="tree"><span' scripts/goal-tree.py`. Known: *"⭐ owner 11-11 14:52:
  each `## <when>` group in All steps is a TITLE"* (its two titles become `group_heading` values with no build
  clock); *"⭐ PR #559 r1: an indented or HTML-bearing group is still a title, escaped"* (the escaped words now
  sit INSIDE the title: assert `&lt;b&gt;t&lt;/b&gt;` is in it and `<b>t</b>` is not); the case holding
  `'<pre class="tree"><span class="ag-when">g</span>\n'` (its agenda is recorded at `"t"`, so its title is the
  unreadable-time form). A fixture recorded at `"t"` rendered WITH a clock now also carries the NOT KNOWN
  warning: a case that counts warn paragraphs is re-read against that, never widened.

- [ ] **Step 5: re-bind one mutation.** *"a group title is not escaped (PR #559 r1)"* keeps its edit (the
  `ag-when` span's `_html_line` call) and its case name; confirm it is still red.

- [ ] **Step 6: mutations**

| Mutation | Edit | Dies on |
|---|---|---|
| T3a All steps shows the raw words | in `agenda_step_items`, `group_heading(st["when"], ag["at"], built)` → `st["when"]` | 3.1 |
| T3b the page's titles get no clock | in `agenda_html`, the `built` argument passed to `agenda_step_items` → `None` | 3.3 (single-day fixture) |
| T3c an old plan carries no warning | the `plan_age_warning` paragraph's condition → `False` | 3.4 |

- [ ] **Step 7: run the suite, set the count, commit** — subject
  `Goal-tree timeline S1 (backlog #969): All steps is titled by date, and an old plan says so`.

---

## S2 — the nested list

### Task 4: each key of a step has its own state

**Files:** Modify `scripts/goal-tree.py`: `derive_agenda`, `snap_agenda`.

**Interfaces — produces:** a derived step whose declared source (`step_refs(text)[0]`) names two or more keys
carries `parts: [{"ref": [kind, n], "state": str, "detail": str}, …]`, one per key in declared order, each from
`derive_thread({"key": f"step {n}", "refs": [ref], "waits": None}, src, now, by_row=True)`. A step with one
key or none carries no `parts`. `snap_agenda` accepts a step without `parts` and returns `malformed` for a
`parts` that is not a list of such dicts with a `_ref_ok` ref.

- [ ] **Step 1: cases** (the suite's `src()` fixture, where PR #20 is merged and backlog #11 is not started):
  **4.1** a step declaring `status: backlog #11, PR #20` has two parts, in that order, with different states,
  and its own `state` is unchanged from today's; **4.2** a step with one declared key, a free step, and a step
  that only mentions keys have no `parts` key; **4.3** `snap_agenda` reads a step with no `parts` as `ok`, and
  one with `parts: 1`, `parts: [{"ref": ["x", 1]}]` or a part missing `state` as `malformed`.
- [ ] **Step 2: run, see them fail. Step 3: implement. Step 4: run, set the count.**
- [ ] **Step 5: mutations** — T4a every part gets the step's whole source (`"refs": [ref]` → `"refs": source`),
  dies on 4.1; T4b a wrong-shaped `parts` is accepted (the new `snap_agenda` clause → `True`), dies on 4.3.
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

CSS: `section.agenda ol.steps li{overflow-wrap:anywhere}`; `section.agenda .st-facts{list-style:none}` with a
left indent; `section.agenda pre.tree{overflow-x:auto}` is DELETED, since no `<pre>` is left in the section.

- [ ] **Step 1: cases.** **5.1** ⛔ in the page built from `_sn509`, every `.st-title` holds the step's text and
  NO state glyph (none of `GLYPH`'s values, nor `◇`) and no `GOAL`; each `<li value=…>` holds exactly one
  `st-title` and one `st-facts`. **5.2** a step with `parts` has one `st-read` per key, each with its own glyph;
  a free step has an `st-status` and no `st-read` and no `st-goals`. **5.3** ⛔ the agenda section holds no
  `<pre`; the CSS rule for `section.agenda ol.steps li` holds `overflow-wrap:anywhere`; no rule whose selector
  holds `steps` or `st-` sets `white-space`. BOUND, stated in the case's name: wrapping is asserted from the
  markup and the style rule; no case measures a laid-out line (Task 9 looks at the built page). **5.4**
  `agenda_step_lines` is unchanged for `_sn509` apart from Task 3's titles (one line per step, as today).
  **5.5** the numbers are the steps' own across two groups (`value="1"`, `value="2"`, then `value="3"` in the
  next group). **5.6** a step text holding `<b>` is escaped in `st-title`.
- [ ] **Step 2: run, see them fail. Step 3: implement. Step 4: run.**
- [ ] **Step 5: re-read the cases that split on `<pre class="tree">` inside the agenda** — find them with
  `grep -n "split('<pre class=\"tree\">'" scripts/goal-tree.py` and keep only those whose subject is
  `agenda_html`. Each now splits on `<div class="steps-all">`. Re-bind two mutations: *"#509 r1 Codex L2: the
  page drops the first line of All steps"* (its edit moves to `steps_html`: drop the first group) and *"the
  page omits the earlier agendas"* (its anchor, if it held the `<pre>`, moves to the `<ol>`). Both seen red.
- [ ] **Step 6: mutations** — T5a the status is appended to the title (dies on 5.1); T5b the goals line is
  dropped (5.1's count of `st-goals`, asserted in 5.2); T5c one `st-read` for the whole source (5.2); T5d the
  list is wrapped in `<pre>` (5.3); T5e `value=` omitted (5.5).
- [ ] **Step 7: set the count, commit** — subject
  `Goal-tree timeline S2 (backlog #969): All steps is a nested list that wraps`.

---

## S3 — the timeline

### Task 6: what landed, read at build time

**Files:** Modify `scripts/goal-tree.py`: `MASTER_LOG_ARGS`, `PAST_MAX`, `parse_landed`, `landed_goals`,
`read_landed` near `collect`; `collect`'s own `git log` call uses `MASTER_LOG_ARGS` (one spelling of the format).

**Interfaces — produces:**
`parse_landed(text: str) -> list[dict]`, each `{"sha", "at", "pr": int | None, "subject"}`, newest first as git
prints them; `landed_goals(row: dict, goals: list[dict]) -> list[str]`;
`read_landed(root, run, built: str, days: int = PAST_MAX) -> tuple[list[dict], str | None]` — `(rows, None)`,
or `([], why)` when git could not be read. It runs
`["git", "log", "origin/master", f"--since={day} 00:00", *MASTER_LOG_ARGS]` with `day` = the build's day minus
`days`, through `run(cmd, root, 30)`. No fetch.

- [ ] **Step 1: cases**

```python
# RUN: cases
_log969 = ("abc1234\t2026-12-16 21:05\tTitles S2 (backlog #967): one press (#762)\n"
           "def5678\t2026-12-15 08:00\ta direct commit\n")
case("969 6.1 a line of master's log is a sha, its local minute, its PR number or None, and its subject",
     parse_landed(_log969),
     [{"sha": "abc1234", "at": "2026-12-16 21:05", "pr": 762, "subject": "Titles S2 (backlog #967): one press (#762)"},
      {"sha": "def5678", "at": "2026-12-15 08:00", "pr": None, "subject": "a direct commit"}])


def _mal969(fn):
    try:
        fn()
    except Malformed:
        return True
    return False


case("969 6.2 ⛔ a line that is not sha, minute and subject is MALFORMED, never skipped",
     [_mal969(lambda: parse_landed("abc1234 no tabs\n")), _mal969(lambda: parse_landed("abc1234\tyesterday\tx\n")),
      parse_landed("")], [True, True, []])
_g969 = [{"slug": "alpha", "requests": [{"when": "2026-10-01 09:00"}], "threads": [{"refs": [["backlog", 967]]}]},
         {"slug": "beta", "requests": [{"when": "2026-10-02 09:00"}],
          "threads": [{"refs": [["PR", 762]]}, {"refs": [["PR", 9]]}]},
         {"slug": "gamma", "requests": [{"when": "2026-10-03 09:00"}], "threads": [{"refs": [["backlog", 1]]}]}]
case("969 6.3 a merge is under every goal with a thread naming its PR or a key its subject names, in the "
     "tree's order; a commit no goal names has none",
     [landed_goals(r, _g969) for r in parse_landed(_log969)], [["GOAL 1 · alpha", "GOAL 2 · beta"], []])
_calls969 = []


def _run969(rc, out):
    def run(cmd, cwd, timeout):
        _calls969.append(cmd)
        return rc, out
    return run


case("969 6.4 read_landed asks git for origin/master since the build's day minus the window, and never fetches",
     (read_landed("r", _run969(0, _log969), "2026-12-17 09:30", 7)[1],
      len(read_landed("r", _run969(0, _log969), "2026-12-17 09:30", 7)[0]),
      _calls969[0][:4], any("fetch" in c for c in _calls969)),
     (None, 2, ["git", "log", "origin/master", "--since=2026-12-10 00:00"], False))
case("969 6.5 ⛔ git failing, a malformed line or an unreadable build time is ([], why), never an empty window",
     [bool(read_landed("r", _run969(128, "fatal"), "2026-12-17 09:30")[1]),
      bool(read_landed("r", _run969(0, "junk\n"), "2026-12-17 09:30")[1]),
      bool(read_landed("r", _run969(0, _log969), "t")[1]),
      read_landed("r", _run969(0, ""), "2026-12-17 09:30")], [True, True, True, ([], None)])
```

- [ ] **Step 2: run, see `NameError`.**

- [ ] **Step 3: implement**

```python
# RUN: impl
MASTER_LOG_ARGS = (f"--date=format-local:{MINUTE_FMT}", "--format=%h%x09%cd%x09%s")
PAST_MAX = 30           # days of master's log the page reads: the most the "Past" control can show


def parse_landed(text: str) -> list[dict]:
    """PURE. `git log` in MASTER_LOG_ARGS' format -> one dict a commit, as git orders them (newest first)."""
    out = []
    for ln in text.splitlines():
        sha, _, rest = ln.partition("\t")
        at, _, subj = rest.partition("\t")
        if not sha or not _STAMP.fullmatch(at):
            raise Malformed(f"a line of master's log is not sha, minute and subject: {ln[:80]!r}")
        m = SUBJECT_PR_RE.search(subj)
        out.append({"sha": sha, "at": at, "pr": int(m.group(1)) if m else None, "subject": subj})
    return out


def landed_goals(row: dict, goals: list[dict]) -> list[str]:
    """PURE. The goals a landed commit serves: each with a thread naming its PR, or a key its subject names.
    ⚠ BOUND: a subject that merely MENTIONS a row places the commit under that row's goal."""
    named = {(k, int(n)) for k, n in REF_RE.findall(row["subject"])}
    if row["pr"] is not None:
        named.add(("PR", row["pr"]))
    return [goal_head(i, g["slug"]) for i, g in sorted(zip(goal_numbers(goals), goals), key=lambda ig: ig[0])
            if named & {tuple(r) for t in g["threads"] for r in t.get("refs") or []}]


def read_landed(root, run, built: str, days: int = PAST_MAX):
    """What landed on origin/master in the `days` before the BUILD's day, as (rows, None); ([], why) when it
    could not be read. ONE local `git log`, no fetch: it is as fresh as the last fetch, which the page states."""
    day = _day(built)
    if day is None:
        return [], f"the build time {built!r} is not a time"
    since = (day - _dt.timedelta(days=days)).isoformat()
    rc, out = run(["git", "log", "origin/master", f"--since={since} 00:00", *MASTER_LOG_ARGS], root, 30)
    if rc != 0:
        return [], f"git log origin/master exited {rc}"
    try:
        return parse_landed(out), None
    except Malformed as exc:
        return [], str(exc)
```

- [ ] **Step 4: `collect`'s `git log` call spreads `*MASTER_LOG_ARGS`** in place of its two literal arguments.
  The suite's fake `run` functions match on `cmd[:2] == ["git", "log"]`, so no fixture changes.
- [ ] **Step 5: run, set the count.**
- [ ] **Step 6: mutations** — T6a a commit with no PR is dropped (`out.append(` guarded by `if m:`), dies on
  6.1; T6b the subject's keys do not place a commit (`named = set()`), dies on 6.3; T6c a failed `git log`
  reads as an empty window (`if rc != 0:` → `if False:`), dies on 6.5.
- [ ] **Step 7: commit** — subject `Goal-tree timeline S3 (backlog #969): master's merges are read at build time`.

### Task 7: what was done, and when

**Files:** Modify `scripts/goal-tree.py`: `agendas`, `derive_agenda`, `agenda_history`, `snap_agenda`,
`snap_history`; new `past_items`.

**Interfaces — produces:**
- `agendas()` gives each agenda `ticked_at: [[step, at], …]` beside `ticked`; `derive_agenda`'s result and each
  `agenda_history` entry carry it. `snap_agenda` and `snap_history` accept its absence and return malformed
  for a value that is not a list of `[int, str]` pairs.
- `past_items(snap: dict, landed: list[dict]) -> list[dict]`, each
  `{"at": "YYYY-MM-DD HH:MM", "kind": "pr" | "commit" | "tick" | "replaced", "text": str, "goals": list[str],
  "dated_by": str}`, newest first. `dated_by` is one of exactly: `merged on master`,
  `committed to master with no PR`, `ticked by hand`,
  `done by then: dated by its plan's replacement, the latest it can be`.

Rules, each a case:

- **7.1** every `landed` row is one item: `pr` when it has a PR number, else `commit`; its goals are `landed_goals`.
- **7.2** every pair in `ticked_at`, of the current agenda and of every earlier one, is one `tick` item with
  that step's text. A tick whose time is not a time is not dated: it is counted in the timeline's notes (Task 8).
- **7.3** an old snapshot (no `ticked_at`) gives no tick item and no error; a wrong-shaped `ticked_at` makes
  `snap_agenda` (or `snap_history`) malformed.
- **7.4** a `replaced` item: a step of an EARLIER agenda whose frozen state is `merged`, that has no tick, and
  whose declared source (`step_refs(text)[0]`) names no key that any `landed` row names. Its time is the
  agenda's `replaced_at`. The same step text in several earlier agendas gives ONE item, at the EARLIEST
  `replaced_at` it was frozen `merged` — the tightest bound the log holds.
- **7.5** ⛔ a step that declares `PR #20`, frozen `merged`, with PR #20 in `landed`, gives ONE item, the `pr`
  one: never a second `replaced` item for the same work.
- **7.6** a step of the CURRENT agenda that is done with no merge and no tick gives no item (nothing dates it).

⚠ BOUND, written in `past_items`' docstring: a derived step whose merge is older than `PAST_MAX` days and whose
text was first frozen `merged` inside the window reads as a `replaced` item; the label says how it was dated.

- [ ] **Step 1: write cases 7.1 to 7.6. Step 2: run, fail. Step 3: implement. Step 4: run, set the count.**
- [ ] **Step 5: mutations** — T7a tick times are dropped again (`ticked_at` never appended), dies on 7.2; T7b a
  repeated step keeps its LATEST replacement (`min` → `max`), dies on 7.4; T7c a merged PR's step is listed
  twice (the `landed` exclusion → `False`), dies on 7.5.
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
  `landed` is `read_landed`'s pair, or `None` when the caller did not read it.
- `timeline_html(tl: dict, repo, past: int, nxt: int) -> str`; `timeline_lines(tl: dict) -> list[str]`.

How groups are made (each line has a case below):

1. **Today** is always first: band `today`, `off` 0, heading `day_heading(today, today)`.
2. **Plan groups** come from the CURRENT agenda's `step_nodes` groups. A group dated to ONE day joins that
   day's group as its plan. A dated RANGE is its own group, headed `range_heading`, with `off` = its first day
   minus today. An undated group is its own group at its agenda's recorded day, headed `undated_heading`.
3. **A plan group's band:** `next` when it starts after today; `always` when it is undated, or its last day is
   before today (overdue: its heading gains ` — ⚠ N not done` when N of its steps are not done), or it
   covers today.
4. **Past days** come from `past_items`, one group per day that has an item, band `past`, newest first.
5. **Order:** Today; then every `always` and `next` plan group by first day ascending; then past days descending.
6. **Hidden:** `tl_hidden(band, off, past, nxt)`. A hidden group is still in `groups` and in the page, with the
   `hidden` attribute, so the control can show it. `notes` says how many are hidden on each side.
7. **A done item** sits under its first goal; items with no goal under `no goal`, last.
8. **`landed` is `None` or carries a `why`:** `notes` leads with
   `⚠ merges on master NOT READ (<why>): the past days below are NOT COMPLETE`, ticks and replacements are
   still listed, and `timeline_html` renders the note as `<p class="warn">`.

The page: `<h3>All steps: done and planned, by day</h3>`, then

```html
<p class="tl-ctl"><label>Past <input type="number" id="tl-past" min="0" max="30" value="7"> days</label>
<label>Next <input type="number" id="tl-next" min="0" max="30" value="7"> days</label>
<span id="tl-more"></span></p>
<section class="tl-day" data-band="today" data-off="0"><h4 class="ag-when">Today — Thu 12-17</h4>
<h5>Done — read from origin/master when this page was built</h5>
<p class="focus-g"><span class="chip">GOAL 1 · alpha</span></p>
<ul class="tl-done"><li>21:05 · PR #762 the subject <span class="what">merged on master</span></li></ul>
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
if(typeof module!=='undefined'&&typeof document==='undefined'){module.exports=tlHidden;return;}
var p=document.getElementById('tl-past'),n=document.getElementById('tl-next');
if(!p||!n)return;
function apply(){var past=+p.value||0,next=+n.value||0,hid=0;
document.querySelectorAll('.tl-day').forEach(function(d){
var h=tlHidden(d.dataset.band,+d.dataset.off,past,next);d.hidden=h;if(h)hid++;});
document.getElementById('tl-more').textContent=hid?hid+' day group(s) outside this window':'';}
p.addEventListener('input',apply);n.addEventListener('input',apply);apply();
})();"""
```

- [ ] **Step 2: the timeline's cases.** Fixture: build `2026-12-17 09:30`; `landed` holding one PR on 12-17,
  one on 12-16 under no goal, one direct commit on 12-12, one PR on 12-08 (9 days back); an agenda recorded
  `2026-12-16 22:00` with groups `12-17`, `12-18..12-20 x`, `12-30`, `12-15` (one step not done) and `later`.
  - **8.2** ⛔ every `landed` row inside 7 days is an item of a group that is not hidden: the PR on its day, the
    no-goal PR under `no goal`, the direct commit labelled `committed to master with no PR`.
  - **8.3** ⛔ the PR 9 days back is in a group with `hidden` true at 7 days, and not hidden at `past=9`; in the
    page it is present with the `hidden` attribute.
  - **8.4** ⛔ each step is in exactly ONE group, and that group's heading holds its planned date: the `12-17`
    step under `Today — Thu 12-17`, the range's steps under `Fri 12-18 – Sun 12-20 (planned, x)`, the `12-30`
    step in a `next` group hidden at 7 days, the `later` step under the agenda's recorded day with its words
    quoted. No step appears under today unless its heading is dated today or covers it.
  - **8.5** ⛔ `landed=None`, and `landed=([], "git log origin/master exited 128")`: the first note is the NOT
    READ line, the page holds it in a `<p class="warn">`, and no group says nothing landed.
  - **8.6** `past=0, nxt=0`: Today, the overdue `12-15` group (heading ends ` — ⚠ 1 not done`) and the `later`
    group are not hidden; every past day and the `12-18` range are.
  - **8.7** the order of headings is Today, then plan groups ascending by first day, then past days descending.
  - **8.8** a day with no done item and no plan has no group; Today with neither says `nothing landed yet today`.
  - **8.9** `--print` (`timeline_lines`) lists the same groups under the same headings, one line per item,
    and only the groups that are not hidden.
  - **8.10** the page emits `TL_JS` once; `node --check` passes on it; the inputs' `value`s are the `past` and
    `nxt` the page was built with; `max` is `PAST_MAX`.
- [ ] **Step 3: run, see them fail. Step 4: implement.** `main` reads `landed = read_landed(root, run, now)`
  once when `a.page or a.print_`, and passes it and the two day counts down. `agenda_html` replaces its
  `<h3>All steps</h3>` block with `timeline_html(timeline(snap, landed, now, past, nxt), repo, past, nxt)`;
  with `now` None it renders the plan groups only, under `<h3>All steps</h3>`, with no relative word.
  `--past-days` and `--next-days` are integers from 0 to `PAST_MAX`; anything else is an argparse error.
- [ ] **Step 5: run the suite, set the count.** Existing cases that split on `<h3>All steps</h3>` are re-read.
- [ ] **Step 6: mutations** — T8a the window hides nothing in the past (`-off > past` → `False`), dies on 8.1;
  T8b the script's rule differs (`-off>past` → `-off>=past` in `TL_JS`), dies on 8.1b; T8c a hidden day is left
  out of the page, dies on 8.3; T8d a dated step falls under today (the single-day join keyed on today),
  dies on 8.4; T8e an unread log says nothing (the NOT READ note dropped), dies on 8.5; T8f an undated plan
  group obeys the window (band `always` → `past`), dies on 8.6; T8g `--print` lists hidden groups, dies on 8.9.
- [ ] **Step 7: commit** — subject `Goal-tree timeline S3 (backlog #969): All steps is one timeline around the build day`.

### Task 9: the built page, the documents, the row

**Files:** Modify `scripts/goal-tree.py` (the module docstring's agenda paragraph and its case count);
`docs/dashboard-entries.md` only if it shows an agenda heading (`grep -n 'record-agenda' docs/dashboard-entries.md`);
`docs/backlog.md` row 969 (the coordinator's, at landing).

- [ ] **Step 1: build a preview and read it.** `python3 scripts/goal-tree.py --page --out "$TMPDIR/gt-969.html"`,
  then run one script over the built file that prints only COUNTS: headings in the timeline; headings holding a
  relative word; of those, how many hold `MM-DD` (the two must be equal); `<pre` inside the agenda section
  (must be 0); `git log origin/master --since=<7 days> --format=%h | wc -l` against the count of `tl-done`
  items in groups that are not hidden plus ticks and replacements listed there (the merge count must not
  exceed the items). Record the commit the preview was built at beside the numbers in the PR body.
- [ ] **Step 2: look at it once in a browser at 900 px wide** (the coordinator's, Phase 4): no horizontal
  scroll bar in the section; the Past field at 30 shows more days. A screenshot goes to `.screenshots/`.
- [ ] **Step 3: record a dated agenda once** (`## MM-DD` headings) with `--record-agenda`, rebuild, and confirm
  the plan groups sit under those dates. This is the first live use of the new grammar.
- [ ] **Step 4: sweep cost.** Append the predicted seconds to `scripts/sweep-growth.jsonl` (the coordinator's).
- [ ] **Step 5: tick backlog row 969** with the PR number, and commit.

---

## Open decisions

1. **Should recording an UNDATED heading be refused from now on?** The row says the grammar "gains" a dated
   heading and describes how a legacy undated one is shown, so this plan ACCEPTS it and renders it honestly.
   Refusing would force a date on every group, including "later". **Recommended: accept (as planned).** It is
   transitional: once dated headings are the habit, a refusal is one branch in `parse_agenda`.
2. **A backlog row closed with no merge behind it** (ticked by its Status cell alone). Nothing the page reads
   records WHEN that happened; the row's "a backlog row by its close" is met only through the merge whose
   subject names the row. **Recommended: do not date it in this plan** (it shows ✅ in the plan group, and no
   past item), and file a follow-up to date it from the snapshot log's first snapshot that read it closed.
3. **Authored sub-tasks.** The owner asked for "sub-tasks in an indented sub-list under their main task". The
   row's Fix reads that as the status, keys and goals of a step, and each key of a multi-key step. The agenda
   grammar has no sub-step line. **Recommended: no new grammar here**; if the owner wants to WRITE sub-steps
   (`  - sub`), that is a separate row.
4. **Defaults and order.** Past 7 and Next 7 days, at most 30; Today first, then the plan ascending, then past
   days newest first. **Recommended: as planned**; all four are constants and one sort.

## Self-review (run 2026-12-17, by the plan's author)

- **Spec coverage.** Computed headings: Tasks 2, 3, 8. Build time, not write time: Decision 5, cases 2.5, 2.6,
  3.3. Past by merge, tick and replacement, labelled: Tasks 6, 7. Dated grammar and the legacy heading: Tasks 1,
  2. The 24 h warning: Tasks 2, 3. Adjustable X and Y: Task 8. The nested list, per-key children, wrapping:
  Tasks 4, 5. "A backlog row by its close" is met only through its merge: Open decision 2.
- **Extract and run.** Every block marked `# RUN:` was extracted from this file and executed against the
  worktree's `scripts/goal-tree.py`, with Task 1 Step 4's edit applied to an in-memory copy of the source:
  **19 of 19 cases passed** (Tasks 1, 2, 6 and Task 8 Step 1, the last under `node`), and the edit's "replace"
  text was found exactly once. Blocks marked `# NOT RUN at plan time` and the prose cases of Tasks 4, 5, 7 and
  8 need their task's implementation and were not run.
- **Not verified here.** The three re-bound mutations were located by search, not run. The 24 new mutations
  were not seen red (no implementation exists); each task's Step 6 does that. The count of existing cases that
  Tasks 3 and 5 re-read is not enumerated: each task gives the search that finds them.
- **Types.** `built` is a `MINUTE_FMT` or `SECOND_FMT` string everywhere and is cut to 16 characters where it is
  parsed. `landed` is `read_landed`'s pair or `None`. A `step_nodes` group is the unit `timeline` places.
