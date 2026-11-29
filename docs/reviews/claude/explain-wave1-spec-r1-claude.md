Reviewed head: 4a45cadf622855d15bd62ba35f1b24572cd7b011

# Explain-plugin wave 1 spec — round 1, Claude adversarial half

Subject: `docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md` (DRAFT), branch `explain-wave1-plan`.
Mandate: refute. Every figure in §3, §4 and §5 was re-measured. They all reproduce (see *What I ran*), so
the findings below are about what the figures leave out, not about the arithmetic.

## Findings

### F1 — BLOCKER — §5 cut A, §5 "What each cut must keep true", §8 Q1: the server needs `regen-pages.py` to serve ANY page, not only for Refresh

`scripts/explainer-serve.py` loads `regen-pages.py` for the serve copy, and that load is on the path of
every page GET, not only the Refresh route:

- `scripts/explainer-serve.py:1748-1758` `_regen()`: `spec_from_file_location("_regen_pages_for_serve", SCRIPTS / REGEN_RUNNER)` then `exec_module`.
- `scripts/explainer-serve.py:2063-2077` `serve_state()`: `setup = source_setup(ROOT, _regen().serve_copy_path())`, unconditionally, before the main/preview mode is even known; the fetcher is `_regen().refresh_serve_copy(...)`.
- `serve_state()` is called by the request handlers at `:2322` (`/`, `/latest`), `:2345` and `:2379` (page GETs).
- `:3460` the self-test begins with `_regen()._IN_SUITE = True`, and `:2718` and `:2821` run the serve-copy cases through `_regen()`.

The spec counts the `regen-pages.py` edge in cut A, and the measured target (8 components, 4.25 h) is only
reached by deleting it: I measured cut A without that one edge as **20 components, 14.25 h** for
`skill-explain-topic` (the `_Loads` path edge survives). But everything else in the spec describes cut A
as the Refresh table only:
- "What each cut must keep true — A" talks only about a Refresh press;
- Q1-A moves only "the page table" to a data file. I built that on a copy (the `REGENERABLE` literal
  replaced by a JSON read): `exec_edges` still gives `scripts/regen-pages.py`, from `_regen()`;
