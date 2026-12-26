# Architecture review (Phase 6, narrow) — how the composer decides a fragment has its own text column (`page-column`, backlog #1069)

**Verdict: THRASHING, by the rule's letter and by its test. Stop reading CSS. The composer wraps every fragment in its
own column unless the fragment SAYS it has one, and it says so one way only: an element with the class `ex-column`, read
with the same literal test that already decides `ex-body`. Every one of the eight fix-induced findings is the same
fault, "the composer's small model of CSS and HTML disagrees with the browser", and each fold made the model larger.
With no model there is nothing to disagree. The candidate is NOT free of a bad outcome and this review does not claim
it is: a marker placed on an element that does not hold the prose, or beside a rule that removes the width, still
gives text 1424 px wide. Both need the author to write the marker and get it wrong; today the same outcome needs
nothing from the author but an ordinary CSS spelling. MUST before landing: the marker test, a floor rule, one migration
of 48 fragments and 5 generator templates, and the author's instruction. Four backlog rows are FILED below.**

**Subject:** `scripts/brief-compose.py` at `f169c05da`, lines 1934 to 2075 (`COLUMN_CSS`, `_column_parts`,
`_selector_steps`, `_selects`, `_small_or_print`, `_ColumnScan`, `has_column`) and its one use in `compose`. Base
`c25ec618e`. **Armed by** the round 2 ruling's own bet ("if round 3 finds another fold-caused fault in
`column-decision`, no third reading of CSS is written") and round 3's Codex half. Round 3 has no ruling yet.

**Tagging:** **[M]** measured here, **[I]** inferred. Everything ran on copies in one `mktemp -d` folder with HOME
inside it. Widths are Chromium, JavaScript off, offline, `file://`, at 1440 and 390 px. "Composed" means 47 of the 49
tracked fragments: two have no page of the same name and the composer refuses them as new untyped pages.

## 1. Thrashing, or unrelated slips? — one row per fix-induced finding in the component

| Finding | Written by | What the model got wrong | Same class? |
|---|---|---|---|
| r2 CX-1 MAJOR | r1 fold | a rule's ancestors were not matched (`.missing .wrap`) | yes: selector matching |
| r2 CX-2 MAJOR | r1 fold | no cascade: a later `max-width:none` did not win | yes: cascade |
| r2 CX-3 MINOR | r1 fold | text in a nested `<template>` counted as prose | yes: which text renders |
| r3 CX-2 MAJOR | r2 fold | `:not(.x,.y)` split at its comma | yes: selector matching |
| r3 CX-3 MAJOR | r2 fold | `! important` with a space not read | yes: cascade |
| r3 CX-4 MAJOR | r2 fold | `hidden` text counted; `<p>` not closed by a block | yes: which text renders |
| r3 CX-5 MAJOR | r2 fold | `@media not print` and a nested `&` rule misread | yes: which rules apply |
| r3 CX-6 MINOR | r2 fold | `margin-inline-end` not read | yes: property names |

