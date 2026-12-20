Reviewed head: e9c9012b6

# explain-w2-t6, round 1, Claude half (adversarial)

Subject: wave-2 plan Task 6, with its two coordinator amendments of 2026-12-19. Diff `a68e18ce7..e9c9012b6`
(6 files: `scripts/check-explain-waves.py`, its manifest, `expected_mutations.py`, `sweep-growth.jsonl`, `ci.yml`,
the plan).

## What was run (at e9c9012b6, in the worktree, read-only except this file)

| Check | Result |
|---|---|
| `check-explain-waves.py --self-test` | 205/205, rc 0, 34.6 s |
| `check-explain-waves.py --wave 2 --run` | 5 met, 8 not met, 0 not run; 78 s; rc 1 (MET guards outside `--require`, the ratchet, as designed) |
| manifest length vs `expected_mutations.py` | 140 = 140 |
| all 19 new mutations, applied by hand to a `git archive HEAD` copy, whole self-test per mutant | **19/19 killed, each by exactly ONE failing case, the case its `expect` names** |
| `check-plan-code.py --anchors .` | every anchor resolves once (121 manifests) |
| `check-sweep-growth.py --base a68e18ce7` | growth 570.0 s, allowance 570 s, OK |
| `check-docs.py` | OK |
| `ci.yml` | W-5 is in job `verify`, whose checkout has `fetch-depth: 0` (line 100); job cap 30 min, W-5 adds ~80 s |

