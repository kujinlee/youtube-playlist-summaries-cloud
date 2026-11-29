# Architecture review (Phase 6) — PR #659, node-tree S4: the history merge in `goal-tree.py`

- **Subject:** `scripts/goal-tree.py` at `36290279`: `resolve_snapshot` (`:280-349`), `_merge_threads` (`:352-394`)
  and the thread index in `changes()` (`:1404-1405`, `:1432-1433`).
- **Armed by:** THRASHING. Round 2's D2 came from round 1's F2 fold. Round 3's G1 and G2 came from round 2's D2
  fold. All are in this component (`node-tree-s4-r{1,2,3}-coordinator.md`).
- **Read first:** `CONTEXT.md`, `docs/adr/` (ADR-0016 bears on `was:`), `docs/review-method.md` (the stop condition,
  *can a redesign remove it?*, the arming condition), the three coordinator round documents, the four review
  halves, spec §2.3–§2.4, §3.3 and §5.2, plan Task 20, and the two folds `5af67ac7` and `bc0249d8`.
- **Changed by this review:** this file only. No code and no other document.
- **Tagging:** **[M]** = measured by me (a command run, or code quoted with file:line). **[I]** = inferred.
- **Baseline [M]:** `git archive 36290279` in the session scratch directory. `goal-tree.py --self-test`: 656/656,
  rc 0. The other self-tests, the mutation sweeps and the page build were NOT run by me. Nothing on GitHub was read.
