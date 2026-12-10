Reviewed head: 580d2a55957a50449abae4ceb30954d6ae1e4633

# comp-suite-s3-types — review round 1, Claude half (adversarial)

Subject: `git diff 3c69b829..HEAD` — 969807f7 (page-type registry), d2a5ca88 (composer reads the type),
94708e4f (walkthrough approval state + send gate), 580d2a55 (seven walkthroughs typed, five Status paragraphs).
Plan: `docs/superpowers/plans/2026-12-09-comprehensibility-suite.md` S3, Tasks 7–10.

## What was run (all in this worktree, against the head above)

| Check | Result |
|---|---|
| `check-goal-status.py --self-test` | 58/58 |
| `page_markup.py --self-test` | 231/231 |
| `brief-compose.py --self-test` | 300/300, rc 0 |
| `explainer-serve.py --self-test` | 509/509, rc 0 |
| `ask_answerer.py --self-test` | 135/135, rc 0 |
| `check-selftest-counts.py --only` check-goal-status / brief-compose / explainer-serve / ask_answerer | each verified |
| `check-selftest-counts.py --only scripts/page_markup.py` | **CANNOT RUN — not in POPULATION** (page_markup declares no count; treat as NOT RUN, not a pass) |
| `check-fixture-variation.py` | OK, rc 0 |
| `check-ratchet-contract.py` | OK |
| `check-docs.py` | OK |
| `check-goal-status.py` (plain) | OK — 76 of 216 declare a state |
| Manifest counts vs `expected_mutations.py` | page_markup 92, brief-compose 160, ask_answerer 67, check-goal-status 21, explainer-serve 265: all equal |
| `approval_verdict` over every `docs/explainers/*walkthrough*.html` | the seven Task 10 pages each `approved …` and carry the gate; the three legacy pages `none`, no gate |
| Valueless `data-decision` left in the seven fragments | 0 each; the marketplace page's counter reads `0 remaining` |

### Mutations killed by hand on a scratch copy outside the repository (not the harness)

Each copied the worktree to the scratchpad, applied the manifest's edits verbatim (each `old` matched exactly once),
and ran the script's own `--self-test`:

