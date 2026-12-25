# Explain plugin, wave 2 — implementation plan (the backlog page; prerequisites P, slices S1–S8)

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

<!-- lands-as: explain wave 2 -->

**Status:** 🟠 current — DRAFT plan, written 2026-12-09 from the approved spec
`docs/superpowers/specs/2026-12-02-explain-plugin-wave-2-design.md` (owner approved 2026-12-03 20:41 PST;
re-confirmed 2026-12-09 10:43 PST with §8's answers Q1-A, Q2-A, Q3-A, Q4-A, Q5 carry, Q6-B, Q7-A, Q8-A, Q9-C,
Q10-C, Q11-A). Phase 2: dual adversarial review to convergence or the round cap (`docs/review-method.md` §0 Q4c)
before any task is dispatched. Nothing is built.

> **⟳ AMENDED 2026-12-19 — Tasks 5b and 5c are new, Tasks 6 and 7 are re-measured. Round 1 reviewed (both
> halves) and folded 2026-12-19 (`docs/reviews/coordinator/explain-wave2-plan-amend1-r1-coordinator.md`); round 2
> (Codex) and round 3 (Claude) reviewed and folded the same day (`…-r2-coordinator.md`, `…-r3-coordinator.md`).**
>
> **What changed.** A new slice S1b (Tasks 5b, 5c) lands before S2. Task 5b moves the status vocabulary out of
> `scripts/backlog_status.py` into a new module, `scripts/backlog_vocab.py` (component `backlog-vocab`), which
> `gen-backlog-page.py` and `check-docs.py` import instead. Task 5c moves the link-rule half of the generator's
> self-test case 3.7 into `check-page-links.py`'s own suite. Task 6's subset is eleven components, not ten.
> Task 7's *Measured before* carries today's figures. *Prices*, the slice map, the file map, the wiring pins,
> the Post-Plan Gate, *Choices the spec left open* and *Self-review notes* follow.
>
> **Why.** This plan was measured on 2026-12-09 at `0196e969`. Since then the generator and `check-docs.py`
> each gained `import backlog_status` (the status facet, backlog #471), and the generator's case 3.7 loads
> `scripts/check-page-links.py` by path. Task 6 as written expects one gap; there are three, and cut E closes
> only one of them.
>
> **MEASURED 2026-12-19 at `d7f7e3f05`** (worktree of branch `explain-w2-t6`, the ten-component subset declared
> in its working tree; each line is what the command printed):
> - `check-shipping-sets.py --closure docs/marketplace/shipping-sets.json docs/marketplace/components.json
>   --subset explain-wave-2`: `3 gaps`, rc 1 — `scripts/backlog_status.py`, `scripts/check-features.py`,
>   `scripts/check-page-links.py`.
> - `check-shipping-sets.py --component-closure docs/marketplace/components.json gen-backlog-page --subset
>   explain-wave-2`: `gen-backlog-page: 21 components, 13.25 h next-project, 61.5 h public`, with 14 `outside:`
>   lines. `check-docs` and `backlog-status` print the same tally.
> - The one-owner walker: `backlog_status.value_statement_files` over `scripts/` with nothing skipped names only
>   `backlog_status.py`; `value_statements` over that file's text with the `STATUSES` line replaced by an import
>   returns `[]`. So an import is not a second statement, and after the move the old file states nothing.
> - No entry of `scripts/mutations/gen-backlog-page.json` names case 3.7 in its `expect`.
>
> **SIMULATED, not built** (full copies of `d7f7e3f05` under the session scratchpad, text edits only, each
> re-read by the same two commands; no suite was run in any copy, and the simulated `backlog_vocab.py` was a
> copy beside an unchanged `backlog_status.py`, which gives the same edges as a move and proves nothing else):
>
> | Copy | Subset closure | `gen-backlog-page` component closure |
> |---|---|---|
> | cut E alone (Task 7 as written) | `2 gaps`: `backlog_status.py`, `check-page-links.py` | `21 components, 13.25 h next-project, 61.5 h public` |
> | Task 5b | `2 gaps`: `check-features.py`, `check-page-links.py` | `11 components, 6.75 h next-project, 29.25 h public` |
> | Tasks 5b + 5c | `1 gaps`: `check-features.py` | `10 components, 6.5 h next-project, 29 h public` |
> | Tasks 5b + 5c + 7 | `0 gaps`, rc 0 | `8 components, 5.5 h next-project, 23 h public` |
>
> The hours in the last three rows assume `backlog-vocab`'s inventory row at an argued 0.25 h / 0.25 h (the
> simulation copied `page-chrome`'s row). The wave-1 tallies moved in the same copies: `gen-features-page`
> 21 → 12 → 11 → 11 components and `regen-pages` 25 → 26 → 25 → 25, so wave 1's `closure-generator` and
> `closure-runner` expectations move with Tasks 5b and 5c (each task re-measures them).
>
> **REPORTED by the coordinator, not re-run for this amendment:** the generator dies in the wave-2 world with
> `ModuleNotFoundError: backlog_status`; growing the subset instead costs 8.0 h next-project / 38.75 h public
> for the 14 added components.
>
> **Who decided, and from what.** The coordinator, 2026-12-19, arguing from the owner's answer Q1-A (cut, do
> not grow). It is not a new owner answer. Rejected: growing the subset by the 14 components (by the
> coordinator's figure about five times the spec's argued price); deleting the import and restating the four values in the generator (a second
> statement of a one-owner rule, which `backlog_status.py`'s case 1.2 refuses); wrapping either load in
> `try`/`except` (spec §5: no load is optional).
>
> **⚠ What the owner should look at.** The spec argues 2.5 h for TWO new components and a subset of ten. This
> amendment makes it THREE new components, argued 2.75 h (2.0 + 0.5 + 0.25), a subset of eleven. The spec's
> text is not edited. Spec §8 rejected Q1-C partly because it added a library "with no argued figure"; this
> library has one, and it is a quarter hour — but it is the same shape of move, taken because the spec's own
> closure for Q1-A no longer exists on master. If that is a change of the spec's price rather than a plan
> detail, the amendment stops here and the spec is re-confirmed first.
>
> **Review owed.** Phase 2 review of this amendment (ids `explain-wave2-plan-amend1-r<N>-claude`,
> `-codex`, `-coordinator`) before Task 5b is dispatched.

> **For agentic workers:** REQUIRED SUB-SKILL: `superpowers:subagent-driven-development` — a NEW subagent per
> task, per fold and per review round. Steps use checkbox (`- [ ]`) syntax. Read the spec section each task
> names before writing anything; this plan argues from the spec and does not restate it.

**Goal:** In a repository holding only the wave-1 set plus `gen-backlog-page`, `check-docs` and `backlog-vocab` (the
status vocabulary both import; amendment 2026-12-19), a person writes a
backlog from a shipped template, runs one command, and gets the backlog page with a working Ask tray, served by
the wave-1 server, with nothing on the page describing this repository (spec §2).

**Architecture:** The status vocabulary moves to a module that loads nothing outside the subset, and the
link-rule half of one generator case moves to the suite that owns those rules (Tasks 5b, 5c; amendment
2026-12-19). The generator stops naming the features checker (cut E), reads its project content from a
per-project data file instead of five literals (cut F) while the three scripts that read those literals move to
the same file in the same slice (cut F′), writes under the one page-root rule `brief-compose.py` already owns
(cut G), refuses a missing backlog by name and seeds the tray on a first page (cut H), and its repository-bound
cases either build their own world or report NOT RUN, with the five hook cases moved to a suite shipped with the
hook (cut I). One instrument, parameterised by wave, proves it. Four prerequisites land first and are logged
apart from the wave's two calibration rows.

**Tech Stack:** Python 3 standard library only for every shipped file. One Node script (jsdom, already locked
at 26.1.0 by `package-lock.json` → `node_modules/jsdom`) belongs to the instrument and is not shipped.

**Spec:** `docs/superpowers/specs/2026-12-02-explain-plugin-wave-2-design.md`. Wave 1's plan,
`docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md`, is the house shape this plan follows.

**Every figure below was taken on 2026-12-09 at `0196e969` unless it says otherwise**, and names the command or
symbol that produced it. A figure marked **argued** is a price, not a measurement. *Self-review notes* lists
what was not measured.

---

## Global Constraints

- **The spec's decisions are closed.** §8's answers are not reopened by a task or a reviewer. A task that finds
  one unbuildable stops and reports; it does not pick another option.
- **Out of scope (spec §3):** the features page and `check-features` as a shipped tool; the edit hook as a
  shipped component; the public bar; any change to the backlog grammar; any model call.
- **Order.** Tasks 1–4 (prerequisites) merge before Task 5 is dispatched. No Codex run of Tasks 5–16 is
  dispatched before Task 3 has merged (spec §7 FAILS IF). Slices then land in order S1, S1b, S2 … S8, one pull request per
  slice, each branched from a fresh `origin/master`, opened as a DRAFT at slice start once
  `python3 scripts/ci-capacity.py --status` shows no heavy run in flight.
- **An edge is gone only when the name is gone from the file's text** (spec §5, "no load is optional"). A
  `try`/`except` around a load does not remove it.
- **Every script edit is a two-file edit** with `scripts/mutations/<stem>.json`. After any edit to a manifested
  script, run the anchors-only command Task 1 builds over every manifest.
- **Suite output contract.** A failing case prints `[FAIL] <case name>: …`; the summary line keeps each suite's
  existing `N/M … passed` form. rc 2 is CANNOT RUN and is never a pass. rc 4 is "cases NOT RUN", each named
  (`scripts/fixture_git.py` → `suite_rc`, `report_not_run`).
- **Never touch** the owner's home, `~/explainers`, or port 7391 from a case or the acceptance run. **Who builds
  the world depends on whose case it is** (round 1, Claude M6): `scripts/mkt_isolate.py` is in no
  `components.json` entry, so a shipped suite that imported it would gain an edge outside every shipping set and
  turn W-7 red.
  - **Instrument cases** (`check-explain-waves.py`'s `--wave 2` targets and the acceptance driver, Tasks 6 and
    15): the world is `scripts/mkt_isolate.py` → `build_world`. `World` has no page-root field; the instrument
    sets `EXPLAINER_SERVE_ROOT` in the env it passes to each child, to a directory disjoint from `World`'s
    `HOME`.
  - **Shipped suites** (the generator's own `--self-test`, `check-regen-backlog-hook.py`; Tasks 7–14): the world
    is `scripts/fixture_git.py`'s (the shipped `fixture-git` component) — `fixture_git.isolated()` around the
    suite, `HOME` and the page root each in its own temp directory; the case sets `EXPLAINER_SERVE_ROOT` in the
    env it passes to `default_out` or to the child it runs.
- **No fixture quotes the owner's words or this repository's backlog text.** Fixture rows are written new.
- **Cite code by symbol, never by line**, in every file this plan creates.
- **Every agent run is listed** in `docs/marketplace/spend-log.md` when it is dispatched, citing its agent id or
  its `--review-id`, with Start and End typed from `date '+%m-%d %H:%M'` at dispatch and at return (spec §7 item 3;
  the typed times are used only for a `reconstructed` run). Prerequisite runs go under
  `## Wave 2 prerequisites`; wave runs under `## Wave 2 (backlog page)`. **Both sections, each with the run
  table `Run | Task | Kind | Cites (agent id or review id) | Start | End | Row` and a `Coordinating sessions:`
  line, are in `docs/marketplace/spend-log.md` on this plan's own branch** (`explain-wave2-plan`), so they merge
  with the plan and before any task is dispatched; the first dispatch has somewhere to be logged (round 1, Claude
  M2; round 2, Codex H1 — the round-1 fold had stated this and not done it). Task 4 parses that format; it does
  not create it. **The coordinator refuses to dispatch any of Tasks 1–4 unless `git fetch origin master && git show
  origin/master:docs/marketplace/spend-log.md | grep -c '^## Wave 2'` prints 2** (it reads master, never the
  checked-out file: from this plan's own worktree a plain `grep -c` prints 2 before the merge — round 3, Claude L1).
- **The run lines travel on ONE branch, never in a slice's PR** (round 3, Claude M1). Every run line, for every
  task, is committed by the coordinator on the docs branch `explain-w2-spend-log` and pushed at each dispatch and
  at each return, so a typed time exists on the remote the moment it is typed. No slice's PR touches
  `docs/marketplace/spend-log.md`: two concurrent slices appending to one table would conflict. The branch lands
  (merged to master by the house rule, batched with other docs if `batch-ci.py` applies) before Task 16 runs the
  checker; runs dispatched after that landing (Task 16's own) are logged in Task 16's PR.
- **Ticks ride the slice's pull request.** The roadmap box and the backlog row change in the PR of the work they
  describe.
- **The repository is public. Never read anything under `.claude/plans/`.**

### Wiring pins

Each is a CI step in job `verify` of `.github/workflows/ci.yml`; the task that adds one also adds a case that
fails when the step's command string is absent from the workflow text.

| Pin | Step | Added by |
|---|---|---|
| W-1 | `python3 scripts/check-plan-code.py --anchors` | Task 1 |
| W-2 | `python3 scripts/check-spend-log.py --self-test` | Task 4 |
| W-3 | `python3 scripts/check-explain-waves.py --self-test` (replaces the `check-explain-wave1.py` step) | Task 5 |
| W-4 | `python3 scripts/check-explain-waves.py --wave 1 --run --require …` (same ids as today's list) | Task 5 |
| W-5 | `python3 scripts/check-explain-waves.py --wave 2 --run --require …`, grown slice by slice | Tasks 6–15 |
| W-6 | `python3 scripts/check-regen-backlog-hook.py --self-test` | Task 14 |
| W-7 | `python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json docs/marketplace/components.json --subset explain-wave-2` | Task 7 |
| W-8 | `python3 scripts/backlog_vocab.py --self-test` (amendment 2026-12-19) | Task 5b |

### The standard per-task footer

Every task ends with these, in this order. "Footer" in a task's steps means all of them.

1. **Track.** `TaskUpdate` the task; tick its checkbox here; append its line to `.superpowers/sdd/progress.md`.
2. **Behaviours review, when the task qualifies** (table below): one Codex pass over the task's Enumerated
   Behaviors table BEFORE any test is written, review id `explain-w2-task<N>-behaviours-r1-codex`, with a
   coordinator file carrying `REVIEW GAP: claude — behaviours pass is Codex-only by checklist`.
3. **Red first, for new or changed behaviour.** Each case of behaviour the task introduces or changes is run and
   seen to fail for the reason its name states before the code changes. A **regression case** — behaviour that
   already holds before the task (for example Task 3 behaviours 3 and 4: `verdict_record` without the new
   arguments omits both keys today) — is marked `regression` in its task's step and is proven instead by a named
   mutation of today's code that turns it red (round 1, Codex M3). Each task's "see N fail" list names only its
   new-behaviour cases.
4. **Both review halves** in round 1, alternating from round 2, capped per `docs/review-method.md` §0 Q4c.
   Ids: `explain-w2-task<N>-r<k>-claude`, `explain-w2-task<N>-r<k>-codex`, `explain-w2-task<N>-r<k>-coordinator`.
5. **Address** every finding or file it with a backlog row in the same PR.
6. **Record the run** in the spend log (the constraint above).

| Task | Qualifies for the behaviours review? | Why |
|---|---|---|
| 2, 4, 5b, 8, 9, 12, 15 | yes | more than 8 behaviours, or several error paths |
| 1, 3, 5, 5c, 6, 7, 10, 11, 13, 14, 16 | no | 8 or fewer behaviours, one error path |

---

## Review Focus

Inputs the spec implies and does not name. Each is pinned by a case in the task that owns the code.

1. **A data file that is present and wrong** — not JSON, a list at the top, a row key that is not a decimal
   string, a group member that is a string, an unknown top-level key. Expected: one refusal line naming the file
   and the key, rc 2, no traceback, no page. Owner: Task 8 (behaviours 4–8).
2. **A data file that lacks the key one reader needs** while holding the others. Expected: that reader refuses
   by name; it never reads "absent" as "empty". Owner: Task 9 (behaviours 2, 5, 8).
3. **A backlog that exists and holds no table** (empty file, prose only, a header row and no rows). Expected:
   an empty file or prose only is the same named refusal as a missing one, naming the template; a header with no
   rows builds a page that says it has no rows. Owner: Task 12 (behaviours 3–5).
4. **`EXPLAINER_SERVE_ROOT` naming a file, or a directory that does not exist.** Expected: the generator gives
   the refusal `brief-compose.py` → `served_root` gives, in the same words, and writes nothing under `HOME`.
   Owner: Task 11 (behaviours 3–4).
5. **A row whose `epic:` names a slug no features tree knows, in a repository with no features tree.** Expected:
   the page draws the slug as plain marked text and exits 0; here, `check-features.py` still refuses it. Owner:
   Task 7 (behaviours 2–3).

---

## Slice map

| Slice | Branch | Tasks | What merges | Outward-facing? |
|---|---|---|---|---|
| P-a | `fix-790-anchors-only` | 1 | the anchors-only command, its pre-push call, the checklist rule | no |
| P-b | `fix-789-acceptance-seam` | 2 | the acceptance seam of backlog #789 | no |
| P-c | `explain-w2-pt` | 3 | Start/End in the Codex verdict (spec §7 P-T) | no |
| P-d | `explain-w2-spend-checker` | 4 | the spend-log checker, the wave-1 dry run, backlog #788's wording | no |
| S1 | `explain-w2-s1-rename` | 5 | the instrument renamed and parameterised by wave | no |
| S1b | `explain-w2-s1b-vocab` | 5b, 5c | the status vocabulary in its own module; case 3.7's link-rule half in the checker's suite (amendment 2026-12-19) | no |
| S2 | `explain-w2-s2-targets` | 6, 7 | the wave-2 targets (red ones not required), cut E, the subset and W-7 | no |
| S3 | `explain-w2-s3-data` | 8, 9, 10 | the data file, the three readers moved, the literals gone | no |
| S4 | `explain-w2-s4-root` | 11 | cut G | no |
| S5 | `explain-w2-s5-first-run` | 12 | cut H | no |
| S6 | `explain-w2-s6-fixtures` | 13, 14 | cut I, the hook suite | no |
| S7 | `explain-w2-s7-acceptance` | 15 | the tray driver, `--wave 2 --acceptance`, the full `--require` list | no |
| S8 | `explain-w2-s8-record` | 16 | the acceptance record, the two rows, the checker's output, the ticks | no |

**The prerequisites are ordered, not independent** (round 1, Claude M2). Two edges run between them:
Task 2 must pass Task 1's `check-plan-code.py --anchors`, and Task 4's grader reads the `started_at`/`ended_at`
keys Task 3 writes. So: **P-a (Task 1) and P-c (Task 3) first**, built concurrently (disjoint files apart from
`ci.yml`, which only P-a touches); **P-b (Task 2) is dispatched after P-a has merged, P-d (Task 4) after P-c has
merged**, and P-b and P-d may then be built concurrently (`ci.yml` is touched only by P-d). The Codex halves of
Tasks 1–3 run before P-T exists, so their verdicts carry no Start/End and grade `reconstructed` from the typed
times; that is expected and is not a defect of Task 4.

## File map

| File | Change | Task |
|---|---|---|
| `scripts/check-plan-code.py` (+ manifest) | `--anchors` entry point | 1 |
| `.githooks/pre-push`, `docs/process-checklists.md` | call it; rewrite coordinator-fold rule 4 | 1 |
| `scripts/check-explain-wave1.py`, `scripts/mkt_isolate.py` (+ manifests) | backlog #789's fix | 2 |
| `scripts/codex-review.py` (+ manifest) | `started_at`, `ended_at` | 3 |
| `docs/marketplace/spend-log.md` | the two wave-2 sections and their run table; then the run lines | this plan's PR (present on its branch); the run lines on branch `explain-w2-spend-log`, landed before 16; 16's own runs in 16 |
| `scripts/check-spend-log.py` (+ manifest), `docs/backlog.md` | new checker; backlog #788 reworded | 4 |
| `scripts/check-explain-waves.py` (renamed from `check-explain-wave1.py`; manifest renamed too) | `--wave`; a wave-1 closure target's expectation, only if a measured set moves | 5, 6, 15; 5b, 5c, 7, 9 (only if a measured set moves) |
| `scripts/backlog_vocab.py` (+ new manifest `scripts/mutations/backlog_vocab.json`) | new: the status vocabulary and the pending set, MOVED from `backlog_status.py` | 5b |
| `scripts/backlog_status.py` (+ manifest) | the vocabulary leaves; every moved name re-exported; case 1.2 skips the new owner | 5b |
| `scripts/check-docs.py`, `scripts/goal-tree.py` (+ manifests) | import the vocabulary module; `goal-tree.py`'s one shared-object case follows | 5b |
| `scripts/check-page-links.py` (+ manifest) | gains the link-rule half of the generator's case 3.7 | 5c |
| `scripts/check-shipping-sets.py` | its self-test's pinned edge count, re-measured | 5b, 5c, 7 |
| `docs/marketplace/inventory.json` | new row `backlog-vocab` | 5b |
| `scripts/gen-backlog-page.py` (+ manifest) | the vocabulary import; case 3.7 split; cuts E, F, G, H, I | 5b, 5c, 7, 8, 10, 11, 12, 13 |
| `docs/backlog-page.json` | new: this repository's page content | 8 |
| `scripts/check-anchors.py`, `scripts/gen-goals-page.py`, `scripts/check-group-claims.py` (+ manifests) | read the data file | 9 |
| `.claude/hooks/regen-backlog-page.sh` | page path follows the rule; message names the data file | 10, 11 |
| `scripts/backlog-template.md` | new: the shipped template | 12 |
| `scripts/check-regen-backlog-hook.py` (+ manifest) | new: the five hook cases | 14 |
| `scripts/explain-tray-drive.mjs` | new: the jsdom driver (instrument, not shipped) | 15 |
| `docs/marketplace/components.json`, `docs/marketplace/shipping-sets.json` | component `backlog-vocab`; subset `explain-wave-2`; new files declared | 5b, 6, 12, 14 |
| `docs/marketplace/wave-2-acceptance.md` | new: the record | 16 |
| `docs/roadmap-to-launch.md`, `docs/backlog.md` | ticks | each slice |

**Registration every new or renamed script needs** (each owning task does all of these, and they are not
repeated per task): its name in the lists of `scripts/check-selftest-counts.py`; a row in
`scripts/sweep-costs.json`; the line `scripts/check-sweep-growth.py` asks for in `scripts/sweep-growth.jsonl`;
a caller or a `NO-CALLER:` reason for `scripts/check-ratchet-contract.py`; its files in
`docs/marketplace/shipping-sets.json` and, for a shipped file, its component's `files` in
`docs/marketplace/components.json`.

---

## Prices, stated before any work

Unit: the inventory's — hours of agent-run duration, review to the round cap included. All **argued**.

| Task | Argued h | Row | Steering page | Spec |
|---|---|---|---|---|
| 1 | 1.0 | prerequisite, logged apart | none | "S" (backlog #790's row) |
| 2 | 1.5 | prerequisite, logged apart | none | "S" (backlog #789's row) |
| 3 | 1.0 | prerequisite, logged apart | none | "S" (spec §7 P-T) |
| 4 | 2.5 | prerequisite, logged apart | none | not priced |
| 5 | 1.5 | component work | none | not priced |
| 5b | 3.0 | cuts E–I | none | not priced (amendment 2026-12-19; ⟳ 2.5 → 3.0 at the r1 fold) |
| 5c | 1.0 | cuts E–I | none | not priced (amendment 2026-12-19) |
| 6 | 2.0 | component work | none | not priced |
| 7 | 1.0 | cuts E–I | none | not priced |
| 8 | 1.5 | cuts E–I | none | not priced |
| 9 | 2.0 | cuts E–I | none | not priced |
| 10 | 1.5 | cuts E–I | none | not priced |
| 11 | 1.0 | cuts E–I | none | not priced |
| 12 | 2.0 | cuts E–I | none | not priced |
| 13 | 2.0 | cuts E–I | none | not priced |
| 14 | 1.0 | cuts E–I | none | not priced |
| 15 | 2.5 | component work | none | not priced |
| 16 | 0.5 | component work | none | not priced |

- **Cuts E–I row:** Tasks 5b, 5c and 7–14 = 3.0 + 1.0 + 1.0 + 1.5 + 2.0 + 1.5 + 1.0 + 2.0 + 2.0 + 1.0 =
  **16.0 h argued** (12.0 h before the amendment of 2026-12-19). Tasks 5b and 5c are cuts of the same
  closure, so their runs are logged under the row `cuts E–I`; the spend log's sentence naming that row's
  tasks ("Tasks 7–14") is widened by the coordinator on branch `explain-w2-spend-log`, not by a slice.
  **Why 3.0 h for a move of about 75 lines:** five of the moved names are rebound at run time (*Task 5b →
  The five names that are rebound*), which means 46 read sites in `backlog_status.py` rewritten to the owner, a
  refusing module class and three suite cases edited; four manifests and six registration sites change, and two
  wave-1 closure expectations are re-measured. (2.5 h before the r1 fold, which priced three rebound names and
  one binding kept for `ROOT`.)
- **Component work row:** Tasks 5, 6, 15, 16 = 1.5 + 2.0 + 2.5 + 0.5 = **6.5 h argued**.
- **Prerequisites, apart:** Tasks 1–4 = **6.0 h argued**.
- **Beside them, for the whole wave:** the steering page argues 3.0 h for three components; the spec argues
  2.5 h for two (`gen-backlog-page` 2.0 + `check-docs` 0.5, `docs/marketplace/inventory.json`, graded `argued`).
  Both omit the work spec §4 found, which is why this plan's figure is larger.
  ⟳ 2026-12-19: with `backlog-vocab` (argued 0.25 h next-project, 0.25 h public, the figure the three
  libraries `page-chrome`, `page-markup` and `fixture-git` carry) the wave ships THREE new components for an
  argued 2.75 h. The spec's sentence still says two and 2.5 h; it is not edited by this plan (the note at the
  top puts the difference to the owner). `backlog-status`'s own row (0.25 h / 0.5 h) is not re-argued.
- **What the prices lean on:** wave 1's log holds 68 run lines summing to 1,450 minutes, and its ten task groups
  span 12 to 362 minutes with a median of 158 (derived from the run table under `## Wave 1 (explain plugin)` in
  `docs/marketplace/spend-log.md`; those minutes are graded `reconstructed` there, so this is a guide, not a
  measurement of what a task costs).

---

## Prerequisites (logged apart; spec §8 Q9-C and Q10-C)

### Task 1: An anchors-only command (backlog #790)

**Files:** Modify `scripts/check-plan-code.py`, `scripts/mutations/check-plan-code.json`, `.githooks/pre-push`,
`docs/process-checklists.md` (coordinator-fold exception, rule 4), `.github/workflows/ci.yml` (W-1),
`docs/backlog.md` (row 790).

**Interfaces:**
- Consumes: `anchor_problems` (exists in `scripts/check-plan-code.py`).
- Produces: `anchors_main(root) -> int`, reached as `python3 scripts/check-plan-code.py --anchors`: runs
  `anchor_problems` over every file under `scripts/mutations/`, prints one line per unresolved anchor, exits 0 or
  1, exits 2 if the manifest directory cannot be read. No control run and no local-duration refusal.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | every anchor resolves | this tree | rc 0, a count of manifests read |
| 2 | one anchor resolves nowhere | a manifest copy with an edited anchor | rc 1, the manifest and entry named |
| 3 | an anchor resolves twice | a copy whose anchor text is duplicated in the script | rc 1 |
| 4 | manifest directory unreadable | a root with no `scripts/mutations/` | rc 2, `CANNOT RUN` |
| 5 | zero manifests found | an empty directory | rc 2 (a sweep over nothing is not a pass) |

- [ ] Write the five cases in the script's `--self-test`; see each fail.
- [ ] Implement `anchors_main`; the cases pass; add mutations (drop the rc-1 return; treat zero manifests as 0).
- [ ] Call it from `.githooks/pre-push`; rewrite checklist rule 4 to name the command; add W-1 and its pin case.
- [ ] Time it here and write the seconds into the PR body (not measured yet: the command does not exist).
- [ ] Commit. **Footer.**

**FAILS IF** a fold commit whose anchor resolves nowhere reaches the remote without a refusal (backlog #790's own
clause), or W-1 is absent from the workflow.

### Task 2: The acceptance seam (backlog #789)

**Files:** Modify `scripts/check-explain-wave1.py`, `scripts/mkt_isolate.py`, their manifests, `docs/backlog.md`
(row 789). This lands BEFORE the rename (Task 5) so the row's own symbols and counts still apply.

**Interfaces:**
- Consumes: `wave1_tree`, `acceptance`, `accept_main`, `NotRun` (exist); `preflight` in `scripts/mkt_isolate.py`.
- Produces: `wave1_tree` converts the map reader's `CannotRun` to `NotRun` beside its `Refused` conversion
  (`except (css.Refused, css.CannotRun)`); then `acceptance`'s except clause reads
  `(NotRun, iso.CannotRun, OSError)`. **The `_CSS.CannotRun` member is dropped deliberately** (round 1, Claude
  L10): after the conversion no map-reader `CannotRun` reaches the clause — `wave1_tree` converts it, and the
  contract read in `acceptance` already catches `css.CannotRun` itself (`except (OSError, css.CannotRun)` around
  `exec_edges`). This is backlog #789's measured fix (133/133 in a copy at `cf150b81`); behaviour 1 is the case
  that goes red if the conversion is missing. `preflight` returns a reason for a port outside 1–65535, and
  `accept_main`'s own copy of that check (`not 0 < port < 65536`) is **removed** in favour of `preflight`'s
  (round 1, Claude L9; the row's "drop or justify"): one bound, one place. `accept_main` keeps only the
  not-a-number refusal, which `preflight` cannot see.

**Enumerated Behaviors** (the five constructed inputs of the Phase 6 review's §4, plus the seam)

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | the map reader's `CannotRun` is converted at the seam | an unreadable map | `NotRun`, no traceback |
| 2 | a non-UTF-8 contract byte | a staged contract with byte 0xFF | that step NOT MET or a refusal |
| 3 | a `--status` pid of 2**70 | stand-in status output | NOT MET, no signal sent |
| 4 | `drive.py` says `pages: [5]` | stand-in drive record | that step NOT MET |
| 5 | port 65536 | `--port 65536` | `preflight` returns a reason; rc 2; the refusal line is `preflight`'s (no second check in `accept_main`) |
| 6 | a stand-in `iso` with no `CannotRun` | `load=` returns a bare object | a refusal naming the missing name |
| 7 | both refusal layers print on one channel | any refusal | one stream holds both lines |
| 8 | none of 1–6 is a false MET | each input above | no step reads MET that did not run |
| 9 | `_kill` on a pid the subject named | decision recorded in the case name | the plan's choice: signal only a pid the instrument itself started |

- [ ] Write cases 1–9; see each fail (inputs 2–6 end in a traceback today, per backlog #789's row).
- [ ] Make the row's edits; move the Codex H2 mutation to the new line; remove the Codex M1 entry; re-pin the
      manifest count from the count measured after the edit (today 46 entries,
      `scripts/mutations/check-explain-wave1.json`; the row's "45 → 44" predates that and is NOT reused).
- [ ] Suite green; `python3 scripts/check-plan-code.py --anchors` green. Commit. **Footer.**

**FAILS IF** a constructed input of that review's §4 ends in a traceback.

### Task 3: Start and End in the Codex verdict (spec §7, P-T)

**Files:** Modify `scripts/codex-review.py`, `scripts/mutations/codex-review.json`. NOT modified:
`scripts/record-review-verdict.py` (spec: it does not pass the new argument).

**Interfaces:**
- Consumes: `verdict_record`, `run_codex`, `main` (exist).
- Produces: `verdict_record(..., started_at: str | None = None, ended_at: str | None = None)`; each key is
  written only when its argument is not `None`, as `loosening_answers` is today. `main` takes
  `started_at` before the first `run_codex` call of its loop over candidate models and `ended_at` after the
  last, both UTC ISO 8601 with a `Z`. Every `emit` reached before the loop starts (a refusal) passes neither.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | a wrapper run records both fields | `main` with `codex` stubbed through `PATH` (the seam the wrapper's self-test already uses; `main` has no runner argument) | both keys present, `started_at` ≤ `ended_at` |
| 2 | the span covers every candidate model | a `PATH` stub that fails the first candidate model (`--model` absent, two candidates) and succeeds on the second | `started_at` precedes the first `run_codex` call, `ended_at` follows the second |
| 3 | not passed, not written | `verdict_record` without them | neither key in the record |
| 4 | the Claude-half writer is unchanged | `record-review-verdict.py` on a fixture | neither key |
| 5 | format | any run | both match `YYYY-MM-DDTHH:MM:SSZ` |
| 6 | a refusal before any Codex run carries neither | a refused invocation (an `emit(2, gate_ran=False, refused=True, …)` site, reached before `resolve_candidates()`) | neither key: no run, no span; Task 4 grades such a record `reconstructed` (its behaviour 3) |

- [ ] Write cases 1–6 in the wrapper's `--self-test`; see 1, 2 and 5 fail. Cases 3, 4 and 6 are `regression`
      (footer item 3; each holds today, because today no record carries either key — round 2, Codex M2): each is
      proven by a named mutation of the implemented code — in `verdict_record`, write both keys unconditionally
      (3 red), or default `started_at` to the current clock (4 red, since `record-review-verdict.py` builds its
      record through the same function's defaults); in `main`, take `started_at` from the clock when the `emit`
      closure is defined, before the refusal checks, instead of `None` (6 red: a pre-loop refusal then carries a
      start).
- [ ] Implement; mutation: drop the argument at `main`'s call (case 1 goes red, spec §7).
- [ ] `python3 scripts/codex-review.py --self-test` green. Commit. **Footer.**

**FAILS IF** a wrapper-written verdict lacks either field, or a verdict written by `record-review-verdict.py`
carries one.

### Task 4: The spend-log checker, run over wave 1 first (spec §7 items 1–7)

**Files:** Create `scripts/check-spend-log.py`, `scripts/mutations/check-spend-log.json`. Modify
`docs/backlog.md` (row 788 reworded: the typed `date` times are
the fallback for a `reconstructed` run, the harness record is the measure), `.github/workflows/ci.yml` (W-2).

**Interfaces:**
- Consumes: Task 3's `started_at` / `ended_at` keys in `docs/reviews/verdicts/<review-id>.verdict.json`.
- Produces: `python3 scripts/check-spend-log.py --wave <section title> [--transcripts DIR] [--verdicts DIR]`;
  `parse_runs(text: str, section: str) -> list[Run]`; `grade(run: Run, transcripts: Path, verdicts: Path) -> Graded`
  with `Graded.grade` one of `measured`, `reconstructed`; `unlisted(runs, sessions, transcripts) -> list[str]`;
  `coordinator_minutes(session_file: Path, worktrees: set[str]) -> int | None`. Run-table columns:
  `Run | Task | Kind | Cites (agent id or review id) | Start | End | Row`.

**The attribution rule for coordinator time (spec §7 item 6; an estimate, never added to a ratio).** A
coordinating-session record is attributed to the wave when it is a tool call whose text names one of the wave's
slice branches or worktree paths; consecutive attributed records less than 5 minutes apart form one span; the
row is the sum of spans. `gitBranch` is not read. If the dry run over wave 1 attributes nothing credible, the
row reads "not recorded" and says why.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | an agent run with one transcript | fixture `agent-<id>.jsonl` | `measured`, first to last `timestamp`, the `.meta.json` description printed |
| 2 | a Codex run with P-T fields | fixture verdict, `tool` `codex-review` | `measured`, `started_at` to `ended_at` |
| 3 | a verdict with no P-T fields, or another `tool` | fixture | `reconstructed` from the typed Start/End |
| 4 | a transcript that is absent | no file | `reconstructed`, by name |
| 5 | `reconstructed` with no typed Start and End | fixture line | rc 1 |
| 6 | two lines cite one id | fixture | rc 1 |
| 7 | an agent id matching two transcript files | two session folders | rc 1 |
| 8 | transcript folder or verdicts directory unreadable | a missing directory | rc 2, `CANNOT RUN` |
| 9 | the section is absent or holds no run line | fixture | rc 2 (nothing was graded) |
| 10 | row totals | mixed fixture | `measured` and `reconstructed` minutes printed apart, per row |
| 11 | unlisted runs | an uncited agent inside the window | listed with description and span; rc unchanged by it |
| 12 | an End before its Start, or an unparsable time | fixture | rc 1, the line named |

- [ ] Behaviours review (footer item 2). Write cases 1–12 over fixtures built in a temp directory; see them fail.
- [ ] Implement; mutations for 5, 6, 7, 8, 9 (each removes one refusal) and 11 (make the listing change the rc).
- [ ] **Dry run:** run `coordinator_minutes` over wave 1's coordinating transcript and the checker over
      `## Wave 1 (explain plugin)` read through an adapter flag `--legacy-columns`; commit the whole output as
      `docs/marketplace/spend-log-wave-1-check.txt`. This project's transcript folder holds 8 session files and
      1,199 `subagents/agent-*.jsonl` files (counted with `ls`, 2026-12-09); how many wave-1 runs still have a
      transcript is not measured until this step runs.
- [ ] Reword backlog #788's row; add W-2 and its pin case. Commit. **Footer.**

**FAILS IF** the checker grades a run `measured` from anything but the one cited record; exits 0 on behaviours
5–9 or 12; or Task 5 is dispatched before the dry-run output is committed.

---

## Slice S1 — one instrument, parameterised by wave (spec §8 Q8-A)

### Task 5: Rename `check-explain-wave1.py` to `check-explain-waves.py`

**Files:** `git mv scripts/check-explain-wave1.py scripts/check-explain-waves.py` and its manifest. Modify every
live reader of the old name: `scripts/check-shipping-sets.py`, `scripts/check-plan-code.py`,
`scripts/check-selftest-counts.py`, `scripts/check-fixture-variation.py`, `scripts/check-regen-features-hook.py`,
`scripts/sweep-costs.json`, `docs/marketplace/shipping-sets.json`, `.github/workflows/ci.yml` (W-3, W-4), and the
living docs that give the command (`docs/roadmap-to-launch.md`, `docs/marketplace/wave-1-acceptance.md` gets a
one-line note, its recorded command is history). NOT modified: `docs/reviews/**`, `scripts/sweep-growth.jsonl`'s
past lines, merged plans and specs.

**Interfaces:**
- Consumes: `TARGETS`, `SUBSET`, `wave1_tree`, `acceptance`, `accept_main`, `main` (exist, after Task 2).
- Produces: `Wave(subset: str, targets: tuple[Target, ...], tree, accept)`; `WAVES: dict[int, Wave]` holding
  key `1`; CLI `--wave N` required with `--run` and `--acceptance`, refused (rc 2) for an `N` not in `WAVES`;
  `--self-test` runs every wave's cases. `wave_tree(n, src, dst, extra=(), drop=(), files=None)` replaces
  the wave-1 tree builder, whose body becomes wave 1's branch of it; the old name does not survive as a second name.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | wave 1 unchanged | `--wave 1 --run --require <today's list>` | the same targets MET as before the rename |
| 2 | case count kept | `--self-test` | not below the count measured after Task 2 (134 at `0196e969`, by running it) |
| 3 | `--run` without `--wave` | bare `--run` | rc 2 naming the flag |
| 4 | an unknown wave | `--wave 9 --run` | rc 2 naming the known waves |
| 5 | the old name is gone | grep of the live files listed above | no occurrence outside history |

- [ ] Write cases 3–5 (5 as a self-test case over the listed files' text); see them fail.
- [ ] Rename and parameterise; update every reader; run `python3 scripts/check-plan-code.py --anchors`,
      `python3 scripts/check-selftest-counts.py --changed`, `python3 scripts/check-shipping-sets.py --map
      docs/marketplace/components.json`.
- [ ] Commit. **Footer.**

**FAILS IF** any wave-1 target changes its verdict across the rename, or a live file still names the old script.

---

## Slice S1b — the two edges master added (amendment 2026-12-19)

Both tasks remove an edge from the generator's closure without adding one that leaves the subset. Neither changes
what the page shows, what a status cell may hold, or what any other caller of `backlog_status` imports.

### Task 5b: The status vocabulary gets a module of its own

**Files:** Create `scripts/backlog_vocab.py`, `scripts/mutations/backlog_vocab.json`. Modify
`scripts/backlog_status.py`, `scripts/gen-backlog-page.py`, `scripts/check-docs.py`, `scripts/goal-tree.py` (one
case) and their four manifests; `scripts/check-shipping-sets.py` (the pinned edge count);
`scripts/check-explain-waves.py` (+ manifest) only where behaviour 13 finds a set that moved;
`docs/marketplace/components.json`, `docs/marketplace/shipping-sets.json`, `docs/marketplace/inventory.json`;
`.github/workflows/ci.yml` (W-8); and the registration sites of *File map*, plus the three that list
`backlog_status.py` by name today: `scripts/check-selftest-counts.py`, `scripts/check-fixture-variation.py`,
`scripts/check-plan-code.py`.

**Interfaces:**
- Consumes: in `scripts/backlog_status.py` (all exist) — `STATUSES`, `NEEDS_YOU`, `CLOSED`, `EVERY_ROW`,
  `row_pin`, `RECORD_PATH`, `norm_ask_path`, `load_record`, `PENDING`, `is_pending`, `bound_pending`, and the
  walker `value_statements` / `value_statement_files(directory, suite_names, skip)` behind case 1.2.
- Produces: `scripts/backlog_vocab.py`, the ONE file that states the four values, owning `STATUSES: tuple[str,
  ...]`, `NEEDS_YOU`, `CLOSED: frozenset[str]`, `EVERY_ROW`, `row_pin(line: str) -> str`, `ROOT`, `RECORD_PATH`,
  `norm_ask_path(p) -> str`, `load_record(path) -> dict`, `PENDING`, `is_pending(num: int, line: str) -> bool`,
  `bound_pending(pins)` (a context manager), and the private helpers those need. Its only sibling load is
  `fixture_git`, for its suite. `backlog_status.<name>` keeps answering for every one of those names.
  Component `backlog-vocab` (`roles: ["library"]`, package `comprehensibility`, phase `"1"`, files
  `["scripts/backlog_vocab.py"]`); `gen-backlog-page.py` and `check-docs.py` hold `import backlog_vocab as _BS`
  and no `backlog_status` substring.

**The move is a MOVE.** Each moved definition exists once, in the new file. `backlog_status.py` gets the names
back by import and states nothing: an import is not a statement to the walker (measured, note at the top). The
walker and case 1.2 stay in `backlog_status.py`, because a manifest's mutations are run against that script's
own suite; case 1.2's `skip` becomes the new file's name, so `backlog_status.py` is walked like any other
script from then on.

**What does NOT move:** `scripts/backlog-status-migration.json` is this repository's record and is declared in
no file list of `backlog-vocab`. In a tree without it, `PENDING` is `EVERY_ROW` (today's rule, kept).

**The five names that are rebound** (⟳ r1 fold; measured 2026-12-19 at `657cc7475` by searching `scripts/` for
every `<alias>.<NAME> =` and every `global <NAME>` naming a moved name): `PENDING` (`bound_pending`, and assigned
directly by the generator at `gen-backlog-page.py:4854`), `STATUSES` (the generator, `:3067` and `:4808`), `CLOSED`
(the generator, `:4702`), and `ROOT` and `RECORD_PATH` (the suite helper `_apply_cli`, `backlog_status.py:1560`,
for a temporary repository). Every one of those writers rebinds the OWNER after this task: the generator's `_BS`
then names `backlog_vocab`, and `_apply_cli` assigns `_V.ROOT` and `_V.RECORD_PATH`. A name taken by `from
backlog_vocab import PENDING` is a snapshot made at import and never sees a rebinding, so the contract is:

- **(a) One binding, the owner's.** `backlog_status.py` binds none of the five — no from-import, no assignment, no
  `global` naming one. Its own code reads each as `_V.<NAME>` at call time, `_V` being `backlog_vocab` imported as a
  module. That is 46 read sites outside the moved text (a tokenizer count at `657cc7475`: `ROOT` 17, `RECORD_PATH`
  11, `STATUSES` 16, `CLOSED` 2, `PENDING` 0), listed by line in the first step. `ROOT` included: there is no
  second root "kept for its own work" (r1, Claude F4, option b).
- **(b) Reads through the old name are forwarded.** `backlog_status.<NAME>` for the five is served by a
  module-level `__getattr__` from the owner, at call time.
- **(c) Writes through the old name are REFUSED, never forwarded and never shadowed** (r1, Codex HIGH). A module
  `__getattr__` forwards reads only: `backlog_status.PENDING = x` would create an attribute of the old module that
  shadows the owner from then on. So the old module's class is set to a `types.ModuleType` subclass whose
  `__setattr__` raises `AttributeError` naming `backlog_vocab.<NAME>` for every name of *Produces*
  (`sys.modules[__name__].__class__ = …`, on the object the `sys.modules` alias serves, so it holds when the file
  runs as `__main__`). No file assigns through the old name today (the search above), so the refusal breaks no
  importer.
- **(d) The other names of *Produces*** (`NEEDS_YOU`, `EVERY_ROW`, the functions) are rebound by no file today and
  may be taken by from-import; behaviour 3's identity holds for them because nothing rebinds them. A name that
  starts being rebound joins the five.
- **(e) The `__main__` alias.** `backlog_vocab.py` carries the same `sys.modules.setdefault("backlog_vocab",
  sys.modules[__name__])` that `backlog_status.py:35` carries (Decision 9), so run as `__main__` (its own
  `--self-test`, W-8) it is the one object that `import backlog_status` reaches (r1, Claude F2: without it a
  binding entered there was not visible through `backlog_status.PENDING`, measured in the reviewer's copy).

**Cases of `backlog_status.py`'s suite this task EDITS** (r1, Claude F1: in the reviewer's copy, built to this
design, these three went red beside case 1.2 and the expected `goal-tree.py` case). Each is kept green by giving
it the new world, never by loosening what it asserts:
- **3.22** ("the CLI and the page parser share one module object", `probe_identity`): its second probe asks
  `GB._BS is me`, which is false by design once the generator imports the vocabulary. It becomes two lines: the
  generator's `_BS` is `sys.modules["backlog_vocab"]`, and that is the object this module reads as `_V`.
- **3.24** ("the record is found from the script", `_found_from_script`): it copies ONLY `backlog_status.py` into
  each temp `scripts/`, so the import fails. It copies `backlog_vocab.py` beside it; the probe and the expected
  tuple are unchanged.
- **3.30** (`--check` over a temp tree of five copied scripts): the child crashes for the same reason. The copied
  set gains `backlog_vocab.py`.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | one owner | `value_statement_files` over `scripts/`, nothing skipped | exactly `backlog_vocab.py` |
| 2 | the old owner is now walked | a copy of `scripts/` with the four values stated again in `backlog_status.py` | case 1.2 names `backlog_status.py` |
| 3 | every moved name is re-exported, not copied | each constant and function name of *Produces*, read from both modules, at rest and — for the five rebound names — inside a rebinding of the owner's | `backlog_status.<name> is backlog_vocab.<name>` for every one, both times; and none of the five is a key of `vars(backlog_status)` |
| 3b | a rebinding of the owner reaches the old module's own code | `backlog_vocab.STATUSES` rebound to a tuple with a fifth word `zz-test` and `backlog_vocab.CLOSED` to `{"done", "parked"}`, then `backlog_status.classify("zz-test x")` and `backlog_status.reasons` over a parked row carrying ✅ | `"zz-test"`; no `contradicted-by-tick` — each read the rebound value, not an import-time snapshot (r1, Claude F3) |
| 4 | `PENDING` is live under the old name | inside `backlog_vocab.bound_pending({7: pin})`, then after it | `backlog_status.PENDING` is the bound mapping inside and the earlier value after |
| 4b | an assignment through the old name is refused, not shadowed | `backlog_status.PENDING = {}`, and the same for `STATUSES`, `CLOSED`, `ROOT`, `RECORD_PATH` and one function name | each raises `AttributeError` whose text names `backlog_vocab.<NAME>`; afterwards the owner's value is unchanged and `backlog_status.<NAME> is backlog_vocab.<NAME>` still holds (r1, Codex HIGH) |
| 5 | binding through the old name reaches the new readers | `backlog_status.bound_pending(...)` around the generator's `parse` and around `goal-tree.py`'s reader | both read the bound set (replaces `goal-tree.py`'s case "share one backlog_status") |
| 6 | `RECORD_PATH` has one binding | a child started in another directory printing both modules' `RECORD_PATH` | equal, and beside the script (case 3.24, edited as listed above, passes with its probe unchanged) |
| 7 | the temporary repository is one world (regression) | `_apply_cli` over a temp repository: write a record, read it back, normalise an absolute ask path inside it | the record read is the one written; the path comes back relative to the temp root |
| 8 | the two shipped readers do not name the old module | the text of `gen-backlog-page.py` and of `check-docs.py` | no `backlog_status` substring in either |
| 9 | no record | a directory holding `backlog_vocab.py`, `fixture_git.py` and no record file | the import does not raise; `PENDING is EVERY_ROW` |
| 9b | one object when the vocabulary runs as `__main__` | a child running `backlog_vocab.py` as `__main__` that enters `bound_pending({7: pin})`, imports `backlog_status` and prints whether `backlog_status.PENDING` is the bound mapping | `True` (r1, Claude F2) |
| 10 | the vocabulary answers for itself | `python3 backlog_vocab.py --self-test` in that directory | rc 0, or rc 4 naming each case NOT RUN |
| 11 | no case is lost | the four suites' counts | generator and `check-docs.py` each up by one, behaviour 8's text case (284 to 285, 21 to 22, read from each count line at `d7f7e3f05`): it is the only case on which *the reader imports the old module again* can die, since every read through the old name is forwarded (r3, Claude M1); `backlog_status.py`'s falls only by cases moved to `backlog_vocab.py`, each named with its destination, and rises only by this task's new cases; cases 3.22, 3.24, 3.30 are named as EDITED with what changed |
| 12 | the other importers are untouched | `gen-status-ask-page.py --self-test`, `goal-tree.py --self-test` | exit 0, with no text edit beyond `goal-tree.py`'s one case |
| 13 | closures | the subset closure; `--component-closure` for `gen-backlog-page`; wave 1's `closure-generator`, `closure-runner` | re-measured; where a set moved, its `--expect` list, its `closure_rule` summary line and the `self_test` case pinning it are updated to what the command prints (as Task 7 behaviour 6) |
| 14 | the map and the inventory accept the component | `check-shipping-sets.py --map docs/marketplace/components.json`; `check-inventory.py` | `0 gaps`; no finding naming `backlog-vocab` |

**Mutations** (each named in the manifest of the file it edits, with the case that turns red):
- `backlog_status.json`: *the old module takes `PENDING` by value* (a plain `from backlog_vocab import PENDING`)
  → behaviour 4. *Case 1.2 still skips the old owner* (`skip` left as `backlog_status.py`) → behaviour 2.
  *`_apply_cli` rebinds only its own root* → behaviour 7. *The `__setattr__` refusal is dropped* (an assignment
  shadows) → behaviour 4b. *`classify` reads a from-imported `STATUSES`* → behaviour 3b.
- `backlog_vocab.json`: every entry of `backlog_status.json` whose edit text now resolves in the new file moves
  here with its case. Four were found by name on 2026-12-19 — *the vocabulary gains a fifth value*,
  *`norm_ask_path` returns its input*, *`load_record` skips the canonical-path check*, *with no record PENDING
  is {} instead of EVERY_ROW*; `check-plan-code.py --anchors` is the authority on the full list. New: *the
  `sys.modules` alias is dropped* → behaviour 9b.
- `gen-backlog-page.json`, `check-docs.json`: *the reader imports the old module again* → behaviour 8. The eleven
  existing entries of those two manifests that mention `_BS` are re-resolved, not rewritten (the alias is kept).
- `goal-tree.json`: *goal-tree loads `backlog_status` by path, a second module object* is retargeted to behaviour 5.

- [x] Before any edit, paste four lists into the PR: every `_BS.<name>` the two readers use; every manifest
      entry anchored in the text that moves; every case of `backlog_status.py`'s suite that exercises only moved
      code; every read of the five rebound names in `backlog_status.py` outside the moved text, by line (46 at
      `657cc7475`; a different count is reported, not absorbed).
- [x] Write cases 2, 3, 3b, 4, 4b, 5, 8, 9, 9b, 10; see each fail. Cases 1, 6, 7 are regressions, proven by the
      mutations.
- [x] Move the definitions; re-export; make the five rebound names one binding (contract (a)–(e) above); switch
      the two imports; reword the generator's page text that names `scripts/backlog_status.py`
      (`gen-backlog-page.py:2672`) and `check-docs.py`'s docstring that names `backlog_status.PENDING`
      (`check-docs.py:506`, `backlog_marker_errors`; r1, Claude F5); change `goal-tree.py`'s case; edit cases
      3.22, 3.24, 3.30 as listed above.
- [x] Register the new script; add the component, its `shipping-sets.json` entry (`installed_files` and
      `components`, `expected_count` 1) and its inventory row — modelled on `page-chrome`'s, `cost` argued
      0.25 h next-project / 0.25 h public, a note saying it was split from `backlog-status` by this task. Append
      `backlog-vocab` to subset `explain-wave-2` if the subset is already declared on master. Add W-8 and its pin.
- [x] Re-measure behaviour 13; update the edge-count pin of `check-shipping-sets.py`. Run the suites of every
      file touched, `python3 scripts/check-plan-code.py --anchors`, `python3 scripts/check-selftest-counts.py
      --changed`.
- [x] Commit. **Footer.**

**FAILS IF** a second file under `scripts/` states the four values; a name of *Produces* is defined in both
modules; `backlog_status.py` binds any of the five rebound names (by import, assignment or `global`);
`backlog_status.<name>` can differ from `backlog_vocab.<name>` at any moment, for any name of *Produces*; an
assignment through `backlog_status.<name>` succeeds, or leaves an attribute of the old module behind; a binding
entered in `backlog_vocab.py` run as `__main__` is not visible through `backlog_status`; a case of
`backlog_status.py`'s suite other than 1.2, 3.22, 3.24, 3.30 and the moved ones needs an edit; either shipped
reader's text holds `backlog_status`; `backlog_vocab.py` loads a sibling other than `fixture_git`; or any other
importer of `backlog_status` needs an edit to keep passing.

### Task 5c: Case 3.7's link-rule half moves to the checker that owns the rules

**Files:** Modify `scripts/gen-backlog-page.py`, `scripts/check-page-links.py` and their manifests;
`scripts/check-shipping-sets.py` (the pinned edge count); `scripts/check-explain-waves.py` (+ manifest) only
where behaviour 5 finds a set that moved.

**Interfaces:**
- Consumes: the generator's case 3.7 and the functions it calls — `parse`, `attach_explainers`, `build`
  (`gen-backlog-page.py`), `link_html` (`page_markup.py`), and `unlinked_keys`, `nested_anchors`, `duplicate_ids`
  (`check-page-links.py`). All exist.
- Produces: the generator's case renamed `3.7: the final link pass leaves the explained element byte-equal`,
  asserting that half only; a new case in `check-page-links.py`'s suite, `the backlog page with one explained row
  passes the three link rules`, which loads `scripts/gen-backlog-page.py` by path, builds a page from fixture
  rows written new, links it and asserts the three rules return `[]`. No `check-page-links` substring is left in
  the generator's text (three mentions today: the load, the case name, one docstring).

**Why a split and not a deletion.** Case 3.7 asserts two things. The byte-equal half needs only `page_markup`,
which ships; it stays. The rules half needs the checker, which does not ship; it moves to the checker's side, so
the edge runs from the file that stays here to the file that ships (wave 1's Q1-A1 direction). A `try`/`except`
around the load would leave the name in the text and the gap open.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | the name is gone | the generator's text | no `check-page-links` substring |
| 2 | the generator's half holds | case 3.7, renamed | the explained element is byte-equal across the link pass; the case fails when the link pass rewrites inside it |
| 3 | the checker's half holds | the new case | the three rules report nothing for the built page, and the case fails when the built page carries an unlinked key |
| 4 | no assertion is lost | the two suites' counts | generator up by one, 285 to 286 (285 after Task 5b's behaviour 8 case; 284 at `d7f7e3f05`, by its count line): case 3.7, renamed, keeps its place and behaviour 1 is the one new case (r1, Codex M3); `check-page-links.py` up by one (108 to 109) |
| 5 | closures | as Task 5b behaviour 13 | re-measured and updated; the subset closure's only gap is `scripts/check-features.py` (simulated 2026-12-19) |

- [x] Write case 1 (its own text built so the case does not contain the name) and the new checker case; see case
      1 fail and the checker case fail on a page with a planted unlinked key.
- [x] Split the case; reword the docstring mention. Mutations: *the generator loads the checker again*
      (`gen-backlog-page.json`) → case 1; *the new case builds no explained row* (`check-page-links.json`) → the
      new case's own guard that exactly one explained element was built.
- [ ] Name the move in the PR (spec done item 8): case, assertion, destination suite. Re-measure behaviour 5;
      update the edge-count pin.
- [x] Commit. **Footer.**

**FAILS IF** the generator's text holds `check-page-links`, the generator's suite count falls, or the three
link rules are asserted over the backlog page by no suite.

---

## Slice S2 — the wave-2 targets, and cut E

### Task 6: The twelve wave-2 targets, red where the spec says red

**Files:** Modify `scripts/check-explain-waves.py`, its manifest, `docs/marketplace/components.json` (subset
`explain-wave-2` = wave 1's eight components + `gen-backlog-page` + `check-docs` + `backlog-vocab`; ⟳ eleven
since the amendment of 2026-12-19), `.github/workflows/ci.yml`
(W-5 with the five regression guards only).

**The subset is declared HERE, not in Task 7** (round 1, Codex H1 = Claude M3). Without it,
`check-shipping-sets.py --closure … --subset explain-wave-2` prints `CANNOT RUN: 'explain-wave-2' is no subset …`,
rc 2 (run 2026-12-09 at `ac25f527`), so `w2-closure` could only be NOT RUN at this task's head. Declared here
with all eleven components, after Tasks 5b and 5c, it reads NOT MET for its named reason: `1 gaps`, the gap
`scripts/check-features.py` (SIMULATED 2026-12-19, *Task 7 → Measured before*; measured at `d7f7e3f05` with ten
components and before those two tasks, it is `3 gaps`). ⟳ The ten-component declaration is committed on branch
`explain-w2-t6` with the amendment; `backlog-vocab` cannot be listed before `scripts/backlog_vocab.py` exists
(`check-shipping-sets.py` refuses a component whose file does not exist), so it joins when Task 5b's file is on
the branch. **Task 6 is not run before Tasks 5b and 5c have merged:** without Task 5b the generator cannot be
imported in the wave-2 world (reported by the coordinator, note at the top), so the targets that run it could
not reach the behaviour they judge. The map's shape check
(`check-shipping-sets.py --map`) does not judge a subset's closure, so a subset with a gap passes it; W-7, which
does, is added by Task 7 once the gap is closed.

**Interfaces:**
- Consumes: `Wave`, `WAVES`, `wave_tree`, `Target`, `NotRun`, `run_child`, `closure_target` (Task 5 and existing).
- Produces: the `explain-wave-2` entry of `subsets` in `docs/marketplace/components.json`; `WAVES[2]` with subset
  name `explain-wave-2` and targets `w2-closure`, `w2-closure-generator`
  (the component view, `--component-closure … gen-backlog-page --expect …`; ⟳ the `--expect` set is
  `gen-backlog-page,ask-answerer,backlog-vocab,brief-compose,check-docs,fixture-git,page-chrome,page-markup`,
  the eight components the simulation of 2026-12-19 printed after Tasks 5b, 5c and 7), `w2-no-backlog-refusal`,
  `w2-page-under-project-root`, `w2-no-foreign-content`, `w2-tray-on-first-page`, `w2-suites-fresh`,
  `w2-home-page-unchanged`, `w2-epic-still-refused`, `w2-g3-still-reads`, `w2-goals-still-reads`,
  `w2-group-claims-still-reads`; `BASE_COMMIT = "1b995b75"`; `page_facts(html: str) -> PageFacts` with fields
  `summaries: dict[int, str]`, `groups: dict[str, tuple[int, ...]]`, `edges: frozenset[tuple[int, str]]`.

Each target's FAILS IF and mutations are the spec's (§5, *What each cut must keep true*), word for word; this
task writes the rule and its self-test cases over stand-in inputs, and each later task turns one green.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | the six red-before targets and `w2-closure-generator` are red today | `--wave 2 --run` at this task's head, the subset declared | each NOT MET for its named reason (`w2-closure`: `1 gaps`, `scripts/check-features.py`; `w2-closure-generator`: `check-features` and `check-anchors` reached outside the `--expect` set — both simulated 2026-12-19, confirmed by this task's run), none CANNOT RUN |
| 2 | five regression guards are green today | same | MET |
| 3 | `w2-home-page-unchanged` needs history | a tree with no `1b995b75` | `NotRun` naming the commit, never MET |
| 4 | `page_facts` reads all three sets | two pages differing in one summary, one member, one edge | three differences reported |
| 5 | a guard cannot pass vacuously | each guard's stand-in with the planted item removed | NOT MET |
| 6 | `w2-tray-on-first-page` with no Node or no jsdom | stand-in | `NotRun`, and `--require` makes that rc 2 |

- [ ] Write the rules and cases; confirm behaviour 1 by running it and paste the twelve verdict lines into the PR.
      `1b995b75` is an ancestor of `0196e969` (`git merge-base --is-ancestor`, rc 0) and job `verify` checks out
      with `fetch-depth: 0`, so behaviour 3's history is present in CI.
- [ ] Add W-5 requiring only the five guards. Commit. **Footer.**

⟳ **Amended 2026-12-19 by the coordinator, at the build (the builder stopped and reported it): `w2-goals-still-reads` is
split in two.** Spec §5 lists it among the guards that are "green before and after", but its second clause ("given a
data file with no `ROOTS`/`DEPENDS` prints no refusal") is red today. Spec §4 finding 8 and this plan's Task 9 ("see 2,
5, 8 fail … two of three go silently empty today") both say so, and it was measured at `a68e18ce7`: the generator with
both literals emptied, `gen-goals-page.py --fragment-only` printed only `wrote fragment …`, rc 0. So:
`w2-goals-still-reads` keeps clause 1 (a planted root slug reaches the backlog bands) and stays a regression guard in
W-5. The new red-before target `w2-goals-refuses-missing` takes clause 2, and Task 9 (behaviour 5) turns it green.
Both of the spec's observations are kept, and W-5 still requires five guards. The wave now has thirteen targets.
Moving the whole guard to red-before was rejected, because it would drop clause 1's protection during Tasks 8 and 9,
when the data moves. Narrowing the FAILS IF was rejected, because it would edit the approved spec.

⟳ **Amended 2026-12-19 by the coordinator, at the build (a second builder stopped and reported it):
`w2-home-page-unchanged` reads the old backlog by the pre-#760 rule.** The status-word rule (backlog #471, PR #760,
merged 2026-12-16, after the spec) makes today's generator refuse `git show 1b995b75:docs/backlog.md`: rc 1,
`REFUSED: backlog #31: its Status cell starts with `*(was`…`, because 6 of its 741 rows have no status word. The
generator's five literals (`SUMMARIES`, `GROUPS`, `ANSWERS`, `ROOTS`, `DEPENDS`) are equal at `1b995b75` and at
`a68e18ce7`, so the refusal is about reading the old file, not about content. The guard's "after" side therefore
runs today's generator inside `backlog_vocab.bound_pending(backlog_vocab.EVERY_ROW)`, the module's own mode for
reading every row by the rule from before the migration (measured: rc 0, 741 rows). The spec's comparison and its FAILS IF
are unchanged. Comparing over today's backlog was rejected, because it changes the spec's words. Moving the guard to
red-before was rejected, because it would drop its protection during Tasks 8–10.

⟳ **Amended 2026-12-19 by the coordinator (round 2): the three data guards plant by a DECLARED stage.** What failed:
round 1's fix planted into every location present, so once Task 8 adds `docs/backlog-page.json` beside the literals,
a Task 9 reader that went back to the literals still sees the plant and its guard stays MET — the spec's own mutation
"point G3 / `parse_roots` / `load_groups` at the old location" passes (round 2, Codex HIGH). Why it cannot be read
from the world: after Task 8 both locations exist and the readers rightly read the literals; after Task 9 both exist
and the readers must read the file. So `scripts/check-explain-waves.py` declares it: `READERS_STAGE = "literals"`
until Task 9 sets it to `"data"`. In `"literals"` the plant goes where it goes today. In `"data"` it goes into the data
file's key ONLY (no data file, or a file lacking the key: NOT MET saying so), and while the literal exists a distinct
decoy goes into it; MET needs the plant reached and the decoy not reached, and a decoy reached is NOT MET `reader
still reads the generator's literal`. This applies to `w2-g3-still-reads`, `w2-goals-still-reads` and
`w2-group-claims-still-reads`; `w2-no-foreign-content` keeps planting everywhere, because it asserts that NO planted
content reaches a page, so a plant in more places only makes it stricter. Rejected: (a) planting both — it masks the
old-location mutation; (b) planting into the file only once it exists — it turns the three guards red at Task 8, while
the readers still correctly read the literals; (c) inferring the stage from the readers' source text — a text match on
another script is a SHAPE check that a rename defeats. In the same round `w2-goals-refuses-missing` stopped accepting
a `CANNOT RUN` line or a line that names `ROOTS` without the data file or a missing-word (round 2, Codex MEDIUM).

⟳ **Amended 2026-12-19 by the coordinator (round 3, a REDESIGN of the stage's plumbing — thrashing armed in
`wave2-data-guards`).** What failed: round 2's stage was a module DEFAULT, and round 1's plant-location cases inherited
it without saying so, so Task 9's one-line flip turned seven cases red that the plan never predicted (round 3, Claude
MEDIUM). What changed: the stage is a REQUIRED argument of every function that plants or judges by it, and only `main`
reads `READERS_STAGE`, handing it to the fetches; every self-test case passes the stage it means (Task 8's two states
at `"literals"`, Task 10's file-only state at `"data"`). Measured: flipping the constant in memory turns exactly one
case red, the one that pins it (Task 9 updates the two together). Also from round 3: at stage `"literals"` with the
literals gone the three guards are NOT MET naming the missed flip (Task 10's note); the goals decoy's root is no goal
node (`w2-decoy-goal-root`), so a reader taking ROOTS from the literal prints it in its stray warning; and the goals
refusal rule is the one Task 9's note states.

⟳ **Amended 2026-12-19 by the coordinator (round 4, a design review): `w2-g3-still-reads` makes TWO observations.**
What failed: the guard planted only a stale `ROOTS` key, but `check-anchors.py` judges G3's `ROOTS` and `DEPENDS` in
two independent loops, so a Task 9 that moved `ROOTS` and left `DEPENDS` on the literal kept the guard green, and at
Task 10 `_depends_roots` returns `[]` — the vacuity the spec's §4 finding 8 names (round 4, Codex BLOCKER; present
since this task's build). What changed: the guard also plants a `DEPENDS` entry (row `W2_ROW`) whose root is a second
stale slug, `w2-stale-dep-root`, by the same stage rules — at `"data"` into the data file only, with a decoy
`DEPENDS` entry onto `w2-decoy-dep-root` in the literal while it exists. MET needs both slugs named by the planted run,
neither by the control, and no decoy named.

**FAILS IF** a red-before target is MET before its cut lands, or a required target reports rc 4 or CANNOT RUN.

### Task 7: Cut E — the generator stops naming the features checker

**Files:** Modify `scripts/gen-backlog-page.py`, its manifest, `.github/workflows/ci.yml` (W-7; W-5 gains
`w2-closure`, `w2-closure-generator`); `scripts/check-explain-waves.py` (+ manifest) only if behaviour 6 finds a set
that moved (round 3, Claude L2).

**Interfaces:**
- Consumes: `parent_errors(rows, anchors)`, `node_slugs` (exist); Task 6's `w2-closure`, `w2-epic-still-refused`,
  and the `explain-wave-2` subset Task 6 declares.
- Produces: `node_slugs` deleted; `parent_errors(rows: list[dict], anchors: set[str] | None) -> list[str]` — with
  `None` it judges only `part of: backlog` parents. `main` passes `None`. `scripts/check-features.py` →
  `kind_problems` keeps passing its slug set, so the refusal stays on the side that owns the names.

**Measured before** (⟳ re-taken 2026-12-19 at `d7f7e3f05`, the ten-component subset declared in the working
tree): the subset closure prints `3 gaps` — `scripts/backlog_status.py`, `scripts/check-features.py`,
`scripts/check-page-links.py` — and `--component-closure … gen-backlog-page --subset explain-wave-2` prints
`gen-backlog-page: 21 components, 13.25 h next-project, 61.5 h public`. The figures this paragraph carried from
2026-12-09 (`1 gaps`; `8 components, 5.25 h next-project, 24.75 h public` before the cut and `6 components,
4.25 h next-project, 18.75 h public` after) were taken at `0196e969` and no longer hold.
**Simulated, not built** (the table in the note at the top): this cut alone leaves `2 gaps` and the closure at
21 components; after Tasks 5b and 5c the starting point is `1 gaps` and `10 components, 6.5 h next-project,
29 h public`, and this cut then gives `0 gaps` and `8 components, 5.5 h next-project, 23 h public` (hours with
`backlog-vocab` at its argued 0.25 h / 0.25 h). Every other mention of `check-features` in the generator is
prose (11 lines of the generator hold the name at `d7f7e3f05`, by `grep -c`; ten mentions beside the load on
2026-12-09); this task rewords them so the name is gone from the file's text.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | the name is gone | the generator's text | no `check-features` substring |
| 2 | unknown `epic:` on the page | a fixture row with `epic: nope`, no features tree | rc 0; the slug drawn as plain marked text |
| 3 | unknown `epic:` here | the same row through `check-features.py` | refused (`w2-epic-still-refused`) |
| 4 | backlog parents still judged | a row naming itself, a row naming a missing row | both refused by the generator |
| 5 | closure | W-7's command, the eleven-component subset, Tasks 5b and 5c merged | `0 gaps`, rc 0 |
| 6 | wave-1 component targets | `closure-generator`, `closure-runner` | re-measured; where a set moved, its `--expect` list, its whole `closure_rule` summary line (count and hours) and the `self_test` case pinning the list are updated to what the command prints (as Task 9's re-measure step) |

- [ ] Write cases 1, 2, 4; see 1 and 2 fail. Implement. Move the assertions of the cases that call `node_slugs` to
      `check-features.py`'s suite if it does not already hold them (name each move in the PR: done item 8).
- [ ] Add W-7 and its pin; extend W-5. Mutation: restore the load (spec's `w2-closure`).
- [ ] Commit. **Footer.**

**FAILS IF** W-7 prints a `gap:` or `REFUSED:` line, or an unknown `epic:` passes `check-features.py` here.

---

## Slice S3 — the data file (cuts F and F′, one slice; spec §8 Q2-A)

**The file.** `docs/backlog-page.json`, one object with exactly these keys:
`version` (the integer 1), `summaries` (row → string), `groups` (list of objects `title`, `framing`,
`falsifier`, `members`: list of integers), `answers` (row → list of `[question, answer]` pairs), `roots`
(slug → object `label`, `detail`), `depends` (row → `[relation, root, note]`), `notes` (literal name → list of
strings). Row keys are decimal strings. `RELATIONS` stays in the script: it is vocabulary (spec §4 finding 3).
`notes` carries the commentary that sits beside the literals today (113 comment lines between the first literal
and the end of `DEPENDS`, counted with `grep`), which JSON cannot hold as comments; it is shape-checked and
never rendered.

### Task 8: The data file and its one loader

**Files:** Create `docs/backlog-page.json`. Modify `scripts/gen-backlog-page.py`, its manifest.

**Interfaces:**
- Consumes: `SUMMARIES`, `GROUPS`, `ANSWERS`, `ROOTS`, `DEPENDS`, `RELATIONS` (exist).
- Produces: `DATA = ROOT / "docs" / "backlog-page.json"`; `class PageDataError(ValueError)`;
  `PageData` (fields `summaries: dict[int, str]`, `groups: list[tuple[str, str, str, list[int]]]`,
  `answers: dict[int, list[tuple[str, str]]]`, `roots: dict[str, dict[str, str]]`,
  `depends: dict[int, tuple[str, str, str]]`); `load_page_data(path: pathlib.Path) -> PageData` — an absent file
  returns an empty `PageData`; anything else wrong raises `PageDataError` naming the file and the key. In this
  task the literals stay and nothing reads the loader but its cases.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | the file equals the literals | `load_page_data(DATA)` vs the five literals | equal, field by field |
| 2 | absent file | a path that does not exist | an empty `PageData` |
| 3 | round trip of types | the real file | int keys, tuples, lists as the fields declare |
| 4 | not JSON | a file holding `{` | `PageDataError` naming the file |
| 5 | wrong top-level type | `[]` | `PageDataError` |
| 6 | unknown or missing top-level key | `{"version": 1, "sumaries": {}}` | `PageDataError` naming the key |
| 7 | a row key that is not a decimal string | `"summaries": {"1a": "x"}` | `PageDataError` naming the key |
| 8 | wrong inner shape | a member `"3"`, a `depends` value of length 2, a relation not in `RELATIONS` | `PageDataError` each |
| 9 | unsupported `version` | `2` | `PageDataError` naming the version |
| 10 | a directory at the path | a directory | `PageDataError`, not "absent" |

- [ ] Behaviours review. Write cases 2–10 over temp files and case 1 over the real file; see them fail.
- [ ] Write the file with a one-off script kept in the scratch directory (not committed) that dumps the literals;
      implement the loader. Mutations: return empty on a parse error; skip the version check; accept an unknown key.
- [ ] Commit. **Footer.**

**FAILS IF** the committed file differs from the literals in any field at this task's head.

### Task 9: The three readers read the data file (cut F′)

**Files:** Modify `scripts/check-anchors.py`, `scripts/gen-goals-page.py`, `scripts/check-group-claims.py`,
their manifests; `scripts/check-explain-waves.py`'s `READERS_STAGE = "data"` (⟳ 2026-12-19, round 2 of Task 6: the
one edit that moves the three data guards to plant into the data file only, with a decoy in the literals — ⟳ 2026-12-19,
Task 6 round 3: together with the ONE self-test case that pins the constant, the case named `r2 R7: READERS_STAGE is
"literals" until plan Task 9 sets it to "data", …`, whose expected value becomes `("data", "NotRun")`; every other case
passes its stage explicitly, so the flip turns that case red and no other, measured); and
`scripts/check-explain-waves.py` (+ manifest) **only if** the re-measure step below finds a
closure set that moved (round 3, Claude L2). Each reads the file with `json.load` and takes only its own keys; **none imports or reads the
generator for content** afterwards, and none calls `load_page_data`. The generator's other uses by these readers
are not content, and each is named with what happens to it (round 1, Claude M4):

| Reader | Use today | After Task 9 |
|---|---|---|
| `gen-goals-page.py` → `main` | imports the generator (`_gbp_rows`) to call `publish_rows` | **stays**: publishing the backlog rows is the generator's job, not content |
| `gen-goals-page.py` → `main` | `CANNOT RUN` when `scripts/gen-backlog-page.py` is missing | **stays** for `publish_rows`; the message stops citing ROOTS/DEPENDS and names the data file for those |
| `check-group-claims.py` → `_index_words` | imports the generator (`_gbp_idx`) for `INDEX_TITLE`, `INDEX_DEK` | **stays**: these two are the generator's own page vocabulary (the index section every project's page renders), not project content; they are not data-file keys |
| `check-group-claims.py` | imports the generator (`_gbp`) for `GROUPS` | **goes**: reads `data["groups"]` |
| `check-anchors.py` → `main` | `CANNOT RUN` when the generator is missing, "so G3 cannot be checked" | **becomes** the refusal for a missing data file; G3 no longer needs the generator |

So the three readers' component closures are expected to keep the generator where a stay above holds, and the
step after implementation re-measures them.

**Interfaces:**
- Consumes: `docs/backlog-page.json`'s keys `roots`, `depends`, `groups` (Task 8); Task 6's `w2-g3-still-reads`,
  `w2-goals-still-reads`, `w2-group-claims-still-reads`.
- Produces: `check-anchors.py`: `_depends_roots(data: dict) -> list[tuple[str, str]]` — `(item, root)` pairs,
  the type it returns today, which `audit`'s `for item, root in _depends_roots(...)` unpacks — G3 judged over `data["roots"]` and
  `data["depends"]`. `gen-goals-page.py`: `parse_roots(data: dict) -> …` with the return type it has today.
  `check-group-claims.py`: `load_groups(path) -> list` reading `data["groups"]`.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | G3 still judges | a stale root slug planted in a data copy as a `roots` key, and a stale slug as the root of a `depends` entry (⟳ 2026-12-19, Task 6 round 4) | `check-anchors.py` refuses each, by name |
| 2 | G3, key missing | a data copy without `depends` or without `roots` | rc 2 `CANNOT RUN` naming the key; never vacuous |
| 3 | G3, file missing | no data file | rc 2 `CANNOT RUN` |
| 4 | goals bands still drawn | a root planted in a data copy | it reaches the backlog bands |
| 5 | goals page, key missing | a data copy without `roots`, and one without `depends` — each key missing alone, the other kept (⟳ 2026-12-19, Task 6 round 4, R15) | a printed refusal, rc 2, for each |
| 6 | goals page, file missing | no data file | the refusal it prints today for a missing generator, renamed |
| 7 | group claims still judged | a group with one open member planted | refused |
| 8 | group claims, key missing or file missing | each | rc 2 `CANNOT RUN` naming it |
| 9 | none reads the generator for content | the three files' text | no read of `ROOTS`, `DEPENDS` or `GROUPS` out of `gen-backlog-page.py` (by text or by import); the uses the table above keeps are the only remaining ones |
| 10 | suites keep their counts | each `--self-test` | not below 27, 94 and 31 (measured by running each) minus named moves |
| 11 | the three guards judge the new location | `READERS_STAGE = "data"`, then `--wave 2 --run --require` `w2-g3-still-reads`, `w2-goals-still-reads`, `w2-group-claims-still-reads` (⟳ 2026-12-19, Task 6 round 2) | each MET: the plant in the data file reached, the decoy in the literal not reached (for G3, both its observations: the stale `roots` key and the stale `depends` root, each with its own decoy — ⟳ 2026-12-19, Task 6 round 4) |

- [ ] Behaviours review. Write cases; see 2, 5, 8 fail for the right reason (the spec's point: two of three go
      silently empty today). Implement. Mutations: the spec's "point … at the old location", one per reader.
- [ ] Re-run `python3 scripts/check-shipping-sets.py --component-closure docs/marketplace/components.json
      <component> --expect …` for the components `gen-goals-page`, `regen-pages` and `gen-features-page`. The
      last two are the components W-4's wave-1 targets `closure-runner` and `closure-generator` measure
      (`check-explain-waves.py` → `TARGETS`; a target id given as `<component>` is rc 2 `CANNOT RUN: … is no
      component` — round 2, Codex M1). If any printed set changes, update all three places that pin it, to what
      the command prints: that target's `_expect(...)` list in `TARGETS`; its `closure_rule` summary line, whole
      (the component count AND the hours — the rule matches the line, so a count-only edit stays NOT MET); and the
      `self_test` case that pins the list literally (for `closure-runner`, the case named "closure-runner expects
      Task 3 Step 3's literal 20 …"). Name the change in the PR (round 3, Claude L2).
- [ ] W-5 already requires the three guards; confirm MET. Commit. **Footer.**

⟳ **Amended 2026-12-19 by the coordinator (Task 6 round 2; the rule replaced in round 3): behaviour 5's "printed
refusal" is read by `w2-goals-refuses-missing`,** which needs rc non-zero, no traceback, and ONE line that names
`roots` or `depends` (any case) AND the data file (`backlog-page.json`, or the words "data file") AND a negation
(`missing`, `lacks`, `no `, `absent`, `not found`, `neither`) — for example `REFUSED: docs/backlog-page.json lacks
roots` or `REFUSED: key 'roots' not found in the data file`, each MET. A `CANNOT RUN` line counts when it meets the
same line test, so behaviours 2, 5 and 8 may share one loader in the `CANNOT RUN` idiom (`CANNOT RUN —
docs/backlog-page.json lacks roots` is MET); one that names no data file (`CANNOT RUN — cannot load ROOTS parser:
missing dependency`) is not. Round 3 replaced round 2's rule, which refused every `CANNOT RUN` line and accepted a
line naming roots with either the data file or a missing-word — so `reading roots from docs/backlog-page.json` before
an unrelated failure passed, and `… not found in the data file` did not (round 3, Claude L2, L3).
⟳ **2026-12-19, Task 6 round 4 (coordinator ruling R15): the target runs TWO inputs, each key missing alone** — the
data file without `roots` (`depends` kept) and without `depends` (`roots` kept), each literal emptied only for its
own key — and is MET only if EACH run meets the line rule above; the NOT MET reason names the input that failed. A
reader that refuses only when both keys are missing is NOT MET. This is the stricter reading of spec `:258`'s "no
`ROOTS`/`DEPENDS`", which also satisfies row 5's "or".

**FAILS IF** any reader exits 0 on a data file lacking its key.

### Task 10: The literals leave the script (cut F)

**Files:** Modify `scripts/gen-backlog-page.py`, its manifest, `.claude/hooks/regen-backlog-page.sh` (its
message names the data file, not `GROUPS` in the script), `.github/workflows/ci.yml` (W-5 gains
`w2-no-foreign-content`, keeps `w2-home-page-unchanged`).

**Interfaces:**
- Consumes: `load_page_data`, `PageData`, `PageDataError`, `DATA` (Task 8); `page_facts`, `BASE_COMMIT` (Task 6).
- Produces: the five literals deleted; `build(..., data: PageData)` and every helper that read a literal takes
  it from `data`; `main` loads `DATA` once, and a `PageDataError` is one refusal line and rc 2. Importing the
  module with no data file present succeeds (`scripts/check-features.py` and
  `scripts/check-reference-namespace.py` import it for other rules).

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | no foreign content | two staged backlogs, a marker planted in every key of this repository's data file | neither page holds a marker; each holds its own rows; the row sets differ |
| 2 | home page unchanged | generator at `1b995b75` vs now, over `git show 1b995b75:docs/backlog.md` and this repository's data | equal summaries, groups with members, edges |
| 3 | no data file | a staged world with a backlog only | rc 0, a page with rows, no group or dependency section invented |
| 4 | a bad data file | Task 8's behaviour 4 through `main` | one refusal line, rc 2, no page written |
| 5 | import with no data file | `importlib` in an empty tree | no exception |
| 6 | the literal names are gone | the generator's text | no `SUMMARIES =`, `GROUPS =`, `ANSWERS =`, `ROOTS =`, `DEPENDS =` |

- [ ] Write cases 3–6; see them fail. Implement. Re-anchor every mutation whose anchor sat in the moved range
      (`python3 scripts/check-plan-code.py --anchors` lists them) and move each to the data file or delete it
      with a stated reason. Mutations: the spec's four (ship this repository's data; render no rows; point the
      loader at an empty file; drop one group).
- [ ] Case count: state the count before and after in the PR, each removed or moved case named (done item 8).
- [ ] Commit. **Footer.**

⟳ **Amended 2026-12-19 by the coordinator (Task 6 round 3): this task is what catches a Task 9 that skipped its
flip.** With the literals deleted and `READERS_STAGE` still `"literals"`, each of `w2-g3-still-reads`,
`w2-goals-still-reads` and `w2-group-claims-still-reads` is NOT MET `READERS_STAGE is still 'literals' but the
generator's literals are gone — plan Task 9 sets it to 'data'`, and W-5 requires all three. Before this round a
skipped flip stayed green through Task 10, the plant going into the file.
⟳ **Amended 2026-12-20 by the coordinator (Task 9 round 2, CL2-M1): three reader mutations read the generator's
literals and go when the literals go.** They are the "old location" entries of `scripts/mutations/check-anchors.json`,
`scripts/mutations/gen-goals-page.json` and `scripts/mutations/check-group-claims.json`, which make `read_data`,
`load_roots_data` and `load_groups` return `ROOTS`, `DEPENDS` or `GROUPS` from `gen-backlog-page.py`. This task must
delete each of the three, or re-point it at something that still exists, in the same commit that deletes the literals,
and name each in the PR. **The `--anchors` step above will not list them:** their anchors sit in the readers, which
this task does not edit, so they still resolve. After the deletion each would raise `AttributeError`; Task 9's round 2
made the named cases record that raise, so a surviving entry is still killed and attributed, but it then models a crash
and no reader regression.

**FAILS IF** `w2-home-page-unchanged` or `w2-no-foreign-content` is NOT MET, or the suite counts fewer cases than
253 minus the moves this plan names (Tasks 7, 13, 14).

---

## Slice S4 — the page root (cut G; wave-1 Q4-A carried)

### Task 11: The generator follows the one page-root rule

**Files:** Modify `scripts/gen-backlog-page.py`, its manifest, `.claude/hooks/regen-backlog-page.sh`,
`.github/workflows/ci.yml` (W-5 gains `w2-page-under-project-root`).

**Interfaces:**
- Consumes: `served_root(env=os.environ) -> pathlib.Path` in `scripts/brief-compose.py` (exists; already in the
  generator's closure).
- Produces: `DEFAULT_OUT` deleted; `default_out(env=os.environ) -> pathlib.Path` returning
  `served_root(env) / "backlog-table.html"`, resolved when `main` runs, never at import. The hook asks the
  generator for the path (`gen-backlog-page.py --print-out`) instead of holding `$HOME/explainers`.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | variable set | `EXPLAINER_SERVE_ROOT=<dir>` | the page is under `<dir>`; nothing under `<HOME>/explainers` |
| 2 | variable unset | this repository, no variable | the path it has today (`~/explainers/backlog-table.html`), computed in a staged `HOME` |
| 3 | variable names a file | a file path | `served_root`'s refusal, rc 2, nothing written |
| 4 | variable names a missing directory other than the project's own | a missing path `<cwd>/other-pages` (not `<cwd>/docs/explainers`, which is behaviour 4b's exception) | the same refusal `brief-compose.py` gives; rc 2; nothing created |
| 4b | variable names the project's own root, not yet created | `<cwd>/docs/explainers` absent in a fresh world | `served_root` returns it (its documented exception, `brief-compose.py` → `served_root` docstring, S6 r1); the generator creates it after the page has built and writes the page there; rc 0 |
| 5 | `--out` given | explicit `--out` | wins over both |
| 6 | the hook agrees | hook run with the variable set | it reports the same path the generator wrote |
| 7 | import has no side effect | import with a bad variable | no exception until `main` |

- [ ] Write cases; see 1, 3, 4, 4b, 6 fail. Implement: `main` makes the returned root only after the page has built,
      as `brief-compose.py` → `main` does (`out.parent.mkdir(parents=True, exist_ok=True)`) — the
      refusal stays `served_root`'s; the generator adds no second rule. Mutations: restore `DEFAULT_OUT` (the
      spec's); drop the `mkdir` (4b goes red).
- [ ] Commit. **Footer.**

**FAILS IF** any run with the variable set leaves a file at `<HOME>/explainers/backlog-table.html`.

---

## Slice S5 — the first run (cut H; spec §8 Q3-A, Q4-A)

### Task 12: A named refusal, a shipped template, and the tray on a first page

**Files:** Create `scripts/backlog-template.md`. Modify `scripts/gen-backlog-page.py`, its manifest,
`docs/marketplace/components.json` (`gen-backlog-page`'s `files` gains the template),
`docs/marketplace/shipping-sets.json`, `.github/workflows/ci.yml` (W-5 gains `w2-no-backlog-refusal`).

**Interfaces:**
- Consumes: `default_out` (Task 11); `load_page_data` (Task 8); the seed page
  `.agents/skills/explain-topic/seed-page.html` (a wave-1 file of `skill-explain-topic`).
- Produces: `TEMPLATE = pathlib.Path(__file__).with_name("backlog-template.md")`; `REFUSED_NO_BACKLOG = 2`;
  `main` on a missing or table-less `docs/backlog.md` prints ONE line holding both the missing path and
  `TEMPLATE`'s path and returns `REFUSED_NO_BACKLOG`; when `brief-compose.py` refuses for want of a source page,
  `main` re-runs it once with `--source <seed page>` and the page carries the tray. The template is new text:
  a table in `TABLE_SCHEMAS`' shape, every row ending `⟦kind: …⟧`, every Bundle cell a run of `(tag)` groups.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | no backlog | a staged world without `docs/backlog.md` | rc 2; one line naming the path and the template; no `Traceback` |
| 2 | a directory at the backlog path | `docs/backlog.md/` | the same refusal |
| 3 | an empty backlog | a zero-byte file | the same refusal, naming the template |
| 4 | prose only, no table | a file with a heading and a paragraph | the same refusal |
| 5 | a header row and no rows | header and separator only | rc 0; a page stating there are no rows |
| 6 | the template builds clean | a world whose backlog is a copy of the template | rc 0 and no `⚠` line on either stream |
| 7 | the template is not this repository's | the template's text | no row title found in this repository's `docs/backlog.md` |
| 8 | first page has the tray | a fresh world, no explainer directory | the page holds `id="qbox"`, `id="sendbtn"`, `id="sentnote"` |
| 9 | seed page absent | the world without the seed file | the page is written trayless AND the run says so, as today; rc 0 |
| 10 | the seed run itself fails | a stand-in composer exiting non-zero twice | trayless page, the composer's message shown, rc 0 |
| 11 | the template file is missing | the script staged alone | the refusal still names the expected path; no traceback |

- [ ] Behaviours review. Write cases; see 1–4, 6, 8 fail (1 ends in `FileNotFoundError` today — run on
      2026-12-09 in a staged tree). Implement. Mutations: the spec's (delete the refusal; name the path but not
      the template; drop the seed remedy) plus "the template gains a warning".
- [ ] Commit. **Footer.**

**FAILS IF** the rc for a missing backlog is anything but 2, or no single output line names both paths.

---

## Slice S6 — own fixtures (cut I; spec §8 Q5 carrying wave-1 Q7-A and Q8-A, and Q6-B)

**Measured 2026-12-09** in a staged tree holding the wave-1 set, the generator, `check-docs.py`,
`check-features.py`, `check-anchors.py`, `docs/features.md` and the generator's `SAMPLE` as the backlog (the
spec's probe): `gen-backlog-page.py --self-test` prints `234/253 passed`. The 19 failing case names fall into:
11 over the real backlog or real `DEPENDS`/`GROUPS`; 4 `main RUN end to end` cases; 3 hook cases; 1
`layout: the card renders its body through layout_body`. With only the wave-2 files added, the suite does not
start (`FileNotFoundError` on `docs/backlog.md`).

### Task 13: The generator's suite answers for itself in a fresh repository

**Files:** Modify `scripts/gen-backlog-page.py`, its manifest, `.github/workflows/ci.yml` (W-5 gains
`w2-suites-fresh`).

**Interfaces:**
- Consumes: `not_run`, `report_not_run`, `is_source_repository`, `suite_rc` in `scripts/fixture_git.py` (exist;
  `fixture-git` is a wave-1 component); `load_page_data` (Task 8); `TEMPLATE` (Task 12).
- Produces: `self_test` prints the NOT RUN line with `k = report_not_run()` just before its summary line and
  returns `suite_rc(passed, ran, k)` — an int, as `suite_rc(passed: int, ran: int, not_run: int)` requires
  (round 1: `not_run_names()` returns a tuple, and `() > 0` raises `TypeError`); the names come from
  `not_run_names()` only where they are printed. The 11 real-content cases call
  (⟳ 2026-12-20, Task 10 r1 CL-M1: MEASURED 78, not 11 — with `docs/backlog-page.json` removed from a copy of
  the r1 fold's tree, parent 8381dcbdb, the self-test reached its tally `237/315 passed`, rc 1, no traceback,
  and all 78 failing cases named that file) `not_run(name, why)` when `is_source_repository(ROOT)` is false, and run unchanged here. The 4 `main RUN` cases
  and the `layout` case build their own world from `SAMPLE` and run everywhere.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | here | `--self-test` in this repository | rc 0; every case runs |
| 2 | staged world | `--self-test` in the wave-2 world | rc 4; exactly the real-content cases named NOT RUN; none failing |
| 3 | the 4 `main RUN` cases | the staged world | pass |
| 4 | the `layout` case | the staged world | passes |
| 5 | a real-content case that reads the real backlog without the guard | the spec's mutation | fails in the world, is not skipped |
| 6 | `check-docs.py --self-test` | the staged world | rc 0 (22/22 today, by running it) |
| 7 | rc 4 without names | a stand-in suite | `w2-suites-fresh` NOT MET |
| 8 | the rc is computed from a count | `--self-test` here, no case NOT RUN | rc 0 and no `Traceback` (red if a tuple reaches `suite_rc`) |

- [ ] **First, establish the cause** of the 4 `main RUN` failures and the `layout` `StopIteration` by running
      each in the staged tree and reading its traceback; write the cause into the PR. The spec records these
      causes as unverified, and the fix is not chosen before the cause is read.
- [ ] Write cases 2–5 as instrument cases; see them fail. Implement. Mutation: the spec's.
- [ ] Commit. **Footer.**

**FAILS IF** a shipped suite exits with an rc other than 0 or 4 in the staged world, or exits 4 naming no case.

### Task 14: The five hook cases ship with the hook (spec §8 Q6-B)

**Files:** Create `scripts/check-regen-backlog-hook.py`, `scripts/mutations/check-regen-backlog-hook.json`.
Modify `scripts/gen-backlog-page.py` (the five cases and `_hook_awk` leave), its manifest (0 of its 85 entries
name the hook, counted with a JSON walk, so none moves), `scripts/check-plan-code.py` (the two comments that
describe the hook cases' placement are re-read and rewritten), `docs/marketplace/components.json`
(`hook-regen-backlog-page`'s `files` gains the suite, as `hook-regen-features-page` holds its own),
`docs/marketplace/shipping-sets.json`, `.github/workflows/ci.yml` (W-6).

**Interfaces:**
- Consumes: `.claude/hooks/regen-backlog-page.sh`; the shape of `scripts/check-regen-features-hook.py` (wave 1's
  equivalent suite).
- Produces: `python3 scripts/check-regen-backlog-hook.py --self-test`, five cases under their present names.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | hook present | this repository | 5/5 |
| 2 | hook absent | a tree without `.claude/` | rc 1: all five `[FAIL]`, each line naming the hook's path, the two negative cases included (today those two pass vacuously over the `CANNOT RUN:` string) — the contract `scripts/check-regen-features-hook.py` states in its FAILS IF ("the hook is absent: every case fails, each line naming the hook's path") |
| 3 | the generator's suite no longer reads the hook | the generator's text | no `regen-backlog-page.sh` |
| 4 | hook PRESENT but its awk program not found | a hook copy with the `echo "$OUT" \| awk` line removed | rc 2 `CANNOT RUN` naming the missing line, no case judged (an absent hook is behaviour 2, never this one) |

- [ ] Write the suite with behaviour 2 as a red control; see the two negative cases fail without the hook.
- [ ] Remove the five from the generator; state the count change in the PR (253 less five, less Task 7's moves).
- [ ] Add W-6, its pin, the registrations. Commit. **Footer.**

**FAILS IF** any of the five cases passes in a tree without the hook, or the suite exits anything but 1 there.

---

## Slice S7 — the acceptance run

### Task 15: The tray driver and `--wave 2 --acceptance`

**Files:** Create `scripts/explain-tray-drive.mjs`. Modify `scripts/check-explain-waves.py`, its manifest,
`.github/workflows/ci.yml` (W-5 gains `w2-tray-on-first-page`; the step sits after `npm ci`).

**Interfaces:**
- Consumes: `WAVES`, `wave_tree`, `acceptance`, `accept_main`, `Accepted` (Tasks 2, 5, 6); `build_world`,
  `preflight` in `scripts/mkt_isolate.py`; `TEMPLATE` (Task 12); `default_out` (Task 11).
- Produces: `node scripts/explain-tray-drive.mjs <page URL> <marker>` printing one JSON object
  `{qbox, posts: [{url, method, body}], sentnote, error}` and exiting 0 when it could drive the page, 2 when it
  could not start (no jsdom, page not fetched); `tray_drive(url: str, marker: str, timeout: float) -> dict`;
  `WAVES[2].accept` staging the world of spec §6 and judging done items 1–7.

The driver loads the page at its `http://` URL with scripts running, binds the window's `fetch` to Node's with
the page URL as base, types the marker into `#qbox`, clicks `#sendbtn`, waits for `#sentnote`, and reports. It
composes no request itself. It runs outside the staged world, as the instrument's liveness probes do.

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | a working tray | the page of Task 12 on the wave-1 server | a `POST` to `/questions`, `#sentnote` reads `✓ Sent`, the marker is in the world's `questions.md` |
| 2 | no tray markup | a page without `id="qbox"` | NOT MET naming `qbox` |
| 3 | markup kept, script removed | the spec's mutation | NOT MET: no `POST` |
| 4 | `send` returns early | the spec's mutation | NOT MET on `#sentnote` and `questions.md` |
| 5 | pollers are not counted | a page that only polls `/_rev` and `/_stale` | NOT MET: no `POST` to `/questions` |
| 6 | jsdom or Node missing | stand-in | `NotRun`; with `--require`, rc 2 |
| 7 | page served | `GET /backlog-table` | 200 and the bytes of the built file (done item 7) |
| 8 | no free port, or no server file | stand-in | rc 2 CANNOT RUN |
| 9 | `HOME` and page root | the world | disjoint; nothing at `<HOME>/explainers/backlog-table.html` |
| 10 | world directory not empty or inside the repository | `--world` misuse | refused, as wave 1 refuses it |
| 11 | every done item reported | a full run | seven lines, each MET or NOT MET with its reason |

- [ ] Behaviours review.
- [ ] **Step 1 — the probe driver.** Create `scripts/explain-tray-drive.mjs` holding only the core the
      paragraph above describes (load the page with scripts running, bind `fetch`, type, click, wait for
      `#sentnote`, print the JSON object); no stand-ins, no Python wrapper yet. Commit it alone (round 1, Codex
      H3: the probe must exist before it can be run).
- [ ] **Step 2 — run it once in CI's shape** (Node 22, after `npm ci`, outside jest) on the DRAFT PR, against
      a page built from `TEMPLATE` and served by the wave-1 server, through a temporary CI step that is removed
      in step 4's commit; record its JSON output in the PR. The spec's round-3 run used jsdom 26.1.0 on Node 20,
      and Node 22 was not run. `node_modules` is absent from the planning worktree, so nothing here was run.
      The observation that decides the next step: `posts` holds a `POST` to `/questions` and `sentnote` reads
      `✓ Sent` (the handler runs), or it does not.
- [ ] **Step 3 — if step 2 shows the page's handler cannot run in jsdom under CI's Node:** stop, and apply the spec's named downgrade —
      `w2-tray-on-first-page` checks markup and the request shape only, the handler is not driven, and
      `docs/marketplace/wave-2-acceptance.md` says so in its first line. Never replace it with a POST the
      instrument builds. Notify the coordinator; this is a stated bound, not a silent change.
- [ ] **Step 4.** Write cases over stand-ins; see them fail. Implement `tray_drive` and `WAVES[2].accept`;
      finish the driver. Mutations: the spec's three for the tray.
- [ ] W-5 now requires all twelve wave-2 targets. Commit. **Footer.**

**FAILS IF** a required wave-2 target is absent from W-5's list, or the run reports MET for an item it did not
observe.

---

## Slice S8 — the record

### Task 16: Acceptance record, calibration rows, ticks

**Files:** Create `docs/marketplace/wave-2-acceptance.md`, `docs/marketplace/spend-log-wave-2-check.txt`. Modify
`docs/marketplace/spend-log.md`, `docs/roadmap-to-launch.md`, `docs/backlog.md` (rows 788, 789, 790 as their
work landed), `docs/marketplace/inventory.json` only if the re-pricing rule of spec §8 Q11-A says a figure moves.

**Interfaces:**
- Consumes: `--wave 2 --acceptance` (Task 15); `scripts/check-spend-log.py` (Task 4).
- Produces: the record (command, whole output, the commit it ran against, Started, Ended, exit code — the table
  `docs/marketplace/wave-1-acceptance.md` uses); two rows, `Cuts E–I` and `Wave 2 component work`, each with
  `measured` and `reconstructed` minutes apart; a third row for coordinator time graded `estimated`; the pooled
  ratio of Q11-A, **wave 2's cuts included because wave 2 priced its own** (spec §8 Q11 option A: "cuts included
  once wave 2 has priced its own") — (wave-1 component minutes 871 + wave-2 `Cuts E–I` minutes + wave-2 component
  minutes) ÷ (wave-1 priced minutes 525 + wave-2 cut minutes priced 720, which is 12.0 h + wave-2 component
  minutes priced 390, which is 6.5 h; 1,635 priced minutes in all). ⟳ **2026-12-24, Task 16: the priced cut minutes
  are 960, not 720, and the pool is 1,875, not 1,635.** The amendment of 2026-12-19 added Tasks 5b and 5c to the row
  `cuts E–I` and re-priced it at 16.0 h (*Prices, stated before any work*), but left this line at the 12.0 h of
  before. Q11-A divides by the plan-priced figures, and the measured minutes of the row hold 5b's and 5c's runs, so
  720 would divide the work of ten tasks by the price of eight. Beside it, each wave's component-only ratio
  (wave 1: 871 / 525; wave 2: component minutes / 390). The 579 minutes of wave 1's cuts are excluded, because
  wave 1 never priced them, and the record says so in the line that gives the pooled figure. The pooled figure
  carries the weaker grade of its parts (`reconstructed`, since wave 1's minutes are). Prerequisite minutes
  (Tasks 1–4) are in neither side of any ratio.

- [ ] Run the acceptance from a world outside the repository on the merged S7 head; paste the whole output.
- [ ] Run `python3 scripts/check-spend-log.py --wave "Wave 2 (backlog page)"`; commit its whole output, the
      unlisted-runs listing included. rc must be 0.
- [ ] Write the rows and the ratio; tick the roadmap box; write its **Next** line (wave 3 is planned only after
      both rows exist).
- [ ] Commit. **Footer.**

**FAILS IF** the record is absent or its commit is not an ancestor of the merge; any done item reads NOT MET; the
run or the checker reports rc 2; either row is absent at this PR's merge; the checker's output is not committed;
or the pooled ratio's denominator is not 1,875 minutes (⟳ 2026-12-24, was 1,635: see the note above; a pool that
leaves out wave 2's 960 priced cut minutes is not option A); or any dispatched run (an agent id or `--review-id` of Tasks 1–15) has no line in
`git show origin/master:docs/marketplace/spend-log.md` when the checker runs (round 3, Claude M1).

---

## Human steps

None is required to build. The owner is notified, not asked, at: Phase 2 convergence; Task 15's downgrade, if
taken; the pooled ratio of Task 16 (it re-prices waves 3–7). A HOLD from
`python3 scripts/check-merge-ready.py --pr <N>` is handled by the house rule.

## Before every push

`python3 scripts/check-plan-code.py --anchors` (after Task 1) · the edited suites' `--self-test` ·
`python3 scripts/check-selftest-counts.py --changed` · `python3 scripts/check-docs.py` ·
`python3 scripts/check-anchors.py` · `python3 scripts/check-features.py` ·
`python3 scripts/check-shipping-sets.py --map docs/marketplace/components.json` ·
`python3 scripts/check-ratchet-contract.py` · and, on the PR, `python3 scripts/check-reference-namespace.py --base
origin/master`, `python3 scripts/check-doc-citations.py --base origin/master`,
`python3 scripts/check-sweep-growth.py --base origin/master`. A mutation run is local only for the edited
script (`--mutate . --only <script>`); the rest is CI's.

## Post-Plan Gate

The checklist's steps (`docs/process-checklists.md` → *Post-Plan Gate Checklist*), with review ids
`explain-wave2-plan-r<N>-claude`, `explain-wave2-plan-r<N>-codex`, `explain-wave2-plan-r<N>-coordinator`.
Reviewers are asked to REFUTE these claims, not to confirm them:

1. Every spec done item (1–9) and every named case of spec §5 has an owning task.
2. No task consumes a name a later task produces (`python3 scripts/check-plan-task-order.py <this file>`; ⟳ since
   the amendment's r1 fold it parses lettered tasks as their own, ordered 5 < 5b < 5c < 6 — before it, 5b's and
   5c's Interfaces were folded into Task 5 and never read).
3. The three readers are the only readers of the literals, and each can refuse a file lacking its key without
   importing the generator.
4. Cut E leaves `check-features.py`'s refusal intact here.
5. Every commit of slice S3 is green: the data file is pinned equal to the literals before any reader moves.
6. The prices sum as stated, and no task is unpriced.
7. Nothing in this plan requires a Codex run of Tasks 5–16 before Task 3 merges.
8. ⟳ 2026-12-19: after Task 5b exactly one file under `scripts/` states the four status values, and no moved
   name is defined twice.
9. ⟳ 2026-12-19: no reader of `backlog_status.PENDING`, `backlog_status.RECORD_PATH` or `norm_ask_path` can see
   a value the owner module does not hold, under `bound_pending` or under `_apply_cli`. ⟳ r1 fold: the same for
   all five rebound names, and an assignment through the old name is refused rather than shadowing the owner.
10. ⟳ 2026-12-19: Task 5c loses neither half of case 3.7, and adds no edge that leaves the wave-2 subset.
11. ⟳ 2026-12-19: Tasks 5b and 5c change nothing the spec decided — or the amendment note's question to the
    owner is answered first.

## Choices the spec left open

Each is this plan's choice and can be overturned in Phase 2 review.

1. **The data file's name, format and key names** — `docs/backlog-page.json`, the shape under Slice S3.
   *Structural:* a second project's file is written to it.
2. **Where the literals' commentary goes** — a `notes` key in the data file. *Transitional:* it preserves text;
   nothing reads it.
3. **Readers parse the JSON themselves and do not call the generator's loader**, so none gains the generator in
   its closure; full-shape validation lives only in `load_page_data`. *Structural.*
4. **The refusal rc for a missing backlog is 2** (the house CANNOT RUN value), and an empty or table-less backlog
   is the same refusal. *Structural:* done item 5 pins the number.
5. **The template's path is `scripts/backlog-template.md`**, a file of the `gen-backlog-page` component.
   *Transitional:* a marketplace layout may move it.
6. **The instrument's new name is `scripts/check-explain-waves.py` with `--wave N`.** *Transitional (a name).*
7. **The spend-log checker is `scripts/check-spend-log.py --wave <section title>`**, and the run table gains a
   `Cites` and a `Row` column. *Structural for the log's shape; the name is transitional.*
8. **The coordinator-time attribution rule** (tool calls naming the wave's branches or worktrees, 5-minute
   joins). *Transitional:* the dry run of Task 4 may replace it with "not recorded". ⟳ Task 4 r1 (CL-M4): the
   dry run KEEPS the rule, with a bound — wave 1's 127 attributed minutes include 22 tool calls outside the wave's
   typed window; within it the rule gives 111, an estimate quoted bounded by the window
   (`docs/marketplace/spend-log-wave-1-check.txt`). The checker itself does not bound it.
9. **With no data file the page shows rows only** — no group or dependency section. *Structural.*
10. **The hook asks the generator for the page path** (`--print-out`) rather than re-deriving the rule in
    shell. *Structural:* one rule, one place.
11. **The hook suite is `scripts/check-regen-backlog-hook.py`, declared under `hook-regen-backlog-page`**, which
    stays outside the wave-2 subset. *Transitional until wave 6 ships the hook.*
12. **The jsdom driver is an instrument file, not a shipped one**, run outside the staged world. *Structural for
    what done item 3 claims.*
13. **Backlog #789 lands before the rename; backlog #790 before both.** *Transitional (ordering).*
14. **`_kill` signals only a pid the instrument started** (backlog #789 left it to be decided). *Structural.*
15. **The spend-log checker takes `--no-descriptions`** (Task 4; r1 CL-L5), which the spec does not name: spec §7
    items 3–4 print each cited run's `.meta.json` description "so a reader can see what the cited run was", and
    item 5 commits the whole output. A COMMITTED run withholds the descriptions (a `WITHHELD` marker in their
    place), because transcripts are private to the machine that ran the work and no text of theirs enters the
    repository; ids, times and the log's own run names still print. Run without the flag on that machine to see
    them. *Structural:* it fixes what a committed check can show a reader.
16. **The spend-log checker also reads a typed time WITH its year, `YYYY-MM-DD HH:MM`** (Task 4; Phase 6 redesign
    after r3). The format this plan documents, `date '+%m-%d %H:%M'`, is unchanged and stays the default. Rounds
    1–3 each replaced one rule for guessing the missing year with another, and each misplaced a different
    boundary, so the checker no longer guesses: a line typed without a year is placed only when exactly ONE year
    puts its Start within the past year and its End no later than a day after now, and is refused otherwise (two
    years fit every Start in the day after now; none fits a `02-29` with no leap year near). The refusal names the
    fix, the full date (`date '+%Y-%m-%d %H:%M'`), and the fix has to be typeable. *Structural.*

17. **The vocabulary's module is `scripts/backlog_vocab.py`, component `backlog-vocab`** (amendment 2026-12-19;
    Task 5b). *Structural:* it is the one file that states the four values. *The name is transitional.*
18. **`backlog_vocab.py` has its own `--self-test` and so loads `fixture_git`** (a member of the subset), rather
    than being tested only through `backlog_status.py`'s suite. A manifest's mutations run against the mutated
    script's own suite, and spec done item 6 asks every shipped suite to answer for itself. *Structural.*
19. **Case 3.7 is split, not moved whole** (Task 5c): the half that needs only shipped code stays in the
    generator's suite, so its count does not fall. *Structural.*
20. **Tasks 5b and 5c are logged under the pricing row `cuts E–I`**, although neither is a lettered cut of the
    spec. *Transitional:* the spend log's row names are the plan's.
21. **What a second project's status cell must hold is NOT decided here.** With no migration record `PENDING` is
    `EVERY_ROW`, so every row is read by the rule that preceded the four words. Whether the shipped template's
    rows (Task 12) read correctly under it was not measured; Task 12 reads it first and stops if they do not.

## Self-review notes

**Spec coverage.** Done 1 → Tasks 5b, 5c, 7 (W-7). Done 2 → Tasks 11, 12, 15. Done 3 → Tasks 12, 15. Done 4 → Task 10.
Done 5 → Task 12. Done 6 → Tasks 13, 14. Done 7 → Task 15. Done 8 → Tasks 5b, 5c, 7, 10, 13, 14 (count and named
moves), Task 10 (`w2-home-page-unchanged`). Done 9 → Tasks 4, 16. Cuts E → 7; F → 8, 10; F′ → 9; G → 11; H → 12;
I → 13, 14. §6 → Tasks 6, 15, 16. §7 P-T → Task 3; items 1–5 → Task 4; item 6 → Tasks 4, 16; item 7 → *Prices*;
item 8 → Task 16. §8 Q8-A → Task 5; Q9-C → Tasks 1, 2; Q10-C → Tasks 3, 4; Q11-A → Task 16.

**What was run for this plan (2026-12-09, `0196e969`).** The four suites' counts (`gen-backlog-page.py` 253,
`check-explain-wave1.py` 134, `check-docs.py` 22, `check-anchors.py` 27, `check-group-claims.py` 31,
`gen-goals-page.py` 94); the component closures before and after a simulated cut E; the subset closure with the
subset declared in a copy (`1 gaps`); the staged-tree suite run (`234/253`) and its 19 case names; the wave-1
spend-log sums. A simulation is not a build.

**What was run for the amendment (2026-12-19, `d7f7e3f05`).** The subset closure and the component closures of
`gen-backlog-page`, `check-docs` and `backlog-status` in the worktree; the one-owner walker over `scripts/`, and
over `backlog_status.py`'s text with the `STATUSES` line replaced by an import; a search of
`gen-backlog-page.json` for entries naming case 3.7 (none) and of the four manifests for entries touching the
moved names; and the four simulated copies in the note at the top, each read by the same two commands plus
`--map`. Suite counts quoted in Tasks 5b and 5c (`gen-backlog-page.py` 284, `check-page-links.py` 108,
`backlog_status.py` 91, `check-docs.py` 21) were read from each suite's count line, not by running it.

**Not measured for the amendment.** Any suite, in the worktree or in a copy. Whether a module-level
`__getattr__` satisfies behaviours 4–6 of Task 5b. Whether `_apply_cli`'s temporary repository still reads its
own record once `ROOT` and `RECORD_PATH` have one owner. How many of `backlog_status.py`'s 91 cases exercise
only moved code. Whether `check-page-links.py`'s suite can load the generator inside `fixture_git.isolated()`.
What `check-inventory.py` asks of a new row. The whole-package closure (`--closure` without `--subset`) printed
CANNOT RUN in every copy, `node_modules` being absent there, so it was NOT RUN. The 3.0 h (2.5 h before the r1
fold) and 1.0 h are argued.

**What the r1 fold ran (2026-12-19, `657cc7475`).** A search of `scripts/` for every assignment through a module
alias and every `global` naming a moved name (the five, and their writers); a tokenizer count of the five's
reads in `backlog_status.py` outside the moved text (46); the text of cases 3.22, 3.24, 3.30 and of
`check-docs.py:506`. The r1 Claude half's simulated copy ran the suites (its table); the fold did not build the
design, so behaviours 3b, 4b and 9b are NOT MEASURED against an implementation.

**Not measured.** The duration of `--anchors` (Task 1). The cause of the 4 `main RUN` failures and the `layout`
failure (Task 13 reads it first). Whether the tray handler runs in jsdom under Node 22 after `npm ci` (Task 15
runs it first). How many wave-1 transcripts survive (Task 4's dry run). Whether any mutation anchor sits in the
moved literal range (Task 10 lists them). Every price in *Prices* is argued.
