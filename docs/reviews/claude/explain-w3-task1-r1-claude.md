Reviewed head: c2d812a27ed2d103c9bb2c0bc48ff4d136bed683

# Explain wave 3, page plan Task 1 — round 1, Claude half

Range: `1a9dbced6..c2d812a27`. All runs were made in a scratch clone with its own HOME. To test whether the red targets
can be met, I built a rough version of cuts J, K and M in the clone's `scripts/gen-features-page.py`, added the template
to the map and shipping sets, and ran each target's own fetch and rule on it. "Prototype" below means that build.

Severity follows the brief's definition to the letter: a target that reads MET while its spec item is false is a
BLOCKER, even when a careful Task 2-6 author would be unlikely to produce that tree.

## Findings

### CL-1 — BLOCKER — `w3-mutations-grew` never counts entries
- **Where:** `scripts/check-explain-waves.py`, `fetch_w3_mutations`, `w3_mutations_rule`.
- **Claim:** the target observes P7 (d), "at least one entry more than at the base commit for each cut that edits the script".
- **True instead:** "new" means "not byte-identical to a base entry". No length is compared, so a manifest may shrink.
- **Evidence:** in the clone I replaced five real manifests (`gen-features-page` 101 entries, `explainer-serve` 327,
  `regen-pages` 92, `brief-compose` 219, `page_markup` 172) with only 3, 1, 1, 1 and 1 prefixed entries, and set the pins
  to match. The suite output was supplied, with the new cases listed as passed. The real fetch and rule returned
  `(True, 'each cut added a mutation to each script it edits; every pin agrees')`.
- **Also:** renaming the `expect` of an existing entry to a prefixed case counts as a new entry.
- **Fix:** keep the base and current lengths in the observation. For each group (the two tray scripts together) require
  `now >= base + number of cuts that edit it`. Add red cases for a replaced entry and for a shrunk list.

### CL-2 — BLOCKER — `w3-links-present-only` checks one copy of a row that is shown twice
- **Where:** `w3_links_rule`, `rows = {int(m[1]): p for p in page.of("frag") ...}`.
- **Claim:** the target observes P5 (c), "Every backlog row shown links to that row on the backlog page".
- **True instead:** the dictionary is keyed by row number, so a later copy overwrites an earlier one. The template world
  has such a row: row 2 is shown under `beta-node` and again under `gamma-node`.
- **Evidence:** on the prototype's second build I replaced the FIRST copy of row 2 with `<div class="frag">#2 · </div>`
  (no title, no link). The rule still said MET. The same damage to the LAST copy was NOT MET.
- **Fix:** keep a list of pieces per number and require the text and the link of every one. Add a red case that damages
  the first copy only.

### CL-3 — BLOCKER by the letter, small — `w3-keeps-tray-page` accepts a failure with no reason
- **Where:** `w3_keeps_rule`, `any(ln.startswith("FAILED") ...)`.
- **Claim:** the target observes P8 (c) and (d), "exit 1, with the reason".
- **True instead:** any line starting `FAILED` is enough.
- **Evidence:** I set the output of all four kept-page runs to the single line `FAILED`. The rule said MET.
- **Fix:** require one `FAILED` line that names the page and says it was kept (the plan's build step 5 prints
  `FAILED — … kept as it was`), plus a red case with a bare `FAILED`.

### CL-4 — MAJOR — the decided replacement for "printed as passed" accepts a case that never ran
- **Where:** the decision in the brief for `explainer-serve.py`, `regen-pages.py` and `page_markup.py`.
- **Claim:** suite exits 0, the script's source holds the case's full name, and the output does not list it as failed.
- **A way it passes:** a case inside a function nobody calls. I added
  `def _never_called(case): case("explain wave 3 cut J: the page root is one", lambda: False)` to `regen-pages.py`. The
  suite exited 0 with `170/170 self-test cases passed`; the name was in the source once and in the output zero times. All
  three conditions hold for a case that would FAIL if run. A name in a comment, under `if False:`, or behind a skipped
  condition meets the same three conditions.
- **It can also be red on a correct build.** Names in these suites are often split over several source lines or built
  from an f-string. Of the existing `expect` texts, those not verbatim in the source are 183 of 365 in
  `explainer-serve.py`, 57 of 100 in `regen-pages.py` and 56 of 175 in `page_markup.py`. In no single string constant
  either: 27, 1 and 4.
