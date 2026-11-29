# Explain-plugin wave 1 — the explain pages, installable in the owner's next project

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

**Status: DRAFT, written 2026-11-29. NOT approved. Nothing here is implemented, and no plan exists.** This is a
Phase 1 artifact. It needs the owner's approval and answers to §8 before a plan is written.

## In plain words

The marketplace inventory ended with a decision: publish in seven waves, the explain pages first. Wave 1 is the
explain-topic skill and the page machinery under it. Today that skill cannot be installed alone, because the page
server names four page generators, and those drag in most of the suite. This spec says how to remove that
dependency, how to prove it is gone, and how to prove the result works in a second repository. It also says what
changed since the steering page was written: one of the four planned cuts is already done, and one no longer has
any effect as it was described.

## 1. Why this is a new spec and not a plan

The approved inventory spec (`2026-10-15-marketplace-inventory-design.md`) puts this work outside its scope:

- Its status line says the milestone's "deliverable is a *decision*, not a published plugin".
- §10 lists as out of scope: "fixing any coupling". Every cut below fixes a coupling.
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

1. The measured closure of `skill-explain-topic` is exactly the wave-1 set (§3).
2. A gate in this repository fails when a wave-1 file gains a load of a file outside the set.
3. The staged copy passes the acceptance run of §6.
4. `docs/marketplace/spend-log.md` holds the measured time (§7), and waves 2–7 are re-priced from it.

Nothing is published. Creating the published repository stays Human step H6.

## 3. Scope

**The wave-1 set: 8 components.** The steering page listed 10. Two of them (`skill-explain-diff`,
`skill-explain-findings`) were removed from the repository on 2026-11-23, after the page was written.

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
Every figure is graded `argued` in `docs/marketplace/inventory.json`. Nothing was run to price them.

**Out of scope:** waves 2–7; any public-bar work beyond the one row above (suite defects S1, S2 and S3 are not
fixed here); the published repository, its `LICENSE`, tag and `CHANGELOG` (H6); the recall and CI packages.

## 4. What moved since the steering page

The page was measured at commit `dcfd44cb`. These figures were re-measured on 2026-11-29 at `2f5cb23a`, the way
§9 describes. Hours are sums of the argued inventory figures over each measured closure.

| What | Steering page | Measured now |
|---|---|---|
| `skill-explain-topic` closure, no cuts | 23 components, 16.75 h | 22 components, 15.75 h |
| The server's page table (`REGENERABLE`) | 5 generators | 4 generators (the dashboard page was retired) |
| Cut B (`contrast_ratio`) | to do | **already done** (`brief-compose.py` asks `page_chrome.contrast_ratio`) |
| Cut C, dashboard half | to do | **already gone** (the goal tree no longer loads the dashboard generator) |
| Cut C, backlog half | goal tree 9.75 h → 5.25 h | **no effect alone**: 13 components, 9.25 h before and after |

Why cut C's backlog half has no effect: `goal-tree.py` also loads `check-features.py`, and that file imports
`gen-backlog-page.py` directly. Removing both edges gives 11 components and 6.75 h.

## 5. The cuts

A cut removes no feature. It turns "must be installed" into "used when installed". In this repository, where
everything is installed, every cut must change nothing a reader can see.

**The measure does not accept an existence check.** `scripts/check-shipping-sets.py` states the rule "NO LOAD IS
OPTIONAL": a load under `if P.is_file():` is a plain edge. Its `name_tables` reads any dict of bare script names
as edges. Measured on 2026-11-29: a table filtered by "does the file exist" still yields every edge. So the
steering page's description of cut A (filter the table to the scripts on disk) would not move the measured
closure. §8 Q1 asks the owner which way to resolve that.

| Cut | Edges today | Target, re-measured after the cut | In wave 1? |
|---|---|---|---|
| **A** | `explainer-serve.py` → `gen-backlog-page.py`, `gen-goals-page.py`, `gen-features-page.py`, `goal-tree.py` (the `REGENERABLE` table) and → `regen-pages.py` (`REGEN_RUNNER`, loaded by path and run) | `skill-explain-topic`: 22 → **8 components, 15.75 → 4.25 h**. `explainer-serve`: 20 → 6 components, 14.75 → 3.25 h | yes |
| **B** | none | `brief-compose` stays at **3 components, 1.5 h** (it is there now) | done; kept as a guarded target |
| **C** | `goal-tree.py` → `gen-backlog-page.py`, and `check-features.py` → `gen-backlog-page.py` | with both: `goal-tree` 13 → 11 components, 9.25 → 6.75 h. With the first alone: no change | §8 Q2 |
| **D** | `gen-features-page.py` → `.claude/hooks/regen-features-page.sh` (its self-test runs the hook) | `gen-features-page`: 20 → **9 components, 14.75 → 6.25 h**, with or without cut A | yes |

**What each cut must keep true:**

- **A.** A Refresh press for a page whose generator is not installed gets an answer that says "not installed" and
  names the page. It is never a crash and never a silent success. The request still names a key and nothing else:
  no path, argument or command from the request reaches the command line. With all four generators installed,
  the set of rebuildable pages and every response is what it is today.
- **A, self-test.** `explainer-serve.py --self-test` passes in a tree that holds only the wave-1 set. A case that
  needs an absent generator is reported as not run, by name, with a count. In this repository that count is 0, so
  a case can never be skipped here.
- **D.** `gen-features-page.py --self-test` passes where the hook is absent, and reports those cases as not run,
  by name. Where the hook is present, the three cases that run it still run and still fail on a broken hook.

**FAILS IF** (each is a case that is red before the cut and green after, with a mutation the case kills):

