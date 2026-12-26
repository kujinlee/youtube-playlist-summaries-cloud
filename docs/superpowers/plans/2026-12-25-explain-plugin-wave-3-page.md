# Explain plugin, wave 3 — implementation plan (the features page in a new project; cuts J, K, M)

> **Anchor:** `harness-ships-elsewhere` — **ADR:** 0015
> **Goal:** The harness this project built can be installed and used by someone who has never seen this repository.

<!-- lands-as: explain wave 3 page -->

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:subagent-driven-development, a new subagent per task,
> fold and review round. Steps use checkbox (`- [ ]`) syntax.

**Status:** 🟠 current — DRAFT plan, written 2026-12-25 from the approved spec
`docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-design.md` (owner approved 2026-12-25 with every
recommended answer: Q3 A″, Q4 A, Q5a A). Phase 2: dual adversarial review to convergence or the round cap
(`docs/review-method.md` §0 Q4c) before any task is dispatched. Round 1 (22 findings, all fixed here) is ruled in
`docs/reviews/coordinator/`. Nothing is built.

**Goal of the build:** in a project that holds only the `explain-wave-3` subset, `python3
scripts/gen-features-page.py` builds a features page with its Ask tray under the project's own page root, links
only to pages that exist there, and never replaces a page that has its tray with one that has not.

**Architecture:** three cuts in existing scripts. Cut J puts the generator on the one page-root rule
(`brief-compose.served_root`). Cut K makes the first build work: a named refusal with a shipped template, a
compose into a private file, one seed retry shared with the backlog generator, and the Q3 A″ replace rule. Cut M
gives `page_markup` the set of pages that are present, so a link to an absent page is not drawn. The wave
instrument gains wave 3: its targets first, red, then required cut by cut.

**Tech stack:** Python 3 standard library; `scripts/explain-tray-drive.mjs` (jsdom) for the tray round trip.

**Spec:** the path above. It settles the design. Done items are P1–P8 there; fact rows are F-numbers in its §3.
The checkers spec (`…-wave-3-checkers-design.md`) gets its own plan later; *Left ready for the checkers plan*
below says what this plan leaves for it.

**Measured for this plan, 2026-12-25.** Spec §3 was run again from a clean detached worktree of master
`c25ec618e`. One row moved, F60, by two line numbers; the spec carries the correction (commit `ea9ea9e8c`). The
plan branch holds two tooling branches master does not. Against that tree three more rows read differently and
no behaviour moves: F60's lines are 1055 and 1059, F71's `goal-tree.py` line is 157, F82's `regen-pages.py`
line is 1199, and F48's suite prints `351/351 passed`. A builder reads line numbers from its own tree.

---

## Global Constraints

- **The spec decides.** A task that needs a different behaviour stops and reports; it does not edit the spec.
- **Out of scope** (spec §2): the two checkers' own work, the rebuild hook (wave 6), the goals and goal-tree
  pages (wave 4). `scripts/check-features.py` and `scripts/check-anchors.py` are shipped, not edited.
- **This repository's own pages do not change.** With `EXPLAINER_SERVE_ROOT` unset the features page is still
  written to `explainers/features.html` under the home folder, equal to the page before each task (P7 (c)),
  apart from the exclusions P7 names.
- **Suites.** Every self-test entry is one `with fixture_git.isolated():` block. No fixture or document holds a
  home-folder path. A new case is run red first, for the reason its name states.
- **Local runs.** Never run `check-plan-code.py --mutate` whole, and never `check-explain-waves.py --wave N
  --run` locally; CI runs both. Locally: `--mutate --only <script>` under the 10-minute refusal, and each
  target's fetch through the suite. No single command over about 270 s.
- **Mutations.** A new entry in `scripts/mutations/<script>.json` moves that script's exact count in
  `scripts/mutations/expected_mutations.py`. Each task appends one line to `scripts/sweep-growth.jsonl` with its
  branch as `subject` and the seconds `python3 scripts/check-sweep-growth.py` names; that check prices each script
  by its own row of `scripts/sweep-costs.json`. After editing a manifested script run
  `python3 scripts/check-plan-code.py --anchors .`.
- **Shipping sets.** A file the subset ships is named in `docs/marketplace/components.json` and in
  `docs/marketplace/shipping-sets.json` (`installed_files`, and the component's `files` with its
  `expected_count`). A new load edge between scripts moves the edge pin in `scripts/check-shipping-sets.py`;
  its red message names the edges that moved.
- **References.** Write `backlog #N` and `PR #N`, never a bare number.
- **Spend log.** Every agent run of this wave gets a row in `docs/marketplace/spend-log.md`, section *Wave 3*,
  with its task, kind, run id, start and end.
- **Case names.** A case a cut adds begins `explain wave 3 cut J:` (or `K:`, `M:`); a mutation of the instrument
  begins `explain wave 3 P<n>:`. `w3-mutations-grew` counts by these prefixes.
- **Ports and pages.** No task touches port 7391 or the real `explainers` folder under the home folder. A world
  is a temporary folder with `HOME` inside it.

### Wiring pins

Each is a step of job `verify-2` in `.github/workflows/ci.yml`, after wave 2's (`verify` itself only joins
`verify-1` and `verify-2`). The task that adds one adds a suite case that
fails when the command string is absent (`pin_red`).

| Pin | Step | Added by |
|---|---|---|
| W3-1 | `python3 scripts/check-shipping-sets.py --closure docs/marketplace/shipping-sets.json docs/marketplace/components.json --subset explain-wave-3` | Task 1 |
| W3-2 | `python3 scripts/check-explain-waves.py --wave 3 --run --require …`, the list grown by Tasks 1–4 | Task 1 |

`pin_red` compares the whole command. So the instrument holds the list once, as `WAVE3_REQUIRED`, and builds W3-2's
expected command from it: **a task that grows the list in `ci.yml` grows `WAVE3_REQUIRED` in the same PR.**

W3-2 carries a `timeout-minutes`, and it is a cap on the **whole step**, not on a child: the targets run one after
another, and 240 s bounds each child only. So the cap comes from measured runs of the complete step, never from
adding up estimates:
- Every one of Tasks 1–4 reads the step's duration from its own pull request's CI run (a target not yet required
  runs too, so the whole step is in the number). `T` is the longest seen so far.
