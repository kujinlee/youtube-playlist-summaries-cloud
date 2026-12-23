# explain-w2-t15 — round 2 fold (coordinator)

REVIEW GAP: claude — alternation (round 2 is the Codex half; the prose below said it, without the line the check reads, added at round 4)

Reviewed head bdd44b40f (review f396e807e); fold commits b89c5203c and 873c6b7bf. Half: `docs/reviews/codex/explain-w2-t15-r2-codex.md`
(CX-1..4; round 2 is Codex's turn, the Claude half skipped by alternation). Every accepted finding has a case that goes red
without its fix. Each new or re-anchored mutation was killed by hand on a `git archive HEAD` copy (git-inited, scratchpad),
with the case its `expect` names going red and the run reaching its summary line: **15 of 15**, i.e. the 12 new ones and
the 3 re-anchored (69, 81, 195). An unmutated control copy in the same setup fails the same 20 cases every mutant shows on
top of its own. Those 20 come from the long scratchpad TMPDIR (path truncation) and pass 279/279 under a short TMPDIR.

| Finding | Verdict | Cause: round-1 fold | Changed (file:line at the fold head) | Evidence |
|---|---|---|---|---|
| CX-1 HIGH (item 6 runs only the wave-2-only suites) | accepted | **no**: the scope dates from af06296e1 (Task 6); round 1 declined it as CX-2 for the W-5 target, which this ruling leaves as is | `scripts/check-explain-waves.py:2045` `_shipped_suites` (WAVE2 ∪ SUBSET), `:2054` `fetch_every_suite` (one world, `ACCEPT_ALLOW`), `:2551` `WAVE2_OTHERS` item 6 | case "r2 CX-1: item 6 runs every shipped suite…"; `fetch_suites_fresh` (W-5 `w2-suites-fresh`) unchanged; mutations 206–208 |
| CX-2 HIGH (a start that raises leaves a daemon) | accepted | **yes**: round 1's CX-4 fix sent `--stop` after a raising start, but a daemon that binds AFTER that stop, or a failed `--stop`, still survived | `:256` `served()` keeps `os.stat(tree)` from before the start; when the start raised or `--stop` failed, `:329` `end_owned` SIGTERMs, then SIGKILLs, and waits for every process whose cwd is inside the tree (`:308` `owned_pids`, lsof cwd verified by device/inode), and names any survivor as NotRun | cases "r2 CX-2: a start that times out before its daemon binds, and a --stop that fails…" (the delayed fork binds 1.0 s later: no process left, port silent) and "r2 CX-2: end_owned signals each owned pid…"; mutations 209–212 |
| CX-3 HIGH (item 7 serves a file item 2 did not accept) | accepted | **no**: at 2907425ee item 2 already read the reported path (`WROTE`) while `serve_and_drive` read the fixed `<root>/backlog-table.html`. Round 1's CX-3 added `made` to item 2 only, so it neither caused this gap nor closed it | `:1956` `serve_and_drive(page=)` → `same_page` (`os.path.samefile`), `:1983` `served_rule` NOT MET unless the page item 2 accepted IS the file served | case "r2 CX-3: item 7 judges the page item 2 accepted…" (reported A beside a stray backlog-table.html: item 2 MET, item 7 NOT MET; no page named: item 7 NOT MET); mutations 213–214. The r1 CL-4 stand-in now reports its wrote line, so it still models a named page |
| CX-4 MEDIUM (three OSError boundaries) | accepted | **yes**: round 1's CL-3 caught OSError in setup and in each item's fetch, but missed the generator run, the serve and the items' scratch | `:2600` the generator, `:2618` the serve, `:2626` the scratch: each a named NOT RUN, rc 2 | case "r2 CX-4: an OSError running the generator…" (its three acceptances run INSIDE the case, so a removed catch is a red case and not a raise that ends the suite; 873c6b7bf); mutations 215–217 |

Counts: 274 -> 279 cases (docstring updated); 206 -> 218 mutations (`expected_mutations.py`). Anchors re-bound: 69 and
81 (`end_owned` now repeats their text), 195 (follows `started`/`tree_id`).

**Live check**, temp HOME and TMPDIR, the owner's 7391 untouched, no listener left: `--wave 2 --run --require <the W-5
list>` → before the fold (f396e807e) "13 met, 0 not met, 0 not run", rc 0, **115 s**; after (873c6b7bf) the same, rc 0,
**127 s**. That path runs `w2-suites-fresh` and not done item 6, so most of the 12 s is noise. Done item 6 measured on
its own: the old fetch ran 3 suites in **18 s**; `fetch_every_suite` runs 9 suites in **85 s** (ask_answerer 4,
backlog_vocab 0, brief-compose 4, check-docs 0, explainer-serve 0, fixture_git 0, gen-backlog-page 4, page_chrome 0,
page_markup 0), and the rule is MET.

**Round-2 bet: FAILED.** It said round 2 would find no defect caused by the round-1 fold's change to `served()` or
`accept_wave2`. CX-2 (in `served()`) and CX-4 (in `accept_wave2`) are both round-1 fixes that were left incomplete. That
makes one fix-caused round. It is not yet the thrashing shape, which needs two consecutive fix-caused rounds in one
component.

## Bet for round 3

This fold's own changes (`end_owned`/`owned_pids`, the `served()` teardown condition, `same_page`, item 6's population,
the three OSError catches) open no new defect. **Fails if** round 3 reports a finding caused by any of them. That would be
the second consecutive fix-caused round in this component (`served()` / `accept_wave2`), the thrashing shape that arms
Phase 6.
