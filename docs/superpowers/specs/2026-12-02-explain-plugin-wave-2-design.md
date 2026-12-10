# Explain-plugin wave 2 — the backlog page, installable in the owner's next project

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

**Status:** 🟠 current — APPROVED by the owner 2026-12-03 20:41 on the walkthrough page, each of Q1–Q11 answered with its
recommended option (§8 records the answers). Written 2026-12-02 while the owner was away; review rounds 1, 2 and 3 folded the same day
(`docs/reviews/coordinator/explain-w2-spec-r1-coordinator.md`, `…-r2-coordinator.md`, `…-r3-coordinator.md`), and
round 3's Phase 6 review of §7 applied (`docs/reviews/coordinator/architecture-review-2026-12-02-w2-spec-timing.md`). Nothing is implemented.
Every open decision is a question in §8, each with options, a recommended option and its cost. Where a recorded
wave-1 decision's own text settles a question, §8 marks it **DECIDED** with its citation instead of asking it.
The owner decides the rest on a walkthrough page built from this document. ⟳ 2026-12-09: the plan is written and merged (pull request #727, `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`).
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
5. In a fresh repository the page comes out without the Ask tray, and 19 of its 253 self-test cases fail: 11 read
   this repository's real backlog or its `DEPENDS`/`GROUPS`, 4 run `main` end to end, 3 read the edit hook, and 1
   renders a card (§4 finding 6).

Two more scripts read the generator's content literals out of its text, so moving them (item 3) moves what those
scripts read (§4 finding 8).

The spec proposes how to remove each, how to prove each is gone, and how to time the work so that waves 3–7 can be
re-priced from waves 1 and 2 together. Wave 1's timing was reconstructed afterwards; wave 2's is proposed to come
from records the harness writes while each run happens, which someone other than the coordinator can check (§7,
§8 Q10).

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

1. **The set is closed.** `check-shipping-sets.py --closure <sets> <map> --subset <wave-2 subset>` prints `0 gaps`
   and exits 0. That mode reports `<subset>: gap: …` lines, a `N gaps` tally, and `REFUSED:` for a subset it cannot
   judge (`scripts/check-shipping-sets.py:1470-1486`); `outside:`/`missing:` belong to `--component-closure`
   (`:1046-1052`) and are not this gate's words. FAILS IF the command exits non-zero, prints any `gap:` or
   `REFUSED:` line, or the CI step that runs it is absent. The subset is cumulative (§8 Q5, recommended).
2. **A fresh repository builds a page.** In a staged world holding only the shipped files and a backlog written
   from the shipped template, the generator exits 0 and the page exists under that world's page root.
   FAILS IF the exit code is not 0, or the page is written anywhere else (today: `$HOME/explainers`, §4 finding 4).
3. **The page has a working tray.** The page built in item 2, fetched from the server of item 7, is loaded into a
   DOM that runs its scripts (jsdom: `jest-environment-jsdom` is a dev dependency, `package.json:57`, and CI runs
   `npm ci`, `.github/workflows/ci.yml:379`), at the page's `http://` URL, so the tray's `LIVE` test
   (`seed-page.html:193`) is true. The instrument types a fresh marker into `#qbox` and clicks `#sendbtn`; the
   page's own `send` handler (`seed-page.html:299-332`, bound at `:334`) composes and POSTs the request. jsdom has
   no `fetch` of its own, so the instrument binds the window's `fetch` to Node's, resolving the page's relative
   URL against the page's own: the URL, method and body are the handler's. No model is called: the server's part of
   an Ask is to append the question to its root's `questions.md` (`scripts/explainer-serve.py:171`). FAILS IF the
   page has no `id="qbox"`, clicking `#sendbtn` sends no `POST` to `/questions` (the page polls `/_rev` and
   `/_stale` on its own, so "no request" could never fail), `#sentnote` does not read `✓ Sent`, or the marker
   is absent from the world's `questions.md` afterwards. Not claimed: that an answer comes back (a model call, out
   of scope); that a real browser renders the tray (jsdom is not one). If the plan finds the handler cannot run in
   jsdom, this item is downgraded in the plan, by name, to a stated bound — markup and request shape checked, the
   handler not driven — and the acceptance record says so; it is never silently replaced by an instrument-built
   POST. Round 3 RAN this check on the generated page (jsdom 26.1.0, Node 20, outside jest): the page's own `send`
   POSTed the marker to `/questions`, `#sentnote` read `✓ Sent`, the marker landed in `questions.md`, and an
   early-`return` mutation of `send` went red (`docs/reviews/claude/explain-w2-spec-r3-claude.md`, *The brief's four
   questions* 2). The fallback is therefore unlikely to be needed; CI's Node 22 and the jest config were not run.
