Reviewed head: b2bbb7b97f12a4091ebaec4a100514f2198e5d50

# Plan review r1 (Claude half): `docs/superpowers/plans/2026-12-22-status-followups-997-999.md`

Scope: the plan, against backlog #997, backlog #998 and backlog #999, and against the code it names at this head.
What I ran: I extracted the fenced matcher under Task 8 and ran it with `python3 -I`. Its asserts pass (rc 0). I
re-ran the P7 measurement over `git log --first-parent da86da277` (1005 subjects). It reproduces: 12 tasks named
(`3, 4, 5, 5b, 5c, 6, 7, 8, 9, 10, 11, 12`), and `1, 2, 13, 14, 15, 16` are not named. The wave-2 plan has 18
`### Task N:` headings under `_TASK_HEAD` (`scripts/check-plan-task-order.py:88`).

## Findings

### CL-1 — HIGH — The page's NEEDS YOU never shows the expired clause as visible text (Task 2 rows 8, 9, 11; P2)

**Evidence.** `needs_html` (`scripts/goal-tree.py:4757`) does not render `needs_lines`' lines.
- When `st == "none"`, it prints the literal `<p class="quiet" title="{heads[0]}">Needs you — nothing</p>`
  (`:4764-4765`). Whatever P2 puts into the heading reaches the page only as a hover `title` attribute. The visible
  words still say "nothing".
- When `st == "items"`, `heads` is never used. The page draws `needs_groups` heads (`:4768-4771`), so the "one more
  line" that row 9 adds to `needs_lines` never reaches the page at all.
- Task 2 Step 3 only says "`needs_html` passes its `now` to `needs_lines`". That changes nothing on the page.

Row 11 ("the expired clause is in the section") would pass on the `title` attribute, which is an ambient pass. The
row's Fix is "the page heads it … and NEEDS YOU says so", and the page is the surface the owner reads.

**Fix.** `needs_html` renders `agenda_note(snap, now)` as its own visible element in all three states (none, items,
not-read). Row 11 runs in both the none and the items worlds, and asserts on the text with the tags AND the
attributes stripped. Add a manifest edit that drops the element in the items path.

### CL-2 — HIGH — Task 6 row 1 (the replay) cannot be built as written, and as intended it cannot fail

**Evidence.**
- No commit on master has `checkpoint_answer: null` under the current schema. PR #773 (`3a52d9c89`) introduced the
  key already filled in: `git show 3a52d9c89:docs/marketplace/inventory.json` shows `"checkpoint_answer": {"step":
  "H4", …}`.
- A tree from before PR #773 has no such key. Today's `check-inventory.py` reads that as CANNOT RUN, rc 2 (the
  self-test case "no checkpoint_answer key at all", `scripts/check-inventory.py:1673`).
- An old tree also has no `OWNER_STOP`, so "import the declaration by path" exits 2, not 1.
- Even a synthesised replay is tautological. The slug `marketplace-d1-checkpoint` is new, so no historical ask can
  fit it. The real 12-18 ask, `docs/asks/2026-12-18-marketplace-d1-public-bar.md`, is in the tree at `c0301e8ad`,
  and the 12-19 one is `2026-12-19-d1-answer-over-backlog-vocab.md`. The replay goes rc 1 purely by naming, so it
  proves nothing that Task 5 row 1 does not.

**Fix.** Replay on a scratch copy of TODAY's tree, run by today's scripts: set `checkpoint_answer` to null and remove
any fitting ask, and expect rc 3 and rc 1. Then add a fitting open ask in the same run, and expect rc 3 and rc 0.
State in the plan that the replay is synthesised. P4's rationale should also say that neither historical ask name
would have fitted, so the convention starts with this plan.

### CL-3 — MEDIUM — `agenda_html` does not draw `_agenda_body_lines`' heading, and its call strips `at` (Interfaces "Page"; Task 2 row 5; manifest edit 5)

**Evidence.**
- For the `ok` kind, `agenda_html` builds its own `<h2 class="agenda-h">Agenda</h2>` and a meta line `the current
  plan · set … · <window>` (`scripts/goal-tree.py:4930-4931`). It uses `_agenda_body_lines` only for `malformed`
  (`:4924-4926`).
