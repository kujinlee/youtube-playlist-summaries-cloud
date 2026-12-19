# The goal tree says what it checked and what it did not — implementation plan (backlog #996, backlog #1000)

> **Anchor:** `goal-tree` — **ADR:** 0010, 0016
> **Goal:** Shows every thread of work under the owner request it serves, what waits on the owner, and which plans are not ticked closed.

**Status:** 🟠 current — DRAFT plan, written 2026-12-18 at `dcf4623bf` from backlog #996 and backlog #1000 (the
rows are the spec; the owner's request of 2026-12-18). Round 1 of the dual review (both halves NOT CONVERGED: 2
BLOCKERs, one found by both, and 9 Highs between them) is FOLDED here, at `10e895fc3`; the rulings are
`docs/reviews/coordinator/plan-996-1000-r1-coordinator.md`. Round 2 (Codex alone, alternation: NOT CONVERGED, 2
High and 4 Medium) is FOLDED here, at `206662d1d`; the rulings are
`docs/reviews/coordinator/plan-996-1000-r2-coordinator.md`. Round 3 (the Claude half alone: NOT CONVERGED, 2 High,
1 Medium, 1 Low, 2 Info) found a second consecutive finding caused by the previous fold in one component, the seam
in `derive`. That is thrashing, so a Phase 6 architecture review ran:
`docs/reviews/architecture-review-2026-12-18-goal-tree-derive-seam.md`. Its redesign (the ledger is partitioned ONCE,
at the end of `collect`) and round 3's rulings (`docs/reviews/coordinator/plan-996-1000-r3-coordinator.md`) are
FOLDED here. Round 4 is owed to Codex (alternation) and is the 4th bug hunt: under the round cap its findings are
FILED unless one is a BLOCKER, and the review's pre-committed RETREAT is read against it (*The retreat*, under Task
3). Nothing is built. Backlog #997, backlog #998 and backlog #999 are named at the end as later slices
and are NOT planned here.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan
> task-by-task, a NEW subagent per task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** After these two slices, every status line the goal tree prints is one of three things, and says which:
checked against git or GitHub on this build, hand-written and marked NOT VERIFIED with its age, or NOT READ with
the reason.

**Architecture:** A ledger entry gains one declared field, `done_when`: the PRs and backlog rows whose landing
means the work is finished. The writer (`scripts/session-state.py`) parses and stores it in the stored form
`after` already has. The reader (`scripts/goal-tree.py`) evaluates it on every build through the reader `after`
already uses (`_declared_blockers` → `_blocker`), in ONE pure function. WHERE a met entry is read is decided
ONCE, at ONE seam: the last statement of `collect` moves every met, unparked entry out of `src["ledger"]` into
`src["ledger_done"]`. Every reader of `src["ledger"]` — in `derive`, `derive_thread` and `derive_agenda` alike —
then cannot see a met entry as flying work, with no edit to it; a met entry is shown as `DONE?` with its evidence,
from the second list. Slice S2 then marks every remaining hand-written status claim, audits every source's unread
path, and makes a command-line run say how far its checkout is behind `origin/master`.

**Tech Stack:** Python 3 standard library; the two scripts' own `--self-test` harnesses; mutation manifests under
`scripts/mutations/`.

**Spec:** `docs/backlog.md`, the rows backlog #996 and backlog #1000. ⚠ At `dcf4623bf` those rows are on the
branch `status-stays-current`, not on master: the executor reads them from master once that branch lands, and
this plan quotes each row's *Fails if* line below so it can be read without them.

- Backlog #996, *Fails if*: replaying the nine entries closed on 2026-12-18 through the new reader leaves any one
  shown as `⏳ in flight`.
- Backlog #1000, *Fails if*: any rendered line from a hand-written source lacks the NOT VERIFIED mark.

## What the owner sees on the day S1 merges — said plainly (r1 R1-CL-4, Codex 2)

The owner asked whether Refresh gives "true current status from now on". The honest answer has three parts.

1. **Every entry already in the ledger reads NOT VERIFIED on day one.** None has a `done_when`, and P1 forbids
   inferring one from its prose. Nothing about such an entry is checked until it is re-declared or closed. The
   page says so on every such line; it never says `⏳ in flight` bare.
2. **Task 9 (the coordinator, after S1 merges) re-declares every live entry**, with refs where the entry has a
   checkable finish line and `none` where it does not. After it, an entry with refs is checked on every build; an
   entry declared `none` still reads NOT VERIFIED, because nothing can check it. ⚑ This is an owner-visible fork:
   the alternative is to leave the old entries NOT VERIFIED until each is closed. Recommended: re-declare.
3. **Of the nine entries closed on 2026-12-18, six have a checkable finish line and three do not** (P1's
   measurement). Replayed with honest declarations, six read `DONE?` and three read NOT VERIFIED. None reads
   `⏳ in flight`, so backlog #996's *Fails if* line holds literally for all nine — but only six are verified
   done. Task 5 tests exactly that split; it does not give the three refs they never had.

---

## Global Constraints

- **The owner's rule (2026-12-18):** "if you cannot get true current status for any part, show the fact clearly".
  A line is never silent about where its status came from.
- **Cannot run is a failure, never a pass.** An unread source prints `NOT READ (<why>)` or `CANNOT RUN — <why>`.
  It never prints an empty section, and never prints `DONE?`.
- **The repository is public.** No text of `.claude/inflight.jsonl` goes into a fixture, a case name, a commit or
  a document. Fixtures use the ids `replay-1` … `replay-9`, invented wording, and public PR and backlog numbers.