- **Instruments:** all on copies, never the worktree.
  - A read of the real log (a byte copy of the main checkout's `.claude/goal-tree-log.jsonl`, 426 snapshots)
    through the tree at the head.
  - A prototype of the "no thread merge" design: 38 lines added and 6 removed in a copy of `goal-tree.py`.
  - A differential probe: 14 hand-built snapshot pairs through the head and the prototype, the real log through
    both, and 20,000 random pairs through the prototype.
  - Scratch files: `<session scratchpad>/p6s4/` (`probe1.py`, `probe2.py`, `no-merge-prototype.diff`).

## Conclusion

**The thrashing is structural, and one redesign removes it: do not merge threads. Keep each logged record, and make
the one index that assumed a unique key give every record its own identity. Nothing must change before PR #659
merges. The redesign goes to the backlog as one small row.**

1. **The cause is one function.** `_merge_threads` joins two records into one. Every joined field needs a rule,
   and it has five (base, `what`, `detail`, `also`, `entries`). A join loses which copy said what, so the fold added
   a sixth field, `copies`, to carry that back to `changes()`. G1 is the `copies` comparison. G2 is two of the five rules.
2. **Only one structure ever needed it [M].** The only dict keyed by `(slug, key)` outside `_merge_threads` is
   the index in `changes()` (`:1405`). The totals already count distinct refs (`goal_totals`, `:2649`), so G7
   holds without a merge.
3. **The spec's sentence points the same way.** §2.3: "A thread LINE is a work record — relation, description,
   `waits` — and is never merged to dedupe a ref."
4. **No live page is affected [M].** In 426 snapshots, no two logged goals resolve to one slug and no thread
   carries `copies`. `_merge_threads` returns a key held once unchanged (`:375-377`), so it does nothing on today's log.
5. **The prototype is a net deletion of rules [M].** Its self-test is 655/656, and the one red case is the case
   that asserts the merge. On the real log its output equals the head's for all 426 snapshots.

**The observations that would make this conclusion wrong:**

- **A live merge:** a snapshot in the log where two goal slugs resolve to one node. I count zero of 426. One would
  make the redesign a fix owed before the merge.
- **Another by-key structure:** a dict or set keyed by a thread key, per goal, outside `changes()`. I found none
  in lines 1–4560 by a search for `["key"]`, `by_key` and `by_slug`. A structure that builds its key another way
  would not match that search **[I]**.
- **A duplicate id:** two records with one key in one goal giving the page two equal `id` values. The prototype's
  page for such a snapshot has none **[M]**, on one hand-built input.

## 1. The finding chain

| Round | Finding | What it is | Caused by the previous fold? | Can a redesign remove it? | Kind |
|---|---|---|---|---|---|
| r1 F2 | two logged goals for one node give two `id="goal-<slug>"` | goals not merged | no | — (the goal merge is right, and stays) | mechanism |
| r2 D1 | `also`, `priority.order`, `done_open` not read through `was:` | slug fields left unresolved | no | no — it is a list of fields, and G3 is its next entry | branch coverage |
| r2 D2 | `changes()` index keeps the last of two same-key threads | `(slug, key)` assumed unique | **yes** — F2 made it not unique | **yes** — an identity that is unique by construction | mechanism |
| r3 G1 | a gained copy, or a reordering, prints a line that says nothing | `copies` compared by position | **yes** — D2's fold added `copies` | **yes** — no join, so no `copies` | mechanism |
| r3 G2 | the base choice and the `also` union have no failing case | two of the join's five rules | **yes** — D2's fold added the rules | **yes** — no join, so no rules | mechanism (coverage of it) |
| r3 G3 | a `needs[].ref` from the tree is not read through `was:` | D1's class, one more field | no | no | branch coverage |

**The invariant that broke [M].** The parser of the living file refuses a key held twice in one goal
(`:492-493`, "is declared twice in goal"). So every snapshot in the log has unique keys per goal: I count zero
raw duplicates in 426. Code written against that guarantee is correct on any one snapshot. `resolve_snapshot`
joins two goals after the fact, and its output can break the guarantee. Round 2 restored it by joining the
threads too. That is the fold that thrashed.

**G1 is wider than round 3 recorded [M].** Of the 14 hand-built pairs, the head prints a line that reads
`open → ⏳ open` for an event that is not a wording change in 6:

| Pair | What happened | Head prints | Prototype prints |
|---|---|---|---|
| S2 | the key gains a second copy | `[fix] PR #61: open → ⏳ open — d` | `added [fix] PR #61: ⏳ d` |
| S3 | the two former goals swap order | `[fix] PR #61: open → ⏳ open — d2 \| d1` | no change a reader would see |
| S5 | two records become one (the merging PR) | `[fix] PR #61: open → ⏳ open — d1` | `removed [fix] PR #61` |
| S6 | one copy is removed | `[fix] PR #61: open → ⏳ open — d1` | `removed [fix] PR #61` |
| S8 | the second copy lands | `[fix] PR #61: open → ⏳ open — one \| two` | `[fix] PR #61: open → ✅ merged — two` |
| S9 | both copies change and swap order | one line, `b2 \| a2` | two lines, one per copy |

S8 is pinned as the EXPECTED value of the shipped case "history: one key in two merged goals is ONE thread…"
(`:5011`, its fourth `changes` result). A landing copy is hidden because the base rule shows the open copy's state.

## 2. The measured bound

Re-measured, not taken from round 3 **[M]** (`probe1.py` over the copied log, tree at `36290279`):

| Measure | Value |
|---|---|
| snapshots | 426 |
| distinct logged goal slugs | 13 |
| one-to-one renames | 4: `guard-harness-audit` (395 snapshots), `compaction-guards` (378), `token-usage-first` (357), `dev-speed-first` (332) |
| snapshots where two logged goals resolve to one slug | **0** |
| threads carrying `copies` after `resolve_snapshot` | **0** |
| slugs left non-current in `goals`, `also`, `priority.order`, `done_open` | 0 |
| snapshots where two names of one node appear together | 0, for each of the 4 nodes with a `was:` |
| `needs` items whose source is the tree | 0 (of 867 items) |
| keys held under two DIFFERENT goals in one snapshot | 1 key: `fix · backlog #384`, in 151 snapshots |

Round 3's bound holds. The last row is the only standing precondition: if the two nodes that hold backlog #384
(`comprehensibility-suite` and `harness-ships-elsewhere`) were ever merged, 141 snapshots would each hold a
same-key pair.

**Why it is zero, and when it stops being zero [I].** A snapshot holds two goals only if both were `## GOAL`
headings on that day. The four renames each retired one heading into a node that was not a goal. A merge of two
LIVING goals into one node is the event that makes a pair. The spec allows that event (§4 "retires three more
into other nodes"), and nothing schedules one.

## 3. The candidates

| | Deletes | Costs | Spec | G1 | G2 | D2's class |
|---|---|---|---|---|---|---|
| **(a)** keep the merge, key `copies` by logged slug | nothing | each thread must carry its logged slug; the six rules stay | compatible | **moves** | **stays** | closed |
| **(b)** no thread merge; a unique identity in `changes()` | `_merge_threads` (43 lines, five rules), `copies`, 2 mutations, 1 case | a pairing function (about 30 lines, two rules); a merged section shows two lines for one key | **the spec's own rule** | **removed** | **removed** | **removed** |
| **(c)** refuse a many-to-one resolution | the goal merge as well | the page cannot be built after a legitimate merge, for good | **not compatible** | removed | removed | removed |
| **(d)** resolve at write time | — | — | **not compatible**, or does nothing | — | — | — |

### (a) Keep merging, compare by the logged slug

- **It moves G1.** The logged slug changes at a rename. Before the rename a copy is keyed `m-a`, and after it
  `merged`. Then a rename alone reads as a change, which `said_through` exists to prevent (`:397-401`). The repair
  is a second matching rule for the rename boundary, which is another branch **[I]**.
- **It leaves G2.** The base choice and the unions are still there, each still needing a case.
- **It leaves S8.** The merged thread still shows one state for two records.

### (b) No thread merge — the recommendation

The prototype **[M]** (`no-merge-prototype.diff`):

- `resolve_snapshot` stops calling `_merge_threads`. The goal merge stays, so there is still one section and one
  `id="goal-<slug>"`.
- `changes()` builds its index through a new `_paired(prev, cur)`, keyed `(slug, key, n)`. For a key held once
  on both sides `n` is 0, so the rest of `changes()` is untouched. For a key held more than once, a copy that says
  the same on both sides shares an `n`. The copies left over pair in a sorted order. An unpaired copy gets its own `n`.
- The `copies` clause at `:1432-1433` is removed.

Measured:

| Check | Result |
|---|---|
| self-test | 655/656; the one red case is "history: one key in two merged goals is ONE thread…" |
| real log, `resolve_snapshot` output equal to the head's | 426 of 426 |
| real log, `changes()` lines equal to the head's | 426 of 426 |
| real log, `said_through` equal to the head's | 426 of 426 |
| 20,000 random pairs (0–4 copies a side): a thread missing from the index | 0 |
| the same pairs: change lines differ when both sides are shuffled | 0 |
| a merged section with two copies: totals | `{items: 1, lines: 2}` (head: `{items: 1, lines: 1}`) |
| the same section's page: duplicate `id` values | none |

**What G7 needs: nothing.** G7 is about refs. `goal_totals` counts `len({(k, n) for … in t["refs"]})` (`:2649`),
so one ref on two lines is one item. `lines` becomes 2, and the spec says a line is a record and is not merged.

**What it costs, each measured on a hand-built pair:**

- **A merged section draws both records.** Each has its own state, words and detail. The head draws one line,
  `first words / second words — landed | still open`.
- **A shared thread is drawn once per record.** Two copies that each name `other` give two `↔ shared` lines.
- **The ledger handoff (S7) prints one more line.** The head prints `declared on master` once. The prototype
  prints it once and adds `added [side] PR #70`, because two tracked records now exist. That is true, and it is more lines.
- **A change line cannot name the former goal.** A thread does not carry the slug it was logged under. Adding it
  would bring back (a)'s rename problem, so the prototype does not.
- **When both copies change in one step, which old copy pairs with which new one is a convention** (sorted by
  what each says). Each printed line is still a real before and after.

### (c) Refuse the input

Not compatible with the spec.

- §2.4: "In HISTORY — a `.claude/goal-tree-log.jsonl` snapshot … a `was:` slug RESOLVES to its node, through
  one function … The pages show history under the current name."
- §5.2: the log is "never rewritten. Read through `resolve()`; an old slug renders under the current node".
- §5.2, FAILS IF: "`python3 scripts/goal-tree.py --snapshot` over a log containing pre-rename snapshots reports
  any slug as unknown".
- The tree at the head already holds a node with two former slugs: `dev-speed` with
  `was: dev-speed-first, harness-speed` **[M]**.

A refusal would also be permanent. The log is never rewritten, so one merge of two living goals would end the page.

### (d) Resolve at write time

- A snapshot is already written under the slug that was current when it was written. The rename comes later.
  So "write under the current slug" changes nothing **[I]**.
- The other reading is to rewrite the log at a rename. §5.2 says "never rewritten".

### A candidate I looked for and did not find

No design gives a thread an identity that survives both a rename and a merge. The log holds only
`(goal slug, key)` per thread. A rename changes the first part, and a merge makes the mapping many-to-one. So
every design needs one pairing rule for the merged case. (b) has the smallest one I could build, and it is the
only candidate whose rule lives in the one function that compares.

## 4. Tried, and failed, to find a live defect

- **The real log through the head [M]:** no merged goal, no `copies`, no unresolved slug (§2).
- **Raw duplicates [M]:** no snapshot has a duplicate goal slug or a duplicate key in one goal.
- **G3's field [M]:** no `needs` item in the log has the tree as its source, and no node at the head is `proposed:`.

## 5. Decided this slice and not written down

- **A logged snapshot read through `was:` may hold what the living file may not.** The living parser refuses a
  key twice in one goal. History may contain it after two goals merge. Nothing says which rule the reader of
  history follows. The fold of the backlog row should say it in `resolve_snapshot`'s docstring.
- **`resolve_snapshot`'s docstring overstates [M].** It says "EVERY slug the snapshot names is read through
  `was:`" (`:292`). G3 is a slug it does not read. Either the field is resolved or the sentence is narrowed.

## 6. For the coordinator

### Before PR #659 merges: nothing

- The merged code path does not run on the real log **[M]**, so no page changes today either way.
- The redesign is a fold. A fold now would be an unreviewed change after the last fold round, at the round cap.
- G1, G2 and G3 are Low, and none is a BLOCKER.

**The observation that would reverse this:** a snapshot in which two goal slugs resolve to one node. `probe1.py`
prints that count.

### To the backlog: one row

The next free number is **760** **[M]** (the highest row in `docs/backlog.md` at the head is 759). Proposed text:

> **`goal-tree.py` joins two logged threads into one when two logged goals become one node, and the join hides
> changes** — filed 2026-11-29 from the Phase 6 review of PR #659 (node-tree S4), which THRASHING armed
> (`docs/reviews/coordinator/architecture-review-2026-11-29-s4-history-merge.md`). `_merge_threads` joins
> same-key threads by five rules and carries `copies` so `changes()` can still see each one. Round 3 found the
> comparison positional (G1) and two rules with no failing case (G2). The review measured six events that print a
> line reading `open → ⏳ open`, one of them a copy that landed, which a shipped case pins as expected. No live
> page is affected: the 426-snapshot log holds no merged goal. **Do:** delete `_merge_threads` and `copies`.
> Keep the goal merge in `resolve_snapshot`. In `changes()`, key the index `(slug, key, n)` through one pairing
> function: `n` is 0 for a key held once on both sides; a copy that says the same on both sides shares an `n`;
> the rest pair in sorted order; an unpaired copy gets its own. Do NOT key a copy by the slug it was logged
> under: a rename changes that slug, so a rename alone would read as a change. A prototype is in the review
> (§3 b): self-test 655/656 with only the merge case red, and the real log's output unchanged for 426 of 426
> snapshots. Replace the case "history: one key in two merged goals is ONE thread…" with the six pairs in the
> review's §1 table plus the first-copy and second-copy changes, remove the two `_merge_threads` mutations and
> lower the pin, and add one mutation per pairing rule. Say in `resolve_snapshot`'s docstring that history may
> hold one key twice in a goal, which the living parser refuses. **Also (G3):** a `needs[].ref` whose source is
> the tree is not read through `was:`, while the docstring says every slug is. Resolve it, or narrow the sentence.
> **FAILS IF:** a thread present in a resolved snapshot is absent from `changes()`'s index; or shuffling the
> threads of either snapshot changes the lines `changes()` prints; or the real log's change lines differ from
> today's. ⟦kind: defect⟧ | `scripts/goal-tree.py`, `scripts/mutations/goal-tree.json` | S

### The fold brief, for whoever takes the row

- **The fix:** as the row's *Do*. `no-merge-prototype.diff` is a working start, not a reviewed change.
- **FAILS IF:** the three observations in the row.
- **Cases**, each at the two snapshots named, through `resolve_snapshot` then `changes()`:

| Case | Earlier snapshot | Later snapshot | Expected lines |
|---|---|---|---|
| the first copy changes | `m-a: one`, `m-b: two` | `m-a: one changed`, `m-b: two` | one line, `— one changed` |
| the second copy changes | `m-a: one`, `m-b: two` | `m-a: one`, `m-b: two changed` | one line, `— two changed` |
| a key gains a copy | `m-a: d` | `m-a: d`, `m-b: d` | `added [fix] PR #61: ⏳ d` |
| the former goals swap order | `m-a: d1`, `m-b: d2` | `m-b: d2`, `m-a: d1` | `NO_READER_CHANGE` |
| two records become one | `m-a: d1`, `m-b: d2` | `merged: d1` | `removed [fix] PR #61` |
| a copy lands | both open | the second `merged` | `open → ✅ merged — two` |
| a rename alone | `m-a: d1` | `merged: d1` | `NO_READER_CHANGE` |
| the merged section | `m-a` and `m-b` each hold `fix · PR #61` | — | two thread lines, totals `{items: 1, lines: 2}`, one `id="goal-merged"` |

- **Mutations:** drop the same-on-both-sides pass (the swap case goes red); give every copy `n = 0` (the
  first-copy case goes red); drop the sort of the leftover copies (a both-change-and-swap pair goes red).

### Disposition of round 3's findings

| Finding | Disposition |
|---|---|
| G1 | **Filed, backlog #760.** The redesign removes it. No patch to the `copies` comparison. |
| G2 | **Filed, backlog #760.** The two rules are deleted, so no case is added for them. |
| G3 | **Filed, backlog #760**, as its own item. It is D1's class, not this one, and no redesign removes it. Zero items in the log reach it. |

### Thrashing or prose floor

Thrashing, of the mechanism kind. The three fix-induced findings (D2, G1, G2) all dissolve under (b). F2's goal
merge is right and stays. D1 and G3 are branch coverage of a field list, and stay a fix.
