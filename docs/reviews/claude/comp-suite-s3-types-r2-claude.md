Reviewed head: 78d884045bb86388f5675bd60b58936bf58b7e6c

# Round 2 — `comp-suite-s3-types` — Claude half (adversarial)

Subject: the r1 fold, `git diff f2920413..HEAD` (b70275b4, 78d88404). Whole-slice context `3c69b829..HEAD`.
Codex skips this round (alternation). Reviewer: Claude (Opus), fresh agent, worktree
`.claude/worktrees/comp-suite-s3-types`, nothing committed.

## What was run (at the head above)

| Check | Result |
|---|---|
| `check-goal-status.py --self-test` | 60/60 |
| `goal-tree.py --self-test` | 765/765 |
| `brief-compose.py --self-test` | 303/303 |
| `explainer-serve.py --self-test` | 511/511 |
| `page_markup.py --self-test` | 232/232 |
| `ask_answerer.py --self-test` | 135/135 |
| `check-fixture-variation.py` | OK (3128 parameters, 119 files) |
| `check-ratchet-contract.py` | OK (73 guards) |
| `check-docs.py` | OK |
| `check-anchors.py` | OK (82 headers, 16 nodes, floor 22) |
| gated `DECISION_JS` (`DECISION_JS.replace(WALK_GATE_MARKER, WALK_GATE_JS)`) through `node --check` | parses |
| `approval()` old (f2920413) vs new over every `docs/**/*.md` | 8 approved, 0 differences |
| pins vs manifests | brief-compose 164=164, check-goal-status 25=25, explainer-serve 267=267, goal-tree 715=715 |
| `check-sweep-growth.py` vs `origin/master` | OK, 1006.2 s against 1032 s allowance |

**Mutations re-proved by hand** on a `git archive HEAD` copy OUTSIDE the repository (scratchpad): each anchor
occurs exactly once, and each mutant turns exactly its named case red, nothing else:

| Manifest entry | Anchor count | Red case | Score |
|---|---|---|---|
| brief-compose X-H2 (failed re-read sends) | 1 | 9.18 | 302/303 |
| brief-compose CL-L5 (never says stale) | 1 | 9.20 | 302/303 |
| check-goal-status X-H1 quoted | 1 | 9.4b | 59/60 |
| check-goal-status X-H1 retraction | 1 | 9.4b | 59/60 |
| check-goal-status CL-M2 negated() emphasis | 1 | 9.4c | 58/60 |
| goal-tree CL-M2 bare NEGATED | 1 | `**not** DECIDED` clause-1 case | 764/765 |
| explainer-serve X-M4 REPO fallback | 1 | 9.12b | 510/511 |
| explainer-serve CL-H1 `read=None` | 1 | 9.12c | 510/511 |

⚠ The X-M4 mutant restores the behaviour that the owner's real server needs, and 9.12b turns red on it. CL2-H1 explains why.

## r1 findings: fix status

| r1 id | Status at this head |
|---|---|
| X-H1 / CL-M2 (quoted, backticked, emphasised, retracted sentences) | **Fixed** for every measured input (9.4b/9.4c). The fix also causes a false refusal: see CL2-M2 |
| X-H2 (a failed fetch lets the click through) | **Fixed**: the click re-reads, and a failed re-read sends nothing (traced and mutated). On the default server, though, the re-read returns `unread`, which sends: see CL2-H1 |
| X-H3 / CL-L4 (approval made while the page is open) | **Fixed** (9.19). Double click, Enter and Other… all go through `send`. `exBusy` plus disabling the buttons during the re-read means one POST. `exGated` is reset in `finally` |
| X-M4 (wrong-project fallback) | **Over-fixed**: it now hits the default `~/explainers` root. See CL2-H1 |
| CL-H1 (master-served page vs working-tree document) | **Fixed** for the checked-out-root case (9.12c). Unreachable on the default server (CL2-H1). Wrong for `?source=local` (CL2-L4) |
| CL-L3 (three Status paragraphs) | **Fixed**. Each now carries a ⟳ clause that matches git: wave-1 PRs #666–#676; S1/S1b PRs up to #723 (2734ac8d); wave-2 plan in #727 (83996d9c), and the plan file exists. `approval()` reads each the same as before |
| CL-L5 (stale server says "checking…" forever) | **Fixed** (9.20). After 15 s with no verdict the card names a stale server and sends nothing. See CL2-L5 for the premise |