4. **The page carries no foreign content, and shows its own.** Observed by `w2-no-foreign-content` (§5): two staged
   backlogs with different rows, and a marker planted in each of this repository's five content literals (or, under
   §8 Q2-A, its data file). FAILS IF either staged page contains any planted marker, either page lacks a row number
   or title of its own backlog, or the two pages render the same row set. ("Any text not in that backlog" is not the
   test: every page carries the generator's own labels and headings.)
5. **A missing input is a named refusal.** The generator run with no `docs/backlog.md` (and, under §8 Q1-B, no
   `docs/features.md`) exits with the refusal rc the plan names (not 0) and prints one line naming the missing path
   and the shipped template (§8 Q3). FAILS IF the rc is 0 or any other rc than the named one, the output holds
   `Traceback`, or no single output line names both the missing path and the shipped template's path.
6. **The shipped suites answer for themselves.** In the staged world every shipped suite's `--self-test` exits 0, or
   exits 4 naming each case NOT RUN (wave-1 Q8-A, DECIDED to carry, §8 Q5). FAILS IF any exits with an rc other
   than 0 or 4, or exits 4 without naming the cases.
7. **The page is served.** The wave-1 server, started in the staged world, answers `/backlog-table` with the page of
   item 2. FAILS IF the response is not 200 or its body is not that file. CANNOT RUN (no free port, no server
   file) is rc 2 and is a failure, never a pass.
8. **This repository still works.** Here, `gen-backlog-page.py --self-test` exits 0 with a case count not below
   253 minus the cases this spec moves (each move named in the plan, with its destination suite). And the page is
   unchanged in content: the generator at `1b995b75` and the generator after the wave, each run over the same input
   (`git show 1b995b75:docs/backlog.md`), render the same summary per row, the same groups with the same members,
   and the same dependency-map edges. FAILS IF the suite exits non-zero or counts fewer cases, or any of those
   three sets differs between the two pages.
9. **The calibration rows exist and each run's minutes are graded** (§7). FAILS IF either row is absent, or the
   checker of §7 (`spend-log --check-wave 2`, or the plan's name for it) exits non-zero or CANNOT RUN when the
   wave's last pull request merges. A run whose harness record is missing does not fail it: that run is graded
   `reconstructed`, by name.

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
grammar question is not priced". §7 requires the plan to price that work before it starts. The same inventory row
also argues "portable-core does not apply: there is no project-specific part to leave behind"
(`docs/marketplace/inventory.json:820`); §4 finding 3 refutes that, so the re-pricing after wave 2 must not
inherit the row's reasoning.

**Out of scope.** The features page and `check-features` as a shipped tool (wave 3, unless §8 Q1-B). The edit hook
(wave 6). The public bar. Any change to the backlog grammar itself. Any model call: the generator makes none.

## 4. What moved since the steering page

All measured 2026-12-02 at `1b995b75`; method in §9.

1. **Missing inputs crash.** With no `docs/backlog.md`: `FileNotFoundError`, rc 1, from the read at
   `scripts/gen-backlog-page.py:4443` (`BACKLOG` is fixed at `:88`). With a backlog and no `docs/features.md`: a
   traceback from `node_slugs` (`:4387-4398`, the read at `:4395`). With a backlog and no `check-features.py` at
   all, which is the wave-2-only install today, the traceback is at `:4394` (its `exec_module`).
2. **The closure grew.** `--component-closure docs/marketplace/components.json gen-backlog-page` prints 8
   components, 5.25 h next-project, 24.75 h public: itself, `brief-compose`, `check-anchors`, `check-docs`,
   `check-features`, `fixture-git`, `page-chrome`, `page-markup`. The new edge is `node_slugs`, which loads
   `check-features.py` (`:4392`) to validate a row's `epic:` parent (ADR-0016 §3). `check-anchors` is reached only
   through `check-features` (`scripts/check-features.py:392-393`). Four of the eight are wave-1 components.
3. **Project content lives in the script.** `SUMMARIES` (`:112`), `GROUPS` (`:418`), `ANSWERS` (`:494`), `ROOTS`
   (`:616`), `RELATIONS` (`:626`) and `DEPENDS` (`:637`) are literals about this repository's backlog, keyed by row
   number. On a four-row foreign backlog the page showed this repository's summary text for rows 1 and 3 and its
   `ANSWERS[1]` text on row 1, and the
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
6. **Suites read this repository.** In the staged world `gen-backlog-page.py --self-test` passed 234 of 253
   (re-run at round 1, same count). The 19 failures: 11 cases over the real backlog or the real `DEPENDS`/`GROUPS`;
   4 `main RUN end to end` cases; 3 hook cases, the presence case (`:3539-3540`), "keeps every ⚠ line" (`:3563`)
   and "keeps the indented detail" (`:3565`); and 1 `layout: the card renders its body through layout_body`
   (`StopIteration`). Five cases read the hook (`_hook_awk`, `:3542-3551`), but two of them, "drops the ordinary
   output lines" (`:3568-3570`) and "an indented line after ordinary prose … is dropped" (`:3571-3572`), PASS
   without the hook: they are negative assertions over the `CANNOT RUN: …` string `_hook_awk` returns
   (`:3543-3546`), so today they pass vacuously. `check-features.py --self-test` crashed looking for a real row (`:916`). `check-anchors.py
   --self-test` passed 27/27 and `check-docs.py --self-test` 22/22.
7. **The two checkers' plain runs do not fit a fresh repository.** `check-anchors.py` exits 1 ("below the floor of
   22" anchored documents; no `docs/superpowers/specs`). `check-docs.py` exits 1 (it requires
   `roadmap-to-launch.md` and resolves ADR numbers named in shipped scripts). The generator needs `check-docs` only
   for one rule, `CELL_SPLIT` (`:92-104`).
8. **Three scripts read the generator's literals.** Moving them (§8 Q2) moves what each reads, and two of the
   three go silently empty rather than refusing:
   - `check-anchors` G3 reads `ROOTS` and `DEPENDS` out of the generator's text (`scripts/check-anchors.py:514-518`,
     `:221-227`, `:275-279`). It is CANNOT RUN without the file, but `_depends_roots` returns `[]` when
     `"\nDEPENDS"` is absent, so G3 goes vacuous when the literal leaves.
   - `gen-goals-page` reads `ROOTS`/`DEPENDS` out of the same text by regex (`scripts/gen-goals-page.py:28`,
     `parse_roots` at `:190-194`, the patterns at `:115` and `:135`). It refuses a missing file (`:1705-1708`), but
     when the literals leave, both `findall`s return empty and nothing refuses: the goals page loses its backlog
     bands without a message.
   - `check-group-claims` imports the generator and reads `mod.GROUPS` (`scripts/check-group-claims.py:190-197`,
     `GEN` at `:81`); CI runs it and its self-test (`.github/workflows/ci.yml:851`, `:854`).
   Of the `scripts/*.py` files that name the generator, a grep for the literals' names or the readers' patterns
   matched these three and the generator itself, no other (§9).

