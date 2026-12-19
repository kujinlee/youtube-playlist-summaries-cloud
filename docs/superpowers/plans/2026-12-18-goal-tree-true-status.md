# The goal tree says what it checked and what it did not — implementation plan (backlog #996, backlog #1000)

> **Anchor:** `goal-tree` — **ADR:** 0010, 0016
> **Goal:** Shows every thread of work under the owner request it serves, what waits on the owner, and which plans are not ticked closed.

**Status:** 🟠 current — DRAFT plan, written 2026-12-18 at `dcf4623bf` from backlog #996 and backlog #1000 (the
rows are the spec; the owner's request of 2026-12-18). DRAFT pending dual review: Phase 2, dual adversarial review
to convergence or the round cap (`docs/review-method.md` §0 Q4c) before any task is dispatched. Nothing is built.
Backlog #997, backlog #998 and backlog #999 are named at the end as later slices and are NOT planned here.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan
> task-by-task, a NEW subagent per task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** After these two slices, every status line the goal tree prints is one of three things, and says which:
checked against git or GitHub on this build, hand-written and marked NOT VERIFIED with its age, or NOT READ with
the reason.

**Architecture:** A ledger entry gains one declared field, `done_when`: the PRs and backlog rows whose landing
means the work is finished. The writer (`scripts/session-state.py`) parses and stores it; the reader
(`scripts/goal-tree.py`) evaluates it on every build against sources it already reads, in ONE pure function
called at ONE seam in `derive`. A met entry stops counting as in flight and is shown as `DONE?` with its
evidence. Slice S2 then marks every remaining hand-written status claim, audits every source's unread path, and
makes a command-line run say how far its checkout is behind `origin/master`.

**Tech Stack:** Python 3 standard library; the two scripts' own `--self-test` harnesses; mutation manifests under
`scripts/mutations/`.

**Spec:** `docs/backlog.md`, the rows backlog #996 and backlog #1000. ⚠ At `dcf4623bf` those rows are on the
branch `status-stays-current`, not on master: the executor reads them from master once that branch lands, and
this plan quotes each row's *Fails if* line below so it can be read without them.

- Backlog #996, *Fails if*: replaying the nine entries closed on 2026-12-18 through the new reader leaves any one
  shown as `⏳ in flight`.
- Backlog #1000, *Fails if*: any rendered line from a hand-written source lacks the NOT VERIFIED mark.

---

## Global Constraints

- **The owner's rule (2026-12-18):** "if you cannot get true current status for any part, show the fact clearly".
  A line is never silent about where its status came from.
- **Cannot run is a failure, never a pass.** An unread source prints `NOT READ (<why>)` or `CANNOT RUN — <why>`.
  It never prints an empty section, and never prints `DONE?`.
- **The repository is public.** No text of `.claude/inflight.jsonl` goes into a fixture, a case name, a commit or
  a document. Fixtures use the ids `replay-1` … `replay-9`, invented wording, and public PR and backlog numbers.
- **One rule, one place.** The ref grammar is `goal-tree.py`'s `REFS_RE` and `REF_RE`, reached through
  `session-state.py`'s existing `parse_after`. A PR's state is `_pr_state`. A closed row is `closed_rows` and
  `row_fates`. No task writes a second copy of any of them.
- **A snapshot key is set only when non-empty**, as the existing keys are, so a tree with no `done_when` entry
  keeps its fingerprint and no page is rebuilt by this change alone.
- **The SessionStart block of `session-state.py` does not change.** It is a bounded hook with no backlog read
  (*Bounds*).
- Every new self-test case is watched RED before the code that greens it. Every new branch gets a manifest entry
  that goes red through the case it names.
- No command over 270 seconds. Never pass `--allow-long-local`.

## Review Focus

Most likely to bite a person first. Each has a case in the task named.

1. **An entry declared done-when a PR that is CLOSED WITHOUT MERGING.** It can never be met. Expected: the line
   says so and names `--set-done-when`, and it does NOT read `DONE?` or plain `⏳`. Task 2 row 7, Task 3 row 5.