## Findings

### CL2-H1 — HIGH — the X-M4 fix makes every walkthrough page `unread` on the DEFAULT server (`~/explainers`), so no banner shows and approved documents take answers again

- **Where:** `scripts/explainer-serve.py:3508` (`page_markup.walk_repo(setup.root, None)`), `scripts/page_markup.py:934`
  (lexical, no resolve), `scripts/explainer-serve.py:166` (default `ROOT = Path.home() / "explainers"`),
  `source_setup` stores `root` unresolved.
- **Induced by the r1 fold:** YES (X-M4).
- **Failure:** the owner's server runs with the default root `~/explainers`. On this machine that is a symlink to
  `<main checkout>/docs/explainers` (`ls -la ~/explainers`). `walk_repo` is lexical, and the parent of
  `~/explainers` is the home directory, not `docs`. Before the fold the fallback was `REPO`, the server's own
  checkout, which IS that project, so the verdict was right. Now the fallback is None, so `/_approval` answers
  `unread <spec>: the served root is not a project's docs/explainers…` for every walkthrough page. Three
  consequences:
  1. The seven approved pages show the orange "could not read" warning, not APPROVED.
  2. `WALK_GATE_JS` treats `unread` as sendable, and the send-time re-read returns `unread` again. A click on an
     approved document POSTs.
  3. The CL-H1 `master_reader` path is never reached: the `repo is None` return comes before `read`.

  The slice's deliverable does not work in its default deployment. 9.12b asserts this very behaviour, so the
  suite is green over it.
- **Reproduced:** a scratch git repo `proj/` holds an approved `docs/superpowers/specs/x.md` and a walkthrough
  page in `proj/docs/explainers/`. A scratch `home/explainers` is a symlink to `proj/docs/explainers`.
  `Handler.do_GET` drives `/_approval?p=/w.html` with `ROOT` set to each path:
  - new code, symlinked root: `unread docs/superpowers/specs/x.md: the served root is not a project's docs/explainers, so there is no repository to read it from`
  - new code, real path: `approved 2026-12-03 15:48 docs/superpowers/specs/x.md`
- **Fix direction:** derive the repository from what `source_setup` observed. When `setup.prefix ==
  "docs/explainers/"` the repository is `setup.checkout`; `walk_repo` can also be given the RESOLVED root. Keep
  `unread` only for a root that resolves outside any project's `docs/explainers`. Add a case with a SYMLINKED
  root (the `~/explainers` shape), positive, beside 9.12b's negative.

### CL2-M2 — MEDIUM — `RETRACTED` refuses an ordinary past-tense approval: `This spec was APPROVED by the owner 2026-12-03` reads as open

- **Where:** `scripts/check-goal-status.py:424` (`RETRACTED = \b(?:was|formerly|previously)\s*$`), and case 9.4b's
  negative `"it was **APPROVED by the owner 2026-12-03**, then reopened."` (`:915`).