- It calls `_agenda_body_lines({"agenda": snap["agenda"]})`, a dict with no `at`. Under the plan's rule "`now` None
  means `snap.get("at")`", that call would read `unread`, not `current`. Row 5's `now=None` half for `agenda_html`
  would then fail, or pass only by accident of the implementation.
- The manifest edit "`agenda_html` calls `_agenda_body_lines` without `now`" assumes a code path that does not exist
  for the `ok` kind.

**Fix.** Name the real edit: `agenda_html` changes its own h2 and meta line for the four forms. It resolves `now =
snap.get("at") if now is None else now` before any call. Bind the mutation to `agenda_html`'s own expiry read.

### CL-4 — MEDIUM — P2 and Task 2 row 9 disagree on where the clause goes when items are waiting; not-read is unspecified

**Evidence.**
- P2 says that with items, "the same clause follows the count", which puts it on the same line.
- Row 9 says "the count line is unchanged and one more line carries the expired clause".
- There is no single count line to follow: `needs_groups` prints one head per group, "blocking now: N" and
  "waiting until picked: N" (`scripts/goal-tree.py:4691-4704`).
- The `not-read` state (`:4717-4719`) has no stated behaviour.

**Fix.** Pick one form: recommend a separate line after the group heads, on text and page alike. State the not-read
case, which should also carry the clause.

### CL-5 — MEDIUM — Task 1 breaks `check-page-types.py`'s self-test, which is not in Task 1's Files

**Evidence.** `scripts/check-page-types.py:1010` calls `gt.parse_agenda("window: w\n## g\n- x\n")` with no `until:`
line. After Task 1 that call raises `Malformed`. Task 1 Step 1 only updates fixtures in goal-tree's own self-test.
Task 2 Step 4 runs `check-page-types --self-test`, but that is one task late and the fixture is not named.

**Fix.** Add `scripts/check-page-types.py` (that fixture) to Task 1's Files, run its self-test in Task 1, and run
`check-plan-code --anchors .` for its manifest.

### CL-6 — MEDIUM — Task 5 row 4 contradicts row 8; which `read_asks` problems count is unspecified

**Evidence.**
- Row 4 expects exit 1 for "a file `<slug>.md` with no date".
- `read_asks` reports such a name as a PROBLEM: "the name is not YYYY-MM-DD-<slug>.md"
  (`scripts/check-ask-store.py:497-500`).
- Row 8 says a `read_asks` problem is exit 2, never "no ask".
- Also unstated: does an unrelated malformed ask, anywhere in `docs/asks/`, make the guard exit 2 when no stop fired
  or when a fitting open ask exists? Row 8's "a fitting name that is not UTF-8" suggests the problems are filtered by
  name. The filter is not specified, and an unfiltered reading makes CI red for a problem that `check-ask-store`
  already owns.

**Fix.** Move the undated name to row 8's world, expecting exit 2, or define the filter. State when the asks are read
(only when a stop fired?) and which problems escalate to 2.

### CL-7 — MEDIUM — Task 5 points at a classification table that does not exist for script guards

**Evidence.** `scripts/check-guard-coverage.py` classifies guards "in the blob-addressing schema". It "enumerates the
whole from `pg_catalog`" (`:2`, `:18`), so it has no table a Python guard script goes into. Task 5's Files line ("the
classification table `scripts/check-guard-coverage.py` reads (SHAPE …)") sends the implementer after nothing, or
invites one to be invented. The ratchet that does apply is `check-ratchet-contract.py` (caller, `--self-test`, no
fail-open), which Step 5 already runs.

**Fix.** Drop the guard-coverage file line. Keep `check-ratchet-contract.py`. Add `check-owner-stop.py` to
`check-selftest-counts.POPULATION` (`scripts/check-selftest-counts.py:144`) if its docstring declares a count.

### CL-8 — MEDIUM — Slice C's goal-tree line never covers the wave-2 plan, so the row's acceptance is met only by the new CLI