The red-before verdicts at this head, each for its own reason or for cut E by name:
`w2-closure` `1 gaps` (`scripts/check-features.py`); `w2-closure-generator` 2 outside (check-anchors,
check-features); `w2-no-backlog-refusal` a Traceback on the missing backlog (NOT cut E: it dies before the load);
`w2-page-under-project-root`, `w2-no-foreign-content`, `w2-tray-on-first-page` cut E by name; `w2-suites-fresh`
`gen-backlog-page.py` rc 1 on a FileNotFoundError (its real-backlog cases); `w2-goals-refuses-missing` rc 0,
`wrote fragment` (the spec §4 finding 8 silence). After Task 7, each of the three cut-E ones has its own reason to
stay red: the planted `SUMMARIES` has 52 keys in rows 1..80 (the fixture backlogs' range), so markers would show;
the page goes to `$HOME/explainers`; the page has no tray.

**The 452/533 class, re-measured.** I re-ran `fetch_home_unchanged` and kept both pages. Each has 741 row
articles; `page_facts` reads 533 summaries. The 208 not read are rows with no index-table row (closed rows,
`<article class="item" data-sev="done">`). I checked whether any of them renders a summary anywhere: of the 70
`SUMMARIES` keys, 15 belong to those rows, and none of the 15 texts occurs in the page (raw or HTML-escaped).
So 533 is every summary the page renders, not a subset. Groups: 7 read = 7 `<section class="grp">`. Edges: 6 read
= the 6 mermaid `--&gt;|…| itemN` lines, and the other 5 (before) / 10 (after) `--&gt;` occurrences are prose
inside `<code>` spans. No second instance of the class found in `page_facts`.

The world (point 4): the red-before targets run `world.bindir/python3` with `world.env` and
`EXPLAINER_SERVE_ROOT=<base>/tree/docs/explainers`, beside `<base>/world`, so HOME and the page root do not
overlap. The guards run in a tracked-file copy with `HOME=<copy>/home` (`_env`), which is what the spec intends
("in this repository"). `git archive 1b995b75` reads the repository's history, which is what done item 8 needs.
I found no read of the real HOME.

## Findings

**MEDIUM-1 — `w2-no-foreign-content` passes when nothing was planted.** `foreign_rule`
(`scripts/check-explain-waves.py:1473-1497`) never looks at `obs["planted"]`. It prints the planted names but
does not require any. Run with `planted: []` and two clean pages of different rows, it returns
`(True, 'no marker in either page (nothing planted), …')` (run). `PLANT_LITERALS` (:1435-1449) skips silently any
literal that is not a module-level dict/list by that name. Two ways this happens:
(a) Task 10 deletes the five literals. Task 10's Files list does not include this script, and its behaviour 1
wants the marker planted "in every key of this repository's data file". After Task 10 the plant reaches nothing,
the target is MET with no marker anywhere, and Task 10 adds it to W-5. The spec's first mutation ("ship this
repository's data file") then survives on the marker clause. The row-number and title clauses cannot see it either:
the fixture rows 1..80 keep their own titles, and only this repository's summaries would appear.
(b) Today, a rename or retype of one literal drops it from the plant with no failure.
Fix: NOT MET (or NotRun) unless `obs["planted"]` holds every content source the spec names. Add a self-test case
with `planted: []` and clean pages.

**MEDIUM-2 — four fetches plant into the generator's literals. Spec §5 says "in the data", and no later task
re-points them.** `fetch_g3` (:1827), `fetch_goals_reads` (:1858), `fetch_goals_refuses` (:1876) and
`fetch_group_claims` (:1891) all rewrite `scripts/gen-backlog-page.py`. Plan Task 9 moves the three readers to
`docs/backlog-page.json`. Its Files list allows edits to this script only "if the re-measure step below finds a
closure set that moved" (plan :889-891), and it says "W-5 already requires the three guards; confirm MET".
Under that plan:
- At Task 9's head the three guards' planted runs no longer reach the readers. `check-anchors.py` and
  `check-group-claims.py` exit 0 on the plant, and the goals chip is absent. W-5 goes red.
- The first amendment says "Task 9 (behaviour 5) turns it green" for `w2-goals-refuses-missing`. As built, that
  cannot happen. `_emptied` empties the generator's `ROOTS`/`DEPENDS`, which `gen-goals-page` no longer reads, so
  the target stays rc 0 and red. Once Task 10 deletes the literals, `_emptied` raises NotRun.
The guards fail loudly, not silently, so this is a plan-sequencing defect and not a false pass. But the amendment
states something about Task 9 that the code makes false. Verified by reading the four fetches and plan Tasks 9–10.
The Task-9 consequence is a projection and was not run: Task 9 does not exist yet.
Fix: either make each fetch plant into whichever source holds the content (the data file when present, else the
literal), or amend Tasks 9 and 10 to name the re-point and add this script to their Files lists.

**LOW-1 — `w2-goals-refuses-missing` accepts a crash as a refusal.** `goals_refuses_rule` (:1629-1634) needs rc ≠ 0
and the text `ROOTS` or `DEPENDS` anywhere in the output. This was run:
`goals_refuses_rule({"rc": 1, "out": "Traceback …\nKeyError: 'ROOTS'"})` → `(True, "rc 1 — KeyError: 'ROOTS'")`.
The spec's word is "refusal", and the neighbouring `no_backlog_rule` rejects any `Traceback`. A realistic route is a
reader still doing `_gbp.ROOTS` after Task 10 (`AttributeError: … 'ROOTS'`). `w2-goals-still-reads` would also go
red then, so this is LOW. Fix: `"Traceback" not in out`, plus a self-test case using a traceback that names ROOTS
(the existing case's bare `"Traceback"` does not name ROOTS, so it cannot catch this).

**LOW-2 — `page_facts` edges drop the relation.** In the real `1b995b75` page, I changed
`stable_blob_addressing --&gt;|deleted by| item20` to `|survives it|`: `facts_diff` → `[]` (run). This matches the
plan's interface (`edges: frozenset[tuple[int, str]]`), so it is not a deviation from the plan. But the relation
belongs to each `DEPENDS` value that Task 10 moves, and the spec's "dependency-map edges differ" would most
naturally include the label. Fix (optional): `(row, root, relation)`.

**On the two amendments (point 1 of the brief).** Splitting `w2-goals-still-reads` keeps both of the spec's
observations: clause 1 is a guard in W-5, and clause 2 is a red-before target. The split itself weakens nothing.
Its weakness is the Task-9 claim (MEDIUM-2). The `bound_pending(EVERY_ROW)` wrapper changes only how the "after"
side reads the old backlog. The spec's sets are all still compared, 741 rows were read with rc 0, and the module is
imported before the bound but evidently reads the rule at call time (rc 0, 533 summaries equal). Neither amendment
narrows the FAILS IF.

No BLOCKER or HIGH. Two MEDIUM.

VERDICT: NOT CONVERGED
