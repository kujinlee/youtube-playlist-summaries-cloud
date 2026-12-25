Reviewed head: ba5dfde22ed24c17479e563b1fedb8025910d8bf

# build-997 (agenda expiry) — round 1 — Claude half

Range: `origin/master...HEAD` (`7959cdaf4` Task 1, `ba5dfde22` Task 2). Every experiment ran on a scratch copy with a
temporary HOME. Everything below was RUN unless it is marked READ. Line numbers are the branch's `scripts/goal-tree.py`
unless another file is named.

The fixture used throughout: `window: w`, `until: 2026-12-18 02:00`, set `2026-12-17 20:00`, one step under `## Today`.

## Findings

### CL-1 — MAJOR — `/agenda` still shows an expired agenda as an ordinary one

- **Where:** `~/.claude/scripts/agenda.sh`, the awk rule `/^AGENDA/` (run by `~/.claude/commands/agenda.md`). It is
  outside this repository; it parses the heading this branch rewrites (`agenda_heading`, line 4514).
- **Input:** `agenda_lines(snapshot, "2026-12-18 03:00")`, one hour past the end, piped through the script's own awk.
- **Observed:** `AGENDA (set 2026-12-17 20:00)`, then the steps. The rule keeps only the `set <at>` match, so `EXPIRED`
  and `no current agenda` are dropped. An undeclared end prints the identical line, so `end NOT DECLARED` is lost too.
  A malformed one prints `AGENDA ()`. Nothing else in its output says it: the script never prints
  the NEEDS YOU block.
