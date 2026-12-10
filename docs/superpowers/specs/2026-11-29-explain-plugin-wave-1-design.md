# Explain-plugin wave 1 — the explain pages, installable in the owner's next project

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

**Status:** ✅ shipped — APPROVED by the owner 2026-11-29 21:10, on the walkthrough page (21:05–21:10 PST), with the answers recorded
in §8: Q1-A1, Q2-A, Q3-A, Q4-A, Q7-A, Q8-A. Written 2026-11-29; review rounds 1, 2 and 3 folded the same day.
⟳ 2026-12-09: wave 1 is implemented and merged (pull requests #666, #668, #670, #671, #673, #674, #676). Round 3 redesigned §5 and measured its targets on a scratch prototype (§9).
This is a Phase 1 artifact. The plan is `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md`.
⚠ The answer to §8 Q2 changes the owner's H4 answer: cut C leaves wave 1 (noted in §1, §7 and §8 Q2).
Dispositions: `docs/reviews/coordinator/explain-wave1-spec-r1-coordinator.md`,
`explain-wave1-spec-r2-coordinator.md` and `explain-wave1-spec-r3-coordinator.md` in the same directory.

## In plain words

The marketplace inventory ended with a decision: publish in seven waves, the explain pages first. Wave 1 is the
explain-topic skill and the page machinery under it. Today that skill cannot be installed alone, because the page
server loads four page generators and the page-rebuild runner, and those drag in most of the suite. This spec says
how to remove that dependency, how to prove it is gone, and how to prove the result works in a second repository.
It also says what changed since the steering page was written: one of the four planned cuts is already done, one
no longer has any effect as it was described, and one is bigger than described, because the server needs the
rebuild runner to serve any page at all, not only to rebuild one. The remaining cuts turned out to be one design
question (§8 Q1): the server should not name the optional parts at all; they should register themselves. That
design was built on a scratch copy and measured, so §5's targets are measurements of a prototype, not estimates.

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
⟳ **2026-11-29: §8 Q2 was decided A, which changes that H4 answer.** H4 made cuts A–D wave-1 work; cut C now moves
to wave 4's spec. Cut B was already done (§4), so wave 1's cuts are A and D.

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

**The wave-1 set: 8 components**, as decided 2026-11-29 (§8): Q1-A1 and Q7-A add no file; Q4-A adds the bootstrap
if the plan ships one, as a named component the plan prices. The sentence as it stood before the answers, kept
for the record: pending three answers that may add files: §8 Q4-A (the bootstrap), §8 Q1-A2 or Q1-C
(the serve copy's file, or the runner) and §8 Q7-B (seeded pages). Each added file joins as a named component in `components.json`, so done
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
components only. The cuts, and any work §8 Q1, Q4, Q7 and Q8 add, are not in it. A component that an answer adds brings its own
argued figure, so the price follows the set (§7).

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
wave-1 set needs (the serve copy), it is not a cut but a move, and §8 Q1 decides where it moves to.

**The measure does not accept an existence check, and it reads names.** `scripts/check-shipping-sets.py` states the
rule "NO LOAD IS OPTIONAL": a load under `if P.is_file():` is a plain edge. Its `name_tables` (`:644-656`) reads as
edges every name in a literal dict, list, tuple or set whose values are **all** bare script names, and its loaders
read every path a file hands to an interpreter. So an edge is gone only when **the name is gone from the file's
text**. Three of this document's earlier targets failed on exactly that: the `REGENERABLE` table
(`explainer-serve.py:254-260`), the runner's name (`REGEN_RUNNER`, `:191`, used for the Refresh argv at `:2491` as
well as the load at `:1753`), and the hook's path in `gen-features-page.py` (`:1671`, already under an existence
guard at `:1676`). The measure reads `.py`, `.sh` and `.md` only, so a name in a JSON data file is not an edge.