- §5's "A cut removes no feature" is false for this edge. Serving tracked pages from origin/master
  (backlog #627, the serve copy) IS a feature, and its one mechanism lives in `regen-pages.py`
  ("never a second copy here", `:1749`).

**Failure scenario:** the plan builds Q1-A as written. The measure still reports `regen-pages` (wave 6)
in the closure, so done item 1 stays red. Or, if the edge is cut by deleting the file, the acceptance run's
first `GET /` raises `FileNotFoundError` from `exec_module` inside `serve_state()`, and every page is a 500.
And `explainer-serve.py --self-test` cannot run at all in a wave-1-only tree, so the A self-test bullet
("not run, by name, with a count") would have to skip most of the suite, not one case.
**A design fork is missing from §8:** does wave 1 (a) ship `regen-pages.py`, or the serve-copy half of it,
which changes the set and the price; (b) make the serve copy optional, with the working tree served
(labelled) when the mechanism is absent; or (c) move the serve-copy mechanism into the server? Each one
changes §3's set or §5's targets, so the spec cannot be approved without an answer.

### F2 — MAJOR — §6 acceptance run, §8 Q4: on the owner's machine `~/explainers` is a symlink into THIS repository

`.agents/skills/shared/explainer-delivery.md:58-60`: "`~/explainers/` **IS** `<repo>/docs/explainers/` — a symlink made
by `scripts/bootstrap-explainers.sh`". The page "is TRACKED and MUST BE COMMITTED". `explainer-serve.py:144-145`
roots the server at `Path.home()/"explainers"` unless `EXPLAINER_SERVE_ROOT` is set. `scripts/bootstrap-explainers.sh`
is not in the wave-1 set.

The bar is "my next project", meaning the owner's machine. There, a page composed in the next project goes
through the symlink into this repository's `docs/explainers/`. It is committed (or not) in the wrong
repository. It is served from this repository's serve copy, which follows *this* repository's origin/master.
Q4 asks only what pages `~/explainers` holds (for S2). It does not ask what `~/explainers` IS. Q4-A says the
world "stands for the owner's machine", but a world where `~/explainers` is a plain directory does not stand
for it.

**Failure scenario:** the acceptance run passes in a world with a plain `~/explainers`. Then the first real
use in the next project writes its page into youtube-playlist-summaries-cloud's tree, and the delivery
contract's "MUST BE COMMITTED" step targets the wrong repository. **Missing fork:** for the next project,
is `~/explainers` shared, per-project (`EXPLAINER_SERVE_ROOT`, bootstrap shipped), or still this
repository's? The acceptance world should be built to match whichever answer is chosen.

### F3 — MAJOR — §6 step 2 ("every wave-1 script's `--self-test` exits 0") will fail on known reads of this repository's `docs/explainers/`, and the spec has no rule for that

- `scripts/ask_answerer.py:2403-2407` takes `(REPO / "docs" / "explainers").glob("*.fragment.html")` and asserts
  "fixture: the repository holds a tracked page with a fragment, a tray and a plain h2". In a fresh `git init`
  that holds only the wave-1 files, this is False.
- `scripts/brief-compose.py:2996` reads `parent.parent / "docs" / "explainers"` in the same way.
- `docs/marketplace/inventory.json`, explainer-serve row: "Its OWN named defect is explainer-serve:4:1 …
  a --self-test case reads <package>/docs/explainers/work-lines-archive.html, a file of this repository the
  package does not ship, so the shipped self-test cannot pass in an install". The fix ("removes :4:1") is in
  that row's public-bar basis, and §3 puts public-bar work beyond one row out of scope.

**Failure scenario:** acceptance step 2 goes red at `ask_answerer.py --self-test` for a reason the inventory
already predicted. Two other rules then conflict: the spec cannot copy those pages, because §6 FAILS IF
"a step reads a file outside the copied set and the world"; and it cannot fix them, because that is out of
scope. The only way left to a green run is to weaken the step. **Missing:** either add the fixtures to the
set, or name the self-test fixes as wave-1 work and price them, or state what happens when the run hits a
known public-bar defect (Q4 does this for S2 only).

### F4 — MAJOR — §6 "The gate" FAILS IF can be satisfied by CANNOT RUN

The line reads: "**FAILS IF** a load of `goal-tree.py` added to `explainer-serve.py` leaves that command at rc 0". `check-shipping-sets.py`
returns 2 for CANNOT RUN (`:1305`, `:1323`, `:1336`), and `--closure` also runs the decision-5 quote checks,
which need `node_modules` (`:1711-1726`). §9 records that the command was rc 2 in this very worktree for
that reason. A gate that only forbids rc 0 counts rc 2 as a pass, and counts an rc 1 for an unrelated
decision-5 hit as a pass too.
**Failure scenario:** the injected `goal-tree.py` load is never detected, the command exits 2 because
`node_modules` is missing, and the gate is recorded green. **Fix:** FAILS IF the command does not exit 1
with a `gap:` line naming `scripts/goal-tree.py` under the explain package, and rc 2 is NOT RUN.

### F5 — MAJOR — §8 Q3-A ("its own package … with no new checker") is refused by the map rules

`scripts/check-shipping-sets.py:829`: "only a library is shared_with another package". The docstring at `:106-110`
gives the reason: "A plugin cannot import from another plugin's directory, so every package that executes it
must carry it". In `components.json`, `brief-compose`, `explainer-serve` and `skill-explain-topic` are
`entry-point`, and `ask-answerer` is `entry-point`+`library`. The comprehensibility package's own generators
(`gen-backlog-page`, `gen-features-page`, `goal-tree`) execute `brief-compose.py` (measured edges, e.g.
`gen-features-page.py` → `brief-compose.py`).
**Failure scenario:** the eight components move to `package: "explain"`. Then `carried("comprehensibility")`
no longer holds `brief-compose`, comprehensibility's closure reports `gap: scripts/brief-compose.py`, and
`brief-compose` cannot be `shared_with` back because it is not a library. Q3-A therefore needs a map-schema
change (a package dependency, or a shared entry-point), which is a new checker rule. There is also a
product consequence the spec does not state: wave 2's plugin must carry its own copy of `brief-compose`.
Q3's cost line should say both.

### F6 — MAJOR — §5 cut D reverses a deliberate red control, and the spec does not say so

`scripts/gen-features-page.py:1671-1679`: `check("the hook this suite runs is present — a missing one is CANNOT RUN, not a pass", _HOOK.is_file(), True)`,
and the message: "a tree staged without .claude/hooks is a RED CONTROL". The spec's D wants the self-test to
**pass** where the hook is absent. It does name this cost for Q1-B ("reverses … a rule a review settled"),
but not for D. A's self-test bullet has the same shape: exit 0 with cases not run. The owner's standing rule
says "'Cannot run' is a FAILURE, never a pass", and acceptance step 2 requires exit 0.
**Failure scenario:** a consumer's tree loses `.claude/hooks/` by accident, `gen-features-page.py --self-test`
exits 0, and the three hook cases are silently absent from every CI that reads only the rc. **Fix:** state
the reversal, and state the rc contract: a distinct rc for "passed, N not run", or rc 0 only where the
absence is declared, so a reader of the rc alone cannot mistake it for full coverage.

### F7 — MAJOR — §9 states the measuring method wrongly, and the plan's first task is to commit that method

§9 says the edges are "`exec_edges` (code) and `read_tokens` (Markdown)". Measured that way, `skill-explain-topic`'s
closure is **2 components, 1.0 h** (`skill-explain-topic`, `contract-explainer-delivery`). The 22 / 15.75 h
figure reproduces only when `exec_edges` (`EXEC_RE`) is ALSO applied to Markdown. The server comes in
through `explainer-delivery.md:271` (`python3 scripts/explainer-serve.py`), and brief-compose through `:166`.
This is also what `closure_edges` does (`check-shipping-sets.py:949-955`).
**Failure scenario:** the plan's first task commits §9's method as the measurement command. Done item 1
("exactly the wave-1 set") then reads 2 components and is red for the life of the wave, whatever is cut.
Or someone "fixes" it and loses the fact that the measure and the gate are two different instruments: the
component graph, and `--closure` over a materialised `skills/` tree. §9 should name the Markdown exec edge,
and done item 1 should say which instrument is meant.

### F8 — MINOR — §5 FAILS IF preamble: "each is a case that is red before the cut and green after" is false for two of the five lines

The B line holds today (the spec itself says B is already done), and so does the third A line: there are 4
pages today, and no skip mechanism exists yet. Neither case can be red before any cut.
**Failure scenario:** a plan task demands a red-first demonstration that cannot be produced, and the
implementer either fakes one or drops the case. **Fix:** label those two as regression guards (green now,
with a mutation each must kill), not as red-to-green cases.

### F9 — MINOR — §2 item 4 and §7: re-pricing after wave 1 contradicts H4 Q1

The H4 row (`docs/superpowers/plans/2026-11-11-marketplace-inventory.md:1153`) says: "waves 1–4 … first,
re-priced after waves 1–2". The spec re-prices waves 2–7 after wave 1 alone, and §7's FAILS IF blocks
wave 2's plan on that. This is a change to the owner's answer, and Q2 is the only one the spec flags as such.
**Failure scenario:** wave 2 is planned against a ratio taken from one data point, which the owner chose not
to rely on. Either keep H4's order or flag it as a change for the owner.

### F10 — MINOR — §8 Q5's premise is contradicted by the inventory, so Q5 is not a fork

Q5 says "The inventory's hours are argued person-hours. An agent run is not one." But every relevant row in
`docs/marketplace/inventory.json` says: "Hours are agent-implemented work including review to convergence under
the round cap … argued". So the unit is already defined, and §7 can record it directly: agent wall-clock
time including review rounds. Q5 should be removed from §8, or reworded as a confirmation.

### F11 — NIT — §4 cut C: the backlog edge is more than the NEEDS-YOU box

`goal-tree.py` uses `gen-backlog-page` at `:1623`, `:1743`, `:1767` and `:3832` (`publish_rows`, on the `--page` path), not only for
the NEEDS-OWNER rows the steering page described. This supports Q2-A, and §4/Q2 should cite it.

## Checked and found TRUE (refutation attempts that failed)

- Every figure in §3, §4 and §5 reproduces exactly: 22 / 15.75; `explainer-serve` 20 / 14.75; cut A → 8 / 4.25
  and 6 / 3.25 (public-bar sum 19.75); `brief-compose` 3 / 1.5; `goal-tree` 13 / 9.25, C first edge alone
  13 / 9.25, both edges 11 / 6.75; `gen-features-page` 20 / 14.75 → 9 / 6.25 with D, the same with D+A. The
  §3 hour column matches `inventory.json` row for row, and 4.25 + 0.5 = 4.75.
- Cut A as the steering page worded it would not move the measure: `name_tables`
  (`check-shipping-sets.py:644-656`) reads any literal dict of bare script names, and the filter does not
  remove the literal. NO LOAD IS OPTIONAL is stated at `:68` and `:977-978`.
- Cut B is done: `brief-compose.py:606-609` `_contrast` returns `page_chrome.contrast_ratio(fg, bg)`, and
  `scripts/gen-dashboard.py` no longer exists.
- Cut C's dashboard half is gone (`goal-tree.py:6755-6765` asserts gen-dashboard is unloadable). Its backlog
  half alone has no effect, because `check-features.py:400-407` loads `gen-backlog-page.py` itself.
- The out-of-scope reading of the old spec is right: `2026-10-15-marketplace-inventory-design.md:9` ("deliverable
  is a *decision*"), `:123-124` (D11 "still does not publish … Publishing that subset is the next milestone's
  first step"), `:1298` (§10 "fixing any coupling"), `:42` (D2).
- ADR-0015: the spec reprints none of the canon's tokens (`DON'T-SHIP`, `harvest: practice`, `SHIP /`,
  `BEST-EFFORT, VERSIONED`, `harvest: none`, `C4 is STRUCK`: 0 hits each), and cites the old spec by section.
  `CONTEXT.md` defines none of the spec's terms. No contradiction found.

## What I ran

All of it was run on a scratch copy of `scripts/check-shipping-sets.py` (imported, never edited) and a scratch
tree, outside the repository.

| Command | rc |
|---|---|
| `measure.py <wt> skill-explain-topic explainer-serve brief-compose goal-tree gen-features-page` (`exec_edges` on code + `read_tokens` on md) | 0: explain-topic 2 / 1.0 |
| the same with `--md-exec` (`exec_edges` on md as well) | 0: 22 / 15.75, matches §4 |
| cut A (5 edges), A without the regen-pages edge, D, D+A, C first edge, C both edges | 0: figures as above |
| `REGENERABLE` literal replaced by a JSON read on a copy of `explainer-serve.py`, then `exec_edges` | 0: `regen-pages.py` still an edge |
| greps / reads cited above (`explainer-serve.py`, `regen-pages.py`, `gen-features-page.py`, `goal-tree.py`, `check-features.py`, `ask_answerer.py`, `brief-compose.py`, `check-shipping-sets.py`, `inventory.json`, `components.json`, `shipping-sets.json`, the H4 row, the steering page text, ADR-0015, the old spec) | 0 |
| `check-shipping-sets.py --closure` | NOT RUN (I did not run it; §9 says it is rc 2 here) |

VERDICT: NOT CONVERGED