- **What limits it:** the mutation sweep would report such an entry as surviving. That makes it MAJOR, but the target
  itself would still read MET, and the instrument does not run the sweep.
- **The current rule** cannot be met for these three scripts: their suites print no `  ok     ` line (0 measured in each;
  `gen-features-page` prints 80, `brief-compose` 352, `gen-backlog-page` 351). The decision is needed before Task 4.
- **Fix:** have the instrument apply each new cut J or M entry to a scratch copy, run that suite, and require a non-zero
  exit with that case listed as failed. That proves the case runs. Cheaper: make the three suites print passed names.
  If the source test stays, read string constants with `ast` and also require the tally to rise by the number of new
  names; that is weaker, since another added case can supply the count.

### CL-5 — MAJOR — P1 (c) can be false while its target and both workflow pins are green
- **Where:** `pin_red` / `step_runs`; the self-test cases `pin W3-1` and `pin W3-2`; `w3-closure`.
- **Claim:** the plan's row gives `w3-closure` items P1 (a) to (c); (c) says the CI job fails when the command fails.
- **True instead:** the target never reads `ci.yml`, and the self-test's pin reads only the `run:` line.
- **Evidence:** on the real `ci.yml` I added `continue-on-error: true` to the W3-1 step, then `if: false` instead.
  `pin_red` returned None (green) both times.
- **Known part:** backlog #1005 already files the pins as failing open on a reshaped workflow, and `step_runs` names
  `if: false`. Its docstring does not name `continue-on-error`.
- **Fix:** for the W3 steps, refuse `continue-on-error` and `if:` among the step's own keys, or fold this input into
  backlog #1005 and say in the plan's row that P1 (c) is held by the self-test only to that bound.

### CL-6 — MINOR — a red target that could not run leaves exit 0
- **Where:** `run`: `return 2 if req_not_run else 1 if (req_not_met or unreq_met) else 0`.
- **Claim (C):** a fetch that could not run gives NOT RUN and a failing exit.
- **True instead:** only for a required target.
- **Evidence:** one target whose fetch raises `NotRun`: not required, `0 met, 0 not met, 1 not run`, exit 0; required, exit 2.
- **Effect:** in CI any of the 13 red targets can stop running (no jsdom, say) with a green step until its task requires
  it. This is `run`'s behavior for every wave, so changing it touches waves 1 and 2.
- **Fix:** for wave 3 return 2 on any NOT RUN, or state the bound beside `WAVE3_REQUIRED`.

### CL-7 — MINOR — a killed child reads as red-as-expected, and a timeout leaves a grandchild
- **Where:** `w3_child`.
- **Evidence:** (1) a child that killed itself with signal 9 returned `(-9, '')`, and the rule given that said NOT MET,
  not NOT RUN. (2) A child that started its own child and passed a 2 s limit gave NOT RUN, but the grandchild was still
  alive (I ended it by pid). The generator starts `brief-compose.py`, so a hang there has this shape.
- **Fix:** raise `NotRun` on a negative exit code; start the child in its own session and end the group on timeout.

### CL-8 — MINOR — a rule that raises ends the whole run
- **Where:** `run`: `t.rule(obs)` is outside the `try` that covers the fetch.
- **Evidence:** a target whose rule raises `KeyError` made `run` raise it. No tally is printed and later targets do not run.
- **Effect:** the exit is non-zero, so nothing passes falsely. Older than this change, but 18 new rules rely on it.
- **Fix:** report it as NOT RUN with the exception's name, and make the exit 2.

### CL-9 — MINOR — the home-page comparison sets aside more than the self-test sentence
- **Where:** `W3_SET_ASIDE`, the pattern starting `⚠ The capitalisation`.
- **Claim (D):** the exclusions hide no real change. P7 (c) sets aside "the self-test sentence".
- **True instead:** the pattern removes everything from that sentence to `</p>`.
- **Evidence:** I added a new sentence after it in the "after" page. `w3_home_rule` said the pages were equal. In the base
  page the self-test sentence is the last one in its paragraph, so nothing is hidden today.
- **Fix:** end the pattern at `measured, it did.`

## Held

