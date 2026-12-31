Reviewed head: ebfaf87dbdd75e655f2ddb124910b429d41ad455

## Findings

### CL-1 — BLOCKER (by the brief's definition: this repository's page says something false; the fix is one sentence)
**Place:** `scripts/gen-features-page.py`, `render`, the first legend paragraph; its copy in `WAVE3_HELD_WORDS` of `scripts/check-explain-waves.py`.
**Claim:** "A commit is plain text; a pull request number inside it is a link only where the subject writes “PR #N” and the project has a GitHub remote."
**What is true:** a commit goes through `inline_md` in `_frag_div`, then through `page_markup.link_html`. A `backlog #N` in the subject is a link to the backlog page, with any remote or none; a bare URL is a link; code marks and bold marks are drawn as such.
**Evidence:**
- This repository's own page, built with `--fragment-only` in a clone at this head: 40 commit rows shown, 30 hold a link, and all 30 hold a `/backlog-table#` link. The note is false for three rows in four on the page it describes.
- Scratch project with no remote, subject ``Beacon `code` and **bold** https://example.com/x (#4)``: rendered `Beacon <code>code</code> and <strong>bold</strong> <a href="https://example.com/x">https://example.com/x</a> (#4)`.
- Same project, subject `Fix beacon after PR #7 (backlog #1) (#3)`: rendered `Fix beacon after PR #7 (<a href="/backlog-table#i1">backlog #1</a>) (#3)`.

**Smallest fix:** drop "A commit is plain text;" and say only what holds: "The commit itself is not a link. A pull request number inside it is one only where …". Change the held words with it. Row 1089's "checked against the code" is then true.

### CL-2 — MINOR
**Place:** the same sentence, "and the project has a GitHub remote".
**What is true:** `page_markup.origin_repo` reads the remote named `origin` and no other.
**Evidence:** scratch project, subject holding `PR #7`. A GitHub remote named `upstream` and no `origin`: `PR #7` is plain text. `upstream` on GitHub and `origin` on GitLab: plain text. `origin` on GitHub: `<a href="https://github.com/o/r/pull/7">PR #7</a>`.
**Smallest fix:** "and the project's `origin` remote is on GitHub".

### CL-3 — MINOR
**Place:** `scripts/gen-features-page.py`, `subject_matches`, first docstring line: "PURE, and a LOWER BOUND."
**What is true:** the change drops that description from the page and from the module docstring because a match can also be wrong. This third present-tense copy keeps it, and the same docstring says the rule "accepts the noise".
**Evidence:** `grep -n "LOWER BOUND" scripts/gen-features-page.py` gives line 167.
**Smallest fix:** "PURE. It can miss a commit, or match a wrong one."

### CL-4 — MINOR
**Place:** the same paragraph, "two of its identifying words".
**What is true:** nothing on the page says which words identify: `slug_words` keeps the parts of three letters or more that are not stopwords. A reader who does not know the code cannot tell why `io` never attaches on a word, or which case a two-part slug is in. A word also matches as the START of a longer one: `Beacons glow, prefix (#1)` attached to `beacon`.
**Smallest fix:** a few words after the first use: "(its parts of three letters or more, small words such as “the” left out)".

## Held

- **A, the rest.** Two of the six sources are matched by keyword (reviews, commits); the others are declared. Review: `my-beacon-r1.md` attached to `beacon`, `Beacons-r2.md` (capital) did not. Commit ending: `(#1)` attached; no number, and `(#2) done`, did not. Slug or two words: `Paint-store whole slug (#8)` and `Paint the store (#6)` attached to `paint-store`; `Paint only (#5)` and `Repaint the store (#10)` did not. One word alone: `beacon`. At most five: 3 of 3 and 5 of 9. The paragraph states rules, not findings, so it stands on a page with nothing yet, CL-1, CL-2 and CL-4 apart.
- **B.** `set_aside` called on made pages: equal only for a changed paragraph. The paragraph twice, absent, or without its closing tag, text before it, and text right after its `</p>` all stay different. Inside the paragraph everything up to the first `</p>` is set aside, a nested tag too; its words are held by `w3-held-words`. In a clone, one word changed in the next paragraph made `w3-home-page-unchanged` NOT MET.
- **C.** `w3-held-words` is MET at this head (45 pieces) and is in CI's `--require` list for wave 3. With one sentence dropped from the page, and with one added, it is NOT MET.
- **D.** Red for `CHANGE_CAP` 6 and 2, for the note saying "six", and for the note with no number.
- **E.** The new cases build their own project or strings, replace `git_subjects`, and pass a fixed build time. Suites in full: gen-features-page 133/133, check-explain-waves 438/438.
- **F.** `check-plan-code.py --anchors .` exits 0 (126 manifests, 11379 entries, pins equal). Each of the three mutations, applied by hand in a clone, reds exactly the case its `expect` names and no other. `check-sweep-growth.py --base 3523d2c35`: growth 66.0 s, allowance 66 s.
- **G.** The spec's note adds the one exception, with date and row. The old words remaining in `docs/marketplace/wave-3-acceptance.md` and `docs/asks/2026-12-27-wave-3-page-words.md` record a past run and a past ask. The row's "checked against the code" falls with CL-1; CL-3 is the one present-tense leftover.
- **H.** This repository's page, old generator against new in one clone: the bar's stamp line and this paragraph differ, nothing else.
- **I. A loosening**, at `W3_SET_ASIDE` in `scripts/check-explain-waves.py`: `w3-home-page-unchanged` no longer compares this paragraph's text. It is the one the owner agreed to, and `w3-held-words` still holds the paragraph's words exactly.

## Not checked

- The mutation sweep itself (not allowed here); the three new mutations were tried by hand.
- The full wave 3 run with every target; only `w3-home-page-unchanged` and `w3-held-words` were run.
- The owner's agreement of 2026-12-30: taken from the brief.
- The 12 s and 27 s prices behind the growth row, beyond the gate's own answer.

VERDICT: NOT CONVERGED
