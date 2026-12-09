Reviewed head: 0efa560ef823e2fc1a3f5abc49955676750d3cff

# Round 3 — `comp-suite-plan` — Claude half (alternation: Claude only this round)

Subject: `docs/superpowers/plans/2026-12-09-comprehensibility-suite.md` at `0efa560e` (the round-2 fold,
`git diff 3afcc93f..0efa560e`), against the APPROVED spec `docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md`.

## What was verified against the code, and held

- **The `--out` call sites of `brief-compose.py`.** Grepped every file under `scripts/`, `.agents/`, `.claude/`:
  the callers that compose are `goal-tree.py:4465` (`cmd`, the `composer` override at 8839 only prepends a wrapper
  that forwards argv, so the appended flag reaches the real composer) and `goal-tree.py:8843` (suite),
  `gen-backlog-page.py:4480`, `gen-features-page.py:2338`, `gen-goals-page.py:1752`, `ask_answerer.py:653`
  (`compose_with_brief_compose`) and `ask_answerer.py:2550` (end-to-end fixture), and `check-explain-wave1.py:426`
  and `:741` (no `--out`, covered by R2-CO-1's `topic` meta; the readers glob `*first-page.html`, which the typed
  name keeps). No other composer caller exists. The list in Task 8 *Files* is complete.
- **R2-CX-H2 (merged `errors["asks"]`).** `goal-tree.py:2427-2428` is the only writer of the key and writes it only
  `if problems:`; the fold's `errors.get` + `removesuffix(" — NOT READ")` merge matches the exact suffix written
  there and `needs_not_read` (`goal-tree.py:1507`) reads it. Correct.
- **R2-CX-M2 (`answer_line` / `asked`).** `answered` (`check-ask-store.py:402`) indexes `text.split("\n")`, and
  `_judge_asks` builds `lines` with the same `text.split("\n")` (line 499), so `asked = lines[1:answer_line]` is
  index-consistent; 6.6b's `asked == "why"` is what that yields.
- **R2-CX-M1 (harness).** `page()` (`brief-compose.py:3607`) runs `src` from `argv[2]` in `vm.runInNewContext(src,
  ctx)`; a property assigned to the contextified `ctx` after the run is visible to the script as a global, so
  `verdict: v => { ctx.exApproval = v; }` does reach `globalThis.exApproval`. The page holds the script as
  `<script>{DECISION_JS}</script>` (`brief-compose.py:1931`), so the extraction rule is satisfiable.
- **Mutation pins reproduce.** Manifest lengths today: `brief-compose` 150, `goal-tree` 702, `check-ask-store` 54,
  `page_markup` 87, `check-goal-status` 16, `explainer-serve` 257, `regen-pages` 68 — equal to the plan's baseline
  table (plan:46) and to `expected_mutations.py`. Arithmetic: 150+7=157, +2=159; 709+5=714; 54+2=56; Task 9 lists
  2+8+2=12. All consistent.

## Findings

### R3-CL-H1 — `ask_answerer` passes `--untyped recompose` unconditionally, and 8.14 refuses `--untyped` with a typed fragment: every NEW hand-written page loses answer write-into

