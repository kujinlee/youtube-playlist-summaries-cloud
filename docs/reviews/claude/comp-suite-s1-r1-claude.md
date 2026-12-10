Reviewed head: 46226a30b28ae764d52c210f08e4fba5955e9e13

# comp-suite S1 (Tasks 1-3), round 1, Claude half

Subject: branch `comp-suite-s1-names`, `git diff origin/master...HEAD` (6 commits, c16bce0d..46226a30), against
plan `docs/superpowers/plans/2026-12-09-comprehensibility-suite.md` S1 and spec
`docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md` §4, §5, §6.1, §6.2.
Mandate: adversarial, try to refute. Read-only; mutations run on a scratch copy outside the repo.

## What was run (all on this branch's tree)

| Check | Result |
|---|---|
| Task 1 falsifier (`check-goal-status.parse_status` on the 11-02 spec; path in first `HEAD_LINES`=18; path and `current design` on one line) | `('obsolete', None)`, True, True |
| Task 2 falsifier (`check-features.resolve(nodes, "dashboard-decisions")`; node `needs-you` with `was`) | `needs-you`; `was=('dashboard-decisions',)` |
| Q5-A clause 3: bare `needs-you` used as a facet value in the 12-02 spec | none; every non-`status:` hit is the node, the skill or the ask (lines 42, 81, 279-296, 354, 390, 409) |
| `check-features.py`, `check-anchors.py`, `check-goal-status.py`, `check-docs.py` | all rc 0 |
| `regen-pages.py --self-test` | 131/131 |
| `gen-goals-page.py --self-test`, `check-features.py --self-test`, `check-anchors.py --self-test`, `gen-backlog-page.py --self-test` | 94/94, 130/130, 27/27, 253/253 |
| Anchor resolve (dashboard-retire plan recipe) over ALL manifests | every anchor resolves exactly once |
| Pin: entries with `file == scripts/regen-pages.py` across all manifests | 69 = `EXPECTED_MUTATIONS` |
| `check-sweep-growth.py --base origin/master` | growth 11.7 s, allowance 12 s, OK |
| Old name in code: `grep dashboard-decisions` over scripts, .agents, tests, lib, app, .claude hooks/commands | 0 hits |
| Old name in live inputs: main checkout `.claude/inflight.jsonl` | 1 entry (`dashboard-spec-answers`, goal `dashboard-decisions`); `goal-tree.resolve_ledger` maps it through `check-features.resolve` to `needs-you`; `.claude/executing-plan` absent. Not run: `goal-tree.py --snapshot --print` (it appends to the main checkout's log; read-only mandate) |
| Readers of a former slug | `goal-tree.resolve_ledger`, `goal-tree` snapshot `now_of` (goals, `also`, PRIORITY), `check-anchors.name_problem`, `session-state.goal_refusal` (only at `--add`), `check-features.done_problems` all go through `resolve` |
| Mutation `goals watches the roadmap again` (by hand, scratch copy) | rc 1; red ONLY on `every path in PAGE_SOURCES["goals"] occurs in gen-goals-page.py, and docs/features.md is one of them` — killed by its named case |
| Rebound mutation `a page declares a source that does not exist` (anchor now `"goals": ["docs/features.md"]`) | rc 1; red on its named case `the real page tables are the runner's own: ...` (and also the new case) — killed |
| Backlog rows vs spec §4 FAILS IF | #392 no `dashboard entry`; #475 no `goal:<slug>`/`feature:<slug>`, has `node:<slug>`; #479 no `gen-dashboard`, `dashboard` or `brief`; #473 no `row: N`, no `needs_from_dashboard`, predicate is `session-state.waits_on_owner`, not `entry_kind == "owner-wait"` — all four rows pass |

Every spec §4 correction FAILS IF and every §6.2 Q1-A / Q5-A FAILS IF clause holds on this tree.

## Findings

### MEDIUM-1 — `PAGE_SOURCES["goals"]` still misses `docs/goal-threads.md`, a file `gen-goals-page.py` cannot run without

- **File / symbol:** `scripts/regen-pages.py` `PAGE_SOURCES["goals"]`; also `pages_for` and the module docstring
  sentence "After an edit of `docs/goal-threads.md` only the goal tree is rebuilt, because nothing else reads that file."
- **Evidence:** `scripts/gen-goals-page.py` `main` sets `threads = DOCS / "goal-threads.md"`, returns CANNOT RUN
  (rc 2) when it is missing, and passes `threads.read_text()` to `collect`, which attaches each node's owner
  requests (`requests_by_goal`, docstring "`threads_text` is `docs/goal-threads.md`, the home of the owner's
  requests") and raises `SystemExit` when a `## GOAL` heading names no node. So `/goals` is built from it.
- **Breaking input:** edit a request line or a `## GOAL` heading in `docs/goal-threads.md` — exactly what this
  slice's Task 2 does (`## GOAL dashboard-decisions` -> `## GOAL needs-you`).
- **Observed:** `pages_for({"tool_input": {"file_path": "docs/goal-threads.md"}}, ...)` returns `["goal-tree"]`
  (the suite asserts it), and `/_stale` watches only `docs/features.md` for `goals`, so `/goals` keeps showing the
  old requests with no banner until the next merge rebuild. This is the same class as spec round-1 M7 (`/_stale`
  watching the wrong file), fixed here for one file only; the new case's comment ("must watch a file the goals
  page is BUILT from") is true but reads as complete.
- **Not a spec violation:** §4's FAILS IF only requires every path to occur in the generator and `docs/features.md`
  to be present; adding `docs/goal-threads.md` satisfies it (the string occurs in `gen-goals-page.py`).
- **Fix or file:** add `"docs/goal-threads.md"` to `PAGE_SOURCES["goals"]` and `"goals"` to `pages_for`'s
  threads branch (and correct the docstring sentence), with a mutation each; or file a backlog row naming it. The
  generator's other inputs (ADRs, specs/plans, `gen-backlog-page.py`, the backlog via `publish_rows`) are wider
  sets the comment already says the merge hook covers — goal-threads.md is the one single whole file left out.

### LOW-1 — the new case is a substring test over the generator's whole source text, comments and messages included

- **File / symbol:** `scripts/regen-pages.py` `_self_test_cases`, case `every path in PAGE_SOURCES["goals"] occurs in gen-goals-page.py, ...`.
- **Breaking input:** `gen-goals-page.py` stops reading `docs/features.md` (its read is `DOCS / "features.md"`,
  never the literal `docs/features.md`) while its CANNOT RUN message and HTML legend still contain the string.
- **Observed:** the case stays green — the literal `docs/features.md` in `gen-goals-page.py` occurs only in
  error/HTML text (`main`'s CANNOT RUN print, the `standfirst`/legend markup), never in a read. Likewise
  `docs/goal-threads.md` and `docs/backlog.md` (the latter only in the module docstring).
- **Severity:** faithful to the spec's literal FAILS IF ("does not occur in"), so LOW; worth a one-line BOUND in
  the case comment ("occurs in the text, not proven read").

### LOW-2 — Tasks 1 and 2 have no gate that goes red on a revert

- **Breaking input (scratch copy):** (a) delete the `was: dashboard-decisions` line from `docs/features.md`;
  (b) restore the 11-02 spec from `origin/master`.
- **Observed:** `check-features.py`, `check-anchors.py`, `check-goal-status.py` all rc 0 in both cases. (a) is only
  visible as an unknown-goal ledger entry on the goal-tree page; (b) is invisible.
- **Severity:** the plan defines these FAILS IF as one-shot falsifiers (Step 1/Step 4), not as gates, so this is
  within the plan; recorded so nobody reads the green checks as guarding them.

### LOW-3 — backlog #473's condensed text drops two §6.1 clauses

- **File:** `docs/backlog.md` row 473.
- **Observed:** missing "an unreadable backlog makes *waiting until picked* NOT READ; *blocking now* is still
  shown, with an ask's identity left unmerged", and the FAILS IF's four enumerated must-stay inputs (prose-only
  `backlog #N`, an ask declaring `action:`, a ledger `decision` naming a `NEEDS-OWNER-ACTION` row, two different
  rows). The row names §6.1 as "the full text", and Tasks 4–6 build from the spec, so LOW.

### Nits (no action required)

- Task 3's commit subjects differ from the plan's prescribed `Suite spec §4: four rows and PAGE_SOURCES["goals"]
  corrected`; the work is split over four commits. Content is complete.

## Verdict

No BLOCKER or HIGH. All plan steps and spec FAILS IF clauses for Tasks 1–3 verified; both goals mutations killed
by their named cases; the rename resolves in every reader. MEDIUM-1 needs a fix or a filed row before this half
can call it done.

VERDICT: NOT CONVERGED
