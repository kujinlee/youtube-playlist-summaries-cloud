# Round 1 — `comp-suite-s1` — coordinator — ⟳ NOT CONVERGED (both halves); 1 shared MEDIUM fixed, 1 LOW fixed, 2 LOW declined

```yaml
round: 1
fixes_nontrivial: true
subject: comp-suite-s1
halves:
  codex: ran
  claude: ran
findings:
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: regen-pages, disposition: fixed}
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: regen-pages, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: regen-pages, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: rename-falsifiers, disposition: declined}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: backlog-restatement, disposition: declined}
```

Subject: branch `comp-suite-s1-names`, plan `docs/superpowers/plans/2026-12-09-comprehensibility-suite.md` Tasks 1-3,
spec `docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md` §4/§6. Both halves reviewed `46226a30`
(Codex: `docs/reviews/codex/comp-suite-s1-r1-codex.md`; Claude: `docs/reviews/claude/comp-suite-s1-r1-claude.md`,
verdict recorded by `scripts/record-review-verdict.py`). Filed in `3a9065c1`; the fold is `45d780cf` + `ede7fdd9`.

## R1-CX-M1 = R1-CL-M1 (shared) — `PAGE_SOURCES["goals"]` omits `docs/goal-threads.md` — FIXED

`gen-goals-page.py` `main` returns CANNOT RUN without `DOCS / "goal-threads.md"` and passes its text to `collect`
(every node's owner requests), yet `/_stale` watched `docs/features.md` alone for `/goals`.

- **Red first.** New case `⛔ /goals is STALE when docs/goal-threads.md is newer than the page and docs/features.md
  older (and fresh when both are older)`: a fixture world writing both files independently of the map, the verdict
  from the server's own `source_mtime` / `watchable` / `stale_verdict` over the real `PAGE_SOURCES["goals"]`. Before
  the fix: got `['fresh', 'fresh']`, want `['stale docs/goal-threads.md', 'fresh']` — 132/133. After adding the
  source: 133/133. Bound stated in the case: the handler's one-line `max(...)` is restated, not driven.
- **Docstring corrected**: "nothing else reads that file" was false; it now says the goals page reads it too, is not
  rebuilt on the edit, and its `/_stale` banner marks it behind until the next merge rebuilds every page.
- **Not done (Claude's optional half):** adding `goals` to `pages_for`'s threads-edit branch. Every rebuild is from
  `origin/master`, so an edit-time rebuild of `/goals` shows nothing new until merge; the banner is the honest signal.
- **Mutation** `goals stops watching goal-threads.md, …` (anchor: the list literal; a first anchor on the whole line
  repeated the re-anchored roadmap entry's and the manifest loader refused it — fixed in `ede7fdd9`). Killed by hand
  on a copy by its named case ALONE (rc 1, 131/132 — the copy has one fewer case, a tree-only one). The two entries
  anchored on the old one-source line were re-anchored and re-killed: `goals watches the roadmap again` (its named case
  + the new AST case), `a page declares a source that does not exist` (its named case + both goals cases).
  Pin `scripts/regen-pages.py` 69 -> 70; declared count 131 -> 133; `scripts/sweep-growth.jsonl` +12 s (growth 23.4 s,
  allowance 24 s).

## R1-CL-L1 — the spec's case is a substring test over the generator's text — FIXED (as a second case)

The §4 case ("occurs in gen-goals-page.py") is the spec's literal FAILS IF and stays. Added beside it: every goals
source must be BUILT in the generator's code as `DOCS / "<name>"` (an `ast` walk, so a message, the legend or a comment
cannot answer it). Its bound is stated: constructed, not proven read — the staleness case is the behavioural half.

## R1-CL-L2 — Tasks 1 and 2 have no gate that reddens on a revert — DECLINED

The plan defines those FAILS IF as one-shot falsifiers (Step 1 / Step 4), both re-run green by the Claude half. A
standing gate would be new scope beyond the plan; recorded here so the green `check-features` / `check-anchors` /
`check-goal-status` are not read as guarding them.

## R1-CL-L3 — backlog #473 drops two §6.1 clauses — DECLINED

Row 473 names spec §6.1 as "the full text", and Tasks 4-6 build from the spec, not the row. Restating the clauses
would be a second copy of one rule (*one rule, one place*). No spec FAILS IF for §4's restatement is violated (the
Claude half checked all four rows).

## Nit — Task 3's commit subjects differ from the plan's prescribed one

No action: content complete, the split is four reviewable commits.

## Checks after the fold

`regen-pages.py --self-test` 133/133 rc 0; `check-selftest-counts.py --only scripts/regen-pages.py` rc 0; the anchor
resolve over all manifests: every anchor resolves exactly once; `check-sweep-growth.py --base origin/master` OK rc 0.