- The cap is 1.25 × `T` + 240 s, rounded up to a minute: a quarter of headroom, and room for one child that hangs
  early to be named. A second hang, or a late one, is cut off by the cap and only the step is named, as in waves 1
  and 2. The step's comment says this, with `T` and the run it was read from. Task 1 has no measured run when it
  opens its pull request, so it starts at 15 minutes and sets the cap from that run before it merges.
- **When it does not fit.** If the longest `verify-2` run of the last 20 plus the cap passes 25 of that job's 30
  minutes, the step moves to a job of its own (its cap plus 5 minutes for setup), and that job joins `needs` of
  `verify` and its check of the halves, or its failure would not block a merge. If the cap alone passes 25 minutes,
  the task stops and the coordinator decides which target gets cheaper; the cap is not raised further.

### The per-task footer

Wave 2's footer holds unchanged (its plan, *The standard per-task footer*): track; behaviours review where the
table says; red first; both review halves in round 1, alternating after, capped; address or file every finding;
record the run. Two pins move with new functions and cases, and each is part of the footer: the list
`scripts/check-fixture-variation.py` holds per file, and the counts in `expected_mutations.py`. Review ids: `explain-w3-task<N>-r<k>-claude`, `-codex`, `-coordinator`. Behaviours review
(`explain-w3-task<N>-behaviours-r1-codex`): Tasks 3 and 5. Tasks 1, 2, 4 and 6 have 8 or fewer behaviours.

## Review Focus

Conditions the spec implies and a builder is likely to miss. Each has a case in the task named.

1. **A link whose target is `None`.** `fragment_parts` turns a missing href into the text `None`, so the page
   draws `<a href="None">`. Measured on the prototype: five of them in the Known gaps band on a first build.
   Task 4, case M5.
2. **A composer that writes a file and then fails, or succeeds and writes nothing.** The page that has its tray
   must stay byte for byte. Task 3, cases K8–K10.
3. **A page root that is set but wrong** (a file; a missing folder other than the project's own
   `docs/explainers`). The generator must answer exactly as the backlog generator does, and never fall back to the
   home folder. `served_root` (`scripts/brief-compose.py`) accepts an existing relative folder and, from the project's
   top folder, a missing `docs/explainers`; it does not test whether the root can be written. Task 2, case J2.
4. **The heading words when their pages are absent.** `xview_html` drops a word whose link is missing, so
   `goals` and `goal-tree` would vanish with their links. Task 4, case M3.
5. **A page present at build time and removed later.** The link is right when written and dead afterwards.
   The spec accepts this; the build prints which pages it did not link. Task 4, case M4, pins the printed line.
6. **This repository, root unset.** Every link the page has today must still be drawn. Task 4, case M6.

## Slice map

One PR per task. Branches `explain-w3-t<N>`.

| Order | Task | Spec | Edits (scripts) | Waits for |
|---|---|---|---|---|
| 1 | Task 1 — subset and red targets | §2 Set, P1 | `check-explain-waves.py`, the map, `ci.yml` | — |
| 2 | Task 2 — cut J | P2 | `gen-features-page.py`, `explainer-serve.py`, `regen-pages.py`, `check-explain-waves.py` (its list) | 1 |
| 3 | Task 3 — cut K | P2, P3, P4, P6 (a)–(f), P8 | `gen-features-page.py`, `brief-compose.py`, `gen-backlog-page.py`, new `features-template.md`, `check-explain-waves.py` (its list) | 2 |
| 4 | Task 4 — cut M | P5, P6 (g), P7 (d) | `page_markup.py`, `gen-features-page.py`, `check-explain-waves.py` (its list, the held words) | 3 |
| 5 | Task 5 — the acceptance command | §2 Run | `check-explain-waves.py` | 4 |
| 6 | Task 6 — the record | §2 Run, P7 | documents only | 5 |

**Nothing here runs in parallel.** Tasks 2, 3 and 4 all edit `scripts/gen-features-page.py` and its manifest
(spec §2: J and K serial, M after J), and all of Tasks 1–5 edit `scripts/check-explain-waves.py`. The six tasks are
one serial chain.

**Files most tasks append to**, where work outside this wave can conflict (keep both lines):
`scripts/mutations/expected_mutations.py`, `scripts/sweep-growth.jsonl`, `docs/marketplace/spend-log.md`,
`scripts/check-fixture-variation.py`, `.github/workflows/ci.yml`.

## File map

| File | Task | What changes |
|---|---|---|
| `docs/marketplace/components.json` | 1, 3 | subset `explain-wave-3`; Task 3 adds the template to `gen-features-page` |
| `docs/marketplace/shipping-sets.json` | 1, 3 | the three components' files installed; Task 3 names the template twice |
| `scripts/check-explain-waves.py`, `scripts/mutations/check-explain-waves.json` | 1–5 | wave 3 targets; `WAVE3_REQUIRED` grows; Task 4 the held words; Task 5 the acceptance function |
| `.github/workflows/ci.yml` | 1–4 | pins W3-1, W3-2 |
| `scripts/check-fixture-variation.py` | 1–5 | its per-file lists, where a new function moves them |
| `scripts/gen-features-page.py` and its manifest | 2, 3, 4 | page root; first build; links |
| `scripts/explainer-serve.py`, `scripts/regen-pages.py` and manifests | 2 | `features` joins `SERVED_ROOT_PAGES`; one suite case changes |
| `scripts/brief-compose.py`, `scripts/gen-backlog-page.py` and manifests | 3 | the shared seed-retry rule |
| `scripts/features-template.md` | 3 | new; the tree the refusal tells the reader to copy |
| `scripts/page_markup.py` and its manifest | 4 | `only_pages`, `page_absent`; `key_link` returns `None` for an absent page |
| `docs/marketplace/wave-3-acceptance.md`, `spend-log.md`, `docs/roadmap-to-launch.md`, `docs/backlog.md` | 6 | the record |

## Prices, stated before any work

The spec argues 14.5 hours. The owner's H4 answer re-prices waves 3 to 7 by the measured ratio of waves 1 and 2.
`docs/marketplace/spend-log.md` gives it: 3963.4 measured minutes over 1,875 priced minutes, **2.11**, graded
`reconstructed` (4.0 of the measured minutes are). So **14.5 h × 2.11 = 30.6 h**. The ratio is of agent run
time; coordinator time is on neither side.

| Task | Spec line | Argued h | × 2.11 |
|---|---|---|---|
| 1 | Set | 2.5 | 5.3 |
| 2 | J | 2.0 | 4.2 |
| 3 | K | 3.5 | 7.4 |
| 4 | M | 2.5 | 5.3 |
| 1–5, their mutations | Mutations | 1.5 | 3.2 |
| 5 and 6 | Run (2.0 + 0.5) | 2.5 | 5.3 |
| **Sum** | | **14.5** | **30.6** (the rounded column adds to 30.7) |