## 5. The cuts

Named so the plan and the instrument can cite them. Which are built depends on §8.

| Cut | What it removes | Question |
|---|---|---|
| **E — the `epic:` vocabulary** | the generator's load of `check-features.py` | Q1 |
| **F — project content** | the five content literals from the shipped script | Q2 |
| **F′ — the literals' readers** | `check-anchors` G3, `gen-goals-page` and `check-group-claims` reading the literals from the script (§4 finding 8) | Q2 |
| **G — the page root** | `$HOME/explainers` in the generator (and the hook's copy) | none: wave-1 Q4-A, DECIDED to carry (Q5) |
| **H — first run** | the three tracebacks; the missing tray; the absent template | Q3, Q4 |
| **I — own fixtures** | the 19 cases' dependence on this repository | Q5 (Q7-A); Q6 |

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

- `w2-closure` — FAILS IF `--closure <sets> <map> --subset <wave-2 subset>` exits non-zero or prints any `gap:` or
  `REFUSED:` line (done item 1's words; `outside:`/`missing:` are `--component-closure`'s and never appear in this
  mode). Mutation: restore the `check-features.py` load in the generator; the case must go red. If the plan also
  wants the component view, it is a second target over `--component-closure … --expect`, as wave 1 kept two
  (`scripts/check-explain-wave1.py:520-524` and `:571-582`).
- `w2-no-backlog-refusal` — FAILS IF the run without `docs/backlog.md` exits 0 or with any rc other than the named
  refusal rc, prints `Traceback`, or prints no single line naming both the missing path and the shipped template's
  path. Mutations: delete the refusal; and a refusal that names the path but not the template.
- `w2-page-under-project-root` — FAILS IF the page's resolved path is not inside the world's configured page root,
  or a file exists at the old default destination (`<staged HOME>/explainers/backlog-table.html`). The world puts
  `HOME` and the page root in disjoint directories, so the page itself can never trip the second clause, and
  unrelated files under `HOME` are not judged. Mutation: restore `DEFAULT_OUT`.
- `w2-no-foreign-content` — two staged backlogs with different rows, and a marker planted in each content literal
  of this repository (or each key of its data file under §8 Q2-A). FAILS IF either page contains any planted
  marker, either page lacks a row number or title of its own backlog, or the two pages render the same row set.
  Mutations: ship this repository's data file (or literals); and a generator that renders no rows.
- `w2-tray-on-first-page` — done item 3's observation, in a fresh world: the page's own `send` handler driven in
  jsdom. FAILS IF the first page lacks `id="qbox"`, the click sends no `POST` to `/questions` (the page's own
  `/_rev` and `/_stale` polls are not counted), `#sentnote` does not read `✓ Sent`, or the marker is absent from the
  world's `questions.md`. Mutations: drop the seed remedy; a page whose tray
  markup stays but whose script is removed; and a page whose `send` keeps its `fetch('/questions'` text but never
  reaches it (an early `return` at its top) — the false pass round 2 named; round 3 ran this one and it went red on
  `#sentnote` and `questions.md`, with 6 poller requests and no `POST` after the click.
- `w2-suites-fresh` — FAILS IF a shipped suite exits with an rc other than 0 or 4 in the staged world, or exits 4
  without naming its NOT RUN cases. Mutation: restore one real-backlog case's read of `docs/backlog.md` (the case
  must then fail in the world, not be skipped).

**Regression guards** (green before and after, in this repository):

- `w2-home-page-unchanged` — done item 8's comparison: the generator at `1b995b75` and after the wave, over
  `git show 1b995b75:docs/backlog.md`. FAILS IF the per-row summaries, the groups and their members, or the
  dependency-map edges differ. Mutations: point the loader at an empty file; drop one group from the data.
- `w2-epic-still-refused` — FAILS IF a backlog row naming an unknown `epic:` slug passes `check-features.py` here.
  Mutation: remove the `parent_errors` call at `check-features.py:468`.
- `w2-g3-still-reads` — FAILS IF `check-anchors.py` here no longer judges G3 over `ROOTS`/`DEPENDS` (a stale root
  slug planted in the data must be refused). Mutation: point G3 at the old location.
- `w2-goals-still-reads` — FAILS IF a root slug planted in the data does not reach `gen-goals-page`'s backlog
  bands, or `gen-goals-page` given a data file with no `ROOTS`/`DEPENDS` prints no refusal. Mutation: point
  `parse_roots` at the old location (today it would return empty and pass silently, §4 finding 8).
- `w2-group-claims-still-reads` — FAILS IF a group planted in the data with one open member is not refused by
  `check-group-claims.py`. Mutation: point `load_groups` at the old location.

## 6. Staging, and the acceptance run

- **Gate.** The targets above are named cases joined to a CI `--require` list, as wave 1's are
  (`.github/workflows/ci.yml:955-958`), plus one `--closure … --subset` step beside the wave-1 one (`:972`).
