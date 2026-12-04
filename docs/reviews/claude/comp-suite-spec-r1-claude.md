Reviewed head: 93635c760abfd96dbac1f55a6fa3bcd2a9252211

# Comprehensibility suite spec (re-baselined), round 1, Claude half

Subject: `docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md` at `93635c76`.
Mandate: adversarial. Every claim below was checked against the tree at that head, unless it names another commit.

## Findings

### H1 (High): Q2-A cannot be implemented as written. "Needs-you backlog rows" and "references" each have two meanings in the repository, and the spec picks neither
- **Where:** §6 Q2-A; §4 row 1.
- **Evidence:**
  - Q2-A defines *waiting until picked* as "needs-you backlog rows that no live entry references", and says backlog #473 "is rewritten to that". The rewritten text is never given.
  - "Needs-you rows" can mean the `status: needs-you` facet value. That value is not built (backlog #471 is open, `docs/backlog.md:460`). It can also mean today's `NEEDS-OWNER` / `NEEDS-OWNER-ACTION` marker, which `scripts/goal-tree.py:131` and `needs_owner` (`:1510`) read.
  - "References" can mean the declared `row: N` field that backlog #473 and the 11-02 spec §7 require. That field does not exist: `scripts/session-state.py` has no `row` field. It can also mean the `decision: backlog #N` / `action: backlog #N` identity that `consolidate` (`scripts/goal-tree.py:1504`, `:1647`) already merges on.
  - The answer also leaves an ask file that carries `decision: backlog #N` unplaced: is it a "live entry"? Today `consolidate` folds that ask into the row's item. Under Q2-A the ask is *blocking now* and the row is *waiting until picked*, so the two groups would need to be disjoint over a merged item.
- **Fix:** state the rewritten #473 in this spec:
  - the row predicate: today's marker, or the #471 facet, and if the facet then #471 is a dependency;
  - the reference: the existing IDENTITY grammar, or a new `row:` field with its producer;
  - whether ask files count as live entries;
  - which group a consolidated item lands in.
  Add a FAILS IF that names those.
- **CHANGES OWNER ANSWER Q2:** no. This completes the answer; it does not reverse it.

### H2 (High): Q4-A and the §5 gate need to know each hand-written page's type, and about two thirds of the `-brief-` files are neither type
- **Where:** §1 second table (rows 5, 6 and 8); §4 row 3; §5; §6 Q4.
- **Evidence:**
  - §4 says "Walkthrough pages are still named `brief`" and counts every `-brief-` fragment as one.
  - At `93635c76`, 24 fragments carry `-brief-`. About 8 of them are spec walkthroughs (`…-spec-walkthrough`, `…-prespec-walkthrough`, `…-inventory-walkthrough`). The rest are status briefs from the retired `/brief` skill, for example `2026-10-02-brief-project-status`, `2026-09-24-brief-velocity-ledger` and `2026-09-20-brief-session-status-324`.
  - One walkthrough is named `-topic-`: `2026-11-03-topic-review-q0-walkthrough.fragment.html`.
  - §1 lists only two kinds of hand-written page and two frozen archives, so the old status briefs have no row and no question.
  - The old-briefs question that the 11-02 spec §2 gave them ("Where did one body of work stand on day D…") is dropped from §2.
  - §5 keys `PAGE_QUESTIONS` by `topic` and `walkthrough` but never says how a page is assigned a type. The filename cannot do it: Q4-A keeps old names.
  - `scripts/brief-compose.py:2011` hard-codes the default output name `<date>-brief-<slug>.html`. "New files are named `-walkthrough-`" therefore needs a change there, or a `--out` convention, and the spec names neither.
- **Fix:**
  - Add a row to §1 and §2 for the legacy status briefs: frozen, with no question, or the 11-02 question.
  - State how a page declares its type. A `<meta>`, as backlog #475 does for the subject, would work.
  - Name the mechanism that produces `-walkthrough-` filenames.
  - Correct §4 row 3 to "walkthrough pages, and old status briefs, are named `brief`".
- **CHANGES OWNER ANSWER Q4:** no.

### M1 (Medium): The baseline is stale at the reviewed head, and the COUNTED figure is wrong even at its own commit
- **Where:** §1 heading ("read from code at `585e7e79`"); §4 row 3; §7 row 3.
- **Evidence:**
  - §7 says "19 `-brief-` and 20 `-topic-` page fragments", COUNTED at `585e7e79`. Counting with `git ls-tree` at `585e7e79` gives 39 fragments: 21 with a `-brief-` prefix and 18 with a `-topic-` prefix. By substring the figures are 21 and 21, because 3 names carry both.
  - At `93635c76` there are 42 fragments: 24 with `-brief-` and 21 with `-topic-` by substring.
  - Neither reading gives 19 and 20.
  - The head is 17 commits past `585e7e79`, and they include PR #683 (backlog #768), which changes §4 and Q3 (see M2).
- **Fix:** re-read §1 and §7 at the head being approved, record the counting rule (prefix or substring), and give the numbers from it.
- **CHANGES OWNER ANSWER:** no.

### M2 (Medium): Backlog #768 is built and closed, so Q3 rules on a merged feature, and §4 misstates the 11-02 rule it cites
- **Where:** §4 row 2; §6 Q3.
- **Evidence:**
  - §4 says "backlog #768 adds it to `/goal-tree`". In fact backlog #768 is `✅ CLOSED 2026-12-02` (`docs/backlog.md:714`), merged as `2e9a4988` (PR #683), before the owner's 12-03 answers.
  - The line is drawn as a link: `scripts/goal-tree.py:4002` produces `<a href="/features#goal-…">N open backlog rows not shown here…`. The count comes from `gen-features-page`'s functions (`:2792`).
  - §4 also says "the 11-02 falsifier forbids a count off its owner page". The 11-02 spec §7 says the opposite of a ban: "a page shows a count or state another page owns, **as text and not a link**". The same words appear in backlog #474's FAILS IF. A linked count was already allowed.
  - So Q3 had in effect been decided twice, once in prose and once in code. Option B would have meant removing a merged feature, and the question as put did not say so.
- **Fix:** rewrite §4 row 2 to say #768 is built, as a link, and that 11-02 already allowed a linked count. What Q3-A adds is the "same function" clause. Point the §5 Q3 clause at the existing line.
- **CHANGES OWNER ANSWER Q3:** no. The answer stands. The owner should be told that Q3-B would have reverted PR #683.

### M3 (Medium): Half of the Q3-A condition has no falsifier, and "a number another page owns" has no registry for the gate to read
- **Where:** §5, the Q3 clause.
- **Evidence:**
  - Q3-A requires two things: (a) the number is computed by the owner page's own function, and (b) it is drawn as a link.
  - §5's FAILS IF tests only (b), from rendered HTML.
  - (a) is not observable in HTML. It needs a source check, for example that the producer imports the owner's function. Backlog #768's own FAILS IF compares the two pages' counts, and §5 does not carry that over.
  - The gate also cannot tell which numbers "another page owns" unless something declares them. `PAGE_QUESTIONS` holds questions, not owned quantities.
- **Fix:** add to §5 a declaration of owned numbers, per page type, or an explicit list (#768's count, the NEEDS YOU count). Add a falsifier for (a): "the number on page X differs from the owner page's number on the same build".
- **CHANGES OWNER ANSWER Q3:** no.

### M4 (Medium): §2 drops the 11-02 spec's "Must NOT restate" column, and §5 keeps only the goal tree's slice of it
- **Where:** §2; §5.
- **Evidence:**
  - The 11-02 spec §2 had a "Must NOT restate" cell per page. The 11-23 spec §3 has a "Does NOT show" row: `/goals` must not show activity or open-gap COUNTS, `/features` must not show decisions or requests, and `/goal-tree` must not show documents.
  - Backlog #479 makes the gate check "each §2 *Must NOT restate* cell made concrete".
  - The new §2 has no such column, and §5's list covers only goal-tree-owned items (the NEEDS YOU count, open PRs, since-T).
  - The plan would have to rebuild the list from two older specs, which is the two-documents problem Q1-A exists to end.
- **Fix:** add a "Must NOT show" column to §2, taken from 11-23 §3 and from 11-02 §2 less the retired rows, and have §5 cite it.
- **CHANGES OWNER ANSWER:** no.

### M5 (Medium): Q5-A's new slug `needs-you` is already a value in two other vocabularies
- **Where:** §6 Q5.
- **Evidence:**
  - `needs-you` is one of the four closed values of the status facet (11-02 spec §4 table, backlog #471).
  - It is also a document state in `check-goal-status.py`'s vocabulary ("🟠 current/needs-you", 11-02 spec §4, *Not a facet*). It is the skill name `.agents/skills/needs-you/` too.
  - Making it a node slug also makes it a goal-facet value. A text such as "the needs-you rows" then has two readings, goal and status.
  - This spec's own Q2-A uses "needs-you backlog rows" in the status sense, inside the same table that names the node `needs-you`.
  - ADR-0016 requires slugs unique across current and former slugs. It does not cover other facets, so no guard would catch this.
- **Fix:** put the collision to the owner with an alternative, for example `owner-decisions`. Otherwise record that it was accepted knowingly, and qualify every status use as `status: needs-you`.
- **CHANGES OWNER ANSWER Q5:** yes, possibly. This is evidence the owner did not see, so it goes back to them; it is not a matter of taste.

### M6 (Medium): `PAGE_QUESTIONS` "beside `REGENERABLE`" leaves its reader, the server's handling of it, and the plugin-owned types unsaid
- **Where:** §5, first paragraph.
- **Evidence:**
  - `scripts/regen-pages.py:134-136` says the server reads "the four module-level assignments" from this file by `ast`. `register_pages` in `scripts/explainer-serve.py` fills exactly three tables. The spec does not say whether the server reads a fifth table, or only the new check does.
  - `topic` and `walkthrough` are not runner keys. They belong to the explain skill and `brief-compose.py`, which wave 1 and wave 2 ship to other projects.
  - Putting their questions in a per-project runner means every project's runner must re-declare plugin page types. That contradicts the spec's own reason: "the declaration travels with the registration".
- **Fix:** name the reader, either the gate script only or `register_pages` too. Put the `topic` and `walkthrough` declarations with their producer, `brief-compose.py` or the skill, or justify keeping them in the runner.
- **CHANGES OWNER ANSWER:** no.

### M7 (Medium): §2's source of truth for `/goals` disagrees with the registered `PAGE_SOURCES`, the table §5 sits beside
- **Where:** §2, the `/goals` row; `scripts/regen-pages.py:160`.
- **Evidence:**
  - §2 gives `docs/features.md`, spec and plan headers and ADRs as the source of `/goals`, and `gen-goals-page.py` does read `docs/features.md`.
  - `PAGE_SOURCES["goals"]` is `["docs/roadmap-to-launch.md"]`, and `gen-goals-page.py` never reads that file.
  - `/_stale` therefore watches the wrong file for `/goals`, so two places give two answers about what the page is built from.
- **Fix:** add a mechanical correction to §4 for `PAGE_SOURCES["goals"]`, or a §5 clause that `PAGE_SOURCES` matches §2's source column.
- **CHANGES OWNER ANSWER:** no.

### L1 (Low): §5 misquotes backlog #384's falsifier as "kept"
- **Where:** §5, the last paragraph.
- **Evidence:** the row (`docs/backlog.md:374`) says "a page exists whose stated question another page also **answers**". §5 says "also **declares**". That narrows a semantic test to a textual one, which is the bound §5 itself admits.
- **Fix:** quote the row verbatim.
- **CHANGES OWNER ANSWER:** no.

### L2 (Low): Several requirements have no FAILS IF
- **Where:** §6 Q1-A, Q4-A, Q5-A; §4's mechanical corrections.
- **Evidence:** none of the following states an observation that would make it fail:
  - Q1-A: a note at the top of the 11-02 spec. It is not applied at the head; the 11-02 spec still carries two notes, at lines 10 and 112, and its Status is still 🟠.
  - Q4-A: new files are named `-walkthrough-`.
  - Q5-A: the rename, partly covered by the `was:` guard.
  - The three backlog-row text corrections.
- **Fix:** add one line for each. For example: "FAILS IF a fragment added after the plan's merge carries `-brief-`"; "FAILS IF the 11-02 spec's Status is not one of `check-goal-status`'s non-current values, or carries no pointer here". Say which value the 11-02 spec takes: ⛔ obsolete or something else.
- **CHANGES OWNER ANSWER:** no.

### L3 (Low): §2 says it copies the 11-23 questions, but the sentences differ, and the §5 gate compares sentences exactly
- **Where:** §2, the introduction and rows 1 and 3.
- **Evidence:**
  - The 11-23 spec §3 gives "What is happening under it, and what happened?". §2 gives "What is happening under each goal, what waits on me, and what happened?".
  - For `/features`, "against it" became "against each part".
- **Fix:** say that the sentences were revised, or use 11-23's wording.
- **CHANGES OWNER ANSWER:** no.

### L4 (Low): Citations that do not say what they are cited for
- **Where:** §3.
- **Evidence:**
  - "moves producers, not page roles" is cited to the explain-plugin wave-1 spec §3. That section is a component scope list and says nothing about page roles, so the claim is an inference.
  - "The dashboard: retired; no change-log page" is cited to the 11-24 O1. O1 retires the page and does not mention a change-log page.
  - The approval time is given as 20:45, but `docs/explainers/questions.md` records the approval at 20:44:47.
- **Fix:** mark the first two as inferred, or cite the text that says them. The time is cosmetic.
- **CHANGES OWNER ANSWER:** no.

## Verified true (selected)
- `REGENERABLE` has exactly four keys (`regen-pages.py:141`).
- `RETIRED_FILES` redirects work-lines and the dashboard (`explainer-serve.py:492`).
- `PAGE_SKILLS = ["explain-topic"]`.
- `NEEDS_SOURCES = ("asks","ledger","backlog")` plus `needs_from_tree`.
- `gen-work-lines.py` exists and is used only as `goal-tree`'s plan reader.
- PR #627 is dated 2026-11-23 and PR #644 deleted the dashboard.
- Backlog #470, #474 and #478 are ✅; #471, #392, #475, #476 and #479 are open; #392 contains the dashboard-entry sentence.
- The 11-02 spec's D1, D2, D3, R2, R3, R7, R-open-4, §8 choice 9 and the 20:47 quote all exist as cited.
- The 11-23 spec's D2, D3, §3 and §3.4 exist, as do the 11-24 spec's O1 and §2.3.
- The node `dashboard-decisions` is at `docs/features.md:212`.
- Q1–Q5 = A, recorded in `docs/explainers/questions.md`.

## Commands run

| Command | rc |
|---|---|
| `git ls-tree` counts at `585e7e79`, `bff2a555`, `HEAD` | 0 |
| `python3 scripts/check-anchors.py` | 0 |
| `python3 scripts/check-docs.py` | 0 ("Documentation integrity OK") |
| `python3 scripts/record-review-verdict.py --help` | 0 |

## NOT RUN
- No served page was opened, and no server was started.
- No generator was run.
- `goal-tree.py --snapshot` was not run, so live NEEDS YOU contents were not observed.
- No self-tests were run.
- `check-vocabulary-collisions.py` was not run against a hypothetical `needs-you` slug; M5 rests on reading the documents.

VERDICT: NOT CONVERGED