| Manifest entry | Named case | Result |
|---|---|---|
| check-goal-status: approval() ignores a negation | 9.4 | rc 1; 9.4 is the only case FAIL |
| page_markup: a declaration inside an HTML comment is read | comment case | rc 1; FAIL `got 'topic' want None`, the claimed reason; no other case red |
| brief-compose: compose never splices the send gate | 9.14 | rc 1; 9.14 FAIL (also 9.15, 9.17 and the harness's "ran every click" — expected, since the gate text is gone) |
| explainer-serve: the obsolete check dropped | 9.11 | rc 1; 9.11 is the only case FAIL |

The other eight Task 9 mutations were read, not run: each edits the line its named case's assertion depends on
(e.g. the 9.12 mutation swaps `walk_repo(ROOT, REPO)` for `REPO`, and `_c912` sets REPO to the approved fixture A,
so the answer becomes `approved`, not `open`).

## Findings

### HIGH-1 — `/_approval` reads the WORKING TREE's page and document, while the page GET serves MASTER's copy

`scripts/explainer-serve.py:3463` — `target = resolve_page(p, ROOT)` and `:3470` `approval_verdict(page_html,
walk_repo(ROOT, REPO))` read the local file under ROOT and the walked spec from the local checkout. The page itself
is served through `decide()` (`:3406`ff), which in `main` mode returns **master's bytes** whenever the working tree is
behind (`:3013`, `Served(rel, master, kind, …)`). The `/_rev` route was moved onto `served_page` for exactly this
reason (backlog #627; its comment at `:3435` names it "two resolvers for one concern"); `/_approval` reintroduces the
second resolver — and, unlike `/_stale`, its answer is a GATE, not a hint.

Concrete failures, traced (not executed — building a main-mode serve-copy fixture was out of this round's budget):

1. **This PR merges; the owner's main checkout has not been fast-forwarded.** The server serves master's copy of
   `2026-12-02-brief-explain-wave2-spec-walkthrough.html` — typed, with `WALK_GATE_JS`. `/_approval` reads the
   working tree's OLD copy of the same page: untyped → `page_type` None → `none`. `RELOAD_JS` sets
   `exApproval = 'none'` and draws **no banner**; `WALK_GATE_JS` (`brief-compose.py:1530`) treats anything that is not
   `open`/`unread` as closed, so every card says `closed — the document is none`. Plan Task 9's FAILS IF ("served with
   no APPROVED banner") holds on all seven pages until the checkout is updated, with a message that names an internal
   verdict word.
2. **Page local and typed, walked spec changed on master only** (or vice versa): the verdict follows the stale local
   spec. A spec approved on master but still in the old `**Status: APPROVED …` form locally reads `unread` — and
   `unread` lets every card SEND (by design), i.e. the FAILS IF "a card on it sends an answer" for an approved
   document.

Case 9.12 does not see this: its served root is a temporary directory in no checkout (`no-copy` mode), so the local
file IS the served file. Fix direction: resolve the page through `served_page(p, setup)` (as `/_rev` does) and read the
walked document from the same source the page came from (master's tree when the page is master's); add a case in
main mode with the working tree behind.

### MEDIUM-2 — `approval()` reads approval through Markdown emphasis on the negation, a code-span example, and a retraction

`scripts/check-goal-status.py:401–403`: `NEGATED` (`\b(?:not|never)(?:\s+yet)?\s*$`) must END the prefix, so any
character between the negation and `APPROVED` defeats it. Measured with the head's `approval()`:

| Status paragraph text | `approval()` |
|---|---|
| `**not** APPROVED by the owner 2026-12-03.` | `'2026-12-03'` |
| `not *APPROVED by the owner 2026-12-03*.` | `'2026-12-03'` |
| ``will be `APPROVED by the owner 2026-12-10` once walked.`` | `'2026-12-10'` |
| `approval WITHDRAWN (was APPROVED by the owner 2026-12-03).` | `'2026-12-03'` |
| `NOT APPROVED by the owner 2026-12-03.` (control) | `None` |

This repository bolds its negations routinely (`**NOT**`, `**not**`), so row 1 is the realistic one: a walked
document saying it is **not** approved shows the green APPROVED banner and closes the cards. Case 9.4 tests only the
bare-word negations. Fix direction: strip emphasis markers/backticks from the prefix before `NEGATED`, and skip a
match inside a code span; add `**not** APPROVED …` to 9.4. (NEGATED is shared with goal-tree's
`settled_in_prose`, so the emphasis gap likely exists there too — search for the class.)

### LOW-3 — Task 10's new state words contradict sentences kept verbatim in the same paragraph

The rewrites keep every other word, as the plan required, and each state is defensible from git/roadmap, but three
paragraphs now contradict themselves on the line the banner cites:
- `docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md:6` — `✅ shipped — … Nothing here is
  implemented.` (wave 1 is shipped: S1–S7 merged, roadmap line 2462).
- `docs/superpowers/specs/2026-12-03-concurrency-control-design.md:6` — `🟠 current — … nothing here is built yet.`
  while CI capacity gate S1 and S1b Tasks 10–12 are merged (`2734ac8d`, `be3caa77`, …).
- `docs/superpowers/specs/2026-12-02-explain-plugin-wave-2-design.md:6` — `… Until then no plan is written.` while
  the wave-2 plan merged in #727 (`83996d9c`).
Not a correctness defect of the slice; the reader of the Status sees two states. File or fix the stale clauses.

### LOW-4 — the verdict is fetched once; a document approved while its page is open keeps sending

`scripts/explainer-serve.py:3308` fetches `/_approval` once at load; `check()` polls `/_rev` (page + ask revision)
and `/_stale`, neither of which moves when the WALKED document changes, so the page never reloads into the new
verdict. An owner who approves the spec in another tab and returns to the open walkthrough can still send answers.
The plan specifies "once at load", so this is a bound to state, not a deviation — it is not written as a BOUND in
the code or the plan.

### LOW-5 — a server started before this merge gates every card forever with no explanation

A running `explainer-serve.py` from before 94708e4f injects the old `RELOAD_JS` (no approval fetch) into master's new
typed pages, so `exApproval` stays undefined and every card on the seven pages says `⚠ checking whether the document
is approved — try again in a moment` indefinitely, with no banner and no hint that the server needs a restart.
Fails closed, so LOW; worth one line in the merge notes (restart the server after landing).

## Checked and found sound

- `walks` refuses empty/absolute/`..`/`.`/backslash/NUL/non-`.md`; the server additionally resolves symlinks and
  refuses a path outside `repo` (9.6); `resolve_page` refuses traversal and `%00` in `p` (9.9). No path in the route
  reads outside ROOT or the repo.
- `unread` is never shown as `open` or `approved`: every failure branch of `approval_verdict` returns `unread …`,
  a load failure of check-goal-status included; a failed fetch sets `exApproval = 'unread'` with the warning (9.13).
- The send gate sits in `send` after the `exBusy` line; every sending path (choice buttons, `offer` redraws,
  `✎ Other…` + Enter, retry) calls `send`, so neither keyboard nor redraw bypasses it; the pre-verdict race is
  refused (9.14), and an untyped page's script equals today's `DECISION_JS` minus the marker (9.16), so
  non-walkthrough pages are byte-unchanged in the decision script.
- `approval()` honours the paragraph bound (9.3), reads only the first `**Status:**` line within `HEAD_LINES`, so
  another document's Status or a later paragraph cannot answer.
- Task 10: each `data-decision` now filled matches the walked spec's recorded answers (wave-1 §8 Q1-A1, Q2-A, Q3-A,
  Q4-A, Q7-A, Q8-A; concurrency §9 Q1 D, Q2 A, Q3 A; comp-suite §6 Q1–Q5 A; wave-2 "each … its recommended
  option"); every rewritten `**` count is even (each paragraph lost one `**` and gained one closed pair).

VERDICT: NOT CONVERGED
