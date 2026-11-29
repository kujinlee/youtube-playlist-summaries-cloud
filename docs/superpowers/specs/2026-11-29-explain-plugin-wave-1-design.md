# Explain-plugin wave 1 — the explain pages, installable in the owner's next project

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

**Status: DRAFT, written 2026-11-29, review rounds 1 and 2 folded the same day. NOT approved. Nothing here is
implemented, and no plan exists.** This is a Phase 1 artifact. It needs the owner's approval and answers to §8 before
a plan is written. Dispositions: `docs/reviews/coordinator/explain-wave1-spec-r1-coordinator.md` and
`docs/reviews/coordinator/explain-wave1-spec-r2-coordinator.md`.

## In plain words

The marketplace inventory ended with a decision: publish in seven waves, the explain pages first. Wave 1 is the
explain-topic skill and the page machinery under it. Today that skill cannot be installed alone, because the page
server loads four page generators and the page-rebuild runner, and those drag in most of the suite. This spec says
how to remove that dependency, how to prove it is gone, and how to prove the result works in a second repository.
It also says what changed since the steering page was written: one of the four planned cuts is already done, one
no longer has any effect as it was described, and one is bigger than described, because the server needs the
rebuild runner to serve any page at all, not only to rebuild one.

## 1. Why this is a new spec and not a plan

The approved inventory spec (`2026-10-15-marketplace-inventory-design.md`) puts this work outside **its own
milestone's** scope. It does not forbid it later; it hands it on:

- Its status line says the milestone's "deliverable is a *decision*, not a published plugin".
- §10 lists as out of scope: "fixing any coupling". §7 says the same of the milestone's PR: "What PR 1 explicitly
  does NOT do". Both bound that milestone. Every cut below fixes a coupling, so it needs a milestone of its own.
- §2b (D11) says: "This milestone still does not publish … It produces the phase-1 subset, its shipping set and
  its cost. Publishing that subset is the next milestone's first step."
- §2 (D2) says: "one evaluation spec across all three efforts, then a spec per publishable unit". This is the
  first such spec.

The owner's answer to Human step H4 (2026-11-23 21:31, recorded in
`docs/superpowers/plans/2026-11-11-marketplace-inventory.md`) set the bar, the queue and the cuts. It is the input
to this spec. It did not approve a design for the cuts, and none existed.

## 2. Goal, and what "done" means

**Goal.** The wave-1 components can be copied into a second git repository, and there a person can compose an
explain page, serve it and read it, with nothing else from this repository present.

**Done** is all of these, each one observed:

1. The component-graph closure of `skill-explain-topic`, measured by the committed command the plan's first task
   creates (§9), is exactly the wave-1 set (§3).
2. A gate in this repository fails when a wave-1 file gains a load of a file outside the set. That gate is a
   different instrument from item 1: `check-shipping-sets.py --closure` over a materialised tree (§6).
3. The staged copy passes the acceptance run of §6.
4. `docs/marketplace/spend-log.md` holds wave 1's measured rows (§7). Waves 3–7 are re-priced after waves 1 and 2,
   as H4 set it.

Nothing is published. Creating the published repository stays Human step H6.

## 3. Scope

**The wave-1 set: 8 components**, pending three answers that may add files: §8 Q4-A (the bootstrap), §8 Q6-C (the
serve copy) and §8 Q7-B (seeded pages). Each added file joins as a named component in `components.json`, so done
item 1 measures against the set as those answers leave it; the 8 rows below are the set if none adds one. The
steering page listed 10. Two of them
(`skill-explain-diff`, `skill-explain-findings`) were removed from the repository on 2026-11-23, after the page was
written.

| Component | Files | Next-project h (argued) | Public h (argued) |
|---|---|---|---|
| `skill-explain-topic` | `.agents/skills/explain-topic/` | 0.5 | 1 |
| `contract-explainer-delivery` | `.agents/skills/shared/explainer-delivery.md` | 0.5 | 3 |
| `explainer-serve` | `scripts/explainer-serve.py` | 0.5 | 3 |
| `ask-answerer` | `scripts/ask_answerer.py` | 1 | 4 |
| `brief-compose` | `scripts/brief-compose.py` | 1 | 8 |
| `page-chrome` | `scripts/page_chrome.py` | 0.25 | 0.25 |
| `page-markup` | `scripts/page_markup.py` | 0.25 | 0.25 |
| `fixture-git` | `scripts/fixture_git.py` | 0.25 | 0.25 |