- **World.** The acceptance run stages the shipped files into an isolated world (wave 1's `mkt_isolate`), with
  `HOME` and the page root inside it in two disjoint directories, writes a backlog from the shipped template,
  builds the page, starts the wave-1 server, fetches `/backlog-table`, and drives the tray's Send in jsdom (§2 item 3).
- **What the run can observe:** exit codes, the files written and where, the page's bytes, the HTTP responses, the
  world's `questions.md`. It cannot observe that a person finds the grammar learnable, nor that an Ask is answered
  (a model call); neither is claimed.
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

**Why lines the coordinator types cannot carry the measurement (rounds 1 and 2, both halves).** Backlog #788 asks
for each run's Start and End written live with `date`. A line typed at the time and the same line typed an hour later
are byte-identical in the spend log and in git, so "typed live" can never be observed. Round 1's fold tried to rescue
the typed lines by checking them against transcript timestamps within chosen tolerances; round 2 showed that check
passes a line typed afterwards from the transcript, and refuses honest lines (a Start typed early, or an End typed
before a delayed notification). No rule over numbers the coordinator types can prove when they
were typed. So in wave 2 a typed line never makes a run `measured`: its numbers are used only for a run with no
harness record, and that run is labelled `reconstructed` (item 3 below).

**Backlog #788's "live" requirement, restated.** A run's minutes are `measured` when a script reads them from
**a record the harness wrote during the run, named on the run's line by its exact id**. This is the same source
wave 1's log was read from by hand (`docs/marketplace/spend-log.md:17-21`). What changes is that the reading is
done by a checker anyone can re-run, and that a Codex run's record is tied to its review by the wrapper and not
by an inference. It proves the run's duration from a source the coordinator did not author. It does not prove
that the coordinator listed every run of the wave, nor that a listed run belongs to the wave: both are the
coordinator's declaration (item 4 gives a reader the means to audit the first). The plan amends backlog #788's
row to this wording.

**What the harness records, independently of the coordinator.** Inspected this session (UTC):

| Record | File | Seen |
|---|---|---|
| a Claude agent run, background or foreground | the run's `<session>/subagents/agent-<id>.jsonl`, every record carrying `timestamp`; a `.meta.json` beside it holds `description` and `toolUseId` | rounds 1 and 2; 1134 such files at the Phase 6 review |
| a Codex run | the Codex CLI's own `~/.codex/sessions/…/rollout-*.jsonl`, which wave 1's log used (`spend-log.md:19`). **The wrapper writes nothing with a time**: `run_codex` (`scripts/codex-review.py:1311`) unlinks its message file (`:1375-1378`), and the verdict json (`verdict_record`, the dict at `:853-867`) has no timestamp. So a rollout file can be paired with a review only by start time, an inference (`spend-log.md:27-28`) | round 2; corrected by the Phase 6 review |

**Prerequisite P-T (Codex timing), named here because the design needs it.** Before wave 2's first Codex run,
`codex-review.py` records `started_at` and `ended_at` (UTC, ISO 8601) in the verdict json it already writes:
taken in `main`, before the first `run_codex` call and after the last, so they span every attempt. They are
passed to `verdict_record` as one optional argument that is **absent from the record when not passed**, the way
`loosening_answers` is. `scripts/record-review-verdict.py` builds the Claude half's record from the same function
(`:190`) and does not pass it. FAILS IF a verdict the changed wrapper writes after running Codex lacks either
field; `ended_at` precedes `started_at`; a record whose `tool` is `record-review-verdict` carries either field;
or the wrapper's `--self-test` has no case that goes red when the fields are dropped. Size S, logged apart from
wave 2's rows like backlog #789/#790; it applies to every later wave. What it does not prove: that the committed
file was not edited afterwards (git shows such an edit as a separate change to it).

**Wave 2's design, recommended as §8 Q10-C** (subject to §8 Q9 and Q10):

1. **The spend log is a declared list of runs, and each line cites one record by exact id.** A Claude agent run
   (build, fold, or a Claude review half) cites its agent id, the `<id>` of `agent-<id>.jsonl`, taken from the
   `Agent` result. A Codex run cites its `--review-id`. A Claude review half is always an agent line and never a
   review-id line. No name prefix is required and nothing is found by pattern.
2. **A run's minutes come from the record its line cites.** For an agent id: the one file `agent-<id>.jsonl`
   under the project's transcript folder, first record's `timestamp` to last. For a review id: the one file
   `docs/reviews/verdicts/<review-id>.verdict.json`, and only if its `tool` is `codex-review` and it carries
   P-T's two fields; `started_at` to `ended_at`. The unit stays the inventory's: the sum of agent-run durations,
   including review to convergence under the round cap. Elapsed time is labelled, not used. Bound, as wave 1's
   log states it: a transcript's span can include time the run spent idle.
3. **A checker anyone can run on the owner's machine** (`spend-log --check-wave 2`, or the plan's name for it)
   prints one line per listed run with its grade, its minutes and, for an agent run, the `description` its
   `.meta.json` holds, so a reader can see what the cited run was.
   - **`measured`**: the cited record was found and the minutes were read from it.
   - **`reconstructed`**: no such record (a transcript aged out, a verdict with no P-T fields, a `tool` that is
     not `codex-review`). The run's minutes are then the line's own typed Start and End, which the coordinator
     takes with `date` at dispatch and at return, as backlog #788 first asked. These typed numbers are used
     **only** for a `reconstructed` run, are labelled so, and are never compared with a harness record. A
     `reconstructed` line with no typed Start and End is refused.
   - The checker **exits 1** if two lines cite the same id; if an agent id matches more than one transcript file;
     or if a line is `reconstructed` and has no typed Start and End. It **exits 2** (CANNOT RUN, never a pass) if
     it cannot read the transcript folder or the verdicts directory at all. A missing record grades a run; it
     does not fail the checker.
   - A row's total is its `measured` minutes plus its `reconstructed` minutes, printed apart. The row is graded
     `measured` only if every run in it is; otherwise it says how many minutes of how many are `reconstructed`,
     and any ratio built on the row carries that grade.
4. **Unlisted runs are printed for a reader, not gated.** The spend log names the coordinating session ids. The
   checker prints every subagent run in those sessions' folders that no line cites and whose first record falls
   between the wave's earliest listed start and latest listed end, with its `description` and span. The
   coordinator works several threads at once, so most of that listing is other work; nothing can tell the wave's
   runs from the rest by rule, which is why this is a listing and not a check. It cannot fail on its content.