- **Where:** plan:459-463 (Task 8 *Decisions*: "`recompose`: `ask_answerer.compose_with_brief_compose`, which
  recomposes an EXISTING page (legacy **or typed**)" and, two lines later, "Refused, exit 2, no file: … `--untyped`
  with a typed fragment"); plan:496 (8.14); plan:501-502 (Step 2: "`--untyped recompose` to `ask_answerer`'s two").
- **Code:** `ask_answerer.write_into_page` (`scripts/ask_answerer.py:707-760`) recomposes the page's
  `.fragment.html` — the fragment the author wrote — with an answer inserted, via `composer(tfrag, title, tpage)` =
  `compose_with_brief_compose` (line 650). After Task 8 every new hand-written fragment DECLARES `page-type` (that is
  how it is typed; Task 8 *One writer of the meta*: the declaration lives in the fragment and passes through).
  Generated pages never reach the recompose (`regenerated_by` returns early, line 723), so the recompose's
  population is exactly hand-written pages, legacy then typed.
- **Failure scenario:** the owner asks a question on any walkthrough or topic page composed after Task 8. The
  answerer writes the answer into the typed fragment and runs `brief-compose.py --content <typed> … --out <tmp>
  --untyped recompose` → exit 2 by 8.14's rule → `write_into_page` returns `the page could not be recomposed
  (brief-compose exit 2)`. The answer survives only in the ledger panel; the page itself never receives it. This is
  "something else the composer does today changes" (spec §5, the very clause R2-CX-H1 cites). No case catches it:
  `ask_answerer.py`'s end-to-end fixture (line 2546) is an UNTYPED fragment, and 8.4 recomposes a typed fragment
  WITHOUT `--untyped`.
- **Fix:** `compose_with_brief_compose` passes `--untyped recompose` only when `page_markup.page_type(<fragment
  text>)` is `None` (a `ValueError` → pass no flag, so the composer refuses with its own message). Keep 8.14 as
  is. Add an `ask_answerer.py` case: an answer written into a page composed from a `topic` fragment → `written ==
  True` and the recomposed page holds the answer — RED against the unconditional flag. Mutation: the flag passed
  unconditionally → that case. Reword plan:460-461 ("legacy or typed") to say which of the two carries the flag.
  (The alternative — let `--untyped recompose` accept a typed fragment — weakens 8.14's "two answers to one
  question" and is not recommended.)
- **fix-caused: YES** — from R2-CX-H1's fold (the `--untyped` flag, its 8.14 refusal, and the unconditional
  `ask_answerer` call). Component: **composer**. Round 2 also had a fix-caused finding in `composer` (R2-CX-H1 on
  the round-1 `--out` BOUND), so by the arming condition this is the **second consecutive fix-caused round in one
  component → Phase 6 arms for the composer's untyped-admission rule.**

### R3-CL-M1 — "A caller missing the flag is red at once" is false for three of the four generators

- **Where:** plan:468-470 (Task 8 *Who may compose*: "`regen-pages.py --self-test` composes each generator's
  page") and plan:502-505 (Step 3, "Expected: PASS, no generator case changed").
- **Code:** `regen-pages.py:675-676` — `_self_test` docstring: "No generator runs: every launch is a fake"; the
  launch used is `fake` (line 813). `gen-features-page.py` and `gen-goals-page.py` suites never call `main` (their
  only composer call is inside `main`, lines 2338 / 1752, after the suite). `gen-backlog-page.py`'s suite does run
  `main` (line 3444-3456), but with `HOME` redirected so the compose ALREADY fails by design ("it is always the
  no-Ask-tray arm"), and `main` handles a non-zero compose by writing the bare fragment and returning 0
  (lines 4486-4501) — a refusal for a missing `--untyped` is indistinguishable there.
- **Failure scenario:** the implementer misses the flag in `gen-features-page.py` (or `gen-goals-page.py`): every
  Step 3 suite is green, and in production the regen hook reports `features NOT rebuilt` on every source edit. Missed
  in `gen-backlog-page.py`: the live backlog page silently loses its Ask tray (the printed "WITHOUT the Ask tray"
  line is the only trace). Only `goal-tree.py` (suite case at 8839-8856 asserts `has_tray`) and `ask_answerer.py`
  (end-to-end) actually go red.
- **Fix:** Step 3 runs each of the three generators for real once, into a temporary `--out`, with the real tray
  source reachable (`HOME` unchanged): `python3 scripts/gen-features-page.py --out $T/f.html`, likewise
  `gen-goals-page.py`, `gen-backlog-page.py`; expected rc 0 and each page containing `id="qbox"` (gen-backlog's
  stdout says `Ask tray lifted`). Correct the sentence at plan:468-470 to name what does and does not go red.
- **fix-caused: YES** — from R2-CX-H1's fold (the verification claim was written with the flag). Component:
  composer (its callers).

### R3-CL-L1 — 8.13's second half (and 9.16) cannot exit 0 without a tray source

- **Where:** plan:495 (8.13: "then the same with `--untyped recompose` → exit 0 and the page written"); plan:586
  (9.16 composes an untyped fragment with `--out --untyped generator`).
- **Measured:** an untyped fragment composed with `--out` into a fresh temp directory, `HOME` and
  `EXPLAINER_SERVE_ROOT` isolated, exits 1: `no page in … contains an Ask tray. Refusing to write a brief without
  it … re-run with --source .agents/skills/explain-topic/seed-page.html`.
- **Failure scenario:** written as stated, the green half of 8.13 is red for a reason unrelated to typing; an
  implementer "fixing" it may loosen the wrong thing. Loud, not silent — hence Low.
- **Fix:** the triggers of 8.13 (second half), 8.14's typed case and 9.16 pass `--source <the suite's tray
  fixture>` as the existing `--out` cases do.
- **fix-caused: YES** — 8.13 was added by R2-CX-H1's fold (9.16's `--untyped generator` by the same fold).
  Component: composer. (Test-fixture under-specification; it does not change behaviour.)

### R3-CL-L2 — 6.5(a)'s claimed RED rests on an unasserted precondition

- **Where:** plan:364 (6.5(a): "a clean `docs/asks/` (the open read has NO problems, so `errors` has no `asks`
  key) … (a) is RED against the round-1 draft's append").
- **Code:** the open read's `problems` also include the OTHER-checkout copies (`ask_copies`, `goal-tree.py:2403`,
  and "the main checkout could not be named", line 2401). In a suite fixture with no main checkout or no git, that
  path writes `errors["asks"]` even when `docs/asks/` is clean — then the round-1 append would NOT raise and 6.5(a)
  would pass against it.
- **Fix:** 6.5(a) asserts its precondition in the same case: the same world with `read_answered_asks` NOT raising
  leaves `"asks" not in errors` (a control), then the raising run.
- **fix-caused: YES** — from R2-CX-H2's fold (6.5's split). Component: answered-asks. Low: the merge code itself is
  correct; only the case's power to go red against the old append is in question.

### R3-CL-L3 — 9.15's third click has no button to click

- **Where:** plan:585 (9.15: "set `'open'` and click again; then `'unread'` and click | 0, then 1, then 2 posts").
- **Code:** a successful send ends in `sent(tag, box, answer)` (`brief-compose.py:1382-1389`), which empties the box
  and offers only `change`; and it runs inside the `fetch(...).then`, so after a tick. The harness's `click(b,
  text)` records a miss when the text is absent.
- **Fix:** the trigger reads "…then tick, click `change`, set `'unread'`, click a choice".
- **fix-caused: no** — 9.15's sequence predates round 2 (round 2 changed only its harness and mutation mapping).

## Not covered

- I did not re-walk every spec FAILS IF against the task list; rounds 1-2 did, and round 2's fold added no spec
  surface beyond Task 8's admission rule, which is examined above.
- `check-fixture-variation.py` lists `brief-compose.py` (lines 158, 1245); whether the new 8.13/8.14 fixtures
  satisfy its PR-only variation rule was not run.

## Thrashing statement

Round 2: four fix-caused findings in `composer` and `answered-asks`. Round 3: R3-CL-H1, R3-CL-M1 and R3-CL-L1 are
fix-caused in **composer** (all from R2-CX-H1's `--untyped` fold); R3-CL-L2 is fix-caused in **answered-asks** (Low,
from R2-CX-H2). Two consecutive rounds with fix-caused findings in `composer` meet the Phase 6 arming condition —
the H1 is a substantive defect of the round-2 design (a caller-declared flag collides with the fragment-declared type
on the one caller that recomposes hand-written pages), not a wording residue.

VERDICT: NOT CONVERGED