**Evidence.**
- The plans block lists `.claude/plans/` files only: `PLANS_REL = ".claude/plans"`
  (`scripts/gen-work-lines.py:66`), read in `collect` (`scripts/goal-tree.py:2927-2937`).
- The main checkout's `.claude/plans/` holds no wave-2 plan. The committed
  `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md` that Task 9 annotates is never an open plan on the
  goal tree. Only a private plan carrying `tasks-from:` would bring it there, and no task arms one.
- After slice C every open plan on the goal tree reads `tasks landed NOT DECLARED`. "The wave-2 plan reads … on a
  master that contains PR #731" is true only through `goal-tree.py --landed`.
- P8 leaves `check-plan-progress.py --status` (the stop hook's surface) alone, and that surface may be where
  "0 of 52" came from.

**Fix.** Say this under Gates and Bounds: the acceptance is witnessed by `--landed`, and the goal tree shows it only
for a private plan that declares the phrase or a `tasks-from`. Alternatively, add a [COORDINATOR] step that adds
`tasks-from:` to whichever private plan currently tracks wave 2.

### CL-9 — LOW — Task 4: "both rc 3 prints" is one print; two of its manifest edits are one site; row 4 cannot fail

**Evidence.** The unanswered path and the re-fired path reach the SAME `print(f"{head}. Stop: Human step H4.")`
(`scripts/check-inventory.py:880`) before `return 3`. "The unanswered rc 3 path drops the line" and "the re-fired
path drops it" are one edit, not two. Row 4 (rc 1 and rc 2 print no ask line) passes ambiently, because those paths
return before the stop print (`:854-864`).

**Fix.** One manifest edit at the single site. For row 4, either drop it or plant the line at a site that an
early-return regression would reach.

### CL-10 — LOW — Task 1 Step 3's "like `window:`" is false about current behaviour

**Evidence.** `parse_agenda` accepts `window:` on any line, including after the steps
(`scripts/goal-tree.py:3446`). There is no position check.

**Fix.** Either accept `until:` anywhere, like `window:`, or add the head-only rule as a stated new rule, with a case
for `until:` after a step.

### CL-11 — LOW — The P7 measurement's wording, and one adjacent negative that is missing

**Evidence.**
- The phrase `explain wave 2` (casefolded, literal) matches 13 first-parent subjects, not 11. PR #677 and PR #727
  carry the phrase and name no task. The plan's "matches 11 subjects" means "11 subjects name tasks".
- Untested: a subject that carries the phrase AND another plan's `Task N`. PR #731 mixes two plans in one subject; it
  escaped only because the other plan was written "S3". `tasks_named("Explain wave 2 Task 5 and backlog #811 Task 9",
  …)` returns `['5', '9']` (run).

**Fix.** Reword the count. Add that subject as a negative, or as a stated bound in Slice C's Bounds.

### CL-12 — LOW — Two "one rule, one place" frictions

**Evidence.**
- `goal-tree.py` already judges a declared `until` (`until_date` and `until_state`, `:1196-1219`; the states `live`,
  `passed` and `unread`). Slice A adds `agenda_expiry`, with the states `current`, `expired`, `undeclared` and
  `unread`, for the same word at a finer grain.
- Task 7's re-arm must READ `lands-as:` from an existing plan. `begin-plan.py` reads `serving:` with its own regex
  (`_SERVING_LINE`, `scripts/begin-plan.py:468`), not through `parse_plan`. That contradicts the Global Constraint
  "a plan file only through `gen-work-lines.parse_plan`".

**Fix.** Name the deliberate split, or reuse `until_state`'s words. For the re-arm, say that it reads through
`gen-work-lines`' `LANDS_AS` and `TASKS_FROM` (imported), not through a third copy of the regexes.

## Verdict

NOT CONVERGED. 2 HIGH (CL-1, CL-2), 6 MEDIUM (CL-3 to CL-8), 4 LOW (CL-9 to CL-12).

The owner forks P2, P4 and P7 are real forks and their recommendations are sound. P4's rationale needs CL-2's
correction about the historical ask names.

VERDICT: NOT CONVERGED
