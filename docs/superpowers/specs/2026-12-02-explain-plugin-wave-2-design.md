# Explain-plugin wave 2 — the backlog page, installable in the owner's next project

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

**Status: DRAFT, written 2026-12-02 while the owner was away. Nothing here is decided and nothing is implemented.**
Every decision is an open question in §8, each with options, a recommended option and its cost. The owner decides
them on a walkthrough page built from this document. Until then no plan is written.
This is a Phase 1 artifact. It follows the shape of the wave-1 spec
(`docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md`), which is DONE (roadmap box
"Explain-plugin wave 1", pull requests #666, #668, #670, #671, #673, #674, #676).
⚠ The recommended answer to §8 Q1 changes the owner's H4 wave table: `check-anchors` would move from wave 2 to wave 3.

## In plain words

Wave 2 of the publish queue is the backlog page: the script that turns `docs/backlog.md` into a sortable HTML table
with the Ask tray on it. The steering page priced it as three components and 3 hours. This spec measured the
generator in a fresh repository at master `1b995b75` and found five things the steering page did not price:

1. It crashes with a traceback when there is no `docs/backlog.md`, and again when there is no `docs/features.md`.
2. It now loads the features checker, which is a wave-3 component, so the wave-2 set as written cannot be installed
   alone.
3. It carries this repository's own backlog content inside the script (summaries, groups, answers, a dependency
   map keyed by row number). Run on another project's backlog, it printed this repository's summaries on that
   project's rows.
4. It writes the page under `~/explainers`, ignoring the per-project page root that wave 1 decided.
5. In a fresh repository the page comes out without the Ask tray, and 19 of its 253 self-test cases fail because
   they read this repository's real backlog.

The spec proposes how to remove each, how to prove each is gone, and how to time the work so that waves 3–7 can be
re-priced from waves 1 and 2 together. Wave 1's timing was reconstructed afterwards; wave 2's is taken live.

## 1. Why this is a new spec and not a plan

- The roadmap says so: "wave 2 (backlog page) needs its own spec, approved by the owner, before it is planned"
  (`docs/roadmap-to-launch.md`, the "Explain-plugin wave 1" box, its **Next** line).
- The owner's H4 answer (2026-11-23 21:31; `docs/superpowers/plans/2026-11-11-marketplace-inventory.md`, the H4 row)
  fixed the bar ("my next project"), the order (waves 1–4 first) and the re-pricing rule (after waves 1–2). It did
  not fix what wave 2 contains once measured. §4 shows the measured set differs from the steering page's.
- Five of the questions in §8 change what gets built or what the owner's next project must contain. Those are
  goal decisions, which the process puts in Phase 1.

## 2. Goal, and what "done" means

**Goal.** In a repository that has only the wave-1 set and the wave-2 set installed, a person writes a backlog in
the documented grammar, runs one command, and gets the backlog page with a working Ask tray, served by the wave-1
server. Nothing on the page describes this repository.

**Done** is the following observations, each made by the wave-2 instrument (§6) on the merged tree. Each names what
makes it FAIL.

1. **The set is closed.** The closure measure over the wave-2 subset prints no `outside:` and no `missing:` line.
   FAILS IF `check-shipping-sets.py --closure <sets> <map> --subset <wave-2 subset>` exits non-zero, or the CI step
   that runs it is absent.
2. **A fresh repository builds a page.** In a staged world holding only the shipped files and a backlog written
   from the shipped template, the generator exits 0 and the page exists under that world's page root.
   FAILS IF the exit code is not 0, or the page is written anywhere else (today: `$HOME/explainers`, §4 finding 4).
3. **The page has the tray.** FAILS IF the page built in item 2 has no `id="qbox"` element.
4. **The page carries no foreign content.** FAILS IF a row of the staged backlog is rendered with any text that is
   not in that backlog or in that world's own data file (today: this repository's `SUMMARIES` text, §4 finding 3).
5. **A missing input is a named refusal.** FAILS IF running the generator with no `docs/backlog.md` (and, under
   §8 Q1-B, no `docs/features.md`) ends in a Python traceback, or exits 0.
6. **The shipped suites answer for themselves.** In the staged world every shipped suite's `--self-test` exits 0, or
   exits 4 naming each case NOT RUN (wave-1 Q8-A, if carried by §8 Q5). FAILS IF any exits 1 or 2, or exits 4
   without naming the cases.
