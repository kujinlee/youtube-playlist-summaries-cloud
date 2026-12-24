# explain-w2-t15 — round 1 fold (coordinator)

Reviewed head 635389ba4; fold base 2907425ee. Halves: `docs/reviews/codex/explain-w2-t15-r1-codex.md` (CX-1..7) and
`docs/reviews/claude/explain-w2-t15-r1-claude.md` (CL-1..8). Every accepted finding has a case that goes red without its
fix; each new mutation was killed by hand on a `git archive HEAD` copy (scratchpad) via the case its `expect` names
(18 of 18: the 14 new ones and the 4 re-anchored — 125, 171, 172, 184).

| Finding | Verdict | Changed (file:line at the fold head) | Evidence |
|---|---|---|---|
| CX-1 BLOCKER (sweep row short) + CL-5 | accepted | `scripts/sweep-growth.jsonl` last row: 629 -> 1050 s | at the reviewed head the guard computed 630 s against 629 (1 s REFUSED); +14 mutations x 30 s = 1050; `check-sweep-growth.py --base 3aa99fc3e` and `--base origin/master` both "OK — covered by the allowance" after commit (the guard reads committed blobs only) |
| CX-2 HIGH (`w2-suites-fresh` scope) | **declined** | — | `fetch_suites_fresh` (`scripts/check-explain-waves.py:1948`) scopes to `WAVE2 - SUBSET` since af06296e1 (Task 6), not this diff; its docstring states the scope ("the subset's own, beyond wave 1's"). Widening it changes the population of a W-5-required target — a spec/scope question for the coordinator to FILE, not Task 15's fix |
| CX-3 HIGH (page named, no file) | accepted | `check-explain-waves.py:1435` (`made`), `fetch_under_root` + `accept_wave2` item 2 | case "r1 CX-3: w2-page-under-project-root — a page named inside the root with NO file at it is NOT MET…"; two mutations |
| CX-4 HIGH (start that raises leaks a daemon) | accepted | `check-explain-waves.py:263` (`served()`: start inside `try`) | case "r1 CX-4: a server start that RAISES…" |
| CX-5 MEDIUM (generator NotRun) | accepted | `check-explain-waves.py:2495`, `:2502` | items 2 and 3 NOT RUN, rc 2; case "r1 CX-5: a generator that did not finish…" |
| CX-6 MEDIUM (sent prefix) | accepted | `check-explain-waves.py:1529` (`sent_note`) | the whole word or the word + "."; case "r1 CX-6…"; 171/172 re-anchored |
| CX-7 MEDIUM (driver shape) | accepted | `check-explain-waves.py:1816` (`DRIVE_KEYS`), `:1821` | exactly one object, exactly the four keys, body None or str; case "r1 CX-7…"; three mutations |
| CL-1 MEDIUM (home page written) | accepted | item 2 `home_page` in `accept_wave2` | case "r1 CL-1 / CX-3…" |
| CL-2 LOW (outlived port) | accepted | `check-explain-waves.py:2523` | case "r1 CL-2: a port still answering after the teardown…" |
| CL-3 LOW (OSError) | accepted (OSError part) | `:2471` item, `:2491` setup | NOT RUN per item, CANNOT RUN in setup; the `getattr(iso, "CannotRun", NotRun)` remark is moot (iso is never None there) |
| CL-4 LOW (gen rc 1, page written) | accepted | item 3 `gen` | case "r1 CL-4…" |
| CL-6 LOW (W-5 timing comment) | accepted | `.github/workflows/ci.yml:1050` | comment-only: 81 s was measured BEFORE the tray target ran |
| CL-7 LOW (jsdom transitive) | accepted | `scripts/explain-tray-drive.mjs:21` | comment-only: reached via `jest-environment-jsdom`, hoisted; a change makes it exit 2 |
| CL-8 LOW (empty body served MET) | accepted | `check-explain-waves.py:1889` | `bool(body)`; case "r1 CL-8…"; 184 re-anchored |

Counts: 264 -> 274 cases (docstring updated); 192 -> 206 mutations (`expected_mutations.py`). Live check, temp HOME and
TMPDIR, the owner's 7391 untouched: `--wave 2 --run --require <the W-5 list>` → "13 met, 0 not met, 0 not run", rc 0.

## Bet for round 2

The fold closes every accepted finding without opening a new one in `accept_wave2`'s rc arithmetic: round 2 finds no
defect in the item/rc path these fixes touched (CX-4, CX-5, CL-2, CL-3). **Fails if** round 2 reports a finding caused
by this fold's own change to `served()` or `accept_wave2` (that would be one of two consecutive fix-caused rounds — the
thrashing shape).