- A: the measured closure of `skill-explain-topic` holds any component outside §3's eight.
- A: in a tree with a generator removed, a Refresh press for its page crashes, hangs, or answers as if it ran.
- A: in this repository the rebuildable set differs from the four pages, or the self-test reports a skipped case.
- B: `brief-compose`'s measured closure holds a component other than itself, `page-chrome` and `fixture-git`.
- D: `gen-features-page`'s measured closure holds `hook-regen-features-page`, or its self-test passes with a
  present hook that is broken.

## 6. Staging, and the acceptance run

**The gate (done item 2).** The wave-1 set is declared so that `check-shipping-sets.py --closure` reads it as its
own shipping set and reports a gap when one of its files loads a file outside it. The form of that declaration is
§8 Q3. **FAILS IF** a load of `goal-tree.py` added to `explainer-serve.py` leaves that command at rc 0.

**The acceptance run (done item 3).** The inventory argues that S1, S2 and S3 "do not bite" at the next-project
bar, because there the install directory is the project. That claim was never run in a second repository. Wave 1
runs it:

1. Copy the wave-1 files, at their repository paths, into a fresh `git init` repository inside an isolated world
   (`scripts/mkt_isolate.py`), never the owner's home and never port 7391 while the owner's server holds it.
2. In that repository: every wave-1 script's `--self-test` exits 0; `brief-compose.py` composes a page from a
   fragment; `explainer-serve.py` serves it; the served page carries the Ask tray; the skill's delivery steps, run
   as written from the repository root, resolve every file they name.
3. What the world's `~/explainers` holds at the start is §8 Q4, because S2 depends on it.

**FAILS IF** any step exits non-zero, the page is served without a tray, or a step reads a file outside the
copied set and the world. A run that cannot start (no isolated world, no free port) is CANNOT RUN, never a pass.

## 7. The calibration record

The steering page priced wave 1 and did not price the cuts. So two things are recorded in
`docs/marketplace/spend-log.md`, one row each, with clock times taken from `date`:

- **The cuts** (A, D, and C if §8 Q2 keeps it): start, end, agent runs, review rounds. There is no argued figure
  to compare with. This row is the first measurement of a cut's cost.
- **Wave 1 as a whole**, from the first build dispatch to the acceptance run passing: the same columns, beside
  the argued 4.75 h.

Waves 2–7 are then re-priced by the ratio of measured to argued, and the steering page's table is re-issued with a
`measured` grade for wave 1 only. The unit is §8 Q5. **FAILS IF** wave 2's plan is written while either row is
absent, or a row's times are not clock times.

## 8. Open questions for the owner

**Q1. How does a cut become visible to the closure measure?** *(structural)*
- **A — the name leaves the wave-1 file (recommended).** `explainer-serve.py` names no generator. The page table
  becomes a data file that ships with the generators' side (wave 6, with `regen-pages.py`), and the server reads
  it when it is there. The gate's rule stays as it is, and the gate itself proves the cut. Cost: the server's
  allow-list is no longer a literal in its own source, so its security argument is restated and re-tested.
- **B — the edge stays, and is declared optional.** The table is filtered by what is on disk, and
  `components.json` gains a list of optional edges, each with a reason. Smaller change to the server. Cost: it
  reverses "NO LOAD IS OPTIONAL", a rule a review settled, and adds a list where a real dependency can hide later.
- The recommendation is argued from reading the code. Neither option has been built.

**Q2. Cut C no longer does what the steering page said. What happens to it?** *(changes the H4 answer)*
- **A — move it to wave 4's spec (recommended).** It does not touch wave 1's closure, it now needs two edges cut,
  and the second (`check-features.py` importing the backlog parser) is a design question of its own. Wave 1's
  calibration then rests on cuts A and D.
- **B — keep it in wave 1**, widened to both edges, target 11 components and 6.75 h for `goal-tree`.

**Q3. How is the wave-1 set declared?**
- **A — its own package, `explain`, in `components.json` and `shipping-sets.json` (recommended).** The existing
  closure gate then fails on any new edge out of the set, with no new checker.
- **B — a marked subset of the `comprehensibility` package**, with a new mode that measures a subset.

**Q4. What does the acceptance world's `~/explainers` hold at the start?**
- **A — one existing page that has a tray (recommended).** That stands for the owner's machine, which is what the
  next-project bar means. The run records that S2 (no page to copy a tray from) was not exercised.
- **B — nothing.** Then S2 bites, and its fix (8 h, argued, public bar) becomes wave-1 work.

**Q5. What unit does the calibration use?** The inventory's hours are argued person-hours. An agent run is not
one. Recommended: record agent wall-clock time and the count of runs and rounds, and also the owner's own minutes
when the owner reports them. Re-price from agent wall-clock, and label the ratio as that.

## 9. How the figures in this document were measured

- Edges: `exec_edges` (code) and `read_tokens` (Markdown) from `scripts/check-shipping-sets.py`, at `2f5cb23a`.
  A read of another file under `.agents/skills/` is followed; a read under `docs/` is a hand-off, as in
  `closure_edges`. Reaching one file of a component brings in the whole component.
- Hours: `next_project_hours` and `public_bar_hours` from `docs/marketplace/inventory.json`, summed.
- "After the cut" figures were computed by deleting the named edges from the measured graph. No cut was built.
- The measuring script was a scratch file and is not in the repository. The plan's first task makes this
  measurement a committed command, so every target in §5 can be re-run by anyone.
- `check-shipping-sets.py --closure docs/marketplace/shipping-sets.json` was CANNOT RUN (rc 2) in the worktree
  this was written in: `node_modules` is absent there. Treat it as NOT RUN.