7. **The page is served.** The wave-1 server, started in the staged world, answers `/backlog-table` with the page of
   item 2. FAILS IF the response is not 200 or its body is not that file. CANNOT RUN (no free port, no server
   file) is rc 2 and is a failure, never a pass.
8. **This repository still works.** Here, `gen-backlog-page.py --self-test` reports every case passed with a case
   count not below 253 minus the cases this spec moves (each move named in the plan), and the page built here
   still shows this repository's summaries, groups and dependency map. FAILS IF a summary present on the page at
   `1b995b75` is absent after the wave, unless the plan names its removal.
9. **The calibration rows exist and were timed live** (§7). FAILS IF either row is absent, or any run line's Start
   or End was written after that run ended (backlog #788).

## 3. Scope

Argued hours are the inventory's (`docs/marketplace/inventory.json`, all labelled `argued` there): next-project bar /
public bar.

| Component | File | Argued h | In the steering page's wave 2 | In the measured closure |
|---|---|---|---|---|
| `gen-backlog-page` | `scripts/gen-backlog-page.py` | 2.0 / 8.0 | yes | yes |
| `check-docs` | `scripts/check-docs.py` | 0.5 / 2.0 | yes | yes |
| `check-anchors` | `scripts/check-anchors.py` | 0.5 / 3.0 | yes | only through `check-features` |
| `check-features` | `scripts/check-features.py` | 0.5 / 3.0 | no (wave 3) | yes |
| `hook-regen-backlog-page` | `.claude/hooks/regen-backlog-page.sh` | 0.5 / 2.0 | no (wave 6) | no (read by the self-test, §4 finding 6) |

**The bar** is the owner's: "my next project". A component within 1 h of its public bar pays the public bar (H4).
None of the three steering-page components is (the gaps are 6.0, 1.5 and 2.5 h), so none is uplifted.

**Argued price, steering page:** 3.0 h next-project, 13 h public, for three new components.
**Argued price under the recommended §8 Q1-A:** 2.5 h (`gen-backlog-page` 2.0 + `check-docs` 0.5), two new
components. Both figures are argued, and both omit the work §4 found. The inventory says of the generator: "the
grammar question is not priced". §7 requires the plan to price that work before it starts.

**Out of scope.** The features page and `check-features` as a shipped tool (wave 3, unless §8 Q1-B). The edit hook
(wave 6). The public bar. Any change to the backlog grammar itself. Any model call: the generator makes none.

## 4. What moved since the steering page

All measured 2026-12-02 at `1b995b75`; method in §9.

1. **Missing inputs crash.** With no `docs/backlog.md`: `FileNotFoundError`, rc 1, from the read at
   `scripts/gen-backlog-page.py:4443` (`BACKLOG` is fixed at `:88`). With a backlog and no `docs/features.md`: a
   traceback from `node_slugs` (`:4387-4398`, the read at `:4395`).
2. **The closure grew.** `--component-closure docs/marketplace/components.json gen-backlog-page` prints 8
   components, 5.25 h next-project, 24.75 h public: itself, `brief-compose`, `check-anchors`, `check-docs`,
   `check-features`, `fixture-git`, `page-chrome`, `page-markup`. The new edge is `node_slugs`, which loads
   `check-features.py` (`:4392`) to validate a row's `epic:` parent (ADR-0016 §3). `check-anchors` is reached only
   through `check-features` (`scripts/check-features.py:392-393`). Four of the eight are wave-1 components.
3. **Project content lives in the script.** `SUMMARIES` (`:112`), `GROUPS` (`:418`), `ANSWERS` (`:494`), `ROOTS`
   (`:616`), `RELATIONS` (`:626`) and `DEPENDS` (`:637`) are literals about this repository's backlog, keyed by row
   number. On a four-row foreign backlog the page showed this repository's summary text for rows 1 and 3, and the
   run warned "GROUPS still names 38 item(s) that are no longer open" and six `DEPENDS` lines. `RELATIONS` is
   vocabulary, not content; the other five are content.
4. **The page root is not per project.** `DEFAULT_OUT = pathlib.Path.home() / "explainers" / "backlog-table.html"`
   (`:89`). With `EXPLAINER_SERVE_ROOT` set, the page was still written under `$HOME/explainers`. The hook has the
   same path (`.claude/hooks/regen-backlog-page.sh`, `PAGE="$HOME/explainers/backlog-table.html"`). Wave 1 decided
   the root is per project (Q4-A); `brief-compose.py:90-131` implements that rule.
5. **No tray on a first page.** The generator lifts the tray by running `brief-compose.py` (`:4478-4482`). In a
   repository with no explainer directory that call refuses and names a remedy (`--source
   .agents/skills/explain-topic/seed-page.html`); the generator then writes the page without the tray and says so
   (`:4485-4500`). The page had no `id="qbox"`.
6. **Suites read this repository.** In the staged world `gen-backlog-page.py --self-test` passed 234 of 253. The 19
   failures are cases over the real backlog, the real `DEPENDS`/`GROUPS`, and four cases that read the hook file
   (`:3538-3550`). `check-features.py --self-test` crashed looking for a real row (`:916`). `check-anchors.py
   --self-test` passed 27/27 and `check-docs.py --self-test` 22/22.
7. **The two checkers' plain runs do not fit a fresh repository.** `check-anchors.py` exits 1 ("below the floor of
   22" anchored documents; no `docs/superpowers/specs`). `check-docs.py` exits 1 (it requires
   `roadmap-to-launch.md` and resolves ADR numbers named in shipped scripts). The generator needs `check-docs` only
   for one rule, `CELL_SPLIT` (`:92-104`).
