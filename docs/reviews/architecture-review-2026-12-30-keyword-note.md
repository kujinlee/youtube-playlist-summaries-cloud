# Architecture review (Phase 6, very narrow): the features page's note on keyword matches (backlog #1089)

**Verdict: PROSE FLOOR.** The paragraph in section 2 is the last form. A later finding about its wording is declined,
unless it names an input at which one of its sentences is FALSE about what the page shows.

**Subject:** the first legend paragraph in `render` of `scripts/gen-features-page.py` at `2b78a3b39`, and its copy in
`WAVE3_HELD_WORDS` of `scripts/check-explain-waves.py`. **Armed by** rounds 2 and 3, each with a finding in words that
the fold before had put in. **Runs:** the generator's own functions over made-up nodes, review files, subjects and a
throwaway repository of 401 commits, in a scratch folder outside the repository, now deleted. No other file changed.

## 1. What a reader needs from the note
A reader looks at a card's Reviews and Recent changes lists and asks one thing: how far can I trust them? The note
owes three answers. The lists are guesses from names, so one can lack an item or hold a wrong one (the bold sentence).
Which text is compared, so the reader knows what to rename to get a match. Why a commit they remember is absent: it is
too old, its subject does not end in "(#N)", or five newer ones are shown. What can go:
- **The matching rule itself** (stem, "words of the slug", "short slug"). Rounds 1 and 2 show that each detail of it
  is one more thing to get wrong. "Short" is wrong today: `a-of-the-in-to-beacon` is long and attaches on one word.
- **The whole sentence on links.** It does more harm than good, so the fifth point of row 1089 is declined. The
  reader sees what is a link by looking. Four findings came from it (CL-1, CX-1, CL-2, CX2-3). It is still only
  part of the truth: in the run, `backlog #1`, a bare address and `[x](address)` in a subject were links with NO
  GitHub remote, and `PR #5` in code marks was none with one. A true sentence would be a list of six cases.
- **"are looked at"** (CX3-1). The new words say what can be matched, not what is read.

## 2. The last form, ready to paste (65 words after the bold sentence; 92 now)
```
  <p class="legend"><strong>Two of the six sources are keyword matches: each can miss one, or attach one that
    belongs elsewhere.</strong> A review is matched to a node by its file name, and a commit by its subject, where one
    word of the node’s slug can be enough. A commit can be matched only if it is among the most recent and its subject
    ends in “(#N)”, the form of a pull request number. Of the commits matched to a node, at most five are shown.</p>
```
In `WAVE3_HELD_WORDS` the three plain sentences replace the present four as ONE string, single spaces, with the same
curly apostrophe and quotes. The pattern of `_legend_cases` (`at\s+most\s+(\w+)\s+are\s+shown`) reads it unchanged: RUN,
it found "five". `W3_SET_ASIDE` keys on the bold sentence, unchanged. No docstring needs a change.

## 3. Each sentence, the code behind it, and the input that could have broken it
| Sentence | Code | Tried | Result |
|---|---|---|---|
| a review is matched by its file name | `collect`: `n.slug in p.stem`, over `docs/reviews/**/*.md` | folder `beacon/other.md`; `Beacon-r2.md`; `beacon-r4.txt`; node `md` with `a.md` | none attached: a folder name, another case, another ending and the ending itself do not count. `codex/beacons-r3.md` attached |
| a commit by its subject | `git_subjects` (`--format=%s`), `subject_matches` | a commit whose BODY ends "(#9)" | the body is never read |
| one word of the slug can be enough | `slug_words`, `subject_matches` (`need`) | `job-of` with "Job runner"; `feature-map` with "A feature's documents" | first attached on one word, second did not: "can", not "is" |
| only among the most recent | `git_subjects(n=400)` | 401 commits, the oldest ending "(#1)" | 400 read, the oldest absent. The note gives no number: no case would turn red if 400 changed |
| only if the subject ends in "(#N)" | `PR_TAIL`, `collect` (`prs`) | "Fix #12", "Merge pull request #12 from a/b", "Fix (#12).", "Fix (PR #12)", "(#12) Fix" | none counted. "Close the issue (#7)" counted, so the words say "the form of", not "a pull request number" |
| at most five are shown | `CHANGE_CAP` in `collect` and `render_fragments` | 9 matching subjects; a child node with its own; git unreadable | 5, no fold of the rest; the parent shows none of the child's; 0 |

Two things the run showed that the note does NOT say, and the bold sentence covers: the whole slug is searched as
plain text, so `ui` attached "Fruit basket" and `map` attached "Fix the bitmap"; and a review name must hold the slug
in the same case. Neither needs a word.

## 4. Why this is the floor, and not a redesign
- **Not thrashing.** No fold broke the code or a case. Each round found one more word of a description of code.
- **Why these words can stop.** The old sentences told the RULE, and a rule in prose is false at the first detail it
  leaves out. Each new sentence is of one of three kinds, and none can be made false by a detail: it names the text
  that is compared, it gives a condition without which nothing is matched ("only if"), or it gives an upper bound
  ("at most", "can be enough"). A finding that a sentence leaves something out is true of all of them, by design.
- **Can a redesign remove it?** Three were weighed. Deleting the note loses the one warning a reader needs.
  Writing "five" from `CHANGE_CAP` saves nothing: the case already fails when the two differ. Building the sentences
  from the code is a second copy of the rule, which is the fault this review removes. None is worth a slice.
- **Next:** paste section 2 into `render` and `WAVE3_HELD_WORDS` and run both suites' `--self-test`; say in row 1089
  that the point on links was declined here; round 4 reads these words, and a wording finding points to this section.