- **A.** On the prototype these read MET through their own fetch, on built pages: `w3-closure`, `w3-closure-generator`,
  `w3-template-shipped`, `w3-page-under-project-root`, `w3-out-flags`, `w3-no-tree-refusal`, `w3-own-words`,
  `w3-keeps-tray-page`, `w3-print-out`, `w3-root-settings`, `w3-links-present-only`, `w3-no-runner-refresh`,
  `w3-tray-on-first-page`, `w3-home-page-unchanged`, `w3-checkers-here`. `w3-suites-fresh`'s rule is met by the base
  suites' real output. Outside CL-1, CL-2, CL-3 and CL-5 I found no tree that is MET with its item false.
- **B.** At the reviewed head 12 of the 13 red targets, all but `w3-mutations-grew`, are red for the missing feature: the
  template is absent, the generator refuses `--print-out`, no copy command is printed, or the build ends
  `FAILED — brief-compose did not write …`. Twelve can be met:
  - `w3-template-shipped` was MET after adding the template to the map, to `installed_files` and to the component's
    files, with `expected_count` 2.
  - `w3-root-settings` caught a real fault in my first prototype: it wrote no `features.fragment.html`. With the file
    written, all nine settings agreed. That is rule (4) of backlog row 1077, so the two agree.
  - `w3-held-words`: one run's 46 pieces, held, were exactly the pieces of a second run in fresh worlds. The first world
    gave 44, the second 44, the union 46. Removing input words such as `docs` and `site` left whole paths like
    `docs/features.md` intact.
  - `w3-mutations-grew` is red because no cut has an entry yet. It cannot turn MET until the rule in CL-4 changes.
- **C.** A required target that cannot run exits 2. A fetch that crashes is NOT RUN. No process was left after my runs
  except the one in CL-7. All builds stayed in the scratch folder.
- **D.** In a checkout of 1a9dbced6: `gen-features-page` 80, `page_markup` 336, `regen-pages` 170, `brief-compose` 352,
  `explainer-serve` 573, `gen-backlog-page` 351, all exit 0. These equal `WAVE3_BASE_COUNTS`. The home-page comparison
  read equal at the head and on the prototype, over 45 nodes.
- **E.** `ci.yml`'s list equals `WAVE3_REQUIRED` and is compared by the self-test. By reading: a met target outside the
  list exits 1, and an unknown name in `--require` exits 2.
- **F.** The whole self-test, waves 1 and 2 included, passed: 340/340. The changed wave 1 and 2 lines are the page name
  passed to `serve_and_drive`, the known-waves text, the subset list in one case, and the renamed case, whose mutation
  entry was renamed with it.
- **G.** I applied all eight new mutations to one copy at once. Exactly eight cases failed, the P1 to P8 cases the entries
  name (332/340). `check-sweep-growth.py --base 1a9dbced6` reports growth 240.0 s against an allowance of 240 s. The row's
  "about 30 s" is the figure earlier rows use; one run here took 74 s with other work on the machine.
- **H.** No contradiction found with the spec, Tasks 2-6 or backlog row 1077. The exact copy command, the warning sign
  with `WITHOUT the Ask tray`, and keeping settings, status and size words all worked with the prototype. The warning
  text is the one `gen-backlog-page.py` already prints.

## Not checked

- **A.** I did not search every clause of all 18 rules by changing one input at a time; the probes above are the ones run.
- **B.** `w3-mutations-grew` was driven with supplied suite output, never with finished cuts. The prototype is not the
  plan's code: it does not cover every failure path of Task 3.
- **C.** I did not hang or kill a child inside each of the 18 fetches, only in `w3_child`. I did not trace every path a
  child opens, so "never touches the real home, port 7391 or the main checkout's `.claude`" rests on reading and on
  where files appeared.
- **D.** The suites were counted on this Mac only, not on the CI machine.
- **E.** No workflow was run, and the 15-minute cap is unmeasured, as the brief says.
- **F.** The targets of waves 1 and 2 were not run (`--wave N --run` was forbidden), only their self-test cases.
- **G.** Each new case was shown red for one removed behavior, not for every behavior its name lists. The mutations were
  applied together, not through `check-plan-code.py --mutate`.
- **H.** `docs/features.md` slugs such as `product` and `platform` were absent from the prototype's pages; whether Task 3's
  final wording uses one is not known.

VERDICT: NOT CONVERGED