- **Induced by the r1 fold:** YES (CL-M2's retraction rule).
- **Failure:** a natural way to record an approval contains `was` right before the sentence. `it was APPROVED by
  the owner 2026-12-03 15:48 on the walkthrough page.` → before the fold `2026-12-03 15:48`, now `None`. The
  page then says `open`, the cards send, and goal-tree and the banner both miss the approval. Nothing warns the
  writer:
  - `docs/process-checklists.md:330` says only `not` / `never` / `not yet` before the sentence block it;
  - the sentence form itself (`APPROVED by the owner <date>`, word order fixed) is satisfied.

  The rule does not use the evidence that made CL-M2's example a retraction (`WITHDRAWN`, the parenthesis). It
  fires on the bare word.
- **Measured:** no current `docs/**/*.md` Status uses `was APPROVED by the owner`, so nothing on disk changed
  (0 differences). This is a writer trap, not a live regression.
- **Fix direction:** require the retraction context (`was` inside a parenthesis, or after
  `WITHDRAWN` / `REOPENED` / `SUPERSEDED`), or drop the `was` arm. Add `This spec was APPROVED by the owner …`
  to 9.4b's POSITIVES.

### CL2-L3 — LOW — the writer contract and `approval()`'s docstring no longer describe the reader

- **Where:** `docs/process-checklists.md:330`; `scripts/check-goal-status.py` `approval()` docstring ("The first
  `APPROVAL` match that `NEGATED` does not negate wins").
- **Induced:** YES.
- **Failure:** the reader now also refuses:
  - a sentence inside a code span or a double quotation;
  - any sentence after an unbalanced `"` or backtick earlier in the paragraph (`the 12" screen; APPROVED by the owner 2026-12-03.` → None; `uses ``a`b`` spans; APPROVED …` → None, measured);
  - a sentence after `was` / `formerly` / `previously`.

  The one place that tells writers the form lists none of these. A writer following that doc gets an `open`
  page and no explanation.
- **Also unrecognised, in the false-approve direction:** `isn't APPROVED…`, `not (yet) APPROVED…`,
  `NOT — APPROVED…`, `un-APPROVED…`, `not ~~APPROVED…~~` and `~~APPROVED…~~ REOPENED` are all still read as
  approval. Only the "negation not at the end" case is in the stated BOUND, and `isn't` does end the text.
- **Fix:** state the refused shapes beside the sentence form in the checklists row, update the docstring, and
  add `n't` to `NEGATED` or list it in the BOUND.

### CL2-L4 — LOW — `?source=local` views get master's verdict; the fold's comment says they get the working tree's

- **Where:** `scripts/explainer-serve.py:3500` (`served_page(…, setup)` with no `want_local`); the page's gate and
  `RELOAD_JS` send only `location.pathname` (`:3178`, `WALK_GATE_JS`). The fold's comment beside the route lists
  "asked-local" among the kinds that walk the working tree's document.
- **Induced:** YES. Before the fold the route always read the working tree, which matched an asked-local page.
- **Failure:** in the master+bar state (master's page hides a local edit), the owner opens the page with
  `?source=local`. The page body is the working tree's, but `/_approval` decides `master+bar` and reads master's
  page and master's document. If the walked document is approved only in the working tree, the local view's
  cards send. If the local page `walks` a different document, the verdict is about another document.
- **Traced, not run.**
- **Fix:** pass the query through, or state the bound correctly.

### CL2-L5 — LOW — `/_approval` now runs `decide()` (several git subprocesses with 10 s timeouts) plus `ls-tree`/`cat-file`; a slow answer triggers CL-L5's "server is probably older than this page — restart" message

- **Where:** `scripts/explainer-serve.py:3499-3509`; `WALK_VERDICT_WAIT_MS = 15000` in `brief-compose.py`.
- **Induced:** YES. Before the fold the route only read two files.
- **Failure:** a busy checkout, or a git call that stalls toward its 10 s bound, can delay the load's verdict
  past 15 s. The card then tells the owner to restart a server that is current. It still sends nothing (fails
  closed), so the harm is the wrong advice.
- **Not measured** (latency was not timed).
- **Fix:** word the message "no verdict yet — the server may be older than this page, or slow".

### CL2-L6 — LOW — `master_reader` assumes the project is the git top level; the r1 sweep-growth row understates goal-tree

- **Path:** `master_reader` (`explainer-serve.py:616`) lists `walked` from the copy's top. A project whose
  `docs/explainers` is nested in a larger repository (`setup.prefix` = `sub/docs/explainers/`) reads the wrong
  path, so every verdict is `unread` (fail-open). This does not apply to this repository. Separately, the
  non-regular-entry branch is uncased, as the fold admits; its only effect is `unread` vs `open`, and both send.
- **Ledger:** the r1 row in `scripts/sweep-growth.jsonl` charges goal-tree 2.0 s and totals 187.0 s.
  `check-sweep-growth.py --base f2920413` measures goal-tree at 5.8 s and the round's growth at 190.8 s, 3 s past
  the row. Against `origin/master` the PR is covered by slack from other rows, so CI passes. The row's
  arithmetic still does not match the checker it feeds.
- **Induced:** YES, both.

## Verdict

CL2-H1 is a deliverable defect introduced by the fold. On the server the owner actually runs (`~/explainers`,
a symlink):
- no walkthrough page shows APPROVED;
- every approved document takes answers again.

The suite asserts that behaviour (9.12b), so it stays green. CL2-M2 is a new false refusal for a natural
wording. Both need a fold with a case that goes red first. Per the round cap this is round 2, so they are
folded, not filed.

VERDICT: NOT CONVERGED
