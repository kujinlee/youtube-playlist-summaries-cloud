# Architecture review (Phase 6) — why each fold of the backlog status answer protocol makes new stuck or mis-reported states (backlog #471, slice S2a)

Convened by THRASHING (`docs/review-method.md` Q5): round 2 and round 3 of `status-s2a-ask` both carried findings
caused by the previous round's fold, in one component, `ask-answer-protocol`. Measured at `90a252cd4` in a detached
copy; the branch head has since gained one review record (`df7ca3869`, documents only). The earlier review
`architecture-review-2026-12-15-backlog-status-owner-list.md` is not re-decided here, and no ADR is.

## Verdict — THRASHING, and a redesign removes the class: the ask's jurisdiction over a row ENDS when `--apply` writes it

Every fold added a way for the owner to say something later (several visits, a later line wins, Other, an Item
Other, a follow-up ask). Each time, `--apply` had to work out what a row it had ALREADY written now means. It has
no record of what it wrote, so `applied_state` (`scripts/backlog_status.py`, about line 774) GUESSES it from the
answer history. With four status words, a guess that compares a row's token to earlier answer lines collides
constantly. That one guess is where rounds 2 and 3 landed, and it is where the next fold would land too.

The redesign is candidate B with one addition: **`--apply` decides a row only while the row is pending, from one
total state function that the page also reads; it never reads a line it wrote as an answer.** A correction made
before the apply has merged is handled by putting the row back to its base line and deciding it again (`rederive`);
after the merge, the row belongs to `docs/backlog.md` and is corrected by an ordinary edit, which is what the ask's
own text already promises for the word map.

- Prevents **9 of the 11** round-2 and round-3 findings (table below). The two it does not prevent are not state
  defects of this protocol.
- A prototype of it gave **zero** property violations over 1,200 random histories; the current code gave 45 classes.

## The class

| # | Root | Where | What it produced |
|---|---|---|---|
| 1 | `--apply` re-decides rows it already wrote, from the answer history, with no record of what it wrote | `applied_state`, `reanswer_line`, the re-apply branch of `apply` | R3-CL-M1, R3-CL-m2, R3-CL-m3, and the new finding N1 |
| 2 | status and Item are two decisions judged as one "answered" | `applied_state`, `closed_early` | R3-CL-M2, R3-CL-m1, the new finding N2 |
| 3 | two implementations of "what state is this row in": `apply` and the page's `gather`, and `gather` raises | `scripts/gen-status-ask-page.py` `gather` | R3-CL-M3, R3-CL-i1, R2-CX-M3 |
| 4 | a report states a CAUSE that was inferred from a state | the `edited` / `changed` messages, CLOSED EARLY | R3-CL-m2, R3-CL-m1 |
| 5 | a refusal in a store that only grows is permanent | `read_answers` (round 1) | R2-CX-H1 |

The round-2 coordinator's principle ("every state the owner can reach by appending must be recoverable by
appending") is true and is what made things worse: applied to DECIDED rows it requires the ask to keep authority over
`docs/backlog.md` for ever, which is root 1. The redesign keeps the principle for pending rows and ends it there.

## The eleven findings — thrashing or prose floor, and what the redesign does

N = 11: round 2 (Codex) H1, M1, M2, M3; round 3 (Claude) M1, M2, M3, m1, m2, m3, i1.