The pool joins wave 1 without its cuts to wave 2 with them, so it can understate a wave made mostly of cuts, as
this one is; wave 2's cuts alone ran at 2.13. No owner decision rests on the number. The same ratio makes the
checkers' 9.0 h into 19.0 h, and the two specs' 23.5 h into 49.6 h.

**Mutation floor and growth.** P7 (d) asks at least one new mutation per cut per edited script, and one per done
item in the instrument's list: 3 (J) + 3 (K) + 2 (M) + 8 (instrument) = 16 at the least. At today's per-mutation
prices in `scripts/sweep-costs.json` the floor is 97 s (J) + 69 s (K) + 3 s (M) + 240 s (instrument) = 409 s. Each
task writes the seconds its own count gives.

---

### Task 1: The subset, and wave 3's targets, red where the spec says red

**Files:**
- Modify: `docs/marketplace/components.json`, `docs/marketplace/shipping-sets.json`,
  `scripts/check-explain-waves.py`, `scripts/mutations/check-explain-waves.json`,
  `scripts/mutations/expected_mutations.py`, `scripts/sweep-growth.jsonl`, `.github/workflows/ci.yml`
- Test: `python3 scripts/check-explain-waves.py --self-test`, `python3 scripts/check-shipping-sets.py --self-test`

**Interfaces:**
- Consumes: `Wave`, `Target`, `wave_tree`, `wave2_world`, `world_child`, `closure_target`, `pin_red` (all exist).
- Produces: `WAVE3 = "explain-wave-3"`; `WAVE3_BASE`, the full hash of the master commit Task 1's branch starts
  from, not older than `c25ec618e`; `WAVE3_BASE_COUNTS`, the case count each of the six suites printed at that
  commit, held because the commit never moves; `WAVE3_COMPONENTS`, the 14 component ids written out;
  `WAVE3_CUTS`, which scripts each cut edits; `WAVE3_REQUIRED`;
  `WAVE3_TARGETS`; `WAVES[3]`, its `accept` a function that reports CANNOT RUN until Task 5 (`Wave.accept` has no
  default);
  `wave3_world(ctx, name, files=None, allow=WAVE3_ALLOW) -> (world, tree)`, where `tree` holds the subset's
  files and the world's `HOME` is inside the world.

**Subset.** `explain-wave-3` = wave 2's eleven components plus `gen-features-page`, `check-features`,
`check-anchors`. Run on a copy with the subset and the template declared: pin W3-1's command printed `0 gaps`,
exit 0, and `--component-closure … gen-features-page --subset explain-wave-3` printed
`gen-features-page: 11 components, 7.5 h next-project, 34 h public`. The prototype of cuts J, K and M added no
load edge (the generator's edge list was the same eight files before and after), so no edge pin is expected to
move; if one does, its red message names the edge and the task pins it.

**Targets.** One or more per done item, ids prefixed `w3-`. Each target's rule reads the observation the spec's
P-item names; the fetch runs the subset's own files in a `wave3_world`.

| Id | Done item | Reads | State after Task 1 |
|---|---|---|---|
| `w3-closure`, `w3-closure-generator` | P1 (a)–(c) | `0 gaps`, and the subset's component list in the map equal to `WAVE3_COMPONENTS`, each id once (red cases: one extra component that closes, one wave 2 component missing); the generator's closure against an explicit `--expect` list | required |
| `w3-template-shipped` | P1 (d) | the template named in the map, and in the shipping sets twice | red until Task 3 |
| `w3-print-out` | P2 (d), its `--print-out` half | at each of the nine settings, both generators: the printed path (file name exchanged), the exit code, the refusal text, and the folders present before and after (equal) | red until Task 2 |
| `w3-root-settings` | P2 (d), its build half | at each of the nine settings, both generators: where the page landed, the exit code, the refusal text, the folders created | red until Task 3 |
| `w3-page-under-project-root` | P2 (a)–(c) | exit 0 and the `wrote` line; the page at `<world>/docs/explainers/features.html`; one node heading per node of the template tree and no other; nothing under `<HOME>/explainers` | red until Task 3 |
| `w3-out-flags` | P2 (e) | both files written where asked; the page root empty | red until Task 3 |
| `w3-no-tree-refusal` | P3 | in the world with `docs/backlog.md` in place and `docs/features.md` removed: exit 2, no file in the page root, the `CANNOT RUN` line, exactly one copy command, which the fetch runs unchanged and then builds to P2 (a)–(c) | red until Task 3 |
| `w3-tray-on-first-page`, `w3-no-runner-refresh` | P4 | the tray round trip, the marker once in `questions.md` under the page's heading; `/regenerate` answers 400 `no page runner is registered`, the page byte-identical, no `.regen-failed` | red until Task 3 |
| `w3-links-present-only` | P5 | five builds. First: no link to the three pages, the words `goals` and `goal-tree` in every node heading, every backlog row's text, no row marked "no such backlog row", the one printed line. Second to fifth as P5 (c) and (e) say. Every link of the first three followed as (d) says; no `None` or empty href | red until Task 4 |
| `w3-own-words` | P6 (a)–(f) | two worlds, the second with other counts and no name, title or area of the first. On each page: every node name and open-row title of its own input; none of the other world's names; no slug of this repository's `docs/features.md` as a whole word, `goals` and `goal-tree` left out; the `built` paragraph without a hook; no self-test sentence; the legend line | red until Task 3 |
| `w3-held-words` | P6 (g) | the page's own words from both first pages, less what P6 (g) subtracts, equal to the instrument's `WAVE3_HELD_WORDS`, both ways: a word not held, and a held word not shown | red until Task 4 |
| `w3-suites-fresh`, `w3-checkers-here`, `w3-home-page-unchanged` | P7 (a)–(c) | the six suites, run once and shared with `w3-mutations-grew`: each one's exit status is 0, and the case counts against `WAVE3_BASE_COUNTS`, the two of P7 (a) added together (red cases: a count one lower; the full count with exit 1); both checkers exit 0 here; in a scratch `HOME` whose `explainers/` holds stand-ins for the three other pages and a page with a tray, the page equal to the base's apart from the named exclusions | required |
| `w3-mutations-grew` | P7 (d) | the manifests at `WAVE3_BASE` (`git show`) and in the tree: for each cut in `WAVE3_CUTS`, each script it edits has a new entry whose case begins with that cut's prefix, and more entries than at the base, by one per cut that edits it; that case is one the tree's suite printed as passed in the shared run, on a line `  ok     <name>` (Task 2 makes `explainer-serve.py` and `regen-pages.py` print it, Task 4 `page_markup.py`); and the base's script nowhere holds the prefix, so no case with it is older than the cut (K's two tray scripts counted together). Red cases: a list cut to three entries with its pins to match; a new entry naming a case the suite does not print; a base script that already holds the case. Then one instrument entry per P1–P8; `expected_mutations.py` equal to every list | red until Task 4 |
| `w3-keeps-tray-page` | P8 (a)–(d) | the situations of Q3 A″ with P8's preconditions: for (a)–(c) the seed page and every other page with a tray removed; for (d) both in place and the stand-in's marker there | red until Task 3 |

