Reviewed head: 0807573ae5f877ba305fe53b4e21d0100430e852

# Round 3 — `explain-w2-5c` — Claude half (adversarial)

Head reviewed: `0807573ae`. Scope: `git diff 98f43b421..HEAD` (the r2 Codex files, the sweep-growth row 47 s -> 37 s,
the r2 coordinator doc, backlog #1008 closed `done` "decided KEEP", one comment in `scripts/check-shipping-sets.py`,
r1 CL-L2 `filed` -> `declined` with a dated note). I re-checked the merge `98f43b421` only where the delta depends on
it: master's 11 s row for Task 5b.

## What I tried to break, and what held

1. **37 s.** `python3 scripts/check-sweep-growth.py --base origin/master`: growth **50.8 s**, allowance **51 s** from
   2 rows, rc 0. That matches the r2 doc. Per target (`run_check(...)["top"]`): `check-page-links.py` 28.6 s (two new
   mutations, about 14.3 s each), `gen-backlog-page.py` 22.2 s (one new mutation). So the row's two original mutations
   cost 22.2 + 14.3 = 36.5 s, which rounds up to 37. The fold row's one mutation costs about 14.3 s and is recorded
   as 14. 37 + 14 = 51 is the smallest pair of whole numbers that covers 50.8, and no Task 5b mutation is counted in
   it (master's 11 s row covers that one). The row's text is accurate: "measured growth 50.8 s" is the branch's
   total, and the row says so as context. A smaller value would turn the gate red. A larger one would bring back the
   double count that CX2-L1 removed. There is no slack left: 0.2 s. `--self-test` 50/50.
2. **KEEP.** `scripts/page_markup.py:29-34` says: "`scripts/check-page-links.py` is the guard: no such href built
   anywhere else in `scripts/`, no key left unlinked on a built page, no internal fragment without its id". It also
   names the checker at :301, :337 and :493. So the claim that the docstring names the checker as its link guard is
   TRUE.

   No shipped file RUNS the checker: page_markup's mentions are prose, and no shipped hook or skill calls it. KEEP
   is therefore a standalone tool, which is what the comment says.

   I ran it from a simulated installed layout: every `installed_files` entry of `comprehensibility` copied to a
   scratch root. Its imports resolve there (`page_markup`, `fixture_git`, `check-features.py`, the generators, all
   shipped). Results:
   - `--sources`: rc 0.
   - default: CANNOT RUN (G8: `docs/features.md` missing), loud.
   - `--build --ci`: CANNOT RUN (the generators cannot find `docs/backlog.md` / `docs/features.md`), loud.
   - `--self-test`: **106/109**. Three G8 and `main` cases read the live tree.

   The moved Task 5c case passes in that layout. See LOW-2 for whether this counts against KEEP.
3. **`declined`.** It is in `ANSWERED` (`check-review-decision.py:940`), so a Low `aim: deliverable` finding marked
   `declined` is answered. `check-review-decision.py --subject explain-w2-5c` reads both rounds with no undecidable
   header (it says ROUND_OWED; this round is the one owed). The 5b precedent
   (`origin/master:docs/reviews/coordinator/explain-w2-5b-r1-coordinator.md`) also changed the disposition in place
   and appended a dated note. Unlike 5c, it ALSO struck the superseded ruling text in the table (`~~**FILED, the
   owner's.**~~ ⟳ **FIXED …**`, its line 42). 5c did not; see LOW-1.

   On the choice of word: `declined` is defined as "the defect is real, and we are not fixing it". `refuted` ("NOT a
   defect") arguably fits a keep-or-drop question that was answered "keep" better. Both are in `ANSWERED`, and r1
   rated it a decision rather than a defect, so I do not raise this as a finding.
4. **Backlog row.** `gen-backlog-page.py --self-test` 286/286. `backlog_status.py --self-test` 100/100.
   `backlog_vocab.STATUSES` = `('open', 'parked', 'needs-you', 'done')`, so `done` is valid. `check-backlog-closure.py`
   gives a warn-only hygiene line with no #1008 problem.
5. **Touched scripts' self-tests.** `check-sweep-growth.py` 50/50. `check-review-decision.py` 274/274.
   `check-shipping-sets.py --self-test` 241/241, rc 0. The script change there is a comment only.

## Findings

**LOW-1 — r1's Rulings table still says CL-L2 was FILED.**
`docs/reviews/coordinator/explain-w2-5c-r1-coordinator.md:28` still reads "**FILED as backlog #1008** (a decision:
keep it … or drop it …)". The YAML header at :20 now says `declined`, and the appended note at :43-49 says DECLINED.
The 5b precedent struck the superseded ruling and pointed to the note.

Failure scenario: someone reads the Rulings table, which is the human-readable ruling, and sees FILED with #1008
open-ended. That contradicts the header the tools read and the backlog row, which is `done`. Nothing machine-checked
breaks.

Fix: strike the ruling text and add `⟳ DECLINED (keep) 2026-12-19, see the note at the end`.

**LOW-2 — "a user of the package can run that guard" is only partly true from the installed layout.**
The claim appears at `docs/backlog.md:984` and is the reason given in the comment at
`scripts/check-shipping-sets.py:3615-3616`. From a copy of `comprehensibility`'s `installed_files`:
- `ROOT = Path(__file__).parent.parent` (`check-page-links.py:75`) is the plugin root.
- `--sources` scans the plugin's own `scripts/`, not the user's.
- The page modes are CANNOT RUN.
- `--self-test` is 106/109.

This is pre-existing (the checker has shipped since 2026-12-12) and package-wide. From the same layout,
`gen-backlog-page.py`, `check-features.py` and `gen-goals-page.py` self-tests all exit 1, and harder (tracebacks).
The checker's failures are loud, never fail-open. So KEEP adds no new broken file, and the decision stays
defensible. But the reason recorded for it over-states what an installed user gets.

Failure scenario: a user runs `check-page-links.py --self-test` in the installed plugin, gets rc 1, and the recorded
reason for shipping it does not prepare them for that.

Fix: optional. Qualify the sentence ("runnable from a checkout; from the installed tree it shares the package's
plugin-root limitation"), or leave it, since the limitation belongs to the package, not to this row.

No BLOCKER, HIGH or MEDIUM.

VERDICT: CONVERGED
