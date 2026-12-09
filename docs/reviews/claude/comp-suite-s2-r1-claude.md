Reviewed head: 0f992b6aef07c582fc445d467e94b878b01bfeb7

# comp-suite S2 (Tasks 4–6), round 1 — Claude half

**Subject:** branch `comp-suite-s2-needs` at `0f992b6a` (4 commits over `origin/master`), plan
`docs/superpowers/plans/2026-12-09-comprehensibility-suite.md` Tasks 4–6, spec
`docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md` §6.1 (binding), plan *Review focus* item 3.
**Mandate:** adversarial — try to refute correctness. Read-only in the worktree; every mutant and sever was run on a
`git archive HEAD` copy under the scratchpad, never the worktree. `goal-tree.py --snapshot` was NOT run.

## What was run (against `0f992b6a`)

| Check | Result |
|---|---|
| `goal-tree.py --self-test` | 762/762 (≈30 s) |
| `check-goal-status.py --self-test` | 52/52 |
| `check-ask-store.py --self-test` | 117/117, 26/26 cannot-run |
| Canon unchanged: `consolidate`, `identity`, `_item`, `needs_from_asks`, `needs_from_ledger`, `needs_from_backlog`, `needs_from_tree`, `settled_in_prose`, `needs_state` | byte-identical to `origin/master` (function bodies hashed) |
| Anchor resolve, ALL manifests | 8241 entries, 0 unresolved / repeated |
| Pins vs manifest lengths | goal-tree 713 = 713, check-ask-store 56 = 56, check-goal-status 18 = 18 |
| `check-sweep-growth.py --base origin/master` | growth 66.1 s, allowance 67 s — OK |
| `needs_from_documents(<worktree>)` (pure read, no snapshot) | 4 items: the three 2026-10-19 documents + the 11-02 suite spec (S1's Task 1 not landed — expected by Task 4 Step 3); 0 problems |
| Every S2 mutation in the three manifests, hand-applied to the copy | all 14 KILLED by the case named (goal-tree 10 + X4 re-bound; check-ask-store 2; check-goal-status 2 moved) — none survived |
| Call-site severs (not in any manifest) | 5 of 6 KILLED (documents call site, `answered_by` set, thread answered read, html `answered_by`, html kind word); 1 SURVIVED — see L9 |

## The builder's deviations, judged

- **(a) the answered read in the open-read thread, under `ASKS_BUDGET_S` — ACCEPTED.** The plan put an unbounded
  `read_answered_asks` on the main thread after `consolidate`; the thread keeps the #862 budget property and every
  path still lands as NOT READ: the thread's exception → `answered_exc` re-raised; not finished by the deadline →
  `TimeoutError` named; both join the existing `errors["asks"]` with one suffix. Semantics the plan stated (6.1–6.5,
  6.7) all hold; severing the thread read (`own_asks["answered"] = ([], [])`) is killed by 6.1. Cost noted in L3.
- **(b) goal-tree pin 713, not 714; two negation entries moved, check-goal-status 18 — ACCEPTED, the plan's
  arithmetic was wrong.** Master's `goal-tree.json` held TWO `NEGATED` entries (`not yet` dropped; a `not` anywhere
  before the word); the plan counted one. 702 − 2 + 4 + 4 + 5 = 713; 16 + 2 = 18. Both moved entries re-anchor once in
  `check-goal-status.py` and are killed by the new `NEGATED` case.
- **(c) 6.5(a) in an empty-items world — ACCEPTED, required by the plan's own expected value.** 6.5(a) expects
  `needs_state == "not-read"`, which `needs_state` can only return when `needs` is empty; with any item it returns
  `items`. The control (`"asks" not in errors` with the real reader) is taken in the same world first, as R3-CL-L2 asks.
- **(d) decisions then actions inside a group — ACCEPTED.** "Keep today's order" is ambiguous between consolidate's
  order and today's drawn order; today draws all decisions, then all actions. Kind-major keeps the drawn order and
  each item now carries its kind word, so nothing is lost.

## Findings

### LOW