8. **`check-anchors` reads the generator's text.** Its G3 rule reads `ROOTS` and `DEPENDS` out of
   `scripts/gen-backlog-page.py` (`scripts/check-anchors.py:514-518`, `:221-227`, `:275-279`) and is CANNOT RUN
   without that file. Moving those literals (§8 Q2) moves what G3 reads.

## 5. The cuts

Named so the plan and the instrument can cite them. Which are built depends on §8.

| Cut | What it removes | Question |
|---|---|---|
| **E — the `epic:` vocabulary** | the generator's load of `check-features.py` | Q1 |
| **F — project content** | the five content literals from the shipped script | Q2 |
| **G — the page root** | `$HOME/explainers` in the generator (and the hook's copy) | Q5 (carries Q4-A) |
| **H — first run** | the two tracebacks; the missing tray; the absent template | Q3, Q4 |
| **I — own fixtures** | the 19 cases' dependence on this repository | Q5 (carries Q7-A, Q8-A), Q6 |

**Cut E, as recommended.** `check-features` already runs the same rule over the backlog:
`scripts/check-features.py:468` calls `bp.parent_errors(rows, slugs)`, and CI runs `check-features.py`
(`.github/workflows/ci.yml:658`). So the generator can stop naming the features checker: it validates `part of:
backlog` parents itself (it owns the rows) and renders an `epic:` slug as plain marked text. The side that owns the
names keeps the check. This is the wave-1 Q1-A1 rule (the name lives on the side that owns the optional thing).
The rule "no load is optional" applies: the edge is gone only when the name `check-features` is gone from the
generator's text. Simulated in a copy by deleting the name: closure 6 components, 4.25 h / 18.75 h (§9). A
simulation is not a working build.

### What each cut must keep true

**Red before, green after** (each a named case of the instrument, red at `1b995b75`):

- `w2-closure` — FAILS IF the subset closure prints an `outside:` or `missing:` line. Mutation: restore the
  `check-features.py` load in the generator; the case must go red.
- `w2-no-backlog-refusal` — FAILS IF the run without `docs/backlog.md` prints `Traceback` or exits 0. Mutation:
  delete the refusal.
- `w2-page-under-project-root` — FAILS IF the page is not under the staged world's page root, or a file appears
  under the staged `$HOME`. Mutation: restore `DEFAULT_OUT`.
- `w2-no-foreign-content` — FAILS IF the staged page contains a marker string planted in this repository's data
  and absent from the staged backlog. Mutation: ship the data file. The case builds two staged backlogs with
  different rows, so a constant page cannot pass it.
- `w2-tray-on-first-page` — FAILS IF the first page built in a fresh world lacks `id="qbox"`. Mutation: drop the
  seed remedy.
- `w2-suites-fresh` — FAILS IF a shipped suite exits 1 or 2 in the staged world.

**Regression guards** (green before and after, in this repository):

- `w2-home-summaries-kept` — FAILS IF a row that had a summary on this repository's page at `1b995b75` has none.
  Mutation: point the loader at an empty file.
- `w2-epic-still-refused` — FAILS IF a backlog row naming an unknown `epic:` slug passes `check-features.py` here.
  Mutation: remove the `parent_errors` call at `check-features.py:468`.
- `w2-g3-still-reads` — FAILS IF `check-anchors.py` here no longer judges G3 over `ROOTS`/`DEPENDS` (a stale root
  slug planted in the data must be refused). Mutation: point G3 at the old location.

## 6. Staging, and the acceptance run

- **Gate.** The targets above are named cases joined to a CI `--require` list, as wave 1's are
  (`.github/workflows/ci.yml:955-958`), plus one `--closure … --subset` step beside the wave-1 one (`:972`).
- **World.** The acceptance run stages the shipped files into an isolated world (wave 1's `mkt_isolate`), with
  `HOME` and the page root inside it, writes a backlog from the shipped template, builds the page, starts the
  wave-1 server, and fetches `/backlog-table`.
- **What the run can observe:** exit codes, the files written and where, the page's bytes, the HTTP response. It
  cannot observe that a person finds the grammar learnable; that is not claimed.
- **Record.** `docs/marketplace/wave-2-acceptance.md`, holding the command, the whole output and the commit it ran
  against, as `wave-1-acceptance.md` does.
- **FAILS IF** the record is absent; its commit is not an ancestor of the merge; any done item of §2 reads NOT MET;
  or the run reports rc 2. rc 2 is CANNOT RUN: treat it as NOT RUN, never as a pass.

## 7. The calibration record

Wave 1's record (`docs/marketplace/spend-log.md`, "Wave 1 (explain plugin)"): component work 37 runs, 871 minutes
(14.52 h), 13 review rounds; cuts A and D 31 runs, 579 minutes (9.65 h), 12 rounds, with no argued figure. Ratios
recorded there: 3.06 against 4.75 h, and 1.66 against 8.75 h (4.75 h plus 4.0 h the plan priced before the work).
Three weaknesses, each from that file or from backlog #788:

- the times were reconstructed from transcripts, so two of the plan's clauses were NOT MET;
- the coordinator's time between runs was not recorded;
- the cuts had no argued price, so there are two ratios and no rule for which one re-prices.

Wave 2's design, subject to §8 Q9 and Q10:

1. **Live times.** The coordinator runs `date '+%m-%d %H:%M'` at dispatch and at return of every agent run and
   writes both to the run's line in the spend log at that moment. The unit stays the inventory's: the sum of
   agent-run durations, including review to convergence under the round cap. Elapsed time is labelled, not used.
2. **Coordinator time is a third row**, measured the same way (a `date` line when the coordinator starts and stops
   work on the wave between runs), reported apart and not added to the ratio.
3. **Everything is priced before it starts.** The plan gives each task an argued figure in the inventory's unit,
   cuts included, and records the steering-page figure beside it. The wave reports both ratios.
4. **Two rows**, as wave 1: cuts (E–I) and component work.

**FAILS IF** the plan's Task 1 is dispatched while any task has no argued figure; a run line's Start or End was
written after the run ended (unless the plan records an owner ruling that transcript timestamps satisfy this
section); either row is absent at the wave's last merge; or the wave-3 plan is written while either wave-2 row is
absent.

## 8. Questions for the owner — all OPEN

Decisions already made that this spec relies on and does not re-ask: the bar, the order and the re-pricing trigger
(H4, 2026-11-23); wave-1 Q1-A1, Q3-A, Q4-A, Q7-A and Q8-A as decided **for wave 1** (2026-11-29). Whether the last
four carry to wave 2 is Q5.

| Q | Question | Recommended | Kind |
|---|---|---|---|
| Q1 | What is in wave 2, given the generator now reaches `check-features`? | A — cut the edge; `check-anchors` moves to wave 3 | structural; changes H4's table |
| Q2 | Where does a project's backlog-page content live? | A — a per-project data file | structural |
| Q3 | What does a project with no backlog get? | A — a named refusal and a shipped template | structural |
| Q4 | Must a fresh repository's first backlog page have the tray? | A — yes | structural |
| Q5 | Do wave-1's Q3-A, Q4-A, Q7-A and Q8-A carry to wave 2 unchanged? | A — yes, all four | structural |
| Q6 | Where do the generator's four hook cases go? | B — to the hook's own suite | transitional until wave 6 |
| Q7 | Does `check-docs` ship as a library only? | A — yes | transitional until its own wave |
| Q8 | One instrument or two? | A — one, wave-parameterised | structural |
| Q9 | Are backlog #789 and backlog #790 prerequisites? | A — #790 yes; #789 only if Q8-A | transitional |
| Q10 | How is wave 2 timed? | A — live `date` lines plus a coordinator row | structural |
| Q11 | Which ratio re-prices waves 3–7? | A — pooled, against plan-priced figures | structural; this is W1-H1 |

### Q1 — What is in wave 2?

- **A (recommended) — cut E.** Wave 2 = `gen-backlog-page` + `check-docs`. `check-anchors` moves to wave 3 beside
  `check-features`, the only thing that reaches it. Argued 2.5 h. Simulated closure 6 components, 4.25 h. A project
  needs no `docs/features.md` to have a backlog page. Cost: in this repository an unknown `epic:` stops failing the
  page build and fails `check-features` in CI instead; the H4 table changes.
- **B — pull `check-features` and `check-anchors` forward.** Wave 2 = four new components, argued 3.5 h, measured
  closure 8 components, 5.25 h. Cost: `docs/features.md` becomes required data in every project that wants a
  backlog page; `check-features`' suite crashes in a fresh repository today (§4 finding 6), which is wave-3 work
  done early; wave 3 shrinks to the features page.
- **C — A, and also cut `check-docs`** by moving `CELL_SPLIT` to a shared library. Simulated closure 5 components,
  3.75 h. Cost: one more cut for 0.5 h argued; `check-docs` passes its suite in a fresh repository already.

Why A: it is the only option under which the backlog page works without a second grammar file, and it applies a
rule the owner already chose (Q1-A1).

### Q2 — Where does a project's content live?

- **A (recommended) — a data file in the project** (for example `docs/backlog-page.json`), read by the generator;
  absent means empty. This repository's five literals move into its own copy; the shipped set carries none.
  `check-anchors` G3 reads `ROOTS`/`DEPENDS` from the file instead of the script's text. Cost: a file format to
  specify; G3 changes in the same slice; 500-odd lines of literals move, so mutation anchors in that range move.
- **B — keep the literals, ship them emptied.** The shipped copy of the script differs from this repository's.
  Cost: two versions of one script; every later change is made twice.
- **C — leave them.** Cost: done item 4 cannot be met; a foreign page states false things.

Why A: C fails the goal, and B is a second copy of one rule, which this project has measured as its most common
defect.

### Q3 — What does a project with no backlog get?

- **A (recommended) — a named refusal naming a shipped template.** The template is a small valid `backlog.md`
  (the generator already holds one as its `SAMPLE`) shipped beside the script, with the grammar's column rule
  (`TABLE_SCHEMAS`, `:1312-1315`) stated in it. Cost: the template is a file that must stay valid; a case builds a
  page from it.
- **B — a refusal only.** Cost: the grammar is discoverable only by reading the script.
- **C — an `--init` flag that writes the template.** Cost: a write path to guard (never overwrite).

### Q4 — Must the first page have the tray?

- **A (recommended) — yes.** The generator passes the seed remedy to the composer when the project has no explainer
  directory. Cost: unverified that the composer accepts that combination with `--content`; the plan must run it
  first.
- **B — no; the message is enough.** Cost: the first thing a new user sees lacks the feature the plugin is for.

### Q5 — Do wave-1's four decisions carry?

Q3-A (a marked subset, gated by `--closure --subset`), Q4-A (the page root is per project), Q7-A (a suite builds
its own fixtures), Q8-A (rc 4 = every case that ran passed, the NOT RUN ones named).

- **A (recommended) — all four, unchanged.** Cuts G and I follow. Sub-question the plan settles: the subset is
  declared **cumulative** (wave 1's eight plus wave 2's), because four of the generator's eight closure members are
  wave-1 components and wave 2 is never installed without wave 1.
- **B — carry all but Q4-A; keep `~/explainers` for standing pages.** Cost: two projects overwrite each other's
  backlog page.

### Q6 — The four hook cases

The generator's suite reads `.claude/hooks/regen-backlog-page.sh` and treats its absence as a failure
(`:3538-3550`). The hook is a wave-6 component whose own closure is 20 components.

- **A — leave them; they report NOT RUN (rc 4) where the hook is absent.**
- **B (recommended) — move them to a suite that ships with the hook**, as wave-1 Q1-A1 did for another hook's
  cases. Cost: a new small file; `scripts/check-plan-code.py:493` and `:7039` describe the current placement and
  must be re-read.
- **C — pull the hook into wave 2.** Cost: 14.75 h argued closure.

### Q7 — `check-docs` at the next-project bar

- **A (recommended) — library only.** Claimed: it loads, and its suite passes (22/22 fresh, measured). Not
  claimed: its plain run in another project.
- **B — make the plain run configurable now.** Cost: unpriced; it is the "portable core" route the inventory puts
  at 2 h public.

### Q8 — One instrument or two?

`scripts/check-explain-wave1.py` is 2093 lines with 133 cases.

- **A (recommended) — one instrument, parameterised by wave**, renamed in a slice of its own. Cost: the rename
  touches CI and a mutation manifest; backlog #789 edits the same code and should land first.
- **B — a second file, `check-explain-wave2.py`,** copying the staging and acceptance code. Cost: a second
  implementation of one rule; backlog #789's five tracebacks exist twice.

### Q9 — Backlog #789 and backlog #790

Both were filed by the architecture review of wave 1's last pull request
(`docs/reviews/coordinator/architecture-review-2026-12-02-s7-acceptance-boundary.md` §8), both size S, both open.

- **A (recommended) — backlog #790 (an anchors-only command for `check-plan-code.py`) is a prerequisite**, because
  every wave-2 fold moves mutation anchors and wave 1's thrash came from unbound anchors found late. **Backlog #789
  (the acceptance boundary) is a prerequisite only under Q8-A**, where wave 2 runs that code.
- **B — both independent.** Cost: wave 2 repeats the fold-then-red-CI loop the review measured.
- **C — both prerequisites regardless.**

Their time is logged apart from wave 2's rows; they are not wave-2 component work.

### Q10 — How is wave 2 timed?

- **A (recommended) — §7 as written:** live `date` lines at dispatch and return, and a separate coordinator row.
- **B — transcript timestamps are ruled sufficient** (the alternative backlog #788 names). Cost: the record is
  rebuilt after the fact again; a lost transcript loses the row.

### Q11 — Which ratio re-prices waves 3–7?

This is the plan's open owner decision W1-H1 (`docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md`),
restated because wave 2 supplies the second data point.

- **A (recommended) — one pooled ratio: summed measured minutes over summed plan-priced minutes, waves 1 and 2,
  cuts included once wave 2 has priced its own.** Wave 1 contributes 871 / 525; its unpriced cuts (579 minutes) are
  reported beside it and excluded, with that exclusion stated.
- **B — the steering-page ratio** (wave 1: 3.06). Cost: it charges later waves for work the steering page never
  listed.
- **C — the larger of the two waves' ratios.** Cost: one bad wave sets every later price.

## 9. How the figures in this document were measured

- **Closures:** `python3 scripts/check-shipping-sets.py --component-closure docs/marketplace/components.json
  <component>` at `1b995b75`. `check-docs` alone: 2 components, 0.75 h. `hook-regen-backlog-page`: 20 components,
  14.75 h.
- **Simulated closures (Q1-A, Q1-C):** a `git archive` copy of the tree, re-initialised as a repository, with the
  file name deleted from the generator's text and the same command run. The edited script was not run.
- **Fresh-repository probes:** a scratch repository holding the wave-1 set plus the candidate files, `HOME` and
  `EXPLAINER_SERVE_ROOT` inside it. Probe 1 had no `docs/`. Probe 2 added `check-features.py`, a backlog made of
  the generator's `SAMPLE` rows (1, 2, 3, 9), and then this repository's `docs/features.md`. The scratch
  directories are not kept in the repository; the plan re-runs the probes as instrument cases.
- **Argued figures** are `docs/marketplace/inventory.json`'s and the steering page's
  (`docs/explainers/2026-11-23-brief-publishable-components.fragment.html`); none is a measurement.
- **Unverified:** that the composer accepts the seed remedy together with `--content` (Q4); that no script other
  than `check-anchors` reads the generator's literals from its text (Q2); how the wave-1 server resolves its page
  root when `EXPLAINER_SERVE_ROOT` is unset in this repository (cut G); the hook's behaviour in a fresh repository
  (not run).
