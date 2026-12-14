Reviewed head: 8f887fa060c769ffca3c67f26cb7d0165a66731e

# legacy-explainer-inventory: round 1, Claude half (backlog #814)

Scope: `git diff origin/master...HEAD` (5b1719293, 65d38ec59, 8f887fa06). This is an adversarial pass: for each of the
six claims in the brief, I tried to refute it.

## What was run (at 8f887fa06; anything that writes ran on a clone under the session scratchpad)

| Check | Result |
|---|---|
| `check-explainer-inventory.py` | 0 problems over 44 pages and 2 fragments, rc 0 |
| `check-explainer-inventory.py --self-test` | 35/35, rc 0 |
| `page_markup.py --self-test` | 323/323, rc 0 |
| `ci-capacity.py --self-test` | 899/899, rc 0 |
| `sweep-costs.py --fit` | FITS: schedule 7938 s against 7980 s (1%), other 3999 s against 4080 s (2%), 81 shards |
| `check-plan-code.py --mutate . --only scripts/check-explainer-inventory.py` (clone) | 31/31 killed, 31 attributed to the case each names, rc 0 |
| `check-plan-code.py --mutate . --only scripts/page_markup.py` (clone) | 159/159 killed and attributed, rc 0 |
| brief-compose sweep | NOT RUN, as the brief instructed. Its 5 new entries are unverified by me |
| Spec §1 command vs the inventory's 46 names | identical sets (`diff` empty) |
| `--stamp` on HEAD | 0 written |
| Master's 46 pages restored, `--stamp`, then `git diff HEAD` | empty: the committed pages are exactly the stamp's output; a second `--stamp` wrote 0 |
| Composing a page-less historical fragment with brief-compose, then the check | the page carries the meta and one banner; the check's only FAIL is the expected R2 "has a page now" |

## Verdict on each claim

1. **The orphan set equals the spec's set.** It does today. There is one population difference by design, which
   becomes a misclassification only on names nobody uses today (L1). The readers recurse into subdirectories
   (`ls-tree -r`) where the spec command does not, and no subdirectory exists. The non-HTML files under
   `docs/explainers/` (`.md`, `.pdf`, `.css`, `.py`) are excluded by both. Symlinks are excluded by the check
   (mode `100*` only) but would be counted by the spec command, and no symlink exists.
2. **Vacuity.** These all fail loudly, each verified:
   - an emptied committed inventory: 46 FAILs, rc 1;
   - a missing `features.md`: CANNOT RUN, rc 2;
   - a `features.md` with no nodes: CANNOT RUN, rc 2;
   - a bad `--rev`: CANNOT RUN, rc 2;
   - a rev with no inventory: CANNOT RUN, rc 2;
   - a directory that is not a repository (M.8): CANNOT RUN, rc 2.

   One case is quiet. If `docs/explainers/` is renamed, `ls-tree` exits 0 with nothing, and every listed line fails R2
   (loud). Only if the inventory is also emptied does it pass with "0 problems over 0 pages". That needs two
   deliberate edits, so I am not raising it as a finding.
3. **`--stamp`.**
   - Running it twice changes nothing, on the real tree. On a hostile input it does not hold (L2).
   - It never stamps a composed page: it iterates only population members, and a composed page listed `historical`
     is skipped and then fails R2.
   - The 4 pages with no `<body>` (`2026-08-12-explanation-absence-protection-enforced-5cbedcf`, `dashboard-archive`,
     `frag-plan-mode-question`, `work-lines-archive`) each have exactly one `<style>` block in the head position. In
     each, the banner sits right after `</style>` and right before the first content element (`<div class="wrap">`,
     `<main>`, `<h1>`). An HTML parser opens the body implicitly at the banner `<div>`, so it is the body's first
     element.
   - Every one of the 44 stamped pages has exactly one banner. No page styles `body` as grid or flex, so the banner
     does not become a layout item.
   - The diffs are 2 lines per page (the meta and the banner). Nothing else changed.
