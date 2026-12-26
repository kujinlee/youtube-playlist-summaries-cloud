Reviewed head: c5e9cbe25b17fe21c41cb74ac10a7101bc2b21a7

# Explain wave 3 Task 2 (cut J), round 3, Claude half

First review of the tree joined with Task 1's final state and master (PR #804). The brief asked for refutation of
claims A to E. No finding was established, so no CL-n id is used (they would start at CL-20).

The behaviour runs under D used a throwaway clone at the reviewed head with HOME inside a temp folder.

## Findings

None.

## Held

**A. The three hand-resolved conflicts.**
- `scripts/sweep-growth.jsonl` (433 lines) and `docs/reviews/decision-scheme/decision-log.jsonl` (703 lines): compared
  as line multisets with both parents for merges b84c103e2, 5d4979cc3 and 44ffb43f8. No line missing and none extra;
  no line occurs twice at the head. After the last merge nothing was lost and one decision-log row was added.
- `scripts/check-shipping-sets.py`: `pin_verdict` over the tree's tracked Python files gives `(488,
  'cebd4237aeca497f')`, the pinned pair. The comments' sums, 485+1 and 486+2, reach it.

**B. What merged without a conflict.**
- `check-plan-code.py --anchors .`: every anchor resolves exactly once (126 manifests, 10914 entries).
- The pin in `expected_mutations.py` equals the manifest's length for every manifest compared (125; the sweep-costs
  manifest was left out of that comparison).
- All 9 cut J mutations (7 in gen-features-page, 1 in regen-pages, 1 in explainer-serve) name a case that its suite
  printed as `ok`.
- ci.yml's wave 3 `--require` list and `WAVE3_REQUIRED` hold the same six ids in the same order.
- Fetch and rule called directly, target by target: MET for w3-closure, w3-closure-generator, w3-print-out,
  w3-checkers-here and w3-home-page-unchanged. Every other target run is NOT MET, so none of them trips the ratchet.
- w3-print-out is MET for the right reason. It turned NOT MET on three changed trees: the home-folder path in place of
  `served_root` (7 of 9 settings differ), a `mkdir` added to `--print-out`, and the base commit's generator (9 of 9).
- Suites: gen-features-page 91/91, regen-pages 172/172, explainer-serve 574/574, each with as many `ok` lines as cases;
  sweep-costs 68/68. `check-selftest-counts.py --only` passes for gen-features-page, regen-pages and
  check-explain-waves. `check-fixture-variation.py` passes.

**C. Sweep cost and budget.**
- `sweep-costs.py --fit`: rc 0; 8090 of 8280 s, and 4075 of 4080 s on the "other" schedule (the known 5 s).
- `check-sweep-growth.py`: rc 0, 831.5 s against 832 s allowed. Against Task 1's branch as base: 411.4 s against 412 s,
  so it stays green after Task 1 merges.
- The declared seconds match the model: 101 x 2.75 + 5.4 + 7 x 4.8 + 83 + 11.7 = 411.4. gen-features-page's 4.8 s is
  marked ESTIMATE in its source note, derived from a local suite time of 4.1 -> 9.4 s; it is not a CI measurement.

**D. Behaviour.**
- At two distinct roots, `--print-out`, `generated_page("features")` and the build's `wrote` line name the same
  `<root>/features.html`. The page and its fragment appear there and the home folder stays empty.
- `regen-pages.py --page features` with a root set and the clone's `origin/master` at the reviewed head: rc 0, page under
  the root, no `explainers` folder under home. With a `docs/features.md` that declares no nodes on that master: rc 2,
  the marker `features.html.regen-failed` beside the page under the root, the older page kept. Repaired: rc 0, marker gone.
  With a root holding no page with an Ask tray: rc 1, no page, the marker under the root, nothing at home.
- Root unset: w3-home-page-unchanged is MET (45 nodes, equal to 1a9dbced6).
- Note, not a finding: `regen-pages.py` runs the generator from a copy at `origin/master`. Until this merges, this
  branch's `regen-pages.py` with a root set therefore runs master's generator and writes the page under home. I saw
  that, then repeated the run with master at this head, and the page went to the root.

**E. Comments and documents.**
- The changed comments in gen-features-page, explainer-serve (`GENERATED_DIR`, `SERVED_ROOT_PAGES`), regen-pages
  (`mark_pages`, the marker-directory note) and `bootstrap-explainers.sh` agree with the code. Only gen-goals-page and
  goal-tree still assign `DEFAULT_OUT`, as they say.
- A search of scripts, hooks, skills and living documents for `DEFAULT_OUT`, `~/explainers/features` and
  `EXPLAINER_SERVE_ROOT` found no statement that this task made false.

## Not checked

- A: `check-shipping-sets.py --self-test` was not run (about 285 s); only the pin was recomputed.
- B: the fetches of w3-suites-fresh and w3-mutations-grew were not run. CI requires w3-suites-fresh, so that it is MET
  on this tree is unproven here. `check-explain-waves.py --wave 3 --run` was not run, nor any mutation: that the nine
  cut J mutations go red is not shown, only that their anchors and case names bind.
- B: PR #804's own changes (planning job, ci-capacity, gates-for-pr, sweep-red-alert) were not reviewed as code; only
  their meeting points with this task were.
- C: gen-features-page's price on a CI runner, and the real length of the wave 3 step against its 15 minute cap.
- D: the live server's Refresh button was not pressed; its path was covered through `regen-pages.py` and the
  explainer-serve suite.
- E: older review documents, plans, specs and backlog rows were left out of the search.

VERDICT: CONVERGED