5. **The checker runs, and its whole output is committed beside the rows, before the wave's last merge.**
   Transcripts are not in the repository: this project's folder holds 7 session files, the oldest dated
   2026-11-02, which looks like a retention window of about 30 days. That window was not verified against the
   harness's setting; a run whose transcript ages out before the check is graded `reconstructed` by item 3.
6. **Coordinator time is a third row**, labelled `estimated`, reported apart and never added to the ratio. The
   plan states the attribution rule and, before wave 2 starts, runs it over wave 1's coordinating transcript and
   records what it attributes. `gitBranch` is not used: subagent records whose `cwd` is a worktree were seen
   carrying `gitBranch: master`. If no rule attributes the coordinator's time credibly, the row says
   "not recorded", as wave 1's does, and that is stated, not hidden.
7. **Everything is priced before it starts.** The plan gives each task an argued figure in the inventory's unit,
   cuts included. It records beside each the steering page's figure and the spec's figure, which differ (§8 Q11).
8. **Two rows**, as wave 1: cuts (E–I) and component work.

What this proves: each `measured` minute was read by a re-runnable script from a record the harness wrote during
the run that the line names, and no run is counted twice. What it does not prove: that every run of the wave is
listed, or that a listed run is the wave's (both declared; item 4 is the audit aid); that a span holds no idle
time; or that a committed verdict was not edited afterwards (P-T's bound).

**FAILS IF** the plan's Task 1 is dispatched while any task has no argued figure; a Codex run of the wave is
dispatched before P-T has merged; the checker of item 3 exits non-zero or CANNOT RUN at the wave's last merge;
its output, item 4's listing included, is not committed beside the rows; either row is absent at the wave's last
merge; or the wave-3 plan is written while either wave-2 row is absent. Under §8 Q10-D the second clause is
dropped. Under §8 Q10-A or Q10-B the second, third and fourth clauses are replaced by that option's own, and the
rows cannot be graded `measured`.

## 8. Questions for the owner — ANSWERED 2026-12-03

**The owner's answers (2026-12-03 20:40–20:41, on the walkthrough page) — each is the recommended option:**

| Q | Answer |
|---|---|
| Q1 | A — cut E; `check-anchors` moves to wave 3 |
| Q2 | A — a per-project data file, three readers moved |
| Q3 | A — a named refusal and a shipped template |
| Q4 | A — yes, use the seed page |
| Q5 | A — both carry, cumulative subset |
| Q6 | B — move the five cases to the hook's own suite |
| Q7 | A — library only |
| Q8 | A — one instrument, parameterised by wave |
| Q9 | C — both prerequisites |
| Q10 | C — harness records, graded by a checker, P-T first |
| Q11 | A — pooled, plan-priced, component ratios beside it |
| APPROVE | Approved with the answers above |

The questions as they were put to the owner follow, unchanged.

Decisions already made that this spec relies on and does not re-ask: the bar, the order and the re-pricing trigger
(H4, 2026-11-23); wave-1 Q1-A1, Q3-A, Q4-A, Q7-A and Q8-A (2026-11-29). Round 1 found that two of those (Q4-A, Q8-A) are not
scoped to wave 1 in their recorded text; §8 Q5 marks those two DECIDED. ⟳ Round 2 (Codex) withdrew two further
DECIDED marks that went beyond their citations: Q6 (Q1-A1 decided the features hook's cases, not these) and Q5's
cumulative subset (the code requires *a* skill, not this one); both are open again, with a recommendation. A
DECIDED line can still be reopened by the owner on the walkthrough page.

| Q | Question | Recommended, or DECIDED | Kind |
|---|---|---|---|
| Q1 | What is in wave 2, given the generator now reaches `check-features`? | A — cut the edge; `check-anchors` moves to wave 3 | structural; changes H4's table |
| Q2 | Where does a project's backlog-page content live? | A — a per-project data file, its three readers moved with it | structural |
| Q3 | What does a project with no backlog get? | A — a named refusal and a shipped template | structural |
| Q4 | Must a fresh repository's first backlog page have the tray? | A — yes | structural |
| Q5 | Do wave-1's Q3-A, Q4-A, Q7-A and Q8-A carry to wave 2? | **Q4-A and Q8-A DECIDED**; Q3-A and Q7-A: A — yes, with a cumulative subset | structural |
| Q6 | Where do the generator's hook cases go? | B — to the hook's own suite (by analogy to wave-1 Q1-A1) | transitional until wave 6 |
| Q7 | Does `check-docs` ship as a library only? | A — yes | transitional until its own wave |
| Q8 | One instrument or two? | A — one, wave-parameterised | structural |
| Q9 | Are backlog #789 and backlog #790 prerequisites? | C — both, under either Q8 answer | transitional |
| Q10 | How is wave 2 timed? | C — minutes from the harness's own records, each run graded by a checker; P-T first | structural |
| Q11 | Which ratio re-prices waves 3–7? | A — pooled, against plan-priced figures, with the component-only ratios beside it | structural; this is W1-H1 |

### Q1 — What is in wave 2?

- **A (recommended) — cut E.** Wave 2 = `gen-backlog-page` + `check-docs`. `check-anchors` moves to wave 3 beside
  `check-features`, the only thing that reaches it. Argued 2.5 h. Simulated closure 6 components, 4.25 h. A project
  needs no `docs/features.md` to have a backlog page. Cost: the validation boundary moves. ADR-0016's check fails on a
  backlog `epic:` parent that is not a current node slug (`docs/adr/0016-names-live-in-one-node-tree.md:85-87`);
  under A that stops failing the page build and fails only where `check-features` runs (here, in
  CI, `.github/workflows/ci.yml:658`). In a project without `check-features` an unknown `epic:` slug renders as
  plain text, unvalidated. The H4 table changes.
- **B — pull `check-features` and `check-anchors` forward.** Wave 2 = four new components, argued 3.5 h, measured
  closure 8 components, 5.25 h. Cost: `docs/features.md` becomes required data in every project that wants a
  backlog page; `check-features`' suite crashes in a fresh repository today (§4 finding 6), which is wave-3 work
  done early; wave 3 shrinks to the features page.
- **C — A, and also cut `check-docs`** by moving `CELL_SPLIT` to a shared library. The simulation (deleting the
  `check-docs.py` name) gave 5 components, 3.75 h, but C *moves* the rule into a new library, which is then a
  closure member of its own with no argued figure: 6 components, one unpriced. Cost: one more cut and one new
  component for a 0.5 h argued saving; `check-docs` passes its suite in a fresh repository already.
- **D — keep the load, but only when the project opts in** (it has a `docs/features.md`, or a row uses `epic:`).
  Cost: the closure measure reads names, and under the rule "no load is optional" the name `check-features` stays
  in the generator's text, so the closure stays B's 8 components, 5.25 h; it only spares projects without
  `epic:` from needing `docs/features.md` at run time. It also keeps an only-if-installed load, which wave-1 Q1-A1
  resolved the other way.

Why A: of the options that free a backlog page from `docs/features.md` (A, C, D), A is the one that also shrinks the
closure without adding an unpriced component, and it applies a rule the owner already chose (Q1-A1). ⟳ Round 1
corrected the earlier reason ("the only option without a second grammar file"), which was false: C has the same
property. The recommendation holds on the reason above.

### Q2 — Where does a project's content live?

- **A (recommended) — a data file in the project** (for example `docs/backlog-page.json`), read by the generator;
  absent means empty. This repository's five literals move into its own copy; the shipped set carries none.
  All three readers (§4 finding 8, cut F′) move to the file in the same slice: `check-anchors` G3 and
  `gen-goals-page` read `ROOTS`/`DEPENDS` from it instead of the script's text, and `check-group-claims` reads
  `GROUPS` from it instead of importing the generator. Cost: a file format to specify; three readers change in the
  same slice, two of which (G3 and `gen-goals-page`) go silently empty if missed, so each gets a regression guard
  (§5: `w2-g3-still-reads`, `w2-goals-still-reads`, `w2-group-claims-still-reads`) and each must refuse a data file
  that lacks its key rather than read it as empty; 500-odd lines of literals move, so mutation anchors in that
  range move.
- **B — keep the literals, ship them emptied.** The shipped copy of the script differs from this repository's.
  Cost: two versions of one script; every later change is made twice.
- **C — leave them.** Cost: done item 4 cannot be met; a foreign page states false things.

Why A: C fails the goal, and B is a second copy of one rule, which this project has measured as its most common
defect.

### Q3 — What does a project with no backlog get?

- **A (recommended) — a named refusal naming a shipped template.** The template is a small `backlog.md` shipped
  beside the script, with the grammar's column rule (`TABLE_SCHEMAS`, `:1312-1315`) stated in it. It is **new
  text**, not the generator's `SAMPLE` lifted as is: a backlog made from `SAMPLE` builds (rc 0) but warns "row N
  declares no kind" and that rows 1 and 2 have a Bundle cell that is not a run of `(tag)` groups (round 1, both
  halves). Cost: writing the template in the current grammar (a `⟦kind: …⟧` marker on each row, `(tag)`
  bundles); it must stay valid, so a case builds a page from it and FAILS IF the build prints any warning.
- **B — a refusal only.** Cost: the grammar is discoverable only by reading the script.
- **C — an `--init` flag that writes the template.** Cost: a write path to guard (never overwrite).

### Q4 — Must the first page have the tray?

- **A (recommended) — yes.** The generator passes the seed remedy to the composer when the project has no explainer
  directory. Verified at round 1: in a staged world, `brief-compose.py --content <the generator's trayless page>
  --slug backlog-table --out <page root>/backlog-table.html --source .agents/skills/explain-topic/seed-page.html`
  printed "tray lifted from seed-page.html", and the page holds one `id="qbox"` and the tray's
  `fetch('/questions'` call (the trayless page holds neither). Cost: the generator gains the remedy path, and done
  item 3 exercises the tray, not only its markup.
- **B — no; the message is enough.** Cost: the first thing a new user sees lacks the feature the plugin is for.

### Q5 — Do wave-1's four decisions carry?

Q3-A (a marked subset, gated by `--closure --subset`), Q4-A (the page root is per project), Q7-A (a suite builds
its own fixtures), Q8-A (rc 4 = every case that ran passed, the NOT RUN ones named).

**Q4-A: DECIDED 2026-11-29 (by wave-1 Q4-A's recorded text, not scoped to wave 1).** The wave-1 spec records it as
"`~/explainers` is per project" (`docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md:357`, `:429`),
and §4 finding 4 already calls the generator's path a departure from it. Cut G follows. Not re-asked: the former
option B here (keep `~/explainers` for standing pages; two projects overwrite each other's backlog page).

**Q8-A: DECIDED 2026-11-29 (by wave-1 Q8-A's recorded text, not scoped to wave 1).** The question was "What rc does
a self-test exit with when cases are NOT RUN because an optional part is absent?" and the answer "a distinct rc,
4" (wave-1 spec `:471`), a rule about self-tests, not about wave 1's.

**What the code enforces on the subset** (`--closure … --subset`, `scripts/check-shipping-sets.py:1455-1486`):
every component of the subset is in the plugin package's declaration, else CANNOT RUN (`:1465-1468`); the subset's
installed files include at least one `skills/*/SKILL.md` (`INSTALLED_SKILLS = "skills/"`, `:931`), else REFUSED,
rc 1 ("carries no skill … it has no root", `:1470-1474`); and the closure reached from those files has no gap
(`:1476-1486`). So a wave-2-only subset (`gen-backlog-page`, `check-docs`) is refused, and a passing subset must also
hold the four wave-1 components the generator reaches (§4 finding 2) and *some* skill. The code does not say which
skill — two are declared, `skills/explain-topic/SKILL.md` and `skills/needs-you/SKILL.md`
(`docs/marketplace/shipping-sets.json:194`, `:196`). ⟳ Round 2 (Codex M6) withdrew this paragraph's earlier
"DECIDED (forced by the code)": the code forces a skill, not the cumulative set.

**Still open: do Q3-A and Q7-A carry?** Q3-A (a marked subset, gated by `--closure --subset`) and Q7-A (a suite
builds its own fixtures; real-repository cases run only where the real files are present, NOT RUN by name
otherwise) were answered for named wave-1 files (wave-1 spec `:415`, `:455-462`).

- **A (recommended) — both carry, and the subset is cumulative:** wave 1's set plus wave 2's, so the skill is
  `skill-explain-topic`, the one the tray serves. Cut I follows for the 11 real-backlog cases and, once diagnosed, the 4 `main`
  cases and the `layout` card case (their cause in the staged world was not diagnosed at round 1: the `main` cases
  stage their own backlog and `HOME`, `:3440-3470`, so the real backlog is not the obvious reason).
- **B — carry Q3-A only; the generator's real-backlog cases stay as they are.** Cost: done item 6 cannot be met,
  since at least those 11 cases fail in a fresh repository.

### Q6 — The hook cases

**Open; B recommended by analogy to wave-1 Q1-A1.** Q1-A1's text: "the hook's four cases ship with the hook"
(wave-1 spec `:368`). That decided the features hook's four cases, for a wave-1 file; it does not decide the backlog
hook's five. ⟳ Round 2 (Codex L7) withdrew this question's earlier DECIDED mark: the citation supports an analogy,
not a recorded decision.

The generator's suite reads `.claude/hooks/regen-backlog-page.sh` through five cases (`:3539-3572`): a presence
case and four that run its awk program. Without the hook, three fail and two pass vacuously (§4 finding 6). The
hook is a wave-6 component whose own closure is 20 components.

- **B (recommended) — move all five to a suite that ships with the hook.** Cost: a new small file;
  `scripts/check-plan-code.py:493` and `:7039` describe the current placement and must be re-read; in the new
  suite the two negative cases must fail, not pass, when the hook is absent.
- **A — leave them; they report NOT RUN (rc 4) where the hook is absent.** Cost: reverses the recorded red
  control "a tree staged without .claude is a RED CONTROL" (`:3536-3537`, `:3544-3546`), the same cost wave 1 named
  for this alternative; and the two vacuous passes must also be made NOT RUN.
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

- **C (recommended) — both prerequisites, whatever Q8 decides.** Backlog #790 (an anchors-only command for
  `check-plan-code.py`), because every wave-2 fold moves mutation anchors and wave 1's thrash came from unbound
  anchors found late. Backlog #789 (the acceptance boundary), because under Q8-A wave 2 runs that code, and under
  Q8-B wave 2 copies it, so fixing it first is the only way not to fix it twice (Q8-B's own stated cost). Cost:
  two size-S items before wave 2's Task 1.
- **A — #790 a prerequisite; #789 only under Q8-A.** ⟳ Round 1 withdrew this as the recommendation: its condition
  contradicted Q8-B's cost.
- **B — both independent.** Cost: wave 2 repeats the fold-then-red-CI loop the review measured.

Their time is logged apart from wave 2's rows; they are not wave-2 component work.

### Q10 — How is wave 2 timed?

- **C (recommended) — §7's design:** the spend log is a declared list; each line cites one harness record by
  exact id (a Claude run's agent id; a Codex run's `--review-id`, timed by prerequisite P-T); a checker anyone
  can run reads the minutes and grades each run `measured` or `reconstructed`; unlisted runs in the wave's window
  are printed for a reader. It is the only option under which someone other than the coordinator can re-derive
  the cost. Cost: a new checker script and P-T, both unpriced, logged apart from wave 2's rows like backlog
  #789/#790; the checker runs only on the owner's machine, where the transcripts are; a Claude run whose
  transcript ages out first (about 30 days, not verified) is graded `reconstructed` from its typed `date` pair;
  **that the list is complete, and that each listed run is the wave's, is declared and not proven**; the
  coordinator row stays `estimated` or "not recorded".
- **D — C without P-T.** The wrapper is not changed. A Codex line cites its `~/.codex/sessions` rollout file, as
  wave 1's did, paired with its review by start time, and is graded `reconstructed`. Cost: no row with a Codex
  run in it can grade `measured`. Scale: in wave 1, Codex runs were 21 of 68 lines and 67 of 1450 minutes (4.6%).
- **A — live `date` lines only, and a coordinator row** (the draft's recommendation, withdrawn at round 1). Cost:
  nothing can check that a line was written live, so the grade rests on the coordinator's word; every End is late
  by however long the coordinator takes to notice a return, so the minutes are biased upward.
- **B — transcript timestamps are ruled sufficient, read by hand** (the alternative backlog #788 names). Cost:
  the record is rebuilt by hand after the fact again and nobody can re-run the reading; a lost transcript loses
  the line. An owner ruling makes it acceptable, not live.

Not offered for wave 2, filed instead: **one run registry** written at dispatch by a hook on the `Agent` tool
and by the Codex wrapper. It would survive transcript retention. It is a hook, a ledger format and their guards,
and it still could not tell which wave a dispatch belongs to (Phase 6 review,
`docs/reviews/coordinator/architecture-review-2026-12-02-w2-spec-timing.md`).

Under A or B the wave-2 rows are graded `reconstructed`, as wave 1's are. Backlog #788's own FAILS IF ("written
after the run ended") has the same unobservable wording; the plan amends that row to match the answer here.

### Q11 — Which ratio re-prices waves 3–7?

This is the plan's open owner decision W1-H1 (`docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md`),
restated because wave 2 supplies the second data point.

- **A (recommended) — one pooled ratio: summed measured minutes over summed plan-priced minutes, waves 1 and 2,
  cuts included once wave 2 has priced its own.** Wave 1 contributes 871 / 525; its unpriced cuts (579 minutes) are
  reported beside it and excluded, with that exclusion stated. Beside the pooled figure, the component-only ratio of
  each wave is shown on its own. Cost (round 1, Codex): the pool joins unlike scopes, a wave 1 that excludes its
  cuts and a wave 2 that includes its own, so for a later wave that needs cuts like wave 1's it can understate the
  price; and since wave 1's minutes are `reconstructed`, the pooled ratio is graded `reconstructed` too, whatever
  wave 2's grade.
- **B — the spec-priced ratio** (wave 1: 871 / 285 = **3.06**, against the wave-1 spec's 4.75 h for its eight
  components, `docs/marketplace/spend-log.md:128`). ⟳ Round 1 corrected the label: the draft called 3.06 "the
  steering-page ratio", but the steering page priced wave 1 at 5.25 h
  (`docs/explainers/2026-11-23-brief-publishable-components.fragment.html:188`), which gives 871 / 315 = **2.77**.
  Cost: it charges later waves for work the argued price never listed.
- **B′ — the steering-page ratio** (wave 1: 2.77). Cost: as B, against a different argued figure; the steering
  page is what prices waves 3–7, so this is the like-for-like ratio for them.
- **C — the larger of the two waves' ratios.** Cost: one bad wave sets every later price.
- **D — wave 2's ratio alone.** It is the first wave timed by the method §8 Q10 settles. Cost: one data point, and
  wave 1's evidence is discarded rather than qualified.

## 9. How the figures in this document were measured

- **Closures:** `python3 scripts/check-shipping-sets.py --component-closure docs/marketplace/components.json
  <component> --expect <component>` at `1b995b75`, in a repository (outside one it reports CANNOT RUN). Without
  `--subset` or `--expect` the command is a usage error, rc 2 (`scripts/check-shipping-sets.py:1013-1014`); the
  `--expect` set is a placeholder, and the figure read is the tally line (`:1046-1052`), whatever the
  `outside:`/`missing:` lines say. ⟳ Round 1 (Codex) corrected the draft's command, which omitted the argument.
  `gen-backlog-page`: 8 components, 5.25 h next-project, 24.75 h public. `check-docs` alone: 2 components, 0.75 h,
  2.25 h. `hook-regen-backlog-page`: 20 components, 14.75 h, 75.75 h.
- **Simulated closures (Q1-A, Q1-C):** a `git archive` copy of the tree, re-initialised as a repository, with the
  file name deleted from the generator's text and the same command run. The edited script was not run. Q1-C's
  figure omits the library it would add (§8 Q1).
- **Fresh-repository probes:** a scratch repository holding the wave-1 set plus the candidate files, `HOME` and
  `EXPLAINER_SERVE_ROOT` inside it. Probe 1 had no `docs/`. Probe 2 added `check-features.py`, a backlog made of
  the generator's `SAMPLE` rows (1, 2, 3, 9), and then this repository's `docs/features.md`. The scratch
  directories are not kept in the repository; the plan re-runs the probes as instrument cases.
- **Argued figures** are `docs/marketplace/inventory.json`'s and the steering page's
  (`docs/explainers/2026-11-23-brief-publishable-components.fragment.html`); none is a measurement.
- **Round-1 probes** (a `git archive` copy of `2ebb13ac`, re-initialised as a repository, and a staged world holding
  the wave-1 set, the generator, `check-docs`, `check-features`, `check-anchors`, `docs/features.md` and a backlog
  made from `SAMPLE`): the generator's `--self-test` gave 234/253, the 19 failures broken down in §4 finding 6;
  `brief-compose.py` with `--source` the seed page and `--content` the trayless page gave one `id="qbox"` (§8 Q4);
  a search of every script that names the generator for its literals found the three readers of §4 finding 8; the
  wave-1 server's page root is `EXPLAINER_SERVE_ROOT`, else `~/explainers` (`scripts/explainer-serve.py:149-150`),
  and the tray appends to `questions.md` there (`:171`).
- **Harness records (§7):** read from this session's transcript files for one background review run of round 1;
  one run, not a survey. The ~30-day retention is inferred from the oldest file present, not verified. Phase 6
  review: wave 1's Codex lines were timed from `~/.codex/sessions` rollout files (`spend-log.md:19`); the
  `spawnDepth` values and the >30-minute gaps in 5 of 150 transcripts were counted, their causes not determined.
- **Round-2 reads (§7):** the `.meta.json` `requestShape` counts are a `grep -o … | sort | uniq -c` over this
  project's `*/subagents/*.meta.json`; the foreground run's first and last `timestamp` were read from its
  `.jsonl`. The Codex wrapper's lack of a timed record was read from `scripts/codex-review.py` and the r2 verdict
  json. The jsdom route of §2 item 3 was read (`package.json:57`, jsdom 26.1.0 in the main checkout's
  `node_modules`; `seed-page.html:193`, `:299-334`) at round 2, and **run** at round 3 (§2 item 3).
- **Unverified:** the hook's behaviour in a fresh repository (not run); the cause of the 4 `main` and 1 `layout`
  self-test failures in the staged world; that the tray's `send` runs in jsdom under CI's Node 22 and jest config
  (round 3 ran it under Node 20 outside jest; §2 item 3 names the fallback).