- **Expected:** the command that exists to show the agenda says it expired (the brief names this surface; claim "none
  ever reads as current and healthy").
- **Fix:** replace that rule with `/^AGENDA/{on=1; print; next}`. RUN on the same input: it prints
  `AGENDA — EXPIRED 2026-12-18 02:00 — no current agenda (set 2026-12-17 20:00 · w)`. The coordinator must make this
  edit, since no PR can carry it; until then the plan's Bounds should name the surface. Neither the plan nor the
  branch mentions it.

### CL-2 — MAJOR — the clock can be dropped at three call sites and all 1010 cases still pass

- **Where:** `render_text` (its `needs_lines(snap, at)`), `render_page` line 5734 (`needs_html(..., built)`), `main`
  line 6229 (`render_text(shown, now, ...)`).
- **Input and observed:** each edit applied alone, whole self-test run, then the output rendered at `2026-12-18 03:00`
  (for the third edit I called `render_text(snap, None)`, the call it makes, not `main` itself):

| Edit | Self-test | What the reader then sees |
|---|---|---|
| `needs_lines(snap, at)` → `needs_lines(snap)` | 1010/1010 | text: `NEEDS YOU — nothing waits on you …` over `AGENDA — EXPIRED …` |
| `needs_html(…, built)` → `needs_html(…)` | 1010/1010 | page: `Needs you — nothing` over the EXPIRED meta line |
| `main`: `render_text(shown, now, …)` → `render_text(shown, None, …)` | 1010/1010 | `--print`: `AGENDA — the current plan, set … · until 2026-12-18 02:00`, and `nothing waits on you` |

- **Why:** the NEEDS YOU cases call `needs_lines` / `needs_html` directly, and the `--print` case (plan row 14) stops at
  `render_text` and reads only its AGENDA line. The third edit restores the exact defect backlog #997 was filed for.
- **Also false as written:** the `scripts/sweep-growth.jsonl` row says the 12 Task 2 mutations guard the expiry "in the
  text, the page, --print and NEEDS YOU"; NEEDS YOU is guarded in its own functions, not where they are called.
- **Expected:** each edit turns a case red.
- **Fix:** three cases, one snapshot read at two clocks (before and after the end): the NEEDS YOU line of
  `render_text`, the `needs` section of `render_page`, and `main(["--print"])` with a fixed clock over a logged
  snapshot. One mutation each, with the edits above, and the growth row re-priced.

### CL-3 — LOW — a page built before the end and opened after it says "the current plan", and the plan does not state it

- **Where:** `agenda_html` (5335) and `needs_html` (5180), judged at build time.
- **Input:** `render_page([snap], "2026-12-18 01:59")`, the HTML then read at any later time.
- **Observed:** `the current plan · set … · until 2026-12-18 02:00 · w` and `Needs you — nothing`. The end is printed,
  so a reader can work it out, but nothing on the page does it.
- **Expected:** the plan's Bounds for slice A list what is not closed; this is missing from them.
- **Fix:** add the sentence to the Bounds and to `agenda_html`'s docstring. A client-side check is not needed for this
  slice.

### CL-4 — LOW — an agenda whose end is already past is recorded without a word

- **Where:** `record_agenda` (3987) / `main`'s `--record-agenda`.
- **Input:** `until: 2025-12-25 02:00` (last year typed), recorded at `2026-12-23 20:00`.
- **Observed:** `agenda recorded at 2026-12-23 20:00 (1 step(s)) -> .claude/agenda-log.jsonl`. The next render says
  EXPIRED, so it is visible later, but by then it has replaced the agenda that was current.
- **Expected:** the recorder knows both times; it says so, or refuses. The plan's bound covers only a typo into the
  future ("a week out").
- **Fix:** refuse when `until` is not after the recording minute, or append `⚠ already past its end` to the message.

### CL-5 — LOW — NEEDS YOU and the agenda section can read different snapshots

- **Where:** `render_page` 5734 and 5736: NEEDS YOU takes `live or newest`, the agenda takes `newest`.
- **Input:** newest = the expired fixture; `live` incomplete (`cannot` non-empty) with a malformed agenda log; built at
  `2026-12-18 03:00`.
- **Observed:** `Needs you — nothing` above `EXPIRED 2026-12-18 02:00 — no current agenda`.
- **Expected:** the two sections agree about the agenda shown. It needs an incomplete run and a changed or broken
  agenda log together, so it is rare.
- **Fix:** hand `needs_html` the note computed from the snapshot whose agenda is drawn, or state the bound.

### CL-6 — LOW — the page's warning style on the expired line is unguarded

- **Where:** `agenda_html`, `<p class="meta{" warn" if gone else ""}">`.
- **Observed:** with the ` warn` removed, 1010/1010 pass. The words still say EXPIRED. (Removing ` expired` from the
  section's class does go red, in two cases.)
- **Fix:** assert `meta warn` in the existing text-and-page case.

## The extra question: the `backlog #862 Phase 6` clock case

**This branch does not change that case's timing.** The case (`_cases_862_p6`, 10755) sets a 1.0 s real-time budget and
runs real `git` calls inside it, so a loaded machine can exceed it. A comparison of every top-level function's syntax
tree against `origin/master` shows neither `_cases_862_p6`, `collect` nor any ask-pass function changed. The added
cases are pure string work with no thread or process left behind. They do run BEFORE it (`_cases_862_p6` is called at
15482), which delays its start and takes nothing from its budget, whose clock starts with the pass. It passed in every
full run here whose failures I read. The flake is pre-existing and load-driven; if fixed, that is its own row.

## Held

- **Boundaries:** expired at the exact minute and at `02:00:30`, current one second before; year end (`2026-12-31
  23:59:59` current, `2027-01-01 00:00` expired). A clock before the start reads current; an end before the start reads
  EXPIRED. Time zone is a stated bound, and so an ambiguous DST hour can be an hour off (READ).
- **Unreadable clock:** `None`, empty, `0`, `T`-separated, fractional seconds and an offset all give `expiry NOT READ`
  with the value named; none crashes or reads as current.
- **`until:` grammar:** 24:00, 29 February of a common year, full-width and Arabic digits, an indented line, `Until:`
  and an empty value are refused by line; CRLF and a trailing space are accepted.
- **Old and hand-edited stores:** no `until` reads `end NOT DECLARED`; `null`, `true`, `[]`, `{}`, `""` and `12` are
  refused with the record's line number; an unknown field is kept and harmless.
- **NEEDS YOU:** the clause is said once, is not counted as a decision, and hides no item or NOT READ line. For an
  unread clock or an undeclared or malformed agenda it stays quiet, as the plan says; the agenda block says it.
- **Injection:** `window` is escaped on the page in both forms; a window that imitates `set … · until …` does not move
  the age or the end. `until` cannot carry markup.
- **Mutations:** all 19 new ones and the re-bound escaping one die, each with exactly one failing case matching its
  `expect`. `check-plan-code.py --anchors .` passes (122 manifests, 9861 entries).
- **Suites:** goal-tree 1010/1010; check-page-types 81/81.
- **Plan Tasks 1 and 2:** headings and rules match, apart from the declared deviation (a clock may carry seconds). No
  living instruction outside plans, reviews and logs shows the old agenda grammar.

## Not established

- `check-stalled-work.py --self-test`: 348 passed, 1 FAILED (`R2-2: 64 branches …`, a 3 s real-time deadline). The
  script is byte-identical to `origin/master` and the machine's load average was above 200 minutes later, so I read it
  as load, but I did not get a clean run or run it on master.
- `check-selftest-counts.py` did not finish inside the 260 s limit: treat as NOT RUN.
- The full mutation sweep was not run (out of scope by instruction).

VERDICT: NOT CONVERGED