4. **Counts.** These agree with each other:
   - `ci.yml`'s matrix (81 shards);
   - `ci-capacity.json` (82, "verify + 81 shards");
   - the ci-capacity self-test and its drift cases (82, 83);
   - the `ci-capacity.json` mutation's `expect` name ("drift on the 82");
   - `--fit` (81 shards).

   One stale prose line remains (L4).

   The 1% margin is real, in the sense that the 4 s price is not optimistic. Locally the suite took 2.13–2.30 s.
   Calibrating on the same machine: `check-features` runs 5.84 s here against its CI price of 2.2–2.6 s, and
   `check-page-types` runs 26.6 s here against its price of 19 s. So local runs are slower than CI, and pricing at
   about 1.9 times the local time, with `--fit`'s own ×1.44 on top, over-prices rather than under-prices.

   The headroom is thin, though: the worst shard may grow by about 14 s (1916.7 − 1902) before the schedule leg fails.
   The next PR that adds roughly 15 s to the worst shard will turn `--fit` red. That is the gate working, not a
   defect.
5. **The new cases fail without the code they guard.** All 31 inventory mutations and all 159 page_markup mutations
   (9 new) were killed, each by the case it names. Not verified: brief-compose's 5 (not run, by instruction).
6. **Is `historical` a dumping ground?** All 46 entries are `historical`, and none is `node:`. I spot-checked five:
   - **`dashboard-archive.html`.** Historical, unambiguously. Its title says ARCHIVED 2026-11-26.
   - **`2026-08-13-explanation-money-guard-converged-8ba3183.html`.** Historical. It reports one PR's review
     (PR #98); `serve-money-guard` owns the topic, but not this snapshot.
   - **`2026-08-29-brief-plan-as-ci-dependency.html`.** Historical. It records a 2026-08-29 decision and a measured
     state ("43 mutation entries are still inside the plan document") that is long false.
   - **`frag-plan-mode-question.html`.** Historical. It is an escalated design question, and it is retired.
   - **`2026-08-27-explainer-rls.html`.** The closest call. It is a concept explainer ("Row-Level Security, as this
     project actually uses it"), and `access-control` is a plausible owner. But it reads its numbers from a live
     catalog "at master @ 5e01745", so it is a dated snapshot, and `historical` is defensible. See L5.

   Verdict: not a dumping ground on these five. But no `node:` line is exercised outside the fixtures (L5).

## Findings

### Blocking

None.

### High

None.

### Medium

None.

### Low

**L1: a fragment name in a different case is a member under a name that does not exist (defect of this diff).**
- **Where:** `scripts/check-explainer-inventory.py:82` (`population`) and `:204` (`stamp`). The readers are in
  `scripts/check-page-types.py:151` and `:455`.
- **The mechanism.**
  - The readers match `.html` and `.fragment.html` case-INsensitively. `fragment_texts` keys a fragment by
    `name[:-14] + name[-5:]`.
  - `population` then rebuilds the member's name with a literal lower-case `FRAGMENT_SUFFIX`.
  - The spec command's `grep '\.fragment\.html$'` is case-sensitive.
- **Failing input:** a tracked `docs/explainers/2026-12-01-topic-x.Fragment.html` with no page.
  - **The check** names the member `2026-12-01-topic-x.fragment.html`, a file that does not exist. R1 asks for that
    line.
  - **`--stamp`** then opens the non-existent path. It ends with CANNOT RUN (`FileNotFoundError`), after writing
    every earlier member.
  - **The spec command** counts the same file as a PAGE named `2026-12-01-topic-x.Fragment`.
- **Fix:** carry the tracked path through instead of rebuilding it. Make `fragment_texts` return the fragment's own
  file name, or key the members by real path. Alternatively, refuse a mixed-case suffix outright in `snapshot` and
  `fragment_texts`.
- **Status:** no such file exists today.

**L2: `--stamp` is not idempotent when the first `</title>` is not the document's title (defect of this diff).**
- **Where:** `scripts/check-explainer-inventory.py:59` and `:165`. `TITLE_END.search` matches the first `</title>` as
  TEXT, while `page_markup.historical` reads the meta as a TAG.
- **Failing input, reproduced on the clone:** master's `work-lines-archive.html` with `<!-- draft: <title>old</title> -->`
  inserted before its `<title>`.
  - Each `--stamp` run reports "stamped 1 file(s)". After 3 runs the file holds 3 `name="historical"` metas, all
    inside the comment, and no banner.
  - The check catches it, with "declares no `<meta name="historical">` — run --stamp", and so sends the user round the
    same loop.
  - The same happens with a `</title>` inside a `<script>` string. An SVG `<title>` that precedes the head title would
    put the meta inside the SVG.
- **Fix:** find the insertion point with `page_markup._events` (the end tag of the first `title` element, as html.parser
  sees it), as `with_historical_banner` does for `<body>`. Also add a case where a `</title>` inside a comment comes
  first.
- **Status:** no current page has this shape.

**L3: a page that fails mid-stamp leaves a partial stamp, and the error names no file (defect of this diff).**
- **Where:** `scripts/check-explainer-inventory.py:201-209`. `stamped` raises ValueError, and the raise escapes the
  loop to `main:236`.
- **Failing input:** reproduced with master's 46 files and the `<title>` removed from `frag-plan-mode-question.html`.
  - The output is "CANNOT RUN: ValueError: no </title> to put the historical mark after", rc 2.
  - Every member that sorts before that page has already been written.
  - The message does not say which page had no title.
- **Fix:** compute every `stamped()` before writing any of them, and prefix the error with `f"{PAGES_REL}{name}: "`.
  The same applies to `with_historical_banner`'s "neither `<body>` nor `</style>`" raise.

**L4: a stale shard count in the workflow's prose (defect of this diff: the line beside the changed number was not
updated).**
- **Where:** `.github/workflows/ci.yml:1406`.
- **The stale text:** "at 80 shards (the matrix note) it is 80 / 12 = 7 waves". The matrix note now says 81. The
  conclusion (7 waves) is unchanged.
- **Fix:** change it to "81 shards … 81 / 12 = 7 waves (ceil 6.75)", or point at the matrix note without a number.

**L5: the banner's reason is never compared with the mark's, and no line exercises `node:` (defect of this diff).**
- **Where:**
  - `scripts/check-explainer-inventory.py:138` and `:143`;
  - `scripts/page_markup.py:1355` (`has_historical_banner` asks only whether the class is present).
- **Failing input, reproduced on the clone, committed:** change `dashboard-archive.html`'s meta content to
  `a CURRENT answer, trust it`. The banner still says "kept as it was when it was retired", and the check reports
  0 problems.
  - A composed page cannot drift, because it is redrawn from the fragment on every compose.
  - A stamped page is never redrawn, so a hand edit to either half goes unseen.
- **Fix:** in R4/R6, require that `page_markup.historical_banner_html(declared)` occurs in the page. Or have
  `has_historical_banner` return the banner's text, and compare it.
- **Separately, an observation rather than a defect:** all 46 inventory lines are `historical`. The inventory's header
  asserts "none of these is the current answer of a feature node", but records no per-page reason. A per-line
  comment for the borderline cases would make that decision checkable later. `2026-08-27-explainer-rls.html` is the
  one I would annotate (`access-control` is the candidate owner).

## Not findings (refutation attempts that failed)

- **R2's three messages are correct for every combination.** A listed page that gained a fragment, a listed fragment
  that gained a page, and a name that is gone each produce the right message (I.5, I.6, I.6b).
- **A composed page never becomes a member.** Composing a historical fragment carries the meta into the page and draws
  one banner, so R6 stays clean.
- **`brief-compose` draws the banner on the fragment-derived `drawn`, never on `content`.** The copied fragment stays
  undrawn, and recomposing shows one banner (H.c1, H.c3).
- **`--rev` judges the committed tree** (M.6), and **`--stamp` reads the working inventory** (M.7). Both behave as
  documented. The docstring's BOUNDS paragraph states that the working tree is not judged.
- **The 4 s price is not optimistic** (see claim 4).

VERDICT: CONVERGED