Three of the four P2 targets wait for Task 3 because a build in a fresh world has no tray to lift until the seed
retry exists.

- [ ] **Step 1.** Write the suite cases: each target rule met at one input and, for **each** observation its row
  lists, not met at an input that breaks that observation alone; `WAVES[3]` is registered; `--wave 3 --acceptance`
  reports CANNOT RUN; `--wave 3 --run --require <an unknown id>` is rc 2; the two `pin_red` cases for W3-1 and
  W3-2. See them fail (no `WAVES[3]`, no step). The existing case *wave 2 Task 5: WAVES holds wave 1 …* expects
  `[1, 2]` and `the waves are 1, 2`; it must now expect wave 3 too.
- [ ] **Step 2.** Add the subset to the map and the three components' files to the shipping sets; add the
  targets, `wave3_world`, `WAVES[3]`; add both CI steps. W3-2's first `--require` list is the five ids marked
  required above. Run each of the six suites once at `WAVE3_BASE`, in a detached worktree, and hold the counts.
- [ ] **Step 3.** Run both suites; run pin W3-1's command, expect `0 gaps`. Add one mutation per done item's
  target rule (P7 (d): at least eight), move the pin, write the growth line.
- [ ] **Step 4.** Commit: `Explain wave 3 Task 1: the subset is declared and closed; wave 3's targets, red where
  the spec says red`.

**FAILS IF** `--wave 3 --run` in CI reports a red-marked target MET (rc 1: the target does not read what its
item names), or a required one NOT RUN (rc 2), or pin W3-1 prints `gap:` or `REFUSED:`.

### Task 2: Cut J — the generator follows the one page-root rule

