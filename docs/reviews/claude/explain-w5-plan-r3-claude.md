Reviewed head: 7a5cb1251b0fe3edc21da394b9176ba712cd92f3

Claude half, the only half of round 3. Line numbers are the plan's unless a file is named. Trials ran in one scratch
copy made with `git archive`, with a scratch HOME. No Blocker, one Major, eight Minor. The Major's line was written with
the plan (15fe4070b), not by a fold.

## Findings

### CL3-1 — MAJOR — Task 5, step 1 (line 442): the link rule, built as told, removes every "Explained by" link, and no named case fails

**Claim.** "then the link rule by calling `pages_beside` and `only_pages` as `pages_here` of `scripts/goal-tree.py` does".

**True instead.** Both models pass only the names of generated pages to `only_pages`. `page_markup.key_link` applies the
same list to its `page` kind (`page_absent(key)`), so a topic page is "absent" although it lies in the page root.
Neither model draws topic pages, so neither shows the problem. Trial: one topic page with a node as subject in
`docs/explainers`; `main`'s `build` and `link_html` put inside `only_pages([...pages there..., "goals"])`:

```
before: <div class="explained"><span>Explained by</span> <a href="/zz-topic.html">zz-topic.html</a></div>
after:  <div class="explained"><span>Explained by</span> <span>zz-topic.html</span></div>
suite of the changed generator: 118/118
```

Spec §1's goals column asks for "links to topic pages about the node", and G3b fails on any row that differs. Which
check of the plan is sure to see the loss:

| Check | Why it does not |
|---|---|
| generator suite | 118/118 with the defect in |
| "no link may be lost" (Task 5) and `w5-here-unchanged` | `subject_pages` finds no page of this repository that declares a node, so neither page has such a link |
| `w5-served-alone` | it refuses links that lead nowhere, not a link that is missing |
| `w5-links-full` | it lists the links between the three pages and the `depends` rows only |
| `w5-cards-used-1`, `-2` | only if the topic field of `w5_cards` is the link's address. Lines 307–309 and 401–402 do not say so; the file name is the same text in both pages |

**Second half of the same gap.** The generator finds topic pages in `EXPLAINERS`, the project's own `docs/explainers`.
The spec's worlds put them in the page root. The two are one folder in every world, so a build that keeps a topic link
whose page is not in the page root (another `EXPLAINER_SERVE_ROOT`) is seen by no target either.

**Smallest fix.** In Task 5: the list given to `only_pages` also holds the names of the topic pages that are in the page
root. In Task 2: the topic field of `w5_cards` is the `href`. Add to the NOT MET cells of `w5-cards-*` and
`w5-served-alone`: "the topic page named without its link". The step is the plan's first text; the description of
`w5_cards` (lines 308–309) is round 1's fold (2a530883f, 9272943c3). No line of round 2's fold is involved.

### CL3-2 — MINOR — Task 5, W8 (lines 172, 437–438): the card then says an existing backlog row does not exist

`render_goal` prints `title="no such backlog row"` and the class `key-missing` whenever `key_link` gives None. With the
backlog page absent from the page root, None means "no page". Run with row 2 in `ROWS` and no `backlog-table` in the list:

```
<span class="chip key-missing" title="no such backlog row">backlog #2 · survives</span>      missing_row: False
```

The same trial on this repository's page: "no such backlog row" 0 times before, 6 after. The plan says only that the link
is left out, and no case refuses the false title. `page_markup.key_html` already does it right: it asks `missing_row`
first and else prints plain text. Fix: say so in Task 5, and add the false title as a NOT MET case of `w5-served-alone`.
Not caused by a fold.

### CL3-3 — MINOR — W2 (lines 166, 369): "both places" are three, and one is cut to eight characters

The commit and the day stand in the page's top line, and the commit again in each card's head, which prints
`esc(a.get("head","?")[:8])`: `no commit yet` would read "no commi". The case's `no "unknown"`, read over the whole HTML,
refuses a right build: the style sheet holds `.tag.unknown`. Fix: name the three places, say that the card does not cut
the words, and read the visible text. Not caused by a fold (15fe4070b).

