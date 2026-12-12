Reviewed head: 13ac8c1d2c4c9e29e09b9228fad42a2c7870b0e6

# Plan review r3 — Claude half — explainer subject and back-links (backlog #475)

Subject: `docs/superpowers/plans/2026-12-12-explainer-subject-backlinks.md` at the head above, against
`docs/superpowers/specs/2026-12-02-comprehensibility-suite-design.md`. Round 3 is the last full bug hunt before the
round cap. It weights the r1/r2 folds: Task 2b, the Step 0 goldens and `GOLDEN_RECORDS`, the Step 6 HEAD checks,
`fragment_texts`, the conditional CSS rule, and the placement refusal.

## Findings

### R3-CL-H1 — HIGH — FOLD-INDUCED: r2 — the goals golden holds a LIVE repository count, so any new spec or plan reds case 4.1

- **Where:** plan :467 (case 4.1), :476-483 (Task 4 Step 0); `scripts/gen-goals-page.py:945-946,962`.
- **The defect:** `build()` does not depend only on its arguments. At :945 it reads
  `total_docs = sum(1 for sub in SUBDIRS for _ in (DOCS / sub).glob("*.md"))`, then `hidden = excluded_count(total_docs, docs)`.
  :962 writes that count into the page as
  `<span class="absent">{hidden} more under docs/superpowers/specs and /plans`.
  Step 0 captures that number into `scripts/fixtures/gen-goals-page.no-subject.golden.html` as of the capture
  commit. Measured on this head: 217 documents, so the page reads "216 more under …".
- **Failure scenario:**
  1. The next spec or plan added to `docs/superpowers/` (twelve were added in the last month) changes the count.
  2. Case 4.1 goes red byte-for-byte. This plan itself trips it: the S2 branch receives one at its next master merge-in.
  3. CI's `check-selftest-counts.py` (ci.yml:852) runs the suite and reports it red, on a PR that never touched the goals page.
  4. The plan's remedy, "regenerates the golden … in the same commit" (:483), puts that duty on every unrelated spec or plan author. Nothing tells them.
- **Why nothing catches it today:** Step 0's two-run `cmp` (:480-482) runs both builds against one tree, so it cannot see this.
- **Fix:**
  - Build both the capture and case 4.1 against a fixed docs tree: point `DOCS`/`SUBDIRS` at a temporary directory with a known file count, restored in `finally`.
  - Alternatively, compare with the `absent` span normalised in both the golden and the output, and say so in the case.
  - Then state, as a case-4.1 precondition, that the golden reads no repository state. The backlog golden needs the same scrutiny (`build` over `SAMPLE`; GROUPS and DEPENDS are constants, see M1).

### R3-CL-M1 — MEDIUM — FOLD-INDUCED: r2 — both goldens freeze other files' output, so an edit elsewhere reds two suites it does not name

- **Where:** plan :405 (3.1), :421-422, :467 (4.1), :483.
- **What the goldens freeze:**
  - Both pages embed `page_chrome.chrome_css()`, `chrome_bar` and `chrome_script`, and `ask_answerer.regenerated_head`.
  - The backlog page also embeds the `GROUPS`/`DEPENDS` constants. Its drift box lists all 38 GROUPS items.
- **How often those files change:** `page_chrome.py` changed 7 times since 10-01; `gen-backlog-page.py` changed 11 times.
- **Failure scenario:**
  1. Someone edits `page_chrome.py` or `ask_answerer.py`, or adds a GROUPS row.
  2. That turns `gen-backlog-page --self-test` and `gen-goals-page --self-test` red with a byte diff.
  3. The rule for regenerating the goldens lives only in this plan (:422, :483). A future author meets a bare "differs from golden" with no pointer.
- **Fix:**
  - Make the failure message of 3.1 and 4.1 print the one-line regeneration command and the golden's path.
  - Better, build the baseline in the same run from the fork-point script. Otherwise accept the coupling explicitly in the plan's bounds.

### R3-CL-L1 — LOW — pre-existing (not a fold) — the case-count rule reads as if only one script declares a count

- **Where:** plan :146-147.
- **The defect:** the parenthetical "(`check-page-types.py` does)" reads as the only instance. In fact all seven touched suites declare a count in their docstring:
  - `page_markup` 272;
  - `brief-compose` 317;
  - `gen-backlog-page` 254;
  - `gen-goals-page` 95;
  - `check-page-types` 64;
  - the other two 136 and 176.

  Of the tasks, only Task 5 Step 5 (:582) says "update the docstring's case count". Tasks 1, 2, 2b, 3 and 4 add cases and never say so.
- **Failure scenario:** an implementer who follows Tasks 1–4 literally leaves the counts stale. `check-selftest-counts.py` in CI then reds the PR.
- **Fix:** give each task's commit step "update the docstring's case count; `python3 scripts/check-selftest-counts.py`". Alternatively, reword :146 to "every script above declares one".

### R3-CL-L2 — LOW — FOLD-INDUCED: r1/r2 — Task 4 Step 6's comparison is not a literal command

- **Where:** plan :505-506.
- **The defect:** "Confirm each `after` page equals its `before` page but for the build stamp and the sha" names no command, and the masking is under-specified. Measured, the HEAD and fork-point builds also differ in:
  - the provenance minute timestamp;
  - the eyebrow sha;
  - the `%as` edited stamp;
  - possibly the tray source.

  Each implementer will invent a different mask, and a loose one hides a real diff.
- **Fix:** give the literal masked diff, e.g. a `python3 -c` that applies named regexes for each stamp field to both files and runs `difflib`. Expect empty output.

### R3-CL-L3 — LOW — FOLD-INDUCED: r2 — Task 4 Step 0 commits a script edit without an anchor resolve

- **Where:** plan :476-482.
- **The defect:** Step 0 lifts `_busy` (inside `self_test`, ~`gen-goals-page.py:1661`) to module-level `GOLDEN_RECORDS` and commits it. It does not run the all-manifest anchor resolve that every other edit of a manifested script runs.
- **Why it is only LOW:** no entry in `gen-goals-page.json` (42) anchors on those lines today. The gap is harmless now but unstated.
- **Fix:** append "anchor resolve" to Step 0, as Task 5 Step 5 does.

## Verified, no finding

- **Pin arithmetic** matches the measured manifests: page_markup 122→131, brief-compose 191→196→200, gen-backlog-page 86→90, gen-goals-page 42→47, check-page-types 70→81.
- **Goldens:**
  - `scripts/fixtures/` exists.
  - Neither golden holds a canonical-source token.
  - Their byte counts match the plan.
  - `scripts/` is outside the reference-namespace scope.
- **Step 6 builds:** both generators build to `--out` from a worktree (the backlog build took 56 s). `goal-tree` builds too.
- **`check-page-types.py --base origin/master --built <dir>`** on this head: 0 problems, rc 0. `built_pages` requirements are met.
- **Task 3 card placement** is feasible inside `card()` (`gen-backlog-page.py:1864-1935`).
- **brief-compose's head/body split** on the first `</style>` (:1939) and `place_bar` keep a head meta in the head, so the subject meta survives compose.

VERDICT: NOT CONVERGED
