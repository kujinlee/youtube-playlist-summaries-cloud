Reviewed head: f3e8df26fa6912071eb1b580aaed0785f5488a52

# Plan review r1 (Claude half) — backlog #969, `docs/superpowers/plans/2026-12-17-goal-tree-timeline.md`

Subject: the plan at `f3e8df26f` against backlog row 969 (read whole) and `scripts/goal-tree.py` at the same commit.

## What was run and verified

- **Every `# RUN:` block, re-run independently.** The 4 impl blocks and 4 case blocks were extracted from the plan
  and executed against the worktree's `scripts/goal-tree.py`, with Task 1 Step 4's replacement applied to an
  in-memory copy (its "replace" text occurs exactly once). **19 of 19 cases pass**, 8.1b under `node`. This
  confirms the plan's self-review figure.
- **Claims table, checked against the code:** `WHEN_RE = re.compile(r"^## (\S.*)$")` (`goal-tree.py:3201`);
  `parse_agenda` stores `m.group(1).strip()` as `when`; `agenda_step_items` emits `("when", when)` unchanged;
  `agenda_html` joins it in `<pre class="tree">` right after `<h3>All steps</h3>`; the "Earlier agendas" fold uses
  `<pre class="tree">` per agenda; `agendas()` appends only `rec["step"]` to `ticked`; `render_page` calls
  `agenda_html(newest, built if judge is None else judge)`; `collect` reads `git log origin/master -n{MERGED_DEPTH}`
  (500) with `--date=format-local:{MINUTE_FMT}`; the pin is `"scripts/goal-tree.py": 832`; the docstring says
  852 cases. All TRUE.
- **Record shapes (keys and lengths only, no content):** 49 `agenda`, 48 `replaced`, 1 `tick` record; every `at`
  is 16 characters; 0 of 381 stored step `when`s starts with a digit. Matches the plan.
- **Mutations named in Tasks 1 and 2**, by reasoning on the run code: T1b, T1c, T2d and T2e each change a value
  the named case asserts, so each dies as stated.

## Findings

### High

**H1 — Open decision 1's recommendation trips the row's FAILS IF "a planned step appears under a date it was not
planned for" on every agenda recorded from now on.** The row prescribes the recorded-day rendering for an
undated **legacy** heading ("an undated legacy `## <when>` is shown under the date its agenda was RECORDED"). The
plan (Decision 4, OD1 "accept") makes it the permanent rule for NEW records too. Scenario: on 12-17 the
coordinator records `## 12-17` and `## later`; `undated_heading` renders the second as
`Today — Thu 12-17 — "later" in the plan's own words, written 12-17 08:00, 0 days ago`, and Task 8 rule 2 places
it as a group "at its agenda's recorded day" (case 8.4 asserts exactly that). A step planned for "later" now sits
under today's date — the measured misreading of 12-14, re-created with a date on it. Fix: refuse an undated
heading when RECORDING (one branch in `parse_agenda`; `## later` becomes e.g. `## 12-18..12-31 later`), and keep
`undated_heading` for STORED agendas only; or, if accepted, give it a heading with no day in it
(`Undated — "later", written Thu 12-17 08:00`), placed after the dated groups, never merged into a day.

**H2 — `landed_goals` and rule 7.4's exclusion read only the FIRST key of the house's subject form
`(backlog #952 #953)`, so the row's own example is mis-placed and double-listed.** `REF_RE` is
`page_markup.KEY_REF = r"\b(backlog|PR) #(\d+)\b"` (`page_markup.py:114`). Measured on master:
`80286edd6 … (backlog #493 #940 #941 #942) (#742)` → `findall` gives `[('backlog', '493')]`;
`7bdb112a8 … (backlog #952 #953) … (#746)` → `[('backlog', '952')]`. Batch PR #742 is the very merge the row
cites (#940, #941, #942). Consequences: (a) Decision 8 files the merge under the wrong goal or `no goal` when only
#940's goal names it; (b) rule 7.4 lists a `replaced` item for a step declaring `backlog #941` frozen `merged`,
because "no key that any `landed` row names" is true — the same work appears twice, which rule 7.5 forbids.
Case 6.3's fixture (`(backlog #967)`, one key) cannot see it. Fix: one subject-key reader that expands
`backlog #A #B …` (and `#A, #B`) after a prefix, used by `landed_goals` and 7.4; add a case on
`(backlog #493 #940 #941 #942) (#742)` and a 7.5-style case where the step declares the SECOND key.

### Medium

**M1 — Two more existing mutations are unbound than the plan says, and the new-mutation arithmetic is wrong.**
(a) Task 6 Step 4 rewrites `collect`'s `git log` call to `*MASTER_LOG_ARGS`, removing the anchor of
*"backlog #497: git is asked for the committer date in the commit's own zone, not the owner's"*
(`f"-n{MERGED_DEPTH}", f"--date=format-local:{MINUTE_FMT}",`). (b) Task 5 rewrites `agenda_html`'s All-steps join,
removing the anchor of *"agenda group labels render as plain step text, not titles (owner 11-11 14:52)"*
(`</span>' if k == "when" else _html_line(ln, repo)`). The plan's claims table says 3 bound mutations (searched for
`agenda_step_items`, `ag-when`, `agenda-hist` — neither pattern above matches) and Global constraints say "Three
existing mutations are RE-BOUND". It is five; `--anchors` would catch it, but a plan step should name each re-bind
and the case that must still kill it. (c) The tasks name **32** new mutations (T1 4, T2 5, T3 3, T4 2, T5 5, T6 3,
T7 3, T8 7), not 24: the pin is 832 + 32 = 864, not 856, and the sweep-growth prediction is a third low.