2. **`gh` or `git` is down on this build.** Expected: `done-when NOT READ (<why>)` on the entry, which stays in
   its in-flight place. An outage must not turn nine lines to `DONE?`, nor hide them. Task 2 rows 8–9.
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
| P1 ⚑ | **A done-when is DECLARED when the entry is written. It is never inferred from an old entry's text.** So "replay with no ledger edits" means: the nine entries, written again with the done-when their own `on_done` prose stated, are shown done with no `--done` call. An entry already in the ledger with no declaration is NOT shown done; it reads NOT VERIFIED (P9) | MEASURED 2026-12-18 on the 18 entries of the ledger as it stood at 06:51 that day, of which 13 had shipped, read with `closed_rows`, `row_fates` and `SUBJECT_PR_RE` against `dcf4623bf`: of the nine closed later that day, 4 name refs in `thread` that all landed, 2 name refs only in prose, 3 name no checkable ref; and of the entries rightly left open, at least 3 name refs that ALL landed. Inference would miss five and falsely close three |
| P2 | The field is `done_when`, a list of `[kind, n]` pairs, written by `--done-when 'PR #N, backlog #M'` or `--done-when none`. `--add` REFUSES without it, as it refuses without `--after`. `--set-done-when ID REFS` changes it and keeps `at` | a PR number is often unknown when work starts; the `--after` shape is the house pattern (backlog #650) |
| P3 ⚑ | The row's third form, "a plan task landed", is NOT built here. `--done-when` naming a plan task is refused with a message naming backlog #999 | it needs the commit-subject matcher backlog #999 builds, and a matcher needs its own adjacent-negative corpus; two matchers for one concern would drift |
| P4 | Every ref must be met (AND). There is no OR | one entry, one finish line; work with two finish lines is two entries |
| P5 | `PR #N` is met when `_pr_state` says `merged`. `backlog #N` is met when the row is in `closed_rows`, or `row_fates` gives it a fate (the evidence then says `superseded` or `withdrawn`, never `done`) | both are already derived on every build |
| P6 ⚑ | A met entry is NOT removed from the ledger. It stops counting as in flight, and prints `DONE? (<evidence>) · recorded <age> ago · close: session-state.py --done <id>` | an escalation has no closer but its owner; the refs can land while a follow-up remains (Review Focus 3). Auto-closing is the alternative, and it is irreversible in effect: the entry's text would leave the page |
| P7 | An owner-kind entry (`owner-wait`, `owner-instruction`) whose done-when is met STAYS under NEEDS YOU, with the `DONE?` note appended | only the owner's reply closes an escalation |
| P8 | The verdict is computed in `goal-tree.py` only. `session-state.py` stores the field and prints it; it does not evaluate it | it has no backlog or `gh` read inside its time bound |
| P9 | S1 ships the NOT VERIFIED mark for LEDGER lines (an entry with no `done_when` key, or with `none`). S2 extends the mark to the other hand-written sources | backlog #996's *Fails if* forbids `⏳ in flight` for any replayed entry, and S1 must stand alone if S2 slips |
| P10 | The mark attaches to a STATUS CLAIM (a statement that work is in flight, waiting, next or done), not to a label (a thread's title, a goal's name, an ask's question) | "nothing checks it" is a statement about a claim; a title claims nothing |
| P11 ⚑ | The existing tag `(declared)` on a hand-written wait word becomes `(declared · NOT VERIFIED)`. Nothing else about wait lines changes | backlog #1000's *Fails if* names the mark literally; a second word for the same fact would need its own legend |
| P12 | The behind-master line is `⚠ main checkout N merges behind origin/master` (or `this checkout (<dir name>)` off the main checkout), counted with `git rev-list --count --first-parent HEAD..origin/master` after `collect`'s one fetch. It prints in `--print` output and is NOT put on the served page | the page is built from a fresh clone of `origin/master`, where the count is always 0. The structural alternative, reading tracked files from `origin/master` in a command-line run too, is not chosen: a branch that ticks its own row must still read ticked there |

---

## File map

| File | Slice | Change |
|---|---|---|
| `scripts/session-state.py` | S1 | `parse_done_when`, `ledger_set_done_when`, `--done-when` on `--add` (required), `--set-done-when`; the docstring's usage and case count |
| `scripts/goal-tree.py` | S1, S2 | S1: `eval_done_when`, `done_note`, the `derive` seam, the `DONE?` and ledger NOT VERIFIED rendering in text and HTML. S2: `PROVENANCE`, the marks on the other hand-written claims, the unread audit, `behind_master` |
| `scripts/mutations/session-state.json` | S1 | entries for Task 1 |
| `scripts/mutations/goal-tree.json` | S1, S2 | entries for Tasks 2–8 |
| `.claude/commands/goal-tree.md`, `docs/process-checklists.md` | S1 | the `--add` example gains `--done-when`; one sentence on `DONE?` |
| `scripts/mutations/expected_mutations.py`, `scripts/sweep-growth.jsonl`, `docs/backlog.md` | S1, S2 | **[COORDINATOR]** pins, the growth line, status ticks |

## Interfaces (fixed here; every task uses these names)

In `scripts/session-state.py`:

- `DONE_WHEN_NONE = "none"`
- `ADD_NEEDS_DONE_WHEN: str` — the refusal text. It names both legal forms and `--set-done-when`.
- `parse_done_when(text: str, gt=None) -> list[tuple[str, int]]` — `none` gives `[]`; otherwise exactly
  `parse_after`'s grammar, by CALLING `parse_after`, with the error text re-worded to name `--done-when`. A string
  naming a plan task (it contains `Task` followed by a number) raises `ValueError` naming backlog #999 (P3).
- `ledger_add(..., done_when: list | None = None)` — stores `"done_when": [[kind, n], ...]`. `[]` is stored as
  `[]` (the writer said `none`); the key is absent only on an entry written before this plan.
- `ledger_set_done_when(path: Path, id_: str, done_when: list) -> bool` — the shape of `ledger_set_after`.

In `scripts/goal-tree.py`:

- `DW_MET, DW_OPEN, DW_UNREAD, DW_DEAD, DW_NONE = "met", "open", "unread", "dead", "none"`
- `eval_done_when(entry: dict, src: dict) -> tuple[str, str]` — PURE. `(verdict, evidence)`. `DW_NONE` when the
  entry has no `done_when` key or an empty one. The reference version is below.
- `done_note(entry: dict, verdict: str, evidence: str, now: str) -> str` — PURE. The one sentence every renderer
  prints for an entry, by verdict (Task 3's table).
- `NOT_VERIFIED = "NOT VERIFIED"` and `not_verified(age: str) -> str`, returning
  `NOT VERIFIED — hand-written <age> ago, nothing checks it`.
- Snapshot: each ledger item already in `placed`, `inflight_loose`, `parked_loose` gains `"dw": [verdict,
  evidence]` when its verdict is not `DW_NONE`, and `"nv": true` when it is. A thread gains `"done_q": [...]`,
  the notes of met entries naming it, only when non-empty.
- S2: `PROVENANCE: dict[str, str]` (line kind → `derived` | `hand` | `label`), `behind_master(root, run) ->
  tuple[int | None, str | None]`, `src["behind"]`, `errors["behind"]`.

The reference evaluator. The two blocks below were extracted from this file and run together on 2026-12-18.
They ran against the STUB `pr_state` of the second block, not the real `_pr_state`, and printed the eight
lines shown after them. ⚠ NOT VERIFIED here: that `src["fates"]` is a dict keyed by row number whose value is
the fate word. Task 2 Step 1 reads `row_fates` and adapts the two `fates` lines if it is not.

```python
DW_MET, DW_OPEN, DW_UNREAD, DW_DEAD, DW_NONE = "met", "open", "unread", "dead", "none"


def eval_done_when(entry, src, pr_state):
    """PURE. (verdict, evidence). In goal-tree.py `pr_state` is `_pr_state` itself, not a parameter."""
    refs = [(k, int(n)) for k, n in entry.get("done_when") or []]
    if not refs:
        return DW_NONE, ""
    met, waiting, unread, dead = [], [], [], []
    for kind, n in refs:
        if kind == "PR":
            state, detail = pr_state(n, src)
            {"merged": met, "open": waiting, "cannot": unread, "closed": dead,
             "notfound": unread}[state].append(f"PR #{n} {detail}" if state == "merged" else detail)
        elif src.get("closed_rows") is None or src.get("fates") is None:
            unread.append(f"backlog #{n}: {src.get('fates_error') or 'docs/backlog.md was not read'}")
        elif n in src["fates"]:
            met.append(f"backlog #{n} {src['fates'][n]}")
        elif n in src["closed_rows"]:
            met.append(f"backlog #{n} done")
        elif n not in src.get("all_rows", ()):
            dead.append(f"backlog #{n} is not a row of docs/backlog.md")
        else:
            waiting.append(f"backlog #{n} is open")
    for verdict, bucket in ((DW_UNREAD, unread), (DW_DEAD, dead), (DW_OPEN, waiting)):
        if bucket:
            return verdict, "; ".join(bucket)
    return DW_MET, "; ".join(met)
```

```python
def pr_state(n, src):
    return src["prs"][n]


SRC = {"prs": {1: ("merged", "merged 12-18 · abc"), 2: ("open", "PR #2 open"), 3: ("closed", "PR #3 closed"),
               4: ("cannot", "CANNOT RUN — gh down")},
       "closed_rows": {10}, "fates": {11: "superseded"}, "all_rows": {10, 11, 12}, "fates_error": None}
for dw in ([["PR", 1], ["backlog", 10]], [["PR", 1], ["PR", 2]], [["PR", 3]], [["PR", 4], ["PR", 1]],
           [["backlog", 11]], []):
    print(eval_done_when({"done_when": dw}, SRC, pr_state))
print(eval_done_when({"done_when": [["backlog", 10]]}, dict(SRC, closed_rows=None), pr_state))
print(eval_done_when({"done_when": [["backlog", 99]]}, SRC, pr_state))
```

```text
('met', 'PR #1 merged 12-18 · abc; backlog #10 done')
('open', 'PR #2 open')
('dead', 'PR #3 closed')
('unread', 'CANNOT RUN — gh down')
('met', 'backlog #11 superseded')
('none', '')
('unread', 'backlog #10: docs/backlog.md was not read')
('dead', 'backlog #99 is not a row of docs/backlog.md')
```

The ORDER of the last loop is a decision: unread beats dead beats open beats met. One unread ref makes the whole
entry `unread`, because a build that could not read cannot say `DONE?`.

⚠ `src["all_rows"]` (the set of every row number in the backlog's Items table) does not exist at `dcf4623bf`.
Task 2 adds it in `collect`, beside `closed_rows`, from the same parse.

## The standard per-task footer

Every task ends with these, in this order.

- [ ] Run `--self-test` of every script the task touched. Read each rc as its own command, never after a pipe.
      Expected: rc 0, and the count the script's docstring states (update the docstring's count in the same task).
- [ ] Run each new manifest entry: `python3 scripts/check-plan-code.py --mutate . --only <script>`. Expected:
      every new entry goes red through the case it names. If the local run is refused for length, STOP and
      report; do not pass `--allow-long-local`.
- [ ] Commit with `git commit -F <file>`, naming explicit paths.
- [ ] Report as FINAL TEXT: the sha, each self-test count, each rc. Do not wait on CI.

---

# Slice S1 — a ledger entry's finish line is checked on every build (backlog #996)

## Task 1: `--done-when` on the writer

**Files:** Modify `scripts/session-state.py`, `scripts/mutations/session-state.json`.

**Interfaces:** Consumes `parse_after`, `ledger_set_after`, `ADD_NEEDS_AFTER` (existing). Produces
`DONE_WHEN_NONE`, `ADD_NEEDS_DONE_WHEN`, `parse_done_when`, `ledger_add(done_when=)`, `ledger_set_done_when`.

**FAILS IF:** `--add` without `--done-when` writes an entry; or `--done-when 'when the PR merges'` is stored.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | The flag is required | `--add` with every other flag and no `--done-when` | exit 2, `ADD_NEEDS_DONE_WHEN` on stderr, the ledger's bytes unchanged |
| 2 | Refs are stored as pairs | `--done-when 'PR #7, backlog #9'`, then `'backlog #3'` in the same case | `[["PR", 7], ["backlog", 9]]`, then `[["backlog", 3]]` |
| 3 | `none` is stored as an empty list, and the key is present | `--done-when none` | `"done_when": []` |
| 4 | Prose is refused | `'when PR 7 merges'`, `'#7'`, `'PR #7,backlog #9'` | exit 2 each, nothing written |
| 5 | A plan task is refused by name | `'plan x Task 3'` | exit 2, the text contains `backlog #999` |
| 6 | The setter keeps every other key | `--set-done-when ID 'PR #8'` on a fixture entry, twice with two values | only `done_when` differs; `at` is byte-identical |
| 7 | The setter on an unknown id | `--set-done-when nope 'PR #8'` | exit 1 |
| 8 | Refusal comes before the lock | row 1's world with the lock file made unwritable | still exit 2 with row 1's text, not a lock error |
| 9 | An entry written before this plan still parses | a fixture line with no `done_when` key | `_parse` returns it; `render` prints it unchanged |

- [ ] **Step 1:** Add rows 1–9 as cases beside the backlog #650 `--set-after` cases.
- [ ] **Step 2:** Run the self-test. Expected: rc 1, nine cases red on a missing name or flag.
- [ ] **Step 3:** Implement the five names. `parse_done_when` calls `parse_after`; it does not copy the regex.
- [ ] **Step 4:** Run the self-test. Expected: rc 0.
- [ ] **Step 5:** Manifest entries:

| Edit | Case that must go red |
|---|---|
| `--add` treats a missing `--done-when` as `none` | row 1 |
| `parse_done_when` returns `[]` for any text that fails the grammar | row 4 |
| the plan-task test is removed | row 5 |
| `ledger_set_done_when` rewrites `at` | row 6 |
| `ledger_add` drops the key when the list is empty | row 3 |

- [ ] **Step 6:** Update every existing `--add` call in the script's own cases, and the usage text in the
      docstring, `.claude/commands/goal-tree.md` and `docs/process-checklists.md`. Find them with
      `grep -rn -- '--add' scripts .claude/commands .claude/hooks docs/*.md`; every caller that is not a test
      gets an explicit `--done-when`.
- [ ] The standard per-task footer.

## Task 2: The evaluator

**Files:** Modify `scripts/goal-tree.py`, `scripts/mutations/goal-tree.json`.

**Interfaces:** Consumes `_pr_state`, `closed_rows`, `row_fates`, `src` (existing). Produces the five `DW_*`
names, `eval_done_when(entry, src)`, `src["all_rows"]`.

**FAILS IF:** a build with `gh` unread returns `met` for any entry; or a ref to a PR number reads met because a
backlog row of the same number is closed.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | No declaration | no key; then `[]` | `DW_NONE` both |
| 2 | All refs landed | a merged PR and a closed row | `DW_MET`; the evidence names both, and the PR's merge time and sha |
| 3 | One ref still open | a merged PR and an open PR | `DW_OPEN`; the evidence names only the open one |
| 4 | A fated row is met, and says its fate | a row `row_fates` calls superseded | `DW_MET`; the evidence says `superseded`, never `done` |
| 5 | Kind is part of identity | `PR #40` declared; backlog row 40 closed, PR 40 open. Then the reverse | `DW_OPEN` both ways |
| 6 | Driven at two inputs in one case | the same entry against a source where its PR is open, then merged | `DW_OPEN`, then `DW_MET` |
| 7 | A PR closed without merging | `_pr_state` gives `closed` | `DW_DEAD` |
| 8 | `gh` and the merged log unread | `errors["merged"]` set | `DW_UNREAD`; the evidence carries the reason |
| 9 | The backlog unread | `closed_rows` is `None`; a PR ref beside it is merged | `DW_UNREAD` |
| 10 | A row number that is not in Items | `backlog #99999` | `DW_DEAD` |
| 11 | A PR past `gh`'s list limit | `_pr_state` gives `notfound` | `DW_UNREAD`, never `DW_DEAD` |
| 12 | Unread beats dead beats open | one ref of each | `DW_UNREAD` |

- [ ] **Step 1:** Add rows 1–12 as cases. Each builds its own `src` with the existing fixture builder.
- [ ] **Step 2:** Run the self-test. Expected: rc 1 on a missing name.
- [ ] **Step 3:** Implement from the reference above, with `_pr_state` called directly. Add `src["all_rows"]`
      in `collect` from the parse that already yields `closed_rows`; it is `None` exactly when `closed_rows` is.
- [ ] **Step 4:** Run the self-test. Expected: rc 0.
- [ ] **Step 5:** Manifest entries:

| Edit | Case that must go red |
|---|---|
| a `cannot` PR state is appended to `waiting` | row 8 |
| the `closed_rows is None` test is removed | row 9 |
| `notfound` goes to `dead` | row 11 |
| the kind test is dropped (every ref is read as a PR, then as a row) | row 5 |
| the final loop tries `DW_OPEN` first | row 12 |
| a fated row's evidence says `done` | row 4 |
| the loop returns at the first met ref | row 3 |

- [ ] The standard per-task footer.

## Task 3: The seam in `derive`, and the one sentence

**Files:** Modify `scripts/goal-tree.py`, `scripts/mutations/goal-tree.json`.

**Interfaces:** Consumes `eval_done_when`, `ledger_threads`, `derive_thread`, `is_parked`, `needs_from_ledger`.
Produces `done_note`, `not_verified`, the snapshot keys `dw`, `nv`, `done_q`.

**The seam.** `derive` calls `eval_done_when` ONCE per ledger entry, after `ledger_threads` has hung the entries,
and keeps the verdict beside the entry. Everything downstream reads that verdict. `derive_thread`'s list of
flying entries excludes an entry whose verdict is `DW_MET`: the thread's state is then whatever its PR and row
say, and the note goes to `done_q`. No renderer calls `eval_done_when`.

`done_note` by verdict (`<age>` is from the entry's `at`, by the helper the ledger lines already use):

| Verdict | Sentence |
|---|---|
| `DW_MET` | `DONE? (<evidence>) · recorded <age> ago · close: session-state.py --done <id>` |
| `DW_OPEN` | `⏳ in flight · checked: <evidence>` |
| `DW_UNREAD` | `⏳ in flight · done-when NOT READ (<evidence>)` |
| `DW_DEAD` | `⚠ done-when can never be met (<evidence>) · re-declare: session-state.py --set-done-when <id> …` |
| `DW_NONE` | `NOT VERIFIED — hand-written <age> ago, nothing checks it` |

**FAILS IF:** a met entry still turns its thread's `next` into `inflight`; or a met owner-kind entry leaves
NEEDS YOU.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | A met entry stops flying | a thread whose only ledger entry is met, its PR merged | the thread's state is `merged`, no ` · in flight: ` clause, `done_q` holds one note |
| 2 | The same entry, not met | row 1's world with the PR open | the clause is present, `done_q` absent. Rows 1 and 2 are ONE case |
| 3 | The entry is kept | row 1's world | the entry is still in `placed` under its goal, with `dw` |
| 4 | An owner-kind entry stays | `kind="owner-wait"`, met | still in `needs`; its text ends with the `DW_MET` sentence |
| 5 | A dead done-when is a problem line | a PR closed unmerged | the `DW_DEAD` sentence on the entry, and one line in `ledger_problems` |
| 6 | An entry with no key | an old-shape entry | `nv` is true; `dw` absent; state and place unchanged from today |
| 7 | A parked, met entry | `is_parked` true and met | shown with the `DW_MET` sentence in the parked group; not counted as flying |
| 8 | No declared entry anywhere | today's fixture tree | the snapshot has no `dw`, `done_q` key at all; its fingerprint equals the one recorded before this task |
| 9 | Loose entries too | an entry under no goal, met | in `inflight_loose` with `dw` |

- [ ] **Step 1:** Record the fingerprint of the existing fixture tree for row 8 BEFORE any edit, by running
      the existing fingerprint function on it, and paste the value into the case as a literal.
- [ ] **Step 2:** Add rows 1–9. Run. Expected: rc 1.
- [ ] **Step 3:** Implement the seam, `done_note`, `not_verified`.
- [ ] **Step 4:** Run. Expected: rc 0.
- [ ] **Step 5:** Manifest entries:

| Edit | Case that must go red |
|---|---|
| `derive_thread` keeps a met entry among the flying ones | rows 1–2 |
| a met entry is dropped from `placed` | row 3 |
| `needs_from_ledger`'s input is filtered to un-met entries | row 4 |
| `dw` is set for `DW_NONE` too | row 8 |
| the call site passes an empty `src` (sever: the evaluator answers `DW_UNREAD` for all) | row 1 |
| `nv` is set from `dw` being absent OR met | row 6 |

- [ ] The standard per-task footer.

## Task 4: Text and page print the sentence, everywhere a ledger entry shows

**Files:** Modify `scripts/goal-tree.py`, `scripts/mutations/goal-tree.json`.

**Interfaces:** Consumes `done_note`, the keys `dw`, `nv`, `done_q`. Produces no new name.

A ledger entry is printed at these sites. This list is an INDEPENDENT LITERAL in the case, not read from the code:

| Site | Function |
|---|---|
| a thread's in-flight clause, and its new `done_q` | `derive_thread` detail → `tree_blocks`, the page's thread row |
| under its goal | `placed`, in `tree_blocks` and the page |
| `IN FLIGHT, UNDER NO GOAL` | `tree_lines`, the page |
| the parked group | `parked_loose` |
| the agenda's Now, Owed and Running items | `agenda_digest`, `agenda_html` |
| NEEDS YOU, for owner-kind entries | `needs_html`, `render_text` |

**FAILS IF:** any site prints a ledger entry without one of the five sentences; or the page's legend does not
define `DONE?` and NOT VERIFIED.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Every site, every verdict | one snapshot holding an entry of each of the five verdicts at each of the six sites | for each (site, verdict) the rendered text holds that verdict's sentence beside that entry's id; the same for the HTML |
| 2 | The bare glyph is gone | row 1's snapshot | no ledger entry's line holds `⏳` without `checked:` or `NOT READ` after it |
| 3 | The identity case | the six-site literal against a scan of every place `inflight_loose`, `placed`, `parked_loose` and `needs` are read in a renderer | a renderer that reads one and is in no row of the literal fails the case by name |
| 4 | The HTML parses | row 1's page | Python's `html.parser` reads it with every tag closed; the sentence is escaped (an evidence string holding `<` is the fixture) |
| 5 | The legend | the page and `--print` | one line each defining `DONE?` and `NOT VERIFIED` |
| 6 | `DONE?` entries are counted in the header | 2 met entries | the agenda recap says `2 look done — close or re-declare them`; with 0 the clause is absent |

- [ ] **Step 1:** Add rows 1–6. Run. Expected: rc 1.
- [ ] **Step 2:** Implement. Each site calls `done_note`; none builds the sentence itself.
- [ ] **Step 3:** Run. Expected: rc 0.
- [ ] **Step 4:** Manifest: for EACH of the six sites, one entry that makes that site print the entry's text
      without `done_note` → row 1; one that drops `html.escape` on the evidence → row 4; one that removes the
      legend line → row 5.
- [ ] The standard per-task footer.

## Task 5: The replay — backlog #996's acceptance

**Files:** Modify `scripts/goal-tree.py` (one case and its fixture), `scripts/mutations/goal-tree.json`.

**Interfaces:** Consumes everything above. Produces the case `backlog #996 replay`.

The fixture is nine entries, `replay-1` … `replay-9`, with invented `what` text, and a constructed `src`. Their
`done_when` shapes are the shapes the nine real entries' finish lines took, re-expressed as refs (P1):

| Entries | `done_when` shape | Source state in the fixture |
|---|---|---|
| `replay-1` … `replay-4` | one PR | merged |
| `replay-5`, `replay-6` | one PR and one backlog row | merged; closed |
| `replay-7` | one backlog row | closed |
| `replay-8` | one backlog row | fated, superseded |
| `replay-9` | two PRs | both merged |

**FAILS IF** (the row's own line): any of the nine renders `⏳ in flight`.

| # | Behavior | Expected |
|---|---|---|
| 1 | The acceptance | all nine render the `DW_MET` sentence in text and in HTML; none holds `⏳`; `--done` was never called and the fixture ledger's bytes are unchanged after the build |
| 2 | The adjacent negative | the same nine against a `src` where each entry's LAST ref is one step short (PR open; row open) | all nine render `⏳ in flight · checked:` and none renders `DONE?` |
| 3 | The undeclared control | the nine with the `done_when` key removed | all nine render NOT VERIFIED; none `DONE?`, none bare `⏳` |

- [ ] **Step 1:** Add the fixture and rows 1–3. Run. Expected: rc 0 already if Tasks 1–4 are right; then prove
      the case can fail: apply Task 3's first manifest edit by hand, watch row 1 go red, revert.
- [ ] **Step 2:** Manifest: `eval_done_when` returns `DW_MET` whenever any ref is met → row 2.
- [ ] **Step 3 (NOT a gate; a recorded observation):** in the MAIN checkout, run `python3 scripts/goal-tree.py
      --snapshot --print` and paste into the task report, with the commit it ran at, the count of ledger lines
      by sentence. Do not paste entry text.
- [ ] The standard per-task footer.

---

# Slice S2 — every other line says where its status came from (backlog #1000)

## Task 6: The provenance table and the mark on hand-written claims

**Files:** Modify `scripts/goal-tree.py`, `scripts/mutations/goal-tree.json`.

**Interfaces:** Consumes `not_verified`. Produces `PROVENANCE`.

`PROVENANCE` names every KIND of line the tree prints and its class. The starting table, which the executor
checks against the renderers in Step 1 and extends:

| Line kind | Class | What it prints |
|---|---|---|
| a thread's state from a PR or a row | `derived` | unchanged |
| a ledger entry | by its verdict (S1) | S1's sentence |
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

- [ ] **Step 1: The census.** List every string a renderer takes from a hand-written source: read `tree_blocks`,
      `tree_lines`, `render_text`, `agenda_digest`, `agenda_html`, `needs_html`, `render_page`. Any kind missing
      from the table above is added to `PROVENANCE` AND to the case's literal, and named in the task report. If a
      kind fits no class, STOP and report: that is a decision.
- [ ] **Step 2:** Add rows 1–6. Run. Expected: rc 1.
- [ ] **Step 3:** Implement. **Step 4:** Run. Expected: rc 0.
- [ ] **Step 5:** Manifest: one entry per `hand` kind that removes its mark → row 1; one that adds the mark to
      a derived thread line → row 2; one that prints `0 min ago` for an unread age → row 6.
- [ ] **Step 6:** The existing cases that assert `(declared)` at the end of a detail are updated to the new
      tag in the same commit; count them before and after and report both numbers.
- [ ] The standard per-task footer.

## Task 7: An unread source is said, in every section it feeds

**Files:** Modify `scripts/goal-tree.py`, `scripts/mutations/goal-tree.json`.

**Interfaces:** Consumes `src["errors"]`, `not_read_line`. Produces `UNREAD_AUDIT: dict[str, tuple[str, ...]]`
(error key → the sections that must say it).

The audit table (an independent literal in the case; the executor confirms each key's name in `collect`):

| Source (`errors` key) | Sections that must print `NOT READ` or `CANNOT RUN` with the reason |
|---|---|
| the merged log (`merged`) | every thread line whose state needs it; the header |
| `gh` (`gh`) | the same; open-PR lines |
| the ledger (`ledger`) | the in-flight groups; the agenda's Now; NEEDS YOU |
| the backlog (`fates_error`, `closed_rows is None`) | every row-keyed thread; every `backlog` done-when |
| the asks (`asks`) | NEEDS YOU |
| the agenda log | the agenda block |
| the threads file, the features tree | the tree itself (today: exit 1 or 2; unchanged) |
| the plan documents (`documents`) | the plans block |
| the checkouts (`checkouts_error`) | Running now |
| the behind count (`behind`, Task 8) | the header |

**FAILS IF:** with any one source unread, a section it feeds is empty, absent, or reads `none` / `nothing needs
you`.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Each source alone | for each key of the literal, a `src` with only that source unread | each listed section, in text and HTML, holds `NOT READ` or `CANNOT RUN` and that source's reason |
| 2 | Never an all-clear | the ledger and the asks unread | NEEDS YOU does not hold `nothing needs you` |
| 3 | The identity case | the literal's keys against every `errors[...]` assignment found by scanning `collect`'s source text | equal as sets; a new source with no audit row fails by name |
| 4 | The read control | nothing unread | no section holds `NOT READ` |

- [ ] **Step 1:** Add rows 1–4. Run. Record which (source, section) pairs are ALREADY green: those are today's
      correct paths and get no code change. Report the count of red pairs.
- [ ] **Step 2:** Fix each red pair at its renderer. **Step 3:** Run. Expected: rc 0.
- [ ] **Step 4:** Manifest: one entry per pair that was red in Step 1, restoring the silent path → row 1; one
      that makes NEEDS YOU print the all-clear when `errors["ledger"]` is set → row 2.
- [ ] The standard per-task footer.

## Task 8: A command-line run says how far behind master it reads

**Files:** Modify `scripts/goal-tree.py`, `scripts/mutations/goal-tree.json`.

**Interfaces:** Consumes `collect`'s fetch and its injectable `run`. Produces `behind_master`, `src["behind"]`.

**FAILS IF:** `--print` from a checkout 3 first-parent commits behind `origin/master` prints no line saying 3.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Behind is said, with the number | a constructed repository, built with `fixture_git.isolated()`, 3 commits behind; then 1 | `⚠ main checkout 3 merges behind origin/master — …`, then `1 merge` |
| 2 | Level is silent | 0 behind | no such line |
| 3 | The count could not be taken | `run` returns a non-zero rc; then non-numeric output | `main checkout: distance from origin/master NOT READ (<why>)`; never silent, never `0` |
| 4 | The fetch failed | `errors["merged"]` set by the fetch | row 3's line, naming the fetch |
| 5 | Off the main checkout | the script's root is a linked worktree | `this checkout (<dir name>)` in place of `main checkout` |
| 6 | What the line tells the reader to do | row 1 | it names both remedies: the page's Refresh, and `git merge --ff-only origin/master` |
| 7 | The page does not carry it | `--page` inside the regeneration clone | absent from the HTML (P12) |

- [ ] **Step 1:** Add rows 1–7. Run. Expected: rc 1. **Step 2:** Implement; the `git` call uses `collect`'s
      existing deadline. **Step 3:** Run. Expected: rc 0.
- [ ] **Step 4:** Manifest: the count is taken before the fetch → row 1 (the fixture's remote-tracking ref is
      stale until fetched); a failed count is read as 0 → row 3; `--first-parent` is dropped → a row 1 variant
      whose remote has a two-parent merge.
- [ ] The standard per-task footer.

---

## Gates for each slice's pull request

Local, before the push: `python3 scripts/session-state.py --self-test`, `python3 scripts/goal-tree.py
--self-test`; `python3 scripts/check-plan-code.py --mutate . --only <script>` for each of the two scripts; the
document guards `ci.yml` lists; `python3 scripts/check-docs.py`. In CI: the pull request's selected sweep.
`python3 scripts/check-merge-ready.py --pr <N>` from the pull request's worktree decides the merge. S1 makes
`--add` stricter and loosens nothing; a HOLD is read line by line.

Each slice's FAILS-IF, run as evidence against the built tree and recorded with its commit:

- S1: Task 5 row 1 green, and red under Task 3's first manifest edit.
- S2: Task 6 row 1, Task 7 row 1 and Task 8 row 1 green, each red under its manifest.

## Bounds this plan does not close

- **`DONE?` is evidence, not a verdict.** The refs can land while the work is unfinished, and a wrong
  declaration is a wrong answer said confidently. The question mark, the evidence and the unremoved entry are the
  whole defence (P6).
- **`--done-when none` is legal**, so a writer can still record work nothing checks. It reads NOT VERIFIED on
  every build, which is the owner's rule; nothing forces a checkable finish line.
- **Entries already in the ledger are not migrated.** They read NOT VERIFIED until re-declared with
  `--set-done-when` or closed. The promise "the nine show done with no ledger edits" holds for entries written
  with a done-when, not for text written before one existed (P1).
- **A plan task is not a done-when** until backlog #999.
- **The SessionStart block still lists a met entry as in flight.** It cannot read the backlog or `gh` inside its
  bound. The goal tree is the checked view.
- **A command-line run still READS a stale checkout**; Task 8 says so, it does not fix it.
- **NOT VERIFIED says nobody checks a claim, not that it is false.** A marked line is as likely true as before.
- Task 6's census is done by reading. A hand-written string that reaches the page by a path the census missed is
  unmarked, and Task 6 row 3 does not see it: it compares two lists, not the renderers.
- Task 7 row 3 scans `collect` only. A source read elsewhere is outside it.

## Later slices — named, not planned

| Backlog row | What it adds | Why it is not here |
|---|---|---|
| backlog #997 | an agenda past its window prints `EXPIRED <when> — no current agenda` | S2 marks the agenda NOT VERIFIED with its age; expiry is a separate rule with its own window definition |
| backlog #998 | the owner-stop gate's exit names an ask file, with a guard | another script and a hook; no shared code with S1 or S2 |
| backlog #999 | plan progress from merged commit subjects naming the plan and `Task N`; the ticked count labelled hand-written | needs a subject matcher and its adjacent-negative corpus. It then supplies P3's third done-when form, and replaces Task 6's plan-count mark with a derived line |