**The bar** (H4): "my next project". A component whose public bar is within 1 h of its next-project bar pays the
public bar. In this set that changes one row: `skill-explain-topic` pays 1 h, not 0.5 h. The other three rows it
names cost the same at both bars.

**The argued price of wave 1 is 4.75 h**: the next-project column sums to 4.25 h, plus 0.5 h for that one row.
Every figure is graded `argued` in `docs/marketplace/inventory.json`, whose rows define the unit: "agent-implemented
work including review to convergence under the round cap". Nothing was run to price them. The price covers the
components only. The cuts, and any work §8 Q4, Q6, Q7 and Q8 add, are not in it.

**Out of scope:** waves 2–7; any public-bar work beyond the one row above and what an answer to §8 adds (suite
defects S1, S2 and S3 are not fixed here unless §8 Q4 or Q7 makes them wave-1 work); the published repository, its
`LICENSE`, tag and `CHANGELOG` (H6); the recall and CI packages.

## 4. What moved since the steering page

The page was measured at commit `dcfd44cb`. These figures were re-derived on 2026-11-29 at `4a45cadf` (whose
`scripts/` and `docs/marketplace/` are those of `2f5cb23a`), the way §9 describes. Hours are sums of the argued
inventory figures over each closure.

| What | Steering page | Measured now |
|---|---|---|
| `skill-explain-topic` closure, no cuts | 23 components, 16.75 h | 22 components, 15.75 h |
| The server's page table (`REGENERABLE`) | 5 generators | 4 generators (the dashboard page was retired) |
| The server's other load, `regen-pages.py` | not described | **on every page GET**: `serve_state()` calls `_regen().serve_copy_path()` (`explainer-serve.py:2070`), and `serve_state()` is called by the `/`, `/latest` and page handlers (`:2322`, `:2345`, `:2379`) |
| Cut B (`contrast_ratio`) | to do | **already done** (`brief-compose.py:606-609` returns `page_chrome.contrast_ratio`) |
| Cut C, dashboard half | to do | **already gone** (`scripts/gen-dashboard.py` no longer exists) |
| Cut C, backlog half | goal tree 9.75 h → 5.25 h | **no effect alone**: 13 components, 9.25 h before and after |

Why cut C's backlog half has no effect: `goal-tree.py` also loads `check-features.py`, and that file loads
`gen-backlog-page.py` itself (`check-features.py:400-407`). Removing both edges gives 11 components and 6.75 h.
`goal-tree.py`'s own use of the backlog parser is wider than the NEEDS-YOU box the steering page described: it is
called at `:1623`, `:1743`, `:1767` and `:3832` (`publish_rows`, on the `--page` path).

## 5. The cuts

A cut removes no feature. It turns "must be installed" into "used when installed". In this repository, where
everything is installed, every cut must change nothing a reader can see. Where a load carries a feature the
wave-1 set needs (the serve copy, §8 Q6), it is not a cut but a move, and §8 Q6 decides how.

**The measure does not accept an existence check.** `scripts/check-shipping-sets.py` states the rule "NO LOAD IS
OPTIONAL": a load under `if P.is_file():` is a plain edge. Its `name_tables` (`:644-656`) reads as edges every name
in a literal dict, list, tuple or set whose values are **all** bare script names; the `REGENERABLE` table
(`explainer-serve.py:254-260`) is one. A table filtered by "does the file exist" keeps that literal, so it still
yields every edge. The steering page's description of cut A (filter the table to the scripts on disk) would not
move the closure. §8 Q1 asks the owner which way to resolve that.

The targets below are **computed** by deleting the named edges from today's measured graph. No cut was built, so a
target is what an implementation must reach, never evidence that a given implementation reaches it.

