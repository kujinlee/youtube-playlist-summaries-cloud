# An expired agenda, an owner stop with no ask, and plan progress from merges — implementation plan (backlog #997, backlog #998, backlog #999)

> **Anchor:** `goal-tree` — **ADR:** 0010, 0016
> **Goal:** Shows every thread of work under the owner request it serves, what waits on the owner, and which plans are not ticked closed.

**Status:** 🟠 current — DRAFT plan, written 2026-12-22 at `da86da277` from backlog #997, backlog #998 and
backlog #999 (the rows are the spec) and the *Later slices — named, not planned* table of
`docs/superpowers/plans/2026-12-18-goal-tree-true-status.md`. Round 1 of review folded
(`docs/reviews/coordinator/plan-997-999-r1-coordinator.md`); not yet converged.

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:subagent-driven-development — a NEW subagent per task,
> fold and review round. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Three status lines stop being believed past the point they are true: an agenda past its declared end
reads EXPIRED, a gate that stops for the owner cannot fire without an open ask, and a plan's progress is read from
merged commit subjects with the hand-ticked count beside it, labelled.

**Architecture:** Three slices, one per backlog row, each its own pull request and each mergeable alone. Slice A
and slice C change `scripts/goal-tree.py` in disjoint functions (the agenda block; the plans block). Slice B
changes `scripts/check-inventory.py` and adds one guard, and shares no FUNCTION with A or C; all three share the
ledger files named under *Which rows share code*. Every new judgment is a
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
| A | backlog #997 | `scripts/goal-tree.py` (agenda functions, NEEDS YOU), `scripts/check-page-types.py` (one self-test fixture) | C: the same FILE, its manifest and its pin; no function. All: the ledger files below |
| B | backlog #998 | `scripts/check-inventory.py`, new `scripts/check-owner-stop.py`, `ci.yml` | no script; all: the ledger files below |
| C | backlog #999 | `scripts/gen-work-lines.py`, `scripts/begin-plan.py`, `scripts/goal-tree.py` (plans functions), `scripts/check-plan-progress.py` (`--status` only) | A: the same file, manifest and pin. All: the ledger files below |

