Reviewed head: 36d658e9b855d125859a7bce5370818069fd4420

Subject: the fold after round 2, `git diff 97276f1d7..HEAD -- scripts`, and through it Task 11 whole (`212a57b56..HEAD`). Trials ran in scratch copies outside the repository, with an injected `gh`. Python 3.14.4 and 3.12.

## Findings

### CL3-1 (MINOR): git can name a folder that is not the main checkout, and that counts as "known"

- **Place:** `collect`, `main[1] is not None or ...`, and the docstring of `has_nightly_sweep` in `scripts/session-state.py`.
- **Claim:** "Where `main_checkout` could not name the main one, its files are unknown, so the lines stay whatever the running tree holds." The stated BOUND names one hidden state only: "a session in a main checkout whose own files lack the workflow".
- **What is true:** `main_checkout` returns the parent of the common git folder with no error. For a bare repository or one made with `--separate-git-dir`, that parent is not a checkout. No workflows folder is there, so the answer is "no sweep". If the running tree lacks the workflow too, both lines go without a word, even when the real main checkout holds it. A linked worktree of a sparse main checkout loses them too, since `git worktree add` copies the sparse patterns; the BOUND does not name that state either.
- **Evidence:** real git repositories, `collect` run on each (`S` is the scratch folder):

```
bare hub, old wt: lines=[] gh=['pr'] main=S err=False warned=False
separate git dir, main HAS marker, from old wt: lines=[] gh=['pr'] main=S/gd err=False warned=False
sparse main, from its new wt: lines=[] gh=['pr'] main=S/mk err=False warned=False
```

- **Why not a BLOCKER:** it is not reachable in this repository as it stands. Its common folder is `<main checkout>/.git`, and it is not bare, sparse or separated. The report is the running tree's own script, and the base of this branch (`212a57b56`) already holds the marker in `ci.yml`. So a tree that has this code has the workflow too, unless it is sparse or the file was removed. In the "old wt" rows above, the new script was pointed at an old tree.
- **Smallest fix:** in words: the BOUND should say "a session where neither the folder git names nor the running tree holds the workflow (older branches, a sparse checkout; a bare or separated git folder, whose parent is no checkout)".

### CL3-2 (MINOR, from the round 1 and 2 folds): the shared fixture no longer has the sweep for the reason its comment gives

- **Place:** `_workflows(root, ci="name: full-sweep-green\n")   # this fixture root is a project that has the nightly sweep`, and the comment of `COLLECT_BOUNDS`: "A self-test case holds collect() to exactly these where it is found".
- **What is true:** the shared `fake` answers `git` with the JSON of a PR. `main_checkout` refuses that, so since this fold the lines stay in those cases because the main checkout is unknown. The fixture's workflow decides nothing.
- **Evidence:** a probe after `first_calls = list(seen)` printed `main_checkout error: git rev-parse --git-common-dir gave no usable path (exit 0: [{"number": 7, ...`. With the `_workflows(root, ...)` line deleted, the suite still ends `205/205 self-test cases passed`.
- **Effect:** the timeouts and the age, CANNOT VERIFY and CANNOT READ wording of `collect` are now tested only with an unknown main checkout. The cut 8 cases still cover the known one for the lines and the calls.
- **Smallest fix:** let `fake` answer `git` with an existing `<root>/.git`, or delete the fixture line and correct the two comments.

### CL3-3 (MINOR): wrong implementations that pass all 205 cases

Each was applied in a scratch copy and the whole suite run: exit 0, `205/205`.

1. The unknown main checkout keeps the lines only when git exited 124 or 128. An empty answer, a path that does not exist, or a missing `git` (127) then hides both. The case drives 124 and 128 only.
2. The workflow is read as strict UTF-8, or as ASCII. A workflow with another byte then raises `UnicodeDecodeError`, which is no `OSError`, so the report ends in a traceback.

- The code under review does neither.
- **Smallest fix:** in the case of the unnamed main checkout, make one of the two answers `(0, "")`; put one byte that is not UTF-8 in one fixture workflow.

## Held

- **A.** Ten odd answers of git each kept both lines and all three `gh` questions, with the warning about the ledger: exits 127, 124, 1 and -9; exit 0 with an empty answer, a bare newline, a relative path, a path that does not exist, two lines, and a file. A running tree whose folder is gone does too. The exceptions are the states of CL3-1, where git does answer.
- **B.** A real repository without the workflow, from the main checkout and from a linked worktree: no line, and `gh` asked for `pr` only.
- **C.** `_sweep_lines` never runs git: `git` gets the injected answer. The linked-worktree cases still test the two trees: reading the running tree alone, or the main one alone, turns exactly the named case red. An exported `REGEN_MAIN_CHECKOUT=/no/such` leaves 205/205, and Python 3.12 gives 205/205. The exceptions are CL3-2 and CL3-3.
- **D.** `--anchors .`: every anchor resolves once, and each count equals its pin; the list holds 197 entries. All 10 new and 3 re-bound entries were applied one at a time: every one went red through the case its `expect` names, and the new one through that case alone. `check-selftest-counts.py --only session-state.py` verified the count of 205. `check-sweep-growth.py --base 212a57b56`: growth 152.6 s, allowance 153 s, OK.
- **E.** The sentences changed after CX2-4 are right, apart from CL3-1 and CL3-2.
- **F. This fold is not a loosening:** `main[1] is not None or` only adds states in which the lines are printed. The task whole is a loosening of a report line, no gate, at `collect`: the condition the approved specification asks for, already ruled.
- The real script run in this worktree prints `SWEEP-RED ISSUES: none open (gh answered).` and `FULL SWEEP: last GREEN full sweep 12 h ago (run 52616998305, commit 6f225e0b).`

Seen, and not counted as findings: a named pipe among the workflows makes the read wait without end (still waiting after 3 s), but git cannot store one. A dangling `.github` link counts as an absent folder, which round 2 accepted.

## Not checked

- CI's own mutation sweep; the entries were run by a script of mine, not by `check-plan-code.py --mutate`.
- The suite beside other heavy work: five copies ran at once and the unchanged one passed, no more than that.
- The full `check-selftest-counts.py` and `check-fixture-variation.py`.
- The Register step, which is done later.

VERDICT: CONVERGED
