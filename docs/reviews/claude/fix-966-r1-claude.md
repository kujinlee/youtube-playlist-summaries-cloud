Reviewed head: 1aa6f185ae377b329197c2964f14c5e5c4464c0e

# fix-966 (Standing pages block on the explainer index) — round 1, Claude half

Subject: `git diff origin/master...HEAD` on branch `fix-966-standing-block` — `index_html` / `_index_row` in
`scripts/explainer-serve.py`, four `966:` self-test cases, five new mutations (three re-bound) in
`scripts/mutations/explainer-serve.json`, backlog row 966.

Acceptance (backlog #966 FAILS IF): a page in `REGENERABLE`, or the transcripts page when one is registered, is
missing from the block, or a dated page appears in it.

## Gate run

`python3 scripts/explainer-serve.py --self-test`: first run 566/567 — `[FAIL] ⛔ review r2 X2: two overlapping
Refresh clicks BOTH answer within the bound …`, a timing case in the Refresh path that this diff does not touch,
run while many other agents were loading the machine. Re-run unchanged: **567/567 passed, rc=0**. Treated as a
load flake, not a regression of this branch. Full mutation sweep not run (per brief).

## What I tried to break (refute, not confirm)

- **Missing from the block.** The block iterates `REGENERABLE` itself, built or not, so a registered page with no
  file is still listed ("not built yet"). /transcripts is appended under the exact guard the old paragraph used
  (`TRANSCRIPT_MODULE is not None and _resolves_inside(...)`), so registered-but-not-installed still shows no
  link — unchanged behaviour, still covered by the existing transcript case whose mutation was re-bound.
- **Dated page in the block.** Only possible if a `REGENERABLE` key itself matches `DATED` (Info 4 below).
- **Standing page in the dated list.** The dated list is filtered by `DATED.match`, so no.
- **Escaping.** All three lists go through `_index_row`: href via `urllib.parse.quote` (leaves only
  `A-Za-z0-9_.-~/`, so `"`/`<` cannot break out), label via `page_markup.escape`. The /transcripts row is a
  constant. The re-bound escape mutation now covers every list at once.
- **The four `966:` cases, each tried against a broken fix:**
  - Block spelled from the on-disk undated names instead of the table → case 1 sees `/dashboard.html` and loses
    `/beta-page.html` → red. Block hard-coded to alpha/beta → the identity case (second runner, `gamma-page`)
    → red. Block lists only BUILT pages → `beta` missing → red. `registered` computed without `.html` → alpha
    appears in the undated list → red. Block placed after the dated list → the `pos[0] < pos[1]` term → red.
  - `built_966` matches `alpha-page</a><span> · <time>` — only the Standing row's label lacks `.html`, so the
    string cannot be satisfied by the "other" list; a constant-`None` or `0.0` mtime goes red. No ambient pass found.
- **The five new mutations.** Each dies for the reason its name claims: `[] and [...]` empties the registered rows
  (case 1 and identity case); dropping the `DATED` filter puts `alpha`/`dashboard` in the dated list; dropping
  `n not in registered` puts `alpha` in the undated list; `[].append` drops /transcripts; `get(..., 0.0)` dates
  `beta`. The two re-bound transcript-guard anchors resolve to the moved `if` line.
- **Old-index regressions.** Existing substring cases (`"backlog-table.html" in index_html(...)`, the retired-page
  cases, fragments excluded, "No explainers yet" on an empty root) still hold; nothing outside this file parses
  the index (grep for `No explainers yet` / `Newest first` / `index_html(`).

## Findings

### L1 (Low) — "No explainers yet." under "Dated pages" is now false whenever the block is non-empty
`scripts/explainer-serve.py:1501` — `body = "\n".join(dated) or "<li><em>No explainers yet.</em></li>"`.
Failure scenario: an install with its four standing pages built and no dated brief yet renders "Standing pages:
backlog-table, goals, features, goal-tree" and directly beneath it "Dated pages — No explainers yet." The
placeholder was written when the list held every page; it now describes only the dated list.
Fix: "No dated pages yet." (the existing case at `:7120` asserts the substring "No explainers yet" — update it
with the wording, it is the case that kills a dropped placeholder).

### L2 (Low) — the third `966:` case's name claims the dated list "says so", the lambda never looks
`scripts/explainer-serve.py` (third `case("966: with no transcripts registered …")`) asserts
`sections_966(pages=[("alpha-page.html", 9.0)])[1:3] == ([], None)`: an empty href list, which a dated `<ul>`
with NO placeholder at all also produces. The placeholder is in fact guarded, by the older case at `:7120`, so
nothing is unprotected — but the name states an observation the case does not make.
Fix: assert the placeholder inside `<ul id="dated">`, or drop "the dated list says so" from the name.

### L3 (Low) — the "Other undated" list is described as "archives and retired pages", naming `dashboard`, which can never appear there
`scripts/explainer-serve.py:1486-1492` (docstring: "an archive or a retired page (`dashboard`,
`work-lines-archive`)") and the heading text at `:1529` ("archives and retired pages"). `dashboard.html` is in
`RETIRED_FILES` (`:590`), so `explainers()` excludes it via `classify` and it is never listed; its archive is
`dashboard-archive.html`. On the owner's real root today the list would hold `dashboard-archive.html`,
`work-lines-archive.html` and `frag-plan-mode-question.html` — the last is neither an archive nor retired, so the
heading's framing is already wider than its members. The fixture's stray is also named `dashboard.html`, a name
the real server would never list (harmless: `pages=` bypasses `classify`).
Fix: docstring example `dashboard-archive`; heading "Not rebuilt by the page runner — archives and one-off pages,
newest first."; optionally rename the fixture stray to `dashboard-archive.html`.

### I4 (Info) — a `REGENERABLE` key that matches `DATED` would sit in the block AND the dated list
`scripts/explainer-serve.py:1494, 1500`; `_runner_tables` (`:390-391`) only requires a key to be a non-empty
string. A runner registering `2026-01-01-x` would put one page in both lists — the FAILS IF's "a dated page
appears in it". The runner is trusted and no real key is dated, so not worth code now; if wanted, refuse a dated
key in `_runner_tables` (one clause, one case).

### I5 (Info) — on a custom `EXPLAINER_SERVE_ROOT`, the block lists built pages as "not built yet" with links that 404
Generators write to `GENERATED_DIR` (`~/explainers`, `:529`), the index takes times from the SERVED root's
`page_list`. With `EXPLAINER_SERVE_ROOT` set elsewhere, each registered page is listed "not built yet" and its link
404s at that root. Before this branch such pages were simply absent. Consistent with what that server can
serve, and the default root (`~/explainers` → `docs/explainers`) is unaffected; noted only so the wording is a
known bound.

## Verdict

No BLOCKER, High or Medium. The acceptance clause holds by construction and is pinned by cases that go red
against each broken variant I could build; the three Lows are wording, one case name, and a docstring example.

VERDICT: CONVERGED