**L1 — a snapshot with no `needs` key draws each group as `nothing` under a NOT KNOWN banner.**
`goal-tree.needs_groups` decides NOT READ from `groups_not_read(snap["needs_not_read"])` only, but `needs_state`
also returns `not-read` when `"needs" not in snap`. Breaking input: `needs_lines({})`. Observed:
`['NEEDS YOU — NOT KNOWN: a source was NOT READ, so an empty list here is not an all-clear',
'NEEDS YOU — blocking now: nothing', 'NEEDS YOU — waiting until picked: nothing']` (same in `needs_html({})`).
Spec §6.1 FAILS IF "a group whose source could not be read shows as empty rather than NOT READ". Reach is small:
`derive` always writes `needs`, and the page draws only `live` or the log's newest snapshot (`needs_html(live if live
is not None else newest)`), which predates NEEDS YOU only for a log older than 2026-10-28. Fix: in `needs_groups`,
`unread = set(NEEDS_GROUPS) if "needs" not in snap else groups_not_read(…)`; one case on `{}`.

**L2 — `answered_waits`' BOUND describes a structure `consolidate` never builds.** The docstring (and the plan's
Task 6 BOUND) says "a row merged into an open ask's `also` is not a top-level item, so it is not marked". In
`consolidate` the ROW is always the target: an ask with a matching identity is appended to the row item's `also`
(`target["also"].append(...)`), and every row item stays top-level. So a row that an open ask references AND an
answered ask names IS marked — the stated gap does not exist. Behaviour is fine; the sentence is false and would
mislead the next reader of the bound. Fix: drop the sentence (or restate it as "a row referenced by an open ask is
marked too, and sits in blocking now").

**L3 — an answered-read failure makes BOTH groups NOT READ although every open ask was read.** By the plan's design
(6.5): the answered read's problem joins `errors["asks"]`, and `groups_not_read` maps `asks` to both groups. The
answered read only feeds the `answered_by` mark; it cannot change any item's group. With deviation (a) the answered
read also shares the open read's 30 s budget, so a slow directory now flips the whole section to NOT READ where
before it was fully read. Conservative, not wrong; worth one sentence in the BOUND, or a separate `answered asks`
line that does not widen to the groups. Filing-grade, not a fold.

**L4 — an unclosed-bold Status saying needs-you is silent, and the BOUND does not say so.** `needs_from_documents`
reads `parse_status`; a line `**Status: 🟠 needs-you — …` (bold not closed after the colon) matches no
`STATUS_LINE`, so `parse_status` returns `(None, None)` — skipped with no problem. The plan measured 8 such documents
for Task 9; none says needs-you today (grep `^\*\*Status: .*needs[ _-]*you` over specs and plans: 0). The stated
BOUND covers only "a malformed needs-you declaration in OTHER words"; this is the same words in a malformed line.
Fix: widen the BOUND sentence, or scan the HEAD_LINES for `^\*\*Status:?\*?\*?` + NEEDS_WORDS when `parse_status`
found no line.

**L5 — the script's own header still says ONE list from THREE sources.** `goal-tree.py` module docstring, the
`⭐ NEEDS YOU` paragraph: "ONE list of decisions only the owner can make, open now, from three sources … said only
when ALL THREE were read", and `needs_state`'s docstring "all three sources read". After S2 it is two groups over
four sources (plus proposed names). Doc drift in the always-read header.

**L6 — a spec/plan Status edit does not mark `/goal-tree` stale.** `regen-pages.pages_for` rebuilds the goal tree on
an edit of `docs/goal-threads.md` or `docs/asks/*`; Task 4 makes `docs/superpowers/{specs,plans}/*.md` a NEEDS YOU
source, and an edit there rebuilds nothing until a merge. Same as `docs/backlog.md` today (also a source, also not
listed), so this is parity, not a regression — but it is the S1 r1 MEDIUM's shape (a source edit leaves `/goals`
stale). Name it in the BOUND or file it.

**L7 — the empty group's `nothing` is a bright `<h2>`.** In the `items` state `needs_html` emits
`<h2>NEEDS YOU — blocking now: nothing</h2>` for an empty, read group. The owner's 17:28 rule (case "NOTHING waiting
is said quietly — a muted line, never a bright NEEDS YOU heading") was written for the whole section; the plan does
not say how an empty group is drawn. A judgement call for the owner's eye on the served page, not a defect.

**L8 (nit) — the sweep-growth row's reason is internally inconsistent.** It says "13 new goal-tree mutations … each
goal-tree mutant re-runs the whole ~60 s suite"; the net goal-tree growth is 11 (13 added, 2 moved out), plus 2 in
check-ask-store and 2 in check-goal-status, and the gate prices 66.1 s total (~5–6 s each), not 60 s each. The number
(67) is right; the prose is not.

**L9 — the answered read's own problems are never exercised (a sever survives).** `goal-tree.collect`:
replacing `extra = [p for p in aproblems if p not in open_problems]` with `extra = []` leaves all 762 cases green.
Cause, traced: `_judge_asks` builds every problem BEFORE the `want` filter, so over one directory the answered read's
problems are the open read's problems, and the filter only dedupes. A problem only the answered read has needs the
directory to change between the two reads (a race) — so the line is near-dead and the bound "unreadable is NOT READ"
for it rests on no case. Fix: either drop the `aproblems` merge with a sentence saying why it is a subset, or add one
case whose `read_answered_asks` stub returns a problem the open read lacks and assert it reaches `errors["asks"]`.

## Checked and found sound

- NOT READ is never drawn as "nothing waits": `needs_state` is untouched; `none` requires an empty `needs_not_read`,
  which now includes `documents`; every group in `groups_not_read` says NOT READ (empty) or "— and NOT READ" (non-empty);
  an unknown source maps to both groups. Only L1's key-absent shape slips.
- 4.6/4.8 drive `collect`, so the documents call site is covered (severing it is killed by 4.1/4.2, 4.5, 4.6).
- `answer_line` / `answered` / `asked` share one split (`text.split("\n")`) and one fence rule; A1's HEAD-tree path
  calls `_judge_asks` with the default `want="open"`.
- `_ask_item`/`read_asks` problems are passed verbatim, so the answered read's identical problems dedupe by string
  equality and the message is not doubled.
- `answered_waits` compares the row only, not the kind: an answered `action: backlog #5` marks decision row 5. It is
  an "if so" hint, not a reference, so this is acceptable.

## Verdict

No BLOCKER, HIGH or MEDIUM. Every planned mutation dies by its named case, the canon functions are untouched, and all
four deviations are sound. L1 is the one place the spec's §6.1 FAILS IF is literally met (a snapshot without `needs`
draws "nothing" per group) — a one-line fold plus one case; L2 is a false sentence in a stated BOUND. Both are cheap and
belong in this slice; L3–L9 may be filed.

VERDICT: NOT CONVERGED
