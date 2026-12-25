Reviewed head: d9b73065d92fd4ae048cc085cf2ebb43860701bf

# Explain wave 3, features page plan: round 5, Claude half

Method: the code was read, and cuts J, K and M were prototyped on copies of the subset's files in a temporary folder
with `HOME` inside it. No BLOCKER was found. One MAJOR and five MINOR findings follow.

## Findings

### CL-1 — MAJOR — Task 3, *Who loads the composer*, build steps 4, 5 and 7, case K15

**Claim.** Steps 4 and 5 decide *had* by `brief-compose.has_tray`. The guard paragraph says a composer that raises
while loading "must not take the page with it". K15 requires that with no composer, or one that raises on import,
"the page is still written trayless where none had a tray".

**What is true.** With such a composer there is no `has_tray` to ask, and the plan does not say what *had* then is.
Two implementations, both run with `--out` naming a page that has its tray and a composer that raises on import:

- `has_tray` taken from the composer with no guard: traceback, page kept. K15 then fails, because nothing is written
  where no page had a tray.
- The shortest guard that makes K15 pass (*no composer, so no tray*): exit 0, and **the page with its tray is replaced by
  one without it**. No case of K1 to K16 goes red: K7 to K10 and K14 all use a composer that loads, and K15 states
  only the half where no page had a tray.

Today's generator keeps the page on this input, so the second is a regression, and it is the loss spec P8 forbids.
The plan does not order it, which is why this is not a BLOCKER, but its cases lead a builder to it.