**M2 — Task 8's rules 2, 3 and 4 disagree about a past day that holds both an overdue single-day plan and done
work.** Rule 2: a group dated to ONE day "joins that day's group". Rule 4: a day with a done item is a group of band
`past`. Rule 3: an overdue plan group is band `always`. For `## 12-15` (one step not done) plus a PR merged 12-15,
the plan yields either two groups both headed `Mon 12-15` or one group with two bands — and with `past=0` the
overdue plan is either hidden (band `past`, contradicting Decision 9 and case 8.6) or the done items are shown
outside the window. Case 8.6's fixture has no `landed` row on 12-15, so it cannot see this. Fix: say which (e.g. a
single-day plan joins only today or a future day; an overdue one is its own `always` group), and add a `landed` row
on 12-15 to the 8.2–8.6 fixture.

**M3 — The timeline's done items put status on the title's line and carry no wrap rule: two FAILS IF clauses.**
Task 8's markup is `<li>21:05 · PR #762 the subject <span class="what">merged on master</span></li>`. A `tick` or
`replaced` item IS a step (its text is the step's), and its `dated_by` status sits on its title's line — the row's
"a step's status or goals render on the same line as its title". Separately, case 5.3 asserts
`overflow-wrap:anywhere` only for `section.agenda ol.steps li`; `ul.tl-done li` (commit subjects with long
unbroken paths) has no rule and no case — "any item line does not wrap". S3's per-slice FAILS IF names neither.
Fix: render done items with the same `st-title` / `st-facts` shape (the `dated_by` and goals as child lines), extend
the CSS rule and case 5.3's assertion to every `li` in the section, and add both to S3's FAILS IF.

**M4 — Case 3.3 as written cannot fail.** Its only fixture heading is the range `11-06..11-08`, which carries no
relative word, so both builds produce the same title under a correct implementation AND under T3b (`built` →
`None`). The plan notes this and delegates the real fixture to the implementer, but T3b names 3.3 as its killer.
The plan should write the single-day `11-06` fixture and its two expected titles
(`Today — Fri 11-06 (planned)`, `Yesterday — Fri 11-06 (planned)`) in the case itself.

**M5 — `read_landed` does not fetch, and nothing on the page states how fresh `origin/master` was.** Its docstring
says "as fresh as the last fetch, which the page states", but no task renders that: the markup says only
"Done — read from origin/master when this page was built". The served path is fresh (`regen-pages.py` builds in a
clone whose `origin/master` is the just-fetched sha), but `--print` alone and a `--page --out` preview do not run
`collect`, so a PR merged since the user's last fetch is silently absent — the row's "a PR merged in the past X
days is missing", with no note. Also: the plan groups replay the SNAPSHOT's states while the done list is read at
BUILD, so a PR merged after the snapshot shows as done today while its step still shows ⏳ — say so on the page.
Fix: put `origin/master`'s tip sha (and, when it differs from the snapshot's `head`, that fact) in the Done heading
and in `timeline_lines`; a case with a `run` whose tip differs from the snapshot head.

### Low

**L1 — Task 4's `parts` drop declared waits.** Each part is derived with `"waits": None`; `derive_agenda` looks the
waits up by the step's source set. A key with a declared wait shows ⬜ on its child line while the step's own
status line shows ❌. Pass the wait declared for `_refset([ref])`, or state the bound.

**L2 — The section will carry two ages of one plan against two clocks.** The meta line
(`… set {at} (N h M m before this snapshot)`) and `agenda_context`'s `age:` line count to the SNAPSHOT; the new
warning counts to the BUILD. Not a FAILS IF (neither is a relative word), but the reader sees "23 h" and "5 d 18 h"
for one plan. Label or drop one.

**L3 — Open decision 2 disagrees with rule 7.4.** OD2 says a row closed by its Status cell alone gets "no past
item"; under 7.4 a step declaring that row, frozen `merged` in an earlier agenda, gets a `replaced` item. Say which.
(The proposed follow-up, dating a close from the first snapshot that read it closed, uses data already logged.)

**L4 — The view clock.** Headings are computed at BUILD, as the row requires; a page built 12-16 23:50 and read
12-17 08:00 says `Today — Wed 12-16`. The date makes it honest, but consider labelling the timeline "as of the
build" or recomputing the relative word in page JS (the `SINCE_JS` precedent).

**L5 — The Past field accepts any number.** `max="30"` is advisory; typing 45 shows nothing beyond `PAST_MAX` with no
note. `TL_JS` could clamp and say so.

## Open decisions

- **OD1 (accept undated):** contradicts the row's FAILS IF for new records — see H1. Recommend refuse-on-record.
- **OD2 (do not date a Status-cell close):** acceptable as a stated gap, but resolve L3.
- **OD3 (no sub-step grammar):** consistent with the row's Fix.
- **OD4 (7/7/30, order):** consistent with the row.

## Slices

S1, S2 and S3 each ship alone as described; no slice depends on a later one. S1 alone leaves H1's behaviour in
place for any agenda recorded before S3.

Counts: High 2, Medium 5, Low 5.

VERDICT: NOT CONVERGED