### CL3-4 — MINOR — W6 (line 170): the page would say two things of one document

A document listed under "Header not read" is still counted by `excluded_count` in "N more under docs/superpowers/specs
and /plans declare no anchor and are not shown". It does declare one. Fix: take it out of that N, or reword, and say
which, because `w5-page-words` compares that count with the instrument's.

### CL3-5 — MINOR — W5 (lines 169, 366): "the line's text" is not in what the parser returns

Run: `parse_status` on `**Status:** Draft` gives `(None, "`**Status:**` starts with 'D', which is not a status marker.
Use one of: …")`. Only the first character is there. The builder must read the line a second way, and the plan does not
say where. Fix: name the place, in `page_markup.py` beside `parse_status`, or print the parser's own reason.

### CL3-6 — MINOR — Task 3, W7 (line 368) and `%ct`: "newest" has no answer for two commits of one second

`%ct` is in whole seconds. Trial of the repair, one number on two commits:

| Times | spec read first | plan read first |
|---|---|---|
| 100 and 200 | newer | newer |
| 100 and 100 | older | newer |

Commits that a test world makes one after another often share a second, so the W7 case, and a used world that shows this
state, can be red or green by chance. Fix: one sentence: these worlds set `GIT_COMMITTER_DATE` (`fixture_git` allows it)
at least a second apart. Caused by round 1's fold (`%ct` is its line).

### CL3-7 — MINOR — Task 3 (line 364): "armed" and "not armed" are not what a claim says

`AnchorClaim` has `line`, `slug`, `well_formed`, `adrs`. "Armed" is a property of a node's slug in
`check-goal-status.py`. Fix: "well formed" and "not well formed". Caused by round 1's fold.

### CL3-8 — MINOR — Task 6 (line 473): which helper scripts run beside the generator of `WAVE5_BASE`

The plan does not say whether the old generator runs with the old or the new `page_markup.py`, `check-anchors.py` and
composer. With the new ones, a change that reaches the page through a helper is in both pages and is not seen. G8 says
"the generator before the wave". Fix: the old page is built by the whole `scripts/` folder of `WAVE5_BASE` over today's
documents. Caused by round 1's fold (2a530883f).

### CL3-9 — MINOR — Task 4 (line 391): the example format leaves the history to guess

An example names world, path and commit subject. Not said: in which order commits are made, that files with one subject
are one commit (needed for the shared pull request), and whether the data file and the topic page, which G3b's world also
takes from the examples, are committed. Fix: one sentence for each.

### Claim A: every clause of G1 to G8

"Caught" names the line whose case goes NOT MET. Except where a run is named, this table was made by reading.

| Clause | Cheapest wrong build | Caught by |
|---|---|---|
| G1 closure, "0 gaps" | the generator's entry misses a file | 275, pin 279 |
| G1 the 25 members | wave 4's 24, or one swapped | 275 |
| G2 exit, page of this run | prints the line, writes nothing | 315 |
| G2 one card a node, its name | a second card; a wrong name | 315 |
| G2 nothing new under home; one question box | writes to `~/explainers`; no tray | 315 |
| G2 smallest data file, equal cards | cards change with a data file | 316–317 |
| G3a file, an example a row | page without one row | 400 |
| G3a worlds from the examples alone | a helper file added by hand | 400 |
| G3a words of R10 and R11 | the page's words drift | 400 |
| G3a what the line counts; the newest (CX4-4) | either sentence left out | 400 |
| G3b rows other than the topic link; missing side; shared N | one row with another value | 402 |
| **G3b the topic page's link** | **Task 5 as written** | **not surely: CL3-1** |
| G3b a value its own inputs do not give (CX4-1) | the other node's value | 402 |
| G3b milestone class (CX4-3) | another class | 402 |
| G3b coverage; "a name only" | two worlds alike in a row | 404, 402 |
| G4 "716", any count not made in the world | one fixed count left | 362 |
| G4 record number or path; "Enforced by" | the footer as today | 362; used 1 by 405 |
| G5 alone: 200; no dead link; the line with all names | one link left; one name left out | 438 (the false title: CL3-2) |
| G5 full: line, node links, `depends` links, 200, id | one of them missing | 440 |
| G5 here: a failed rebuild is shown | the record stays in the old folder | 323, run by 471 |
| G6 R1 to R3 | the old text with four names; R3 refuses | 433–434 |
| G6 R4, R5, R6, R8, R13 | another exit code or other words | 433–435 |
| G6 R7, R11, R12 | the card stays silent | 433–434, 365, 366, 369 |
| G6 R9 | a traceback | 434, 436 |
| G6 R10, both forms, output and page | one form, or one place | 434, 367 |
| G6 refusal writes nothing, both start states | writes the fragment first | 434–435 |
| G7 three worlds, 0 or 4; used 1 none NOT RUN | a raise; a third case NOT RUN | 469–470 |
| G8 lines of other kinds | a state changes | 474 (bound: CL3-8) |
| G8 suite: exit, 118, none NOT RUN | a case dropped | 472 |
| G8 waves 1 to 4 still MET | `fetch_under_root` changed wrongly | pins W1 to W4 in CI |
| G8 variable unset: same file; `/goals` 200 | page written to the page root always | 319, 474 |