**One design, three applications (round 3).** Rounds 1 and 2 treated the page table, the runner and the hook as
three cuts with three mechanisms. They are one question: *when a file uses something only if it is installed,
where does that thing's name live?* §8 Q1 asks it once. The recommended answer is **registration**: the name
lives on the side that owns the optional thing, and the file that uses it names nothing.

| Where the name is today | Where it goes | Why that side |
|---|---|---|
| The page table (`REGENERABLE`, `PAGE_SOURCES`, `REGEN_TIMEOUTS`) is a literal in `explainer-serve.py` | A literal in `regen-pages.py`, the runner, which ships with the generators (wave 6) | It stays a dict of literals in source, so the security argument and the measure both still see it, on the side that owns the generators |
| The runner's name is a literal in `explainer-serve.py` | One registration file beside the server, `scripts/explainer-pages.json`, holding `{"runner": "regen-pages.py"}`, shipped in the `regen-pages` component | The server reads it when it is there. Absent, no page is rebuildable |
| The serve copy's code lives in `regen-pages.py`, loaded by the server on every page GET | Into the wave-1 set (§8 Q1 says where) | It is a feature the set needs, so it moves, and the runner uses it from there |
| The four cases that run the hook live in `gen-features-page.py`'s self-test | A script shipped in the `hook-regen-features-page` component | The hook's cases ship with the hook. An absent hook stays a failing case, in the suite that owns it |

**The targets are measured on a prototype at `20e8de5b`; the prototype is not the implementation.** The design
above was built on a scratch copy (§9), and the closure was measured on the edited files with no edge deleted by
hand. The earlier drafts' targets were computed by deleting edges from a simulated graph; they are shown beside
the measured ones because two of them could not be reached by the mechanism the draft described.

| Component | Today, measured | Prototype, measured | Earlier draft, simulated |
|---|---|---|---|
| `skill-explain-topic` | 22 components, 15.75 h | **8 components, 4.25 h** | 8 / 4.25 h, by a move that kept the runner's name (round 3 M1: not reachable that way) |
| `explainer-serve` | 20, 14.75 h | **6, 3.25 h** | 6 / 3.25 h, same caveat |
| `gen-features-page` | 20, 14.75 h | **9, 6.25 h** | 9 / 6.25 h, by a NOT RUN that kept the hook's path (round 3 M2: not reachable that way) |
| `regen-pages` | 20, 14.75 h | 19, 14.25 h | not stated |
| `brief-compose` (cut B, done) | 3, 1.5 h | 3, 1.5 h | 3 / 1.5 h |
| `goal-tree` (cut C, §8 Q2) | 13, 9.25 h | 13, 9.25 h (not touched) | 11 / 6.75 h with both edges cut |

The server's measured edges on the prototype are `ask_answerer.py`, `fixture_git.py`, `page_chrome.py` and
`page_markup.py`, and nothing else. Hours are sums of the argued inventory figures over each closure; the cost of
making the cuts is not in them (§7 measures it).

**The true target for done item 1** is **8 components, 4.25 h**, under §8 Q1-A with the serve copy moved into the
server. Other answers to Q1 change it, and each is priced there.

**What the prototype showed, and what it did not.** Each line was run; the commands are in §9.

- Shown: in the full tree (registration present) `explainer-serve.py --self-test` passes 343 of 343,
  `regen-pages.py --self-test` 123 of 123 (123 before), `gen-features-page.py --self-test` 62 of 62 (66 before), and
  the new hook script 4 of 4. The four cases moved; none was dropped.
- Shown: with the hook removed, the generator's self-test still passes 62 of 62, rc 0, and the hook script fails
  0 of 4, rc 1. Today the same removal fails the generator's self-test 62 of 66, rc 1. The red control is kept.
- Shown: in a tree holding only the wave-1 files, the server starts (rc 0) and `GET /` returns 200.
- Shown: the three Refresh states of "What each cut must keep true" below.
- Shown: a registration that names a file which does not declare itself a runner, or a runner that is absent,
  refuses the start with rc 2 and a `FAIL:` line.