| Cut | Edges today | Target, computed by deleting those edges | In wave 1? |
|---|---|---|---|
| **A** | `explainer-serve.py` → `gen-backlog-page.py`, `gen-goals-page.py`, `gen-features-page.py`, `goal-tree.py` (the `REGENERABLE` table), and → `regen-pages.py` (`REGEN_RUNNER`, loaded by `_regen()` for Refresh **and for the serve copy**) | all five edges: `skill-explain-topic` 22 → **8 components, 15.75 → 4.25 h**; `explainer-serve` 20 → 6, 14.75 → 3.25 h. The table's four edges alone: `skill-explain-topic` **20 components, 14.25 h**, because `regen-pages.py` loads three generators and `session-state.py` itself | yes; the `regen-pages.py` edge is §8 Q6 |
| **B** | none | `brief-compose` stays at **3 components, 1.5 h** (it is there now) | done; kept as a regression guard |
| **C** | `goal-tree.py` → `gen-backlog-page.py`, and `check-features.py` → `gen-backlog-page.py` | with both: `goal-tree` 13 → 11 components, 9.25 → 6.75 h. With the first alone: no change | §8 Q2 |
| **D** | `gen-features-page.py` → `.claude/hooks/regen-features-page.sh` (its self-test runs the hook) | `gen-features-page`: 20 → **9 components, 14.75 → 6.25 h**, with or without cut A | yes |

**The true target for done item 1** depends on §8 Q6: **8 components, 4.25 h** if the serve copy becomes optional
or moves into the server; **9 components, about 5.25 h** if the `regen-pages` component joins the set with its
generator edges cut (computed with the whole component's argued 1 h; a split-out serve-copy file would be a new
component, not yet priced).

**What each cut must keep true:**

- **A.** A Refresh press for a page whose generator is not installed gets an answer that says "not installed" and
  names the page. It is never a crash and never a silent success. The request still names a key and nothing else:
  no path, argument or command from the request reaches the command line. With all four generators installed,
  the set of rebuildable pages and every response is what it is today.
- **A, serve copy.** Whatever §8 Q6 chooses, a page GET in a wave-1-only tree is answered, and in this repository
  pages are still served from the serve copy exactly as today.
- **A, self-test.** `explainer-serve.py --self-test` runs in a tree that holds only the wave-1 set. A case that
  needs an absent generator is reported as NOT RUN, by name, with a count, under the rc contract of §8 Q8. In this
  repository that count is 0, so a case can never be skipped here.
- **D.** Where the hook is absent, `gen-features-page.py --self-test` reports the three cases that run it as NOT
  RUN, by name, under the rc contract of §8 Q8. Where the hook is present, those cases still run and still fail on
  a broken hook. ⚠ This reverses a deliberate red control: today an absent hook is a failing case,
  "a tree staged without .claude/hooks is a RED CONTROL" (`gen-features-page.py:1671-1679`). §8 Q8 is the
  owner's answer to whether, and how, a NOT RUN may be anything but a failure.

**FAILS IF.** Two kinds of case, and the plan must not confuse them:

