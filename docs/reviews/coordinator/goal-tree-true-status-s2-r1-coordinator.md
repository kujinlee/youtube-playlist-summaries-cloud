# Round 1 — `goal-tree-true-status-s2` — coordinator — NOT CONVERGED (Claude), NOT CONVERGED (Codex); folded

Subject: goal tree true status S2, backlog #1000 (plan `docs/superpowers/plans/2026-12-18-goal-tree-true-status.md`
Task 6, rows 1-7): every line drawn from a hand-written source carries the NOT VERIFIED mark. Both halves reviewed head
`329e1fbb5`. Claude (`docs/reviews/claude/goal-tree-true-status-s2-r1-claude.md`) reported NOT CONVERGED with 2 MEDIUM
and 1 LOW. Codex (`docs/reviews/codex/goal-tree-true-status-s2-r1-codex.md`) reported NOT CONVERGED with 2 HIGH,
3 MEDIUM and 1 LOW. Two pairs overlap: CX-1 contains CL-2, and CX-5 contains CL-3.

```yaml
round: 1
fixes_nontrivial: true
subject: goal-tree-true-status-s2
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-1, severity: High, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "a declared date rendered with no mark: a live or unread until on an Owed item, and a passed date in the Owed alarm and on a leaf"}
  - {id: CL-2, severity: Medium, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "the same defect as CX-1's live-date half: an until-only Owed wait printed `waits for: until 11-20` bare"}
  - {id: CX-2, severity: High, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "a free step stored before Task 6 (no hand stamp) rendered with no mark; the mark is now built from its stored shape, the ticked one `age NOT READ`"}
  - {id: CL-1, severity: Medium, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "a hand-ticked free step was frozen as merged in the agenda history and counted done with no mark; now frozen `ticked`, counted and marked in the history line, the page's expanded step and `every step is done`"}
  - {id: CX-3, severity: Medium, aim: deliverable, fix_induced: false, component: goal-tree, disposition: declined, summary: "bare `(declared · NOT VERIFIED)` tags carry no age; the plan's Task 6 table prescribes exactly that bare tag for waits, plan counts and node done"}
  - {id: CX-4, severity: Medium, aim: deliverable, fix_induced: false, component: goal-tree, disposition: fixed, summary: "the agenda's focus, recap and free-step ages were measured at the snapshot's clock, never the render clock"}
  - {id: CX-5, severity: Medium, aim: instrument, fix_induced: false, component: goal-tree, disposition: partly-fixed, summary: "row 2 checked one derived kind; broadened to an open PR leaf and a backlog row leaf in text and HTML. The recap reclassification is declined: the plan's table classes the recap as hand"}
  - {id: CL-3, severity: Low, aim: instrument, fix_induced: false, component: goal-tree, disposition: fixed, summary: "the same row 2 gap as CX-5's first half"}
  - {id: CX-6, severity: Low, aim: instrument, fix_induced: false, component: goal-tree, disposition: fixed, summary: "the #509 recap assertion had been weakened to a prefix; it asserts the whole paragraph again, mark and closing tag included"}
```

## Rulings

Every code fix was written test first, and each new case was seen red on the head's code (`dfcb187e3`) before the fix:
the first self-test run after the cases were added reported `909/919`. The red cases were rows 1 and 3 (the two new hand
kinds), CX-2, CL-2/CX-1 (Owed), CX-1 (leaf), CX-4, and the three CL-1 cases. Every case builds its own world (a temp
`agenda.jsonl` for the producer case), and no owner file was written.