| Finding | Caused by the previous fold? | Thrashing or prose floor | Prevented by the redesign | Evidence |
|---|---|---|---|---|
| R2-CX-H1 conflicting answers block the ask | yes | thrashing | yes — the state function is total, nothing raises | measured: P1 (apply) 0 hits |
| R2-CX-M1 the Item card's Other recorded against the status | yes | thrashing, but in the page-to-grammar contract, not the state rules | **no** | inferred |
| R2-CX-M2 an early `## Answer` drops rows from NEEDS YOU | no | prose floor: the ask store's closing rule was never specified for a many-row ask | **no** — the follow-up ask stays the recovery | inferred |
| R2-CX-M3 an applied card claims a stale status | yes (round-2 record) | thrashing, in the page's second implementation | yes — a decided card shows what the row's line reads | measured: P6 0 hits |
| R3-CL-M1 a hand edit after the apply is overwritten | yes | thrashing | yes — a decided row is never rewritten once merged | measured: P3 20 hits before, 0 after |
| R3-CL-M2 the Item field blocks a later status correction | yes | thrashing | yes — before the merge the row is re-decided from its base line | measured: P4 986 hits before, 0 after |
| R3-CL-M3 deleting a listed row makes the page unbuildable | no | prose floor: "the row is gone" had no stated meaning | yes — `gone` is a state | measured: P1 (page) 5,269 hits before, 0 after |
| R3-CL-m1 an Other answer is called "unanswered" | yes | thrashing | yes — CLOSED EARLY says "not decided" | measured: P5 956 hits before, 0 after |
| R3-CL-m2 `edited` names a later answer never given | yes | thrashing | yes — the message and the state are deleted | measured: P5 657 hits before, 0 after |
| R3-CL-m3 the Item clause of `changed` is unguarded | yes | thrashing | yes — the clause is deleted | inferred (no code left to mutate) |
| R3-CL-i1 an answer naming an unlisted row is not on the page | no | prose floor | yes — `unlisted` is a state both readers get | measured: P8 491 hits before, 0 after |

**Both.** Eight of eleven are thrashing; three are the prose floor, and two of those three (R3-CL-M3, R3-CL-i1)
are the same missing sentence: the protocol never listed its states. A state table answers them once.

## The candidates, measured

| Candidate | Findings prevented (of 11) | How known | Cost |
|---|---|---|---|
| **A** — an event log folded by `apply`; the record stores what was written (`decided[k] = {ask, value, item}`) | about 5 (R3 M1, M2, m2, m3; R2 H1) | INFERRED, not prototyped | changes the record's schema, which the MERGED S2 gate reads; keeps the re-apply states; leaves the page's second implementation (M3, i1, M3 of round 2) |
| **B+** — jurisdiction ends at apply, one total state function, `rederive` from the base | **9** | 6 MEASURED by the property run, 3 by construction | deletes code; one new argument to `--apply` |
| **C** — keep the design, add a property test | 0 prevented; **6 of round 3's 7 detected**, plus 4 not in any review | MEASURED | every detection is another fold of the same guess |

C alone is not the fix, and it is still worth keeping: it is the only thing that found N1 to N4.

## What the property run found that two reviewers did not (current code, seeds 1000–1599, 22 steps)

| # | Finding | Hits | Reproduction |
|---|---|---|---|
| N1 | **`--apply` is not idempotent and destroys data.** Row 20 needs no Item. `- backlog #20: item 🟠`, then `- backlog #20: parked; item none`. The first apply writes `parked`. A second apply, with no new line, reports "changed from parked; item 🟠 to parked; item none (a later answer line)" and STRIPS the row's real 🟠 severity. | P2: 5 | `repro_p2.py` |
| N2 | A row with a value and no required Item is also called "unanswered" by CLOSED EARLY (a second form of R3-CL-m1) | inside P5's 956 | — |
| N3 | **The merged gate RAISES.** `pending_errors` throws `ValueError: backlog #N: its Item cell leads with ✅ and no single-glyph … an item decision is required` when a row needing an Item was applied and a later `item other …` line is appended before the apply merges. `check_main` does not catch it. | 1 (2 in seeds 1000–1699) | seed 1664 |
| N4 | After a pre-merge correction of a decided row the gate is red ("left `pending` but its line is not its answer applied to its pinned line"), and nothing in the tool says how to get out | 132 | seed 1446 |

## The recommended design

### State table — one function, first match wins

`row_states(text, record, ask_path, ask_text, needs_item) -> (dict[int, dict], Answers)`, PURE and TOTAL: it never
raises on anything the backlog, the record or the ask can hold. It returns one entry for every row the ask lists AND
every row an answer line names.