**Fix.** In step 4 add: *when the composer is absent or cannot be loaded, an existing page is treated as having its
tray unless the generator can show by its own reading that it has not; that ends as step 5.* Name how the generator
reads it (its own copy of the tray markers, pinned equal to the composer's by a case). Extend K15 for
`gen-features-page.py`: a page with its tray at the output, composer absent, then raising on import: `FAILED`,
exit 1, page bytes identical. Add both to the task's FAILS IF.

### CL-2 — MINOR — Task 3, cases K15 and K16

**Claim.** K15's page is "still written" with a composer that is absent or raises on import, and K16 repeats its three
output forms, two of them the root setting and the home folder, "with a composer that raises", expecting "the
output's folder there".

**What is true.** Without `--out`, `default_out()` loads the composer itself, to call `served_root`. A composer that is
absent or raises on import therefore ends the run with a traceback before anything is rendered, and no folder is
made. Run in both generators; `gen-backlog-page.py` does the same today, since its `try` catches only `SystemExit`.

**Fix.** K15: "with `--out`". K16: "a composer that loads and raises when it is run".

### CL-3 — MINOR — Task 3, build step 2; Task 2, J2 and Task 3, K13

**Claim.** The composer finds its tray source in the served root, so `--replaces` is not needed.

**What is true.** Not for a relative root when the generator is started from a subfolder. `served_root` accepts
`../docs/explainers` there, but the generator runs the composer with `cwd=ROOT`, where the same words name another
folder. Prototype, first build with the seed present: the backlog page got its tray; the features page was written
without one, exit 0. The nine settings of P2 (d) do not include this input, and all nine passed. A relative
`--exclude` or `--out` has the same fault.

**Fix.** In step 2: make the root, the output and the excluded page absolute before the composer runs, and pass the
absolute root in its environment. Add this input to K13 or K2.

### CL-4 — MINOR — Task 3, build steps 2 and 6

**Claim.** The composer writes `<private>/features.html`; step 6 replaces "the fragment, then the page".

**What is true.** The private fragment is always `features.fragment.html`. With `--out x.html` today's name beside the
page is `x.fragment.html`. The plan does not say the name changes on the way, and no case uses an `--out` whose name
is not `features.html`. The prototype works when the fragment is renamed.

**Fix.** Step 6: "the fragment, to `<output stem>.fragment.html`". Give one `--out` case another file name.

### CL-5 — MINOR — *The per-task footer*

**Claim.** "Two pins move with new functions and cases": the fixture-variation list and `expected_mutations.py`.

**What is true.** There is a third: the count in each script's docstring. `gen-features-page.py` declares 80 cases,
`gen-backlog-page.py` 351, `page_markup.py` 336, `brief-compose.py` 347 and `check-explain-waves.py` 315.
`scripts/check-selftest-counts.py` compares each with what the suite printed, and `ci.yml` runs it with `--jobs 4`.
A task that adds cases and moves only the two named pins goes red there. This is the R3 answer for Tasks 1 to 5:
that check, by name, unless the count moves in the same commit.

**Fix.** "Three pins", and name the docstring count and its checker.

### CL-6 — MINOR — Task 2, Step 2

**Claim.** The one comment to correct is the one above `SERVED_ROOT_PAGES` in `explainer-serve.py`.

**What is true.** `regen-pages.py` says the same in more places: the docstring of `mark_pages` ("every generator but
gen-backlog-page"), the note above the marker-directory case, and that case's own name, which gives
`gen-backlog-page` as the only generator without `DEFAULT_OUT`. All become false with cut J.

**Fix.** Add them to Step 2.

## R1 to R4

- **R1.** False statements: the footer's pin count (CL-5), the incomplete comment list (CL-6) and the tray-source
  sentence for a relative root (CL-3). The five `key_link` callers, `fragment_parts` turning a missing
  href into `None`, `xview_html` dropping a word without a link, `_seed_names` and its three notes, the
  `SERVED_ROOT_PAGES` comment, the `DEFAULT_OUT` case, the wave component counts and the two named manifest entries
  are as the plan says.
- **R2.** `seed_retry` with both halves: K4 made exactly one call, exit 0. Private folder and replace order: K2, K5 to
  K10 and K14 behaved as their rows say, page bytes identical where required and no private folder left. What broke
  is CL-1 to CL-4. `only_pages`: with no other page present the four key words stayed as plain text, no `/goals`,
  `/goal-tree` or `/backlog-table` href was left, and one line named the three pages not linked. With only `goals`
  removed, only its links went. With all three present the counts were 4, 4 and 5 and the line was not printed.
- **R3.** No task was found that turns master red if its pins move with it. Task 1: the red targets are outside
  the required list, so they do not fail the step. Tasks 2 and 3: the targets left for later stay red for a reason the
  later task removes, so none is met early. Task 4: `page_markup.py --self-test` stayed green on the prototype, 336 of
  336. Task 5 uses only what Tasks 1 to 4 make, and Task 6 is a record. The check that would go red is
  `check-selftest-counts.py` (CL-5). R3 was answered by reading and by the prototype, not by running CI.
- **R4.** Both ids are answered at the end. The change is a loosening by design: it opens the gate on a recorded
  convergence where master needed the marker deleted by hand.

## Held

- **A. Coverage.** Each spec requirement read has a task and a case, except P8 when the composer cannot be loaded (CL-1).
- **B. Facts.** See R1. No new load edge: `file_edges` in `check-shipping-sets.py` gives the same edges for
  `gen-features-page.py`, `gen-backlog-page.py` and `page_markup.py` before and after the prototype, the first
  already having the edge to `brief-compose.py`. So the plan is right to expect no edge pin to move.
- **C. Order.** See R3. `verify-2` checks out full history, so reading the wave 3 base commit works there. The wave 3
  subset closes with no gaps on a scratch copy of the map, and waves 1 and 2 still do.
- **D. Buildable.** Yes, apart from CL-1, CL-2 and CL-4.
- **E. Existing behaviour.** `--print-out` and the build agreed between the two generators at all nine settings of
  P2 (d). `--out` and `--fragment-only` still build. All links of today are drawn when their pages are present.
- **F. A stranger's project.** In a tree of only the subset's files a first build in an empty root exits 0, writes the
  page with its tray and its fragment, and writes nothing under `HOME`.
- **G. Price.** 14.5 × 2.11 = 30.6 hours, and 97 + 69 + 3 + 240 = 409: both as stated.

## Not checked

- **A.** The acceptance command of Task 5 was read, not prototyped.
- **B.** The plan's statements about its own earlier probes were not repeated one by one.
- **C.** The time of the wave 3 step on a CI runner, and `check-explain-waves.py --wave 3 --run`. No mutation run.
- **D.** The wording of the shipped template and K12 were not rebuilt.
- **E.** The full self-tests were not run in the real tree with the cuts applied. `gen-features-page.py --self-test`
  in the subset-only tree stops for want of this repository's ADR files, which says nothing about the plan. Page
  equality with the root unset (J7, M6) was not measured on this repository's own page.
- **F.** The tray's round trip in a browser, the refresh button through a running server, and whether the server's
  listing of a root minds a dot folder left by a killed run.
- **G.** The 2.11 ratio was checked as arithmetic only, not rebuilt from the log's rows.

## Loosening answers
LOOSENING-CHECK c648ae32c940: finding: an implementation dispatch now passes while .claude/plan-gate-pending still exists, when check-plan-gate-marker.py exits 0 and its last line begins FINISHED (a coordinator round on origin/master records each named plan's present bytes as converged); master refused every such dispatch until the marker was removed
LOOSENING-CHECK 87d62672d29a: finding: an implementation dispatch now passes while .claude/plan-gate-pending still exists, when check-plan-gate-marker.py exits 0 and its last line begins FINISHED (a coordinator round on origin/master records each named plan's present bytes as converged); master refused every such dispatch until the marker was removed

VERDICT: NOT CONVERGED