**Files:**
- Modify: `scripts/gen-features-page.py`, `scripts/explainer-serve.py`, `scripts/regen-pages.py`, their three
  manifests, `expected_mutations.py`, `sweep-growth.jsonl`, `ci.yml` (W3-2's list),
  `scripts/check-explain-waves.py` (`WAVE3_REQUIRED`)
- Test: the three scripts' `--self-test`

**Interfaces:**
- Consumes: `brief-compose.served_root(env)` (exists; raises `SystemExit` on a bad root).
- Produces: `gen-features-page.default_out() -> pathlib.Path` (the served root's `features.html`; with the root
  unset, the home folder's `explainers/features.html`); option `--print-out` (prints that path, writes
  nothing, exit 0); `"features"` in `explainer-serve.SERVED_ROOT_PAGES`. The module-level `DEFAULT_OUT` goes.

**Probed.** With `features` added to `SERVED_ROOT_PAGES` and a root set, `generated_page` named
`<root>/features.html`, and `--print-out` named the same file and created nothing. `mark_pages` with a failed
`features` result and no `pages_dir` wrote `<root>/features.html.regen-failed` and printed the FAILED banner; a
passing result removed it. `explainer-serve.py --self-test` stayed green (rc 0). **`regen-pages.py --self-test`
went to `169/170`**: the case *every generator writes its page into the directory the markers go to* reads a
`DEFAULT_OUT` literal per generator, and must now expect for `features` what it expects for `backlog-table`
(the `--print-out` answer with the root unset). The next case there, which compares `gen-backlog-page.py
--print-out` with `generated_page("backlog-table")` under a set root, gains a `features` twin.

| Case | Input | Expected |
|---|---|---|
| J1 | root set to a folder that holds a page with a tray; build | page at `<root>/features.html`; nothing under the home folder |
| J2 | `--print-out` at each of the nine settings of spec P2 (d), both generators | the same path with the file name exchanged, the same exit code, the same refusal text; no file or folder created. Red inputs, each its own: a path from another root, a folder made |
| J3 | `--print-out`, root set, then unset | the two paths above; no file or folder created |
| J4 | `--out <file>` and `--fragment-only` | written where asked, root ignored (P2 (e)) |
| J5 | `generated_page("features")` under a set root | equals `--print-out`'s answer |
| J6 | a failed `features` result through `mark_pages` | `.regen-failed` beside the page in the root |
| J7 | root unset, this repository, a scratch `HOME` whose `explainers/` holds a page with a tray | page equal to the build before the task |

The build half of P2 (d) is Task 3's case K13: without the seed retry a build in a missing root cannot succeed.

- [ ] **Step 1.** Write J1–J6 and change the one `regen-pages.py` case; see them fail. J7 is a regression case,
  proven by the mutation of Step 3. First make the self-tests of `explainer-serve.py` and `regen-pages.py`, which name
  only their failed cases today, print one line for each passed case: `  ok     <name>`, two spaces, `ok`, five spaces, the
  case's full name (`W3_OK_LINE` in `check-explain-waves.py`), failures and the tally as today.
  `w3-mutations-grew` reads those lines.
- [ ] **Step 2.** Implement. The generator resolves the root at run time, through `served_root`, in one place, and
  makes a missing root only after the page has rendered, as `gen-backlog-page.py` does. Correct the comment above
  `SERVED_ROOT_PAGES` in `explainer-serve.py`, which names the features page among those written to the home folder.
- [ ] **Step 3.** Three suites green; `--mutate --only` for each of the three scripts with at least one new
  mutation each (one severs the `served_root` call, substituting the home-folder path it returns today with the
  root unset: J1 goes red, J7 stays green); pins and growth line; add `w3-print-out` to W3-2 and `WAVE3_REQUIRED`.
- [ ] **Step 4.** Commit: `Explain wave 3 Task 2 (cut J): the features page is written under the project's page
  root, and Refresh marks it there`.

**FAILS IF** a build with a root set leaves a file under the home folder, or `--print-out` and
`generated_page("features")` name different files, or `--print-out` at any of the nine settings answers differently
from the backlog generator or creates anything.

### Task 3: Cut K — a first build that works, and a page that keeps its tray

**Files:**
- Create: `scripts/features-template.md`
- Modify: `scripts/gen-features-page.py`, `scripts/brief-compose.py`, `scripts/gen-backlog-page.py`, their three
  manifests, `components.json`, `shipping-sets.json`, `expected_mutations.py`, `sweep-growth.jsonl`, `ci.yml`,
  `scripts/check-explain-waves.py` (`WAVE3_REQUIRED`)
- Test: the three scripts' `--self-test`; `python3 scripts/check-shipping-sets.py --self-test`

**Interfaces:**
- Consumes: `default_out()` (Task 2); `brief-compose.has_tray(doc)`, `SEED_REMEDY`, `SEED_PAGE` (exist).
- Produces: `brief-compose.seed_retry(rc: int, output: str, repo: pathlib.Path) -> tuple[list[str], str]`, the one
  copy of the rule. It returns the arguments of one retry and a note:
  `(["--source", <the seed page in repo>], "")` when a run failed naming `SEED_REMEDY` and that file exists;
  `([], <the seed page is not in this tree, …>)` when it failed naming the remedy and the file is absent;
  `([], "")` otherwise. `gen-features-page.TEMPLATE = "scripts/features-template.md"`;
  `gen-features-page.refresh_hook_installed(root: pathlib.Path) -> bool`.

**Who loads the composer, and who guards the load.** The rule lives in the composer, so a caller loads it first, and
a composer that raises while loading must not take the page with it. The guard cannot live in the file it guards:
each generator keeps its own, `_seed_retry(rc, output) -> tuple[list[str], str]`, which returns `([], "")` when the
tree has no composer, `([], <would not load, with the exception>)` when it raises or lacks the function, and
otherwise the composer's answer. In `gen-backlog-page.py` it replaces `_seed_names`. The three notes that file prints
today stay word for word, except that the load note names `seed_retry` in place of the two constants; the third,
*that failed too*, stays in the caller, which alone knows the second run's result. **What moves with it there:** the
three places its suite replaces `globals()["_seed_names"]`; the stand-in composer that defines only `SEED_PAGE` and
`SEED_REMEDY` (it must define `seed_retry`); the two manifest entries of `scripts/mutations/gen-backlog-page.json`
that name *Task 12 r1 CL-M1* and *Task 12 r3 LOW-1*. No case is deleted.

**The build, in order** (the prototype ran steps 1 to 7 with a private file in the system's temporary folder; the
private folder's place and the order of step 6 are new here and have not been run):
1. `docs/features.md` or `docs/backlog.md` missing: print `CANNOT RUN — <path> is missing. Treat this as NOT RUN.`
   and one line, the copy command for that file (`cp scripts/features-template.md docs/features.md`, or
   `cp scripts/backlog-template.md docs/backlog.md`); exit 2. The features file is looked at first, and one run
   names one file.
2. The page has rendered and nothing is written yet. Make the output's folder if it is missing, with its parents:
   the one place it is made, whether it came from `EXPLAINER_SERVE_ROOT`, from the home folder's `explainers`, or
   from `--out`. A folder that cannot be made (a file stands there, no permission) ends as `gen-backlog-page.py`
   ends at the same input. Then make a private folder **inside the output's own folder**, its name beginning with a dot, and compose into it:
   the composer gets `--out <private>/features.html` and `--exclude <the page>`. Same folder, so same filesystem,
   and `os.replace` cannot fail across devices; not a `*.html` at the root's top level, so
   `brief-compose.find_source` cannot take it as a tray source after a crash. A `finally` removes the private
   folder on every path; the output's folder stays, empty, if the build failed after making it. The composer finds its tray source in the served root, so `--replaces` is not needed.
3. If that failed and `_seed_retry` gives arguments, run the composer once more with them.
4. *Good* means: exit 0, the private file exists, and `has_tray` is true of it. *Had* means: the page exists and
   `has_tray` is true of it.
5. Not good and had: print `FAILED — <reason>; <page> is kept as it was`, exit 1, the page untouched. On one line;
   `<page>` is the output path, spelt as the `wrote` line spells it.
6. Good: `os.replace` the fragment, then the page, exit 0. If the first replace fails, nothing has changed; if the
   second fails, the fragment is new and the page is the old one with its tray. Either way: `FAILED`, exit 1, and
   the next build repairs it.
7. Not good and not had: write the page without a tray through the same private folder, print the
   `⚠  WITHOUT the Ask tray` line, exit 0.

**The page's own words (P6 (c)–(e)), three edits in `gen-features-page.render`:**
- The paragraph of class `built` keeps today's text when `refresh_hook_installed(ROOT)` is true. Otherwise it gives
  the build time and the command `python3 scripts/gen-features-page.py`, and says nothing of a hook or of a section
  that can lag. *Installed* is the spec's meaning: `.claude/settings.json` names `regen-features-page.sh`, **and**
  `.claude/hooks/regen-features-page.sh` exists. A settings file that is absent or cannot be read is *not installed*.
- The sentences from "⚠ The capitalisation here is load-bearing" to the end of that `legend` paragraph go, in every
  repository; the warning becomes a comment beside the markup.
- The last `legend` line drops `Enforced by scripts/check-features.py`, in every repository (spec §4, risk 5).

**Template.** A small tree that passes `check-features.py` beside the unedited backlog template: every backlog
area claimed once. Probed with a four-node tree and stand-ins for the two goal files
(`docs/goal-threads.md` empty, `docs/goal-tree-answers.json` holding `{"answers": []}`); the checker printed
`feature map: 4 nodes (3 built, 0 absent, 1 stateless); 4 backlog areas all claimed exactly once`. Without the
two files it prints `CANNOT RUN — …/docs/goal-threads.md cannot be read (FileNotFoundError), so G2 and G9
cannot be checked.` — fact row F19, which the checkers plan owns. The template is named in the map under
`gen-features-page`, and in the shipping sets twice (`installed_files`; the component's `files`, with
`expected_count` 2).

| Case | Input | Expected |
|---|---|---|
| K1 | no `docs/features.md`, backlog in place; then no `docs/backlog.md`, tree in place | each: exit 2, the two lines above for that file, exactly one `cp` line; running it and building again gives a page |
| K2 | first build, empty root, seed present | page with tray, exit 0, `features.fragment.html` beside it |
| K3 | `seed_retry` at four inputs in one case | the arguments for (failed, names the remedy, seed present); no arguments and the note for seed absent; no arguments and no note for rc 0 and for remedy not named |
| K4 | `gen-backlog-page.py`, composer stand-in that writes a line to a file at each call and fails every time without naming the remedy | exactly one call, the trayless page, exit 0, as today |
| K5 (P8 a) | no page at the output; the seed page and every other page with a tray removed | page without tray, the `⚠` line, exit 0 |
| K6 (P8 b) | a page without a tray at the output; the seed page and every other page with a tray removed | replaced, the same `⚠` line, exit 0 |
| K7 (P8 c) | a page with its tray at the output; the seed page and every other page with a tray removed | `FAILED` with the reason, exit 1, page bytes identical |
| K8–K10 (P8 d) | a page with its tray at the output; the seed page and a backlog page with its tray **in place**; `scripts/brief-compose.py` a stand-in that loads, answers `served_root`, `has_tray` and `seed_retry` as the real one does, and leaves a marker when run. K8 writes a page without a tray and exits 3; K9 exits 0 and writes nothing; K10 exits 0 and writes a page without a tray | each: the marker is there, `FAILED` with the reason, exit 1, page bytes identical, no private folder left |
| K11a (P6 a, b, f) | the built pages of two worlds: the template's, and one with other counts and no node name, row title or area of the first | each page shows every name and open-row title of its own input and none of the other's; no slug of this repository's tree but `goals` and `goal-tree` |
| K11b (P6 c–e) | hook installed; no hook; settings naming a hook script that is absent, in one case | today's `built` text for the first; the text without a hook for the other two; in all three no `Enforced by`, no `check-features.py`, no self-test sentence |
| K12 | the template, with the backlog template and the two stand-in goal files | `check-features.py` exit 0 |
| K13 (P2 d) | a build at each of the nine settings, both generators | the same folder written to, the same exit code, the same refusal text, the same folders created. Red inputs, each its own: a page in another folder, one folder more |
| K14 | `os.replace` raising on the first call, then on the second, with a page that has its tray | both: exit 1, `FAILED`, page bytes identical, no private folder left. The private folder's parent is the output's folder |
| K16 | the output's folder missing, two levels deep: from the root setting, from the home folder with the root unset, and from `--out`; then the same with a composer that raises, and with `os.replace` raising | the first three: page written, exit 0. The last two: no private folder left, the output's folder there and holding no part of a page but what step 6 or 7 wrote |
| K15 | `_seed_retry` in each generator: no composer, a composer that raises on import, one without `seed_retry` | no arguments; no note, then a note naming the exception, twice; the page is still written trayless where none had a tray |

- [ ] **Step 1.** Write K1–K16; see each fail but K4, and the `gen-backlog-page.py` halves of K13 and K15. Those are
  regression cases: K4 is proven by the mutation that makes `seed_retry` always answer, which adds a second call.
- [ ] **Step 2.** Write the template; implement `seed_retry` and move `gen-backlog-page.py` onto it, with what the
  Interfaces list as moving; then the generator's build order; then the three edits to the page's words.
  Tray-on-first-page cases may move from `gen-backlog-page.py` to
  `brief-compose.py`; P7 (a) counts the two together.
- [ ] **Step 3.** Three suites green (`gen-backlog-page.py` takes about 85 s). At least one new mutation in each
  of the three scripts; pins; growth line; the template in the map and the shipping sets; add to W3-2 and
  `WAVE3_REQUIRED` every id the target table marks *red until Task 3*.
- [ ] **Step 4.** Commit: `Explain wave 3 Task 3 (cut K): the first features page is built with its tray from a
  shipped template, and a page that has its tray is never replaced by one that has not`.

**FAILS IF** in any of K7–K10 the page's bytes change or the exit code is 0; or a first build in an empty root
exits non-zero; or the refusal prints no copy command, or more than one; or K12 exits non-zero.

### Task 4: Cut M — links only to pages that are there

**Files:**
- Modify: `scripts/page_markup.py`, `scripts/gen-features-page.py`, their two manifests,
  `expected_mutations.py`, `sweep-growth.jsonl`, `ci.yml`, `scripts/check-explain-waves.py` (`WAVE3_REQUIRED`,
  `WAVE3_HELD_WORDS`)
- Test: `python3 scripts/page_markup.py --self-test`, `python3 scripts/gen-features-page.py --self-test`,
  `python3 scripts/check-explain-waves.py --self-test`

**Interfaces:**
- Consumes: `default_out()` (Task 2); the build order of Task 3.
- Produces: `page_markup.only_pages(names: Iterable[str] | None)`, a context manager: inside its `with` block
  links are drawn only to those pages (`None` = to every page, today's behaviour), and on leaving it, by return or
  by exception, the value before it is back. There is no other way to set it. `page_markup.page_absent(name: str)
  -> bool`; `page_markup.key_link(...)` returns `None` when its target page is absent.

**Callers of `key_link`** outside `page_markup.py`, all read for this plan: `gen-features-page.py`,
`gen-goals-page.py`, `goal-tree.py`, `brief-compose.py`, `check-page-types.py`. Only the features generator
enters `only_pages`, around the render and the link pass of one build, so the other four link everything, even in
the same process after a features build. It passes the generated pages present in the page root plus `features`
itself when the page is written to the page root, and `None` for `--out` and `--fragment-only`.

**Probed.** First build, empty root: no link to another page, the line `not linked, no such page in <root>:
backlog-table, goals, goal-tree`, and **five `<a href="None">`**, because `fragment_parts` returns
`str(entry.get("href", ""))`. With all three pages present: every link drawn and the line not printed. With
`goals.html` removed: no `/goals` link, and the line names `goals` alone. The prototype set a module value and never
restored it, and it did not look at the heading words: M3's words and M8 are new since round 1. Both suites stayed green on the
prototype (`336/336`, `80/80`), so no existing case sees this cut: every case below is new.

| Case | Input | Expected |
|---|---|---|
| M1 | `key_link` for a backlog row, outside `only_pages` and inside `only_pages({"features"})`, in one case | the `/backlog-table#…` href; then `None` |
| M2 | the same for a node link (by view) and a thread link | href; then `None` |
| M3 | first build, empty root | no href to `/backlog-table`, `/goals` or `/goal-tree`; in **every** node heading the words `goals` and `goal-tree` as plain text; every row's text still shown; no row marked "no such backlog row" |
| M4 | builds with one page present, then two, then three | exactly the present pages linked; the printed line names the rest, and is absent when none is missing |
| M5 | any build | no `href="None"` and no empty `href` in the page |
| M6 | this repository, root unset, a scratch `HOME` whose `explainers/` holds stand-ins for the three pages | the page's set of hrefs equals the set before the task |
| M7 | `--out` and `--fragment-only`, right after a build that left a page out | links to all three pages |
| M8 | one process: a build at a root with no other page, a build at a root with all three, a build that raises inside the block, then `key_link` called as `check-page-types.py` and `goal-tree.py` call it | each build links by its own root; every later call gives an href |
| M9 | the two worlds' first pages against `WAVE3_HELD_WORDS`; the same with one sentence added to the page; with one held word more | equal; the added sentence named; the unshown word named |

- [ ] **Step 1.** First make `page_markup.py`'s self-test print one line for each passed case, as Task 2 did for its two
  scripts: `  ok     <name>`, the exact form `W3_OK_LINE` reads. Write M1–M9; see M1–M4, M8 and M9 fail. M5 fails once `key_link` can answer `None` and before
  `fragment_parts` is fixed: do the edits in that order and watch it. M6 and M7 are regression cases, proven by
  the mutation that passes the root's pages on every build.
- [ ] **Step 2.** Implement in `page_markup.py`. In the generator, three edits: enter `only_pages` around the build;
  make `fragment_parts` keep a missing href empty; make `xview_html`, which today drops a word whose href is
  missing, show the escaped word without a link. Then write `WAVE3_HELD_WORDS` from the two worlds' pages: Tasks 3
  and 4 have both changed the page's words by now, so this is the first moment the list can be right. Read it
  before holding it; a sentence about this repository is a defect to fix, not a word to hold.
- [ ] **Step 3.** Three suites green; at least one new mutation in each of the two scripts (dropping the
  `only_pages` block is one, M3 its case; dropping its restore another, M8 its case); pins; growth line; add
  `w3-links-present-only`, `w3-held-words` and `w3-mutations-grew` to W3-2 and `WAVE3_REQUIRED`, which now hold
  every `w3-` id: a case says so.
- [ ] **Step 4.** Commit: `Explain wave 3 Task 4 (cut M): the features page links only to pages that exist in
  the page root`.

**FAILS IF** a built page holds a link whose target file is not in the page root, or an `href` that is `None`
or empty; or a node heading lacks either word; or M6's two sets differ; or a later caller in the process inherits a
build's page set.

### Task 5: `--wave 3 --acceptance`

**Files:**
- Modify: `scripts/check-explain-waves.py`, its manifest, `expected_mutations.py`, `sweep-growth.jsonl`
- Test: `python3 scripts/check-explain-waves.py --self-test`

**Interfaces:**
- Consumes: `WAVES[3]`, `wave3_world` (Task 1); `accept_main`, `tray_drive`, `Accepted` (exist).
- Produces: `accept_wave3(world_dir, port=None, *, iso=None, load=_mkt_isolate, find_port=None, drive=None,
  gen=None, judged=None) -> Accepted`, registered as `WAVES[3].accept` in place of Task 1's CANNOT RUN function.

**What the command does**, in an empty folder the caller names: stage the subset; copy the backlog template to
`docs/backlog.md`; build with no tree and read the refusal; run the copy command it printed; build; read the page for P5 and P6 (a)–(f); start the subset's
server on a free port, never 7391; drive the tray round trip; ask `/regenerate` and read the 400; print
`WAVE3_HELD_WORDS` (P6 (g), which `w3-held-words` holds equal to the page) for a person to read. It adds no check the targets do not already make one by one; it
makes them in one world, in the order a new reader would.

| Case | Input | Expected |
|---|---|---|
| A1 | stand-in generator and driver that meet every step | accepted, each step named in the output |
| A2 | one stand-in per step that fails it | not accepted; the output names that step and no later one |
| A3 | `--world` naming a folder that is not empty | refused before anything is written |
| A4 | the first port taken | another free port is used; 7391 is never asked for |
| A5 | the tray driver cannot run (`node` or jsdom absent) | `CANNOT RUN`, never accepted |

- [ ] **Step 1.** Write A1–A5; see them fail (`WAVES[3].accept` still reports CANNOT RUN). Task 1's case for that
  answer becomes A5's.
- [ ] **Step 2.** Implement, reusing wave 2's seams; no second copy of the tray driving.
- [ ] **Step 3.** Suite green; new mutations (one per step's check at the least); pin; growth line.
- [ ] **Step 4.** Commit: `Explain wave 3 Task 5: one command accepts the features page in an empty folder`.

**FAILS IF** the command accepts with any one step's stand-in failing, or reports acceptance when the driver
could not run.

### Task 6: The acceptance run and the record

**Files:**
- Create: `docs/marketplace/wave-3-acceptance.md`
- Modify: `docs/marketplace/spend-log.md`, `docs/roadmap-to-launch.md`, `docs/backlog.md` (then run
  `python3 scripts/gen-backlog-page.py --self-test`)

**Interfaces:**
- Consumes: `accept_wave3` (Task 5), through the command line only.
- Produces: nothing a later task reads.

- [ ] **Step 1.** On master, after Task 5's merge, run `python3 scripts/check-explain-waves.py --wave 3
  --acceptance --world <a new empty temporary folder>`. This is the one local run of the instrument the plan
  asks for; `--run` stays CI's.
- [ ] **Step 2.** Write the record: the commit it ran against, the command, its whole output, and a person's
  reading of P6 (g). A tick without the commit is not a record.
- [ ] **Step 3.** Spend log, section *Wave 3*: the run rows, the checker's minutes
  (`python3 scripts/check-spend-log.py`), and two calibration rows — cuts J, K, M against 8.0 h priced, and
  component work against 6.5 h priced — each with its ratio and grade, beside the 2.11 this plan used.
- [ ] **Step 4.** Tick the roadmap step; mark points (1) and (3) of backlog #1047 answered, leaving (2) and (4)
  open for the checkers plan; run every `python3 scripts/check-*` step of `ci.yml`.
- [ ] **Step 5.** Commit: `Explain wave 3 Task 6: acceptance record at <commit>, calibration rows, ticks`.

**FAILS IF** the record names no commit, or the acceptance output it quotes does not end in the accepted line,
or either calibration row is missing when the checkers plan is dispatched.

---

## The three points spec §5 carried to the plan

| Point | Probe | What it showed | Owned by |
|---|---|---|---|
| 1. Every caller of the link function, and every reader of the seed name | a prototype of the page set on a copy; a read of each reader | five callers, four unchanged while no page set is given; the `href="None"` defect. Seed-name readers: `brief-compose.py`, `gen-backlog-page.py`, `gen-status-ask-page.py` (a suite literal), `check-reference-namespace.py`, the `explain-topic` skill, `shipping-sets.json`, two manifests. This plan renames none | Task 4; Task 3 |
| 2. The tray retry, and how the generator reaches the composer | a prototype build in an empty root, and the four P8 situations | composing into a private file with `--exclude` works; one seed retry gives a tray on the first page; in every situation of P8 (c) and (d) the page's checksum was unchanged and the exit code 1 | Task 3 |
| 3. Refresh reaching the failure mark | `mark_pages` on a copy with `features` in `SERVED_ROOT_PAGES` | the mark lands beside the page in the root. Read from the code, not run: with no runner the server answers 400 and marks nothing | Task 2 |

## Backlog #1047, its four points by name

1. **Q3, the composer failing with no tray to lose.** Answered by A″: Task 3, cases K5 and K6 (exit 0, a page
   without a tray), against K7–K10 (exit 1, page kept).
2. **Checkers spec C2.** Not this plan's. The checkers plan answers it.
3. **The template tree passes `check-features.py`, and one build runs that.** This plan runs it: Task 3, case
   K12, with stand-in goal files. Running it with no goal files is the checkers plan's (F19).
4. **A fact row for the CI step sentence.** The sentence is the checkers spec's. The checkers plan adds the row.

## Left ready for the checkers plan

- The subset already ships `check-features.py` and `check-anchors.py`, closed (pin W3-1).
- `wave3_world` and `WAVES[3]` exist; the checkers' targets join `WAVE3_TARGETS` and pin W3-2's list.
- `scripts/features-template.md` is the tree its situations start from.
- Not done here, on purpose: any edit to the two checkers, and the refusal with no goal files.

## Human steps

None before Task 6. In Task 6 a person reads the held words of P6 (g), and the record says who and when.

## Before every push

Every `python3 scripts/check-*` step of `ci.yml`, taken from the file; `check-review-recorded` for the branch;
`python3 scripts/check-plan-code.py --anchors .`; then, after the commit, `python3 scripts/check-ask-store.py
--base origin/master`, whose message must begin `ok — `.

## Post-Plan Gate

The checklist's steps (`docs/process-checklists.md` → *Post-Plan Gate Checklist*), review ids
`explain-w3-page-plan-r<N>-claude`, `-codex`, `-coordinator`. Reviewers are asked to REFUTE:

1. Every done item P1–P8, letter by letter, has a target that fails when that letter is not met, required by the
   end of Task 4, and a case in a named task.
2. No task consumes a name a later task produces (`python3 scripts/check-plan-task-order.py <this file>`).
3. With the root unset, no task changes this repository's features page beyond P7's exclusions.
4. In no ordering of composer failures can a page that has its tray be replaced by one that has not.
5. `seed_retry` leaves every `gen-backlog-page.py` outcome as it is today; the cases Task 3 lists change how they
   stand in for the rule, not what they expect of the page.
6. Every target is required by the task whose code first makes it pass, and by no earlier one.
7. The prices sum to 14.5 h and no task is unpriced.

## Choices the spec left open, and what this plan chose

| Choice | Chosen | Why | Kind |
|---|---|---|---|
| Where the seed-retry rule lives | one pure function in `brief-compose.py` | P7 (d) expects cut K to edit that script; two generators need one rule | structural |
| How `page_markup` learns which pages exist | a `with` block, `only_pages`, that puts the old value back | four callers stay untouched, and no build leaves its page set to the next caller in the process | structural |
| A missing `docs/backlog.md` | the refusal names its copy command too | the subset ships that template; without it a new reader meets a second refusal with nothing to do | structural |
| How the six suites' base counts are obtained | measured once at `WAVE3_BASE`, held in the instrument | the commit never moves, and running both sides would double the CI step | structural |
| P7's base commit | Task 1's own branch point, held as `WAVE3_BASE` | wave 2's base predates wave 2's cuts and would count their cases as new | structural |
| Where the template enters the map | Task 3, with the file | a map entry for a file not yet in the tree turns the shipping-sets check red | transitional |

## What was run for this plan, and what was not

**Run**, all on a scratch copy of this branch with a prototype of the three cuts, never in this tree: the three
§5 probes; the P8 situations; the refusal and its copy command; `--print-out`; the template against
`check-features.py`; the subset closure and the generator's closure; four suites (`page_markup.py` 336/336,
`gen-features-page.py` 80/80, `gen-backlog-page.py` 351/351, `explainer-serve.py` rc 0) and `regen-pages.py`
(169/170, the one case Task 2 changes). This plan holds no fenced code. Every output quoted in it was printed
by the command named beside it.

**Not run:** `check-plan-code.py --mutate`; `check-explain-waves.py --wave N --run`; the tray round trip in
jsdom; a live server's `/regenerate` for the features page; the nine settings of P2 (d); P6's own-words edits;
the edge pin's own check after the prototype (the generator's edge list was compared instead); anything round 1's
fold added — the private folder inside the page root, `only_pages`, `seed_retry`'s note, the held words, the CI
step's time. That a map
entry for an absent file turns the shipping-sets check red is read from wave 2's plan, not run.

## Self-review notes

- **Spec coverage**, by the task that makes the last observation true. P1 (a)–(c), (e) → Task 1; (d) → Task 3.
  P2 → Task 2 (`--print-out`) and Task 3 (the builds). P3, P4, P6 (a)–(f), P8 → Task 3. P5, P6 (g), P7 (d) →
  Task 4. P7 (a)–(c) → held from Task 1 on. §2 Run → Tasks 5 and 6. §5's three points → the table above.
- **Names.** `default_out`, `seed_retry`, `only_pages`, `page_absent`, `refresh_hook_installed`, `wave3_world`,
  `accept_wave3`, `WAVE3_BASE`, `WAVE3_BASE_COUNTS`, `WAVE3_CUTS`, `WAVE3_REQUIRED` are each produced once and
  consumed only by the same or later tasks. `WAVE3_HELD_WORDS` is empty from Task 1 and filled by Task 4.
- **Proportion.** This plan holds no function body.
