Reviewed head: d6bc52cc96f25ca875dbb957ef6d6b5ce47a3684

Round 1, Claude half. Subject: `git diff small-defects-joint...HEAD`, without `scripts/check-plan-code.py` and row 1143.
Trials ran in a scratch copy of both branches outside the repository, with a scratch HOME.

## Findings

**CL1-1 · Minor · `scripts/check-features.py`, the module docstring (lines 3 to 9) and the output of a passing run.**
Claim B asks whether the docstring or the output tells that a threads file with no goal passes. Neither does. The docstring
says of `--goal-tree` only "the same, and refuse if a goal-tree file is missing", and of the files only that "their names"
are checked. So it also leaves out what this branch adds: every line of the threads file is now read by the thread grammar,
with and without `--goal-tree`. Evidence: with both files there and a threads file of `# Threads`, base and head add no
problem and no note, while `goal-tree.py` refuses that file with "no `## GOAL <slug>` is declared, so there is no tree to
draw". Only the docstring of `parse_goals`, a case name and row 1145 tell it. Smallest fix: one sentence in the module
docstring: where a goal tree is kept, each line of the threads file is checked as the page reads it, and a file with no
`## GOAL` yet passes here although no page can be built from it.

**CL1-2 · Minor · `scripts/goal-tree.py`, `refs_problem`, its docstring.**
The docstring tells only where an old git names less than `git refs verify`. It also names more. Evidence: `refs_problem`
over a repository with one harmed ref, once with the real git 2.49.0 and once with `refs verify` refused and the version
answered as 2.43.0 (so `for-each-ref` is 2.49's own):

| harm | git 2.49 | taken for 2.43 |
|---|---|---|
| a ref file of forty zeros | None | `warning: ignoring broken ref refs/heads/e` |
| a ref to an object that is not there | None | exit 128, `fatal: missing object 1111…` |
| a packed ref named `refs/heads/z..z` | None | `warning: ignoring ref with broken name` |

The refusal is on the safe side, and the message quotes git's own words, but "a ref git cannot parse" is not true of the
second. Smallest fix: add to the BOUND that `for-each-ref` also names a ref of zeros, one whose object is missing and a
packed ref with a bad name, which `refs verify` of 2.49 passes.

**CL1-3 · Minor · `scripts/check-features.py`, `main`: one bad line can be reported twice, with two reasons.**
A PRIORITY line inside a goal is named by `thread_name_problems` ("goal-threads.md:298: a PRIORITY line is written ONCE,
above the first `## GOAL`") and again by `parse_goals` ("goal-threads.md line 298: inside goal … a line must be a `> `
request or a `- ` thread"). Run on a copy of the live threads file with such a line added. The second reason does not help
the reader, and the count "N feature-map problem(s)" is one too high. The refusal itself is right. Smallest fix: none
needed, or leave out of `parse_goals`' list a line that the first check has named.

## Held

- **A.** The live `docs/goal-threads.md` gives the same goals with both readers. Of 60000 damaged texts, 57801 gave the same
  answer (45279 refused, 12522 accepted). The other 2199 all hold a text or a `waits on` of only spaces, which is the stated
  exception. In 27 of them a second line with the same key is also no longer called a repeat, because the spaces line before
  it is no longer a thread; the file stays refused.
- **B.** In the same texts the quick check passed a file that the page refuses only when the file had no goal. In the trials
  it named every bad line by number in one run. In a small project, base and head gave the same exit code and the same
  problems for: no goal tree, only one of the two files, both with no goal, both good. Only the bad line differs, and is
  named. The live tree passes `--goal-tree`.
- **C.** `--add` in a scratch project, 35 calls. Every refusal left the ledger's bytes as they were, with an older entry in it.
  Exit 2: no reference, a bad order, only spaces, a second line in the text, a bad ref, a bad date, no `check-features.py`.
  Exit 1: a goal or an `· also` that is no node, or that repeats `--goal`. Without `goal-tree.py` a thread with `none` in
  `--after` and `--done-when` is stored, and one with a ref in either is refused with exit 2, as the docstring of
  `_check_features` says. A `check-features.py` with a syntax error stores nothing either, but ends in a traceback and exit 1,
  not 2; nobody is likely to meet it. No other script uses a name that was moved and is now gone: `check-shipping-sets.py` has
  `REQUEST_RE` in a comment only, `check-banner-armed.py` has its own `THREAD_RE`. The threads that `check-explain-waves.py`
  gives to `--add` are of the right form, by reading.
- **D.** Log of job 164370460736 in run 53080945393: `112/112 self-test cases passed` for `mkt_isolate.py` on Python 3.12.16,
  with four cases NOT RUN, each "the volume is case-sensitive" and each about a case alias. The script has not changed since
  the commit of that run.
- **E.** With `refs verify` refused and version 2.43.0, a clean repository, loose or packed, gives no problem; an empty ref, a
  ref with garbage, a bad name, and three kinds of damaged packed-refs file are each refused. A ref file whose name begins
  with a dot and a symbolic ref to a refused name are passed over, as the docstring says. What it does not say: CL1-2.
- **F.** `docs/backlog.md`: 1090 rows, none doubled, none lost, 1145 new. `sweep-growth.jsonl`: four lines added, none lost.
  `goal-threads.md`: two lines added, none lost or doubled. Manifests against `expected_mutations.py`: goal-tree 1248,
  check-features 126, session-state 213, check-plan-code 609, all equal, and no name stands twice in a manifest. The seven
  mutations gone from `goal-tree.json` are the seven in `check-features.json` (two with reworded names). Mutations run: 46,
  each red through the case it names: 24 of check-features (the seven moved, the seven new, ten others), 12 of session-state
  (all seven new, five others), 10 of goal-tree (all ten new). `check-fixture-variation.py` passes, and
  `check-features.py --self-test` is 166 of 166.
- **G.** What I ran of rows 1058, 1144 and 1145 agrees with them, and row 1145 does tell that a file with no goal passes.
  `check-shipping-sets.py --closure` prints `0 gaps` for the whole set. The docstrings: CL1-1 and CL1-2.
- **H.** One place passes what master refused: with git below 2.47 master built no page at all. That is the purpose of row 1144.

### Answers to H

`scripts/check-features.py`, `main`, the line that adds the problems of `parse_goals`: not a loosening
`scripts/check-features.py`, `parse_thread_line`, the two refusals of only spaces: not a loosening
`scripts/check-features.py`, `parse_goals`, a file with no goal: not a loosening
`scripts/goal-tree.py`, `parse_threads`: not a loosening
`scripts/goal-tree.py`, `refs_problem`, git 2.47 or later: not a loosening
`scripts/goal-tree.py`, `refs_problem`, git below 2.47: a loosening
`scripts/goal-tree.py`, `refs_problem`, a version that cannot be read: not a loosening
`scripts/session-state.py`, `refuse_unread_thread` and `ledger_add`: not a loosening
`scripts/session-state.py`, `main`, the names in the thread's own `· also`: not a loosening

## Not checked

- **A.** Nothing left out.
- **B.** 439 of the texts are refused by the quick check and read by the page. I take them for the older name checks on
  `also` and PRIORITY, and did not sort them one by one.
- **C.** `check-explain-waves.py` was not run.
- **D.** The container runs on Python 3.14.11 and 3.12.16, and the control with a wrong path, were not repeated.
- **E.** No real git older than 2.47 was at hand: the trial is a stand-in, and I built no whole page with it. The private
  refs of another worktree were not tried.
- **F.** The suites of `goal-tree.py` and `session-state.py` were not run as a whole by themselves.
- **G.** The `0 gaps` for each explain wave by itself, and the 6000 texts of row 1145 (my own 60000 are a different set).
- **H.** Nothing left out, beyond `scripts/check-plan-code.py`, which is not the subject.

VERDICT: CONVERGED