- **NOT shown: `explainer-serve.py --self-test` in a wave-1-only tree.** On the prototype it crashes (rc 1,
  `IndexError` at the first case that reads the page table, `_page = sorted(REGENERABLE)[0]`). 30 lines of the
  suite's body read the tables. The suite must supply its own fixture registration; the prototype did not build
  that, so the line below that requires it is a requirement, not an observation.
- **NOT shown: `--stop` and `--status` under a bad registration.** The prototype refuses them too (rc 2). That is a
  defect of the prototype the implementation must not copy: a server that is running must still be stoppable.
- Not done on the prototype: the mutation manifests (9 lines in `scripts/mutations/explainer-serve.json` and
  `regen-pages.json` name what moved), `docs/marketplace/shipping-sets.json`, and any documentation.
- A cost the prototype exposed: with the serve copy's code inside the server, the two suite guards that today sit
  in two files on purpose (`_suite_owns` in the server, `_inside_suite_tmp` in the runner, so that a mutant of one
  leaves the other standing) end up in one file under one `_IN_SUITE` flag. §8 Q1 offers a library file as the
  alternative for that reason. The prototype moved 16 definitions and 13 constants, 212 lines.
- A property the prototype exposed: with a registration present, the server loads the runner and the runner
  loads the server. It worked in every run above. The measure records one edge, `regen-pages.py` →
  `explainer-serve.py`, which is the direction wave 6 depending on wave 1 needs.

**What each cut must keep true:**

- **Refresh, three states.** The request names a key and nothing else: no path, argument or command from the
  request reaches the command line.
  1. *No registration* (a wave-1-only install): no page is rebuildable. `POST /regenerate` answers **400**, and
     the body says that no page runner is registered.
  2. *Registration and runner present, the page's generator absent*: **404**, first line
     `not installed: goals — NOT REBUILT.`, and the runner is not started.
  3. *Everything present* (this repository): the set of rebuildable pages and every response is what it is today.
- **Registration WIDENS the server's allow-list, under a trust rule** (round 4, Codex). Today the runner and the
  four page keys are literals in the server (`REGEN_RUNNER`, `REGENERABLE` in `explainer-serve.py`); under
  registration any marked script in `scripts/` can be selected and can bring its own keys. The file must be exactly `{"runner": "<bare script name>.py"}`; the name
  must resolve to a file in the server's own `scripts/` directory; that file must declare itself a page runner
  (a marker in its own source) and carry a page table whose values are bare script names. Anything else refuses
  the start and says why. Whoever can edit `scripts/` can still add a runner, the same trust as editing the server
  today. The per-generator marker of round 2 is dropped: the table is a source literal again, so it needs none.
- **Serve copy.** A page GET in a wave-1-only tree is answered, and in this repository pages are still served from
  the serve copy exactly as today.
- **Server self-test.** `explainer-serve.py --self-test` runs every case in a tree that holds only the wave-1 set,
  using a fixture registration it writes itself. No case is NOT RUN for an absent generator. The assertion that
  the real table is the four live pages belongs to the runner's suite (`regen-pages.py:1045` already makes it).
- **The hook's cases.** They run wherever the hook is installed and fail on a broken or absent hook. The
  generator's self-test does not mention the hook.

**FAILS IF.** Two kinds of case, and the plan must not confuse them. Each line marked *observed* names an outcome
that occurred on the prototype or on today's tree; the two marked *not shown* are requirements the plan must show.