| Finding | Ruling | What changed | Case(s) |
|---|---|---|---|
| CX-1 + CL-2 | **ACCEPTED** | `owed_reason` joins the recorded waits and the live or unread dates into one hand part, tagged once, before the derived prerequisites: `the owner; until 11-20 (declared · NOT VERIFIED); PR #451 (open)`. A passed date reads `wait date passed 10-31 (declared · NOT VERIFIED), not started`. On a leaf, a passed date's paren reads `(ledger entry X · declared · NOT VERIFIED)`. A new PROVENANCE key, `owed until` (hand), sits in the row 1 literal. The red run got `('until 11-20', None)` and `(None, 'wait date passed 10-31, not started')`. Fourteen #652/#816 expectations now carry the tag where the date is. | "r1 CL-2/CX-1: every declared date on an Owed item carries the mark", "r1 CX-1: a leaf whose entry's declared date has PASSED marks the date", row 1 `owed until` |
| CX-2 | **ACCEPTED** | `free_step_mark(st, now, ag_at)` builds the mark for a step stored with no `hand` stamp, from its stored shape. State `free` is open and aged from the agenda record. `merged` with derive_agenda's detail `ticked by hand (` is ticked and reads `age NOT READ`, since its tick time was never stored. Row 7 keeps the wait-detail bound, and the #509 goal-suffix case now expects the free step's mark. | "r1 CX-2: an old snapshot's free steps carry no stored hand stamp, and the mark is BUILT at render" |
| CL-1 | **ACCEPTED** | `record_agenda` freezes a hand-ticked free step as `{"n", "state", "ticked": true}`. `agenda_history` carries the flag. `history_line` appends `(k of them ticked by hand · NOT VERIFIED)` after `done by then`, and the page's expanded history marks the ticked step only. `every step is done` gets the same count when one or more steps were ticked by hand. A new PROVENANCE key, `agenda history tick` (hand), sits in the row 1 literal. **Bound:** a replaced record written before this fold has no `ticked` flag, and nothing can tell a hand tick from a merge in it, so it renders as before. | "r1 CL-1: a free step ticked by hand is frozen as TICKED", "r1 CL-1: the history line says how many …", "r1 CL-1: `every step is done` says how many …", row 1 `agenda history tick` |
| CX-3 | **DECLINED (code)** | The plan's Task 6 table prescribes the bare `(declared · NOT VERIFIED)` tag for thread, ledger and Owed waits, `(<t>/<n> ticked by hand · NOT VERIFIED)` for plan counts, and the mark alone for node done. Backlog #1000's Fails-if asks only for NOT VERIFIED on every hand line. Adding ages would move the spec, not meet it. **Over-claim noted:** commit `8d6ae561d`'s subject says "with its age", which is true only of the agenda kinds. That commit is not amended (history stays). | — |
| CX-4 | **ACCEPTED** | `agenda_context`, `agenda_step_items`/`_lines`, `agenda_lines` and `_agenda_body_lines` take an optional render clock, `now`. `render_text` passes its `at`, and `agenda_html` uses `now` for the recap and Focus mark and passes it down. If no clock is given, the snapshot's own `at` is used, as before (check-stalled-work's stub still calls `agenda_context(snap, ag)`). | "r1 CX-4: ONE snapshot rendered at two clocks shows two ages" (3 days vs 5 days in text and on the page) |
| CX-5 + CL-3 | **ACCEPTED (row 2) / DECLINED (recap)** | The fixture gains an open thread `PR #443 · try it` and a ledger entry with done-when `backlog #12`. Row 2 now asserts, in text and HTML, that the open PR leaf carries no mark and that the backlog #12 leaf's own state clause before ` · waits on ` carries none. The recap split is declined: the plan's table classes "the agenda's focus line and its recap" as hand, so one mark after the recap sentence is the specified shape. | "r1 CL-3/CX-5 row 2 (text)", "… (HTML)" |
| CX-6 | **ACCEPTED** | The #509 recap case again asserts the whole paragraph: `<p class="recap">{recap} · {hand_mark(...)}</p>`. | the #509 recap/page case |

## Found while folding (neither half flagged it)

`check-fixture-variation.py`, a CI step, was **already red at `dfcb187e3`**. Five goal-tree parameters were passed one
value at every call site in the suite: `age_text(since, now)`, `hand_mark(at, now)` and `not_verified(age)`. This fold's
render-clock parameters added two more, `agenda_context(now)` and `agenda_lines(now)`. One new case drives each at two
distinct inputs (a read age and an unread one, and two clocks over one snapshot). After it: `fixture variation OK —
3553 parameter(s) examined across 127 file(s)`. Goal-tree self-test: 920 cases.

## LOOSENING CHECK

This fold loosens no gate. Every change adds a mark to rendered text or a key to PROVENANCE. The broadened row 2 and the
restored CX-6 assertion check more than before. No exit path changes from non-zero to zero.

## Mutations

| Manifest | Count | Run |
|---|---|---|
| goal-tree | 886 → 899 | 13 added, one per fix: CL-2 (live or unread date outside the tagged part), CX-1 ×2 (Owed alarm, leaf), CX-2 ×2 (open, ticked), CX-4 ×2 (`--print`, page), CL-1 ×6 (freeze, history flag, history count, page step mark, page marks every step as the adjacent negative, `every step is done` count). None retired. 8 re-bound to the lines this fold changed, same intent: #499 agenda block, #509 r1 L2 first All-steps line, #650 recorded wait hidden, #652 worktree `not started`, #652 live date, T6 ledger wait mark, T6 Owed recorded-wait mark, T6 text focus mark. Each of the 21 was applied by hand on a `git archive` copy beside a green control, and its named case was confirmed red (results below). |

`check-plan-code.py --anchors .`: `anchors: every mutation anchor resolves exactly once — 121 manifests, 9748 entries read under .`
`check-sweep-growth.py --base origin/master` reads committed blobs. Run before the commit, it priced the pre-fold
head (154.8 s, inside the branch's 155 s row). Run on the fold's commit, it refused: growth 322.5 s, 168 s past the
row, which is the fold's 13 mutations. ONE row (168 s) was appended to `scripts/sweep-growth.jsonl`.

Hand-kill run (script `run.py` over four `git archive` copies of `dfcb187e3` overlaid with this fold's
`goal-tree.py` and manifests). Each worker's control read `CONTROL rc=0 919/919 self-test cases passed`. For every
mutant, the case it names appeared as `[FAIL] <name>:`, giving **21 of 21 KILLED, each by its named case, 0 survivors**
(the ledger-wait entry names two cases, and both went red). The full `--mutate` sweep was not run: it is refused
locally for length.

## Route and bet

**ACCRETE.** The fixes are one joined hand part in `owed_reason`, one tag on each passed date, a shape fallback in
`free_step_mark`, a `ticked` flag carried record → history → two renderers, and an optional clock threaded through four
agenda renderers. None came from an earlier fold.

**Bet for round 2:** every line drawn from a hand-written source now carries NOT VERIFIED in its own clause, in both
`--print` and the page, at the render clock. That covers old snapshots and frozen history too, except the one stated
bound (a replaced record written before this fold). **The observation that fails it:** a round 2 reviewer builds a
world in which any hand-written value is rendered without NOT VERIFIED in its own clause, outside that bound. Examples
are a ledger, agenda, Owed or history field this fold did not reach, or an age that stays fixed when the same snapshot
is rendered at two clocks.