Right builds a target would refuse: a right W2 page, by the CSS class (CL3-3); a right W7 build, by chance (CL3-6).
A third is possible: the page holds `/src/…` links, which the server answers and which are no page of the page root;
`w5-served-alone` must not count them. The plan does not say so.

## Held

- **A.** All clauses but the topic link have a case that breaks them, by the table.
- **B, `written_by_run`.** Built under `fetch_under_root`, `w4_page_run` unchanged: `w2-page-under-project-root`,
  `w4-missing-input-R1` and `w4-main-page` each `1 met, 0 not met, 0 not run`, exit 0. An old page with a run that writes
  nothing: NOT MET; time set back: NOT MET; written: MET.
- **B, `thread_prs` with `%ct`.** Two commits of one day: the newer in both orders. No other script reads this data
  (grep over `scripts/*.py`). The suite stops with a `KeyError` until its hand-written lines and records gain the
  field, as line 357 says; then 118/118. Two mutation anchors need re-binding (`the history query stops following
  renames`; backlog #1142's in the instrument); line 122 covers that.
- **B, the pattern.** No claim differs in 247 documents. Both forms of R10 are found as not well formed, and the five
  prose lines are no claim. Suites: `check-anchors` 40/40; `gen-goals-page` 118/118; `check-goal-status` 34/35, its
  identity case red, until its copy moves, then 35/35. `check-anchors.py` prints 96 headers and 18 nodes (its exit code was not read).
- **C.** Run again and true: M17 (but for the two features suites), M18, M19, M21 (not its count of 264), M24 (here
  118/118; a data file with a root and two rows of its own 118/118; backlog line not rendered: the relation's case is
  red). The sums of *Prices* agree: 97 entries, 1863 s, 996 minutes.
- **D.** Tasks 1, 2, 3, 6 and 7 can be built in order; the names each consumes are made earlier. `verify-2` checks out
  the full history, so a literal `WAVE5_BASE` can be read there. The places to guess are CL3-1, 3, 5, 8 and 9.
- **E.** No fact with two values was found beyond CL3-3. The two *Points reported* are put to the owner, not decided.

## Not checked

- **A.** No target exists yet, so no wrong build was run against one; CL3-1 and CL3-2 were run on the generator.
- **B.** The anchor pattern against the suites of `check-features.py` and `gen-features-page.py` (M17 names them).
- **C.** M20, M22, M23 and M25 were not run again, nor M24's bare worlds and "relation not collected". Round 1's fold
  was read through the plan's present text and the first part of its diff, not line by line.
- **D.** No task was built whole. Whether the first-page retry still fires when the page root holds only a topic page.
- **E.** Nothing was run for it; by reading only.

VERDICT: NOT CONVERGED