- **Red before, green after** (the cut changes what the case observes; it must be shown red on today's code):
  - The closure command (done item 1's instrument, §9), given `skill-explain-topic` and the declared set, does not
    exit 0 with its component list equal to §3's set (as §8 Q1, Q4 and Q7 leave it). It exits 0 only on equality,
    and 1 with a line naming each component outside the set otherwise. *Observed:* 22 components today, so 14 such
    lines; 8 on the prototype.
  - In a wave-1-only tree, `GET /` does not return 200 with the page list. *Observed:* 200 on the prototype; today
    the same tree's server starts and the request gets no HTTP response at all.
  - In a wave-1-only tree, `POST /regenerate` with `{"page": "goals"}` does not return **400** with a body that
    contains `no page runner is registered`. *Observed* on the prototype; today the same request returns 500
    (`gen-goals-page.py exited 2. NOT REBUILT.`).
  - In a tree that holds the registration and the runner and lacks `gen-goals-page.py`, the same request does not
    return **404** with a body whose first line is exactly `not installed: goals — NOT REBUILT.` (a crash, a hang
    past the request bound, a 200, a 400 or a 500 all fail it), or the runner is started. *Observed* 404 on the
    prototype; in the same tree a key the table lacks returned the 400 that names the four pages.
  - With a registration naming a script that does not declare itself a runner, or a runner that is absent, the
    server's start does not exit **2** with a line beginning `FAIL:` that names the registration file. *Observed*
    on the prototype for both.
  - With either bad registration, `--stop` does not stop a running server. *Not shown:* the prototype refuses here.
  - In a wave-1-only tree, `explainer-serve.py --self-test` does not exit 0 with every case run. *Not shown:* the
    prototype crashes here.
  - The closure command, given `gen-features-page` and the 9-component target, does not exit 0, or lists
    `hook-regen-features-page`. *Observed:* 20 components today; 9 on the prototype.
  - With the hook removed, `gen-features-page.py --self-test` does not exit 0. *Observed:* rc 1 today (62 of 66);
    rc 0 on the prototype (62 of 62).
- **Regression guards** (true today; each must kill a named mutation, which is how it is shown able to fail):
  - With the hook removed, the hook's own script does not exit 1 with all four cases failing. *Observed* on the
    prototype (0 of 4, rc 1). Mutation: make the presence case pass when the file is absent.
  - With the hook present and broken, the hook's script passes. Mutation: a hook that exits 0 without running.
  - In this repository the runner's table differs from the four live pages (`regen-pages.py:1045`).
  - A `/regenerate` request whose `page` is not a table key (a path among them) reaches the runner instead of the
    400 that names the legal set (`explainer-serve.py:2465-2470`). Mutation: pass the request's `page` through
    unchecked.
  - A `/regenerate` request with a valid key and extra fields starts the runner with any argv other than exactly
    `[python, <the registered runner>, --page, <key>]`. Extra fields are ignored, not refused, today (`:2465` reads
    `payload.get("page")` only, `:2491` builds the argv); the guard keeps that true. Mutation: append a field of the
    body to the argv.
  - B: the closure command run on `brief-compose` does not exit 0 with exactly itself, `page-chrome` and
    `fixture-git`. Mutation: a load of `gen-backlog-page.py` added to `brief-compose.py`, which must turn it rc 1.

## 6. Staging, and the acceptance run

**The gate (done item 2).** The wave-1 set is declared so that `check-shipping-sets.py --closure` reads it as its
own shipping set and reports a gap when one of its files loads a file outside it. The form of that declaration is
§8 Q3, **and the gate exists only once Q3 is answered**: today's `--closure` walks the whole `comprehensibility`
package, which carries `goal-tree.py` and the generators, so no load inside that package can produce a gap. The
line the gate reads is the **closure-mode** gap line, `closure_gaps` at `check-shipping-sets.py:1007`, prefixed with
the set's name at `:1295` (round 2 cited the `--map` line at `:885`, which `--closure` does not print for this).
Under Q3-A the new subset mode prints it; under Q3-B the existing mode prints it with the package name `explain`.

**FAILS IF**, over the wave-1 subset:
- after the cuts, the command does not exit **0** with the line `0 gaps`. This is red before and green after:
  *observed* by calling the checker's own `closure` and `closure_gaps` on the wave-1 files (§9), today's tree gives
  5 gap lines (the four generators and `regen-pages.py`) and the prototype gives none;
- after a load of `scripts/goal-tree.py` is added to `explainer-serve.py`, it does not exit **1** with the line
  `<wave-1 set name>: gap: scripts/goal-tree.py — the package's own text reaches it, and its declaration omits it`
  and the count `1 gaps`. *Observed* on the prototype by the same two functions; the rc and the name prefix are
  `closure_main`'s (`:1295`, `:1309-1310`), which was not run, as below. The plan must not exempt this mutation.

rc 2 is CANNOT RUN (the command returns it for missing inputs, and `--closure` also runs the decision-5 quote
checks, which need `node_modules`): treat it as NOT RUN, never as the gate firing. An rc 1 whose only lines are not
that `gap:` line is a failure of the gate, not a pass.

**The acceptance run (done item 3).** The inventory argues that S1, S2 and S3 "do not bite" at the next-project
bar, because there the install directory is the project. That claim was never run in a second repository. Wave 1
runs it:

1. Copy the wave-1 files, at their repository paths, into a fresh `git init` repository inside an isolated world
   (`scripts/mkt_isolate.py`), never the owner's home and never port 7391 while the owner's server holds it.
   `~/explainers` in that world is built as §8 Q4 answers.
2. In that repository: every wave-1 script's `--self-test` prints exactly its expected `NOT RUN:` lines and exits
   with the rc §8 Q8 assigns to that count. The expected lists: `page_chrome.py`, `page_markup.py`, `fixture_git.py`
   — **none**, so their rc is 0 and any `NOT RUN:` line fails the run; `explainer-serve.py` — its real-page cases if §8 Q7 answers A, and under §8 Q1-A
   none for an absent generator (those cases use a fixture registration); `ask_answerer.py` and `brief-compose.py` — their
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
network access, Python start-up, or the OS user's keychain: the world runs as the author's OS user, so a program that asks the
keychain directly is answered as the author (`mkt_isolate.py:56-62`, the four `ALWAYS` lines). So "reads no file
outside the copied set and the world" is a claim about **Python reads only**, and nothing here shows the run is
independent of the author's credentials. Two further checks narrow the rest: no
environment variable in the world names this repository's path, and a scan of the copied set finds no absolute
path into this repository. The record prints the `ALWAYS` lines with the result, so a pass is never read as
covering what the capture cannot see.

**FAILS IF** any step's rc is not the one stated above; the page is served without `id="qbox"`; the capture records
a Python read outside the copied set and the world; or either narrowing check finds this repository's path. A run
that cannot start (no isolated world, no free port) is CANNOT RUN, never a pass.

## 7. The calibration record

The steering page priced wave 1 and did not price the cuts. So two rows are recorded in
`docs/marketplace/spend-log.md`, with clock times taken from `date`:

- **The cuts** (A and D. ⟳ §8 Q2 was decided A on 2026-11-29: cut C moved to wave 4, which changes H4's "cuts A–D
  are wave-1 work"; the line read "A, D, and C if §8 Q2 keeps it"): start and end of each agent run, the summed run time, the number
  of runs and review rounds. There is no argued figure to compare with. This row is the first measurement of a
  cut's cost.
- **Wave 1's component work**, from the first build dispatch to the acceptance run passing, **excluding** the cut
  runs (they are the other row): the same columns, beside **the argued price of the set as §8's answers leave it**. That is 4.75 h for the 8
  components of §3; each component an answer adds (§8 Q1-A2 or Q1-C, Q4-A, Q7-B) adds its own argued figure, priced
  by the plan before the work starts, and the row records the sum it was compared with.

**The unit** is the inventory's own: agent-implemented work including review to convergence. It is measured as the
**sum of agent-run durations** (each run's start to its final report), not elapsed time between the first dispatch
and the last, so that parallel runs are each counted and a wait between runs (an owner reply, a CI queue) is not.
Elapsed time is recorded beside it, labelled, and is not used for re-pricing. The owner's own minutes are recorded
when the owner reports them, and are not mixed into the ratio.

**Re-pricing follows H4**: "re-priced after waves 1–2". Wave 1's ratio (component row / that argued price) is recorded, and the
steering page's table gains a `measured` grade for wave 1's own cost only. Waves 3–7 are re-priced from waves 1 and
2 together; each re-priced figure stays `argued`, labelled as calibrated by that ratio.

**FAILS IF** wave 2's plan is written while either wave-1 row is absent; the component row does not state the
argued price it was divided by and the components that price covers; wave 3's plan is written before the
re-pricing from waves 1 and 2; a row's times are not clock times; or a row's summed run time cannot be re-derived
from its listed runs.

## 8. The questions put to the owner — all DECIDED 2026-11-29

Every question below was answered by the owner on 2026-11-29 (21:05–21:10 PST, on the walkthrough page), the
recommended option each time, and the spec was approved with these answers. Each question keeps its alternatives
for the record; the line beginning **DECIDED** under its heading is the answer.

| Question | Decided |
|---|---|
| Q1 | **A1** — registration, with the serve copy's code in `explainer-serve.py` |
| Q2 | **A** — cut C moves to wave 4's spec. **This changes the owner's H4 answer** |
| Q3 | **A** — a marked subset of `comprehensibility`, with a new `--closure` subset mode |
| Q4 | **A** — `~/explainers` is per project |
| Q7 | **A** — the self-tests build their own fixtures |
| Q8 | **A** — a distinct rc (4) for NOT RUN |

**Q1. When a wave-1 file uses something only if it is installed, where does that thing's name live?**
**DECIDED 2026-11-29: A, and within it A1** — registration, with the serve copy's code in `explainer-serve.py`. Not chosen: A2, A3, B, C and the hook-only alternative, kept below for the record.
*(structural; round 3 merged the old Q1, Q6 and cut D's mechanism into this one question)*
The closure measure reads names (§5), so this one answer decides the page table, the runner, the serve copy and
the hook's cases together.
- **A — registration: the name lives on the side that owns the optional thing (recommended).** As §5's first table:
  the page table becomes the runner's literal; the server learns the runner from `scripts/explainer-pages.json`,
  shipped with the runner; the hook's four cases ship with the hook. Measured on the prototype: `skill-explain-topic`
  8 components, 4.25 h; `gen-features-page` 9 components, 6.25 h. The gate's rule stays as it is, and the gate
  itself proves the cut. Cost: a new trust rule for the registration file, built and tested (§5); the server's
  self-test needs a fixture registration, which the prototype did not build; mutation anchors move in two
  manifests; and the hook's cases get a new script, with its own self-test and manifest.
  A needs one further choice, **where the serve copy's code goes**:
  - **A1 — into `explainer-serve.py` (recommended; this is what the prototype built).** The runner uses it from
    there; it already loads the server (`regen-pages.py:569`). 8 components, 4.25 h. Cost: larger than round 2
    said. The serve copy needs the git helpers, the tree lock and the suite guard too: 16 definitions and 13
    constants, 212 lines, none of which exist in the server today. And the two suite guards, kept in two files on
    purpose, end up in one.
  - **A2 — into a new library file** (for example `scripts/serve_copy.py`), a ninth component of the set, loaded by
    the server and by the runner. Keeps the two suite guards in two files. Cost: a new component, unpriced and
    **not prototyped**, so its closure is not measured; done item 1 then measures 9 components.
  - **A3 — the serve copy is used only when a runner is registered.** A wave-1 install serves the working tree and
    labels every page as such. 8 components, 4.25 h by the same registration. Cost: **it removes a feature from an
    install** (backlog #627: tracked pages served from origin/master), which §5's first rule forbids, so choosing
    it is an exception to that rule; and two serving modes to test. Not prototyped.
- **B — the edges stay, and are declared optional.** The table is filtered by what is on disk, and
  `components.json` gains a list of optional edges, each with a reason. Smallest change to the code. Cost: it
  reverses "NO LOAD IS OPTIONAL", a rule a review settled, for five edges of the server and one of
  `gen-features-page.py`, and adds a list where a real dependency can hide later. Not prototyped.
- **C — ship the runner.** `regen-pages` joins the set and its own loads are cut instead. Measured on today's
  graph by deleting edges, so simulated: **18 components, 12.75 h** with the server's table and the runner's three
  generator edges cut; **9 components, 5.25 h** only if the runner's self-test load of `session-state.py`
  (`regen-pages.py:1586-1589`) is cut as well. Round 2 gave 9 and "about 5.25 h" without that second cut, which
  was wrong. Cost: a larger set, and two more names to remove from the runner by one of the mechanisms above.
- If the owner picks A and prefers the hook's cases to stay in the generator's suite, the alternative for the hook
  alone is the round-2 design: the cases report NOT RUN where the hook is absent, under §8 Q8. Cost: it reverses a
  deliberate red control ("a tree staged without .claude/hooks is a RED CONTROL", `gen-features-page.py:1671-1679`),
  there are four such cases and not three (the presence case at `:1672-1673` is one), and the hook's path must
  still leave the generator's text or the closure does not move.

**Q2. Cut C no longer does what the steering page said. What happens to it?** *(A and C change the H4 answer)*
**DECIDED 2026-11-29: A** — cut C moves to wave 4's spec. This changes the H4 answer ("cuts A–D are wave-1 work"): wave 1's cuts are A and D, and its calibration rests on them. Not chosen: B, C.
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
**DECIDED 2026-11-29: A** — a marked subset of the `comprehensibility` package, plus a new `--closure` mode that measures a subset's own closure. Not chosen: B.
The gate of done item 2 depends on this answer: which mode prints the gap line, and under which set name (§6).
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
**DECIDED 2026-11-29: A** — per project. Not chosen: B.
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

**Q6.** *Merged into Q1 in round 3.* It asked what wave 1 does with the server's load of `regen-pages.py` for the serve copy. That is
the same question as Q1 (where the name of an only-if-installed part lives), and its three options are now Q1's
A1, A3 and C. Its option A could not reach its target as described: the Refresh argv names the runner too.

**Q7. Self-tests that read this repository's `docs/explainers/`.** Three cannot pass in a fresh repository:
**DECIDED 2026-11-29: A** — the self-tests build their own fixtures. Not chosen: B.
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
**DECIDED 2026-11-29: A** — a distinct rc, 4, for "every case that ran passed; N cases NOT RUN, named". Not chosen: B.
*(the owner's standing rule: "Cannot run" is a FAILURE, never a pass)*
Under §8 Q1-A no cut needs this any more; it is still needed by §8 Q7-A (real-page cases in a fresh repository).
- **A — a distinct rc (recommended).** For example rc 4: "every case that ran passed; N cases NOT RUN, named".
  rc 0 keeps meaning "every case ran and passed", so a reader of the rc alone never mistakes partial coverage for
  full. The acceptance run (§6) requires rc 4 of a self-test whose expected NOT RUN list is non-empty and rc 0 of
  one whose list is empty (§6 step 2 lists which is which); this repository requires rc 0 of every self-test.
  Cost: every caller that reads a self-test's rc (the mutation harness among them) must learn rc 4.
- **B — rc 0 only where the absence is declared.** The install carries a list of the parts it omits; an absent part
  not on the list is a failure. Cost: a second list to keep true, and **it amends the standing rule quoted above**: rc 0 would then be returned by a
  run in which named cases did not run, which that rule calls a failure. Choosing B is choosing to change the rule.

## 9. How the figures in this document were measured

- Edges: `exec_edges` from `scripts/check-shipping-sets.py`, applied to **code and to Markdown** (in Markdown it
  is `EXEC_RE`: a `python3 <path>`, `bash <path>`, … command), plus `read_tokens` on Markdown. A read of another
  file under `.agents/skills/` is followed; a read under `docs/` is a hand-off. This is what `closure_edges` does
  (`check-shipping-sets.py:945-958`). ⚠ Applying `exec_edges` to code only gives `skill-explain-topic` a closure of
  2 components, 1.0 h: the server comes in through the contract's commands (`explainer-delivery.md:166`, `:271`).
  Reaching one file of a component brings in the whole component.
- Hours: `next_project_hours` and `public_bar_hours` from `docs/marketplace/inventory.json`, summed.
- Rounds 1 and 2 computed "after the cut" figures by deleting the named edges from the measured graph. Round 3
  replaced that for §5's targets with a prototype (below). The figures for §8 Q1-C and for cut C are still
  computed by deletion, and are labelled simulated where they appear.
- Re-derived for round 1 on a scratch copy (`git archive` of `4a45cadf`, with a copy of `check-shipping-sets.py`
  imported, never edited): every figure in §4 and §5 reproduces, and the code-only method gives 2 / 1.0 as stated.
- The measuring script was a scratch file and is not in the repository. The plan's first task makes this
  measurement a committed command, with the Markdown exec edge, so every target in §5 can be re-run by anyone.
  That command is done item 1's instrument; done item 2's is `--closure` (§6).
- `check-shipping-sets.py --closure docs/marketplace/shipping-sets.json` was CANNOT RUN (rc 2) in the worktree
  this was written in: `node_modules` is absent there. Treat it as NOT RUN.
- **The round-3 prototype** (scratch, outside the repository, not committed; measured at `20e8de5b`). To redo it:
  1. `git archive 20e8de5b` into two fresh directories, `base` and `proto`; `git init` and commit each.
  2. In `proto`, by a script so the edit is repeatable: cut `REGENERABLE`, `PAGE_SOURCES`, `REGEN_TIMEOUTS`,
     `REGEN_RUNNER`, `_REGEN_MOD` and `_regen` out of `explainer-serve.py`; paste the three tables into
     `regen-pages.py` with a marker line `EXPLAINER_PAGE_RUNNER = True`, and make its `regenerable()` return its own
     table; add `register_pages()` to the server, which reads `scripts/explainer-pages.json`, applies §5's trust
     rule and fills three empty module-level tables; call it at start-up and at the top of the self-test; add the
     404 branch to `_regenerate`; move `CannotRun`, `_env`, `_git`, `_stop_git`, `_brief`, `lock_hint`, `main_of`,
     `_suite_may_write`, `fetch_master`, `_real_dir`, `tree_lock`, `_is_this_repository`, `serve_copy_path`,
     `move_serve_copy`, `_inside_suite_tmp`, `refresh_serve_copy` and the 13 constants they read from
     `regen-pages.py` into the server (text unchanged except `ROOT` → `REPO`), and bind them in `regen-pages.py`
     from the server module it loads; write `scripts/explainer-pages.json`; move the four hook cases
     (`gen-features-page.py:1671-1692`) into a new `scripts/check-regen-features-hook.py` and remove the hook's
     path from the generator's text; add the two new files to their components in `components.json`.
  3. Measure as the first bullet says, on `proto`, with no edge deleted. `check-shipping-sets.py --map` on `proto`
     exits 0 with `0 gaps`.
  4. Run the four self-tests in `proto` and in `base`; then remove the hook and run the generator's and the hook's.
  5. Build four trees holding only the wave-1 files (plus, in turn: nothing; the registration and the runner; a
     registration naming `brief-compose.py`; a registration with no runner). In each, with `HOME`,
     `EXPLAINER_SERVE_ROOT` and `EXPLAINER_SERVE_PORT` pointing inside the tree, start the server, `GET /`, `POST
     /regenerate` for `goals` and for an unknown key (with an `Origin` naming the same host), and `--stop`. Do the
     first tree from `base` as well, for the red side.
  6. For §6's gate: with the checker's `installed_path`, `materialize`, `closure` and `closure_gaps`, materialise
     the wave-1 files of `base`, of `proto`, and of `proto` with a load of `scripts/goal-tree.py` appended to the
     server; the results were 5 gaps, 0 gaps and 1 gap.
  The prototype is not the implementation: it has no fixture registration for the server's suite, refuses `--stop`
  under a bad registration, and leaves the mutation manifests and `shipping-sets.json` untouched (§5).