- **One rule, one place.** The ref grammar is `goal-tree.py`'s `REFS_RE` and `REF_RE`, reached through
  `session-state.py`'s existing `parse_after`. A ref's state — a PR's and a backlog row's — is `_blocker`, read
  through `declared_prerequisites` and `_declared_blockers` exactly as `after` is (backlog #650); `_blocker`
  itself reads `_pr_state`, `closed_rows`, `row_fates` and `branch_rows`. No task writes a second copy of any of
  them, and no task edits `_blocker` (its outputs are in every logged snapshot's `blockers`).
- **A snapshot key is set only when non-empty, and holds no time-relative text.** An age ("3 days ago") is
  computed at RENDER time from the item's existing `since` key; it is never stored, so two builds of the same
  sources at two clock times fingerprint alike. A tree with no declared `done_when` keeps its fingerprint, with ONE
  stated exception (r2 Codex 5): a parked ledger item and a NEEDS YOU ledger item (and its `also` sub-item) gain the
  `since` key every other ledger item already carries, so the NOT VERIFIED sentence can say its age. `since` is a
  stored stamp, not time-relative text; a real tree with such an entry fingerprints differently ONCE, on the day
  S1 merges (*Bounds*).
- **The SessionStart block of `session-state.py` does not change.** It is a bounded hook with no backlog read
  (*Bounds*).
- Every new self-test case is watched RED before the code that greens it. Every new branch gets a manifest entry
  that goes red through the case it names.
- No command over 270 seconds. Never pass `--allow-long-local`.

## Review Focus

Most likely to bite a person first. Each has a case in the task named.

1. **An entry declared done-when a PR that is CLOSED WITHOUT MERGING, or a row that was superseded or
   withdrawn.** It is not met, and will not be while that state stands — a PR can be reopened, a fate revised, so
   the line states the current state, never "never" (r2 Codex 4). Expected: the line names the state, says it is
   as of this build, and names `--set-done-when`; it does NOT read `DONE?` or plain `⏳`. Task 2 rows 4 and 7, Task
   3 row 5.
2. **`gh` or `git` is down on this build.** Expected: `done-when NOT READ (<why>)` on the entry, which stays in
   its in-flight place. An outage must not turn nine lines to `DONE?`, nor hide them. A PR that IS on master's
   merged log reads met with only `gh` down — the log is git, not GitHub. Task 2 rows 8, 8b, 9.
3. **A done-when whose refs are met while the work is not finished** (the PR merged, a follow-up remains). The
   mark is `DONE?` with a question mark and the closing command; the entry is NOT removed. Expected: the owner
   reads evidence, never a verdict. Task 3 row 3, *Bounds*.
4. **An old entry with no `done_when` key.** Expected: it still renders, marked NOT VERIFIED; nothing crashes and
   nothing is inferred from its prose. Task 3 row 6, Task 4 row 2.
5. **A command-line run from a checkout far behind master.** Expected: one line saying so, before the tree;
   and `NOT READ` when the count itself could not be taken. Task 8.

---

## Decided by the planner

Each is a fork the rows leave open. ⚑ marks one the owner should look at.

| # | DECIDED BY THE PLANNER — owner may revisit | Why |
|---|---|---|
| P1 ⚑ | **A done-when is DECLARED when the entry is written. It is never inferred from an old entry's text.** An entry already in the ledger with no declaration is NOT shown done; it reads NOT VERIFIED (P9) until Task 9 re-declares it. The replay (Task 5) declares each of the nine as honestly as its record allows: six with refs, three `none` | MEASURED 2026-12-18 on the 18 entries of the ledger as it stood at 06:51 that day, of which 13 had shipped, read with `closed_rows`, `row_fates` and `SUBJECT_PR_RE` against `dcf4623bf`: of the nine closed later that day, 4 name refs in `thread` that all landed, 2 name refs only in prose, 3 name no checkable ref; and of the entries rightly left open, at least 3 name refs that ALL landed. Inference would miss five and falsely close three |
| P2 | The field is `done_when`, stored as `after` is stored: a list of `kind #n` strings (`["PR #7", "backlog #9"]`). Written by `--done-when 'PR #N, backlog #M'` or `--done-when none` (stored `[]`). `--add` REFUSES without it, as it refuses without `--after`. `--set-done-when ID REFS` changes it and keeps `at`. A ref given twice is refused, by the duplicate check `after` uses. The entry's OWN thread refs are allowed — unlike `after`, the thread's own PR is the usual finish line | a PR number is often unknown when work starts; the `--after` shape is the house pattern (backlog #650); one stored form lets one reader read both |
| P3 ⚑ | The row's third form, "a plan task landed", is NOT built here. `--done-when` naming a plan task is refused with a message naming backlog #999 | it needs the commit-subject matcher backlog #999 builds, and a matcher needs its own adjacent-negative corpus; two matchers for one concern would drift |
| P4 | Every ref must be met (AND). There is no OR | one entry, one finish line; work with two finish lines is two entries |
| P5 ⚑ | A ref's state is `_blocker`'s, mapped: `done` → met; `open` → open; `unread` → NOT READ; `abandoned` → `DW_DEAD`, printed as `done-when blocked: <ref> <why> (as of this build)`. So a PR closed without merging AND a backlog row with a fate (superseded, withdrawn) both read blocked · re-declare, consistent with how `after` already shows them (`prerequisite <ref> <why> — re-plan`, `_finished`). The words state the CURRENT state, never permanence: a PR can be reopened and a fate revised, and the next build reads it again (r2 Codex 4; r1 R1-CL-10 restated the round-0 rule, which called a fated row met) | one reader for one concern; a superseded row's work moved elsewhere, so the honest instruction is to point the entry at where it went |
| P6 ⚑ | A met entry is NOT removed from the ledger. It stops counting as in flight, and prints `DONE? (<evidence>) · recorded <age> ago · close: session-state.py --done <id>` | an escalation has no closer but its owner; the refs can land while a follow-up remains (Review Focus 3). Auto-closing is the alternative, and it is irreversible in effect: the entry's text would leave the page |
| P7 | An entry that `session-state.py`'s `waits_on_owner` predicate (the `WAITS-ON-OWNER:` prefix) places under NEEDS YOU STAYS there when its done-when is met, carrying its `dw` (r1 R1-CL-3: the round-0 rule named a `kind` field, which is not the NEEDS YOU predicate) | only the owner's reply closes an escalation |
| P8 | The verdict is computed in `goal-tree.py` only. `session-state.py` stores the field and prints it; it does not evaluate it | it has no backlog or `gh` read inside its time bound |
| P9 | S1 ships the NOT VERIFIED mark for LEDGER lines (an entry with no `done_when` key, or with `none`). S2 extends the mark to the other hand-written sources | backlog #996's *Fails if* forbids `⏳ in flight` for any replayed entry, and S1 must stand alone if S2 slips |
| P10 | The mark attaches to a STATUS CLAIM (a statement that work is in flight, waiting, next or done), not to a label (a thread's title, a goal's name, an ask's question) | "nothing checks it" is a statement about a claim; a title claims nothing |
| P11 ⚑ | The existing tag `(declared)` on a hand-written wait word becomes `(declared · NOT VERIFIED)`. Nothing else about wait lines changes | backlog #1000's *Fails if* names the mark literally; a second word for the same fact would need its own legend |
| P12 | The behind-master line is `⚠ main checkout N merges behind origin/master` (or `this checkout (<dir name>)` off the main checkout), counted with `git rev-list --count --first-parent HEAD..origin/master` after `collect`'s one fetch. It prints in `--print` output and is NOT put on the served page | the page is built from a fresh clone of `origin/master`, where the count is always 0. The structural alternative, reading tracked files from `origin/master` in a command-line run too, is not chosen: a branch that ticks its own row must still read ticked there |
| P13 | NOT VERIFIED on a ledger line is DERIVED AT RENDER TIME from the absence of `dw` on a ledger item; no `nv` key is stored, and no `done_q` key on a thread (r1 R1-CL-9, Codex 4) | an added key for every undeclared entry would change the fingerprint of every real tree on the day S1 merges |
| P14 | A met, unparked entry is moved out of `src["ledger"]` into `src["ledger_done"]`, ONCE, by `settle_ledger` as the last statement of `collect` (Phase 6, 2026-12-18). The snapshot shows it in a `looks_done` list set only when non-empty: named by a thread, that thread's `looks_done`; otherwise the top-level `looks_done`. A met PARKED entry stays in `src["ledger"]` and goes exactly where it goes today, with its `dw`: under a declared goal that is `placed` with `parked: true`; otherwise `parked_loose`; on a thread, that thread's `entries` (r2 Codex 6) | THE DEFAULT IS THE SAFE ONE. A reader of `src["ledger"]` that nobody taught cannot show a met entry as flying; a reader that needs every entry asks for it by name (`ledger_entries`), and forgetting that loses a met entry from a list, which under-claims and never over-claims. Rounds 1 and 2 instead moved the entry inside `derive`, one consumer at a time, and each fold missed one: r2 Codex 1 (a live thread's `entries`), r3 F1 (the `looks_done` item's worktree), r3 F2 (`derive_agenda`, which is handed the same `src` outside `derive` and so never saw the verdicts at all) |

---

## File map

| File | Slice | Change |
|---|---|---|
| `scripts/session-state.py` | S1 | `parse_done_when`, `_ref_strings` (the duplicate check `_after_list` now calls), `ledger_set_done_when`, `--done-when` on `--add` (required), `--set-done-when`; the docstring's usage and case count |
| `scripts/goal-tree.py` | S1, S2 | S1: `eval_done_when`, `settle_ledger` (the seam, called by `collect`), `ledger_entries`, `mark_needs`, `_entry_ref`, `_ledger_dw`, `_done_item`, `done_note`, `age_text`, `_ledger_since`, `looks_done` (top level and per thread), the `DONE?` and ledger NOT VERIFIED rendering in text and HTML. S2: `PROVENANCE`, the marks on the other hand-written claims, the unread audit, `behind_master`, `behind_line` |
| `scripts/mutations/session-state.json` | S1 | entries for Task 1 |
| `scripts/mutations/goal-tree.json` | S1, S2 | entries for Tasks 2–8 |
| `scripts/mutations/expected_mutations.py` | S1, S2 | each task bumps ITS OWN script's pin, in the same commit as its manifest entries, BEFORE its mutation run (r1 Codex 7: `pin_drift` refuses a drifted pin in every shard) |
| `.claude/commands/goal-tree.md`, `docs/process-checklists.md`, `CONTEXT.md`, `docs/goal-threads.md`, `docs/dashboard-entries.md`, `docs/memory/` | S1 | every living `--add` example gains `--done-when` (Task 1 Step 6 finds them); one sentence on `DONE?` |
| `scripts/sweep-growth.jsonl`, `docs/backlog.md` | S1, S2 | **[COORDINATOR]** at each slice's pull request: the growth line, the status ticks |

## Interfaces (fixed here; every task uses these names)

In `scripts/session-state.py`:

- `DONE_WHEN_NONE = "none"`
- `ADD_NEEDS_DONE_WHEN: str` — the refusal text. It names both legal forms and `--set-done-when`.
- `parse_done_when(text: str, gt=None) -> list[tuple[str, int]]` — `none` gives `[]`; otherwise exactly
  `parse_after`'s grammar, by CALLING `parse_after`, with the error text re-worded to name `--done-when`. A string
  naming a plan task (it contains `Task` followed by a number) raises `ValueError` naming backlog #999 (P3).
- `_ref_strings(pairs, flag: str) -> list[str]` — the duplicate refusal and the `kind #n` string form, moved out
  of `_after_list`, which calls it and keeps its own-thread refusal. `parse_done_when`'s caller stores
  `_ref_strings(pairs, "--done-when")`.
- `ledger_add(..., done_when: list | None = None)` — stores `"done_when": ["PR #7", "backlog #9"]`. `[]` is stored
  as `[]` (the writer said `none`); the key is absent only on an entry written before this plan.
- `ledger_set_done_when(path: Path, id_: str, done_when: list) -> bool` — the shape of `ledger_set_after`.

In `scripts/goal-tree.py`:

- `DW_MET, DW_OPEN, DW_UNREAD, DW_DEAD, DW_NONE = "met", "open", "unread", "dead", "none"`
- `eval_done_when(entry: dict, src: dict) -> tuple[str, str]` — PURE. `(verdict, evidence)`. `DW_NONE` ONLY when the
  entry has no `done_when` key or its value is exactly `[]` (the writer said `none`); every other value, falsy ones
  included (`null`, `false`, `0`, `""`, `{}`), goes to the reader (r2 Codex 3). Reads the refs ONLY through `_declared_blockers([{"after":
  entry["done_when"]}], src)`, so a damaged value (not a list, an element not exactly one ref) is an `unread`
  blocker and the verdict `DW_UNREAD` — never a crash (r1 R1-CL-7). The reference version is below.
- `ledger_entries(src: dict) -> list` — PURE. EVERY entry: `src["ledger"]`, then `src.get("ledger_done") or []`.
  The only way a reader sees a met entry; a reader that subscripts `src["ledger"]` sees live entries only.
- `settle_ledger(src: dict) -> dict` — PURE, IDEMPOTENT. A copy of `src` in which `ledger` holds every entry of
  `ledger_entries(src)` that is NOT (met and unparked), `ledger_done` holds the rest (the key only when non-empty),
  both in their original order, and `needs` is `mark_needs(...)`. It re-partitions over `ledger_entries(src)`, so
  a second call changes nothing and an entry whose ref is no longer met returns to `ledger`. Called in ONE place:
  `return settle_ledger(src)`, the last statement of `collect` — after `fates`, `closed_rows` and `branch_rows` are
  read, which the verdict needs, and after `measure_worktrees` and `needs_from_ledger` have read the whole ledger.
  The reference version is below.
- `_entry_ref(entry: dict) -> str` — `_SS.clean(entry.get("id", ""), 60)`: the id as every snapshot item carries
  it. `needs_from_ledger` (which builds a NEEDS YOU item's `ref` with this expression today), `_checkout_facts`'
  `declared` ids, `_done_item` and `mark_needs` all call it, so the id a reader matches by is the id that was
  written (r3 L1: round 2's post-pass matched the RAW id against the cleaned `ref`).
- `mark_needs(needs: list, entries: list, src: dict) -> list` — PURE. A copy of `needs` in which every item whose
  `source` is `ledger`, and every such item inside an `also` list, gains `since` (`_ledger_since`) and `dw`
  (`_ledger_dw`) from the entry whose `_entry_ref` equals its `ref`. Two entries with one `_entry_ref` and
  different verdicts give NO `dw` (the line reads NOT VERIFIED, which under-claims). No text is touched, so
  `identity` and `answered_waits` read what they read today.
- `_ledger_dw(entry: dict, src: dict) -> dict` — `{"dw": [verdict, evidence]}`, or `{}` for `DW_NONE`. It CALLS
  `eval_done_when`; no verdict is cached in `src`, so no reader can hold a `src` that lacks one (r3 F2). Every
  builder of a ledger item merges it in: `t["entries"]`, `placed`, `inflight_loose`, both `parked_loose` appends,
  `_done_item`, `mark_needs`.
- `_done_item(entry: dict, src: dict) -> dict` — the ONE builder of a `looks_done` item, at both levels:
  `{"id": _entry_ref(entry), "what": …} | _ledger_dw(entry, src) | _ledger_since(entry)`.
- `done_note(item: dict, now: str) -> str` — PURE. The one sentence every renderer prints for a ledger item,
  from its `dw` (absent → NOT VERIFIED), its `id` and `item.get("since")` — never `item["since"]`, which raises on
  an item without one (Task 3's table; r2 Codex 5).
- `age_text(since, now) -> str` — PURE. `under a day` / `N days` from the existing `idle_days(since, now)`;
  `age NOT READ` when `idle_days` gives `None`. Never `0 min`.
- `NOT_VERIFIED = "NOT VERIFIED"` and `not_verified(age: str) -> str`, returning
  `NOT VERIFIED — hand-written <age> ago, nothing checks it` (or `NOT VERIFIED — hand-written, age NOT READ,
  nothing checks it`).
- `_ledger_since(entry: dict) -> dict` — `{"since": <its at, cleaned to 20>}` when `at` is a non-empty string, else
  `{}`. The rule `_ledger_owed` (goal-tree.py:779–780) applies today, MOVED here; `_ledger_owed` calls it, so there
  is one copy. Every ledger item that does not go through `_ledger_owed` — `parked_loose` (both of its appends,
  goal-tree.py:1535 and :1541), `_done_item` and `mark_needs` — gets its `since` from it (r2 Codex 5).
- Snapshot (P13, P14): `"dw": [verdict, evidence]` on a ledger item whose verdict is not `DW_NONE` — on
  `t["entries"]` and `t["looks_done"]` items, `placed`, `inflight_loose`, `parked_loose`, the top-level
  `looks_done` and NEEDS YOU `needs` items whose source is `ledger` (and their `also` sub-items). `looks_done` (top
  level, and per thread): a list of `_done_item`s — `{id, what, dw, since?}`, plus `goal` at the top level when the
  entry names a declared goal — set only when non-empty. It carries NO `worktree`: a met entry's active checkout is
  shown where every running checkout is shown, in Running now, by `checkouts_active` (r3 F1; Task 3 row 14).
  `since` is on every ledger item whose entry has an `at` (Global Constraints' one exception). The evidence holds
  no time-relative text.
- S2: `PROVENANCE: dict[str, str]` (line kind → `derived` | `hand` | `label`), `UNREAD_AUDIT`, `behind_master(root,
  run) -> tuple[int | None, str | None]`, `src["behind"]`, `src["behind_error"]`, `src["behind_label"]` (`main
  checkout`, or `this checkout (<dir name>)`), and `behind_line(src: dict | None) -> str | None` — PURE, the ONE
  place the behind-master sentence is built. It reads those three `src` keys and nothing else; `None` only when
  the count was read and is 0; with no `src` at all (a `--print` with no `--snapshot` reads no source) it returns
  the NOT READ sentence. `main` prints it under `a.print_`, immediately before `render_text`. It is NOT a snapshot
  key and no renderer of a snapshot can reach it (r3 F3).

The reference evaluator. The two blocks below were extracted from this file and run together on 2026-12-18 16:54
from the worktree root at `206662d1d`, against the REAL `goal-tree.py` module (its `_declared_blockers`,
`_blocker`, `_pr_state` and `merge_when`), and printed the seventeen lines shown after them. The constructed `src`
uses the real shapes: `fates` holds every Items row, `None` for a live one (r1 R1-CL-1, Codex 1).

```python
import importlib.util
spec = importlib.util.spec_from_file_location("gt", "scripts/goal-tree.py")
gt = importlib.util.module_from_spec(spec); spec.loader.exec_module(gt)

DW_MET, DW_OPEN, DW_UNREAD, DW_DEAD, DW_NONE = "met", "open", "unread", "dead", "none"
_DW_OF = {"done": DW_MET, "open": DW_OPEN, "unread": DW_UNREAD, "abandoned": DW_DEAD}


def eval_done_when(entry, src):
    """PURE. (verdict, evidence). The refs are read by `_declared_blockers`, the one reader `after` uses."""
    if "done_when" not in entry or entry["done_when"] == []:   # absent, or the writer said `none`
        return DW_NONE, ""
    by = {v: [] for v in _DW_OF.values()}
    for b in gt._declared_blockers([{"after": entry["done_when"]}], src):
        ref, state = b["ref"], b["state"]
        text = {"done": f"{ref} done {gt.merge_when(b.get('when')) if b.get('when') else ''}".rstrip(),
                "open": f"{ref} open", "unread": f"{ref} state not read",
                "abandoned": f"{ref} {b.get('why')}"}[state]
        by[_DW_OF[state]].append(text)
    for verdict in (DW_UNREAD, DW_DEAD, DW_OPEN):
        if by[verdict]:
            return verdict, "; ".join(by[verdict])
    return DW_MET, "; ".join(by[DW_MET])
```

```python
SRC = {"merged_by_pr": {1: "abc1234"}, "errors": {}, "open": {2: {}}, "all": {3: "CLOSED"}, "all_merge_sha": {},
       "all_closed_at": {}, "merged_at": {"abc1234": "2026-12-18 14:02"}, "all_merged_at": {},
       "fates": {10: None, 11: ("superseded", "superseded"), 12: None}, "closed_rows": {10},
       "branch_rows": {}, "merged_rows": []}
for dw in (["PR #1", "backlog #10"], ["PR #1", "PR #2"], ["PR #3"], ["PR #4", "PR #1"], ["backlog #11"],
           ["backlog #12"], ["backlog #99"], [["PR", 7]], "PR #7", []):
    print(eval_done_when({"done_when": dw}, SRC))
print(eval_done_when({"done_when": ["backlog #10"]}, dict(SRC, closed_rows=None, fates=None)))
print(eval_done_when({}, SRC))
for dw in (None, False, 0, "", {}):
    print(eval_done_when({"done_when": dw}, SRC))
```

```text
('met', 'PR #1 done 12-18 14:02; backlog #10 done')
('open', 'PR #2 open')
('dead', 'PR #3 closed unmerged')
('unread', 'PR #4 state not read')
('dead', 'backlog #11 superseded')
('open', 'backlog #12 open')
('unread', 'backlog #99 state not read')
('unread', "['PR', 7] state not read")
('unread', 'PR #7 state not read')
('none', '')
('unread', 'backlog #10 state not read')
('none', '')
('unread', 'None state not read')
('unread', 'False state not read')
('unread', '0 state not read')
('unread', ' state not read')
('unread', '{} state not read')
```

The ORDER of the last loop is a decision: unread beats dead beats open beats met. One unread ref makes the whole
entry `unread`, because a build that could not read cannot say `DONE?`. Line 6 is the case round 0's copy got
wrong: an OPEN row (`fates` value `None`) reads open. Line 7: a row number that is not in the Items table reads
`state not read`, as `after` shows it — `_blocker` is not changed to say why (*Bounds*). The last five: a falsy
value that is not `[]` is damaged, not undeclared, so it reads `unread` (r2 Codex 3; round 0 and round 1 both
returned `none` for it). The dead evidence is `_blocker`'s own `why` (`closed unmerged`, `superseded`), with no
word of permanence added (r2 Codex 4).

The reference seam (Phase 6). The block below was extracted from this file and run AFTER the two above, on
2026-12-18 17:18 from the worktree root at `f37b00c0f`, against the REAL, UNEDITED `goal-tree.py` — its `derive`,
`derive_thread`, `derive_agenda`, `agenda_digest` and `_checkout_facts` — and printed the seven lines shown after
it. It is the measurement the redesign rests on: with the ledger settled, three readers that nobody edited give
the SAME answer as a world from which the met entries were deleted.

```python
def ledger_entries(src):
    """PURE. EVERY entry — the live ones, then the ones that look done."""
    return list(src["ledger"]) + list(src.get("ledger_done") or [])


def settle_ledger(src):
    """PURE, IDEMPOTENT. The ONE place a verdict decides where an entry is read. (`mark_needs` is left out here.)"""
    live, done = [], []
    for e in ledger_entries(src):
        met = isinstance(e, dict) and eval_done_when(e, src)[0] == DW_MET and not gt.is_parked(e)
        (done if met else live).append(e)
    out = {k: v for k, v in src.items() if k != "ledger_done"}
    return dict(out, ledger=live, **({"ledger_done": done} if done else {}))


import json
THREAD = "fix · PR #21 · the open work"
A = {"id": "A", "what": "first half", "goal": "g", "thread": THREAD, "at": "12-17 06:00", "done_when": ["PR #20"],
     "waits": "the owner's call", "after": ["backlog #12"], "until": "2026-12-25", "worktree": "/w/a"}
B = {"id": "B", "what": "second half", "goal": "g", "thread": THREAD, "at": "12-18 06:00", "done_when": ["PR #21"]}
M = {"id": "M", "what": "under a goal, no thread", "goal": "g", "at": "12-16 06:00", "done_when": ["backlog #10"]}
P = {"id": "P", "what": "PARKED by the owner: later", "goal": "g", "at": "12-16 06:00", "done_when": ["backlog #10"]}


def world(ledger):
    return {"merged_by_pr": {20: "aaaa111"}, "merged_rows": [("aaaa111", 20, "x (backlog #10) (#20)")],
            "merged_at": {"aaaa111": "2026-12-18 09:00"}, "all_merged_at": {}, "all_closed_at": {},
            "open": {21: {"number": 21, "title": "aside", "isDraft": False, "statusCheckRollup": []}},
            "all": {20: "MERGED", 21: "OPEN"}, "all_merge_sha": {}, "ledger": ledger, "ledger_problems": [],
            "head": "aaaa111", "repo": "o/r", "errors": {}, "fates_error": None,
            "fates": {n: None for n in range(1, 100)}, "closed_rows": {10},
            "worktrees": {"/w/a": {"changed": "2026-12-18 10:00:00", "real": "/w/a"}},
            "checkouts": [{"path": "/w/a", "branch": "a-branch"}]}


NOW = "2026-12-18 10:03"
goals = gt.parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- ' + THREAD + '\n')
agenda = {"id": 1, "at": "2026-12-18 08:00", "window": "w", "change_if": None,
          "steps": [{"text": "PR #21 · land it", "refs": [["PR", 21]]}]}
same = lambda a, b: json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str)
T = settle_ledger(world([A, B, M, P]))      # A and M are met; P is met and PARKED; B is open
TWIN = world([B, P])                        # the same world with the two met, unparked entries deleted
RAW = world([A, B, M, P])                   # the control: never settled
print([e["id"] for e in T["ledger"]], [e["id"] for e in T["ledger_done"]])
print("settle twice:", same(settle_ledger(T), T))
print("derive:", same(gt.derive(goals, T, NOW), gt.derive(goals, TWIN, NOW)))
step = lambda src: gt.derive_agenda(agenda, src, [], NOW)["steps"][0]["detail"]
print("derive_agenda:", step(T) == step(TWIN), "|", step(T))
print("control, not settled:", step(RAW) == step(TWIN), "|", step(RAW))
def digest(src):
    ag = gt.derive_agenda(agenda, src, [], NOW)
    return gt.agenda_digest(dict(gt.derive(goals, src, NOW), agenda=ag), ag, NOW)


print("agenda_digest:", same(digest(T), digest(TWIN)))
print([c.get("declared") for c in gt.derive(goals, T, NOW)["checkouts_active"]],
      [c.get("declared") for c in gt._checkout_facts(dict(T, ledger=ledger_entries(T)), NOW)["checkouts_active"]])
```

```text
['B', 'P'] ['A', 'M']
settle twice: True
derive: True
derive_agenda: True | PR #21 open · NO CHECKS · in flight: second half
control, not settled: False | PR #21 open · NO CHECKS · in flight: first half; second half · waits on the owner's call, until 12-25 (ledger entry A)
agenda_digest: True
[None] [['A']]
```

Line by line. 1: A and M are met and leave `ledger`; P is met and PARKED and stays; B is open and stays. 2: a
second call changes nothing. 3, 4, 6: `derive`, `derive_agenda` and `agenda_digest`, none of them edited, cannot
tell the settled world from its twin. Line 4 is r3 F2 closed without touching `derive_agenda`; line 5 is the
CONTROL — the same world never settled, where the agenda step still reads A as in flight and still carries A's
wait. 7: the one defect this design introduces if nothing else is done — with A out of `ledger`, `_checkout_facts`
no longer knows A declares the building checkout (`None`: the line would say UNDECLARED); read through
`ledger_entries` it does (`['A']`). Task 3 row 14 pins that fix.

## The standard per-task footer

Every task ends with these, in this order.

- [ ] Run `--self-test` of every script the task touched. Read each rc as its own command, never after a pipe.
      Expected: rc 0, and the count the script's docstring states (update the docstring's count in the same task).
- [ ] Bump the touched script's pin in `scripts/mutations/expected_mutations.py` to the new manifest count, in the
      SAME commit as the manifest entries and BEFORE the mutation run (r1 Codex 7: `pin_drift` refuses drift).
- [ ] Run each new manifest entry: `python3 scripts/check-plan-code.py --mutate . --only <script>`. Expected:
      every new entry goes red through the case it names. If the local run is refused for length, STOP and
      report; do not pass `--allow-long-local`.
- [ ] Commit with `git commit -F <file>`, naming explicit paths.
- [ ] Report as FINAL TEXT: the sha, each self-test count, each rc. Do not wait on CI.

---

# Slice S1 — a ledger entry's finish line is checked on every build (backlog #996)

### Task 1: `--done-when` on the writer

**Files:** Modify `scripts/session-state.py`, `scripts/mutations/session-state.json`,
`scripts/mutations/expected_mutations.py`, and the living docs Step 6 finds.

**Interfaces:**
- Consumes: `parse_after`, `_after_list`, `ledger_set_after`, `ADD_NEEDS_AFTER` (existing).
- Produces: `DONE_WHEN_NONE`, `ADD_NEEDS_DONE_WHEN`, `parse_done_when`, `_ref_strings`, `ledger_set_done_when`,
  `ledger_add` (its new `done_when` keyword).

**FAILS IF:** `--add` without `--done-when` writes an entry; or `--done-when 'when the PR merges'` is stored.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | The flag is required | `--add` with every other flag and no `--done-when` | exit 2, `ADD_NEEDS_DONE_WHEN` on stderr, the ledger's bytes unchanged |
| 2 | Refs are stored as strings, `after`'s form | `--done-when 'PR #7, backlog #9'`, then `'backlog #3'` in the same case | `["PR #7", "backlog #9"]`, then `["backlog #3"]` |
| 3 | `none` is stored as an empty list, and the key is present | `--done-when none` | `"done_when": []` |
| 4 | Prose is refused | `'when PR 7 merges'`, `'#7'`, `'PR #7,backlog #9'` | exit 2 each, nothing written |
| 5 | A plan task is refused by name | `'plan x Task 3'` | exit 2, the text contains `backlog #999` |
| 6 | The setter keeps every other key | `--set-done-when ID 'PR #8'` on a fixture entry, twice with two values | only `done_when` differs; `at` is byte-identical |
| 7 | The setter on an unknown id | `--set-done-when nope 'PR #8'` | exit 1 |
| 8 | Refusal comes before the lock | row 1's world with the lock file made unwritable | still exit 2 with row 1's text, not a lock error |
| 9 | An entry written before this plan still parses | a fixture line with no `done_when` key | `_parse` returns it; `render` prints it unchanged |
| 10 | A ref given twice is refused | `'PR #7, PR #7'` | exit 2, nothing written |
| 11 | The entry's own thread ref is ALLOWED | `--thread '- PR #7 …' --done-when 'PR #7'` | written, `["PR #7"]`; the same ref as `--after` is still refused (the existing case, unchanged) |

- [ ] **Step 1:** Add rows 1–11 as cases beside the backlog #650 `--set-after` cases.
- [ ] **Step 2:** Run the self-test. Expected: rc 1, the new cases red on a missing name or flag (row 11's
      second half is green already).
- [ ] **Step 3:** Implement. `parse_done_when` calls `parse_after`; it does not copy the regex. Move the duplicate
      check of `_after_list` into `_ref_strings`; `_after_list` calls it, and its existing cases stay green.
- [ ] **Step 4:** Run the self-test. Expected: rc 0.
- [ ] **Step 5:** Manifest entries:

| Edit | Case that must go red |
|---|---|
| `--add` treats a missing `--done-when` as `none` | row 1 |
| `parse_done_when` returns `[]` for any text that fails the grammar | row 4 |
| the plan-task test is removed | row 5 |
| `ledger_set_done_when` rewrites `at` | row 6 |
| `ledger_add` drops the key when the list is empty | row 3 |
| `_ref_strings`'s duplicate test is removed | row 10 |

- [ ] **Step 6:** Update every existing `--add` call in the script's own cases, and the usage text in the
      docstring. Find every living caller and example with
      `grep -rn -- '--add' scripts .claude/commands .claude/hooks docs CONTEXT.md` (r1 R1-CL-13: recursive, and
      `CONTEXT.md` and `docs/memory/` included). Skip, and name in the report, the hits under `docs/reviews/`,
      `docs/superpowers/`, `docs/marketplace/` and generated `docs/explainers/*.html` (records, not instructions).
      Every other hit that shows a `session-state.py --add` command gets an explicit `--done-when`.
- [ ] The standard per-task footer.

### Task 2: The evaluator

**Files:** Modify `scripts/goal-tree.py`, `scripts/mutations/goal-tree.json`, `scripts/mutations/expected_mutations.py`.

**Interfaces:**
- Consumes: `_declared_blockers`, `declared_prerequisites`, `_blocker`, `merge_when` (existing).
- Produces: `DW_MET`, `DW_OPEN`, `DW_UNREAD`, `DW_DEAD`, `DW_NONE`, `eval_done_when`.

**FAILS IF:** a build with BOTH the merged log and `gh` unread returns `met` for any PR ref; or a ref to a PR
number reads met because a backlog row of the same number is closed; or an OPEN backlog row reads met. (r1
R1-CL-11, Codex 3: with only `gh` unread, a PR on master's merged log reads met — correctly, row 8b.)

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | No declaration | no key; then `[]` | `DW_NONE` both |
| 2 | All refs landed | a merged PR and a closed row | `DW_MET`; the evidence names both, and the PR's merge time |
| 3 | One ref still open | a merged PR and an open PR | `DW_OPEN`; the evidence names only the open one |
| 4 | A fated row is blocked, as of this build | a row `row_fates` gives `("superseded", …)`; then one `("withdrawn", …)` | `DW_DEAD` both; the evidence is `backlog #N <fate word>`, never `done`, and holds no `never` |
| 5 | Kind is part of identity | `PR #40` declared; backlog row 40 closed, PR 40 open. Then the reverse | `DW_OPEN` both ways |
| 6 | Driven at two inputs in one case | the same entry against a source where its PR is open, then merged | `DW_OPEN`, then `DW_MET` |
| 7 | A PR closed without merging | `_pr_state` gives `closed` | `DW_DEAD` |
| 8 | `gh` and the merged log both unread | `errors["merged"]` and `errors["gh"]` set, `merged_by_pr` `None` | `DW_UNREAD` |
| 8b | Only `gh` unread, the PR on the merged log | `errors["gh"]` set, PR in `merged_by_pr` | `DW_MET`; a PR NOT on the log reads `DW_UNREAD` in the same case |
| 9 | The backlog unread | `closed_rows` and `fates` `None`; a PR ref beside it is merged | `DW_UNREAD` |
| 10 | A row number that is not in Items | `backlog #99999` against a read backlog | `DW_UNREAD` (`state not read`, as `after` shows it), never `DW_MET` |
| 11 | A PR past `gh`'s list limit | `_pr_state` gives `notfound` | `DW_UNREAD`, never `DW_DEAD` |
| 12 | Unread beats dead beats open | one ref of each | `DW_UNREAD` |
| 13 | An OPEN row | a row in `fates` with value `None`, not in `closed_rows` | `DW_OPEN` |
| 14 | A row on an open branch | a row in `branch_rows` | `DW_OPEN` |
| 15 | A damaged value never crashes | `"PR #7"` (a string, not a list); then `[["PR", 7]]`; then `[7]` | `DW_UNREAD` each, the evidence naming the cleaned value |
| 16 | A FALSY damaged value is damaged, not undeclared | `null`, `false`, `0`, `""`, `{}`, one case; beside them the key absent and `[]` | `DW_UNREAD` each of the five; `DW_NONE` for the absent key and for `[]` (r2 Codex 3) |

- [ ] **Step 1:** Add rows 1–16 as cases. Each builds its own `src` with the existing fixture builder, in the
      REAL shapes: `fates` holds every Items row (`None` for a live one), as `row_fates` returns it.
- [ ] **Step 2:** Run the self-test. Expected: rc 1 on a missing name.
- [ ] **Step 3:** Implement from the reference above. `gt.` prefixes drop; nothing else changes. `_blocker` is not
      edited.
- [ ] **Step 4:** Run the self-test. Expected: rc 0.
- [ ] **Step 5:** Manifest entries:

| Edit | Case that must go red |
|---|---|
| `unread` maps to `DW_OPEN` | row 8 |
| the final loop tries `DW_OPEN` first | row 12 |
| `abandoned` maps to `DW_MET` | row 4 |
| the loop returns at the first met ref | row 3 |
| `eval_done_when` reads `n in src["fates"]` as met, bypassing `_blocker` (round 0's copy) | row 13 |
| the `_declared_blockers` call is replaced by a bare `[(k, int(n)) for k, n in …]` unpacking | row 15 |
| the `DW_NONE` guard is `if not entry.get("done_when")` (round 0's and round 1's) | row 16 |

- [ ] The standard per-task footer.

### Task 3: The seam at the end of `collect`, and the one sentence

**Files:** Modify `scripts/goal-tree.py`, `scripts/mutations/goal-tree.json`, `scripts/mutations/expected_mutations.py`.

**Interfaces:**
- Consumes: `eval_done_when`, `collect`, `derive`, `derive_thread`, `_checkout_facts`, `ledger_threads`,
  `needs_from_ledger`, `agenda_digest`, `is_parked`, `idle_days`, `consolidate`, `_ledger_owed` (existing or Task 2).
- Produces: `settle_ledger`, `ledger_entries`, `mark_needs`, `_entry_ref`, `_ledger_dw`, `_done_item`, `done_note`,
  `age_text`, `not_verified`, `NOT_VERIFIED`, `_ledger_since`, the `src` key `ledger_done`, the snapshot keys `dw`
  and `looks_done` (top level and per thread).

**The seam.** The last statement of `collect` becomes `return settle_ledger(src)`. That is the ONLY call. `main`
gets every `src` from `collect` (its two calls, one before `record_agenda` and one before `derive`), so `derive`,
`derive_agenda` and `record_agenda` are all handed a settled `src`. No function downstream partitions, filters or
caches a verdict; there is no `src["dw"]` and no `flying` predicate.

**Who reads the ledger — the whole list.** Every production read of `src["ledger"]` in `goal-tree.py` at
`f37b00c0f`, from `grep -n 'src\["ledger"\]'`. This table is the INDEPENDENT LITERAL of row 12.

| Reader | What it does with the entries | After this task it reads | Edit |
|---|---|---|---|
| `derive_thread`: `flying_here` (the ✅-Status override) | is live work naming this leaf? | `src["ledger"]` | none |
| `derive_thread`: `naming` → `entries`, `blockers`, `parked`, `flying` | the thread's in-flight clause, waits, owed reasons, worktrees | `src["ledger"]` | none to the read; the `entries` builder merges `_ledger_dw` |
| `derive`: `unnamed` → `placed`, `inflight_loose`, `parked_loose` | work under a goal, under no goal, parked | `src["ledger"]` | none to the read; each builder merges `_ledger_dw`, and `parked_loose` merges `_ledger_since` |
| `derive`: the second `parked_loose` loop (a parked entry whose threads all landed) | parked work | `src["ledger"]` | the builder, as above |
| `derive_agenda` → `derive_thread(…, by_row=True)`, from `main` and from `record_agenda` | an agenda step's state and detail | `src["ledger"]` | NONE (r3 F2) |
| `derive`: `resolve_ledger` | a goal written before a rename | BOTH lists | resolves `ledger_done` too |
| `derive`: `ledger_threads` | which threads the ledger hangs | `ledger_entries(src)` | a met entry's declared thread still hangs (row 16) |
| `derive`: the `ref_problems` loop | a goal that disagrees with the refs | `ledger_entries(src)` | a problem with a declaration is a problem whatever the verdict |
| `_checkout_facts`: `decl` | which entries declare each checkout | `ledger_entries(src)` | row 14 |
| `collect`: `measure_worktrees`, `needs_from_ledger` | measure every declared worktree; build NEEDS YOU | the whole ledger, BEFORE the seam | none: they run before `settle_ledger` |

Five readers need no edit to stop seeing a met entry; four ask for every entry by name. A reader added later
that subscripts `src["ledger"]` gets the safe answer without knowing this plan exists.

Then, reading `src.get("ledger_done")`:

- `derive_thread` sets `t["looks_done"]` to `[_done_item(e, src) …]` for the done entries that name the thread, by
  the predicate `naming` uses (`_ledger_refs(e) & _thread_refs(t)`), sorted by id; the key only when non-empty;
- `derive` sets the top-level `looks_done` from the done entries that `unnamed`'s own predicate would have kept
  (no thread ref matches, and not `waits_on_owner`), each with `goal` when it names a declared goal. A done entry
  goes exactly where its live twin would have gone, in a parallel list;
- a done entry that `waits_on_owner` and names no thread is in NEITHER `looks_done`: it is in NEEDS YOU, with its
  `dw` (P7). One that waits on the owner AND names a thread is in that thread's `looks_done` and in NEEDS YOU,
  as its unmet twin is in that thread's `entries` and in NEEDS YOU today (r3 L2: stated, not changed);
- a `DW_DEAD` entry is live; `derive` adds one line naming its id to `ledger_problems`;
- `changes()` reads both `looks_done` lists, so an id moving there prints `looks done (done-when met): <id>`, not
  `no longer in flight`;
- `agenda_digest`'s stray-checkout note says the truth for a checkout whose declaring entry looks done. Today's
  note is `its ledger entry <ids> is listed nowhere on this page (…)`; for the ids found in either `looks_done`
  list it reads `its ledger entry <ids> looks done (done-when met) — this checkout is still active`. The line
  stays in Running now. `listed` is NOT widened and `looks_done` carries no worktree (r3 F1): a checkout that is
  still building under a `DONE?` entry is exactly what the owner must see before closing it (Review Focus 3).

The sentence `done_note` prints, by verdict. `<age>` is `age_text(item.get("since"), now)`, computed at render time;
the snapshot never stores it (r1 R1-CL-2: the round-0 text named "the helper the ledger lines already use", and
there is none — `idle_days` is the existing helper, and `_age_hours` takes full stamps only).

| Verdict (`dw[0]`) | Sentence |
|---|---|
| `DW_MET` | `DONE? (<evidence>) · recorded <age> ago · close: session-state.py --done <id>` |
| `DW_OPEN` | `⏳ in flight · checked: <evidence>` |
| `DW_UNREAD` | `⏳ in flight · done-when NOT READ (<evidence>)` |
| `DW_DEAD` | `⚠ done-when blocked: <evidence> (as of this build) · re-declare: session-state.py --set-done-when <id> …` |
| no `dw` | `NOT VERIFIED — hand-written <age> ago, nothing checks it` |

**FAILS IF:** a met entry still turns its thread's state to `inflight`, still appears in the agenda's Now or Owed,
an agenda STEP's detail, the owed-idle lines, `inflight_loose` or `placed` (unparked), or still supplies a live
thread's wait, owed reason, blocker or running worktree; or a met entry under NEEDS YOU leaves it; or a building
checkout a met entry declares is hidden, or called UNDECLARED, or called `listed nowhere`; or a ledger item whose
entry has an `at` renders `age NOT READ`.

Every case below that holds a declared entry builds its `src` and passes it through `settle_ledger`, as `collect`
does. Rows 11 and 13 are the two that do not trust that sentence.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | A met entry stops flying on its thread | a thread whose only ledger entry is met, its PR merged | the thread's state is `merged`, no ` · in flight: ` clause, `inflight` false; the entry is in `t["looks_done"]` with `dw[0] == "met"`, and `t` has no `entries` key |
| 2 | The same entry, not met | row 1's world with the PR open | the clause is present, `dw[0] == "open"`. Rows 1 and 2 are ONE case |
| 3 | A met unnamed entry is kept, as looks-done | an entry under a declared goal, no thread, met; beside it one whose `goal` was written before a rename | absent from `placed` and `inflight_loose`; both in `looks_done` with `dw`, and `goal` holding the CURRENT node |
| 4 | A NEEDS YOU entry stays | a `WAITS-ON-OWNER:` entry naming no thread, met | still in `needs`, with `dw`; its `text` and `identity` byte-identical to an undeclared twin's; in neither `looks_done` |
| 4b | …also when consolidated | row 4's entry merged by `consolidate` into a backlog row item | the `also` sub-item carries `dw` |
| 4c | The id is matched as it was written | row 4's entry with an id `clean` changes (a doubled space; then 70 characters) — two ids, one case; then two entries whose ids clean to ONE ref, one met and one open | the item carries `dw` for each of the first two; the collided item carries NO `dw` (r3 L1) |
| 5 | A dead done-when is a problem line | a PR closed unmerged | `dw[0] == "dead"` on the entry, which is still in `entries`, and one line in `ledger_problems` naming its id |
| 6 | An entry with no key | an old-shape entry | no `dw`; state and place unchanged from today; `done_note` gives the NOT VERIFIED sentence |
| 6b | A met entry is never NOT VERIFIED | row 3's entry | `done_note` holds `DONE?` and does not hold `NOT VERIFIED` (r1 Codex 8) |
| 7 | A parked, met entry stays where it goes today | `is_parked` true and met: one under a declared goal, one under no goal, one a thread names — one case | all three still in `src["ledger"]` after `settle_ledger`; the first in `placed` with `parked: true`, the second in `parked_loose`, the third in that thread's `entries`; each with `dw` and `since`; none in either `looks_done`; none counted as flying (the agenda skips a parked `placed` item) (r2 Codex 6) |
| 8 | No declared entry anywhere | today's fixture tree, settled | `settle_ledger` returns a `src` with no `ledger_done` key and an equal `ledger`; the snapshot has no `dw` and no `looks_done` key at any level; with the `since` key removed from parked and NEEDS YOU ledger items (the one stated exception), its fingerprint equals the literal recorded before this task; and it differs from that literal ONLY by those keys |
| 8b | No age in the snapshot | one tree with declared entries of every verdict, derived at two `now`s a day apart | equal fingerprints |
| 9 | Every flying reader agrees | one tree with a met unnamed entry and a met thread-named entry | `agenda_digest`'s Now and Owed hold neither id; `owed_idle_lines` holds neither; `bucket` of the thread is not the in-flight bucket; `changes()` from the unmet tree to the met one prints `looks done (done-when met): <id>` and no `no longer in flight` line for it |
| 9b | A MIXED thread: one met entry, one open | a thread with an open PR named by two entries: A met (its own `done_when` PR merged), with a declared wait, an `until`, an `after` ref and a building worktree; B open, with none of those | the thread is still in the agenda's Now; its item's `waits`, `since`, `until`, `blockers` hold only B's; it is not `running` by A's worktree; `t["looks_done"]` holds A, `t["entries"]` holds only B (r2 Codex 1) |
| 10 | Age that cannot be read | an item with no `since` | `age NOT READ` in the sentence; never `0`; no `KeyError` |
| 10b | Age is carried to every ledger item | one entry with `at` and one without, at each of: a parked item in `placed`, `parked_loose` (both appends: unnamed, and on a landed thread), a NEEDS YOU item, a NEEDS YOU `also` sub-item, an item of each `looks_done` | the first's `done_note` holds its age in days; the second's holds `age NOT READ` (r2 Codex 5) |
| 11 | THE TWIN — the class, not a consumer | the reference block's world: met A (a wait, an `until`, an `after`, a building worktree) and open B on one thread, met M under a goal, met parked P; and its twin with A and M deleted from the ledger. The key set removed before comparing is a LITERAL in the case: `looks_done` (both levels) and each checkout's `declared` | `derive` of the two is equal after that removal; `derive_agenda` of the two is equal with NOTHING removed, for an agenda whose step names the thread's PR and one whose step names a row; `agenda_digest` is equal but for the one Running-now line of row 14; and the CONTROL in the same case — the world never settled — is NOT equal to the twin in `derive_agenda` (the reference block's line 5) |
| 12 | The identity case: who may read the ledger | the table above as a literal of (function, `ledger` or `all`), against an AST walk of the module outside `self_test`: every function that subscripts or `.get`s `"ledger"` on a name `src`, and every function that calls `ledger_entries` or reads `"ledger_done"` | equal as sets, per column. A function that reads one and is in no row FAILS the case by name; so does one the literal names that no longer reads it |
| 13 | End to end, through `main` (r3 F2) | a fixture repository and an injected `run`, as the existing `main`-driven cases build them: a ledger entry A, met, with a declared wait, naming backlog row R; an agenda whose step declares `status: backlog #R`; `main(["--snapshot", "--print"])`, then `main(["--record-agenda", …])` and the recorded states | the printed agenda step holds neither A's `what` nor A's wait; A's line holds `DONE?`; the recorded step state equals the one recorded for the twin ledger without A. This is the only case that does NOT call `settle_ledger` itself |
| 14 | A building checkout of a met entry (r3 F1) | row 11's world: A declares the worktree, the checkout is building at the reader's clock | `checkouts_active` holds it with `declared == ["A"]`; `agenda_digest` shows ONE Running-now line for it, labelled `declared by A`, its note holding `looks done (done-when met)` and not `listed nowhere`, never `UNDECLARED`; the thread's own item is not `running` by it. Then the same checkout quiet: no line |
| 15 | The seam is idempotent, and a verdict can go back | `settle_ledger` twice on row 11's world; then the settled `src` with A's PR no longer merged, settled again — one case, two inputs | the second result equals the first; then A is back in `ledger`, in file order, and `ledger_done` holds only M |
| 16 | A met entry's own thread still hangs | an entry whose `thread` is declared only in the ledger (no line in `docs/goal-threads.md`), met | the goal still holds that thread, with the `declared in the ledger` clause and `t["looks_done"]` holding the entry; a second entry claiming the same ref is still refused in favour of the id that sorts first, met or not |

- [ ] **Step 1:** Record the fingerprint of the existing fixture tree for row 8 BEFORE any edit, by running
      the existing `fingerprint` function on it, and paste the value into the case as a literal.
- [ ] **Step 2:** Add the rows. Run. Expected: rc 1.
- [ ] **Step 3:** Implement, in this order, running the self-test after each: (a) `_entry_ref` and `_ledger_since`,
      pure moves — the suite stays green and row 8's fingerprint literal still matches; (b) `ledger_entries`,
      `settle_ledger` without `mark_needs`, and the `return settle_ledger(src)` in `collect`, from the reference
      block (`gt.` prefixes drop) — rows 1, 9, 9b, 11, 13 and 15 turn green on the placement alone; (c) the four
      `all` readers of the table; (d) `_ledger_dw`, `_done_item`, both `looks_done` lists, `mark_needs`; (e)
      `done_note`, `age_text`, `not_verified`, the stray note, `changes()`'s `looks done` line.
- [ ] **Step 4:** Run. Expected: rc 0.
- [ ] **Step 5:** Manifest entries:

| Edit | Case that must go red |
|---|---|
| `settle_ledger` keeps a met, unparked entry in `ledger` | rows 1–2, and row 11 |
| `collect` returns `src` without calling `settle_ledger` | row 13 |
| `settle_ledger` moves a met PARKED entry to `ledger_done` | row 7 |
| `settle_ledger` partitions `src["ledger"]` alone, dropping an earlier `ledger_done` | row 15 |
| `settle_ledger` evaluates against a `src` with `errors["merged"]` set and `merged_by_pr` `None` (the sever: every PR ref reads unread, which is what `_pr_state` returns today for such a `src`; r1 R1-CL-12 — an empty `src` raises `KeyError`) | row 1 |
| `_checkout_facts` reads `src["ledger"]`, not `ledger_entries(src)` | row 14 |
| the stray note says `listed nowhere` for a looks-done entry | row 14 |
| `ledger_threads` is given `src["ledger"]` only | row 16 |
| `derive` does not resolve `ledger_done` through `resolve_ledger` | row 3 |
| `derive_thread` does not set `looks_done` | row 1 |
| a met unnamed entry is dropped instead of going to the top-level `looks_done` | row 3 |
| the top-level `looks_done` keeps a `waits_on_owner` entry | row 4 |
| `settle_ledger` does not call `mark_needs` | row 4 |
| `mark_needs` skips `also` sub-items | row 4b |
| `mark_needs` matches the raw id, not `_entry_ref` | row 4c |
| `mark_needs` attaches `since` only where it attaches `dw` | row 10b |
| `parked_loose`'s items drop `_ledger_since` | row 10b |
| a parked, met, goal-declared entry is moved to `parked_loose` | row 7 |
| `_ledger_dw` sets `dw` for `DW_NONE` too | row 8 |
| the age is stored in the snapshot evidence | row 8b |
| `done_note` returns the NOT VERIFIED sentence for a met item | row 6b |

**The retreat — written before round 4 reads this.** The redesign is a bet that the class is gone. It has FAILED
if round 4 (or any later reading of this plan, or Task 3's build) shows ONE of:

1. a reader of `src["ledger"]`, or of a snapshot key built from it, that still shows a met, unparked entry as work
   in flight, waiting, owed or running — in any section, the agenda steps included;
2. a met entry that this design LOSES from somewhere it must be — no `DONE?` line, no NEEDS YOU item, a building
   checkout hidden or called UNDECLARED — at a site the reader table above does not already name;
3. row 11 cannot be written as stated: the twin comparison needs a key removed that is not in its literal, or a
   reader needs its own filter to pass it.

Then no fourth patch is written. The fallback is fixed now: S1 ships WITHOUT placement. `settle_ledger`, the
`ledger_done` key and both `looks_done` lists are deleted from this plan; a met entry stays exactly where it is
today and its line reads `⏳ in flight · DONE? (<evidence>) …` — the verdict as an ANNOTATION beside the in-flight
claim, every other sentence of the table unchanged. Tasks 1, 2, 4 (the sentence at every site), 9 and the whole of
S2 (backlog #1000's NOT VERIFIED and NOT READ marks) ship as written. Backlog #996's reclassification — a met
entry leaving the in-flight counts — is deferred to its own plan and its own backlog row, and the pull request
says in plain words that the row's *Fails if* line is NOT met by what merged.

- [ ] The standard per-task footer.

### Task 4: Text and page print the sentence, everywhere a ledger entry shows

**Files:** Modify `scripts/goal-tree.py`, `scripts/mutations/goal-tree.json`, `scripts/mutations/expected_mutations.py`.

**Interfaces:**
- Consumes: `done_note`, `age_text` (Task 3), and the snapshot keys `dw` and `looks_done`.
- Produces: no new name.

A ledger entry is printed at these sites. This list is an INDEPENDENT LITERAL in the case, not read from the code
(r1 R1-CL-6, Codex 9: round 0 missed the thread's `entries`, the owed-idle lines and the timeline):

| Site | Snapshot key read | Function |
|---|---|---|
| a thread's in-flight clause and its DONE? clause | `t["entries"]`, `t["looks_done"]` | `tree_blocks`, `tree_lines`, the page's thread row |
| under its goal | `placed` | `tree_blocks`, the page |
| `IN FLIGHT, UNDER NO GOAL` | `inflight_loose` | `tree_lines`, the page |
| LOOKS DONE (new) | `looks_done` | `tree_lines`, the page |
| the parked group | `parked_loose` | `tree_lines`, the page |
| the agenda's Now, Owed and Running items | `t["entries"]`, `placed`, `inflight_loose` | `agenda_digest`, `agenda_html` |
| NEEDS YOU | `needs` | `needs_html`, `render_text` |
| the owed-idle lines (id only) | the agenda items | `owed_idle_lines` |
| the timeline (id only) | `inflight_loose`, both `looks_done` lists | `changes` |
| a Running-now checkout line (id only) | `checkouts_active`, both `looks_done` lists | `agenda_digest` |

The last three print an id and a change, an idle reason or a checkout's state, not a status claim of the entry's
work. Their assertion is structural (Task 3 rows 9 and 14: a met entry is not among them as flying, and its
building checkout is named as looking done), not the sentence.

**FAILS IF:** any of the first seven sites prints a ledger entry without one of the five sentences; or the page's
legend does not define `DONE?` and NOT VERIFIED.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Every site, every VALID verdict | per site, the scenarios that can occur there (met only at the thread's DONE? clause, LOOKS DONE, a parked item — in `parked_loose`, or in `placed` with `parked: true` (r2 Codex 6) — and NEEDS YOU; every unmet verdict and no-`dw` at the flying sites) — a table of (site, verdict) pairs in the case | for each pair, the rendered text holds that verdict's sentence beside that entry's id; the same for the HTML |
| 2 | The bare glyph is gone | row 1's snapshots | no ledger entry's line holds `⏳` without `checked:` or `NOT READ` after it |
| 3 | The identity case | the literal's key column against a scan of every renderer function that subscripts or `.get`s `inflight_loose`, `placed`, `parked_loose`, `looks_done`, `needs` or `entries` | a function that reads one and is in no row of the literal fails the case by name. Bound: a renderer that reads only an item ALREADY transformed by `agenda_digest` is not seen by the scan; row 1 covers the agenda's rendered output instead |
| 4 | The HTML is well formed | row 1's pages | an explicit tag stack over `html.parser` events: every start tag but the void ones is closed, in order (r1 Codex 8: the parser alone accepts unclosed tags); the evidence is escaped (an evidence string holding `<` is the fixture) |
| 5 | The legend | the page and `--print` | one line each defining `DONE?` and `NOT VERIFIED` |
| 6 | `DONE?` entries are counted in the header | 2 met entries, one in `looks_done`, one thread-named | the agenda recap says `2 look done — close or re-declare them`; with 0 the clause is absent |
| 7 | An old logged snapshot | a snapshot written before S1 (no `dw` anywhere) rendered by the new code | every ledger line reads NOT VERIFIED (r1 R1-CL-14) |

- [ ] **Step 1:** Add rows 1–7. Run. Expected: rc 1.
- [ ] **Step 2:** Implement. Each site calls `done_note`; none builds the sentence itself.
- [ ] **Step 3:** Run. Expected: rc 0.
- [ ] **Step 4:** Manifest: for EACH of the first seven sites, one entry that makes that site print the entry's
      text without `done_note` → row 1; one that drops `html.escape` on the evidence → row 4; one that leaves a
      tag of the LOOKS DONE block unclosed → row 4; one that removes the legend line → row 5.
- [ ] The standard per-task footer.

### Task 5: The replay — backlog #996's acceptance

**Files:** Modify `scripts/goal-tree.py` (one case and its fixture), `scripts/mutations/goal-tree.json`,
`scripts/mutations/expected_mutations.py`.

**Interfaces:**
- Consumes: `done_note`, `eval_done_when`, `settle_ledger` (Tasks 2–3). The fixture's `src` is passed through
  `settle_ledger` before `derive`, as `collect` passes every real one.
- Produces: the case `backlog #996 replay`.

The fixture is nine entries, `replay-1` … `replay-9`, with invented `what` text, and a constructed `src`. Their
`done_when` mirrors P1's MEASURED split of the nine real entries, declared as honestly as each record allows (r1
R1-CL-4, Codex 2):

| Entries | The real entry's record | `done_when` | Source state | Hung |
|---|---|---|---|---|
| `replay-1` … `replay-3` | refs in `thread`, all landed | one PR (replay-3: one PR and one row) | merged; closed | on a thread each |
| `replay-4` | refs in `thread`, all landed | one PR | merged | under a declared goal, no thread |
| `replay-5`, `replay-6` | refs only in prose, landed | the prose's refs, declared (replay-6: two PRs) | merged | under no goal |
| `replay-7` … `replay-9` | no checkable ref | `none` | — | under no goal |

**FAILS IF** (the row's own line): any of the nine renders `⏳ in flight`.

| # | Behavior | Expected |
|---|---|---|
| 1 | The acceptance | replay-1 … replay-6 render the `DW_MET` sentence in text and in HTML; replay-7 … replay-9 render NOT VERIFIED; none of the nine holds `⏳`; `--done` was never called and the fixture ledger's bytes are unchanged after the build |
| 2 | The adjacent negative | the same nine against a `src` where each declared entry's LAST ref is one step short (PR open; row open) | replay-1 … replay-6 render `⏳ in flight · checked:` and none renders `DONE?` |
| 3 | The undeclared control — what the owner sees on day one | the nine with the `done_when` key removed | all nine render NOT VERIFIED; none `DONE?`, none bare `⏳` |

- [ ] **Step 1:** Add the fixture and rows 1–3. Run. Expected: rc 0 already if Tasks 1–4 are right; then prove
      the case can fail: apply Task 3's first manifest edit by hand (`settle_ledger` keeps a met entry in `ledger`), watch row 1 go
      red through replay-1 … replay-3 (thread-hung), revert.
- [ ] **Step 2:** Manifest: `eval_done_when` returns `DW_MET` whenever any ref is met → row 2.
- [ ] **Step 3 (NOT a gate; a recorded observation):** in the MAIN checkout, run `python3 scripts/goal-tree.py
      --snapshot --print` and paste into the task report, with the commit it ran at, the count of ledger lines
      by sentence. Do not paste entry text.
- [ ] The standard per-task footer.

### Task 9: Re-declare the live entries — [COORDINATOR], after S1 merges

Numbered 9 so S2's numbers do not move; it runs between S1's merge and S2's first task.

**Files:** none tracked. It writes `.claude/inflight.jsonl` in the main checkout through `session-state.py`.

**Interfaces:**
- Consumes: `ledger_set_done_when` (Task 1), through `session-state.py --set-done-when`.
- Produces: no name.

⚑ The owner-visible fork (see *What the owner sees*): recommended, re-declare. If the owner declines, this task
is skipped and the Bounds' "not migrated" line stands as the answer.

- [ ] **Step 1:** For each live entry, read its record and declare refs only where a PR or backlog row IS its
      finish line; otherwise `none`. Never infer from a ref merely mentioned (P1's measurement: three entries
      left open had refs that all landed).
- [ ] **Step 2:** Run `python3 scripts/goal-tree.py --snapshot --print` and record, by sentence only, the count
      of ledger lines (`DONE?`, checked, NOT READ, blocked, NOT VERIFIED). No entry text.
- [ ] **Step 3:** Each entry that reads `DONE?` is shown to the owner as a close candidate; none is closed here.

---

# Slice S2 — every other line says where its status came from (backlog #1000)

### Task 6: The provenance table and the mark on hand-written claims

**Files:** Modify `scripts/goal-tree.py`, `scripts/mutations/goal-tree.json`, `scripts/mutations/expected_mutations.py`.

**Interfaces:**
- Consumes: `not_verified`, `age_text` (Task 3).
- Produces: `PROVENANCE`.

`PROVENANCE` names every KIND of line the tree prints and its class. The starting table, which the executor
checks against the renderers in Step 1 and extends:

| Line kind | Class | What it prints |
|---|---|---|
| a thread's state from a PR or a row | `derived` | unchanged |
| a ledger entry | by its `dw` (S1) | S1's sentence |
| a wait word, from the threads file or the ledger's `waits` | `hand` | `(declared · NOT VERIFIED)` (P11) |
| an agenda step with no status source (`FREE`) | `hand` | the step, then `NOT VERIFIED — ticked by hand <age> ago` when ticked; `NOT VERIFIED — hand-written <age> ago, nothing checks it` when not |
| the agenda's focus line and its recap | `hand` | the mark, with the age of the agenda record |
| a plan's ticked count | `hand` | `(<ticked>/<total> ticked by hand · NOT VERIFIED)` |
| a goal node's `state:` word | `hand` | the mark, once per node line |
| a thread title, a goal's name and `for:` line, an ask's question | `label` | unchanged (P10) |

**FAILS IF** (the row's own line): any rendered line of class `hand` lacks `NOT VERIFIED`.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Every hand kind carries the mark | one snapshot with one line of each `hand` kind, from an INDEPENDENT literal list of the kinds in the case | text and HTML: each such line holds `NOT VERIFIED` |
| 2 | No derived line carries it | the same snapshot | no `derived` line holds the mark (the adjacent negative: a thread with a merged PR and a wait word carries it only inside the wait clause) |
| 3 | The identity case | the literal list against `PROVENANCE`'s `hand` keys | equal as sets; a kind added to one and not the other fails by name |
| 4 | A `FREE` step, ticked and unticked | one agenda, two steps | the two wordings above |
| 5 | Age comes from the record | the same agenda recorded at two times, one case | two different ages |
| 6 | An age that cannot be read | a record with no time | `NOT VERIFIED — hand-written, age NOT READ, nothing checks it`; never `0 min ago` |
| 7 | An old logged snapshot's `(declared)` | a snapshot logged before S2, whose stored detail ends `(declared)` | rendered as `(declared · NOT VERIFIED)` when the renderer builds the tag; where the old text is stored whole in the detail, it renders as stored — the bound below |

- [ ] **Step 1: The census.** List every string a renderer takes from a hand-written source: read `tree_blocks`,
      `tree_lines`, `render_text`, `agenda_digest`, `agenda_html`, `needs_html`, `render_page`. Any kind missing
      from the table above is added to `PROVENANCE` AND to the case's literal, and named in the task report. If a
      kind fits no class, STOP and report: that is a decision.
- [ ] **Step 2:** Add rows 1–7. Run. Expected: rc 1.
- [ ] **Step 3:** Implement. **Step 4:** Run. Expected: rc 0.
- [ ] **Step 5:** Manifest: one entry per `hand` kind that removes its mark → row 1; one that adds the mark to
      a derived thread line → row 2; one that prints `0 min ago` for an unread age → row 6.
- [ ] **Step 6:** The existing cases that assert `(declared)` at the end of a detail are updated to the new
      tag in the same commit; count them before and after and report both numbers. Record in the report whether
      the tag is built at render time or stored in `detail` (row 7's bound, r1 R1-CL-14).
- [ ] The standard per-task footer.

### Task 7: An unread source is said, in every section it feeds

**Files:** Modify `scripts/goal-tree.py`, `scripts/mutations/goal-tree.json`, `scripts/mutations/expected_mutations.py`.

**Interfaces:**
- Consumes: `not_read_line`, `collect`, `NEEDS_SOURCES`, `ANSWERED_KEY` (existing).
- Produces: `UNREAD_AUDIT`.

The audit table, rewritten from `collect` at `10e895fc3` (r1 R1-CL-8, Codex 6). Two kinds of unread mark exist,
and the case's literal holds both, in two columns:

| Unread mark | Kind | Scope | Sections that must print `NOT READ` or `CANNOT RUN` with the reason |
|---|---|---|---|
| `errors["merged"]` (the fetch or `git log origin/master`) | errors key | both | every thread line whose state needs it; the header |
| `errors["gh"]` | errors key | both | the same; open-PR lines |
| `errors["ledger"]` | errors key | both | the in-flight groups; the agenda's Now; NEEDS YOU |
| `errors["backlog"]` (set through `collect`'s loop variable `key`) | errors key | both | NEEDS YOU |
| `errors["asks"]` | errors key | both | NEEDS YOU |
| `errors["documents"]` | errors key | both | NEEDS YOU (`NEEDS_SOURCES`; round 0 mapped it to the plans block, wrongly) |
| `errors[ANSWERED_KEY]` (`"answered asks"`) | errors key | both | NEEDS YOU's answered mark (`needs_mark_not_read`) |
| `errors["plans"]` | errors key | both | the plans block |
| `src["fates_error"]` (then `closed_rows` is `None` too) | src key | both | every row-keyed thread; every `backlog` done-when |
| `src["branch_rows_error"]` | src key | both | every row-keyed thread |
| `src["checkouts_error"]` | src key | both | Running now |

`Scope` is `both` (text and HTML) or `print` (the `--print` text only; the HTML must NOT carry it). Task 7 ships
no `print` row. Task 8 ADDS one, `src["behind_error"]`, scope `print`, section "the behind-master line", in the
same commit that adds the assignment to `collect`. A `print` row's seam is NAMED in the literal: `behind_line`, a
function of `src` that `main` prints beside `render_text`. It is not a renderer of the snapshot, because the
snapshot must not hold the count (P12: the page is built from the same snapshot, and so is the fingerprint) — r3
F3: round 2 said "in `--print` text" and named no function that could put it there — so row 3 stays green across Task 8 (r2 Codex 2: without it,
the src-key column no longer equals `collect`'s assignments the moment Task 8 lands). The agenda log is read
outside `collect`; it is a separate literal row checked by its own case (row 5).

**FAILS IF:** with any one source unread, a section it feeds is empty, absent, or reads `none` / `nothing needs
you`.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Each source alone | for each row of the literal, a `src` with only that mark set | each listed section holds `NOT READ` or `CANNOT RUN` and that source's reason — in text and HTML for a `both` row; for a `print` row, in what `main(["--snapshot", "--print"])` prints and in the return of the seam the literal names (`behind_line(src)`), and absent from the HTML and from the snapshot |
| 2 | Never an all-clear | the ledger and the asks unread | NEEDS YOU does not hold `nothing needs you` |
| 3 | The identity case | the literal's errors-key column against an AST walk of `collect`: every `errors[<key>] = …` assignment, a constant key taken as is, a module `Name` resolved by `getattr` on the module (`ANSWERED_KEY`), the loop variable `key` resolved from its literal tuple; and the src-key column against every `src["<x>_error"] = …` assignment, a target inside a tuple included (`src["fates"], src["fates_error"] = …`, goal-tree.py:2705 and :2717) | equal as sets, each column; any OTHER key shape FAILS the case by name rather than being skipped |
| 4 | The read control | nothing unread | no section holds `NOT READ` |
| 5 | The agenda log unread | the agenda reader returns its unread reason | the agenda block holds `NOT READ` and the reason |

- [ ] **Step 1:** Add rows 1–5. Run. Record which (source, section) pairs are ALREADY green: those are today's
      correct paths and get no code change. Report the count of red pairs.
- [ ] **Step 2:** Fix each red pair at its renderer. **Step 3:** Run. Expected: rc 0.
- [ ] **Step 4:** Manifest: one entry per pair that was red in Step 1, restoring the silent path → row 1; one
      that makes NEEDS YOU print the all-clear when `errors["ledger"]` is set → row 2.
- [ ] The standard per-task footer.

### Task 8: A command-line run says how far behind master it reads

**Files:** Modify `scripts/goal-tree.py` (including Task 7's `UNREAD_AUDIT` literal), `scripts/mutations/goal-tree.json`, `scripts/mutations/expected_mutations.py`.

**Interfaces:**
- Consumes: `collect` and its injectable `run` (existing); `UNREAD_AUDIT` (Task 7).
- Produces: `behind_master`, `behind_line`, `src["behind"]`, `src["behind_error"]`, `src["behind_label"]`, and
  the `UNREAD_AUDIT` row for `src["behind_error"]` (scope `print`, seam `behind_line`; r2 Codex 2, r3 F3).

**Where the line is built (r3 F3).** `collect` sets the three `src` keys. `derive` does NOT copy them: no snapshot
key holds the count, so neither the page nor the fingerprint can carry it. `behind_line(src)` builds the sentence;
`main` prints its return, when not `None`, immediately before `print(render_text(…))` under `a.print_`. `main` has
a `src` only when `--snapshot` or `--record-agenda` collected one in this call; a bare `--print` reads no source, passes `None`,
and prints the NOT READ sentence of row 8 — it never stays silent about a distance it did not measure.

**FAILS IF:** `--print` from a checkout 3 first-parent commits behind `origin/master` prints no line saying 3.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Behind is said, with the number | a constructed repository, built with `fixture_git.isolated()`, 3 commits behind; then 1; `main(["--snapshot", "--print"])` run in it, its standard output captured | the output holds `⚠ main checkout 3 merges behind origin/master — …` before the tree's first line, then `1 merge`; `behind_line` of the same `src` returns the same sentence |
| 2 | Level is silent | 0 behind | no such line |
| 3 | The count could not be taken | `run` returns a non-zero rc; then non-numeric output | `main checkout: distance from origin/master NOT READ (<why>)`; never silent, never `0` |
| 4 | The fetch failed | `errors["merged"]` set by the fetch | row 3's line, naming the fetch |
| 5 | Off the main checkout | the script's root is a linked worktree | `this checkout (<dir name>)` in place of `main checkout` |
| 6 | What the line tells the reader to do | row 1 | it names both remedies: the page's Refresh, and `git merge --ff-only origin/master` |
| 7 | The page and the snapshot do not carry it | two `src`s equal but for `behind` (0, then 3); `--page` inside the regeneration clone | `derive` of the two is equal, so the fingerprints are; the sentence is absent from `render_page`'s HTML and from `render_text`'s return (P12) |
| 8 | A run that read no source says so | `main(["--print"])` with a logged snapshot and no `--snapshot`; then `behind_line(None)` | `distance from origin/master NOT READ (this run read no source — add --snapshot)`; never silent, never a number |

- [ ] **Step 1:** Add rows 1–8. Run. Expected: rc 1. **Step 2:** Implement; the `git` call uses `collect`'s
      existing deadline. In the same commit, add `src["behind_error"]` to `UNREAD_AUDIT`'s src-key column, scope
      `print`. **Step 3:** Run. Expected: rc 0, Task 7's rows 1 and 3 included — row 3 is the one that would go red
      on a `behind_error` the literal lacks.
- [ ] **Step 4:** Manifest: the count is taken before the fetch → row 1 (the fixture's remote-tracking ref is
      stale until fetched); a failed count is read as 0 → row 3; `--first-parent` is dropped → a row 1 variant
      whose remote has a two-parent merge; `main` does not print `behind_line`'s return → row 1; `derive` copies
      `src["behind"]` into the snapshot → row 7; `behind_line(None)` returns `None` → row 8.
- [ ] The standard per-task footer.

---

## Gates for each slice's pull request

Local, before the push: `python3 scripts/session-state.py --self-test`, `python3 scripts/goal-tree.py
--self-test`; `python3 scripts/check-plan-code.py --mutate . --only <script>` for each of the two scripts; the
document guards `ci.yml` lists; `python3 scripts/check-docs.py`. In CI: the pull request's selected sweep.
`python3 scripts/check-merge-ready.py --pr <N>` from the pull request's worktree decides the merge. S1 makes
`--add` stricter and loosens nothing; a HOLD is read line by line.

Each slice's FAILS-IF, run as evidence against the built tree and recorded with its commit:

- S1: Task 5 row 1 green, and red under Task 3's first manifest edit. The pull request body states the split
  plainly: of the nine, six verified done and three NOT VERIFIED; and every entry already in the ledger reads NOT
  VERIFIED until Task 9.
- S2: Task 6 row 1, Task 7 row 1 and Task 8 row 1 green, each red under its manifest.

## Bounds this plan does not close

- **`DONE?` is evidence, not a verdict.** The refs can land while the work is unfinished, and a wrong
  declaration is a wrong answer said confidently. The question mark, the evidence and the unremoved entry are the
  whole defence (P6).
- **`--done-when none` is legal**, so a writer can still record work nothing checks. It reads NOT VERIFIED on
  every build, which is the owner's rule; nothing forces a checkable finish line.
- **Entries already in the ledger are not migrated by code.** They read NOT VERIFIED until Task 9 re-declares
  them, or they are closed. "From now on" holds for an entry from the moment it carries refs, not before.
- **Three of the nine replayed entries are NOT VERIFIED, not done.** They had no checkable finish line; backlog
  #996's *Fails if* (no `⏳ in flight`) holds for them only because NOT VERIFIED replaces the bare glyph.
- **A row number that is not in the Items table reads `state not read`**, with no further reason, as `after`
  already shows it. `_blocker` is not changed (its output is in every logged snapshot); the writer cannot catch
  the typo either (P8: no backlog read).
- **An old logged snapshot** renders every ledger line NOT VERIFIED (no `dw` was stored then). A `(declared)` tag
  stored whole in an old `detail` renders as stored (Task 6 row 7).
- **A plan task is not a done-when** until backlog #999.
- **One fingerprint change on the day S1 merges** (r2 Codex 5). Parked and NEEDS YOU ledger items gain `since`, so
  a real tree holding one logs one new snapshot that differs only by those keys; the timeline then prints its
  existing `no change a reader would see` line once. Task 3 row 8 pins that this is the ONLY difference.
- **`DW_DEAD` is a current state, not a permanent one.** A reopened PR or a revised fate is read again on the next
  build; the line says `as of this build` and never `never` (r2 Codex 4).
- **The seam is `collect`'s, so a `src` built by hand is not settled.** Production has two calls of `collect`,
  both in `main`, and no other source of a `src`; a self-test case that builds one and skips `settle_ledger` shows
  a met entry as live, as today. Task 3 row 13 is the one case that proves the real path calls it.
- **Task 3 row 12 scans for a subscript or `.get` of `"ledger"` on a name `src`.** A function handed the list
  itself (`ledger_threads`, `needs_from_ledger`, `measure_worktrees`) is named by its CALLER's row, not scanned.
- **A reader that needs EVERY entry and subscripts `src["ledger"]` loses the met ones in silence.** That is the
  failure direction this design chose: it under-claims. Four such readers are known and tabled; a fifth, added
  later, is caught only if it is a function row 12's literal does not list.
- **LOOKS DONE shows no build state.** A checkout still building under a met entry is shown in Running now, with
  the entry's id and the words `looks done`; the `DONE?` line itself does not say a checkout is active.
- **A `--print` with no `--snapshot` cannot say how far behind it is**; it says NOT READ (Task 8 row 8).
- **The SessionStart block still lists a met entry as in flight.** It cannot read the backlog or `gh` inside its
  bound. The goal tree is the checked view.
- **A command-line run still READS a stale checkout**; Task 8 says so, it does not fix it.
- **NOT VERIFIED says nobody checks a claim, not that it is false.** A marked line is as likely true as before.
- Task 6's census is done by reading. A hand-written string that reaches the page by a path the census missed is
  unmarked, and Task 6 row 3 does not see it: it compares two lists, not the renderers.
- Task 4 row 3 scans for the six snapshot keys; a renderer of items `agenda_digest` already transformed is not
  seen by it, only by row 1's rendered output.
- Task 7 row 3 walks `collect` only. A source read elsewhere (the agenda log) is a literal row, not scanned.

## Later slices — named, not planned

| Backlog row | What it adds | Why it is not here |
|---|---|---|
| backlog #997 | an agenda past its window prints `EXPIRED <when> — no current agenda` | S2 marks the agenda NOT VERIFIED with its age; expiry is a separate rule with its own window definition |
| backlog #998 | the owner-stop gate's exit names an ask file, with a guard | another script and a hook; no shared code with S1 or S2 |
| backlog #999 | plan progress from merged commit subjects naming the plan and `Task N`; the ticked count labelled hand-written | needs a subject matcher and its adjacent-negative corpus. It then supplies P3's third done-when form, and replaces Task 6's plan-count mark with a derived line |