- **Not fix-induced, same class:** r3 CX-1 (`max-width:var(--w)`) predates the round 2 fold [M: by reading both trees].
- **The direction is the bad one.** [M, from round 3's cases] All six round 3 shapes end with NO composer column and
  text from x=0 across the window. The docstring's promise, "what it cannot tell, it counts against a column", is
  false at HEAD: a rule the reader cannot read is skipped, and a skipped rule can be the one that removed the width.
- **Can a redesign remove the class?** Yes. The class exists because the composer answers a question only a browser
  can answer. Round 1 added a rule reader, round 2 added selectors and a cascade, and a round 3 fold would add
  variables, functional selectors, media logic and nesting. That road ends at a CSS engine. A literal marker asks a
  question the composer can answer exactly.
- **The precedent exists.** [M] `page_chrome.has_text_consumer` is `"ex-body" in _scan(page).classes`: no CSS reader.

## 2. Three options, each attacked

### A. Keep the reader, decline round 3 (no page changes)
- **Codex's claim checked.** [M] In the 49 tracked fragments, with the shapes narrowed to rules that set a width or a
  side margin: `var()` width 0, selector list inside `:not()`/`:is()` 0, spaced `! important` 0, `@media not` 0,
  nested `&` 0, `margin-inline-*` 0. Two shapes DO occur: a `hidden` attribute in 1 fragment and a `<p>` closed by a
  block in 1. Neither flips the answer. In the 63 fragments of the served folder (read only): `hidden` 2, `<p>` 1,
  `margin-inline-*` 5 (chrome rules, not the column). So "none of the six" is wrong for two, right in effect.
- **Ground truth.** [M] Of the 90 pages under `docs/explainers`, 0 show a paragraph at the window edge or wider than
  1300 px at 1440. The reader is right on every page that exists today.
- **Why not.** It keeps 142 lines and 40 mutations (about 180 of the 188 predicted sweep seconds [I: pro rata]) whose
  stated safe side is false, and the next author who writes `max-width:var(--w)` gets the owner's original report
  again, silently. The shipped plugin carries the reader to projects whose CSS this corpus says nothing about.

### B. Always wrap, no opt-out (the reader and the marker both gone)
- [M] This is also what an UNMARKED old fragment gets under C. 46 of 47 composed pages change at both widths.
- [M] At 1440 the heading narrows by 3% to 19% (792 to 768 on 11 pages, 816 to 772 on 12, 880 to 828 on 8, 992 to
  802 on 1) and moves down 40 px. At 390 the text loses 44 px on 46 pages (358 to 314).
- [M] Generated pages: goals and features 992 to 812; the goal tree 1152 to 828, and at 390 it gains a sideways
  scroll (page width 412 in a 390 window). The wide pages are wide on purpose; this option takes that away.
- **Why not.** No bad direction at all, its merit. But it overrules 46 pages' widths and the wide generators.

### C. The candidate, refined: class `ex-column` on the fragment's own column, plus a floor rule
`has_column(content)` becomes `"ex-column" in page_chrome._scan(content).classes`. The composer always emits
`:where(.ex-column){max-width:860px;margin-left:auto;margin-right:auto}`. `:where` has no weight, so any rule of the
author's wins and a marked element with no rule still becomes a column.
- **Author forgets the marker.** [M] Own 920 px column, unmarked: wrapped once, prose 306+828 at 1440 and 46+298 at
  390. Narrower and double padded, never edge to edge. This is the failure the design chooses.
- **Marker and no column rule.** [M] Prose 290+860 at 1440 through the floor. Without the floor it would be 1424 [I].
- **Marker on the wrong element.** [M] Marker on a `<figure>`, prose outside it: prose 8+1424. HEAD wraps this one.
- **Marker beside a rule that removes the width** (`main{max-width:none}`). [M] Prose 8+1424. HEAD wraps this one.
  These two are the price. Closing them means reading CSS again, so they are stated, not fixed.
- **What counts as the marker.** [M] Counted: any quoting, among other classes. Not counted: in a comment, a script
  string, prose, a `<template>`; `ex-columns`; `EX-COLUMN`. Counted and arguable: on an element with `hidden`.
- **Old fragment recomposed unmarked.** Who recomposes [M, by grep]: the five generators (`gen-goals-page`,
  `gen-features-page`, `gen-backlog-page`, `gen-status-ask-page`, `goal-tree`) on every `regen-pages` run;
  `ask_answerer` whenever an ask on a page is answered; the `explain-topic` skill on each build. All get option B's
  numbers until marked. [M] 14 fragments exist only in the served folder, outside the repo: a repo migration cannot
  mark them, and the first answered ask on one narrows it. Projects that installed the plugin are in the same place.
- **Migration.** [M] A one-off script that asks HEAD's reader which element is the column marks 46 of 49 fragments
  (`.wrap` 30, `main` 13, `.ex-body` 2, `.st-wrap` 1). Recomposed, 45 of 47 pages are identical to HEAD in every
  measured box at both widths. The other 2 put the column on `body`: their `body{…}` rule is deleted by hand, after
  which one matches exactly and one moves 8 px. 1 fragment (the CI sweep page) is correctly left unmarked. The five
  generators' templates, marked the same way, render identical to HEAD for goals, features and the goal tree [M].
- **Does the marker survive, and who must know it?** [M] The body is copied verbatim, so the class is in the composed
  page and the answer does not change on recompose. [M, by grep] `check-page-types`, `gen-explainers-index` and
  `check-explainer-delivery` do not read `ex-column` or `has_column`; none needs a change. The shipped
  `skills/shared/explainer-delivery.md` says nothing about columns today and MUST say it; the shipped seed page
  already carries `class="ex-column ex-body"` and its own rule.

## 3. Counts, and the smallest change

| | A keep, decline | B always wrap | C marker + floor |
|---|---|---|---|
| Pages that render differently once recomposed [M] | 0 of 47 | 46 of 47 | 1 of 47, by 8 px |
| Fragments edited | 0 | 0 | 48 of 49, plus 5 templates [M] |
| Lines in the decision block (142 today) | 142 | about 3 [I] | about 12 [I; prototype is 5 lines of logic] |
| Of the 42 backlog #1069 mutations | 42 stay | about 2 stay [I] | 2 stay, 40 go [M: 40 edit the reader], about 5 new [I] |
| Edge-to-edge text reachable by | an unread CSS spelling | nothing | a misplaced or contradicted marker |

**The smallest change that removes the class is C**, with fragments and templates marked in the same change. Only a
prototype was built: the self-test was not run against it, and no mutation was written or swept.

## 4. MUST and FILE

**MUST, in this branch, before it lands** (each line: fails if)
1. `has_column` is the literal class test and `_column_parts`, `_selector_steps`, `_selects`, `_small_or_print`,
   `_ColumnScan` are gone. Fails if any of those names is in the file, or a fragment with a 920 px `main` and no
   marker composes with no composer column.
2. The floor rule is in every composed page. Fails if a fragment whose only column statement is `class="ex-column"`
   renders prose wider than 860 px at 1440.
3. The marker is not read from a comment, a script, a `<template>` or prose. Fails if any of those composes with no
   composer column. One case each, plus an identity case: the marked and the unmarked twin of one fragment differ.
4. The 48 fragments and 5 generator templates are marked, and the two `body` columns moved. Fails if any tracked
   fragment that composes has both its own centred width rule and the composer's `<div class="ex-column">`; and fails
   if any page under `docs/explainers` shows a paragraph wider than 1300 px at 1440 (run once, recorded with the SHA).
5. `explainer-delivery.md` tells the author, beside the `ex-body` rule: the composer supplies the column; a page that
   brings its own puts `ex-column` on the one element that holds all its text. Fails if the sentence is absent.
6. The round 3 ruling records this verdict and that no round 3 finding is folded into the reader.

**FILE** (backlog rows, not this branch)
- A marker on an element that does not hold the prose, or beside a rule that removes the width, gives edge-to-edge
  text (§2 C, both measured). Proposed: a browser check of the built page in the delivery loop, never a CSS reader.
- The 14 fragments that exist only in the served folder, and installed copies of the plugin, are unmarked: each is
  narrowed on its next recompose. Proposed: the migration script ships as a one-off the owner can run on a folder.
- `hidden` on the marked element still counts as a column. Decide whether it should.
- The 13 pages repaired by hand with an appended rule keep that rule; remove it when each is next recomposed.

## Not examined
- The backlog table and status pages in a browser (the 7 MB page ran past the time limit; killed by pid). They
  composed under all three options [M]; their widths are [I] from goals and features.
- Any browser but Chromium; print; JavaScript on; the new mutations' sweep cost; the self-test under C.