- **Red before, green after** (the cut changes what the case observes; it must be shown red on today's code):
  - A: the closure command (done item 1's instrument, §9), given `skill-explain-topic` and the declared set, does not
    exit 0 with its component list equal to §3's set (as §8 Q4, Q6 and Q7 leave it). It exits 0 only on equality,
    and 1 with a line naming each component outside the set otherwise; on today's graph that is 14 such lines
    (22 components against 8).
  - A: in a tree with `gen-goals-page.py` removed, `POST /regenerate` with `{"page": "goals"}` does not return
    **HTTP 404** with a body whose first line is exactly `not installed: goals — NOT REBUILT.` (a crash, a hang past
    the request bound, a 200, the 400 of an unknown key, or a 500 all fail it). The runner is not started.
  - A: in a wave-1-only tree, `GET /` does not return 200 with the page list.
  - A: in a wave-1-only tree, `explainer-serve.py --self-test` does not print, for each skipped case, one line
    `NOT RUN: <case name> — <absent file>`, then one line `<N> NOT RUN`, with N equal to the number of those lines,
    or exits with any rc other than the one §8 Q8 assigns.
  - D: the closure command, given `gen-features-page` and §5's 9-component target, does not exit 0, or lists
    `hook-regen-features-page`; or, with the hook absent, the self-test does not print the three
    hook cases' `NOT RUN:` lines and the line `3 NOT RUN`, or exits with any rc other than the one §8 Q8 assigns.
- **Regression guards** (true today; each must kill a named mutation, which is how it is shown able to fail):
  - A: in this repository the rebuildable set differs from the four pages (already asserted at
    `explainer-serve.py:3647`), or the self-test prints any `NOT RUN:` line or a count other than `0 NOT RUN`.
  - A: a `/regenerate` request whose `page` is not a table key (a path among them) reaches the runner instead of the
    400 that names the legal set (`explainer-serve.py:2465-2470`). Mutation: pass the request's `page` through
    unchecked.
  - A: a `/regenerate` request with a valid key and extra fields starts the runner with any argv other than exactly
    `[python, regen-pages.py, --page, <key>]`. Extra fields are ignored, not refused, today (`:2465` reads
    `payload.get("page")` only, `:2491` builds the argv); the guard keeps that true. Mutation: append a field of the
    body to the argv.
  - B: the closure command run on `brief-compose` does not exit 0 with exactly itself, `page-chrome` and
    `fixture-git`. Mutation: a load of `gen-backlog-page.py` added to `brief-compose.py`, which must turn it rc 1.
  - D: with the hook present and broken, the self-test passes. Mutation: a hook that exits 0 without running.

## 6. Staging, and the acceptance run

**The gate (done item 2).** The wave-1 set is declared so that `check-shipping-sets.py --closure` reads it as its
own shipping set and reports a gap when one of its files loads a file outside it. The form of that declaration is
§8 Q3. **FAILS IF** on the unmutated tree the command does not exit **0** with the line `0 gaps` (CI runs it on every
PR, `.github/workflows/ci.yml:958`, so master exits 0 today); or, after a load of `scripts/goal-tree.py` is added to
`explainer-serve.py`, it does not exit **1** with a line `<wave-1 set name>: gap: scripts/goal-tree.py — in no
component and no exclusion` (the format at `check-shipping-sets.py:885`, prefixed with the set's name at `:1295`). rc 2 is CANNOT RUN (the command
returns it for missing inputs, and `--closure` also runs the decision-5 quote checks, which need `node_modules`):
treat it as NOT RUN, never as the gate firing. An rc 1 whose only lines are not that `gap:` line is a failure of
the gate, not a pass.

**The acceptance run (done item 3).** The inventory argues that S1, S2 and S3 "do not bite" at the next-project
bar, because there the install directory is the project. That claim was never run in a second repository. Wave 1
runs it:

1. Copy the wave-1 files, at their repository paths, into a fresh `git init` repository inside an isolated world
   (`scripts/mkt_isolate.py`), never the owner's home and never port 7391 while the owner's server holds it.
   `~/explainers` in that world is built as §8 Q4 answers.
2. In that repository: every wave-1 script's `--self-test` prints exactly its expected `NOT RUN:` lines and exits
   with the rc §8 Q8 assigns to that count. The expected lists: `page_chrome.py`, `page_markup.py`, `fixture_git.py`
   — **none**, so their rc is 0 and any `NOT RUN:` line fails the run; `explainer-serve.py` — the cases that need an
   absent generator, plus its real-page cases if §8 Q7 answers A; `ask_answerer.py` and `brief-compose.py` — their
   real-page cases if §8 Q7 answers A, none if B. The plan names each case; `brief-compose.py` composes a page from a fragment; `explainer-serve.py` serves it
   (`GET` of the page returns 200); the served page carries the Ask tray (`id="qbox"`); and every **command** the
   delivery contract runs (`python3 scripts/brief-compose.py`, `scripts/explainer-serve.py`,
   `scripts/ask_answerer.py`: the contract's executable edges, all in the set) resolves from the repository root.
3. The contract also **names** files that no step runs and the set does not hold: `scripts/bootstrap-explainers.sh`
   (`explainer-delivery.md:58-60`, which also says `~/explainers` IS `<repo>/docs/explainers/`),
   `scripts/check-claim-propagation.py`, `scripts/check-explainer-delivery.py`, `docs/backlog.md` and paths under
   `docs/reviews/` and `docs/explainers/`. The run lists each one and its count. Whether `bootstrap-explainers.sh`
   joins the set is §8 Q4; it is in no component of `components.json` today, so it is unpriced.

**What the run can observe.** `mkt_isolate.py`'s capture sees file access only inside Python processes after
`sitecustomize` loads; it states that it cannot see access by non-Python processes (`git`, `node`, `cat`, …),
network access, or Python start-up (`mkt_isolate.py:57-62`, the `ALWAYS` lines). So "reads no file outside the
copied set and the world" is a claim about **Python reads only**. Two further checks narrow the rest: no
environment variable in the world names this repository's path, and a scan of the copied set finds no absolute
path into this repository. The record prints the `ALWAYS` lines with the result, so a pass is never read as
covering what the capture cannot see.

**FAILS IF** any step's rc is not the one stated above; the page is served without `id="qbox"`; the capture records
a Python read outside the copied set and the world; or either narrowing check finds this repository's path. A run
that cannot start (no isolated world, no free port) is CANNOT RUN, never a pass.

## 7. The calibration record

The steering page priced wave 1 and did not price the cuts. So two rows are recorded in
`docs/marketplace/spend-log.md`, with clock times taken from `date`:

- **The cuts** (A, D, and C if §8 Q2 keeps it): start and end of each agent run, the summed run time, the number
  of runs and review rounds. There is no argued figure to compare with. This row is the first measurement of a
  cut's cost.
- **Wave 1's component work**, from the first build dispatch to the acceptance run passing, **excluding** the cut
  runs (they are the other row): the same columns, beside the argued 4.75 h.

**The unit** is the inventory's own: agent-implemented work including review to convergence. It is measured as the
**sum of agent-run durations** (each run's start to its final report), not elapsed time between the first dispatch
and the last, so that parallel runs are each counted and a wait between runs (an owner reply, a CI queue) is not.
Elapsed time is recorded beside it, labelled, and is not used for re-pricing. The owner's own minutes are recorded
when the owner reports them, and are not mixed into the ratio.

**Re-pricing follows H4**: "re-priced after waves 1–2". Wave 1's ratio (component row / 4.75 h) is recorded, and the
steering page's table gains a `measured` grade for wave 1's own cost only. Waves 3–7 are re-priced from waves 1 and
2 together; each re-priced figure stays `argued`, labelled as calibrated by that ratio.

**FAILS IF** wave 2's plan is written while either wave-1 row is absent; wave 3's plan is written before the
re-pricing from waves 1 and 2; a row's times are not clock times; or a row's summed run time cannot be re-derived
from its listed runs.

## 8. Open questions for the owner

**Q1. How does the page table's cut become visible to the closure measure?** *(structural)*
- **A — the name leaves the wave-1 file (recommended).** `explainer-serve.py` names no generator. The page table
  becomes a data file that ships with the generators' side (wave 6, with `regen-pages.py`), and the server reads
  it when it is there. The gate's rule stays as it is, and the gate itself proves the cut. Cost: the server's
  allow-list is no longer a literal in its own source, and the closure measure cannot see inside a data file. So
  the table needs its own trust rule, built and tested: every key a bare page name, every value a bare script name
  that resolves to a file in the server's own `scripts/` directory **and that declares itself the generator of
  that key** (a marker in the generator's own source, such as `EXPLAINER_PAGE = "goals"`, read by the server before
  it will run it); a table naming a script without the matching marker is refused at start-up, as is a malformed
  table; an absent table means "no page is rebuildable" (every Refresh answers "not installed"). Name-and-directory
  checks alone would let the table name any script in `scripts/`. The marker narrows that to scripts written as
  page generators; whoever can edit `scripts/` can still add one, the same trust as editing the server today. The
  runner it hands off to is §8 Q6.
- **B — the edge stays, and is declared optional.** The table is filtered by what is on disk, and
  `components.json` gains a list of optional edges, each with a reason. Smaller change to the server. Cost: it
  reverses "NO LOAD IS OPTIONAL", a rule a review settled, and adds a list where a real dependency can hide later.
- Either way this settles the table's four edges only. The fifth, `regen-pages.py`, is §8 Q6.
- The recommendation is argued from reading the code. Neither option has been built.

**Q2. Cut C no longer does what the steering page said. What happens to it?** *(A and C change the H4 answer)*
H4 (Q2) says "soft-edge cuts A–D are wave-1 work … measured as the first calibration point". Both reviews of round 1
found the facts in §4 true; they differ on nothing measured.
- **A — move it to wave 4's spec (recommended).** It does not touch wave 1's closure, it now needs two edges cut,
  and the second (`check-features.py` loading the backlog parser) is a design question of its own. Wave 1's
  calibration then rests on cuts A and D. Cost: one fewer calibration point, and a change to H4.
- **B — keep it in wave 1, widened to both edges**, target 11 components and 6.75 h for `goal-tree`. Keeps H4 as
  written. Cost: wave 1 takes on the `check-features.py` design question, outside its own closure.
- **C — keep it in wave 1 as originally described**: `goal-tree.py`'s own backlog load becomes "used when
  installed", with no claim that it moves the measured closure. Keeps the calibration point. Cost: a cut whose
  measured effect is zero, and a change to H4's description of C (it no longer reduces anything).

**Q3. How is the wave-1 set declared?**
- **A — a marked subset of the `comprehensibility` package (recommended)**, with a new `--closure` mode that measures
  a subset's own closure. No map rule changes. Cost: a new mode, with its own self-test and mutations.
- **B — its own package, `explain`, in `components.json` and `shipping-sets.json`.** Cost: the map rules refuse it
  as they stand. "Only a library is shared_with another package" (`check-shipping-sets.py:829`), because "a plugin
  cannot import from another plugin's directory" (`:106-110`); `brief-compose`, `explainer-serve` and
  `skill-explain-topic` are entry-points, and comprehensibility's own generators execute `brief-compose.py`. So B
  needs a schema change (a dependency between packages, or a shared entry-point), which is a new checker rule, and
  it means wave 2's plugin carries its own copy of `brief-compose` or depends on wave 1's.
- ⟳ Round 1 reversed this recommendation: the draft recommended B as needing "no new checker", which the map rules
  above refute.

**Q4. What is `~/explainers` in the next project, and what does the acceptance world hold at the start?**
On the owner's machine `~/explainers` IS this repository's `docs/explainers/`, a symlink made by
`scripts/bootstrap-explainers.sh` (`explainer-delivery.md:58-60`), and the server roots there unless
`EXPLAINER_SERVE_ROOT` is set (`explainer-serve.py:142-143`). A page composed in the next project would land, be
committed and be served in this repository.
- **A — per project (recommended).** The delivery contract names the project's own `docs/explainers/`, reached by
  `EXPLAINER_SERVE_ROOT` or a shipped, project-relative bootstrap; `bootstrap-explainers.sh` (or its replacement)
  joins the set. The acceptance world builds it that way and starts with no page in it. Cost: the bootstrap is in
  no component today, so it is unpriced; two projects on one machine need two servers on two ports; and an empty
  start leaves no page to copy a tray from (S2), so the plan must say how the first page gets its tray. That is
  S2's question, not necessarily its 8 h public-bar fix: a smaller next-project remedy is for the plan to price.
- **B — shared, as today.** `~/explainers` stays this repository's directory; the next project's pages land here,
  and the contract says so. Cost: **it moves the goal.** §2 requires the set to work "with nothing else from this
  repository present"; under B the next project needs this repository's `docs/explainers/` present, so choosing B
  amends §2 to "nothing else except a shared explainers directory". The acceptance world then reproduces the real
  arrangement: the symlink points to a separate directory standing in for this repository (never into the copy),
  holding one existing page with a tray, listed as a fixture of the run. The next project's pages are committed
  in the wrong repository, and the run does not exercise S2.

**Q5.** *Removed in round 1.* It asked what unit the calibration uses. `inventory.json` defines it ("agent-implemented
work including review to convergence"), so §7 now records it directly.

**Q6. The server needs `regen-pages.py` to serve any page. What does wave 1 do with that?** *(changes §3 or §5)*
`serve_state()` loads it on every page GET for the serve copy (backlog #627: tracked pages are served from
origin/master), and the self-test sets `_regen()._IN_SUITE` before its cases (`explainer-serve.py:3460`). The serve
copy is a feature, so cutting the edge without a replacement would make every page a 500 in a wave-1-only tree.
- **A — move the serve-copy mechanism into the server (recommended).** `serve_copy_path`, `refresh_serve_copy` and
  their exception move from `regen-pages.py` to `explainer-serve.py`, and `regen-pages.py` uses them from there:
  it already loads the server (`regen-pages.py:569`), so one copy is kept and no new edge is added. Target: 8
  components, 4.25 h. Cost: a two-file move of code with mutation anchors (`scripts/mutations/regen-pages.json`),
  and its cases move with it.
- **B — the serve copy is optional.** Where `regen-pages.py` is absent, the server serves the working tree and
  labels every page as such. Target: 8 components, 4.25 h, once the load is out of the wave-1 file's text (a
  filtered load is still an edge, as in Q1). Cost: **it removes a feature from an install**, which §5's rule ("a
  cut removes no feature") forbids, so choosing B is an exception to that rule for this one load: an installed
  server shows a tracked page's working-tree content, never its origin/master serve copy (backlog #627). Also two
  serving modes to test.
- **C — ship it.** `regen-pages` (or a split-out serve-copy file) joins the set with its generator edges cut.
  Target: 9 components, about 5.25 h. Cost: a larger set, and the split itself.

**Q7. Self-tests that read this repository's `docs/explainers/`.** Three cannot pass in a fresh repository:
`ask_answerer.py:2403-2407` requires a tracked page with a fragment, a tray and a plain `h2`; `brief-compose.py:2996`
requires real fragments and counts zero as a failure; `explainer-serve.py:3645-3649` reads
`dashboard-archive.html` and `work-lines-archive.html`. The inventory already names the last as explainer-serve's
defect `:4:1`, a public-bar item.
- **A — the self-tests build their own fixtures (recommended).** Each case writes the page it needs into a
  temporary tree; it keeps checking this repository's real pages only when they are present, reported NOT RUN by
  name otherwise. Cost: public-bar work pulled into wave 1, unpriced (the plan prices it); it is the fix an
  installed copy needs anyway.
- **B — the acceptance repository is seeded with the exact files they read**, listed as the run's fixtures and
  shipped with the set. Cost: the delivered set carries this repository's pages, so they join §3 as a named
  component, unpriced (the plan prices it), and done item 1 measures against that set; an install that has not
  seeded them still fails its own self-test.

**Q8. What rc does a self-test exit with when cases are NOT RUN because an optional part is absent?**
*(the owner's standing rule: "Cannot run" is a FAILURE, never a pass)*
- **A — a distinct rc (recommended).** For example rc 4: "every case that ran passed; N cases NOT RUN, named".
  rc 0 keeps meaning "every case ran and passed", so a reader of the rc alone never mistakes partial coverage for
  full. The acceptance run (§6) requires rc 4 of a self-test whose expected NOT RUN list is non-empty and rc 0 of
  one whose list is empty (§6 step 2 lists which is which); this repository requires rc 0 of every self-test.
  Cost: every caller that reads a self-test's rc (the mutation harness among them) must learn rc 4.
- **B — rc 0 only where the absence is declared.** The install carries a list of the parts it omits; an absent part
  not on the list is a failure. Cost: a second list to keep true, and rc 0 no longer means full coverage.

## 9. How the figures in this document were measured

- Edges: `exec_edges` from `scripts/check-shipping-sets.py`, applied to **code and to Markdown** (in Markdown it
  is `EXEC_RE`: a `python3 <path>`, `bash <path>`, … command), plus `read_tokens` on Markdown. A read of another
  file under `.agents/skills/` is followed; a read under `docs/` is a hand-off. This is what `closure_edges` does
  (`check-shipping-sets.py:945-958`). ⚠ Applying `exec_edges` to code only gives `skill-explain-topic` a closure of
  2 components, 1.0 h: the server comes in through the contract's commands (`explainer-delivery.md:166`, `:271`).
  Reaching one file of a component brings in the whole component.
- Hours: `next_project_hours` and `public_bar_hours` from `docs/marketplace/inventory.json`, summed.
- "After the cut" figures were computed by deleting the named edges from the measured graph. No cut was built.
- Re-derived for round 1 on a scratch copy (`git archive` of `4a45cadf`, with a copy of `check-shipping-sets.py`
  imported, never edited): every figure in §4 and §5 reproduces, and the code-only method gives 2 / 1.0 as stated.
- The measuring script was a scratch file and is not in the repository. The plan's first task makes this
  measurement a committed command, with the Markdown exec edge, so every target in §5 can be re-run by anyone.
  That command is done item 1's instrument; done item 2's is `--closure` (§6).
- `check-shipping-sets.py --closure docs/marketplace/shipping-sets.json` was CANNOT RUN (rc 2) in the worktree
  this was written in: `node_modules` is absent there. Treat it as NOT RUN.