**Files every slice edits:** `scripts/mutations/expected_mutations.py` (each slice moves its own scripts' pins,
and A and C move the SAME `scripts/goal-tree.py` pin), `docs/backlog.md` (each slice's status tick) and
`scripts/sweep-growth.jsonl` (each slice's growth row). A and C also both append to `scripts/mutations/goal-tree.json`.
**The merge rule, for all three slices:** whichever lands second (and third) merges master in, then restates each
shared pin as master's count plus its own additions, keeps both sides' backlog ticks and growth rows, and re-runs
`python3 scripts/check-plan-code.py --anchors .` and `python3 scripts/check-sweep-growth.py` before its push. Slice
S2 of the 12-18 plan (not on master at `da86da277`) touches `scripts/goal-tree.py` too; the same rule applies to it.

## Global Constraints

- **Cannot run is a failure.** An unreadable clock, end time, merged log, plan file or ask store prints NOT READ
  or exits 2 and says *treat this as NOT RUN*. None of them prints the reassuring form.
- **No time-relative text in a snapshot.** Expiry is judged when a reader renders, with the reader's clock; the
  snapshot stores the declared end time and nothing derived from "now". A snapshot key is set only when non-empty.
- **One rule, one place.** The agenda is read only through `snap_agenda`; a plan file only through
  `gen-work-lines.parse_plan` (and its `LANDS_AS` / `TASKS_FROM` patterns, imported where `parse_plan` does not fit,
  as in `begin-plan`'s re-arm); the ask store only through `check-ask-store.read_asks`; a plan's task headings only
  through `gen-work-lines.TASK_HEAD` (⟳ r1 fold: moved from `check-plan-task-order`, which loads it); the merged subjects only through ONE function,
  `goal-tree.parse_merged_log` over the one command `MERGED_LOG_ARGS` (Task 8), which `collect` and `--landed`
  both use. No task adds a second reader
  of any of them.
- **Stamps are `MINUTE_FMT`** (`%Y-%m-%d %H:%M`), the owner's local time, as every stamp in `goal-tree.py` is.
- **Evidence, not verdict.** Slice C prints which tasks merged subjects NAME. It never prints "done" for a task.
- **The repository is public.** No fixture, case name or document quotes a private `.claude/plans/` file or
  `.claude/inflight.jsonl`. Merged commit subjects are public and may be quoted.
- **Never written by a task:** `docs/dashboard-entries.md` (frozen), the owner's `.claude/inflight.jsonl`.
- **No bare number keys in prose:** `backlog #N`, `PR #N`.
- **Report formats are contracts.** `check-plan-progress.py --status` is parsed by `backfill-work-lines.py`
  (`_PRIMARY["status"]`, anchored per line with `re.M`, `scripts/backfill-work-lines.py:788`, and a `^PAUSED: `
  search of the tail); Task 10 leaves that
  first line byte-identical and adds one line that does not start `PAUSED: `. `check-page-types.py` reads the
  `<section class="agenda` prefix; it stays a prefix. The first NEEDS YOU line,
  `NEEDS YOU — nothing waits on you (…`, is unchanged whenever no agenda has expired (Task 2 row 10).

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
| P2 | **Presentation inside the row's requirement, not an owner fork:** the row requires NEEDS YOU to SAY the agenda expired; it does not ask for a counted decision, and the remedy (recording a new agenda) is the assistant's. So the clause is said and never counted. Text: with no item waiting, the FIRST line reads `NEEDS YOU — no decision waits on you, and the agenda EXPIRED <until> — no current agenda`; with items waiting, or in the not-read state, the first line and the group heads are unchanged and ONE separate line, `the agenda EXPIRED <until> — no current agenda`, follows the group heads. Page: the same words as VISIBLE text in all three states (the quiet `<p>` in the none state; a `<p class="warn agenda-expired">` after the group heads otherwise), never only in a `title` attribute. | A counted item would be a standing false positive every Friday morning. On master the page's none state shows `Needs you — nothing` and keeps the real heading only in a `title` attribute (`scripts/goal-tree.py:4764`), and the items state never draws `needs_lines`' lines (`:4768`), so the clause has to be drawn by `needs_html` itself. Reversible: two functions. |
| P3 | An expired agenda's steps are still printed, under the EXPIRED heading. | Hiding them loses the record of what was planned; the heading already says it is not current. |
| P4 ⚑ | **Owner fork, decided: an owner stop names its ask by SLUG, and the ask is an OPEN file `docs/asks/<date>-<slug>.md`, or `<date>-<slug>-<n>.md` where `<n>` is digits only.** A declared slug may not itself end in `-<digits>`, so no ask can fit two registered slugs. The alternative is a marker line inside the ask body. | The row says "names its ask file". The gate cannot know the date, so the date is free; the slug is exact. The numeric tail exists only for a second ask on the SAME day as an answered one (same date, same slug, so the file name would collide). A free tail (`<slug>-<anything>`) was rejected in round 1: it lets an ask whose name merely starts with the slug satisfy the stop. A body marker would need a second grammar in the ask store. **Neither historical ask would have fitted** (`2026-12-18-marketplace-d1-public-bar.md`, `2026-12-19-d1-answer-over-backlog-vocab.md`): the convention starts with this plan. |
| P5 | The guard's caller is a CI step in the job that already runs `check-inventory (live)`. No Claude Code hook is added, though the 12-18 plan's table guessed "a script and a hook". | The failure was in CI: `ci.yml` turns rc 3 into a warning. A hook would see only local runs. |
| P6 | The guard's registry holds one stop, `check-inventory`. `check-merge-ready.py`'s exit 3 (HOLD) is NOT registered. | A HOLD is per pull request and the house rule lets the coordinator clear a low-risk one; it is not always the owner's. Stated under Bounds. |
| P7 ⚑ | **Owner fork, decided: a plan DECLARES the phrase its merges carry**, `<!-- lands-as: explain wave 2 -->`, beside its task headings. A private plan file that is one slice of a committed plan points at it with `<!-- tasks-from: docs/superpowers/plans/<file>.md -->`. A plan with neither reads `tasks landed NOT DECLARED`. The alternative, guessing the phrase from the file name, was measured and rejected below. **Existing plans are migrated, not left undeclared:** Task 11 declares the phrase on every committed plan that is still open and whose merges name its tasks under one phrase, and lists the rest by name with why. | No key links a plan to a commit subject today. The file is `explain-plugin-wave-2`; the subjects say "Explain wave 2". A guessed phrase finds 0 of 12. Phrases differ per plan (`Marketplace slice F Task 20`, `Marketplace Task 16`, `Goal node tree S4 (Tasks 17–21)`), so the migration is a per-plan judgment with a recorded result, not a derivation rule. |
| P8 | The derived result is shown in three places: per task by a new `goal-tree.py --landed PLAN` (one line per task id, named by which pull request or not named); as one clause on the goal tree's plans block (text and page); and as one more line under `check-plan-progress.py --status` (Task 10), whose parsed first line stays byte-identical. | **Round 1 (CL-8) changed this.** The goal tree's plans block lists only `.claude/plans/` files (`PLANS_REL`, `scripts/gen-work-lines.py:66`), and no private plan names the wave-2 plan, so the goal tree alone would never show it. `--status` reads whatever plan `.claude/executing-plan` names, a committed `docs/superpowers/plans/` file included, and prints `<plan>: 0/52 steps ticked`, the "0 of 52" the row quotes (the wave-2 plan had 52 steps, 0 ticked, at both `83996d9c2` and `f80fc68e2`). Which surface printed it on 12-18 is still not established; this covers both. |
| P9 | The third `--done-when` form (a plan task) that the 12-18 plan's P3 defers to backlog #999 is NOT built here. | Task 8 produces the function it needs; wiring it into the ledger evaluator is a separate, reviewable change. Named under Later. |

**Measured for P7, 2026-12-22, over the 1005 first-parent subjects of `origin/master` at `da86da277`** (the
block under *Task 8* is the code that was run): the phrase `explain wave 2` (casefolded, literal) is in **13**
subjects. **11** of them name tasks, 12 distinct task ids of the plan's 18 (`3, 4, 5, 5b, 5c, 6, 7, 8, 9, 10, 11,
12`); Tasks 3 and 4 both come from PR #731. The other 2, PR #677 (the spec) and PR #727 (the plan), carry the phrase
and name no task. Not named: `1, 2, 13, 14, 15, 16`. PR #778, the plan's own amendment ("Explain wave-2 plan
amendment: Tasks 5b/5c unblock Task 6"), is NOT matched, only because it spells the phrase with a hyphen. That is
luck, not a rule; it is a stated bound. The command, re-run 2026-12-22 by the round-1 fold:

```
git log --first-parent origin/master --format=%s | grep -ci 'explain wave 2'                 # 13
git log --first-parent origin/master --format=%s | wc -l                                     # 1005
git log origin/master -n500 --format=%s | grep -ci 'explain wave 2'                          # 13
git log origin/master --merges --format=%cd --date=short | head -1                           # 2026-07-30
```

The counts are at `origin/master` = `da86da277`, this branch's base. A later master gives more (PR #792,
`Explain wave 2 Task 13`, landed during the fold: 14, 1006, 14), never fewer; Task 8's corpus is that commit's.

**The runtime corpus is not the measured one, and today they agree.** `collect` reads `git log origin/master
-n500` without `--first-parent` (`scripts/goal-tree.py:2720`), keeping only subjects that end in `(#N)`
(`SUBJECT_PR_RE`). The newest merge commit on master is from 2026-07-30 (82 in all, every one older than the newest
500 commits), so over the 500 read the two logs hold the same commits, and the 13 phrase subjects are all inside
them. A future non-squash merge would bring its branch's commits into the read; that is a stated bound under
Slice C, not a reason to change the one log every merged-section consumer shares.

## File map

| File | Slice | Change |
|---|---|---|
| `scripts/goal-tree.py` | A | `parse_agenda` reads `until:`; `derive_agenda`, `snap_agenda`, `_agenda_records` carry it; new `agenda_expiry`, `agenda_note`, `agenda_heading`; `_agenda_body_lines`, `agenda_lines`, `render_text`, `agenda_html`, `needs_lines`, `needs_html` use them |
| `scripts/check-page-types.py` | A | its self-test's one `gt.parse_agenda("window: w\n## g\n- x\n")` fixture (`:1010`) gains an `until:` line |
| `scripts/mutations/goal-tree.json`, `scripts/mutations/expected_mutations.py` | A, C | new entries; pin |
| `scripts/check-inventory.py` | B | `OWNER_STOP`; the rc 3 line names the ask |
| `scripts/check-owner-stop.py` | B | NEW guard, with `--self-test` |
| `scripts/mutations/check-owner-stop.json`, `scripts/mutations/check-inventory.json`, `scripts/mutations/expected_mutations.py` | B | new manifest; entries; pins |
| `.github/workflows/ci.yml` | B | step `check-owner-stop` after `check-inventory (live)`; its self-test step |
| `docs/dev-process.md`, `docs/process-checklists.md` | B | one pointer row; one full row |
| `scripts/gen-work-lines.py` | C | `LANDS_AS`, `TASKS_FROM`; `parse_plan` returns both |
| `scripts/begin-plan.py` | C | `--lands-as`, `--tasks-from`; a re-arm keeps both lines |
| `scripts/goal-tree.py` | C | `tasks_named`, `plan_landed`, `merged_rows_from_log`; `open_plans` and `collect` carry the result; the plans block prints it; `--landed` |
| `scripts/check-plan-progress.py` | C | `run_status` adds one line after its first (Task 10) |
| `scripts/mutations/gen-work-lines.json`, `scripts/mutations/begin-plan.json`, `scripts/mutations/check-plan-progress.json` | C | new entries; pins |
| `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md` | C | one `lands-as:` comment line under its header |
| other committed open plans under `docs/superpowers/plans/` | C | [COORDINATOR] one `lands-as:` line each where one phrase fits (Task 11) |
| `docs/backlog.md`, `scripts/sweep-growth.jsonl` | all | [COORDINATOR] status ticks and growth rows, in each slice's pull request |

## Interfaces (fixed here; every task uses these names)

**Slice A, in `scripts/goal-tree.py`.**

- Agenda grammar: one more line, `until: YYYY-MM-DD HH:MM`, read on ANY line, exactly as `window:` is today
  (`parse_agenda` has no position rule for `window:`, `scripts/goal-tree.py:3446`; `until:` gets none either).
  `parse_agenda(text) -> dict` returns `{"window", "until", "change_if", "steps"}`; `until` is the string as
  written. `parse_agenda` RAISES `Malformed` when the line is absent, repeated, or not exactly `MINUTE_FMT`.
  "Exactly" is a round trip: `datetime.strptime(v, MINUTE_FMT).strftime(MINUTE_FMT) == v`. `strptime` alone
  accepts `2026-1-5 2:00`.
- Agenda record and snapshot: key `until` (str), present only when declared. `_agenda_records` and `snap_agenda`
  accept a record without it and refuse one whose `until` is not a `MINUTE_FMT` string.
- `agenda_expiry(ag: dict, now: str | None) -> tuple[str, str | None]` — PURE. Returns one of
  `("undeclared", None)`, `("current", until)`, `("expired", until)`, `("unread", why)`. Expired means
  `now >= until`. `unread` when `now` is None or not `MINUTE_FMT`. **Deliberately not `until_state`**
  (`scripts/goal-tree.py:1209`, states `live` / `passed` / `unread`): that one judges a ledger wait's DAY, passed
  only from the next day; an agenda's end is a MINUTE and is passed at that minute. Two grains, two functions, and
  the docstring of each names the other.
- `agenda_note(snap: dict, now: str | None) -> str | None` — PURE. `the agenda EXPIRED <until> — no current agenda`
  when `snap_agenda(snap)` is `ok` and `agenda_expiry` is `expired`; else None.
- `agenda_heading(snap: dict, ag: dict, now: str | None) -> tuple[str, str]` — PURE. `(form, text)`: the form is
  `agenda_expiry`'s state and the text is the exact heading below. THE one place the four headings are built;
  `_agenda_body_lines` and `agenda_html` both call it.
- `_agenda_body_lines(snap: dict, now: str | None = None) -> list[str]` and `agenda_lines(snap, now=None)` — `now`
  None means `snap.get("at")`, resolved ONCE at the top of each function before any call. `render_text` passes
  its `at` to `agenda_lines`.
- Headings, exact:
  - current: `AGENDA — the current plan, set <at> · until <until> · <window>`
  - expired: `AGENDA — EXPIRED <until> — no current agenda (set <at> · <window>)`
  - undeclared: `AGENDA — the current plan, set <at> · <window> · end NOT DECLARED`
  - unread: `AGENDA — set <at> · <window> · expiry NOT READ (<why>)`
- Page: `agenda_html` resolves `now = snap.get("at") if now is None else now` before anything else and calls
  `agenda_heading(snap, ag, now)` itself. It does NOT reach the heading through `_agenda_body_lines`, which it calls
  only for the `malformed` kind with a dict holding no `at` (`scripts/goal-tree.py:4924`). On master the `ok` kind
  draws its own `<h2 class="agenda-h">Agenda</h2>` and a meta line `the current plan · set … · <window>`
  (`:4930-4931`); after Task 2 that h2 and meta line carry the form: the text of the section's h2 and first meta
  line, every tag removed, contains the form's clause (`EXPIRED <until> — no current agenda`, `until <until>`,
  `end NOT DECLARED`, or `expiry NOT READ (`). An expired section is `<section class="agenda expired">`.
- NEEDS YOU, text and page: as P2 says. `needs_lines(snap, now)` adds the clause; `needs_html(snap, now)` passes
  `now` to `needs_lines` AND draws the clause itself as visible text in the none, items and not-read states.

**Slice B.**

- `scripts/check-inventory.py`: `OWNER_STOP = {"rc": 3, "step": "H4", "ask": "marketplace-d1-checkpoint"}`. There
  is ONE rc 3 exit: the unanswered and the re-fired (moved-answer) paths both reach the same
  `print(f"{head}. Stop: Human step H4.")` and `return 3` (`scripts/check-inventory.py:880-881`; the moved path only
  prints one more explanation first). The line
  `Its ask: an OPEN docs/asks/<YYYY-MM-DD>-marketplace-d1-checkpoint.md (write it with /needs-you).`, built from
  `OWNER_STOP["ask"]`, is printed at that one site, after the `Stop:` line and before `return 3`.
- `scripts/check-owner-stop.py`:
  - `STOPS = (("scripts/check-inventory.py", "OWNER_STOP"),)` — script path, name of its declaration.
  - `ask_fits(stem: str, slug: str) -> bool` — PURE. True when `stem` is `<YYYY-MM-DD>-<slug>` or
    `<YYYY-MM-DD>-<slug>-<n>`, `<n>` digits only. A declared slug matches `[a-z0-9]+(-[a-z0-9]+)*` and does NOT end
    in `-<digits>`, so no stem fits two registered slugs.
  - `judge(rc: int, stop: dict, open_stems: list[str], answered_stems: list[str], problems: list[str]) -> tuple[int, str]`
    — PURE. Returns the exit code for this stop and one line.
  - `main(argv: list[str], stops: tuple = STOPS) -> int`: `--root DIR` (default the repository), `--self-test`.
    Each stop's script path is relative to `--root`; the cases pass their own `stops` (rows 1 to 10). For each stop: import the declaration by path,
    run the script with `--root`, read its rc. ONLY when some stop fired (rc equal to its declared `rc`) read the
    asks, once, through `check-ask-store.read_asks` and `read_answered_asks`; call `judge`. When the asks are read,
    EVERY problem they return makes that stop exit 2: an unreadable file may be the ask, and the guard cannot tell
    (an undated `<slug>.md` is such a problem, `scripts/check-ask-store.py:497`). When no stop fired the asks are not
    read, so a problem `check-ask-store` already owns cannot turn this guard red. Exit is the highest code, where 2
    outranks 1.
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
    id of the plan that a subject names, with the OLDEST naming pull request. Oldest is by position: `collect`
    builds `merged_rows` in `git log` order, NEWEST first (`scripts/goal-tree.py:2725-2733`), so the oldest is the
    LAST naming row in `merged_rows`; `stray` is ids named under the phrase
    that are not task ids of the plan.
  - `parse_merged_log(out: str) -> tuple[dict, list, dict]` — PURE, extracted unchanged from `collect`
    (`scripts/goal-tree.py:2724-2734`): `(merged_by_pr, merged_rows, merged_at)`. `MERGED_LOG_ARGS` is the one
    `git log origin/master -n{MERGED_DEPTH} …` argument list `collect` runs today. `collect` and `--landed` both
    run `MERGED_LOG_ARGS` and parse through `parse_merged_log`; only `collect` fetches first.
  - Each open plan in the snapshot (the `.claude/plans/` files `collect` reads) gains `landed` (that dict) when it
    could be derived, else `landed_why` (str) when declared but unreadable, else neither (not declared).
  - `landed_text(p: dict) -> str` — PURE. One clause for the plans block (forms under Task 9).
  - `landed_task_lines(p: dict) -> list[str]` — PURE. One line per task id of the plan, in heading order:
    `Task <id> — named by PR #<n>` or `Task <id> — not named` (the per-task state the row asks for).
  - CLI: `goal-tree.py --landed PLAN [PLAN ...]` prints, per plan, its path, `landed_text`, `landed_task_lines` and
    the labelled hand count; rc 2 and `treat this as NOT RUN` when the merged log or a plan is unreadable. It
    reads `origin/master` as it is locally and does not fetch.
- `scripts/check-plan-progress.py` (Task 10): `run_status` prints, after its unchanged first line, one line
  `tasks: <landed_text> — the steps count above is hand-ticked, NOT VERIFIED`, from `goal-tree.py --landed
  <plan>`'s second line, run with a 30 s bound.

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
- Modify: `scripts/check-page-types.py` — its self-test fixture `gt.parse_agenda("window: w\n## g\n- x\n")`
  (`:1010`) gains `until: 2026-12-25 02:00`; after this task that call would otherwise raise `Malformed`.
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
| 4 | Wrong shape is refused | `until: Fri 12-25 02:00`; `until: 2026-12-25`; `until: 2026-12-25 02:00:00`; `until: 2026-13-01 02:00`; `until: 2026-1-5 2:00` (parses under `strptime`, fails the round trip) | `Malformed` for each, naming the line number |
| 5 | Repeated end is refused | two `until:` lines | `Malformed` |
| 6 | An old record still reads | an agenda record with no `until` key | `snap_agenda` returns `ok`, and the agenda dict has no `until` key |
| 7 | A stored bad end is malformed | a record whose `until` is `12` (int), or `"soon"` | `_agenda_records` raises `Malformed`; `snap_agenda` returns `malformed` |
| 8 | The end survives the store | `record_agenda` then the snapshot | `snap_agenda(snap)[1]["until"]` equals the declared string |
| 9 | Nothing else moved | an agenda with `until:` | `window`, `change_if` and every step equal what the same text gave before, with the line removed |
| 10 | Read on any line, like `window:` | `until:` after the last step line | `until` read; the steps are the same as with it at the head |

- [ ] **Step 1:** Add cases 1 to 10 (every row of the table) to the self-test. Every existing agenda fixture that goes through
      `parse_agenda` gains the line `until: 2026-12-25 02:00` (the value Task 2's restated cases below assume);
      record how many fixtures changed in the commit message.
- [ ] **Step 2:** Run `python3 scripts/goal-tree.py --self-test`. Expected: the new cases FAIL, nothing else does.
- [ ] **Step 3:** Implement. `until:` is recognised on any line, exactly as `window:` is (no position rule).
- [ ] **Step 4:** Run the self-test, then `python3 scripts/check-page-types.py --self-test` (its fixture changed
      above) and `python3 scripts/check-plan-code.py --anchors .`. Expected: rc 0 each.
- [ ] **Step 5:** Update the living instructions found by the grep, then the standard footer.

| Edit | Case that must go red |
|---|---|
| `parse_agenda` no longer refuses an absent `until:` | row 3 |
| `parse_agenda` accepts any non-empty `until:` text | row 4 |
| `parse_agenda` checks `until:` with `strptime` alone, without the round trip | row 4 (`2026-1-5 2:00` parses, so no `Malformed`) |
| `derive_agenda` drops `until` | row 8 |
| `_agenda_records` stops checking a stored `until` | row 7 |

### Task 2: EXPIRED, judged by the reader's clock, in the agenda and in NEEDS YOU

**Files:**
- Modify: `scripts/goal-tree.py` — new `agenda_expiry`, `agenda_note`, `agenda_heading`; `_agenda_body_lines`,
  `agenda_lines`, `render_text` (passes its `at` to `agenda_lines`), `agenda_html` (its own h2 and meta line),
  `needs_lines`, `needs_html`.
- Modify: `scripts/mutations/goal-tree.json`, `scripts/mutations/expected_mutations.py`.

**Interfaces:**
- Consumes: the `until` key (Task 1); `snap_agenda`, `needs_state`, `MINUTE_FMT`.
- Produces: `agenda_expiry`, `agenda_note`, the four headings of *Interfaces*.

**FAILS IF:** a synthetic agenda whose `until` is one hour before `now` renders, in the text or the page, without
`EXPIRED <until> — no current agenda`; or NEEDS YOU prints "nothing waits on you" over it.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | **The row's acceptance** | agenda `until: 2026-12-18 02:00`, snapshot `at = "2026-12-17 20:00"` (BEFORE the end), `now = "2026-12-18 03:00"` | text heading is exactly the expired form; the page's section is `class="agenda expired"` and its h2 + meta text (tags removed) holds `EXPIRED 2026-12-18 02:00 — no current agenda` |
| 2 | Before the end it is current | the same agenda, `now = "2026-12-18 01:59"`, in the SAME case as row 1 | the current form, with `until 2026-12-18 02:00` |
| 3 | The end itself is expired | `now == until` | expired |
| 4 | No declared end | an old record, any `now` | `end NOT DECLARED`; never `EXPIRED`; `agenda_note` is None |
| 5 | The reader's clock wins | snapshot `at` before the end, `now` after it | `_agenda_body_lines(snap, now)` and `agenda_html(snap, now)` are expired; with `now=None` they are current |
| 6 | No clock | `now=None` and a snapshot with no `at`; `now="yesterday"` | the unread form, `expiry NOT READ (...)`; never current, never expired |
| 7 | Steps are kept | row 1's agenda | every step line of row 2's output is present in row 1's |
| 8 | NEEDS YOU, nothing else waiting | row 1's snapshot, no needs items | first line contains `no decision waits on you` and `the agenda EXPIRED 2026-12-18 02:00 — no current agenda`, and does NOT contain `nothing waits on you` |
| 9 | NEEDS YOU, items waiting, and not read | row 1's snapshot with one open ask; then with `needs_not_read` set | the output equals master's with exactly one line, `the agenda EXPIRED 2026-12-18 02:00 — no current agenda`, inserted immediately before the lines of `mark_lines(snap)`: after the last group's last item and after every `⚠ NOT READ —` line, in both worlds |
| 10 | NEEDS YOU, agenda current | row 2 | NEEDS YOU's lines equal what master prints |
| 11 | The page's NEEDS YOU SHOWS it, by the build clock | `needs_html(snap, now)` with `now` after the end, `at` before, in three worlds: no item (none), one open ask (items), a source not read (not-read) | in each, the section's text with EVERY tag removed (a `title="…"` attribute goes with its tag) contains `the agenda EXPIRED 2026-12-18 02:00 — no current agenda`; with `now` before the end it does not. In the none world, ALSO: the quiet paragraph's `title` attribute (on master `heads[0]` of `needs_lines`, `scripts/goal-tree.py:4764`) contains the same clause |
| 12 | Absent, none, malformed agendas | each `snap_agenda` kind but `ok` | `agenda_note` None; headings as on master |
| 13 | The page mark stays | any agenda kind | the section still starts `<section class="agenda` |
| 14 | The text render follows its clock | `render_text(snap, at)` with row 1's snapshot and `at = "2026-12-18 03:00"` | the AGENDA line is the expired form |

- [ ] **Step 1:** Add cases 1 to 14 (every row of the table). Rows 1 and 2 are ONE case driving one agenda at two clocks.
      Restate the three existing cases that assert master's heading exactly, and no others; each keeps every other
      assertion as it is:
      - `scripts/goal-tree.py:12615-12620` (`agenda_lines groups by when …`): the call becomes
        `agenda_lines({...}, now="2026-11-04 10:00")` (an explicit `now`, so no `at` is added to the snapshot and no
        other line moves); `_txt[0]` becomes
        `AGENDA — the current plan, set 2026-11-04 09:00 · until 2026-12-25 02:00 · until the reset`.
      - `:12729` (`owner 11-05 14:37: the agenda heading …`): `_a509` is a hand-built record with no `until`, so it
        reads the undeclared form. The h2 assertion is unchanged; the meta assertion becomes
        `<p class="meta">the current plan · set 2026-11-04 09:00 (23 h 15 m before this snapshot) · w · end NOT DECLARED</p>`.
        This pins the undeclared form's h2 (`Agenda`, as on master) and meta line.
      - `:13401` (`main records an agenda, ticks it, and --print shows it …`): the `AG` fixture (`:12131`) carries
        `until: 2026-12-25 02:00` (Task 1) and the snapshot is taken at `2026-11-04 12:02`, so the substring becomes
        `AGENDA — the current plan, set 2026-11-04 12:00 · until 2026-12-25 02:00 · until the reset`.
- [ ] **Step 2:** Run the self-test. Expected: the new cases FAIL.
- [ ] **Step 3:** Implement `agenda_expiry`, `agenda_note` and `agenda_heading`; thread `now` through
      `_agenda_body_lines` and `agenda_lines` (resolved once at the top), and pass `render_text`'s `at`.
      `agenda_html` resolves its own `now` first and calls `agenda_heading` for its h2 and meta line. `needs_html`
      passes its `now` to `needs_lines` (on master it does not) and draws the clause as visible text in all three
      states, as P2 says.
- [ ] **Step 4:** Run the self-test, then `python3 scripts/check-page-types.py --self-test` and
      `python3 scripts/check-stalled-work.py --self-test` (both read agenda output). Expected: rc 0 each.
- [ ] **Step 5:** The standard footer. [COORDINATOR], in slice A's branch BEFORE its pull request is opened:
      tick backlog #997 `done` and append the growth row (the tick rides in the pull request it describes; Task 3
      runs only after the merge and edits no tracked file).

| Edit | Case that must go red |
|---|---|
| `agenda_expiry` compares with `>` in place of `>=` | row 3 |
| `agenda_expiry` returns `current` when `now` is unreadable | row 6 |
| `agenda_expiry` returns `expired` when `until` is absent | row 4 |
| `_agenda_body_lines` ignores its `now` and reads `snap.get("at")` | row 5 (the text half: `at` before, `now` after) |
| `agenda_html` passes `snap.get("at")` to `agenda_heading` in place of its resolved `now` | row 5 (the page half) and row 1 (its `at` is before the end) |
| `render_text` calls `agenda_lines(snap)` without its `at` | row 14 |
| `needs_lines` drops `agenda_note` when no item waits | row 8 |
| `needs_lines` drops the clause line when items wait | row 9 |
| `needs_html` puts the clause only in the none state's `title` attribute | row 11 (the none world) |
| `needs_html` omits the clause element when items wait | row 11 (the items world) |
| `needs_html` calls `needs_lines(snap)` without its `now` | row 11 (the none world's `title` half: `needs_lines` then judges by `at`, before the end, or by no clock, so its first line has no clause; the visible text, drawn by `needs_html` with its own `now`, cannot see this edit) |

### Task 3: Re-record the live agenda with its end — [COORDINATOR], after slice A merges

**Files:** none tracked. Runs in the main checkout. (Backlog #997's tick is NOT here: it rode in slice A's pull
request, Task 2 Step 5, because a merged pull request cannot take an edit.)

**Interfaces:**
- Consumes: `--record-agenda` with `until:` (Task 1).
- Produces: nothing a later task reads.

- [ ] **Step 1:** Write the current agenda file with `until:` set to the next weekly reset and record it.
- [ ] **Step 2:** `python3 scripts/goal-tree.py --snapshot --print`. Expected: the AGENDA heading is the current
      form and shows `until`. Quote the line in the session's closing table.

---

# Slice B — an owner stop cannot fire without an open ask (backlog #998)

### Task 4: `check-inventory` names the ask its stop needs

**Files:**
- Modify: `scripts/check-inventory.py` — `OWNER_STOP`; the ONE stop print before `return 3` (`:880`); the
  docstring's exit-code paragraph.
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
| 4 | (dropped in round 1: rc 1 and rc 2 return before the stop site, `:854-864`, so a case there passed whatever the ask line did) | — | — |
| 5 | The declaration and the print agree | `OWNER_STOP` | `OWNER_STOP["rc"] == 3`, `OWNER_STOP["step"] in CHECKPOINT_STEPS`, and row 1's line contains `OWNER_STOP["ask"]` |
| 6 | `--render` keeps stdout clean | row 1 with `--render` | the ask line is on stderr, with the other status lines |

- [ ] **Step 1:** Add cases 1 to 6. **Step 2:** self-test, new cases FAIL. **Step 3:** implement.
      **Step 4:** self-test rc 0; update the docstring's case count. **Step 5:** the standard footer.

| Edit | Case that must go red |
|---|---|
| the one stop site drops the `Its ask:` line | rows 1 and 2 (one site, so one edit) |
| the line is printed at the top of `if fired:`, before the answered check | row 3 (fired and answered) |
| the line prints a literal slug, not `OWNER_STOP["ask"]`, and the constant changes | row 5 |

### Task 5: The guard — a fired stop with no open ask fails

**Files:**
- Create: `scripts/check-owner-stop.py`, `scripts/mutations/check-owner-stop.json`.
- Modify: `scripts/mutations/expected_mutations.py` (a new pin); `scripts/check-selftest-counts.py`'s
  `POPULATION` (`:144`) when the new docstring declares a case count. NOT `scripts/check-guard-coverage.py`: it
  classifies the guards of the Postgres schema, enumerated from `pg_catalog` (its docstring, `:2` and `:18`), and
  has no table for a script guard. The ratchet that applies is `check-ratchet-contract.py` (Step 5).

**Interfaces:**
- Consumes: `OWNER_STOP` (Task 4); `check-ask-store.py`'s `read_asks`, `read_answered_asks`, `ASKS_REL`.
- Produces: `STOPS`, `ask_fits`, `judge`, and the exit codes of *Interfaces*.

**FAILS IF:** a synthetic owner stop (a fixture script that exits its declared `rc`) with no open ask whose name
fits exits 0 from the guard.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | **The row's acceptance** | stop fired, `docs/asks/` holds only `.gitkeep` | exit 1; the line names the script, the step and `docs/asks/<YYYY-MM-DD>-<slug>.md` |
| 2 | An open ask satisfies it | the same world plus an open `2026-12-22-<slug>.md`, in the SAME case as row 1 | exit 0; the line names that file |
| 3 | A numeric tail is allowed | open `2026-12-22-<slug>-2.md` | exit 0 |
| 4 | Adjacent names do not fit | open asks named `2026-12-22-<slug>x.md`, `2026-12-22-x-<slug>.md`, `2026-12-22-<other>.md`, `2026-12-22-<slug>-b.md` (a tail that is not digits) | exit 1 for each (all four are valid ask names, so `read_asks` reports no problem) |
| 5 | Answered is not open | the only fitting ask has `## Answer` | exit 1; the line says the ask IS answered and the gate still stops, so the answer is not recorded where the gate reads it |
| 6 | No stop fired | the script exits 0 | exit 0, `did not fire`; true with and without a fitting ask, and with `docs/asks/` missing (the asks are not read) |
| 7 | The script itself failed | the script exits 1, 2, or a code that is neither 0 nor its declared `rc` | exit 2, `treat this as NOT RUN` |
| 8 | The ask store is unreadable while a stop fired | `docs/asks/` missing; a fitting name that is not UTF-8; an undated `<slug>.md` (`read_asks` reports the name, `scripts/check-ask-store.py:497`); an unrelated malformed name | exit 2 for each; a `read_asks` problem is never read as "no ask" |
| 9 | The declaration is unreadable | a `STOPS` script with no such name, or one missing `rc`, `step` or `ask`, or an `ask` that is not `[a-z0-9]+(-[a-z0-9]+)*`, or one ending in `-<digits>` (`a-2`) | exit 2 |
| 10 | 2 outranks 1 | `stops` holds two entries, IN THIS ORDER: first a stop that fired with no ask (code 1), then an unreadable declaration (code 2) | exit 2, both lines printed |
| 11 | `ask_fits` is anchored at both ends of the slug | `("2026-12-22-a", "a")`, `("2026-12-22-a-b", "a-b")`, `("2026-12-22-a-b-2", "a-b")`, `("2026-12-22-a-12", "a")` True; `("2026-12-22-ab", "a")`, `("2026-12-22-x-a", "a")`, `("a", "a")`, `("2026-12-22-a-b-c", "a-b")`, `("2026-12-22-a-b", "a")` False | as stated |
| 12 | No ask fits two registered slugs | slugs `a` and `a-b`, stems `2026-12-22-a-b` and `2026-12-22-a-b-3` | each fits `a-b` and not `a` (the round-0 shadowing check is not needed once the tail is digits and a slug cannot end in digits) |
| 13 | The live repository | `python3 scripts/check-owner-stop.py` at the task's commit | exit 0 (the checkpoint is answered on master); the line is quoted in the report |

- [ ] **Step 1:** Write the self-test with cases 1 to 12 over temporary worlds; the stop script in a world is a
      three-line fixture that exits a chosen code. **Step 2:** run it, cases FAIL. **Step 3:** implement; `main`
      is a net (an unanticipated exception is exit 2, `INTERNAL ERROR`). **Step 4:** self-test rc 0, then row 13.
- [ ] **Step 5:** `python3 scripts/check-ratchet-contract.py` and `python3 scripts/check-selftest-counts.py`.
      Expected: rc 0 once Task 6 gives the guard its caller; until then the ratchet's missing-caller line is the
      ONLY failure. Then the standard footer.

| Edit | Case that must go red |
|---|---|
| `judge` returns 0 when the stop fired and no stem fits | row 1 |
| `judge` counts answered stems as open | row 5 |
| `ask_fits` uses `in` in place of the anchored match | row 4 |
| `ask_fits` accepts any tail, not digits only | row 4 (`<slug>-b`) and row 11 |
| `judge` returns 0 on a script rc that is neither 0 nor the declared `rc` | row 7 |
| `main` passes `problems=[]` to `judge` (one edit at the call site; dropping only `read_asks`' list would survive, since `read_answered_asks` is `read_asks(want="answered")`, `scripts/check-ask-store.py:475-480`, and returns the same problems) | row 8 (`docs/asks/` missing: no stems and no problems reach `judge`, which returns 1, not 2) |
| `main` reads the asks when no stop fired | row 6 (the missing `docs/asks/` world exits 2) |
| the declaration check accepts a slug ending in `-<digits>` | row 9 |
| the exit is the first stop's code, not the highest | row 10 (its first stop is the code-1 one, so the mutant exits 1) |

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
| 1 | The replay, SYNTHESISED on today's tree | a scratch copy of the task's commit, outside the repository, run by that commit's own scripts: `checkpoint_answer` set to `null` in `docs/marketplace/inventory.json`, and no `docs/asks/*-marketplace-d1-checkpoint*.md`; then, in the SAME run, an open `docs/asks/<today>-marketplace-d1-checkpoint.md` added | first: `check-inventory.py` rc 3, `check-owner-stop.py` rc 1; then rc 3 and rc 0. All four lines quoted in the pull request body, which says the replay is synthesised |
| 2 | Today | the task's commit | rc 0 and rc 0 |
| 3 | The step cannot be softened silently | the two new step bodies | each is the bare command; `check-python-pin.py` and `check-ratchet-contract.py` rc 0 |
| 4 | The spine's budget | `python3 scripts/check-docs.py` | rc 0 with the new row |

- [ ] **Step 1:** Add the steps and rows. **Step 2:** run rows 2 to 4. **Step 3:** run row 1 in a scratch copy
      outside the repository, never in the working tree. Why not a historical tree: no commit on master holds
      `checkpoint_answer: null` (PR #773, `3a52d9c89`, added the key already answered); a tree before it has no
      key, which today's `check-inventory` reads as CANNOT RUN (rc 2), and has no `OWNER_STOP` at all; and the
      slug is new, so no historical ask could fit it. A historical replay would go rc 1 by naming alone. **Step 4:** the standard footer (no manifest in this
      task). [COORDINATOR]: tick backlog #998 `done` and append the growth row in the same pull request.

---

# Slice C — a plan's progress is read from merged subjects (backlog #999)

### Task 7: A plan declares the phrase its merges carry

**Files:**
- Modify: `scripts/gen-work-lines.py` — `LANDS_AS`, `TASKS_FROM`, `parse_plan`.
- Modify: `scripts/begin-plan.py` — `--lands-as`, `--tasks-from`, `render_plan`, the re-arm path that already
  keeps `parent-source:`. The re-arm READS the two lines through `gen-work-lines`' `LANDS_AS` and `TASKS_FROM`,
  imported, not a third copy of the regexes (`begin-plan` keeps its own `_SERVING_LINE`, `:468`; this task does
  not add to that pattern).
- Modify: `scripts/mutations/gen-work-lines.json`, `scripts/mutations/begin-plan.json`,
  `scripts/mutations/expected_mutations.py`.

**Interfaces:**
- Consumes: `SERVING`, `parse_plan`, `render_plan` (on master).
- Produces: `lands_as` and `tasks_from` on a `parse_plan` record; the two flags.

**FAILS IF:** a plan file carrying `<!-- lands-as: explain wave 2 -->` parses with `lands_as` None.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Both are read | a plan with both comment lines | the two values, stripped |
| 2 | Two markers, read apart | ONE case over a fixture holding BOTH `<!-- serving: s-one -->` and `<!-- lands-as: alpha one -->`; then `lands-as` changed to `beta two` alone; then `serving` changed to `s-two` alone | each parse's `lands_as` and `serving` equal their own lines: changing one never moves the other |
| 3 | Absent is None | neither line | both None; every other key equals master's |
| 4 | Empty is None | `<!-- lands-as:  -->` | None, not `""` |
| 5 | Inline text is not a declaration | a step line holding the WHOLE comment inline: `- [ ] mention <!-- lands-as: x --> here` | None (a bare `lands-as: x` without the comment wrapper cannot tell the anchored regex from the unanchored one) |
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
- Modify: `scripts/goal-tree.py` — `tasks_named`, `plan_landed`; `parse_merged_log` and `MERGED_LOG_ARGS`
  extracted from `collect` with no change in behaviour (its existing merged-section cases are the check);
  `open_plans` carries `lands_as` and `tasks_from`; `collect` fills `landed` or `landed_why`; `derive` copies them
  into the snapshot's plans.
- Modify: `scripts/mutations/goal-tree.json`, `scripts/mutations/expected_mutations.py`.

**Interfaces:**
- Consumes: `lands_as`, `tasks_from` (Task 7); `collect`'s `src["merged_rows"]` and `errors["merged"]`;
  `gen-work-lines.TASK_HEAD` for a plan's task ids (⟳ 2026-12-23, r1 fold: the pattern moved there from
  `check-plan-task-order.py`, which now loads it. Loading that script from `goal-tree.py` put it in the shipped
  package's closure, and `check-shipping-sets --map` went red with a gap).
- Produces: `tasks_named`, `plan_landed`, and `landed` / `landed_why` on each snapshot plan.

**FAILS IF:** over the corpus below, `plan_landed("explain wave 2", <the 18 ids>, <the subjects>)` names fewer
than the 12 tasks, or names any task for a subject in the negative set.

The matcher that was run for the P7 measurement. The implementer may restructure it; rows 1 to 8 are the contract.

```python
import re

TASK_LIST = re.compile(r"\bTasks?\s+(\d+[a-z]?(?:\s*(?:,|/|and|&|-|\u2013)\s*\d+[a-z]?)*)")
TASK_ID = re.compile(r"\d+[a-z]?")
RANGE = re.compile(r"(\d+)\s*[-\u2013]\s*(\d+)(?![a-z])")
MAX_SPAN = 20


def tasks_named(subject, phrase):
    if phrase.casefold() not in subject.casefold():
        return []
    ids = []
    for m in TASK_LIST.finditer(subject):
        text = m.group(1)
        for r in RANGE.finditer(m.group(1)):
            lo, hi = int(r.group(1)), int(r.group(2))
            # a range that is not ascending, or wider than MAX_SPAN, names NOTHING (not its endpoints)
            span = ", ".join(str(i) for i in range(lo, hi + 1)) if lo < hi <= lo + MAX_SPAN else ""
            text = text.replace(r.group(0), span, 1)
        for t in TASK_ID.findall(text):
            if t not in ids:
                ids.append(t)
    return ids


assert tasks_named("Explain wave 2 Task 5b: status vocabulary moves (#779)", "explain wave 2") == ["5b"]
assert tasks_named("Land 12-10: page types (explain wave 2 Tasks 3 and 4) (#731)", "explain wave 2") == ["3", "4"]
assert tasks_named("Explain wave 1 S5 (plan Task 6): one page (#700)", "explain wave 2") == []
assert tasks_named("Explain wave-2 plan amendment: Tasks 5b/5c unblock Task 6 (#778)", "explain wave 2") == []
assert tasks_named("Explain wave 2 Task 12: one strict reader (#789)", "explain wave 2") == ["12"]
assert tasks_named("Explain wave 2 (Tasks 13-15): x", "explain wave 2") == ["13", "14", "15"]
assert tasks_named("Explain wave 2 Tasks 1\u20132: x", "explain wave 2") == ["1", "2"]
assert tasks_named("Explain wave 2 Tasks 5b-5c: x", "explain wave 2") == ["5b", "5c"]
assert tasks_named("Explain wave 2 Tasks 1-30: x", "explain wave 2") == []
assert tasks_named("Explain wave 2 Tasks 9-3: x", "explain wave 2") == []
assert tasks_named("Explain wave 2 Tasks 2, 9-3: x", "explain wave 2") == ["2"]
assert tasks_named("Explain wave 2 Task 5 and backlog #811 Task 9", "explain wave 2") == ["5", "9"]  # the BOUND
```

⟳ 2026-12-24, r2 fold (CX2-2): the shipped grammar is narrower than this block. A singular `Task` names ONE id; only
`Tasks` opens a list or a range; a date such as `2026-12-23` names nothing under either word. Every assertion above
still holds. Over the 1,992 subjects of `origin/master` the ids named are the same under both.

⟳ 2026-12-24, backlog #1036: the shipped reader no longer rewrites the subject. `TASK_WORD` finds `Task` or `Tasks`, and
`_ids_at` reads what follows once, left to right (`docs/reviews/architecture-review-2026-12-24-plan-landed.md`). An id is
a whole word of at most four digits, an accent being part of the word, so `Task 3rd` names nothing. A range names nothing
in two cases. Its high end cannot be read (too many digits, glued to more letters, or the start of a date): the list
ends there and the ids before it stay, so `Tasks 12-9B` names nothing and `Tasks 2, 1-12026` names 2. Or it is readable
but not ascending, or too wide: the list goes on, so `Tasks 9-3, 5` names 5, as before. Every assertion above still holds,
and so does the count over those 1,992 subjects.

**The corpus** is an INDEPENDENT literal in the self-test, copied from `git log origin/master` and not computed by
the code under test: the 13 subjects that carry the phrase, of which 11 name tasks (PR #731, PR #776, PR #779,
PR #780, PR #782 through PR #787, PR #789) and 2 name none (PR #677, PR #727), and this negative set, each adjacent
to a positive:

| Negative subject | Adjacent to | Why it must name nothing |
|---|---|---|
| `Explain wave 1 S5 (plan Task 6): …` | wave 2 Task 6 | another plan's phrase |
| `Explain wave-2 plan amendment: Tasks 5b/5c unblock Task 6 … (#778)` | wave 2 Tasks 5b, 5c, 6 | hyphenated phrase; lands no task |
| `CI capacity gate S1 Task 9 (backlog #811): …` | wave 2 Task 9 | no phrase |
| `Backlog #811 Task 13: …` | wave 2 Task 1 | no phrase; and `13` is not `1` |
| `Plans: explain wave 2 (converged r3) and comprehensibility suite (r4 cap, …) (#727)` and `Explain wave 2 spec (backlog page): … (backlog #762) (#677)` (real) | any | phrase, no task (and `backlog #762` is not a task) |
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
| 8 | Lists and ranges | `Tasks 3 and 4`, `Tasks 5b/5c`, `Tasks 1, 2 and 3`, `Task 7 (Cut E)`, `Tasks 13-15`, `Tasks 1–2` (en dash), `Tasks 5b-5c`, `Tasks 1-30` (wider than `MAX_SPAN`), `Tasks 9-3` (descending), `Tasks 2, 9-3` | `[3,4]`, `[5b,5c]`, `[1,2,3]`, `[7]`, `[13,14,15]`, `[1,2]`, `[5b,5c]`, `[]`, `[]`, `[2]` (ranges appear in other plans' subjects: `Marketplace slice E (Tasks 13-15)`, `Goal node tree S4 (Tasks 17–21)`) |
| 9 | `tasks-from` is read from the plan's own checkout | a private plan pointing at a committed plan | ids are that file's headings; the phrase is that file's `lands-as`, and a phrase on the private file is ignored with a note |
| 10 | `tasks-from` cannot be read | the file is gone; the path resolves outside the checkout (a symlink) | `landed_why` names the path; no `landed` key |
| 11 | Declared phrase, no task headings | `lands-as` on a file with no `### Task N:` | `landed_why`: `no task headings` |
| 12 | The merged log was not read | `errors["merged"]` set | `landed_why` starts `merged log NOT READ`; never an empty `named` |
| 13 | Not declared | no `lands-as` anywhere | neither key on the plan |
| 14 | The oldest naming merge is kept | two subjects naming Task 5, listed NEWEST FIRST as `collect` emits them: PR 790, then PR 776 | `named` holds `["5", 776]` once |
| 15 | Null cells | a merged row whose subject is empty | skipped; no exception |
| 16 | The stated BOUND, pinned | `Explain wave 2 Task 5 and backlog #811 Task 9`, plan ids include `9` | `named` holds `9`: a subject that carries the phrase and another plan's `Task N` over-claims. The case's name says it pins a bound, not a goal; PR #731 mixes two plans in one subject and escaped only because the other was written `S3` |
| 17 | The extraction moved nothing | `parse_merged_log` over a fixed three-line log | the three values equal what `collect`'s inline code gave for the same text (copied as a literal) |

- [ ] **Step 1:** Extract the fenced block above to a file and run it. Expected: no output, rc 0.
- [ ] **Step 2:** Add cases 1 to 17 (every row of the table). **Step 3:** self-test, new cases FAIL. **Step 4:** implement.
- [ ] **Step 5:** self-test rc 0, then the standard footer.

| Edit | Case that must go red |
|---|---|
| `tasks_named` stops requiring the phrase | row 5 |
| `TASK_ID` reads digits only | row 6 (the `5b` half) |
| ranges are not expanded | row 8 (`Tasks 13-15`) |
| a range that cannot be expanded names its two endpoints | row 8 (`Tasks 1-30` gives `[1,30]`, not `[]`) |
| `plan_landed` puts an id that is not a task id under `named` | row 7 |
| `collect` returns an empty `landed` when the merged log is unread | row 12 |
| `plan_landed` keeps the newest naming merge (the first seen in `merged_rows`) | row 14 (790 is first, so the mutant gives `["5", 790]`) |
| the `tasks-from` read skips the stays-under-the-checkout test | row 10 |

### Task 9: The plans block prints it, with the hand count labelled

**Files:**
- Modify: `scripts/goal-tree.py` — `landed_text`, `landed_task_lines`; the `PLANS NOT TICKED CLOSED` block of the
  text render and its page twin; `changes()`; the `--landed` flag in `main` (runs `MERGED_LOG_ARGS`, no fetch).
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
| 8 | `--landed` | `python3 scripts/goal-tree.py --landed <a fixture plan>` with an injected merged log | prints the path, row 1's clause, then one line per task, then the labelled hand count, rc 0; rc 2 and `treat this as NOT RUN` when the log or the file is unreadable |
| 9 | The label uses the one constant | the hand count clause | built from `NOT_VERIFIED` |
| 10 | Per task | row 1's `landed`, the 18 ids | 18 lines in heading order; `Task 3 — named by PR #731`, `Task 1 — not named`; two plans with different results in ONE case give different lines |

- [ ] **Step 1:** cases 1 to 10 (every row of the table). **Step 2:** self-test FAILS on them. **Step 3:** implement; add the one comment
      line to the wave-2 plan. **Step 4:** self-test rc 0.
- [ ] **Step 5:** Evidence, against the real tree, quoted in the pull request body:
      `python3 scripts/goal-tree.py --landed docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`.
      Expected: at least `12 of 18`, with `Task 3 — named by PR #731` and `Task 4 — named by PR #731`. The number
      may be higher than 12 by the time this runs; a number lower than 12 is a failure. This is the row's
      acceptance witness for the committed plan; the goal tree's plans block shows the clause only for a
      `.claude/plans/` plan that declares a phrase or a `tasks-from:` (see Bounds).
- [ ] **Step 6:** `python3 scripts/check-anchors.py`, `python3 scripts/check-docs.py` (a plan file changed), then
      the standard footer. (Backlog #999's tick comes after Task 11, in the same pull request.)

| Edit | Case that must go red |
|---|---|
| the plans block prints the bare `a/b` | row 1 (the label half) |
| `landed_text` prints `0 of N` for `landed_why` | row 4 |
| `landed_task_lines` marks every task `not named` | row 10 |
| the page's plan row omits the clause | row 5 |
| `changes()` compares the hand count for the new line | row 7 |
| `--landed` exits 0 on an unread merged log | row 8 |

### Task 10: `check-plan-progress --status` shows the derived line under its hand count

**Files:**
- Modify: `scripts/check-plan-progress.py` — `run_status` only (`:587`); `--decide` is not touched.
- Modify: `scripts/mutations/check-plan-progress.json`, `scripts/mutations/expected_mutations.py`.

**Interfaces:**
- Consumes: `goal-tree.py --landed` (Task 9); `gen-work-lines.parse_plan`'s `lands_as` / `tasks_from` (Task 7).
- Produces: one more `--status` line, after the first: `tasks: <landed_text> — the steps count above is
  hand-ticked, NOT VERIFIED`. `run_status` takes an injectable `landed` callable for its cases.
- Moves: master's `next: …` line (`scripts/check-plan-progress.py:600-601`) becomes line 3. No reader keys on its
  position: `grep -rn "next: " scripts .claude/hooks` finds only the `print` itself.

**FAILS IF:** `--status` on a declared plan whose merges name 12 tasks prints no `tasks named in merged subjects`
line, or its first line differs from master's for the same plan.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | The derived line follows | a sentinel naming a declared fixture plan, 0 of 52 ticked, `landed` returning the 12-of-18 clause | line 1 is byte-identical to master's (`<plan>: 0/52 steps ticked, 52 remaining`); line 2 is `tasks: tasks named in merged subjects 12 of 18 (…) — the steps count above is hand-ticked, NOT VERIFIED` |
| 2 | The parsed contract holds | row 1's output, and the same with a `paused:` sentinel | `backfill-work-lines`' `_PRIMARY["status"]` reads the same plan, done and total from it as from master's output, and `paused` is True in the second |
| 3 | Not declared | a plan with no `lands-as` and no `tasks-from` | line 2 is `tasks: tasks landed NOT DECLARED — …` |
| 4 | Cannot read | `landed` exits 2, or exceeds its 30 s bound | line 2 is `tasks: tasks landed NOT READ (…) — treat this line as NOT RUN`; never `0 of`; the rc of `--status` is unchanged |
| 5 | No plan | no sentinel | output equals master's (`no plan is being executed …`) |

- [ ] **Step 1:** cases 1 to 5. **Step 2:** self-test FAILS on them. **Step 3:** implement. **Step 4:** self-test
      rc 0, then `python3 scripts/backfill-work-lines.py --self-test` rc 0. **Step 5:** the standard footer.

| Edit | Case that must go red |
|---|---|
| the derived line is not printed | row 1 |
| the derived line is printed BEFORE the first line | row 1 (its line 1 is the derived line, not master's first line; row 2 cannot see it, because `_PRIMARY["status"]` is `re.M` and finds the original line on line 2, `scripts/backfill-work-lines.py:788`) |
| an unreadable result prints the NOT DECLARED form | row 4 |

### Task 11: Declare the phrase on the committed plans still open — [COORDINATOR], in slice C's branch

**Files:** `docs/superpowers/plans/*.md` — one `<!-- lands-as: … -->` line each, where one phrase fits; nothing
else in them.

**Interfaces:**
- Consumes: `goal-tree.py --landed` (Task 9).
- Produces: nothing a later task reads.

**FAILS IF:** a committed plan that is still open and whose tasks are named by merged subjects under one literal
phrase of two words or more is left without `lands-as:` and without a line in the pull request's table saying why.

- [ ] **Step 1:** List the committed plans under `docs/superpowers/plans/` with at least one unticked step
      (`gen-work-lines.parse_plan`'s `total > ticked`). Record the count and the command in the pull request body.
- [ ] **Step 2:** For each, read the merged subjects that name its tasks FROM THE CORPUS `--landed` READS — the
      newest `MERGED_DEPTH` (500) subjects of `origin/master`, not `--first-parent`, kept only when they end in
      `(#N)` (`SUBJECT_PR_RE`): `git log origin/master -n500 --format=%s | grep -E '\(#[0-9]+\)\s*$' | grep -E
      '\bTasks? [0-9]'`, then by eye against the plan's title and headings. If ONE literal phrase of two words or
      more is in every such subject that names its tasks and in no such subject of another plan that names a task,
      add the `lands-as:` line and run `--landed` on the plan. Keep the line only if `--landed` names at least one
      task; a phrase that names zero at runtime (its subjects are older than the newest 500, or lack `(#N)`) is
      removed, and the plan is NOT DECLARED with that reason in Step 3's table. Otherwise leave it undeclared.
- [ ] **Step 3:** In the pull request body, a table with one row per plan from Step 1: the plan, the phrase or
      `NOT DECLARED`, the `--landed` clause or why no phrase fits (for example, `Marketplace slice F Task 20` and
      `Marketplace Task 16` share only the one word `marketplace`, which row 7 of Task 7 refuses).
- [ ] **Step 4:** `python3 scripts/check-docs.py`, `python3 scripts/check-anchors.py`. Then tick backlog #999
      `done` and append the growth row, in the same pull request.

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
- Slice C. Evidence: Task 8 row 1 green and red under its manifest; Task 9 step 5's per-task output for the
  committed wave-2 plan (the row's acceptance is witnessed there and under `--status`, Task 10 row 1, not on the
  goal tree's plans block, which lists `.claude/plans/` files only); Task 11's table.

## Bounds this plan does not close

- **Slice A.** An agenda recorded before slice A reads `end NOT DECLARED` until Task 3 re-records it. `until` is
  the owner's local wall time with no zone; a snapshot read in another zone is judged against the wrong clock.
  A wrong `until` (a typo a week out) is believed; one already past when it is recorded is recorded with a warning.
  Nothing records a new agenda when one expires. The PAGE judges expiry once, when it is built: opened after the
  end, a page built before it still shows the agenda as current and NEEDS YOU as "nothing" until it is rebuilt
  (Refresh or `/goal-tree`), so its agenda line says "current as of <minute>, not judged since". The page's NEEDS YOU
  reads the live snapshot and its agenda section the newest logged one, so after an incomplete live run the two can
  disagree (older than this slice). The `/agenda` command's script lives outside the repository and rewrites the
  heading, so it prints no EXPIRED until the owner changes it.
- **Slice B.** The guard knows the stops in `STOPS` and no others: a new gate that stops for the owner and is not
  registered is invisible to it, and nothing scans `ci.yml` for an rc rewritten to a warning. `check-merge-ready`'s
  HOLD is not registered (P6). The guard checks that an open ask with the right NAME exists, not that its text is
  about the stop. It reads the working directory's `docs/asks/`, so an untracked ask satisfies it locally and not
  in CI. An ask answered in one commit while the gate's own record is updated in a later one is red in between;
  that is intended.
- **Slice C.** A subject NAMING a task is not proof the task is complete: an amendment or a partial landing that
  spells the phrase exactly would be counted (PR #778 escapes only by its hyphen). A merge whose subject omits the
  phrase or the word `Task` is not seen: Tasks 1 and 2 of the wave-2 plan read as not named today, and whether
  they landed is not established by this plan. A task named by a merge that was later reverted still counts, through
  the original merge; only git's own `Revert "` form is recognised, and it names nothing. A subject that carries the phrase and ANOTHER plan's `Task N`
  credits that number to this plan (Task 8 row 16). A range that is not ascending, or wider than 20, (`Tasks 9-3`, `Tasks 1-30`) names nothing and is not reported; none of the 15 ranges in the whole of `git log origin/master --format=%s` is either (`grep -oE '\bTasks? [0-9]+[a-z]? ?[-–] ?[0-9]+[a-z]?'`). Only `Tasks` opens a list, joined by
  commas, `and`, `/`, `&`, `+` or a dash; a singular `Task` names one id, so `Task 5 and 6` names 5 alone. `Tasks 3 to 5`
  names 3 alone, and a count that ends a `Tasks` list is read as a task (`Tasks 1, 2 and 3 fixes` names 3 too). A date
  written year first (`2026-12-23`, `2026/12/23`) names nothing and ends the list; any other date is read as numbers, so `Tasks 12-23` is a range. The list also ends at a
  second dash (`Tasks 1-3-5` names 1 to 3) and at a number that cannot be read: glued to more letters, longer than four digits, or a date. A range whose high end cannot be read names nothing (⟳ backlog #1036). Only the newest 500 subjects of `origin/master` are read
  (`MERGED_DEPTH`; the clause says so once the log is that long, and an older merge is not seen), and only those ending in a pull-request number; the read is not `--first-parent`, so a future
  non-squash merge would bring its branch's commits in (none in the newest 500 today; the newest merge commit is
  from 2026-07-30). `--landed` reads the local `origin/master` without fetching, so it is as old as the last
  fetch. The goal tree's plans block lists `.claude/plans/` files only, so a committed plan reaches it only
  through a private plan's `tasks-from:`; no task arms one. Two plans' merges are refused as indistinguishable only when one
  declared phrase contains the other: a longer phrase that no plan file declares, two phrases that overlap in part,
  and two plans declaring the same phrase are not caught. Both plan directories are searched with their subdirectories,
  except one that cannot be listed or that a symlink stands for: a plan there is not asked. A marker inside a multi-line HTML comment is still read, and
  an unclosed code fence hides the markers after it. The shallow-clone refusal covers the plans only; the other merged
  facts on the goal tree are read from a short log as before. The timeline prints one "which tasks, or why, changed"
  line per declaring plan when the log first reaches 500 commits. Plans Task 11 could not give one phrase read NOT
  DECLARED, by name in its table. `check-plan-progress.py --decide` (the Stop hook) is unchanged.

## Later slices — named, not planned

| Work | Why not here |
|---|---|
| The third `--done-when` form: a ledger entry finished when a plan's task is named by a merge (the 12-18 plan's P3) | consumes `plan_landed`; changes the ledger evaluator, a separate review |
| A scan of `ci.yml` for any step that turns a non-zero rc into a warning without a registered stop | a class guard over workflow text, with its own false-positive corpus |