| State | Condition | `--apply` | Page card | Report sentence (observations only) |
|---|---|---|---|---|
| `unlisted` | the ask does not list the row | never writes | shown, "this ask does not list it" | "not written, this ask does not list it" |
| `gone` | the row has no line in the file | never writes; drops it from `pending` | shown, no controls | "not written, the row is not in the file" |
| `decided` | the row is not in `pending` | never writes | "decided; reads X" (X read from the row's line) | "decided (by ASK), reads X"; if the latest line says another word: "…the latest answer line says Y, which is not written", plus the one recovery sentence |
| `superseded` | pending, and a LATER ask lists it | never writes | link to the later ask | "not written, asked again in ASK" |
| `moved` | pending, and its pin is not the one this ask recorded | never writes | "its line changed since the ask" | the same |
| `ready` | pending, pinned, a value, and an Item where one is needed | **writes** `migrate_line(line, (value, item), answered=True)` | the answer | "backlog #N: value" |
| `waiting` | pending, pinned, anything else (nothing, half, or an Other) | never writes | controls; any Other words shown | "waiting, no value / no item yet (other: …)" |

Each entry carries `state, value, item, other, item_other, reads, by, needs_item`. `value` and `item` are the LATER
line per field (`read_answers`, unchanged); an Other leaves its field undecided and has no role after the apply.

### Signatures

```
decision(answers, num) -> (value | None, item | None)
row_states(text, record, ask_path, ask_text, needs_item) -> (states, answers)        # total
report_line(num, state) -> str                                                         # no cause, only what is read
rederive(text, record, ask_path, base_text, base_record) -> (text, record)             # pure
apply(text, record, ask_path, ask_text, base_text=None, base_record=None) -> (text, record, report)
```

`rederive`: for every key in the BASE's `pending` that is no longer pending and whose `decided` entry is this ask,
delete the `decided` entry, put the row's base line back and its base pin back into `pending`. Then `apply` decides it
again from the ask as it reads now. A row whose apply has merged is absent from the base's `pending`, so it is never
touched. `--apply ASK --base REF` takes the same ref CI passes to `--check`.

The prototype of all of this is `/Users/kujinlee/.claude-tmp/claude-501/s/810838017353/scratchpad/s2a/p6/proto.py`
(163 lines, scratch, not committed; this document is the durable statement).

### What to delete (scope dropped)

- `applied_state`, `reanswer_line`, and the branch of `apply` that rewrites a row that is not pending.
- The four applied states of `APPLIED_TEXT` in `scripts/gen-status-ask-page.py` (keep `elsewhere`, now `decided`),
  `changed_note`, and every `raise` in `gather` about a row's state. `gather` becomes a call to `row_states`.
- The messages "edited", "changed from … (a later answer line)" and the word "unanswered" in CLOSED EARLY.
- The promise that a later answer line corrects a row whose apply has MERGED. The ask's "How to answer" says
  instead: after the merge, edit the row in `docs/backlog.md`. The ask file is not on `origin/master` (measured:
  `git cat-file -e origin/master:docs/asks/2026-12-17-backlog-status-facet.md` exits 128), so its text can still be
  regenerated without breaking the store's only-grows rule.
- Cases and mutations bound to the deleted functions go with them.

### Also in this fold

- N3: `pending_errors` returns a sentence for a departed row whose latest answer is incomplete, never a raise.
  Under the redesign `apply` cannot produce that state (0 hits); a hand edit still can.
- Port the property harness (`…/scratchpad/s2a/p6/prop.py`) into the self-test as one seeded, bounded case: a few
  hundred seeds, well under the local time bound. It is the falsifier below.

## Stop condition and pre-agreed retreat

1. One fold applies the design above. One review round follows (the round cap, `review-method.md` §0 Q4c, governs
   after it: findings are FILED unless a BLOCKER).
2. **This review FAILS** if after the fold any of these is observed: `applied_state` or `reanswer_line` exists;
   `gather` raises on a row's state; `apply` writes a row whose state is not `ready`; a report sentence names a cause;
   the property case reports any class over seeds 1000–1599 (22 steps) or 2000–2599 (30 steps).
3. **Pre-agreed retreat.** If that round finds a defect CAUSED BY the redesign (a state the table does not cover, a
   row `rederive` touches that it should not, a disagreement between page and apply), the route is not retried and
   no further review loop runs. Fall back to **plain B**: delete `rederive` and the `--base` argument; `apply`
   decides pending rows only; a decided card shows "decided; reads X" and nothing else; a correction before the merge
   is the written recovery "restore `docs/backlog.md` and the record from the base, run `--apply` again", which
   worked in every one of the 226 histories that needed it. `other` and `item other` lines stay as shown words.
   Anything else found is FILED as a backlog row.
4. Plain B does not move row 471's goal: every row still ends with one of the four words by the owner's answer, on a
   page, any subset per visit. **If a defect could only be fixed by changing that — the page, "any subset per
   visit", or the ask store's only-grows rule — it goes to the owner as an ask; it is not decided here.**

## Not written down until now

1. **Who owns a row after `--apply`.** Never decided. The ask's text says a later change is "an ordinary edit of the
   rows"; the round-2 fold made a later line rewrite the row. Both were in the branch at once.
2. **The record does not store what `apply` wrote.** `decided[k]` is an ask path. Every question about an applied
   row was therefore answered by inference.
3. **Before the merge and after it are different worlds.** The gate judges against the base; `apply` judged against
   the working tree. No document named the difference; N4 lives in it.
4. **Status and Item are two decisions,** with separate answers, and one word ("answered") covered both.
5. **A page that raises is a decision about the owner's access.** `gather` raising means the owner cannot answer any
   row because one row is odd. Nobody chose that.
6. **Other has no end state.** Nothing says who turns the owner's words into a value, or when. Under the redesign it
   is "waiting, words shown", and the coordinator's next ask or line resolves it.
7. **The merged gate can raise** (N3); S2's review did not see it because no answer protocol existed yet.

## Measured and inferred

| Claim | Status | How |
|---|---|---|
| current code violates 45 property classes over seeds 1000–1599, 22 steps | MEASURED | `prop.py cur 1000 600 22`, in the copy at `90a252cd4` |
| the prototype violates 0 over seeds 1000–1599 (22 steps) and 2000–2599 (30 steps) | MEASURED | `prop.py new …` |
| without `rederive` the prototype leaves the gate red in 226 histories, the gate raises in 1, and the written recovery works in all 226 | MEASURED | `prop.py new 1000 600 22 nobase` |
| N1 to N4 | MEASURED | traces above; N1 also by a hand-written reproduction |
| 6 of round 3's 7 findings re-found by the property run | MEASURED | P1, P3, P4, P5 (two forms), P8 |
| R3-CL-m3, R2-CX-H1 and R2-CX-M3 prevented | BY CONSTRUCTION | the code is deleted, or the property already held and still holds |
| candidate A prevents about 5 | INFERRED | not prototyped |
| R2-CX-M1 and R2-CX-M2 are not prevented | INFERRED | neither is a row-state rule |
| the ask file is not on `origin/master` | MEASURED | exit 128 |

## Not verified

- **The world is trimmed:** seven rows (three needing an Item, three not, one unlisted), random histories of append,
  close, apply, hand edit, delete, follow-up ask and merge. The real ask's rows were not run.
- **The page is a stand-in.** The prototype's `page` prints one line per state; the real card HTML, its controls and
  the copy step from page to ask were not prototyped. R2-CX-M1's contract lives there.
- **One exemption in the harness:** a hand edit to a row still pending on the base is not counted against the
  prototype, because the gate already refuses such an edit (pending rows' bytes are frozen).
- A row-level "dirty" flag in the harness over-counts P3 on current code when the hand edit was to the Item and only
  the status was rewritten; the 20 hits are an upper bound.
- The prototype and harness are scratch files; if the scratch directory is cleared, this document's table and
  signatures are what remains.
