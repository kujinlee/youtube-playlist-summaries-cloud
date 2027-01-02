Reviewed head: 7b9df849f95ac2fc371a254f466ce87e9a122f5c

Round 3, Claude half. Subject: Tasks 2 and 3 of explain wave 5 together, `git diff origin/master...HEAD`, where
origin/master and the merge base are both da9ab5c42. Trials ran in a scratch folder with a scratch HOME, on git 2.49.0.

## Findings

None.

## Held

**A. Round 2's two Majors were rightly lowered.** The page was built twice in a new project in each of these states:

| State | Commit and day on the page |
|---|---|
| normal; linked worktree; detached HEAD; packed refs after `gc`; reftable refs; merge commit at HEAD; stopped rebase | the right short commit, the right day, the right 8 characters on each card, both pull requests |
| shallow clone of depth 1 | right commit and day; only the pull request whose commit is there |
| blobless clone, also with its remote gone; submodule; project in a subfolder of a larger repository | right |
| `index.lock`, `HEAD.lock`, `refs/heads/main.lock` and `packed-refs.lock` left behind | right |
| `log.showSignature`, `color.ui=always`, `core.abbrev=40`, `log.decorate`, `log.date=relative`, `log.follow` | right |
| no commit | `no commit yet` in all three places |
| orphan branch in a repository with commits | `no commit yet`, which is true of that branch and is what row W2 says |
| no repository; a folder git holds to be another owner's (`GIT_TEST_ASSUME_DIFFERENT_OWNER=1`); empty `.git/HEAD` | `unknown` in all three places |
| the newest commit's object gone | its name, and the day alone `unknown` (CX2-2 as ruled) |
| branch file empty, or 41 zero bytes | `no commit yet`. This is the bound already ruled (a branch file that holds junk), so it is not reported again |

No state of a repository that is well gave a false statement or `unknown`. A build of a clone of this repository under
load took 59 s and named its commit and day.

**B. CX2-3 was rightly declined.** `build` in `gen-goals-page.py` writes the sentence with the counts of nodes, documents
and spines, and the count of documents not shown, in one f-string with no condition on it. Every page it writes therefore
holds them. The mutations "a count that cannot be read is not told", "no page at all is MET" and "how many documents a
pull request is on is a count of the page's documents" each go red by the case they name.

**C. Row W2 says what the code does.** Each clause was seen in a run under A, except the 20 s limit, which was read in
`commit_words` and not run. Row W3's step was read only: one look for git at the start of `main`, before anything is read
or written, fits `main` as it is, and `commit_words` keeps its own answers.

**D. The two tasks fit together.** `check-explain-waves.py --wave 5 --run` with CI's list of five: 5 met, 0 not met,
0 not run. A project with the smallest data file, a `**Status:** Draft` line, two headers that are nearly right, a
document with no header and an ADR with a header that is nearly right gives a page that names the status line and the
three unread headers, counts 3 documents and `1 more`, and exits 0. It gives the same from a subfolder and with the page
root absent. In every state the second run differed from the first in no line, or only in the line of the bar that holds
the build time. This repository's page, from origin/master's generator and from this head's, in one clone at one commit,
differs in: the bar line; four status lines now told as not understood (R11); two passages that G4 rewords. Nothing else.

**E. What origin/master refused and this head accepts.** Found in the diff of `scripts`, `.github` and `.claude`:

| Change | Allowed by |
|---|---|
| no `docs/backlog-page.json`: builds, where it was exit 2 | G2, G6 R3 |
| the project's own `docs/explainers` absent: it is made | G2, G6 R13 |
| a git that cannot be started: a page with `unknown`, where it was a traceback | on purpose until Task 4 (R9) |
| `/goals` is read from the page root, not always from the home folder | G2 (the page's place); with the variable unset the file is the same (`w5-print-out` MET) |

The `DEFAULT_OUT` case of `regen-pages.py` is replaced by asking all four generators with `--print-out`, which reads what
they do. `ANCHOR_CLAIM` only got tighter: over 6,316 documents it reads one file differently, a review that quotes such a
header. `parse_status`, rebuilt on `status_line`, gives the same answer as before on all 6,316 documents and on a grid of
1,118,480 made texts. CI's wave 5 `--require` list grew from one target to five.

**F. CI.**
- `check-selftest-counts.py --only` for check-anchors, check-goal-status, gen-goals-page, page_markup, regen-pages,
  explainer-serve and check-explain-waves: rc 0, 7 of 7 verified.
- `check-plan-code.py --anchors .`, `sweep-costs.py --fit`, `check-sweep-growth.py --base origin/master`,
  `check-fixture-variation.py`, `check-fixture-git-isolation.py`, and the closure of subset explain-wave-5: each rc 0.
  The sweep growth is 1,243.8 s of 1,244 s allowed, 0.2 s to spare: one more mutation needs a new line in
  `sweep-growth.jsonl`.
- `pre-ci-gates.py` in a scratch clone at this head: rc 0, 121 steps, none failed.
- `check-publishability.py`: rc 0, 48 components scanned.
- `check-page-links.py --build --ci`: rc 0. Its first run was red because my clone's `origin` was a local path, so no
  key could link; with the GitHub address set and nothing else changed it passed.
- `w4-closure`, `w4-page-links`, `w4-page-words`, `w4-subset-holds`: MET.
- 13 of this change's mutations, over five manifests, in private clones: 13 red by the case they name.

## Not checked

- A: a slow disk, and a git that takes over 20 s, were not made. The limit was read in the code.
- C and D: row W3 is not built, so its step was read and not run.
- F: the other targets of wave 4, and those of waves 1 to 3, were not run. Nor were the steps that need `node_modules`,
  the `check-plan-code.py` self-test (known red here), the other slow self-tests that `pre-ci-gates.py` lists as NOT RUN,
  and the other mutations of this change. `check-review-recorded` needs the pull request's text and was not run.
- Python: everything ran on this machine's 3.14; CI has 3.12.

VERDICT: CONVERGED
